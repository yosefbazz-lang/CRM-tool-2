import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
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
