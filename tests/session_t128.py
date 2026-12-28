import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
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
