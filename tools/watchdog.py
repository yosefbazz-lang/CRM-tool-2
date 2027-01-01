"""שומר עצירות (D-020) והפעמון המתזכר (COORD-001): מוצא פריט תקוע ב-PR פתוח, וכותב תגובה ב-PR כדי להעיר את הבעלים.
כשה-PR הוא פעמון של מודל (tools/bells.json) וכתוב שם mention, ההתראה נפתחת בו, כדי להעיר מודל שמתעורר רק מתיוג (OpenHands).

פריט תקוע: בתגובה ב-PR יש שורה במבנה הקבוע
    ⏳ מחכה ל: <בעלים> | מאז: <שעה ISO, למשל 2026-12-21T15:40+02:00> | נשאל ב: <כתובת מלאה גלויה>
הקישור הוא כתובת גלויה בלבד: לא קישור Markdown מהצורה [טקסט](כתובת), לא <כתובת> ולא #מספר בלבד.
שורה פגומה עדיין מתריעה באותו זמן ובאותה תקרה; השומר מחלץ ממנה בעלים וכתובת אם אפשר,
כדי שההתראה תנקוב בשם, ומציין מה לתקן. החילוץ גם קובע את מפתח הפריט לתקרה ולאנטי-לולאה:
שורה פגומה ושורה תקינה לאותו בעלים וקישור הן אותו פריט.
והשורה האחרונה כזו ישנה מהסף (THRESHOLD_MIN), ואין אחריה שום תגובה.
גבול מתועד: רק PRs פתוחים. עצירה ב-Issue בלי PR לא מכוסה, כי תגובה ב-Issue לא מעירה שיחה.
תגובה של השומר עצמו לא נחשבת "תגובה אחריה", אבל השומר לא מתריע שוב לפני REALERT_MIN, ולכל היותר MAX_ALERTS פעמים לאותה שורה.

הפעלה:
    python3 tools/watchdog.py --dry-run        # קורא בלבד, כותב דוח. לא כותב שום דבר ב-GitHub
    python3 tools/watchdog.py --write          # כותב תגובה בכל PR תקוע (רק מהריצה המתוזמנת, אחרי מיזוג)
משתנים: GITHUB_TOKEN, GITHUB_REPOSITORY, THRESHOLD_MIN (ברירת מחדל 15), REALERT_MIN (30), MAX_ALERTS (2),
TRIAL_UNTIL (ISO). בלי TRIAL_UNTIL, או אחריו, מצב --write לא עושה כלום: ההפעלה היא שינוי מפורש של השעה, באישור.
רק ספריות של פייתון עצמו. לא מעלה קבצים, לא יוצר תוויות ולא משנה הגדרות. @ רק בראש התראה ב-PR פעמון שיש לו mention ב-tools/bells.json."""
import hashlib, json, os, re, sys, unicodedata, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta

MARK = re.compile(r'^\s*⏳\s*מחכה ל:\s*(?P<who>[^|\n]+?)\s*\|\s*מאז:\s*(?P<since>[^|\n]+?)\s*\|\s*נשאל ב:\s*(?P<link>\S+)\s*$', re.M)
MARK_LOOSE = re.compile(r'^\s*⏳\s*מחכה ל:', re.M)
# חילוץ חלקי משורה פגומה (למשל קישור Markdown עם רווח, שמפיל את MARK כולו):
# רק כדי לנקוב בבעלים ובכתובת בהתראה. אינו הופך את השורה לתקינה ואינו משנה
# זמן/תקרה: kind נשאר 'שורה במבנה שגוי' והבסיס נשאר כפי שהיה לפני התיקון.
MARK_SALVAGE = re.compile(
    r'^\s*⏳\s*מחכה ל:\s*(?P<who>[^|\n]*?)\s*'
    r'(?:\|\s*מאז:\s*[^|\n]*?\s*)?'
    r'(?:\|\s*נשאל ב:\s*(?P<rest>.*))?$', re.M)
URL_RE = re.compile(r'https?://[^\s<>]+', re.I)
PLACEHOLDERS = {'', '<שם>', '<בעלים>', '<who>', 'שם', 'בעלים'}


