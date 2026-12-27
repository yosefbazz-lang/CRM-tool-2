"""session_links: חלק מבדיקות tests/test.py ששיחקו סשן דפדפן אחד.

הועבר מ-tests/test.py בלי שינוי בדיקה, שם בדיקה או סדר. test.py נשאר נקודת הכניסה היחידה.
"""

from helpers import page, tab, peek, edit, ftile, csel, cnew, C, R


async def run(b, H, res):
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
