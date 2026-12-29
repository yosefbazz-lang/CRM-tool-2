"""מריץ את כל בדיקות השפיות הסטטיות ב-tools/checks/ (check_*.py). בלי דפדפן ובלי רשת.

כל בדיקה חייבת לתמוך בשני מצבים:
    python3 tools/checks/check_x.py            # בדיקה על המאגר, 0 = עבר
    python3 tools/checks/check_x.py --selftest  # הבדיקה עצמה נכשלת על מקרה מושתל

מריצים: python3 tools/checks/run_all.py             # בדיקה עצמית לכל בדיקה, ואז כולן
        python3 tools/checks/run_all.py --selftest  # בדיקת המריץ עצמו (מושתל שנכשל נתפס)

הרשימה הצפויה (expected_checks.txt, שם קובץ בשורה): כל בדיקה ברשימה חייבת להיות קיימת, וכל check_*.py
בתיקייה חייב להופיע ברשימה. מול ענף הבסיס (git show) הרשימה יכולה רק לגדול: הסרה של בדיקה
באותו PR נכשלת (חוות דעת שנייה PR170, 8191424968). כל בדיקה רצה עם python3 -I.
"""
import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
EXPECTED = 'expected_checks.txt'
EXPECTED_REL = 'tools/checks/' + EXPECTED


def parse_expected(text):
    return sorted({l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith('#')})


def load_expected(folder=HERE):
    """None אם אין קובץ רשימה בתיקייה."""
    try:
        with open(os.path.join(folder, EXPECTED), encoding='utf-8') as fh:
            return parse_expected(fh.read())
    except OSError:
        return None


