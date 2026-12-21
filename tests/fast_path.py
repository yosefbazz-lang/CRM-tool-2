"""מסלול מהיר לבדיקות: PR שלא נוגע בכלי (דרך א, Issue #14, תגובה 7914093564).

הכלי (index.html) נבנה רק מ-src/ (tools/build.py). לכן ב-PR שכל הקבצים שהשתנו בו הם מסמכים
מהרשימה המפורשת למטה, הכלי שנבדק זהה בדיוק לזה שבבסיס, ואין טעם להריץ עליו שוב 30 דקות של דפדפן.

הכלל, בכוונה מחמיר: מסלול מהיר רק אם **כל** קובץ שהשתנה ברשימה המותרת, והוא קובץ רגיל.
כל דבר אחר מריץ את כל הבדיקות: קובץ מחוץ לרשימה, מחיקה או העברה מ-src/ (בלי זיהוי העברות,
ולכן גם המקום הישן נבדק), קישור סמלי, תת-מאגר, שם קובץ חשוד, אין שינויים בכלל, או שגיאה בקריאת השינויים.

ב-tests.yml וב-layout.yml הסקריפט הזה נלקח **מהגרסה הקודמת** (git show BASE:tests/fast_path.py),
כדי ש-PR לא יוכל לשנות לעצמו את הכלל. כשאין אותו בגרסה הקודמת – מסלול מלא.

שימוש:
  python tests/fast_path.py BASE_SHA HEAD_SHA   כותב fast=true או fast=false ל-$GITHUB_OUTPUT (ומדפיס הסבר)
  python tests/fast_path.py --selftest          בדיקה עצמית של הכלל, בלי git
"""
import os, re, subprocess, sys

# הרשימה המפורשת. רק מסמכים שלא נכנסים לכלי. להוסיף כאן רק אחרי בדיקה ש-tools/build.py לא קורא אותם.
ALLOWED_ROOT = {'AGENTS.md', 'CLAUDE.md', 'README.md'}
ALLOWED_DOCS = re.compile(r'^docs/(?:[A-Za-z0-9א-ת._+-]+/)*[A-Za-z0-9א-ת._+-]+\.md$')
# מסמכים שבדיקה קוראת – לא מותרים, גם אם הם ב-docs. T93 ב-tests/test.py קורא את docs/implog-archive-*.md.
# הבדיקה העצמית סורקת את tests/ ואת tools/ ונכשלת אם בדיקה קוראת מסמך שעוד מותר כאן.
DENIED_DOCS = re.compile(r'^docs/implog-archive-[^/]*\.md$')
# חריג מתועד (PR #32, #14 7920945812): בדיקות שקוראות מסמכים מותרים, ולכן **רצות בכל מסלול**, גם במהיר.
# כל אחת חייבת להופיע ב-.github/workflows/tests.yml בשלב שאין לו תנאי (if). הבדיקה העצמית בודקת את זה,
# ונכשלת אם מישהו מוסיף לשלב תנאי – אחרת PR של מסמכים בלבד היה עובר בשניות בלי שהבדיקה רצה.
ALWAYS_RUN = ('tests/rules_fidelity.py', 'tests/rules_fidelity_selftest.py')
REGULAR_MODES = {'100644', '000000'}  # קובץ רגיל; 000000 = הצד שלא קיים (הוספה או מחיקה)


def allowed(path):
    if not path or '\n' in path or '\\' in path or path.startswith('/'):
        return False
    if any(part in ('', '.', '..') for part in path.split('/')):
        return False
    if DENIED_DOCS.match(path):
        return False
    return path in ALLOWED_ROOT or bool(ALLOWED_DOCS.match(path))


def decide(changes):
    """changes: רשימת (מצב ישן, מצב חדש, נתיב). מחזיר (מהיר?, סיבה)."""
    if not changes:
        return False, 'לא נמצאו שינויים – מסלול מלא (לא ידוע אינו עבר)'
    for old, new, path in changes:
        if old not in REGULAR_MODES or new not in REGULAR_MODES:
            return False, f'{path}: לא קובץ רגיל (מצב {old}→{new}) – מסלול מלא'
        if not allowed(path):
            return False, f'{path}: מחוץ לרשימת המסמכים המותרים – מסלול מלא'
    return True, f'כל {len(changes)} הקבצים שהשתנו הם מסמכים מהרשימה – מסלול מהיר'