def _salvage(body):
    """(who, link, hint) מהשורה הפגומה האחרונה בתגובה; ריק כשאי אפשר לחלץ.
    טקסט הקישור ב-Markdown נזרק (רק הכתובת נשמרת), ו-@ מנוטרל: חילוץ לא
    יזריק אזכור להתראה שהיום יוצאת בלי שם."""
    m = None
    for m in MARK_SALVAGE.finditer(body or ''):
        pass
    if not m:
        return '', '', ''
    who = (m['who'] or '').strip().strip('*`').strip().rstrip(',').strip()
    placeholder = who in PLACEHOLDERS
    if placeholder:
        who = ''
    rest = (m['rest'] or '').strip()
    # כתובת פריט GitHub (מלאה או יחסית) גוברת על כתובת ראשונה לא-רלוונטית בשדה
    # פגום: אחרת מפתח התקרה שונה וההתראה נוקבת בכתובת הלא-נכונה. כתובת יחידה
    # שאינה GitHub נשארת כמות שהיא.
    urls = [u.group(0) for u in URL_RE.finditer(rest)]
    item = [u for u in urls if re.search(
        r'://(?:www\.|api\.)?github\.com/(?:repos/)?[^/\s]+/[^/\s]+/(?:pull|pulls|issues)/\d+',
        u, re.I)]
    rel = re.search(r'(?<![\w./-])/?[\w.-]+/[\w.-]+/(?:pull|issues)/\d+[^\s<>)]*', rest, re.I)
    if item:
        link = item[0]
    elif rel:
        # קישור יחסי לפריט GitHub: אותו מפתח כמו הצורה המלאה, וההתראה נוקבת בכתובת מלאה
        link = 'https://github.com/' + rel.group(0).lstrip('/')
    elif urls:
        link = urls[0]
    else:
        r = re.search(r'(?<![\w/])#\d+', rest)
        link = r.group(0) if r else ''
    while link and (link[-1] in '.,;*`"\'»~!}:_|{^=+%$&-\\@'
                    or (link.endswith(')') and link.count(')') > link.count('('))
                    or (link.endswith(']') and link.count(']') > link.count('['))):
        link = link[:-1]
    hint = ''
    if re.match(r'\[[^\]]*\]\(https?://', rest, re.I):
        hint = 'הקישור נכתב כקישור Markdown; יש לכתוב כתובת מלאה גלויה'
    elif rest.startswith('<http'):
        hint = 'הקישור נכתב בתוך סוגריים משולשים; יש לכתוב כתובת מלאה גלויה'
    elif '@' in rest or '@' in who:
        hint = 'שורת ההמתנה מכילה @; שם בעלים וכתובת נכתבים בלי @'
    elif placeholder:
        hint = 'שם הבעלים הוא מציין-מקום; יש לכתוב שם מדויק'
    elif link and (rest != link or not re.match(r'https?://', link, re.I)):
        hint = 'הקישור אינו כתובת מלאה גלויה; יש לכתוב כתובת מלאה גלויה בלבד'
    elif rest and not link:
        hint = 'לא נמצאה כתובת מלאה בשורת ההמתנה'
    return who.replace('@', '@\u200b'), link.replace('@', '@\u200b'), hint


ALERT_TAG = '<!-- watchdog:alert -->'
BELLS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bells.json')
ALERT_USER = 'github-actions[bot]'   # מחבר תגובת השומר מהריצה המתוזמנת
BROKEN_BOT = 'openhands-ai[bot]'     # בוט שמחזיר דרישת התחברות-מחדש: הערוץ שבור, לא תשובה


def _login(c):
    return ((c.get('user') or {}).get('login') or '')


def _is_alert(c):
    # תג ההתראה נחשב רק מהשומר עצמו; ציטוט שלו בידי אדם הוא תגובה רגילה.
    # בלי user (מבחנים מקומיים) נשמרת ההתנהגות הישנה.
    # התג חייב לעמוד בשורה נפרדת כבגוף התראה אמיתית; תג מוזרק בתוך שורת המתנה
    # או מצוטט באמצע שורה אינו הופך את התגובה להתראה.
    return bool(re.search(r'^\s*' + re.escape(ALERT_TAG) + r'\s*$', c.get('body') or '', re.M)) \
        and _login(c) in ('', ALERT_USER)


BROKEN_RE = re.compile(
    r're-?login|log-? ?in again|sign-? ?in again|(?:log|sign)-? ?in to continue'
    r'|re-?authenticate|authenticate again|(?:need|needs|must|required) to (?:log|sign)-? ?in'
    r'|(?:invalid|expired|revoked|failed) (?:credentials?|token|session|login|log-?in|sign-?in|authentication|auth\w*|access)'
    r'|(?:access|permission) denied|denied access'
    r'|please (?:log|sign)-? ?in\b|not authenticated|session (?:timeout|timed out)'
    r'|bad credentials|requires? authentication|authentication is required'
    r'|reconnect|unauthorized|connect your account'
    r'|(?:login|log-?in|sign-?in|authentication|auth\w*|session|token|credentials?|access)[^.\n]{0,30}?\b(?:expired|required|failed|revoked|invalid)\b'
    r'|התחבר(?:ו|י)? מחדש|התחברות מחדש')


