#!/usr/bin/env python3
"""בודק קבוע: בדיקה שהועברה, נמחקה או לא נקראה מפילה את ה-CI (RUNCHECK-001).

בעיה: tests/test.py נכשל רק כשמפתח ב-res הוא False (return all(res.values())). בדיקה שלא רצה לא נכנסת ל-res,
ולכן ה-CI נשאר ירוק. הבודק משווה את הקוד ואת הריצה לרשימה הצפויה tests/expected_tests.json.

שימוש:
  runcheck.py static <tree> [--base-ref SHA] [--base-expected FILE]   שלב א, בלי דפדפן (עבודה static)
  runcheck.py results <tree> <results.json>                            שלב ב, אחרי test.py (עבודה browser)
  runcheck.py map <tree>                                               איך כל קובץ בדיקה מורץ
  runcheck.py gen <tree>                                               expected_tests.json ראשון (רק באתחול)
  runcheck.py --selftest <tree>                                        מבחנים שליליים על עותקים זמניים

ב-CI הבודק ו-expected_tests.json נלקחים מהבסיס (git show $BASE:...), כמו tests/fast_path.py, כדי ש-PR לא יחליש
את הבודק שבודק אותו. ההרצה מה-head מותרת רק ב-PR שמכניס את הבודק בפעם הראשונה (ראו tests.yml).
"""
import sys, os, re, ast, json, shutil, subprocess, tempfile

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


def static(tree, exp, base, deleted=()):
    bad = []
    # A0: הבודק והרשימה לא נמחקים ולא משנים שם ב-PR (סוגר את העקיפה בשני PRים, שלב 1)
    for g in GUARDED:
        if g in deleted:
            bad.append(f'A0 {g}: deleted or renamed in this change (the checker cannot be removed)')
    # A7: ה-workflow של ה-head עדיין מריץ את שני השלבים
    wf = os.path.join(tree, '.github/workflows/tests.yml')
    w = read(wf) if os.path.exists(wf) else ''
    for what, rx in (('stage A step (python -I "$RC" static)', r'python -I "\$RC" static \.'),
                     ('stage B step (python -I "$RUNCHECK" results)', r'python -I "\$RUNCHECK" results \.\.'),
                     ('checker taken from the base in both jobs (git show "$B:tools/runcheck.py", twice)', None)):
        if rx is None:
            if len(re.findall(r'git show "\$B:tools/runcheck\.py"', w)) < 2:
                bad.append(f'A7 .github/workflows/tests.yml: no {what}')
        elif not re.search(rx, w):
            bad.append(f'A7 .github/workflows/tests.yml: no {what}')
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


