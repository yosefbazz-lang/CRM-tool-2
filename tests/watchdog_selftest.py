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
    6: ([c(400, mark('Muse', ago(400))), c(300, ALERT), c(150, ALERT)], 'תקוע'),      # שתי התראות: דיווח בלבד, בלי תגובה (נבדק למטה)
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

# אנטי-לולאה: בוט התחברות-מחדש, שורה כפולה, בעלים שגוי/מושעה, אזכור מוברח, תג מזויף, גדר קוד
BELLS2 = {'165': {'who': 'Gamma'}, '166': {'who': 'Delta', 'suspended': True},
          '167': {'who': 'OpenHands', 'mention': '@openhands'}}
def cu(m, body, login, i=0):
    d = c(m, body, i); d['user'] = {'login': login}; return d
BOT = '@yosefbazz-lang please re-login into OpenHands Cloud before starting a job.'
def A(cm, pr=167): return W.check_pr({'number': pr}, cm, NOW, 20, 20, 2, BELLS2)
# חיובי: צלצול ראשון ל-OpenHands בפעמון שלו עדיין קורה, עם אזכור אחד בלבד
f = A([c(60, mark('OpenHands', ago(60)))])
if not f or f['report_only'] or f['mention'] != '@openhands': bad.append(f'אנטי-לולאה: צלצול ראשון נשבר {f}')
# בוט התחברות-מחדש אחרי השורה: דיווח בלבד, בלי אזכור, לא "נענה"
f = A([c(60, mark('OpenHands', ago(60))), cu(59, BOT, 'openhands-ai[bot]')])
if not f or not f['report_only'] or f['mention']: bad.append(f'אנטי-לולאה: בוט שבור לא דיווח-בלבד {f}')
# שורת המתנה זהה חדשה אחרי בוט שבור + התראה קודמת: לא מאפסת, דיווח בלבד
alert1 = W.alert_body({'kind': 'תקוע', 'who': 'OpenHands', 'since': ago(180), 'minutes': 21,
                       'link': 'https://github.com/o/r/pull/1', 'alert_no': 1,
                       'key': W._key('OpenHands', 'https://github.com/o/r/pull/1')}, '@openhands')
f = A([c(180, mark('OpenHands', ago(180))), cu(159, alert1, 'github-actions[bot]'),
       cu(158, BOT, 'openhands-ai[bot]'), c(21, mark('OpenHands', ago(21)))])
if not f or not f['report_only'] or f['mention']: bad.append(f'אנטי-לולאה: שורה כפולה איפסה {f}')
# קישור חדש לאותו בעלים אחרי בוט שבור: הדיכוי לפי בעלים, לא לפי פריט — דיווח בלבד
f = A([c(180, mark('OpenHands', ago(180))), cu(159, alert1, 'github-actions[bot]'),
       cu(158, BOT, 'openhands-ai[bot]'), c(21, mark('OpenHands', ago(21), 'https://github.com/o/r/pull/2'))])
if not f or not f['report_only'] or f['mention']: bad.append(f'אנטי-לולאה: קישור חדש עקף דיכוי בעלים {f}')
# אחרי שחזור ערוץ (תגובת בוט תקינה) פריט חדש מצלצל שוב
f = A([c(180, mark('OpenHands', ago(180))), cu(159, alert1, 'github-actions[bot]'),
       cu(158, BOT, 'openhands-ai[bot]'), cu(100, 'job started', 'openhands-ai[bot]'),
       c(21, mark('OpenHands', ago(21), 'https://github.com/o/r/pull/2'))])
if not f or f['report_only'] or f['mention'] != '@openhands': bad.append(f'אנטי-לולאה: אחרי שחזור לא צלצל {f}')
# בעלים שגוי בפעמון OpenHands: מתריע בלי אזכור. בעלים מושעה בפעמון שלו: דיווח בלבד
f = A([c(60, mark('Gamma', ago(60)))])
if not f or f['report_only'] or f['mention']: bad.append(f'אנטי-לולאה: בעלים שגוי קיבל אזכור {f}')
f = A([c(60, mark('Delta', ago(60)))], pr=166)
if not f or not f['report_only']: bad.append(f'אנטי-לולאה: מושעה לא דיווח-בלבד {f}')
# אזכור מוברח בשדה הבעלים/קישור לא נכנס לגוף ההתראה
f = A([c(60, mark('@openhands', ago(60)))], pr=200)
if not f or '@openhands' in W.alert_body(f, f['mention']): bad.append('אנטי-לולאה: אזכור מוברח בגוף')
# תג התראה מצוטט בידי אדם הוא תגובה רגילה ומבטל; שורת דוגמה בגדר קוד לא מתריעה
if A([c(60, mark('Gamma', ago(60))), cu(59, 'מצטט ' + W.ALERT_TAG, 'yosefbazz-lang')], pr=165) is not None:
    bad.append('אנטי-לולאה: תג מזויף לא ביטל')
if A([c(60, '```\n' + mark('Gamma', ago(60)) + '\n```')], pr=165) is not None:
    bad.append('אנטי-לולאה: דוגמה בגדר קוד התריעה')
# שעה עתידית: מתריעה לפי שעת התגובה, לא מושתקת
f = A([c(60, mark('Gamma', ago(-60)))], pr=165)
if not f or f['kind'] != 'שעה עתידית בשורה': bad.append(f'אנטי-לולאה: שעה עתידית {f}')
# מקרה 6 הישן: שתי התראות קודמות = דיווח בלבד
f = W.check_pr({'number': 6}, CASES[6][0], NOW, 60, 120, 2)
if not f or not f['report_only']: bad.append(f'אנטי-לולאה: מקרה 6 לא דיווח-בלבד {f}')


# תיקוני חוות דעת שנייה (09:43): קנוניזציה, דיכוי לפי בעלים, אי-איפוס מהערת חולין,
# פעמון מושעה שקט לכל שורה, מרווח מהתראה אחרונה, ניטרול שדות חופשיים
L1 = 'https://github.com/o/r/pull/1'
def alertn(n, who='OpenHands', link=L1):
    return W.alert_body({'kind': 'תקוע', 'who': who, 'since': ago(300), 'minutes': 21,
                         'link': link, 'alert_no': n, 'key': W._key(who, link)},
                        '@openhands' if who == 'OpenHands' else '')
base2 = [c(300, mark('OpenHands', ago(300))), cu(279, alertn(1), 'github-actions[bot]'),
         cu(258, alertn(2), 'github-actions[bot]'), cu(257, BOT, 'openhands-ai[bot]')]
for mut in (L1 + '/', L1 + '#issuecomment-1', L1 + '?x=1', 'https://github.com/o/r/pull/01',
            L1.replace('https://', 'http://'), L1 + '/files', 'https://www.github.com/O/R/pull/1'):
    f = A(base2 + [c(21, mark('OpenHands', ago(21), mut))])
    if not f or not f['report_only'] or f['mention']: bad.append(f'קנוניזציה: {mut} צלצל שוב {f}')
    if W._key('OpenHands', mut) != W._key('OpenHands', L1): bad.append(f'קנוניזציה: מפתח שונה ל-{mut}')
