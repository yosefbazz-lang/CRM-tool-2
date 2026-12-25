"""שער בנייה ל-PR: שינוי ב-src/ (או ב-tools/build.py) מחייב index.html מעודכן באותו PR.

  python3 tools/build_sync.py [BASE HEAD]   # ב-CI: env BASE / HEAD_SHA
  python3 tools/build_sync.py --selftest    # חמישה מצבים על מאגר זמני; בלי דפדפן, פחות משנייה

למה: #102 נכנס ל-main ירוק (ריצה 51531638398) והפיל את main. הבדיקה הישנה דילגה על
"index.html תואם ל-src/" ברגע שהקובץ לא הופיע ב-diff, ולכן שינוי מקור בלי בנייה עבר בשקט.
התיקון: אין דילוג. שינוי מקור בלי הקובץ הבנוי = אדום; שינוי מקור עם הקובץ = build.py --check.
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_OWNERS = ('src/', 'tools/build.py')


def changed_files(root, base, head):
    r = subprocess.run(['git', 'diff', '--name-only', base, head], cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return [f for f in r.stdout.split('\n') if f.strip()]


def decide(root, base, head):
    """מחזיר (קוד יציאה, הסבר). 0 = מותר, 1 = חסום."""
    files = changed_files(root, base, head)
    if files is None:
        return 1, 'לא הצלחתי לקרוא את ההפרש בין %s ל-%s' % (base[:8], head[:8])
    src = [f for f in files if f.startswith(SRC_OWNERS[0]) or f == SRC_OWNERS[1]]
    has_index = 'index.html' in files
    if not src and not has_index:
        return 0, 'אין שינוי במקור (src/, tools/build.py) – אין מה לבנות מחדש (%d קבצים בהפרש)' % len(files)
    if src and not has_index:
        return 1, ('שינוי במקור בלי index.html ב-PR (%s). הקובץ הבנוי לא יתעדכן, וזה בדיוק מה שהפיל את main '
                   'אחרי #102. התיקון: python3 tools/build.py, והוספת index.html לאותו PR.' % ', '.join(src[:4]))
    r = subprocess.run([sys.executable, 'tools/build.py', '--check'], cwd=root, capture_output=True, text=True)
    out = (r.stdout.strip() or r.stderr.strip()).replace('\n', ' ')
    if r.returncode != 0:
        return 1, out if out.startswith('index.html') else 'index.html לא תואם ל-src/: ' + out
    if src:
        return 0, 'index.html תואם ל-src/, והשינוי במקור ובקובץ הבנוי באותו PR ✓'
    return 0, 'index.html השתנה בלי שינוי במקור והוא פלט מדויק של הבנייה ✓'


def fast_path_guard(root):
    """המסלול המהיר (tests/fast_path.py) לא רשאי להתיר שינוי מקור או את הקובץ הבנוי.
    אם הרשימה תורחב שם, השער הזה היה מדולג – ולכן הבדיקה העצמית נכשלת מיד."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('fast_path', os.path.join(root, 'tests', 'fast_path.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return [x for x in ('src/js/12-fixmode.js', 'tools/build.py', 'index.html') if m.allowed(x)]


def _git(root, *a):
    subprocess.run(['git', *a], cwd=root, check=True, capture_output=True)


FAKE_BUILD = '''import sys, os
out = ''.join(open(os.path.join('src', f)).read() for f in sorted(os.listdir('src')))
if '--check' in sys.argv:
    if open('index.html').read() != out:
        print('index.html לא תואם ל-src/.'); sys.exit(1)
    print('index.html תואם ל-src/ ✓'); sys.exit(0)
open('index.html', 'w').write(out)
'''


def _write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text)


def _commit(root, msg):
    _git(root, 'add', '-A')
    _git(root, 'commit', '-q', '-m', msg)
    return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, text=True).stdout.strip()


def selftest():
    import tempfile, shutil
    base = tempfile.mkdtemp(prefix='build-sync-')
    try:
        _git(base, 'init', '-q')
        _git(base, 'config', 'user.name', 'selftest')
        _git(base, 'config', 'user.email', 'selftest@example.com')
        _write(base, 'tools/build.py', FAKE_BUILD)
        _write(base, 'src/a.js', 'a\n')
        _write(base, 'index.html', 'a\n')
        _write(base, 'notes/x.md', '# doc\n')
        start = _commit(base, 'start')

        cases = []

        def run(name, mutate, want):
            _git(base, 'checkout', '-q', start)
            mutate()
            head = _commit(base, name)
            code, why = decide(base, start, head)
            ok = code == want
            cases.append(ok)
            print(('✓' if ok else '✗'), name, '→', 'מותר' if code == 0 else 'חסום', '|', why)

        run('1. מסמך בלבד – אין מה לבנות', lambda: _write(base, 'notes/y.md', '# y\n'), 0)
        run('2. שינוי מקור בלי index.html – חסום', lambda: _write(base, 'src/a.js', 'b\n'), 1)
        run('3. שינוי מקור עם בנייה מחדש – מותר',
            lambda: (_write(base, 'src/a.js', 'c\n'), _write(base, 'index.html', 'c\n')), 0)
        run('4. שינוי מקור עם קובץ בנוי ישן – חסום',
            lambda: (_write(base, 'src/a.js', 'd\n'), _write(base, 'index.html', 'בנוי ישן\n')), 1)
        run('5. index.html שנערך ביד בלי שינוי מקור – חסום', lambda: _write(base, 'index.html', 'zzz\n'), 1)

        # המצב ההיסטורי: אותו קלט שהפיל את main. הלוגיקה הישנה החזירה "מותר" — ולכן #102 עבר ירוק.
        _git(base, 'checkout', '-q', start)
        _write(base, 'src/a.js', 'e\n')
        head = _commit(base, '6. מקרה #102')
        old_code = 0 if 'index.html' not in (changed_files(base, start, head) or []) else 1
        new_code, why = decide(base, start, head)
        ok = old_code == 0 and new_code == 1
        cases.append(ok)
        print(('✓' if ok else '✗'), '6. מקרה #102: הלוגיקה הישנה מתירה (%d), החדשה חוסמת (%d)' % (old_code, new_code), '|', why)

        # הכרעה 3 (25/12): המסלול המהיר לא מתיר src/, tools/build.py או index.html. אם יורחב – כאן אדום.
        loose = fast_path_guard(ROOT)
        ok = not loose
        cases.append(ok)
        print(('✓' if ok else '✗'), '7. המסלול המהיר לא מתיר שינוי מקור או את הקובץ הבנוי'
              + ('' if ok else ' – מתיר: ' + ', '.join(loose)))

        print('הבדיקה העצמית:', 'עברה' if all(cases) else 'נכשלה')
        return 0 if all(cases) else 1
    finally:
        shutil.rmtree(base, ignore_errors=True)


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        return selftest()
    base = args[0] if len(args) > 0 else os.environ.get('BASE', '')
    head = args[1] if len(args) > 1 else (os.environ.get('HEAD_SHA') or os.environ.get('HEAD') or '')
    if not base or not head or set(base) == {'0'}:
        print('שער בנייה: אין BASE/HEAD (הפעלה ידנית או אירוע שאינו PR) – אין מה לבדוק')
        return 0
    code, why = decide(ROOT, base, head)
    print(('✗ ' if code else '✓ ') + why)
    return code


if __name__ == '__main__':
    sys.exit(main())
