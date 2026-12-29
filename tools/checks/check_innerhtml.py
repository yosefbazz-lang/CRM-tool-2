"""בדיקת עמידות: אין כתיבה חדשה ל-innerHTML/outerHTML (= או +=), insertAdjacentHTML או document.write ב-src/js/.

המופעים של היום (קבועים בטקסט, בלי נתון של המשתמש) רשומים ב-innerhtml_baseline.txt.
מופע חדש — נכשל, גם אם הוא נראה תמים: כל innerHTML הוא פתח להזרקת HTML, ומי שמוסיף
אותו כותב במקום אחר (textContent או el()). רשומת בסיס שאינה קיימת יותר = אזהרה בלבד.

    python3 tools/checks/check_innerhtml.py              # בדיקה על src/js
    python3 tools/checks/check_innerhtml.py --selftest   # מופע מושתל חייב להיכשל
"""
import glob
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASELINE = os.path.join(HERE, 'innerhtml_baseline.txt')
# כתיבה ל-innerHTML או outerHTML (= או +=, לא השוואה ==), insertAdjacentHTML(, ו-document.write(ln)(.
# קריאה של outerHTML (למשל tail+=e.outerHTML) אינה כתיבה ואינה נתפסת.
PATTERN = re.compile(r'\.(?:inner|outer)HTML\s*\+?=(?!=)|\.insertAdjacentHTML\s*\(|\bdocument\.write(?:ln)?\s*\(')


def squash(text):
    return re.sub(r'\s+', ' ', text).strip()


def scan(folder):
    """מחזיר [(קובץ, שורה, מפתח)] לכל מופע. המפתח הוא השורה המכווצת, בלי מספר שורה."""
    found = []
    for path in sorted(glob.glob(os.path.join(folder, '*.js'))):
        with open(path, encoding='utf-8') as fh:
            for lineno, line in enumerate(fh, 1):
                if PATTERN.search(line):
                    found.append((os.path.basename(path), lineno, squash(line)))
    return found


def load_baseline(path=BASELINE):
    try:
        with open(path, encoding='utf-8') as fh:
            return [squash(l) for l in fh if l.strip() and not l.startswith('#')]
    except OSError:
        return []


def compare(found, baseline):
    """מחזיר (חדשים, מיושנים). חדשים = מופעים שאין להם רשומת בסיס."""
    left = list(baseline)
    new, stale = [], []
    for name, lineno, key in found:
        if key in left:
            left.remove(key)
        else:
            new.append((name, lineno, key))
    stale = left
    return new, stale


def run(folder=os.path.join(ROOT, 'src', 'js'), baseline_path=BASELINE):
    found = scan(folder)
    if not found:
        return 0, ['✓ אין innerHTML או insertAdjacentHTML ב-src/js/ — הכי טוב']
    new, stale = compare(found, load_baseline(baseline_path))
    lines = [f'מופעים ב-src/js/: {len(found)} | ברשימת הבסיס: {len(load_baseline(baseline_path))}']
    for name, lineno, key in new:
        lines.append(f'✗ מופע חדש: {name}:{lineno} — {key[:120]}')
    for key in stale:
        lines.append(f'! רשומת בסיס שאינה קיימת יותר (אפשר להסיר): {key[:120]}')
    if new:
        lines.append('כלל: במקום innerHTML — textContent, או el() שבונה רכיבים. נתון של המשתמש לא נכנס ל-HTML.')
        return 1, lines
    lines.append(f'✓ {len(found)} מופעים, כולם רשומים בבסיס, ובלי מופע חדש')
    return 0, lines


def selftest():
    bad = []
    allowed = "s.innerHTML='<b>סטטי</b>';"
    new_bad = "x.innerHTML='<img src=x onerror=alert(1)>'+שם;"
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'a.js'), 'w', encoding='utf-8') as fh:
            fh.write(allowed + '\n')
        base = os.path.join(d, 'base.txt')
        with open(base, 'w', encoding='utf-8') as fh:
            fh.write(squash(allowed) + '\n')
        rc, lines = run(d, base)
        if rc != 0:
            bad.append('מופע רשום בבסיס לא עבר')
        with open(os.path.join(d, 'a.js'), 'a', encoding='utf-8') as fh:
            fh.write(new_bad + '\n')
        rc, lines = run(d, base)
        if rc != 1:
            bad.append('מופע מושתל חדש לא הפיל את הבדיקה')
        if not any(l.startswith('✗ מופע חדש: a.js') for l in lines):
            bad.append('הדוח לא סימן את המופע המושתל')
        with open(os.path.join(d, 'c.js'), 'w', encoding='utf-8') as fh:
            fh.write("t.insertAdjacentHTML('beforeend','<i>x</i>');\n")
        rc, _ = run(d, base)
        if rc != 1:
            bad.append('insertAdjacentHTML חדש לא נתפס')
        # תיקון COORD (ביקורת 170/171): כל צורות הכתיבה האחרות, כל אחת לבד
        for i, (case, label) in enumerate([
                ("t.innerHTML += '<b>'+x+'</b>';", 'innerHTML +='),
                ("t.innerHTML+='<b>'+x+'</b>';", 'innerHTML+= צמוד'),
                ("t.outerHTML = '<p>'+x+'</p>';", 'outerHTML ='),
                ("document.write('<p>'+x+'</p>');", 'document.write'),
                ("document.writeln(x);", 'document.writeln')]):
            with tempfile.TemporaryDirectory() as d2:
                with open(os.path.join(d2, 'w.js'), 'w', encoding='utf-8') as fh:
                    fh.write(case + '\n')
                rc, _ = run(d2, base)
                if rc != 1:
                    bad.append(f'{label} לא נתפס')
        # השוואה וקריאה אינן כתיבה
        with tempfile.TemporaryDirectory() as d2:
            with open(os.path.join(d2, 'r.js'), 'w', encoding='utf-8') as fh:
                fh.write("if(t.innerHTML===''){}\nif(t.innerHTML == x){}\ntail+=e.outerHTML+'\\n';\nconst h=document.documentElement.outerHTML;\n")
            rc, lines2 = run(d2, base)
            if rc != 0:
                bad.append('השוואה או קריאה נתפסו כמופע: ' + ' | '.join(lines2))
    with tempfile.TemporaryDirectory() as d:
        rc, lines = run(d, os.path.join(d, 'אין-כזה.txt'))
        if rc != 0 or 'אין innerHTML' not in lines[0]:
            bad.append('תיקייה בלי מופעים לא דווחה כנקייה')
    if bad:
        print('הבדיקה נכשלה בבדיקה העצמית:')
        for b in bad:
            print(' -', b)
        return 1
    print('✓ בדיקת innerHTML: מופע חדש נופל, מופע רשום עובר, וגם += , outerHTML, insertAdjacentHTML ו-document.write נתפסים; השוואה וקריאה לא')
    return 0


def main(argv):
    if '--selftest' in argv:
        return selftest()
    rc, lines = run()
    print('\n'.join(lines))
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