def _is_broken_reply(c):
    # ניסוחי דרישת התחברות-מחדש ידועים; תווי רוחב-אפס לא מסתירים את המילה.
    # ניסוח בתוך גדר קוד/הערת HTML/מקופל הוא דוגמה, לא תשובת ערוץ.
    b = re.sub(r'[\u200b-\u200d\ufeff]', '', _strip_hidden(c.get('body') or '')).lower()
    return _login(c) == BROKEN_BOT and bool(BROKEN_RE.search(b))


def _is_recovery(c):
    # סימן שחזור ערוץ: הבוט עצמו ענה גלוי ולא בדרישת התחברות-מחדש.
    # רק זה מבטל דיכוי בוט שבור; גוף מוסתר/ריק אינו שחזור.
    return _login(c) == BROKEN_BOT and bool(_strip_hidden(c.get('body') or '').strip()) \
        and not _is_broken_reply(c)


def _is_progress(c):
    # מנגנון מפורש יחיד לאיפוס תקרה: שורת התקדמות מסומנת וגלויה.
    # שחזור ערוץ (תגובת בוט שאינה דרישת התחברות-מחדש) מבטל רק דיכוי בוט שבור
    # שקדם לו, ואינו מאפס תקרה: תגובת בוט לא-קשורה או שגיאת ערוץ בניסוח
    # לא-מוכר לא תחזיר צלצול לאותו פריט מעבר לתקרה, בשום פעמון.
    # הערת חולין, ציטוט תג, הערת הממתין או התקדמות מוסתרת אינם מאפסים כלום.
    return bool(re.search(r'^ {0,3}✅\s*התקדמות:', _strip_hidden(c.get('body') or ''), re.M))


def _strip_fences(body):
    # גדר קוד לפי שורות כמו ב-GitHub: סגירה באותו תו ובאורך לפחות כפתיחה,
    # וגדר לא-סגורה מסתירה עד סוף התגובה. גדר ```` עם ``` בתוכה אינה נסגרת מוקדם.
    out, fence = [], None  # (תו, אורך) של גדר פתוחה
    for line in (body or '').split('\n'):
        m = re.match(r' {0,3}(`{3,}|~{3,})(.*)$', line)
        if fence is None:
            if m and not (m[1][0] == '`' and '`' in m[2]):
                fence = (m[1][0], len(m[1]))
                continue
            out.append(line)
        elif m and m[1][0] == fence[0] and len(m[1]) >= fence[1] and not m[2].strip():
            fence = None
    body = '\n'.join(out)
    # מקטע קוד באותה שורה (```...``` בתוך שורה) הוא דוגמה, לא תשובה/שורה גלויה
    body = re.sub(r'```[^\n]*?```', '', body)
    return re.sub(r'~~~[^\n]*?~~~', '', body)


def _strip_details(body):
    # <details> מקופל מסתיר עד הסגירה התואמת בעומק (מקונן אינו נחשף בסגירה
    # הפנימית); <details open> גלוי ב-GitHub ואינו מסתיר; לא-סגור מסתיר עד הסוף.
    out, stack, pos = [], [], 0  # stack: True=מקופל-מסתיר, False=open-גלוי
    for m in re.finditer(r'</?details\b[^>]*>', body, flags=re.I):
        if not any(stack):
            out.append(body[pos:m.start()])
        if m[0].startswith('</'):
            if stack:
                stack.pop()
        else:
            stack.append(not re.search(r'\bopen\b', m[0], re.I))
        pos = m.end()
    if not any(stack):
        out.append(body[pos:])
    return ''.join(out)


def _strip_hidden(body):
    # תוכן מוסתר אינו התקדמות מפורשת: גדרות קוד, הערות HTML ו-<details> מקופל.
    # בלוק קוד מוזח (4 רווחים/טאב בתחילת שורה) הוא דוגמה ב-GitHub, לא שורה גלויה.
    body = '\n'.join(line for line in (body or '').split('\n')
                     if not re.match(r'(?: {4,}|\t)', line))
    body = _strip_fences(body)
    body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
    body = re.sub(r'<!--.*', '', body, flags=re.S)
    return _strip_details(body)


_WHO_ALIASES = {'openhandscloud': 'openhands', 'openhandsai': 'openhands',
                'openhandscloudai': 'openhands', 'openhandscode': 'openhands',
                'claudecode': 'claude', 'claudeai': 'claude'}
