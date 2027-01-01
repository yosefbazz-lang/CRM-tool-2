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


ROUTE_IF = "if: needs.changes.outputs.relevant == 'true'"


def _job_text(wf, job):
    j = _steps(wf).get(job)
    if not j:
        return ''
    return '\n'.join(_code(j['header'] + [l for st in j['steps'] for l in st]))


def _pr_paths(wf):
    m = re.search(r'^  pull_request:\s*\n\s+paths:\s*\[(.*?)\]', wf, re.M)
    if not m:
        return None
    return [x.strip().strip("'\"") for x in m.group(1).split(',') if x.strip()]


def canonical_route(head_wf, base_wf, wf_name, job):
    """A10 exception, narrow: needs/if routing is a hardening only with a fail-closed
    changes job and an always-reporting gate. Anything else stays a failure."""
    if _pr_paths(head_wf) is not None:
        return False
    base_paths = _pr_paths(base_wf)
    if not base_paths:
        return False
    changes = _job_text(head_wf, 'changes')
    if not changes or 'continue-on-error' in changes or re.search(r'^\s*if:', changes, re.M):
        return False
    for need in ('relevant: ${{ steps.route.outputs.relevant }}', 'fetch-depth: 0',
                 "emit('true'", 'fail-closed', f'.github/workflows/{wf_name}'):
        if need not in changes:
            return False
    if not re.search(r"'git',\s*'diff',\s*'--name-only',\s*base\s*\+\s*'\.\.\.'\s*\+\s*head", changes):
        return False
    for path in base_paths:
        if path.endswith('/**'):
            if f"'{path[:-2]}'" not in changes:
                return False
        elif f"'{path}'" not in changes:
            return False
    gates = [j for j in _steps(head_wf) if j.endswith('-gate')]
    for gate in gates:
        g = _job_text(head_wf, gate)
        needs = re.search(r'^\s*needs:\s*\[(.*?)\]', g, re.M)
        if not needs or 'changes' not in needs.group(1) or job not in needs.group(1):
            continue
        if 'continue-on-error' in g or 'if: always()' not in g:
            continue
        if f'needs.{job}.result' not in g or 'needs.changes.result' not in g:
            continue
        if 'needs.changes.outputs.relevant' not in g:
            continue
        if not all(x in g for x in ('!= success', '= false', '= skipped', '= true', '= success', 'exit 1')):
            continue
        return True
    return False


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
                    stripped = sorted((job, tuple(x for x in jc if x not in ('needs: changes', ROUTE_IF)), sc)
                                        for job, jc, sc in h)
                    added = [x for _, jc, _ in h for x in jc if x in ('needs: changes', ROUTE_IF)]
                    if (stripped == conds and len(added) == 2 * len(h)
                            and all(canonical_route(head_wfs[w], base_wfs[w], w, job) for job, _, _ in h)):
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
    t = _copy(tree)
    open(os.path.join(t, '.github/workflows/extra.yml'), 'w', encoding='utf-8').write(
        'name: extra\non: [pull_request]\njobs:\n  extra:\n    runs-on: ubuntu-latest\n    if: false\n'
        '    steps:\n      - uses: actions/checkout@v4\n      - name: n\n' + run)
    out.append(('S31v near-valid: an extra run of the node tests in a new workflow, the original step kept', False, t, None, ''))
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
    t = _copy(tree); open(os.path.join(t, '.github/workflows/ok.yml'), 'w', encoding='utf-8').write(spoof.replace('  statuses: write\n', '').replace('-f context=runcheck-guard', '-f context=other'))
    out.append(('S34v F5 near-valid: a new workflow with read-only permissions', False, t, None, ''))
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
    """S35: חריג canonical_route ב-A10. בסיס סינתטי עם paths, head מנותב; כל סטייה מהדפוס הקנוני נכשלת."""
    base = ("name: k\non:\n  pull_request:\n"
            "    paths: ['src/**', 'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml']\n"
            "permissions:\n  contents: read\njobs:\n  keyboard:\n    runs-on: ubuntu-latest\n"
            "    steps:\n      - uses: actions/checkout@v4\n      - run: python tests/keyboard.py index.html\n")
    changes = ("  changes:\n    runs-on: ubuntu-latest\n    outputs:\n"
               "      relevant: ${{ steps.route.outputs.relevant }}\n    steps:\n"
               "      - uses: actions/checkout@v4\n        with: {fetch-depth: 0}\n"
               "      - id: route\n        run: |\n          python3 - <<'PY'\n"
               "          import os, subprocess, sys\n"
               "          EXACT = {'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml'}\n"
               "          PREFIXES = ('src/',)\n"
               "          def emit(value, why):\n"
               "              open(os.environ['GITHUB_OUTPUT'], 'a').write('relevant=%s\\n' % value); sys.exit(0)\n"
               "          base, head = os.environ.get('BASE', ''), os.environ.get('HEAD_SHA', '')\n"
               "          if not base or not head:\n"
               "              emit('true', 'no base/head - fail-closed')\n"
               "          try:\n"
               "              files = subprocess.check_output(['git', 'diff', '--name-only', base + '...' + head], text=True).splitlines()\n"
               "          except Exception as exc:\n"
               "              emit('true', 'git diff failed (%s) - fail-closed' % exc)\n"
               "          emit('true' if any(f in EXACT or f.startswith(PREFIXES) for f in files) else 'false', 'routed')\n"
               "          PY\n")
    gate = ("  keyboard-gate:\n    needs: [changes, keyboard]\n    if: always()\n"
            "    runs-on: ubuntu-latest\n    steps:\n      - env:\n"
            "          CHANGES: ${{ needs.changes.result }}\n"
            "          RELEVANT: ${{ needs.changes.outputs.relevant }}\n"
            "          HEAVY: ${{ needs.keyboard.result }}\n"
            "        run: |\n          ok=1\n"
            "          if [ \"$CHANGES\" != success ]; then ok=0\n"
            "          elif [ \"$RELEVANT\" = false ]; then [ \"$HEAVY\" = skipped ] || ok=0\n"
            "          elif [ \"$RELEVANT\" = true ]; then [ \"$HEAVY\" = success ] || ok=0\n"
            "          else ok=0; fi\n          [ \"$ok\" = 1 ] || exit 1\n")
    head = base.replace("    paths: ['src/**', 'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml']\n", '')
    head = head.replace('jobs:\n  keyboard:\n', 'jobs:\n' + changes + "  keyboard:\n    needs: changes\n    if: needs.changes.outputs.relevant == 'true'\n")
    head += gate
    return base, [
        ('S35 canonical_route: fail-closed changes + always gate, paths removed', False, head),
        ('S35b canonical_route: fake gate (exit 0 instead of exit 1)', True, head.replace('exit 1', 'exit 0')),
        ('S35c canonical_route: relevance list missing a base path', True, head.replace("'index.html', ", '', 1)),
        ('S35d canonical_route: pull_request paths kept (trap remains)', True,
         head.replace('  pull_request:\n', "  pull_request:\n    paths: ['src/**', 'index.html', 'tests/keyboard.py', '.github/workflows/keyboard.yml']\n", 1)),
        ('S35e canonical_route: changes without fail-closed', True,
         head.replace("emit('true'", "emit('false'").replace('fail-closed', 'fail-open')),
    ]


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
    # S35: חריג canonical_route – קנוני עובר, שער מזויף/רשימה חסרה/paths נשאר/בלי fail-closed נכשלים A10
    s35_base, s35_cases = _s35_cases()
    for name, want_fail, head_wf in s35_cases:
        t = _copy(tree)
        open(os.path.join(t, '.github/workflows/keyboard.yml'), 'w', encoding='utf-8').write(head_wf)
        bw = dict(base_wfs); bw['keyboard.yml'] = s35_base
        bad = [b for b in a10(t, bw) if 'keyboard.yml' in b]
        ok = bool(bad) == want_fail and (not want_fail or any(b.startswith('A10') for b in bad))
        res.append(ok)
        print(('✓' if ok else '✗'), name, '->', bad[:1] if bad else 'ok')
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
            base_wfs = {}
            for w in os.listdir(os.path.join(tree, '.github/workflows')):
                g = subprocess.run(['git', '-C', tree, 'show', f'{ref}:.github/workflows/{w}'], capture_output=True, text=True)
                if g.returncode == 0:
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
