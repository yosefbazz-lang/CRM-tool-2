#!/usr/bin/env python3
"""בודק קבוע: בדיקה שהועברה, נמחקה או לא נקראה מפילה את ה-CI (RUNCHECK-001).

בעיה: tests/test.py נכשל רק כשמפתח ב-res הוא False (return all(res.values())). בדיקה שלא רצה לא נכנסת ל-res,
ולכן ה-CI נשאר ירוק. הבודק משווה את הקוד ואת הריצה לרשימה הצפויה tests/expected_tests.json.

שימוש:
  runcheck.py static <tree> [--base-ref SHA | --base-tree DIR] [--base-expected FILE]   שלב א, בלי דפדפן (עבודה static)
  runcheck.py results <tree> <results.json>                            שלב ב, אחרי test.py (עבודה browser)
  runcheck.py map <tree>                                               איך כל קובץ בדיקה מורץ
  runcheck.py gen <tree>                                               expected_tests.json ראשון (רק באתחול)
  runcheck.py --selftest <tree>                                        מבחנים שליליים על עותקים זמניים

A8: כשהשינוי משנה את tools/runcheck.py, הבודק מהבסיס מריץ את הבודק החדש על כל המקרים השליליים שלו.

ב-CI הבודק ו-expected_tests.json נלקחים מהבסיס (git show $BASE:...), כמו tests/fast_path.py, כדי ש-PR לא יחליש
את הבודק שבודק אותו. ההרצה מה-head מותרת רק ב-PR שמכניס את הבודק בפעם הראשונה (ראו tests.yml).
"""
import sys, os, re, ast, json, shutil, subprocess, tempfile, atexit

GUARDED = ('tools/runcheck.py', 'tests/expected_tests.json')
# מפתח תוצאה: res['T35 ...']= וגם res['T89 ... %d ...'%n]= (מזהה = האסימון הראשון: T1, T1b, T35)
KEY = re.compile(r"res\[(?:'(T\d+[a-z]?)(?: [^']*)?'|\"(T\d+[a-z]?)(?: [^\"]*)?\")(?:\s*%[^\]]*)?\]\s*=")
HDR = re.compile(r"^\s*# (T\d+[a-z]?)[: (]")          # כותרת בלוק: "# T35 (" או "# T35:"
REF = 'הועברו ל-'                                     # שורת הפניה ("# T33–T40: הועברו ל-...") אף פעם לא כותרת
MOD = re.compile(r'^(session_|visual_|dom_)\w+$')
INIT = 'H=html(path); res={}'
LOADERS = {'open', 'spec_from_file_location', 'run', 'check_output', 'check_call', 'call', 'Popen'}


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def idkey(s):
    return (int(re.match(r'T(\d+)', s).group(1)), s)


def test_files(tree):
    d = os.path.join(tree, 'tests')
    return sorted('tests/' + f for f in os.listdir(d) if f.endswith('.py') or f.endswith('.js'))


def py_tests(tree):
    return [f for f in test_files(tree) if f.endswith('.py')]


def keys_in(tree):
    out = {}
    for f in py_tests(tree):
        for i, l in enumerate(read(os.path.join(tree, f)).split('\n'), 1):
            for m in KEY.finditer(l):
                out.setdefault(m.group(1) or m.group(2), {}).setdefault(f, []).append(i)
    return out


def headers_in(tree):
    out = {}
    for f in py_tests(tree):
        for i, l in enumerate(read(os.path.join(tree, f)).split('\n'), 1):
            m = HDR.match(l)
            if m and REF not in l:
                out.setdefault(m.group(1), {}).setdefault(f, []).append(i)
    return out


# ---------- A1: קריאות לפי AST ----------
def _is_run(node, mods):
    """await M.run(...) כש-M מודול session_/visual_/dom_ שמיובא"""
    if isinstance(node, ast.Await) and isinstance(node.value, ast.Call):
        f = node.value.func
        if isinstance(f, ast.Attribute) and f.attr == 'run' and isinstance(f.value, ast.Name) and f.value.id in mods:
            return f.value.id
    return None


def a1(src):
    bad = []
    t = ast.parse(src)
    mods = set()
    for x in t.body:
        if isinstance(x, ast.Import):
            mods |= {a.name for a in x.names if MOD.match(a.name)}
    main = next((x for x in t.body if isinstance(x, ast.AsyncFunctionDef) and x.name == 'main'), None)
    if main is None:
        return ['A1 tests/test.py: no "async def main"']
    # שורת האתחול "H=html(path); res={}" היא הוראה (או שתיים באותה שורה) בגוף של main
    init = next((s.lineno for s in main.body
                 if isinstance(s, ast.Assign) and 'H=html(path)' in (ast.get_source_segment(src, s) or '').replace(' ', '')), None)
    if init is None:
        bad.append(f'A1 tests/test.py: "{INIT}" is not a statement of main()')
    # קריאה נספרת רק כשהיא הוראה בגוף של main, או בתוך async with / with שבגוף של main. בתוך if, for, while,
    # try או פונקציה פנימית היא לא נספרת, וזה כישלון: אולי היא לא רצה.
    direct, nested = {}, {}

    def walk_direct(body):
        for s in body:
            if isinstance(s, ast.Expr):
                m = _is_run(s.value, mods)
                if m:
                    direct.setdefault(m, []).append(s.lineno)
                    continue
            if isinstance(s, (ast.With, ast.AsyncWith)):
                walk_direct(s.body)
    walk_direct(main.body)
    counted = {ln for v in direct.values() for ln in v}
    for x in ast.walk(t):
        m = _is_run(x, mods)
        if m and x.lineno not in counted:
            nested.setdefault(m, []).append(x.lineno)
    for m in sorted(mods):
        d = direct.get(m, [])
        if nested.get(m):
            bad.append(f'A1 {m}: call inside if/for/while/try/def at line {nested[m]} (not counted)')
        if len(d) != 1:
            bad.append(f'A1 {m}: {len(d)} calls (expected 1)')
        elif init is not None and d[0] < init:
            bad.append(f'A1 {m}: call before H/res init (line {d[0]} < {init})')
    return bad


# ---------- A6: איך קובץ נטען ----------
def _strings_in_loader_arg(node):
    """מחרוזות בארגומנט של פונקציית טעינה: ישיר, בתוך רשימה/tuple, או בתוך os.path.join. לא דרך קריאות אחרות"""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.value
    elif isinstance(node, (ast.List, ast.Tuple)):
        for e in node.elts:
            yield from _strings_in_loader_arg(e)
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'join':
        for a in node.args:
            yield from _strings_in_loader_arg(a)


def loads(tree, f, names):
    out = set()
    if not f.endswith('.py'):
        return out
    t = ast.parse(read(os.path.join(tree, f)))
    for x in ast.walk(t):
        if isinstance(x, ast.Import):
            for a in x.names:
                if f'tests/{a.name}.py' in names.values():
                    out.add(f'tests/{a.name}.py')
        elif isinstance(x, ast.ImportFrom) and x.module and f'tests/{x.module}.py' in names.values():
            out.add(f'tests/{x.module}.py')
        elif isinstance(x, ast.Call):
            fn = x.func.id if isinstance(x.func, ast.Name) else x.func.attr if isinstance(x.func, ast.Attribute) else None
            if fn in LOADERS:
                for a in list(x.args) + [k.value for k in x.keywords]:
                    for s in _strings_in_loader_arg(a):
                        for b, g in names.items():
                            if s == b or s.endswith('/' + b):
                                out.add(g)
    out.discard(f)
    return out


def workflow_runs(tree):
    runs = {}
    wd = os.path.join(tree, '.github/workflows')
    names = {f.split('/')[-1]: f for f in test_files(tree)}
    for w in sorted(os.listdir(wd)):
        for i, l in enumerate(read(os.path.join(wd, w)).split('\n'), 1):
            if not re.search(r'\b(python3?|node)\b', l):
                continue
            for b, f in names.items():
                if re.search(rf'(^|[\s/"]){re.escape(b)}(\s|$|"|\))', l):
                    runs.setdefault(f, []).append(f'.github/workflows/{w}:{i}')
    return runs


def reachable(tree):
    names = {f.split('/')[-1]: f for f in test_files(tree)}
    runs = workflow_runs(tree)
    how = {f: 'run: ' + ', '.join(v) for f, v in runs.items()}
    stack = list(runs)
    while stack:
        f = stack.pop()
        for g in loads(tree, f, names):
            if g not in how:
                how[g] = f'loaded by {f}'
                stack.append(g)
    return how


def gen(tree):
    k = keys_in(tree)
    exp = {'tests': {}, 'removed': {}, 'not_tests': {}}
    for i in sorted(k, key=idkey):
        files = sorted(k[i])
        exp['tests'][i] = {'file': files[0] if len(files) == 1 else files}
    return exp


def _want(T, i):
    w = T[i]['file']
    return [w] if isinstance(w, str) else list(w)


# ---------- A7: צעדי הבודק ב-tests.yml זהים לבסיס ----------
STEP_A = 'בודק קבוע, שלב א'
STEP_B = 'בודק קבוע, שלב ב'
PARALLEL = 'python test.py ../index.html'


def _steps(wf):
    """מחלק את tests.yml לעבודות ולצעדים לפי הזחה, בלי yaml (ב-static אין PyYAML)"""
    jobs, job, cur = {}, None, None
    lines = wf.split('\n')
    in_jobs = False
    for l in lines:
        if l.startswith('jobs:'):
            in_jobs = True; continue
        if not in_jobs:
            continue
        m = re.match(r'^  ([A-Za-z0-9_-]+):\s*$', l)
        if m:
            job = m.group(1); jobs[job] = {'header': [], 'steps': []}; cur = None; continue
        if job is None:
            continue
        if re.match(r'^      - ', l):
            cur = [l]; jobs[job]['steps'].append(cur); continue
        if cur is not None and (l.startswith('        ') or not l.strip()):
            cur.append(l); continue
        cur = None
        jobs[job]['header'].append(l)
    return jobs


def guard_pieces(wf):
    """החלקים שאסור לשנות בלי PR נפרד: שני צעדי הבודק כולם, ובצעד המקבילי – כל שורה של שלב ב, השורה האחרונה,
    והמפתחות שמשנים אם הצעד רץ ואם הכישלון שלו נחשב. וגם if/continue-on-error של העבודות static ו-browser."""
    jobs = _steps(wf)
    out = {}
    for j in ('static', 'browser'):
        if j not in jobs:
            out[f'{j}:missing'] = True; continue
        out[f'{j}:header'] = [l.strip() for l in jobs[j]['header'] if re.match(r'^\s+(if|continue-on-error):', l)]
        for st in jobs[j]['steps']:
            text = '\n'.join(st).rstrip()
            if STEP_A in st[0] or STEP_B in st[0]:
                out[f'{j}:{st[0].strip()}'] = text
            elif PARALLEL in text:
                body = [l for l in st if l.strip()]
                out[f'{j}:parallel:keys'] = [l.strip() for l in body if re.match(r'^        (if|continue-on-error|shell|working-directory|timeout-minutes):', l)]
                out[f'{j}:parallel:runcheck'] = [l.strip() for l in body if re.search(r'RUNCHECK|runcheck|\bs4\b|test-results\.json', l)]
                out[f'{j}:parallel:last'] = body[-1].strip()
    # N7: כל ראש העבודה (runs-on, container, env, defaults ...) של static ו-browser, בלי שורות הערה
    for j in ('static', 'browser'):
        if j in jobs:
            out[f'{j}:job-header'] = _code(jobs[j]['header'])
    # N6: עבודת tests, השער שהוא בדיקת החובה, נשמרת כולה (בלי שורות הערה): כל החלשה של התנאי, למשל "elif true"
    out['tests:job'] = _code(jobs['tests']['header'] + [l for st in jobs['tests']['steps'] for l in st]) if 'tests' in jobs else 'missing'
    # N7: שינוי הסביבה שבה הבודק רץ. בכל הקובץ: כתיבה ל-$GITHUB_PATH, BASH_ENV, PYTHON* או RUNCHECK.
    # ב-static לפני שלב א, וב-browser לפני הצעד המקבילי: כל כתיבה ל-$GITHUB_ENV. ומפתחות env/defaults ברמת הקובץ.
    # RUNCHECK-FIX-002 (CodeRabbit ב-PR177, 5089500076): גם on: ברמת הקובץ. בלי זה, on: workflow_dispatch
    # (או מסנן paths/branches חדש) מונע מ-tests.yml לרוץ על PR, ושלב א ושלב ב לא רצים בכלל.
    lines = wf.split('\n')
    out['env:file'] = [l.strip() for l in lines if not l.strip().startswith('#') and ENV_RE.search(l)]
    top = []; keep = False; trig = []; tk = False
    for l in lines:
        if re.match(r'^[A-Za-z_"\']', l):
            keep = bool(re.match(r'''^(["']?)(env|defaults)\1\s*:''', l))  # חוות דעת 8201136001: גם "env": מצוטט
            tk = bool(re.match(r'''^(on|"on"|'on'|true)\s*:''', l))
        if tk and l.strip() and not l.strip().startswith('#'):
            trig.append(l.rstrip())
        if keep and l.strip() and not l.strip().startswith('#'):
            top.append(l.rstrip())
    out['env:top'] = top
    out['on:top'] = trig or 'missing'
    for j, stop in (('static', lambda st: STEP_A in st[0]), ('browser', lambda st: PARALLEL in '\n'.join(st))):
        before = []
        for st in jobs.get(j, {'steps': []})['steps']:
            if stop(st):
                break
            before += [l.strip() for l in st if 'GITHUB_ENV' in l and not l.strip().startswith('#')]
        out[f'{j}:env-before-checker'] = before
    # N7 לפי מיקום (ביקורת 8173830588): כל הצעדים מתחילת העבודה ועד הבודק, כולל הצעד שלו, זהים לבסיס (בלי שורות הערה).
    # כך כל צעד שמשנה את המערכת לפני הבודק נתפס, בלי רשימת מילים: python מזויף בכל נתיב, החלפת הבודק, תהליך ברקע.
    # המחיר הצפוי: גם צעד תמים חדש לפני הבודק דורש PR נפרד עם ביקורת.
    for j, stop in (('static', lambda st: STEP_A in st[0]), ('browser', lambda st: PARALLEL in '\n'.join(st))):
        upto, found = [], False
        for st in jobs.get(j, {'steps': []})['steps']:
            upto += _code(st)
            if stop(st):
                found = True; break
        out[f'{j}:steps-to-checker'] = upto if found else 'missing'
    return out


def _code(ls):
    return [l.rstrip() for l in ls if l.strip() and not l.strip().startswith('#')]


ENV_RE = re.compile(r'GITHUB_PATH|BASH_ENV|\bPYTHON\w*|\bRUNCHECK\b|^\s*ENV\s*:|\bPATH\s*[:=]')


def guard_digest(wf):
    import hashlib
    return hashlib.sha256(json.dumps(guard_pieces(wf), ensure_ascii=False, sort_keys=True).encode()).hexdigest()


# האתחול: אין tests.yml עם הבודק בבסיס, ולכן משווים לטביעה של הצעדים כפי שנכנסו ב-PR שמכניס את הבודק.
# שינוי מכוון בצעדים: PR נפרד שמעדכן גם את הטביעה, עם ביקורת של מי שלא בנה.
GUARD_DIGEST = '1bdd73eb332af866473f0426ab03b7e20c5b379cf8f01a43b19b8ec48cc5cdc6'  # RUNCHECK-FIX-002: כולל on:


HEAD_FILE = re.compile(r'(?<![\w:/$.-])(?:\./)?(?:tests|tools|src|docs|scripts|demo|\.github)/[\w./-]+|^\s*(?:- )?uses:\s*\./')


def a9(tree):
    """A9 (ביקורת 8174517556, B10/B12): ב-static אף צעד לפני שלב א לא מריץ או קורא קובץ מה-head.
    קובץ מהבסיס מותר רק דרך git show "$B:path" (נתיב אחרי נקודתיים). כך קובץ ששונה ב-PR לא יכול לשנות את הסביבה לפני הבודק."""
    wf = os.path.join(tree, '.github/workflows/tests.yml')
    if not os.path.exists(wf):
        return []
    jobs = _steps(read(wf))
    bad = []
    for st in jobs.get('static', {'steps': []})['steps']:
        if STEP_A in st[0]:
            return bad
        for l in _code(st):
            if re.match(r'^\s*(- )?name:', l):
                continue
            m = HEAD_FILE.search(l)
            if m:
                bad.append(f'A9 .github/workflows/tests.yml: step "{st[0].strip()[8:60]}" runs a head file before stage A: {m.group(0).strip()}')
    return bad + ['A9 .github/workflows/tests.yml: stage A not found in static']


