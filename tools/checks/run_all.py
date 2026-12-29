"""מריץ את כל בדיקות השפיות הסטטיות ב-tools/checks/ (check_*.py). בלי דפדפן ובלי רשת.

כל בדיקה חייבת לתמוך בשני מצבים:
    python3 tools/checks/check_x.py            # בדיקה על המאגר, 0 = עבר
    python3 tools/checks/check_x.py --selftest  # הבדיקה עצמה נכשלת על מקרה מושתל

מריצים: python3 tools/checks/run_all.py             # בדיקה עצמית לכל בדיקה, ואז כולן
        python3 tools/checks/run_all.py --selftest  # בדיקת המריץ עצמו (מושתל שנכשל נתפס)
"""
import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def check_files(folder=HERE):
    return sorted(glob.glob(os.path.join(folder, 'check_*.py')))


def run_one(path, *args):
    r = subprocess.run([sys.executable, path, *args], capture_output=True, text=True, cwd=ROOT)
    return r.returncode, (r.stdout + r.stderr).strip()


def run_all(folder=HERE):
    """מחזיר (rc, שורות דוח). rc=0 רק אם כל הבדיקות עברו את הבדיקה העצמית שלהן ואת עצמן."""
    files = check_files(folder)
    if not files:
        return 0, ['אין בדיקות סטטיות ב-tools/checks (check_*.py)']
    lines, failed = [], 0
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
    lines.append(f"סה\"כ: {len(files)} בדיקות, {len(files) - failed} עברו, {failed} נכשלו")
    return (0 if failed == 0 else 1), lines


def selftest():
    """מוכיח שהמריץ לא "עובר בשקט": מושתל שנכשל נתפס, ותקין עובר."""
    checks = [('check_ok.py', 'import sys\nsys.exit(0)\n'),
              ('check_boom.py', 'import sys\nsys.exit(1)\n')]
    bad = []
    with tempfile.TemporaryDirectory() as d:
        for name, body in checks:
            with open(os.path.join(d, name), 'w', encoding='utf-8') as fh:
                fh.write(body)
        rc, lines = run_all(d)
        if rc != 1:
            bad.append('בדיקה כושלת לא הפילה את המריץ')
        if not any(l.startswith('✗ check_boom.py') for l in lines):
            bad.append('הדוח לא סימן את הבדיקה הכושלת')
        if not any(l.startswith('✓ check_ok.py') for l in lines):
            bad.append('הדוח לא סימן את הבדיקה התקינה')
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'check_ok.py'), 'w', encoding='utf-8') as fh:
            fh.write('import sys\nsys.exit(0)\n')
        rc, _ = run_all(d)
        if rc != 0:
            bad.append('בדיקה תקינה לבדה לא עברה')
    with tempfile.TemporaryDirectory() as d:
        rc, lines = run_all(d)
        if rc != 0 or 'אין בדיקות' not in lines[0]:
            bad.append('תיקייה בלי בדיקות לא דווחה במפורש')
    if bad:
        print('המריץ נכשל בבדיקה העצמית:')
        for b in bad:
            print(' -', b)
        return 1
    print('✓ המריץ: מושתל שנכשל נתפס, תקין עובר, ואין בדיקות מדווח במפורש')
    return 0


def main(argv):
    if '--selftest' in argv:
        return selftest()
    rc, lines = run_all()
    print('\n'.join(lines))
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
