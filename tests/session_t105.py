import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T105 (IMP-338): פינות אחידות 12px – כרטיס משימה ברשימה, כרטיס איש קשר, כרטיס וריבוע במסך הראשון (1800 ו-390)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        RAD="(s)=>{const e=document.querySelector(s);return e?getComputedStyle(e).borderTopRightRadius:null}"
        for w in (1800,390):
            pg,eq=await page(b,H,w=w)
            v={'bcard':await pg.evaluate(RAD,'#brief .bcard'),'btile':await pg.evaluate(RAD,'#brief .btile')}
            await tab(pg,'כל הפתוחות'); v['task']=await pg.evaluate(RAD,'#view li.item.cardrow')
            await tab(pg,'אנשי קשר'); await csel(pg,'c2'); v['contact']=await pg.evaluate(RAD,'#view .cpane>.ccard')
            for k,x in v.items(): r[f'{w}: {k} 12px']=x=='12px'
            r[f'{w}: בלי שגיאות']=not eq
            if not all(r.values()): print('T105',w,v)
            await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T105 נכשל:',bad)
        res['T105 פינות אחידות 12px בכל הכרטיסים (IMP-338)']= not bad
        await b.close()
