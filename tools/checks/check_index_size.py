"""בדיקת ניצול משאבים: index.html לא גדל ביותר מ-5% מול main בלי הסבר בתיאור ה-PR.

index.html נבנה מ-src/ ומתפרסם לכלי החי. כל עלייה בגודלו היא עלייה בזמן הטעינה
אצל המשתמש, ולכן עלייה של יותר מ-5% צריכה להיות מוסברת בכתב, לא לגלות אותה בדיעבד.

    python3 tools/checks/check_index_size.py                 # מול origin/main
    python3 tools/checks/check_index_size.py --base <ref>
    python3 tools/checks/check_index_size.py --selftest

ההסבר נקרא מתיאור ה-PR (GITHUB_EVENT_PATH) או מ---why "…" בהרצה מקומית,
וחייב להיות שורה שמתחילה ב"הסבר-גדילה:".
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LIMIT = 0.05
MARK = re.compile(r'^\s*הסבר-גדילה:\s*\S', re.M)


def size_of(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return None


def git_size(ref, name='index.html', cwd=ROOT):
    try:
        out = subprocess.run(['git', 'show', f'{ref}:{name}'], cwd=cwd,
                             capture_output=True)
        return len(out.stdout) if out.returncode == 0 else None
    except OSError:
        return None


def pr_body():
    """תיאור ה-PR: מ---why, או מ-GITHUB_EVENT_PATH (pull_request.body)."""
    for arg in sys.argv[1:]:
        if arg.startswith('--why='):
            return arg.split('=', 1)[1]
    path = os.environ.get('GITHUB_EVENT_PATH')
    if path and os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as fh:
                return json.load(fh).get('pull_request', {}).get('body') or ''
        except (OSError, ValueError):
            return ''
    return ''


def verdict(cur, base, body):
    """מחזיר (rc, שורות)."""
    if cur is None:
        return 1, ['✗ index.html לא נמצא — אין מה לבדוק']
    if base is None:
        return 1, ['✗ אין בסיס להשוואה (origin/main) — הבדיקה לא רצה, וזה לא "עבר"']
    growth = (cur - base) / base
    pct = f'{growth * 100:+.2f}%'
    lines = [f'index.html: {cur:,} בייט מול {base:,} בייט ב-main ({pct})']
    if growth <= LIMIT:
        lines.append(f'✓ בתוך התקרה ({LIMIT * 100:.0f}%)')
        return 0, lines
    if MARK.search(body or ''):
        lines.append('✓ מעל התקרה, ויש הסבר בכתב בתיאור ה-PR ("הסבר-גדילה: …")')
        return 0, lines
    lines.append(f'✗ מעל התקרה ({LIMIT * 100:.0f}%) בלי הסבר. הוסיפו בתיאור ה-PR שורה: '
                 f'"הסבר-גדילה: <מה נוסף ולמה>" — או הקטינו את index.html.')
    return 1, lines


def run(base='origin/main', root=ROOT):
    return verdict(size_of(os.path.join(root, 'index.html')), git_size(base, cwd=root), pr_body())


def selftest():
    bad = []
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'index.html')
        open(p, 'w').write('x' * 1000)
        os.makedirs(os.path.join(d, '.git'), exist_ok=True)
        rc, _ = verdict(1000, 1000, '')
        if rc != 0:
            bad.append('בלי גדילה לא עבר')
        rc, _ = verdict(1040, 1000, '')
        if rc != 0:
            bad.append('גדילה של 4% לא עברה')
        rc, lines = verdict(1100, 1000, '')
        if rc != 1 or 'בלי הסבר' not in lines[-1]:
            bad.append('גדילה של 10% בלי הסבר לא נכשלה')
        rc, _ = verdict(1100, 1000, 'סתם טקסט\nהסבר-גדילה: נוסף כפתור שמור\nעוד טקסט')
        if rc != 0:
            bad.append('גדילה מוסברת לא עברה')
        rc, _ = verdict(1100, 1000, 'הסבר-גדילה:')
        if rc != 1:
            bad.append('"הסבר-גדילה:" בלי תוכן התקבל')
        rc, _ = verdict(1000, None, '')
        if rc != 1:
            bad.append('בלי בסיס הבדיקה לא נכשלה (בדיקה שלא רצה אינה "עבר")')
        rc, _ = verdict(None, 1000, '')
        if rc != 1:
            bad.append('בלי index.html לא נכשלה')
    if bad:
        print('הבדיקה נכשלה בבדיקה העצמית:')
        for b in bad:
            print(' -', b)
        return 1
    print('✓ בדיקת גודל index.html: 4% עובר, 10% נופל, הסבר מתועד מציל, בלי בסיס נופל')
    return 0


def main(argv):
    if '--selftest' in argv:
        return selftest()
    base = 'origin/main'
    for i, a in enumerate(argv):
        if a == '--base' and i + 1 < len(argv):
            base = argv[i + 1]
    rc, lines = run(base)
    print('\n'.join(lines))
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