for note in ('עדיין מחכה, בודק שוב', 'מצטט ' + W.ALERT_TAG, 'ממשיך לחכות'):
    f = A(base2 + [cu(100, note, 'yosefbazz-lang'), c(21, mark('OpenHands', ago(21)))])
    if not f or not f['report_only'] or f['mention']: bad.append(f'הערת חולין איפסה: {note!r} {f}')
# שורת התקדמות מאפסת תקרה אבל לא דיכוי בוט שבור; שחזור ערוץ מבטל את שניהם
f = A(base2 + [c(100, '✅ התקדמות: נבדק'), c(21, mark('OpenHands', ago(21)))])
if not f or not f['report_only']: bad.append(f'התקדמות ביטלה דיכוי בוט שבור {f}')
cap2 = [c(300, mark('Gamma', ago(300))), cu(279, alertn(1, 'Gamma'), 'github-actions[bot]'),
        cu(258, alertn(2, 'Gamma'), 'github-actions[bot]')]
f = A(cap2 + [c(21, mark('Gamma', ago(21)))], pr=165)
if not f or not f['report_only']: bad.append(f'תקרה בלי בוט שבור לא דיווח-בלבד {f}')
f = A(cap2 + [cu(100, 'הערת חולין', 'yosefbazz-lang'), c(21, mark('Gamma', ago(21)))], pr=165)
if not f or not f['report_only']: bad.append(f'הערת חולין איפסה תקרה {f}')
f = A(cap2 + [c(100, '✅ התקדמות: הבעלים ענה'), c(21, mark('Gamma', ago(21)))], pr=165)
if not f or f['report_only'] or f['alert_no'] != 1: bad.append(f'התקדמות מפורשת לא איפסה תקרה {f}')
# בעלים אחר באותו PR לא מדוכא מהבוט השבור של OpenHands
f = A(base2 + [c(21, mark('Gamma', ago(21), 'https://github.com/o/r/pull/9'))])
if not f or f['report_only'] or f['mention']: bad.append(f'דיכוי בוט שבור חל על בעלים אחר {f}')
# פעמון מושעה שקט לכל שורה, בכל כתיב בעלים; ב-PR עבודה עדיין מתריע בלי אזכור
for who in ('Delta', 'Delta.', 'Delta (Omega)', '@Delta', 'DELTA', 'Gamma'):
    f = A([c(60, mark(who, ago(60)))], pr=166)
    if not f or not f['report_only'] or f['mention']: bad.append(f'פעמון מושעה לא שקט ל-{who!r} {f}')
f = A([c(60, mark('Delta', ago(60)))], pr=200)
if not f or f['report_only'] or f['mention']: bad.append(f'Delta ב-PR עבודה לא התריע {f}')
# מרווח חוזרת מההתראה האחרונה למפתח, גם כששורה כפולה נכתבה אחריה
if A([c(300, mark('OpenHands', ago(300))), cu(1, alertn(1), 'github-actions[bot]'),
      c(0, mark('OpenHands', ago(300)))]) is not None:
    bad.append('שורה כפולה דקה אחרי התראה עקפה מרווח חוזרת')
f = A([c(300, mark('OpenHands', ago(300))), cu(21, alertn(1), 'github-actions[bot]'),
       c(0, mark('OpenHands', ago(300)))])
if not f or f['report_only'] or f['alert_no'] != 2 or f['mention'] != '@openhands':
    bad.append(f'התראה שנייה בלי בוט שבור נשברה {f}')
# ניטרול מלא: מפתח/תג מזויפים, הערת HTML, אזכור ו-| בשדות חופשיים לא עוברים לגוף/לטבלה
f = A([c(60, mark('OpenHands <!-- watchdog:key deadbeef0000 --> @openhands', ago(60)))], pr=200)
body = W.alert_body(f, f['mention']) if f else ''
body2 = W.alert_body({'kind': 'תקוע', 'who': 'x | ' + W.ALERT_TAG, 'since': ago(60), 'minutes': 60,
                      'link': L1, 'alert_no': 1, 'key': W._key('x', L1)})
if 'watchdog:key deadbeef0000' in body or body.count('watchdog:key') != 1: bad.append('מפתח מזויף בגוף ההתראה')
if body.count(W.ALERT_TAG) != 1 or body2.count(W.ALERT_TAG) != 1 or '@openhands' in body: bad.append('תג/אזכור מזויף בגוף ההתראה')
if W._sanitize('a|b@c') != 'a\\|b@\u200bc': bad.append('ניטרול טבלה/אזכור נשבר')
# ניסוחי בוט שבור נוספים, כולל תו רוחב-אפס בתוך המילה
for txt in ('please log in again', 'authentication expired, reconnect', 're\u200b-login please'):
    f = A([c(60, mark('OpenHands', ago(60))), cu(59, txt, 'openhands-ai[bot]')])
    if not f or not f['report_only'] or f['mention']: bad.append(f'בוט שבור לא זוהה: {txt!r} {f}')
# דוגמה בגדר ~~~ שקטה כמו גדר ```
if A([c(60, '~~~\n' + mark('Gamma', ago(60)) + '\n~~~')], pr=165) is not None:
    bad.append('דוגמה בגדר ~~~ התריעה')


# תיקוני סבב 2 (חוות דעת שנייה 09:58): שחזור אינו מאפס תקרה, לקסיקון בוט שבור
# מורחב, צורות קישור נוספות, רישום/קישור פגומים, התקדמות מוסתרת, sanitize, כינויים
capO = [c(300, mark('OpenHands', ago(300))), cu(279, alertn(1), 'github-actions[bot]'),
        cu(258, alertn(2), 'github-actions[bot]')]
# מחזור חוזר {בוט שגיאה, שורה זהה} אחרי תקרה: דיווח-בלבד בכל מחזור, בלי אזכור
cm = list(capO)
for cycle in range(4):
    cm += [cu(200 - cycle * 40, 'job failed: session expired', 'openhands-ai[bot]'),
           c(190 - cycle * 40, mark('OpenHands', ago(21)))]
    f = A(cm)
    if not f or not f['report_only'] or f['mention']: bad.append(f'מחזור בוט-שגיאה {cycle} צלצל {f}')
# תגובת בוט לא-קשורה אינה מאפסת תקרה: לא בפעמון Gamma ולא לאותו פריט OpenHands
for txt in ('job started', '👀', 'job failed: timeout'):
    f = A(cap2 + [cu(100, txt, 'openhands-ai[bot]'), c(21, mark('Gamma', ago(21)))], pr=165)
    if not f or not f['report_only']: bad.append(f'תגובת בוט {txt!r} איפסה תקרה Gamma {f}')
    f = A(capO + [cu(100, txt, 'openhands-ai[bot]'), c(21, mark('OpenHands', ago(21)))])
    if not f or not f['report_only'] or f['mention']: bad.append(f'תגובת בוט {txt!r} איפסה תקרה {f}')
# שחזור אחרי שבירה מבטל דיכוי אך לא תקרה: פריט חדש מצלצל, אותו פריט לא
f = A(capO + [cu(200, BOT, 'openhands-ai[bot]'), cu(190, 'job started', 'openhands-ai[bot]'),
              c(21, mark('OpenHands', ago(21)))])