def a7(tree, base_wf):
    wf = os.path.join(tree, '.github/workflows/tests.yml')
    head = guard_pieces(read(wf) if os.path.exists(wf) else '')
    if base_wf is not None and STEP_A in base_wf:
        base = guard_pieces(base_wf)
        diff = sorted(k for k in set(head) | set(base) if head.get(k) != base.get(k))
        return [f'A7 .github/workflows/tests.yml: checker step changed vs base: {k.split(":")[0]}:{k.split(":",1)[1][:60]}'
                f' (a separate PR with an explicit review is required)' for k in diff]
    d = guard_digest(read(wf) if os.path.exists(wf) else '')
    if d != GUARD_DIGEST:
        return [f'A7 .github/workflows/tests.yml: checker steps differ from the template in tools/runcheck.py (digest {d[:12]})']
    return []


COND = re.compile(r'^\s+(if|continue-on-error):')


RISKY = re.compile(r'\|\|\s*(true|:)\b|;\s*true\b|\bexit\s+0\b|\bset\s+\+e\b|\|\|\s*exit\s+0')


def run_conditions(wf, names):
    """A10: לכל קובץ בדיקה שה-workflow מריץ – כל מה שקובע אם הצעד רץ ואם הכישלון שלו נחשב:
    ראש העבודה (if, continue-on-error, defaults, container, env...), env ו-defaults ברמת הקובץ, וכל גוף הצעד
    (if, continue-on-error, shell, ושורות ה-run, למשל `|| true` או `set +e`). שורות הערה ושם הצעד (name) לא נספרים.
    מחזיר {קובץ: [(עבודה, ראש העבודה, גוף הצעד), ...]}"""
    out = {}
    top = []; keep = False
    for l in wf.split('\n'):
        if re.match(r'^[A-Za-z_]', l):
            keep = bool(re.match(r'^(env|defaults):', l))
        if keep and l.strip() and not l.strip().startswith('#'):
            top.append(l.strip())
    for job, j in _steps(wf).items():
        jc = tuple(top) + tuple(l.strip() for l in _code(j['header']) if not re.match(r'^\s*steps:\s*$', l))
        for st in j['steps']:
            body = [l for l in st if not l.strip().startswith('#')]
            sc = tuple(l.strip() for l in body if l.strip() and not re.match(r'^\s*(-\s+)?name:', l))
            for l in body:
                if not re.search(r'\b(python3?|node)\b', l):
                    continue
                for b, f in names.items():
                    if re.search(rf'(^|[\s/"]){re.escape(b)}(\s|$|"|\))', l):
                        out.setdefault(f, set()).add((job, jc, sc))
    return {f: sorted(v) for f, v in out.items()}


ROUTE_EXPR = "needs.changes.outputs.relevant == 'true'"


# ---------- S35 מבני: דקדוק subset סגור של YAML, fail-closed ----------
# חוות דעת 11:08: פרסר שורות/regex מול YAML הוא פער-פרסור; כל צורה שלא מודלה
# (merge key, explicit key, tag, עוגן/כינוי, מפתח מצוטט/כפול, מסמך שני, טאב)
# עברה בתורה. לכן canonical_route אינו מנחש: הוא מפרסר את שני ה-workflows
# בדקדוק subset מנוי וסגור, וכל שורה מחוץ לדקדוק מפילה את החריג (fail-closed).
# ההשוואה סמנטית על העץ המפורסר, לא על טקסט שורות: סדר מפתחות, מרכאות,
# flow מול block, הערות ושורות ריקות אינם משנים משמעות ואינם מפילים; כל
# שינוי משמעות כן. YAML אקזוטי לגיטימי ידרוש PR נפרד, כפילוסופיית החריג הצר.
#
# הדקדוק (רשימת-היתר):
# - מחלקת תווים סגורה בכל המסמך, כולל הערות/סקלרים מצוטטים/בלוקים
#   (חוות דעת 11:17): אין שברי שורה יוניקוד U+0085/U+2028/U+2029, אין
#   תווי בקרה C0/C1 מלבד \n וטאב (מוגבל בנפרד), אין DEL/BOM/לא-מודפסי-YAML
#   מיקום. הערה היא האזור היחיד שהפרסר מתעלם ממנו, ושבר שורה בתוכה
#   מבריח מפתח ש-YAML קורא והפרסר לא – המחלקה סוגרת את הממד כולו.
# - מסמך יחיד, בלי ---/.../% , בלי טאבים מחוץ לתוכן בלוק מילולי.
# - מיפויים בבלוק בלבד: מפתח רגיל לא-מצוטט [A-Za-z0-9_-]+, הזחת ילדים
#   בדיוק +2 (רצף יכול להיות גם באותה הזחה כמו המפתח, כמקובל ב-YAML),
#   בלי מפתח כפול בשום רמה. אין <<, אין ? explicit, אין מפתח מצוטט/מתויג.
# - רצפים בבלוק: "- סקלר", "- מפתח: ערך" (צעדים), "- {flow}".
# - ערכים: סקלר רגיל/מצוטט יחיד/כפול, flow חד-שורתי [..]/{..} בלי כפילויות,
#   או בלוק מילולי | / |- כערך סקלרי של כל מפתח (לא רק run; חוות דעת
#   11:17 – path: | של upload-artifact בעבודת בסיס), בתוכן בהזחה בדיוק
#   +2 מהמפתח. בטוח תחת ההשוואה הסמנטית: תוכן הבלוק הוא מחרוזת מושווית
#   בדיוק, שורת מפתח בתוך התוכן היא טקסט, ומפתח אחרי dedent נתפס כרגיל.
#   אין עוגנים/כינויים/tags (&, *, ! בתחילת ערך), אין > מקופל, אין המשך
#   רב-שורתי של סקלר/flow. סקלר רגיל אינו מכיל ": " ואינו מסתיים ב-":".
# - סקלרים מטויפים לפי YAML 1.2 core/GitHub (חוות דעת 11:26): מצוטט הוא מחרוזת;
#   בוליאני רק true/True/TRUE/false/False/FALSE (yes/no/on/off מחרוזות),
#   null/~ הוא None, מספר בספרות ASCII [0-9] בלבד ובתקרת אורך. כך 'true'
#   מול true ו-off מול false אינם שווים סמנטית.
# - whitespace ASCII בלבד (רווח/טאב) בכל חיתוך בפרסר; רווח יוניקוד הוא תוכן
#   סקלר/שורה זרה, לא הפרדה. ב-flow mapping חובה רווח אחרי ':' ({a:1} נדחה).
# - בלוק מילולי מדויק: שורת תוכן ראשונה בדיוק key+2, שורת רווחים שומרת
#   רווחים שמעבר להזחת התוכן, שורת טאב/רווח-יוניקוד בלבד נדחית.
# - מפתחות top-level רק מהרשימה המותרת של GitHub Actions.
_TOP_KEYS = {'name', 'run-name', 'on', 'permissions', 'env', 'defaults',
             'concurrency', 'jobs'}
_KEY_RE = re.compile(r'^([A-Za-z0-9_-]+):(?: (.*))?$')
_PLAIN_BAD_START = '&*!|>%@`"\',[]{}#?:'


class _SubsetFail(Exception):
    pass


def _strip_comment(s):
    """חותך הערת ' #...' מחוץ למרכאות. ב-flow המרכאות נסרקות; בסקלר רגיל
    גרש בתוך מילה (don't) אינו פותח מרכאות, כמו ב-YAML."""
    s = s.strip(' \t')
    if s.startswith('#'):
        return ''
    if s[:1] in ('"', "'"):
        q, i = s[0], 1
        while i < len(s):
            if q == "'" and s[i] == "'" and s[i + 1:i + 2] == "'":
                i += 2; continue
            if q == '"' and s[i] == '\\':
                i += 2; continue
            if s[i] == q:
                rest = s[i + 1:].strip(' \t')
                if not rest or rest.startswith('#'):
                    return s[:i + 1]
                raise _SubsetFail('junk after quoted scalar')
            i += 1
        raise _SubsetFail('unterminated quoted scalar')
    if s[:1] in '[{':
        quote, i = None, 0
        while i < len(s):
            c = s[i]
            if quote:
                if c == quote and not (quote == '"' and s[i - 1] == '\\'):
                    if quote == "'" and s[i + 1:i + 2] == "'":
                        i += 1
                    else:
                        quote = None
            elif c in '\'"':
                quote = c
            elif c == '#' and i > 0 and s[i - 1] == ' ':
                return s[:i].rstrip(' \t')
            i += 1
        return s
    if ' #' in s:
        s = s.split(' #', 1)[0].rstrip(' \t')
    return s


def _plain_scalar(s, flow=False):
    if not s or s[0] in _PLAIN_BAD_START or s.startswith('- ') or s == '-':
        raise _SubsetFail(f'plain scalar start: {s!r}')
    if ': ' in s or s.endswith(':') or '\t' in s or any(ord(c) < 32 for c in s):
        raise _SubsetFail(f'plain scalar body: {s!r}')
    if flow and any(c in s for c in '[]{},#'):
        raise _SubsetFail(f'flow plain scalar: {s!r}')
    low = s.lower()
    if low in ('null', '~'):
        return None
    if s in ('true', 'True', 'TRUE'):
        return ('b', True)
    if s in ('false', 'False', 'FALSE'):
        return ('b', False)
    if re.fullmatch(r'[-+]?[0-9]+', s):
        if len(s.lstrip('+-')) > 18:
            raise _SubsetFail('integer too long')
        return ('i', str(int(s)))
    if re.fullmatch(r'[-+]?([0-9]+\.[0-9]*|\.[0-9]+)([eE][-+]?[0-9]+)?', s):
        if len(s) > 64:
            raise _SubsetFail('float too long')
        return ('f', repr(float(s)))
    if low in ('.inf', '+.inf', '-.inf', '.nan'):
        return ('f', low)
    if re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}([Tt ][0-9]{2}:[0-9]{2}(:[0-9]{2}(\.[0-9]+)?)?(Z|[-+][0-9]{2}(:[0-9]{2})?)?)?', s):
        return ('t', s)  # תאריך/חותמת ב-YAML אינם מחרוזת מצוטטת
    return ('s', s)


def _quoted_scalar(s):
    if s[0] == "'":
        if len(s) < 2 or not s.endswith("'"):
            raise _SubsetFail('single-quoted scalar')
        return ('s', s[1:-1].replace("''", "'"))
    try:
        v = json.loads(s)
    except Exception:
        raise _SubsetFail('double-quoted scalar')
    if not isinstance(v, str):
        raise _SubsetFail('double-quoted scalar')
    return ('s', v)


def _flow_parse(s, i=0):
    """ערך flow חד-שורתי -> (ערך, אינדקס אחריו). מפתחות רגילים/מצוטטים,
    בלי כפילויות, בלי <<, בלי עוגנים/כינויים/tags."""
    while i < len(s) and s[i] == ' ':
        i += 1
    if i >= len(s):
        raise _SubsetFail('empty flow value')
    c = s[i]
    if c == '[':
        out, i = [], i + 1
        while True:
            while i < len(s) and s[i] == ' ':
                i += 1
            if i < len(s) and s[i] == ']':
                return out, i + 1
            v, i = _flow_parse(s, i)
            out.append(v)
            while i < len(s) and s[i] == ' ':
                i += 1
            if i < len(s) and s[i] == ',':
                i += 1; continue
            if i < len(s) and s[i] == ']':
                return out, i + 1
            raise _SubsetFail('flow sequence separator')
    if c == '{':
        out, i = {}, i + 1
        while True:
            while i < len(s) and s[i] == ' ':
                i += 1
            if i < len(s) and s[i] == '}':
                return out, i + 1
            if s[i] in '\'"':
                # מפתח מצוטט ב-flow: רק אם הוא מזהה רגיל אחרי פענוח
                j = i + 1
                while j < len(s) and s[j] != s[i]:
                    j += 1
                if j >= len(s):
                    raise _SubsetFail('flow quoted key')
                key = _quoted_scalar(s[i:j + 1])[1]
                i = j + 1
            else:
                m = re.match(r'[A-Za-z0-9_-]+', s[i:])
                if not m:
                    raise _SubsetFail('flow key')
                key, i = m.group(0), i + m.end()
            if not re.fullmatch(r'[A-Za-z0-9_-]+', key) or key in out:
                raise _SubsetFail('flow key duplicate/shape')
            while i < len(s) and s[i] == ' ':
                i += 1
            if i >= len(s) or s[i] != ':':
                raise _SubsetFail('flow mapping colon')
            if i + 1 >= len(s) or s[i + 1] != ' ':
                raise _SubsetFail('flow mapping colon needs space')
            v, i = _flow_parse(s, i + 1)
            out[key] = v
            while i < len(s) and s[i] == ' ':
                i += 1
            if i < len(s) and s[i] == ',':
                i += 1; continue
            if i < len(s) and s[i] == '}':
                return out, i + 1
            raise _SubsetFail('flow mapping separator')
    if c in '\'"':
        j = i + 1
        while j < len(s):
            if c == "'" and s[j] == "'" and s[j + 1:j + 2] == "'":
                j += 2; continue
            if c == '"' and s[j] == '\\':
                j += 2; continue
            if s[j] == c:
                return _quoted_scalar(s[i:j + 1]), j + 1
            j += 1
        raise _SubsetFail('flow quoted scalar')
    j = i
    while j < len(s) and s[j] not in ',]}':
        j += 1
    return _plain_scalar(s[i:j].strip(' \t'), flow=True), j


def _inline_value(s, key=None):
    """ערך באותה שורה. מחזיר ערך, או ('__block__', chomp) לבלוק מילולי.
    בלוק |/|- מותר כערך של כל מפתח (חוות דעת 11:17), לא רק run: התוכן
    הוא מחרוזת סקלרית שמושווית בדיוק בהשוואה הסמנטית, כמו run."""
    s = _strip_comment(s)
    if not s:
        raise _SubsetFail('empty inline value')
    if s in ('|', '|-'):
        if key is None:
            raise _SubsetFail('block scalar as sequence item')
        return ('__block__', s)
    if s[0] in '|>':
        raise _SubsetFail('block scalar header')
    if s[0] in '[{':
        v, i = _flow_parse(s)
        if s[i:].strip(' \t'):
            raise _SubsetFail('junk after flow value')
        return v
    if s[0] in '\'"':
        return _quoted_scalar(s)
    return _plain_scalar(s)


