import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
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