if not f or not f['report_only'] or f['mention']: bad.append(f'שחזור איפס תקרה לאותו פריט {f}')
# כל ניסוח בוט שבור חדש: דיווח-בלבד, בלי אזכור (גם אחרי השורה בלי התראה קודמת)
for txt in ('please sign in again', 'please log-in again', 'login required', 'sign-in required',
            'session expired', 'your session has expired, sign in', 'auth token expired',
            '401 unauthorized', 'please connect your account', 'התחבר מחדש בבקשה'):
    f = A([c(60, mark('OpenHands', ago(60))), cu(59, txt, 'openhands-ai[bot]')])
    if not f or not f['report_only'] or f['mention']: bad.append(f'בוט שבור סבב2 לא זוהה: {txt!r} {f}')
# חמש צורות הקישור מסעיף 2 אחרי תקרה Gamma: דיווח-בלבד ומפתח זהה
for mut in ('https://github.com/o/r/issues/1', 'https://github.com./o/r/pull/1',
            'https://api.github.com/repos/o/r/pulls/1', 'https://api.github.com/repos/o/r/issues/1',
            '**' + L1 + '**', '(' + L1 + ')', '<' + L1 + '>', '[פריט](' + L1 + ')',
            '/o/r/pull/1', '/o/r/issues/1', 'o/r/pull/1'):
    f = A(cap2 + [c(21, mark('Gamma', ago(21), mut))], pr=165)
    if not f or not f['report_only']: bad.append(f'צורת קישור סבב2 צלצלה: {mut} {f}')
    if W._key('Gamma', mut) != W._key('Gamma', L1): bad.append(f'צורת קישור סבב2 מפתח שונה: {mut}')
# כינויי בעלים וכתיבים: אותו בעלים לתקרה ולדיכוי, עם התאמת פעמון
capC = [c(300, mark('Claude', ago(300))), cu(279, alertn(1, 'Claude'), 'github-actions[bot]'),
        cu(258, alertn(2, 'Claude'), 'github-actions[bot]')]
for who in ('Claude Code', 'Ｃｌａｕｄｅ', 'Cláude'):
    f = W.check_pr({'number': 168}, capC + [c(21, mark(who, ago(21)))], NOW, 20, 20, 2,
                   {'168': {'who': 'Claude'}})
    if not f or not f['report_only']: bad.append(f'כינוי בעלים עקף תקרה: {who!r} {f}')
for who in ('OpenHands Cloud', 'OpenHands AI', 'ＯｐｅｎＨａｎｄｓ'):
    f = A(base2 + [c(21, mark(who, ago(21), 'https://github.com/o/r/pull/7'))])
    if not f or not f['report_only'] or f['mention']: bad.append(f'כינוי בעלים עקף דיכוי: {who!r} {f}')
    if W._norm_who(who) != 'openhands': bad.append(f'נרמול כינוי נשבר: {who!r}')
# התקדמות מוסתרת אינה מאפסת תקרה; גלויה כן (נבדק למעלה)
for txt in ('<!--\n✅ התקדמות: בהערת HTML\n-->', '    ✅ התקדמות: בלוק מוזח',
            '\t✅ התקדמות: טאב', '<details>\n✅ התקדמות: מקופל\n</details>'):
    f = A(cap2 + [c(100, txt), c(21, mark('Gamma', ago(21)))], pr=165)
    if not f or not f['report_only']: bad.append(f'התקדמות מוסתרת איפסה: {txt[:24]!r} {f}')
# bells.json תקין-JSON אך שגוי-צורה: בלי קריסה, מחזיר ריק/נקי
import json as _json, tempfile as _tf
for payload, want in [('[]', {}), ('{"bells": [1]}', {}), ('{"bells": "x"}', {}),
                      ('{"bells": {"166": "Delta"}}', {}),
                      ('{"bells": {"166": {"who": 5, "suspended": true}}}', {}),
                      ('{"bells": {"167": {"who": "OpenHands", "mention": 5}}}',
                       {'167': {'who': 'OpenHands'}}),
                      ('{"bells": {"166": {"who": "Delta", "suspended": true}}}',
                       {'166': {'who': 'Delta', 'suspended': True}})]:
    with _tf.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as fh:
        fh.write(payload); _p = fh.name
    try:
        if W.load_bells(_p) != want: bad.append(f'load_bells צורה שגויה: {payload} -> {W.load_bells(_p)}')
    finally:
        os.unlink(_p)
# רישום פגום שמועבר ישירות ל-check_pr/mention_for גם לא מפיל
for bells_bad in ([1, 2], 'x', {'166': 'Delta'}, {'166': {'who': 5, 'suspended': True}},
                  {'167': {'who': 'OpenHands', 'mention': 5}}):
    try:
        f = W.check_pr({'number': 166}, [c(60, mark('Delta', ago(60)))], NOW, 20, 20, 2, bells_bad)
        W.mention_for(167, bells_bad)
    except Exception as e:
        bad.append(f'רישום פגום הפיל בדיקה: {bells_bad!r} {e}')
# קישור IPv6 פגום: בלי חריגה, צורה יציבה, והממצא עדיין יוצא
try:
    if W._canon_link('https://[::1/pull/1') != W._canon_link('https://[::1/pull/1'):
        bad.append('קישור IPv6 פגום לא יציב')
    f = A([c(60, mark('Gamma', ago(60), 'https://[::1/pull/1'))], pr=165)
    if not f: bad.append('קישור IPv6 פגום השתיק ממצא')
except Exception as e:
    bad.append(f'קישור IPv6 פגום זרק: {e}')
# קיצור #N: פריטים שונים לא חולקים מפתח
if W._canon_link('#1') == W._canon_link('#2'): bad.append('קיצור #N חולק מפתח')
# sanitize סבב 2: markdown/ישות/bidi/ESC לא עוברים כמות שהם; אורך מקוצץ
for who in ('![x](https://evil.example/t.png)', '[לחץ](https://evil.example)',
            '&#64;openhands', 'Gamma\u202eEVIL', 'Gamma\x1b[31mRED', '**Gamma**'):
    s = W._sanitize(who)
    if who in s or '\x1b' in s or '\u202e' in s: bad.append(f'sanitize סבב2 עבר כמות שהוא: {who!r} -> {s!r}')
if len(W._sanitize('G' * 65000)) > 310: bad.append('sanitize לא מקצץ בעלים ארוך')
f = A([c(60, mark('G' * 65000, ago(60)))], pr=165)
if not f or len(W.alert_body(f)) > 2000: bad.append('גוף התראה ארוך מדי מבעלים ארוך')
# שורת המתנה מבוט אינה מצלצלת לעצמה
if A([cu(60, mark('OpenHands', ago(60)), 'openhands-ai[bot]')]) is not None:
    bad.append('שורת המתנה מבוט צלצלה')
if A([cu(60, mark('Gamma', ago(60)), 'github-actions[bot]')], pr=165) is not None:
    bad.append('שורת המתנה מבוט פעולות צלצלה')
# בקרות חיוביות סבב 2: צלצול ראשון ושני תקינים עדיין קורים
f = A([c(60, mark('Gamma', ago(60)))], pr=165)
if not f or f['report_only']: bad.append(f'צלצול ראשון Gamma נשבר סבב2 {f}')


