"""שומר עצירות (D-020) והפעמון המתזכר (COORD-001): מוצא פריט תקוע ב-PR פתוח, וכותב תגובה ב-PR כדי להעיר את הבעלים.
כשה-PR הוא פעמון של מודל (tools/bells.json) וכתוב שם mention, ההתראה נפתחת בו, כדי להעיר מודל שמתעורר רק מתיוג (OpenHands).

פריט תקוע: בתגובה ב-PR יש שורה במבנה הקבוע
    ⏳ מחכה ל: <בעלים> | מאז: <שעה ISO, למשל 2026-12-21T15:40+02:00> | נשאל ב: <קישור>
והשורה האחרונה כזו ישנה מהסף (THRESHOLD_MIN), ואין אחריה שום תגובה.
גבול מתועד: רק PRs פתוחים. עצירה ב-Issue בלי PR לא מכוסה, כי תגובה ב-Issue לא מעירה שיחה.
תגובה של השומר עצמו לא נחשבת "תגובה אחריה", אבל השומר לא מתריע שוב לפני REALERT_MIN, ולכל היותר MAX_ALERTS פעמים לאותה שורה.

הפעלה:
    python3 tools/watchdog.py --dry-run        # קורא בלבד, כותב דוח. לא כותב שום דבר ב-GitHub
    python3 tools/watchdog.py --write          # כותב תגובה בכל PR תקוע (רק מהריצה המתוזמנת, אחרי מיזוג)
משתנים: GITHUB_TOKEN, GITHUB_REPOSITORY, THRESHOLD_MIN (ברירת מחדל 15), REALERT_MIN (30), MAX_ALERTS (2),
TRIAL_UNTIL (ISO). בלי TRIAL_UNTIL, או אחריו, מצב --write לא עושה כלום: ההפעלה היא שינוי מפורש של השעה, באישור.
רק ספריות של פייתון עצמו. לא מעלה קבצים, לא יוצר תוויות ולא משנה הגדרות. @ רק בראש התראה ב-PR פעמון שיש לו mention ב-tools/bells.json."""
import json, os, re, sys, urllib.request
from datetime import datetime, timezone, timedelta

MARK = re.compile(r'^\s*⏳\s*מחכה ל:\s*(?P<who>[^|\n]+?)\s*\|\s*מאז:\s*(?P<since>[^|\n]+?)\s*\|\s*נשאל ב:\s*(?P<link>\S+)\s*$', re.M)
MARK_LOOSE = re.compile(r'^\s*⏳\s*מחכה ל:', re.M)
ALERT_TAG = '<!-- watchdog:alert -->'
BELLS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bells.json')


def load_bells(path=BELLS_PATH):
    """מספר PR (מחרוזת) -> {'who', 'mention'?}. קובץ חסר או שבור: אין פעמונים, והשומר עובד כמו קודם."""
    try:
        return json.load(open(path, encoding='utf-8')).get('bells', {})
    except (OSError, ValueError):
        return {}


def mention_for(pr_number, bells):
    m = (bells.get(str(pr_number)) or {}).get('mention', '')
    return m if re.fullmatch(r'@[A-Za-z0-9-]+', m or '') else ''


def parse_time(s):
    s = (s or '').strip().replace('Z', '+00:00')
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    if t.tzinfo is None:  # שעה בלי אזור – לא מנחשים
        return None
    return t.astimezone(timezone.utc)


def check_pr(pr, comments, now, threshold, realert, max_alerts):
    """מחזיר None (תקין) או dict עם הממצא. comments: רשימה לפי סדר, כל אחת {created_at, body, id}.
    גם שורה במבנה שגוי, או עם שעה לא תקינה, מתריעה אחרי הסף, לפי שעת התגובה: מי שכתב אותה חושב שהשומר רואה אותה."""
    last_i = None
    for i, c in enumerate(comments):
        b = c.get('body') or ''
        if MARK_LOOSE.search(b) and ALERT_TAG not in b:
            last_i = i
    if last_i is None:
        return None
    c = comments[last_i]
    m = None
    for m in MARK.finditer(c['body']):
        pass
    created = parse_time(c['created_at'])
    who, link, kind, since = '', '', 'תקוע', None
    if not m:
        kind = 'שורה במבנה שגוי'
    else:
        who, link = m['who'], m['link']
        since = parse_time(m['since'])
        if since is None:
            kind = 'שעה לא תקינה בשורה'
    base = since or created
    after = comments[last_i + 1:]
    if any(ALERT_TAG not in (x.get('body') or '') for x in after):
        return None  # מישהו כתב אחרי השורה: לא תקוע
    mins = int((now - base).total_seconds() // 60)
    if mins < threshold:
        return None
    alerts = [x for x in after if ALERT_TAG in (x.get('body') or '')]
    if alerts:
        if len(alerts) >= max_alerts:
            return None
        if (now - parse_time(alerts[-1]['created_at'])).total_seconds() < realert * 60:
            return None
    return {'pr': pr['number'], 'kind': kind, 'comment': c.get('id'), 'since': base.isoformat(),
            'minutes': mins, 'who': who or '(לא נכתב)', 'link': link or '(לא נכתב)', 'alert_no': len(alerts) + 1}


def alert_body(f, mention=''):
    extra = '' if f['kind'] == 'תקוע' else f" **{f['kind']}:** השומר קרא אותה לפי שעת התגובה. המבנה הנכון: `⏳ מחכה ל: <בעלים> | מאז: <שעה ISO עם אזור> | נשאל ב: <קישור>`."
    head = f'{mention}\n' if mention else ''
    return (head + f"⏰ **שומר עצירות (ניסיון D-020):** הפריט ב-PR הזה מחכה ל**{f['who']}** "
            f"מאז {f['since']} ({f['minutes']} דקות), ואין אחריו תגובה. נשאל ב: {f['link']}.{extra}\n\n"
            f"הבעלים: לכתוב כאן מה הצעד הבא, או שורת \"מחכה ל\" חדשה. התראה {f.get('alert_no', 1)}.\n\n{ALERT_TAG}")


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
        comments = paged(f'repos/{repo}/issues/{pr["number"]}/comments', token)
        f = check_pr(pr, comments, now, threshold, realert, max_alerts)
        if f:
            found.append(f)
    lines.append(f'סף: {threshold} דקות. נמצאו: {len(found)}.')
    lines.append('')
    if found:
        lines += ['| PR | מה | מחכה ל | מאז | דקות |', '|---|---|---|---|---|']
        lines += [f"| #{f['pr']} | {f['kind']} | {f['who']} | {f['since']} | {f['minutes']} |" for f in found]
    for f in found:
        if write:
            r = api(f"repos/{repo}/issues/{f['pr']}/comments", token, 'POST', {'body': alert_body(f, mention_for(f['pr'], bells))})
            lines.append(f"- נכתבה התראה ב-#{f['pr']}: {r.get('html_url')} ({r.get('created_at')})")
    print('\n'.join(lines))
    print(json.dumps(found, ensure_ascii=False))
    if summary:
        open(summary, 'a', encoding='utf-8').write('\n'.join(lines) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