def parse_raw(out):
    """פלט של git diff --raw -z --no-renames: ':old new sha sha STATUS\\0path\\0' לכל קובץ."""
    parts = out.split('\0')
    changes, i = [], 0
    while i < len(parts) and parts[i]:
        meta = parts[i]
        if not meta.startswith(':') or i + 1 >= len(parts):
            raise ValueError('פלט git לא צפוי: ' + meta[:80])
        f = meta[1:].split()
        if len(f) < 5 or f[4][0] in 'RC':
            raise ValueError('פלט git לא צפוי: ' + meta[:80])
        changes.append((f[0], f[1], parts[i + 1]))
        i += 2
    return changes


def selftest():
    F, N, M = '100644', '000000', '100755'
    cases = [
        ('מסמך אחד ב-docs', [(F, F, 'docs/STATE.md')], True),
        ('מסמך חדש בתת-תיקייה', [(N, F, 'docs/rules/I-032.md')], True),
        ('מחיקת מסמך', [(F, N, 'docs/old.md')], True),
        ('AGENTS.md ו-CLAUDE.md', [(F, F, 'AGENTS.md'), (F, F, 'CLAUDE.md')], True),
        ('README.md', [(F, F, 'README.md')], True),
        ('מסמך וקוד יחד', [(F, F, 'docs/STATE.md'), (F, F, 'src/js/00-start.js')], False),
        ('קוד בלבד', [(F, F, 'src/js/11-mail.js')], False),
        ('md בתוך src (נכנס לכלי)', [(F, F, 'src/implog.md')], False),
        ('index.html', [(F, F, 'index.html')], False),
        ('צילומי בסיס', [(F, F, 'tests/baseline/home-1800.png')], False),
        ('בדיקות', [(F, F, 'tests/test.py')], False),
        ('הכלל עצמו', [(F, F, 'tests/fast_path.py')], False),
        ('הגדרות הבדיקות', [(F, F, '.github/workflows/tests.yml')], False),
        ('כלי הבנייה', [(F, F, 'tools/build.py')], False),
        ('מסמך שאינו md ב-docs', [(F, F, 'docs/shot.png')], False),
        ('md אחר בשורש', [(F, F, 'NOTES.md')], False),
        ('אותיות גדולות', [(F, F, 'Docs/STATE.md')], False),
        ('סיומת מטעה', [(F, F, 'docs/x.md.js')], False),
        ('נתיב עם ..', [(F, F, 'docs/../src/x.md')], False),
        ('קישור סמלי ב-docs', [(N, '120000', 'docs/link.md')], False),
        ('קובץ הרצה ב-docs', [(F, M, 'docs/run.md')], False),
        ('תת-מאגר', [(N, '160000', 'docs/sub.md')], False),
        ('אין שינויים', [], False),
        ('md בתוך .github', [(F, F, '.github/pull_request_template.md')], False),
        ('md בתוך tests', [(F, F, 'tests/README.md')], False),
        ('md בתוך outbox', [(F, F, 'outbox/GPT-001.md')], False),
        ('ארכיון היומן (T93 קורא אותו)', [(F, F, 'docs/implog-archive-IMP-155-262.md')], False),
        ('ארכיון יומן חדש', [(N, F, 'docs/implog-archive-IMP-263-400.md')], False),
        ('כלל מחולץ (הנאמנות רצה תמיד, ALWAYS_RUN)', [(F, F, 'docs/rules/I-032.md')], True),
    ]
    bad = []
    for name, ch, want in cases:
        got, why = decide(ch)
        print(('✓' if got == want else '✗'), name, '→', 'מהיר' if got else 'מלא', '|', why)
        if got != want:
            bad.append(name)
    raw = ':100644 100644 a b M\0docs/STATE.md\0:000000 100644 0 c A\0src/js/x.js\0'
    if parse_raw(raw) != [(F, F, 'docs/STATE.md'), (N, F, 'src/js/x.js')]:
        bad.append('קריאת פלט git')
    try:
        parse_raw(':100644 100644 a b R100\0docs/a.md\0src/a.js\0')
        bad.append('העברה לא נדחתה')
    except ValueError:
        pass
    # שומר: מסמך שבדיקה או כלי קוראים לא יכול להיות מותר. סורק את tests/ ואת tools/ (חוץ מהקובץ הזה).
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    refs = set()
    for d in ('tests', 'tools'):
        for dp, _, fs in os.walk(os.path.join(root, d)):
            for fn in fs:
                rel = os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, '/')
                if fn.endswith('.py') and fn != 'fast_path.py' and rel not in ALWAYS_RUN:
                    t = open(os.path.join(dp, fn), encoding='utf-8', errors='replace').read()
                    refs |= set(re.findall(r'docs/[A-Za-z0-9א-ת*._/+-]+\.md', t))
                    refs |= set('docs/' + m for m in re.findall(r"'docs'\s*,\s*'([^']+)'", t))
                    refs |= set(m for m in re.findall(r"\b(AGENTS\.md|CLAUDE\.md|README\.md)['\"]\s*\)", t))
    for r in sorted(refs):
        sample = r.replace('*', 'X')
        if allowed(sample):
            bad.append('בדיקה קוראת מסמך מותר: ' + r)
    print('מסמכים שבדיקות מזכירות:', ', '.join(sorted(refs)) or 'אין')
    for name in always_run_problems(root):
        bad.append(name)
    # מוטציה: אם הכלל היה מסתפק בקובץ אחד מותר, המקרה "מסמך וקוד יחד" היה עובר במהיר. הבדיקה הזו תופסת את זה.
    print('הבדיקה העצמית:', 'עברה' if not bad else 'נכשלה: ' + ', '.join(bad))
    return not bad