# אותיות דומות-מראה נפוצות (קירילית/יוונית) אינן בעלים חדש.
_CONFUSABLES = str.maketrans({'а': 'a', 'е': 'e', 'о': 'o', 'р': 'p', 'с': 'c', 'х': 'x',
                              'у': 'y', 'к': 'k', 'м': 'm', 'н': 'h', 'т': 't', 'в': 'b',
                              'α': 'a', 'ο': 'o', 'ρ': 'p', 'τ': 't', 'χ': 'x'})


def _norm_who(who):
    # כתיבי בעלים שקולים: @ מוביל, אותיות, רווחים/פיסוק וסוגריים לא יוצרים בעלים חדש.
    # NFKC (fullwidth), הסרת דיאקריטיקה ותווי רוחב-אפס, וכינויי בעל-פעמון ידועים
    # («OpenHands Cloud», «Claude Code») הם אותו בעלים לתקרה, לדיכוי ולהתאמת פעמון.
    w = unicodedata.normalize('NFKC', who or '').strip().lstrip('@').casefold()
    # כינוי בסוגריים אחרי שם («OpenHands (Cloud)») אינו בעלים חדש, אבל כשהסוגריים
    # הם כל השם («(Gamma)», גם «(Gamma) Code») התוכן הוא הבעלים ואינו נמחק.
    outside = re.sub(r'\([^)]*\)', ' ', w)
    inside = ' '.join(re.findall(r'\(([^)]*)\)', w))
    out_words = re.findall(r'[^\W_]+', outside, flags=re.U)
    if inside and (not out_words or all(x in ('code', 'cloud', 'ai') for x in out_words)):
        w = inside + ' ' + outside
    elif out_words:
        w = outside
    w = ''.join(ch for ch in unicodedata.normalize('NFD', w)
                if unicodedata.category(ch) != 'Mn')
    w = re.sub(r'[\u200b-\u200d\ufeff]', '', w).translate(_CONFUSABLES)
    # סיומת מוצר גנרית אינה בעלים חדש: «Gamma Code»/«Gamma Cloud»/«Gamma AI» = Gamma.
    words = [x for x in re.split(r'[^\w]+|_+', w, flags=re.U) if x]
    while len(words) > 1 and words[-1] in ('code', 'cloud', 'ai'):
        words.pop()
    while len(words) > 1 and words[0] in ('code', 'cloud', 'ai'):
        words.pop(0)
    w = ''.join(words)
    return _WHO_ALIASES.get(w, w)


def _unwrap_link(raw):
    # עטיפות markdown סביב הקישור אינן פריט אחר: **…**, __…__, (…) , <…>, [טקסט](…)
    raw = re.sub(r'[\u200b-\u200d\ufeff]', '', (raw or '').strip())
    m = re.fullmatch(r'!?\[[^\]]*\]\((\S+)\)', raw)
    if m:
        raw = m[1]
    for _ in range(4):
        before = raw
        raw = raw.strip()
        for a, b in (('**', '**'), ('__', '__'), ('(', ')'), ('<', '>'), ('[', ']')):
            if raw.startswith(a) and raw.endswith(b) and len(raw) > len(a) + len(b):
                raw = raw[len(a):-len(b)]
        raw = raw.rstrip('.,;')
        # סיומת עטיפה/פיסוק בלבד (**, __, ~~, `, !, :, }, ', ") אינה פריט אחר.
        for suf in ('**', '__', '~~'):
            while raw.endswith(suf) and len(raw) > len(suf):
                raw = raw[:-len(suf)]
        raw = raw.rstrip('`!:\'"}|{^=+%$&-\\@_').rstrip('.,;')
        if raw.endswith(')') and '(' not in raw:
            raw = raw.rstrip(')')
        if raw.endswith(']') and '[' not in raw:
            raw = raw.rstrip(']')
        if raw == before:
            break
    return raw.strip()


