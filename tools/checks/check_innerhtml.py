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
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASELINE = os.path.join(HERE, 'innerhtml_baseline.txt')
# כתיבה ל-innerHTML או outerHTML (=, +=, ||=, ??= או &&=, לא השוואה ==), גם בסוגריים (el['innerHTML']=) וגם כשה-= בשורה הבאה;
# insertAdjacentHTML(, document.write(ln)(, setHTMLUnsafe( ו-createContextualFragment(.
# קריאה של outerHTML (למשל tail+=e.outerHTML) אינה כתיבה ואינה נתפסת. הסריקה על הקובץ כולו, לא שורה-שורה.
PATTERN = re.compile(
    r'(?:\.|\[\s*[\'"`])(?:inner|outer)HTML(?:[\'"`]\s*\])?\s*(?:\+|\|\||\?\?|&&)?=(?!=)'
    r'|\.insertAdjacentHTML\s*\(|\bdocument\s*\.\s*write(?:ln)?\s*\('
    r'|\.setHTMLUnsafe\s*\(|\.createContextualFragment\s*\(')


def squash(text):
    return re.sub(r'\s+', ' ', text).strip()


def scan(folder):
    """מחזיר [(קובץ, שורה, מפתח)] לכל מופע, בכל קובצי ה-js בתיקייה ובתתי-התיקיות.
    המפתח הוא השורה המכווצת שבה המופע מתחיל, בלי מספר שורה."""
    found = []
    for path in sorted(glob.glob(os.path.join(folder, '**', '*.js'), recursive=True)):
        with open(path, encoding='utf-8') as fh:
            text = fh.read()
        lines = text.split('\n')
        seen = set()
        for m in PATTERN.finditer(text):
            lineno = text.count('\n', 0, m.start()) + 1
            if lineno in seen:
                continue
            seen.add(lineno)
            found.append((os.path.relpath(path, folder), lineno, squash(lines[lineno - 1])))
    return found


def load_baseline(path=BASELINE):
    try:
        with open(path, encoding='utf-8') as fh:
            return [squash(l) for l in fh if l.strip() and not l.startswith('#')]
    except OSError:
        return []


def base_baseline(ref=None):
    """רשימת הבסיס כפי שהיא בענף הבסיס (git show).
    None: הקובץ עוד לא קיים בבסיס (ה-PR שמכניס אותו), או שאין git מחוץ ל-CI.
    ב-CI (GITHUB_ACTIONS), כשאי אפשר לקרוא את הבסיס, נכשלים ולא מדלגים (ביקורת 8191913401)."""
    ref = ref or os.environ.get('INNERHTML_BASE_REF') or 'origin/main'
    in_ci = bool(os.environ.get('GITHUB_ACTIONS'))
    try:
        ok_ref = subprocess.run(['git', '-C', ROOT, 'rev-parse', '--verify', '--quiet', ref + '^{commit}'],
                                capture_output=True, text=True, timeout=30).returncode == 0
        r = subprocess.run(['git', '-C', ROOT, 'show', f'{ref}:tools/checks/innerhtml_baseline.txt'],
                           capture_output=True, text=True, timeout=30) if ok_ref else None
    except (OSError, subprocess.SubprocessError):
        if in_ci:
            raise SystemExit('✗ אין git ב-CI: אי אפשר לבדוק שרשימת הבסיס לא גדלה')
        return None
    if not ok_ref:
        if in_ci:
            raise SystemExit(f'✗ ענף הבסיס {ref} לא נמצא ב-CI (fetch-depth?): אי אפשר לבדוק שרשימת הבסיס לא גדלה')
        return None
    if r.returncode != 0:
        return None  # הענף קיים והקובץ עוד לא נמצא בו: ה-PR שמכניס את הבדיקה
    return [squash(l) for l in r.stdout.splitlines() if l.strip() and not l.startswith('#')]


def added_entries(head, base):
    """רשומות שנוספו לרשימה מול הבסיס. הרשימה יכולה רק להתקצר באותו PR (ביקורת PR171, 8191447297)."""
    left = list(base)
    out = []
    for k in head:
        if k in left:
            left.remove(k)
        else:
            out.append(k)
    return out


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


