import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T72 (IMP-299): גיבוי יומי אוטומטי לדרייב – בלי גיבוי היום: נשמר קובץ אחד בתיקייה, נכתב meta/backup, "גיבוי אחרון: היום"; עם גיבוי של היום – לא נשמר; כשל – הודעה בפס ובלי כתיבה; 1800 ו-390
    async def pmc(b,w,init):
        pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(init)
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(2500); return pg,errs
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        OK="window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}};"
        for w in (1800,390):
            pg,eq=await pmc(b,w,OK+"window.__bk=new Date(Date.now()-3*864e5).toISOString()")
            c=await pg.evaluate("()=>window.__calls||[]")
            dc=[x for x in c if x[0]=='Google Drive' and x[2].get('parentId')=='1UpXhL4i94JdqynzxEN5D38GhAvtezXEx']  # IMP-327: בלי העתקי הקבצים המצורפים
            r[f'{w}: נשמר קובץ אחד בדרייב']=len(dc)==1 and dc[0][1]=='create_file' and dc[0][2].get('parentId')=='1UpXhL4i94JdqynzxEN5D38GhAvtezXEx' and json.loads(dc[0][2].get('textContent','{}')).get('kind')=='CRM backup'
            r[f'{w}: נכתב meta/backup']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='backup'&&x[3].via==='drive')")
            lb=await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e?[e.textContent,e.classList.contains('late'),e.getBoundingClientRect().right<=innerWidth+1]:null}")
            r[f'{w}: גיבוי אחרון: היום, לא אדום, בתוך המסך']=bool(lb) and 'היום' in lb[0] and not lb[1] and lb[2]
            r[f'{w}: בלי פס תזכורת']=not await pg.evaluate("()=>!!document.querySelector('#brief .bkbar')")
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        pg,_=await pmc(b,1400,OK+"window.__bk=new Date().toISOString()")
        r['גיבוי של היום – לא נשמר שוב']=not any(x[0]=='Google Drive' for x in await pg.evaluate("()=>window.__calls||[]")); await pg.close()
        pg,_=await pmc(b,1400,"window.__mcp={callTool:async()=>{throw {code:'not_granted'}}};window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        bar=await pg.evaluate("()=>{const e=document.querySelector('#brief .bkbar');return e?e.textContent:''}")
        r['כשל – הודעה בפס']='הגיבוי האוטומטי לדרייב לא הצליח' in bar
        r['כשל – לא נכתב meta/backup']=not await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='backup')")
        r['כשל – גיבוי אחרון אדום']=await pg.evaluate("()=>{const e=document.getElementById('last-backup');return !!e&&e.classList.contains('late')&&e.textContent.includes('לפני 3 ימים')}")
        await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T72 נכשל:',bad)
        res['T72 גיבוי יומי אוטומטי לדרייב, "גיבוי אחרון" במסך הראשון (IMP-299)']= not bad