# שורת המתנה פגומה: חילוץ בעלים/כתובת בלי להחליש התראה (PR193/PR194, 29/12/2026)
REAL193 = '_ההודעה נכתבה על ידי סוכן AI (OpenHands) בשם יוסי._\n\n⏳ מחכה ל: מבקר | מאז: 2026-12-29T19:18:51Z | נשאל ב: [PR #193](https://github.com/yosefbazz-lang/CRM-tool-2/pull/193)\n\nCI על ה-head הנוכחי: ירוק.'
REAL194 = REAL193.replace('#193', '#194').replace('/193)', '/194)')
for pr, line, url in [(193, REAL193, 'https://github.com/yosefbazz-lang/CRM-tool-2/pull/193'),
                      (194, REAL194, 'https://github.com/yosefbazz-lang/CRM-tool-2/pull/194')]:
    f = W.check_pr({'number': pr}, [c(30, line)], NOW, 20, 20, 2)
    if not f or f['kind'] != 'שורה במבנה שגוי' or f['who'] != 'מבקר' or f['link'] != url or f['minutes'] != 30:
        bad.append(f'PR{pr} קישור Markdown: צפוי מבנה שגוי עם מבקר וכתובת, התקבל {f}')
    b = W.alert_body(f) if f else ''
    if '(לא נכתב)' in b or 'מבקר' not in b or url not in b or 'Markdown' not in b:
        bad.append(f'PR{pr}: התראה על שורה פגומה בלי שם/כתובת/הסבר')
    if W.check_pr({'number': pr}, [c(19, line)], NOW, 20, 20, 2) is not None:
        bad.append(f'PR{pr}: שורה פגומה טרייה התריעה לפני הסף')
    capped = [c(90, line), c(60, ALERT), c(30, ALERT)]
    fc = W.check_pr({'number': pr}, capped, NOW, 20, 20, 2)
    if not fc or not fc['report_only'] or fc['mention']:
        bad.append(f'PR{pr}: שורה פגומה עקפה את תקרת 2 ההתראות {fc}')
# שליליים: חילוץ לא מזריק אזכור, לא ממציא בעלים/כתובת, ולא הופך פגום לתקין
NEG = [
    ('טקסט קישור עם אזכור', '⏳ מחכה ל: מבקר | מאז: ' + ago(60) + ' | נשאל ב: [@openhands](https://github.com/o/r/pull/1)', 'מבקר', 'https://github.com/o/r/pull/1'),
    ('בעלים עם @', '⏳ מחכה ל: @openhands | מאז: ' + ago(60) + ' | נשאל ב: [x](https://github.com/o/r/pull/1)', '@\u200bopenhands', 'https://github.com/o/r/pull/1'),
    ('בלי קישור', '⏳ מחכה ל: Claude | מאז: ' + ago(60), 'Claude', '(לא נכתב)'),
    ('בלי בעלים', '⏳ מחכה ל: | מאז: ' + ago(60) + ' | נשאל ב: [x](https://github.com/o/r/pull/1)', '(לא נכתב)', 'https://github.com/o/r/pull/1'),
    ('מציין מקום', '⏳ מחכה ל: <בעלים> | מאז: ' + ago(60) + ' | נשאל ב: [x](https://github.com/o/r/pull/1)', '(לא נכתב)', 'https://github.com/o/r/pull/1'),
    ('קישור לא http', '⏳ מחכה ל: Claude | מאז: ' + ago(60) + ' | נשאל ב: [x](javascript:alert)', 'Claude', '(לא נכתב)'),
    ('סוגריים משולשים', '⏳ מחכה ל: Claude | מאז: ' + ago(60) + ' | נשאל ב: <https://github.com/o/r/pull/1>', 'Claude', 'https://github.com/o/r/pull/1'),
    ('טקסט אחרי כתובת', '⏳ מחכה ל: Claude | מאז: ' + ago(60) + ' | נשאל ב: https://github.com/o/r/pull/1 בבקשה', 'Claude', 'https://github.com/o/r/pull/1'),
]
for name, line, who, link in NEG:
    f = W.check_pr({'number': 1}, [c(60, line)], NOW, 20, 20, 2)
    if not f or f['kind'] != 'שורה במבנה שגוי' or f['who'] != who or f['link'] != link:
        bad.append(f'חילוץ {name}: צפוי {who}/{link}, התקבל {f}')
    if f and '@openhands' in W.alert_body(f):
        bad.append(f'חילוץ {name}: אזכור מוברח הגיע להתראה')
# כתובת גלויה תקינה נשארת 'תקוע' בלי רמז תיקון
f = W.check_pr({'number': 1}, [c(60, mark('Claude', ago(60)))], NOW, 20, 20, 2)
if not f or f['kind'] != 'תקוע' or f.get('hint'):
    bad.append(f'שורה תקינה השתנתה: {f}')

# אינטגרציה אנטי-לולאה + מגן פורמט: שורה פגומה ושורה תקינה לאותו פריט הן אותו מפתח,
# והחילוץ אינו עוקף תקרה/דיכוי/השעיה ואינו מאבד אזכור או מזריק אותו
MD1 = '[PR #1](' + L1 + ')'
# תקרה חוצת-צורה, שני הכיוונים: פגומה אחרי התראות על תקינה, ותקינה אחרי התראות על פגומה
cap_md = [c(300, mark('מבקר', ago(300))), cu(279, alertn(1, 'מבקר'), 'github-actions[bot]'),
          cu(258, alertn(2, 'מבקר'), 'github-actions[bot]')]
f = A(cap_md + [c(21, mark('מבקר', ago(21), MD1))], pr=193)
if not f or not f['report_only'] or f['mention'] or f['kind'] != 'שורה במבנה שגוי' or f['who'] != 'מבקר':
    bad.append(f'אינטגרציה: שורה פגומה עקפה תקרה של שורה תקינה {f}')
f = A(cap_md + [c(21, mark('מבקר', ago(21)))], pr=193)
if not f or not f['report_only'] or f['mention']:
    bad.append(f'אינטגרציה: תקרה חוצת-צורה נשברה {f}')
# הערת חולין אינה מאפסת תקרה גם כשהשורה החדשה פגומה
f = A(cap_md + [cu(100, 'עדיין מחכה', 'yosefbazz-lang'), c(21, mark('מבקר', ago(21), MD1))], pr=193)
if not f or not f['report_only']: bad.append(f'אינטגרציה: הערת חולין איפסה תקרה לשורה פגומה {f}')
# שורת התקדמות מאפסת תקרה גם לשורה פגומה
f = A(cap_md + [c(100, '✅ התקדמות: הבעלים ענה'), c(21, mark('מבקר', ago(21), MD1))], pr=193)
if not f or f['report_only'] or f['alert_no'] != 1:
    bad.append(f'אינטגרציה: התקדמות לא איפסה תקרה לשורה פגומה {f}')
# מרווח חוזרת לשורה פגומה כפולה (ספים 15/30, שבהם המרווח הוא החסם):
# בסיס שורה פגומה הוא שעת התגובה, לכן כפולה בת 16 דקות עברה סף אבל לא מרווח מהתראה בת 17
if W.check_pr({'number': 193},
              [c(300, mark('מבקר', ago(300), MD1)), cu(17, alertn(1, 'מבקר'), 'github-actions[bot]'),
               c(16, mark('מבקר', ago(300), MD1))], NOW, 15, 30, 2, BELLS2) is not None:
    bad.append('אינטגרציה: שורה פגומה כפולה עקפה מרווח חוזרת')
