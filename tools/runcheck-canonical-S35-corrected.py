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


_PR_KEYS = {'branches', 'branches-ignore', 'tags', 'tags-ignore', 'types', 'paths', 'paths-ignore'}


def _yaml_scalar(s):
    """סקלר YAML פשוט (בלי עוגנים/כינויים/בלוקים): מחזיר מחרוזת או None אם לא פשוט."""
    s = s.strip()
    if not s or s[0] in '&*!|>%@`' or s in ('~', 'null', 'Null', 'NULL'):
        return None
    if s[0] == "'" and len(s) >= 2 and s[-1] == "'":
        return s[1:-1].replace("''", "'")
    if s[0] == '"' and len(s) >= 2 and s[-1] == '"':
        try:
            return json.loads(s)
        except Exception:
            return None
    if ' #' in s:
        s = s.split(' #', 1)[0].rstrip()
    if not s or any(c in s for c in '[]{},'):
        return None
    return s


def _split_flow(s):
    """מפצל תוכן flow (בלי הסוגריים החיצוניים) בפסיקים עליונים, מכבד מרכאות וקינון."""
    parts, cur, depth, quote = [], '', 0, None
    for c in s:
        if quote:
            cur += c
            if c == quote:
                quote = None
            continue
        if c in '\'"':
            quote = c; cur += c; continue
        if c in '[{':
            depth += 1
        elif c in ']}':
            depth -= 1
            if depth < 0:
                return None
        if c == ',' and depth == 0:
            parts.append(cur); cur = ''
        else:
            cur += c
    if quote or depth != 0:
        return None
    if cur.strip():
        parts.append(cur)
    return parts


def _flow_value(s):
    """ערך flow של מפתח pull_request: רשימת סקלרים, סקלר יחיד כרשימה, או None."""
    s = s.strip()
    if s.startswith('[') and s.endswith(']'):
        items = _split_flow(s[1:-1])
        if items is None:
            return None
        vals = [_yaml_scalar(x) for x in items]
        return vals if all(v is not None for v in vals) else None
    v = _yaml_scalar(s)
    return [v] if v is not None else None


def _flow_mapping(s):
    """מיפוי flow {k: v, ...} -> {מפתח: ערך גולמי} או None."""
    s = s.strip()
    if not (s.startswith('{') and s.endswith('}')):
        return None
    items = _split_flow(s[1:-1])
    if items is None:
        return None
    out = {}
    for it in items:
        m = re.match(r'''\s*(["']?)([A-Za-z0-9_-]+)\1\s*:\s*(.*?)\s*$''', it, re.S)
        if not m or m.group(2) in out:
            return None
        out[m.group(2)] = m.group(3)
    return out


def _pr_block(wf):
    """בלוק pull_request כ-{מפתח: [ערכים]} בכל סגנון YAML פשוט: inline, flow רב-שורתי,
    רשימת block, מיפוי flow, on: סקלרי/רשימה. כל צורה שלא מובנת בוודאות -> None (fail-closed),
    וגם מפתח כפול, מפתח לא מוכר, עוגן/כינוי או טאב."""
    if '\t' in wf:
        return None
    lines = wf.split('\n')
    on_at = [i for i, l in enumerate(lines) if re.match(r'''^(["']?)(on|true)\1\s*:''', l)]
    if len(on_at) != 1:
        return None
    i = on_at[0]
    inline = re.sub(r'''^(["']?)(on|true)\1\s*:\s*''', '', lines[i]).strip()
    if inline and not inline.startswith('#'):
        if inline.startswith('{'):
            events = _flow_mapping(inline)
            if events is None or 'pull_request' not in events:
                return None
            val = events['pull_request'].strip()
            if val in ('', '~', 'null', '{}'):
                return {}
            sub = _flow_mapping(val)
            if sub is None or not set(sub) <= _PR_KEYS:
                return None
            out = {}
            for k, v in sub.items():
                fv = _flow_value(v)
                if fv is None:
                    return None
                out[k] = fv
            return out
        vals = _flow_value(inline)
        return {} if vals and 'pull_request' in vals else None
    # בלוק on: עד מפתח עליון הבא
    block = []
    for l in lines[i + 1:]:
        if re.match(r'^[^\s#]', l):
            break
        block.append(l)
    events, cur = {}, None
    for l in block:
        m = re.match(r'''^  (["']?)([A-Za-z0-9_-]+)\1\s*:\s*(.*?)\s*$''', l)
        if m:
            if m.group(2) in events:
                return None
            cur = m.group(2); events[cur] = (m.group(3), [])
        elif cur is not None:
            events[cur][1].append(l)
        elif l.strip() and not l.strip().startswith('#'):
            return None
    if 'pull_request' not in events:
        return None
    inline, sub_lines = events['pull_request']
    if inline and not inline.startswith('#'):
        if inline in ('~', 'null', '{}'):
            return {} if not any(l.strip() and not l.strip().startswith('#') for l in sub_lines) else None
        sub = _flow_mapping(inline)
        if sub is None or not set(sub) <= _PR_KEYS:
            return None
        out = {}
        for k, v in sub.items():
            fv = _flow_value(v)
            if fv is None:
                return None
            out[k] = fv
        return out
    out, key, pending = {}, None, None
    def flush():
        nonlocal pending
        if pending is not None:
            fv = _flow_value(pending)
            if fv is None:
                return False
            out[key] = fv; pending = None
        return True
    for l in sub_lines:
        if not l.strip() or l.strip().startswith('#'):
            continue
        if pending is not None:  # המשך flow רב-שורתי
            pending += ' ' + l.strip()
            if pending.count('[') <= pending.count(']'):
                if not flush():
                    return None
            continue
        m = re.match(r'''^    (["']?)([A-Za-z0-9_-]+)\1\s*:\s*(.*?)\s*$''', l)
        if m:
            if m.group(2) in out or m.group(2) not in _PR_KEYS:
                return None
            key = m.group(2); val = m.group(3)
            if val and not val.startswith('#'):
                if val.startswith('[') and val.count('[') > val.count(']'):
                    pending = val
                else:
                    fv = _flow_value(val)
                    if fv is None:
                        return None
                    out[key] = fv
            else:
                out[key] = []
            continue
        m = re.match(r'^    - (.*?)\s*$', l) or re.match(r'^      - (.*?)\s*$', l)
        if m and key is not None and isinstance(out.get(key), list):
            v = _yaml_scalar(m.group(1))
            if v is None:
                return None
            out[key].append(v)
            continue
        return None
    if pending is not None and not flush():
        return None
    return out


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


