import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T44 (IMP-267): במסך רחב (1800) – שני כרטיסים בשורה, וכל הלשוניות בשורה אחת בלי גלילה; המסך הראשון ושאר הלשוניות בלי שגיאות
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pf,ef=await page(b,H,w=1800); await tab(pf,'כל הפתוחות')
        g=await pf.evaluate("()=>{const L=[...document.querySelectorAll('#view section.group>ul>li.cardrow')];const t=L.slice(0,5).map(x=>Math.round(x.getBoundingClientRect().top));return {row:t.length>=4&&t.slice(0,4).every(x=>x===t[0]),tiles:L.every(li=>li.classList.contains('tile')),ov:document.documentElement.scrollWidth<=innerWidth+1}}")
        r['לפחות ארבעה אריחים בשורה']=g['row']; r['כולם אריחים']=g['tiles']; r['בלי גלילה הצידה בדף']=g['ov']
        r['בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T44 נכשל:',bad)
        res['T44 (IMP-340, החליף את IMP-267) מסך רחב (1800): אריחים, ארבעה ויותר בשורה, בלי גלילה הצידה']= not bad
        await b.close()
