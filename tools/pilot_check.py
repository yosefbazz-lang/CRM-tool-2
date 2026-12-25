"""סורק מזהים אישיים בקובץ שנועד לשיתוף (עותק פיילוט / demo): מדפיס מה ואיפה, לא את הערך.

  python3 tools/pilot_check.py demo/demo.html index.html
  python3 tools/pilot_check.py --selftest

הכלל: הדוח נותן קטגוריה, שם קובץ ומספר שורה בלבד. אסור שהערך עצמו יופיע בפלט, בלוג, ב-Issue או בצילום —
וגם לא הנתיב המלא, כי נתיב יכול לשאת שם משתמש או שם תיקייה אישי.
"""
import os, re, sys

# אותו כלל דמה של tests/no_real_data.py – כדי שקובץ הדגמה תקין לא ייחשב לממצא
OK_MAIL = re.compile(r'(?i)^(noreply@anthropic\.com|noreply@openai\.com|noreply@github\.com|\d*\+?[a-z0-9-]*@users\.noreply\.github\.com|[^@]*@(t\.)?test|[^@]*@example\.(com|org))$')
MAIL = re.compile(r'[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,255}\.[A-Za-z]{2,24}')

FOLDER_ID = re.compile(r'["\']?(?:BK_FOLDER|FILES_FOLDER)["\']?\s*[:=]\s*["\']?[\s\r\n]*["\'][A-Za-z0-9_-]{20,}["\']')
PATTERNS = [
    ('דוא״ל שאינו דמה', MAIL),
    ('כתובת שירות גוגל', re.compile(r'(?:script|docs|drive)\.google\.com')),
    # גם JSON: "BK_FOLDER": "…", וגם קוד: BK_FOLDER = '…'
    ('מזהה תיקייה/קובץ של Drive', FOLDER_ID),
    # /home/… , /Users/… , וגם C:\Users\… , C:\\Users\\… (כפי שמופיע ב-HTML/JS) ו-C:/Users/…
    ('נתיב מקומי במחשב', re.compile(r'(?:/home/|/Users/|[A-Za-z]:(?:\\\\|\\|/)(?:Users|Documents|Desktop|AppData|Temp)(?:\\\\|\\|/))')),
]
# מחרוזת ארוכה דמוית-מזהה של Drive שאינה בתוך שם קבוע – נתפסת בנפרד, כדי לא לתפוס קוד רגיל.
# המזהה יכול להיות בשורה שאחרי השם (שיוך רב-שורתי), ולכן בודקים גם את שלוש השורות שלפניו.
LONG_ID = re.compile(r'[\'"]([A-Za-z0-9_-]{33,})[\'"]')
DRIVE_CTX = ('FOLDER', 'parentId', 'googleusercontent', 'drive')


def scan_text(text):
    """מחזיר רשימת (קטגוריה, מספר שורה). אין ערכים."""
    found = []
    lines = text.split('\n')
    for i, line in enumerate(lines, 1):
        for name, rx in PATTERNS:
            if name == 'דוא״ל שאינו דמה':
                # כל הכתובות בשורה, לא רק הראשונה: כתובת דמה ואחריה כתובת אמיתית באותה שורה נתפסת
                if any(not OK_MAIL.match(m.group(0)) for m in MAIL.finditer(line)):
                    found.append((name, i))
            elif rx.search(line):
                found.append((name, i))
        if LONG_ID.search(line):
            ctx = ' '.join(lines[max(0, i - 4):i])
            if any(k in ctx for k in DRIVE_CTX) and not any(n.startswith('מזהה') for n, j in found if j == i):
                found.append(('מזהה ארוך ליד נתיב Drive', i))
    # מזהה תיקייה שהערך שלו ירד לשורה הבאה (JSON או קוד מפורמט): נסרק כזוג שורות
    for i in range(len(lines) - 1):
        if FOLDER_ID.search(lines[i] + '\n' + lines[i + 1]) and not any(n.startswith('מזהה') for n, j in found if j == i + 2):
            found.append(('מזהה תיקייה/קובץ של Drive', i + 2))
    return found