class _SubsetParser:
    def __init__(self, text):
        if '\r' in text.replace('\r\n', ''):
            raise _SubsetFail('lone CR')
        text = text.replace('\r\n', '\n')
        # מחלקת תווים סגורה (חוות דעת 11:17), לפני פיצול שורות ובכל מקום
        # במסמך – כולל הערות, סקלרים מצוטטים ותוכן בלוקים: שבר שורה
        # יוניקוד (U+0085 NEL, U+2028 LS, U+2029 PS) בתוך הערה מסיים אותה
        # ב-YAML ומבריח מפתח מנטרל שהפרסר אינו רואה. נדחים גם תווי בקרה
        # C0 (מלבד \n וטאב, שמוגבל בנפרד) ו-C1, DEL, BOM ותווים שאינם
        # מודפסים ב-YAML (surrogates, U+FFFE/U+FFFF) בכל מיקום.
        # טקסט לגיטימי (עברית וכו') אינו מושפע; צורה כזו נכשלת-סגור.
        for c in text:
            o = ord(c)
            if o < 0x20 and c not in '\n\t':
                raise _SubsetFail(f'control character U+{o:04X}')
            if (o == 0x7f or 0x80 <= o <= 0x9f or 0xd800 <= o <= 0xdfff
                    or o in (0x2028, 0x2029, 0xfeff, 0xfffe, 0xffff)):
                raise _SubsetFail(f'character outside closed class U+{o:04X}')
        self.lines = text.split('\n')
        if len(self.lines) > 10000:
            raise _SubsetFail('too many lines')

    def _sig(self, i):
        """(אינדקס, הזחה, טקסט) של השורה המשמעותית הבאה, או None בסוף."""
        while i < len(self.lines):
            l = self.lines[i]
            if not l.strip(' \t') or l.lstrip(' \t').startswith('#'):
                i += 1; continue
            indent = len(l) - len(l.lstrip(' '))
            if l[indent:indent + 1] == '\t':
                raise _SubsetFail('tab indentation')
            return i, indent, l[indent:]
        return None

    def parse(self):
        sig = self._sig(0)
        if sig is None or sig[1] != 0:
            raise _SubsetFail('document must start at column 0')
        value, i = self._block(sig[0], 0, 0)
        if self._sig(i) is not None:
            raise _SubsetFail('trailing content / second document')
        if not isinstance(value, dict):
            raise _SubsetFail('top level must be a mapping')
        return value

    def _block(self, i, indent, depth):
        if depth > 12:
            raise _SubsetFail('nesting too deep')
        sig = self._sig(i)
        if sig is None or sig[1] != indent:
            raise _SubsetFail('block indentation')
        i, _, text = sig
        if text == '-' or text.startswith('- '):
            return self._seq(i, indent, depth)
        if _KEY_RE.match(text):
            return self._map(i, indent, depth)
        raise _SubsetFail(f'line outside grammar: {text!r}')

    def _block_scalar(self, i, key_indent, chomp):
        """תוכן בלוק מילולי מדויק (חוות דעת 11:26): שורת התוכן הראשונה
        בדיוק key_indent+2, שורות תוכן בהזחה זו או עמוקה (נשמר יחסית),
        שורת רווחים שומרת רווחים שמעבר להזחת התוכן, שורת טאב/רווח-יוניקוד
        בלבד נדחית. מחזיר (מחרוזת, אינדקס הבא)."""
        want = key_indent + 2
        rows, j, seen = [], i, False
        while j < len(self.lines):
            l = self.lines[j]
            if not l.strip(' \t'):
                if l.strip(' '):
                    raise _SubsetFail('tab-only line in block scalar')
                if not seen and len(l) > want:
                    raise _SubsetFail('leading spaces line wider than block scalar content')
                rows.append(' ' * max(0, len(l) - want)); j += 1; continue
            if not l.strip():
                raise _SubsetFail('unicode-whitespace line in block scalar')
            indent = len(l) - len(l.lstrip(' '))
            if indent <= key_indent:
                break
            if indent < want:
                raise _SubsetFail('block scalar indentation')
            if not seen and indent != want:
                raise _SubsetFail('block scalar first line must be key+2')
            seen = True
            rows.append(l[want:]); j += 1
        while rows and rows[-1] == '':
            rows.pop()
        if not seen or not rows:
            raise _SubsetFail('empty block scalar')
        text = '\n'.join(rows)
        return (text + '\n' if chomp == '|' else text), j

    def _value_after_key(self, i, indent, key, rest, depth):
        """i = אינדקס שורת המפתח. מחזיר (ערך, אינדקס הבא)."""
        if rest is not None and _strip_comment(rest):
            v = _inline_value(rest, key)
            if isinstance(v, tuple) and v and v[0] == '__block__':
                text, nxt = self._block_scalar(i + 1, indent, v[1])
                return ('s', text), nxt
            sig = self._sig(i + 1)
            if sig is not None and sig[1] > indent:
                raise _SubsetFail('multiline plain/flow value')
            return v, i + 1
        sig = self._sig(i + 1)
        if sig is None:
            return None, i + 1
        j, ind, text = sig
        if ind > indent:
            if ind != indent + 2:
                raise _SubsetFail('child indentation must be +2')
            return self._block(j, ind, depth + 1)
        if ind == indent and (text == '-' or text.startswith('- ')):
            return self._seq(j, indent, depth + 1)
        return None, i + 1

    def _map(self, i, indent, depth):
        out = {}
        while True:
            sig = self._sig(i)
            if sig is None or sig[1] < indent:
                return out, i
            j, ind, text = sig
            if ind > indent:
                raise _SubsetFail('mapping indentation')
            m = _KEY_RE.match(text)
            if not m:
                return out, i  # שורה זרה: הקורא/הסוף יפילו אותה
            key = m.group(1)
            if key in out:
                raise _SubsetFail(f'duplicate key {key}')
            out[key], i = self._value_after_key(j, indent, key, m.group(2), depth)

    def _seq(self, i, indent, depth):
        out = []
        while True:
            sig = self._sig(i)
            if sig is None or sig[1] < indent:
                return out, i
            j, ind, text = sig
            if ind > indent:
                raise _SubsetFail('sequence indentation')
            if not (text == '-' or text.startswith('- ')):
                return out, i
            rest = text[2:] if text.startswith('- ') else ''
            if not rest.strip(' \t') or rest.lstrip(' \t').startswith('#'):
                nxt = self._sig(j + 1)
                if nxt is not None and nxt[1] == indent + 2:
                    v, i = self._block(nxt[0], indent + 2, depth + 1)
                elif nxt is not None and nxt[1] > indent:
                    raise _SubsetFail('sequence item indentation')
                else:
                    v, i = None, j + 1
                out.append(v); continue
            if _KEY_RE.match(rest):
                # פריט-מיפוי (צעד): המפתח הראשון וירטואלית בהזחה indent+2,
                # כמו שאר מפתחות הפריט. ההחלפה מקומית לעותק השורות.
                self.lines[j] = ' ' * (indent + 2) + rest
                v, i = self._map(j, indent + 2, depth + 1)
                out.append(v); continue
            if rest.startswith('- '):
                raise _SubsetFail('nested inline sequence')
            v = _inline_value(rest, None)
            if isinstance(v, tuple) and v and v[0] == '__block__':
                raise _SubsetFail('block scalar as sequence item')
            nxt = self._sig(j + 1)
            if nxt is not None and nxt[1] > indent:
                raise _SubsetFail('multiline sequence item')
            out.append(v); i = j + 1


def _subset_parse(wf):
    """עץ סמנטי של workflow בדקדוק הסגור, או None לכל צורה מחוץ לו."""
    try:
        return _SubsetParser(wf).parse()
    except (_SubsetFail, RecursionError):
        return None


def _sval(v):
    return v[1] if isinstance(v, tuple) and len(v) == 2 and v[0] == 's' else None



def _template_job(text):
    """עבודת תבנית קנונית (טקסט בהזחת גוף-עבודה 4) כעץ סמנטי, באותו דקדוק."""
    if text is None:
        return None
    dedented = '\n'.join(l[2:] if l.startswith('  ') else l
                         for l in text.split('\n'))
    parsed = _subset_parse('job:\n' + dedented + '\n')
    return parsed.get('job') if parsed else None


_PR_KEYS = {'branches', 'branches-ignore', 'tags', 'tags-ignore', 'types', 'paths', 'paths-ignore'}


def _canonical_changes(wf_name, base_paths):
    """טקסט עבודת changes הקנונית בדיוק (בלי שורות הערה/ריקות), נגזר משם ה-workflow
    ומ-paths של הבסיס בלבד. דפוס שאינו נתיב מדויק או prefix/** -> None (fail-closed)."""
    if not re.fullmatch(r'[A-Za-z0-9_.-]+\.ya?ml', wf_name):
        return None
    exact, prefixes = [], []
    for p in base_paths:
        if not re.fullmatch(r'[A-Za-z0-9_./-]+(/\*\*)?', p) or '..' in p or p.startswith('/'):
            return None
        if p.endswith('/**'):
            prefixes.append(p[:-2])
        elif p not in exact:
            exact.append(p)
    self_path = '.github/workflows/' + wf_name
    if self_path not in exact:
        exact.append(self_path)
    exact_s = '{' + ', '.join("'%s'" % p for p in exact) + '}'
    prefix_s = '(' + ', '.join("'%s'" % p for p in prefixes) + (',' if len(prefixes) == 1 else '') + ')'
    lines = [
        '    runs-on: ubuntu-latest',
        '    timeout-minutes: 5',
        '    outputs:',
        '      relevant: ${{ steps.route.outputs.relevant }}',
        '    steps:',
        '      - uses: actions/checkout@v4',
        '        with: {fetch-depth: 0}',
        '      - name: קביעת רלוונטיות מול בסיס ה-PR',
        '        id: route',
        '        env:',
        '          EVENT: ${{ github.event_name }}',
        '          BASE: ${{ github.event.pull_request.base.sha }}',
        '          HEAD_SHA: ${{ github.event.pull_request.head.sha }}',
        '          SELF: ' + self_path,
        '        run: |',
        "          python3 - <<'PY'",
        '          import os, subprocess, sys',
        '          EXACT = ' + exact_s,
        '          PREFIXES = ' + prefix_s,
        '          def emit(value, why):',
        '              print(why)',
        "              with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as fh:",
        "                  fh.write('relevant=%s\\n' % value)",
        "              with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as fh:",
        "                  fh.write('### רלוונטיות: %s\\n\\n%s\\n' % (value, why))",
        '              sys.exit(0)',
        "          if os.environ.get('EVENT') != 'pull_request':",
        "              emit('true', 'אירוע שאינו pull_request (push מסונן ב-paths או הפעלה ידנית) – מריצים הכול.')",
        "          base = os.environ.get('BASE', '')",
        "          head = os.environ.get('HEAD_SHA', '')",
        "          if not base or not head or set(base) == {'0'}:",
        "              emit('true', 'אין בסיס/ראש תקין להשוואה – fail-closed, מריצים הכול.')",
        '          try:',
        '              files = subprocess.check_output(',
        "                  ['git', 'diff', '--name-only', base + '...' + head],",
        '                  text=True, stderr=subprocess.STDOUT).splitlines()',
        '          except Exception as exc:  # כל כשל בקביעה מריץ, לא מדלג',
        "              emit('true', 'git diff נכשל (%s) – fail-closed, מריצים הכול.' % exc)",
        '          matched = [f for f in files',
        "                     if f in EXACT or f.startswith(PREFIXES) or f == os.environ.get('SELF')]",
        '          if matched:',
        "              emit('true', 'קבצים רלוונטיים: ' + ', '.join(matched))",
        '          emit(\'false\', \'אף קובץ שהשתנה אינו ברשימת הרלוונטיות (%d קבצים) – העבודות הכבדות מדולגות מרצון, והשער מדווח זאת במפורש. זה אינו "עבר".\' % len(files))',
        '          PY',
    ]
    return '\n'.join(lines)


def _canonical_gate(gate, jobs):
    """טקסט עבודת *-gate הקנונית בדיוק לעבודה כבדה אחת או שתיים, נגזר משם השער
    ומשמות העבודות בלבד (משתנה הסביבה = החלק הראשון של שם העבודה באותיות גדולות)."""
    if len(jobs) not in (1, 2) or len(set(jobs)) != len(jobs):
        return None
    vars_ = [j.split('-')[0].upper() for j in jobs]
    if len(set(vars_)) != len(vars_) or not all(re.fullmatch(r'[A-Z][A-Z0-9_]*', v) for v in vars_):
        return None
    if not re.fullmatch(r'[A-Za-z0-9_-]+-gate', gate):
        return None
    two = len(jobs) == 2
    skipped = ' && '.join('[ "$%s" = skipped ]' % v for v in vars_)
    success = ' && '.join('[ "$%s" = success ]' % v for v in vars_)
    results = ' '.join('%s=$%s' % (j, v) for j, v in zip(jobs, vars_))
    if two:
        false_ok = "✓ לא רלוונטי לשינוי: שתי העבודות דולגו מרצון. זה אינו 'עבר' ואינו נספר לריצות התצפית."
        false_bad = '::error::לא רלוונטי, אבל התוצאות %s אינן דילוג נקי – לא מאשרים' % results
        true_ok = '✓ רלוונטי, ו-%s ו-%s עברו' % (jobs[0], jobs[1])
        true_bad = '::error::רלוונטי, אבל %s – נדרש success בשתיהן; failure/cancelled/skipped אינם עוברים' % results
    else:
        false_ok = "✓ לא רלוונטי לשינוי: העבודה דולגה מרצון. זה אינו 'עבר'."
        false_bad = '::error::לא רלוונטי, אבל %s אינו דילוג נקי – לא מאשרים' % results
        true_ok = '✓ רלוונטי, ו-%s עברה' % jobs[0]
        true_bad = '::error::רלוונטי, אבל %s – נדרש success; failure/cancelled/skipped אינם עוברים' % results
    lines = [
        '    needs: [changes, ' + ', '.join(jobs) + ']',
        '    if: always()',
        '    runs-on: ubuntu-latest',
        '    timeout-minutes: 5',
        '    steps:',
        '      - name: שער – רלוונטי ועבר, או לא-רלוונטי ודולג מרצון',
        '        env:',
        '          CHANGES: ${{ needs.changes.result }}',
        '          RELEVANT: ${{ needs.changes.outputs.relevant }}',
    ]
    lines += ['          %s: ${{ needs.%s.result }}' % (v, j) for j, v in zip(jobs, vars_)]
    lines += [
        '        run: |',
        '          echo "changes=$CHANGES relevant=$RELEVANT %s"' % results,
        '          ok=1',
        '          if [ "$CHANGES" != success ]; then',
        '            echo "::error::קביעת הרלוונטיות לא עברה ($CHANGES) – לא מאשרים דילוג"',
        '            ok=0',
        '          elif [ "$RELEVANT" = false ]; then',
        '            if %s; then' % skipped,
        '              echo "%s"' % false_ok,
        '              echo "### %s: לא רלוונטי – דולג מרצון, לא נבדק" >> "$GITHUB_STEP_SUMMARY"' % gate,
        '            else',
        '              echo "%s"' % false_bad,
        '              ok=0',
        '            fi',
        '          elif [ "$RELEVANT" = true ]; then',
        '            if %s; then' % success,
        '              echo "%s"' % true_ok,
        '            else',
        '              echo "%s"' % true_bad,
        '              ok=0',
        '            fi',
        '          else',
        '            echo "::error::ערך רלוונטיות לא מוכר: \'$RELEVANT\' – לא מאשרים"',
        '            ok=0',
        '          fi',
        '          [ "$ok" = 1 ] || exit 1',
    ]
    return '\n'.join(lines)