def _on_events(wf):
    """אירועי on: כ-{אירוע: טקסט מנורמל של הבלוק שלו}, בכל סגנון פשוט; צורה לא מובנת -> None.
    נדרש כדי שהחריג לא יוסיף אירוע (למשל pull_request_target, שרץ מקוד הבסיס ומדווח
    check ירוק על head ה-PR) או ישנה אירוע אחר מלבד הסרת paths מ-pull_request."""
    if '\t' in wf:
        return None
    lines = wf.split('\n')
    on_at = [i for i, l in enumerate(lines) if re.match(r'''^(["']?)(on|true)\1\s*:''', l)]
    if len(on_at) != 1:
        return None
    i = on_at[0]
    inline = re.sub(r'''^(["']?)(on|true)\1\s*:\s*''', '', lines[i]).strip()
    if inline and not inline.startswith('#'):
        if inline.startswith('{'):
            events = _flow_mapping(inline)
            if events is None:
                return None
            return {k: ' '.join(v.split()) for k, v in events.items()}
        vals = _flow_value(inline)
        return {v: '' for v in vals} if vals else None
    block = []
    for l in lines[i + 1:]:
        if re.match(r'^[^\s#]', l):
            break
        block.append(l)
    events, cur = {}, None
    for l in block:
        m = re.match(r'''^  (["']?)([A-Za-z0-9_-]+)\1\s*:\s*(.*?)\s*$''', l)
        if m:
            if m.group(2) in events:
                return None
            cur = m.group(2); events[cur] = [m.group(3)]
        elif cur is not None:
            events[cur].append(l.strip())
        elif l.strip() and not l.strip().startswith('#'):
            return None
    return {k: '\n'.join(x for x in v if x and not x.startswith('#')) for k, v in events.items()}


def _top_level(wf):
    """מפתחות top-level מלבד on/jobs כ-{מפתח: טקסט מנורמל}; מפתח כפול -> None.
    החריג לא משנה permissions/concurrency/env/defaults ברמת הקובץ."""
    out, cur = {}, None
    for l in wf.split('\n'):
        m = re.match(r'''^(["']?)([A-Za-z0-9_-]+)\1\s*:\s*(.*?)\s*$''', l)
        if m:
            if m.group(2) in out:
                return None
            cur = m.group(2); out[cur] = [m.group(3)]
        elif cur is not None:
            out[cur].append(l.strip())
        elif l.strip() and not l.strip().startswith('#'):
            return None
    return {k: '\n'.join(x for x in v if x and not x.startswith('#'))
            for k, v in out.items() if k not in ('on', 'true', 'jobs')}


