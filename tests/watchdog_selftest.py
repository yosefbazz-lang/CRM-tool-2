"""בדיקה עצמית לשומר העצירות (tools/watchdog.py, D-020). בלי רשת ובלי GitHub.
כולל פריט תקוע מושתל: השומר חייב למצוא אותו, ורק את מה שצריך. הרצה: python3 tests/watchdog_selftest.py"""
import os, sys
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import watchdog as W

NOW = datetime(2026, 12, 21, 14, 0, tzinfo=timezone.utc)
def ago(m): return (NOW - timedelta(minutes=m)).isoformat()
def mark(who, since, link='https://github.com/o/r/pull/1'): return f'נקודת שמירה.\n⏳ מחכה ל: {who} | מאז: {since} | נשאל ב: {link}\n'
def c(m, body, i=0): return {'id': i, 'created_at': ago(m), 'body': body}
ALERT = 'התראה\n' + W.ALERT_TAG

CASES = {
    # מספר PR: (תגובות, מה צריך לצאת: None או סוג הממצא)
    1: ([c(180, mark('Muse', ago(180)))], 'תקוע'),                                   # הפריט המושתל
    2: ([c(10, mark('Muse', ago(10)))], None),                                       # טרי
    3: ([c(180, mark('Muse', ago(180))), c(100, 'עניתי, ממשיך')], None),             # נענה
    4: ([c(180, mark('Muse', ago(180))), c(30, ALERT)], None),                       # התראה לפני 30 דקות
    5: ([c(300, mark('Muse', ago(300))), c(180, ALERT)], 'תקוע'),                    # התראה שנייה אחרי 3 שעות
    6: ([c(400, mark('Muse', ago(400))), c(300, ALERT), c(150, ALERT)], None),        # כבר שתי התראות
    7: ([c(120, '⏳ מחכה ל: Muse, מאז אתמול')], 'שורה במבנה שגוי'),
    8: ([c(120, mark('Muse', 'אתמול'))], 'שעה לא תקינה בשורה'),
    9: ([c(500, 'סתם תגובה')], None),
    10: ([c(500, mark('Muse', ago(500))), c(15, mark('היזם', ago(15)))], None),       # השורה האחרונה טרייה
    11: ([c(120, mark('Muse', '2026-12-21T10:00'))], 'שעה לא תקינה בשורה'),          # שעה בלי אזור
    12: ([c(70, mark('Muse', '2026-12-21T14:50+02:00'))], 'תקוע'),                    # אזור ישראל: 70 דקות
}

bad = []
for n, (cm, want) in CASES.items():
    f = W.check_pr({'number': n}, cm, NOW, 60, 120, 2)
    got = f['kind'] if f else None
    if got != want:
        bad.append(f'PR {n}: צפוי {want}, התקבל {got} ({f})')
    if n == 5 and f and f.get('alert_no') != 2:
        bad.append(f'PR 5: צפויה התראה מספר 2, התקבל {f.get("alert_no")}')
    if n == 12 and f and f['minutes'] != 70:
        bad.append(f'PR 12: צפוי 70 דקות, התקבל {f["minutes"]}')

# הספים של הניסיון (פסק Muse, #34 7913948732): 15 דקות, התראה חוזרת 30
T = lambda cm: W.check_pr({'number': 0}, cm, NOW, 15, 30, 2)
for name, cm, want in [
    ('מושתל, 20 דקות', [c(20, mark('Muse', ago(20)))], 'תקוע'),
    ('טרי, 10 דקות', [c(10, mark('Muse', ago(10)))], None),
    ('התראה לפני 20 דקות', [c(60, mark('Muse', ago(60))), c(20, ALERT)], None),
    ('התראה לפני 40 דקות', [c(90, mark('Muse', ago(90))), c(40, ALERT)], 'תקוע'),
    ('מבנה שגוי, 20 דקות', [c(20, '⏳ מחכה ל: Muse')], 'שורה במבנה שגוי'),
]:
    f = T(cm); got = f['kind'] if f else None
    if got != want: bad.append(f'סף 15: {name}: צפוי {want}, התקבל {got}')
