"""session_editor: חלק מבדיקות tests/test.py ששיחקו סשן דפדפן אחד.

הועבר מ-tests/test.py בלי שינוי בדיקה, שם בדיקה או סדר. test.py נשאר נקודת הכניסה היחידה.
"""

from helpers import page, tab, peek, edit, ftile, csel, cnew, C, R


async def run(b, H, res):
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