f = W.check_pr({'number': 193},
               [c(300, mark('מבקר', ago(300), MD1)), cu(31, alertn(1, 'מבקר'), 'github-actions[bot]'),
                c(16, mark('מבקר', ago(300), MD1))], NOW, 15, 30, 2, BELLS2)
if not f or f['report_only'] or f['alert_no'] != 2:
    bad.append(f'אינטגרציה: התראה שנייה לשורה פגומה נשברה {f}')
# פעמון מושעה שקט גם לשורה פגומה בכל כתיב; ב-PR עבודה שורה פגומה ל-Delta מתריעה בלי אזכור
for who in ('Delta', 'Delta.', 'Gamma'):
    f = A([c(60, mark(who, ago(60), MD1))], pr=166)
    if not f or not f['report_only'] or f['mention'] or f['who'] != who:
        bad.append(f'אינטגרציה: פעמון מושעה לא שקט לשורה פגומה {who!r} {f}')
f = A([c(60, mark('Delta', ago(60), MD1))], pr=200)
if not f or f['report_only'] or f['mention']: bad.append(f'אינטגרציה: Delta פגומה ב-PR עבודה לא התריעה {f}')
# דיכוי בוט שבור לפי בעלים חל גם על שורה פגומה בקישור חדש; אחרי שחזור היא מצלצלת
broken_md = [c(180, mark('OpenHands', ago(180))), cu(159, alertn(1), 'github-actions[bot]'),
             cu(158, BOT, 'openhands-ai[bot]')]
f = A(broken_md + [c(21, mark('OpenHands', ago(21), '[x](https://github.com/o/r/pull/2)'))])
if not f or not f['report_only'] or f['mention']:
    bad.append(f'אינטגרציה: שורה פגומה עקפה דיכוי בוט שבור {f}')
f = A(broken_md + [cu(100, 'job started', 'openhands-ai[bot]'),
                   c(21, mark('OpenHands', ago(21), '[x](https://github.com/o/r/pull/2)'))])
if not f or f['report_only'] or f['mention'] != '@openhands':
    bad.append(f'אינטגרציה: אחרי שחזור שורה פגומה לא צלצלה {f}')
# בעלים עם @ בשורה פגומה הוא אותו בעלים לתקרה ולאזכור, בלי אזכור כפול בגוף
f = A([c(300, mark('OpenHands', ago(300))), cu(279, alertn(1), 'github-actions[bot]'),
       cu(258, alertn(2), 'github-actions[bot]'), c(21, mark('@OpenHands', ago(21), MD1))])
if not f or not f['report_only'] or f['mention']:
    bad.append(f'אינטגרציה: @בעלים פגום עקף תקרה {f}')
f = A([c(60, mark('@OpenHands', ago(60), MD1))])
body = W.alert_body(f, f['mention']) if f else ''
if not f or f['report_only'] or f['mention'] != '@openhands' or body.count('@openhands') != 1:
    bad.append(f'אינטגרציה: @בעלים פגום בפעמון שלו {f} {body!r}')
# אזכור רק כשהבעלים המחולץ הוא בעל הפעמון; בעלים אחר פגום מתריע בלי אזכור
f = A([c(60, mark('OpenHands', ago(60), MD1))])
if not f or f['report_only'] or f['mention'] != '@openhands':
    bad.append(f'אינטגרציה: שורה פגומה של בעל הפעמון לא צלצלה {f}')
f = A([c(60, mark('מבקר', ago(60), MD1))])
if not f or f['report_only'] or f['mention']:
    bad.append(f'אינטגרציה: בעלים פגום אחר קיבל אזכור {f}')
# דוגמה פגומה בגדר קוד שקטה; שורה פגומה אמיתית אחרי גדר נספרת ומחולצת
if A([c(60, '```\n' + mark('Gamma', ago(60), MD1) + '\n```')], pr=165) is not None:
    bad.append('אינטגרציה: דוגמה פגומה בגדר ``` התריעה')
if A([c(60, '~~~\n' + mark('Gamma', ago(60), MD1) + '\n~~~')], pr=165) is not None:
    bad.append('אינטגרציה: דוגמה פגומה בגדר ~~~ התריעה')
f = A([c(60, '```\n' + mark('דוגמה', ago(60), '[x](https://github.com/o/r/pull/99)') + '\n```\n'
             + mark('Gamma', ago(60), MD1))], pr=165)
if not f or f['who'] != 'Gamma' or f['link'] != L1 or f['kind'] != 'שורה במבנה שגוי':
    bad.append(f'אינטגרציה: שורה פגומה אחרי גדר לא חולצה {f}')
# שעה עתידית/לא תקינה בשורה פגומה-צורה אינה משתיקה: בסיס שעת התגובה, רמז כפול
f = A([c(60, mark('Claude', ago(-60), '[x](' + L1 + ')'))], pr=168)
if not f or f['kind'] != 'שורה במבנה שגוי' or f['minutes'] != 60 or 'עתידית' not in f.get('hint', '') \
        or 'Markdown' not in f.get('hint', ''):
    bad.append(f'אינטגרציה: שעה עתידית בשורה פגומה {f}')
f = A([c(60, mark('Claude', 'אתמול', '[x](' + L1 + ')'))], pr=168)
if not f or f['kind'] != 'שורה במבנה שגוי' or f['minutes'] != 60 or 'אינה תקינה' not in f.get('hint', ''):
    bad.append(f'אינטגרציה: שעה לא תקינה בשורה פגומה {f}')
# התראה ישנה בלי מפתח + שורה פגומה בקישור מוטצי: אותה תקרה
old_alert = ('⏰ **שומר עצירות (ניסיון D-020):** הפריט ב-PR הזה מחכה ל**Gamma** '
             'מאז x (21 דקות), ואין אחריו תגובה. נשאל ב: ' + L1 + '.\n\n' + W.ALERT_TAG)
f = A([c(300, mark('Gamma', ago(300))), cu(279, old_alert, 'github-actions[bot]'),
       cu(258, old_alert, 'github-actions[bot]'),
       c(21, mark('Gamma', ago(21), '[x](https://github.com/o/r/pull/01)'))], pr=165)
if not f or not f['report_only'] or f['mention']:
    bad.append(f'אינטגרציה: התראה ישנה לא חלה על שורה פגומה {f}')
# מפתח/אזכור מזויפים בטקסט קישור או בשדה בעלים אינם עוברים לגוף
f = A([c(60, mark('Claude', ago(60), '[@openhands watchdog:key deadbeef0000](' + L1 + ')'))], pr=200)
body = W.alert_body(f, f['mention']) if f else ''
if not f or '@openhands' in body or body.count('watchdog:key') != 1 or f['link'] != L1:
    bad.append(f'אינטגרציה: טקסט קישור מזויף עבר לגוף {f} {body!r}')
f = A([c(60, mark('Claude <!-- watchdog:key deadbeef0000 -->', ago(60), MD1))], pr=200)
body = W.alert_body(f, f['mention']) if f else ''
if not f or body.count('watchdog:key') != 1 or body.count(W.ALERT_TAG) != 1:
    bad.append(f'אינטגרציה: מפתח מזויף בבעלים פגום עבר לגוף {f} {body!r}')
