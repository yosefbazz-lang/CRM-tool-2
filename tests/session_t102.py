import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T102 (IMP-335): טלפון – השדה הצף בגלילה מציג רק את השדה; בכניסה לשדה "צור משימה" חוזר. במחשב הכפתור נשאר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        G="()=>{const c=document.getElementById('cmd'),a=c&&c.querySelector('.cmd-acts');return c?{fl:c.classList.contains('floating'),h:c.getBoundingClientRect().height,acts:a?a.getBoundingClientRect().height:-1}:null}"
        for w in (390,1800):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות'); await pg.evaluate("()=>{document.body.style.minHeight='4000px';window.scrollTo(0,1500)}"); await pg.wait_for_timeout(300)
            v=await pg.evaluate(G)
            r[f'{w}: השדה צף בגלילה']=bool(v and v['fl'])
            if w==390:
                r['390: צף – בלי "צור משימה"']=bool(v) and v['acts']==0
                r['390: צף – נמוך (עד 80)']=bool(v) and v['h']<=80
                await pg.focus('#capture'); await pg.wait_for_timeout(150); v=await pg.evaluate(G)
                r['390: בכניסה לשדה "צור משימה" חוזר']=bool(v) and v['acts']>0
            else:
                r['1800: צף – "צור משימה" נשאר']=bool(v) and v['acts']>0
            r[f'{w}: בלי שגיאות']=not eq
            if not all(r.values()): print('T102',w,v)
            await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T102 נכשל:',bad)
        res['T102 טלפון: השדה הצף בגלילה – רק השדה (IMP-335)']= not bad
        await b.close()
