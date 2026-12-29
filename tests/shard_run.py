#!/usr/bin/env python3
"""מריץ רסיס של tests/test.py, בלי לשכתב את הבדיקות.

כל יחידת עבודה ב-main() היא הצהרה עצמאית (דפדפן משלה). הרסיס מריץ
את ההצהרות המקוריות עצמן – טקסט המקור נלקח מ-test.py בזמן ריצה, לא מועתק.

שימוש:
    python3 shard_run.py <id> <path-to-index.html>     הפעלת רסיס
    python3 shard_run.py --verify                      הוכחת כיסוי ושוויון (בלי דפדפן)
"""
import ast
import asyncio
import json
import os
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
TEST = os.path.join(HERE, 'test.py')
PLAN = os.path.join(HERE, 'shards.json')


def _main_fn(src):
    tree = ast.parse(src)
    for n in tree.body:
        if isinstance(n, ast.AsyncFunctionDef) and n.name == 'main':
            return n
    raise SystemExit('main() לא נמצא ב-test.py')


def _seg(src, fn, idx):
    return ast.get_source_segment(src, fn.body[idx])


def _dedented(src, fn, idx):
    node = fn.body[idx]
    seg = ast.get_source_segment(src, node) or ''
    lines = seg.split('\n')
    pad = node.col_offset
    if pad:
        lines = [lines[0]] + [l[pad:] if l[:pad].strip() == '' else l for l in lines[1:]]
    return '\n'.join(lines)


def _header(src, fn):
    return '\n'.join(src.split('\n')[:fn.lineno - 1])


def _shadow_units(fn, plan, units):
    """יחידות שמקצות מחדש שם שמוגדר ב-defs/prelude (למשל has=bool מול async def has).

    הן חייבות לרוץ אחרונות ברסיס שלהן, אחרת הן דורסות את ההגדרה המשותפת וכל יחידה
    שאחריהן שקוראת לאותו שם נופלת ב-'bool' object is not callable (רסיס 6, CI 52484908408).
    """
    shared = set()
    for i in list(plan['prelude']) + list(plan['defs']):
        for m in ast.walk(fn.body[i]):
            if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                shared.add(m.name)
    shadow = [i for i in units if _assigned_names(fn.body[i]) & shared]
    return shadow


def build_source(src, plan, shard_id):
    fn = _main_fn(src)
    tail = list(plan['tail'])
    shard_units = list(plan['shards'][shard_id])
    shadow = set(_shadow_units(fn, plan, shard_units))
    shard_units = [i for i in shard_units if i not in shadow] + [i for i in shard_units if i in shadow]
    units = (list(plan['prelude']) + list(plan['defs']) + shard_units +
             tail[:-1])
    parts = ['    ' + x for x in plan.get('imports', [])]
    for i in units:
        parts.append(textwrap.indent(_dedented(src, fn, i), '    '))
    parts.append("    print('SHARD %s keys=%%d bad=%%d' %% (len(res), sum(1 for v in res.values() if not v)))" % shard_id)
    parts.append("    if os.environ.get('SHARD_KEYS_OUT'):\n        with open(os.environ['SHARD_KEYS_OUT'], 'w', encoding='utf-8') as _f:\n            for _k in sorted(res): _f.write(_k + chr(10))")
    parts.append(textwrap.indent(_dedented(src, fn, tail[-1]), '    '))
    body = '\n'.join(parts)
    return (_header(src, fn) + '\n\nasync def _shard(path):\n' + body +
            '\n\nif __name__ == "__main__":\n'
            '    sys.exit(0 if asyncio.run(_shard(sys.argv[1])) else 1)\n')


def _assigned_names(node):
    names = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            names.add(n.id)
        elif isinstance(n, ast.AsyncWith):
            for it in n.items:
                if it.optional_vars is not None:
                    for m in ast.walk(it.optional_vars):
                        if isinstance(m, ast.Name):
                            names.add(m.id)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(n.name)
            for a in list(n.args.args) + list(n.args.kwonlyargs) + list(n.args.posonlyargs):
                names.add(a.arg)
            if n.args.vararg: names.add(n.args.vararg.arg)
            if n.args.kwarg: names.add(n.args.kwarg.arg)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for al in n.names:
                names.add(al.asname or al.name.split('.')[0])
        elif isinstance(n, ast.ExceptHandler) and n.name:
            names.add(n.name)
        elif isinstance(n, ast.Lambda):
            for a in list(n.args.args) + list(n.args.kwonlyargs) + list(n.args.posonlyargs):
                names.add(a.arg)
    return names