# תפר אינטגרציה: כתובת עם סוגריים ו-scheme באותיות גדולות מחולצות לאותו מפתח כמו הצורה התקינה
WIKI = 'https://en.wikipedia.org/wiki/X_(y)'
f = A([c(60, mark('Claude', ago(60), '[x](' + WIKI + ')'))], pr=200)
if not f or f['link'] != WIKI or f['key'] != W._key('Claude', WIKI):
    bad.append(f'אינטגרציה: כתובת עם סוגריים חולצה חלקית {f}')
f = A([c(60, mark('Claude', ago(60), '[x](HTTPS://GITHUB.COM/o/r/pull/1)'))], pr=200)
if not f or f['kind'] != 'שורה במבנה שגוי' or f['key'] != W._key('Claude', L1) or 'Markdown' not in f['hint']:
    bad.append(f'אינטגרציה: Markdown עם scheme גדול {f}')
f = A([c(60, mark('Claude', ago(60), 'HTTPS://GITHUB.COM/o/r/pull/1'))], pr=200)
if not f or f['kind'] != 'תקוע' or f.get('hint') or f['key'] != W._key('Claude', L1):
    bad.append(f'אינטגרציה: כתובת גלויה עם scheme גדול {f}')

# אינטגרציה סופית fix2 + פורמט: תפרים שנמצאו במיזוג 10:18 (יחסי/עטיפות/IPv6/כינוי/מעבר)
# צורות קישור ש-fix2 מזהה כאותו פריט אינן עוקפות תקרה גם כשהשורה פגומת-פורמט,
# והחילוץ מחזיר אותן לאותו מפתח כמו הצורה התקינה
for variant in ('/o/r/pull/1', 'o/r/pull/1', '[x](/o/r/pull/1)', '<o/r/issues/1>',
                '**' + L1 + '**', '__' + L1 + '__', '(' + L1 + ')', '[' + L1 + ']',
                '[x](https://api.github.com/repos/o/r/pulls/1)',
                '[x](https://github.com./o/r/issues/1)'):
    f = A(cap_md + [c(21, mark('מבקר', ago(21), variant))], pr=193)
    if not f or not f['report_only'] or f['mention'] or f['kind'] != 'שורה במבנה שגוי' \
            or f['key'] != W._key('מבקר', L1) or not f.get('hint'):
        bad.append(f'סופי: צורת קישור {variant!r} עקפה תקרה או מפתח {f}')
# קיצור #N: פגום ומסומן, אבל לא (לא נכתב) ולא מפתח ריק משותף
f = A([c(60, mark('Claude', ago(60), '#1'))], pr=200)
g = A([c(60, mark('Claude', ago(60), '#2'))], pr=200)
if not f or f['kind'] != 'שורה במבנה שגוי' or f['link'] != '#1' or not f.get('hint') \
        or not g or g['key'] == f['key']:
    bad.append(f'סופי: קיצור #N {f} {g}')
# IPv6 תקין גלוי הוא תקוע; ב-Markdown מחולץ לאותו מפתח; פגום אינו קורס
f = A([c(60, mark('Claude', ago(60), 'https://[::1]/x'))], pr=200)
g = A([c(60, mark('Claude', ago(60), '[x](https://[::1]/x)'))], pr=200)
if not f or f['kind'] != 'תקוע' or not g or g['link'] != 'https://[::1]/x' or g['key'] != f['key']:
    bad.append(f'סופי: IPv6 {f} {g}')
f = A([c(60, mark('Claude', ago(60), '[x](https://[::1/x)'))], pr=200)
if not f: bad.append('סופי: IPv6 פגום בשורה פגומה הפיל או השתיק')
# בעלים ארוך בשורה פגומה אינו נזרק (מפתח כמו בצורה התקינה), אבל גוף ההתראה חסום
long_who = 'מבקר ' + 'x' * 5000
f = A([c(60, mark(long_who, ago(60), MD1))], pr=200)
if not f or f['who'] != long_who or f['key'] != W._key(long_who, L1) \
        or len(W.alert_body(f)) > 1200:
    bad.append(f'סופי: בעלים ארוך פגום {f and f["key"]}')
# כינוי בעלים בשורה פגומה: אזכור בפעמון שלו, תקרה ודיכוי בוט שבור כמו השם הפשוט
f = A([c(60, mark('OpenHands Cloud', ago(60), MD1))])
if not f or f['report_only'] or f['mention'] != '@openhands' \
        or W.alert_body(f, f['mention']).count('@openhands') != 1:
    bad.append(f'סופי: כינוי פגום לא צלצל בפעמונו {f}')
cap_oh = [c(300, mark('OpenHands', ago(300))), cu(279, alertn(1), 'github-actions[bot]'),
          cu(258, alertn(2), 'github-actions[bot]')]
f = A(cap_oh + [c(21, mark('OpenHands Cloud', ago(21), MD1))])
if not f or not f['report_only'] or f['mention']:
    bad.append(f'סופי: כינוי פגום עקף תקרה {f}')
# מחזור חסם חוות הדעת השנייה בצורה פגומה: {בוט session expired, שורה זהה} אחרי תקרה
# הוא דיווח-בלבד בכל מחזור; שחזור אינו מאפס תקרה גם לשורה פגומה
cycle = cap_oh
for i in range(3):
    cycle = cycle + [cu(100 - 10 * i, 'job failed: session expired', 'openhands-ai[bot]'),
                     c(90 - 10 * i, mark('OpenHands', ago(90 - 10 * i), MD1))]
    f = A(cycle)
    if not f or not f['report_only'] or f['mention']:
        bad.append(f'סופי: מחזור בוט-שבור/שורה-פגומה צלצל מחזור {i} {f}')
# התקדמות מוסתרת אינה מאפסת תקרה לשורה פגומה
for hidden in ('<!-- ✅ התקדמות: x -->', '<details><summary>x</summary>\n✅ התקדמות: x\n</details>',
               '    ✅ התקדמות: x'):
    f = A(cap_md + [c(100, hidden), c(21, mark('מבקר', ago(21), MD1))], pr=193)
    if not f or not f['report_only']:
        bad.append(f'סופי: התקדמות מוסתרת איפסה תקרה לפגומה {hidden!r} {f}')
# רישום פעמונים פגום-צורה + שורה פגומה: בלי קריסה ובלי אזכור; suspended אמתי שקט
for bells_bad in ([], 'x', {'167': 'x'}, {'167': {'who': 3, 'mention': '@openhands'}}):
    f = W.check_pr({'number': 167}, [c(60, mark('OpenHands', ago(60), MD1))], NOW, 20, 20, 2, bells_bad)
    if not f or f['mention']:
        bad.append(f'סופי: רישום פגום {bells_bad!r} {f}')
f = W.check_pr({'number': 166}, [c(60, mark('Delta', ago(60), MD1))], NOW, 20, 20, 2,
               {'166': {'who': 'Delta', 'suspended': 'yes'}})
if not f or not f['report_only'] or f['mention']:
    bad.append(f'סופי: suspended מחרוזת + שורה פגומה {f}')