def run(folder=os.path.join(ROOT, 'src', 'js'), baseline_path=BASELINE, base=None):
    """base: רשימת הבסיס מענף הבסיס (ראו base_baseline). רשומה שנוספה באותו PR נכשלת."""
    head = load_baseline(baseline_path)
    added = added_entries(head, base) if base is not None else []
    found = scan(folder)
    lines = []
    for key in added:
        lines.append(f'✗ רשומה חדשה ברשימת הבסיס באותו PR (PR לא מאשר את עצמו; הוספה = PR נפרד עם ביקורת): {key[:120]}')
    if not found:
        lines.insert(0, '✓ אין innerHTML או insertAdjacentHTML ב-src/js/ — הכי טוב')
        return (1 if added else 0), lines
    new, stale = compare(found, head)
    lines.insert(0, f'מופעים ב-src/js/: {len(found)} | ברשימת הבסיס: {len(head)}')
    for name, lineno, key in new:
        lines.append(f'✗ מופע חדש: {name}:{lineno} — {key[:120]}')
    for key in stale:
        lines.append(f'! רשומת בסיס שאינה קיימת יותר (אפשר להסיר): {key[:120]}')
    if new or added:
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
        # ביקורת PR171 (8191447297): סוגריים, = בשורה הבאה, setHTMLUnsafe, createContextualFragment, תת-תיקייה
        for case, label, sub in [
                ("el['innerHTML']=name;", "['innerHTML']=", ''),
                ('el["outerHTML"] += name;', '["outerHTML"] +=', ''),
                ("y.innerHTML\n  = name;", '= בשורה הבאה', ''),
                ("r.setHTMLUnsafe(name);", 'setHTMLUnsafe', ''),
                ("a.innerHTML ||= name;", '||=', ''),
                ("a.innerHTML ??= name;", '??=', ''),
                ("a.innerHTML &&= name;", '&&=', ''),
                ("document.createRange().createContextualFragment(name);", 'createContextualFragment', ''),
                ("t.innerHTML = name;", 'תת-תיקייה', 'sub')]:
            with tempfile.TemporaryDirectory() as d2:
                os.makedirs(os.path.join(d2, sub), exist_ok=True)
                with open(os.path.join(d2, sub, 'w.js'), 'w', encoding='utf-8') as fh:
                    fh.write(case + '\n')
                rc, _ = run(d2, base)
                if rc != 1:
                    bad.append(f'{label} לא נתפס')
        # הרשימה יכולה רק להתקצר: רשומה שנוספה באותו PR נכשלת, והסרת רשומה עוברת
        with tempfile.TemporaryDirectory() as d2:
            with open(os.path.join(d2, 'a.js'), 'w', encoding='utf-8') as fh:
                fh.write(allowed + '\n' + new_bad + '\n')
            hb = os.path.join(d2, 'head.txt')
            with open(hb, 'w', encoding='utf-8') as fh:
                fh.write(squash(allowed) + '\n' + squash(new_bad) + '\n')
            rc, lines2 = run(d2, hb, base=[squash(allowed)])
            if rc != 1 or not any('רשומה חדשה ברשימת הבסיס' in l for l in lines2):
                bad.append('רשומה שנוספה לרשימה באותו PR לא הפילה את הבדיקה')
            with open(os.path.join(d2, 'a.js'), 'w', encoding='utf-8') as fh:
                fh.write(allowed + '\n')
            with open(hb, 'w', encoding='utf-8') as fh:
                fh.write(squash(allowed) + '\n')
            rc, _ = run(d2, hb, base=[squash(allowed), squash(new_bad)])
            if rc != 0:
                bad.append('הסרת רשומה מהרשימה הפילה את הבדיקה')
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
    print('✓ בדיקת innerHTML: מופע חדש נופל, מופע רשום עובר, וגם +=, ||=, ??=, &&=, סוגריים, = בשורה הבאה, outerHTML, insertAdjacentHTML, document.write, setHTMLUnsafe ו-createContextualFragment נתפסים, גם בתת-תיקייה; רשומה שנוספה לרשימה באותו PR נופלת; השוואה וקריאה לא')
    return 0


def main(argv):
    if '--selftest' in argv:
        return selftest()
    base = base_baseline()
    if base is None:
        print('! אין רשימת בסיס מענף הבסיס (אין git או שהקובץ חדש) — בודק רק את המופעים')
    rc, lines = run(base=base)
    print('\n'.join(lines))
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