def canonical_route(head_wf, base_wf, wf_name, job):
    """A10 exception, narrow: needs/if routing is a hardening only with the exact canonical
    changes job and *-gate job (identity with a template derived from the base paths, the
    workflow name and the heavy job names -- never token presence) and a pull_request block
    identical to the base minus paths, in any YAML style. Anything else stays a failure."""
    head_pr, base_pr = _pr_block(head_wf), _pr_block(base_wf)
    if head_pr is None or base_pr is None:
        return False
    if 'paths' in head_pr or 'paths-ignore' in head_pr or 'paths-ignore' in base_pr:
        return False
    base_paths = base_pr.get('paths')
    if not base_paths:
        return False
    if {k: v for k, v in base_pr.items() if k != 'paths'} != head_pr:
        return False
    if len(re.findall(r'^jobs:', head_wf, re.M)) != 1:
        return False
    # שורת jobs: ריקה מערך, ואין תוכן לפני העבודה המוכרת הראשונה: עבודה ראשונה
    # ש-_steps לא מזהה (מזהה מצוטט, הערה אחרי הנקודתיים, flow, עוגן) הייתה
    # נבלעת בשקט ומדווחת check בשם השער לצד הניתוב הקנוני (חוות דעת 11:01).
    _lines = head_wf.split('\n')
    _jobs_at = [i for i, l in enumerate(_lines) if re.match(r'^jobs:\s*(#.*)?$', l)]
    if len(_jobs_at) != 1:
        return False
    for _l in _lines[_jobs_at[0] + 1:]:
        if re.match(r'^  [A-Za-z0-9_-]+:\s*$', _l):
            break
        if _l.strip() and not _l.strip().startswith('#'):
            return False
    else:
        return False
    job_keys = [k for k in re.findall(r'^  ([A-Za-z0-9_-]+):\s*$', head_wf, re.M)
                if k in _steps(head_wf)]
    if len(job_keys) != len(set(job_keys)):
        return False
    # רק עבודות הבסיס + changes + שער אחד חדש: עבודה נוספת עם name של השער מדווחת
    # check באותו שם, ושם כפול עלול לספק את בדיקת החובה במקום השער האמיתי.
    base_jobs = set(_steps(base_wf))
    new_jobs = set(job_keys) - base_jobs
    if not set(job_keys) >= base_jobs or len(new_jobs - {'changes'}) != 1 \
            or not next(iter(new_jobs - {'changes'})).endswith('-gate'):
        return False
    # שם התצוגה של כל עבודה (name: או מזהה) ייחודי, בלי תלות באותיות גדולות/קטנות
    display = []
    for j, jj in _steps(head_wf).items():
        names = [l.strip()[5:].strip().strip('"\'') for l in jj['header']
                 if re.match(r'^    name:', l)]
        if len(names) > 1:
            return False
        display.append((names[0] if names else j).lower())
    if len(display) != len(set(display)):
        return False
    # קבוצת האירועים זהה לבסיס, ואירוע שאינו pull_request זהה בדיוק
    head_events, base_events = _on_events(head_wf), _on_events(base_wf)
    if head_events is None or base_events is None or set(head_events) != set(base_events):
        return False
    if any(head_events[e] != base_events[e] for e in head_events if e != 'pull_request'):
        return False
    if _top_level(head_wf) is None or _top_level(head_wf) != _top_level(base_wf):
        return False
    want_changes = _canonical_changes(wf_name, base_paths)
    if want_changes is None or _job_text(head_wf, 'changes') != want_changes:
        return False
    jobs = _steps(head_wf)
    routed = [j for j, jj in jobs.items()
              if j != 'changes' and not j.endswith('-gate')
              and 'needs: changes' in [l.strip() for l in jj['header']]
              and ROUTE_IF in [l.strip() for l in jj['header']]]
    if job not in routed:
        return False
    # כל עבודת בסיס נעולה במלואה מול הבסיס (עבודה מנותבת: פחות שתי שורות
    # הניתוב בדיוק, ובלי needs/if אחרים בבסיס או ב-head). בלי זה עבודת בסיס
    # שאינה מריצה קובץ בדיקה (או *-gate קיים) ניתנת להסבה לשם התצוגה של השער
    # בביטוי/matrix, להרחבת permissions או ל-container/defaults/coe, וצעד
    # נוסף בעבודה הכבדה אינו נתפס ב-A10 (חוות דעת 11:01).
    for _j in base_jobs:
        if _j == 'changes':
            continue
        _head_text = _job_text(head_wf, _j).split('\n') if _job_text(head_wf, _j) else []
        _base_text = _job_text(base_wf, _j).split('\n') if _job_text(base_wf, _j) else []
        if _j in routed:
            for _route_line in ('    needs: changes', '    ' + ROUTE_IF):
                if _head_text.count(_route_line) != 1:
                    return False
                _head_text.remove(_route_line)
            if any(re.match(r'^    (needs|if):', _l) for _l in _head_text + _base_text):
                return False
        if _head_text != _base_text:
            return False
    candidates = [[job]] + [[job, other] for other in routed if other != job] \
        + [[other, job] for other in routed if other != job]
    for gate in [j for j in jobs if j.endswith('-gate')]:
        text = _job_text(head_wf, gate)
        if any(text == _canonical_gate(gate, cand) for cand in candidates):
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
    # S35: חריג canonical_route – תבנית מדויקת עוברת; שער מזויף/רשימה חסרה/paths בכל סגנון/תשעת הזיופים נכשלים A10
    for name, want_fail, head_wf, s35_base in _s35_cases():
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