# מעבר מהקוד החי: התראות ישנות על שורה פגומה בלי שם/כתובת ובלי מפתח נספרות לתקרה
# של שורה פגומה שנכתבה מחדש; פריט תקין חדש באותו PR עדיין מצלצל; התקדמות מאפסת
old_unknown = ('⏰ **שומר עצירות (ניסיון D-020):** הפריט ב-PR הזה מחכה ל**(לא נכתב)** '
               'מאז x (21 דקות), ואין אחריו תגובה. נשאל ב: (לא נכתב).\n\n' + W.ALERT_TAG)
trans = [c(300, mark('מבקר', ago(300), MD1)), cu(279, old_unknown, 'github-actions[bot]'),
         cu(258, old_unknown, 'github-actions[bot]')]
f = A(trans + [c(21, mark('מבקר', ago(21), MD1))], pr=193)
if not f or not f['report_only'] or f['mention']:
    bad.append(f'סופי: שורה פגומה אחרי התראות ישנות בלי שם צלצלה שלישית {f}')
f = A(trans + [c(21, mark('Claude', ago(21), 'https://github.com/o/r/pull/9'))], pr=200)
if not f or f['report_only']:
    bad.append(f'סופי: פריט תקין חדש נחסם מהתראות פגומות ישנות {f}')
f = A(trans + [c(100, '✅ התקדמות: טופל'), c(21, mark('מבקר', ago(21), MD1))], pr=193)
if not f or f['report_only'] or f['alert_no'] != 1:
    bad.append(f'סופי: התקדמות לא איפסה מעבר ישן {f}')
# מציין-מקום מודגש הוא מבנה שגוי עם רמז, לא בעלים
f = A([c(60, mark('**<בעלים>**', ago(60)))], pr=200)
if not f or f['kind'] != 'שורה במבנה שגוי' or f['who'] != '(לא נכתב)' or 'מציין-מקום' not in f.get('hint', ''):
    bad.append(f'סופי: מציין-מקום מודגש {f}')
# ניטרול מלא גם מהחילוץ: תמונת markdown, ישות HTML ובידי בבעלים אינם עוברים לגוף
f = A([c(60, mark('![x](https://evil.example) &#64;openhands\u202e', ago(60), MD1))], pr=200)
body = W.alert_body(f, f['mention']) if f else ''
if not f or '@openhands' in body or '![x](' in body or '\u202e' in body:
    bad.append(f'סופי: ניטרול חילוץ {body!r}')
# שורת המתנה פגומה מבוט הערוץ אינה מצלצלת לעצמה; סף מדויק לא רוכך
if A([cu(60, mark('OpenHands', ago(60), MD1), 'openhands-ai[bot]')]) is not None:
    bad.append('סופי: שורת המתנה פגומה מבוט התריעה')
if A([c(19, mark('מבקר', ago(19), MD1))], pr=193) is not None \
        or not A([c(20, mark('מבקר', ago(20), MD1))], pr=193):
    bad.append('סופי: סף שורה פגומה זז מ-20')

# מיזוג fix3 + integrated + חוות דעת 10:31: מבחן לכל ממצא חוסם (1-7), בלי ריכוך סף
# ממצא 1: סיומת עטיפה/פיסוק לקישור אחרי תקרה — מבנה שגוי עם רמז, אותו מפתח, דיווח-בלבד
for suf in ('**', '__', '`', '~~', '!', ':', '}', "'", '"', '.', ','):
    f = A(capO + [c(21, mark('OpenHands', ago(21), L1 + suf))])
    if not f or not f['report_only'] or f['mention'] or f['kind'] != 'שורה במבנה שגוי' \
            or f['link'] != L1 or not f.get('hint') or f['key'] != W._key('OpenHands', L1):
        bad.append(f'ממוזג1: סיומת {suf!r} עקפה תקרה/סיווג {f}')
    if W._key('OpenHands', L1 + suf) != W._key('OpenHands', L1):
        bad.append(f'ממוזג1: מפתח שונה לסיומת {suf!r}')
# ממצא 2: בעלים בסוגריים הוא אותו בעלים לתקרה, לדיכוי ולהתאמת פעמון
for who, cap, pr in [('(Gamma)', cap2, 165), ('((Gamma))', cap2, 165), ('(Gamma) Code', cap2, 165), ('Gamma (Code)', cap2, 165),
                     ('(Gamma Code)', cap2, 165), ('(OpenHands)', capO, 167)]:
    f = A(cap + [c(21, mark(who, ago(21)))], pr=pr)
    if not f or not f['report_only'] or f['mention']:
        bad.append(f'ממוזג2: בעלים {who} עקף תקרה {f}')
if W._norm_who('(Gamma)') != 'gamma' or W._norm_who('OpenHands (Cloud)') != 'openhands':
    bad.append('ממוזג2: נרמול סוגריים נשבר')
f = A([c(60, mark('(OpenHands)', ago(60)))])
if not f or f['report_only'] or f['mention'] != '@openhands':
    bad.append(f'ממוזג2: (OpenHands) ראשון לא צלצל בפעמונו {f}')
f = A(base2 + [c(21, mark('(OpenHands)', ago(21), 'https://github.com/o/r/pull/7'))])
if not f or not f['report_only'] or f['mention']:
    bad.append(f'ממוזג2: (OpenHands) עקף דיכוי בוט שבור {f}')
# ממצא 3: חילוץ מעדיף כתובת פריט על כתובת ראשונה לא-רלוונטית; יחידה לא-GitHub נשארת
for link in ('https://example.com/x ' + L1, 'https://example.com/x o/r/pull/1',
             '[x](https://example.com/x) ' + L1):
    f = A(capO + [c(21, mark('OpenHands', ago(21), link))])
    if not f or not f['report_only'] or f['mention'] or f['link'] != L1 \
            or 'example.com' in W.alert_body(f, f['mention']):
        bad.append(f'ממוזג3: כתובת מפתה ראשונה עקפה תקרה {link!r} {f}')
f = A([c(60, mark('Claude', ago(60), 'https://example.com/x'))], pr=200)
if not f or f['link'] != 'https://example.com/x':
    bad.append(f'ממוזג3: כתובת יחידה לא-GitHub שונתה {f}')
# ממצא 4: שורת המתנה מוסתרת אינה מצלצלת; גלויה אחרי מוסתרת כן
for txt in ('<details>\n' + mark('Gamma', ago(60)) + '</details>',
            '<!--\n' + mark('Gamma', ago(60)) + '-->',
            '<details><summary>x</summary>\n' + mark('Gamma', ago(60)) + '</details>',
            '<details>\n' + mark('Gamma', ago(60)), '<!--\n' + mark('Gamma', ago(60))):
    if A([c(60, txt)], pr=165) is not None:
        bad.append(f'ממוזג4: שורת המתנה מוסתרת צלצלה {txt[:20]!r}')
f = A([c(60, '<!--\n' + mark('Gamma', ago(60), 'https://github.com/o/r/pull/9')
         + '-->\n' + mark('Gamma', ago(60)))], pr=165)
if not f or f['report_only'] or f['link'] != L1:
    bad.append(f'ממוזג4: שורה גלויה אחרי מוסתרת לא צלצלה {f}')
