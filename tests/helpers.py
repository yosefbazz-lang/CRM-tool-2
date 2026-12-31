"""עזרי בדיקה משותפים ל-tests/test.py: דף עם נתוני הדמה, מעבר לשוניות ופתיחת כרטיס/עריכה.

הועברו לכאן מ-tests/test.py בלי שינוי לוגיקה. test.py נשאר נקודת הכניסה היחידה
(`python test.py <index.html>`), ושמות הבדיקות והפקודה ב-CI לא משתנים.
"""

import os
STUB=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'stub.js'),encoding='utf-8').read()
def html(p): return open(p,encoding='utf-8').read().replace('<script id="src0-s">','<script>'+STUB+'</script><script id="src0-s">',1)
async def page(b,H,w=1400,clock=None):
    pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]
    if clock: await pg.clock.set_fixed_time(clock)  # שעון הדפדפן קפוא, לפני הטעינה – הבדיקה לא תלויה בתאריך הריצה
    pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/*', lambda r: r.fulfill(body=H,content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
    await pg.goto('https://t.test/app'); await pg.wait_for_timeout(500); return pg,errs
async def tab(pg,name):
    # IMP-339/340: מגירת איש קשר בטלפון וחלון כרטיס המשימה נסגרים ב-X לפני מעבר ללשונית אחרת, כמו שהמשתמש עושה
    await pg.evaluate("()=>{for(const s of ['#view .csplit.open .cpane>.xclose','#view .twin.tpeek .tw-x']){const x=document.querySelector(s);if(x)x.click()}}")
    await pg.click(f'#tabs button:has-text("{name}")'); await pg.wait_for_timeout(300)
# IMP-339: אנשי קשר – רשימה + פרטים בצד. csel בוחר איש קשר ברשימה (בטלפון – נפתחת המגירה); cnew סוגר מגירה פתוחה ופותח "+ איש קשר חדש"
async def csel(pg,cid): await pg.evaluate("(i)=>{const r=document.getElementById('crow-'+i);if(r)r.click()}",cid); await pg.wait_for_timeout(250)
async def cnew(pg,**kw):
    await pg.evaluate("()=>{const x=document.querySelector('#view .csplit.open .cpane>.xclose');if(x)x.click()}"); await pg.wait_for_timeout(150)
    await pg.click('.cbar .btn.primary',**kw)
async def peek(pg,tid=None,nth=0):
    # IMP-340: משימה ברשימה היא אריח; לחיצה עליו פותחת חלון עם הכרטיס המלא (הלשוניות). שם עובדים עם הלשוניות
    await pg.evaluate("([t,n])=>{const L=[...document.querySelectorAll('#view section.group li.item.cardrow.tile')];const li=t?document.getElementById('task-'+t):L[n];li.querySelector('.ccat').click()}",[tid,nth]); await pg.wait_for_timeout(300)
C='#view .twin li.item.cardrow'
async def edit(pg,sel,nth=0):
    # 291: באריח אין "פתיחה ←". לחיצה על האריח פותחת את חלון המשימה, ושם "פתיחה ←" פותח את העריכה
    li=pg.locator(sel).nth(nth)  # locator, כי יש בדיקות עם :has-text
    await li.evaluate("li=>li.querySelector('.ccat').click()"); await pg.wait_for_timeout(300)
    await pg.evaluate("()=>document.querySelector('#view .twin .bopen').click()")
async def ftile(pg,cls):
    # IMP-340: מספר האריח שבכרטיס שלו (בחלון) הלשונית cls מציינת לפחות פריט אחד ("· 1" ומעלה); -1 אם אין
    return await pg.evaluate("""async(cls)=>{const L=()=>[...document.querySelectorAll('#view section.group li.item.cardrow.tile')];const w=ms=>new Promise(r=>setTimeout(r,ms));const n=L().length;
      for(let i=0;i<n;i++){const li=L()[i];if(!li)break;li.querySelector('.ccat').click();await w(150);const b=document.querySelector('#view .twin li.item.cardrow .foldbtn.'+cls);
        const ok=!!b&&/· [1-9]/.test(b.getAttribute('aria-label')||b.textContent);const x=document.querySelector('#view .twin .tw-x');if(x)x.click();await w(150);if(ok)return i}
      return -1}""",cls)
R="(s)=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect();return [r.left,r.top+scrollY,r.right,r.bottom+scrollY]}"
