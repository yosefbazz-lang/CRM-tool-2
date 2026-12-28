import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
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
