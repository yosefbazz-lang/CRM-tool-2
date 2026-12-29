import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T38 (Issue #7): "מועד אחרון" בעריכת משימה – שדה תאריך עם ✕, נשמר ב"שמור", תגית אדומה בכרטיס ו"מועד אחרון" במסך הראשון
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        import datetime
        d3=(datetime.date.today()+datetime.timedelta(days=3)).isoformat()
        for w in (1400,420):
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            sel='#view li.item.cardrow:has-text("ספק אינטרנט")'
            await edit(pf,sel); await pf.wait_for_timeout(400)
            r[f'{w} שדה ריק ובלי ✕']=await pf.evaluate("()=>{const i=document.querySelector('.twin .dlbox #edit-deadline'),x=document.querySelector('.twin .dlbox .dl-x');return !!i&&i.value===''&&!!x&&x.hidden&&!!i.closest('.two')&&(document.querySelector('.twin #edit-due').compareDocumentPosition(i)&4)>0}")
            await pf.fill('.twin #edit-deadline',d3); await pf.wait_for_timeout(100)
            r[f'{w} ✕ מופיע']=await pf.evaluate("()=>!document.querySelector('.twin .dlbox .dl-x').hidden")
            r[f'{w} לא נשמר לפני שמור']=await pf.evaluate("()=>!(window.__w||[]).length")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נשמר']=await pf.evaluate("(d)=>(window.__w||[]).some(x=>x[1]==='tasks'&&x[3].deadline===d)",d3)
            r[f'{w} תגית בכרטיס']=await pf.evaluate("()=>{const li=[...document.querySelectorAll('#view li.item.cardrow')].find(l=>l.textContent.includes('ספק אינטרנט'));const t=li&&li.querySelector('.btag');return !!t&&t.textContent.startsWith('מועד אחרון')&&t.classList.contains('t-late')}")
            await tab(pf,'מה מחכה לך')
            r[f'{w} במסך הראשון']=await pf.evaluate("()=>[...document.querySelectorAll('#brief .bgrp')].some(g=>g.querySelector('.bgh').textContent.startsWith('מועד אחרון')&&g.textContent.includes('ספק אינטרנט'))")
            await tab(pf,'כל הפתוחות')
            await edit(pf,sel); await pf.wait_for_timeout(400)
            r[f'{w} נטען שוב']=await pf.evaluate("(d)=>document.querySelector('.twin #edit-deadline').value===d",d3)
            await pf.click('.twin .dlbox .dl-x'); await pf.wait_for_timeout(100)
            r[f'{w} ✕ מוחק']=await pf.evaluate("()=>document.querySelector('.twin #edit-deadline').value===''&&document.querySelector('.twin .dlbox .dl-x').hidden")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נמחק']=await pf.evaluate("()=>{const x=(window.__w||[]).filter(x=>x[1]==='tasks').pop();return !!x&&x[3].deadline===null}")
            r[f'{w} בלי חריגה']=await pf.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1")
            r[f'{w} בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T38 נכשל:',bad)
        await b.close()
        res['T38 "מועד אחרון": שדה תאריך מתחת ל"תאריך", ✕ מוחק, נשמר ב"שמור", תגית אדומה בכרטיס ו"מועד אחרון" במסך הראשון (טלפון ומחשב)']= not bad
