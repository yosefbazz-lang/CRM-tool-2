"""שלב 1 בסקירת המבנה (#14 7993505575, תנאי Muse ב-7993985995): מחסום נגד טלאים חדשים.
סופר מדדי מבנה בלי דפדפן, תוך שניות, ומשווה לקו הבסיס ב-tests/structure_baseline.json.
נכשל רק כשמדד עולה. ירידה מודפסת, ומעדכנים את קו הבסיס באותו PR (python tests/structure_guard.py --write).
עלייה מכוונת: מנמקים ב-#14, ומעדכנים את קו הבסיס באותו PR."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'tests', 'structure_baseline.json')
SRC = os.path.join(ROOT, 'src')

INFO = {'css_dup_any_context'}  # למעקב בלבד: כולל הגדרה מחדש בתוך @media, שהיא לרוב עיצוב לטלפון ולא טלאי

NAMES = {
    'js_files_over_30k': 'מספר הקבצים ב-src/js שגדולים מ-30KB – כל פיצול מוריד אחד (שלב 4)',
    'js_max_file_bytes': 'הקובץ הגדול ביותר ב-src/js (בתים, גולמי) – קובץ אחד ענק הוא טלאי על טלאי (שלב 3)',
    'css_dup_selectors': 'בוררים ב-CSS שמוגדרים ביותר מכלל אחד באותו הקשר (אותו קובץ ואותו @media)',
    'css_dup_selectors_3plus': 'מתוכם: בוררים שמוגדרים ב-3 כללים ויותר',
    'css_dup_any_context': 'בוררים ב-CSS שמופיעים ביותר מכלל אחד, כולל בתוך @media (כמו בסקירה; למעקב, לא חוסם)',
    'css_important': 'הגדרות !important ב-CSS',
    'js_escape_places': 'מקומות בקוד שבודקים את המקש Escape',
    'js_keydown_listeners': 'מאזינים ל-keydown',
    'fixmode_bytes': 'גודל הקוד ב-src/js/12-fixmode.js בבתים, בלי הערות, בלי השורות של מספר הגרסה ובלי טבלת מזהי הרכיבים (משתנות בכל גרסה בכוונה)',
    'builtin_prototype_patches': 'שינויים בפונקציות מובנות של הדפדפן (X.prototype.y=)',
}


def split_top(head):
    """מפצל רשימת בוררים לפי פסיק ברמה העליונה בלבד – לא פסיק בתוך סוגריים, כמו :is(a,b) או :not(a,b) (ביקורת GPT, #14 8002562597)"""
    out, depth, cur = [], 0, ''
    for ch in head:
        if ch in '([':
            depth += 1
        elif ch in ')]' and depth:
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    out.append(cur)
    return out


def css_rules(text):
    """מחזיר רשימה של (הקשר, בורר) לכל בורר בכל כלל. הקשר: '' ברמה העליונה, או תנאי ה-@media / @supports."""
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    out = []
    i, n = 0, len(text)
    stack = []  # הקשרים פתוחים
    buf = ''
    while i < n:
        c = text[i]
        if c == '{':
            head = buf.strip(); buf = ''
            if head.startswith('@'):
                stack.append(('at', re.sub(r'\s+', ' ', head)))
            else:
                ctx = ' | '.join(h for k, h in stack if k == 'at')
                if not any(k == 'keyframes' for k, _ in stack):
                    for sel in split_top(head):
                        s = re.sub(r'\s+', ' ', sel.strip())
                        if s:
                            out.append((ctx, s))
                stack.append(('rule', head))
            if head.startswith('@keyframes') or head.startswith('@-webkit-keyframes'):
                stack[-1] = ('keyframes', head)
        elif c == '}':
            if stack:
                stack.pop()
            buf = ''
        elif c == ';' and (not stack or stack[-1][0] != 'rule'):
            buf = ''  # @import וכדומה
        else:
            buf += c
        i += 1
    return out


def measure(src=None):
    src = src or SRC
    m = {}
    dup = dup3 = imp = anyc = 0
    for fn in sorted(os.listdir(src)):
        if not fn.endswith('.css'):
            continue
        t = open(os.path.join(src, fn), encoding='utf-8').read()
        cnt = {}
        for key in css_rules(t):
            cnt[key] = cnt.get(key, 0) + 1
        dup += sum(1 for v in cnt.values() if v >= 2)
        dup3 += sum(1 for v in cnt.values() if v >= 3)
        by = {}
        for (ctx, sel), v in cnt.items():
            by[sel] = by.get(sel, 0) + v
        anyc += sum(1 for v in by.values() if v >= 2)
        imp += len(re.findall(r'!\s*important', re.sub(r'/\*.*?\*/', '', t, flags=re.S)))
    m['css_dup_selectors'] = dup
    m['css_dup_selectors_3plus'] = dup3
    m['css_dup_any_context'] = anyc
    m['css_important'] = imp
    js = ''
    jsdir = os.path.join(src, 'js')
    js_sizes = [os.path.getsize(os.path.join(jsdir, f)) for f in os.listdir(jsdir) if f.endswith('.js')]
    m['js_max_file_bytes'] = max(js_sizes)
    m['js_files_over_30k'] = sum(1 for x in js_sizes if x > 30 * 1024)
    for fn in sorted(os.listdir(jsdir)):
        if fn.endswith('.js'):
            js += open(os.path.join(jsdir, fn), encoding='utf-8').read() + '\n'
    code = re.sub(r'/\*.*?\*/', '', js, flags=re.S)
    m['js_escape_places'] = len(re.findall(r"""['"]Escape['"]|['"]Esc['"]|keyCode\s*={2,3}\s*27""", code))
    m['js_keydown_listeners'] = len(re.findall(r"""addEventListener\(\s*['"]keydown['"]|onkeydown\s*[=:]""", code))
    fx = re.sub(r'/\*.*?\*/', '', open(os.path.join(jsdir, '12-fixmode.js'), encoding='utf-8').read(), flags=re.S)  # הערות לא נספרות
    fx = re.sub(r"\['(?:[^'\\]|\\.)*','[A-Z]{2,4}-\d+','(?:[^'\\]|\\.)*'\],?", '', fx)  # טבלת מזהי הרכיבים
    fx = '\n'.join(l for l in fx.split('\n') if not re.match(r'\s*const (CHANGED|CHANGED_S)\s*=', l) and not re.search(r'\bAPP_(VERSION|SEMVER)\b', l))  # רישום הגרסה ושורות קצרות שמציגות אותה
    m['fixmode_bytes'] = len(fx.encode('utf-8'))
    m['builtin_prototype_patches'] = len(re.findall(r'\b[A-Z]\w*\.prototype\.\w+\s*=(?!=)|\bP\.\w+\s*=\s*function', code))
    return m


def selftest():
    """מבחן שלילי: כל מדד חייב לזהות טלאי שהוסף, ולחזור לעצמו כשמסירים אותו."""
    import shutil, tempfile
    bad = []

    def check(name, cond):
        print(('✓ ' if cond else '✗ ') + name, flush=True)
        if not cond:
            bad.append(name)

    # פיצול בוררים: פסיק בתוך סוגריים אינו מפריד בין בוררים
    check('בורר עם :is(a,b) נשאר בורר אחד', len(split_top(':is(#a,#b) .x')) == 1)
    check('רשימת בוררים מתפצלת', len(split_top('.a, .b')) == 2)

    # אותה בדיקה על עותק של src/: מוסיפים טלאי, מודדים, מסירים, מודדים שוב
    tmp = tempfile.mkdtemp()
    try:
        shutil.copytree(os.path.join(ROOT, 'src'), os.path.join(tmp, 'src'))
        base = measure(os.path.join(tmp, 'src'))
        css = os.path.join(tmp, 'src', 'style-main.css')
        cnt = {}
        for key in css_rules(open(css, encoding='utf-8').read()):  # המדד נספר לכל קובץ בנפרד
            cnt[key] = cnt.get(key, 0) + 1
        first = next(sel for (ctx, sel), v in cnt.items() if ctx == '' and v == 1)  # בורר אמיתי שמופיע פעם אחת
        cases = [
            ('כלל CSS כפול לאותו בורר', f'\n{first}{{outline:0}}\n', 'css_dup_selectors'),
            ('!important חדש', '\n.t-guard-x{color:red !important}\n', 'css_important'),
            ('מקום חדש שבודק Escape', '\nif(k==="Esc"){}\n', 'js_escape_places'),
            ('מאזין keydown חדש', "\ndocument.addEventListener('keydown',()=>{})\n", 'js_keydown_listeners'),
            ('שינוי בפונקציה מובנית', '\nArray.prototype.last=function(){}\n', 'builtin_prototype_patches'),
        ]
        for name, patch, metric in cases:
            target = css if metric.startswith('css') else os.path.join(tmp, 'src', 'js', '01-text.js')
            keep = open(target, encoding='utf-8').read()
            open(target, 'a', encoding='utf-8').write(patch)
            after = measure(os.path.join(tmp, 'src'))
            open(target, 'w', encoding='utf-8').write(keep)
            back = measure(os.path.join(tmp, 'src'))
            check(f'טלאי "{name}" מעלה את {metric}', after[metric] > base[metric])
            check(f'אחרי הסרת "{name}" המדד חוזר', back[metric] == base[metric])
        # גודל 12-fixmode.js: תוספת קוד נספרת, הערה לא
        fx = os.path.join(tmp, 'src', 'js', '12-fixmode.js')
        keep = open(fx, encoding='utf-8').read()
        open(fx, 'a', encoding='utf-8').write('\nconst guardProbe=1;\n')
        grew = measure(os.path.join(tmp, 'src'))['fixmode_bytes'] > base['fixmode_bytes']
        open(fx, 'w', encoding='utf-8').write(keep + '\n/* ' + 'guardProbe ' * 50 + '*/\n')
        comment = measure(os.path.join(tmp, 'src'))['fixmode_bytes'] - base['fixmode_bytes'] <= 2  # רק שברי השורות
        open(fx, 'w', encoding='utf-8').write(keep)
        # js_max_file_bytes: גדילה של הקובץ הגדול מעלה, גדילה של קובץ קטן לא
        big = max((os.path.getsize(os.path.join(tmp, 'src', 'js', f)), f) for f in os.listdir(os.path.join(tmp, 'src', 'js')) if f.endswith('.js'))[1]
        bigp = os.path.join(tmp, 'src', 'js', big)
        bigkeep = open(bigp, encoding='utf-8').read()
        open(bigp, 'a', encoding='utf-8').write('\nconst guardProbeBig=1;\n')
        up_big = measure(os.path.join(tmp, 'src'))['js_max_file_bytes'] > base['js_max_file_bytes']
        open(bigp, 'w', encoding='utf-8').write(bigkeep)
        small = min((os.path.getsize(os.path.join(tmp, 'src', 'js', f)), f) for f in os.listdir(os.path.join(tmp, 'src', 'js')) if f.endswith('.js'))[1]
        sp = os.path.join(tmp, 'src', 'js', small)
        skeep = open(sp, encoding='utf-8').read()
        open(sp, 'a', encoding='utf-8').write('\nconst guardProbeSmall=1;\n')
        up_small = measure(os.path.join(tmp, 'src'))['js_max_file_bytes'] != base['js_max_file_bytes']
        open(sp, 'w', encoding='utf-8').write(skeep)
        check('גדילה של הקובץ הגדול ב-src/js מעלה את js_max_file_bytes', up_big)
        check('גדילה של קובץ קטן אינה משנה את js_max_file_bytes', not up_small)
        # js_files_over_30k: חציית הסף מעלה את הספירה, גדילה מעל הסף לא משנה אותה
        over = [f for f in os.listdir(os.path.join(tmp, 'src', 'js')) if f.endswith('.js') and os.path.getsize(os.path.join(tmp, 'src', 'js', f)) > 30 * 1024]
        before_over = measure(os.path.join(tmp, 'src'))['js_files_over_30k']
        keep2 = {}
        for f in over:
            q = os.path.join(tmp, 'src', 'js', f)
            keep2[q] = open(q, encoding='utf-8').read()
            open(q, 'a', encoding='utf-8').write('\nconst guardProbeOver=1;\n')
        same_over = measure(os.path.join(tmp, 'src'))['js_files_over_30k'] == before_over
        for q, txt in keep2.items():
            open(q, 'w', encoding='utf-8').write(txt)
        just_below = max((os.path.getsize(os.path.join(tmp, 'src', 'js', f)), f) for f in os.listdir(os.path.join(tmp, 'src', 'js')) if f.endswith('.js') and os.path.getsize(os.path.join(tmp, 'src', 'js', f)) <= 30 * 1024)[1]
        jb = os.path.join(tmp, 'src', 'js', just_below)
        keep3 = open(jb, encoding='utf-8').read()
        pad = 30 * 1024 - os.path.getsize(jb) + 1
        open(jb, 'a', encoding='utf-8').write('//' + 'x' * pad + '\n')
        crossed = measure(os.path.join(tmp, 'src'))['js_files_over_30k'] == before_over + 1
        open(jb, 'w', encoding='utf-8').write(keep3)
        back = measure(os.path.join(tmp, 'src'))['js_files_over_30k'] == before_over
        check('גדילה מעל סף 30KB אינה משנה את js_files_over_30k', same_over)
        check('חציית סף 30KB מעלה את js_files_over_30k באחד', crossed)
        check('החזרת הקובץ מחזירה את js_files_over_30k', back)
        check('תוספת קוד ב-12-fixmode.js נספרת', grew)
        check('הערה ארוכה ב-12-fixmode.js אינה נספרת (נוספים רק שברי שורות)', comment)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print('✗ ' + str(len(bad)) + ' בדיקות עצמיות נכשלו' if bad else '✓ כל הבדיקות העצמיות עברו')
    return 1 if bad else 0


def main():
    if '--selftest' in sys.argv:
        return selftest()
    m = measure()
    if '--write' in sys.argv:
        json.dump({'note': 'קו בסיס לשלב 1 בסקירת המבנה. מעדכנים רק באותו PR שבו מדד ירד, או בעלייה מנומקת ב-#14.', 'metrics': m},
                  open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('נכתב קו בסיס:', m); return 0
    base = json.load(open(BASE, encoding='utf-8'))['metrics']
    up = []
    for k, v in m.items():
        b = base.get(k)
        mark = '✓'
        if b is None:
            mark = '✗'; up.append(k)
        elif v > b and k in INFO:
            mark = 'ℹ'
        elif v > b:
            mark = '✗'; up.append(k)
        elif v < b:
            mark = '↓'
        print(f'{mark} {NAMES.get(k, k)}: {v} (קו הבסיס: {b})')
    if up:
        print('✗ מדד עלה. אם העלייה מכוונת: לנמק ב-#14 ולעדכן את קו הבסיס באותו PR (python tests/structure_guard.py --write).')
        return 1
    if any(m[k] < base[k] for k in m):
        print('↓ מדד ירד. מעדכנים את קו הבסיס באותו PR: python tests/structure_guard.py --write')
    return 0


if __name__ == '__main__':
    sys.exit(main())
