"""סף גודל לקובץ (I-040J.2, שורת "מודולריות" בתוכנית הבדיקות):
קובץ ב-src/js/ שעובר את הסף נכשל, ורשימת הבסיס של הקבצים שכבר גדולים היום רק מתקצרת.

    python3 tools/checks/check_file_size.py              # בדיקה על src/js
    python3 tools/checks/check_file_size.py --selftest   # גדילה מושתלת חייבת להיכשל

הספים: 30,000 בתים (סף נמוך, כמו tests/structure_guard.py) ו-50,000 בתים (הסף הגבוה של I-040J). קובץ שאינו ברשימת הבסיס ונמצא מעל 30,000 בתים – נכשל.
קובץ שברשימת הבסיס – התקרה שלו היא הבתים שרשומים בה, והוא יכול רק לרדת.
קובץ שירד מתחת לתקרה הרשומה – אזהרה, ומורידים את הרשומה באותו PR.

הסריקה על src/js בלבד. src/style-main.css ו-src/implog.md גדולים מהסף הגבוה, וההחלטה עליהם
(פיצול או החרגה) היא החלטת צוות שלא נרשמה; הם מחוץ לבדיקה הזו בכוונה.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, 'src', 'js')
BASELINE = os.path.join(HERE, 'file_size_baseline.txt')
LOW = 30_000
HIGH = 50_000


def sizes(folder=SRC):
    return {n: os.path.getsize(os.path.join(folder, n))
            for n in sorted(os.listdir(folder)) if n.endswith('.js')}


def load_baseline(path=BASELINE):
    """{שם קובץ: בתים מותרים} מתוך שורות 'שם<TAB>בתים'."""
    base = {}
    try:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                name, _, limit = line.partition('\t')
                base[name.strip()] = int(limit)
    except OSError:
        pass
    return base


def check(now=None, base=None):
    """מחזיר (שגיאות, אזהרות). שגיאה = המיזוג נחסם."""
    now = sizes() if now is None else now
    base = load_baseline() if base is None else base
    errors, warns = [], []
    for name in sorted(now):
        size = now[name]
        if size > HIGH:
            errors.append(f'{name}: {size} בתים, מעל הסף הגבוה ({HIGH}).')
        if name in base:
            if size > base[name]:
                errors.append(f'{name}: {size} בתים, מעל התקרה שרשומה ({base[name]}). '
                              'קובץ ברשימת הבסיס יכול רק לרדת.')
            elif size < base[name]:
                warns.append(f'{name}: ירד ל-{size} בתים (רשום {base[name]}). מורידים את הרשומה באותו PR.')
        elif size > LOW:
            errors.append(f'{name}: {size} בתים, מעל הסף הנמוך ({LOW}) ואינו ברשימת הבסיס. '
                          'מפצלים, או שמוסיפים רשומה מנומקת — לא בשקט.')
    for name in sorted(set(base) - set(now)):
        warns.append(f'{name}: ברשימת הבסיס ואינו קיים יותר. מוחקים את הרשומה.')
    return errors, warns


def selftest():
    """גדילה מושתלת חייבת להיכשל, וקובץ קטן לא. בלי לגעת בקובץ אמיתי."""
    ok = True

    def expect(name, want_fail, now, base):
        nonlocal ok
        errors, warns = check(now=now, base=base)
        got = bool(errors)
        ok &= got == want_fail
        print(('✓' if got == want_fail else '✗'), name)

    expect('קובץ חדש מעל הסף הנמוך – נכשל', True, {'a.js': 31_000}, {})
    expect('קובץ חדש מתחת לסף – עובר', False, {'a.js': 29_000}, {})
    expect('קובץ ברשימת הבסיס שגדל – נכשל', True, {'a.js': 40_000}, {'a.js': 36_478})
    expect('קובץ מעל הסף הגבוה – נכשל גם עם רשומה', True, {'a.js': 52_000}, {'a.js': 52_000})
    expect('קובץ ברשימת הבסיס שירד – אזהרה, לא כשל', False, {'a.js': 30_000}, {'a.js': 36_478})
    return 0 if ok else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    errors, warns = check()
    for w in warns:
        print('ℹ', w)
    for e in errors:
        print('✗', e)
    if errors:
        print('סף גודל: נכשל')
        return 1
    print(f'סף גודל: עבר ({len(sizes())} קבצים ב-src/js; סף נמוך {LOW:,}, גבוה {HIGH:,})')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