def _canon_link(link):
    """קנוניזציה למפתח פריט: אותו פריט בכתיב שונה הוא אותו פריט.
    בלי fragment/query, בלי / סופי, scheme/host באותיות קטנות, http=https,
    מספר PR/issue בלי אפסים מובילים, ותת-עמוד של PR/issue הוא הפריט עצמו.
    ב-GitHub מרחב המספרים משותף: issues/N ו-pull/N אותו פריט, גם בצורת API
    (api.github.com/repos/<בעלים>/<מאגר>/pulls/N), במארח עם נקודה סופית,
    בעטיפת markdown ובקישור יחסי /<בעלים>/<מאגר>/pull/N.
    קישור פגום (למשל IPv6 לא תקין) אינו זורק: מחזיר צורה יציבה מהטקסט הגולמי."""
    raw = _unwrap_link(link)
    if not raw:
        return ''
    if raw.startswith('#'):  # קיצור #N: פריטים שונים לא יחלקו מפתח ריק
        return raw.lower()
    if '://' not in raw and re.match(r'^[^/\s]+/[^/\s]+/(pull|issues)/\d+', raw, re.I):
        raw = 'https://github.com/' + raw.lstrip('/')  # יחסי בלי / מוביל
    try:
        u = urllib.parse.urlsplit(raw if '://' in raw else '//' + raw)
        host = (u.hostname or '').lower().replace('。', '.').replace('．', '.').rstrip('.')
    except ValueError:
        return re.sub(r'\s+', '', raw).lower()
    if host.startswith('www.'):
        host = host[4:]
    path = re.sub(r'/+', '/', urllib.parse.unquote(u.path or '')).rstrip('/')
    if not host and re.match(r'^/[^/]+/[^/]+/(pull|issues)/\d+', path, re.I):
        host = 'github.com'  # קישור יחסי לפריט GitHub
    elif not host and re.match(r'^[^/]+/[^/]+/(pull|issues)/\d+', path, re.I):
        host, path = 'github.com', '/' + path
    if host == 'api.github.com':
        m = re.match(r'^/repos/([^/]+)/([^/]+)/(pulls|issues)/0*(\d[\d_]*)(?:\.(?:diff|patch))?(?:[^\w/][^/]*)?(?:/.*)?$', path, re.I)
        if m:
            return f'https://github.com/{m[1].lower()}/{m[2].lower()}/pull/{int(m[4].replace('_', ''))}'
    if host == 'github.com':
        m = re.match(r'^/([^/]+)/([^/]+)/(pull|issues)/0*(\d[\d_]*)(?:\.(?:diff|patch))?(?:[^\w/][^/]*)?(?:/.*)?$', path, re.I)
        if m:
            path = f'/{m[1].lower()}/{m[2].lower()}/pull/{int(m[4].replace('_', ''))}'
        else:
            parts = path.split('/')
            if len(parts) > 2:
                parts[1], parts[2] = parts[1].lower(), parts[2].lower()
            path = '/'.join(parts)
    else:
        path = re.sub(r'/(pull|issues)/0*(\d+)(?=/|$)', lambda m: f'/{m[1].lower()}/{int(m[2])}', path, flags=re.I)
    return f'https://{host}{path}' if host else path


def _key(who, link):
    return hashlib.sha1(f'{_norm_who(who)}|{_canon_link(link)}'.encode()).hexdigest()[:12]


def _owner_key(who):
    return hashlib.sha1(f'owner|{_norm_who(who)}'.encode()).hexdigest()[:12]


def _sanitize(text, limit=300):
    # שדות חופשיים (בעלים/קישור) לא יזריקו אזכור, הערת HTML, מפתח/תג מזויפים, |
    # או markdown (קישור/תמונה/ישות HTML) לתוך ההתראה או טבלת הסיכום.
    # תווי בקרה/bidi מוסרים, והאורך מקוצץ כדי שגוף ההתראה לא יחרוג מגבול תגובה.
    # האזכור היחיד הוא בראש, מהרישום.
    t = re.sub(r'[\r\n]+', ' ', text or '')
    t = re.sub(r'[\x00-\x1f\x7f\u200e\u200f\u202a-\u202e\u2066-\u2069]', '', t)
    t = t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    t = t.replace('\\', '\\\\')
    for ch in '[]!*|':
        t = t.replace(ch, '\\' + ch)
    t = t.replace('@', '@\u200b').replace('`', "'").replace('⏳', '')
    t = re.sub(r'watchdog:', 'watchdog\u200b:', t, flags=re.I)
    return t if len(t) <= limit else t[:limit] + '…'


def _alert_owner(c):
    """בעלים מנורמל של התראה קודמת: ממטא-הבעלים, או מגוף התראה ישנה בלי מטא."""
    b = c.get('body') or ''
    m = re.search(r'watchdog:owner ([0-9a-f]{12})', b)
    if m:
        return m[1]
    m = re.search(r'מחכה ל\*\*(.+?)\*\*', b)
    return _owner_key(m[1].replace('\u200b', '')) if m else ''


