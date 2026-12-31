import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T45 (IMP-268): הכותרת = נושא · מול · עבור – בכרטיס, במסך הראשון ובפס החלון; "מול/עבור" לא מופיעים פעמיים (לא בשורה הקטנה)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pf,ef=await page(b,H,w=1800); await tab(pf,'כל הפתוחות')
        r['אין cwho בשורה הקטנה']=await pf.evaluate("()=>!document.querySelector('#view .ccat .cwho')")
        g=await pf.evaluate("()=>{const li=document.querySelector('#view li.item.cardrow'),v=li.querySelector('.tvs');return li.querySelector('.thead .txt').textContent+(v?' · '+v.textContent.replace('🏢 ',''):'')}")  # ה2: באריח הנושא לבד, ו"מול/עבור" ב-.tvs; בפס החלון הכותרת המלאה
        r['כותרת עם עבור']=' · עבור ' in g
        await edit(pf,'#view li.item.cardrow',0); await pf.wait_for_timeout(400)
        r['פס החלון']=await pf.evaluate("(g)=>{const b=document.querySelector('.twin-bar .twin-ttl bdi');return !!b&&b.textContent===g}",g)
        await pf.keyboard.press('Escape'); await pf.wait_for_timeout(300)
        await tab(pf,'מה מחכה לך')
        r['מסך ראשון בלי cwho']=await pf.evaluate("()=>!document.querySelector('#brief .bcat .cwho')&&[...document.querySelectorAll('#brief .bttl')].some(x=>x.textContent.includes(' · עבור '))")
        r['בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T45 נכשל:',bad)
        res['T45 הכותרת נבנית מהשדות: נושא · מול · עבור – בכרטיס, במסך הראשון ובפס החלון, בלי כפילות (IMP-268)']= not bad
        await b.close()
