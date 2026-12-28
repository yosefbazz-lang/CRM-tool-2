import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T106 (IMP-340): משימות ברשימה – אריחים: המועד גלוי, בלי לשוניות; לחיצה פותחת חלון עם הכרטיס המלא והאריח לא גדל; ✕ / Escape / לחיצה בחוץ סוגרים; "פתיחה ←" – עריכה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            T="()=>{const L=[...document.querySelectorAll('#view section.group li.item.cardrow')];return {n:L.length,tile:L.every(li=>li.classList.contains('tile')),due:L.every(li=>{const d=li.querySelector('.tdue .btag');return !!d&&d.offsetParent&&d.textContent.trim().length>1}),tabs:document.querySelectorAll('#view section.group .tstrip').length,cols:getComputedStyle(L[0].parentElement).gridTemplateColumns.split(' ').length,sw:document.documentElement.scrollWidth<=innerWidth+1,first:L[0].getBoundingClientRect().height}}"
            v=await pg.evaluate(T)
            r[f'{w}: כל המשימות אריחים, עם מועד גלוי, בלי לשוניות']=v['n']>0 and v['tile'] and v['due'] and v['tabs']==0
            r[f'{w}: כמה בשורה']=v['cols']>=(4 if w==1800 else 2)
            r[f'{w}: בלי גלילה הצידה']=v['sw']
            await peek(pg)
            g=await pg.evaluate("()=>({win:!!document.querySelector('#view .twin.tpeek .twin-box li.item.cardrow:not(.tile):not(.editing)'),tabs:document.querySelectorAll('#view .twin .tstrip .ttab').length,ph:document.querySelectorAll('#view section.group li.twin-ph.tile').length,h:document.querySelector('#view section.group li.twin-ph').getBoundingClientRect().height})")
            r[f'{w}: חלון עם הכרטיס המלא (שש לשוניות)']=g['win'] and g['tabs']==6
            r[f'{w}: האריח נשאר במקומו ולא גדל']=g['ph']==1 and abs(g['h']-v['first'])<1
            await pg.locator('#view .twin .tw-x').click(); await pg.wait_for_timeout(300)
            r[f'{w}: ✕ סוגר']=await pg.locator('#view .twin').count()==0
            await peek(pg); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            r[f'{w}: Escape סוגר']=await pg.locator('#view .twin').count()==0
            if w==1800:
                await peek(pg); await pg.mouse.click(8,450); await pg.wait_for_timeout(300)
                r[f'{w}: לחיצה מחוץ לחלון סוגרת']=await pg.locator('#view .twin').count()==0
            await peek(pg); await pg.locator(C+' .bopen').click(); await pg.wait_for_timeout(400)
            r[f'{w}: "פתיחה ←" בחלון – עריכה']=await pg.locator('#view .twin li.item.editing').count()==1 and await pg.locator('#view .twin.tpeek').count()==0
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            r[f'{w}: אחרי העריכה – חזרה לרשימה, לא לחלון הכרטיס']=await pg.locator('#view .twin').count()==0
            await edit(pg,'#view section.group li.item.cardrow',0); await pg.wait_for_timeout(400)
            r[f'{w}: לחיצה על האריח ואז "פתיחה ←" בחלון – עריכה (291)']=await pg.locator('#view .twin li.item.editing').count()==1
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T106 נכשל:',bad)
        res['T106 משימות ברשימה – אריחים עם מועד; לחיצה פותחת חלון עם הכרטיס המלא, האריח לא גדל (IMP-340)']= not bad
        await b.close()