def git_deleted(tree, base_ref):
    out = subprocess.run(['git', '-C', tree, 'diff', '--no-renames', '--diff-filter=D', '--name-only', base_ref, 'HEAD'],
                         capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(f'git diff {base_ref} HEAD failed: {out.stderr.strip()}')
    return set(out.stdout.split())


# ---------- --selftest ----------
def selftest(tree):
    cases = []

    def copy():
        d = tempfile.mkdtemp()
        shutil.copytree(tree, d + '/t', ignore=shutil.ignore_patterns('.git', 'node_modules', '__pycache__'))
        return d + '/t'

    def sub(t, path, old, new, count=1):
        p = os.path.join(t, path)
        s = read(p)
        assert old in s, f'selftest fixture: "{old[:60]}" not found in {path}'
        open(p, 'w', encoding='utf-8').write(s.replace(old, new, count))

    exp0 = json.loads(read(os.path.join(tree, 'tests/expected_tests.json')))
    src = read(os.path.join(tree, 'tests/test.py'))
    call = next(l for l in src.split('\n') if re.fullmatch(r'    await (dom_|visual_|session_)\w+\.run\(H,res\)', l))
    mod = call.split()[1].split('.')[0]
    first_id = sorted(exp0['tests'], key=idkey)[0]

    def check(name, want_fail, t, exp=None, base=None, deleted=(), expect=''):
        bad = static(t, exp if exp is not None else json.loads(read(os.path.join(t, 'tests/expected_tests.json'))), base, deleted)
        ok = bool(bad) == want_fail and (not expect or any(expect in b for b in bad))
        cases.append(ok)
        print(('✓' if ok else '✗'), name, '->', bad[:2] if bad else 'ok')

    check('S0 the tree as is', False, tree, base=exp0)
    t = copy(); sub(t, 'tests/test.py', call + '\n', '    # ' + call.strip() + '\n')
    check(f'S1 call to {mod} in a comment (text only)', True, t, base=exp0, expect=f'A1 {mod}: 0 calls')
    t = copy(); sub(t, 'tests/test.py', call + '\n', '    if False: ' + call.strip() + '\n')
    check(f'S2 call to {mod} under if False', True, t, base=exp0, expect='inside if/for/while/try')
    t = copy(); sub(t, 'tests/test.py', call + '\n', "    _x='" + call.strip() + "'\n")
    check(f'S3 call to {mod} inside a string', True, t, base=exp0, expect=f'A1 {mod}: 0 calls')
    t = copy(); sub(t, 'tests/test.py', call + '\n', '')
    check(f'S4 call to {mod} deleted', True, t, base=exp0, expect=f'A1 {mod}: 0 calls')
    t = copy(); sub(t, 'tests/test.py', call + '\n', ''); sub(t, 'tests/test.py', '    ' + INIT + '\n', call + '\n    ' + INIT + '\n')
    check(f'S5 call to {mod} before H/res init', True, t, base=exp0, expect='before H/res init')
    t = copy(); open(os.path.join(t, 'tests/helpers.py'), 'a', encoding='utf-8').write(f'\n# {first_id}: leftover of a moved block\n')
    check(f'S6 leftover header {first_id} in another file', True, t, base=exp0, expect=f'A4 {first_id}')
    t = copy(); sub(t, 'tests/test.py', '    ' + INIT + '\n', '    ' + INIT + "\n    res['T999 x']=True\n")
    check('S7 key T999 not listed', True, t, base=exp0, expect='A3 T999')
    t = copy(); e = json.loads(json.dumps(exp0)); del e['tests'][first_id]
    check(f'S8 {first_id} dropped from head list (base has it)', True, t, exp=e, base=exp0, expect=f'A5 {first_id}')
    e['removed'] = {first_id: 'selftest'}
    check(f'S8b {first_id} in removed but its key is still in the code (A3)', True, t, exp=e, base=exp0, expect=f'A3 {first_id}')
    t = copy(); open(os.path.join(t, 'tests/zz_orphan.py'), 'w').write('print(1)\n')
    sub(t, 'tests/test.py', '    ' + INIT + '\n', '    ' + INIT + "\n    print('zz_orphan.py')\n")
    check('S9 orphan file named only in print()', True, t, base=exp0, expect='A6 tests/zz_orphan.py')
    check('S10 checker deleted in this change', True, tree, base=exp0, deleted={'tools/runcheck.py'}, expect='A0 tools/runcheck.py')
    check('S10b list deleted in this change', True, tree, base=exp0, deleted={'tests/expected_tests.json'}, expect='A0 tests/expected_tests.json')
    t = copy(); sub(t, '.github/workflows/tests.yml', 'python -I "$RUNCHECK" results ..', 'echo skipped results ..')
    check('S11 workflow no longer runs stage B', True, t, base=exp0, expect='A7')
    # שלב ב
    d = tempfile.mkdtemp()
    full = [f'{i} x' for i in exp0['tests']]
    for name, data, want in [('S12 all expected ran', full, False), ('S13 one expected did not run', full[1:], True),
                             ('S14 empty results', [], True), ('S15 results file missing', None, True)]:
        p = os.path.join(d, name.split()[0] + '.json')
        if data is not None:
            json.dump(data, open(p, 'w'))
        bad = results(exp0, p)
        ok = bool(bad) == want
        cases.append(ok)
        print(('✓' if ok else '✗'), name, '->', bad[:2] if bad else 'ok')
    f = sum(not c for c in cases)
    print(f'runcheck selftest: {len(cases) - f} of {len(cases)} as expected')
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
        base, deleted = None, set()
        if '--base-expected' in sys.argv:
            base = json.loads(read(sys.argv[sys.argv.index('--base-expected') + 1]))
        if '--base-ref' in sys.argv:
            deleted = git_deleted(tree, sys.argv[sys.argv.index('--base-ref') + 1])
        bad = static(tree, exp, base, deleted)
    elif cmd == 'results':
        bad = results(exp, sys.argv[3])
    else:
        sys.exit(__doc__)
    for b in bad:
        print('FAIL', b)
    print(f'{cmd}: {"FAIL " + str(len(bad)) if bad else "ok"}')
    sys.exit(1 if bad else 0)
