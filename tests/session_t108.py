import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T108 (IMP-342, ביקורת GPT-004 ממצא 3): הורדה ידנית לא נחשבת גיבוי לדרייב. רשומה של היום בלי via (הורדה) – הגיבוי לדרייב רץ;
    # הורדה ידנית נרשמת via:'download' ושומרת את תאריך הדרייב הקודם; כשל בדרייב מוצג בפס גם כשהגיבוי האחרון מהיום; 1800 ו-390
    async def pbd(b,w,init):
        pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(init)
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(2500); return pg,errs
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        OK="window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}};"
        DR="()=>(window.__calls||[]).filter(x=>x[0]==='Google Drive'&&x[2].parentId==='1UpXhL4i94JdqynzxEN5D38GhAvtezXEx').length"
        for w in (1800,390):
            pg,eq=await pbd(b,w,OK+"window.__bk=new Date().toISOString();window.__bkVia=null")
            r[f'{w}: הורדה ידנית היום – הגיבוי לדרייב בכל זאת רץ']=await pg.evaluate(DR)==1
            r[f'{w}: נכתב via drive עם תאריך דרייב']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='backup'&&x[3].via==='drive'&&x[3].drive)")
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        pg,_=await pbd(b,1400,OK+"window.__bk=new Date().toISOString();window.__bkVia='routine'")
        r['גיבוי לילי לדרייב היום – לא נשמר שוב']=await pg.evaluate(DR)==0; await pg.close()
        old="new Date(Date.now()-3*864e5).toISOString()"
        pg,_=await pbd(b,1400,"window.__dlOn=true;window.__bk="+old)
        await pg.evaluate("()=>document.getElementById('backup-btn').click()"); await pg.wait_for_timeout(500)
        v=await pg.evaluate("()=>{const x=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='backup').at(-1);return x?x[3]:null}")
        r['הורדה ידנית – via download']=bool(v) and v.get('via')=='download' and bool(v.get('last'))
        r['הורדה ידנית – תאריך הדרייב הקודם נשמר']=bool(v) and bool(v.get('drive')) and v.get('drive')!=v.get('last')
        await pg.close()
        pg,_=await pbd(b,1400,"window.__mcp={callTool:async()=>{throw {code:'not_granted'}}};window.__bk=new Date().toISOString();window.__bkVia=null")
        bar=await pg.evaluate("()=>{const e=document.querySelector('#brief .bkbar');return e?e.textContent:''}")
        r['כשל בדרייב – פס מיד, גם עם הורדה מהיום']='הגיבוי האוטומטי לדרייב לא הצליח' in bar and 'עברו' not in bar
        await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T108 נכשל:',bad)
        res['T108 הורדה ידנית לא עוצרת את הגיבוי לדרייב, וכשל מוצג מיד (IMP-342)']= not bad