# ברירת המחדל של הסקריפט היא הספים של הניסיון
import inspect
src = inspect.getsource(W.main)
if "'THRESHOLD_MIN', '15'" not in src or "'REALERT_MIN', '30'" not in src: bad.append('ברירת המחדל איננה 15/30')
# התראה על מבנה שגוי אומרת שהמבנה שגוי ונותנת את המבנה הנכון
fb = W.check_pr({'number': 7}, CASES[7][0], NOW, 60, 120, 2)
bb = W.alert_body(fb)
if 'מבנה שגוי' not in bb or '⏳ מחכה ל: <בעלים> | מאז:' not in bb: bad.append('התראה על מבנה שגוי בלי המבנה הנכון')

# ההתראה עצמה: בלי @ (לא מזכירה אף אחד), עם התג, ועם הבעלים והקישור
f = W.check_pr({'number': 1}, CASES[1][0], NOW, 60, 120, 2)
body = W.alert_body(f)
if '@' in body: bad.append('ההתראה מכילה @')
if W.ALERT_TAG not in body: bad.append('ההתראה בלי התג שלה')
if 'Muse' not in body or 'https://github.com/o/r/pull/1' not in body: bad.append('ההתראה בלי הבעלים או הקישור')
# התראה של השומר לא נחשבת "שורת מחכה" חדשה, גם כשהיא מצטטת את המבנה
if W.check_pr({'number': 1}, CASES[1][0] + [c(0, W.alert_body(dict(f, kind='שורה במבנה שגוי')))], NOW, 60, 120, 2) is not None:
    bad.append('התראה טרייה של השומר גרמה להתראה נוספת')

# הפעמון המתזכר (COORD-001): @ רק בראש התראה ב-PR פעמון שיש לו mention, ורק מהצורה @שם
BELLS = {'167': {'who': 'OpenHands', 'mention': '@openhands'}, '166': {'who': 'Delta'}, '9': {'who': 'X', 'mention': '@a b\n@evil'}}
if W.mention_for(167, BELLS) != '@openhands': bad.append('פעמון OpenHands בלי @openhands')
if W.mention_for(166, BELLS) != '': bad.append('פעמון בלי mention קיבל @')
if W.mention_for(1, BELLS) != '': bad.append('PR שאינו פעמון קיבל @')
if W.mention_for(9, BELLS) != '': bad.append('mention לא תקין עבר')
mb = W.alert_body(f, W.mention_for(167, BELLS))
if not mb.startswith('@openhands\n') or mb.count('@') != 1 or W.ALERT_TAG not in mb: bad.append('התראה בפעמון OpenHands לא נפתחת ב-@openhands בלבד')
if W.check_pr({'number': 167}, CASES[1][0] + [c(0, mb)], NOW, 60, 120, 2) is not None: bad.append('התראה עם @ גרמה להתראה נוספת')
real = W.load_bells()
if W.mention_for(167, real) != '@openhands' or any(W.mention_for(n, real) for n in (165, 166, 168)): bad.append('tools/bells.json: רק פעמון OpenHands (167) מתייג')
if W.load_bells('/nonexistent/bells.json') != {}: bad.append('קובץ פעמונים חסר לא מחזיר ריק')

# מצב כתיבה בלי TRIAL_UNTIL, או אחריו: לא פונה ל-GitHub בכלל
def no_net(*a, **k): raise AssertionError('פנייה ל-GitHub במצב לא פעיל')
W.api = no_net
for until in ('', '2020-01-01T00:00:00+00:00', 'לא תאריך'):
    os.environ['TRIAL_UNTIL'] = until
    os.environ.pop('GITHUB_STEP_SUMMARY', None)
    try:
        if W.main(['--write']) != 0: bad.append(f'TRIAL_UNTIL={until!r}: קוד יציאה לא 0')
    except AssertionError as e:
        bad.append(f'TRIAL_UNTIL={until!r}: {e}')

if bad:
    print('השומר נכשל בבדיקה העצמית:'); [print(' -', b) for b in bad]; sys.exit(1)
print(f'✓ השומר: {len(CASES)} מקרים ועוד 5 בספים של הניסיון הראשון (15/30; הריצה המתוזמנת היום 20/20 לפי watchdog.yml), כולל הפריט המושתל (PR 1), התראה חוזרת, מבנה שגוי, מצב לא פעיל ופעמוני המודלים')