def base_expected(ref=None):
    """הרשימה כפי שהיא בענף הבסיס. None אם הקובץ עוד לא קיים שם או שאין git."""
    ref = ref or os.environ.get('CHECKS_BASE_REF') or 'origin/main'
    try:
        r = subprocess.run(['git', '-C', ROOT, 'show', f'{ref}:{EXPECTED_REL}'],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return parse_expected(r.stdout) if r.returncode == 0 else None


def check_files(folder=HERE):
    return sorted(glob.glob(os.path.join(folder, 'check_*.py')))


def run_one(path, *args):
    r = subprocess.run([sys.executable, '-I', path, *args], capture_output=True, text=True, cwd=ROOT)
    return r.returncode, (r.stdout + r.stderr).strip()


def run_all(folder=HERE, base=None):
    """מחזיר (rc, שורות דוח). rc=0 רק אם הרשימה הצפויה קיימת ותואמת, וכל הבדיקות עברו את הבדיקה העצמית
    שלהן ואת עצמן. base: הרשימה מענף הבסיס (base_expected), או None כשאין."""
    files = check_files(folder)
    names = sorted(os.path.basename(f) for f in files)
    expected = load_expected(folder)
    lines, failed = [], 0
    if expected is None:
        return 1, [f'✗ אין {EXPECTED} ב-tools/checks: בלי רשימה צפויה אי אפשר לדעת אם בדיקה נמחקה']
    for n in expected:
        if n not in names:
            failed += 1
            lines.append(f'✗ {n}: ברשימה הצפויה, אבל הקובץ חסר (בדיקה שנמחקה או שהשם שלה השתנה)')
    for n in names:
        if n not in expected:
            failed += 1
            lines.append(f'✗ {n}: קיים בתיקייה, אבל לא ברשימה הצפויה (בדיקה חדשה נכנסת לרשימה באותו PR)')
    for n in (base or []):
        if n not in expected:
            failed += 1
            lines.append(f'✗ {n}: הוסר מהרשימה מול ענף הבסיס. הרשימה יכולה רק לגדול; הסרה של בדיקה = PR נפרד עם החלטה')
    if not files:
        lines.insert(0, f'אין בדיקות סטטיות ב-tools/checks (check_*.py), והרשימה הצפויה ריקה')
        return (0 if failed == 0 else 1), lines
    for path in files:
        name = os.path.basename(path)
        rc_self, out_self = run_one(path, '--selftest')
        rc_main, out_main = run_one(path)
        ok = rc_self == 0 and rc_main == 0
        failed += 0 if ok else 1
        lines.append(f"{'✓' if ok else '✗'} {name}: בדיקה עצמית rc={rc_self}, בדיקה rc={rc_main}")
        for out in (out_self, out_main):
            if out:
                lines += ['    ' + l for l in out.splitlines()[-6:]]
    lines.append(f"סה\"כ: {len(files)} בדיקות (צפויות {len(expected)}), {failed} כשלים")
    return (0 if failed == 0 else 1), lines


def selftest():
    """מוכיח שהמריץ לא "עובר בשקט": מושתל שנכשל נתפס, תקין עובר, ובדיקה שנמחקה או שהוסרה מהרשימה נתפסת."""
    ok_body, boom_body = 'import sys\nsys.exit(0)\n', 'import sys\nsys.exit(1)\n'
    bad = []

    def make(d, checks, expected):
        for name, body in checks:
            with open(os.path.join(d, name), 'w', encoding='utf-8') as fh:
                fh.write(body)
        if expected is not None:
            with open(os.path.join(d, EXPECTED), 'w', encoding='utf-8') as fh:
                fh.write('# רשימה צפויה\n' + ''.join(n + '\n' for n in expected))

    def case(label, checks, expected, want_rc, base=None, want_line=None):
        with tempfile.TemporaryDirectory() as d:
            make(d, checks, expected)
            rc, lines = run_all(d, base=base)
            if rc != want_rc:
                bad.append(f'{label}: rc={rc}, צפוי {want_rc}')
            if want_line and not any(l.startswith(want_line) for l in lines):
                bad.append(f'{label}: חסרה השורה "{want_line}"')

    case('בדיקה כושלת', [('check_ok.py', ok_body), ('check_boom.py', boom_body)],
         ['check_ok.py', 'check_boom.py'], 1, want_line='✗ check_boom.py')
    case('בדיקה תקינה לבדה', [('check_ok.py', ok_body)], ['check_ok.py'], 0, want_line='✓ check_ok.py')
    case('תיקייה ריקה עם רשימה ריקה', [], [], 0, want_line='אין בדיקות')
    case('אין קובץ רשימה', [('check_ok.py', ok_body)], None, 1, want_line='✗ אין ' + EXPECTED)
    case('תיקייה ריקה בלי קובץ רשימה', [], None, 1, want_line='✗ אין ' + EXPECTED)
    case('בדיקה שנמחקה', [('check_ok.py', ok_body)], ['check_ok.py', 'check_gone.py'], 1,
         want_line='✗ check_gone.py')
    case('כל הבדיקות נמחקו', [], ['check_ok.py'], 1, want_line='✗ check_ok.py')
    case('בדיקה שלא ברשימה', [('check_ok.py', ok_body), ('check_new.py', ok_body)], ['check_ok.py'], 1,
         want_line='✗ check_new.py')
    case('בדיקה ורשומה שהוסרו יחד מול הבסיס', [('check_ok.py', ok_body)], ['check_ok.py'], 1,
         base=['check_ok.py', 'check_gone.py'], want_line='✗ check_gone.py')
    case('בדיקה שנוספה מול הבסיס', [('check_ok.py', ok_body), ('check_new.py', ok_body)],
         ['check_ok.py', 'check_new.py'], 0, base=['check_ok.py'])
    case('הרצה עם -I', [('check_iso.py', 'import sys\nsys.exit(0 if sys.flags.isolated else 1)\n')],
         ['check_iso.py'], 0, want_line='✓ check_iso.py')
    if bad:
        print('המריץ נכשל בבדיקה העצמית:')
        for b in bad:
            print(' -', b)
        return 1
    print('✓ המריץ: מושתל שנכשל נתפס, תקין עובר, רשימה ריקה מדווחת במפורש, ובדיקה שנמחקה, שלא ברשימה '
          'או שהוסרה מהרשימה מול הבסיס נתפסת; כל בדיקה רצה עם -I (11 מקרים)')
    return 0


def main(argv):
    if '--selftest' in argv:
        return selftest()
    base = base_expected()
    if base is None:
        print(f'! אין {EXPECTED} בענף הבסיס (הקובץ חדש או שאין git): בודק בלי השוואה לבסיס')
    rc, lines = run_all(base=base)
    print('\n'.join(lines))
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
