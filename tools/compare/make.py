"""עמוד השוואה לפני/אחרי – בדיקת מראה בלי דקות GitHub (AGENTS.md סעיף 5ב).

שימוש:
  git show origin/main:index.html > /tmp/before.html
  python3 tools/build.py
  python3 tools/compare/make.py /tmp/before.html index.html /tmp/compare.html
פותחים את /tmp/compare.html בכרום (גם בלשונית של Claude in Chrome). כל גרסה רצה עם נתוני הבדיקה
הבדויים של tests/stub.js במצב "כבד" (window.__heavy: שמות ארוכים, הרבה אנשי קשר ומשימות).
"בדיקה אוטומטית של כל המסכים" מריצה את בודק הפריסה (tests/layout.py) על כל המסכים והמצבים,
בשישה רוחבים ובמצב כהה, ומשאירה את התוצאה ב-window.__done. "הצג" מציג מסך אחד לפני ואחרי, לצילום.
"""
import base64, json, os, re, sys
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
before, after, out = sys.argv[1:4]
L=open(os.path.join(R,'tests','layout.py'),encoding='utf-8').read()
CHECK=re.search(r'CHECK = r"""(.*?)"""',L,re.S).group(1)
STUB=open(os.path.join(R,'tests','stub.js'),encoding='utf-8').read()
# בלי פס "בגרסה N השתנו", כדי שלא יזיז את המסכים
CHG="(()=>{try{const g=Storage.prototype.getItem;Storage.prototype.getItem=function(k){return String(k).startsWith('chg-off-')?'1':g.call(this,k)}}catch(e){}})()"
def app(p):
    h=open(p,encoding='utf-8').read().replace('<script id="src0-s">','<script>'+CHG+'</script><script>window.__heavy=1</script><script>'+STUB+'</script><script id="src0-s">',1)
    return base64.b64encode(h.encode('utf-8')).decode()
A={'before':app(before),'after':app(after)}
HIDE="#chg-banner{display:none!important}#fix-tab,.fixtab{visibility:hidden!important}*{caret-color:transparent!important;transition:none!important;animation:none!important}"
page=open(os.path.join(R,'tools','compare','page.html'),encoding='utf-8').read()
page=page.replace('/*APPS*/','const APPB64='+json.dumps(A)+';').replace('/*CHECK*/','const CHECK='+json.dumps(CHECK)+';const HIDE='+json.dumps(HIDE)+';')
open(out,'w',encoding='utf-8').write(page)
print(out, len(page))
