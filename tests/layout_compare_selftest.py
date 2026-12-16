# פער 11: הוכחה שהשוואת הפריסה סופרת מופעים – מופע נוסף של שגיאה ישנה נכשל, ומופע שתוקן עובר.
import json, subprocess, sys, tempfile, os
d = tempfile.mkdtemp()
def rep(n):
    return [{'width': 390, 'screen': 's', 'title': 't', 'device': 'd', 'issues': [['error', 'm', 'button.a «x» (12px)']] * n}]
for name, n in (('one', 1), ('two', 2)):
    json.dump(rep(n), open(os.path.join(d, name), 'w'))
cmp = os.path.join(os.path.dirname(__file__), 'layout_compare.py')
run = lambda a, b: subprocess.run([sys.executable, cmp, os.path.join(d, a), os.path.join(d, b)], capture_output=True).returncode
ok = run('one', 'two') == 1 and run('two', 'one') == 0 and run('one', 'one') == 0
print('השוואת הפריסה סופרת מופעים ✓' if ok else '::error::השוואת הפריסה לא תופסת מופע נוסף של שגיאה ישנה')
sys.exit(0 if ok else 1)