def scan_file(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return scan_text(f.read())
    except OSError as e:
        return [('לא ניתן לקרוא את הקובץ (%s)' % e.__class__.__name__, 0)]


def safe_name(path):
    """שם הקובץ בלבד: נתיב מלא עלול לשאת שם משתמש או שם תיקייה אישי."""
    return os.path.basename(str(path).rstrip('/\\')) or '?'


def report_lines(path, hits):
    name = safe_name(path)
    if not hits:
        return ['✓ %s – לא נמצאו מזהים' % name]
    return ['✗ %s:%d – %s' % (name, line, kind) for kind, line in hits]


def _fast_no_at():
    """ביצועים: שורה ארוכה מאוד בלי @ לא מפעילה נסיגה קטסטרופלית בתבנית הדוא״ל."""
    import time
    line = 'a.' * 20000
    t = time.time()
    scan_text(line)
    return time.time() - t < 1.0


def selftest():
    cases = []
    fake_id = 'A' * 33
    # כתובת לא-דמה נבנית בהרכבה, כדי שלא יופיע במאגר שום דוא״ל שאינו דמה (tests/no_real_data.py)
    fake_mail = 'someone' + '@' + 'corp' + '.co.il'
    sample = '\n'.join([
        'const a=1;',
        "const BK_FOLDER='%s';" % fake_id,
        'const mail="%s";' % fake_mail,
        'const demo="a@t.test";',
        'const u="https://script.google.com/x";',
        'const p="/home/user/x";',
        'const ok="short";',
        # שורה 8: כתובת דמה ואחריה כתובת אמיתית באותה שורה
        'const two="a@t.test", more="%s";' % fake_mail,
        # שורה 9: נתיב Windows, כמו שהמשתמש מדביק (בקל אחד), וגם בצורה המוכפלת שמופיעה ב-JS
        'const win="C:\\Users\\someone\\file.txt";',
        'const win2="C:\\\\Users\\\\someone\\\\file.txt";',
        # שורות 11–12: שיוך רב-שורתי – השם בשורה אחת והמזהה בשורה שאחריה
        'const cfg={ parentId:',
        "  '%s' };" % fake_id,
        # שורה 13: JSON בגרשיים כפולים, עם מזהה קצר מ-33 תווים (הגיבוי של מזהה ארוך לא תופס אותו)
        '{"BK_FOLDER": "%s"}' % ('B' * 24),
        # שורות 14–18: מילת המפתח שלוש שורות מעל המזהה (מעל החלון שהיה), ושתי שורות בלי מילת מפתח ביניהן
        'const cfg2={',
        '  // parentId',
        '  // r1',
        '  // r2',
        "  '%s' };" % ('D' * 33),
        # שורות 19–20: JSON בגרשיים כפולים והערך ירד לשורה הבאה
        '{"FILES_FOLDER":',
        '  "%s"}' % ('E' * 24),
    ])
    got = scan_text(sample)
    kinds = [k for k, _ in got]
    by_line = {}
    for k, i in got:
        by_line.setdefault(i, set()).add(k)
    checks = [
        ('מזהה תיקייה/קובץ של Drive', 'מזהה תיקייה/קובץ של Drive' in kinds),
        ('דוא״ל שאינו דמה', 'דוא״ל שאינו דמה' in kinds),
        ('כתובת שירות גוגל', 'כתובת שירות גוגל' in kinds),
        ('נתיב מקומי במחשב', 'נתיב מקומי במחשב' in kinds),
        ('דוא״ל דמה לא נתפס', all(i != 4 for _, i in got)),
        ('שורה נקייה לא נתפסת', all(i != 7 for _, i in got)),
        ('הערך עצמו לא מופיע בפלט', fake_id not in repr(got) and fake_mail not in repr(got)),
        # התיקונים של ביקורת CodeRabbit – כל אחד עם מקרה משלו
        ('כל הכתובות בשורה נבדקות, לא רק הראשונה', 'דוא״ל שאינו דמה' in by_line.get(8, set())),
        ('נתיב Windows (בקל אחד) נתפס', 'נתיב מקומי במחשב' in by_line.get(9, set())),
        ('נתיב Windows מוכפל (JS) נתפס', 'נתיב מקומי במחשב' in by_line.get(10, set())),
        ('שיוך רב-שורתי נתפס', 12 in by_line),
        ('מזהה תיקייה בגרשיים כפולים (JSON, 24 תווים) נתפס', 'מזהה תיקייה/קובץ של Drive' in by_line.get(13, set())),
        ('הפלט לא מדפיס את הנתיב המלא', 'someone' not in ' '.join(
            report_lines('/home/someone/private/x.html', [('דוא״ל אינו דמה', 3)]))),
        ('מילת מפתח שלוש שורות מעל המזהה נתפסת', 18 in by_line),
        ('מזהה JSON שהערך שלו בשורה הבאה נתפס', 'מזהה תיקייה/קובץ של Drive' in by_line.get(20, set())),
        ('תבנית הדוא״ל לא ננעלת על שורה ארוכה בלי @', _fast_no_at()),
    ]
    for name, ok in checks:
        cases.append(ok)
        print(('✓' if ok else '✗'), name)
    print('הבדיקה העצמית:', 'עברה' if all(cases) else 'נכשלה')
    return 0 if all(cases) else 1


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        return selftest()
    if not args:
        print('שימוש: python3 tools/pilot_check.py <קובץ> [קובץ...]')
        return 2
    total = 0
    for path in args:
        hits = scan_file(path)
        total += len(hits)
        for line in report_lines(path, hits):
            print(line)
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main())
