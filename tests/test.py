import os,tempfile
import asyncio,sys,json
from playwright.async_api import async_playwright
STUB=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'stub.js'),encoding='utf-8').read()
def html(p): return open(p,encoding='utf-8').read().replace('<script id="src0-s">','<script>'+STUB+'</script><script id="src0-s">',1)
async def page(b,H,w=1400):
    pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]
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
async def main(path):
    H=html(path); res={}
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg,errs=await page(b,H); await tab(pg,'כל הפתוחות')
        info=await pg.evaluate("""()=>{const L=[...document.querySelectorAll('#view li.item.cardrow')].slice(0,2).map(e=>e.getBoundingClientRect());const u=document.querySelector('#view section.group>ul').getBoundingClientRect();return {h0:L[0].height,w0:L[0].width,uw:u.width,top0:L[0].top+scrollY,top1:L[1].top+scrollY,left1:L[1].left}}""")
        t1=await pg.evaluate("()=>{const u=document.querySelector('#view section.group>ul');const L=[...u.querySelectorAll(':scope>li.cardrow')];return {tiles:L.length>0&&L.every(li=>li.classList.contains('tile')),strip:document.querySelectorAll('#view section.group .tstrip,#view section.group .tarea').length,cols:getComputedStyle(u).gridTemplateColumns.split(' ').length,w:Math.max(...L.map(li=>li.getBoundingClientRect().width))}}")
        res['T1 (IMP-340, החליף את IMP-266) ברשימה אריחים קטנים, בלי לשוניות; כמה בשורה']= t1['tiles'] and t1['strip']==0 and t1['cols']>=3 and t1['w']<=420
        await peek(pg); r0=await pg.evaluate(R,'#view section.group li.item.cardrow')
        res['T1b (IMP-340) לחיצה על אריח פותחת חלון עם הכרטיס המלא, והאריח לא גדל']= await pg.locator('#view .twin.tpeek '+C[11:]).count()==1 and bool(r0) and abs((r0[3]-r0[1])-(info['h0']))<1
        card=await pg.evaluate(R,C); btn=await pg.evaluate(R,C+' .foldbtn.fa')
        await pg.locator(C+' .foldbtn.fa').first.click(); await pg.wait_for_timeout(300)
        pan=await pg.evaluate(R,C+' .cpanel'); card2=await pg.evaluate(R,C); btn2=await pg.evaluate(R,C+' .foldbtn.fa')
        n2=await pg.evaluate("()=>{const e=[...document.querySelectorAll('#view li.item.cardrow')][1].getBoundingClientRect();return [e.left,e.top+scrollY]}")
        res['T2 "פעולות" נפתח בתוך הכרטיס, מתחת לכפתור']= bool(pan) and pan[0]>=card2[0]-1 and pan[2]<=card2[2]+1 and pan[1]>=btn2[3]-1
        res['T3 הכפתור והכרטיס שלידו לא זזו']= abs(btn[1]-btn2[1])<1 and abs(n2[1]-info['top1'])<1 and abs(n2[0]-info['left1'])<1
        await pg.locator(C+' .foldbtn.fa').first.click(); await pg.wait_for_timeout(200)
        await pg.locator(C+' .foldbtn.fc').first.click(); await pg.wait_for_timeout(300)
        pan=await pg.evaluate(R,C+' .cpanel'); card2=await pg.evaluate(R,C)
        res['T4 "אנשי קשר" נפתח בתוך הכרטיס']= bool(pan) and pan[0]>=card2[0]-1 and pan[2]<=card2[2]+1
        await pg.locator(C+' .ttab.fn').first.click(); await pg.wait_for_timeout(200)  # IMP-265: חוזרים ללשונית "הצעד הבא"
        await pg.locator(C+' .bopen').first.click(); await pg.wait_for_timeout(400)
        o=await pg.evaluate("()=>{const li=document.querySelector('#view .twin-box li.item.editing');if(!li)return 0;const u=li.closest('.twin-box').getBoundingClientRect();return li.getBoundingClientRect().width/u.width}")
        res['T5 משימה פתוחה ממלאת את החלון (מאז IMP-253: בחלון, לא ברשימה)']= o>0.97
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
        ov=await pg.evaluate("()=>[...document.querySelectorAll('#view li.item.cardrow *')].filter(e=>{const r=e.getBoundingClientRect(),c=e.closest('li').getBoundingClientRect();return r.width&&(r.right>c.right+2||r.left<c.left-2)}).length")
        res['T6 שום דבר לא חורג מהכרטיס (1400)']= ov==0
        await pg.screenshot(path='t_wide.png')
        pg2,e2=await page(b,H,w=520); await tab(pg2,'כל הפתוחות')
        ov=await pg2.evaluate("()=>{const L=[...document.querySelectorAll('#view li.item.cardrow')];const bad=L.flatMap(li=>[...li.querySelectorAll('*')].filter(e=>!e.closest('.tstrip')).filter(e=>{const r=e.getBoundingClientRect(),c=li.getBoundingClientRect();return r.width&&(r.right>c.right+2||r.left<c.left-2)}));return [L.length,bad.length,document.documentElement.scrollWidth<=innerWidth+1]}")
        res['T7 מסך צר: אריחים בלי חריגה']= ov[0]>0 and ov[1]==0 and ov[2]
        await pg2.screenshot(path='t_narrow.png')
        await tab(pg,'להיום'); res['T8 גם בלשונית "להיום" – רשת']= await pg.evaluate("()=>{const u=document.querySelector('#view section.group>ul:has(>li.cardrow)');return !!u&&getComputedStyle(u).display==='grid'}")
        await tab(pg,'מה מחכה לך'); res['T9 המסך הראשון בלי שינוי']= await pg.evaluate("()=>document.querySelectorAll('.bcards .bcard').length>0")
        res['T10 בלי שגיאות']= not errs and not e2
        pg3,e3=await page(b,H); await tab(pg3,'כל הפתוחות')
        await peek(pg3); sz=await pg3.evaluate("()=>[...document.querySelectorAll('#view .twin li.item.cardrow')].map(li=>[...li.querySelectorAll('.tstrip>.ttab')].map(x=>Math.round(x.getBoundingClientRect().top)))")
        res['T11 (IMP-265) שש לשוניות בכרטיס שבחלון (הצעד הבא + חמש), באותה שורה']= bool(sz) and all(len(x)==6 and len(set(x))==1 for x in sz)
        res['T12 אין שורת קישורים בכרטיס סגור']= await pg3.evaluate("()=>![...document.querySelectorAll('#view li.item.cardrow .links')].some(d=>d.offsetParent)")
        if await pg3.locator(C+' .foldbtn.fl').count():
            await pg3.locator(C+' .foldbtn.fl').first.click(); await pg3.wait_for_timeout(200)
            await pg3.locator(C+' .lkbox .addmenu-btn').first.click(); await pg3.wait_for_timeout(150)
            await pg3.locator('.addpop-item:has-text("קישור חדש")').first.click(); await pg3.wait_for_timeout(150)
            await pg3.fill('[id^=clk-title-]','בדיקה'); await pg3.fill('[id^=clk-url-]','example.org'); await pg3.press('[id^=clk-url-]','Enter'); await pg3.wait_for_timeout(300)
            res['T13 הוספת קישור חדש מהכרטיס נשמרת']= 'https://example.org/' in await pg3.evaluate("()=>[...document.querySelectorAll('#view .twin li.cardrow .lkbox .lnk')].map(a=>a.href)")
            await pg3.locator('#view .twin .tw-x').click(); await pg3.wait_for_timeout(200); await peek(pg3,nth=1)
            await pg3.locator(C+' .foldbtn.fr').click(); await pg3.wait_for_timeout(200)
            await pg3.locator(C+' .crbox .addmenu-btn').first.click(); await pg3.wait_for_timeout(150)
            await pg3.locator('.addpop-item:has-text("משימה קיימת")').first.click(); await pg3.wait_for_timeout(150)
            await pg3.keyboard.type('ארנונה'); await pg3.keyboard.press('Enter'); await pg3.wait_for_timeout(300)
            res['T14 קישור למשימה קיימת מהכרטיס נשמר']= await pg3.evaluate("()=>[...document.querySelectorAll('#view .twin li.cardrow .crbox .rel-go')].some(b=>b.textContent.includes('ארנונה'))")
        else: res['T13 הוספת קישור חדש מהכרטיס נשמרת']=False; res['T14 קישור למשימה קיימת מהכרטיס נשמר']=False
        res['T15 בלי שגיאות (כפתורים חדשים)']= not e3
        pg4,e4=await page(b,H); await tab(pg4,'כל הפתוחות'); seq=[]; await peek(pg4)
        for c in ['fa','fc','fl','fr','ff']:
            await pg4.locator(C+' .foldbtn.'+c).first.click(); await pg4.wait_for_timeout(200)
            seq.append(await pg4.evaluate("()=>[...document.querySelectorAll('#view .twin li.item.cardrow')][0].querySelectorAll('.foldbtn[aria-expanded=true]').length"))
        res['T16 רק דבר אחד פתוח בכל משימה']= seq==[1,1,1,1,1] and not e4
        ctx5=await b.new_context(viewport={'width':1400,'height':950}); pg5=await ctx5.new_page(); e5=[]; pops=[]
        pg5.on('pageerror',lambda e:e5.append(str(e))); ctx5.on('page',lambda q:pops.append(q.url))
        await ctx5.route('**/*', lambda r: r.fulfill(body=H,content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
        await pg5.goto('https://t.test/app'); await pg5.wait_for_timeout(500); await tab(pg5,'כל הפתוחות'); await peek(pg5)
        await pg5.locator(C+' .foldbtn.fl').first.click(); await pg5.wait_for_timeout(200)
        n0=await pg5.locator('#view .twin li.cardrow .lkbox .lnk').count()
        ok=False
        if await pg5.locator('#view .twin li.cardrow .lkbox .lkdel').count():
            await pg5.locator('#view .twin li.cardrow .lkbox .lkdel').first.click(); await pg5.wait_for_timeout(300)
            n1=await pg5.locator('#view .twin li.cardrow .lkbox .lnk').count()
            await pg5.click('#toast-undo'); await pg5.wait_for_timeout(300)
            n2=await pg5.locator('#view .twin li.cardrow .lkbox .lnk').count(); ok= n1==n0-1 and n2==n0
        res['T17 פח מוחק קישור, ו"בטל" מחזיר']= ok
        await pg5.click('#fix-float-btn'); await pg5.wait_for_timeout(200)
        noh=await pg5.evaluate("()=>!document.querySelector('#view .twin li.cardrow .lkbox .lnk').hasAttribute('href')")
        await pg5.locator('#view .twin li.cardrow .lkbox .lnk').first.click(); await pg5.wait_for_timeout(400)
        await pg5.click('#fix-float-btn'); await pg5.wait_for_timeout(200)
        back=await pg5.evaluate("()=>document.querySelector('#view .twin li.cardrow .lkbox .lnk').getAttribute('href')")
        res['T18 במצב תיקון קישור לא נפתח, ואחר כך חוזר']= noh and not pops and bool(back) and not e5
        pg6,e6=await page(b,H); await tab(pg6,'כל הפתוחות'); ok=False
        idx=await ftile(pg6,'fr')
        if idx>=0:
            await peek(pg6,nth=idx)
            await pg6.locator(C+' .foldbtn.fr').click(); await pg6.wait_for_timeout(200)
            box=C+' .crbox'; n0=await pg6.locator(box+' .rel-go').count()
            if await pg6.locator(box+' .lkdel').count():
                await pg6.locator(box+' .lkdel').first.click(); await pg6.wait_for_timeout(300)
                n1=await pg6.locator(box+' .rel-go').count()
                await pg6.click('#toast-undo'); await pg6.wait_for_timeout(300)
                n2=await pg6.locator(box+' .rel-go').count(); ok= n1==n0-1 and n2==n0
        bk=False
        await tab(pg6,'כל הפתוחות'); await peek(pg6,'t3')
        # ניתוק מהצד השני: משימה t3 (אחרים מקשרים אליה) – אחרי ניתוק, הקשר יוצא גם מהמשימה שמקשרת
        r=await pg6.evaluate("""async()=>{const li=document.getElementById('task-t3'); if(!li) return 'no'; const fr=li.querySelector('.foldbtn.fr'); const n=+((fr.title||fr.textContent).match(/\\d+/)||[0])[0]; fr.click(); await new Promise(r=>setTimeout(r,250));
          const d=document.getElementById('task-t3').querySelector('.crbox .lkdel'); if(!d) return 'nodel'; d.click(); await new Promise(r=>setTimeout(r,300));
          const fr2=document.getElementById('task-t3').querySelector('.foldbtn.fr'); return [n,+((fr2.title||fr2.textContent).match(/\\d+/)||[0])[0]]}""")
        bk= isinstance(r,list) and r[1]==r[0]-1
        res['T19 פח מנתק משימה קשורה (גם מהצד השני), ו"בטל" מחזיר']= ok and bk and not e6
        pg7,e7=await page(b,H); await tab(pg7,'כל הפתוחות'); ok=False
        await peek(pg7,'t0')
        if await pg7.locator('#task-t0 .foldbtn.ff').count():
            await pg7.locator('#task-t0 .foldbtn.ff').click(); await pg7.wait_for_timeout(200)
            B='#task-t0 .fibox'
            n0=await pg7.locator(B+' .lnk').count()
            await pg7.set_input_files('#cfi-in-t0',files=[{'name':'מסמך.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'},{'name':'טופס.docx','mimeType':'application/octet-stream','buffer':b'PK'}]); await pg7.wait_for_timeout(500)
            names=await pg7.evaluate("()=>[...document.querySelectorAll('#task-t0 .fibox .lnk')].map(a=>a.textContent+'|'+a.getAttribute('href'))")
            n1=len(names); good= n1==n0+1 and 'מסמך.pdf' in names[-1] and '/_blob/as' in names[-1]
            await pg7.locator(B+' .lkdel').last.click(); await pg7.wait_for_timeout(300); n2=await pg7.locator(B+' .lnk').count()
            await pg7.click('#toast-undo'); await pg7.wait_for_timeout(300); n3=await pg7.locator(B+' .lnk').count()
            await pg7.locator(B+' .addmenu-btn').click(); await pg7.wait_for_timeout(150)
            await pg7.locator('.addpop-item:has-text("קובץ קיים")').click(); await pg7.wait_for_timeout(150)
            await pg7.keyboard.type('חשבונית'); await pg7.keyboard.press('Enter'); await pg7.wait_for_timeout(300)
            n4=await pg7.locator(B+' .lnk').count()
            ok= good and n2==n1-1 and n3==n1 and n4==n1+1
        res['T20 קבצים: העלאה, Word נדחה, פח ו"בטל", קובץ ממשימה אחרת']= ok and not e7
        pg8,e8=await page(b,H); await tab(pg8,'כל הפתוחות'); r={}
        await edit(pg8,'#task-t1',0); await pg8.wait_for_timeout(400)
        r['x']=await pg8.locator('#view .twin .tw-x').count()==1
        r['red']=await pg8.evaluate("()=>getComputedStyle(document.querySelector('#view .twin .tw-x')).backgroundColor")=='rgb(198, 40, 40)'
        r['inside']=await pg8.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x').getBoundingClientRect(),c=document.querySelector('#view .twin-box').getBoundingClientRect();return x.left>=c.left&&x.top>=c.top&&x.right<=c.right}")
        r['noover']=await pg8.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x').getBoundingClientRect();return ![...document.querySelectorAll('#view .twin-box button:not(.xclose):not(.twin-b)')].some(b=>{const q=b.getBoundingClientRect();return q.width&&!(q.right<x.left||q.left>x.right||q.bottom<x.top||q.top>x.bottom)})}")
        await pg8.locator('#view .twin .tw-x').click(); await pg8.wait_for_timeout(300)
        r['close_clean']=await pg8.locator('#task-t1.editing').count()==0 and await pg8.locator('.xask').count()==0
        await edit(pg8,'#task-t1',0); await pg8.wait_for_timeout(400)
        await pg8.fill('#edit-text','שם חדש לבדיקה'); await pg8.locator('#view .twin .tw-x').click(); await pg8.wait_for_timeout(200)
        r['ask']=await pg8.locator('#task-t1 .xask').count()==1
        await pg8.locator('.xask .xa-back').click(); await pg8.wait_for_timeout(200)
        r['back']=await pg8.locator('#task-t1.editing').count()==1 and await pg8.input_value('#edit-text')=='שם חדש לבדיקה'
        await pg8.locator('#view .twin .tw-x').click(); await pg8.wait_for_timeout(200); await pg8.locator('.xask .xa-drop').click(); await pg8.wait_for_timeout(300)
        r['drop']=await pg8.locator('#task-t1.editing').count()==0 and 'להזמין תיקון מזגן' in await pg8.locator('#task-t1 .thead').first.inner_text()
        await edit(pg8,'#task-t1',0); await pg8.wait_for_timeout(400)
        await pg8.fill('#edit-text','שם חדש לבדיקה'); await pg8.locator('#view .twin .tw-x').click(); await pg8.wait_for_timeout(200); await pg8.locator('.xask .xa-save').click(); await pg8.wait_for_timeout(300)
        r['save']=await pg8.locator('#task-t1.editing').count()==0 and 'שם חדש לבדיקה' in await pg8.locator('#task-t1 .thead').first.inner_text()
        await peek(pg8,'t2')
        for c in ['fa','fc','fl','fr','ff']:
            await pg8.locator('#task-t2 .foldbtn.'+c).click(); await pg8.wait_for_timeout(200)
            # IMP-348: אין X על הלשונית הנבחרת; חוזרים ל"📌 הצעד הבא" כמו בלשוניות דפדפן
            ok_=await pg8.locator('#task-t2 .ttab[aria-selected=true]>.tx').count()==0 and await pg8.locator('#task-t2 .ttab.'+c+'[aria-selected=true]').count()==1
            await pg8.locator('#task-t2 .ttab.fn').click(); await pg8.wait_for_timeout(200)
            r['panel_'+c]= ok_ and await pg8.locator('#task-t2 .cpanel').count()==0
        await tab(pg8,'אנשי קשר'); await csel(pg8,'c2')
        for c in ['fa','ft']:
            await pg8.locator('.ccard .foldbtn.'+c).first.click(); await pg8.wait_for_timeout(200)
            # IMP-350: לשוניות "פעולות"/"משימות" בלי X – לחיצה נוספת על הלשונית סוגרת
            n=await pg8.locator('.ccard .accard>.xclose,.ccard .tkcard>.xclose').count()
            op=await pg8.locator('.ccard .accard,.ccard .tkcard').count()
            await pg8.locator('.ccard .foldbtn.'+c).first.click(); await pg8.wait_for_timeout(200)
            r['contact_'+c]= n==0 and op==1 and await pg8.locator('.ccard .accard,.ccard .tkcard').count()==0
        await pg8.locator('.ccard .foldbtn.fa').first.click(); await pg8.wait_for_timeout(200); await pg8.locator('.ccard .edbtn').first.click(); await pg8.wait_for_timeout(300)
        r['cform_x']=await pg8.locator('.cform>.xclose').count()==1
        await pg8.locator('.cform>.xclose').click(); await pg8.wait_for_timeout(300); r['cform_close']=await pg8.locator('.cform').count()==0
        bad=[k for k,v in r.items() if not v]
        if bad: print('T21 נכשל:',bad)
        res['T21 X אדום בכל מה שנפתח, ו"לשמור?" כשיש שינוי']= not bad and not e8
        r22=[]
        for w in (400,1400):
            pg9,e9=await page(b,H,w=w); await tab(pg9,'כל הפתוחות'); await peek(pg9,'t2')
            await pg9.locator('#task-t2 .foldbtn.fa').click(); await pg9.wait_for_timeout(300)
            hs=await pg9.evaluate("()=>[...document.querySelectorAll('#task-t2 .cpanel .acts>button')].map(b=>b.getBoundingClientRect().height)")
            r22.append(bool(hs) and max(hs)<60 and not e9)
        res['T22 כפתורי "פעולות" בכרטיס בגובה רגיל (טלפון ומחשב)']= all(r22)
        r23=[]
        for w in (400,1400):
            pq,eq=await page(b,H,w=w); await tab(pq,'אנשי קשר'); await csel(pq,'c2')
            await pq.locator('.ccard .foldbtn.ft').first.click(); await pq.wait_for_timeout(300)
            ov=await pq.evaluate("()=>{const a=document.querySelector('.ccard .tkcard>.addmenu .addmenu-btn').getBoundingClientRect();const t=document.querySelector('.ccard .tkcard>.foldbtn.ft>span').getBoundingClientRect();return a.right<=t.left+1||a.left>=t.right-1}")
            r23.append(ov and not eq)
        res['T23 "＋ הוסף" לא מכסה את הכותרת "משימות" (איש קשר)']= all(r23)
        r24=[]
        for w in (400,1400):
            pz,ez=await page(b,H,w=w); await tab(pz,'כל הפתוחות')
            for h in ('#task-t1','#task-t4'):
                await peek(pz,h[6:])
                for c in ['fa','fc','fl','fr','ff']:
                    g=await pz.evaluate("""async([h,c])=>{const q=()=>document.querySelector(h+' .foldbtn.'+c);q().click();await new Promise(r=>setTimeout(r,250));const b=q().getBoundingClientRect(),p=document.querySelector(h+' .cpanel');const g=p?p.getBoundingClientRect().top-q().closest('.tstrip').getBoundingClientRect().bottom:999;q().click();await new Promise(r=>setTimeout(r,150));return g}""",[h,c])
                    r24.append(-2<=g<=16)
            r24.append(not ez)
        res['T24 מה שנפתח מלשונית בכרטיס צמוד מתחת לשורת הלשוניות (עד 16 נקודות; IMP-265), בכל חמשת הכפתורים, טלפון ומחשב']= all(r24)
        pt,et=await page(b,H); zt=await pt.evaluate("()=>{const z=getComputedStyle(document.getElementById('toast')).zIndex;return z==='auto'?0:+z}")
        res['T25 ההודעה עם "בטל" מעל הכרטיסים']= zt>1 and not et
        cx=await b.new_context(viewport={'width':1400,'height':950},accept_downloads=True); pf=await cx.new_page(); ef=[]; pf.on('pageerror',lambda e:ef.append(str(e))); r26={}
        async def rt(r):
            u=r.request.url
            if u.startswith('https://t.test/app'): await r.fulfill(body=H,content_type='text/html')
            elif '/_blob/' in u: await r.fulfill(body=b'%PDF-1.4 test',content_type='application/pdf')
            else: await r.abort()
        await cx.route('**/*',rt); await pf.goto('https://t.test/app'); await pf.wait_for_timeout(500); await tab(pf,'כל הפתוחות'); await peek(pf,'t3')
        await pf.locator('#task-t3 .foldbtn.ff').click(); await pf.wait_for_timeout(250)
        try:
            async with pf.expect_download(timeout=4000) as dl0: await pf.locator('#task-t3 .fibox .lnk').first.click()
            r26['pdf_down']=(await dl0.value).suggested_filename=='חשבונית.pdf'
        except Exception: r26['pdf_down']=False
        await pf.wait_for_timeout(300)
        r26['no_window']=await pf.locator('.fview').count()==0 and len(cx.pages)==1
        if await pf.locator('.fview .xclose').count(): await pf.locator('.fview .xclose').click(); await pf.wait_for_timeout(200)
        async with pf.expect_download() as dl2: await pf.locator('#task-t3 .fibox .fdown').first.click()
        r26['down_btn']=(await dl2.value).suggested_filename=='חשבונית.pdf'
        bad=[k for k,v in r26.items() if not v]
        if bad: print('T26 נכשל:',bad)
        res['T26 קובץ PDF: לחיצה מורידה אותו, בלי חלון; "⬇️" שומר אותו']= not bad and not ef
        r27=[]
        for w in (400,1400):
            py,ey=await page(b,H,w=w); await tab(py,'כל הפתוחות'); await peek(py,'t0')
            for c in ['fa','fc','fl','fr','ff']:
                g=await py.evaluate("""async(c)=>{const q=()=>document.querySelector('#task-t0 .foldbtn.'+c);const a=q().getBoundingClientRect(),y0=scrollY;q().click();await new Promise(r=>setTimeout(r,250));const b=q().getBoundingClientRect(),y1=scrollY,x=q().querySelector(':scope>.tx');const ok=Math.abs(a.top+y0-b.top-y1)<1&&!x&&q().getAttribute('aria-selected')==='true';/* IMP-348: בלי X */q().click();await new Promise(r=>setTimeout(r,150));return ok}""",c)
                r27.append(g)
            r27.append(not ey)
        res['T27 הלשונית שנלחצה בכרטיס לא זזה למעלה או למטה (נפתחת לרוחב, IMP-265), נבחרת ובלי X אדום (IMP-348; טלפון ומחשב)']= all(r27)
        r28={}
        for w in (400,1400):
            pe,ee=await page(b,H,w=w); await tab(pe,'כל הפתוחות')
            await edit(pe,'#task-t0',0); await pe.wait_for_timeout(600)
            E='#view li.item.editing'
            s=await pe.evaluate("""(E)=>{const B=[...document.querySelectorAll(E+' .efold>.foldbtn')];const L=[...document.querySelectorAll(E+' .editor label')].some(l=>l.textContent.startsWith('קישורים'));return [B.length,new Set(B.map(x=>Math.round(x.getBoundingClientRect().width)+'x'+Math.round(x.getBoundingClientRect().height))).size,B.every(x=>x.getAttribute('aria-expanded')==='false'),L,!!document.querySelector(E+' .editor .linkblock')]}""",E)
            r28[f'five_{w}']=s[0]==5 and s[1]==1 and s[2] and not s[3] and not s[4]
            for c in ['fa','fc','fl','fr','ff']:
                g=await pe.evaluate("""async([E,c])=>{const q=()=>document.querySelector(E+' .efold .foldbtn.'+c);if(!q())return false;const a=q().getBoundingClientRect(),y0=scrollY;q().click();await new Promise(r=>setTimeout(r,200));const b=q().getBoundingClientRect(),y1=scrollY,x=q().parentElement.querySelector(':scope>.xclose'),p=document.querySelector(E+' .efold>.cbox .cpanel');const pr=p&&p.getBoundingClientRect(),br=q().getBoundingClientRect();/* IMP-348: החלונית בתוך הזרימה, מתחת לכפתור, בלי X; לחיצה נוספת סוגרת */const ok=Math.abs(a.left-b.left)<1&&Math.abs(a.top+y0-b.top-y1)<1&&!x&&!!p&&p.childElementCount>0&&pr.top>=br.bottom-2&&pr.top-br.bottom<=40&&getComputedStyle(p.closest('.cbox')).position==='static';q().click();await new Promise(r=>setTimeout(r,150));return ok&&!document.querySelector(E+' .efold>.cbox')}""",[E,c])
                r28[f'{c}_{w}']=g
            ok=False
            try:
                await pe.fill('#edit-text','בדיקה 28')
                await pe.locator(E+' .efold .foldbtn.fl').click(timeout=3000); await pe.wait_for_timeout(150)
                await pe.locator(E+' .efold .cpanel button:has-text("הוסף קישור")').click(timeout=3000); await pe.wait_for_timeout(150)
                n=await pe.locator(E+' .efold .cpanel .lnrow').count()
                await pe.fill(f'#ln-{n-1}-title','חדש'); await pe.fill(f'#ln-{n-1}-url','new.test')
                await pe.locator(E+' .efold .foldbtn.fc').click(); await pe.wait_for_timeout(150)
                await pe.locator(E+' .efold .foldbtn.fl').click(); await pe.wait_for_timeout(150)
                r28[f'keep_link_{w}']=await pe.locator(E+' .efold .cpanel .lnrow').count()==n and await pe.input_value(f'#ln-{n-1}-url')=='new.test'
                await pe.locator(E+' .efold .foldbtn.ff').click(); await pe.wait_for_timeout(150)
                await pe.set_input_files('#cfi-in-t0',files=[{'name':'מסמך.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'}]); await pe.wait_for_timeout(500)
                r28[f'file_{w}']=await pe.locator(E).count()==1 and await pe.input_value('#edit-text')=='בדיקה 28' and await pe.locator(E+' .efold .fih .lnk').count()==1 and 'קבצים · 1' in ' '.join((await pe.locator(E+' .efold .foldbtn.ff').text_content()).split())  # IMP-352: בחלון צר השם והמספר בשורות נפרדות
                await pe.locator(E+' .ebar .btn.primary').click(); await pe.wait_for_timeout(300)
                wr=await pe.evaluate("()=>(window.__w||[]).filter(x=>x[1]==='tasks'&&x[2]==='t0')")
                last=[x for x in wr if 'text' in x[3]]
                ok= bool(last) and last[-1][3]['text']=='בדיקה 28' and any(l['url']=='https://new.test' for l in (last[-1][3].get('links') or [])) and await pe.locator(E).count()==0
            except Exception as ex: print('T28', w, type(ex).__name__)
            r28[f'save_{w}']=ok
            r28[f'err_{w}']=not ee
        bad=[k for k,v in r28.items() if not v]
        if bad: print('T28 נכשל:',bad)
        res['T28 משימה פתוחה: חמשת הכפתורים כמו בכרטיס, נפתחים צמוד, שומרים ב"שמור", וקובץ לא מוחק שינויים']= not bad
        pn,en=await page(b,H); await tab(pn,'כל הפתוחות')
        await edit(pn,'#task-t0',0); await pn.wait_for_timeout(500)
        await pn.locator('.editor .nt-toggle button:has-text("טקסט")').click(); await pn.wait_for_timeout(150)
        await pn.fill('#edit-notes','01.11.2026 – א\n15.11.2026 – ב\n05.11.2026 – ג')
        await pn.locator('.editor .nt-toggle button:has-text("טבלה")').click(); await pn.wait_for_timeout(150)
        d1=await pn.evaluate("()=>[...document.querySelectorAll('.editor .ntable .nt-row .nt-dt')].map(e=>e.textContent)")
        await pn.locator('.editor .nt-sort').click(); await pn.wait_for_timeout(150)
        d2=await pn.evaluate("()=>[...document.querySelectorAll('.editor .ntable .nt-row .nt-dt')].map(e=>e.textContent)")
        ok29= d1==['15.11.2026','05.11.2026','01.11.2026'] and d2==['01.11.2026','05.11.2026','15.11.2026'] and not en
        if not ok29: print('T29',d1,d2)
        res['T29 טבלת העדכונים ממוינת לפי התאריך, גם אחרי שינוי תאריך, בשני הכיוונים']= ok29
        pd,ed2=await page(b,H); await tab(pd,'כל הפתוחות')
        await edit(pd,'#task-t0',0); await pd.wait_for_timeout(500)
        await pd.locator('.editor .nt-toggle button:has-text("טקסט")').click(); await pd.wait_for_timeout(150)
        await pd.fill('#edit-notes','15.11.2026 – א\n05.11.2026 – ב')
        await pd.locator('.editor .nt-toggle button:has-text("טבלה")').click(); await pd.wait_for_timeout(150)
        ok30=False
        try:
            await pd.locator('.editor .nt-edit').nth(1).click(); await pd.wait_for_timeout(150)
            import datetime as _dt
            today=_dt.date.today(); tds=today.strftime('%d.%m.%Y')
            v0=await pd.input_value('.editor .nt-date',timeout=2000)
            was='(היה 05.11.2026)' in await pd.locator('.editor .nt-drow').inner_text()
            await pd.fill('.editor .nt-date','2026-11-20'); await pd.locator('.editor .nt-tx button:has-text("שמור שורה")').click(); await pd.wait_for_timeout(150)
            d=await pd.evaluate("()=>[...document.querySelectorAll('.editor .ntable .nt-row .nt-dt')].map(e=>e.textContent)")
            nv=await pd.input_value('#edit-notes')
            await pd.locator('.editor .nt-edit').nth(0).click(); await pd.wait_for_timeout(150)
            await pd.locator('.editor .nt-tx button:has-text("שמור שורה")').click(); await pd.wait_for_timeout(150)
            d2=await pd.evaluate("()=>[...document.querySelectorAll('.editor .ntable .nt-row .nt-dt')].map(e=>e.textContent)")
            ok30= v0==today.isoformat() and was and d==['20.11.2026','15.11.2026'] and '20.11.2026 – ב' in nv and d2[0]==tds
            if not ok30: print('T30',v0,was,d,d2)
        except Exception as ex: print('T30',type(ex).__name__)
        res['T30 עריכת שורת עדכון: שדה תאריך (ברירת מחדל היום, "היה ..."), נשמר וממוין']= ok30 and not ed2
        r31={}
        GEO="""(s)=>{const t=document.getElementById('toast');if(t.hidden)return null;const a=t.firstElementChild.getBoundingClientRect();return {near:t.classList.contains('near'),l:a.left,r:a.right,t:a.top,b:a.bottom,ih:innerHeight}}"""
        def nearok(g,bt):
            if not g or not g['near']: return False
            inter= not (g['r']<bt[0] or g['l']>bt[2] or g['b']<bt[1] or g['t']>bt[3])
            gap= g['t']-bt[3] if g['t']>=bt[1] else bt[1]-g['b']
            cx=(bt[0]+bt[2])/2
            return (not inter) and 0<=gap<=24 and g['l']-1<=cx<=g['r']+1 and g['t']>=0 and g['b']<=g['ih']
        for w in (400,1400):
            pq,eq=await page(b,H,w=w); await tab(pq,'כל הפתוחות')
            idx=await ftile(pq,'fl'); await peek(pq,nth=idx)
            await pq.locator(C+' .foldbtn.fl').click(); await pq.wait_for_timeout(200)
            d=pq.locator(C+' .lkdel').first
            await d.scroll_into_view_if_needed(); bt=await d.evaluate("e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}")
            await d.click(); await pq.wait_for_timeout(300); g=await pq.evaluate(GEO)
            r31[f'trash_{w}']=nearok(g,bt)
            if not r31[f'trash_{w}']: print('T31',w,bt,g)
            idx=await ftile(pq,'fc'); await peek(pq,nth=idx)
            await pq.locator(C+' .foldbtn.fc').click(); await pq.wait_for_timeout(200)
            x=pq.locator(C+' .cpanel .lx[aria-label^="הסר את"]').first
            await x.scroll_into_view_if_needed(); bt=await x.evaluate("e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}")
            await x.click(); await pq.wait_for_timeout(300); g=await pq.evaluate(GEO)
            r31[f'contact_{w}']=nearok(g,bt) and 'הוסר' in await pq.inner_text('#toast-msg')
            if not r31[f'contact_{w}']: print('T31c',w,bt,g)
            await pq.wait_for_timeout(7300)
            g=await pq.evaluate("()=>{const t=document.getElementById('toast');return t.hidden&&!t.classList.contains('near')&&!t.getAttribute('style')}")
            r31[f'reset_{w}']= g is True
            idx=await ftile(pq,'fl'); await peek(pq,nth=idx)
            if not await pq.locator(C+' .lkdel').count():
                await pq.locator(C+' .foldbtn.fl').click(); await pq.wait_for_timeout(200)
            d=pq.locator(C+' .lkdel').first
            yb=await d.evaluate("e=>e.getBoundingClientRect().bottom"); hv=max(400,int(yb)+24); await pq.set_viewport_size({'width':w,'height':hv}); await pq.wait_for_timeout(150)
            # IMP-340: הכרטיס בחלון – מזיזים את החלון כך שהכפתור 24 פיקסלים מתחתית המסך (במקום גלילת הדף)
            await d.evaluate("(e,hv)=>{const r=e.getBoundingClientRect(),dl=hv-24-r.bottom;if(dl>0){const x=e.closest('.twin-box');x.style.top=(x.getBoundingClientRect().top+dl)+'px'}}",hv); await pq.wait_for_timeout(150)
            bt=await d.evaluate("e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}")
            await d.click(); await pq.wait_for_timeout(300); g=await pq.evaluate(GEO)
            r31[f'up_{w}']=nearok(g,bt) and g['b']<=bt[1] and await pq.evaluate("()=>document.getElementById('toast').classList.contains('up')")
            if not r31[f'up_{w}']: print('T31u',w,bt,g)
            r31[f'err_{w}']=not eq
        bad=[k for k,v in r31.items() if not v]
        if bad: print('T31 נכשל:',bad)
        res['T31 ההודעה מופיעה ליד הכפתור שנלחץ (פח, ניתוק איש קשר), לא מכסה אותו; מעליו כשאין מקום למטה; נעלמת ומתאפסת (טלפון ומחשב)']= not bad
        # T32 (Issue #1): משימה פתוחה – בחלון מעל הרשימה; הדף לא זז, הכרטיס נשאר במקומו; X / Escape / "שמור" סוגרים; הודעה מעל החלון
        r32={}
        TOP="(s)=>{const e=document.querySelector(s);if(!e)return false;const r=e.getBoundingClientRect();const p=document.elementFromPoint(r.left+r.width/2,r.top+Math.min(r.height/2,20));return !!p&&(p===e||e.contains(p))}"
        for w in (400,1400):
            pw,ew=await page(b,H,w=w); await tab(pw,'כל הפתוחות')
            await pw.evaluate("scrollTo(0,500)"); await pw.wait_for_timeout(200)
            n0=await pw.evaluate("document.querySelectorAll('#view section.group li.item.cardrow').length")
            op=pw.locator('#view section.group li.item.cardrow .ccat').nth(2); await op.scroll_into_view_if_needed(); await pw.wait_for_timeout(200)
            y0=await pw.evaluate('scrollY'); b0=await op.bounding_box()
            await op.evaluate('e=>e.click()'); await pw.wait_for_timeout(300); await pw.evaluate("()=>document.querySelector('#view .twin .bopen').click()"); await pw.wait_for_timeout(400)  # 291: האריח פותח חלון, ושם "פתיחה ←" (לחיצה כמו של משתמש, בלי הגלילה האוטומטית של Playwright)
            g=await pw.evaluate("()=>({win:!!document.querySelector('#view .twin .twin-box li.item.editing'),y:scrollY,n:document.querySelectorAll('#view section.group li.item.cardrow').length,ph:document.querySelectorAll('#view section.group li.twin-ph').length,ids:document.querySelectorAll('[id^=task-]').length===new Set([...document.querySelectorAll('[id^=task-]')].map(e=>e.id)).size})")
            r32[f'open_{w}']=g['win'] and g['y']==y0 and g['n']==n0 and g['ph']==1 and g['ids'] and await pw.evaluate(TOP,'.twin-box')
            if not r32[f'open_{w}']: print('T32o',w,y0,g)
            b1=await op.bounding_box(); r32[f'still_{w}']=abs(b1['y']-b0['y'])<1
            x=pw.locator('.twin li.editing .nt-del').first; await x.scroll_into_view_if_needed(); await x.click(); await pw.wait_for_timeout(300)
            r32[f'toast_{w}']=await pw.evaluate(TOP,'#toast:not([hidden])') and await pw.evaluate('scrollY')==y0
            await pw.keyboard.press('Escape'); await pw.wait_for_timeout(300)
            if await pw.locator('.xask .xa-drop').count(): await pw.locator('.xask .xa-drop').first.click(); await pw.wait_for_timeout(300)
            g=await pw.evaluate("()=>({win:!!document.querySelector('#view .twin'),y:scrollY,lock:document.documentElement.classList.contains('twin-on')})")
            r32[f'esc_{w}']=(not g['win']) and (not g['lock']) and g['y']==y0
            await op.evaluate('e=>e.click()'); await pw.wait_for_timeout(300); await pw.evaluate("()=>document.querySelector('#view .twin .bopen').click()"); await pw.wait_for_timeout(400)  # 291: האריח פותח חלון, ושם "פתיחה ←" (לחיצה כמו של משתמש, בלי הגלילה האוטומטית של Playwright)
            await pw.fill('.twin #edit-text','בדיקה T32'); await pw.locator('.twin .ebar .btn.primary').click(); await pw.wait_for_timeout(400)
            g=await pw.evaluate("()=>({win:!!document.querySelector('#view .twin'),y:scrollY,w:JSON.stringify(window.__w||[])})")
            r32[f'save_{w}']=(not g['win']) and abs(g['y']-y0)<=30 and 'בדיקה T32' in g['w']  # הכרטיס שנשמר יכול להתקצר (שם קצר יותר) – הדפדפן מיישר עד כמה נקודות
            if not r32[f'save_{w}']: print('T32s',w,y0,g['win'],g['y'],'בדיקה T32' in g['w'])
            r32[f'err_{w}']=not ew
        bad=[k for k,v in r32.items() if not v]
        if bad: print('T32 נכשל:',bad)
        res['T32 משימה פתוחה נפתחת בחלון מעל הרשימה: הדף לא זז, הכרטיס נשאר במקומו, Escape ו"שמור" סוגרים וחוזרים לאותו מקום, הודעה נראית מעל החלון (טלפון ומחשב)']= not bad
        await b.close()
    # T33: חלון "כמו בווינדוס" – עם פס גלילה אמיתי הדף לא זז הצידה; פס כותרת עם ─ ☐ ✕; גרירה מזיזה; ✕ סוגר
    async with async_playwright() as p:
        b=await p.chromium.launch(ignore_default_args=['--hide-scrollbars']); r33={}
        pw,ew=await page(b,H,w=1400); await tab(pw,'כל הפתוחות'); await pw.evaluate("scrollTo(0,500)")
        q="()=>{const e=[...document.querySelectorAll('#view section.group li.item.cardrow')][3].getBoundingClientRect();return [e.left,e.top,e.width]}"
        a=await pw.evaluate(q); await edit(pw,'#view section.group li.item.cardrow',2); await pw.wait_for_timeout(400); c=await pw.evaluate(q)
        r33['nojump']=a==c
        r33['bar']=await pw.evaluate("()=>['.tw-min','.tw-max','.tw-x'].every(s=>document.querySelector('#view .twin-bar '+s))&&/#\\d/.test(document.querySelector('#view .twin-ttl').textContent)")
        bb=await pw.locator('#view .twin-ttl').bounding_box(); b0=await pw.locator('#view .twin-box').bounding_box()
        await pw.mouse.move(bb['x']+40,bb['y']+10); await pw.mouse.down(); await pw.mouse.move(bb['x']-60,bb['y']+70,steps=5); await pw.mouse.up(); await pw.wait_for_timeout(150)
        b1=await pw.locator('#view .twin-box').bounding_box(); r33['drag']=abs(b1['x']-b0['x']+100)<3 and abs(b1['y']-b0['y']-60)<3
        r33['drag_size']=abs(b1['width']-b0['width'])<1 and abs(b1['height']-b0['height'])<1  # גרירה לא מגדילה (דיווח היזם, v192)
        for k in range(3):
            bb=await pw.locator('#view .twin-ttl').bounding_box(); await pw.mouse.move(bb['x']+40,bb['y']+10); await pw.mouse.down(); await pw.mouse.move(bb['x']+70,bb['y']+20,steps=8); await pw.mouse.up()
        b2=await pw.locator('#view .twin-box').bounding_box(); r33['drag_size3']=abs(b2['width']-b0['width'])<1 and abs(b2['height']-b0['height'])<1
        bb=await pw.locator('#view .twin-ttl').bounding_box(); await pw.mouse.move(bb['x']+40,bb['y']+10); await pw.mouse.down(); await pw.mouse.move(bb['x']+40,bb['y']-110,steps=6); await pw.mouse.up()
        b2=await pw.locator('#view .twin-box').bounding_box()
        g=await pw.locator('#view .twin-g.g-se').bounding_box(); await pw.mouse.move(g['x']+7,g['y']+7); await pw.mouse.down(); await pw.mouse.move(g['x']-193,g['y']-143,steps=6); await pw.mouse.up(); await pw.wait_for_timeout(100)
        b3=await pw.locator('#view .twin-box').bounding_box(); r33['shrink']=abs(b3['width']-(b2['width']-200))<3 and abs(b3['height']-(b2['height']-150))<3 and abs(b3['x']-b2['x'])<1
        g=await pw.locator('#view .twin-g.g-nw').bounding_box(); await pw.mouse.move(g['x']+7,g['y']+7); await pw.mouse.down(); await pw.mouse.move(g['x']-93,g['y']-43,steps=6); await pw.mouse.up(); await pw.wait_for_timeout(100)
        b4=await pw.locator('#view .twin-box').bounding_box(); r33['grow_nw']=abs(b4['width']-(b3['width']+100))<3 and abs(b4['height']-(b3['height']+50))<3 and abs((b4['x']+b4['width'])-(b3['x']+b3['width']))<2
        if not all(r33.get(k) for k in ('drag_size','drag_size3','shrink','grow_nw')): print('T33 גודל',b0,b1,b2,b3,b4)
        await pw.click('#view .twin-bar .tw-max'); await pw.wait_for_timeout(150); m=await pw.locator('#view .twin-box').bounding_box(); r33['max']=m['width']>=1380
        await pw.click('#view .twin-bar .tw-min'); await pw.wait_for_timeout(150); r33['min']=await pw.evaluate("()=>!!document.querySelector('#view .twin.is-min')&&!document.documentElement.classList.contains('twin-on')")
        await pw.click('#view .twin-bar .tw-min'); await pw.wait_for_timeout(150)
        await pw.click('#view .twin-bar .tw-x'); await pw.wait_for_timeout(300)
        if await pw.locator('.xask .xa-drop').count(): await pw.locator('.xask .xa-drop').first.click(); await pw.wait_for_timeout(300)
        r33['x']=await pw.evaluate("()=>!document.querySelector('#view .twin')") and await pw.evaluate(q)==a
        r33['err']=not ew
        bad=[k for k,v in r33.items() if not v]
        if bad: print('T33 נכשל:',bad)
        res['T33 חלון כמו בווינדוס: הדף לא זז הצידה כשהחלון נפתח (פס גלילה אמיתי); פס כותרת עם ─ ☐ ✕; גרירה מזיזה בלי לשנות גודל, ידיות מגדילות ומקטינות, ☐ מגדיל, ─ ממזער, ✕ סוגר']= not bad
        await b.close()
    # T34 (Issue #13): "עבור מי מטפלים" – שדה אחד עם רשימה נפתחת; בחירה מסמנת ומקשרת; Escape סוגר את הרשימה ולא את החלון
    async with async_playwright() as p:
        b=await p.chromium.launch(); r34={}
        for w in (400,1400):
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            await edit(pf,'#view section.group li.item.cardrow',0); await pf.wait_for_timeout(400)
            await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150); await pf.locator('.twin .forpick .fdd-o:has-text("בשבילי")').click(); await pf.wait_for_timeout(300)
            r34[f'closed_{w}']=await pf.evaluate("()=>{const f=document.querySelector('.twin .forpick');return !!f&&f.querySelectorAll('button').length===1&&!f.querySelector('.fchip')&&f.querySelector('.fdd-btn').textContent.includes('בשבילי')}")
            await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150)
            r34[f'list_{w}']=await pf.evaluate("()=>{const o=[...document.querySelectorAll('.twin .forpick .fdd-o')].map(e=>e.textContent);return o.some(x=>x.includes('בשבילי'))&&o.some(x=>x.includes('דוד לוי'))&&document.activeElement.classList.contains('fdd-q')}")
            await pf.fill('.twin .forpick .fdd-q','דוד'); await pf.wait_for_timeout(150)
            r34[f'filter_{w}']=await pf.evaluate("()=>[...document.querySelectorAll('.twin .forpick .fdd-o')].length===1")
            await pf.locator('.twin .forpick .fdd-o:has-text("דוד לוי")').click(); await pf.wait_for_timeout(200)
            await pf.keyboard.press('Escape'); await pf.wait_for_timeout(200)
            r34[f'pick_{w}']=await pf.evaluate("()=>!!document.querySelector('#view .twin')&&!document.querySelector('.twin .forpick .fdd-pop')&&document.querySelector('.twin .forpick .fdd-btn').textContent.includes('דוד לוי')")
            await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150); await pf.locator('.twin .forpick .fdd-o:has-text("בשבילי")').click(); await pf.wait_for_timeout(200)
            r34[f'me_{w}']=await pf.evaluate("()=>document.querySelector('.twin .forpick .fdd-btn').textContent.includes('בשבילי')&&!document.querySelector('.twin .forpick .fdd-pop')")
            r34[f'err_{w}']=not ef
        bad=[k for k,v in r34.items() if not v]
        if bad: print('T34 נכשל:',bad)
        res['T34 "עבור מי מטפלים": שדה אחד עם רשימה נפתחת (בשבילי + מי שמטפל עבורם), חיפוש בהקלדה, בחירה ו"בשבילי", Escape סוגר רק את הרשימה (טלפון ומחשב)']= not bad
        await b.close()
    # T35 (Issue #13): "עבור מי מטפלים" – גם שאר אנשי הקשר; הסימון "עבורו אני מטפל" נשמר רק ב"שמור", ושינויים שלא נשמרו לא נמחקים
    async with async_playwright() as p:
        b=await p.chromium.launch(); r35={}
        pf,ef=await page(b,H,w=1400); await tab(pf,'כל הפתוחות')
        await edit(pf,'#view section.group li.item.cardrow',0); await pf.wait_for_timeout(400)
        await pf.fill('.twin #edit-text','שם שלא נשמר T35')
        await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150)
        r35['others']=await pf.evaluate("()=>{const h=[...document.querySelectorAll('.twin .forpick .fdd-h')].map(e=>e.textContent);return h.some(x=>x.includes('שאר אנשי הקשר'))&&[...document.querySelectorAll('.twin .forpick .fdd-o')].some(e=>e.textContent.includes('משה כהן'))}")
        await pf.evaluate("window.__w=[]")
        await pf.locator('.twin .forpick .fdd-o:has-text("משה כהן")').click(); await pf.wait_for_timeout(300)
        r35['picked']=await pf.evaluate("()=>document.querySelector('.twin .forpick .fdd-btn').textContent.includes('משה כהן')&&document.querySelector('.twin #edit-text').value==='שם שלא נשמר T35'")
        r35['nowrite']=await pf.evaluate("()=>!(window.__w||[]).some(x=>x[1]==='contacts')")
        await pf.keyboard.press('Escape'); await pf.wait_for_timeout(150)
        await pf.locator('.twin .ebar .btn.primary').click(); await pf.wait_for_timeout(400)
        r35['saved']=await pf.evaluate("()=>{const w=window.__w||[];return w.some(x=>x[1]==='contacts'&&x[2]==='c2'&&x[3]&&x[3].kind==='client')&&w.some(x=>x[1]==='tasks'&&JSON.stringify(x[3]).includes('c2'))}")
        # ✕ בשדה מנקה (היזם: "לא ניתן למחוק את המידע", משימה 19)
        await edit(pf,'#view section.group li.item.cardrow',0); await pf.wait_for_timeout(400)
        await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150); await pf.evaluate("()=>{if(!document.querySelector('.twin .forpick .fdd-o.on:not(:first-child)')){const o=[...document.querySelectorAll('.twin .forpick .fdd-o')].find(e=>!e.textContent.includes('בשבילי'));o&&o.click()}}"); await pf.wait_for_timeout(200); await pf.keyboard.press('Escape'); await pf.wait_for_timeout(150)
        await pf.click('.twin .forpick .fdd-x'); await pf.wait_for_timeout(200)
        r35['clear']=await pf.evaluate("()=>document.querySelector('.twin .forpick .fdd-btn').textContent.includes('בשבילי')&&!document.querySelector('.twin .forpick .fdd-x')")
        r35['err']=not ef
        bad=[k for k,v in r35.items() if not v]
        if bad: print('T35 נכשל:',bad)
        res['T35 "עבור מי מטפלים": גם שאר אנשי הקשר; "עבורו אני מטפל" נשמר רק ב"שמור", ושינוי שלא נשמר במשימה לא נמחק']= not bad
        await b.close()
    # T36 (Issue #14): "מול מי" – שדה אחד, בחירה אחת, נשמר ב"שמור"; "מול ... · עבור ..." בכחול מעל הכותרת בכרטיס ובמסך הראשון; ✕ מנקה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1400,420):
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            r[f'{w} עבור בלי מול']=await pf.evaluate("()=>{const li=document.querySelector('#view li.item.cardrow'),c=li&&li.querySelector('.thead .txt'),v=li&&li.querySelector('.tvs');const s=c?c.textContent+(v?' · '+v.textContent.replace('🏢 ',''):''):'';return !!c&&/ · עבור /.test(s)&&!/מול /.test(s)}")  # ה2: באריח "מול/עבור" בשורה נפרדת (.tvs)
            await edit(pf,'#view li.item.cardrow',0); await pf.wait_for_timeout(400)
            r[f'{w} השדה אחרי הנושא']=await pf.evaluate("()=>{const v=document.querySelector('.twin .vsrow'),f=document.querySelector('.twin .forpick');return !!v&&!!f&&(v.compareDocumentPosition(f)&4)>0&&v.querySelector('.fdd-v').textContent==='לא נבחר'}")
            await pf.click('.twin .vspick .fdd-btn'); await pf.wait_for_timeout(150)
            await pf.keyboard.type('גזבר'); await pf.wait_for_timeout(150)
            n=await pf.evaluate("()=>[...document.querySelectorAll('.twin .vspick .fdd-o')].map(o=>o.textContent)")
            r[f'{w} חיפוש']=n==['גזברות העירייה']
            await pf.click('.twin .vspick .fdd-o:has-text("גזברות")'); await pf.wait_for_timeout(150)
            r[f'{w} נבחר ונסגר']=await pf.evaluate("()=>!document.querySelector('.twin .vspick.open')&&document.querySelector('.twin .vspick .fdd-v').textContent==='גזברות העירייה'&&!!document.querySelector('.twin')")
            await pf.click('.twin .vspick .fdd-btn'); await pf.wait_for_timeout(100); await pf.keyboard.press('Escape'); await pf.wait_for_timeout(150)
            r[f'{w} Escape סוגר רק את הרשימה']=await pf.evaluate("()=>!document.querySelector('.twin .vspick.open')&&!!document.querySelector('.twin')")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} בכרטיס']=await pf.evaluate("()=>{const c=[...document.querySelectorAll('#view li.item.cardrow')].map(li=>{const t=li.querySelector('.thead .txt'),v=li.querySelector('.tvs');return {t,s:(t?t.textContent:'')+(v?' · '+v.textContent.replace('🏢 ',''):'')}}).filter(o=>o.t&&o.s.includes(' · מול '));return c.length===1&&c[0].s.includes(' · מול גזברות העירייה · עבור ')&&getComputedStyle(c[0].t).fontWeight>=600}")  # ה2: באריח "מול מי" בשורה נפרדת (.tvs)
            r[f'{w} בלי חריגה']=await pf.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1")
            await tab(pf,'מה מחכה לך')
            r[f'{w} במסך הראשון']=await pf.evaluate("()=>[...document.querySelectorAll('#brief .bttl')].some(c=>c.textContent.includes(' · מול גזברות העירייה'))")
            await tab(pf,'כל הפתוחות')
            await edit(pf,'#view li.item.cardrow:has-text("מול גזברות")',0); await pf.wait_for_timeout(400)
            await pf.click('.twin .vspick .fdd-x'); await pf.wait_for_timeout(150)
            r[f'{w} ✕ מנקה']=await pf.evaluate("()=>document.querySelector('.twin .vspick .fdd-v').textContent==='לא נבחר'&&!document.querySelector('.twin .vspick .fdd-x')")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נוקה בכרטיס']=await pf.evaluate("()=>![...document.querySelectorAll('#view li.item.cardrow .thead .txt, #view li.item.cardrow .tvs')].some(c=>c.textContent.includes('מול '))")
            r[f'{w} בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T36 נכשל:',bad)
        res['T36 "מול מי": שדה עם רשימה נפתחת, בחירה אחת, חיפוש, Escape, ✕; נשמר ב"שמור" ומופיע בכותרת "נושא · מול ... · עבור ..." בכרטיס ובמסך הראשון (IMP-268; טלפון ומחשב)']= not bad
        await b.close()
    # T37 (Issue #6): "עבור מי מטפלים" בענף – שדה עם רשימה נפתחת, אדם אחד; שאר אנשי הקשר מסומנים רק ב"שמור"; ✕ מנקה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1400,420):
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            sel='#view li.item.cardrow:has-text("רואה חשבון")'
            await edit(pf,sel); await pf.wait_for_timeout(400)
            r[f'{w} שדה במקום טקסט']=await pf.evaluate("()=>!!document.querySelector('.twin .bre .brfor .fdd-btn')&&!document.querySelector('.twin .bre .br-for')")
            await pf.click('.twin .bre .brfor .fdd-btn'); await pf.wait_for_timeout(150); await pf.keyboard.type('משה'); await pf.wait_for_timeout(150)
            await pf.click('.twin .bre .brfor .fdd-o:has-text("משה כהן")'); await pf.wait_for_timeout(150)
            r[f'{w} נבחר ונסגר']=await pf.evaluate("()=>!document.querySelector('.twin .brfor.open')&&document.querySelector('.twin .brfor .fdd-v').textContent==='משה כהן'")
            r[f'{w} לא נשמר לפני שמור']=await pf.evaluate("()=>!(window.__w||[]).some(x=>x[1]==='contacts')")
            await pf.click('.twin .bre .brfor .fdd-btn'); await pf.wait_for_timeout(100); await pf.keyboard.press('Escape'); await pf.wait_for_timeout(150)
            r[f'{w} Escape סוגר רק את הרשימה']=await pf.evaluate("()=>!document.querySelector('.twin .brfor.open')&&!!document.querySelector('.twin')")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נשמר שם ומזהה']=await pf.evaluate("()=>(window.__w||[]).some(x=>x[1]==='tasks'&&(x[3].branches||[]).some(b=>b.for==='משה כהן'&&b.for_id==='c2'))")
            r[f'{w} סומן עבורו אני מטפל']=await pf.evaluate("()=>(window.__w||[]).some(x=>x[1]==='contacts'&&x[2]==='c2'&&x[3].kind==='client')")
            await edit(pf,sel); await pf.wait_for_timeout(400)
            r[f'{w} נטען שוב']=await pf.evaluate("()=>document.querySelector('.twin .brfor .fdd-v').textContent==='משה כהן'")
            await pf.click('.twin .bre .brfor .fdd-x'); await pf.wait_for_timeout(150)
            r[f'{w} ✕ מנקה']=await pf.evaluate("()=>document.querySelector('.twin .brfor .fdd-v').textContent==='בשבילי'&&!document.querySelector('.twin .brfor .fdd-x')")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נוקה']=await pf.evaluate("()=>{const x=(window.__w||[]).filter(x=>x[1]==='tasks').pop();return !!x&&x[3].branches[0].for===null&&x[3].branches[0].for_id===null}")
            r[f'{w} בלי חריגה']=await pf.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1")
            r[f'{w} בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T37 נכשל:',bad)
        res['T37 "עבור מי מטפלים" בענף: שדה עם רשימה נפתחת, אדם אחד, חיפוש, Escape, ✕; נשמר שם ומזהה, "עבורו אני מטפל" רק ב"שמור" (טלפון ומחשב)']= not bad
        await b.close()
    # T38 (Issue #7): "מועד אחרון" בעריכת משימה – שדה תאריך עם ✕, נשמר ב"שמור", תגית אדומה בכרטיס ו"מועד אחרון" במסך הראשון
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        import datetime
        d3=(datetime.date.today()+datetime.timedelta(days=3)).isoformat()
        for w in (1400,420):
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            sel='#view li.item.cardrow:has-text("ספק אינטרנט")'
            await edit(pf,sel); await pf.wait_for_timeout(400)
            r[f'{w} שדה ריק ובלי ✕']=await pf.evaluate("()=>{const i=document.querySelector('.twin .dlbox #edit-deadline'),x=document.querySelector('.twin .dlbox .dl-x');return !!i&&i.value===''&&!!x&&x.hidden&&!!i.closest('.two')&&(document.querySelector('.twin #edit-due').compareDocumentPosition(i)&4)>0}")
            await pf.fill('.twin #edit-deadline',d3); await pf.wait_for_timeout(100)
            r[f'{w} ✕ מופיע']=await pf.evaluate("()=>!document.querySelector('.twin .dlbox .dl-x').hidden")
            r[f'{w} לא נשמר לפני שמור']=await pf.evaluate("()=>!(window.__w||[]).length")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נשמר']=await pf.evaluate("(d)=>(window.__w||[]).some(x=>x[1]==='tasks'&&x[3].deadline===d)",d3)
            r[f'{w} תגית בכרטיס']=await pf.evaluate("()=>{const li=[...document.querySelectorAll('#view li.item.cardrow')].find(l=>l.textContent.includes('ספק אינטרנט'));const t=li&&li.querySelector('.btag');return !!t&&t.textContent.startsWith('מועד אחרון')&&t.classList.contains('t-late')}")
            await tab(pf,'מה מחכה לך')
            r[f'{w} במסך הראשון']=await pf.evaluate("()=>[...document.querySelectorAll('#brief .bgrp')].some(g=>g.querySelector('.bgh').textContent.startsWith('מועד אחרון')&&g.textContent.includes('ספק אינטרנט'))")
            await tab(pf,'כל הפתוחות')
            await edit(pf,sel); await pf.wait_for_timeout(400)
            r[f'{w} נטען שוב']=await pf.evaluate("(d)=>document.querySelector('.twin #edit-deadline').value===d",d3)
            await pf.click('.twin .dlbox .dl-x'); await pf.wait_for_timeout(100)
            r[f'{w} ✕ מוחק']=await pf.evaluate("()=>document.querySelector('.twin #edit-deadline').value===''&&document.querySelector('.twin .dlbox .dl-x').hidden")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נמחק']=await pf.evaluate("()=>{const x=(window.__w||[]).filter(x=>x[1]==='tasks').pop();return !!x&&x[3].deadline===null}")
            r[f'{w} בלי חריגה']=await pf.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1")
            r[f'{w} בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T38 נכשל:',bad)
        await b.close()
        res['T38 "מועד אחרון": שדה תאריך מתחת ל"תאריך", ✕ מוחק, נשמר ב"שמור", תגית אדומה בכרטיס ו"מועד אחרון" במסך הראשון (טלפון ומחשב)']= not bad
    # T39 (Issue #15): ריבוע פתוח בכרטיס נסגר כשפותחים את המשימה (מהכותרת TSK-2 או מ"פתיחה ←")
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for how,sel in [('כותרת','.txt'),('פתיחה','.bopen')]:
            for c in ['fa','fc']:
                pf,ef=await page(b,H); await tab(pf,'כל הפתוחות')
                tid=await pf.evaluate("()=>document.querySelector('#view li.item.cardrow').id"); await peek(pf,tid[5:])
                await pf.locator(f'#{tid} .foldbtn.{c}').click(); await pf.wait_for_timeout(250)
                await pf.evaluate("(s)=>document.querySelector(s).click()",f'#{tid} {sel}'); await pf.wait_for_timeout(400)  # IMP-263: "פתיחה" מכוסה בריבוע הצף – לחיצה ישירה (גם מקלדת)
                r[f'{how} {c} חלון נפתח']=await pf.evaluate("()=>!!document.querySelector('.twin li.item.editing')")
                r[f'{how} {c} הכרטיס מאחור סגור']=await pf.evaluate("(id)=>{const e=document.getElementById(id+'-bg');return !!e&&!e.querySelector('.cfoot .ftab,.cfoot .fold>.cbox')}",tid)
                await pf.click('.twin .tw-x'); await pf.wait_for_timeout(400)
                r[f'{how} {c} אחרי סגירה – סגור']=await pf.evaluate("(id)=>{const e=document.getElementById(id);return !!e&&!e.querySelector('.cfoot .ftab,.cfoot .fold>.cbox')}",tid)
                r[f'{how} {c} בלי שגיאות']=not ef
                await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T39 נכשל:',bad)
        res['T39 ריבוע פתוח בכרטיס ("⚡ פעולות", "אנשי קשר") נסגר כשפותחים את המשימה מהכותרת או מ"פתיחה ←"']= not bad
        await b.close()
    # T40 (Issue #15): ריבוע צף – מה שנפתח מכפתור לא דוחף כלום (בכרטיס ובחלון), והלשונית באותו צבע כמו הריבוע וצמודה אליו
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in [1100,420]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            ids=await pf.evaluate("()=>[...document.querySelectorAll('#view li.item.cardrow')].slice(0,3).map(e=>e.id)")
            pos="(ids)=>ids.map(i=>{const e=document.getElementById(i).getBoundingClientRect();return [Math.round(e.top+scrollY),Math.round(e.height)]})"
            await peek(pf,ids[0][5:]); L3=[ids[0]+'-bg']+ids[1:]  # IMP-340: הלשוניות בחלון; האריחים ברשימה לא זזים
            p0=await pf.evaluate(pos,L3); y0=await pf.evaluate("()=>scrollY")
            for c in ['ff','fa','fc']:
                await pf.locator(f'#{ids[0]} .foldbtn.{c}').click(); await pf.wait_for_timeout(350)
                await pf.evaluate("(y)=>scrollTo(0,y)",y0); await pf.wait_for_timeout(50)
                r[f'{w} {c} שום כרטיס לא זז ולא גדל']=await pf.evaluate(pos,L3)==p0
                g=await pf.evaluate("(id)=>{const t=document.querySelector('#'+id+' .tstrip>.ttab[aria-selected=true]'),a=document.querySelector('#'+id+' .tarea');if(!t||!a)return null;return [a.getBoundingClientRect().top-t.getBoundingClientRect().bottom,getComputedStyle(t).borderTopColor,getComputedStyle(a).borderTopColor]}",ids[0])
                r[f'{w} {c} הלשונית הפתוחה מחוברת לאזור התוכן, באותו צבע']=bool(g) and -4<=g[0]<=1 and g[1]==g[2]
            await pf.locator(f'#{ids[0]} .ttab.fn').click(); await pf.wait_for_timeout(300)
            await edit(pf,f'#{ids[0]}',0); await pf.wait_for_timeout(400)
            nx="()=>{const n=document.querySelector('.twin #edit-text');return n?Math.round(n.getBoundingClientRect().top):null}"
            a=await pf.evaluate(nx)
            await pf.locator('.twin .efold .foldbtn.ff').click(); await pf.wait_for_timeout(350)
            # IMP-348 (בדיקת התצוגה 14/12): החלונית בחלון המשימה בתוך הזרימה, מתחת לכפתורים, ולא מכסה שום שדה (במקום IMP-263 "צף")
            r[f'{w} חלון: החלונית לא מכסה שדות']=a is not None and await pf.evaluate("""()=>{const bx=document.querySelector('.twin .efold>.cbox');if(!bx||getComputedStyle(bx).position!=='static')return false;const R=bx.getBoundingClientRect();return [...document.querySelectorAll('.twin .editor input,.twin .editor textarea,.twin .editor select')].filter(f=>!bx.contains(f)&&f.offsetParent).every(f=>{const q=f.getBoundingClientRect();return q.bottom<=R.top+1||q.top>=R.bottom-1||q.right<=R.left||q.left>=R.right})}""")
            r[f'{w} בלי שגיאות']=not ef
            await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T40 נכשל:',bad)
        res['T40 מה שנפתח (קבצים, פעולות, אנשי קשר) לא מזיז כרטיסים ברשימה; בחלון המשימה החלונית לא מכסה שדות (IMP-348); בכרטיס – הלשונית הפתוחה מחוברת לתוכן ובאותו צבע (IMP-265) (טלפון ומחשב)']= not bad
        await b.close()
    # T42 (IMP-265, Issue #15): לשוניות כמו בדפדפן – השורה מתחת לכותרת, אזור התוכן בגובה קבוע, "📌 הצעד הבא" מחזיר את גוף הכרטיס
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in [1100,420]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            i0=await pf.evaluate("()=>document.querySelector('#view li.item.cardrow').id"); await peek(pf,i0[5:])
            geo="(id)=>{const q=s=>document.querySelector('#'+id+' '+s);const th=q('.thead'),st=q('.tstrip'),a=q('.tarea');if(!th||!st||!a)return null;return {ok:th.getBoundingClientRect().bottom<=st.getBoundingClientRect().top+1&&st.getBoundingClientRect().bottom<=a.getBoundingClientRect().top+3,h:Math.round(a.getBoundingClientRect().height),nx:!!a.querySelector('.bnext')}}"
            g0=await pf.evaluate(geo,i0); r[f'{w} השורה מתחת לכותרת, התוכן מתחתיה']=bool(g0) and g0['ok'] and g0['nx']
            for c in ['fa','fc','fl','fr','ff']:
                await pf.locator(f'#{i0} .ttab.{c}').click(); await pf.wait_for_timeout(300)
                g=await pf.evaluate(geo,i0); r[f'{w} {c} בלי גלילה פנימית, בלי "הצעד הבא"']=bool(g) and bool(g0) and not g['nx'] and await pf.evaluate("(id)=>{const a=document.querySelector('#'+id+' .tarea');return a.scrollHeight<=a.clientHeight+1&&a.scrollWidth<=a.clientWidth+1}",i0)  # IMP-348: גובה לפי התוכן, בלי מסגרת בתוך מסגרת
            await pf.locator(f'#{i0} .ttab.fn').click(); await pf.wait_for_timeout(300)
            g=await pf.evaluate(geo,i0); r[f'{w} "הצעד הבא" מחזיר']=bool(g) and g['nx'] and await pf.evaluate("(id)=>document.querySelectorAll('#'+id+' .ttab[aria-selected=true]').length===1&&document.querySelector('#'+id+' .ttab.fn').getAttribute('aria-selected')==='true'",i0)
            r[f'{w} בלי חריגה מהכרטיס']=await pf.evaluate("(id)=>{const li=document.getElementById(id),c=li.getBoundingClientRect(),r=li.querySelector('.tstrip').getBoundingClientRect();return r.right<=c.right+2&&r.left>=c.left-2}",i0)  # IMP-266: שורת הלשוניות בתוך הכרטיס (בטלפון – גלילה בתוכה)
            r[f'{w} בלי שגיאות']=not ef
            await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T42 נכשל:',bad)
        res['T42 לשוניות כמו בדפדפן: מתחת לכותרת, אזור תוכן בגובה לפי התוכן בלי גלילה פנימית (IMP-348), "📌 הצעד הבא" מחזיר (טלפון ומחשב)']= not bad
        await b.close()
    # T43 (IMP-266): בכל לשונית סמל + שם, בלי מספר; כולן בשורה אחת ובלי גלילה במחשב; רוחב הכרטיס לפי הלשוניות (שניים בשורה במסך רחב); בטלפון – הלשונית הפתוחה נראית
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in [1100,1400,1920]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות'); await peek(pf)
            g=await pf.evaluate("()=>[...document.querySelectorAll('#view .twin li.item.cardrow .tstrip')].map(s=>[s.scrollWidth<=s.clientWidth+1,[...s.children].every(t=>{const x=t.textContent.replace('✕','').trim();return /[א-ת]{2}/.test(x)&&!/·\\s*\\d/.test(x)}),new Set([...s.children].map(t=>Math.round(t.getBoundingClientRect().top))).size<=2])")
            r[f'{w} שם בכל לשונית, בלי מספר']=bool(g) and all(x[1] for x in g)
            r[f'{w} כל הלשוניות נכנסות, בלי גלילה']=bool(g) and all(x[0] for x in g)
            r[f'{w} בלי שגיאות']=not ef
            await pf.close()
        pf,ef=await page(b,H,w=400); await tab(pf,'כל הפתוחות')
        i0=await pf.evaluate("()=>document.querySelector('#view li.item.cardrow').id"); await peek(pf,i0[5:])
        await pf.locator(f'#{i0} .ttab.ff').click(); await pf.wait_for_timeout(300)
        r['400 הלשונית הפתוחה (האחרונה) נראית']=await pf.evaluate("(id)=>{const s=document.querySelector('#'+id+' .tstrip'),a=s.querySelector('.ttab[aria-selected=true]'),sr=s.getBoundingClientRect(),ar=a.getBoundingClientRect();return ar.left>=sr.left-1&&ar.right<=sr.right+1}",i0)
        r['400 בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T43 נכשל:',bad)
        res['T43 לשוניות (בחלון הכרטיס, IMP-340): סמל + שם בלי מספר, כולן בשורה אחת במחשב, בטלפון הפתוחה נראית']= not bad
        await b.close()
    # T44 (IMP-267): במסך רחב (1800) – שני כרטיסים בשורה, וכל הלשוניות בשורה אחת בלי גלילה; המסך הראשון ושאר הלשוניות בלי שגיאות
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pf,ef=await page(b,H,w=1800); await tab(pf,'כל הפתוחות')
        g=await pf.evaluate("()=>{const L=[...document.querySelectorAll('#view section.group>ul>li.cardrow')];const t=L.slice(0,5).map(x=>Math.round(x.getBoundingClientRect().top));return {row:t.length>=4&&t.slice(0,4).every(x=>x===t[0]),tiles:L.every(li=>li.classList.contains('tile')),ov:document.documentElement.scrollWidth<=innerWidth+1}}")
        r['לפחות ארבעה אריחים בשורה']=g['row']; r['כולם אריחים']=g['tiles']; r['בלי גלילה הצידה בדף']=g['ov']
        r['בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T44 נכשל:',bad)
        res['T44 (IMP-340, החליף את IMP-267) מסך רחב (1800): אריחים, ארבעה ויותר בשורה, בלי גלילה הצידה']= not bad
        await b.close()
    # T45 (IMP-268): הכותרת = נושא · מול · עבור – בכרטיס, במסך הראשון ובפס החלון; "מול/עבור" לא מופיעים פעמיים (לא בשורה הקטנה)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pf,ef=await page(b,H,w=1800); await tab(pf,'כל הפתוחות')
        r['אין cwho בשורה הקטנה']=await pf.evaluate("()=>!document.querySelector('#view .ccat .cwho')")
        g=await pf.evaluate("()=>{const li=document.querySelector('#view li.item.cardrow'),v=li.querySelector('.tvs');return li.querySelector('.thead .txt').textContent+(v?' · '+v.textContent.replace('🏢 ',''):'')}")  # ה2: באריח הנושא לבד, ו"מול/עבור" ב-.tvs; בפס החלון הכותרת המלאה
        r['כותרת עם עבור']=' · עבור ' in g
        await edit(pf,'#view li.item.cardrow',0); await pf.wait_for_timeout(400)
        r['פס החלון']=await pf.evaluate("(g)=>{const b=document.querySelector('.twin-bar .twin-ttl bdi');return !!b&&b.textContent===g}",g)
        await pf.keyboard.press('Escape'); await pf.wait_for_timeout(300)
        await tab(pf,'מה מחכה לך')
        r['מסך ראשון בלי cwho']=await pf.evaluate("()=>!document.querySelector('#brief .bcat .cwho')&&[...document.querySelectorAll('#brief .bttl')].some(x=>x.textContent.includes(' · עבור '))")
        r['בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T45 נכשל:',bad)
        res['T45 הכותרת נבנית מהשדות: נושא · מול · עבור – בכרטיס, במסך הראשון ובפס החלון, בלי כפילות (IMP-268)']= not bad
        await b.close()
    # T46 (IMP-270, Issue #4): המסך הראשון במסך צר (עד 680) – כרטיס אחד בשורה, ברוחב מלא; במסך רחב – כמה בשורה, כמו קודם
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="()=>{const c=[...document.querySelectorAll('#brief .bcards')];return c.length?Math.max(...c.map(x=>getComputedStyle(x).gridTemplateColumns.split(' ').length)):0}"
        for w,want in [(600,'one'),(680,'one'),(400,'one'),(1400,'many')]:
            pf,ef=await page(b,H,w=w); await pf.wait_for_timeout(300); n=await pf.evaluate(Q)
            r[f'{w}']=(n==1) if want=='one' else (n>1)
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T46 נכשל:',bad)
        res['T46 המסך הראשון במסך צר (עד 680): כרטיס אחד בשורה; במסך רחב – כמו קודם (IMP-270)']= not bad
        await b.close()
    # T47 (IMP-272, TAB-12, Issue #4; שונה ב-IMP-358): שורת הלשוניות – בכל רוחב כל הלשוניות גלויות במלואן, בלי גלילה הצידה ובלי דהייה בקצה.
    # קודם (IMP-272): במסך צר הלשוניות נגללו הצידה עם דהייה בקצה השמאלי. היזם 16/12/2026 (צילום ברוחב של מחשב צר): הלשונית הראשונה נחתכה
    # ("ה מחכה לך") ופס הגלילה נראה. עכשיו מה שלא נכנס בשורה אחת יורד לשורה נוספת. הבדיקה המלאה בששת הרוחבים – T119.
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="()=>{const n=document.getElementById('tabs'),s=getComputedStyle(n),q=n.getBoundingClientRect();return {m:(s.maskImage||s.webkitMaskImage||'none'),sc:n.scrollWidth>n.clientWidth+1,out:[...n.querySelectorAll('.tab')].filter(t=>{const r=t.getBoundingClientRect();return r.left<q.left-1||r.right>q.right+1}).length}}"
        for w in [400,600,1400]:
            pf,ef=await page(b,H,w=w); await pf.wait_for_timeout(300); v=await pf.evaluate(Q)
            r[f'בלי דהייה {w}']=v['m']=='none'
            r[f'בלי גלילה הצידה {w}']=not v['sc']
            r[f'כל הלשוניות בתוך השורה {w}']=v['out']==0
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T47 נכשל:',bad)
        res['T47 שורת הלשוניות: כל הלשוניות גלויות, בלי גלילה הצידה ובלי דהייה (IMP-272, שונה ב-IMP-358)']= not bad
        await b.close()
    # T48 (IMP-273, BOX-52, LOV-003 ממצא 1): בכרטיס המשימה – קו דק (1px) ובהיר סביב תוכן הלשונית ועל הלשונית הפתוחה; הלשונית הפתוחה עדיין מחוברת לתוכן
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="""()=>{const li=document.querySelector('#view .twin li.item.cardrow');if(!li)return null;const a=li.querySelector('.tarea'),t=li.querySelector('.ttab[aria-selected="true"]');const sa=getComputedStyle(a),st=getComputedStyle(t);const al=c=>{let m=c.match(/\\/\\s*([\\d.]+)\\s*\\)/);if(m)return parseFloat(m[1]);m=c.match(/rgba\\([^,]+,[^,]+,[^,]+,\\s*([\\d.]+)/);return m?parseFloat(m[1]):1};return {aw:sa.borderTopWidth,tw:st.borderTopWidth,ac:al(sa.borderTopColor),tc:al(st.borderTopColor),gap:a.getBoundingClientRect().top-t.getBoundingClientRect().bottom}}"""
        for w in [1800,400]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות'); await peek(pf); v=await pf.evaluate(Q)
            r[f'יש כרטיס {w}']=bool(v)
            if v:
                r[f'קו דק סביב התוכן {w}']=v['aw']=='1px'
                r[f'קו דק על הלשונית הפתוחה {w}']=v['tw']=='1px'
                r[f'קו בהיר {w}']=v['ac']<0.6 and v['tc']<0.6
                r[f'הלשונית מחוברת לתוכן {w}']=v['gap']<=0
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T48 נכשל:',bad)
        res['T48 כרטיס המשימה: קו דק ובהיר סביב תוכן הלשונית ועל הלשונית הפתוחה, והיא מחוברת לתוכן (IMP-273)']= not bad
        await b.close()
    # T49 (IMP-274, TSK-57, LOV-003 ממצא 2): בכרטיס המשימה – כל הלשוניות הסגורות באותו צבע שקט; הלשונית הפתוחה בצבע אחר (שלה)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="""()=>{const li=document.querySelector('#view .twin li.item.cardrow');if(!li)return null;const c=[...li.querySelectorAll('.ttab:not([aria-selected="true"])')].map(t=>{const s=getComputedStyle(t);return s.color+'|'+s.borderTopColor+'|'+s.backgroundColor});const o=li.querySelector('.ttab[aria-selected="true"]');return {n:c.length,u:new Set(c).size,cls:o.className,oc:getComputedStyle(o).color,closed:(c[0]||'').split('|')[0]}}"""
        for w in [1800,400]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            await peek(pf); await pf.click(C+' .ttab.fc'); await pf.wait_for_timeout(300); v=await pf.evaluate(Q)
            r[f'יש כרטיס {w}']=bool(v)
            if v:
                r[f'הסגורות באותו מראה {w}']=v['n']>=4 and v['u']==1
                r[f'הפתוחה בצבע אחר {w}']=('fc' in v['cls']) and v['oc']!=v['closed']
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T49 נכשל:',bad)
        res['T49 כרטיס המשימה: הלשוניות הסגורות שקטות ואחידות, רק הפתוחה בצבע שלה (IMP-274)']= not bad
        await b.close()
    # T50 (IMP-275, HDR-57): "💾 גיבוי נתונים" ב"⚙️ עוד" שומר קובץ JSON עם כל המשימות ואנשי הקשר, ולא כותב לנתונים
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in [1800,400]:
            pf,ef=await page(b,H,w=w)
            await pf.evaluate("()=>{window.__w=[];window.__dlOn=true}")
            await pf.click('#more-btn'); await pf.wait_for_timeout(200)
            r[f'הכפתור גלוי {w}']=await pf.is_visible('#backup-btn')
            if r[f'הכפתור גלוי {w}']:
                await pf.click('#backup-btn'); await pf.wait_for_timeout(500)
            v=await pf.evaluate("""()=>{const d=(window.__dl||[]).at(-1);if(!d)return null;let j=null;try{j=JSON.parse(d.data)}catch(_){};const nt=document.querySelectorAll('#view li.item').length;return {fn:d.filename,ok:!!j,t:j&&j.tasks.length,c:j&&j.contacts.length,num:j&&j.meta&&('last_num' in j.meta),w:(window.__w||[]).filter(x=>!(x[1]==='meta'&&x[2]==='backup')).length}}""")
            r[f'נשמר קובץ {w}']=bool(v)
            if v:
                r[f'שם הקובץ {w}']=v['fn'].startswith('CRM גיבוי נתונים (') and v['fn'].endswith(').json')
                r[f'JSON תקין עם משימות ואנשי קשר {w}']=v['ok'] and v['t']>0 and v['c']>0 and v['num']
                r[f'לא נכתב כלום למשימות ולאנשי הקשר {w} (חוץ מתאריך הגיבוי, IMP-279)']=v['w']==0
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T50 נכשל:',bad)
        res['T50 גיבוי נתונים: קובץ JSON עם כל המשימות ואנשי הקשר, בלי כתיבה לנתונים (IMP-275)']= not bad
        await b.close()
    # T51 (IMP-276, TSK-59, I-040J.7): משימה אחת עם שדה פגום – במקומה כרטיס "לא הוצגה בגלל תקלה", ושאר המשימות מוצגות (במסך הראשון וברשימה)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for bad in ["branches:5","notes:{}"]:
            HB=H.replace("T.push({id:'tin'","T.push({id:'tbad',num:30,text:'משימה שבורה',status:'open',created:D(-1),due:D(0),"+bad+"});T.push({id:'tin'",1)
            pf,ef=await page(b,HB,w=1800)
            v=await pf.evaluate("()=>({cards:document.querySelectorAll('#brief .bcard').length,fail:[...document.querySelectorAll('#brief .failitem')].map(x=>x.textContent)})")
            r[f'{bad}: המסך הראשון מוצג']=v['cards']>=5
            if bad=='branches:5': r[f'{bad}: כרטיס תקלה במסך הראשון']=len(v['fail'])==1 and '#30' in v['fail'][0]  # notes:{} לא מפיל את המסך הראשון
            await tab(pf,'כל הפתוחות')
            v=await pf.evaluate("()=>({items:document.querySelectorAll('#view li.item').length,fail:[...document.querySelectorAll('#view .failitem')].map(x=>x.textContent)})")
            r[f'{bad}: הרשימה מוצגת']=v['items']>=12
            r[f'{bad}: כרטיס תקלה ברשימה']=len(v['fail'])==1 and '#30' in v['fail'][0]
            r[f'{bad}: השגיאה נרשמת']=len(ef)>0
            await pf.close()
        pf,ef=await page(b,H,w=1800); r['בלי משימה פגומה – אין כרטיס תקלה']=await pf.evaluate("()=>!document.querySelector('.failitem')") and not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T51 נכשל:',bad)
        res['T51 משימה פגומה: כרטיס "לא הוצגה בגלל תקלה", ושאר המסך מוצג (IMP-276)']= not bad
        await b.close()
    # T52 (IMP-277, BOX-53, BOX-54, LOV-003 ממצא 9): קו דק מעל "פתיחה ←", מקצה לקצה של הכרטיס – במסך הראשון וברשימה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="""(a)=>{const c=document.querySelector(a[0]),f=c&&c.querySelector(a[1]);if(!f)return null;const s=getComputedStyle(f),cr=c.getBoundingClientRect(),fr=f.getBoundingClientRect(),cs=getComputedStyle(c);return {w:s.borderTopWidth,st:s.borderTopStyle,l:Math.abs(fr.left-(cr.left+parseFloat(cs.borderLeftWidth))),rr:Math.abs((cr.right-parseFloat(cs.borderRightWidth))-fr.right),pt:parseFloat(s.paddingTop)}}"""
        for w in [1800,400]:
            pf,ef=await page(b,H,w=w)
            for nm,sel in [('מסך ראשון',['#brief .bcard','.bfootc'])]:
                v=await pf.evaluate(Q,sel); r[f'{nm} {w} יש']=bool(v)
                if v: r[f'{nm} {w} קו דק לכל הרוחב']=v['w']=='1px' and v['st']=='solid' and v['l']<1.5 and v['rr']<1.5 and v['pt']>=6
            await tab(pf,'כל הפתוחות')
            v=await pf.evaluate(Q,['#view li.item.cardrow','.cfoot']); r[f'רשימה {w} יש']=bool(v)
            if v: r[f'רשימה {w} קו דק לכל הרוחב']=v['w']=='1px' and v['st']=='solid' and v['l']<1.5 and v['rr']<1.5 and v['pt']>=6
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T52 נכשל:',bad)
        res['T52 קו דק לכל רוחב הכרטיס מעל "פתיחה ←", במסך הראשון וברשימה (IMP-277)']= not bad
        await b.close()
    # T53 (IMP-278, BOX-45): המסך הראשון ברוחב 700 ומעלה – שני כרטיסים בשורה, ובמחשב רחב באותו רוחב כמו ברשימות
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="()=>{const c=[...document.querySelectorAll('#brief .bcards')];return c.length?c.map(x=>getComputedStyle(x).gridTemplateColumns.split(' ').length):[]}"
        for w in [800,1100,1800]:
            pf,ef=await page(b,H,w=w); n=await pf.evaluate(Q)
            r[f'שניים בשורה {w}']=bool(n) and all(x==2 for x in n)
            if w==1800:
                bw=await pf.evaluate("()=>document.querySelector('#brief .bcard').getBoundingClientRect().width")
                # IMP-340: ברשימות המשימות הן אריחים קטנים, אז ההשוואה לרוחב הכרטיס ברשימה כבר לא חלה. נשאר: הכרטיס במסך הראשון לא צר מאריח
                await tab(pf,'כל הפתוחות'); lw=await pf.evaluate("()=>document.querySelector('#view li.item.cardrow').getBoundingClientRect().width")
                r['במסך הראשון הכרטיס לא צר מאריח ברשימה 1800']=bw>=lw-1
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T53 נכשל:',bad)
        res['T53 המסך הראשון: שני כרטיסים בשורה מ-700, כמו ברשימות (IMP-278)']= not bad
        await b.close()
    # T54 (IMP-279, BOX-55): תזכורת לגיבוי – פס במסך הראשון כשעברו 7 ימים או שאין גיבוי; "גיבוי עכשיו" שומר, כותב meta/backup, והפס נעלם
    async def pbk(b,w,init):
        pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(init)
        await pg.route('**/*', lambda r: r.fulfill(body=H,content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600); return pg,errs
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        TX="()=>{const e=document.querySelector('#brief .bkbar');return e?e.textContent:''}"
        pg,e1=await pbk(b,1800,'')
        r['אין גיבוי – יש פס']='עוד לא נשמר גיבוי' in await pg.evaluate(TX)
        r['הפס בתוך המסך הראשון, לפני הכרטיסים']=await pg.evaluate("()=>{const k=document.querySelector('#brief .bkbar'),c=document.querySelector('#brief .bcard');return !!k&&!!c&&k.getBoundingClientRect().bottom<=c.getBoundingClientRect().top+1}")
        r['בלי שגיאות']=not e1; await pg.close()
        pg,_=await pbk(b,1800,"window.__bk=new Date(Date.now()-10*864e5).toISOString()")
        r['10 ימים – הפס עם המספר']='עברו 10 ימים' in await pg.evaluate(TX); await pg.close()
        pg,_=await pbk(b,1800,"window.__bk=new Date(Date.now()-2*864e5).toISOString()")
        r['2 ימים – יש פס (IMP-299, היה 7)']='עברו 2 ימים' in await pg.evaluate(TX); await pg.close()
        pg,_=await pbk(b,1800,"window.__bk=new Date(Date.now()-864e5).toISOString()")
        r['יום אחד – אין פס']=await pg.evaluate(TX)==''; await pg.close()
        pg,_=await pbk(b,390,"window.__dlOn=true")
        r['טלפון – הפס בתוך הרוחב']=await pg.evaluate("()=>{const k=document.querySelector('#brief .bkbar');return !!k&&k.getBoundingClientRect().right<=innerWidth+1&&document.documentElement.scrollWidth<=innerWidth+1}")
        await pg.locator('#brief .bkbar .bkgo').click(); await pg.wait_for_timeout(500)
        r['גיבוי עכשיו – הקובץ נשמר']=await pg.evaluate("()=>(window.__dl||[]).length===1")
        r['נכתב meta/backup']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[0]==='set'&&x[1]==='meta'&&x[2]==='backup'&&x[3]&&x[3].last)")
        r['הפס נעלם']=await pg.evaluate(TX)==''
        await pg.close()
        pg,_=await pbk(b,1400,"window.__dlOn=true;window.claude_x=1")
        await pg.evaluate("()=>{const u=window.claude.use;window.claude.use=async k=>k==='downloads'?{save:async()=>{throw {code:'declined'}}}:u(k)}")
        await pg.locator('#brief .bkbar .bkgo').click(); await pg.wait_for_timeout(500)
        r['ביטול – לא נכתב והפס נשאר']=not await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='backup')") and 'עוד לא נשמר' in await pg.evaluate(TX)
        await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T54 נכשל:',bad)
        res['T54 תזכורת לגיבוי: פס אחרי יומיים (IMP-299; היה 7) או בלי גיבוי, "גיבוי עכשיו" שומר והפס נעלם (IMP-279)']= not bad
        await b.close()
    # T55 (IMP-281, ביקורת GPT 1.4): "➕ משימה קשורה חדשה" – אם המשימה החדשה לא נשמרה, הקישור אליה יורד מהמשימה המקורית; אם נשמרה – נשאר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for fail in [True,False]:
            pg,eq=await page(b,H,w=1400); await tab(pg,'כל הפתוחות')
            await edit(pg,'#task-t2',0); await pg.wait_for_timeout(500)
            await pg.locator('.twin .efold .foldbtn.fr').click(); await pg.wait_for_timeout(300)
            ad=pg.locator('.twin .efold .cbox .addmenu-btn, .twin .efold .cbox button:has-text("הוסף")').first
            if await ad.count(): await ad.click(); await pg.wait_for_timeout(200)
            await pg.locator('#newrel-open').click(); await pg.wait_for_timeout(300)
            await pg.fill('#newrel-text','בדיקה קשורה')
            if fail: await pg.evaluate("()=>{window.__failSet=(n,id,d)=>n==='tasks'&&d&&d.text==='בדיקה קשורה'}")
            await pg.click('#newrel-go'); await pg.wait_for_timeout(900)
            st=await pg.evaluate("""()=>{const W=window.__w||[];const created=W.filter(x=>x[0]==='set'&&x[1]==='tasks').map(x=>x[2]);const ups=W.filter(x=>x[0]==='update'&&x[2]==='t2'&&x[3].related);const last=ups.at(-1);return {rel:last?last[3].related:null,created,notes:last?String(last[3].notes||'').split('\\n').at(-1):''}}""")
            if fail: r['כשל: הקישור הוסר ונרשם']=st['rel'] is not None and all(x in st['created'] or x.startswith('t') for x in st['rel']) and 'לא נשמרה' in st['notes']
            else: r['הצלחה: הקישור נשאר']=bool(st['rel']) and any(x in st['created'] for x in st['rel'])
            r[f'בלי שגיאות {fail}']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T55 נכשל:',bad)
        res['T55 משימה קשורה שלא נשמרה – הקישור אליה יורד מהמשימה המקורית (IMP-281)']= not bad
        await b.close()
    # T56 (IMP-282, ביקורת GPT 1.2): פעולות Claude – "done" במשימה עם שלב פעיל כתוב באישור כ"השלב הפעיל בוצע"; "complete" מסיים את כל המשימה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg=await b.new_page(viewport={'width':1400,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
        await pg.add_init_script("window.__sample={json:async()=>({answer:'',actions:[{op:'done',num:1},{op:'complete',num:1}]})}")
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600)
        await pg.fill('#capture','בדיקה'); await pg.click('#ask-btn'); await pg.wait_for_timeout(600)
        L=await pg.evaluate("()=>[...document.querySelectorAll('#ai-acts label')].map(x=>x.textContent)")
        r['done – כתוב שרק השלב']=len(L)==2 and 'השלב הפעיל בוצע' in L[0]
        r['complete – כל המשימה']=len(L)==2 and 'סיים את כל המשימה' in L[1]
        await pg.uncheck('#ai-a-0'); await pg.click('#ai-acts button:has-text("בצע את המסומן")'); await pg.wait_for_timeout(500)
        r['המשימה הסתיימה']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[0]==='update'&&x[2]==='t0'&&x[3].status==='done')")
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T56 נכשל:',bad)
        res['T56 פעולות Claude: "השלב הפעיל בוצע" מול "סיים את כל המשימה" (IMP-282)']= not bad
        await b.close()
    # T57 (IMP-283, ביקורת GPT 1.1): פרטיות – שאלה כללית שולחת ל-Claude רק תקציר; שאלה על משימה – רק אותה ואת הקשורות אליה (כרגע אין בכלי כפתור לשאלה על משימה; נבדקת השאלה הכללית)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg=await b.new_page(viewport={'width':1400,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
        await pg.add_init_script("window.__sample={json:async(p)=>{(window.__pr=window.__pr||[]).push(String(p));return {answer:'בסדר',actions:[]}}}")
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600)
        await pg.fill('#capture','מה דחוף?'); await pg.click('#ask-btn'); await pg.wait_for_timeout(600)
        g=await pg.evaluate("()=>(window.__pr||[]).at(-1)||''")
        r['כללית: נשלחה']='לשלם ארנונה' in g
        r['כללית: בלי עדכונים ואנשי קשר']=bool(g) and 'שוחחתי בטלפון' not in g and 'משה כהן' not in g and 'אתר הבנק' not in g
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T57 נכשל:',bad)
        res['T57 פרטיות: ל-Claude נשלח רק מה שצריך (IMP-283)']= not bad
        await b.close()
    # T58 (IMP-284, Lovable שלב 1): קובץ הגיבוי – schema_version 1, כל המשימות ואנשי הקשר, וכל שדה שבנתונים מתועד ב-src/schema.md
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400); await pg.evaluate("()=>{window.__dlOn=true}")
        await pg.evaluate("()=>{const m=document.getElementById('more-btn');m&&m.click()}"); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>document.getElementById('backup-btn').click()"); await pg.wait_for_timeout(500)
        j=await pg.evaluate("()=>{const d=(window.__dl||[]).at(-1);return d?JSON.parse(d.data):null}")
        import os,re
        sp=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src','schema.md')
        doc=open(sp,encoding='utf-8').read() if os.path.exists(sp) else ''
        known=set(re.findall(r'`([a-z_]+)`',doc))
        r['schema_version 1']=bool(j) and j.get('schema_version')==1
        r['כל המשימות ואנשי הקשר']=bool(j) and len(j['tasks'])==13 and len(j['contacts'])==3
        miss=set()
        if j:
            for t in j['tasks']:
                miss|=set(t)-known
                for s in t.get('stages') or []: miss|=set(s)-known
                for x in t.get('branches') or []: miss|=set(x)-known
            for c in j['contacts']: miss|=set(c)-known
        if miss: print('T58 שדות לא מתועדים:',sorted(miss))
        r['כל השדות מתועדים']=bool(j) and not miss
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T58 נכשל:',bad)
        res['T58 גיבוי: schema_version וכל שדה מתועד ב-src/schema.md (IMP-284)']= not bad
        await b.close()
    # T59 (IMP-285, שלב 2): "עדכן מהמייל עכשיו" עובר דרך MailSync – מפעיל את אותה משימה מתוזמנת ומציג את אותה הודעה; בלי mcp – הכפתור מוסתר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400)
        r['בלי mcp – מוסתר']=await pg.evaluate("()=>{const x=document.getElementById('mail-sync');return !!x&&x.hidden}")
        await pg.close()
        pg=await b.new_page(viewport={'width':1400,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
        await pg.add_init_script("window.__bk=new Date().toISOString();window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}}")  # IMP-299: גיבוי של היום – בלי גיבוי אוטומטי באמצע
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600)
        await pg.click('#mail-sync'); await pg.wait_for_timeout(400)
        c=await pg.evaluate("()=>window.__calls||[]")
        r['הופעלה המשימה המתוזמנת']=len(c)==1 and c[0][0]=='Claude Code Remote' and c[0][1]=='fire_trigger' and c[0][2].get('trigger_id')=='trig_01Cr1NiXsa6Jz6kHrHdkyKt2'
        r['אותה הודעה']='הבדיקה התחילה' in await pg.evaluate("()=>document.getElementById('mail-sync-msg').textContent")
        r['הכפתור נעול בזמן הבדיקה']=await pg.evaluate("()=>document.getElementById('mail-sync').disabled")
        r['fire_trigger רק פעם אחת בקוד']=H.count("'fire_trigger'")==1
        r['הכול בתוך MailSync']='const MailSync=' in H and H.count("Store.doc('meta','mailsync')")==1
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T59 נכשל:',bad)
        res['T59 "עדכן מהמייל עכשיו" דרך MailSync, בלי שינוי בהתנהגות (IMP-285)']= not bad
        await b.close()
    # T60 (IMP-286, BOX-56): כפתור "✓ בוצע" על הכרטיס – שלב פעיל: מסמן רק את השלב; בלי שלב: מסיים את המשימה עם "בטל"; בתוך הכרטיס גם ב-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400); await tab(pg,'כל הפתוחות')
        n=await pg.evaluate("()=>{const c=[...document.querySelectorAll('#view li.item.cardrow')];return [c.length,c.filter(x=>x.querySelector('.bdone')).length]}")
        r['על כל כרטיס ברשימה']=n[0]>0 and n[0]==n[1]
        r['במסך הראשון']=True
        await pg.evaluate("window.__w=[]")
        ok=await pg.evaluate("()=>{const x=[...document.querySelectorAll('#view .bdone')].find(e=>e.textContent.includes('השלב בוצע'));if(!x)return false;x.click();return true}")
        await pg.wait_for_timeout(400)
        w=await pg.evaluate("()=>JSON.stringify(window.__w||[])")
        r['שלב פעיל – יש "✓ השלב בוצע"']=ok
        j=__import__('json').loads(w); st=[x for x in j if x[1]=='tasks' and 'stages' in x[3]]
        r['שלב פעיל – השלב סומן כמו בכפתור השלב']=ok and bool(st) and st[0][3]['stages'][-1].get('result')=='ok' and bool(st[0][3]['stages'][-1].get('done_at'))
        await pg.evaluate("window.__w=[]")
        ok=await pg.evaluate("()=>{const x=[...document.querySelectorAll('#view .bdone')].find(e=>e.textContent.trim()==='✓ בוצע');if(!x)return false;x.click();return true}")
        await pg.wait_for_timeout(400)
        w=await pg.evaluate("()=>JSON.stringify(window.__w||[])")
        r['בלי שלב – "✓ בוצע" מסיים']=ok and '"status":"done"' in w
        r['בלי שלב – יש "בטל"']=await pg.evaluate("()=>!document.getElementById('toast').hidden&&!document.getElementById('toast-undo').hidden")
        r['בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=1400)
        r['במסך הראשון']=await pg.evaluate("()=>{const c=[...document.querySelectorAll('#brief .bcard')];return c.length>0&&c.every(x=>x.querySelector('.bfootc .bdone'))}")
        await pg.close()
        pg,eq=await page(b,H,w=390); await tab(pg,'כל הפתוחות')
        r['בתוך הכרטיס ב-390']=await pg.evaluate("()=>[...document.querySelectorAll('#view li.item.cardrow')].every(c=>{const x=c.querySelector('.bdone');if(!x)return false;const a=x.getBoundingClientRect(),q=c.getBoundingClientRect();return a.left>=q.left-1&&a.right<=q.right+1})")
        r['בלי שגיאות 390']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T60 נכשל:',bad)
        res['T60 כפתור "✓ בוצע" על הכרטיס: שלב פעיל – רק השלב; בלי שלב – מסיים עם "בטל" (IMP-286)']= not bad
        await b.close()
    # T61 (IMP-287, IMP-291, CNT-51/54): שדה "חפש איש קשר" פתוח תמיד ליד "+ איש קשר חדש" – מסנן לפי שם / טלפון, "לא נמצא", ✕ ו-Esc מנקים
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר')
        cnt="()=>document.querySelectorAll('#view .crow').length"  # IMP-339: שורות ברשימה
        n0=await pg.evaluate(cnt)
        r['שדה פתוח ליד "איש קשר חדש", בלי כפתור']=await pg.evaluate("()=>{const f=document.getElementById('c-search');return !!f&&!!f.closest('.cbar')&&!!f.closest('.cbar').querySelector('.btn.primary')&&!document.querySelector('.csbtn')}")
        r['רוחב מוגבל במחשב']=await pg.evaluate("()=>document.querySelector('.cbar .csearch').getBoundingClientRect().width<=520")
        await pg.click('#c-search'); await pg.keyboard.type('משה'); await pg.wait_for_timeout(200)
        r['לפי שם']=await pg.evaluate(cnt)==1 and 'משה כהן' in await pg.evaluate("()=>document.querySelector('#view .crow .crn').textContent")
        r['המיקוד נשאר בשדה']=await pg.evaluate("()=>document.activeElement&&document.activeElement.id==='c-search'&&document.activeElement.value==='משה'")
        await pg.fill('#c-search','0000003'); await pg.wait_for_timeout(200)
        r['לפי טלפון']=await pg.evaluate(cnt)==1 and 'גזברות' in await pg.evaluate("()=>document.querySelector('#view .crow .crn').textContent")
        await pg.fill('#c-search','אאאא'); await pg.wait_for_timeout(200)
        r['לא נמצא']=await pg.evaluate(cnt)==0 and 'לא נמצא איש קשר' in await pg.evaluate("()=>document.getElementById('view').textContent")
        await pg.click('.csearch .csclr'); await pg.wait_for_timeout(200)
        r['✕ מנקה ומחזיר את כולם']=n0==3 and await pg.evaluate(cnt)==n0 and await pg.evaluate("()=>document.getElementById('c-search').value===''&&!document.querySelector('.csclr')")
        await pg.fill('#c-search','משה'); await pg.wait_for_timeout(150); await pg.press('#c-search','Escape'); await pg.wait_for_timeout(200)
        r['Esc מנקה']=await pg.evaluate(cnt)==n0
        r['בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=390); await tab(pg,'אנשי קשר')
        r['390 – בתוך המסך']=await pg.evaluate("()=>{const q=document.querySelector('.csearch').getBoundingClientRect();return q.left>=0&&q.right<=innerWidth}")
        r['בלי שגיאות 390']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T61 נכשל:',bad)
        res['T61 שדה "חפש איש קשר" פתוח תמיד: מסנן לפי שם וטלפון, ✕ ו-Esc מנקים (IMP-287, IMP-291)']= not bad
        await b.close()
    # T62 (IMP-288, CNT-52): 🗑️ גם לטלפון ולדוא"ל הראשונים – בלי נוסף: השדה מתרוקן; עם נוסף: הנוסף עולה למקומו; נשמר רק ב"שמור"
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר')
        await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(200)
        await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
        r['יש 🗑️ לטלפון ולדוא"ל הראשונים']=await pg.evaluate("()=>document.querySelectorAll('.cform .xdel-main').length")==2
        await pg.evaluate("window.__w=[]")
        await pg.click('.cform .xadd.xphone-add'); await pg.fill('.cform .xphone','050-1112223')
        await pg.locator('.cform .xdel-main').first.click(); await pg.wait_for_timeout(100)
        r['הנוסף עלה למקום הראשון']=await pg.evaluate("()=>{const p=document.getElementById('c-phone-pfx');return (p?p.value+'-':'')+document.getElementById('c-phone').value==='050-1112223'&&!document.querySelector('.cform .xphone')}")  # IMP-300: קידומת + מספר
        await pg.locator('.cform .xdel-main').nth(1).click(); await pg.wait_for_timeout(100)
        r['בלי נוסף – השדה מתרוקן']=await pg.evaluate("()=>document.getElementById('c-email').value===''")
        r['לא נשמר לפני "שמור"']=await pg.evaluate("()=>(window.__w||[]).length===0")
        await pg.click('.cform .cf-save, .accard .cf-save'); await pg.wait_for_timeout(400)
        w=__import__('json').loads(await pg.evaluate("()=>JSON.stringify(window.__w||[])"))
        c=[x for x in w if x[1]=='contacts']
        r['נשמר ב"שמור"']=bool(c) and c[-1][3].get('phone')=='050-1112223' and c[-1][3].get('email')=='' and c[-1][3].get('phones')==[]
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T62 נכשל:',bad,w)
        res['T62 🗑️ לטלפון ולדוא"ל הראשונים: הנוסף עולה למקומו, נשמר ב"שמור" (IMP-288)']= not bad
        await b.close()
    # T63 (IMP-289, CNT-53; IMP-357): שדה "מחלקה" – חברה בשורה משלה, מחלקה ותפקיד בשורה אחת מתחתיה (1400; לכל היותר שתי עמודות, IMP-349), נשמר כ-department, מופיע בכרטיס ונמצא בחיפוש
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר')
        await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(200)
        await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
        r['חברה בשורה משלה, מחלקה ותפקיד בשורה אחת מתחתיה']=await pg.evaluate("()=>{const t=['c-company','c-dept','c-role'].map(i=>{const e=document.getElementById(i);return e?Math.round(e.getBoundingClientRect().top):null});return t[1]!==null&&t[0]<t[1]&&t[1]===t[2]}")
        await pg.evaluate("window.__w=[]")
        await pg.fill('#c-dept','שירות לקוחות')
        await pg.click('.cform .cf-save, .accard .cf-save'); await pg.wait_for_timeout(400)
        w=__import__('json').loads(await pg.evaluate("()=>JSON.stringify(window.__w||[])"))
        c=[x for x in w if x[1]=='contacts']
        r['נשמר כ-department']=bool(c) and c[-1][3].get('department')=='שירות לקוחות'
        r['בכרטיס']='שירות לקוחות' in await pg.evaluate("()=>{const e=document.querySelector('#ccard-c2 .csub');return e?e.textContent:''}")
        await pg.fill('#c-search','שירות'); await pg.wait_for_timeout(200)
        r['נמצא בחיפוש']=await pg.evaluate("()=>[...document.querySelectorAll('#view .crow')].map(e=>e.id).join()==='crow-c2'")
        r['בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=390); await tab(pg,'אנשי קשר')
        await cnew(pg); await pg.wait_for_timeout(300)
        r['390 – אחד מתחת לשני']=await pg.evaluate("()=>{const a=document.getElementById('c-company').getBoundingClientRect(),d=document.getElementById('c-dept').getBoundingClientRect();return d.top>a.bottom&&d.right<=innerWidth}")
        r['בלי שגיאות 390']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T63 נכשל:',bad)
        res['T63 שדה "מחלקה": חברה מעל, מחלקה ותפקיד בשורה אחת, נשמר, בכרטיס ובחיפוש (IMP-289)']= not bad
        await b.close()
    # T64 (IMP-290): מזהים – אין מזהה ברשימת BYLABEL במקום הטקסט; כל כפתור ושדה גלוי בלשונית אנשי קשר (שורה עליונה, חיפוש, טופס חדש, עריכה עם טלפון נוסף) עם מזהה; הרכיבים החדשים עם המזהה שלהם
    async with async_playwright() as p:
        import re as _re
        b=await p.chromium.launch(); r={}
        m=_re.search(r"const BYLABEL=\[(.*?)\n\];",H,_re.S)
        wrong=_re.findall(r"\['[^']*','([A-Z]+-\d+)'",m.group(1)) if m else ['?']
        if wrong: print('T64 מזהים ב-BYLABEL במקום טקסט:',wrong)
        r['BYLABEL – טקסט ואז מזהה']=not wrong
        miss="()=>[...document.querySelectorAll('#view button,#view input,#view select,#view textarea')].filter(x=>x.offsetParent&&x.type!=='hidden'&&!x.dataset.cid).map(x=>x.id||x.className||x.textContent.trim().slice(0,20))"
        cid="(s)=>{const e=document.querySelector(s);return e?e.dataset.cid||'':null}"
        pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר')
        a=await pg.evaluate(miss); r['שורה עליונה']=not a
        r['CNT-51']=await pg.evaluate(cid,'#c-search')=='CNT-51'
        await pg.fill('#c-search','משה'); await pg.wait_for_timeout(200)
        b1=await pg.evaluate(miss); r['חיפוש עם טקסט']=not b1
        r['CNT-54']=await pg.evaluate(cid,'.csearch .csclr')=='CNT-54'
        await pg.click('.csearch .csclr'); await pg.wait_for_timeout(150)
        await cnew(pg); await pg.wait_for_timeout(300)
        c1=await pg.evaluate(miss); r['טופס חדש']=not c1
        r['CNT-53']=await pg.evaluate(cid,'#c-dept')=='CNT-53'
        await pg.click('.cform .cf-cancel'); await pg.wait_for_timeout(200)
        await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(200)
        await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
        await pg.click('.cform .xadd.xphone-add'); await pg.wait_for_timeout(150)
        d1=await pg.evaluate(miss); r['עריכה']=not d1
        r['CNT-52 ל-🗑️ הראשון, CNT-31 לנוסף']=await pg.evaluate(cid,'.cform .xdel-main')=='CNT-52' and await pg.evaluate(cid,'.cform .xdel:not(.xdel-main)')=='CNT-31'
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T64 נכשל:',bad,a,b1,c1,d1)
        res['T64 מזהים: כל כפתור ושדה בלשונית אנשי קשר עם מזהה משלו (IMP-290)']= not bad
        await b.close()
    # T65 (IMP-292): מזהים בכל הכלי – כל כפתור, שדה וקישור גלוי עם מזהה: המסך הראשון, כל הלשוניות, כל לשונית בכרטיס, חלון המשימה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        MISS="()=>[...document.querySelectorAll('button,input,select,textarea,a[href]')].filter(x=>x.offsetParent&&x.type!=='hidden'&&!x.dataset.cid).map(x=>(x.id?'#'+x.id:'')+'.'+String(x.className).replace(/ /g,'.')+' «'+(x.textContent||x.placeholder||'').trim().slice(0,25)+'»')"
        pg,eq=await page(b,H,w=1400); miss={}
        miss['המסך הראשון']=await pg.evaluate(MISS)
        for t in ['להיום','למיון','כל הפתוחות','הסתיימו','אנשי קשר']:
            await tab(pg,t); miss[t]=await pg.evaluate(MISS)
        await tab(pg,'כל הפתוחות'); await peek(pg); miss['חלון הכרטיס']=await pg.evaluate(MISS)
        for cls in ['fa','fc','fl','fr','ff']:
            bs=await pg.query_selector_all(f'{C} .foldbtn.{cls}')
            if bs: await bs[0].click(); await pg.wait_for_timeout(300); miss['כרטיס '+cls]=await pg.evaluate(MISS)
        await pg.locator(C+' .bopen').click(); await pg.wait_for_timeout(500)
        miss['חלון המשימה']=await pg.evaluate(MISS)
        for k,v in miss.items():
            r[k]=not v
            if v: print('T65 בלי מזהה ('+k+'):',sorted(set(v))[:10])
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T65 נכשל:',bad)
        res['T65 מזהים בכל הכלי: כל כפתור, שדה וקישור גלוי עם מזהה (IMP-292)']= not bad
        await b.close()
    # T66 (IMP-293): מזהה כפול – אין מזהה אחד לשני רכיבים שונים (מותר רק לאותו רכיב במקומות שונים: אותו שם, בתוספת "(...)" שונה), וכל רכיב עם המזהה שלו בדף
    async with async_playwright() as p:
        import re as _re
        from collections import defaultdict as _dd
        b=await p.chromium.launch(); r={}
        c=_re.search(r"const CIDS=\[(.*?)\n\];",H,_re.S); bl=_re.search(r"const BYLABEL=\[(.*?)\n\];",H,_re.S)
        d=_dd(set)
        if c:
            for m in _re.finditer(r"\['((?:[^'\\]|\\.)*)','([A-Z]+-\d+)','((?:[^'\\]|\\.)*)'",c.group(1)): d[m.group(2)].add(m.group(3))
        if bl:
            for m in _re.finditer(r"\['((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)','([A-Z]+-\d+)','((?:[^'\\]|\\.)*)'",bl.group(1)): d[m.group(3)].add(m.group(4))
        base=lambda x:_re.sub(r"\s*\([^()]*\)\s*$","",x).strip()
        dup={k:v for k,v in d.items() if len({base(x) for x in v})>1}
        if dup: print('T66 מזהה לשני רכיבים שונים:',dup)
        r['נמצאו מזהים']=len(d)>250
        r['אין מזהה כפול']=not dup
        pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר'); await csel(pg,'c1')
        r['CNT-55 לסימון "עבורו אני מטפל"']=await pg.evaluate("()=>{const e=document.querySelector('.ccard .ckind');return !!e&&e.dataset.cid==='CNT-55'}")
        r['CNT-38 לשורת החברה']=await pg.evaluate("()=>[...document.querySelectorAll('.ccard .csub')].every(e=>e.dataset.cid==='CNT-38')")
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T66 נכשל:',bad)
        res['T66 מזהה כפול: אין מזהה אחד לשני רכיבים שונים (IMP-293)']= not bad
        await b.close()
    # T67 (IMP-294): רישום הגרסה תואם – APP_VERSION, כרטיס העבודה, CHANGED / CHANGED_S, שורת IMP- ביומן, "המזהים הגבוהים" לכל סוג מזהה
    if True:
        import re as _re
        r={}
        v=_re.search(r"const APP_VERSION=(\d+);",H); v=int(v.group(1)) if v else -1
        ch=_re.search(r"const CHANGED=\{(\d+):",H); cs=_re.search(r"const CHANGED_S=\{(\d+):'S-(\d+)'\}",H)
        r['CHANGED של הגרסה הזו']=bool(ch) and int(ch.group(1))==v
        r['CHANGED_S של הגרסה הזו']=bool(cs) and int(cs.group(1))==v
        imp=int(cs.group(2)) if cs else -1
        r['שורת IMP- ביומן עם מספר הגרסה']=bool(_re.search(r"\| IMP-%d \|[^\n]*גרסה %d"%(imp,v),H))
        r['IMP- הגבוה ביומן = של הגרסה']=max(int(x) for x in _re.findall(r"\| IMP-(\d+) \|",H))==imp
        r['הגרסה בכרטיס העבודה']=bool(_re.search(r"הקובץ הזה: גרסה %d \(APP_VERSION\)"%v,H))
        hi=_re.search(r"המזהים הגבוהים שכבר ניתנו: ([^\n]*)\.",H)
        lst=dict((a,int(b)) for a,b in _re.findall(r"([A-Z]+)-(\d+)",hi.group(1))) if hi else {}
        c=_re.search(r"const CIDS=\[(.*?)\n\];",H,_re.S); bl=_re.search(r"const BYLABEL=\[(.*?)\n\];",H,_re.S)
        used={}
        for a,b in _re.findall(r"'([A-Z]{3})-(\d+)'",(c.group(1) if c else '')+(bl.group(1) if bl else '')): used[a]=max(used.get(a,0),int(b))
        bad_hi={k:(used[k],lst.get(k)) for k in used if lst.get(k)!=used[k]}
        if bad_hi: print('T67 המזהים הגבוהים (בפועל, כתוב):',bad_hi)
        r['המזהים הגבוהים']=bool(used) and not bad_hi and lst.get('IMP')==imp
        bad=[k for k,x in r.items() if not x]
        if bad: print('T67 נכשל:',bad)
        res['T67 רישום הגרסה: מספר הגרסה, היומן והמזהים הגבוהים תואמים (IMP-294)']= not bad
    # T68 (IMP-295): טלפון (390) – שום דבר לא יוצא מהמסך ואין גלילה הצידה: המסך הראשון, כל הלשוניות, טופס איש קשר, כל לשונית בכרטיס, חלון המשימה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        OV="()=>{const W=document.documentElement.clientWidth;const o=[...document.querySelectorAll('body *')].filter(e=>{if(!e.offsetParent&&getComputedStyle(e).position!=='fixed')return false;const q=e.getBoundingClientRect();if(q.width===0||q.height===0)return false;let x=e.parentElement;while(x&&x!==document.body){if(/(auto|scroll|hidden|clip)/.test(getComputedStyle(x).overflowX))return false;x=x.parentElement}return q.right>W+1||q.left<-1});return {ok:document.documentElement.scrollWidth<=W+1&&!o.length,els:o.slice(0,5).map(e=>e.tagName+'.'+String(e.className).slice(0,40))}}"
        clk="(t)=>{const b=[...document.querySelectorAll('#tabs button')].find(x=>x.textContent.includes(t));b&&b.click()}"
        pg,eq=await page(b,H,w=390); out={}
        out['המסך הראשון']=await pg.evaluate(OV)
        for t in ['להיום','למיון','כל הפתוחות','הסתיימו','אנשי קשר']:
            await pg.evaluate(clk,t); await pg.wait_for_timeout(300); out[t]=await pg.evaluate(OV)
        await cnew(pg); await pg.wait_for_timeout(300); out['טופס איש קשר']=await pg.evaluate(OV)
        await pg.evaluate(clk,'כל הפתוחות'); await pg.wait_for_timeout(300); await peek(pg); out['חלון הכרטיס']=await pg.evaluate(OV)
        for cls in ['fa','fc','fl','fr','ff']:
            bs=await pg.query_selector_all(f'{C} .foldbtn.{cls}')
            if bs: await bs[0].scroll_into_view_if_needed(); await bs[0].click(); await pg.wait_for_timeout(300); out['כרטיס '+cls]=await pg.evaluate(OV)
        await pg.locator(C+' .bopen').click(); await pg.wait_for_timeout(500); out['חלון המשימה']=await pg.evaluate(OV)
        for k,v in out.items():
            r[k]=v['ok']
            if not v['ok']: print('T68 יוצא מהמסך ('+k+'):',v['els'])
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T68 נכשל:',bad)
        res['T68 טלפון (390): שום דבר לא יוצא מהמסך, בכל הלשוניות, הכרטיסים והחלון (IMP-295)']= not bad
        await b.close()
    # T69 (IMP-296, בדיקת רוחב א): מעבר על כל הכלי, במחשב (1800) ובטלפון (390) – כל לשונית, כל לשונית בכל כרטיס, כל תפריט "＋ הוסף", חלון המשימה וכל לשונית בו, טופס איש קשר ועריכה – בלי שגיאה אחת
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); cons=[]
            pg.on('console',lambda m: cons.append(m.text) if m.type=='error' else None)
            clk="(t)=>{const b=[...document.querySelectorAll('#tabs button')].find(x=>x.textContent.includes(t));b&&b.click()}"
            steps=0
            for t in ['להיום','למיון','הסתיימו','אנשי קשר','כל הפתוחות']:
                await pg.evaluate(clk,t); await pg.wait_for_timeout(250); steps+=1
            n=await pg.evaluate("()=>document.querySelectorAll('#view section.group li.item.cardrow.tile').length")
            for i in range(min(n,6)):
                await peek(pg,nth=i); steps+=1  # IMP-340: הלשוניות בחלון הכרטיס
                for cls in ['fa','fc','fl','fr','ff']:
                    ok=await pg.evaluate("([i,c])=>{const li=document.querySelector('#view .twin li.item.cardrow');const b=li&&li.querySelector('.foldbtn.'+c);if(!b)return false;b.click();return true}",[i,cls])
                    if ok:
                        await pg.wait_for_timeout(120); steps+=1
                        if await pg.evaluate("()=>{const a=document.querySelector('#view .addmenu-btn');if(!a)return false;a.click();return true}"):
                            await pg.wait_for_timeout(100); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(80); steps+=1
            await pg.evaluate("()=>document.querySelector('#view .twin li.item.cardrow .bopen').click()"); await pg.wait_for_timeout(500); steps+=1
            for cls in ['fa','fc','fl','fr','ff']:
                if await pg.evaluate("(c)=>{const b=document.querySelector('.twin .foldbtn.'+c);if(!b)return false;b.click();return true}",cls):
                    await pg.wait_for_timeout(150); steps+=1
            for t in ['הצג את העדכונים כטבלה','ערוך את כל העדכונים כטקסט']:
                if await pg.evaluate("(t)=>{const b=document.querySelector('button[title=\"'+t+'\"]');if(!b)return false;b.click();return true}",t):
                    await pg.wait_for_timeout(120); steps+=1
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            try:
                await pg.evaluate(clk,'אנשי קשר'); await pg.wait_for_timeout(250)
                await pg.fill('#c-search','כ',timeout=5000); await pg.wait_for_timeout(150); await pg.fill('#c-search','',timeout=5000); await pg.wait_for_timeout(150)
                await cnew(pg,timeout=5000); await pg.wait_for_timeout(250); await pg.click('.cform .cf-cancel',timeout=5000); await pg.wait_for_timeout(200)
                await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa',timeout=5000); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn',timeout=5000); await pg.wait_for_timeout(250)
                await pg.click('.cform .xadd.xphone-add',timeout=5000); await pg.wait_for_timeout(100); steps+=4
            except Exception as ex:
                eq.append('אנשי קשר: '+str(ex).splitlines()[0])
            await pg.evaluate(clk,'מה מחכה'); await pg.wait_for_timeout(300)
            if eq or cons: print('T69 שגיאות ב-'+str(w)+':',(eq+cons)[:5])
            r[f'{w}: בלי שגיאות']=not eq and not cons
            r[f'{w}: עבר על מספיק מקומות']=steps>=20
            await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T69 נכשל:',bad)
        res['T69 מעבר על כל הכלי (1800, 390): כל לשונית, כרטיס, תפריט, חלון וטופס – בלי שגיאה (IMP-296)']= not bad
        await b.close()
    # T70 (IMP-297, בדיקה 5): שדות קריאים – במסך רחב (1800) טופס איש קשר לא רחב מ-780 ואף שדה בו לא רחב מ-780; שם כל שדה בתוך השדה (תווית צפה) ולא חורג ממנו, גם ב-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        IN="()=>[...document.querySelectorAll('.cform label[for]')].filter(l=>l.offsetParent).map(l=>{const f=document.getElementById(l.htmlFor);if(!f)return l.htmlFor+': אין שדה';const a=l.getBoundingClientRect(),q=f.getBoundingClientRect();return (a.top>=q.top-1&&a.bottom<=q.bottom+1&&a.left>=q.left-1&&a.right<=q.right+1)?'':l.htmlFor}).filter(Boolean)"
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר')
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
            if w==1800:
                wd=await pg.evaluate("()=>[Math.round(document.querySelector('.cform').getBoundingClientRect().width),Math.max(...[...document.querySelectorAll('.cform input,.cform select,.cform textarea')].filter(x=>x.offsetParent).map(x=>x.getBoundingClientRect().width))]")
                r['1800: הטופס עד 780']=wd[0]<=782
                r['1800: אף שדה לא רחב מ-780']=wd[1]<=780
                if not (wd[0]<=782 and wd[1]<=780): print('T70 רוחב (טופס, שדה):',wd)
            out=await pg.evaluate(IN)
            if out: print('T70 שם שדה מחוץ לשדה ('+str(w)+'):',out)
            r[f'{w}: כל שם בתוך השדה שלו']=not out
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=1800); await tab(pg,'אנשי קשר'); await cnew(pg); await pg.wait_for_timeout(300)
        r['1800: גם טופס איש קשר חדש']=await pg.evaluate("()=>document.querySelector('.cform').getBoundingClientRect().width<=782")
        await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T70 נכשל:',bad)
        res['T70 שדות קריאים: טופס איש קשר עד 780, שם השדה בתוכו (IMP-297)']= not bad
        await b.close()
    # T71 (IMP-298): שחזור מגיבוי – רק מוסיף. משימה ואיש קשר שחסרים נוספים עם המזהה שלהם, משימה ששונתה לא נדרסת, מספר תפוס לא נוסף, המספר הגבוה רק עולה; קובץ לא נכון – הודעה; 1800 ו-390 בלי חריגה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w)
            has=await pg.evaluate("()=>!!document.getElementById('restore-btn')&&!!document.getElementById('restore-in')")
            r[f'{w}: יש כפתור שחזור']=has
            if not has: await pg.close(); continue
            await pg.evaluate("()=>{window.__dlOn=1}"); await pg.click('#more-btn'); await pg.wait_for_timeout(150)
            r[f'{w}: הכפתור ברשימת עוד']=await pg.is_visible('#restore-btn')
            await pg.click('#backup-btn'); await pg.wait_for_timeout(300)
            bk=json.loads(await pg.evaluate("()=>window.__dl[0].data"))
            t1=next(t for t in bk['tasks'] if t['id']=='t1'); t1['text']='טקסט ישן מהגיבוי'
            bk['tasks']+= [{'id':'tz','num':30,'text':'משימה שנמחקה','status':'open','contact_ids':['cz']},{'id':'tq','num':5,'text':'מספר תפוס','status':'open'}]
            bk['contacts'].append({'id':'cz','name':'איש קשר שנמחק'}); bk['meta']['last_num']=40
            await pg.evaluate("()=>{window.__w=[]}")
            await pg.set_input_files('#restore-in',files=[{'name':'b.json','mimeType':'application/json','buffer':json.dumps(bk).encode()}]); await pg.wait_for_timeout(300)
            txt=await pg.inner_text('#restbody')
            r[f'{w}: החלון מראה 1 משימה ו-1 איש קשר להוספה']='יתווספו 1 משימות' in txt and 'יתווספו 1 אנשי קשר' in txt
            r[f'{w}: מראה שונה ותפוס']='1 שונים מהגיבוי' in txt and '1 משימות לא יתווספו' in txt
            ov=await pg.evaluate("()=>{const B=document.querySelector('#restwin .logbox').getBoundingClientRect();return B.right<=innerWidth+1&&B.left>=-1&&[...document.querySelectorAll('#restwin .logbox *')].every(e=>{const q=e.getBoundingClientRect();return !q.width||(q.left>=B.left-1&&q.right<=B.right+1)})}")
            r[f'{w}: בלי חריגה']=ov
            await pg.screenshot(path=os.path.join(tempfile.gettempdir(),f't71_{w}.png'))
            r[f'{w}: לפני האישור לא נכתב כלום']=await pg.evaluate("()=>!(window.__w||[]).length")
            await pg.click('#rest-go'); await pg.wait_for_timeout(400)
            W=await pg.evaluate("()=>window.__w||[]")
            sets=[(x[1],x[2]) for x in W if x[0]=='set']
            r[f'{w}: נוספו בדיוק המשימה ואיש הקשר (ומספר)']=sorted(sets)==sorted([('tasks','tz'),('contacts','cz'),('meta','numbers')])
            r[f'{w}: בלי עדכון ובלי דריסה']=not any(x[0]!='set' for x in W)
            r[f'{w}: המספר הגבוה עלה ל-40']=any(x[1]=='meta' and x[3].get('last_num')==40 for x in W)
            r[f'{w}: החלון נסגר']=await pg.evaluate("()=>document.getElementById('restwin').hidden")
            await tab(pg,'כל הפתוחות'); r[f'{w}: המשימה מופיעה בכלי']=await pg.evaluate("()=>document.body.innerText.includes('משימה שנמחקה')")
            await pg.set_input_files('#restore-in',files=[{'name':'x.json','mimeType':'application/json','buffer':b'{"a":1}'}]); await pg.wait_for_timeout(200)
            r[f'{w}: קובץ לא נכון – הודעה, בלי כפתור הוספה']='אינו קובץ גיבוי' in await pg.inner_text('#restbody') and not await pg.is_visible('#rest-go')
            await pg.click('#rest-no')
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T71 נכשל:',bad)
        res['T71 שחזור מגיבוי: רק מוסיף, לא דורס, מספר תפוס לא נוסף (IMP-298)']= not bad
        await b.close()
    # T72 (IMP-299): גיבוי יומי אוטומטי לדרייב – בלי גיבוי היום: נשמר קובץ אחד בתיקייה, נכתב meta/backup, "גיבוי אחרון: היום"; עם גיבוי של היום – לא נשמר; כשל – הודעה בפס ובלי כתיבה; 1800 ו-390
    async def pmc(b,w,init):
        pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(init)
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(2500); return pg,errs
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        OK="window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}};"
        for w in (1800,390):
            pg,eq=await pmc(b,w,OK+"window.__bk=new Date(Date.now()-3*864e5).toISOString()")
            c=await pg.evaluate("()=>window.__calls||[]")
            dc=[x for x in c if x[0]=='Google Drive' and x[2].get('parentId')=='1UpXhL4i94JdqynzxEN5D38GhAvtezXEx']  # IMP-327: בלי העתקי הקבצים המצורפים
            r[f'{w}: נשמר קובץ אחד בדרייב']=len(dc)==1 and dc[0][1]=='create_file' and dc[0][2].get('parentId')=='1UpXhL4i94JdqynzxEN5D38GhAvtezXEx' and json.loads(dc[0][2].get('textContent','{}')).get('kind')=='CRM backup'
            r[f'{w}: נכתב meta/backup']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='backup'&&x[3].via==='drive')")
            lb=await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e?[e.textContent,e.classList.contains('late'),e.getBoundingClientRect().right<=innerWidth+1]:null}")
            r[f'{w}: גיבוי אחרון: היום, לא אדום, בתוך המסך']=bool(lb) and 'היום' in lb[0] and not lb[1] and lb[2]
            r[f'{w}: בלי פס תזכורת']=not await pg.evaluate("()=>!!document.querySelector('#brief .bkbar')")
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        pg,_=await pmc(b,1400,OK+"window.__bk=new Date().toISOString()")
        r['גיבוי של היום – לא נשמר שוב']=not any(x[0]=='Google Drive' for x in await pg.evaluate("()=>window.__calls||[]")); await pg.close()
        pg,_=await pmc(b,1400,"window.__mcp={callTool:async()=>{throw {code:'not_granted'}}};window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        bar=await pg.evaluate("()=>{const e=document.querySelector('#brief .bkbar');return e?e.textContent:''}")
        r['כשל – הודעה בפס']='הגיבוי האוטומטי לדרייב לא הצליח' in bar
        r['כשל – לא נכתב meta/backup']=not await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='backup')")
        r['כשל – גיבוי אחרון אדום']=await pg.evaluate("()=>{const e=document.getElementById('last-backup');return !!e&&e.classList.contains('late')&&e.textContent.includes('לפני 3 ימים')}")
        await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T72 נכשל:',bad)
        res['T72 גיבוי יומי אוטומטי לדרייב, "גיבוי אחרון" במסך הראשון (IMP-299)']= not bad
    # T96 (IMP-327): אחרי הגיבוי היומי – הקובץ המצורף (משימה #4 בנתוני הבדיקה) מועתק לתיקיית "קבצים מצורפים", ונרשם ב-meta/filebackup.
    # בלי גיבוי יומי (כבר נעשה היום) – אין העתקה. כשל בקריאת הקובץ – לא נרשם כמועתק.
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        import base64 as _b64
        async def pm2(init,blob=True):
            pg=await b.new_page(viewport={'width':1400,'height':900}); await pg.add_init_script(init)
            async def rt(q):
                u=q.request.url
                if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                elif '/_blob/' in u and blob: await q.fulfill(body=b'%PDF-test',content_type='application/pdf')
                else: await q.abort()
            await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(3000); return pg
        OK2="window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}};"
        pg=await pm2(OK2+"window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        c=[x for x in await pg.evaluate("()=>window.__calls||[]") if x[0]=='Google Drive' and x[2].get('parentId')=='1XUxcdVAuQi2jxStgcZ6Mx231ArOkVKKC']
        r['הקובץ הועתק פעם אחת לתיקיית הקבצים']=len(c)==1 and c[0][1]=='create_file'
        r['שם: #4 – חשבונית.pdf, תוכן נכון']=bool(c) and c[0][2].get('title')=='#4 – חשבונית.pdf' and c[0][2].get('base64Content')==_b64.b64encode(b'%PDF-test').decode() and c[0][2].get('contentMimeType')=='application/pdf'
        r['נרשם ב-meta/filebackup']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='filebackup'&&x[3].files&&x[3].files['asfile000000000000000000000001']&&x[3].files['asfile000000000000000000000001'].st==='ok'&&x[3].files['asfile000000000000000000000001'].num===4)")
        await pg.close()
        pg=await pm2(OK2+"window.__bk=new Date().toISOString()")
        r['גיבוי של היום כבר נעשה – אין העתקה']=not any(x[0]=='Google Drive' for x in await pg.evaluate("()=>window.__calls||[]")); await pg.close()
        pg=await pm2(OK2+"window.__bk=new Date(Date.now()-3*864e5).toISOString()",blob=False)
        r['קריאת הקובץ נכשלה – נרשם missing ולא ok, ובלי העתקה']=await pg.evaluate("()=>{const w=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='filebackup'); const f=w.length&&w[w.length-1][3].files&&w[w.length-1][3].files['asfile000000000000000000000001']; return !!f&&f.st==='missing'}") and not any(x[0]=='Google Drive' and x[2].get('parentId')=='1XUxcdVAuQi2jxStgcZ6Mx231ArOkVKKC' for x in await pg.evaluate("()=>window.__calls||[]")); await pg.close()
        pg=await pm2("window.__mcp={callTool:async(s,t,a)=>{(window.__calls=window.__calls||[]).push([s,t,a]); if(a&&a.base64Content) throw {code:'too_large'}; return {}}};window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        r['העלאה נכשלה – נרשם fail עם הסיבה']=await pg.evaluate("()=>{const w=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='filebackup'); const f=w.length&&w[w.length-1][3].files&&w[w.length-1][3].files['asfile000000000000000000000001']; return !!f&&f.st==='fail'&&f.err==='too_large'}"); await pg.close()
        pg=await pm2("window.__mcp={callTool:async(s,t,a)=>{(window.__calls=window.__calls||[]).push([s,t,a]); return a&&a.base64Content?{content:[{type:'text',text:JSON.stringify({id:'drv123'})}]}:{}}};window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        r['נשמר מזהה העותק בדרייב']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='filebackup'&&x[3].files&&x[3].files['asfile000000000000000000000001']&&x[3].files['asfile000000000000000000000001'].drive==='drv123')"); await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T96 נכשל:',bad)
        res['T96 גיבוי תוכן הקבצים המצורפים לדרייב (IMP-327)']= not bad
    # T107 (IMP-341): קובץ מצורף מעל 3 מגה – לא נשלח לדרייב, נרשם big ב-meta/filebackup, ובשורת הגיבוי במסך הראשון כתוב שיש קובץ גדול שלא בגיבוי
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg=await b.new_page(viewport={'width':1400,'height':900})
        await pg.add_init_script("window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}};window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        BIG=b'%PDF-'+b'0'*(3*1024*1024+10)
        async def rt(q):
            u=q.request.url
            if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
            elif '/_blob/' in u: await q.fulfill(body=BIG,content_type='application/pdf')
            else: await q.abort()
        await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(3500)
        c=[x for x in await pg.evaluate("()=>window.__calls||[]") if x[0]=='Google Drive' and x[2].get('parentId')=='1XUxcdVAuQi2jxStgcZ6Mx231ArOkVKKC']
        r['קובץ גדול לא נשלח לתיקיית הקבצים']=len(c)==0
        r['נרשם big ב-meta/filebackup']=await pg.evaluate("()=>{const w=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='filebackup'); const f=w.length&&w[w.length-1][3].files&&w[w.length-1][3].files['asfile000000000000000000000001']; return !!f&&f.st==='big'&&f.size>3*1024*1024}")
        r['הגיבוי היומי עצמו נשמר']=any(x[0]=='Google Drive' and x[2].get('parentId')=='1UpXhL4i94JdqynzxEN5D38GhAvtezXEx' for x in await pg.evaluate("()=>window.__calls||[]"))
        r['בשורת הגיבוי: קובץ גדול אחד לא בגיבוי']='קובץ גדול אחד לא בגיבוי' in (await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e&&!e.hidden?e.textContent:''}"))
        await pg.close()
        pg,e7=await page(b,H); r['בלי קובץ גדול – אין הערה בשורת הגיבוי']='לא בגיבוי' not in (await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e?e.textContent:''}")); await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T107 נכשל:',bad)
        res['T107 קובץ מצורף גדול מדי – לא נשלח, ובשורת הגיבוי כתוב שהוא לא בגיבוי (IMP-341)']= not bad
    # T97 (IMP-330): "בטל" כשהשמירה נכשלת – המסך חוזר למצב שלפני "בטל" (הקישור שנמחק לא חוזר), והודעה. בלי כשל – הקישור חוזר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for fail in (True,False):
            pg=await b.new_page(viewport={'width':1400,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
            await pg.goto('https://t.test/app'); await pg.wait_for_timeout(500); await tab(pg,'כל הפתוחות'); await peek(pg)
            await pg.locator(C+' .foldbtn.fl').first.click(); await pg.wait_for_timeout(200)
            n0=await pg.locator(C+' .lkbox .lnk').count()
            await pg.locator(C+' .lkbox .lkdel').first.click(); await pg.wait_for_timeout(300)
            if fail: await pg.evaluate("()=>{window.__failSet=(n)=>n==='tasks'; window.__failUpd=(n)=>n==='tasks'}")  # IMP-345: "בטל" של פריט קיים שומר ב-update
            await pg.click('#toast-undo'); await pg.wait_for_timeout(400)
            if not await pg.locator(C+' .lkbox').count():
                await pg.locator(C+' .foldbtn.fl').first.click(); await pg.wait_for_timeout(200)
            n2=await pg.locator(C+' .lkbox .lnk').count()
            ban=await pg.evaluate("()=>{const e=document.getElementById('banner');return e.hidden?'':e.textContent}")
            if fail:
                r['כשל: הקישור לא חוזר למסך']=n0>0 and n2==n0-1
                r['כשל: הודעה "השחזור לא נשמר"']='השחזור לא נשמר' in ban
            else:
                r['הצלחה: הקישור חוזר']=n0>0 and n2==n0
            r[('כשל' if fail else 'הצלחה')+': בלי שגיאות']=not errs; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T97 נכשל:',bad)
        res['T97 "בטל" בכשל שמירה – המסך חוזר למצב הקודם (IMP-330)']= not bad
        await b.close()
    # T98 (IMP-331): כרטיס איש קשר – שורת האתר היא הקישור (CNT-64), נפתחת בלשונית חדשה; אין כפתור "פתח אתר"; "העתק" נשאר. 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        H2=H.replace("{id:'c3',name:'גזברות העירייה',phone:'02-0000003'}","{id:'c3',name:'גזברות העירייה',phone:'02-0000003',site:'https://t.test/site',site_title:'מעקב'}",1)
        r['נתוני הבדיקה עם אתר']=H2!=H
        for w in (1800,390):
            pg,eq=await page(b,H2,w=w); await tab(pg,'אנשי קשר'); await csel(pg,'c3')
            v=await pg.evaluate("""()=>{const k=document.getElementById('ccard-c3');if(!k)return null;const a=k.querySelector('.cfield a.csite');const row=a&&a.closest('.cfield');
              return {a:!!a,href:a?a.getAttribute('href'):'',tgt:a?a.target:'',cid:a?a.dataset.cid||'':'',vis:!!a&&a.getBoundingClientRect().width>0,
                open:[...document.querySelectorAll('#view a,#view button')].some(x=>x.textContent.trim()==='פתח אתר'),copy:!!row&&[...row.querySelectorAll('button')].some(x=>x.textContent.includes('העתק'))}}""")
            r[f'{w}: שורת האתר היא קישור']=bool(v) and v['a'] and v['vis'] and v['href']=='https://t.test/site'
            r[f'{w}: נפתח בלשונית חדשה']=bool(v) and v['tgt']=='_blank'
            r[f'{w}: מזהה CNT-64']=bool(v) and v['cid']=='CNT-64'
            r[f'{w}: אין כפתור "פתח אתר"']=bool(v) and not v['open']
            r[f'{w}: "העתק" נשאר']=bool(v) and v['copy']
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T98 נכשל:',bad)
        res['T98 שורת האתר בכרטיס איש קשר היא הקישור, בלי "פתח אתר" (IMP-331)']= not bad
        await b.close()
    # T101 (IMP-334): אזהרת סיסמה (EDT-90) בחלון העריכה – מופיעה כשבפרטים כתוב משהו שנראה כמו סיסמה, נעלמת כשמוחקים, לא מופיעה על מספר מעקב. 1400 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1400,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            await edit(pg,'#task-t1',0); await pg.wait_for_timeout(400)
            vis=lambda: pg.evaluate("()=>{const x=document.querySelector('.twin .swarn');return !!x&&!x.hidden&&x.getBoundingClientRect().height>0}")
            r[f'{w}: אין אזהרה בפתיחה']=not await vis()
            await pg.fill('.twin #edit-details','סיסמה לאתר: Test9pass'); await pg.wait_for_timeout(100)
            r[f'{w}: אזהרה על סיסמה']=await vis()
            await pg.fill('.twin #edit-details','מספר מעקב RR123456789IL'); await pg.wait_for_timeout(100)
            r[f'{w}: בלי אזהרה על מספר מעקב']=not await vis()
            await pg.fill('.twin #note-add','הקוד החדש ab12#cd'); await pg.wait_for_timeout(100)
            r[f'{w}: אזהרה גם בעדכון חדש']=await vis()
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T101 נכשל:',bad)
        res['T101 אזהרה כשכותבים משהו שנראה כמו סיסמה בחלון העריכה (IMP-334)']= not bad
    # T99 (IMP-339, החליף את IMP-332): אנשי קשר – רשימה מימין ופרטים משמאל (1800); לחיצה על שורה מחליפה את הפרטים; בטלפון (390) – רשימה, ולחיצה פותחת מגירה על כל המסך עם X
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        G="""()=>{const R=e=>{if(!e)return null;const x=e.getBoundingClientRect();return [x.left,x.top,x.right,x.bottom]};
          const p=document.querySelector('#view .cpane'),k=p&&p.querySelector('.ccard');
          return {rows:document.querySelectorAll('#view .crow').length,cur:[...document.querySelectorAll('#view .crow[aria-current=true]')].map(e=>e.id),
            list:R(document.querySelector('#view .clistc')),pane:R(p),card:k?k.id:null,pvis:!!p&&getComputedStyle(p).display!=='none'&&R(p)[2]-R(p)[0]>0,
            pfix:!!p&&getComputedStyle(p).position==='fixed',x:!!p&&!!p.querySelector(':scope>.xclose')&&getComputedStyle(p.querySelector(':scope>.xclose')).display!=='none',
            sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}}"""
        pg,eq=await page(b,H,w=1800); await tab(pg,'אנשי קשר'); v=await pg.evaluate(G)
        r['1800: שורה לכל איש קשר']=v['rows']==3
        r['1800: הרשימה מימין, הפרטים משמאל, באותו גובה']=bool(v['list'] and v['pane']) and v['list'][0]>=v['pane'][2]-1 and abs(v['list'][1]-v['pane'][1])<4
        r['1800: הרשימה צרה (עד 400)']=bool(v['list']) and v['list'][2]-v['list'][0]<=400
        r['1800: לפני בחירה – אזור הפרטים ריק, בלי כרטיס ובלי שורה מסומנת (ה6, היזם 17/12: "כרטיס איש קשר פתוח בלי שלחצו עליו"; היה: הראשון מוצג)']=v['pvis'] and not v['cur'] and v['card'] is None
        await pg.click('#crow-c2'); await pg.wait_for_timeout(250); v=await pg.evaluate(G)
        r['1800: לחיצה על שורה מחליפה את הפרטים']=v['card']=='ccard-c2' and v['cur']==['crow-c2']
        r['1800: בלי X ובלי מגירה במחשב']=not v['x'] and not v['pfix']
        r['1800: בלי גלילה הצידה']=v['sw']<=v['cw']
        r['1800: בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=390); await tab(pg,'אנשי קשר'); v=await pg.evaluate(G)
        r['390: רק הרשימה']=v['rows']==3 and not v['pvis']
        await pg.click('#crow-c2'); await pg.wait_for_timeout(250); v=await pg.evaluate(G)
        r['390: לחיצה פותחת מגירה על כל המסך עם X']=v['pvis'] and v['pfix'] and v['x'] and v['card']=='ccard-c2' and bool(v['pane']) and v['pane'][2]-v['pane'][0]>=min(v['sw'],v['cw'])-1
        await pg.click('#view .cpane>.xclose'); await pg.wait_for_timeout(250); v=await pg.evaluate(G)
        r['390: X סוגר וחוזרים לרשימה']=not v['pvis'] and v['rows']==3
        r['390: בלי גלילה הצידה']=v['sw']<=v['cw']
        r['390: בלי שגיאות']=not eq
        if not all(r.values()): print('T99',v)
        await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T99 נכשל:',bad)
        res['T99 אנשי קשר: רשימה מימין ופרטים בצד, בטלפון מגירה (IMP-339)']= not bad
        await b.close()
    # T100 (IMP-333): כרטיס איש קשר – "פעולות" ו"משימות" לשוניות באותה שורה; התוכן נפתח מתחתיהן ברוחב שתיהן; "הוסף" לא מכסה את הלשוניות; בלי X (IMP-350); 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        G="""(k)=>{const c=document.getElementById('ccard-c2');if(!c)return null;const R=e=>{if(!e)return null;const x=e.getBoundingClientRect();return [x.left,x.top,x.right,x.bottom]};
          const q=s=>c.querySelector(s);return {fa:R(q('.foldbtn.fa')),ft:R(q('.foldbtn.ft')),fold:R(q('.cfold')),acts:R(q('.cfold .acts')),side:R(q('.cfold .cside')),x:R(q('.cfold .xclose')),add:R(q('.cfold .addmenu')),
            sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}}"""
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר'); await csel(pg,'c2'); v=await pg.evaluate(G)
            ok=bool(v and v['fa'] and v['ft'])
            r[f'{w}: שתי הלשוניות באותה שורה']=ok and abs(v['fa'][1]-v['ft'][1])<2 and (v['fa'][2]<=v['ft'][0]+1 or v['ft'][2]<=v['fa'][0]+1)
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(200); v=await pg.evaluate(G)
            r[f'{w}: "פעולות" נפתח מתחת ללשוניות']=bool(v and v['acts']) and v['acts'][1]>=max(v['fa'][3],v['ft'][3])-1
            r[f'{w}: התוכן ברוחב שתי הלשוניות']=bool(v and v['acts']) and (v['acts'][2]-v['acts'][0])>=(v['fold'][2]-v['fold'][0])-2
            r[f'{w}: בלי X בתוך הלשונית (IMP-350)']=bool(v) and not v['x']
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(200); v=await pg.evaluate(G)
            r[f'{w}: "משימות" נפתח מתחת ללשוניות']=bool(v and v['side']) and v['side'][1]>=max(v['fa'][3],v['ft'][3])-1 and not v['acts']
            r[f'{w}: "הוסף" מתחת ללשוניות']=bool(v and v['add']) and v['add'][1]>=max(v['fa'][3],v['ft'][3])-1
            r[f'{w}: בלי גלילה הצידה']=bool(v) and v['sw']<=v['cw']
            r[f'{w}: בלי שגיאות']=not eq
            if not all(r.values()): print('T100',w,v)
            await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T100 נכשל:',bad)
        res['T100 כרטיס איש קשר: "פעולות" ו"משימות" כלשוניות (IMP-333)']= not bad
        await b.close()
    # T102 (IMP-335): טלפון – השדה הצף בגלילה מציג רק את השדה; בכניסה לשדה "צור משימה" חוזר. במחשב הכפתור נשאר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        G="()=>{const c=document.getElementById('cmd'),a=c&&c.querySelector('.cmd-acts');return c?{fl:c.classList.contains('floating'),h:c.getBoundingClientRect().height,acts:a?a.getBoundingClientRect().height:-1}:null}"
        for w in (390,1800):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות'); await pg.evaluate("()=>{document.body.style.minHeight='4000px';window.scrollTo(0,1500)}"); await pg.wait_for_timeout(300)
            v=await pg.evaluate(G)
            r[f'{w}: השדה צף בגלילה']=bool(v and v['fl'])
            if w==390:
                r['390: צף – בלי "צור משימה"']=bool(v) and v['acts']==0
                r['390: צף – נמוך (עד 80)']=bool(v) and v['h']<=80
                await pg.focus('#capture'); await pg.wait_for_timeout(150); v=await pg.evaluate(G)
                r['390: בכניסה לשדה "צור משימה" חוזר']=bool(v) and v['acts']>0
            else:
                r['1800: צף – "צור משימה" נשאר']=bool(v) and v['acts']>0
            r[f'{w}: בלי שגיאות']=not eq
            if not all(r.values()): print('T102',w,v)
            await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T102 נכשל:',bad)
        res['T102 טלפון: השדה הצף בגלילה – רק השדה (IMP-335)']= not bad
        await b.close()
    # T103 (IMP-336): טלפון – שורת העדכון האחרון בכרטיס המשימה עד שתי שורות (לא נחתכת בשורה אחת); במחשב שורה אחת
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (390,1800):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            # 291: באריח אין יותר שורת עדכון אחרון; הכלל נבדק בחלון המשימה, שם השורה מופיעה
            tid=await pg.evaluate("()=>{const L=[...document.querySelectorAll('#view section.group li.item.cardrow.tile')].map(e=>e.id.slice(5));const t=window.__all('tasks').find(x=>L.includes(x.id)&&String(x.notes||'').trim());return t?t.id:null}")
            if tid: await peek(pg,tid)
            v=await pg.evaluate("()=>{const e=document.querySelector('#view .twin li.item.cardrow .blastl');if(!e)return null;const s=getComputedStyle(e);return {ws:s.whiteSpace,lc:s.webkitLineClamp||s.getPropertyValue('-webkit-line-clamp'),sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}}")
            if w==390:
                r['390: עד שתי שורות']=bool(v) and v['ws']=='normal' and str(v['lc'])=='2'
                r['390: בלי גלילה הצידה']=bool(v) and v['sw']<=v['cw']
            else:
                r['1800: שורה אחת כמו קודם']=bool(v) and v['ws']=='nowrap'
            r[f'{w}: בלי שגיאות']=not eq
            if not all(r.values()): print('T103',w,v)
            await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T103 נכשל:',bad)
        res['T103 טלפון: שורת העדכון בכרטיס המשימה עד שתי שורות (IMP-336)']= not bad
        await b.close()
    # T104 (IMP-337): שורת "גיבוי אחרון" מוסתרת כשפס הגיבוי האדום מוצג; גלויה כשאין פס (1800 ו-390)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="()=>{const e=document.getElementById('last-backup'),k=document.querySelector('#brief .bkbar');return [!!k,!!e&&!e.hidden&&e.getBoundingClientRect().height>0]}"
        for w in (1800,390):
            for d,bar in ((3,True),(0,False)):
                pg,eq=await pmc(b,w,"window.__mcp={callTool:async()=>{throw {code:'not_granted'}}};window.__bk=new Date(Date.now()-%d*864e5).toISOString()"%d)
                v=await pg.evaluate(Q)
                r[f'{w} {d} ימים: פס={bar}, שורה={not bar}']=v==[bar,not bar]
                r[f'{w} {d} ימים: בלי שגיאות']=not eq
                if v!=[bar,not bar]: print('T104',w,d,v)
                await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T104 נכשל:',bad)
        res['T104 שורת "גיבוי אחרון" מוסתרת כשפס הגיבוי מוצג (IMP-337)']= not bad
        await b.close()
    # T105 (IMP-338): פינות אחידות 12px – כרטיס משימה ברשימה, כרטיס איש קשר, כרטיס וריבוע במסך הראשון (1800 ו-390)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        RAD="(s)=>{const e=document.querySelector(s);return e?getComputedStyle(e).borderTopRightRadius:null}"
        for w in (1800,390):
            pg,eq=await page(b,H,w=w)
            v={'bcard':await pg.evaluate(RAD,'#brief .bcard'),'btile':await pg.evaluate(RAD,'#brief .btile')}
            await tab(pg,'כל הפתוחות'); v['task']=await pg.evaluate(RAD,'#view li.item.cardrow')
            await tab(pg,'אנשי קשר'); await csel(pg,'c2'); v['contact']=await pg.evaluate(RAD,'#view .cpane>.ccard')
            for k,x in v.items(): r[f'{w}: {k} 12px']=x=='12px'
            r[f'{w}: בלי שגיאות']=not eq
            if not all(r.values()): print('T105',w,v)
            await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T105 נכשל:',bad)
        res['T105 פינות אחידות 12px בכל הכרטיסים (IMP-338)']= not bad
        await b.close()
    # T106 (IMP-340): משימות ברשימה – אריחים: המועד גלוי, בלי לשוניות; לחיצה פותחת חלון עם הכרטיס המלא והאריח לא גדל; ✕ / Escape / לחיצה בחוץ סוגרים; "פתיחה ←" – עריכה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            T="()=>{const L=[...document.querySelectorAll('#view section.group li.item.cardrow')];return {n:L.length,tile:L.every(li=>li.classList.contains('tile')),due:L.every(li=>{const d=li.querySelector('.tdue .btag');return !!d&&d.offsetParent&&d.textContent.trim().length>1}),tabs:document.querySelectorAll('#view section.group .tstrip').length,cols:getComputedStyle(L[0].parentElement).gridTemplateColumns.split(' ').length,sw:document.documentElement.scrollWidth<=innerWidth+1,first:L[0].getBoundingClientRect().height}}"
            v=await pg.evaluate(T)
            r[f'{w}: כל המשימות אריחים, עם מועד גלוי, בלי לשוניות']=v['n']>0 and v['tile'] and v['due'] and v['tabs']==0
            r[f'{w}: כמה בשורה']=v['cols']>=(4 if w==1800 else 2)
            r[f'{w}: בלי גלילה הצידה']=v['sw']
            await peek(pg)
            g=await pg.evaluate("()=>({win:!!document.querySelector('#view .twin.tpeek .twin-box li.item.cardrow:not(.tile):not(.editing)'),tabs:document.querySelectorAll('#view .twin .tstrip .ttab').length,ph:document.querySelectorAll('#view section.group li.twin-ph.tile').length,h:document.querySelector('#view section.group li.twin-ph').getBoundingClientRect().height})")
            r[f'{w}: חלון עם הכרטיס המלא (שש לשוניות)']=g['win'] and g['tabs']==6
            r[f'{w}: האריח נשאר במקומו ולא גדל']=g['ph']==1 and abs(g['h']-v['first'])<1
            await pg.locator('#view .twin .tw-x').click(); await pg.wait_for_timeout(300)
            r[f'{w}: ✕ סוגר']=await pg.locator('#view .twin').count()==0
            await peek(pg); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            r[f'{w}: Escape סוגר']=await pg.locator('#view .twin').count()==0
            if w==1800:
                await peek(pg); await pg.mouse.click(8,450); await pg.wait_for_timeout(300)
                r[f'{w}: לחיצה מחוץ לחלון סוגרת']=await pg.locator('#view .twin').count()==0
            await peek(pg); await pg.locator(C+' .bopen').click(); await pg.wait_for_timeout(400)
            r[f'{w}: "פתיחה ←" בחלון – עריכה']=await pg.locator('#view .twin li.item.editing').count()==1 and await pg.locator('#view .twin.tpeek').count()==0
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            r[f'{w}: אחרי העריכה – חזרה לרשימה, לא לחלון הכרטיס']=await pg.locator('#view .twin').count()==0
            await edit(pg,'#view section.group li.item.cardrow',0); await pg.wait_for_timeout(400)
            r[f'{w}: לחיצה על האריח ואז "פתיחה ←" בחלון – עריכה (291)']=await pg.locator('#view .twin li.item.editing').count()==1
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T106 נכשל:',bad)
        res['T106 משימות ברשימה – אריחים עם מועד; לחיצה פותחת חלון עם הכרטיס המלא, האריח לא גדל (IMP-340)']= not bad
        await b.close()
    # T108 (IMP-342, ביקורת GPT-004 ממצא 3): הורדה ידנית לא נחשבת גיבוי לדרייב. רשומה של היום בלי via (הורדה) – הגיבוי לדרייב רץ;
    # הורדה ידנית נרשמת via:'download' ושומרת את תאריך הדרייב הקודם; כשל בדרייב מוצג בפס גם כשהגיבוי האחרון מהיום; 1800 ו-390
    async def pbd(b,w,init):
        pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(init)
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(2500); return pg,errs
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        OK="window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}};"
        DR="()=>(window.__calls||[]).filter(x=>x[0]==='Google Drive'&&x[2].parentId==='1UpXhL4i94JdqynzxEN5D38GhAvtezXEx').length"
        for w in (1800,390):
            pg,eq=await pbd(b,w,OK+"window.__bk=new Date().toISOString();window.__bkVia=null")
            r[f'{w}: הורדה ידנית היום – הגיבוי לדרייב בכל זאת רץ']=await pg.evaluate(DR)==1
            r[f'{w}: נכתב via drive עם תאריך דרייב']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='backup'&&x[3].via==='drive'&&x[3].drive)")
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        pg,_=await pbd(b,1400,OK+"window.__bk=new Date().toISOString();window.__bkVia='routine'")
        r['גיבוי לילי לדרייב היום – לא נשמר שוב']=await pg.evaluate(DR)==0; await pg.close()
        old="new Date(Date.now()-3*864e5).toISOString()"
        pg,_=await pbd(b,1400,"window.__dlOn=true;window.__bk="+old)
        await pg.evaluate("()=>document.getElementById('backup-btn').click()"); await pg.wait_for_timeout(500)
        v=await pg.evaluate("()=>{const x=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='backup').at(-1);return x?x[3]:null}")
        r['הורדה ידנית – via download']=bool(v) and v.get('via')=='download' and bool(v.get('last'))
        r['הורדה ידנית – תאריך הדרייב הקודם נשמר']=bool(v) and bool(v.get('drive')) and v.get('drive')!=v.get('last')
        await pg.close()
        pg,_=await pbd(b,1400,"window.__mcp={callTool:async()=>{throw {code:'not_granted'}}};window.__bk=new Date().toISOString();window.__bkVia=null")
        bar=await pg.evaluate("()=>{const e=document.querySelector('#brief .bkbar');return e?e.textContent:''}")
        r['כשל בדרייב – פס מיד, גם עם הורדה מהיום']='הגיבוי האוטומטי לדרייב לא הצליח' in bar and 'עברו' not in bar
        await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T108 נכשל:',bad)
        res['T108 הורדה ידנית לא עוצרת את הגיבוי לדרייב, וכשל מוצג מיד (IMP-342)']= not bad
    # T109 (IMP-343): אנשי קשר ברשימה ארוכה – הפרטים נפתחים ליד השורה שנלחצה, לא בראש העמודה; הראשון – למעלה; בטלפון – המגירה על כל המסך
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        G="""()=>{const R=e=>{const x=e.getBoundingClientRect();return [x.top,x.bottom]};const p=document.querySelector('#view .cpane'),c=document.querySelector('#view .crow[aria-current=true]'),l=document.querySelector('#view .clistc');
          return p&&c&&l?{p:R(p),c:R(c),l:R(l),pos:getComputedStyle(p).position,id:c.id,card:(p.querySelector('.ccard')||{}).id}:null}"""
        pg,eq=await pbk(b,1800,"window.__nC=30"); await tab(pg,'אנשי קשר')
        last=await pg.evaluate("()=>{const a=[...document.querySelectorAll('#view .crow')];return a.length>20?a[a.length-1].id:null}")
        r['1800: רשימה ארוכה']=bool(last)
        if last:
            await pg.click('#'+last); await pg.wait_for_timeout(300); v=await pg.evaluate(G)
            ok=bool(v) and v['id']==last and v['card']=='ccard-'+last[5:] and v['p'][0]<=v['c'][0]+2 and v['p'][1]>=v['c'][1]-2
            if not ok: print('T109',v)
            r['1800: הפרטים ליד השורה האחרונה שנלחצה']=ok
            r['1800: הפרטים לא יורדים מתחת לרשימה']=bool(v) and v['p'][1]<=v['l'][1]+2
            first=await pg.evaluate("()=>document.querySelector('#view .crow').id")
            await pg.click('#'+first); await pg.wait_for_timeout(300); v=await pg.evaluate(G)
            r['1800: לראשון – הפרטים בראש העמודה']=bool(v) and v['id']==first and abs(v['p'][0]-v['l'][0])<4
        r['1800: בלי שגיאות']=not eq; await pg.close()
        pg,eq=await pbk(b,390,"window.__nC=30"); await tab(pg,'אנשי קשר')
        last=await pg.evaluate("()=>{const a=[...document.querySelectorAll('#view .crow')];return a.length?a[a.length-1].id:null}")
        if last: await pg.click('#'+last); await pg.wait_for_timeout(300)
        v=await pg.evaluate(G)
        r['390: מגירה על כל המסך מלמעלה']=bool(v) and v['pos']=='fixed' and abs(v['p'][0])<2
        r['390: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T109 נכשל:',bad)
        res['T109 אנשי קשר ברשימה ארוכה: הפרטים נפתחים ליד השורה שנלחצה (IMP-343)']= not bad
        await b.close()
    # T73 (IMP-300): טלפון = קידומת + מספר – מספר קיים מתפרק (050, 02), מספר מלא בלי קידומת מתפרק ביציאה מהשדה, נשמר כמחרוזת אחת ("054-1234567"), גם בטלפון נוסף ("*2323"); 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר')
            for cid,pf,num in (('c1','050','0000001'),('c3','02','0000003')):
                await csel(pg,f'{cid}'); await pg.click(f'#ccard-{cid} .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,f'{cid}'); await pg.click(f'#ccard-{cid} .edbtn'); await pg.wait_for_timeout(300)
                v=await pg.evaluate("()=>{const s=document.getElementById('c-phone-pfx'),i=document.getElementById('c-phone');return s&&i?[s.value,i.value]:null}")
                r[f'{w}: {cid} מתפרק ל-{pf}']=v==[pf,num]
                if v!=[pf,num]: print('T73',cid,v)
                await pg.click('.cf-cancel'); await pg.wait_for_timeout(200)
            await cnew(pg); await pg.wait_for_timeout(300)
            await pg.fill('#c-name','בדיקת קידומת'); await pg.fill('#c-phone','0541234567'); await pg.click('#c-name'); await pg.wait_for_timeout(100)
            v=await pg.evaluate("()=>{const s=document.getElementById('c-phone-pfx');return s?[s.value,document.getElementById('c-phone').value]:null}")
            r[f'{w}: מספר מלא מתפרק ביציאה']=v==['054','1234567']
            await pg.click('.cform .xphone-add'); await pg.wait_for_timeout(150)
            ok=await pg.evaluate("()=>{const s=document.querySelector('.cform .xrows .xrow .tpfx');if(!s)return false;if(![...s.options].some(o=>o.value==='*'))s.insertBefore(new Option('*','*'),s.lastChild);s.value='*';return true}")
            r[f'{w}: יש קידומת בטלפון נוסף']=ok
            if ok: await pg.fill('.cform .xrows .xrow .xval','2323')
            ov=await pg.evaluate("()=>[...document.querySelectorAll('.cform .tel')].every(t=>{const B=t.closest('.cform').getBoundingClientRect(),q=t.getBoundingClientRect();return q.left>=B.left-1&&q.right<=B.right+1})")
            r[f'{w}: הטלפון בתוך הטופס']=ov
            await pg.screenshot(path=os.path.join(tempfile.gettempdir(),f't73_{w}.png'))
            await pg.evaluate("()=>{window.__w=[]}"); await pg.click('.cf-save'); await pg.wait_for_timeout(300)
            d=await pg.evaluate("()=>{const x=(window.__w||[]).find(x=>x[0]==='set'&&x[1]==='contacts');return x?x[3]:null}")
            r[f'{w}: נשמר "054-1234567"']=bool(d) and d.get('phone')=='054-1234567'
            r[f'{w}: טלפון נוסף נשמר "*2323"']=bool(d) and [x.get('v') for x in d.get('phones',[])]==['*2323']
            if d and not (d.get('phone')=='054-1234567'): print('T73 נשמר:',d.get('phone'),d.get('phones'))
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T73 נכשל:',bad)
        res['T73 טלפון: קידומת ברשימה + מספר, נשמר כמחרוזת אחת (IMP-300)']= not bad
        await b.close()
    # T74 (IMP-301): "מילת זיהוי" הוסרה מהטופס, והשמירה לא נוגעת בשדה keys (מילים שנשמרו נשארות); גם איש קשר חדש – בלי keys
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר')
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
            r[f'{w}: אין שדה מילת זיהוי']=await pg.evaluate("()=>!document.getElementById('c-keys')&&!document.querySelector('.cform .kprev')&&!document.querySelector('.cform').textContent.includes('מילת זיהוי')")
            await pg.evaluate("()=>{window.__w=[]}"); await pg.click('.cf-save'); await pg.wait_for_timeout(300)
            u=await pg.evaluate("()=>{const x=(window.__w||[]).find(x=>x[1]==='contacts'&&x[2]==='c2');return x?Object.keys(x[3]):null}")
            r[f'{w}: שמירה בלי keys']=u is not None and 'keys' not in u and 'name' in u
            await cnew(pg); await pg.wait_for_timeout(300); await pg.fill('#c-name','חדש בלי מילה')
            await pg.evaluate("()=>{window.__w=[]}"); await pg.click('.cf-save'); await pg.wait_for_timeout(300)
            n=await pg.evaluate("()=>{const x=(window.__w||[]).find(x=>x[0]==='set'&&x[1]==='contacts');return x?Object.keys(x[3]):null}")
            r[f'{w}: איש קשר חדש בלי keys']=n is not None and 'keys' not in n
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T74 נכשל:',bad)
        res['T74 "מילת זיהוי" הוסרה, והשמירה לא נוגעת במילים שנשמרו (IMP-301)']= not bad
        await b.close()
    # T75 (IMP-302): שם פרטי + שם משפחה – חדש: שני שדות, נשמר name מלא + first_name/last_name; קיים: שדה אחד + "✂️ פצל", בלי שינוי עד "שמור"; אחרי פיצול נשמר; 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר')
            await cnew(pg); await pg.wait_for_timeout(300)
            r[f'{w}: חדש – שני שדות']=await pg.evaluate("()=>!!document.getElementById('c-last')&&!document.querySelector('.cform .c-split')")
            if await pg.evaluate("()=>!!document.getElementById('c-last')"):
                await pg.fill('#c-name','רחל'); await pg.fill('#c-last','לוינסון')
                await pg.evaluate("()=>{window.__w=[]}"); await pg.click('.cf-save'); await pg.wait_for_timeout(300)
                d=await pg.evaluate("()=>{const x=(window.__w||[]).find(x=>x[0]==='set'&&x[1]==='contacts');return x?x[3]:null}")
                r[f'{w}: חדש נשמר']=bool(d) and d.get('name')=='רחל לוינסון' and d.get('first_name')=='רחל' and d.get('last_name')=='לוינסון'
            await csel(pg,'c1'); await pg.click('#ccard-c1 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c1'); await pg.click('#ccard-c1 .edbtn'); await pg.wait_for_timeout(300)
            r[f'{w}: קיים – שדה אחד עם השם המלא וכפתור פיצול']=await pg.evaluate("()=>!document.getElementById('c-last')&&document.getElementById('c-name').value==='דוד לוי'&&!!document.querySelector('.cform .c-split')")
            r[f'{w}: בלי "null" בטופס']=await pg.evaluate("()=>!/null|undefined/.test(document.querySelector('.cform').innerText)")
            r[f'{w}: קיים – לא נכתב כלום לפני שמירה']=await pg.evaluate("()=>!(window.__w||[]).some(x=>x[2]==='c1')")
            if await pg.evaluate("()=>!!document.querySelector('.cform .c-split')"):
                await pg.click('.cform .c-split'); await pg.wait_for_timeout(150)
                r[f'{w}: הצעת פיצול']=await pg.evaluate("()=>document.getElementById('c-name').value==='דוד'&&document.getElementById('c-last').value==='לוי'")
                ov=await pg.evaluate("()=>{const B=document.querySelector('.cform').getBoundingClientRect();return [...document.querySelectorAll('.cform #c-name,.cform #c-last,.cform #c-kind')].every(e=>{const q=e.getBoundingClientRect();return q.left>=B.left-1&&q.right<=B.right+1})}")
                r[f'{w}: בתוך הטופס']=ov
                await pg.screenshot(path=os.path.join(tempfile.gettempdir(),f't75_{w}.png'))
                await pg.evaluate("()=>{window.__w=[]}"); await pg.click('.cf-save'); await pg.wait_for_timeout(300)
                d=await pg.evaluate("()=>{const x=(window.__w||[]).find(x=>x[1]==='contacts'&&x[2]==='c1');return x?x[3]:null}")
                r[f'{w}: פיצול נשמר, השם המלא לא השתנה']=bool(d) and d.get('name')=='דוד לוי' and d.get('first_name')=='דוד' and d.get('last_name')=='לוי'
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T75 נכשל:',bad)
        res['T75 שם פרטי ושם משפחה; קיים – פיצול רק באישור לכל איש קשר (IMP-302)']= not bad
        await b.close()
    # T76 (IMP-303): חלון המשימה – שם השדה בתוך השדה: כל תווית של שדה רגיל בתוך השדה שלה, וגם "מול מי" / "עבור מי מטפלים"; בלי "(לא חובה)" בשמות האלה; 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        IN="""()=>{const out=[];const ids=['edit-text','edit-when','edit-due','edit-deadline','edit-list','edit-ctx','edit-kind'];
          for(const id of ids){const f=document.getElementById(id),l=document.querySelector('.editor label[for="'+id+'"]');if(!f||!l){out.push(id+': חסר');continue}
            const a=l.getBoundingClientRect(),q=f.getBoundingClientRect();if(!(a.top>=q.top-1&&a.bottom<=q.bottom+1&&a.left>=q.left-1&&a.right<=q.right+1))out.push(id)}
          for(const r of document.querySelectorAll('.editor .forrow')){const l=r.querySelector(':scope>.forlab'),f=r.querySelector('.fdd-btn');if(!l||!f)continue;const a=l.getBoundingClientRect(),q=f.getBoundingClientRect();
            if(!(a.top>=q.top-1&&a.bottom<=q.bottom+1&&a.left>=q.left-1&&a.right<=q.right+1))out.push(l.textContent)}
          return out}"""
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            await edit(pg,'#view li.item.cardrow',0); await pg.wait_for_timeout(600)
            out=await pg.evaluate(IN)
            if out: print('T76 מחוץ לשדה ('+str(w)+'):',out)
            r[f'{w}: כל שם בתוך השדה שלו']=not out
            r[f'{w}: בלי "(לא חובה)" בשדות']=await pg.evaluate("()=>![...document.querySelectorAll('.editor .fl>label,.editor .forrow>.forlab')].some(l=>l.textContent.includes('לא חובה'))")
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T76 נכשל:',bad)
        res['T76 חלון המשימה: שם השדה בתוך השדה (IMP-303)']= not bad
        await b.close()
    # T77 (IMP-304, בדיקת רוחב ג): נתונים בצורה ישנה נטענים, ושמירה לא מאבדת שדות – איש קשר ישן (טלפון אחד, מילת זיהוי, הערה, שדה לא מוכר) ומשימה ישנה (שדה לא מוכר): נפתחים בלי שגיאות; "שמור" לא מוחק ולא מאפס שדה קיים; הגיבוי כולל גם שדות לא מוכרים
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        OLDC={'id':'o1','name':'ישן מאוד','phone':'035555555','email':'old@test.t','note':'הערה ישנה','keys':'ישן','company':'חברה ישנה','future_field':'לא לאבד'}
        OLDT={'id':'o2','num':99,'text':'משימה ישנה','status':'open','notes':'עדכון ישן','future_field':'לא לאבד','contact_ids':['o1']}
        H2=H.replace("const C=[","const C=["+json.dumps(OLDC,ensure_ascii=False)+",",1).replace("T.push({id:'tin'","T.push("+json.dumps(OLDT,ensure_ascii=False)+");T.push({id:'tin'",1)
        r['הנתונים הישנים הוזרקו']=H2.count('לא לאבד')-H.count('לא לאבד')==2
        for w in (1800,390):
            pg,eq=await page(b,H2,w=w); await tab(pg,'אנשי קשר')
            r[f'{w}: איש קשר ישן מוצג']=await pg.evaluate("()=>!!document.getElementById('crow-o1')"); await csel(pg,'o1')
            await csel(pg,'o1'); await pg.click('#ccard-o1 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'o1'); await pg.click('#ccard-o1 .edbtn'); await pg.wait_for_timeout(300)
            await pg.evaluate("()=>{window.__w=[]}"); await pg.click('.cf-save'); await pg.wait_for_timeout(300)
            u=await pg.evaluate("()=>{const x=(window.__w||[]).find(x=>x[1]==='contacts'&&x[2]==='o1');return x?x[3]:null}")
            lost=[k for k in OLDC if k!='id' and u is not None and k in u and u[k] in (None,'',[]) ]
            r[f'{w}: שמירת איש קשר – לא אופס שום שדה קיים']=u is not None and not lost
            r[f'{w}: שמירת איש קשר – שדה לא מוכר ומילת זיהוי לא נכתבו']=u is not None and 'future_field' not in u and 'keys' not in u
            r[f'{w}: הטלפון נשמר (אותן ספרות)']=u is not None and __import__('re').sub(r'\D','',u.get('phone',''))=='035555555'
            if lost or u is None: print('T77 איש קשר:',lost,u)
            await tab(pg,'כל הפתוחות')
            await edit(pg,'#task-o2',0); await pg.wait_for_timeout(500)
            # IMP-345: נשמרים רק שדות ששינית – לכן משנים את הנושא, ובודקים שלא נכתב ריק ולא נכתב שדה לא מוכר
            await pg.evaluate("()=>{window.__w=[]}"); await pg.fill('#edit-text','משימה ישנה (עודכנה)'); await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(400)
            t=await pg.evaluate("()=>{const x=(window.__w||[]).find(x=>x[1]==='tasks'&&x[2]==='o2');return x?x[3]:null}")
            r[f'{w}: שמירת משימה – נכתב רק הנושא ששונה']=t is not None and list(t.keys())==['text']
            r[f'{w}: חלון העריכה נסגר אחרי שמירה']=await pg.evaluate("()=>!document.querySelector('.twin')")
            lostT=[k for k in ('text','notes','contact_ids','num','status') if t is not None and k in t and t[k] in (None,'',[])]
            r[f'{w}: שמירת משימה – לא אופס שדה קיים']=t is not None and not lostT and 'future_field' not in t and t.get('num',99)==99
            if lostT or t is None: print('T77 משימה:',lostT,t)
            await pg.evaluate("()=>{window.__dlOn=1}"); await pg.click('#more-btn'); await pg.click('#backup-btn'); await pg.wait_for_timeout(300)
            bk=json.loads(await pg.evaluate("()=>window.__dl[0].data"))
            r[f'{w}: הגיבוי כולל שדות לא מוכרים']=any(c.get('future_field')=='לא לאבד' for c in bk['contacts']) and any(x.get('future_field')=='לא לאבד' for x in bk['tasks'])
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T77 נכשל:',bad)
        res['T77 נתונים ישנים נטענים, ושמירה לא מאבדת שדות (IMP-304, בדיקה ג)']= not bad
        await b.close()
    # T167 (Alpha 25/12/2026: "הסתרת שדות למידת ניהול המשימות הישנים מהממשק ומהקשר המודל... בלי מחיקת נתונים, עם בדיקת נתונים
    #   וגיבוי"): שני השדות הישנים של איש קשר – keys (מילת זיהוי) ו-note (הערה) – מוסתרים מכל מקום שבו הם נראים או משפיעים:
    #   לא מחפשים לפיהם (לא ברשימת אנשי הקשר ולא בחיפוש הראשי), לא מוצגים בכרטיס, ולא נשלחים למודל. הנתונים נשארים:
    #   אחרי שמירה מהטופס, אחרי קריאה מהמאגר, ובקובץ הגיבוי.
    if True:
        r={}
        KW='מילתזיהוייחודית'; NT='הערהסודיתייחודית'
        OLDC={'id':'o9','name':'איש קשר ותיק','phone':'02-0000003','email':'old9@test.t','note':NT,'keys':KW,'company':'חברה ותיקה'}
        OLDT={'id':'o9t','num':98,'text':'משימה ותיקה','status':'open','contact_ids':['o9']}
        hook="window.__sample={json:async p=>{window.__prompt=p;return {answer:'בסדר',actions:[]}}};"
        H2=H.replace('<script>'+STUB,'<script>'+hook+'</script><script>'+STUB,1)
        H2=H2.replace("const C=[","const C=["+json.dumps(OLDC,ensure_ascii=False)+",",1).replace("T.push({id:'tin'","T.push("+json.dumps(OLDT,ensure_ascii=False)+");T.push({id:'tin'",1)
        r['הנתונים הישנים הוזרקו (איש קשר עם keys ו-note ומשימה שלו)']=H2.count(KW)==H.count(KW)+1 and H2.count('o9t')==H.count('o9t')+1
        # סטטי: השדות הישנים לא מופיעים בקוד שנשלח למודל (taskBrief) ולא בחיפוש
        src=re.sub(r'<script type="text/markdown" id="implog-src">.*?</script>','',H2,flags=re.S)
        tb=re.search(r'function taskBrief\(t\)\{(.*?)\n\}',src,re.S)
        LEG=re.compile(r'\b(keys|note)\b')  # \b – כדי ש"notes" החוקי לא ייחשב
        r['הקשר המודל (taskBrief) בלי keys ובלי note']=bool(tb) and not LEG.search(tb.group(1))
        ac=re.search(r'const aiContactLine=(.*?);\n',src)
        r['איש קשר נשלח למודל רק בשם, תפקיד וחברה']=bool(ac) and 'c.name' in ac.group(1) and 'c.role' in ac.group(1) and 'c.company' in ac.group(1) and not LEG.search(ac.group(1))
        cm=re.search(r'const contactMatch=\(c,q\)=>(.*?);\n',src)
        r['contactMatch בלי keys ובלי note']=bool(cm) and not LEG.search(cm.group(1))
        async with async_playwright() as _p:
          b2=await _p.chromium.launch()
          for w in (1280,390):
            pg,eq=await page(b2,H2,w=w)
            await tab(pg,'אנשי קשר')
            await pg.fill('#c-search',KW); await pg.wait_for_timeout(350)
            r[f'{w}: חיפוש לפי מילת זיהוי ישנה לא מוצא את איש הקשר']=await pg.evaluate("()=>!document.getElementById('crow-o9')")
            await pg.fill('#c-search',NT); await pg.wait_for_timeout(350)
            r[f'{w}: חיפוש לפי הערה ישנה לא מוצא את איש הקשר']=await pg.evaluate("()=>!document.getElementById('crow-o9')")
            await pg.fill('#c-search','ותיק'); await pg.wait_for_timeout(350)
            r[f'{w}: חיפוש לפי השם כן מוצא']=await pg.evaluate("()=>!!document.getElementById('crow-o9')")
            await pg.fill('#c-search',''); await pg.wait_for_timeout(200)
            await csel(pg,'o9'); await pg.wait_for_timeout(250)
            txt=await pg.evaluate("()=>{const c=document.getElementById('ccard-o9');return c?c.textContent:''}")
            r[f'{w}: מילת הזיהוי וההערה לא מוצגות בכרטיס']=bool(txt) and KW not in txt and NT not in txt
            # החיפוש הראשי (שורת "משימה חדשה או חיפוש")
            await tab(pg,'כל הפתוחות')
            await pg.fill('#capture',KW); await pg.wait_for_timeout(500)
            r[f'{w}: החיפוש הראשי לא מחזיר את איש הקשר לפי מילת זיהוי']=await pg.evaluate("()=>{const b=document.getElementById('cmd-res');return !b||b.hidden||![...b.querySelectorAll('.ritem')].some(e=>e.textContent.includes('איש קשר ותיק'))}")
            await pg.fill('#capture',NT); await pg.wait_for_timeout(500)
            r[f'{w}: החיפוש הראשי לא מחזיר את איש הקשר לפי הערה']=await pg.evaluate("()=>{const b=document.getElementById('cmd-res');return !b||b.hidden||![...b.querySelectorAll('.ritem')].some(e=>e.textContent.includes('איש קשר ותיק'))}")
            await pg.evaluate("()=>{const c=document.getElementById('capture');if(c){c.value='';c.dispatchEvent(new Event('input',{bubbles:true}))}}"); await pg.wait_for_timeout(200)
            # ההקשר של המודל – מה שנשלח בפועל
            await pg.evaluate("()=>{const i=document.getElementById('ai-input');i.value='מה יש לי היום?';document.getElementById('ai-form').requestSubmit()}")
            await pg.wait_for_timeout(500)
            pr=await pg.evaluate("()=>window.__prompt||''")
            r[f'{w}: ההקשר שנשלח למודל נבנה']=bool(pr) and 'המשימות הפתוחות' in pr
            r[f'{w}: ההקשר למודל בלי מילת זיהוי ובלי הערה']=bool(pr) and KW not in pr and NT not in pr and '"keys"' not in pr and '"note"' not in pr
            # הנתונים לא נמחקו: שמירה מהטופס משאירה אותם
            await tab(pg,'אנשי קשר'); await csel(pg,'o9'); await csel(pg,'o9'); await pg.wait_for_timeout(200)
            await pg.click('#ccard-o9 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'o9'); await pg.click('#ccard-o9 .edbtn'); await pg.wait_for_timeout(300)
            await pg.click('.cf-save'); await pg.wait_for_timeout(400)
            saved=await pg.evaluate("()=>{const c=(window.__all('contacts')||[]).find(x=>x.id==='o9');return c?{keys:c.keys,note:c.note}:null}")
            r[f'{w}: אחרי שמירה מהטופס keys ו-note נשארו בנתונים']=bool(saved) and saved.get('keys')==KW and saved.get('note')==NT
            # ...ובגיבוי
            await tab(pg,'כל הפתוחות'); await pg.wait_for_timeout(200)
            await pg.evaluate("()=>{window.__dlOn=1;window.__dl=[]}"); await pg.click('#more-btn'); await pg.wait_for_timeout(350); await pg.click('#backup-btn'); await pg.wait_for_timeout(500)
            bk=await pg.evaluate("()=>(window.__dl&&window.__dl[0])?window.__dl[0].data:null")
            if bk:
                bko=(json.loads(bk).get('contacts') or [])
                hit=[c for c in bko if c.get('id')=='o9']
                r[f'{w}: הגיבוי כולל keys ו-note של אותו איש קשר']=bool(hit) and hit[0].get('keys')==KW and hit[0].get('note')==NT
            else: r[f'{w}: הגיבוי כולל keys ו-note של אותו איש קשר (אין קובץ)']=False
            # ...וגם שחזור מהגיבוי: אותו קובץ עצמו נטען לחלון השחזור, ולא דורס ולא מוחק את השדות
            if bk:
                await pg.evaluate("()=>{window.__w=[]}")
                await pg.set_input_files('#restore-in',files=[{'name':'b.json','mimeType':'application/json','buffer':bk.encode()}]); await pg.wait_for_timeout(700)
                r[f'{w}: חלון השחזור נפתח על הגיבוי']=await pg.evaluate("()=>{const x=document.getElementById('restwin');return !!x&&!x.hidden}")
                go=await pg.evaluate("()=>{const g=document.getElementById('rest-go');return !!g&&!g.hidden&&!g.disabled}")
                if go: await pg.click('#rest-go')
                else: await pg.click('#rest-no')
                await pg.wait_for_timeout(500)
                wr=await pg.evaluate("()=>window.__w||[]")
                r[f'{w}: השחזור לא כתב על איש הקשר הקיים']=not any(x[1]=='contacts' and x[2]=='o9' for x in wr)
                aft=await pg.evaluate("()=>{const c=(window.__all('contacts')||[]).find(x=>x.id==='o9');return c?{keys:c.keys,note:c.note}:null}")
                r[f'{w}: אחרי שחזור הגיבוי keys ו-note עדיין בנתונים']=bool(aft) and aft.get('keys')==KW and aft.get('note')==NT
            r[f'{w}: בלי שגיאות בזמן הפתיחה']=not eq
            if eq: print('T167 שגיאות:',eq[:2])
            await pg.close()
          await b2.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T167 נכשל:',bad)
        res['T167 שדות ישנים (מילת זיהוי, הערה) מוסתרים מהממשק ומהמודל, והנתונים נשמרים בנתונים ובגיבוי']= not bad
    # T78 (IMP-305, בדיקת רוחב ד): שאריות – אין פונקציה בקוד שאף אחד לא קורא לה, ואין מזהה רכיב (CIDS) עם #id שלא קיים בשום מקום בקוד
    if True:
        import re as _re
        r={}
        js='\n'.join(x for x in _re.findall(r"<script(?: id=\"src0-s\")?>(.*?)</script>",H,_re.S) if 'const CIDS=' in x or 'function ' in x)
        body=_re.sub(r'<script type="text/markdown" id="implog-src">.*?</script>','',H,flags=_re.S)
        names=set(_re.findall(r'\bfunction\s+([A-Za-z_$][\w$]*)\s*\(',js))|set(_re.findall(r'\bconst\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^()]*\)|[\w$]+)\s*=>',js))
        def uses(n): return sum(1 for m in _re.finditer(r'(?<![\w$])'+_re.escape(n)+r'(?![\w$])',body) if not (body[m.start()-1:m.start()]=='.' and body[m.start()-3:m.start()]!='...'))  # x.n – לא שימוש; ...n – כן
        dead=sorted(n for n in names if uses(n)<2)
        if dead: print('T78 פונקציות בלי שימוש:',dead)
        r['אין פונקציה בלי שימוש']=bool(names) and not dead
        c=_re.search(r"const CIDS=\[(.*?)\n\];",body,_re.S)
        ids=set(_re.findall(r"\['#([\w-]+)[',\s.:\[]",c.group(1))) if c else set()
        DYN=('tab-',)  # מזהים שנבנים בקוד ('tab-'+id)
        miss=sorted(i for i in ids if not i.startswith(DYN) and not _re.search(r"""(id[:=]\s*['"]|getElementById\(['"]|id=")"""+_re.escape(i)+r"""['"]""",body) and ("'"+i+"'" not in body))
        if miss: print('T78 מזהים בלי רכיב:',miss)
        r['כל #id ברשימת המזהים קיים בקוד']=bool(ids) and not miss
        bad=[k for k,x in r.items() if not x]
        if bad: print('T78 נכשל:',bad)
        res['T78 שאריות: אין קוד מת ואין מזהה של רכיב שלא קיים (IMP-305, בדיקה ד)']= not bad
    # T79 (IMP-306, בדיקת רוחב ה): טביעת אצבע לרכיבים המוגנים – כל רכיב מוגן (שמירה, טעינה, שחזור, מספרים, בדיקת המייל, קישור לאנשי קשר) זהה לטביעה ב-protected.json. שינוי בלי עדכון הטביעה (עם IMP של "מאשר") – נכשל
    if True:
        import importlib.util as _iu, json as _js, os as _os, re as _re
        _d=_os.path.dirname(_os.path.abspath(__file__)) if '__file__' in globals() else '/home/user/crm/tests'
        _sp=_iu.spec_from_file_location('protected',_os.path.join(_d,'protected.py')); _pm=_iu.module_from_spec(_sp); _sp.loader.exec_module(_pm)
        _ref=_js.load(open(_os.path.join(_d,'protected.json'),encoding='utf-8'))['units']
        r={}
        try: _now=_pm.prints(H)
        except Exception as e: _now={}; print('T79 רכיב מוגן לא נמצא בקוד:',e)
        ch=[k for k in _ref if _now.get(k)!=_ref[k]['hash']]
        if ch: print('T79 רכיב מוגן השתנה בלי עדכון הטביעה (צריך "מאשר" ועדכון protected.json):',ch)
        r['כל הרכיבים המוגנים נמצאו']=bool(_now) and set(_now)==set(_ref)
        r['אף רכיב מוגן לא השתנה בלי אישור']=not ch
        r['לכל טביעה יש אישור']=all(_ref[k].get('approved') for k in _ref)
        bad=[k for k,x in r.items() if not x]
        if bad: print('T79 נכשל:',bad)
        res['T79 טביעת אצבע: רכיב מוגן לא משתנה בלי "מאשר" (IMP-306, בדיקה ה)']= not bad
    # T80 (IMP-307, בדיקת רוחב ב; IMP-317: 25 מסכים – גם מצבים פתוחים, מצב סימון, הודעה קופצת וכהה): השוואת צילומי מסך – 5 מסכים (ראשי, כל הפתוחות, אנשי קשר, טופס איש קשר, חלון משימה) ב-1800 וב-390, בשעה קבועה, מול tests/baseline. מסך שהשתנה – נכשל ואומר איזה. שינוי מתוכנן: מעדכנים את baseline (shots.py --update) באותה גרסה
    if True:
        import importlib.util as _iu, os as _os, tempfile as _tf
        _d=_os.path.dirname(_os.path.abspath(__file__))
        _sp=_iu.spec_from_file_location('shots',_os.path.join(_d,'shots.py')); _sm=_iu.module_from_spec(_sp); _sp.loader.exec_module(_sm)
        _sm.html=lambda p,_H=H:_H  # אותו דף שנבדק כאן
        _out=_os.environ.get('T80_OUT') or _tf.mkdtemp(); _os.makedirs(_out,exist_ok=True); r={}  # IMP-347: ב-GitHub הצילומים נשמרים לקובץ המצורף להרצה
        _e=await _sm.shoot(path,_out)
        _base=_os.environ.get('T80_BASE') or _os.path.join(_d,'baseline'); ch={}  # ב-GitHub: בסיס שצולם על אותו מחשב מהגרסה הקודמת
        for f in sorted(_os.listdir(_base)):
            x=_os.path.join(_out,f); dv=_sm.diff(_os.path.join(_base,f),x) if _os.path.exists(x) else 1.0
            if dv>0.001: ch[f]=round(dv*100,2)
        if ch: print('T80 מסכים שהשתנו (% מהפיקסלים) – אם מתוכנן: python3 tests/shots.py index.html --update:',ch,'צילומים:',_out)
        # IMP-347: שינוי מראה עובר רק אחרי אישור היזם על צילומי לפני ואחרי (תווית "מראה-מאושר" ב-PR). בלי אישור – נכשל.
        _ok=_os.environ.get('T80_APPROVED')=='1'
        if ch and _ok: print('T80: השינוי במסכים אושר (תווית מראה-מאושר):',sorted(ch))
        r['אף מסך לא השתנה מול baseline (או שהשינוי אושר)']=not ch or _ok
        r['בלי שגיאות']=not _e
        bad=[k for k,x in r.items() if not x]
        if bad: print('T80 נכשל:',bad)
        res['T80 השוואת צילומי מסך: אין שינוי שלא תוכנן (IMP-307, בדיקה ב)']= not bad
    # T89 (IMP-317, בדיקת רוחב ב2): כל כפתור שפותח רשימה, תפריט, קיפול או לשונית (גם בתוך לשונית/קיפול פתוחים) – מה שנפתח גלוי כולו ויש בו תוכן; 1800 ו-390. tests/popups.py
    if True:
        import importlib.util as _iu, os as _os
        _d=_os.path.dirname(_os.path.abspath(__file__))
        _sp=_iu.spec_from_file_location('popups',_os.path.join(_d,'popups.py')); _pp=_iu.module_from_spec(_sp); _sp.loader.exec_module(_pp)
        _n,_f=await _pp.run(H)
        if _f: print('T89 נכשל:',_f)
        res['T89 כל מה שנפתח (רשימה, תפריט, קיפול, לשונית) גלוי ושלם – %d כפתורים (IMP-317)'%_n]= _n>=30 and not _f
    # T91 (IMP-321): כללי התאריכים והחזרה (src/js/01-rules.js) – בדיקות מהירות ב-node, בלי דפדפן (tests/rules_test.js)
    if True:
        import subprocess as _sp2, os as _os
        _d=_os.path.dirname(_os.path.abspath(__file__))
        try: _o=_sp2.run(['node',_os.path.join(_d,'rules_test.js')],capture_output=True,text=True,timeout=60); _ok=_o.returncode==0
        except Exception as e: _o=None; _ok=False; print('T91 לא רץ:',e)
        if not _ok and _o: print('T91 נכשל:',_o.stdout[-800:],_o.stderr[-400:])
        res['T91 כללים בלי מסך (תאריכים, חזרה, סוג, הצעד הבא): בדיקות מהירות (IMP-321, IMP-322)']=_ok
    # T93 (IMP-324): היומן הקצר + הארכיון – כל IMP מ-155 ועד האחרון נמצא בכלי או ב-docs/implog-archive-*.md, בלי חורים ובלי כפילות
    if True:
        import glob as _gl, os as _os, re as _re
        _d=_os.path.dirname(_os.path.abspath(__file__))
        _page=set(int(x) for x in _re.findall(r"\| IMP-(\d+) \|",H))
        _arc=set()
        for f in _gl.glob(_os.path.join(_d,'..','docs','implog-archive-*.md')): _arc|=set(int(x) for x in _re.findall(r"\| IMP-(\d+) \|",open(f,encoding='utf-8').read()))
        _all=_page|_arc; _hi=max(_page) if _page else 0
        _gap=[n for n in range(155,_hi+1) if n not in _all]
        if _gap: print('T93 חסרים:',_gap[:20])
        res['T93 יומן: כל IMP בכלי או בארכיון, בלי חורים (IMP-324)']= bool(_arc) and not _gap and not (_page&_arc)
    # T95 (IMP-326): שכבת שמירה אחת – אין פנייה למאגר (.collection() מחוץ ל-src/js/01-store.js, ו-Store קיים בדף
    if True:
        import glob as _g, os as _o
        _src=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),'..','src','js')
        _bad=[_o.path.basename(f) for f in _g.glob(_o.path.join(_src,'*.js')) if not f.endswith('01-store.js') and '.collection(' in open(f,encoding='utf-8').read()]
        if _bad: print('T95 פנייה ישירה למאגר ב:',_bad)
        res['T95 שמירה: רק 01-store.js פונה למאגר (IMP-326)']= not _bad and 'const Store={' in H
    # T162 (292ב חלק שני, "כיוון ב" 7960083689): לפני כל שם לשונית למעלה ריבוע מעוגל ובו אייקון לבן, בצבע הלשונית:
    # מה מחכה לך ירוק (#1F7A55), להיום צהוב (#F5B700) עם אייקון כהה (#1B2B3A), למיון סגול (#6B46C1),
    # כל הפתוחות כחול (#1D4ED8), הסתיימו אפור (#4B5563), אנשי קשר טורקיז (#0F766E). הסמל 🏠 ירד.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            exp={'home':'rgb(31, 122, 85)','today':'rgb(245, 183, 0)','inbox':'rgb(107, 70, 193)','all':'rgb(29, 78, 216)','done':'rgb(75, 85, 99)','contacts':'rgb(15, 118, 110)'}
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
                async def rt(q):
                    u=q.request.url
                    if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                    else: await q.abort()
                await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(1200)
                g=await pg.evaluate("""()=>{const o={n:document.querySelectorAll('#tabs .tab').length};
                  ['home','today','inbox','all','done','contacts'].forEach(function(id){const t=document.getElementById('tab-'+id);
                    if(!t){o[id]=null;return}
                    const box=t.querySelector('.tico'), sv=box&&box.querySelector('svg'), pa=sv&&sv.querySelector('path');
                    o[id]={bg:box?getComputedStyle(box).backgroundColor:'',wd:box?Math.round(box.getBoundingClientRect().width):0,stroke:pa?pa.getAttribute('stroke'):'',txt:t.textContent,emo:t.textContent.indexOf('🏠')>=0}});
                  return o}""")
                for k,v in exp.items():
                    r[f'{w}: {k} – ריבוע בצבע {v}']=bool(g.get(k)) and g[k]['bg']==v
                    r[f'{w}: {k} – אייקון (svg) קיים']=bool(g.get(k)) and g[k]['stroke'] in ('#fff','#1B2B3A')
                    want=24 if w>=1400 else 20
                    r[f'{w}: {k} – גודל ריבוע {want}']=bool(g.get(k)) and g[k]['wd']==want
                    r[f'{w}: {k} – שם הלשונית נשאר']=bool(g.get(k)) and len(g[k]['txt'].strip())>0
                r[f'{w}: הסמל 🏠 ירד']=all((g.get(k) or {}).get('emo') is False for k in exp)
                r[f'{w}: להיום – אייקון כהה על צהוב']=bool(g.get('today')) and g['today']['stroke']=='#1B2B3A'
                r[f'{w}: שישה ריבועים']=g.get('n')==6
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T162 נכשל:',bad)
            res['T162 ריבוע צבעוני עם אייקון לבן לפני כל לשונית למעלה, בלי 🏠 (292ב חלק 2)']= not bad
            await b.close()
    except Exception as e:
        print('T162 קרס:',str(e)[:400]); res['T162 ריבוע צבעוני עם אייקון לבן לפני כל לשונית למעלה, בלי 🏠 (292ב חלק 2)']=False

    # T81 (IMP-308): שדה "הערה" הוסר – אין שדה בטופס, ההערה לא מוצגת בכרטיס, ו"שמור" לא כותב note (ולא מוחק הערה ישנה); 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        H3=H.replace("const C=[","const C=[{id:'n1',name:'עם הערה',note:'הערה ישנה שלא נמחקת',role:'גזבר'},",1)
        for w in (1800,390):
            pg,eq=await page(b,H3,w=w); await tab(pg,'אנשי קשר'); await csel(pg,'n1')
            r[f'{w}: ההערה לא מוצגת בכרטיס']=await pg.evaluate("()=>{const c=document.getElementById('ccard-n1');return !!c&&!c.textContent.includes('הערה ישנה')}")
            await csel(pg,'n1'); await pg.click('#ccard-n1 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'n1'); await pg.click('#ccard-n1 .edbtn'); await pg.wait_for_timeout(300)
            r[f'{w}: אין שדה הערה בטופס']=await pg.evaluate("()=>!document.getElementById('c-note')&&![...document.querySelectorAll('.cform label')].some(l=>l.textContent.trim()==='הערה')")
            await pg.evaluate("()=>{window.__w=[]}"); await pg.click('.cf-save'); await pg.wait_for_timeout(300)
            u=await pg.evaluate("()=>{const x=(window.__w||[]).find(x=>x[1]==='contacts'&&x[2]==='n1');return x?Object.keys(x[3]):null}")
            r[f'{w}: שמירה בלי note']=u is not None and 'note' not in u
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T81 נכשל:',bad)
        res['T81 שדה "הערה" הוסר, והשמירה לא נוגעת בהערה ישנה (IMP-308)']= not bad
        await b.close()
    # T82 (IMP-309): חלון עריכה נקי – ההסברים מאחורי ⓘ (לחיצה פותחת וסוגרת, לא פותחת את השדה), פס כותרת בהיר, "שמור" לא מכסה שדות; 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            await edit(pg,'#view li.item.cardrow',0); await pg.wait_for_timeout(600)
            r[f'{w}: אין שורת הסבר גלויה']=await pg.evaluate("()=>[...document.querySelectorAll('.twin .xh')].every(h=>getComputedStyle(h).display==='none')")
            r[f'{w}: יש ⓘ']=await pg.evaluate("()=>[...document.querySelectorAll('.twin .hint-i')].filter(i=>i.offsetParent).length>=5")
            r[f'{w}: פס כותרת בהיר']=await pg.evaluate("()=>{const c=getComputedStyle(document.querySelector('.twin-bar')).backgroundColor.match(/\\d+/g).map(Number);return c[0]+c[1]+c[2]>600}")
            r[f'{w}: X אדום נשאר']=await pg.evaluate("()=>{const c=getComputedStyle(document.querySelector('.twin .tw-x')).backgroundColor.match(/\\d+/g).map(Number);return c[0]>150&&c[1]<100}")
            i=pg.locator('.twin .vsrow .hint-i')
            await i.click(); await pg.wait_for_timeout(150)
            r[f'{w}: לחיצה פותחת הסבר']=await pg.evaluate("()=>{const h=document.querySelector('.twin .vsrow .xh');return getComputedStyle(h).display!=='none'&&h.getBoundingClientRect().height>0}")
            r[f'{w}: השדה לא נפתח']=await pg.evaluate("()=>!document.querySelector('.twin .vspick.open')")
            await i.click(); await pg.wait_for_timeout(150)
            r[f'{w}: לחיצה שנייה סוגרת']=await pg.evaluate("()=>getComputedStyle(document.querySelector('.twin .vsrow .xh')).display==='none'")
            await pg.evaluate("()=>{const b=document.querySelector('.twin-body');b.scrollTop=b.scrollHeight}"); await pg.wait_for_timeout(200)
            r[f'{w}: "שמור" לא מכסה את "הוסף ענף"']=await pg.evaluate("()=>{const a=document.querySelector('.twin .br-add').getBoundingClientRect(),e=document.querySelector('.twin .ebar').getBoundingClientRect();return a.bottom<=e.top+1}")
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T82 נכשל:',bad)
        res['T82 חלון עריכה נקי: הסברים מאחורי ⓘ, כותרת בהירה, "שמור" לא מכסה (IMP-309)']= not bad
        await b.close()
    # T83 (IMP-310): ריבועי סיכום במסך הראשון – 3 ריבועים, המספרים תואמים לחלקים ולכפתורים בתחתית, ולחיצה עושה את מה שכתוב; 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w)
            n=await pg.evaluate("()=>[...document.querySelectorAll('#brief .btile .tn')].map(x=>+x.textContent)")
            r[f'{w}: 3 ריבועים']=len(n)==3
            exp=await pg.evaluate("()=>{const g=k=>{const h=[...document.querySelectorAll('#brief .bgrp:not(.bdrop) .bgh')].find(h=>h.textContent.startsWith(k));return h?parseInt(h.textContent.split('·').pop()):0};const f=k=>{const x=[...document.querySelectorAll('#brief .bfoot button')].find(x=>x.textContent.startsWith(k));return x?parseInt(x.textContent.split('·')[1]):-1};return [g('מועד אחרון')+g('הגיע הזמן'),f('למיון'),f('בלי תאריך')]}")
            r[f'{w}: מספרים נכונים {n} {exp}']=n==exp
            r[f'{w}: בשורה אחת']=await pg.evaluate("()=>{const t=[...document.querySelectorAll('#brief .btile')].map(x=>Math.round(x.getBoundingClientRect().top));return new Set(t).size===1}")
            r[f'{w}: לא חורג מהרוחב']=await pg.evaluate("()=>document.documentElement.scrollWidth<=innerWidth")
            await pg.locator('#brief .btile').nth(2).click(); await pg.wait_for_timeout(300)
            r[f'{w}: "בלי תאריך" פותח את הרשימה']=await pg.evaluate("()=>!!document.querySelector('#brief .bdrop')")
            await pg.locator('#brief .btile').nth(1).click(); await pg.wait_for_timeout(300)
            r[f'{w}: "ממתין למיון" פותח את למיון']=await pg.evaluate("()=>{const a=document.querySelector('#tabs button[aria-selected=\"true\"],#tabs button.active,#tabs button.on');return !!a&&a.textContent.includes('למיון')}")
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T83 נכשל:',bad)
        res['T83 ריבועי סיכום במסך הראשון: מספרים נכונים ולחיצה נכונה (IMP-310)']= not bad
        await b.close()
    # T84 (IMP-311): צבעי Lovable "עדין" – רקע שמנת, כפתור ראשי ירוק כהה, קו זהב בלשונית הפתוחה, ואדום האיחור נשאר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400)
        c=await pg.evaluate("""()=>{const g=(e,p)=>e?getComputedStyle(e)[p]:'';return {bg:g(document.body,'backgroundColor'),tab:g(document.querySelector('#tabs .tab[aria-selected="true"]'),'borderBottomColor'),late:g(document.querySelector('#brief .btag.t-late'),'color')}}""")
        r['רקע שמנת '+c['bg']]=c['bg']=='rgb(248, 245, 238)'
        r['קו זהב '+c['tab']]=c['tab']=='rgb(217, 168, 69)'
        r['אדום האיחור נשאר '+c['late']]=c['late']=='rgb(179, 38, 30)'
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T84 נכשל:',bad)
        res['T84 צבעי Lovable "עדין": שמנת, ירוק, קו זהב, אדום האיחור נשאר (IMP-311)']= not bad
        await b.close()
    # T90 (IMP-318): חברה בלי איש קשר – שם ריק וחברה מלאה נשמר, השם = החברה · המחלקה, org=true; שם ריק בלי חברה – נעצר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for case,js,want in (('חברה בלי שם',"()=>{document.querySelector('#c-name').value='';const l=document.querySelector('#c-last');if(l)l.value='';document.querySelector('#c-company').value='ישראכרט';document.querySelector('#c-dept').value='בירורי חו\"ל';document.querySelector('#c-phone').value='';document.querySelector('#c-email').value=''}",True),
                             ('בלי שם ובלי חברה',"()=>{document.querySelector('#c-name').value='';const l=document.querySelector('#c-last');if(l)l.value='';document.querySelector('#c-company').value=''}",False)):
            pg,eq=await page(b,H,w=1800); await tab(pg,'אנשי קשר')
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
            await pg.evaluate(js); await pg.evaluate("()=>{window.__w=[]}")
            await pg.click('.cf-save'); await pg.wait_for_timeout(400)
            w=await pg.evaluate("()=>(window.__w||[]).filter(x=>x[1]==='contacts').map(x=>JSON.stringify(x))")
            if want:
                r[f'{case}: נשמר']=bool(w)
                r[f'{case}: השם = החברה · המחלקה, org']=any('ישראכרט · בירורי חו' in x and '"org":true' in x for x in w)
            else:
                r[f'{case}: לא נשמר']=not w
                r[f'{case}: ההודעה מציעה חברה']=await pg.evaluate("()=>{const e=document.querySelector('.cf-err');return !!e&&!e.hidden&&e.textContent.includes('חברה')}")
            r[f'{case}: בלי שגיאות']=not eq; await pg.close()
        await b.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T90 נכשל:',bad)
        res['T90 חברה בלי איש קשר נשמרת: השם מהחברה והמחלקה (IMP-318)']= not bad
    # T92 (IMP-323): בורר "🏢 חברה / מחלקה | 👤 אדם" – חברה: בלי שם פרטי/משפחה/תפקיד, נשמר בשם החברה · המחלקה עם org; בלי חברה – נעצר; חזרה ל"אדם" מחזירה את השדות; 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר')
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
            r[f'{w}: יש בורר, "אדם" מסומן']=await pg.evaluate("()=>{const b=[...document.querySelectorAll('.cform .etog button')];return b.length===2&&b[1].getAttribute('aria-pressed')==='true'}")
            await pg.click('.cform .etog button >> nth=0'); await pg.wait_for_timeout(200)
            r[f'{w}: חברה – אין שם פרטי, משפחה ותפקיד']=await pg.evaluate("()=>{const v=id=>{const e=document.getElementById(id);return !!e&&e.isConnected&&e.offsetParent!==null};return !v('c-name')&&!v('c-last')&&!v('c-role')&&v('c-company')&&v('c-dept')}")
            await pg.evaluate("()=>{document.querySelector('#c-company').value='';window.__w=[]}")
            await pg.click('.cf-save'); await pg.wait_for_timeout(300)
            r[f'{w}: חברה בלי שם חברה – לא נשמר, הודעה']=await pg.evaluate("()=>!(window.__w||[]).some(x=>x[1]==='contacts')&&!document.querySelector('.cf-err').hidden")
            await pg.evaluate("()=>{document.querySelector('#c-company').value='ישראכרט';document.querySelector('#c-dept').value='שירות';window.__w=[]}")
            await pg.click('.cf-save'); await pg.wait_for_timeout(400)
            ws=await pg.evaluate("()=>(window.__w||[]).filter(x=>x[1]==='contacts').map(x=>JSON.stringify(x[3]))")
            r[f'{w}: חברה נשמרה בשם "ישראכרט · שירות" עם org']=any('"name":"ישראכרט · שירות"' in x and '"org":true' in x for x in ws)
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר')
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
            await pg.click('.cform .etog button >> nth=0'); await pg.wait_for_timeout(150); await pg.click('.cform .etog button >> nth=1'); await pg.wait_for_timeout(150)
            r[f'{w}: חזרה ל"אדם" – השדות חזרו']=await pg.evaluate("()=>{const v=id=>{const e=document.getElementById(id);return !!e&&e.isConnected&&e.offsetParent!==null};return v('c-name')&&v('c-role')&&v('c-company')}")
            r[f'{w}: בלי שגיאות (2)']=not eq; await pg.close()
        await b.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T92 נכשל:',bad)
        res['T92 בורר חברה / אדם בטופס איש קשר (IMP-323)']= not bad
    # T94 (IMP-325): רשימת הקידומות – רק הקיימות באנשי הקשר + "קידומת אחרת" שהופכת לשדה; נשמר כ"קידומת-מספר"
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1800); await tab(pg,'אנשי קשר')
        await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
        opts=await pg.evaluate("()=>[...document.querySelectorAll('#c-phone-pfx option')].map(o=>o.value)")
        r['אין קידומת שלא בשימוש (למשל 077)']='077' not in opts and '051' not in opts
        r['יש את הקידומות שבשימוש (050, 02)']='050' in opts and '02' in opts
        r['אחרונה: "קידומת אחרת"']=bool(opts) and opts[-1]=='+'
        await pg.select_option('#c-phone-pfx','+'); await pg.wait_for_timeout(150)
        r['הפכה לשדה כתיבה']=await pg.evaluate("()=>{const e=document.getElementById('c-phone-pfx');return !!e&&e.tagName==='INPUT'&&document.activeElement===e}")
        await pg.fill('#c-phone-pfx','079'); await pg.fill('#c-phone','1234567'); await pg.evaluate("()=>{window.__w=[]}")
        await pg.click('.cf-save'); await pg.wait_for_timeout(400)
        ws=await pg.evaluate("()=>(window.__w||[]).filter(x=>x[1]==='contacts').map(x=>JSON.stringify(x[3]))")
        r['נשמר "079-1234567"']=any('"phone":"079-1234567"' in x for x in ws)
        r['בלי שגיאות']=not eq; await pg.close()
        await b.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T94 נכשל:',bad,opts)
        res['T94 רשימת קידומות קצרה + "קידומת אחרת" (IMP-325)']= not bad
    # T88 (IMP-316): אותו שם במחלקה אחרת נשמר; אותו שם, חברה ומחלקה – נחסם; טלפון זהה – אזהרה, ולחיצה שנייה שומרת
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for case,js,clicks,want in (
            ('מחלקה אחרת',"()=>{document.querySelector('#c-name').value='דוד לוי';document.querySelector('#c-dept').value='בירורים'}",1,True),
            ('אותו שם ומחלקה',"()=>{document.querySelector('#c-name').value='דוד לוי'}",2,False),
            ('טלפון זהה – לחיצה אחת',"()=>{document.querySelector('#c-name').value='אחר';document.querySelector('#c-phone').value='0000001'}",1,False),
            ('טלפון זהה – שתי לחיצות',"()=>{document.querySelector('#c-name').value='אחר';document.querySelector('#c-phone').value='0000001'}",2,True)):
            pg,eq=await page(b,H,w=1800); await tab(pg,'אנשי קשר')
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
            await pg.evaluate(js); await pg.evaluate("()=>{window.__w=[]}")
            for _ in range(clicks): await pg.click('.cf-save'); await pg.wait_for_timeout(350)
            wrote=await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='contacts')")
            r[f'{case}: {"נשמר" if want else "לא נשמר"}']=wrote==want
            if not want: r[f'{case}: יש הודעה בטופס']=await pg.evaluate("()=>{const e=document.querySelector('.cf-err');return !!e&&!e.hidden}")
            r[f'{case}: בלי שגיאות']=not eq; await pg.close()
        await b.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T88 נכשל:',bad)
        res['T88 אנשי קשר: אותו שם במחלקה אחרת נשמר, טלפון זהה – אזהרה ולחיצה שנייה (IMP-316)']= not bad
    # T85 (IMP-312): שמירת איש קשר שנעצרת (כפילות / דוא"ל לא תקין / שם ריק) – ההודעה בתוך הטופס ובתוך המסך, ולא נכתב כלום; 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            for case,js in (('כפילות',"()=>{const i=document.querySelector('#c-name');i.value='דוד לוי'}"),('דוא"ל',"()=>{document.querySelector('#c-email').value='abc@x'}"),('שם ריק',"()=>{document.querySelector('#c-name').value=''}")):
                pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר')
                await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
                await pg.evaluate(js); await pg.evaluate("()=>{window.__w=[]}")
                await pg.click('.cf-save'); await pg.wait_for_timeout(400)
                v=await pg.evaluate("()=>{const e=document.querySelector('.cf-err');if(!e||e.hidden)return 'אין הודעה';const q=e.getBoundingClientRect(),s=document.querySelector('.cf-save').getBoundingClientRect();if(!(q.top>=0&&q.bottom<=innerHeight))return 'מחוץ למסך';return Math.max(q.top-s.bottom,s.top-q.bottom,0)<80?'':'רחוק מ\"שמור\"'}  /* IMP-349: ההודעה צמודה לשורת הכפתורים – מעליה או מתחתיה */")
                r[f'{w} {case}: הודעה בטופס ובמסך {v}']=v==''
                r[f'{w} {case}: לא נכתב']=await pg.evaluate("()=>!(window.__w||[]).some(x=>x[1]==='contacts')")
                r[f'{w} {case}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T85 נכשל:',bad)
        res['T85 שמירת איש קשר שנעצרת: ההודעה בתוך הטופס ובמסך (IMP-312)']= not bad
        await b.close()
    # T86 (IMP-313): בלי טלאים באותו סלקטור – אין הגדרה שנדרסת בהמשך על ידי כלל עם אותו סלקטור ובאותו @media
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg,eq=await page(b,H,w=1400)
        dup=await pg.evaluate("""()=>{const seen=new Map(),out=[];
          const walk=(rules,ctx)=>{for(const r of rules){if(r.cssRules&&!r.selectorText){walk(r.cssRules,ctx+'|'+(r.conditionText||r.media&&r.media.mediaText||''));continue}
            if(!r.selectorText)continue;const k=ctx+'@'+r.selectorText;const props=[...r.style].filter(p=>!p.startsWith('--'));
            const prev=seen.get(k);if(prev){for(const p of props)if(prev.has(p)&&!(prev.imp.has(p)&&r.style.getPropertyPriority(p)!=='important'))out.push(r.selectorText+' | '+p)}
            const m=prev||{has:x=>false};const ns=new Set([...(prev?prev.all:[]),...props]);const imp=new Set([...(prev?prev.imp:[]),...props.filter(p=>r.style.getPropertyPriority(p)==='important')]);
            seen.set(k,{all:ns,has:x=>ns.has(x),imp})}};
          for(const sh of document.styleSheets){try{walk(sh.cssRules,'')}catch(e){}}return out}""")
        if dup: print('T86 נדרסות:',dup[:10])
        res['T86 בלי הגדרות שנדרסות באותו סלקטור (IMP-313)']= not dup and not eq
        await pg.close(); await b.close()
    # T87 (IMP-315): "＋ הוסף ▾" בלשוניות של כרטיס ברשימה – הרשימה נפתחת, גלויה כולה (לא נחתכת ולא מכוסה), ויש בה טקסט; 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            for cls in ('fc','fl','fr','ff'):
                pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                await peek(pg); li=pg.locator(C).first
                await li.locator(f'.tstrip .ttab.{cls}').click(); await pg.wait_for_timeout(300)
                btn=li.locator('.tarea .addmenu-btn')
                if not await btn.count(): r[f'{w} {cls}: יש "הוסף"']=False; await pg.close(); continue
                await btn.first.click(); await pg.wait_for_timeout(300)
                v=await pg.evaluate("""()=>{const p=document.querySelector('.addpop');if(!p)return 'לא נפתח';const q=p.getBoundingClientRect();
                  if(!p.innerText.trim())return 'ריק';
                  for(const [x,y] of [[q.left+4,q.top+4],[q.right-4,q.top+4],[q.left+4,q.bottom-4],[q.right-4,q.bottom-4],[q.left+q.width/2,q.top+q.height/2]]){const e=document.elementFromPoint(x,y);if(!e||!p.contains(e)){const d=n=>n?(n.tagName+'.'+[...n.classList].join('.')):'-';let a=[],z=e;for(let i=0;i<4&&z;i++){a.push(d(z));z=z.parentElement}const R=n=>{const k=n.getBoundingClientRect();return [k.left,k.top,k.right,k.bottom].map(Math.round).join(',')};return 'מכוסה/נחתך ב-'+Math.round(x)+','+Math.round(y)+' ('+a.join('<')+' «'+(e?e.textContent.trim().slice(0,30):'')+'» pop='+R(p)+' vh='+innerHeight+')'}}
                  return ''}""")
                r[f'{w} {cls}: הרשימה גלויה {v}']=v==''
                r[f'{w} {cls}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T87 נכשל:',bad)
        res['T87 "＋ הוסף" בלשוניות הכרטיס: הרשימה גלויה כולה (IMP-315)']= not bad
        await b.close()
    # T41 (Issue #16): בחלון המשימה – כל ידיות שינוי הגודל נתפסות (שום דבר לא מכסה אותן), והקצה התחתון משנה את הגובה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eg=await page(b,H,w=1400); await tab(pg,'כל הפתוחות')
        await edit(pg,'#view section.group li.item.cardrow',0); await pg.wait_for_timeout(500)
        for d in ['n','s','e','w','ne','nw','se','sw']:
            r[f'{d} גלויה']=await pg.evaluate("(d)=>{const g=document.querySelector('.twin-g.g-'+d);const q=g.getBoundingClientRect();return document.elementFromPoint(q.x+q.width/2,q.y+q.height/2)===g}",d)
        h0=await pg.evaluate("()=>document.querySelector('.twin-box').getBoundingClientRect().height")
        g=await pg.evaluate("()=>{const q=document.querySelector('.twin-g.g-s').getBoundingClientRect();return [q.x+q.width/2,q.y+q.height/2]}")
        await pg.mouse.move(*g); await pg.mouse.down(); await pg.mouse.move(g[0],g[1]-150,steps=5); await pg.mouse.up(); await pg.wait_for_timeout(200)
        h1=await pg.evaluate("()=>document.querySelector('.twin-box').getBoundingClientRect().height")
        r['למטה מקטין']=h0-h1>140
        r['בלי שגיאות']=not eg
        bad=[k for k,v in r.items() if not v]
        if bad: print('T41 נכשל:',bad)
        res['T41 חלון המשימה: כל ידיות שינוי הגודל נתפסות, והקצה התחתון משנה את הגובה']= not bad
        await b.close()
    # T110 (IMP-344, גרסאות קודמות של משימה): לפני שמירה נשמרת גרסה (אוסף versions, בלי קבצים), שמירה שנייה בתוך 5 דקות לא מוסיפה גרסה,
    # החלון מראה את ההבדל, "החזר לגרסה הזו" מחזיר את השדה ושומר את המצב שלפני ההחזרה כגרסה חדשה, ו"בטל" זמין.
    # שדה שנראה כמו סיסמה לא נשמר בגרסה (רק שמו, ב-hid), ובהחזרה נשאר כמו עכשיו. 1400 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1400,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            async def edit_details(txt):
                await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
                await pg.evaluate("(v)=>{const e=document.querySelector('#edit-details');e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}",txt)
                await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(500)
            VW="()=>(window.__w||[]).filter(x=>x[1]==='versions'&&x[2]==='t1').map(x=>x[3].list)"
            await edit_details('פרט בדיקה 1'); v1=await pg.evaluate(VW)
            r[f'{w}: גרסה נשמרה לפני השינוי, בלי פרט חדש ובלי קבצים']= len(v1)==1 and len(v1[0])==1 and v1[0][0]['data'].get('text')=='להזמין תיקון מזגן' and 'details' not in v1[0][0]['data'] and 'files' not in v1[0][0]['data']
            await edit_details('פרט בדיקה 2'); v2=await pg.evaluate(VW)
            r[f'{w}: שמירה שנייה בתוך 5 דקות – בלי גרסה נוספת']= len(v2)==1
            await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
            r[f'{w}: כפתור "גרסאות קודמות" גלוי בחלון העריכה']= await pg.locator('.twin .ebar .verbtn').is_visible()
            r[f'{w}: שורת השמירה לא חורגת מהחלון']= await pg.evaluate("()=>{const b=document.querySelector('.twin .ebar');const q=b.getBoundingClientRect();return [...b.children].every(c=>{const x=c.getBoundingClientRect();return x.left>=q.left-1&&x.right<=q.right+1})}")
            await pg.locator('.twin .ebar .verbtn').click(); await pg.wait_for_timeout(400)
            r[f'{w}: החלון נפתח עם גרסה אחת']= await pg.locator('#verwin .verrow').count()==1
            await pg.locator('#verwin .verrow').first.click(); await pg.wait_for_timeout(200)
            txt=await pg.locator('#verwin .verbody').inner_text()
            r[f'{w}: ההשוואה מראה את "פרטים קבועים"']= 'פרטים קבועים' in txt and 'פרט בדיקה 2' in txt
            await pg.locator('#verwin .vergo').click(); await pg.wait_for_timeout(600)
            last=await pg.evaluate("()=>(window.__w||[]).filter(x=>x[1]==='tasks'&&x[2]==='t1').pop()[3]")
            r[f'{w}: ההחזרה מחקה את הפרט החדש']= 'details' in last and last['details'] is None
            v3=await pg.evaluate(VW)
            r[f'{w}: המצב שלפני ההחזרה נשמר כגרסה']= len(v3)==2 and v3[-1][0]['data'].get('details')=='פרט בדיקה 2'
            r[f'{w}: "בטל" זמין אחרי ההחזרה']= await pg.locator('#toast-undo').is_visible()
            r[f'{w}: אין חלון גרסאות פתוח']= await pg.locator('#verwin').count()==0
            # סיסמה (היזם: "להוסיף" 14/12): שדה שנראה כמו סיסמה לא נשמר בגרסה, ובהחזרה נשאר כמו עכשיו
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            await edit_details('הסיסמה: Abc12345x')
            async def open_top():
                await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
                await pg.locator('.twin .ebar .verbtn').click(); await pg.wait_for_timeout(400)
                await pg.locator('#verwin .verrow').first.click(); await pg.wait_for_timeout(200)
            await open_top(); await pg.locator('#verwin .vergo').click(); await pg.wait_for_timeout(600)
            v4=await pg.evaluate(VW); top=v4[-1][0]['data']
            r[f'{w}: סיסמה לא נשמרה בגרסה']= top.get('hid')==['details'] and 'details' not in top and 'Abc12345x' not in json.dumps(v4,ensure_ascii=False)
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            await open_top(); txt=await pg.locator('#verwin .verbody').inner_text()
            r[f'{w}: בגרסה כתוב שהשדה לא נשמר, ואין מה להחזיר']= 'נראה כמו סיסמה' in txt and await pg.locator('#verwin .vergo').count()==0
            await pg.locator('#verwin .verx').click(); await pg.wait_for_timeout(200)
            r[f'{w}: בלי שגיאות']= not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T110 נכשל:',bad)
        res['T110 גרסאות קודמות של משימה: נשמרת לפני שינוי, נראית בחלון, וחוזרת (IMP-344)']= not bad
    # T111 (IMP-345, שלב 4): חלון העריכה שומר רק את השדות ששינית; עדכון ממקור אחר (מדומה ב-__remote) בשדה אחר נשאר, ובאותו שדה – לא נשמר כלום והודעה.
    # "בטל" מחזיר רק את מה שהפעולה האחרונה שינתה, ושדה שהשתנה מאז ממקור אחר נשאר. 1400 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        UPD="()=>(window.__w||[]).filter(x=>x[0]==='update'&&x[1]==='tasks'&&x[2]==='t1').map(x=>x[3])"
        GET="(k)=>(window.__get('tasks','t1')||{})[k]"
        UPD4=UPD.replace("'t1'","'t4'"); GET4=GET.replace("'t1'","'t4'")
        for w in (1400,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            async def open_edit():
                await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
            async def set_text(v):
                await pg.fill('#edit-text',v)  # השדה בפוקוס, כמו כשמקלידים – ולכן עדכון מבחוץ לא מצייר את החלון מחדש
            # א. שינוי בנושא, ובינתיים עדכון ממקור אחר בפרטים הקבועים
            await open_edit()
            n0=len(await pg.evaluate(UPD)); await set_text('נושא חדש לבדיקה')
            await pg.evaluate("()=>window.__remote('tasks','t1',{details:'עודכן מהמייל'})"); await pg.wait_for_timeout(300)
            await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(500)
            u=await pg.evaluate(UPD)
            r[f'{w}: נשמר רק הנושא']= len(u)==n0+1 and list(u[-1].keys())==['text'] and u[-1]['text']=='נושא חדש לבדיקה'
            r[f'{w}: העדכון מהמייל נשאר']= await pg.evaluate(GET,'details')=='עודכן מהמייל'
            # ב. אותו שדה שונה גם ממקור אחר – לא נשמר כלום, והודעה
            await open_edit()
            n1=len(await pg.evaluate(UPD)); await set_text('נושא שלי')
            await pg.evaluate("()=>window.__remote('tasks','t1',{text:'נושא מהמייל'})"); await pg.wait_for_timeout(300)
            await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(400)
            r[f'{w}: התנגשות באותו שדה – לא נשמר']= len(await pg.evaluate(UPD))==n1 and await pg.evaluate(GET,'text')=='נושא מהמייל'
            r[f'{w}: התנגשות – הודעה גלויה']= await pg.evaluate("()=>[...document.querySelectorAll('.banner[role=alert]')].some(e=>!e.hidden&&e.textContent.includes('באותו שדה'))")
            await pg.focus('#edit-text'); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            # ג. "בטל" מחזיר רק את השינוי האחרון
            # משימה #5 (t4) בלי שלבים: "✓ בוצע" מסיים את כל המשימה
            await pg.evaluate("()=>document.querySelector('#view #task-t4 .bdone').click()"); await pg.wait_for_timeout(400)
            done=await pg.evaluate(GET4,'status')=='done'
            await pg.evaluate("()=>window.__remote('tasks','t4',{details:'עדכון אחרי בוצע'})"); await pg.wait_for_timeout(300)
            n2=len(await pg.evaluate(UPD4))
            await pg.click('#toast-undo'); await pg.wait_for_timeout(400)
            u=await pg.evaluate(UPD4); last=u[-1] if len(u)>n2 else {}
            r[f'{w}: "סיים משימה" נשמר']= done
            r[f'{w}: "בטל" החזיר את המשימה לפתוחות']= await pg.evaluate(GET4,'status')!='done' and last.get('status') not in (None,'done')
            r[f'{w}: "בטל" שמר רק את שדות הפעולה']= bool(last) and 'details' not in last and 'text' not in last
            r[f'{w}: "בטל" לא מחק את העדכון שאחרי']= await pg.evaluate(GET4,'details')=='עדכון אחרי בוצע'
            r[f'{w}: בלי שגיאות']= not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T111 נכשל:',bad)
        res['T111 שמירה רק של מה ששינית, ו"בטל" רק לשינוי האחרון (IMP-345)']= not bad
        await b.close()
    # T112 (IMP-346, שלב 5): שחזור מגיבוי – רשומות לא תקינות לא נכנסות ומוצגות; קובץ חלקי – אזהרה; מה שהורדת ממנו את הסימון לא נוסף;
    # משימה קיימת שסימנת חוזרת למצב שבגיבוי, נשמרת לפניה גרסה קודמת, ושדה שנראה כמו סיסמה נשאר כמו עכשיו; כשל בשמירת המספר הגבוה לא נספר כרשומה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        BK="""()=>{const T=['t0','t1','t2','t3','t4','t5','t6','t7','t8','t9','t10','t11','tin'].map(i=>window.__get('tasks',i)), C=['c1','c2','c3'].map(i=>window.__get('contacts',i));
          T[1].text='טקסט ישן מהגיבוי'; T[2].text='נושא ישן 2'; T[2].details='קוד כניסה Qz7test9Xk';
          T.push({id:'tz',num:30,text:'משימה שנמחקה',status:'open',contact_ids:['cz']},{id:'bad one',text:'x'},{id:'tb2',num:-3,text:'y'},{id:'tb3',text:'z',stages:'abc'},5,{id:'tz',num:31,text:'כפול'},{id:'tw',num:30,text:'מספר כפול בקובץ'});
          C.push({id:'cz',name:'איש קשר שנמחק'});
          return JSON.stringify({kind:'CRM backup',schema_version:1,made:new Date().toISOString(),counts:{tasks:99,contacts:4},meta:{last_num:40},tasks:T,contacts:C})}"""
        PICK="(k)=>{const l=[...document.querySelectorAll('#restbody .rpick')].find(x=>x.textContent.includes(k)); const i=l&&l.querySelector('input'); if(!i) return false; i.click(); return i.checked}"
        for w in (1400,390):
            pg,eq=await page(b,H,w=w)
            bk=(await pg.evaluate(BK)).encode()
            await pg.evaluate("()=>{window.__w=[]}")
            await pg.set_input_files('#restore-in',files=[{'name':'b.json','mimeType':'application/json','buffer':bk}]); await pg.wait_for_timeout(300)
            txt=await pg.inner_text('#restbody')
            r[f'{w}: אזהרה על קובץ חלקי']='ייתכן שהקובץ לא נשמר עד הסוף' in txt
            r[f'{w}: 5 רשומות לא תקינות מוצגות']='5 רשומות בקובץ לא תקינות ולא יתווספו' in txt and 'מזהה לא תקין' in txt and 'מופיע פעמיים בקובץ' in txt
            r[f'{w}: מספר שכפול בקובץ לא נוסף']='מספר כפול בקובץ' in await pg.text_content('#restbody') and '1 משימות לא יתווספו' in txt  # הרשימה סגורה – inner_text לא כולל אותה
            r[f'{w}: ליד משימה ששונתה כתוב מה שונה']='שונה: נושא' in txt
            r[f'{w}: כפתור מתחיל עם 2']=(await pg.inner_text('#rest-go')).strip()=='➕ הוסף את החסרים (2)'
            r[f'{w}: לכל סימון יש מזהה']=await pg.evaluate("()=>[...document.querySelectorAll('#restbody input')].every(x=>/^HDR-7[12]$/.test(x.dataset.cid||''))")
            r[f'{w}: הסרת סימון מאיש הקשר']=await pg.evaluate(PICK,'איש קשר שנמחק') is False
            r[f'{w}: סימון משימה 2 ו-3 להחזרה']=await pg.evaluate(PICK,'#2 ') and await pg.evaluate(PICK,'#3 ')
            r[f'{w}: הכפתור סופר את מה שסומן']=(await pg.inner_text('#rest-go')).strip()=='♻️ שחזר את מה שסימנת (3)'
            ov=await pg.evaluate("()=>{const B=document.querySelector('#restwin .logbox').getBoundingClientRect();return B.right<=innerWidth+1&&B.left>=-1&&[...document.querySelectorAll('#restwin .logbox *')].every(e=>{const q=e.getBoundingClientRect();return !q.width||(q.left>=B.left-1&&q.right<=B.right+1)})}")
            r[f'{w}: בלי חריגה']=ov
            r[f'{w}: לפני האישור לא נכתב כלום']=await pg.evaluate("()=>!(window.__w||[]).length")
            await pg.click('#rest-go'); await pg.wait_for_timeout(600)
            W=await pg.evaluate("()=>(window.__w||[]).map(x=>[x[0],x[1],x[2],x[1]==='versions'?null:x[3]])")
            sets=sorted((x[1],x[2]) for x in W if x[0]=='set' and x[1]!='versions')
            r[f'{w}: נוספה רק המשימה (ואיש הקשר לא)']=sets==[('meta','numbers'),('tasks','tz')]
            ups={x[2]:x[3] for x in W if x[0]=='update' and x[1]=='tasks'}
            r[f'{w}: משימה 2 חזרה לנושא שבגיבוי']=ups.get('t1')=={'text':'טקסט ישן מהגיבוי'}
            r[f'{w}: במשימה 3 שדה שנראה כמו סיסמה לא נכתב']=ups.get('t2')=={'text':'נושא ישן 2'}
            r[f'{w}: נשמרה גרסה קודמת לפני ההחזרה']=sorted(x[2] for x in W if x[0]=='set' and x[1]=='versions')==['t1','t2']
            r[f'{w}: שום רשומה לא תקינה לא נכתבה']=not any(x[2] in ('bad one','tb2','tb3','tw') for x in W)
            tt=await pg.inner_text('#toast')
            r[f'{w}: ההודעה סופרת נכון']='נוספו 1.' in tt and '2 משימות הוחזרו' in tt and 'סיסמה נשארו כמו עכשיו' in tt
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        # כשל בשמירת המספר הגבוה: נוספו 2 (המשימה ואיש הקשר), והכשל מוצג לחוד ולא נספר כרשומה
        pg,eq=await page(b,H,w=1400)
        bk=(await pg.evaluate(BK)).encode()
        await pg.evaluate("()=>{window.__w=[]; window.__failSet=(n)=>n==='meta'}")
        await pg.set_input_files('#restore-in',files=[{'name':'b.json','mimeType':'application/json','buffer':bk}]); await pg.wait_for_timeout(300)
        await pg.click('#rest-go'); await pg.wait_for_timeout(500)
        tt=await pg.inner_text('#toast')
        r['כשל במספר הגבוה: נוספו 2, והכשל לחוד']='נוספו 2.' in tt and 'המספר הגבוה של המשימות לא נשמר' in tt and 'חלק לא נשמרו' not in tt
        r['כשל במספר הגבוה: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T112 נכשל:',bad)
        res['T112 שחזור מגיבוי: בדיקת הקובץ, ספירה נכונה, החזרת משימה למצב שבגיבוי (IMP-346)']= not bad
        await b.close()
    # T113 (פער 3 בסקירה, מוגן ב. – בדיקה בלבד, בלי שינוי ברכיב): שתי לשוניות יוצרות משימות באותו זמן על אותו מונה במאגר.
    # עובר: כל המספרים ניתנו, אין כפולים, והמונה במאגר שווה לגבוה ביותר. כשל בשמירת המונה – לא ניתן מספר (לא יוצרים משימה בלי מספר).
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}; import time as _t
            DB={'numbers':{'last_num':20}}; LOCK={}
            async def sdb(op,id,d):
                now=_t.time()*1000
                if op=='get': v=DB.get(id); return json.loads(json.dumps(v)) if v is not None else None
                if op=='set': DB[id]=json.loads(json.dumps(d)); return None
                if op=='update': DB.setdefault(id,{}).update(d); return None
                if op=='delete': DB.pop(id,None); return None
                if op=='acquire':
                    h=LOCK.get(id)
                    if h and h[1]>now and h[0]!=d.get('holder'): return {'acquired':False}
                    LOCK[id]=(d.get('holder'),now+(d.get('ttlMs') or 1000)); return {'acquired':True}
            pgs=[]
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e,errs=errs:errs.append(str(e)))
                await pg.expose_function('__sdb',sdb)
                await pg.route('**/*', lambda rq: rq.fulfill(body=H,content_type='text/html') if rq.request.url.startswith('https://t.test/app') else rq.abort())
                await pg.goto('https://t.test/app'); await pg.wait_for_timeout(500); pgs.append((pg,errs))
            # יצירה דרך השורה הראשית (כמו המשתמש): כל לשונית יוצרת 4 משימות בזמן שהשנייה יוצרת. המספרים נקראים ממה שנשמר
            RUN="""async(tag)=>{const sl=ms=>new Promise(r=>setTimeout(r,ms)); const o=[];
              for(let i=0;i<4;i++){const v='משימת מונה '+tag+i; const c=document.getElementById('capture'); c.value=v; c.dispatchEvent(new Event('input',{bubbles:true}));
                document.getElementById('capture-form').requestSubmit();
                let x=null; for(let k=0;k<40&&!x;k++){await sl(100); x=window.__all('tasks').find(t=>t.text===v)} o.push(x?x.num:null)}
              return o}"""
            got=await asyncio.gather(*[pg.evaluate(RUN,'ל'+str(i)) for i,(pg,_) in enumerate(pgs)])
            nums=[n for g in got for n in g]
            r['כל 8 המספרים ניתנו']=len(nums)==8 and all(isinstance(n,int) for n in nums)
            r['אין מספר כפול בין שתי הלשוניות']=len(set(nums))==len(nums)
            r['המונה במאגר שווה לגבוה ביותר']=DB['numbers']['last_num']==max([n for n in nums if isinstance(n,int)] or [0])
            pg,_=pgs[0]
            await pg.evaluate("()=>{window.__failSet=(n,id)=>n==='meta'}")
            r['כשל בשמירת המונה – לא נוצרת משימה']=await pg.evaluate("""async()=>{const n0=window.__all('tasks').length; const c=document.getElementById('capture'); c.value='משימה בכשל מונה'; c.dispatchEvent(new Event('input',{bubbles:true}));
              document.getElementById('capture-form').requestSubmit(); await new Promise(r=>setTimeout(r,1500)); return window.__all('tasks').length===n0&&!window.__all('tasks').some(t=>t.text==='משימה בכשל מונה')}""")
            r['אין שגיאות בדף']=not any(e for _,e in pgs)
            bad=[k for k,v in r.items() if not v]
            if bad: print('T113 נכשל:',bad,nums)
            res['T113 שתי לשוניות על אותו מונה: אין מספר כפול, כשל בשמירה – לא נוצרת משימה (פער 3)']= not bad
            await b.close()
    except Exception as e:
        print('T113 קרס:',str(e)[:300]); res['T113 שתי לשוניות על אותו מונה: אין מספר כפול, כשל בשמירה – לא נוצרת משימה (פער 3)']=False
    # T114 (פער 1 בסקירה): תרגיל שחזור מלא – גיבוי מכלי עם נתונים בכמות אמיתית, שחזור לכלי ריק, והשוואה של כל ערך בכל רשומה.
    # עובר: כל המשימות ואנשי הקשר נכנסו, אין אף שדה שונה או חסר (חוץ מרשימה כתובה של שדות שלא נשמרים בגיבוי), והמונה לא ירד.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            HH=H.replace('<script>'+STUB,'<script>window.__heavy=1</script><script>'+STUB,1)
            pa,ea=await page(b,HH,w=1400); await pa.evaluate("()=>{window.__dlOn=true}")
            await pa.evaluate("()=>{const m=document.getElementById('more-btn');m&&m.click()}"); await pa.wait_for_timeout(200)
            await pa.evaluate("()=>document.getElementById('backup-btn').click()"); await pa.wait_for_timeout(600)
            raw=await pa.evaluate("()=>{const d=(window.__dl||[]).at(-1);return d?d.data:null}")
            j=json.loads(raw) if raw else None
            r['הגיבוי נוצר']=bool(j) and len(j.get('tasks',[]))>30 and len(j.get('contacts',[]))>20
            HE=H.replace('<script>'+STUB,'<script>window.__emptyDB=1</script><script>'+STUB,1)
            pb,eb=await page(b,HE,w=1400)
            r['הכלי הריק ריק']=await pb.evaluate("()=>document.querySelectorAll('#view li.item').length")==0
            if j:
                await pb.set_input_files('#restore-in',files=[{'name':'b.json','mimeType':'application/json','buffer':raw.encode()}]); await pb.wait_for_timeout(400)
                await pb.click('#rest-go'); await pb.wait_for_timeout(1500)
                SKIP={'files'}  # תוכן קבצים מצורפים לא נשמר בקובץ הגיבוי (נשמר בנפרד בדרייב, IMP-327); מטא-דאטה של הקבצים כן נבדקת למטה
                diffs=[]
                for coll in ('tasks','contacts'):
                    for rec in j[coll]:
                        got=await pb.evaluate("([c,i])=>window.__get(c,i)",[coll,rec['id']])
                        if got is None: diffs.append(coll+':'+rec['id']+' חסר'); continue
                        for k in set(rec)|set(got):
                            if k in SKIP: continue
                            if json.dumps(rec.get(k),sort_keys=True,ensure_ascii=False)!=json.dumps(got.get(k),sort_keys=True,ensure_ascii=False): diffs.append(coll+':'+rec['id']+'.'+k)
                        if 'files' in rec:
                            meta=lambda L:[{x:f.get(x) for x in ('name','size','type')} for f in (L or [])]
                            if meta(rec['files'])!=meta(got.get('files')): diffs.append(coll+':'+rec['id']+'.files(שם/גודל)')
                r['אין הבדל באף ערך ('+str(len(diffs))+')']=not diffs
                if diffs: print('T114 הבדלים:',diffs[:15])
                nn=await pb.evaluate("async()=>{const r=await claude.use('db'); const d=await r.collection('meta').doc('numbers').get(); return d.exists?d.data().last_num:null}")
                r['המונה לא ירד']=isinstance(nn,int) and nn>=int((j.get('meta') or {}).get('last_num') or 0)
            r['אין שגיאות בדף']=not ea and not eb
            bad=[k for k,v in r.items() if not v]
            if bad: print('T114 נכשל:',bad)
            res['T114 תרגיל שחזור: גיבוי מלא לכלי ריק, כל ערך זהה (פער 1)']= not bad
            await b.close()
    except Exception as e:
        print('T114 קרס:',str(e)[:300]); res['T114 תרגיל שחזור: גיבוי מלא לכלי ריק, כל ערך זהה (פער 1)']=False
    # צילום מסך כשבדיקה נכשלת: נשמר בתיקיית tests ועולה עם תוצאות הריצה (demo-and-screenshots), כדי לראות את הכשל ולא רק לקרוא עליו
    async def failshot(pg,name):
        try: await pg.screenshot(path=f'fail_{name}.png')
        except Exception: pass
    async def has(pg,sel): return await pg.locator(sel).count()>0
    # T115 (BOX-63, דיווח היזם 16/12/2026): משימה חדשה מכרטיס איש קשר; בחלון העריכה "➕ איש קשר חדש" ו"צור ושייך", ובחירה שלו ב"מול מי".
    # השמירה של איש הקשר החדש מעדכנת את רשימת אנשי הקשר (באחסון האמיתי – מיד; כאן מדומה ב-__remote). עובר: אחרי "שמור" איש הקשר החדש
    # נשאר במשימה (contact_ids) יחד עם מי שממנו נוצרה, הנושא ששונה לפני כן לא אבד, ובכרטיס של איש הקשר החדש ובשורה שלו ברשימה – "משימה אחת".
    # ובנוסף, כמו המשימה שכבר נשמרה אצל היזם: איש קשר שהוא רק "מול מי" (לא ב-contact_ids) – המשימה מופיעה בכרטיס שלו, במונה ובסינון "N משימות".
    # כל צעד נבדק לפני הלחיצה, כך שבגרסה עם התקלה הבדיקה נכשלת בצעד הנכון (ולא נתקעת), ומצלמת את כרטיס איש הקשר.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); NM='גוף בדיקה '+str(w); TX='משימה מכרטיס איש קשר '+str(w)
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
                await pg.click('#view #ccard-c2 .addpop .cnewbtn'); await pg.wait_for_timeout(250)
                await pg.fill('#cnew-c2',TX); await pg.press('#cnew-c2','Enter'); await pg.wait_for_timeout(700)
                tid=await pg.evaluate("(x)=>{const t=window.__all('tasks').find(t=>t.text===x);return t?t.id:null}",TX)
                r[f'{w}: המשימה נוצרה ונפתח חלון העריכה']=bool(tid) and await pg.locator('.twin #edit-text').count()==1
                await pg.fill('.twin #edit-text',TX+' שונה')
                await pg.click('.twin .efold .foldbtn.fc'); await pg.wait_for_timeout(250)
                await pg.click('.twin .ctside.ed .ct-add'); await pg.wait_for_timeout(200)
                await pg.click('.twin .ctside.ed .addpop #ct-new'); await pg.wait_for_timeout(250)
                await pg.fill('.twin #nc-name',NM)
                await pg.click('.twin .ctside.ed .lnrow button:has-text("צור ושייך")'); await pg.wait_for_timeout(300)
                cid=await pg.evaluate("(n)=>{const c=window.__all('contacts').find(c=>c.name===n);return c?c.id:null}",NM)
                r[f'{w}: איש הקשר החדש נשמר']=bool(cid)
                # האחסון מודיע על השינוי באנשי הקשר (כמו האחסון האמיתי אחרי ref.set)
                await pg.evaluate("()=>window.__remote('contacts','__none__',{})"); await pg.wait_for_timeout(400)
                r[f'{w}: איש הקשר החדש עדיין בחלון אחרי העדכון']=await pg.evaluate("(n)=>[...document.querySelectorAll('.twin .ctside.ed .ctlinked .lnbtn')].some(b=>b.textContent.includes(n))",NM)
                if await has(pg,'.twin .vsrow .fdd-btn'):
                    await pg.click('.twin .vsrow .fdd-btn'); await pg.wait_for_timeout(250)
                ok=await has(pg,f'.twin .vsrow .fdd-o:has-text("{NM}")'); r[f'{w}: איש הקשר החדש ברשימת "מול מי"']=ok
                if ok: await pg.click(f'.twin .vsrow .fdd-o:has-text("{NM}")'); await pg.wait_for_timeout(250)
                else: await pg.keyboard.press('Escape'); await pg.wait_for_timeout(150)
                await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(600)
                t=await pg.evaluate("(i)=>window.__get('tasks',i)",tid) or {}
                r[f'{w}: אחרי "שמור" איש הקשר החדש במשימה, יחד עם המקורי']=bool(cid) and cid in (t.get('contact_ids') or []) and 'c2' in (t.get('contact_ids') or [])
                r[f'{w}: "מול מי" נשמר']=bool(cid) and t.get('vs_id')==cid
                r[f'{w}: הנושא ששונה לפני כן נשמר']=t.get('text')==TX+' שונה'
                if not cid:
                    await failshot(pg,f'T115_{w}'); r[f'{w}: בלי שגיאות']=not eq; await pg.close(); continue
                await tab(pg,'אנשי קשר'); await csel(pg,cid)
                CNT="(i)=>{const k=document.querySelector('#view #ccard-'+CSS.escape(i)+' .ctasks, #view #ccard-'+CSS.escape(i)+' .cnone');const n=document.querySelector('#view #crow-'+CSS.escape(i)+' .crc');return [k?k.textContent:'',n?n.textContent:'']}"
                if await has(pg,f'#view #ccard-{cid} .foldbtn.ft'):
                    await pg.click(f'#view #ccard-{cid} .foldbtn.ft'); await pg.wait_for_timeout(250)
                v=await pg.evaluate(CNT,cid)
                r[f'{w}: בכרטיס איש הקשר החדש – משימה אחת (נמצא: {v[0] or "כלום"}, במונה: {v[1] or "כלום"})']=v[0]=='משימה אחת' and v[1]=='1'
                if not (v[0]=='משימה אחת' and v[1]=='1'): await failshot(pg,f'T115_{w}_new_contact_card')
                # כמו המשימה שכבר נשמרה אצל היזם: איש הקשר רק ב"מול מי", לא ברשימת אנשי הקשר של המשימה
                await pg.evaluate("([t,c])=>window.__remote('tasks',t,{contact_ids:['c2'],vs_id:c})",[tid,cid]); await pg.wait_for_timeout(400)
                await csel(pg,cid)
                if not await has(pg,f'#view #ccard-{cid} .ctasks, #view #ccard-{cid} .cnone'):
                    await pg.click(f'#view #ccard-{cid} .foldbtn.ft'); await pg.wait_for_timeout(250)
                v=await pg.evaluate(CNT,cid)
                ok=v[0]=='משימה אחת' and v[1]=='1'
                r[f'{w}: רק "מול מי" – בכרטיס משימה אחת (נמצא: {v[0] or "כלום"}, במונה: {v[1] or "כלום"})']=ok
                if not ok: await failshot(pg,f'T115_{w}_vs_only_card')
                if await has(pg,f'#view #ccard-{cid} .ctasks'):
                    await pg.click(f'#view #ccard-{cid} .ctasks'); await pg.wait_for_timeout(400)
                    r[f'{w}: "משימה אחת" מציג את המשימה']=await pg.evaluate("(i)=>{const L=[...document.querySelectorAll('#view li.item')];return L.some(e=>e.id==='task-'+i)&&L.every(e=>e.id==='task-'+i)}",tid)
                else: r[f'{w}: "משימה אחת" מציג את המשימה (אין קישור למשימות בכרטיס)']=False
                r[f'{w}: הנתונים לא השתנו בתצוגה']=(await pg.evaluate("(i)=>window.__get('tasks',i).contact_ids",tid))==['c2']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T115 נכשל:',bad)
            res['T115 איש קשר חדש מחלון העריכה נשאר במשימה, ו"מול מי" נספר בכרטיס איש הקשר (BOX-63)']= not bad
            await b.close()
    except Exception as e:
        print('T115 קרס:',str(e)[:400]); res['T115 איש קשר חדש מחלון העריכה נשאר במשימה, ו"מול מי" נספר בכרטיס איש הקשר (BOX-63)']=False
    # T116 (היזם 16/12/2026: "יש טקסט מתחת הרשימה הנפתחת"): כל רשימה נפתחת – למעלה מכל מה שמתחתיה, על כל השטח שלה, עם רקע אטום.
    # הבדיקה דוגמת 49 נקודות בתוך הרשימה ובודקת שהרכיב העליון בכל נקודה שייך לרשימה. שמות שדות (תוויות) לא מקבלים לחיצות (pointer-events:none),
    # ולכן לפני הדגימה כל הרכיבים מקבלים לחיצות – אחרת תווית שמצוירת מעל הרשימה לא הייתה נתפסת. בחלון העריכה ובכרטיס איש קשר, במחשב ובטלפון.
    # חלון העריכה נפתח כמו אצל המשתמש: "כל הפתוחות" ← "פתח" באריח הראשון. כשרשימה מכוסה – צילום מסך שלה.
    TOP=r"""(sel)=>{const p=document.querySelector(sel); if(!p) return 'הרשימה לא נפתחה';
      const bg=getComputedStyle(p).backgroundColor, m=bg.match(/rgba?\(([^)]+)\)/), a=m?(m[1].split(',').length<4?1:parseFloat(m[1].split(',')[3])):0;
      if(a<1) return 'רקע לא אטום: '+bg;
      const rad=parseFloat(getComputedStyle(p).borderTopLeftRadius)||0, ins=3+Math.ceil(rad*0.3); /* הפינות המעוגלות: נקודה 3px מהפינה של עיגול ברדיוס 10 נופלת על קו העיגול עצמו, ו-Chrome מחזיר את מה שמתחת. מרחיקים מהפינה לפי הרדיוס */
      const r=p.getBoundingClientRect(), x0=Math.max(r.left,0)+ins, x1=Math.min(r.right,innerWidth)-ins, y0=Math.max(r.top,0)+ins, y1=Math.min(r.bottom,innerHeight)-ins;
      if(x1<=x0||y1<=y0) return 'הרשימה מחוץ למסך';
      const st=document.createElement('style'); st.textContent='*{pointer-events:auto!important}'; document.head.append(st);
      const bad=[]; for(let i=0;i<=6;i++) for(let j=0;j<=6;j++){const e=document.elementFromPoint(x0+(x1-x0)*i/6,y0+(y1-y0)*j/6); if(!e||!p.contains(e)) bad.push(e?(e.tagName+'.'+String(e.className||'')+' '+String(e.textContent||'').trim().slice(0,20)):'כלום')}
      const chain=n=>{const o=[];for(let x=n;x&&x!==document.documentElement;x=x.parentElement){const c=getComputedStyle(x);if(c.zIndex!=='auto'||c.position==='fixed'||c.position==='sticky'||c.transform!=='none'||c.contain!=='none'||c.isolation==='isolate')o.push(x.tagName+'.'+String(x.className||'').trim().split(/\s+/).slice(0,2).join('.')+'['+c.position+' z'+c.zIndex+']')}return o.slice(0,5).join('<')};
      let why=''; if(bad.length){for(let i=0;i<=6&&!why;i++)for(let j=0;j<=6&&!why;j++){const x=x0+(x1-x0)*i/6,y=y0+(y1-y0)*j/6,e=document.elementFromPoint(x,y);if(e&&!p.contains(e))why=' @'+Math.round(x)+','+Math.round(y)+' רשימה '+Math.round(r.left)+','+Math.round(r.top)+','+Math.round(r.width)+'x'+Math.round(r.height)+' מסך '+innerWidth+'x'+innerHeight+' | מעל: '+chain(e)+' | הרשימה: '+chain(p)}}
      st.remove(); return bad.length?'מכוסה ב-'+bad.length+' נקודות: '+[...new Set(bad)].slice(0,3).join(' | ')+why:''}"""
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                async def chk(nm,sel):
                    v=await pg.evaluate(TOP,sel); r[f'{w}: {nm}{(" – "+v) if v else ""}']=not v
                    if v and v!='הרשימה לא נפתחה': await failshot(pg,f'T116_{w}_{len(r)}')
                await tab(pg,'כל הפתוחות')
                await edit(pg,'#view section.group li.item.cardrow.tile'); await pg.wait_for_timeout(600)
                r[f'{w}: חלון העריכה נפתח']=await has(pg,'.twin .vsrow')
                for nm,btn,pop in (('חלון העריכה, "מול מי"','.twin .vsrow .fdd-btn','.twin .vsrow .fdd-pop'),('חלון העריכה, "עבור מי"','.twin .forpick .fdd-btn','.twin .forpick .fdd-pop')):
                    if await has(pg,btn): await pg.click(btn); await pg.wait_for_timeout(250)
                    await chk(nm,pop)
                    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(150)
                if await has(pg,'.twin .efold .foldbtn.fc'): await pg.click('.twin .efold .foldbtn.fc'); await pg.wait_for_timeout(250)
                if await has(pg,'.twin .ctside.ed .ct-add'): await pg.click('.twin .ctside.ed .ct-add'); await pg.wait_for_timeout(200)
                await chk('חלון העריכה, "＋ הוסף" באנשי קשר','.twin .ctside.ed .addpop')
                if await has(pg,'.twin .ctside.ed .addpop button:has-text("שייך איש קשר קיים")'):
                    await pg.click('.twin .ctside.ed .addpop button:has-text("שייך איש קשר קיים")'); await pg.wait_for_timeout(250)
                await chk('חלון העריכה, רשימת אנשי הקשר לשיוך','.twin .ctside.ed .addpop')
                await pg.keyboard.press('Escape'); await pg.wait_for_timeout(150)
                await pg.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x');if(x)x.click()}"); await pg.wait_for_timeout(250)
                await pg.evaluate("()=>{const x=document.querySelector('.xask .xa-drop');if(x)x.click()}"); await pg.wait_for_timeout(200)
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if not await has(pg,'#view #ccard-c2 .ct-tadd'):
                    await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
                await chk('כרטיס איש קשר, "＋ הוסף"','#view #ccard-c2 .addpop')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T116 נכשל:',bad)
            res['T116 כל רשימה נפתחת מעל מה שמתחתיה, עם רקע אטום (בלי טקסט שחודר)']= not bad
            await b.close()
    except Exception as e:
        print('T116 קרס:',str(e)[:400]); res['T116 כל רשימה נפתחת מעל מה שמתחתיה, עם רקע אטום (בלי טקסט שחודר)']=False
    # T117 (CNT-2, היזם 16/12/2026: "זה רק כותב את מס' המשימות ללא הנושא שלהם... זה צריך להיות כמו [HDR-4]"): בכרטיס איש קשר, מתחת ל"N משימות" –
    # שורה לכל משימה פתוחה, עם המספר והנושא שלה (כמו רשימת התוצאות של שדה היצירה / החיפוש), ומספר השורות שווה ל-N. לחיצה על שורה מציגה את המשימה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if not await has(pg,'#view #ccard-c2 .ctasks'):
                    await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                v=await pg.evaluate("""()=>{const k=document.querySelector('#view #ccard-c2 .ctasks'); const n=k?(k.textContent==='משימה אחת'?1:parseInt(k.textContent)):0;
                  const it=[...document.querySelectorAll('#view #ccard-c2 .ctlist .ritem')].map(e=>e.textContent.trim());
                  const T=window.__all('tasks'); const ok=it.length>0&&it.every(s=>T.some(t=>s==='#'+t.num+' '+t.text&&((t.contact_ids||[]).includes('c2')||t.vs_id==='c2')));
                  return {n,c:it.length,ok,vis:it.length?getComputedStyle(document.querySelector('#view #ccard-c2 .ctlist')).display!=='none':false}}""")
                r[f'{w}: שורה לכל משימה ({v["c"]} שורות, ובכרטיס כתוב {v["n"]})']=v['n']>=2 and v['c']==v['n'] and v['vis']
                r[f'{w}: בכל שורה המספר והנושא של משימה של איש הקשר']=v['ok']
                if not v['c']: await failshot(pg,f'T117_{w}')
                if await has(pg,'#view #ccard-c2 .ctlist .ritem'):
                    tid=await pg.evaluate("()=>{const e=document.querySelector('#view #ccard-c2 .ctlist .ritem');const m=e&&e.textContent.match(/^#(\\d+)/);const t=m&&window.__all('tasks').find(t=>String(t.num)===m[1]);return t?t.id:null}")
                    await pg.click('#view #ccard-c2 .ctlist .ritem >> nth=0'); await pg.wait_for_timeout(700)
                    r[f'{w}: לחיצה על שורה מציגה את המשימה']=bool(tid) and await pg.evaluate("(i)=>{const e=document.getElementById('task-'+i);if(!e)return false;const q=e.getBoundingClientRect();return q.height>0&&q.bottom>0&&q.top<innerHeight}",tid)
                else: r[f'{w}: לחיצה על שורה מציגה את המשימה (אין שורות)']=False
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T117 נכשל:',bad)
            res['T117 בכרטיס איש קשר – רשימת המשימות עם המספר והנושא, כמו HDR-4 (CNT-2)']= not bad
            await b.close()
    except Exception as e:
        print('T117 קרס:',str(e)[:400]); res['T117 בכרטיס איש קשר – רשימת המשימות עם המספר והנושא, כמו HDR-4 (CNT-2)']=False
    # T118 (HDR-4, היזם 16/12/2026: "הקלדתי ... זה כותב לי נמצא איש קשר, למרות שזה מקושר למשימה"): חיפוש לפי שם של איש קשר בשדה היצירה / החיפוש
    # מציג גם את המשימות שמקושרות אליו – ברשימת אנשי הקשר של המשימה או ב"מול מי" – ו"N משימות" פותח רשימה של אותן משימות בדיוק.
    # כמו בשאר החיפוש: גם משימה שהסתיימה מופיעה, בסוף ועם "בוצעה". הנתונים: איש קשר עם שם שלא מופיע באף משימה, ושתי משימות מקושרות אליו.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                ids=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.status!=='inbox');
                  for(const t of window.__all('tasks')) window.__remote('tasks',t.id,{contact_ids:(t.contact_ids||[]).filter(i=>i!=='c2'),vs_id:t.vs_id==='c2'?null:(t.vs_id||null)});
                  window.__remote('contacts','c2',{name:'נטע חיפושית'});
                  window.__remote('tasks',T[0].id,{contact_ids:['c2']}); window.__remote('tasks',T[1].id,{contact_ids:['c1'],vs_id:'c2'});
                  return [T[0].id,T[1].id]}""")
                await pg.wait_for_timeout(400)
                await pg.fill('#capture','נטע חיפושית'); await pg.wait_for_timeout(600)
                v=await pg.evaluate("""(ids)=>{const T=ids.map(i=>window.__get('tasks',i)); const box=document.getElementById('cmd-res');
                  const it=box&&!box.hidden?[...box.querySelectorAll('.ritem')].map(e=>e.textContent.trim()):[]; const hd=box&&box.querySelector('.rhead')?box.querySelector('.rhead').textContent:'';
                  return {hd,miss:T.filter(t=>!it.some(s=>s.startsWith('#'+t.num+' '))).map(t=>'#'+t.num), c:it.some(s=>s.includes('נטע חיפושית'))}}""",ids)
                r[f'{w}: בתוצאות שתי המשימות של איש הקשר (חסרות: {v["miss"] or "אין"}; כותרת: {v["hd"]})']=not v['miss'] and '2 משימות' in v['hd']
                r[f'{w}: וגם איש הקשר עצמו']=v['c']
                if v['miss']: await failshot(pg,f'T118_{w}')
                if await has(pg,'#cmd-res .rhead .tlink:has-text("משימות")'):
                    await pg.click('#cmd-res .rhead .tlink:has-text("משימות")'); await pg.wait_for_timeout(600)
                    L=await pg.evaluate("()=>[...document.querySelectorAll('#view section.group li.item')].map(e=>e.id)")
                    r[f'{w}: "2 משימות" פותח רשימה של אותן שתיים ({len(L)} ברשימה)']=sorted(L)==sorted('task-'+i for i in ids)
                else: r[f'{w}: "2 משימות" פותח רשימה של אותן שתיים (אין קישור)']=False
                # דוח המבקר על 285: חיפוש של ספרות הביא את המשימות של כל איש קשר שהטלפון שלו מכיל אותן. ההרחבה רק לפי שם איש הקשר.
                await pg.evaluate("()=>{const c=document.getElementById('capture'); if(c){c.value='';c.dispatchEvent(new Event('input',{bubbles:true}))}}"); await pg.wait_for_timeout(300)
                q=await pg.evaluate("""(ids)=>{const T=ids.map(i=>window.__get('tasks',i)); const own=T.map(t=>String(t.num)+' '+String(t.text||'')+' '+String(t.notes||'')).join(' ');
                  const X=window.__all('tasks').find(t=>!ids.includes(t.id)&&t.num&&!own.includes(String(t.num)));
                  const d=[...'0123456789'].find(ch=>!own.includes(ch));
                  window.__remote('contacts','c2',{phone:'05'+(X?X.num:'')+(d||'')+'7'});
                  return {n:X?String(X.num):'',d:d||''}}""",ids)
                await pg.wait_for_timeout(300)
                for nm,val in (('מספר משימה',q['n']),('ספרה אחת',q['d'])):
                    if not val: r[f'{w}: חיפוש {nm} – אין ערך מתאים בנתונים']=False; continue
                    await pg.fill('#capture',val); await pg.wait_for_timeout(600)
                    bad_=await pg.evaluate("""(ids)=>{const T=ids.map(i=>window.__get('tasks',i)); const box=document.getElementById('cmd-res');
                      const it=box&&!box.hidden?[...box.querySelectorAll('.ritem')].map(e=>e.textContent.trim()):[];
                      return T.filter(t=>it.some(s=>s.startsWith('#'+t.num+' '))).map(t=>'#'+t.num)}""",ids)
                    r[f'{w}: חיפוש {nm} ("{val}") לא מביא משימות של איש קשר רק בגלל הטלפון שלו (הופיעו: {bad_ or "אין"})']=not bad_
                    if bad_: await failshot(pg,f'T118_{w}_{nm}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T118 נכשל:',bad)
            res['T118 חיפוש לפי שם איש קשר בשדה היצירה מציג גם את המשימות שלו (HDR-4)']= not bad
            await b.close()
    except Exception as e:
        print('T118 קרס:',str(e)[:400]); res['T118 חיפוש לפי שם איש קשר בשדה היצירה מציג גם את המשימות שלו (HDR-4)']=False
    # T124 (HDR-4, דוח הבודק הנוסף על 285, 17/12/2026): גם החיפוש הראשי – המסך שנפתח בלחיצה על איש קשר בתוצאות של שדה היצירה –
    # מציג את המשימות שמקושרות לאיש הקשר לפי השם שלו (ברשימת אנשי הקשר של המשימה או ב"מול מי"). קודם הוצג שם רק איש הקשר ("תוצאות חיפוש: 1").
    # וכמו בשדה היצירה: התאמה לטלפון של איש קשר לא מביאה את המשימות שלו.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                ids=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.status!=='inbox');
                  for(const t of window.__all('tasks')) window.__remote('tasks',t.id,{contact_ids:(t.contact_ids||[]).filter(i=>i!=='c2'),vs_id:t.vs_id==='c2'?null:(t.vs_id||null)});
                  window.__remote('contacts','c2',{name:'נטע חיפושית'});
                  window.__remote('tasks',T[0].id,{contact_ids:['c2']}); window.__remote('tasks',T[1].id,{contact_ids:['c1'],vs_id:'c2'});
                  return [T[0].id,T[1].id]}""")
                await pg.wait_for_timeout(400)
                await pg.fill('#capture','נטע חיפושית'); await pg.wait_for_timeout(600)
                ok=await has(pg,'#cmd-res .ritem:has-text("👤 נטע חיפושית")')
                r[f'{w}: איש הקשר בתוצאות של שדה היצירה']=ok
                if ok:
                    await pg.click('#cmd-res .ritem:has-text("👤 נטע חיפושית")'); await pg.wait_for_timeout(600)
                    v=await pg.evaluate("""(ids)=>{const L=[...document.querySelectorAll('#view section.group li.item')].map(e=>e.id);
                      const hd=(document.querySelector('#view .results-head')||{}).textContent||'';
                      return {miss:ids.filter(i=>!L.includes('task-'+i)).map(i=>'#'+window.__get('tasks',i).num),hd,c:!!document.querySelector('#view .sgroup #ccard-c2')}}""",ids)
                    r[f'{w}: בחיפוש הראשי שתי המשימות של איש הקשר (חסרות: {v["miss"] or "אין"}; {v["hd"].strip()[:30]})']=not v['miss']
                    r[f'{w}: וגם כרטיס איש הקשר']=v['c']
                    if v['miss']: await failshot(pg,f'T124_{w}')
                    # טלפון: ספרה שלא מופיעה בשתי המשימות נכנסת לטלפון של איש הקשר, והחיפוש שלה בחיפוש הראשי לא מביא אותן
                    d=await pg.evaluate("""(ids)=>{const own=ids.map(i=>{const t=window.__get('tasks',i);return String(t.num)+' '+String(t.text||'')+' '+String(t.notes||'')}).join(' ');
                      const d=[...'0123456789'].find(ch=>!own.includes(ch)); if(d) window.__remote('contacts','c2',{phone:'05'+d+'7'}); return d||''}""",ids)
                    if d:
                        await pg.evaluate("(q)=>{const s=document.getElementById('search');s.value=q;s.dispatchEvent(new Event('input',{bubbles:true}))}",d); await pg.wait_for_timeout(500)
                        bad_=await pg.evaluate("(ids)=>{const L=[...document.querySelectorAll('#view section.group li.item')].map(e=>e.id);return ids.filter(i=>L.includes('task-'+i)).map(i=>'#'+window.__get('tasks',i).num)}",ids)
                        r[f'{w}: חיפוש ספרה ("{d}") בחיפוש הראשי לא מביא משימות של איש קשר רק בגלל הטלפון (הופיעו: {bad_ or "אין"})']=not bad_
                    else: r[f'{w}: אין ספרה מתאימה בנתונים']=False
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T124 נכשל:',bad)
            res['T124 החיפוש הראשי לפי שם איש קשר מציג גם את המשימות שלו (HDR-4)']= not bad
            await b.close()
    except Exception as e:
        print('T124 קרס:',str(e)[:400]); res['T124 החיפוש הראשי לפי שם איש קשר מציג גם את המשימות שלו (HDR-4)']=False
    # T119–T121 (היזם 16/12/2026, צילומים ברוחב של מחשב צר: "מרוח בלי הגיון ... הX של הסגירה לא נמצא בתוך הכרטיס"). בכל ששת הרוחבים.
    W6=(390,600,768,1024,1280,1800)
    # T119: שורת הלשוניות – בלי גלילה הצידה, וכל לשונית שלמה בתוך השורה ובתוך המסך (קודם: גלילה ו"ה מחכה לך" חתוך). בדף הבית ובאנשי קשר.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            NAV="""()=>{const n=document.getElementById('tabs'), q=n.getBoundingClientRect(), out=[];
              if(n.scrollWidth>n.clientWidth+1) out.push('גלילה הצידה ('+(n.scrollWidth-n.clientWidth)+')');
              for(const t of n.querySelectorAll('button')){const r=t.getBoundingClientRect(); const nm=t.textContent.trim().slice(0,14);
                if(r.left<q.left-1||r.right>q.right+1||r.left<-1||r.right>innerWidth+1) out.push(nm+': מחוץ לשורה');
                else if(t.scrollWidth>t.clientWidth+1) out.push(nm+': טקסט חתוך')}
              return out.join(' | ')}"""
            for w in W6:
                pg,eq=await page(b,H,w=w)
                for nm in ('מה מחכה לך','אנשי קשר'):
                    await tab(pg,nm); v=await pg.evaluate(NAV); r[f'{w} {nm}: שורת הלשוניות שלמה{(" – "+v) if v else ""}']=not v
                    if v: await failshot(pg,f'T119_{w}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T119 נכשל:',bad)
            res['T119 שורת הלשוניות בלי גלילה הצידה ובלי לשונית חתוכה, בכל ששת הרוחבים']= not bad
            await b.close()
    except Exception as e:
        print('T119 קרס:',str(e)[:400]); res['T119 שורת הלשוניות בלי גלילה הצידה ובלי לשונית חתוכה, בכל ששת הרוחבים']=False
    # T120: כל כפתור סגירה (✕) שמוצג – בתוך גבולות החלון שלו ובתוך המסך. החלון: לכרטיס איש קשר – הכרטיס; לחלון משימה – החלון; אחרת – הרכיב שמכיל את ה-✕.
    # בכרטיס איש קשר, בחלון כרטיס משימה, בחלון העריכה, בעריכת איש קשר ובאיש קשר חדש.
    XIN="""()=>{const vis=e=>{const s=getComputedStyle(e);const q=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&q.width>0&&q.height>0};
      const out=[]; for(const x of document.querySelectorAll('.xclose,.tw-x')){ if(!vis(x)) continue;
        const p=x.parentElement; const win=x.classList.contains('tw-x')?x.closest('.twin-box'):(p.classList.contains('cpane')?p.querySelector(':scope>.ccard'):p);
        if(!win) continue; const a=x.getBoundingClientRect(), q=win.getBoundingClientRect();
        if(a.left<q.left-1||a.right>q.right+1||a.top<q.top-1||a.bottom>q.bottom+1) out.push((x.getAttribute('aria-label')||'✕')+' מחוץ ל-'+(win.className||win.tagName).toString().split(' ')[0]);
        else if(a.left<-1||a.right>innerWidth+1||a.top<-1) out.push((x.getAttribute('aria-label')||'✕')+' מחוץ למסך')}
      return out.join(' | ')}"""
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in W6:
                pg,eq=await page(b,H,w=w)
                async def ck(nm):
                    v=await pg.evaluate(XIN); r[f'{w} {nm}{(" – "+v) if v else ""}']=not v
                    if v: await failshot(pg,f'T120_{w}_{len(r)}')
                await tab(pg,'אנשי קשר'); await csel(pg,'c2'); await ck('כרטיס איש קשר')
                if await has(pg,'#view #ccard-c2 .edbtn'):
                    await pg.evaluate("()=>{const b=document.querySelector('#view #ccard-c2 .edbtn');if(b)b.click()}"); await pg.wait_for_timeout(400); await ck('עריכת איש קשר')
                await tab(pg,'אנשי קשר'); await cnew(pg); await pg.wait_for_timeout(400); await ck('איש קשר חדש')
                await tab(pg,'כל הפתוחות'); await peek(pg); await ck('חלון כרטיס משימה')
                await tab(pg,'כל הפתוחות')
                await edit(pg,'#view section.group li.item.cardrow.tile'); await pg.wait_for_timeout(600); await ck('חלון העריכה')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T120 נכשל:',bad)
            res['T120 כל כפתור סגירה (✕) בתוך גבולות החלון שלו, בכל ששת הרוחבים']= not bad
            await b.close()
    except Exception as e:
        print('T120 קרס:',str(e)[:400]); res['T120 כל כפתור סגירה (✕) בתוך גבולות החלון שלו, בכל ששת הרוחבים']=False
    # T121: בלי רוחב מוגזם. שורה ברשימת אנשי הקשר – עד 520 נקודות (קודם: לכל הרוחב, השם בצד אחד והמונה בצד השני);
    # כרטיס איש קשר שנפתח כחלון (עד 899) – עד 760; וכל כפתור עם מסגרת או רקע – לא רחב מ-420 כשהוא יותר מפי 3 מהטקסט שבו
    # (קודם: "ערוך" ו"מחק" נמתחו לכל השורה). בדף הבית, ב"כל הפתוחות", באנשי קשר עם כרטיס פתוח ובחלון העריכה.
    WID=r"""(m)=>{const vis=e=>{const s=getComputedStyle(e);const q=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&q.width>0&&q.height>0&&q.bottom>0&&q.top<innerHeight};
      const out=[]; for(const e of document.querySelectorAll('#view .crow')) if(vis(e)&&e.getBoundingClientRect().width>520) out.push('שורת איש קשר ברוחב '+Math.round(e.getBoundingClientRect().width));
      if(innerWidth<=899) for(const e of document.querySelectorAll('#view .csplit.open .cpane>.ccard')) if(vis(e)&&e.getBoundingClientRect().width>760) out.push('כרטיס איש קשר ברוחב '+Math.round(e.getBoundingClientRect().width));
      const clear=c=>!c||c==='transparent'||/rgba\([^)]*,\s*0\)$/.test(c);
      for(const e of document.querySelectorAll('#view button, #view .btn')){ if(!vis(e)) continue; const s=getComputedStyle(e);
        const framed=(parseFloat(s.borderLeftWidth)>0&&!clear(s.borderLeftColor)&&parseFloat(s.borderRightWidth)>0&&!clear(s.borderRightColor))||!clear(s.backgroundColor);
        if(!framed) continue; const w=e.getBoundingClientRect().width; if(w<=420) continue;
        const rg=document.createRange(); rg.selectNodeContents(e); const tw=rg.getBoundingClientRect().width;
        if(w>3*tw) out.push('כפתור "'+e.textContent.trim().slice(0,16)+'" ברוחב '+Math.round(w)+' לטקסט של '+Math.round(tw))}
      return [...new Set(out)].slice(0,6).join(' | ')}"""
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in W6:
                pg,eq=await page(b,H,w=w)
                async def ck(nm):
                    v=await pg.evaluate(WID,0); r[f'{w} {nm}{(" – "+v) if v else ""}']=not v
                    if v: await failshot(pg,f'T121_{w}_{len(r)}')
                await ck('דף הבית')
                await tab(pg,'כל הפתוחות'); await ck('כל הפתוחות')
                await tab(pg,'אנשי קשר'); await ck('רשימת אנשי הקשר')
                await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'):
                    await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                await ck('כרטיס איש קשר, פעולות')
                await tab(pg,'כל הפתוחות')
                await edit(pg,'#view section.group li.item.cardrow.tile'); await pg.wait_for_timeout(600); await ck('חלון העריכה')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T121 נכשל:',bad)
            res['T121 בלי רוחב מוגזם: שורות אנשי קשר, כרטיס איש קשר וכפתורים, בכל ששת הרוחבים']= not bad
            await b.close()
    except Exception as e:
        print('T121 קרס:',str(e)[:400]); res['T121 בלי רוחב מוגזם: שורות אנשי קשר, כרטיס איש קשר וכפתורים, בכל ששת הרוחבים']=False
    # T125 (שלב 2, משימה א, Issue #5, D-009; דיווח היזם 18/12/2026 במשימה 54): מה שהקלדת ועוד לא שמרת לא נמחק כשמגיע עדכון ברקע (מהמייל או ממכשיר אחר),
    # גם כשהסמן כבר לא בשדה (למשל אחרי לחיצה על כפתור אחר בחלון). ביקורת: כשהסמן בשדה – כבר עובד היום. אחרי "שמור" נשמרים גם מה שהקלדת וגם העדכון שהגיע ברקע.
    # הכללה (חוות דעת בטיחות נתונים 7910793509): גם טופס איש קשר. מקומות נוספים (איש קשר חדש מתוך משימה, הוספת קישור, הערה בשלב) רשומים ב-PR. 1400 ו-390.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            GET="([i,k])=>(window.__get('tasks',i)||{})[k]"
            BLUR="()=>{const a=document.activeElement;if(a&&a.blur)a.blur();return document.activeElement===document.body}"
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                async def open_edit():
                    await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
                # א. ביקורת: הסמן בשדה – הטקסט נשאר (כך זה היום)
                await open_edit(); await pg.fill('#edit-text','טיוטה בפוקוס')
                await pg.evaluate("()=>window.__remote('tasks','t1',{details:'עדכון ברקע 1'})"); await pg.wait_for_timeout(400)
                v=await pg.evaluate("()=>{const e=document.getElementById('edit-text');return e?e.value:null}")
                r[f'{w}: ביקורת – הסמן בשדה, הטקסט נשאר']= v=='טיוטה בפוקוס'
                await pg.focus('#edit-text'); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
                # ב. הסמן יצא מהשדה – הטקסט צריך להישאר, החלון פתוח, ו"שמור" שומר את שניהם
                await open_edit(); await pg.fill('#edit-text','טיוטה שלא נשמרה')
                blurred=await pg.evaluate(BLUR)
                await pg.evaluate("()=>window.__remote('tasks','t1',{details:'עדכון ברקע 2'})"); await pg.wait_for_timeout(400)
                st=await pg.evaluate("()=>{const e=document.getElementById('edit-text');return {open:!!e,val:e?e.value:null}}")
                if not st['val']=='טיוטה שלא נשמרה': await failshot(pg,f'T125_{w}_task')
                r[f'{w}: הסמן יצא מהשדה (תנאי הבדיקה)']= blurred
                r[f'{w}: חלון העריכה עדיין פתוח אחרי העדכון ברקע']= st['open']
                r[f'{w}: הטקסט שהוקלד נשאר אחרי העדכון ברקע (היה: {st["val"]!r})']= st['val']=='טיוטה שלא נשמרה'
                if st['open']:
                    await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(500)
                r[f'{w}: אחרי "שמור" – הנושא שהוקלד נשמר']= await pg.evaluate(GET,['t1','text'])=='טיוטה שלא נשמרה'
                r[f'{w}: אחרי "שמור" – העדכון ברקע לא נדרס']= await pg.evaluate(GET,['t1','details'])=='עדכון ברקע 2'
                # ב2. (T111, חוות דעת בטיחות נתונים 7910793509) אותו שדה השתנה גם ברקע, והסמן לא בשדה: לא נשמר כלום, הודעה, ומה שהוקלד עדיין בחלון
                UPD="()=>(window.__w||[]).filter(x=>x[0]==='update'&&x[1]==='tasks'&&x[2]==='t1').length"
                await open_edit(); await pg.fill('#edit-text','נושא שלי בלי סמן'); await pg.evaluate(BLUR)
                n1=await pg.evaluate(UPD)
                await pg.evaluate("()=>window.__remote('tasks','t1',{text:'נושא מהרקע'})"); await pg.wait_for_timeout(400)
                kept=await pg.evaluate("()=>{const e=document.getElementById('edit-text');return e?e.value:null}")
                if await has(pg,'.twin .ebar .btn.primary'):
                    await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(400)
                r[f'{w}: התנגשות באותו שדה בלי סמן – מה שהוקלד נשאר בחלון (היה: {kept!r})']= kept=='נושא שלי בלי סמן'
                r[f'{w}: התנגשות באותו שדה בלי סמן – לא נשמר כלום']= await pg.evaluate(UPD)==n1 and await pg.evaluate(GET,['t1','text'])=='נושא מהרקע'
                r[f'{w}: התנגשות באותו שדה בלי סמן – הודעה גלויה']= await pg.evaluate("()=>[...document.querySelectorAll('.banner[role=alert]')].some(e=>!e.hidden&&e.textContent.includes('באותו שדה'))")
                if await has(pg,'#edit-text'):
                    await pg.focus('#edit-text'); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
                # ג. הכללה: טופס איש קשר חדש באנשי קשר
                await tab(pg,'אנשי קשר'); await cnew(pg); await pg.wait_for_timeout(300)
                ok=await has(pg,'.cform #c-name')
                r[f'{w}: טופס איש קשר נפתח (תנאי הבדיקה)']= ok
                if ok:
                    await pg.fill('.cform #c-name','שם שלא נשמר'); await pg.evaluate(BLUR)
                    await pg.evaluate("()=>window.__remote('contacts','c1',{role:'עדכון ברקע'})"); await pg.wait_for_timeout(400)
                    cv=await pg.evaluate("()=>{const e=document.querySelector('.cform #c-name');return e?e.value:null}")
                    if cv!='שם שלא נשמר': await failshot(pg,f'T125_{w}_contact')
                    r[f'{w}: טופס איש קשר – השם שהוקלד נשאר אחרי העדכון ברקע (היה: {cv!r})']= cv=='שם שלא נשמר'
                VAL="(s)=>{const e=document.querySelector(s);return e?e.value:null}"
                async def keep(nm,sel,txt,remote):
                    # ממלאים, מוציאים את הסמן, עדכון ברקע, ובודקים שמה שהוקלד נשאר
                    ok=await has(pg,sel); r[f'{w}: {nm} – השדה נפתח (תנאי הבדיקה)']= ok
                    if not ok: await failshot(pg,f'T125_{w}_{len(r)}'); return
                    await pg.fill(sel,txt); await pg.evaluate(BLUR)
                    await pg.evaluate(remote); await pg.wait_for_timeout(400)
                    v=await pg.evaluate(VAL,sel)
                    if v!=txt: await failshot(pg,f'T125_{w}_{len(r)}')
                    r[f'{w}: {nm} – מה שהוקלד נשאר אחרי העדכון ברקע (היה: {v!r})']= v==txt
                RC="()=>window.__remote('contacts','c1',{role:'עדכון ברקע '+Date.now()})"
                RT="()=>window.__remote('tasks','t1',{details:'עדכון ברקע '+Date.now()})"
                if ok: await pg.click('.cform .cf-cancel'); await pg.wait_for_timeout(300)
                # ה. טופס עריכה של איש קשר קיים (אותו .cform, מסלול פתיחה אחר)
                await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)  # "ערוך" נמצא בתיבת הפעולות
                if await has(pg,'#view #ccard-c2 .edbtn'): await pg.click('#view #ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
                await keep('עריכת איש קשר קיים','.cform #c-name','שם בעריכה שלא נשמר',RC)
                if await has(pg,'.cform .cf-cancel'): await pg.click('.cform .cf-cancel'); await pg.wait_for_timeout(300)
                # ז. טיוטת משימה חדשה בכרטיס איש קשר (cDraft, IMP-217)
                await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.ft[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                if await has(pg,'#view #ccard-c2 .ct-tadd'): await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
                if await has(pg,'#view #ccard-c2 .addpop .cnewbtn'): await pg.click('#view #ccard-c2 .addpop .cnewbtn'); await pg.wait_for_timeout(250)
                await keep('טיוטת משימה בכרטיס איש קשר','#cnew-c2','טיוטת משימה שלא נשמרה',RC)
                # ד. איש קשר חדש מתוך חלון העריכה (nc-name)
                await tab(pg,'כל הפתוחות'); await open_edit()
                for sel in ('.twin .efold .foldbtn.fc','.twin .ctside.ed .ct-add','.twin .ctside.ed .addpop #ct-new'):
                    if await has(pg,sel): await pg.click(sel); await pg.wait_for_timeout(250)
                await keep('איש קשר חדש מתוך חלון העריכה','.twin #nc-name','שם חדש שלא נשמר',RT)
                if await has(pg,'#edit-text'): await pg.focus('#edit-text'); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
                # ו. הוספת קישור בכרטיס המשימה (לא בחלון העריכה)
                await peek(pg,'t1')
                for sel in (C+' .foldbtn.fl',C+' .lkbox .addmenu-btn','.addpop-item:has-text("קישור חדש")'):
                    if await has(pg,sel): await pg.locator(sel).first.click(); await pg.wait_for_timeout(200)
                await keep('הוספת קישור בכרטיס','[id^=clk-title-]','קישור שלא נשמר',RT)
                r[f'{w}: בלי שגיאות']= not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T125 נכשל:',bad)
            res['T125 מה שהקלדת ועוד לא שמרת לא נמחק בעדכון ברקע, גם כשהסמן לא בשדה (שלב 2, Issue #5)']= not bad
            await b.close()
    except Exception as e:
        print('T125 קרס:',str(e)[:400]); res['T125 מה שהקלדת ועוד לא שמרת לא נמחק בעדכון ברקע, גם כשהסמן לא בשדה (שלב 2, Issue #5)']=False
    # T126 (בטיחות ב, חוות דעת 7910793509; עדיפות היזם 22/12: "שתי תקלות הבטיחות"): קישור במשימה עם כתובת מסוכנת
    # (javascript:, data:, vbscript:, גם באותיות מעורבות, עם רווח בהתחלה או עם טאב באמצע) לא נהיה קישור לחיץ – בשום מקום שמוצג בו קישור:
    # שורת הקישורים בכרטיס ברשימה, וריבוע "🔗 קישורים" בחלון המשימה. השם או הכתובת עדיין מוצגים כטקסט, כדי שלא ייעלם מידע.
    # קישורים רגילים (https, כתובת בלי סוג, mailto, tel) נשארים לחיצים. כתובת כזו יכולה להגיע מגיבוי, ממכשיר אחר או מנתונים ישנים,
    # כי ההוספה בטופס כבר מוסיפה https:// (normUrl, getLinks).
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            BAD=['javascript:alert(1)','JaVaScRiPt:alert(2)',' javascript:alert(3)','java\tscript:alert(4)','data:text/html,<b>x</b>','vbscript:msgbox(5)']
            GOOD=[('https://ok.example/a','https://ok.example/a'),('ok2.example/b','https://ok2.example/b'),('mailto:a@example.com','mailto:a@example.com'),('tel:+97250000000','tel:+97250000000')]
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                tid=await pg.evaluate("""([bad,good])=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.status!=='inbox')[0];
                  window.__remote('tasks',T.id,{links:[...bad.map((u,i)=>({title:'מסוכן '+i,url:u})),...good.map((g,i)=>({title:'רגיל '+i,url:g[0]}))]});return T.id}""",[BAD,GOOD])
                await pg.wait_for_timeout(500); await tab(pg,'כל הפתוחות')
                chk="""(good)=>{const A=[...document.querySelectorAll('a')];const hrefs=A.map(a=>a.getAttribute('href')).filter(h=>h!=null);
                  const bad=hrefs.filter(h=>/^(javascript|data|vbscript):/i.test(h.replace(/[\u0000-\u0020]/g,'')));
                  const shown=t=>[...document.querySelectorAll('.lnk,.lrow')].some(e=>(e.textContent||'').includes(t));
                  return {bad,okHref:good.filter(g=>hrefs.includes(g[1])).length,shownBad:[0,1,2,3,4,5].filter(i=>shown('מסוכן '+i)).length,
                          shownGood:[0,1,2,3].filter(i=>shown('רגיל '+i)).length}}"""
                await peek(pg,tid); await pg.wait_for_timeout(400)
                fl=pg.locator(C+' .foldbtn.fl')
                if await fl.count(): await fl.first.click(); await pg.wait_for_timeout(400)
                v=await pg.evaluate(chk,GOOD)
                r[f'{w}: בחלון המשימה, ריבוע הקישורים: אין קישור לחיץ מסוכן (נמצאו: {v["bad"] or "אין"})']=not v['bad']
                r[f'{w}: בחלון המשימה: ארבעת הקישורים הרגילים לחיצים, עם הכתובת הנכונה ({v["okHref"]}/4)']=v['okHref']==4
                r[f'{w}: בחלון המשימה: שמות כל ששת הקישורים המסוכנים עדיין מוצגים ({v["shownBad"]}/6)']=v['shownBad']==6
                if v['bad'] or v['okHref']<4: await failshot(pg,f'T126_win_{w}')
                await pg.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x');if(x)x.click()}"); await pg.wait_for_timeout(300)
                # שורת הקישורים בכרטיס ברשימה (06-task-card.js): בתצוגת כל הפתוחות
                await tab(pg,'כל הפתוחות'); await pg.wait_for_timeout(400)
                v2=await pg.evaluate(chk,GOOD)
                r[f'{w}: בכל מקום אחר בדף: אין קישור לחיץ מסוכן (נמצאו: {v2["bad"] or "אין"})']=not v2['bad']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T126 נכשל:',bad)
            res['T126 קישור עם כתובת מסוכנת (javascript:, data: ועוד) לא נהיה לחיץ, ושמו עדיין מוצג (בטיחות ב)']= not bad
            await b.close()
    except Exception as e:
        print('T126 קרס:',str(e)[:400]); res['T126 קישור עם כתובת מסוכנת (javascript:, data: ועוד) לא נהיה לחיץ, ושמו עדיין מוצג (בטיחות ב)']=False
    # T127 (בטיחות ד, חוות דעת 7910793509; עדיפות היזם 22/12): מחיקת איש קשר מנתקת אותו מכל המקומות שמשימה מפנה אליו –
    # contact_ids, "מול מי" (vs_id), ו"עבור מי" בענף (branches[].for_id), לפי src/schema.md. קודם נוקה רק contact_ids, ונשארו מזהים שבורים.
    # ו"בטל" מחזיר את שלושתם. (מוגן ד. removeContact ומוגן א. undo – השינוי ברכיבים רק באישור היזם.)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                ids=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.status!=='inbox');
                  for(const t of window.__all('tasks')) window.__remote('tasks',t.id,{contact_ids:(t.contact_ids||[]).filter(i=>i!=='c2'),vs_id:t.vs_id==='c2'?null:(t.vs_id||null),
                    branches:(t.branches||[]).map(x=>x&&x.for_id==='c2'?{...x,for_id:null}:x)});
                  window.__remote('contacts','c2',{name:'נטע מחיקה'});
                  window.__remote('tasks',T[0].id,{contact_ids:['c2']});
                  window.__remote('tasks',T[1].id,{vs_id:'c2'});
                  window.__remote('tasks',T[2].id,{branches:[{id:'bt127',title:'ענף בדיקה',for:'נטע מחיקה',for_id:'c2'}]});
                  return [T[0].id,T[1].id,T[2].id]}""")
                await pg.wait_for_timeout(400)
                refs="""(ids)=>{const g=i=>window.__get('tasks',i)||{};return {ci:(g(ids[0]).contact_ids||[]).includes('c2'),vs:g(ids[1]).vs_id==='c2',
                  br:(g(ids[2]).branches||[]).some(x=>x&&x.for_id==='c2'),any:window.__all('tasks').filter(t=>(t.contact_ids||[]).includes('c2')||t.vs_id==='c2'||(t.branches||[]).some(x=>x&&x.for_id==='c2')).map(t=>'#'+t.num),
                  c:!!window.__get('contacts','c2'),brTitle:(g(ids[2]).branches||[]).some(x=>x&&x.title==='ענף בדיקה')}}"""
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                d=pg.locator('#view #ccard-c2 .trash')
                r[f'{w}: כפתור "מחק" של איש הקשר']=await d.count()>0
                if await d.count():
                    await d.first.click(); await pg.wait_for_timeout(900)
                    v=await pg.evaluate(refs,ids)
                    r[f'{w}: איש הקשר נמחק']=not v['c']
                    r[f'{w}: אחרי המחיקה – אין משימה שמפנה אליו (נשארו: {v["any"] or "אין"})']=not v['any']
                    r[f'{w}: הענף עצמו נשאר במשימה']=v['brTitle']
                    if v['any']: await failshot(pg,f'T127_del_{w}')
                    u=pg.locator('#toast-undo')
                    r[f'{w}: "בטל" מופיע']=await u.count()>0 and await u.is_visible()
                    if await u.count(): await u.click(); await pg.wait_for_timeout(1200)
                    v=await pg.evaluate(refs,ids)
                    r[f'{w}: אחרי "בטל" – איש הקשר חזר']=v['c']
                    r[f'{w}: אחרי "בטל" – חזר לאנשי הקשר של המשימה']=v['ci']
                    r[f'{w}: אחרי "בטל" – חזר ל"מול מי"']=v['vs']
                    r[f'{w}: אחרי "בטל" – חזר ל"עבור מי" בענף']=v['br']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T127 נכשל:',bad)
            res['T127 מחיקת איש קשר מנתקת אותו מכל ההפניות (אנשי קשר, מול מי, עבור מי בענף), ו"בטל" מחזיר את כולן (בטיחות ד)']= not bad
            await b.close()
    except Exception as e:
        print('T127 קרס:',str(e)[:400]); res['T127 מחיקת איש קשר מנתקת אותו מכל ההפניות (אנשי קשר, מול מי, עבור מי בענף), ו"בטל" מחזיר את כולן (בטיחות ד)']=False
    # T128 (דוח הקבלה של 286, תקלה 1, #14 7929227019; תור הכלי ב1): "שמור" בטופס איש קשר קיים לא דורס שדה שהמשתמש לא שינה והשתנה בינתיים מבחוץ.
    # קודם הטופס כתב את כל השדות שלו, ולכן שדה שהגיע מהמייל בזמן העריכה (למשל תפקיד) נדרס בערך הישן. כמו בחלון המשימה (IMP-345).
    # בשני הנתיבים: הטופס ברשימת אנשי הקשר, והטופס שנפתח מתוך חלון העריכה של משימה (opts.onDone).
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.evaluate("()=>window.__remote('contacts','c2',{role:null})"); await pg.wait_for_timeout(300)
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                if await has(pg,'#view #ccard-c2 .edbtn'): await pg.click('#view #ccard-c2 .edbtn'); await pg.wait_for_timeout(400)
                ok=await has(pg,'.cform #c-name'); r[f'{w}: טופס איש הקשר נפתח (תנאי הבדיקה)']=ok
                if ok:
                    await pg.fill('.cform #c-name','שם חדש לבדיקה'); await pg.evaluate("()=>{const a=document.activeElement;if(a&&a.blur)a.blur()}")
                    await pg.evaluate("()=>window.__remote('contacts','c2',{role:'תפקיד שהגיע מהמייל',department:'מחלקה שהגיעה מהמייל'})"); await pg.wait_for_timeout(600)
                    await pg.locator('.cform .cf-save').first.click(); await pg.wait_for_timeout(700)
                    c=await pg.evaluate("()=>window.__get('contacts','c2')")
                    r[f'{w}: השם החדש נשמר (היה: {c.get("name")!r})']=c.get('name')=='שם חדש לבדיקה'
                    r[f'{w}: התפקיד שהגיע מהמייל לא נדרס (היה: {c.get("role")!r})']=c.get('role')=='תפקיד שהגיע מהמייל'
                    r[f'{w}: המחלקה שהגיעה מהמייל לא נדרסה (היה: {c.get("department")!r})']=c.get('department')=='מחלקה שהגיעה מהמייל'
                    if c.get('role')!='תפקיד שהגיע מהמייל': await failshot(pg,f'T128_{w}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T128 נכשל:',bad)
            res['T128 "שמור" בטופס איש קשר לא דורס שדה שהגיע מהמייל בזמן העריכה (ב1)']= not bad
            await b.close()
    except Exception as e:
        print('T128 קרס:',str(e)[:400]); res['T128 "שמור" בטופס איש קשר לא דורס שדה שהגיע מהמייל בזמן העריכה (ב1)']=False
    # T129 (דוח הקבלה של 286, תקלה 2, #14 7929227019; תור הכלי ב2): כשאותו שדה השתנה גם ברקע ו"שמור" לא שומר,
    # ההודעה שמסבירה את זה נראית על המסך: בתוך החלון הנראה, ולא מתחת לקצה (קודם: כ-1,950 פיקסלים מלמעלה בטלפון, והמסך לא גלל אליה).
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            BLUR="()=>{const a=document.activeElement;if(a&&a.blur)a.blur();return document.activeElement===document.body}"
            VIS="""()=>{const e=[...document.querySelectorAll('.banner[role=alert]')].find(x=>!x.hidden&&(x.textContent||'').includes('באותו שדה'));
              if(!e) return {found:false};const r=e.getBoundingClientRect();const cx=r.left+r.width/2, cy=r.top+Math.min(r.height/2,20);
              const top=document.elementFromPoint(cx,cy);return {found:true,top:Math.round(r.top),bottom:Math.round(r.bottom),h:innerHeight,inView:r.top>=0&&r.top<innerHeight-10,
                notCovered:!!top&&(top===e||e.contains(top))}}"""
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
                ok=await has(pg,'#edit-text'); r[f'{w}: חלון העריכה נפתח (תנאי הבדיקה)']=ok
                if ok:
                    await pg.fill('#edit-text','נושא שלי'); await pg.evaluate(BLUR)
                    await pg.evaluate("()=>window.__remote('tasks','t1',{text:'נושא שהגיע מהמייל'})"); await pg.wait_for_timeout(400)
                    await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(700)
                    v=await pg.evaluate(VIS)
                    r[f'{w}: ההודעה "באותו שדה" קיימת']=v['found']
                    if v['found']:
                        r[f'{w}: ההודעה בתוך המסך (למעלה ב-{v["top"]}, גובה המסך {v["h"]})']=v['inView']
                        r[f'{w}: ההודעה לא מוסתרת מאחורי רכיב אחר']=v['notCovered']
                        if not (v['inView'] and v['notCovered']): await failshot(pg,f'T129_{w}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T129 נכשל:',bad)
            res['T129 ההודעה על עדכון באותו שדה נראית על המסך אחרי "שמור" (ב2)']= not bad
            await b.close()
    except Exception as e:
        print('T129 קרס:',str(e)[:400]); res['T129 ההודעה על עדכון באותו שדה נראית על המסך אחרי "שמור" (ב2)']=False
    # T132 (דיווח היזם 18/12, תור הכלי ב4): משימה שנוצרת מכרטיס איש קשר – "מול מי" הוא איש הקשר הזה, לא ריק.
    # הכללה: "➕ משימה קשורה חדשה" עם "אנשי הקשר" מסומן מעתיקה גם את "מול מי" של המשימה המקורית.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); TX='משימה עם מול מי '+str(w)
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
                await pg.click('#view #ccard-c2 .addpop .cnewbtn'); await pg.wait_for_timeout(250)
                await pg.fill('#cnew-c2',TX); await pg.press('#cnew-c2','Enter'); await pg.wait_for_timeout(700)
                t=await pg.evaluate("(x)=>window.__all('tasks').find(t=>t.text===x)||null",TX)
                r[f'{w}: המשימה נוצרה']=bool(t)
                r[f'{w}: "מול מי" הוא איש הקשר שממנו נוצרה (היה: {t and t.get("vs_id")})']=bool(t) and t.get('vs_id')=='c2'
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            pg,eq=await page(b,H,w=1400)
            await pg.evaluate("()=>window.__remote('tasks','t2',{vs_id:'c3'})"); await tab(pg,'כל הפתוחות')
            await edit(pg,'#task-t2',0); await pg.wait_for_timeout(500)
            await pg.locator('.twin .efold .foldbtn.fr').click(); await pg.wait_for_timeout(300)
            ad=pg.locator('.twin .efold .cbox .addmenu-btn, .twin .efold .cbox button:has-text("הוסף")').first
            if await ad.count(): await ad.click(); await pg.wait_for_timeout(200)
            await pg.locator('#newrel-open').click(); await pg.wait_for_timeout(300)
            await pg.fill('#newrel-text','קשורה עם מול מי'); await pg.click('#newrel-go'); await pg.wait_for_timeout(900)
            t=await pg.evaluate("()=>window.__all('tasks').find(t=>t.text==='קשורה עם מול מי')||null")
            r['משימה קשורה: נוצרה']=bool(t)
            r[f'משימה קשורה: "מול מי" הועתק (היה: {t and t.get("vs_id")})']=bool(t) and t.get('vs_id')=='c3'
            r['משימה קשורה: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T132 נכשל:',bad)
            res['T132 משימה מכרטיס איש קשר, ומשימה קשורה: "מול מי" לא נשאר ריק (ב4)']= not bad
            await b.close()
    except Exception as e:
        print('T132 קרס:',str(e)[:400]); res['T132 משימה מכרטיס איש קשר, ומשימה קשורה: "מול מי" לא נשאר ריק (ב4)']=False
    # T136 (היזם 21/12 00:19, #14 שורה 28; תור הכלי ד2): "BOX-63, אריח משימה 30: במצב תיקון אי אפשר להצביע על כל שדה באריח ולקבל לו מזהה".
    # הכללה (I-040B.1): בכל מסך ראשי, בכל חלק שיש בו טקסט משלו או שאפשר ללחוץ עליו, בתוך אריח משימה, כרטיס במסך הראשון או כרטיס איש קשר,
    # המזהה הקרוב הוא של החלק עצמו ולא של האריח או הכרטיס כולו. חריגים, עם סיבה: טקסט בתוך חלק שכבר יש לו מזהה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            BAD="""()=>{const C='li.item, #brief .bcard, .ccard';const out=[];
              for(const e of document.querySelectorAll('#view *')){
                if(!e.getClientRects().length) continue;
                const own=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim().length>1), act=e.matches('button,a,input,select,textarea');
                if(!own&&!act) continue;
                const c=e.closest('[data-cid]'); if(!c||!c.matches(C)||!e.closest(C)||c!==e.closest(C)) continue;
                if(e===c) continue;
                out.push(c.dataset.cid+' > '+(e.className||e.tagName)+': '+(e.textContent||'').trim().slice(0,20))}
              return [...new Set(out)].slice(0,12)}"""
            for w in (1400,390):
                for nm in ('מה מחכה לך','כל הפתוחות','אנשי קשר'):
                    pg,eq=await page(b,H,w=w); await tab(pg,nm)
                    if nm=='אנשי קשר': await csel(pg,'c1')
                    await pg.wait_for_timeout(300); v=await pg.evaluate(BAD)
                    r[f'{w} {nm}: חלקים בלי מזהה משלהם: {v or "אין"}']=not v
                    r[f'{w} {nm}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T136 נכשל:',bad)
            res['T136 לכל חלק באריח ובכרטיס מזהה משלו במצב תיקון, לא של האריח כולו (ד2, I-040B.1)']= not bad
            await b.close()
    except Exception as e:
        print('T136 קרס:',str(e)[:400]); res['T136 לכל חלק באריח ובכרטיס מזהה משלו במצב תיקון, לא של האריח כולו (ד2, I-040B.1)']=False
    # T138 (היזם 18/12 ושוב 20/12, #14 שורה 12; תור הכלי ה3): "EDT-39: השם מופיע פעמיים בשני הכרטיסים". בריבוע אנשי הקשר, בכרטיס המשימה
    # ובחלון העריכה, לחיצה על שם איש קשר פותחת את הפרטים שלו מתחת לשורה – והשם לא חוזר בפרטים, כי הוא כבר בשורה שמעליהם.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            CNT="(n)=>{const a=[...document.querySelectorAll('.ctside .ced .ccard, .ctside .ccard')].filter(e=>e.getClientRects().length);return {open:a.length,dup:a.filter(e=>[...e.querySelectorAll('*')].some(x=>[...x.childNodes].some(t=>t.nodeType===3&&t.textContent.trim()===n))).length}}"
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                tid=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox');window.__remote('tasks',t.id,{contact_ids:['c1']});return t.id}")
                await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות'); await peek(pg,tid); await pg.wait_for_timeout(300)
                await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                if await pg.locator('.ctside:not(.ed) .ctlinked .lnbtn').count(): await pg.locator('.ctside:not(.ed) .ctlinked .lnbtn').first.click(); await pg.wait_for_timeout(300)
                v=await pg.evaluate(CNT,'דוד לוי')
                r[f'{w}: כרטיס המשימה – הפרטים נפתחו ({v["open"]})']=v['open']>=1
                r[f'{w}: כרטיס המשימה – השם לא חוזר בפרטים']=v['dup']==0
                await pg.close(); pg,eq2=await page(b,H,w=w)  # חלון העריכה נפתח בדף חדש, בכפתור "פתיחה" (.bopen), כמו ב-T139
                await pg.evaluate("(i)=>window.__remote('tasks',i,{contact_ids:['c1']})",tid); await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות')
                await edit(pg,f'#task-{tid}',0); await pg.wait_for_timeout(500)
                await pg.evaluate("()=>{const f=document.querySelector('.twin .efold .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                if await pg.locator('.ctside.ed .ctlinked .lnbtn').count(): await pg.locator('.ctside.ed .ctlinked .lnbtn').first.click(); await pg.wait_for_timeout(300)
                eq=eq or eq2
                v=await pg.evaluate(CNT,'דוד לוי')
                r[f'{w}: חלון העריכה – הפרטים נפתחו ({v["open"]})']=v['open']>=1
                r[f'{w}: חלון העריכה – השם לא חוזר בפרטים']=v['dup']==0
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T138 נכשל:',bad)
            res['T138 שם איש קשר לא מופיע פעמיים כשפותחים את הפרטים שלו בריבוע אנשי הקשר (ה3, EDT-39)']= not bad
            await b.close()
    except Exception as e:
        print('T138 קרס:',str(e)[:400]); res['T138 שם איש קשר לא מופיע פעמיים כשפותחים את הפרטים שלו בריבוע אנשי הקשר (ה3, EDT-39)']=False
    # T140 (היזם 13/12, בחירה א; מסמך המצב, שורה 52; תור הכלי ח3): בכרטיס איש קשר ובשורה שלו ברשימה – חברה, מחלקה ותפקיד שכבר כתובים בשם
    # לא מוצגים שוב בשורה שמתחת לשם. מה שלא כתוב בשם – מוצג כמו קודם.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.evaluate("()=>window.__remote('contacts','c2',{name:'משה כהן – בנק הדוגמה',company:'בנק הדוגמה',role:'פקיד',department:null})"); await pg.wait_for_timeout(400)
                await tab(pg,'אנשי קשר')
                row=await pg.evaluate("()=>{const e=document.querySelector('#crow-c2 .crs');return e?e.textContent:''}")
                r[f'{w}: בשורה – החברה לא חוזרת (נמצא: {row})']='בנק הדוגמה' not in row
                r[f'{w}: בשורה – התפקיד מוצג']='פקיד' in row
                await csel(pg,'c2'); await pg.wait_for_timeout(300)
                sub=await pg.evaluate("()=>{const e=[...document.querySelectorAll('#ccard-c2 .csub')].find(x=>x.getClientRects().length);return e?e.textContent:''}")
                r[f'{w}: בכרטיס – החברה לא חוזרת (נמצא: {sub})']='בנק הדוגמה' not in sub
                r[f'{w}: בכרטיס – התפקיד מוצג']='פקיד' in sub
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T140 נכשל:',bad)
            res['T140 בכרטיס איש קשר, חברה ותפקיד שכבר בשם לא מוצגים שוב (ח3)']= not bad
            await b.close()
    except Exception as e:
        print('T140 קרס:',str(e)[:400]); res['T140 בכרטיס איש קשר, חברה ותפקיד שכבר בשם לא מוצגים שוב (ח3)']=False
    # T143 (ביקורת הקבלה של GPT על 284, סעיף 3א ממצא 5; תור הכלי ב6): "🔗 קשר למשימה קיימת" בכרטיס איש קשר. הצלחה: מיד אחרי השיוך,
    # "פתח" מעביר למשימה, ואיש הקשר כבר בה, גם באחסון. כשל בשמירה: הודעה, והמשימה בלי איש הקשר, על המסך ובאחסון.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for fail in (False,True):
              step='פתיחת הדף'
              try:
                pg,eq=await page(b,H,w=1400)
                tid,num=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox'&&!(t.contact_ids||[]).includes('c2'));return [t.id,t.num]}")
                step='בחירת איש הקשר'; await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.ft[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                step='פתיחת "קשר למשימה קיימת"'; await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
                await pg.click('#view #ccard-c2 .addpop .clinkbtn'); await pg.wait_for_timeout(250)
                if fail: await pg.evaluate("(i)=>{window.__failUpd=(n,id,d)=>n==='tasks'&&id===i&&d&&'contact_ids' in d}",tid)
                step='בחירת המשימה'; await pg.fill('#clink-c2',str(num)); await pg.wait_for_timeout(200)
                # בוחרים בדיוק את המשימה (Enter בוחר את הראשונה ברשימה, ו-#1 מתאים גם ל-#124)
                await pg.evaluate("(n)=>{const b=[...document.querySelectorAll('#view #ccard-c2 .clinkitem')].find(x=>x.textContent.startsWith('#'+n+' '));if(b)b.click()}",num); await pg.wait_for_timeout(900)
                st=await pg.evaluate("(i)=>(window.__get('tasks',i)||{}).contact_ids||[]",tid)
                if fail:
                    r['כשל: מופיעה הודעה שהשינוי לא נשמר']=await pg.evaluate("()=>document.body.innerText.includes('לא נשמר')")
                    r[f'כשל: באחסון אין שיוך ({st})']='c2' not in st
                    step='בדיקת המשימה'; await tab(pg,'כל הפתוחות'); await peek(pg,tid); await pg.wait_for_timeout(300)
                    await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                    txt=await pg.evaluate("()=>{const e=document.querySelector('#view .twin .ctside');return e?e.innerText:''}")
                    r['כשל: במשימה על המסך אין את איש הקשר']='משה כהן' not in txt
                else:
                    r[f'הצלחה: באחסון יש שיוך ({st})']='c2' in st
                    ok=await has(pg,'#view #ccard-c2 .clink .tlink'); r['הצלחה: יש "פתח"']=ok
                    step='מעבר למשימה'
                    if ok: await pg.click('#view #ccard-c2 .clink .tlink'); await pg.wait_for_timeout(500)
                    else: await tab(pg,'כל הפתוחות')
                    await peek(pg,tid); await pg.wait_for_timeout(300)
                    await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                    txt=await pg.evaluate("()=>{const e=document.querySelector('#view .twin .ctside');return e?e.innerText:''}")
                    r['הצלחה: במשימה שנפתחה איש הקשר כבר מופיע']='משה כהן' in txt
                r[f'{fail}: בלי שגיאות']=not eq; await pg.close()
              except Exception as ex:
                  r[f'{"כשל" if fail else "הצלחה"}: הבדיקה נעצרה בשלב "{step}" ({str(ex)[:120]})']=False
                  try: await pg.close()
                  except Exception: pass
            bad=[k for k,v in r.items() if not v]
            if bad: print('T143 נכשל:',bad)
            res['T143 "קשר למשימה קיימת" מכרטיס איש קשר: הצלחה ומעבר מיידי, וכשל בשמירה (ב6, GPT 284 3א-5)']= not bad
            await b.close()
    except Exception as e:
        print('T143 קרס:',str(e)[:400]); res['T143 "קשר למשימה קיימת" מכרטיס איש קשר: הצלחה ומעבר מיידי, וכשל בשמירה (ב6, GPT 284 3א-5)']=False
    # T145 (נמצא בבדיקה T143, תור הכלי ט3): ב"🔗 קשר למשימה קיימת" בכרטיס איש קשר, כשמקלידים מספר משימה מלא – המשימה עם המספר הזה בדיוק
    # ראשונה ברשימה, ו-Enter משייך אותה. קודם הרשימה מוינה מהמספר הגבוה, ו-#1 הופיע אחרי #124, #112 ו-#100.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                pick=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&!(t.contact_ids||[]).includes('c2')&&t.num);
                  const t=T.find(a=>T.some(x=>x!==a&&String(x.num).startsWith(String(a.num))));return t?[t.id,t.num]:null}""")
                r[f'{w}: יש משימה שהמספר שלה הוא תחילת מספר של משימה אחרת (תנאי הבדיקה)']=bool(pick)
                if pick:
                    tid,num=pick
                    await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                    if await has(pg,'#view #ccard-c2 .foldbtn.ft[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                    await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
                    await pg.click('#view #ccard-c2 .addpop .clinkbtn'); await pg.wait_for_timeout(250)
                    await pg.fill('#clink-c2',str(num)); await pg.wait_for_timeout(200)
                    first=await pg.evaluate("()=>{const b=document.querySelector('#view #ccard-c2 .clinkitem');return b?b.textContent:''}")
                    r[f'{w}: #{num} ראשונה ברשימה (נמצא: {first[:20]})']=first.startswith(f'#{num} ')
                    await pg.press('#clink-c2','Enter'); await pg.wait_for_timeout(800)
                    st=await pg.evaluate("(i)=>(window.__get('tasks',i)||{}).contact_ids||[]",tid)
                    r[f'{w}: Enter שייך את #{num}']='c2' in st
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T145 נכשל:',bad)
            res['T145 "קשר למשימה קיימת": מספר מלא – המשימה המדויקת ראשונה, ו-Enter משייך אותה (ט3)']= not bad
            await b.close()
    except Exception as e:
        print('T145 קרס:',str(e)[:400]); res['T145 "קשר למשימה קיימת": מספר מלא – המשימה המדויקת ראשונה, ו-Enter משייך אותה (ט3)']=False
    # T146 (הכללה של ט3, תור הכלי ט4): בכל רשימת בחירה עם חיפוש ("＋ הוסף" ← "קשר למשימה קיימת" בתוך משימה, ועוד), מספר משימה מלא
    # מעמיד ראשונה את המשימה עם המספר הזה בדיוק, גם כשמספר נמוך יותר מופיע לפניה (למשל בנושא של משימה אחרת), ו-Enter בוחר אותה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                pick=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.num);T.sort((a,b)=>a.num-b.num);
                  const big=T.find(t=>t.num>=10&&t.id!=='t2'), low=T.find(t=>t.num<(big?big.num:0)&&t.id!=='t2'&&t.id!==(big&&big.id));
                  if(!big||!low) return null; window.__remote('tasks',low.id,{text:'משימה שמזכירה את '+big.num+' בנושא'}); return [big.id,big.num]}""")
                r[f'{w}: יש משימה לבדיקה']=bool(pick)
                if pick:
                    bid,bnum=pick; await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות')
                    await edit(pg,'#task-t2',0); await pg.wait_for_timeout(500)
                    await pg.locator('.twin .efold .foldbtn.fr').click(); await pg.wait_for_timeout(300)
                    ad=pg.locator('.twin .efold .cbox .addmenu-btn, .twin .efold .cbox button:has-text("הוסף")').first
                    if await ad.count(): await ad.click(); await pg.wait_for_timeout(200)
                    await pg.locator('.addpop-item:has-text("קשר למשימה קיימת")').first.click(); await pg.wait_for_timeout(250)
                    await pg.keyboard.type(str(bnum)); await pg.wait_for_timeout(250)
                    first=await pg.evaluate("()=>{const b=[...document.querySelectorAll('.addpop .addpop-item')].find(x=>!x.disabled&&x.getClientRects().length);return b?b.textContent:''}")
                    r[f'{w}: #{bnum} ראשונה (נמצא: {first[:30]})']=first.startswith(f'#{bnum} ')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T146 נכשל:',bad)
            res['T146 ברשימות בחירה עם חיפוש, מספר משימה מלא מעמיד את המשימה המדויקת ראשונה (ט4)']= not bad
            await b.close()
    except Exception as e:
        print('T146 קרס:',str(e)[:400]); res['T146 ברשימות בחירה עם חיפוש, מספר משימה מלא מעמיד את המשימה המדויקת ראשונה (ט4)']=False
    # T134 (תור הכלי ד1; נכתבה כ-T126 בענף הישן fixmode-missing-id, מספר חדש כי T126 תפוס; היזם 20/12/2026: "כאשר אני לוחץ על [b8cjex56pd3ctop2dqea] undefined – בשורה של משימה 30. אין לזה מזהה - איך הבדיקה לא תפסה את זה"):
    # כל רכיב שמסומן למצב תיקון (data-cid) – המזהה בתבנית של הכלי (אותיות-מספר) ויש לו שם. קודם השם של איש קשר בריבוע אנשי הקשר
    # השתמש ב-data-cid לשמירת מזהה איש הקשר, ולכן במצב תיקון הוצג מזהה איש הקשר ו-undefined. נבדק בכרטיס המשימה, בחלון העריכה, באנשי קשר ובבית.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            BAD="()=>[...document.querySelectorAll('[data-cid]')].filter(e=>!/^[A-Z]{2,5}-\\d+$/.test(e.dataset.cid||'')||!e.dataset.cname||e.dataset.cname==='undefined').map(e=>(e.dataset.cid||'')+' '+(e.className||e.tagName)).slice(0,6)"
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                tid=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox');window.__remote('tasks',t.id,{contact_ids:['c1']});return t.id}")
                await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות'); await peek(pg,tid); await pg.wait_for_timeout(300)
                await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                n=await pg.locator('.ctside:not(.ed) .ctlinked .lnbtn').count()
                r[f'{w}: שם איש הקשר מופיע בריבוע אנשי הקשר של המשימה']=n>0
                if n: await pg.locator('.ctside:not(.ed) .ctlinked .lnbtn').first.click(timeout=5000); await pg.wait_for_timeout(300)
                v=await pg.evaluate(BAD); r[f'{w}: כרטיס המשימה – רכיבים בלי מזהה תקין: {v or "אין"}']=not v
                # הבודק העצמאי (#14, דוח #54): הלחיצה על השם באמת פותחת את הפרטים, ו-✏️ באמת פותח את הטופס – בלחיצת עכבר, כדי לתפוס גם כפתור מכוסה
                r[f'{w}: כרטיס המשימה – לחיצה על השם פתחה את הפרטים']=await pg.evaluate("()=>[...document.querySelectorAll('.ctside:not(.ed) .ced .ccard')].some(e=>e.getClientRects().length)")
                if await pg.locator('.ctside:not(.ed) .ctlinked .led').count(): await pg.locator('.ctside:not(.ed) .ctlinked .led').first.click(timeout=5000); await pg.wait_for_timeout(300)
                r[f'{w}: כרטיס המשימה – ✏️ פתח את טופס העריכה']=await pg.evaluate("()=>[...document.querySelectorAll('.ctside:not(.ed) .ced .cform')].some(e=>e.getClientRects().length)")
                if v: await failshot(pg,f'T134_card_{w}')
                await pg.close(); pg,eq2=await page(b,H,w=w); eq=eq or eq2  # חלון העריכה נפתח בדף חדש, בכפתור "פתיחה" (.bopen)
                await pg.evaluate("(i)=>window.__remote('tasks',i,{contact_ids:['c1']})",tid); await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות')
                await edit(pg,f'#task-{tid}',0); await pg.wait_for_timeout(500)
                await pg.evaluate("()=>{const f=document.querySelector('.twin .efold .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                r[f'{w}: חלון העריכה נפתח, עם שם איש הקשר']=await pg.locator('.twin #edit-text').count()==1 and await pg.locator('.ctside.ed .ctlinked .lnbtn').count()>0
                if await pg.locator('.ctside.ed .ctlinked .lnbtn').count(): await pg.locator('.ctside.ed .ctlinked .lnbtn').first.click(timeout=5000); await pg.wait_for_timeout(300)
                r[f'{w}: חלון העריכה – לחיצה על השם פתחה את הפרטים']=await pg.evaluate("()=>[...document.querySelectorAll('.ctside.ed .ced .ccard')].some(e=>e.getClientRects().length)")
                v=await pg.evaluate(BAD); r[f'{w}: חלון העריכה – רכיבים בלי מזהה תקין: {v or "אין"}']=not v
                if await pg.locator('.ctside.ed .ctlinked .led').count(): await pg.locator('.ctside.ed .ctlinked .led').first.click(timeout=5000); await pg.wait_for_timeout(300)
                r[f'{w}: חלון העריכה – ✏️ פתח את טופס העריכה']=await pg.evaluate("()=>[...document.querySelectorAll('.ctside.ed .ced .cform')].some(e=>e.getClientRects().length)")
                await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
                # טופס איש הקשר שנפתח ב-✏️ נסגר ב-Escape, וחלון העריכה עצמו נסגר ב-X, כמו שהמשתמש עושה, לפני המעבר ללשונית
                await pg.evaluate("()=>{const x=document.querySelector('.twin .tw-x');if(x)x.click()}"); await pg.wait_for_timeout(300)
                for nm in ('אנשי קשר',):
                    await tab(pg,nm); await csel(pg,'c1'); v=await pg.evaluate(BAD); r[f'{w}: {nm} – רכיבים בלי מזהה תקין: {v or "אין"}']=not v
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T134 נכשל:',bad)
            res['T134 במצב תיקון לכל רכיב מסומן יש מזהה ושם, גם לשם איש קשר בריבוע אנשי הקשר של משימה (TSK-5, EDT-72)']= not bad
            await b.close()
    except Exception as e:
        print('T134 קרס:',str(e)[:400]); res['T134 במצב תיקון לכל רכיב מסומן יש מזהה ושם, גם לשם איש קשר בריבוע אנשי הקשר של משימה (TSK-5, EDT-72)']=False
    # T130 (בקשת היזם 17/12, 21/12 ו-22/12: "לבטל את כפתור כבה סימון", ו-22/12 01:17: "אני לא צריך גם את התיבה מה השתנה, אני לא עוקב אחרי זה,
    # ממילא הכל נמצא במאגר"; תור הכלי ו1): אין סימון שינויים בכלי – לא התיבה "בגרסה N השתנו" (BOX-1), לא הכפתור "כבה סימון" (HDR-39),
    # לא המסגרות המקווקוות ולא התגיות סביב רכיבים שהשתנו. מספר הגרסה נשאר במקום צנוע, בתפריט "⚙️ עוד", כדי שאפשר יהיה לבדוק איזו גרסה רצה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await pg.wait_for_timeout(400)
                v=await pg.evaluate("""()=>{const bar=document.getElementById('chg-banner');
                  return {bar:!!bar&&!bar.hidden&&bar.offsetParent!==null,btn:[...document.querySelectorAll('button')].some(x=>(x.textContent||'').includes('כבה סימון')),
                    mark:document.querySelectorAll('.cid-chg').length,tags:document.querySelectorAll('.chgtag').length,
                    ver:[...document.querySelectorAll('#more-pop *')].some(x=>/גרסה \\d+/.test(x.textContent||''))}}""")
                r[f'{w}: אין את התיבה "בגרסה N השתנו"']=not v['bar']
                r[f'{w}: אין כפתור "כבה סימון"']=not v['btn']
                r[f'{w}: אין מסגרות ותגיות סביב רכיבים ({v["mark"]}, {v["tags"]})']=v['mark']==0 and v['tags']==0
                r[f'{w}: מספר הגרסה מופיע בתפריט "⚙️ עוד"']=v['ver']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T130 נכשל:',bad)
            res['T130 אין סימון שינויים בכלי (BOX-1, HDR-39, מסגרות), ומספר הגרסה בתפריט "עוד" (ו1)']= not bad
            await b.close()
    except Exception as e:
        print('T130 קרס:',str(e)[:400]); res['T130 אין סימון שינויים בכלי (BOX-1, HDR-39, מסגרות), ומספר הגרסה בתפריט "עוד" (ו1)']=False
    # T131 (בקשת היזם 22/12 01:19: "כל יומן השיפורים לא צריך להיות בכלי בשבילי כי אני לא קורא ולא מבין מה כתוב, התיעוד צריך להיות
    # במאגר/קוד"; תור הכלי ו2): אין בכלי מסך "יומן שיפורים" (WIN-7) ואין כפתור שפותח אותו (HDR-44). היומן עצמו נשאר בקוד (implog-src,
    # מתוך src/implog.md), כי T67 ו-T93 בודקות אותו והעתקת הקוד מסתירה בו שמות.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await pg.wait_for_timeout(400)
                v=await pg.evaluate("""()=>({btn:[...document.querySelectorAll('button')].some(x=>(x.textContent||'').includes('יומן שיפורים')),
                    win:!!document.getElementById('logwin')||[...document.querySelectorAll('h2')].some(x=>(x.textContent||'').includes('יומן שיפורים')),
                    src:/IMP-\\d+/.test((document.getElementById('implog-src')||{}).textContent||'')})""")
                r[f'{w}: אין כפתור "יומן שיפורים"']=not v['btn']
                r[f'{w}: אין מסך "יומן שיפורים"']=not v['win']
                r[f'{w}: היומן נשאר בקוד (implog-src)']=v['src']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T131 נכשל:',bad)
            res['T131 אין בכלי מסך "יומן שיפורים" ולא כפתור אליו; היומן נשאר בקוד (ו2)']= not bad
            await b.close()
    except Exception as e:
        print('T131 קרס:',str(e)[:400]); res['T131 אין בכלי מסך "יומן שיפורים" ולא כפתור אליו; היומן נשאר בקוד (ו2)']=False
    # T142 (ביקורת הקבלה של GPT על 284, סעיף 3א ממצא 2; תור הכלי ב5): שיוך איש קשר בכרטיס המשימה נשמר מיד. אם השמירה נכשלת – מופיעה הודעה,
    # והכרטיס חוזר למצב שנשמר באמת (איש הקשר לא נשאר משויך על המסך בלבד). כשהשמירה מצליחה – איש הקשר משויך גם באחסון.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for fail in (True,False):
                pg,eq=await page(b,H,w=1400)
                tid=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox');window.__remote('tasks',t.id,{contact_ids:null,vs_id:null});return t.id}")
                await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות'); await peek(pg,tid); await pg.wait_for_timeout(300)
                await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                if fail: await pg.evaluate("()=>{window.__failUpd=(n,id,d)=>n==='tasks'&&d&&'contact_ids' in d}")
                B='#view .twin .ctside:not(.ed)'
                ok=await has(pg,B+' .ct-add'); r[f'{fail}: יש "＋ הוסף" בריבוע אנשי הקשר']=ok
                if ok:
                    await pg.click(B+' .ct-add'); await pg.wait_for_timeout(200)
                    await pg.click(B+' .addpop button:has-text("שייך איש קשר קיים")'); await pg.wait_for_timeout(250)
                    await pg.keyboard.type('משה'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(900)
                    shown=await pg.evaluate("(s)=>[...document.querySelectorAll(s+' .ctlinked')].filter(e=>e.getClientRects().length).length",B)
                    st=await pg.evaluate("(i)=>(window.__get('tasks',i)||{}).contact_ids||[]",tid)
                    if fail:
                        r['כשל: מופיעה הודעה שהשינוי לא נשמר']=await pg.evaluate("()=>document.body.innerText.includes('לא נשמר')")
                        r[f'כשל: איש הקשר לא נשאר משויך על המסך ({shown})']=shown==0
                        r[f'כשל: באחסון אין שיוך ({st})']=not st
                    else:
                        r[f'הצלחה: איש הקשר משויך על המסך ({shown})']=shown==1
                        r[f'הצלחה: איש הקשר משויך באחסון ({st})']=st==['c2']
                r[f'{fail}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T142 נכשל:',bad)
            res['T142 שיוך איש קשר בכרטיס המשימה שנכשל בשמירה לא נשאר על המסך (ב5, GPT 284 3א-2)']= not bad
            await b.close()
    except Exception as e:
        print('T142 קרס:',str(e)[:400]); res['T142 שיוך איש קשר בכרטיס המשימה שנכשל בשמירה לא נשאר על המסך (ב5, GPT 284 3א-2)']=False
    # T133 (דיווח היזם 20/12, #14 שורה 21; תור הכלי ב3): כמה קבצים בבת אחת – הכרטיס לא נסגר ונפתח בין קובץ לקובץ.
    # כל הקבצים נוספים, ברישום אחד של המשימה (לא רישום וציור מחדש לכל קובץ), וחלק הקבצים נשאר פתוח, בכרטיס ובחלון העריכה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            F=[{'name':f'קובץ {i}.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'} for i in (1,2,3)]
            for where in ('card','editor'):
                pg,eq=await page(b,H,w=1400); await tab(pg,'כל הפתוחות')
                if where=='card':
                    await peek(pg,'t0'); B='#task-t0'
                    await pg.locator(B+' .foldbtn.ff').click(); await pg.wait_for_timeout(200)
                else:
                    await edit(pg,'#task-t0',0); await pg.wait_for_timeout(500); B='.twin'
                    await pg.locator(B+' .efold .foldbtn.ff').click(); await pg.wait_for_timeout(200)
                n0=await pg.evaluate("()=>((window.__get('tasks','t0')||{}).files||[]).length")
                await pg.evaluate("()=>{window.__w=[]; window.__redraw=0; const v=document.getElementById('view'); new MutationObserver(m=>{for(const x of m) for(const n of x.removedNodes) if(n.nodeType===1&&(n.id==='task-t0'||n.querySelector&&n.querySelector('.fibox'))) window.__redraw++}).observe(document.body,{childList:true,subtree:true})}")
                await pg.set_input_files('#cfi-in-t0',files=F); await pg.wait_for_timeout(1200)
                st=await pg.evaluate("()=>({n:((window.__get('tasks','t0')||{}).files||[]).length,w:(window.__w||[]).filter(x=>x[1]==='tasks'&&x[2]==='t0'&&x[3]&&x[3].files).length,rd:window.__redraw})")
                r[f'{where}: שלושת הקבצים נוספו ({n0} ← {st["n"]})']=st['n']==n0+3
                r[f'{where}: רישום אחד של המשימה, לא אחד לכל קובץ (נמצאו {st["w"]})']=st['w']==1
                r[f'{where}: הכרטיס לא נבנה מחדש בין קובץ לקובץ (נבנה {st["rd"]} פעמים, 3 קבצים)']=st['rd']<len(F)
                r[f'{where}: חלק הקבצים נשאר פתוח']=await pg.locator(B+' .fibox').count()>=1
                if where=='card':  # הבודק העצמאי (#14, דוח #53): קובץ שלא נשמר מופיע בהודעה האחרונה, עם השם והסיבה
                    await pg.set_input_files('#cfi-in-t0',files=[{'name':'עוד.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'},{'name':'טופס.docx','mimeType':'application/octet-stream','buffer':b'PK'}]); await pg.wait_for_timeout(900)
                    tt=await pg.evaluate("()=>{const t=document.getElementById('toast');return t?t.innerText:''}")
                    r[f'card: ההודעה האחרונה אומרת שקובץ אחד לא נוסף ולמה (נמצא: {tt[:60]})']='טופס.docx' in tt and 'סוג קובץ' in tt
                    # הבודק העצמאי (#14, דוח #53 שני): ההודעה הקופצת מימין לשמאל, כדי שהודעה שמתחילה במספר לא תוצג עם המספר בסוף. צילום לתיאור ה-PR.
                    dr=await pg.evaluate("()=>{const t=document.getElementById('toast-msg');return t?getComputedStyle(t).direction:''}")
                    r[f'card: ההודעה הקופצת מימין לשמאל ({dr})']=dr=='rtl'
                    try: await pg.locator('#toast').screenshot(path='tests/proof_t133_toast.png')
                    except Exception: pass
                r[f'{where}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T133 נכשל:',bad)
            res['T133 כמה קבצים בבת אחת: רישום אחד והכרטיס לא נסגר ונפתח בין קובץ לקובץ (ב3)']= not bad
            await b.close()
    except Exception as e:
        print('T133 קרס:',str(e)[:400]); res['T133 כמה קבצים בבת אחת: רישום אחד והכרטיס לא נסגר ונפתח בין קובץ לקובץ (ב3)']=False
    # T144 (היזם 20/12, #14 שורה 20; תור הכלי ה5): "TSK-54 ו-TSK-49 לא מיושרים, והמרחק ביניהם משתנה". בחלק הקבצים, בכרטיס ובחלון המשימה,
    # כפתור ההורדה (⬇️) ופח ההוצאה (🗑️) באותו מקום בכל שורה, ובאותו מרחק זה מזה, בלי קשר לאורך שם הקובץ.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            F=[{'name':'א.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'},{'name':'מסמך עם שם ארוך מאוד לבדיקת היישור של הכפתורים.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'}]
            G="""(B)=>[...document.querySelectorAll(B+' .fibox .lrow')].filter(e=>e.getClientRects().length).map(row=>{const d=row.querySelector('.fdown'),x=row.querySelector('.lkdel');
              if(!d||!x)return null;const a=d.getBoundingClientRect(),c=x.getBoundingClientRect();return [Math.round(a.left),Math.round(c.left),Math.round(Math.abs(c.left-a.right))]})"""
            for w in (1400,390):
                for where in ('card','editor'):
                    pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                    if where=='card':
                        await peek(pg,'t0'); await pg.wait_for_timeout(300); B='#view .twin li.item.cardrow'
                    else:
                        await edit(pg,'#task-t0',0); await pg.wait_for_timeout(500); B='.twin .efold'
                    FF=B+' .foldbtn.ff'
                    await pg.evaluate("(s)=>{const f=document.querySelector(s);if(f)f.click()}",FF); await pg.wait_for_timeout(250)
                    await pg.set_input_files('#cfi-in-t0',files=F); await pg.wait_for_timeout(1000)
                    await pg.evaluate("(s)=>{const f=document.querySelector(s);if(f&&f.getAttribute('aria-expanded')==='false')f.click()}",FF); await pg.wait_for_timeout(250)
                    v=[x for x in await pg.evaluate(G,B) if x]
                    # צילום חלק הקבצים לתיאור ה-PR (לפני ואחרי), נשמר בתוצאות הריצה (demo-and-screenshots). נתוני בדיקה בלבד.
                    try: await pg.locator(B+' .fibox').first.screenshot(path=f'tests/proof_t144_{w}_{where}.png')
                    except Exception: pass
                    r[f'{w} {where}: שתי שורות קבצים ({len(v)})']=len(v)>=2
                    if len(v)>=2:
                        r[f'{w} {where}: ⬇️ באותו מקום בכל שורה ({[x[0] for x in v]})']=max(x[0] for x in v)-min(x[0] for x in v)<=2
                        r[f'{w} {where}: 🗑️ באותו מקום בכל שורה ({[x[1] for x in v]})']=max(x[1] for x in v)-min(x[1] for x in v)<=2
                        r[f'{w} {where}: אותו מרחק ביניהם ({[x[2] for x in v]})']=max(x[2] for x in v)-min(x[2] for x in v)<=2
                    r[f'{w} {where}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T144 נכשל:',bad)
            res['T144 כפתורי הקובץ (⬇️, 🗑️) באותו מקום ובאותו מרחק בכל שורה (ה5, TSK-54, TSK-49)']= not bad
            await b.close()
    except Exception as e:
        print('T144 קרס:',str(e)[:400]); res['T144 כפתורי הקובץ (⬇️, 🗑️) באותו מקום ובאותו מרחק בכל שורה (ה5, TSK-54, TSK-49)']=False
    # T135 (דיווח היזם 20/12, #14 שורה 14; תור הכלי ג5): "HDR-4: בגלילה השדה נעשה צר באמצע והכרטיסים נחתכים מתחתיו".
    # כשהשדה צף בגלילה, שדה ההקלדה נשאר באותו רוחב ובאותו מקום כמו לפני הגלילה (לא מצטמצם לאמצע), והגובה ששמור לו (--cmdh)
    # שווה לגובה האמיתי של הפס הצף, גם כשנכנסים לשדה ונפתחים הכפתורים. כך קפיצה למשימה עוצרת מתחת לפס ולא נחתכת מתחתיו.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            G="()=>{const c=document.getElementById('cmd'),i=document.getElementById('capture').getBoundingClientRect();return {fl:c.classList.contains('floating'),l:Math.round(i.left),w:Math.round(i.width),h:Math.round(c.getBoundingClientRect().height),v:Math.round(parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--cmdh'))||0)}}"
            for w in (390,1024,1400,1800):
                pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות'); await pg.wait_for_timeout(200)
                a=await pg.evaluate(G)
                await pg.evaluate("()=>{document.body.style.minHeight='4000px';window.scrollTo(0,1500)}"); await pg.wait_for_timeout(300)
                f=await pg.evaluate(G)
                r[f'{w}: השדה צף בגלילה']=f['fl']
                if w==390:  # בטלפון הכפתורים מוסתרים כשהשדה צף (T102, IMP-335), ולכן השדה מתרחב למקום שלהם – רק לא מצטמצם
                    r[f'{w}: שדה ההקלדה לא מצטמצם (לפני {a["l"]}/{a["w"]}, צף {f["l"]}/{f["w"]})']=f['w']>=a['w']-2
                else:
                    r[f'{w}: שדה ההקלדה באותו רוחב ובאותו מקום (לפני {a["l"]}/{a["w"]}, צף {f["l"]}/{f["w"]})']=abs(a['l']-f['l'])<=2 and abs(a['w']-f['w'])<=2
                r[f'{w}: הגובה השמור שווה לגובה הפס הצף ({f["v"]} מול {f["h"]})']=abs(f['v']-f['h'])<=2
                await pg.focus('#capture'); await pg.wait_for_timeout(200); g=await pg.evaluate(G)
                r[f'{w}: אחרי כניסה לשדה – הגובה השמור שווה לגובה הפס ({g["v"]} מול {g["h"]})']=abs(g['v']-g['h'])<=2
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T135 נכשל:',bad)
            res['T135 השדה הצף בגלילה לא מצטמצם, והגובה השמור לו נכון (ג5, HDR-4)']= not bad
            await b.close()
    except Exception as e:
        print('T135 קרס:',str(e)[:400]); res['T135 השדה הצף בגלילה לא מצטמצם, והגובה השמור לו נכון (ג5, HDR-4)']=False
    # T137 (היזם 17/12, #14 שורה 1; תור הכלי ה6): "BOX-5: כרטיס איש קשר פתוח בלי שלחצו עליו". במסך "אנשי קשר", לפני שבוחרים מישהו
    # מהרשימה, לא נפתח כרטיס של איש קשר (קודם נפתח הראשון ברשימה), ובמקומו הנחיה קצרה. בחירה בשורה פותחת את הכרטיס שלה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,1024):
                pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר'); await pg.wait_for_timeout(300)
                v=await pg.evaluate("()=>({card:[...document.querySelectorAll('#view .cpane .ccard')].filter(e=>e.getClientRects().length).length,cur:document.querySelectorAll('#view .crow[aria-current=\"true\"]').length,hint:!!document.querySelector('#view .cpane .cpick')})")
                r[f'{w}: לפני בחירה – אין כרטיס פתוח ({v["card"]})']=v['card']==0
                r[f'{w}: לפני בחירה – אף שורה לא מסומנת כנבחרת ({v["cur"]})']=v['cur']==0
                r[f'{w}: לפני בחירה – הנחיה לבחור איש קשר']=v['hint']
                await csel(pg,'c1'); await pg.wait_for_timeout(300)
                n=await pg.evaluate("()=>[...document.querySelectorAll('#view .cpane .ccard')].filter(e=>e.getClientRects().length).length")
                r[f'{w}: אחרי בחירה – הכרטיס של איש הקשר שנבחר פתוח']=n==1 and await pg.locator('#view .cpane #ccard-c1').count()==1
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            # הבודק העצמאי (#14, דוח #47): בטלפון, אחרי מחיקת איש קשר מהמגירה, המגירה לא מציגה מיד איש קשר אחר כאילו נבחר
            pg,eq=await page(b,H,w=390); await tab(pg,'אנשי קשר'); await pg.click('#crow-c2'); await pg.wait_for_timeout(300)
            if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
            ok=await has(pg,'#view #ccard-c2 .trash'); r['390: יש "מחק" במגירה']=ok
            if ok:
                await pg.click('#view #ccard-c2 .trash'); await pg.wait_for_timeout(600)
                v=await pg.evaluate("()=>({open:!!document.querySelector('#view .csplit.open'),card:[...document.querySelectorAll('#view .cpane .ccard')].filter(e=>e.getClientRects().length).map(e=>e.id)})")
                r[f'390: אחרי מחיקה המגירה סגורה, בלי איש קשר אחר ({v})']=not v['open'] and not v['card']
            r['390 מחיקה: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T137 נכשל:',bad)
            res['T137 באנשי קשר, כרטיס לא נפתח לפני שבוחרים איש קשר (ה6, BOX-5)']= not bad
            await b.close()
    except Exception as e:
        print('T137 קרס:',str(e)[:400]); res['T137 באנשי קשר, כרטיס לא נפתח לפני שבוחרים איש קשר (ה6, BOX-5)']=False
    # T139 (היזם 16/12, #14 שורה 35; תור הכלי ח2): כותרת טופס העריכה של איש קשר אומרת על מי הטופס – שם איש הקשר, ולא "עריכת איש קשר".
    # בשני המקומות שבהם הטופס נפתח: מסך "אנשי קשר", ובחלון העריכה של משימה (✏️ ליד איש קשר משויך). חלון העריכה של משימה כבר מציג מספר ונושא.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            HD="()=>{const h=[...document.querySelectorAll('.cform .cf-head h3')].find(e=>e.getClientRects().length);return h?h.textContent.trim():null}"
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                if await has(pg,'#view #ccard-c2 .edbtn'): await pg.click('#view #ccard-c2 .edbtn'); await pg.wait_for_timeout(400)
                h=await pg.evaluate(HD); r[f'{w}: אנשי קשר – הכותרת היא שם איש הקשר (נמצא: {h})']=h=='משה כהן'
                await pg.close(); pg,eq2=await page(b,H,w=w)
                tid=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox');window.__remote('tasks',t.id,{contact_ids:['c2']});return t.id}")
                await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות')
                await edit(pg,f'#task-{tid}',0); await pg.wait_for_timeout(500)
                await pg.evaluate("()=>{const f=document.querySelector('.twin .efold .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                if await pg.locator('.ctside.ed .ctlinked .led').count(): await pg.locator('.ctside.ed .ctlinked .led').first.click(); await pg.wait_for_timeout(400)
                h=await pg.evaluate(HD); r[f'{w}: חלון העריכה – הכותרת היא שם איש הקשר (נמצא: {h})']=h=='משה כהן'
                r[f'{w}: בלי שגיאות']=not eq and not eq2; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T139 נכשל:',bad)
            res['T139 כותרת טופס העריכה של איש קשר היא השם שלו (ח2)']= not bad
            await b.close()
    except Exception as e:
        print('T139 קרס:',str(e)[:400]); res['T139 כותרת טופס העריכה של איש קשר היא השם שלו (ח2)']=False
    # T141 (היזם 20/12, #14 שורה 17; תור הכלי ה4): "CNT-22 ו-CNT-56: טלפון וקידומת לא אחידים". בטופס איש קשר, הקידומת נראית כמו שאר השדות:
    # תווית קטנה "קידומת" בתוך התיבה למעלה והערך מתחתיה, באותו ריווח ובאותו גובה כמו שדה הטלפון שלידה ושדה הבחירה "סוג".
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            G="""()=>{const P=document.getElementById('c-phone-pfx'),T=document.getElementById('c-phone'),K=document.getElementById('c-kind');if(!P||!T||!K)return null;
              const cs=e=>getComputedStyle(e),R=e=>e.getBoundingClientRect(),rp=R(P);
              const lab=[...document.querySelectorAll('.cform label')].find(l=>l.textContent.trim()==='קידומת'&&l.getClientRects().length);
              const lr=lab&&R(lab);
              return {pt:[cs(P).paddingTop,cs(K).paddingTop],h:[Math.round(rp.height),Math.round(R(T).height)],
                lab:!!lab&&lr.top>=rp.top-1&&lr.bottom<=rp.bottom+1&&lr.left>=rp.left-1&&lr.right<=rp.right+1}}"""
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                if await has(pg,'#view #ccard-c2 .edbtn'): await pg.click('#view #ccard-c2 .edbtn'); await pg.wait_for_timeout(400)
                v=await pg.evaluate(G); r[f'{w}: הטופס נפתח']=bool(v)
                if v:
                    r[f'{w}: תווית "קידומת" בתוך התיבה של הקידומת']=v['lab']
                    r[f'{w}: אותו ריווח עליון כמו "סוג" ({v["pt"]})']=v['pt'][0]==v['pt'][1]
                    r[f'{w}: אותו גובה כמו שדה הטלפון ({v["h"]})']=abs(v['h'][0]-v['h'][1])<=2
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T141 נכשל:',bad)
            res['T141 הקידומת בטופס איש קשר נראית כמו שאר השדות (ה4, CNT-22, CNT-56)']= not bad
            await b.close()
    except Exception as e:
        print('T141 קרס:',str(e)[:400]); res['T141 הקידומת בטופס איש קשר נראית כמו שאר השדות (ה4, CNT-22, CNT-56)']=False
    # T147 (היזם 21/12, #14 שורה 38; תור הכלי ח1): "[EDT-1] שדה "נושא המשימה" – בשורה של משימה 30". רוחב השדה לפי התוכן:
    # נושא קצר – השדה צר (לא יותר מ-380, כמו "מול מי" ו"עבור מי"), נושא ארוך – השדה עד רוחב החלון, לא יוצא ממנו, וכל הטקסט גלוי.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            M="""()=>{const f=document.getElementById('edit-text'),e=f&&f.closest('.editor');if(!f||!e)return null;const a=f.getBoundingClientRect(),c=e.getBoundingClientRect();
              return {w:Math.round(a.width),ew:Math.round(c.width),out:Math.round(Math.max(c.left-a.left,a.right-c.right)),hid:f.scrollHeight-f.clientHeight,sw:f.scrollWidth-f.clientWidth}}"""
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                await edit(pg,'#task-t0',0); await pg.wait_for_timeout(500)
                f=pg.locator('#edit-text')
                await f.fill('קצר'); await pg.wait_for_timeout(200); s1=await pg.evaluate(M)
                r[f'{w}: שדה הנושא נמצא']=bool(s1)
                if s1:
                    r[f'{w}: נושא קצר – השדה צר ({s1["w"]} מתוך {s1["ew"]})']=s1['w']<=380
                    r[f'{w}: נושא קצר – לא יוצא מהחלון ({s1["out"]})']=s1['out']<=1
                L='לברר מול חברת הביטוח למה לא התקבל עדיין ההחזר על תיקון הרכב מחודש שעבר ולבקש מספר פנייה, ולשלוח את האישור לרואה החשבון'
                await f.fill(L); await pg.wait_for_timeout(200); s2=await pg.evaluate(M)
                if s2:
                    r[f'{w}: נושא ארוך – השדה גדל עד רוחב החלון ({s2["w"]} מתוך {s2["ew"]})']=s2['w']>=(s1['w'] if s1 else 0) and s2['w']>=s2['ew']-60
                    r[f'{w}: נושא ארוך – לא יוצא מהחלון ({s2["out"]})']=s2['out']<=1
                    r[f'{w}: נושא ארוך – כל הטקסט גלוי ({s2["hid"]}, {s2["sw"]})']=s2['hid']<=2 and s2['sw']<=1
                r[f'{w}: בלי שגיאות']=not eq
                if not all(r.values()): await failshot(pg,f't147_{w}')
                await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T147 נכשל:',bad)
            res['T147 רוחב שדה "נושא המשימה" לפי התוכן (ח1, EDT-1)']= not bad
            await b.close()
    except Exception as e:
        print('T147 קרס:',str(e)[:400]); res['T147 רוחב שדה "נושא המשימה" לפי התוכן (ח1, EDT-1)']=False
    # T148 (היזם 21/12, #14 שורה 38; תור הכלי ח1, לפי סריקת השדות ב-#67): בטופס איש קשר ובחיפוש אנשי הקשר, שדה ברוחב התוכן שלו.
    # ערך קצר – השדה לא רחב מ-330 (רוחב מינימום 300). "סוג" – לא רחב מ-420 (האפשרות הארוכה). ערך ארוך – השדה גדל, ולא יוצא מהטופס.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            M="""(id)=>{const f=document.getElementById(id);if(!f||!f.getClientRects().length)return null;const a=f.getBoundingClientRect(),c=(f.closest('.cform')||f.closest('#view')).getBoundingClientRect();
              return {w:Math.round(a.width),pw:Math.round(f.parentElement.getBoundingClientRect().width),out:Math.round(Math.max(c.left-a.left,a.right-c.right))}}"""
            pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר')
            s0=await pg.evaluate(M,'c-search'); r[f'חיפוש אנשי קשר ריק – השדה צר ({s0 and s0["w"]})']=bool(s0) and s0['w']<=330
            await cnew(pg); await pg.wait_for_timeout(400)
            for fid in ('c-name','c-company','c-site-title'):  # "דוא"ל" בשורה עם 🗑️, כמו הטלפון, ולכן לא נבדק כאן (T68 בודקת שהשורה לא יוצאת מהמסך)
                if await pg.locator('#'+fid).count()==0: r[f'{fid}: השדה נמצא']=False; continue
                await pg.fill('#'+fid,'קצר'); await pg.wait_for_timeout(120); s1=await pg.evaluate(M,fid)
                r[f'{fid}: ערך קצר – השדה צר ({s1 and s1["w"]})']=bool(s1) and s1['w']<=330
                await pg.fill('#'+fid,'ערך ארוך מאוד שנכתב בשדה כדי לראות שהשדה גדל לפי התוכן שלו ולא יוצא מהטופס'); await pg.wait_for_timeout(120); s2=await pg.evaluate(M,fid)
                r[f'{fid}: ערך ארוך – השדה גדל, או כבר ברוחב המקום שלו ({s2 and s2["w"]} מתוך {s2 and s2["pw"]})']=bool(s2) and bool(s1) and (s2['w']>s1['w'] or s2['w']>=s2['pw']-2)
                r[f'{fid}: ערך ארוך – לא יוצא מהטופס ({s2 and s2["out"]})']=bool(s2) and s2['out']<=1
            sk=await pg.evaluate(M,'c-kind'); r[f'סוג – לא רחב מהאפשרות הארוכה ({sk and sk["w"]})']=bool(sk) and sk['w']<=420
            r['בלי שגיאות']=not eq
            if not all(r.values()): await failshot(pg,'t148')
            await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T148 נכשל:',bad)
            res['T148 רוחב השדות בטופס איש קשר ובחיפוש אנשי הקשר לפי התוכן (ח1)']= not bad
            await b.close()
    except Exception as e:
        print('T148 קרס:',str(e)[:400]); res['T148 רוחב השדות בטופס איש קשר ובחיפוש אנשי הקשר לפי התוכן (ח1)']=False
    # T152 (ח5, PR 42 במאגר הקודם, בקשת היזם 15/12 "לבנות עכשיו"): קובץ מצורף שהוא תמונה גדולה מ-3 מגה לא נכנס לגיבוי (big).
    # בשורת הקובץ בכרטיס יש "🗜 הקטן ושלח לדרייב": עותק JPEG עד 3 מגה נשלח לתיקיית הקבצים, נרשם ok ב-meta/filebackup, הקובץ במשימה לא משתנה,
    # וההערה "לא בגיבוי" נעלמת. קובץ גדול שאינו תמונה – בלי הכפתור.
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        import zlib as _z, struct as _st, base64 as _b64
        def _png(w,h):
            raw=b''.join(b'\x00'+os.urandom(w*3) for _ in range(h))
            ch=lambda t,d:_st.pack('>I',len(d))+t+d+_st.pack('>I',_z.crc32(t+d)&0xffffffff)
            return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',_st.pack('>IIBBBBB',w,h,8,2,0,0,0))+ch(b'IDAT',_z.compress(raw,1))+ch(b'IEND',b'')
        BIGPNG=_png(1200,1000)
        r['תמונת הבדיקה גדולה מ-3 מגה']=len(BIGPNG)>3*1024*1024
        async def pm(init,body,ct):
            pg=await b.new_page(viewport={'width':1400,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.add_init_script(init)
            async def rt(q):
                u=q.request.url
                if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                elif '/_blob/' in u: await q.fulfill(body=body,content_type=ct)
                else: await q.abort()
            await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(3500); return pg,errs
        MC="window.__mcp={callTool:async(s,t,a)=>{(window.__calls=window.__calls||[]).push([s,t,a]); return a&&a.base64Content?{content:[{type:'text',text:JSON.stringify({id:'drvS'})}]}:{}}};window.__bk=new Date(Date.now()-3*864e5).toISOString();"
        pg,errs=await pm(MC+"window.__imgFile=true;",BIGPNG,'image/png')
        fb="()=>{const w=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='filebackup'); const f=w.length&&w[w.length-1][3].files&&w[w.length-1][3].files['asfile000000000000000000000001']; return f||null}"
        f0=await pg.evaluate(fb)
        r['לפני: התמונה נרשמה big']=bool(f0) and f0.get('st')=='big'
        r['לפני: בשורת הגיבוי כתוב שהקובץ לא בגיבוי']='לא בגיבוי' in (await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e?e.textContent:''}"))
        await tab(pg,'כל הפתוחות'); await peek(pg,'t3')
        await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
        btn=pg.locator('#task-t3 .fibox .lrow .fshrink')
        r['בשורת הקובץ יש כפתור הקטנה']=await btn.count()==1
        if await btn.count():  # בדיקת השימושיות (#14 7960290542): מילים בכפתור, לא רק סמל; גובה 36 לפחות
            bt=await btn.first.evaluate("e=>({t:e.textContent,h:e.getBoundingClientRect().height})")
            r[f'בכפתור כתוב "לא בגיבוי" ({bt["t"]})']='לא בגיבוי' in bt['t'] and 'הקטן' in bt['t']
            r[f'גובה הכפתור 36 לפחות ({bt["h"]:.0f})']=bt['h']>=35.5
        # סבב 2 של בודק השימושיות: במצב כהה הכפתור קריא (טקסט בהיר על רקע כהה); בטלפון הכפתור בשורה משלו, והפח נשאר בשורה של הקובץ
        for th,w in (('dark',1400),('light',390)):
            await pg.evaluate("(t)=>document.documentElement.setAttribute('data-theme',t)",th); await pg.set_viewport_size({'width':w,'height':950}); await pg.wait_for_timeout(300)
            if await btn.count():
                cv=await btn.first.evaluate('''e=>{const L=c=>{const m=(c.match(/[\\d.]+/g)||[0,0,0]).slice(0,3).map(Number).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*m[0]+.7152*m[1]+.0722*m[2]};
                  let b=e, bg=getComputedStyle(b).backgroundColor; while(b&&/rgba\\(0, 0, 0, 0\\)|transparent/.test(bg)){b=b.parentElement; bg=b?getComputedStyle(b).backgroundColor:'rgb(255,255,255)'}
                  const a=L(getComputedStyle(e).color), c=L(bg); const ratio=(Math.max(a,c)+.05)/(Math.min(a,c)+.05);
                  const row=e.closest('.lrow'), dl=row.querySelector('.lkdel'), lk=row.querySelector('.lnk'), r=e.getBoundingClientRect();
                  return {ratio, own: !lk || r.top>=lk.getBoundingClientRect().bottom-1, del: !dl || Math.abs(dl.getBoundingClientRect().top-lk.getBoundingClientRect().top)<8}}''')
                if th=='dark': r[f'מצב כהה: הכפתור קריא (ניגוד {cv["ratio"]:.1f})']=cv['ratio']>=4.5
                else:
                    r['טלפון: הכפתור בשורה משלו']=cv['own']
                    r['טלפון: הפח נשאר בשורה של שם הקובץ']=cv['del']
        await pg.evaluate("()=>document.documentElement.removeAttribute('data-theme')"); await pg.set_viewport_size({'width':1400,'height':950}); await pg.wait_for_timeout(300)
        n0=len(await pg.evaluate("()=>window.__calls||[]"))
        if await btn.count(): await btn.first.click(); await pg.wait_for_timeout(4000)
        c=[x for x in (await pg.evaluate("()=>window.__calls||[]"))[n0:] if x[0]=='Google Drive' and x[1]=='create_file' and x[2].get('parentId')=='1XUxcdVAuQi2jxStgcZ6Mx231ArOkVKKC']
        r['נשלח עותק אחד לתיקיית הקבצים']=len(c)==1
        a=c[0][2] if c else {}
        data=_b64.b64decode(a.get('base64Content') or '') if a else b''
        r['העותק הוא JPEG עד 3 מגה']=a.get('contentMimeType')=='image/jpeg' and data[:2]==b'\xff\xd8' and 0<len(data)<=3*1024*1024
        r['שם העותק: #4 – צילום (מוקטן).jpg']=a.get('title')=='#4 – צילום (מוקטן).jpg'
        r['בשם העותק אין תווים נסתרים']=not any(ch in (a.get('title') or '') for ch in '\u2066\u2067\u2068\u2069\u200e\u200f')
        f1=await pg.evaluate(fb)
        r['נרשם ok עם מזהה העותק, מוקטן']=bool(f1) and f1.get('st')=='ok' and f1.get('drive')=='drvS' and f1.get('shrunk') is True and f1.get('orig')==3400000
        t3=[x for x in await pg.evaluate("()=>window.__all('tasks')") if x['id']=='t3'][0]
        r['הקובץ במשימה לא השתנה']=t3.get('files')==[{'id':'asfile000000000000000000000001','name':'צילום.png','type':'image/png','size':3400000}]
        r['ההערה "לא בגיבוי" נעלמה']='לא בגיבוי' not in (await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e?e.textContent:''}"))
        r['הכפתור ירד מהשורה']=await pg.locator('#task-t3 .fibox .lrow .fshrink').count()==0
        tt=await pg.evaluate("()=>document.getElementById('toast').textContent")
        r['הודעה שהעותק המוקטן נשמר בדרייב']='מוקטן' in tt
        r['בהודעה שם הקובץ בבידוד כיוון, כדי שהסיומת לא תתחלף']='\u2068צילום.png\u2069' in tt
        r['בלי שגיאות בדף']=not errs
        await pg.close()
        # ביקורת GPT (#14 7960289622): נעילה תפוסה – לא שולחים לדרייב ולא כותבים רישום; כשל בשמירת הרישום – לא מדווחים הצלחה
        for case in ('busy','setfail'):
            pg,errs=await pm(MC+"window.__imgFile=true;",BIGPNG,'image/png')
            await pg.evaluate("""(c)=>{if(c==='busy') window.__acquire=async()=>({acquired:false});
                if(c==='setfail') window.__failSet=(n,id,d)=>n==='meta'&&id==='filebackup'&&!!d&&!!d.files&&Object.values(d.files).some(x=>x&&x.shrunk)}""",case)
            await tab(pg,'כל הפתוחות'); await peek(pg,'t3'); await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
            n0=len(await pg.evaluate("()=>window.__calls||[]"))
            bx=pg.locator('#task-t3 .fibox .lrow .fshrink')
            if await bx.count(): await bx.first.click(); await pg.wait_for_timeout(8000)
            calls=[x for x in (await pg.evaluate("()=>window.__calls||[]"))[n0:] if x[0]=='Google Drive' and x[1]=='create_file']
            tt=await pg.evaluate("()=>document.getElementById('toast').textContent")
            if case=='busy':
                r['נעילה תפוסה: לא נשלח לדרייב']=len(calls)==0
                r['נעילה תפוסה: הודעה לנסות שוב']='נסה שוב' in tt
                r['נעילה תפוסה: הכפתור שוב לחיץ']=await bx.count()==1 and not await bx.first.is_disabled()
            else:
                r['כשל ברישום: נשלח עותק אחד']=len(calls)==1
                r['כשל ברישום: ההודעה אומרת שהרישום לא נשמר']='לא נשמר' in tt and 'נשמר בדרייב' not in tt
            await pg.close()
        # אחרי כישלון השליחה לדרייב הכפתור חוזר ללחיץ, כדי שאפשר לנסות שוב מיד
        MF="window.__mcp={callTool:async(s,t,a)=>{if(a&&a.base64Content) throw {code:'boom'}; return {}}};window.__bk=new Date(Date.now()-3*864e5).toISOString();"
        pg,errs=await pm(MF+"window.__imgFile=true;",BIGPNG,'image/png')
        await tab(pg,'כל הפתוחות'); await peek(pg,'t3'); await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
        bf=pg.locator('#task-t3 .fibox .lrow .fshrink')
        if await bf.count(): await bf.first.click(); await pg.wait_for_timeout(4000)
        r['אחרי כישלון: הכפתור שוב לחיץ']=await bf.count()==1 and not await bf.first.is_disabled()
        r['אחרי כישלון: הודעה שהשליחה לא הצליחה']='לא הצליחה' in (await pg.evaluate("()=>document.getElementById('toast').textContent"))
        await pg.close()
        pg,errs=await pm(MC,b'%PDF-'+b'0'*(3*1024*1024+10),'application/pdf')
        await tab(pg,'כל הפתוחות'); await peek(pg,'t3'); await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
        r['קובץ PDF גדול – בלי כפתור הקטנה']=await pg.locator('#task-t3 .fibox .lrow .fshrink').count()==0 and (await pg.evaluate(fb) or {}).get('st')=='big'
        await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T152 נכשל:',bad)
        res['T152 תמונה גדולה מ-3 מגה: "🗜 הקטן ושלח לדרייב" שולח עותק מוקטן לגיבוי (ח5)']= not bad
    # T151 (סעיף 3 בביקורת 284, שורה 6; תור הכלי ב7): מחיקת איש קשר מנתקת אותו מכמה משימות, שמירה אחרי שמירה. כשהשמירה של אחת
    # המשימות נכשלת באמצע: איש הקשר נמחק, המשימות האחרות נותקו, מופיעה הודעה שהשינוי לא נשמר, ובמשימה שנכשלה לא מופיע "undefined"
    # ולא שגיאה בדף. (בדיקה בלבד: הרכיב "ד. removeContact" מוגן.)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                ids=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.status!=='inbox');
                  for(const t of window.__all('tasks')) window.__remote('tasks',t.id,{contact_ids:(t.contact_ids||[]).filter(i=>i!=='c2'),vs_id:t.vs_id==='c2'?null:(t.vs_id||null),
                    branches:(t.branches||[]).map(x=>x&&x.for_id==='c2'?{...x,for_id:null}:x)});
                  window.__remote('contacts','c2',{name:'נטע מחיקה'});
                  for(const t of T.slice(0,3)) window.__remote('tasks',t.id,{contact_ids:['c2']});
                  window.__failUpd=(n,id,d)=>n==='tasks'&&id===T[1].id&&d&&'contact_ids' in d;
                  return [T[0].id,T[1].id,T[2].id,T[1].num]}""")
                await pg.wait_for_timeout(400)
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                d=pg.locator('#view #ccard-c2 .trash')
                r[f'{w}: כפתור "מחק" של איש הקשר']=await d.count()>0
                if await d.count():
                    await d.first.click(); await pg.wait_for_timeout(1200)
                    v=await pg.evaluate("""(ids)=>{const g=i=>(window.__get('tasks',i)||{}).contact_ids||[];
                      return {c:!!window.__get('contacts','c2'),a:g(ids[0]).includes('c2'),b:g(ids[1]).includes('c2'),cc:g(ids[2]).includes('c2'),t:document.body.innerText}}""",ids)
                    r[f'{w}: איש הקשר נמחק']=not v['c']
                    r[f'{w}: המשימות האחרות נותקו']=not v['a'] and not v['cc']
                    r[f'{w}: הודעה שהשינוי לא נשמר']='לא נשמר' in v['t']
                    await tab(pg,'כל הפתוחות'); await peek(pg,ids[1]); await pg.wait_for_timeout(300)
                    await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                    txt=await pg.evaluate("()=>{const e=document.querySelector('#view .twin');return e?e.innerText:''}")
                    r[f'{w}: במשימה שנכשלה אין "undefined" ({ids[3]})']='undefined' not in txt
                    if not all(r.values()): await failshot(pg,f't151_{w}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T151 נכשל:',bad)
            res['T151 מחיקת איש קשר: כשל שמירה באמצע הניתוק – השאר נותקו, הודעה, ובלי "undefined" (ב7)']= not bad
            await b.close()
    except Exception as e:
        print('T151 קרס:',str(e)[:400]); res['T151 מחיקת איש קשר: כשל שמירה באמצע הניתוק – השאר נותקו, הודעה, ובלי "undefined" (ב7)']=False
    # T149 (ממצא הבודק על #65, תור הכלי ט5): כשמקלידים מספר משימה מלא, ו-Enter, והמשימה הזו כבר מקושרת – לא מקשרים משימה אחרת
    # (קודם Enter קישר את הבאה ברשימה, למשל #12 במקום #1), ומופיעה הודעה שהמשימה כבר מקושרת. נבדק ב"קשר למשימה קיימת" בכרטיס איש קשר,
    # וב"＋ הוסף" ← "קשר למשימה קיימת" במשימות קשורות בחלון העריכה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                pick=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.num&&t.id!=='t2');
                  const t=T.find(a=>T.some(x=>x!==a&&String(x.num).startsWith(String(a.num))));if(!t) return null;
                  window.__remote('tasks',t.id,{contact_ids:[...new Set([...(t.contact_ids||[]),'c2'])]});return [t.id,t.num]}""")
                r[f'{w}: יש משימה שהמספר שלה הוא תחילת מספר של משימה אחרת (תנאי הבדיקה)']=bool(pick)
                if pick:
                    tid,num=pick; await pg.wait_for_timeout(400)
                    linked=lambda: pg.evaluate("()=>window.__all('tasks').filter(t=>(t.contact_ids||[]).includes('c2')).map(t=>t.id).sort().join(',')")
                    before=await linked()
                    await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                    if await has(pg,'#view #ccard-c2 .foldbtn.ft[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                    await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
                    await pg.click('#view #ccard-c2 .addpop .clinkbtn'); await pg.wait_for_timeout(250)
                    await pg.fill('#clink-c2',str(num)); await pg.wait_for_timeout(200)
                    await pg.press('#clink-c2','Enter'); await pg.wait_for_timeout(800)
                    after=await linked()
                    r[f'{w}: כרטיס איש קשר – Enter לא קישר משימה אחרת']=after==before
                    msg=await pg.evaluate("()=>document.body.innerText")
                    r[f'{w}: כרטיס איש קשר – הודעה ש-#{num} כבר מקושרת']=('#%d כבר מקושרת'%num) in msg
                    if after!=before or ('#%d כבר מקושרת'%num) not in msg: await failshot(pg,f't149_c_{w}')
                    # חלון העריכה, משימות קשורות
                    await pg.close(); pg,eq2=await page(b,H,w=w); eq=eq or eq2
                    big=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.num&&t.id!=='t2');
                      const t=T.find(a=>T.some(x=>x!==a&&String(x.num).startsWith(String(a.num))));return t?t.num:null}""")
                    await tab(pg,'כל הפתוחות'); await edit(pg,'#task-t2',0); await pg.wait_for_timeout(500)
                    await pg.locator('.twin .efold .foldbtn.fr').click(); await pg.wait_for_timeout(300)
                    cnt=lambda: pg.evaluate("()=>{const f=[...document.querySelectorAll('.twin .efold')].map(e=>{const c=e.cloneNode(true);c.querySelectorAll('.addpop').forEach(x=>x.remove());return c.innerText}).join(' ');return (f.match(/#\\d+/g)||[]).length}")
                    async def addexist():
                        ad=pg.locator('.twin .efold .cbox .addmenu-btn, .twin .efold .cbox button:has-text("הוסף")').first
                        if await ad.count(): await ad.click(); await pg.wait_for_timeout(200)
                        await pg.locator('.addpop-item:has-text("קשר למשימה קיימת")').first.click(); await pg.wait_for_timeout(250)
                        await pg.keyboard.type(str(big)); await pg.wait_for_timeout(250); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
                    if big:
                        await addexist(); c1=await cnt()
                        await addexist(); c2=await cnt()
                        r[f'{w}: משימות קשורות – Enter שני על #{big} לא הוסיף משימה אחרת ({c1} → {c2})']=c1==c2
                        msg=await pg.evaluate("()=>document.body.innerText")
                        r[f'{w}: משימות קשורות – הודעה ש-#{big} כבר מקושרת']=('#%d כבר מקושרת'%big) in msg
                        if c1!=c2: await failshot(pg,f't149_r_{w}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T149 נכשל:',bad)
            res['T149 מספר משימה מלא ו-Enter: משימה שכבר מקושרת לא גורמת לקישור של משימה אחרת (ט5)']= not bad
            await b.close()
    except Exception as e:
        print('T149 קרס:',str(e)[:400]); res['T149 מספר משימה מלא ו-Enter: משימה שכבר מקושרת לא גורמת לקישור של משימה אחרת (ט5)']=False
    # T150 (ממצאי הבודק על #49 ו-#47, תור הכלי ט1 ו-ט2): הטקסטים אומרים את מה שעל המסך. בחלון העריכה הכפתור נקרא "ביטול", ולכן
    # שום הודעה לא אומרת ללחוץ "סגור". ובהודעה על מחיקת איש קשר, מספר המשימות כתוב עם מקף ("מ־3 משימות"), ולא "מ3".
    if True:
        r={}
        r['אין הודעה שאומרת ללחוץ "סגור"']='לחץ "סגור"' not in H
        r['בחלון העריכה יש כפתור "ביטול"']="' ביטול')" in H or "'ביטול')" in H
        r['מחיקת איש קשר: "מ־3 משימות" עם מקף']="'־'+linked.length+' משימות'" in H and "' ונותק מ'+(linked.length===1?'משימה אחת':linked.length+' משימות')" not in H
        bad=[k for k,v in r.items() if not v]
        if bad: print('T150 נכשל:',bad)
        res['T150 הטקסטים תואמים למסך: "ביטול" ולא "סגור", ו"מ־3 משימות" עם מקף (ט1, ט2)']= not bad
    # T153 (ג1 ו-ג4, בקשות היזם 45 ו-16): בחירה במשימה בתוצאות שדה היצירה פותחת את חלון המשימה עצמה (ולא רק עוברת לשונית וגוללת),
    # ולחיצה על כרטיס איש קשר בתוצאות החיפוש פותחת אותו במסך אנשי הקשר (ולא רק "⚡ פעולות"). לחיצה על כפתור בתוך הכרטיס לא עוברת מסך.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                t1=await pg.evaluate("()=>window.__all('tasks').find(t=>t.id==='t1')")
                await pg.fill('#capture',t1['text']); await pg.wait_for_timeout(600)
                sel=f'#cmd-res .ritem:has-text("#{t1["num"]} ")'
                if await pg.locator(sel).count():
                    await pg.locator(sel).first.click(); await pg.wait_for_timeout(700)
                    r[f'{w}: בחירה במשימה בתוצאות פותחת את חלון המשימה']=await pg.locator('#view .twin.tpeek #task-t1').count()==1
                else: r[f'{w}: המשימה מופיעה בתוצאות']=False
                await pg.evaluate("()=>{const x=document.querySelector('#view .twin.tpeek .tw-x');if(x)x.click()}"); await pg.wait_for_timeout(300)
                await pg.fill('#capture','משה כהן'); await pg.wait_for_timeout(600)
                if await pg.locator('#cmd-res .ritem.rmore').count(): await pg.locator('#cmd-res .ritem.rmore').first.click(); await pg.wait_for_timeout(400)  # המשימות של איש הקשר באות קודם; איש הקשר אחרי "הצג את כל התוצאות"
                cs='#cmd-res .ritem:has-text("👤 משה כהן")'
                if await pg.locator(cs).count():
                    await pg.locator(cs).first.click(); await pg.wait_for_timeout(600)
                    r[f'{w}: מסך החיפוש מציג את כרטיס איש הקשר']=await pg.locator('#view .sgroup #ccard-c2').count()==1
                    fa=pg.locator('#view .sgroup #ccard-c2 .foldbtn.fa')
                    if await fa.count(): await fa.first.click(); await pg.wait_for_timeout(300)
                    r[f'{w}: "⚡ פעולות" בכרטיס לא עובר מסך']=await pg.locator('#view .sgroup #ccard-c2').count()==1
                    await pg.evaluate("()=>{const m=document.querySelector('#view .sgroup #ccard-c2 .cmain');if(m)m.click()}"); await pg.wait_for_timeout(600)
                    r[f'{w}: לחיצה על הכרטיס פותחת את איש הקשר במסך אנשי הקשר']=await pg.locator('#tab-contacts[aria-selected="true"]').count()==1 and await pg.locator('#crow-c2[aria-current="true"]').count()==1
                else: r[f'{w}: איש הקשר מופיע בתוצאות']=False
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T153 נכשל:',bad)
            res['T153 חיפוש: בחירה במשימה פותחת אותה, ולחיצה על כרטיס איש קשר פותחת אותו (ג1, ג4)']= not bad
            await b.close()
    except Exception as e:
        print('T153 קרס:',str(e)[:400]); res['T153 חיפוש: בחירה במשימה פותחת אותה, ולחיצה על כרטיס איש קשר פותחת אותו (ג1, ג4)']=False
    # T154 (ג2, בקשת היזם 24, 20/12/2026: "כאשר אני רושם ... מילת חיפוש וזה מציג לי תוצאות ולאחר מכן אני לוחץ על [HDR-40] ... זה מכבה את התוצאות
    # וככה אני לא יכול לשלוח לך ביקורת"): הכפתור הצף "מצב תיקון", ולחיצה בזמן מצב תיקון, לא סוגרים את תוצאות החיפוש, את "＋ הוסף" ואת הרשימה הנפתחת "עבור מי"
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.fill('#capture','משה כהן'); await pg.wait_for_timeout(600)
                vis="()=>{const b=document.getElementById('cmd-res');return !!b&&!b.hidden&&b.getBoundingClientRect().height>0&&b.querySelectorAll('.ritem').length>0}"
                r[f'{w}: יש תוצאות לפני מצב תיקון']=await pg.evaluate(vis)
                await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
                r[f'{w}: מצב תיקון פועל']=await pg.evaluate("()=>document.body.classList.contains('fixmode')")
                r[f'{w}: התוצאות נשארו אחרי כניסה למצב תיקון']=await pg.evaluate(vis)
                await pg.mouse.click(5,await pg.evaluate("()=>innerHeight-5")); await pg.wait_for_timeout(300)
                r[f'{w}: התוצאות נשארו אחרי לחיצה בזמן מצב תיקון']=await pg.evaluate(vis)
                await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
                r[f'{w}: התוצאות נשארו אחרי יציאה ממצב תיקון']=await pg.evaluate(vis)
                await pg.close(); e2=[]; e3=[]
                if w!=1400: r[f'{w}: בלי שגיאות']=not eq; continue  # בטלפון הכפתור הצף מוסתר כשחלון פתוח (IMP-348), ולכן החלונות נבדקים רק במחשב
                pg,e2=await page(b,H,w=w); await tab(pg,'כל הפתוחות'); await peek(pg)
                if await pg.locator(C+' .foldbtn.fl').count():
                    await pg.locator(C+' .foldbtn.fl').first.click(); await pg.wait_for_timeout(200)
                    await pg.locator(C+' .lkbox .addmenu-btn').first.click(); await pg.wait_for_timeout(200)
                    r[f'{w}: "＋ הוסף" פתוח']=await pg.locator('.addpop').count()>0
                    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
                    r[f'{w}: "＋ הוסף" נשאר פתוח אחרי כניסה למצב תיקון']=await pg.locator('.addpop').count()>0
                    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(200)
                else: r[f'{w}: לשונית הקישורים בכרטיס']=False
                await pg.close()
                pg,e3=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                await edit(pg,'#view section.group li.item.cardrow',0); await pg.wait_for_timeout(400)
                if await pg.locator('.twin .forpick .fdd-btn').count():
                    await pg.click('.twin .forpick .fdd-btn'); await pg.wait_for_timeout(200)
                    r[f'{w}: הרשימה "עבור מי" פתוחה']=await pg.locator('.fdd.open').count()>0
                    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
                    r[f'{w}: הרשימה "עבור מי" נשארה פתוחה אחרי כניסה למצב תיקון']=await pg.locator('.fdd.open').count()>0
                else: r[f'{w}: השדה "עבור מי" בחלון העריכה']=False
                r[f'{w}: בלי שגיאות']=not eq and not e2 and not e3; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T154 נכשל:',bad)
            res['T154 מצב תיקון לא סוגר את תוצאות החיפוש, את "＋ הוסף" ואת הרשימה הנפתחת (ג2, HDR-40)']= not bad
            await b.close()
    except Exception as e:
        print('T154 קרס:',str(e)[:400]); res['T154 מצב תיקון לא סוגר את תוצאות החיפוש, את "＋ הוסף" ואת הרשימה הנפתחת (ג2, HDR-40)']=False
    # T155 (ג3, בקשת היזם 25, 20/12/2026: "תוצאות החיפוש מוצגות בצורה מאד קטנה ולא ברורה"): כל תוצאה בשדה היצירה היא שורה ברורה –
    # טקסט 16 לפחות, גובה 44 לפחות, תגית סוג ("משימה" / "איש קשר"), ומספר המשימה מודגש
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.fill('#capture','משה כהן'); await pg.wait_for_timeout(600)
                if await pg.locator('#cmd-res .ritem.rmore').count(): await pg.locator('#cmd-res .ritem.rmore').first.click(); await pg.wait_for_timeout(400)
                v=await pg.evaluate("""()=>{const L=[...document.querySelectorAll('#cmd-res .ritem:not(.rmore)')];
                  const one=e=>{const cs=getComputedStyle(e),bf=getComputedStyle(e,'::before'),r=e.getBoundingClientRect();
                    return {t:e.textContent.trim().slice(0,30),fs:parseFloat(cs.fontSize),h:r.height,tag:(bf.content||'').replace(/["']/g,''),num:!!e.querySelector('.rnum'),
                      nb:e.querySelector('.rnum')?parseInt(getComputedStyle(e.querySelector('.rnum')).fontWeight):0}};
                  return L.map(one)}""")
                tasks=[x for x in v if x['t'].startswith('#') or x['num']]; conts=[x for x in v if 'משה כהן' in x['t'] and not x['num']]
                r[f'{w}: יש תוצאות משימה ואיש קשר']=bool(tasks) and bool(conts)
                r[f'{w}: טקסט 16 לפחות בכל התוצאות']=bool(v) and all(x['fs']>=16 for x in v)
                r[f'{w}: גובה 44 לפחות בכל התוצאות']=bool(v) and all(x['h']>=44 for x in v)
                r[f'{w}: תגית "משימה" בכל תוצאת משימה, ומספר מודגש']=bool(tasks) and all(x['tag']=='משימה' and x['num'] and x['nb']>=700 for x in tasks)
                r[f'{w}: תגית "איש קשר" בתוצאת איש קשר']=bool(conts) and all(x['tag']=='איש קשר' for x in conts)
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T155 נכשל:',bad)
            res['T155 תוצאות החיפוש בשדה היצירה ברורות: טקסט 16, גובה 44, תגית סוג ומספר מודגש (ג3)']= not bad
            await b.close()
    except Exception as e:
        print('T155 קרס:',str(e)[:400]); res['T155 תוצאות החיפוש בשדה היצירה ברורות: טקסט 16, גובה 44, תגית סוג ומספר מודגש (ג3)']=False
    # T156 (ה1, בקשת היזם 43, 21/12: "בתגית איש קשר במשימה מוצגת החברה בלי המחלקה"): בשורת איש הקשר בכרטיס המשימה מופיעה גם המחלקה,
    # וגם ברשימת הבחירה "שייך איש קשר קיים". מה שכבר כתוב בשם לא חוזר (subLine, ח3)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.evaluate("()=>window.__remote('contacts','c2',{company:'חברת בדיקה',department:'מחלקת שירות',role:'נציג'})"); await pg.wait_for_timeout(300)
                await tab(pg,'כל הפתוחות'); await peek(pg,'t1')
                if await pg.locator(C+' .foldbtn.fc').count():
                    await pg.locator(C+' .foldbtn.fc').first.click(); await pg.wait_for_timeout(300)
                    sub=await pg.evaluate("()=>{const b=document.querySelector('#view .twin .lnbtn[data-contact=\"c2\"] .lsub');return b?b.textContent:''}")
                    r[f'{w}: בשורת איש הקשר: תפקיד, מחלקה וחברה ("{sub}")']='מחלקת שירות' in sub and 'חברת בדיקה' in sub and 'נציג' in sub
                    await pg.evaluate("()=>{const b=document.querySelector('#view .twin .lnbtn[data-contact=\"c2\"]');const x=b&&b.closest('.lbox')&&b.closest('.lbox').querySelector('.addmenu-btn');if(x)x.click()}"); await pg.wait_for_timeout(250)
                    it=pg.locator('.addpop-item:has-text("שייך איש קשר קיים")')
                    if await it.count():
                        await it.first.click(); await pg.wait_for_timeout(300)
                        lab=await pg.evaluate("()=>{const e=[...document.querySelectorAll('.addpop-item')].find(x=>x.textContent.includes('משה כהן'));return e?e.textContent:''}")
                        r[f'{w}: ברשימת הבחירה גם המחלקה ("{lab}")']='מחלקת שירות' in lab
                    else: r[f'{w}: "שייך איש קשר קיים" ברשימה']=False
                else: r[f'{w}: לשונית אנשי הקשר בכרטיס']=False
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T156 נכשל:',bad)
            res['T156 המחלקה של איש הקשר מופיעה בשורה שלו בכרטיס המשימה וברשימת הבחירה (ה1)']= not bad
            await b.close()
    except Exception as e:
        print('T156 קרס:',str(e)[:400]); res['T156 המחלקה של איש הקשר מופיעה בשורה שלו בכרטיס המשימה וברשימת הבחירה (ה1)']=False
    # T157 (ה2, בקשת היזם 44, 21/12: "באריח, נושא המשימה ושם המחלקה של 'מול מי' נראים אותו דבר"): באריח הנושא לבד בשורה הראשונה,
    # ו"מול מי" / "עבור מי" בשורה נפרדת מתחתיו, עם 🏢. בכרטיס המלא (בחלון) הכותרת לא משתנה
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.evaluate("()=>{window.__remote('contacts','c3',{name:'גזברות העירייה · מחלקת גבייה',department:'מחלקת גבייה'});window.__remote('tasks','t1',{vs_id:'c3'})}"); await pg.wait_for_timeout(300)
                await tab(pg,'כל הפתוחות')
                v=await pg.evaluate("""()=>{const li=document.getElementById('task-t1'); if(!li) return null; const bd=li.querySelector('.txt bdi'), vs=li.querySelector('.tvs');
                  const t=window.__all('tasks').find(x=>x.id==='t1'); const a=bd&&bd.getBoundingClientRect(), c=vs&&vs.getBoundingClientRect();
                  return {tile:li.classList.contains('tile'),title:bd?bd.textContent:'',text:t.text,vs:vs?vs.textContent:'',below:!!(a&&c&&c.top>=a.bottom-1)}}""")
                if not v: r[f'{w}: האריח של משימה #2']=False; await pg.close(); continue
                r[f'{w}: באריח – הנושא לבד בשורה הראשונה ("{v["title"]}")']=v['tile'] and v['title']==v['text']
                r[f'{w}: באריח – "מול מי" בשורה נפרדת עם 🏢 ("{v["vs"]}")']='🏢' in v['vs'] and 'מול גזברות העירייה' in v['vs'] and v['below']
                await peek(pg,'t1')
                full=await pg.evaluate("()=>{const b=document.querySelector('#view .twin #task-t1 .txt bdi');return b?b.textContent:''}")
                r[f'{w}: בכרטיס המלא הכותרת עם "מול מי", כמו קודם']='מול גזברות העירייה' in full
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T157 נכשל:',bad)
            res['T157 באריח: הנושא לבד, ו"מול מי" בשורה נפרדת עם 🏢 (ה2)']= not bad
            await b.close()
    except Exception as e:
        print('T157 קרס:',str(e)[:400]); res['T157 באריח: הנושא לבד, ו"מול מי" בשורה נפרדת עם 🏢 (ה2)']=False
    # T161 (292ב חלק ראשון, "כיוון ב" שהתקבל 7960083689): ריבועי הסיכום במסך הראשון צבועים – אדום לדורש טיפול (#C62828),
    # כתום לממתין למיון (#B4500A), סגול לבלי תאריך (#6B46C1), טקסט לבן בניגוד 4.5 לפחות, מספר 32 (24 בטלפון),
    # והאייקון בעיגול לבן. ריבוע שהמספר בו 0 חוזר לרקע הרגיל של כרטיס, בלי צבע.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            exp={'red':'rgb(198, 40, 40)','org':'rgb(180, 80, 10)','gry':'rgb(107, 70, 193)'}
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
                async def rt(q):
                    u=q.request.url
                    if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                    else: await q.abort()
                await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(800)
                g=await pg.evaluate("""()=>{
                  const L=c=>{const m=c&&c.match(/[0-9.]+/g);if(!m)return null;const v=m.slice(0,3).map(Number).map(x=>{x/=255;return x<=0.04045?x/12.92:Math.pow((x+0.055)/1.055,2.4)});return 0.2126*v[0]+0.7152*v[1]+0.0722*v[2]};
                  const cr=(a,b)=>{const x=L(a),y=L(b);if(x==null||y==null)return 0;return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)};
                  const one=(sel)=>{const t=document.querySelector('#brief '+sel);if(!t)return null;const n=t.querySelector('.tn'),i=t.querySelector('.ti');
                    return {n:n?n.textContent:'',bg:getComputedStyle(t).backgroundColor,fg:n?getComputedStyle(n).color:'',size:n?parseFloat(getComputedStyle(n).fontSize):0,ti:i?getComputedStyle(i).backgroundColor:'',cls:t.className}};
                  const o={red:one('.btile.red'),org:one('.btile.org'),gry:one('.btile.gry')};o.ratio={};
                  for(const k of ['red','org','gry'])if(o[k])o.ratio[k]=cr(o[k].bg,o[k].fg);
                  return o}""")
                for k,v in exp.items():
                    r[f'{w}: {k} – רקע {v}']=bool(g.get(k)) and g[k]['bg']==v
                    r[f'{w}: {k} – טקסט לבן']=bool(g.get(k)) and g[k]['fg']=='rgb(255, 255, 255)'
                    r[f'{w}: {k} – ניגוד 4.5 לפחות']=g.get('ratio',{}).get(k,0)>=4.5
                    r[f'{w}: {k} – האייקון בעיגול לבן']=bool(g.get(k)) and g[k]['ti']=='rgb(255, 255, 255)'
                    want=32 if w>=1400 else 24
                    r[f'{w}: {k} – מספר {want}']=bool(g.get(k)) and abs(g[k]['size']-want)<0.6
                await pg.evaluate("()=>{for(const t of window.__all('tasks')) if(t.status==='inbox') window.__remote('tasks',t.id,{status:'open'})}")
                await pg.wait_for_timeout(400)
                z=await pg.evaluate("()=>{const t=document.querySelector('#brief .btile.org');if(!t)return null;const n=t.querySelector('.tn');return {n:n?n.textContent:'',bg:getComputedStyle(t).backgroundColor,fg:n?getComputedStyle(n).color:'',cls:t.className}}")
                r[f'{w}: ריבוע עם 0 – המספר 0 ומסומן zero']=bool(z) and z['n']=='0' and 'zero' in z['cls']
                r[f'{w}: ריבוע עם 0 – בלי צבע, רקע כרטיס']=bool(z) and z['bg'] not in exp.values()
                r[f'{w}: ריבוע עם 0 – הטקסט אינו לבן']=bool(z) and z['fg']!='rgb(255, 255, 255)'
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T161 נכשל:',bad)
            res['T161 ריבועי הסיכום במסך הראשון צבועים, טקסט לבן, מספר גדול ואייקון בעיגול לבן; ריבוע עם 0 בלי צבע (292ב חלק 1)']= not bad
            await b.close()
    except Exception as e:
        print('T161 קרס:',str(e)[:400]); res['T161 ריבועי הסיכום במסך הראשון צבועים, טקסט לבן, מספר גדול ואייקון בעיגול לבן; ריבוע עם 0 בלי צבע (292ב חלק 1)']=False
    # T160 (גרסה 292, עיצוב "כיוון ב" ובקשה 19: "ההורדה היא תמיד אותו חץ אל קו"): כל כפתור הורדה בכלי מראה את אותו סמל, חץ אל קו (svg.i-down),
    # ולא את ⬇️: בשורת הקובץ, בחלון הצגת הקובץ, וב"הורד קוד" שבתפריט "עוד". השמות לקוראי מסך נשארים
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            import zlib as _z, struct as _st
            def _png(w,h):
                raw=b''.join(b'\x00'+b'\x80'*(w*3) for _ in range(h))
                ch=lambda t,d:_st.pack('>I',len(d))+t+d+_st.pack('>I',_z.crc32(t+d)&0xffffffff)
                return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',_st.pack('>IIBBBBB',w,h,8,2,0,0,0))+ch(b'IDAT',_z.compress(raw,1))+ch(b'IEND',b'')
            PNG=_png(40,30)
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
                async def rt(q):
                    u=q.request.url
                    if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                    elif '/_blob/' in u: await q.fulfill(body=PNG,content_type='image/png')
                    else: await q.abort()
                await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(800)
                # קובץ תמונה במשימה t3 (בנתוני הבדיקה יש שם PDF, ו-PDF יורד בלי חלון)
                await pg.evaluate("()=>window.__remote('tasks','t3',{files:[{id:'asfile000000000000000000000001',name:'תמונה.png',type:'image/png',size:1200}]})"); await pg.wait_for_timeout(300)
                dl=await pg.evaluate("()=>{const e=document.getElementById('dl-code');return e?{svg:!!e.querySelector('svg.i-down'),emo:e.textContent.includes('⬇')}:null}")
                r[f'{w}: "הורד קוד" – חץ אל קו, בלי ⬇️']=bool(dl) and dl['svg'] and not dl['emo']
                await tab(pg,'כל הפתוחות'); await peek(pg,'t3'); await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
                fd=await pg.evaluate("()=>{const e=document.querySelector('#task-t3 .fibox .lrow .fdown');return e?{svg:!!e.querySelector('svg.i-down'),emo:e.textContent.includes('⬇'),al:e.getAttribute('aria-label')||''}:null}")
                r[f'{w}: בשורת הקובץ – חץ אל קו, בלי ⬇️']=bool(fd) and fd['svg'] and not fd['emo']
                r[f'{w}: בשורת הקובץ – השם לקורא מסך נשאר']=bool(fd) and 'הורד' in fd['al']
                await pg.evaluate("()=>{const a=document.querySelector('#view .twin #task-t3 .fibox .lrow .lnk');if(a)a.click()}"); await pg.wait_for_timeout(1500)
                fv=await pg.evaluate("()=>{const e=[...document.querySelectorAll('.fvhead button')].find(x=>/הורד/.test(x.textContent));return e?{svg:!!e.querySelector('svg.i-down'),emo:e.textContent.includes('⬇')}:null}")
                r[f'{w}: בחלון הצגת הקובץ – "הורד" עם חץ אל קו, בלי ⬇️']=bool(fv) and fv['svg'] and not fv['emo']
                if not (fv and fv['svg']): print('T160v',w,fv,(await pg.evaluate("()=>{const v=document.querySelector('.fview');return v?v.outerHTML.slice(0,400):'אין חלון'}")),await pg.evaluate("()=>document.getElementById('toast').textContent"))
                sz=await pg.evaluate("()=>[...document.querySelectorAll('svg.i-down')].filter(s=>s.getBoundingClientRect().width).map(s=>Math.round(s.getBoundingClientRect().width))")
                r[f'{w}: הסמל בגודל סביר ({sz})']=bool(sz) and all(10<=x<=28 for x in sz)
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T160 נכשל:',bad)
            res['T160 כל כפתור הורדה מראה אותו סמל, חץ אל קו (גרסה 292, בקשה 19)']= not bad
            await b.close()
    except Exception as e:
        print('T160 קרס:',str(e)[:400]); res['T160 כל כפתור הורדה מראה אותו סמל, חץ אל קו (גרסה 292, בקשה 19)']=False
    # T159 (גרסה 291, כיוון ב שהיזם אישר, ו-ה7 "באריח צריך לחיצה נוספת על 'פתיחה ←'"): לחיצה אחת על האריח פותחת את חלון המשימה,
    # ולכן באריח אין "פתיחה ←". באריח רק הצעד הבא, בלי שורת העדכון האחרון החתוכה. בחלון: הלשוניות, העדכון האחרון ו"פתיחה ←" לעריכה
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.evaluate("()=>window.__remote('tasks','t1',{notes:'20.12.2026 – עדכון אחרון לבדיקה T159'})"); await pg.wait_for_timeout(300)
                await tab(pg,'כל הפתוחות')
                v=await pg.evaluate("""()=>{const li=document.querySelector('#view section.group #task-t1'); if(!li) return null;
                  return {tile:li.classList.contains('tile'),open:li.querySelectorAll('.bopen').length,txt:li.textContent.includes('פתיחה ←'),ls:li.querySelectorAll('.blastl').length,nx:!!li.querySelector('.bnext'),
                    done:!!li.querySelector('.cfoot .bends button')}}""")
                if not v: r[f'{w}: האריח של משימה t1']=False; await pg.close(); continue
                r[f'{w}: באריח אין "פתיחה ←" ({v["open"]})']=v['tile'] and v['open']==0 and not v['txt']
                r[f'{w}: באריח אין שורת עדכון אחרון ({v["ls"]})']=v['ls']==0
                r[f'{w}: באריח יש "הצעד הבא"']=v['nx']
                r[f'{w}: באריח נשאר כפתור הסיום']=v['done']
                # בודק השימושיות (7964967192): overflow חותך בגבול הריפוד, ולכן ריפוד תחתון בתיבה חתוכה מראה פס של שורה שלישית
                cut=await pg.evaluate("()=>[...document.querySelectorAll('#view section.group li.item.cardrow.tile .bnext')].filter(e=>e.scrollHeight>e.clientHeight+1&&parseFloat(getComputedStyle(e).paddingBottom)>0).map(e=>e.closest('li').id)")
                r[f'{w}: "הצעד הבא" ארוך באריח – בלי פס של שורה שלישית ({cut[:3]})']=not cut
                await pg.locator('#view section.group #task-t1 .txt').click(); await pg.wait_for_timeout(400)
                g=await pg.evaluate("""()=>{const c=document.querySelector('#view .twin #task-t1'); return {win:!!c,tabs:c?c.querySelectorAll('.tstrip>.ttab').length:0,
                  ls:c?c.textContent.includes('עדכון אחרון לבדיקה T159'):false,edit:!!(c&&c.querySelector('.bopen'))}}""")
                r[f'{w}: לחיצה אחת על האריח פותחת את חלון המשימה עם הלשוניות ({g["tabs"]})']=g['win'] and g['tabs']>=6
                r[f'{w}: בחלון רואים את העדכון האחרון']=g['ls']
                r[f'{w}: בחלון יש "פתיחה ←" לעריכה']=g['edit']
                if g['edit']:
                    await pg.locator('#view .twin #task-t1 .bopen').first.click(); await pg.wait_for_timeout(400)
                    r[f'{w}: "פתיחה ←" בחלון פותח עריכה']=await pg.evaluate("()=>!!document.querySelector('#view .twin li.item.editing')")
                r[f'{w}: בלי גלילה הצידה']=await pg.evaluate("()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth")
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T159 נכשל:',bad)
            res['T159 לחיצה אחת על האריח פותחת את המשימה; באריח אין "פתיחה ←" ואין עדכון אחרון חתוך (גרסה 291)']= not bad
            await b.close()
    except Exception as e:
        print('T159 קרס:',str(e)[:400]); res['T159 לחיצה אחת על האריח פותחת את המשימה; באריח אין "פתיחה ←" ואין עדכון אחרון חתוך (גרסה 291)']=False
    # T158 (בקשת היזם 26, 20/12; שלב ז, D-042): הוספת קובץ בגרירה לחלק הקבצים – בכרטיס ובחלון העריכה.
    # גרירה של שני קבצים על חלק הקבצים מוסיפה את שניהם, ברישום אחד, כמו בחירה מהמחשב. בזמן הגרירה יש סימן שאפשר לשחרר.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for where in ('card','editor'):
                pg,eq=await page(b,H,w=1400); await tab(pg,'כל הפתוחות')
                if where=='card':
                    await peek(pg,'t0'); B='#task-t0'
                    await pg.locator(B+' .foldbtn.ff').click(); await pg.wait_for_timeout(200)
                else:
                    await edit(pg,'#task-t0'); await pg.wait_for_timeout(500); B='.twin'  # 291: דרך החלון
                    await pg.locator(B+' .efold .foldbtn.ff').click(); await pg.wait_for_timeout(200)
                n0=await pg.evaluate("()=>((window.__get('tasks','t0')||{}).files||[]).length")
                await pg.evaluate("()=>{window.__w=[]}")
                st=await pg.evaluate("""(B)=>{const box=document.querySelector(B+' .fibox'); if(!box) return {err:'אין חלק קבצים'};
                    const dt=new DataTransfer(); dt.items.add(new File(['%PDF-1.4 a'],'גרור 1.pdf',{type:'application/pdf'})); dt.items.add(new File(['%PDF-1.4 b'],'גרור 2.pdf',{type:'application/pdf'}));
                    const ov=new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:dt}); box.dispatchEvent(ov);
                    const mark=box.classList.contains('fdrop');
                    const dr=new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}); box.dispatchEvent(dr);
                    return {prevented:ov.defaultPrevented&&dr.defaultPrevented,mark,after:box.classList.contains('fdrop')}}""",B)
                await pg.wait_for_timeout(1200)
                n1=await pg.evaluate("()=>((window.__get('tasks','t0')||{}).files||[]).length")
                w=await pg.evaluate("()=>(window.__w||[]).filter(x=>x[1]==='tasks'&&x[2]==='t0'&&x[3]&&x[3].files).length")
                r[f'{where}: חלק הקבצים מקבל גרירה ({st})']=not st.get('err') and st.get('prevented')
                r[f'{where}: בזמן הגרירה יש סימן, ואחרי השחרור הוא נעלם']=bool(st.get('mark')) and not st.get('after')
                r[f'{where}: שני הקבצים נוספו ({n0} ← {n1})']=n1==n0+2
                r[f'{where}: רישום אחד של המשימה (נמצאו {w})']=w==1
                r[f'{where}: חלק הקבצים נשאר פתוח']=await pg.locator(B+' .fibox').count()>=1
                if where=='card':  # סבב 2 של בודק השימושיות: שחרור מחוץ לחלק הקבצים – הדפדפן לא פותח את הקובץ, ולא נוסף קובץ
                    n2=n1
                    o=await pg.evaluate("""()=>{const dt=new DataTransfer(); dt.items.add(new File(['%PDF-1.4 c'],'בחוץ.pdf',{type:'application/pdf'}));
                        const t=document.querySelector('#tabs')||document.body; const ov=new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:dt}); t.dispatchEvent(ov);
                        const dr=new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}); t.dispatchEvent(dr); return ov.defaultPrevented&&dr.defaultPrevented}""")
                    await pg.wait_for_timeout(600)
                    n3=await pg.evaluate("()=>((window.__get('tasks','t0')||{}).files||[]).length")
                    r['card: שחרור מחוץ לחלק הקבצים לא נפתח בדפדפן']=o
                    r['card: שחרור מחוץ לחלק הקבצים לא מוסיף קובץ']=n3==n2
                    r['card: הודעה איפה לשחרר']='חלק הקבצים' in (await pg.evaluate("()=>document.getElementById('toast').textContent"))
                r[f'{where}: בלי שגיאות']=not eq
                await pg.close()
            await b.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T158 נכשל:',bad)
        res['T158 הוספת קובץ בגרירה לחלק הקבצים, בכרטיס ובחלון העריכה (בקשה 26)']= not bad
    except Exception as e:
        print('T158 קרס:',e); res['T158 הוספת קובץ בגרירה לחלק הקבצים, בכרטיס ובחלון העריכה (בקשה 26)']=False
    # T166 (D-047, היזם 23/12: מספור MAJOR.MINOR.PATCH; המספר הישן נשאר כשם נוסף): בתפריט "⚙️ עוד" כתוב "גרסה X.Y.Z (N)",
    # כש-X.Y.Z הוא APP_SEMVER ו-N הוא APP_VERSION שבקוד. כך רואים את המספר החדש, והמספר הישן עוד מוצג ליד
    try:
        import re
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            mv=re.search(r"const APP_VERSION=(\d+);",H); ms=re.search(r"const APP_SEMVER='(\d+\.\d+\.\d+)';",H)
            r['יש APP_VERSION בקוד']=bool(mv)
            r['יש APP_SEMVER בקוד, בצורה X.Y.Z']=bool(ms)
            for w in (1280,390):
                pg,eq=await page(b,H,w=w)
                await pg.click('#more-btn'); await pg.wait_for_timeout(250)
                v=await pg.evaluate("()=>{const e=document.getElementById('more-ver');return e?{t:e.textContent.trim(),vis:!!(e.offsetWidth||e.offsetHeight)}:null}")
                exp=f'גרסה {ms.group(1)} ({mv.group(1)})' if (mv and ms) else '?'
                r[f'{w}: בתפריט "{(v or {}).get("t")}" (צפוי "{exp}")']=bool(v) and v['t']==exp
                r[f'{w}: המספר גלוי בתפריט']=bool(v) and v['vis']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T166 נכשל:',bad[:12])
            res['T166 מספר הגרסה בתפריט "עוד" בשיטה החדשה: "גרסה X.Y.Z (N)" (D-047)']= not bad
            await b.close()
    except Exception as e:
        print('T166 קרס:',str(e)[:400]); res['T166 מספר הגרסה בתפריט "עוד" בשיטה החדשה: "גרסה X.Y.Z (N)" (D-047)']=False
    # T164 (גרסה 292ב, עיצוב "כיוון ב" שהיזם בחר: "צבע לכל סוג משימה"): באריחים ברשימה ובכרטיסים במסך הראשון, שם הסוג בתגית
    # מעוגלת בצבע שלו. הכרעת המעצב (מרכז ההודעות 7992877994): אדום, כתום וירוק שמורים לדחיפות, ולכן התגית ברקע בהיר עם אות כהה
    # וקריאה (ניגוד 4.5 לפחות): משימה כחול, מעקב סגול, תזכורת חוזרת טורקיז. השורה עצמה לא משתנה (הסוג, הרשימה והמספר, באותו סדר)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            EXP={'task':('משימה','rgb(219, 234, 254)'),'follow':('מעקב','rgb(237, 233, 254)'),'rem':('תזכורת חוזרת','rgb(204, 251, 241)')}
            # כל כרטיס נבדק בנפרד, לפי המזהה שלו: בלי זה כרטיס מאוחר מאותו סוג דרס תוצאה של קודם (CodeRabbit r5059087638).
            # והשורה כולה מושווית למלל המצופה מהנתונים – הסוג, הרשימה והמספר, באותו סדר (CodeRabbit r5059087641)
            Q="""(sel)=>{const L=c=>{const m=(c.match(/[\\d.]+/g)||[0,0,0]).slice(0,3).map(Number).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*m[0]+.7152*m[1]+.0722*m[2]};
              const cr=(a,b)=>{const x=L(a),y=L(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
              const one=(c)=>{const box=c.closest('[id]'),id=box?box.id.replace(/^(task|bcard)-/,''):'';
                const t=window.__all('tasks').find(x=>x.id===id); if(!t) return {id,missing:true};
                const dk=['task','follow','rem'].find(x=>box.classList.contains('k-'+x)), KN={task:'משימה',follow:'מעקב',rem:'תזכורת חוזרת'};
                const exp=[KN[dk],t.list,t.num?'#'+t.num:''].filter(Boolean).join(' · ');
                const k=c.querySelector('.kpill'),s=k?getComputedStyle(k):null;
                return {id,num:t.num,dk,exp,has:!!k,one:c.querySelectorAll('.kpill').length,k:k?['task','follow','rem'].find(x=>k.classList.contains('k-'+x)):'',
                  txt:k?k.textContent:'',bg:s?s.backgroundColor:'',c:s?cr(s.color,s.backgroundColor):0,
                  first:k?c.firstChild===k:false,line:c.textContent.replace(/\\s+/g,' ').trim(),rad:s?parseFloat(s.borderTopLeftRadius):0}};
              return [...document.querySelectorAll(sel)].map(one)}"""
            for w in (1280,390):
                for th in ('light','dark'):
                    pg,eq=await page(b,H,w=w)
                    await pg.evaluate("(t)=>document.documentElement.setAttribute('data-theme',t)",th); await pg.wait_for_timeout(200)
                    tag=f'{w} {th}'
                    hb=await pg.evaluate(Q,'#brief .bcard .bcat')
                    await tab(pg,'כל הפתוחות')
                    hl=await pg.evaluate(Q,'#view li.item.cardrow.tile .ccat')
                    for nm,v in (('מסך ראשון',hb),('רשימה',hl)):
                        r[f'{tag} {nm}: יש כרטיסים']=len(v)>0
                        r[f'{tag} {nm}: לכל כרטיס יש משימה מתאימה']=all(not x.get('missing') for x in v)
                        kinds=set()
                        for x in v:
                            if x.get('missing'): continue
                            e=EXP.get(x['dk'],('',''))
                            kinds.add(x['dk'])
                            cid=f'{nm} #{x["num"]} ({x["dk"]})'
                            r[f'{tag} {cid}: תגית סוג אחת']=x['has'] and x['one']==1
                            r[f'{tag} {cid}: התגית לפי הסוג של הנתונים']=x['k']==x['dk']
                            r[f'{tag} {cid}: השם בתגית ({x["txt"]})']=x['txt']==e[0]
                            r[f'{tag} {cid}: הצבע ({x["bg"]})']=x['bg']==e[1]
                            r[f'{tag} {cid}: קריא ({x["c"]:.1f})']=x['c']>=4.5
                            r[f'{tag} {cid}: מעוגלת']=x['rad']>=6
                            r[f'{tag} {cid}: התגית ראשונה בשורה']=x['first']
                            r[f'{tag} {cid}: השורה במלואה כמו קודם ({x["line"]})']=x['line']==x['exp']
                        if nm=='רשימה': r[f'{tag} {nm}: שלושת הסוגים מופיעים ({sorted(kinds)})']=kinds=={'task','follow','rem'}
                    r[f'{tag}: בלי גלילה הצידה']=await pg.evaluate("()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth")
                    r[f'{tag}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T164 נכשל:',bad[:12])
            res['T164 סוג המשימה בתגית צבעונית בהירה: משימה כחול, מעקב סגול, תזכורת חוזרת טורקיז (292ב חלק 4)']= not bad
            await b.close()
    except Exception as e:
        print('T164 קרס:',str(e)[:400]); res['T164 סוג המשימה בתגית צבעונית בהירה: משימה כחול, מעקב סגול, תזכורת חוזרת טורקיז (292ב חלק 4)']=False
    # T165 (292ב חלק חמישי, "כיוון ב"): גופן הטקסט Rubik (400, 500, 600, 700). הכותרות נשארות Secular One, ואחריו Rubik.
    # בלי רשת הכלי נטען ועובד עם הגופנים החלופיים (הבדיקות חוסמות בקשות חיצוניות, ולכן זה המצב שנבדק כאן).
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
                async def rt(q):
                    u=q.request.url
                    if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                    else: await q.abort()
                await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(1200)
                g=await pg.evaluate("""()=>{const bf=getComputedStyle(document.body).fontFamily;
                  const h=document.querySelector('h1'); const hf=h?getComputedStyle(h).fontFamily:'';
                  const lk=[...document.querySelectorAll('link[rel=stylesheet]')].map(l=>l.getAttribute('href')||'').join(' ');
                  return {bf,hf,lk,items:document.querySelectorAll('#brief .btile').length}}""")
                r[f'{w}: גוף הטקסט Rubik']= 'rubik' in g['bf'].lower()
                r[f'{w}: גופן חלופי לגוף (עובד בלי רשת)']= ('segoe ui' in g['bf'].lower()) or ('arial' in g['bf'].lower())
                r[f'{w}: הכותרות Secular One, ואחריו Rubik']= g['hf'].lower().replace('"','').startswith('secular one') and 'rubik' in g['hf'].lower()
                r[f'{w}: הקישור לגופנים מבקש Rubik']= 'rubik' in g['lk'].lower()
                # 292ב חלק 5, הידוק: הסדר בכל מחסנית, ארבעת המשקלים שהעיצוב מבקש, וכל משקל שנרנדר בפועל טעון בקישור
                bf=[x.strip().strip('"\'') for x in g['bf'].split(',')]; hf=[x.strip().strip('"\'') for x in g['hf'].split(',')]
                r[f'{w}: במחסנית הגוף Rubik ראשון, והחלופי אחריו']= bf[0].lower()=='rubik' and any(x.lower() in ('segoe ui','arial') for x in bf[1:])
                r[f'{w}: במחסנית הכותרות Secular One ראשון ו-Rubik שני']= hf[0].lower()=='secular one' and hf[1].lower()=='rubik'
                req=set()
                for part in g['lk'].lower().replace('+',' ').split('family=')[1:]:
                    fam=part.split('&')[0]
                    if fam.startswith('rubik'):
                        if ':' in fam: req={int(x) for x in fam.split('@')[1].split(';') if x.strip().isdigit()}
                r[f'{w}: הקישור מבקש את ארבעת משקלי Rubik שהעיצוב מבקש (400;500;600;700)']= {400,500,600,700} <= req
                rd=await pg.evaluate("""()=>{const out=new Set(),bad=[];
                  for(const e of document.querySelectorAll('#view *, #brief *')){const s=getComputedStyle(e); if(!s.fontFamily.toLowerCase().includes('rubik')) continue;
                    if(!e.getClientRects().length||!e.textContent.trim()) continue; const w=parseInt(s.fontWeight)||400; out.add(w); }
                  return {w:[...out]}}""")
                r[f'{w}: כל משקל שנרנדר ב-Rubik טעון בקישור ({sorted(rd["w"])})']= all(x in req for x in rd['w'])
                r[f'{w}: לפחות שלושה משקלים בשימוש']= len(rd['w'])>=3
                r[f'{w}: בלי רשת הכלי נטען (שלושת ריבועי הסיכום קיימים)']= g['items']==3
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T165 נכשל:',bad)
            res['T165 גופן הטקסט Rubik, כותרות Secular One ואחריו Rubik, ועבודה בלי רשת (292ב חלק 5)']= not bad
            await b.close()
    except Exception as e:
        print('T165 קרס:',str(e)[:400]); res['T165 גופן הטקסט Rubik, כותרות Secular One ואחריו Rubik, ועבודה בלי רשת (292ב חלק 5)']=False
    # T163 (292ב חלק 3, עיצוב "כיוון ב" 7960083689: "אייקון לבן בתוך ריבוע מעוגל, בצבע של הלשונית"): בשש הלשוניות של חלון המשימה
    # הסמל (📌 ⚡ 👤 🔗 ↔ 📎) הוחלף באייקון לבן בריבוע מעוגל בצבע הלשונית: הצעד הבא ירוק, פעולות כתום, אנשי קשר כחול,
    # קישורים סגול, משימות קשורות טורקיז, קבצים כחול. שם הלשונית והתיאור לקורא מסך נשארו. 1280 ו-390, בהיר וכהה
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            EXP={'fn':'rgb(31, 122, 85)','fa':'rgb(180, 80, 10)','fc':'rgb(29, 78, 216)','fl':'rgb(107, 70, 193)','fr':'rgb(15, 118, 110)','ff':'rgb(29, 78, 216)'}
            for w in (1280,390):
                for th in ('light','dark'):
                    pg,eq=await page(b,H,w=w)
                    await pg.evaluate("(t)=>document.documentElement.setAttribute('data-theme',t)",th)
                    await tab(pg,'כל הפתוחות'); await peek(pg)
                    v=await pg.evaluate("""()=>{const L=c=>{const m=(c.match(/[\\d.]+/g)||[0,0,0]).slice(0,3).map(Number).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*m[0]+.7152*m[1]+.0722*m[2]};
                      const cr=(a,b)=>{const x=L(a),y=L(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
                      const li=document.querySelector('#view .twin li.item.cardrow'); if(!li) return null;
                      return [...li.querySelectorAll('.tstrip .ttab')].map(t=>{const k=['fn','fa','fc','fl','fr','ff'].find(c=>t.classList.contains(c)),i=t.querySelector('.tico'),g=i&&i.querySelector('svg path');
                        const bg=i?getComputedStyle(i).backgroundColor:'',st=g?getComputedStyle(g).stroke:'',ir=i?i.getBoundingClientRect():{width:0,height:0};
                        return {k,bg,st,c:(bg&&st)?cr(st,bg):0,w:ir.width,h:ir.height,
                          emo:/[📌⚡👤🔗↔📎]/u.test([...t.querySelectorAll('.ti')].map(x=>x.textContent).join('')),
                          lab:t.getAttribute('aria-label')||''}})}""")
                    tag=f'{w} {th}'
                    r[f'{tag}: יש חלון עם שש לשוניות']=bool(v) and len(v)==6
                    for x in (v or []):
                        k=x['k']
                        r[f'{tag} {k}: צבע הריבוע ({x["bg"]})']=x['bg']==EXP.get(k)
                        r[f'{tag} {k}: אייקון לבן ({x["st"]})']=x['st']=='rgb(255, 255, 255)'
                        r[f'{tag} {k}: האייקון נראה על הריבוע ({x["c"]:.1f})']=x['c']>=3
                        r[f'{tag} {k}: ריבוע בגודל סביר ({x["w"]:.0f}x{x["h"]:.0f})']=16<=x['w']<=30 and abs(x['w']-x['h'])<1
                        r[f'{tag} {k}: בלי הסמל הישן']=not x['emo']
                        r[f'{tag} {k}: שם לקורא מסך ({x["lab"][:20]})']=len(x['lab'])>=4
                    r[f'{tag}: בלי גלילה הצידה']=await pg.evaluate("()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth")
                    r[f'{tag}: בלי שגיאות']=not eq; await pg.close()
            # 292ב חלק 3 (CodeRabbit r5058240492): נתיב הכתיבה של התווית — קישור והסרת איש קשר, וכשל שמירה עם חזרה —
            # לא מחזיר את הסמל הישן ולא מוחק את הריבוע. הבדיקה נכשלת על הקוד שלפני התיקון.
            for fail in (False,True):
                pg,eq=await page(b,H,w=1280)
                tid=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox');window.__remote('tasks',t.id,{contact_ids:null,vs_id:null});return t.id}")
                await pg.wait_for_timeout(300); await tab(pg,'כל הפתוחות'); await peek(pg,tid); await pg.wait_for_timeout(300)
                await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                if fail: await pg.evaluate("()=>{window.__failUpd=(n,id,d)=>n==='tasks'&&d&&'contact_ids' in d}")
                B='#view .twin .ctside:not(.ed)'; F='#view .twin .foldbtn.fc'
                probe="""(s)=>{const b=document.querySelector(s),i=b&&b.querySelector('.tico');
                  return {ico:!!i,bg:i?getComputedStyle(i).backgroundColor:'',w:i?i.getBoundingClientRect().width:0,
                    emo:/[📌⚡👤🔗↔📎]/u.test(b?b.innerText:''),txt:(b?b.innerText:'').replace(/ +/g,' ').trim(),
                    num:(b?(b.innerText.match(/·\\s*(\\d+)/)||[,''])[1]:'')}}"""
                tag='כשל שמירה' if fail else 'הצלחה'
                await pg.click(B+' .ct-add'); await pg.wait_for_timeout(200)
                await pg.click(B+' .addpop button:has-text("שייך איש קשר קיים")'); await pg.wait_for_timeout(250)
                await pg.keyboard.type('משה'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(900)
                v=await pg.evaluate(probe,F)
                r[f'{tag} בקישור: האייקון נשאר ריבוע ({v["bg"]}, {v["w"]:.0f})']=v['ico'] and v['bg']=='rgb(29, 78, 216)' and 16<=v['w']<=30
                r[f'{tag} בקישור: בלי הסמל הישן ({v["txt"][:26]})']=not v['emo']
                # הידוק (Alpha, 26/12): המספר בתווית נבדק גם הוא – אחרי קישור מוצלח, ואחרי החזרה מכשל שמירה
                ids=await pg.evaluate("(id)=>JSON.stringify((window.__all('tasks').find(x=>x.id===id)||{}).contact_ids||null)",tid)
                if fail:
                    r[f'כשל: המספר בתווית לא עלה ({v["num"]})']=v['num']=='0'
                    r[f'כשל: הנתונים חזרו למה שנשמר ({ids})']=ids=='null'
                    r['כשל: מופיעה הודעה שהשינוי לא נשמר']=await pg.evaluate("()=>document.body.innerText.includes('לא נשמר')")
                else:
                    r[f'הצלחה: המספר בתווית עלה ל-1 ({v["num"]})']=v['num']=='1'
                    r[f'הצלחה: הנתונים נשמרו ({ids})']=ids is not None and ids!='null'
                    await pg.evaluate("(s)=>{const x=document.querySelector(s+' .ctlinked .lx:not(.led)');if(x)x.click()}",B); await pg.wait_for_timeout(800)
                    v2=await pg.evaluate(probe,F)
                    r[f'הסרה: האייקון נשאר ריבוע ({v2["bg"]})']=v2['ico'] and v2['bg']=='rgb(29, 78, 216)'
                    r[f'הסרה: בלי הסמל הישן ({v2["txt"][:26]})']=not v2['emo']
                    r[f'הסרה: המספר בתווית מתעדכן ({v2["txt"][:26]})']='· 0' in v2['txt']
                    r[f'הסרה: המספר בתווית חזר ל-0 ({v2["num"]})']=v2['num']=='0'
                r[f'{tag} בקישור: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T163 נכשל:',bad[:12])
            res['T163 לשוניות חלון המשימה: אייקון לבן בריבוע מעוגל בצבע הלשונית, במקום הסמל (292ב חלק 3)']= not bad
            await b.close()
    except Exception as e:
        print('T163 קרס:',str(e)[:400]); res['T163 לשוניות חלון המשימה: אייקון לבן בריבוע מעוגל בצבע הלשונית, במקום הסמל (292ב חלק 3)']=False
    for k,v in res.items(): print('✓' if v else '✗',k)
    return all(res.values())
sys.exit(0 if asyncio.run(main(sys.argv[1])) else 1)
