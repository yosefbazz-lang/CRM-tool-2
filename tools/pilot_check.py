"""סורק מזהים אישיים בקובץ שנועד לשיתוף (עותק פיילוט / demo): מדפיס מה ואיפה, לא את הערך.

  python3 tools/pilot_check.py demo/demo.html index.html
  python3 tools/pilot_check.py --selftest

הכלל: הדוח נותן קטגוריה ומספר שורה בלבד. אסור שהערך עצמו יופיע בפלט, בלוג, ב-Issue או בצילום.
"""
import re, sys

# אותו כלל דמה של tests/no_real_data.py – כדי שקובץ הדגמה תקין לא ייחשב לממצא
OK_MAIL = re.compile(r'(?i)^(noreply@anthropic\.com|noreply@openai\.com|noreply@github\.com|\d*\+?[a-z0-9-]*@users\.noreply\.github\.com|[^@]*@(t\.)?test|[^@]*@example\.(com|org))$')
MAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')

PATTERNS = [
    ('דוא״ל שאינו דמה', MAIL),
    ('כתובת שירות גוגל', re.compile(r'(?:script|docs|drive)\.google\.com')),
    ('מזהה תיקייה/קובץ של Drive', re.compile(r'(?:BK_FOLDER|FILES_FOLDER)\s*=\s*[\'"][A-Za-z0-9_-]{20,}[\'"]')),
    ('נתיב מקומי במחשב', re.compile(r'(?:/home/|/Users/|[A-Za-z]:\\\\Users\\\\)')),
]
# מחרוזת ארוכה דמוית-מזהה של Drive שאינה בתוך שם קבוע – נתפסת בנפרד, כדי לא לתפוס קוד רגיל
LONG_ID = re.compile(r'[\'"]([A-Za-z0-9_-]{33,})[\'"]')


def scan_text(text):
    """מחזיר רשימת (קטגוריה, מספר שורה). אין ערכים."""
    found = []
    for i, line in enumerate(text.split('\n'), 1):
        for name, rx in PATTERNS:
            hit = rx.search(line)
            if hit and not (name == 'דוא״ל שאינו דמה' and OK_MAIL.match(hit.group(0))):
                found.append((name, i))
        if any(k in line for k in ('FOLDER', 'parentId', 'googleusercontent', 'drive')):
            if LONG_ID.search(line) and not any(n.startswith('מזהה') for n, j in found if j == i):
                found.append(('מזהה ארוך ליד נתיב Drive', i))
    return found


def scan_file(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return scan_text(f.read())
    except OSError as e:
        return [('לא ניתן לקרוא את הקובץ (%s)' % e.__class__.__name__, 0)]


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
    ])
    got = scan_text(sample)
    kinds = [k for k, _ in got]
    checks = [
        ('מזהה תיקייה/קובץ של Drive', 'מזהה תיקייה/קובץ של Drive' in kinds),
        ('דוא״ל שאינו דמה', 'דוא״ל שאינו דמה' in kinds),
        ('כתובת שירות גוגל', 'כתובת שירות גוגל' in kinds),
        ('נתיב מקומי במחשב', 'נתיב מקומי במחשב' in kinds),
        ('דוא״ל דמה לא נתפס', all(i != 4 for _, i in got)),
        ('שורה נקייה לא נתפסת', all(i != 7 for _, i in got)),
        ('הערך עצמו לא מופיע בפלט', fake_id not in repr(got) and fake_mail not in repr(got)),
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
        if not hits:
            print('✓ %s – לא נמצאו מזהים' % path)
            continue
        total += len(hits)
        for kind, line in hits:
            print('✗ %s:%d – %s' % (path, line, kind))
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main())
