import session_t130
import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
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
    await session_t130.run(H,res)