def _clean_bells(raw):
    """רישום פעמונים תקין-צורה בלבד: כל צורה אחרת נזרקת, בלי קריסה.
    פעמון שאינו dict, או who/mention שאינם מחרוזת, אינם פעמון. suspended:
    כל ערך אמתי נחשב מושעה (כיוון בטוח נגד צלצול), 0/False/ריק אינם."""
    if not isinstance(raw, dict):
        return {}
    out = {}
    for num, bell in raw.items():
        if not isinstance(bell, dict) or not isinstance(bell.get('who'), str):
            continue
        clean = {'who': bell['who']}
        if isinstance(bell.get('mention'), str):
            clean['mention'] = bell['mention']
        if bell.get('suspended'):
            clean['suspended'] = True
        out[str(num)] = clean
    return out


def load_bells(path=BELLS_PATH):
    """מספר PR (מחרוזת) -> {'who', 'mention'?}. קובץ חסר, שבור-תחביר או
    תקין-JSON אך שגוי-צורה: אין פעמונים, והשומר עובד כמו קודם, בלי קריסה."""
    try:
        data = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return _clean_bells(data.get('bells') if isinstance(data, dict) else None)


def mention_for(pr_number, bells):
    bell = _clean_bells(bells).get(str(pr_number)) or {}
    m = bell.get('mention', '')
    return m if re.fullmatch(r'@[A-Za-z0-9-]+', m) else ''


def parse_time(s):
    s = (s or '').strip().replace('Z', '+00:00')
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    if t.tzinfo is None:  # שעה בלי אזור – לא מנחשים
        return None
    return t.astimezone(timezone.utc)


