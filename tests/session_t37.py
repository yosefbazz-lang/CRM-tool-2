import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T37 (Issue #6): "עבור מי מטפלים" בענף – שדה עם רשימה נפתחת, אדם אחד; שאר אנשי הקשר מסומנים רק ב"שמור"; ✕ מנקה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1400,420):
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            sel='#view li.item.cardrow:has-text("רואה חשבון")'
            await edit(pf,sel); await pf.wait_for_timeout(400)
            r[f'{w} שדה במקום טקסט']=await pf.evaluate("()=>!!document.querySelector('.twin .bre .brfor .fdd-btn')&&!document.querySelector('.twin .bre .br-for')")
            await pf.click('.twin .bre .brfor .fdd-btn'); await pf.wait_for_timeout(150); await pf.keyboard.type('משה'); await pf.wait_for_timeout(150)
            await pf.click('.twin .bre .brfor .fdd-o:has-text("משה כהן")'); await pf.wait_for_timeout(150)
            r[f'{w} נבחר ונסגר']=await pf.evaluate("()=>!document.querySelector('.twin .brfor.open')&&document.querySelector('.twin .brfor .fdd-v').textContent==='משה כהן'")
            r[f'{w} לא נשמר לפני שמור']=await pf.evaluate("()=>!(window.__w||[]).some(x=>x[1]==='contacts')")
            await pf.click('.twin .bre .brfor .fdd-btn'); await pf.wait_for_timeout(100); await pf.keyboard.press('Escape'); await pf.wait_for_timeout(150)
            r[f'{w} Escape סוגר רק את הרשימה']=await pf.evaluate("()=>!document.querySelector('.twin .brfor.open')&&!!document.querySelector('.twin')")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נשמר שם ומזהה']=await pf.evaluate("()=>(window.__w||[]).some(x=>x[1]==='tasks'&&(x[3].branches||[]).some(b=>b.for==='משה כהן'&&b.for_id==='c2'))")
            r[f'{w} סומן עבורו אני מטפל']=await pf.evaluate("()=>(window.__w||[]).some(x=>x[1]==='contacts'&&x[2]==='c2'&&x[3].kind==='client')")
            await edit(pf,sel); await pf.wait_for_timeout(400)
            r[f'{w} נטען שוב']=await pf.evaluate("()=>document.querySelector('.twin .brfor .fdd-v').textContent==='משה כהן'")
            await pf.click('.twin .bre .brfor .fdd-x'); await pf.wait_for_timeout(150)
            r[f'{w} ✕ מנקה']=await pf.evaluate("()=>document.querySelector('.twin .brfor .fdd-v').textContent==='בשבילי'&&!document.querySelector('.twin .brfor .fdd-x')")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נוקה']=await pf.evaluate("()=>{const x=(window.__w||[]).filter(x=>x[1]==='tasks').pop();return !!x&&x[3].branches[0].for===null&&x[3].branches[0].for_id===null}")
            r[f'{w} בלי חריגה']=await pf.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1")
            r[f'{w} בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T37 נכשל:',bad)
        res['T37 "עבור מי מטפלים" בענף: שדה עם רשימה נפתחת, אדם אחד, חיפוש, Escape, ✕; נשמר שם ומזהה, "עבורו אני מטפל" רק ב"שמור" (טלפון ומחשב)']= not bad
        await b.close()