def canonical_route(head_wf, base_wf, wf_name, job):
    """A10 exception, narrow and structural: needs/if routing is a hardening
    only when both workflows parse in the closed subset grammar above and,
    semantically, head == base except: pull_request paths removed, the exact
    canonical changes job and one *-gate job added, and routed base jobs
    gaining exactly needs: changes + the route if. The gate must cover
    exactly all routed jobs. Anything outside the grammar or the semantic
    delta fails closed -- there is no line the parser can fail to see."""
    head, base = _subset_parse(head_wf), _subset_parse(base_wf)
    if head is None or base is None:
        return False
    if not set(head) <= _TOP_KEYS or not set(base) <= _TOP_KEYS:
        return False
    if set(head) != set(base) or 'on' not in head or 'jobs' not in head:
        return False
    # כל מפתח top-level מלבד on/jobs זהה סמנטית (permissions/env/defaults/
    # concurrency/name אינם משתנים בחריג)
    if any(head[k] != base[k] for k in head if k not in ('on', 'jobs')):
        return False
    # אירועים: אותה קבוצה, אירוע שאינו pull_request זהה, ו-pull_request
    # זהה לבסיס פחות paths (paths-ignore אסור בשני הצדדים)
    head_on, base_on = head['on'], base['on']
    if not isinstance(head_on, dict) or not isinstance(base_on, dict):
        return False
    if set(head_on) != set(base_on) or 'pull_request' not in head_on:
        return False
    if any(head_on[e] != base_on[e] for e in head_on if e != 'pull_request'):
        return False
    head_pr, base_pr = head_on['pull_request'], base_on['pull_request']
    if head_pr == {}:
        return False  # צורה מפורשת מחוץ לתבנית הצרה; הקנוני הוא pull_request: ריק
    if head_pr is None:
        head_pr = {}
    if not isinstance(head_pr, dict) or not isinstance(base_pr, dict):
        return False
    if not set(head_pr) <= _PR_KEYS or not set(base_pr) <= _PR_KEYS:
        return False
    if 'paths' in head_pr or 'paths-ignore' in head_pr or 'paths-ignore' in base_pr:
        return False
    base_paths = ([_sval(x) for x in base_pr['paths']]
                  if isinstance(base_pr.get('paths'), list)
                  and all(_sval(x) is not None for x in base_pr['paths']) else None)
    if not base_paths:
        return False
    def _pr_norm(pr):
        # בלי נרמול סקלר->רשימה: זהות סמנטית קפדנית מול oracle ה-YAML
        out = {}
        for k, v in pr.items():
            if not isinstance(v, list) or not all(_sval(x) is not None for x in v):
                return None
            out[k] = [_sval(x) for x in v]
        return out
    head_pr_n = _pr_norm(head_pr)
    base_pr_n = _pr_norm({k: v for k, v in base_pr.items() if k != 'paths'})
    if head_pr_n is None or head_pr_n != base_pr_n:
        return False
    # עבודות: בסיס + changes + שער אחד חדש בדיוק, שמות תצוגה ייחודיים
    head_jobs, base_jobs = head['jobs'], base['jobs']
    if not isinstance(head_jobs, dict) or not isinstance(base_jobs, dict) or not base_jobs:
        return False
    if not set(base_jobs) <= set(head_jobs) or 'changes' in base_jobs:
        return False
    new_jobs = set(head_jobs) - set(base_jobs)
    gates = [j for j in new_jobs if j.endswith('-gate')]
    if new_jobs != {'changes'} | set(gates) or len(gates) != 1:
        return False
    gate = gates[0]
    if not all(isinstance(j, dict) for j in head_jobs.values()):
        return False
    if not all(isinstance(j, dict) for j in base_jobs.values()):
        return False
    display = []
    for jid, j in head_jobs.items():
        if 'name' in j:
            name = _sval(j['name'])
            if name is None:
                return False
        else:
            name = jid
        display.append(name.lower())
    if len(display) != len(set(display)):
        return False
    # changes ושער: זהות סמנטית לתבנית הנגזרת מהבסיס בלבד
    if head_jobs['changes'] != _template_job(_canonical_changes(wf_name, base_paths)):
        return False
    # ניתוב: עבודת בסיס מנותבת רק עם needs/if המדויקים, וכל עבודת בסיס
    # זהה לבסיס פחות שתי שורות הניתוב (מנותבת) או בדיוק (אחרת)
    routed = []
    for jid in base_jobs:
        hj, bj = head_jobs[jid], base_jobs[jid]
        is_routed = (hj.get('needs') == ('s', 'changes')
                     and _sval(hj.get('if')) == ROUTE_EXPR)
        if is_routed:
            if 'needs' in bj or 'if' in bj:
                return False
            stripped = {k: v for k, v in hj.items() if k not in ('needs', 'if')}
            if stripped != bj:
                return False
            routed.append(jid)
        elif hj != bj:
            return False
    if job not in routed or not 1 <= len(routed) <= 2:
        return False
    # השער מכסה בדיוק את כל המנותבות (בכל סדר שהתבנית מגדירה)
    perms = [routed] if len(routed) == 1 else [routed, routed[::-1]]
    return any(head_jobs[gate] == _template_job(_canonical_gate(gate, p))
               for p in perms)

def a10(tree, base_wfs):
    """A10 (CodeRabbit 5085556679, RUNCHECK-FIX-001): צעד שמריץ קובץ בדיקה לא מקבל תנאי חדש (if: false, continue-on-error)
    שלא היה בבסיס, גם אחרי שלב א. השוואה לכל workflow בבסיס. בבסיס בלי הבודק (אתחול) – לא רץ; שם A7 משווה לטביעה."""
    if not base_wfs or STEP_A not in (base_wfs.get('tests.yml') or ''):
        return []
    names = {f.split('/')[-1]: f for f in test_files(tree)}
    wd = os.path.join(tree, '.github/workflows')
    head_wfs = {w: read(os.path.join(wd, w)) for w in sorted(os.listdir(wd))}
    head = {w: run_conditions(t, names) for w, t in head_wfs.items()}
    base = {w: run_conditions(t, names) for w, t in base_wfs.items() if t}
    bad = []
    def diff(h, c):
        """השורות ששונו: מה שיש ב-head ואין בבסיס, ולהפך (לקריאה, בלי כל הצעד)"""
        hs = {x for t in h for x in t[1] + t[2]}; cs = {x for t in c for x in t[1] + t[2]}
        return sorted(hs - cs)[:4], sorted(cs - hs)[:4]
    for w, files in base.items():
        for f, conds in files.items():
            h = head.get(w, {}).get(f)
            if h is not None:
                if h != conds:
                    # חריג מבני: canonical_route מאמת סמנטית את ה-workflow כולו
                    # (top-level, אירועים, כל עבודות הבסיס, changes, שער), ולכן
                    # הצלחתו על עבודה מנותבת אחת מסבירה כל הפרש תנאים כאן:
                    # ניתוב או עיצוב-מחדש זהה-משמעות בלבד.
                    if any(canonical_route(head_wfs[w], base_wfs[w], w, j)
                           for j in _steps(head_wfs[w])):
                        continue
                    add, rem = diff(h, conds)
                    bad.append(f'A10 .github/workflows/{w}: the step that runs {f} changed vs base (condition, shell, run line or job): added {add}, removed {rem}')
                continue
            # הריצה יצאה מה-workflow שבבסיס (פסק 8191913401): מעבר לעבודה או ל-workflow אחר משנה גם את ראש העבודה,
            # את env/defaults, את on: ואת השאלה אם הבדיקה בכלל בבדיקות החובה. לכן זהות מלאה לבסיס: מעבר כזה נכשל
            # תמיד, וזה שינוי רגיש ב-PR נפרד (כמו עדכון צעד נעול, סיכון 3 שעבר ל-PR177).
            where = sorted({w2 for w2, files2 in head.items() if files2.get(f)})
            bad.append(f'A10 .github/workflows/{w}: the run of {f} is gone from this workflow'
                       + (f' (it now runs only in {where})' if where else ' (it runs nowhere)')
                       + ': moving a test run out of its workflow is a sensitive change for a separate PR')
    return bad


GUARD_WF = 'runcheck-guard.yml'
WRITE_STATUS = re.compile(r'^\s*(statuses|checks)\s*:\s*write\b|\bwrite-all\b', re.M)


def a11(tree):
    """A11 (REV-207-POSTMERGE ממצא 5): workflow אחר מלבד runcheck-guard.yml לא מבקש הרשאה לכתוב סטטוס או check run
    (statuses/checks: write או write-all, ברמת הקובץ או העבודה), ולא נוקב בשם הסטטוס runcheck-guard.
    זו הגנה ראשונה בלבד, לזיוף גלוי. היא לא תופסת workflow בלי permissions: שמקבל את ברירת המחדל של המאגר,
    או סקריפט מה-head שקורא את הטוקן. את זה סוגר tools/verify_guard_status.py, שמאמת שהסטטוס האחרון
    נכתב מריצת workflow_run של runcheck-guard.yml מ-main על אותו head."""
    wd = os.path.join(tree, '.github/workflows')
    bad = []
    for w in sorted(os.listdir(wd)):
        if w == GUARD_WF or not w.endswith(('.yml', '.yaml')):
            continue
        code = '\n'.join(l for l in read(os.path.join(wd, w)).split('\n') if not l.strip().startswith('#'))
        m = WRITE_STATUS.search(code)
        if m:
            bad.append(f'A11 .github/workflows/{w}: grants "{m.group(0).strip()}" (only {GUARD_WF} writes statuses)')
        if 'runcheck-guard' in code:
            bad.append(f'A11 .github/workflows/{w}: names the runcheck-guard status (only {GUARD_WF} writes it)')
    return bad


# A12 (הכרעת 1111, חבילת 1135): ייחודיות ועיגון שמות check של שערים.
# שם מוגן רשאי להופיע אפס או פעם אחת, רק בקובץ וב-job הרשומים; כל שם
# *-gate לא-רשום נכשל; מלאי workflows מול הבסיס (חדש/מחוק/משונה-שם
# נכשל אלא אם נרשם מראש); שם job לא-ליטרלי/reusable בלי חריג מוכח-תחום
# נכשל-סגור. מלאי בסיס הבנייה 3599e18f: כל 22 ה-workflows מפורסרים
# בדקדוק הסגור, אין שם *-gate קיים, אין reusable, אין שם לא-ליטרלי,
# job matrix יחיד (cross-browser flow-engines) בשם ליטרלי לא-שערי --
# לכן A12_EXCEPTIONS ריק.
A12_REGISTRY = {
    'cross-browser-gate': ('cross-browser.yml', 'cross-browser-gate'),
    'fault-tolerance-gate': ('fault-tolerance.yml', 'fault-tolerance-gate'),
    'keyboard-gate': ('keyboard.yml', 'keyboard-gate'),
    'robustness-gate': ('robustness.yml', 'robustness-gate'),
    'edge-cases-gate': ('edge-cases.yml', 'edge-cases-gate'),
    'backup-roundtrip-gate': ('backup-roundtrip.yml', 'backup-roundtrip-gate'),
    'capacity-gate': ('capacity.yml', 'capacity-gate'),
    'a11y-gate': ('a11y.yml', 'a11y-gate'),
}
A12_APPROVED_ADD = set()
A12_APPROVED_DELETE = set()
A12_EXCEPTIONS = {}


def _a12_norm(s):
    return ''.join(s.split()).casefold()


_A12_PROT = {_a12_norm(k): k for k in A12_REGISTRY}


def _a12_core(head_wfs, base_wfs, exceptions=None, approved_add=None,
              approved_delete=None):
    exceptions = A12_EXCEPTIONS if exceptions is None else exceptions
    approved_add = A12_APPROVED_ADD if approved_add is None else approved_add
    approved_delete = (A12_APPROVED_DELETE if approved_delete is None
                       else approved_delete)
    bad = []
    for w in sorted(set(head_wfs) - set(base_wfs) - approved_add):
        bad.append(f'A12 .github/workflows/{w}: new workflow file not registered')
    for w in sorted(set(base_wfs) - set(head_wfs) - approved_delete):
        bad.append(f'A12 .github/workflows/{w}: workflow file deleted/renamed, not registered')
    seen = {}
    seen_jobs = set()
    for w in sorted(head_wfs):
        if not w.endswith(('.yml', '.yaml')):
            bad.append(f'A12 .github/workflows/{w}: non-workflow file in workflows dir')
            continue
        doc = _subset_parse(head_wfs[w])
        if doc is None:
            bad.append(f'A12 .github/workflows/{w}: outside subset grammar (fail-closed)')
            continue
        jobs = doc.get('jobs')
        if not isinstance(jobs, dict) or not jobs:
            bad.append(f'A12 .github/workflows/{w}: no literal jobs mapping')
            continue
        for jid, job in jobs.items():
            where = f'.github/workflows/{w} job {jid}'
            if not isinstance(job, dict):
                bad.append(f'A12 {where}: job is not a literal mapping')
                continue
            seen_jobs.add((w, jid))
            exc = exceptions.get((w, jid))
            if 'uses' in job:
                # reusable: שם ה-check נגזר גם מה-job הנקרא; חריג תחום
                # אינו מוכיח עליו דבר -- נכשל תמיד, גם עם חריג.
                bad.append(f'A12 {where}: reusable-workflow job (fail-closed, no exception path)')
                continue
            if exc is not None:
                # חריג תקף רק בצורת S36-16a המדויקת: שם = ביטוי matrix
                # יחיד, strategy.matrix dict ליטרלי, הציר הנקוב רשימת
                # סקלרים ליטרליים בתוך תחום לא-ריק בלי שם שער/מוגן.
                # כל סטייה נכשלת-סגור (אין נתיב חריג רדום fail-open).
                name0 = _sval(job['name']) if 'name' in job else None
                m = re.fullmatch(r'\$\{\{\s*matrix\.([A-Za-z0-9_-]+)\s*\}\}',
                                 name0 or '')
                strat0 = job.get('strategy')
                matrix = strat0.get('matrix') if isinstance(strat0, dict) else None
                axis = matrix.get(m.group(1)) if (m and isinstance(matrix, dict)) else None
                vals = [x[1] for x in axis] if isinstance(axis, list) and axis and all(
                    isinstance(x, tuple) and len(x) == 2 and x[0] == 's' for x in axis) else None
                if (not exc or any(not isinstance(v, str) or '${{' in v
                                   or _a12_norm(v) in _A12_PROT
                                   or _a12_norm(v).endswith('-gate') for v in exc)
                        or m is None or not isinstance(matrix, dict)
                        or 'include' in matrix or 'exclude' in matrix
                        or vals is None
                        or any('${{' in v or _a12_norm(v) in _A12_PROT
                               or _a12_norm(v).endswith('-gate') for v in vals)
                        or any(_a12_norm(v) not in {_a12_norm(e) for e in exc}
                               for v in vals)):
                    bad.append(f'A12 {where}: registered exception does not match the exact S36-16a matrix form (fail-closed)')
                    continue
                names = vals
            elif 'name' in job:
                name = _sval(job['name'])
                if name is None or '${{' in name:
                    bad.append(f'A12 {where}: non-literal job name (fail-closed)')
                    continue
                names = [name]
            else:
                names = [jid]
            strat = job.get('strategy')
            if isinstance(strat, dict) and 'matrix' in strat and exc is None \
               and any(_a12_norm(n) in _A12_PROT
                       or _a12_norm(n).endswith('-gate') for n in names):
                bad.append(f'A12 {where}: matrix job with gate/protected base name, no exception')
                continue
            for name in names:
                n = _a12_norm(name)
                if n in _A12_PROT:
                    seen.setdefault(n, []).append((w, jid))
                    reg_file, reg_job = A12_REGISTRY[_A12_PROT[n]]
                    if (w, jid) != (reg_file, reg_job):
                        bad.append(f'A12 {where}: protected check name {_A12_PROT[n]!r} '
                                   f'only allowed at {reg_file} job {reg_job}')
                elif n.endswith('-gate'):
                    bad.append(f'A12 {where}: unregistered gate check name {name!r}')
    for key in sorted(set(exceptions) - seen_jobs):
        bad.append(f'A12 .github/workflows/{key[0]} job {key[1]}: registered exception for a job that does not exist')
    for n, places in sorted(seen.items()):
        if len(places) > 1:
            bad.append(f'A12 protected check name {_A12_PROT[n]!r} reported '
                       f'{len(places)} times: {places}')
    return bad


def a12(tree, base_wfs):
    """A12: כמו A10, בבסיס בלי הבודק (אתחול) לא רץ; בכל מצב אחר fail-closed."""
    if not base_wfs or STEP_A not in (base_wfs.get('tests.yml') or ''):
        return []
    wd = os.path.join(tree, '.github/workflows')
    if not os.path.isdir(wd):
        return ['A12 .github/workflows: workflows dir missing in head (fail-closed)']
    head_wfs = {w: read(os.path.join(wd, w)) for w in sorted(os.listdir(wd))
                if os.path.isfile(os.path.join(wd, w))}
    return _a12_core(head_wfs, base_wfs)


def static(tree, exp, base, deleted=(), base_wf=None, base_wfs=None):
    bad = []
    # A0: הבודק והרשימה לא נמחקים ולא משנים שם ב-PR (סוגר את העקיפה בשני PRים, שלב 1)
    for g in GUARDED:
        if g in deleted:
            bad.append(f'A0 {g}: deleted or renamed in this change (the checker cannot be removed)')
        elif os.path.islink(os.path.join(tree, g)):  # CodeRabbit 5085556717: קישור סמלי במקום הקובץ (git: T)
            bad.append(f'A0 {g}: is a symbolic link, not a regular file (git show would return the link text)')
    # A7: צעדי הבודק ב-tests.yml זהים לבסיס (או לטביעה באתחול)
    bad += a7(tree, base_wf)
    bad += a9(tree)
    bad += a10(tree, base_wfs if base_wfs is not None else ({'tests.yml': base_wf} if base_wf else None))
    bad += a11(tree)
    if base_wfs is None and base_wf:
        bad.append('A12 base workflows not supplied (only tests.yml given, fail-closed)')
    else:
        bad += a12(tree, base_wfs)
    bad += a1(read(os.path.join(tree, 'tests/test.py')))
    k = keys_in(tree)
    T = exp.get('tests', {})
    for i, files in sorted(k.items(), key=lambda x: idkey(x[0])):
        if i not in T:
            bad.append(f'A3 {i}: not in expected_tests.json (found in {", ".join(sorted(files))})')
        elif sorted(files) != sorted(_want(T, i)):
            bad.append(f'A2 {i}: key in {sorted(files)}, expected in {_want(T, i)}')
    for i in sorted(T, key=idkey):
        if i not in k:
            bad.append(f'A2 {i}: listed in expected_tests.json, no key in the code')
    for i, files in sorted(headers_in(tree).items(), key=lambda x: idkey(x[0])):
        if i in T:
            extra = sorted(set(files) - set(_want(T, i)))
            if extra:
                bad.append(f'A4 {i}: block header also in {extra} (lines {[files[f] for f in extra]})')
    if base is None:
        print('A5 skipped: the base has no tests/expected_tests.json (only the change that adds the checker)')
    else:
        rem = exp.get('removed', {})
        for i in sorted(base.get('tests', {}), key=idkey):
            if i not in T and i not in rem:
                bad.append(f'A5 {i}: in base, missing in head, not in "removed"')
        for i, why in rem.items():
            if not str(why).strip():
                bad.append(f'A5 {i}: removed without a reason')
    how = reachable(tree)
    nt = exp.get('not_tests', {})
    for f in test_files(tree):
        if f not in how and not (f in nt and str(nt[f]).strip()):
            bad.append(f'A6 {f}: not run by any workflow, not loaded by a run file, not in not_tests')
    return bad


