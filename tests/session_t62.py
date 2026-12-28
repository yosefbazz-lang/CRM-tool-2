import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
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