def check_pr(pr, comments, now, threshold, realert, max_alerts, bells=None):
    """מחזיר None (תקין) או dict עם הממצא. comments: רשימה לפי סדר, כל אחת {created_at, body, id}.
    גם שורה במבנה שגוי, או עם שעה לא תקינה, מתריעה אחרי הסף, לפי שעת התגובה: מי שכתב אותה חושב שהשומר רואה אותה."""
    bells = _clean_bells(bells)
    last_i = None
    for i, c in enumerate(comments):
        # שורת המתנה מוסתרת (גדר/הערת HTML/מקופל) היא דוגמה, לא המתנה גלויה.
        b = _strip_hidden(c.get('body') or '')
        # שורת המתנה מבוט (השומר עצמו או בוט הערוץ) אינה שורת המתנה: לא מצלצלת לעצמה.
        if MARK_LOOSE.search(b) and not _is_alert(c) and _login(c) not in (ALERT_USER, BROKEN_BOT):
            last_i = i
    if last_i is None:
        return None
    c = comments[last_i]
    body = _strip_hidden(c.get('body') or '')
    m = None
    for m in MARK.finditer(body):
        pass
    created = parse_time(c['created_at'])
    who, link, kind, since, hint = '', '', 'תקוע', None, ''
    # צורה שנראית תקינה אבל אינה כזו: [x](כתובת) בלי רווח עובר את MARK כקישור
    # יחיד, וגם <כתובת>, #מספר, קישור יחסי/עטוף, בעלים מציין-מקום או עם @.
    # כולם מבנה שגוי+חילוץ. כתובת גלויה עם סוגריים מרובעים (IPv6) תקינה.
    form_bad = bool(m) and (
        m['who'].strip().strip('*`').strip() in PLACEHOLDERS
        or '@' in m['who'] or '@' in m['link']
        or not re.fullmatch(r'https?://[^\s<>]+', m['link'], re.I)
        or m['link'][-1:] in '.,;*~`!:\'"}|{^=+%$&-\\@_' or m['link'].endswith('__'))
    if not m or form_bad:
        kind = 'שורה במבנה שגוי'
        # חילוץ על הגוף הגלוי בלבד: דוגמה פגומה מוסתרת אינה שורה אמיתית.
        # הבעלים/כתובת המחולצים קובעים גם את מפתח הפריט, הדיכוי לפי בעלים
        # והתאמת הפעמון, כך ששורה פגומה אינה עוקפת תקרה של שורה תקינה ולהפך.
        who, link, hint = _salvage(body)
        if form_bad:
            # שורה ש-MARK קרא מתריעה לפי 'מאז'; הסיווג מחדש לא מזיז זמן/תקרה,
            # אבל שעה לא תקינה/עתידית אינה משתיקה: הבסיס הוא שעת התגובה.
            since = parse_time(m['since'])
            if since is None:
                hint = (hint + '; ' if hint else '') + 'שעת «מאז» אינה תקינה'
            elif since > now:
                hint = (hint + '; ' if hint else '') + 'שעת «מאז» עתידית'
                since = None
    else:
        who, link = m['who'], m['link']
        since = parse_time(m['since'])
        if since is None:
            kind = 'שעה לא תקינה בשורה'
        elif since > now:
            kind = 'שעה עתידית בשורה'
            since = None
    base = since or created or now
    after = comments[last_i + 1:]
    # תגובת בוט התחברות-מחדש אינה תשובה ואינה התקדמות; כל תגובה אחרת שאינה התראה כן.
    if any(not _is_alert(x) and not _is_broken_reply(x) for x in after):
        return None  # מישהו כתב אחרי השורה: לא תקוע
    mins = int((now - base).total_seconds() // 60)
    if mins < threshold:
        return None
    # תקרה לאותו פריט (בעלים+קישור קנוני) מאז איפוס מפורש אחרון: שורת המתנה
    # חדשה/כפולה, הערת חולין, ציטוט תג, הערת הממתין או תגובת בוט לא מאפסים את
    # מונה ההתראות. איפוס תקרה רק משורת ✅ התקדמות: גלויה. שחזור ערוץ (תגובת
    # בוט שאינה דרישת התחברות-מחדש) מבטל רק דיכוי בוט שבור שקדם לו, למטה.
    key = _key(who, link)
    epoch = -1
    for i, x in enumerate(comments[:last_i]):
        if not _is_alert(x) and _is_progress(x):
            epoch = i
    def _matches(x):
        b = x.get('body') or ''
        if f'watchdog:key {key}' in b:
            return True
        if kind == 'שורה במבנה שגוי' and 'מחכה ל**(לא נכתב)**' in b and \
                ('watchdog:key' not in b or f"watchdog:key {_key('', '')}" in b):
            return True  # התראה מלפני מגן הפורמט: שורה פגומה בלי שם/כתובת/מפתח
        # התראה ישנה בלי מפתח: בעלים וקישור קנוני שווה בגוף.
        # תו רוחב-אפס מניטרול @ ישן לא ישבור התאמה.
        urls = re.findall(r'https?://[^\s)]+', re.sub(r'[\u200b-\u200d\ufeff]', '', b))
        return bool(link) and _alert_owner(x) == _owner_key(who) and \
            any(_canon_link(u) == _canon_link(link) for u in urls)
    prior = [x for x in comments[epoch + 1:] if _is_alert(x) and _matches(x)]
    alerts = [x for x in after if _is_alert(x)]
    prior = list({id(x): x for x in prior + alerts}.values())  # התראות ישנות בלי מפתח, אחרי השורה
    bell = bells.get(str(pr['number'])) or {}
    who_matches_bell = bool(bell) and _norm_who(who) == _norm_who(bell.get('who'))
    mention = mention_for(pr['number'], bells) if who_matches_bell else ''
    # דיכוי בוט שבור לפי בעלים באותו PR: אם הערוץ החזיר דרישת התחברות-מחדש
    # אחרי התראה לאותו בעלים (או אחרי השורה הנוכחית) וטרם שוחזר, כל שורה
    # נוספת לאותו בעלים היא דיווח-בלבד, גם בקישור חדש. בעלים אחר לא מדוכא.
    broken = [i for i, x in enumerate(comments) if _is_broken_reply(x)]
    broken_active = False
    if broken:
        b = broken[-1]
        if not any(_is_recovery(x) for x in comments[b + 1:]):
            alerted_same = any(_is_alert(x) and _alert_owner(x) == _owner_key(who)
                               for x in comments[:b])
            alerted_unknown = any(_is_alert(x) and not _alert_owner(x) for x in comments[:b])
            broken_active = b > last_i or alerted_same or (alerted_unknown and who_matches_bell)
    report_only, reason = False, ''
    if bell.get('suspended'):
        # פעמון מושעה שקט לכל שורה, בלי תלות בכתיב הבעלים: עצם התגובה מעירה אותו.
        report_only, reason = True, 'פעמון מושעה ברישום הפעמונים'
    elif broken_active:
        report_only, reason = True, 'ערוץ שבור: בוט החזיר דרישת התחברות-מחדש'
    elif len(prior) >= max_alerts:
        report_only, reason = True, 'כבר הותרע על אותו פריט (בעלים+קישור)'
    if not report_only and prior:
        # מרווח התראה חוזרת מההתראה האחרונה לאותו מפתח, גם אם שורה חדשה נכתבה אחריה.
        times = [parse_time(x.get('created_at')) for x in prior]
        times = [t for t in times if t]
        if times and (now - max(times)).total_seconds() < realert * 60:
            return None
    return {'pr': pr['number'], 'kind': kind, 'comment': c.get('id'), 'since': base.isoformat(),
            'minutes': mins, 'who': who or '(לא נכתב)', 'link': link or '(לא נכתב)',
            'hint': hint, 'alert_no': len(prior) + 1, 'key': key,
            'mention': '' if report_only else mention,
            'report_only': report_only, 'reason': reason}


def alert_body(f, mention=''):
    hint = f" {_sanitize(f['hint'])}." if f.get('hint') else ''
    extra = '' if f['kind'] == 'תקוע' else f" **{f['kind']}:**{hint} המבנה הנכון: `⏳ מחכה ל: <בעלים> | מאז: <שעה ISO עם אזור> | נשאל ב: <כתובת מלאה גלויה>` (לא קישור Markdown)."
    head = f'{mention}\n' if mention else ''
    return (head + f"⏰ **שומר עצירות (ניסיון D-020):** הפריט ב-PR הזה מחכה ל**{_sanitize(f['who'])}** "
            f"מאז {f['since']} ({f['minutes']} דקות), ואין אחריו תגובה. נשאל ב: {_sanitize(f['link'])}.{extra}\n\n"
            f"הבעלים: לכתוב כאן מה הצעד הבא. שורת \"מחכה ל\" חדשה רק אם הבעלים או הקישור השתנו; "
            f"שורה זהה, הערה רגילה או תגובת בוט לא מאפסות את ההתראות, רק שורת ✅ התקדמות: גלויה. התראה {f.get('alert_no', 1)}.\n\n{ALERT_TAG}\n"
            f"<!-- watchdog:key {f.get('key') or _key(f['who'], f['link'])} -->\n"
            f"<!-- watchdog:owner {_owner_key(f['who'])} -->")


def api(path, token, method='GET', data=None):
    req = urllib.request.Request('https://api.github.com/' + path.lstrip('/'), method=method,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                                          'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'crm-watchdog'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b'null')


def paged(path, token):
    out, page = [], 1
    while True:
        sep = '&' if '?' in path else '?'
        got = api(f'{path}{sep}per_page=100&page={page}', token)
        out += got
        if len(got) < 100:
            return out
        page += 1


def main(argv):
    write = '--write' in argv
    token = os.environ.get('GITHUB_TOKEN', '')
    repo = os.environ.get('GITHUB_REPOSITORY', '')
    threshold = int(os.environ.get('THRESHOLD_MIN', '15'))
    realert = int(os.environ.get('REALERT_MIN', '30'))
    max_alerts = int(os.environ.get('MAX_ALERTS', '2'))
    now = datetime.now(timezone.utc)
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    lines = [f'### שומר עצירות – {"כתיבה" if write else "קריאה בלבד"} – {now.isoformat(timespec="seconds")}', '']
    if write:
        until = parse_time(os.environ.get('TRIAL_UNTIL', ''))
        if until is None or now >= until:
            lines.append(f'השומר לא פעיל: TRIAL_UNTIL={os.environ.get("TRIAL_UNTIL", "")!r}. לא נכתב כלום.')
            print('\n'.join(lines))
            if summary:
                open(summary, 'a', encoding='utf-8').write('\n'.join(lines) + '\n')
            return 0
    found = []
    bells = load_bells()
    for pr in paged(f'repos/{repo}/pulls?state=open', token):
        try:
            comments = paged(f'repos/{repo}/issues/{pr["number"]}/comments', token)
            f = check_pr(pr, comments, now, threshold, realert, max_alerts, bells)
        except Exception as e:  # PR אחד פגום לא מפיל את בדיקת כל האחרים
            lines.append(f"- שגיאה בבדיקת #{pr['number']}: {type(e).__name__}: {e}")
            continue
        if f:
            found.append(f)
    lines.append(f'סף: {threshold} דקות. נמצאו: {len(found)}.')
    lines.append('')
    if found:
        lines += ['| PR | מה | מחכה ל | מאז | דקות |', '|---|---|---|---|---|']
        lines += [f"| #{f['pr']} | {_sanitize(f['kind'])} | {_sanitize(f['who'])} | {f['since']} | {f['minutes']} |" for f in found]
    for f in found:
        if f.get('report_only'):
            lines.append(f"- #{f['pr']}: דיווח בלבד, בלי תגובה ובלי צלצול ({f.get('reason')})")
            continue
        if write:
            r = api(f"repos/{repo}/issues/{f['pr']}/comments", token, 'POST', {'body': alert_body(f, f.get('mention', ''))})
            lines.append(f"- נכתבה התראה ב-#{f['pr']}: {r.get('html_url')} ({r.get('created_at')})")
    print('\n'.join(lines))
    print(json.dumps(found, ensure_ascii=False))
    if summary:
        open(summary, 'a', encoding='utf-8').write('\n'.join(lines) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