# ממצא 5: Pull/ISSUES ו-.diff/.patch הם אותו פריט אחרי תקרה
for link in ('https://github.com/o/r/Pull/1', 'https://github.com/o/r/pull/1.diff',
             'https://github.com/o/r/pull/1.patch', 'https://github.com/o/r/ISSUES/1.diff'):
    f = A(cap2 + [c(21, mark('Gamma', ago(21), link))], pr=165)
    if not f or not f['report_only'] or f['key'] != W._key('Gamma', L1):
        bad.append(f'ממוזג5: צורת קישור {link} עקפה תקרה {f}')
# ממצא 6: סיומת מוצר גנרית לבעלים אחרי תקרה; מילה יחידה אינה נמחקת
for who in ('Gamma Code', 'Gamma Cloud', 'Gamma AI', 'Gamma Code Cloud'):
    f = A(cap2 + [c(21, mark(who, ago(21)))], pr=165)
    if not f or not f['report_only']:
        bad.append(f'ממוזג6: {who} עקף תקרה {f}')
if W._norm_who('Code') != 'code' or W._norm_who('Gamma_Code') != 'gamma':
    bad.append('ממוזג6: נרמול סיומת מוצר נשבר')
# ממצא 7: ניסוחי בוט שבור נוספים מדכאים פריט חדש לאותו בעלים; מוסתר אינו דיכוי/שחזור
for txt in ('please log in', 'please sign in', 'credentials expired', 'access revoked',
            'not authenticated', 'session timeout'):
    f = A([c(180, mark('OpenHands', ago(180))), cu(159, alert1, 'github-actions[bot]'),
           cu(158, txt, 'openhands-ai[bot]'),
           c(21, mark('OpenHands', ago(21), 'https://github.com/o/r/pull/2'))])
    if not f or not f['report_only'] or f['mention']:
        bad.append(f'ממוזג7: בוט שבור {txt!r} נספר כשחזור {f}')
if W._is_broken_reply(cu(1, '```\nplease re-login\n```', 'openhands-ai[bot]')):
    bad.append('ממוזג7: ניסוח בוט שבור בגדר דיכא')
if W._is_recovery(cu(1, '```\njob started\n```', 'openhands-ai[bot]')) \
        or W._is_recovery(cu(1, '<!-- job started -->', 'openhands-ai[bot]')):
    bad.append('ממוזג7: שחזור מוסתר ביטל דיכוי')
# בקרות חיוביות ממוזג: צלצול ראשון, שחזור גלוי מבטל דיכוי, סף מדויק לא רוכך
f = A([c(60, mark('OpenHands', ago(60)))])
if not f or f['report_only'] or f['mention'] != '@openhands' \
        or W.alert_body(f, f['mention']).count('@openhands') != 1:
    bad.append(f'ממוזג: צלצול ראשון נשבר {f}')
f = A([c(180, mark('OpenHands', ago(180))), cu(159, alert1, 'github-actions[bot]'),
       cu(158, 'please log in', 'openhands-ai[bot]'),
       cu(100, 'job started', 'openhands-ai[bot]'),
       c(21, mark('OpenHands', ago(21), 'https://github.com/o/r/pull/2'))])
if not f or f['report_only'] or f['mention'] != '@openhands':
    bad.append(f'ממוזג: שחזור גלוי לא ביטל דיכוי {f}')
if A([c(19, mark('Gamma', ago(19)))], pr=165) is not None \
        or not A([c(20, mark('Gamma', ago(20)))], pr=165):
    bad.append('ממוזג: סף זז מ-20')

# חוות דעת שנייה 10:45: סיומת פיסוק מלאה, מוסתר לא-סגור/מקונן, לקסיקון הפוך
for suf in ('|', '_', '{', '^', '=', '+', '%', '$', '&', '-', '\\', '@', '||'):
    f = A(capO + [c(21, mark('OpenHands', ago(21), L1 + suf))])
    if not f or not f['report_only'] or f['mention'] or f['key'] != W._key('OpenHands', L1):
        bad.append(f'שנייה1: סיומת {suf!r} עקפה תקרה {f}')
for prog in ('```\n✅ התקדמות: דוגמה', '~~~\n✅ התקדמות: דוגמה',
             '<details><details>foo</details>\n✅ התקדמות: דוגמה\n</details>',
             '````\n```\n✅ התקדמות: דוגמה\n```\n````'):
    f = A(capO + [c(100, prog), c(21, mark('OpenHands', ago(21)))])
    if not f or not f['report_only'] or f['mention']:
        bad.append(f'שנייה2: התקדמות מוסתרת איפסה תקרה {prog[:24]!r} {f}')
for txt in ('```\n' + mark('Gamma', ago(60)), '~~~\n' + mark('Gamma', ago(60)),
            '<details><details>foo</details>\n' + mark('Gamma', ago(60)) + '</details>'):
    if A([c(60, txt)], pr=165) is not None:
        bad.append(f'שנייה2: שורת המתנה מוסתרת צלצלה {txt[:24]!r}')
f = A([c(60, '<details open>\n' + mark('OpenHands', ago(60)) + '</details>')])
if not f or f['report_only'] or f['mention'] != '@openhands':
    bad.append(f'שנייה2: details open גלוי לא צלצל {f}')
for txt in ('Invalid credentials.', 'Expired token.', 'Revoked access.', 'Failed login.',
            'Access denied.', 'Permission denied.', 'Please re-authenticate to continue.',
            'You need to log in.'):
    f = A([c(180, mark('OpenHands', ago(180))), cu(159, alert1, 'github-actions[bot]'),
           cu(158, txt, 'openhands-ai[bot]'),
           c(21, mark('OpenHands', ago(21), 'https://github.com/o/r/pull/2'))])
    if not f or not f['report_only'] or f['mention']:
        bad.append(f'שנייה3: בוט שבור {txt!r} נספר כשחזור {f}')
for who in ('Code Gamma', 'AI Gamma'):
    f = A(cap2 + [c(21, mark(who, ago(21)))], pr=165)
    if not f or not f['report_only']:
        bad.append(f'שנייה4: קידומת מוצר {who} עקפה תקרה {f}')

# חוות דעת שנייה סופית: בלוק קוד מוזח ולקסיקון GitHub API
for txt in ('דוגמה:\n    ' + mark('Gamma', ago(60)).split('\n')[1],
            'דוגמה:\n\t' + mark('Gamma', ago(60)).split('\n')[1]):
    if A([c(60, txt)], pr=165) is not None:
        bad.append(f'סופית1: שורת המתנה בבלוק מוזח צלצלה {txt[:24]!r}')
for txt in ('Bad credentials', 'Requires authentication', 'Authentication is required'):
    f = A([c(180, mark('OpenHands', ago(180))), cu(159, alert1, 'github-actions[bot]'),
           cu(158, txt, 'openhands-ai[bot]'),
           c(21, mark('OpenHands', ago(21), 'https://github.com/o/r/pull/2'))])
    if not f or not f['report_only'] or f['mention']:
        bad.append(f'סופית2: בוט שבור {txt!r} נספר כשחזור {f}')

if bad:
    print('השומר נכשל בבדיקה העצמית:'); [print(' -', b) for b in bad]; sys.exit(1)
print(f'✓ השומר: {len(CASES)} מקרים ועוד 5 בספים של הניסיון הראשון (15/30; הריצה המתוזמנת היום 20/20 לפי watchdog.yml), כולל הפריט המושתל (PR 1), התראה חוזרת, מבנה שגוי, מצב לא פעיל ופעמוני המודלים')
