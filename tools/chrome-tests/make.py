"""בונה עמוד אחד שמריץ את בדיקות הפעולה (tests/test.py) בתוך כרום, כשאין דקות ב-GitHub ואין דפדפן מקומי.

  python3 tools/chrome-tests/make.py index.html out.html [--only T27,T40] [--key crmtests_old]

--only: רק הבדיקות האלה (למשל להראות שבדיקה שהשתנתה נכשלת על הגרסה הקודמת). --key: שם אחר לשמירת התוצאות.

העמוד טוען Pyodide 314.0.8 (Python בדפדפן; 0.27 לא עולה ב-Chrome 155), מחליף את Playwright ב-pw_shim.py + shim.js, ומריץ את test.py כמו שהוא:
כל דף של הבדיקה הוא iframe בגודל המסך שהיא מבקשת, עם נתוני הבדיקה הבדויים (tests/stub.js).
מה לא רץ כאן: הבדיקות בלי דפדפן (רצות מקומית: if True בלי await), ו-T80 (השוואת פיקסלים מול צילומי בסיס).
התוצאות: בעמוד, וב-localStorage['crmtests'] (שורה לכל בדיקה), כדי שלא יאבדו אם הלשונית נסגרת.
"""
import ast, base64, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
args = sys.argv[1:]
def opt(n, d=None):
    if n in args: i = args.index(n); v = args[i + 1]; del args[i:i + 2]; return v
    return d
ONLY = [x for x in (opt('--only') or '').split(',') if x]; KEY = opt('--key', 'crmtests')
app, out = args[0], args[1]

src = open(os.path.join(ROOT, 'tests', 'test.py'), encoding='utf-8').read()
tree = ast.parse(src)
main = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == 'main')
has_await = lambda n: any(isinstance(x, (ast.Await, ast.AsyncWith, ast.AsyncFor)) for x in ast.walk(n))
body = []
for st in main.body:
    seg = ast.get_source_segment(src, st) or ''
    if isinstance(st, ast.If) and isinstance(st.test, ast.Constant) and st.test.value is True:
        if not has_await(st): continue                      # בדיקה בלי דפדפן – רצה מקומית
        if "'shots'" in seg: continue                         # T80: השוואת פיקסלים – לא כאן
    if ONLY and has_await(st) and not any(("res['%s " % t) in seg or ("res[f'%s " % t) in seg for t in ONLY): continue
    if isinstance(st, (ast.AsyncWith, ast.If, ast.For, ast.AsyncFor)) and has_await(st):
        name = ast.Constant('שגיאת הרצה (שורה %d)' % st.lineno)
        h = ast.ExceptHandler(type=ast.Name('Exception', ast.Load()), name='_e', body=ast.parse(
            "print('ERRBLOCK %d', repr(_e)[:300]); res['__err_%d']=False" % (st.lineno, st.lineno)).body)
        st = ast.Try(body=ast.parse("__import__('js').localStorage.setItem('%s_at', '%d')" % (KEY, st.lineno)).body + [st], handlers=[h], orelse=[], finalbody=[])
    body.append(st)
main.body = body
tree.body = [n for n in tree.body if not (isinstance(n, ast.Expr) and 'sys.exit' in (ast.get_source_segment(src, n) or ''))]
ast.fix_missing_locations(tree)
test_src = ast.unparse(tree)

FILES = {'/repo/tests/test.py': test_src, '/repo/index.html': open(app, encoding='utf-8').read()}
for f in ['stub.js', 'popups.py', 'shots.py', 'layout.py', 'protected.py', 'protected.json', 'V.py']:
    p = os.path.join(ROOT, 'tests', f)
    if os.path.exists(p): FILES['/repo/tests/' + f] = open(p, encoding='utf-8').read()
FILES['/repo/src/schema.md'] = open(os.path.join(ROOT, 'src', 'schema.md'), encoding='utf-8').read()
FILES['/repo/pw_shim.py'] = open(os.path.join(HERE, 'pw_shim.py'), encoding='utf-8').read()
B = {k: base64.b64encode(v.encode('utf-8')).decode() for k, v in FILES.items()}
shim = open(os.path.join(HERE, 'shim.js'), encoding='utf-8').read()

RUN = r'''
import sys, io, json, asyncio, builtins
sys.path.insert(0, '/repo'); import pw_shim
from js import localStorage
_lines = []
_op = builtins.print
def print(*a, **k):
    s = ' '.join(str(x) for x in a); _lines.append(s); localStorage.setItem('KEY', '\n'.join(_lines)); _op(*a, **k)
builtins.print = print
g = {'__name__': 'crmtests', '__file__': '/repo/tests/test.py', 'print': print}
exec(compile(open('/repo/tests/test.py', encoding='utf-8').read(), '/repo/tests/test.py', 'exec'), g)
ok = await g['main']('/repo/index.html')
print('ALLDONE', ok)
'''.replace('KEY', KEY)

page = '''<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><title>בדיקות צוות CRM (Claude) – פעולה</title>
<style>body{font:14px system-ui;margin:16px}#out{white-space:pre-wrap;font:12px monospace}</style></head><body>
<h2>בדיקות הפעולה (tests/test.py) – בכרום</h2><div id="st">טוען…</div><pre id="out"></pre>
<script>''' + shim + '''</script>
<script>
const FILES=''' + json.dumps(B) + ''';
const RUN=''' + json.dumps(RUN) + ''';
const K=''' + json.dumps(KEY) + ''';
window.__crmtests=async()=>{const st=document.getElementById('st'),out=document.getElementById('out');
 localStorage.setItem(K,'');localStorage.setItem(K+'_state','loading');
 const PB='https://cdn.jsdelivr.net/npm/pyodide@314.0.8/';
 if(!window.loadPyodide){await new Promise((res,rej)=>{const s=document.createElement('script');s.src=PB+'pyodide.js';s.onload=res;s.onerror=rej;document.head.append(s)})}
 const py=await loadPyodide({indexURL:PB,stdout:s=>{out.textContent+=s+'\\n'},stderr:s=>{out.textContent+='! '+s+'\\n'}});
 for(const [p,b] of Object.entries(FILES)){const dir=p.slice(0,p.lastIndexOf('/'));py.FS.mkdirTree(dir);py.FS.writeFile(p,Uint8Array.from(atob(b),c=>c.charCodeAt(0)))}
 st.textContent='רץ…';localStorage.setItem(K+'_state','running');
 try{await py.runPythonAsync(RUN);localStorage.setItem(K+'_state','done');st.textContent='הסתיים'}
 catch(e){localStorage.setItem(K+'_state','crash: '+String(e).slice(-1500));st.textContent='נפל: '+e}};
</script></body></html>'''
open(out, 'w', encoding='utf-8').write(page)
print(out, len(page))