def _loaded_names(node):
    names = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            names.add(n.id)
    return names


def verify():
    src = open(TEST, encoding='utf-8').read()
    fn = _main_fn(src)
    plan = json.load(open(PLAN, encoding='utf-8'))
    total = len(fn.body)
    groups = {'prelude': plan['prelude'], 'defs': plan['defs'], 'tail': plan['tail']}
    for k, units in enumerate(plan['shards']):
        groups['shard%d' % k] = units
    seen = {}
    for g, units in groups.items():
        for i in units:
            seen.setdefault(i, []).append(g)
    dup = {i: g for i, g in seen.items() if len(g) > 1}
    missing = [i for i in range(total) if i not in seen]
    print('הצהרות ב-main(): %d | בקבוצות: %d | כפולות: %d | חסרות: %d' % (total, len(seen), len(dup), len(missing)))
    if dup:
        print('כפולות:', dup)
    if missing:
        print('חסרות:', missing)

    srcs_all = sorted((_seg(src, fn, i) or '').strip() for i in range(total))
    srcs_plan = sorted((_seg(src, fn, i) or '').strip() for i in seen)
    print('שוויון טקסט המקור: %s (%d מול %d הצהרות)' % (srcs_all == srcs_plan, len(srcs_plan), len(srcs_all)))

    header_names = {'__file__', '__name__'}
    for n in ast.parse(_header(src, fn) or 'pass').body:
        for m in ast.walk(n):
            if isinstance(m, ast.Name) and isinstance(m.ctx, ast.Store):
                header_names.add(m.id)
            elif isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                header_names.add(m.name)
            elif isinstance(m, (ast.Import, ast.ImportFrom)):
                for al in m.names:
                    header_names.add(al.asname or al.name.split('.')[0])
    pre = set()
    for a in list(fn.args.args) + list(fn.args.kwonlyargs) + list(fn.args.posonlyargs):
        pre.add(a.arg)
    for line in plan.get('imports', []):
        for m in ast.walk(ast.parse(line)):
            if isinstance(m, (ast.Import, ast.ImportFrom)):
                for al in m.names:
                    pre.add(al.asname or al.name.split('.')[0])
    for i in plan['prelude'] + plan['defs']:
        pre |= _assigned_names(fn.body[i])
    builtins = set(dir(__builtins__))

    ok = True
    for k, units in enumerate(plan['shards']):
        defined = header_names | pre
        undeclared = []
        for i in units:
            node = fn.body[i]
            loads = _loaded_names(node) - _assigned_names(node)
            undeclared += [(i, n) for n in sorted(loads - defined - builtins)]
            defined |= _assigned_names(node)
        print('רסיס %d: %2d יחידות | שמות לא מוגדרים: %s' % (k, len(units), undeclared or 'אין'))
        if undeclared:
            ok = False
    print('הכרעה: %s' % ('החלוקה שלמה, זרה, ובלי תלות חוצת-רסיסים' if ok and not dup and not missing and srcs_all == srcs_plan else 'נדרשת התאמה'))
    return 0 if (ok and not dup and not missing and srcs_all == srcs_plan) else 1


def main(argv):
    if argv[1:2] == ['--verify']:
        return verify()
    if len(argv) < 3:
        print(__doc__)
        return 2
    shard_id, path = argv[1], argv[2]
    src = open(TEST, encoding='utf-8').read()
    plan = json.load(open(PLAN, encoding='utf-8'))
    code = compile(build_source(src, plan, int(shard_id)), 'shard_%s' % shard_id, 'exec')
    sys.argv = [sys.argv[0], path]
    exec(code, {'__name__': '__main__', '__file__': os.path.join(HERE, 'shard_run.py')})
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