def always_run_problems(root):
    """כל בדיקה ב-ALWAYS_RUN: קיימת, ורצה ב-tests.yml בשלב בלי תנאי. מחזיר רשימת בעיות."""
    probs = []
    wf = os.path.join(root, '.github', 'workflows', 'tests.yml')
    try:
        lines = open(wf, encoding='utf-8').read().split('\n')
    except OSError:
        return ['אין .github/workflows/tests.yml – אי אפשר לוודא ש-ALWAYS_RUN רצות']
    steps, cur = [], None
    for ln in lines:
        if re.match(r'^ {6}- ', ln):
            cur = [ln]
            steps.append(cur)
        elif cur is not None and (ln.startswith('        ') or not ln.strip()):
            cur.append(ln)
        else:
            cur = None
    for path in ALWAYS_RUN:
        if not os.path.isfile(os.path.join(root, path)):
            probs.append('בדיקה ב-ALWAYS_RUN לא קיימת: ' + path)
            continue
        found = [s for s in steps if any(re.search(r'\bpython3? (?:-I )?' + re.escape(path) + r'\b', x) for x in s)]
        if not found:
            probs.append('בדיקה ב-ALWAYS_RUN לא רצה ב-tests.yml: ' + path)
        elif all(any(re.match(r'^ +(?:- )?if:', x) for x in s) for s in found):
            probs.append('בדיקה ב-ALWAYS_RUN רצה רק בתנאי ב-tests.yml: ' + path)
    return probs


def main(base, head):
    try:
        out = subprocess.run(['git', 'diff', '--raw', '-z', '--no-renames', '--no-ext-diff', base, head],
                             capture_output=True, text=True, check=True).stdout
        changes = parse_raw(out)
        fast, why = decide(changes)
    except Exception as e:
        fast, why, changes = False, f'שגיאה בקריאת השינויים ({str(e)[:200]}) – מסלול מלא', []
    print(why)
    for _, _, p in changes[:50]:
        print('  ', p)
    gh_out = os.environ.get('GITHUB_OUTPUT')
    if gh_out:
        with open(gh_out, 'a', encoding='utf-8') as f:
            f.write(f'fast={"true" if fast else "false"}\n')
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as f:
            f.write(f'### מסלול הבדיקות: {"מהיר" if fast else "מלא"}\n{why}\n\n')
    return 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(0 if selftest() else 1)
    if len(sys.argv) != 3 or not sys.argv[1] or not sys.argv[2]:
        print('חסר BASE או HEAD – מסלול מלא')
        gh_out = os.environ.get('GITHUB_OUTPUT')
        if gh_out:
            open(gh_out, 'a', encoding='utf-8').write('fast=false\n')
        sys.exit(0)
    sys.exit(main(sys.argv[1], sys.argv[2]))
