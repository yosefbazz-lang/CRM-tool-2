import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def pmc(b,w,init):
        pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(init)
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(2500); return pg,errs
    # T104 (IMP-337): שורת "גיבוי אחרון" מוסתרת כשפס הגיבוי האדום מוצג; גלויה כשאין פס (1800 ו-390)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="()=>{const e=document.getElementById('last-backup'),k=document.querySelector('#brief .bkbar');return [!!k,!!e&&!e.hidden&&e.getBoundingClientRect().height>0]}"
        for w in (1800,390):
            for d,bar in ((3,True),(0,False)):
                pg,eq=await pmc(b,w,"window.__mcp={callTool:async()=>{throw {code:'not_granted'}}};window.__bk=new Date(Date.now()-%d*864e5).toISOString()"%d)
                v=await pg.evaluate(Q)
                r[f'{w} {d} ימים: פס={bar}, שורה={not bar}']=v==[bar,not bar]
                r[f'{w} {d} ימים: בלי שגיאות']=not eq
                if v!=[bar,not bar]: print('T104',w,d,v)
                await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T104 נכשל:',bad)
        res['T104 שורת "גיבוי אחרון" מוסתרת כשפס הגיבוי מוצג (IMP-337)']= not bad
        await b.close()
