import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T53 (IMP-278, BOX-45): המסך הראשון ברוחב 700 ומעלה – שני כרטיסים בשורה, ובמחשב רחב באותו רוחב כמו ברשימות
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="()=>{const c=[...document.querySelectorAll('#brief .bcards')];return c.length?c.map(x=>getComputedStyle(x).gridTemplateColumns.split(' ').length):[]}"
        for w in [800,1100,1800]:
            pf,ef=await page(b,H,w=w); n=await pf.evaluate(Q)
            r[f'שניים בשורה {w}']=bool(n) and all(x==2 for x in n)
            if w==1800:
                bw=await pf.evaluate("()=>document.querySelector('#brief .bcard').getBoundingClientRect().width")
                # IMP-340: ברשימות המשימות הן אריחים קטנים, אז ההשוואה לרוחב הכרטיס ברשימה כבר לא חלה. נשאר: הכרטיס במסך הראשון לא צר מאריח
                await tab(pf,'כל הפתוחות'); lw=await pf.evaluate("()=>document.querySelector('#view li.item.cardrow').getBoundingClientRect().width")
                r['במסך הראשון הכרטיס לא צר מאריח ברשימה 1800']=bw>=lw-1
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T53 נכשל:',bad)
        res['T53 המסך הראשון: שני כרטיסים בשורה מ-700, כמו ברשימות (IMP-278)']= not bad
        await b.close()