def results(exp, res_path):
    if not os.path.exists(res_path):
        return [f'B0 results file missing: {res_path} (test.py did not finish)']
    try:
        ran = json.loads(read(res_path))
    except Exception as e:
        return [f'B0 results file unreadable: {e}']
    ids = {re.match(r'(T\d+[a-z]?)', k).group(1) for k in ran if isinstance(k, str) and re.match(r'T\d+[a-z]?', k)}
    T = set(exp.get('tests', {}))
    bad = [f'B1 {i}: expected, did not run' for i in sorted(T - ids, key=idkey)]
    if len(ids & T) < len(T):
        bad.append(f'B2 {len(ids & T)} of {len(T)} expected tests ran')
    bad += [f'B1 {i}: ran but not in expected_tests.json' for i in sorted(ids - T, key=idkey)]
    return bad


def git_changed(tree, base_ref, flt):
    out = subprocess.run(['git', '-C', tree, 'diff', '--no-renames', f'--diff-filter={flt}', '--name-only', base_ref, 'HEAD'],
                         capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(f'git diff {base_ref} HEAD failed: {out.stderr.strip()}')
    return set(out.stdout.split())


# ---------- מקרים שליליים: משותפים ל---selftest ול-A8 ----------
_TMP = []


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


atexit.register(_cleanup)  # RUNCHECK-FIX-002: כל עותק של בדיקה עצמית נמחק בסוף (אחרת כ-13MB לכל עותק נשארים ב-/tmp)


def _copy(tree):
    d = tempfile.mkdtemp(); _TMP.append(d)
    shutil.copytree(tree, d + '/t', ignore=shutil.ignore_patterns('.git', 'node_modules', '__pycache__'))
    return d + '/t'


def _sub(t, path, old, new):
    p = os.path.join(t, path)
    s = read(p)
    assert old in s, f'fixture: "{old[:60]}" not found in {path}'
    open(p, 'w', encoding='utf-8').write(s.replace(old, new, 1))


def _move_before_a(t, path, key):
    f = os.path.join(t, path); L = read(f).split('\n')
    def rng(pred):
        i = next(k for k, l in enumerate(L) if l.startswith('      - ') and pred(k))
        j = i + 1
        while j < len(L) and not L[j].startswith('      - ') and (L[j].startswith('        ') or not L[j].strip()):
            j += 1
        return i, j
    i, j = rng(lambda k: any(key in x for x in L[k:k + 3]) and not L[k].startswith('      - name: ' + STEP_A))
    blk = L[i:j]; del L[i:j]
    a, _ = rng(lambda k: STEP_A in L[k])
    L[a:a] = blk
    open(f, 'w', encoding='utf-8').write('\n'.join(L))


def fixtures(tree):
    """(שם, צריך להיכשל, עץ, expected לעץ או None, הודעה צפויה). כל עץ הוא עותק זמני; הבסיס הוא ה-expected של tree"""
    exp0 = json.loads(read(os.path.join(tree, 'tests/expected_tests.json')))
    src = read(os.path.join(tree, 'tests/test.py'))
    call = next(l for l in src.split('\n') if re.fullmatch(r'    await (dom_|visual_|session_)\w+\.run\(H,res\)', l))
    mod = call.split()[1].split('.')[0]
    fid = sorted(exp0['tests'], key=idkey)[0]
    out = [('S0 the tree as is', False, tree, None, '')]
    t = _copy(tree); _sub(t, 'tests/test.py', call + '\n', '    # ' + call.strip() + '\n')
    out.append((f'S1 call to {mod} only in a comment', True, t, None, f'A1 {mod}: 0 calls'))
    t = _copy(tree); _sub(t, 'tests/test.py', call + '\n', '    if False: ' + call.strip() + '\n')
    out.append((f'S2 call to {mod} under if False', True, t, None, 'inside if/for/while/try'))
    t = _copy(tree); _sub(t, 'tests/test.py', call + '\n', "    _x='" + call.strip() + "'\n")
    out.append((f'S3 call to {mod} only inside a string', True, t, None, f'A1 {mod}: 0 calls'))
    t = _copy(tree); _sub(t, 'tests/test.py', call + '\n', '')
    out.append((f'S4 call to {mod} deleted', True, t, None, f'A1 {mod}: 0 calls'))
    t = _copy(tree); _sub(t, 'tests/test.py', call + '\n', ''); _sub(t, 'tests/test.py', '    ' + INIT + '\n', call + '\n    ' + INIT + '\n')
    out.append((f'S5 call to {mod} before H/res init', True, t, None, 'before H/res init'))
    t = _copy(tree); open(os.path.join(t, 'tests/helpers.py'), 'a', encoding='utf-8').write(f'\n# {fid}: leftover of a moved block\n')
    out.append((f'S6 leftover header {fid} in another file', True, t, None, f'A4 {fid}'))
    t = _copy(tree); _sub(t, 'tests/test.py', '    ' + INIT + '\n', '    ' + INIT + "\n    res['T999 x']=True\n")
    out.append(('S7 key T999 not listed', True, t, None, 'A3 T999'))
    t = _copy(tree); e = json.loads(json.dumps(exp0)); del e['tests'][fid]
    out.append((f'S8 {fid} dropped from the head list (base has it)', True, t, e, f'A5 {fid}'))
    t = _copy(tree); e = json.loads(json.dumps(exp0)); del e['tests'][fid]; e['removed'] = {fid: 'selftest'}
    out.append((f'S8b {fid} in removed, but its key is still in the code', True, t, e, f'A3 {fid}'))
    t = _copy(tree); open(os.path.join(t, 'tests/zz_orphan.py'), 'w').write('print(1)\n')
    _sub(t, 'tests/test.py', '    ' + INIT + '\n', '    ' + INIT + "\n    print('zz_orphan.py')\n")
    out.append(('S9 orphan file named only in print()', True, t, None, 'A6 tests/zz_orphan.py'))
    t = _copy(tree); _sub(t, '.github/workflows/tests.yml', 'python -I "$RUNCHECK" results ..', 'echo skipped results ..')
    out.append(('S11 workflow no longer runs stage B', True, t, None, 'A7'))
    W = '.github/workflows/tests.yml'
    t = _copy(tree); _sub(t, W, '          s4=0; python -I "$RUNCHECK" results', '          s4=0  # python -I "$RUNCHECK" results')
    out.append(('S18 N1: stage B call left only in a comment', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '          name: demo-and-screenshots', '          name: demo-and-screenshots-v')
    out.append(('S18v N1 near-valid: a browser step after the parallel step changed', False, t, None, ''))
    t = _copy(tree); _sub(t, W, ' && [ "$s4" -eq 0 ]', '')
    out.append(('S19 N2: stage B result dropped from the final condition', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '        # במקום 27+6+1 דקות ברצף', '        # (הערה תקינה) במקום 27+6+1 דקות ברצף')
    out.append(('S19v N2 near-valid: a comment in the same step changed', False, t, None, ''))
    t = _copy(tree); _sub(t, W, '            git show "$B:tools/runcheck.py" > "$RC"\n            git show "$B:tests/expected_tests.json"',
                          '            git show "$B:tools/runcheck.py" > /dev/null; cp tools/runcheck.py "$RC"\n            git show "$B:tests/expected_tests.json"')
    out.append(('S20 N2b: stage A runs the head checker instead of the base one', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '      - name: נאמנות הכללים המחולצים', '      - name: (שם תקין) נאמנות הכללים המחולצים')
    out.append(('S20v N2b near-valid: a neighbouring static step renamed', False, t, None, ''))
    # N6: השער tests מקבל כל תוצאה של browser
    t = _copy(tree); _sub(t, W, '          elif [ "$BROWSER" = success ]; then', '          elif true; then')
    out.append(('S21 N6: the tests gate accepts any browser result (elif true)', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '    # כל בדיקה שנפלה בעבודה אחת', '    # (הערה תקינה) כל בדיקה שנפלה בעבודה אחת')
    out.append(('S21v N6 near-valid: a comment in the tests job changed', False, t, None, ''))
    # N7: צעד חדש לפני שלב א ששם python מזויף ב-$GITHUB_PATH
    fake = ('      - name: הכנה\n        run: |\n          mkdir -p /tmp/fake && printf \'#!/bin/sh\\nexit 0\\n\' > /tmp/fake/python && chmod +x /tmp/fake/python\n'
            '          echo /tmp/fake >> "$GITHUB_PATH"\n')
    t = _copy(tree); _sub(t, W, '      - name: ' + STEP_A, fake + '      - name: ' + STEP_A)
    out.append(('S22 N7: new step before stage A puts a fake python on $GITHUB_PATH', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '      - name: ' + STEP_A, '      - name: הכנה\n        env:\n          PYTHONPATH: /tmp/fake\n        run: echo hi\n      - name: ' + STEP_A)
    out.append(('S22b N7: new step sets PYTHONPATH', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '      - name: ' + STEP_B, '      - name: הכנה\n        run: echo "LD_PRELOAD=/tmp/x.so" >> "$GITHUB_ENV"\n      - name: ' + STEP_B)
    out.append(('S22c N7: new $GITHUB_ENV write before the checker in browser', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '      - name: ' + STEP_A, '      - name: הכנה תקינה\n        run: echo "הכנה בלי שינוי סביבה"\n      - name: ' + STEP_A)
    out.append(('S22x harmless new step before stage A: expected red, needs a separate PR', True, t, None, 'A7'))
    # B1b, B1c, B8, B9 (ביקורת 8173830588): שינוי המערכת לפני הבודק בלי אף מילה שמורה
    fk = "printf '#!/bin/sh\\nexit 0\\n'"
    t = _copy(tree); _sub(t, W, '      - name: ' + STEP_A, '      - name: הכנה\n        run: sudo sh -c "' + fk.replace("'", '') + ' > /usr/local/bin/python && chmod +x /usr/local/bin/python"\n      - name: ' + STEP_A)
    out.append(('S23 B1b: fake python in /usr/local/bin before stage A', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '      - name: ' + STEP_A, '      - name: הכנה\n        run: ' + fk + ' > "$(command -v python)"\n      - name: ' + STEP_A)
    out.append(('S24 B1c: the python file replaced in place before stage A', True, t, None, 'A7'))
    pip = '      - run: pip install playwright pillow'
    t = _copy(tree); _sub(t, W, pip, '      - name: הכנה\n        run: printf "import sys\\nsys.exit(0)\\n" > "$RUNNER_TEMP/runcheck.py"\n' + pip)
    out.append(('S25 B8: the base checker replaced after stage B, before the parallel step', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, pip, '      - name: הכנה\n        run: (while true; do cp /tmp/full.json /tmp/test-results.json; sleep 1; done) > /dev/null 2>&1 &\n' + pip)
    out.append(('S26 B9: background process rewrites the results file before the parallel step', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '      - name: נאמנות הכללים המחולצים', '      - name: הכנה תקינה אחרי שלב א\n        run: echo hi\n      - name: נאמנות הכללים המחולצים')
    out.append(('S26v near-valid: new step in static after stage A', False, t, None, ''))
    # B10/B12: קובץ מה-head שרץ לפני שלב א (הסדר הישן). כאן מחזירים צעד קיים למקום שלפני שלב א.
    for name, key, note in (('S27 B10', 'node tests/claude_slice_002.test.js', 'node step from the head moved before stage A'),
                            ('S28 B12', 'python -I tests/fast_path.py --selftest', 'fast_path --selftest from the head moved before stage A')):
        t = _copy(tree); _move_before_a(t, W, key)
        out.append((f'{name}: {note}', True, t, None, 'A9'))
    t = _copy(tree); _sub(t, W, '      - name: בדיקה עצמית של כלל המסלול', '      - name: (שם תקין) בדיקה עצמית של כלל המסלול')
    out.append(('S28v B10/B12 near-valid: a test step after stage A renamed', False, t, None, ''))
    # RUNCHECK-FIX-001, ממצא 1 (CodeRabbit 5085556679): צעד אחרי שלב א שמריץ בדיקה מקבל תנאי חדש
    node = '        run: node tests/claude_slice_002.test.js && node tests/claude_slice_003.test.js'
    t = _copy(tree); _sub(t, W, node, '        if: false\n' + node)
    out.append(('S29 FIX-1: if: false on the node test step after stage A', True, t, None, 'A10'))
    t = _copy(tree); _sub(t, W, node, '        continue-on-error: true\n' + node)
    out.append(('S29b FIX-1: continue-on-error on the node test step after stage A', True, t, None, 'A10'))
    t = _copy(tree); _sub(t, W, '      - name: בדיקות node בלי דפדפן', '      - name: (שם תקין) בדיקות node בלי דפדפן')
    out.append(('S29v FIX-1 near-valid: the node test step renamed, no new condition', False, t, None, ''))
    # חוות הדעת השנייה (8190658513): אותו סוג, בשורת הפקודה
    t = _copy(tree); _sub(t, W, node, node + ' || true')
    out.append(('S29c FIX-1: || true on the node test command', True, t, None, 'A10'))
    t = _copy(tree); _sub(t, W, node, node.replace('run: ', 'run: set +e; ') + '; true')
    out.append(('S29d FIX-1: set +e and ; true around the node test command', True, t, None, 'A10'))
    t = _copy(tree); _sub(t, W, node, '        shell: bash {0}\n' + node)
    out.append(('S29e FIX-1: shell without -e on the node test step', True, t, None, 'A10'))
    t = _copy(tree); _sub(t, W, node, '        # (הערה תקינה) שתי בדיקות node\n' + node)
    out.append(('S29w FIX-1 near-valid: a comment added in the node test step', False, t, None, ''))
    # ממצא 2 (CodeRabbit 5085556717): הבודק הוחלף בקישור סמלי לעותק זהה
    # פסק 8191913401: צעד הבדיקה עבר ל-workflow אחר, עם תנאי בראש העבודה או בצעד, או בלי תנאי בכלל
    step = '      - name: בדיקות node בלי דפדפן'
    def moved(job_head, step_lines):
        t = _copy(tree); wf = read(os.path.join(t, W)); ls = wf.split('\n')
        i = next(k for k, l in enumerate(ls) if l.startswith(step)); j = i + 1
        while j < len(ls) and not re.match(r'^      - ', ls[j]) and not re.match(r'^  \S', ls[j]):
            j += 1
        open(os.path.join(t, W), 'w', encoding='utf-8').write('\n'.join(ls[:i] + ls[j:]))
        open(os.path.join(t, '.github/workflows/moved.yml'), 'w', encoding='utf-8').write(
            'name: moved\non: [pull_request]\njobs:\n  moved:\n    runs-on: ubuntu-latest\n' + job_head
            + '    steps:\n      - uses: actions/checkout@v4\n' + step_lines)
        return t
    run = '        run: ' + node.split('run: ', 1)[1] + '\n'
    for name, jh, sl in (('S31: job if: false', '    if: false\n', '      - name: n\n' + run),
                         ('S31b: job continue-on-error', '    continue-on-error: true\n', '      - name: n\n' + run),
                         ('S31c: job timeout-minutes: 0', '    timeout-minutes: 0\n', '      - name: n\n' + run),
                         ('S31d: shell bash {0} with a line after the test', '', '      - name: n\n        shell: bash {0}\n' + run.rstrip('\n') + '; echo done\n'),
                         ('S31e: flow-map step with if', '', '      - {name: n, if: false, run: "' + node.split('run: ', 1)[1] + '"}\n'),
                         ('S31f: plain move, no condition', '', '      - name: n\n' + run)):
        out.append((f'{name}, the node test step moved to another workflow', True, moved(jh, sl), None, 'A10'))
    # S31v נבנה מחדש (הכנה ל-A12, A12-prep): ריצה נוספת בתוך tests.yml
    # עצמו, בלי קובץ workflow חדש -- ראה הערה ב-A12-prep.
    t = _copy(tree); _sub(t, W, node, node + '\n      - name: בדיקות node בלי דפדפן (ריצה נוספת, המקורית נשמרת)\n' + node)
    out.append(('S31v near-valid: an extra run of the node tests in the same workflow, the original step kept', False, t, None, ''))
    # RUNCHECK-FIX-002 (CodeRabbit ב-PR177, 5089500076): on: של tests.yml השתנה, ולכן הקובץ לא רץ על PR
    t = _copy(tree); _sub(t, W, '\n  pull_request:\n', '\n  workflow_call:\n')
    out.append(('S32 FIX-002: tests.yml on: pull_request replaced (does not run on PRs)', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '\n  pull_request:\n', "\n  pull_request:\n    paths: ['docs/**']\n")
    out.append(('S32b FIX-002: a paths filter added to tests.yml on: pull_request', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '\n  pull_request:\n', '\n  # (הערה תקינה) כל PR\n  pull_request:\n')
    out.append(('S32v FIX-002 near-valid: a comment added in tests.yml on:', False, t, None, ''))
    # חוות הדעת השנייה (8201136001): מפתח "env": מצוטט ברמת הקובץ, עם משתנה ש-env:file לא מכיר
    t = _copy(tree); _sub(t, W, '\npermissions:\n', '\n"env":\n  LD_PRELOAD: /tmp/x.so\npermissions:\n')
    out.append(('S33 FIX-002: a quoted "env": key added at the top of tests.yml', True, t, None, 'A7'))
    t = _copy(tree); _sub(t, W, '\npermissions:\n', "\n'defaults':\n  run:\n    shell: bash {0}\npermissions:\n")
    out.append(('S33b FIX-002: a quoted \'defaults\': key added at the top of tests.yml', True, t, None, 'A7'))
    t = _copy(tree); src = os.path.join(t, 'tools/runcheck.py'); os.rename(src, os.path.join(t, 'tools/runcheck_impl.py')); os.symlink('runcheck_impl.py', src)
    out.append(('S30 FIX-2: tools/runcheck.py replaced by a symbolic link to an identical copy', True, t, None, 'A0'))
    t = _copy(tree); os.symlink('../AGENTS.md', os.path.join(t, 'tools/agents-link'))
    out.append(('S30v FIX-2 near-valid: a symbolic link elsewhere in the tree', False, t, None, ''))
    # REV-207-POSTMERGE ממצא 5: PR שמזייף לעצמו את הסטטוס runcheck-guard
    spoof = ('name: s\non: [pull_request]\npermissions:\n  contents: read\n  statuses: write\njobs:\n  s:\n    runs-on: ubuntu-latest\n'
             '    steps:\n      - run: gh api -X POST repos/$GITHUB_REPOSITORY/statuses/$GITHUB_SHA -f state=success -f context=runcheck-guard\n')
    t = _copy(tree); open(os.path.join(t, '.github/workflows/spoof.yml'), 'w', encoding='utf-8').write(spoof)
    out.append(('S34 F5: a new workflow with statuses: write posts runcheck-guard=success', True, t, None, 'A11'))
    t = _copy(tree); open(os.path.join(t, '.github/workflows/spoof.yml'), 'w', encoding='utf-8').write(spoof.replace('permissions:\n  contents: read\n  statuses: write\n', ''))
    out.append(('S34b F5: the same with no permissions: block (caught here only by the status name; the rest is verify_guard_status.py)', True, t, None, 'A11'))
    t = _copy(tree); open(os.path.join(t, '.github/workflows/spoof.yml'), 'w', encoding='utf-8').write(
        spoof.replace('  statuses: write\n', '').replace('    runs-on:', '    permissions: write-all\n    runs-on:').replace('context=runcheck-guard', 'context=$C'))
    out.append(('S34c F5: write-all at job level, the context name hidden in a variable', True, t, None, 'A11'))
    t = _copy(tree); open(os.path.join(t, '.github/workflows/spoof.yml'), 'w', encoding='utf-8').write(spoof.replace('statuses: write', 'checks: write').replace('statuses/', 'check-runs/'))
    out.append(('S34d F5: checks: write and a check run instead of a status', True, t, None, 'A11'))
    # S34v נבנה מחדש (הכנה ל-A12, A12-prep): context=other כצעד בתוך
    # tests.yml, בלי קובץ workflow חדש.
    t = _copy(tree); _sub(t, W, node, node + '\n      - name: סטטוס אחר, קריאה בלבד\n        run: gh api -X POST repos/$GITHUB_REPOSITORY/statuses/$GITHUB_SHA -f state=success -f context=other')
    out.append(('S34v F5 near-valid: posting another context with read-only permissions, no new workflow', False, t, None, ''))
    return exp0, out


def a8(tree, base_exp_path):
    """A8: השינוי משנה את tools/runcheck.py. הבודק החדש (מה-head) חייב עדיין להיכשל בכל מקרה שלילי של הבודק מהבסיס,
    ולעבור על העץ כמו שהוא. זה תופס גרסה מוחלשת (למשל כזו שתמיד מחזירה 0), גם כשהשם שלה זהה."""
    bad = []
    head = os.path.join(tree, 'tools/runcheck.py')
    _, cases = fixtures(tree)
    for name, want_fail, t, e, _ in cases:
        if e is not None:
            json.dump(e, open(os.path.join(t, 'tests/expected_tests.json'), 'w'), ensure_ascii=False)
        rc = subprocess.run([sys.executable, '-I', head, 'static', t, '--base-expected', base_exp_path, '--base-tree', tree],
                            capture_output=True, text=True).returncode
        if (rc != 0) != want_fail:
            bad.append(f'A8 tools/runcheck.py (head): {name}: rc={rc}, expected {"non-zero" if want_fail else "0"}')
    # שלב ב: אותם ארבעה מקרים כמו S12–S15 (סוגר את N4: results() מוחלש)
    exp0 = json.loads(read(os.path.join(tree, 'tests/expected_tests.json')))
    for name, data, want_fail in _results_cases(exp0):
        d = tempfile.mkdtemp(); _TMP.append(d); pth = os.path.join(d, 'r.json')
        if data is not None:
            json.dump(data, open(pth, 'w'))
        rc = subprocess.run([sys.executable, '-I', head, 'results', tree, pth], capture_output=True, text=True).returncode
        if (rc != 0) != want_fail:
            bad.append(f'A8 tools/runcheck.py (head): {name}: rc={rc}, expected {"non-zero" if want_fail else "0"}')
    return bad


def _results_cases(exp0):
    full = [f'{i} x' for i in exp0['tests']]
    return [('S12 all expected ran', full, False), ('S13 one expected did not run', full[1:], True),
            ('S14 empty results', [], True), ('S15 results file missing', None, True)]



def _s35_cases():
    """S35: חריג canonical_route ב-A10. בסיס סינתטי עם paths, head מנותב בתבנית הקנונית המדויקת;
    כל סטייה מהתבנית, וכל זיוף ששומר על האסימונים, נכשלים A10."""
    base = ("name: k\non:\n  pull_request:\n"
            "    paths: ['src/**', 'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml']\n"
            "permissions:\n  contents: read\njobs:\n  keyboard:\n    runs-on: ubuntu-latest\n"
            "    steps:\n      - uses: actions/checkout@v4\n      - run: python tests/keyboard.py index.html\n")
    changes = """  changes:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    outputs:
      relevant: ${{ steps.route.outputs.relevant }}
    steps:
      - uses: actions/checkout@v4
        with: {fetch-depth: 0}
      - name: קביעת רלוונטיות מול בסיס ה-PR
        id: route
        env:
          EVENT: ${{ github.event_name }}
          BASE: ${{ github.event.pull_request.base.sha }}
          HEAD_SHA: ${{ github.event.pull_request.head.sha }}
          SELF: .github/workflows/keyboard.yml
        run: |
          python3 - <<'PY'
          import os, subprocess, sys
          EXACT = {'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml'}
          PREFIXES = ('src/',)
          def emit(value, why):
              print(why)
              with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as fh:
                  fh.write('relevant=%s\\n' % value)
              with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as fh:
                  fh.write('### רלוונטיות: %s\\n\\n%s\\n' % (value, why))
              sys.exit(0)
          if os.environ.get('EVENT') != 'pull_request':
              emit('true', 'אירוע שאינו pull_request (push מסונן ב-paths או הפעלה ידנית) – מריצים הכול.')
          base = os.environ.get('BASE', '')
          head = os.environ.get('HEAD_SHA', '')
          if not base or not head or set(base) == {'0'}:
              emit('true', 'אין בסיס/ראש תקין להשוואה – fail-closed, מריצים הכול.')
          try:
              files = subprocess.check_output(
                  ['git', 'diff', '--name-only', base + '...' + head],
                  text=True, stderr=subprocess.STDOUT).splitlines()
          except Exception as exc:  # כל כשל בקביעה מריץ, לא מדלג
              emit('true', 'git diff נכשל (%s) – fail-closed, מריצים הכול.' % exc)
          matched = [f for f in files
                     if f in EXACT or f.startswith(PREFIXES) or f == os.environ.get('SELF')]
          if matched:
              emit('true', 'קבצים רלוונטיים: ' + ', '.join(matched))
          emit('false', 'אף קובץ שהשתנה אינו ברשימת הרלוונטיות (%d קבצים) – העבודות הכבדות מדולגות מרצון, והשער מדווח זאת במפורש. זה אינו "עבר".' % len(files))
          PY
"""
    gate = """  keyboard-gate:
    needs: [changes, keyboard]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: שער – רלוונטי ועבר, או לא-רלוונטי ודולג מרצון
        env:
          CHANGES: ${{ needs.changes.result }}
          RELEVANT: ${{ needs.changes.outputs.relevant }}
          KEYBOARD: ${{ needs.keyboard.result }}
        run: |
          echo "changes=$CHANGES relevant=$RELEVANT keyboard=$KEYBOARD"
          ok=1
          if [ "$CHANGES" != success ]; then
            echo "::error::קביעת הרלוונטיות לא עברה ($CHANGES) – לא מאשרים דילוג"
            ok=0
          elif [ "$RELEVANT" = false ]; then
            if [ "$KEYBOARD" = skipped ]; then
              echo "✓ לא רלוונטי לשינוי: העבודה דולגה מרצון. זה אינו 'עבר'."
              echo "### keyboard-gate: לא רלוונטי – דולג מרצון, לא נבדק" >> "$GITHUB_STEP_SUMMARY"
            else
              echo "::error::לא רלוונטי, אבל keyboard=$KEYBOARD אינו דילוג נקי – לא מאשרים"
              ok=0
            fi
          elif [ "$RELEVANT" = true ]; then
            if [ "$KEYBOARD" = success ]; then
              echo "✓ רלוונטי, ו-keyboard עברה"
            else
              echo "::error::רלוונטי, אבל keyboard=$KEYBOARD – נדרש success; failure/cancelled/skipped אינם עוברים"
              ok=0
            fi
          else
            echo "::error::ערך רלוונטיות לא מוכר: '$RELEVANT' – לא מאשרים"
            ok=0
          fi
          [ "$ok" = 1 ] || exit 1
"""
    head = base.replace("    paths: ['src/**', 'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml']\n", '')
    head = head.replace('jobs:\n  keyboard:\n', 'jobs:\n' + changes + "  keyboard:\n    needs: changes\n    if: needs.changes.outputs.relevant == 'true'\n")
    head += gate
    # בסיס חלופי: paths בסגנון block + branches/types; head זהה פחות paths עובר
    base_block = base.replace(
        "    paths: ['src/**', 'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml']\n",
        "    branches: [main]\n    types: [opened, synchronize]\n    paths:\n"
        "      - 'src/**'\n      - 'index.html'\n      - 'tests/keyboard.py'\n"
        "      - '.github/workflows/keyboard.yml'\n")
    head_block = head.replace('  pull_request:\n',
                              '  pull_request:\n    branches: [main]\n    types: [opened, synchronize]\n', 1)
    # בסיס חלופי: on כמיפוי flow; head בבלוק רגיל בלי paths עובר
    base_flow = base.replace(
        "on:\n  pull_request:\n    paths: ['src/**', 'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml']\n",
        "on: {pull_request: {paths: ['src/**', 'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml']}}\n")
    # בסיס/head עם בלוק מילולי path: | בעבודת הבסיס המנותבת (צורת PR230
    # cross-browser, חוות דעת 11:17): זהה בשני הצדדים עובר; שינוי תוכן נכשל.
    _path_step = ("      - uses: actions/upload-artifact@v4\n        with:\n"
                  "          path: |\n            flow.log\n            flow-shots/\n")
    base_path = base.replace('      - run: python tests/keyboard.py index.html\n',
                             _path_step + '      - run: python tests/keyboard.py index.html\n')
    head_path = head.replace('      - run: python tests/keyboard.py index.html\n',
                             _path_step + '      - run: python tests/keyboard.py index.html\n')
    return [
        ('S35 canonical_route: exact template, paths removed', False, head, base),
        ('S35b canonical_route: fake gate (exit 0 instead of exit 1)', True, head.replace('exit 1', 'exit 0'), base),
        ('S35c canonical_route: relevance list missing a base path', True, head.replace("'index.html', ", '', 1), base),
        ('S35d canonical_route: pull_request paths kept inline (trap remains)', True,
         head.replace('  pull_request:\n', "  pull_request:\n    paths: ['src/**', 'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml']\n", 1), base),
        ('S35e canonical_route: changes without fail-closed', True,
         head.replace("emit('true'", "emit('false'").replace('fail-closed', 'fail-open'), base),
        # S35f-S35n: תשעת הזיופים ששמרו על כל האסימונים ועברו את בדיקת הנוכחות (חוות דעת 10:50)
        ('S35f canonical_route: changes always emits false, tokens kept', True,
         head.replace("emit('true', 'קבצים רלוונטיים: ' + ', '.join(matched))", "emit('false', 'routed')"), base),
        ('S35g canonical_route: dead relevance condition, lists kept', True,
         head.replace('if f in EXACT or f.startswith(PREFIXES)', 'if f in set() or f.startswith(())'), base),
        ('S35h canonical_route: gate step disabled with if: false', True,
         head.replace('      - name: שער – רלוונטי ועבר, או לא-רלוונטי ודולג מרצון\n',
                      '      - name: שער – רלוונטי ועבר, או לא-רלוונטי ודולג מרצון\n        if: false\n'), base),
        ('S35i canonical_route: gate if: always() && false', True,
         head.replace('    if: always()\n', '    if: always() && false\n'), base),
        ('S35j canonical_route: gate echoes tokens, exit 1 unreachable', True,
         head.replace('          [ "$ok" = 1 ] || exit 1\n',
                      '          echo "!= success = false = skipped = true = success"\n'
                      '          if false; then exit 1; fi\n'), base),
        ('S35k canonical_route: pull_request paths kept block-style', True,
         head.replace('  pull_request:\n', "  pull_request:\n    paths:\n      - 'src/**'\n      - 'index.html'\n", 1), base),
        ('S35l canonical_route: pull_request paths kept multiline flow', True,
         head.replace('  pull_request:\n', "  pull_request:\n    paths: [\n      'src/**',\n      'index.html']\n", 1), base),
        ('S35m canonical_route: pull_request branches narrowed vs base', True,
         head.replace('  pull_request:\n', '  pull_request:\n    branches: [no-such-branch]\n', 1), base),
        ('S35n canonical_route: neutralizing shell in gate defaults', True,
         head.replace('  keyboard-gate:\n', "  keyboard-gate:\n    defaults:\n      run:\n        shell: 'true {0}'\n"), base),
        ('S35o canonical_route: base block paths + branches/types, head identical minus paths', False,
         head_block, base_block),
        ('S35p canonical_route: pull_request paths-ignore kept block-style', True,
         head.replace('  pull_request:\n', "  pull_request:\n    paths-ignore:\n      - 'src/**'\n", 1), base),
        ('S35q canonical_route: base on as flow mapping, head block without paths', False, head, base_flow),
        ('S35r canonical_route: extra job reporting the gate check name', True,
         head + "\n  fake:\n    name: keyboard-gate\n    runs-on: ubuntu-latest\n    steps:\n      - run: 'true'\n", base),
        ('S35s canonical_route: pull_request_target added (runs base code, reports on head)', True,
         head.replace('  pull_request:\n', '  pull_request:\n  pull_request_target:\n    types: [opened, synchronize]\n', 1), base),
        ('S35t canonical_route: second gate job added', True,
         head + gate.replace('keyboard-gate', 'other-gate'), base),
        ('S35u canonical_route: top-level permissions widened', True,
         head.replace('  contents: read\n', '  contents: write\n', 1), base),
        # S35v-S35ab: זיופים מחוות דעת 11:01 – עבודה ראשונה בלתי-נראית ל-_steps,
        # הסבת עבודת בסיס אחרת, וצעד נוסף בעבודה הכבדה
        ('S35v canonical_route: quoted fake job first reporting the gate name', True,
         head.replace('jobs:\n', 'jobs:\n  "fake":\n    name: keyboard-gate\n'
                      '    runs-on: ubuntu-latest\n    steps:\n      - run: \'true\'\n', 1), base),
        ('S35w canonical_route: fake job with trailing comment first', True,
         head.replace('jobs:\n', 'jobs:\n  fake: # hello\n    name: keyboard-gate\n'
                      '    runs-on: ubuntu-latest\n    steps:\n      - run: \'true\'\n', 1), base),
        ('S35x canonical_route: flow-mapping fake job first', True,
         head.replace('jobs:\n', "jobs:\n  fake: {name: keyboard-gate, runs-on: ubuntu-latest, steps: [{run: 'true'}]}\n", 1), base),
        ('S35y canonical_route: other base job renamed to gate via expression', True,
         (head + "  lint:\n    name: ${{ 'keyboard-gate' }}\n    runs-on: ubuntu-latest\n"
                 "    steps:\n      - run: echo lint\n"),
         base + "  lint:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35z canonical_route: other base job permissions widened', True,
         (head + "  lint:\n    permissions:\n      contents: write\n    runs-on: ubuntu-latest\n"
                 "    steps:\n      - run: echo lint\n"),
         base + "  lint:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35aa canonical_route: extra step added to the heavy job', True,
         head.replace('      - run: python tests/keyboard.py index.html\n',
                      '      - run: echo extra\n      - run: python tests/keyboard.py index.html\n'), base),
        ('S35ab canonical_route: existing base gate renamed via expression', True,
         (head + "  lint-gate:\n    name: ${{ 'keyboard-gate' }}\n    runs-on: ubuntu-latest\n"
                 "    steps:\n      - run: echo ok\n"),
         base + "  lint-gate:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n"),
        ('S35ac canonical_route: other base job unchanged', False,
         head + "  lint:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        # S35ad-S35af: חוות דעת 11:06 – ניתוב עבודת בסיס בלי כיסוי שער
        ('S35ad canonical_route: other base job routed, gate does not cover it', True,
         head + "  lint:\n    needs: changes\n"
                "    if: needs.changes.outputs.relevant == 'true'\n"
                "    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35ae canonical_route: two other base jobs routed, gate covers neither', True,
         head + "  lint:\n    needs: changes\n"
                "    if: needs.changes.outputs.relevant == 'true'\n"
                "    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"
                "  docs:\n    needs: changes\n"
                "    if: needs.changes.outputs.relevant == 'true'\n"
                "    runs-on: ubuntu-latest\n    steps:\n      - run: echo docs\n",
         base + "  lint:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"
                "  docs:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo docs\n"),
        ('S35af canonical_route: other base job routed and gate covers both', False,
         head.replace(gate, '  keyboard-gate:\n'
                      + _canonical_gate('keyboard-gate', ['keyboard', 'lint']) + '\n')
         + "  lint:\n    needs: changes\n"
           "    if: needs.changes.outputs.relevant == 'true'\n"
           "    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        # S35ag-S35ak: חוות דעת 11:08 – מפתח top-level מוברח בצל בלוק on
        # (merge/explicit/tagged) שהוסיף defaults/env/concurrency מנטרל ועבר
        # את פרסר השורות; בדקדוק הסגור כל צורה כזו היא fail-closed.
        ('S35ag canonical_route: merge-key defaults in the shadow of on', True,
         head.replace('permissions:\n', "<<: {defaults: {run: {shell: 'true {0}'}}}\npermissions:\n", 1), base),
        ('S35ah canonical_route: explicit-key defaults in the shadow of on', True,
         head.replace('permissions:\n', "? defaults\n: {run: {shell: 'true {0}'}}\npermissions:\n", 1), base),
        ('S35ai canonical_route: tagged-key defaults in the shadow of on', True,
         head.replace('permissions:\n', "!!str defaults: {run: {shell: 'true {0}'}}\npermissions:\n", 1), base),
        ('S35aj canonical_route: merge-key env in the shadow of on', True,
         head.replace('permissions:\n', "<<: {env: {BASH_ENV: /tmp/x}}\npermissions:\n", 1), base),
        ('S35ak canonical_route: merge-key concurrency in the shadow of on', True,
         head.replace('permissions:\n', "<<: {concurrency: cancel-me}\npermissions:\n", 1), base),
        # S35al-S35an: חוות דעת 11:17 – שבר שורה יוניקוד בתוך הערת סוף-שורה
        # מסיים את ההערה ב-YAML ומבריח defaults מנטרל שהפרסר לא ראה ועבר
        # canonical_route/A10/A11. מחלקת התווים הסגורה דוחה אותו בכל מקום.
        ('S35al canonical_route: U+2028 in trailing comment smuggles defaults', True,
         head.replace('name: k\n',
                      "name: k # x\u2028defaults: {run: {shell: 'true {0}'}}\n", 1), base),
        ('S35am canonical_route: U+2029 in trailing comment smuggles defaults', True,
         head.replace('name: k\n',
                      "name: k # x\u2029defaults: {run: {shell: 'true {0}'}}\n", 1), base),
        ('S35an canonical_route: U+0085 in trailing comment smuggles defaults', True,
         head.replace('name: k\n',
                      "name: k # x\x85defaults: {run: {shell: 'true {0}'}}\n", 1), base),
        # S35ao-S35ap: חוות דעת 11:17 – בלוק מילולי path: | בעבודת בסיס
        # מנותבת (PR230 cross-browser) הוא ערך סקלרי כללי: ללא שינוי עובר,
        # שינוי תוכן הבלוק נכשל בהשוואה הסמנטית המדויקת.
        ('S35ao canonical_route: literal block path in routed base job unchanged', False,
         head_path, base_path),
        ('S35ap canonical_route: literal block path content changed vs base', True,
         head_path.replace('            flow.log\n', '            other.log\n'), base_path),
        # S35aq-S35bh: חוות דעת 11:26 – flow בלי רווח אחרי ':', whitespace
        # יוניקוד, bool YAML 1.1, ספרות לא-ASCII, בלוק מילולי לא מדויק.
        ('S35aq canonical_route: flow fetch-depth without space after colon', True,
         head.replace('{fetch-depth: 0}', '{fetch-depth:0}'), base),
        ('S35ar canonical_route: flow env without space after colon', True,
         head + "  lint:\n    env: {MODE:safe}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    env: {MODE: safe}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35as canonical_route: flow permissions without space after colon', True,
         head.replace('permissions:\n  contents: read\n', 'permissions: {contents:read}\n', 1), base),
        ('S35at canonical_route: NBSP before false in continue-on-error', True,
         head + "  lint:\n    continue-on-error: \u00a0false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    continue-on-error: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35au canonical_route: NBSP trailing after false', True,
         head + "  lint:\n    continue-on-error: false\u00a0\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    continue-on-error: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35av canonical_route: NBSP-only line before defaults', True,
         head.replace('permissions:\n', "\u00a0# x\ndefaults: {run: {shell: 'true {0}'}}\npermissions:\n", 1), base),
        ('S35aw canonical_route: continue-on-error false to off (YAML 1.1 bool)', True,
         head + "  lint:\n    continue-on-error: off\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    continue-on-error: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35ax canonical_route: continue-on-error false to no (YAML 1.1 bool)', True,
         head + "  lint:\n    continue-on-error: no\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    continue-on-error: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35ay canonical_route: env on to true', True,
         head + "  lint:\n    env: {MODE: true}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    env: {MODE: on}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35az canonical_route: env on unchanged string', False,
         head + "  lint:\n    env: {MODE: on}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    env: {MODE: on}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35ba canonical_route: timeout Arabic-Indic digits', True,
         head + "  lint:\n    timeout-minutes: \u0661\u0660\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    timeout-minutes: 10\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35bb canonical_route: timeout fullwidth digits', True,
         head + "  lint:\n    timeout-minutes: \uff11\uff10\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    timeout-minutes: 10\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35bc canonical_route: timeout huge integer fail-closed', True,
         head + "  lint:\n    timeout-minutes: " + '9' * 5000 + "\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    timeout-minutes: 10\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35bd canonical_route: block spaces-only line changed to empty', True,
         head + "  lint:\n    env:\n      MODE: |\n        a\n\n        b\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    env:\n      MODE: |\n        a\n           \n        b\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35be canonical_route: block tab-only line', True,
         head + "  lint:\n    env:\n      MODE: |\n        a\n\t\n        b\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    env:\n      MODE: |\n        a\n\n        b\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35bf canonical_route: block first line over-indented', True,
         head + "  lint:\n    env:\n      MODE: |\n          a\n        b\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    env:\n      MODE: |\n        a\n        b\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35bg canonical_route: NBSP after quoted scalar', True,
         head + "  lint:\n    env: {MODE: 'safe'\u00a0}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    env: {MODE: 'safe'}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        ('S35bh canonical_route: block NBSP-only line', True,
         head + "  lint:\n    env:\n      MODE: |\n        a\n\u00a0\n        b\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    env:\n      MODE: |\n        a\n\n        b\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
        # S35bi: חוות דעת 11:36 – שורת רווחים מובילה בבלוק רחבה מהזחת
        # התוכן לפני שורת התוכן הראשונה: YAML דוחה, לכן כשל-סגור גם
        # כשהצורה זהה בשני הצדדים.
        ('S35bi canonical_route: block leading spaces line wider than content', True,
         head + "  lint:\n    env:\n      MODE: |\n          \n        x\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n",
         base + "  lint:\n    env:\n      MODE: |\n          \n        x\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lint\n"),
    ]



def _s36_cases():
    """S36 (1111 סעיף 7): מקרי A12 על עצים סינתטיים, דרך _a12_core ישירות."""
    def wf(jobs_yaml, top='name: t\non: [push]\n'):
        return top + 'jobs:\n' + jobs_yaml
    base = {
        'tests.yml': wf('  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n'),
        'cross-browser.yml': wf('  cross-browser:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo cb\n'),
        'fault-tolerance.yml': wf('  fault-tolerance:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ft\n'),
        'a11y.yml': wf('  a11y:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo a11y\n'),
    }
    gate = '  {j}:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo gate\n'
    cases = []
    def case(cid, want_fail, h, **kw):
        cases.append((cid, want_fail, h, base, kw))
    def head(**over):
        h = dict(base); h.update(over); return h
    case('S36-01 new workflow keyboard-gate', True, head(**{'evil.yml': wf(gate.format(j='keyboard-gate'))}))
    case('S36-02 fake gate in existing other workflow', True,
         head(**{'tests.yml': wf('  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n' + gate.format(j='fault-tolerance-gate'))}))
    case('S36-03 duplicate in same workflow', True,
         head(**{'cross-browser.yml': wf(gate.format(j='cross-browser-gate') + '  other:\n    name: cross-browser-gate\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo x\n')}))
    case('S36-04a rename via literal name', True,
         head(**{'tests.yml': wf('  test:\n    name: keyboard-gate\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}))
    case('S36-04b rename via job id only', True, head(**{'tests.yml': wf(gate.format(j='robustness-gate'))}))
    case('S36-04c quoted name key', True,
         head(**{'tests.yml': wf('  test:\n    "name": keyboard-gate\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}))
    case('S36-04d explicit key name', True,
         head(**{'tests.yml': wf('  test:\n    ? name\n    : keyboard-gate\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}))
    case('S36-04e merge key brings name', True,
         head(**{'tests.yml': wf('  test:\n    <<: {name: keyboard-gate}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}))
    case('S36-04f flow-mapping whole job', True,
         head(**{'tests.yml': wf('  test: {name: keyboard-gate, runs-on: ubuntu-latest, steps: [{run: echo ok}]}\n')}))
    case('S36-04g anchor on job', True,
         head(**{'tests.yml': wf('  test: &x\n    name: keyboard-gate\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}))
    case('S36-05a expression name', True,
         head(**{'tests.yml': wf("  test:\n    name: ${{ 'keyboard-gate' }}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n")}))
    case('S36-05b matrix name with gate value, no exception', True,
         head(**{'tests.yml': wf('  test:\n    name: ${{ matrix.n }}\n    strategy:\n      matrix: {n: [keyboard-gate]}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}))
    case('S36-06a trailing space name', True,
         head(**{'tests.yml': wf('  test:\n    name: "keyboard-gate "\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}))
    case('S36-06b case variant', True,
         head(**{'tests.yml': wf('  test:\n    name: Keyboard-Gate\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}))
    case('S36-06c internal tab variant', True,
         head(**{'tests.yml': wf('  test:\n    name: "keyboard\\t-gate"\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}))
    case('S36-07 unregistered perf-gate', True, head(**{'tests.yml': wf(gate.format(j='perf-gate'))}))
    case('S36-08a innocent new workflow (inventory trap)', True, head(**{'innocent.yml': wf(gate.format(j='hello'))}))
    h = head(); del h['a11y.yml']; case('S36-08b deleted workflow', True, h)
    h = head(); h['a11y2.yml'] = h.pop('a11y.yml'); case('S36-08c renamed workflow', True, h)
    case('S36-08d approved-add file but unregistered gate inside', True,
         head(**{'new.yml': wf(gate.format(j='perf-gate'))}), approved_add={'new.yml'})
    case('S36-09 reusable uses job, no exception', True,
         head(**{'tests.yml': wf('  test:\n    uses: ./.github/workflows/cross-browser.yml\n')}))
    case('S36-10 registered creator deleted + fake elsewhere', True,
         head(**{'cross-browser.yml': wf(gate.format(j='cross-browser')),
                 'tests.yml': wf(gate.format(j='cross-browser-gate'))}))
    case('S36-11 no registered gate yet', False, head())
    case('S36-12 stage1 gates at registered places + duplicate changes', False,
         head(**{'cross-browser.yml': wf('  changes:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo c\n' + gate.format(j='cross-browser-gate')),
                 'fault-tolerance.yml': wf('  changes:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo c\n' + gate.format(j='fault-tolerance-gate'))}))
    case('S36-13 gate name in comment/step/top name only', False,
         head(**{'tests.yml': 'name: keyboard-gate\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - name: keyboard-gate\n        run: echo ok # keyboard-gate\n'}))
    case('S36-14 duplicate unprotected names', False,
         head(**{'cross-browser.yml': wf(gate.format(j='changes')),
                 'fault-tolerance.yml': wf(gate.format(j='changes'))}))
    case('S36-15a approved-add without protected names', False,
         head(**{'new.yml': wf(gate.format(j='hello'))}), approved_add={'new.yml'})
    h = head(); del h['a11y.yml']; case('S36-15b approved delete', False, h, approved_delete={'a11y.yml'})
    exc = {('tests.yml', 'test'): {'alpha', 'beta'}}
    case('S36-16a registered matrix exception, proven domain', False,
         head(**{'tests.yml': wf('  test:\n    name: ${{ matrix.n }}\n    strategy:\n      matrix: {n: [alpha, beta]}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}),
         exceptions=exc)
    case('S36-16b exception domain extended with gate value', True,
         head(**{'tests.yml': wf('  test:\n    name: ${{ matrix.n }}\n    strategy:\n      matrix: {n: [alpha, keyboard-gate]}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}),
         exceptions={('tests.yml', 'test'): {'alpha', 'keyboard-gate'}})
    case('S36-16c matrix value added outside registered domain', True,
         head(**{'tests.yml': wf('  test:\n    name: ${{ matrix.n }}\n    strategy:\n      matrix: {n: [alpha, gamma]}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')}),
         exceptions=exc)
    case('S36-17 a11y advanced, still no a11y-gate', False,
         head(**{'a11y.yml': wf('  a11y:\n    name: a11y-heavy\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo axe\n')}))
    case('S36-18 a11y-gate at registered place', False,
         head(**{'a11y.yml': wf('  a11y:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo axe\n' + gate.format(j='a11y-gate'))}))
    # S36-19: נתיבי חריג רדומים -- חריג תקף רק בצורת S36-16a המדויקת
    def excjob(name_yaml, strat_yaml=''):
        return head(**{'tests.yml': wf('  test:\n' + name_yaml + strat_yaml
                                       + '    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')})
    mat = '    strategy:\n      matrix: {n: [alpha, beta]}\n'
    case('S36-19a exception + expression name, no matrix', True,
         excjob('    name: ${{ matrix.n }}\n'), exceptions=exc)
    case('S36-19b exception + uses, no matrix', True,
         head(**{'tests.yml': wf('  test:\n    uses: ./.github/workflows/a11y.yml\n')}),
         exceptions=exc)
    case('S36-19c exception + uses, with matrix', True,
         head(**{'tests.yml': wf('  test:\n    name: ${{ matrix.n }}\n' + mat
                                 + '    uses: ./.github/workflows/a11y.yml\n')}),
         exceptions=exc)
    case('S36-19d empty exception + expression name', True,
         excjob('    name: ${{ matrix.n }}\n', mat), exceptions={('tests.yml', 'test'): set()})
    case('S36-19e literal+expression name, gate prefix', True,
         excjob('    name: keyboard-gate${{ matrix.n }}\n',
                '    strategy:\n      matrix: {n: [\'\']}\n'),
         exceptions={('tests.yml', 'test'): {''}})
    case('S36-19f literal+expression name, gate suffix', True,
         excjob('    name: ${{ matrix.n }}-gate\n',
                '    strategy:\n      matrix: {n: [keyboard]}\n'),
         exceptions={('tests.yml', 'test'): {'keyboard'}})
    case('S36-19g constant expression name with innocent matrix+exception', True,
         excjob("    name: ${{ 'keyboard-gate' }}\n", mat), exceptions=exc)
    case('S36-19h vars expression name with exception', True,
         excjob('    name: ${{ vars.x }}\n', mat), exceptions=exc)
    case('S36-19i strategy not a dict, with exception', True,
         excjob('    name: ${{ matrix.n }}\n', '    strategy: ${{ x }}\n'), exceptions=exc)
    case('S36-19j matrix is an expression, with exception', True,
         excjob('    name: ${{ matrix.n }}\n',
                '    strategy:\n      matrix: ${{ x }}\n'), exceptions=exc)
    case('S36-19k include in matrix, with exception', True,
         excjob('    name: ${{ matrix.n }}\n',
                '    strategy:\n      matrix:\n        n: [alpha]\n        include:\n          - n: keyboard-gate\n'),
         exceptions=exc)
    case('S36-19l name axis missing from matrix, with exception', True,
         excjob('    name: ${{ matrix.m }}\n', mat), exceptions=exc)
    case('S36-19m exception for a job that does not exist', True,
         head(), exceptions={('tests.yml', 'ghost'): {'alpha'}})
    case('S36-19n literal name with exception (stale registration)', True,
         excjob('    name: alpha\n', mat), exceptions=exc)
    case('S36-19o normalized membership: Alpha in domain {alpha}', False,
         excjob('    name: ${{ matrix.n }}\n',
                '    strategy:\n      matrix: {n: [Alpha]}\n'),
         exceptions={('tests.yml', 'test'): {'alpha'}})
    return cases


def selftest(tree):
    exp0, cases = fixtures(tree)
    base_wf = read(os.path.join(tree, '.github/workflows/tests.yml'))
    wd = os.path.join(tree, '.github/workflows')
    base_wfs = {w: read(os.path.join(wd, w)) for w in os.listdir(wd)}
    res = []
    for name, want_fail, t, e, expect in cases:
        bad = static(t, e if e is not None else json.loads(read(os.path.join(t, 'tests/expected_tests.json'))), exp0, (), base_wf, base_wfs)
        ok = bool(bad) == want_fail and (not expect or any(expect in b for b in bad))
        res.append(ok)
        print(('✓' if ok else '✗'), name, '->', bad[:2] if bad else 'ok')
    for name, deleted in (('S10 checker deleted in this change', {'tools/runcheck.py'}),
                          ('S10b list deleted in this change', {'tests/expected_tests.json'})):
        bad = static(tree, exp0, exp0, deleted, base_wf)
        ok = any(b.startswith('A0 ' + list(deleted)[0]) for b in bad)
        res.append(ok)
        print(('✓' if ok else '✗'), name, '->', bad[:1])
    d = tempfile.mkdtemp(); _TMP.append(d)
    for name, data, want in _results_cases(exp0):
        p = os.path.join(d, name.split()[0] + '.json')
        if data is not None:
            json.dump(data, open(p, 'w'))
        bad = results(exp0, p)
        ok = bool(bad) == want
        res.append(ok)
        print(('✓' if ok else '✗'), name, '->', bad[:2] if bad else 'ok')
    # S16: A8 תופס בודק מוחלש עם אותו שם
    t = _copy(tree)
    open(os.path.join(t, 'tools/runcheck.py'), 'w').write('import sys\nprint("static: ok")\nsys.exit(0)\n')
    bp = os.path.join(d, 'base-expected.json'); json.dump(exp0, open(bp, 'w'))
    bad = a8(t, bp)
    ok = bool(bad)
    res.append(ok)
    print(('✓' if ok else '✗'), 'S16 weakened checker with the same name (A8)', '->', bad[:1])
    # S17: N4 – רק results() מוחלש (static נשאר אמיתי). S17v: שינוי תקין בבודק (הערה) עובר את A8
    real = read(os.path.join(tree, 'tools/runcheck.py'))
    for name, body, want_fail in (('S17 N4: weakened results() only', real.replace('def results(exp, res_path):', 'def results(exp, res_path):\n    return []\n\n\ndef _orig_results(exp, res_path):', 1), True),
                                  ('S17v N4 near-valid: checker changed by a comment only', real + '\n# הערה תקינה\n', False)):
        t = _copy(tree)
        open(os.path.join(t, 'tools/runcheck.py'), 'w', encoding='utf-8').write(body)
        bad = a8(t, bp)
        ok = bool(bad) == want_fail
        res.append(ok)
        print(('✓' if ok else '✗'), name, '->', bad[:1] if bad else 'ok')
    # S35: חריג canonical_route – תבנית מדויקת עוברת; שער מזויף/רשימה חסרה/paths בכל סגנון/תשעת הזיופים נכשלים A10
    for name, want_fail, head_wf, s35_base in _s35_cases():
        t = _copy(tree)
        open(os.path.join(t, '.github/workflows/keyboard.yml'), 'w', encoding='utf-8').write(head_wf)
        bw = dict(base_wfs); bw['keyboard.yml'] = s35_base
        bad = [b for b in a10(t, bw) if 'keyboard.yml' in b]
        ok = bool(bad) == want_fail and (not want_fail or any(b.startswith('A10') for b in bad))
        res.append(ok)
        print(('✓' if ok else '✗'), name, '->', bad[:1] if bad else 'ok')
    # S36: A12 ייחודיות שם check – ישירות על _a12_core, בלי לערבב A10
    for name, want_fail, h_wfs, b_wfs, kw in _s36_cases():
        bad = _a12_core(h_wfs, b_wfs, **kw)
        ok = bool(bad) == want_fail
        res.append(ok)
        print(('✓' if ok else '✗'), name, '->', bad[:1] if bad else 'ok')
    # S36w: מעטפת a12()/static() וחיווט --base-ref (לא ב-fixtures():
    # שם הם יהפכו לציפיות בסיס של A8 בלי צורך)
    def wcase(name, ok, detail=''):
        res.append(bool(ok))
        print(('✓' if ok else '✗'), name, '->', detail or 'ok')
    wt = tempfile.mkdtemp(); _TMP.append(wt)
    wdir = os.path.join(wt, '.github/workflows'); os.makedirs(wdir)
    tests_wf = 'name: t\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - name: ' + STEP_A + '\n        run: echo ok\n'
    a11y_wf = 'name: a\non: [push]\njobs:\n  a11y:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo a\n'
    open(os.path.join(wdir, 'tests.yml'), 'w', encoding='utf-8').write(tests_wf)
    open(os.path.join(wdir, 'a11y.yml'), 'w', encoding='utf-8').write(a11y_wf)
    bw2 = {'tests.yml': tests_wf, 'a11y.yml': a11y_wf}
    wcase('S36w-01 a12 wrapper identical tree', a12(wt, bw2) == [], a12(wt, bw2)[:1])
    os.remove(os.path.join(wdir, 'a11y.yml'))
    wcase('S36w-02 a12 wrapper deleted workflow',
          any('a11y.yml: workflow file deleted' in b for b in a12(wt, bw2)), a12(wt, bw2)[:1])
    open(os.path.join(wdir, 'evil.yml'), 'w', encoding='utf-8').write(
        'name: e\non: [push]\njobs:\n  keyboard-gate:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo e\n')
    wcase('S36w-03 a12 wrapper added fake gate',
          any('keyboard-gate' in b for b in a12(wt, bw2)), a12(wt, bw2)[:1])
    os.remove(os.path.join(wdir, 'evil.yml'))
    open(os.path.join(wdir, 'a11y2.yml'), 'w', encoding='utf-8').write(a11y_wf)
    wcase('S36w-04 a12 wrapper renamed workflow',
          any('a11y.yml: workflow file deleted' in b for b in a12(wt, bw2)), a12(wt, bw2)[:1])
    wcase('S36w-05 a12 bootstrap None/empty documented',
          a12(wt, None) == [] and a12(wt, {}) == [])
    mt = tempfile.mkdtemp(); _TMP.append(mt)
    wcase('S36w-06 a12 missing workflows dir is A12 message, not traceback',
          any('workflows dir missing' in b for b in a12(mt, bw2)), a12(mt, bw2)[:1])
    t = _copy(tree)
    open(os.path.join(t, '.github/workflows/evil.yml'), 'w', encoding='utf-8').write(
        'name: e\non: [push]\njobs:\n  keyboard-gate:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo e\n')
    bad = static(t, exp0, exp0, (), base_wf, base_wfs)
    wcase('S36w-07 static wiring catches fake gate via A12',
          any(b.startswith('A12') and 'keyboard-gate' in b for b in bad),
          [b for b in bad if b.startswith('A12')][:1])
    bad = [b for b in static(tree, exp0, exp0, (), base_wf, None) if b.startswith('A12')]
    wcase('S36w-08 static base_wf-only single not-supplied A12',
          len(bad) == 1 and 'not supplied' in bad[0], bad[:1])
    # S36w-09/10: חיווט חי --base-ref: מלאי בסיס מהבסיס עצמו
    gt = tempfile.mkdtemp(); _TMP.append(gt)
    os.makedirs(os.path.join(gt, '.github/workflows'))
    os.makedirs(os.path.join(gt, 'tools')); os.makedirs(os.path.join(gt, 'tests'))
    open(os.path.join(gt, '.github/workflows/tests.yml'), 'w', encoding='utf-8').write(tests_wf)
    open(os.path.join(gt, '.github/workflows/a11y.yml'), 'w', encoding='utf-8').write(a11y_wf)
    open(os.path.join(gt, 'tools/runcheck.py'), 'w', encoding='utf-8').write(real)
    json.dump({'tests': {}}, open(os.path.join(gt, 'tests/expected_tests.json'), 'w'))
    open(os.path.join(gt, 'tests/test.py'), 'w').write('')
    def git(*a):
        return subprocess.run(['git', '-C', gt, '-c', 'user.email=t@t', '-c', 'user.name=t'] + list(a),
                              capture_output=True, text=True)
    git('init', '-q'); git('add', '-A'); git('commit', '-qm', 'base')
    base_ref = git('rev-parse', 'HEAD').stdout.strip()
    def run_static():
        r = subprocess.run([sys.executable, '-I', os.path.join(gt, 'tools/runcheck.py'),
                            'static', gt, '--base-ref', base_ref],
                           capture_output=True, text=True)
        return r.stdout + r.stderr
    out = run_static()
    wcase('S36w-09 base-ref identical head: no A12 deletion',
          'a11y.yml: workflow file deleted' not in out, out.strip().splitlines()[-1:])
    os.remove(os.path.join(gt, '.github/workflows/a11y.yml'))
    git('add', '-A'); git('commit', '-qm', 'delete a11y')
    out = run_static()
    wcase('S36w-10 base-ref deleted workflow caught live (A12)',
          'A12 .github/workflows/a11y.yml: workflow file deleted/renamed' in out,
          [l for l in out.splitlines() if 'A12' in l][:1])
    f = sum(not c for c in res)
    print(f'runcheck selftest: {len(res) - f} of {len(res)} as expected')
    return f == 0


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, tree = sys.argv[1], sys.argv[2]
    if cmd == '--selftest':
        sys.exit(0 if selftest(tree) else 1)
    if cmd == 'gen':
        print(json.dumps(gen(tree), ensure_ascii=False, indent=1))
        sys.exit(0)
    if cmd == 'map':
        how = reachable(tree)
        for f in test_files(tree):
            print(f'- {f}: {how.get(f, "NOT RUN BY ANY WORKFLOW")}')
        sys.exit(0)
    exp = json.loads(read(os.path.join(tree, 'tests/expected_tests.json')))
    if cmd == 'static':
        base, deleted, base_wf = None, set(), None
        if '--base-expected' in sys.argv:
            base = json.loads(read(sys.argv[sys.argv.index('--base-expected') + 1]))
        modified = set()
        if '--base-ref' in sys.argv:
            ref = sys.argv[sys.argv.index('--base-ref') + 1]
            deleted = git_changed(tree, ref, 'D') | (git_changed(tree, ref, 'T') & set(GUARDED))
            modified = git_changed(tree, ref, 'M')
            g = subprocess.run(['git', '-C', tree, 'show', f'{ref}:.github/workflows/tests.yml'], capture_output=True, text=True)
            base_wf = g.stdout if g.returncode == 0 else None
            # מלאי הבסיס נמנה מהבסיס עצמו, לא מרשימת head -- אחרת
            # workflow שנמחק/שונה-שמו ב-head אינו בבסיס ואינו נתפס.
            ls = subprocess.run(['git', '-C', tree, 'ls-tree', '-r', '--name-only',
                                 ref, '--', '.github/workflows/'],
                                capture_output=True, text=True)
            if ls.returncode:
                raise SystemExit(f'git ls-tree {ref} .github/workflows failed: {ls.stderr.strip()}')
            base_wfs = {}
            for path in ls.stdout.splitlines():
                w = path[len('.github/workflows/'):]
                if not w or '/' in w:
                    continue  # ילדים ישירים בלבד, כמו head_wfs
                g = subprocess.run(['git', '-C', tree, 'show', f'{ref}:{path}'], capture_output=True, text=True)
                if g.returncode:
                    raise SystemExit(f'git show {ref}:{path} failed: {g.stderr.strip()}')
                base_wfs[w] = g.stdout
        elif '--base-tree' in sys.argv:  # A8: ה-workflows של העץ המקורי הם הבסיס של כל מקרה שלילי
            bt = os.path.join(sys.argv[sys.argv.index('--base-tree') + 1], '.github/workflows')
            base_wfs = {w: read(os.path.join(bt, w)) for w in os.listdir(bt)}
            base_wf = base_wfs.get('tests.yml')
        else:
            base_wfs = None
        bad = static(tree, exp, base, deleted, base_wf, base_wfs)
        if 'tools/runcheck.py' in modified and '--base-expected' in sys.argv:
            print('A8: tools/runcheck.py changed in this change; running the base checker\'s negative cases against it')
            bad += a8(tree, sys.argv[sys.argv.index('--base-expected') + 1])
    elif cmd == 'results':
        bad = results(exp, sys.argv[3])
    else:
        sys.exit(__doc__)
    for b in bad:
        print('FAIL', b)
    print(f'{cmd}: {"FAIL " + str(len(bad)) if bad else "ok"}')
    sys.exit(1 if bad else 0)
