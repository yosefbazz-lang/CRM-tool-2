import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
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
