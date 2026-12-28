import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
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
