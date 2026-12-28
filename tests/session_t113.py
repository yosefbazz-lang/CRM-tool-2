import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T113 (פער 3 בסקירה, מוגן ב. – בדיקה בלבד, בלי שינוי ברכיב): שתי לשוניות יוצרות משימות באותו זמן על אותו מונה במאגר.
    # עובר: כל המספרים ניתנו, אין כפולים, והמונה במאגר שווה לגבוה ביותר. כשל בשמירת המונה – לא ניתן מספר (לא יוצרים משימה בלי מספר).
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}; import time as _t
            DB={'numbers':{'last_num':20}}; LOCK={}
            async def sdb(op,id,d):
                now=_t.time()*1000
                if op=='get': v=DB.get(id); return json.loads(json.dumps(v)) if v is not None else None
                if op=='set': DB[id]=json.loads(json.dumps(d)); return None
                if op=='update': DB.setdefault(id,{}).update(d); return None
                if op=='delete': DB.pop(id,None); return None
                if op=='acquire':
                    h=LOCK.get(id)
                    if h and h[1]>now and h[0]!=d.get('holder'): return {'acquired':False}
                    LOCK[id]=(d.get('holder'),now+(d.get('ttlMs') or 1000)); return {'acquired':True}
            pgs=[]
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e,errs=errs:errs.append(str(e)))
                await pg.expose_function('__sdb',sdb)
                await pg.route('**/*', lambda rq: rq.fulfill(body=H,content_type='text/html') if rq.request.url.startswith('https://t.test/app') else rq.abort())
                await pg.goto('https://t.test/app'); await pg.wait_for_timeout(500); pgs.append((pg,errs))
            # יצירה דרך השורה הראשית (כמו המשתמש): כל לשונית יוצרת 4 משימות בזמן שהשנייה יוצרת. המספרים נקראים ממה שנשמר
            RUN="""async(tag)=>{const sl=ms=>new Promise(r=>setTimeout(r,ms)); const o=[];
              for(let i=0;i<4;i++){const v='משימת מונה '+tag+i; const c=document.getElementById('capture'); c.value=v; c.dispatchEvent(new Event('input',{bubbles:true}));
                document.getElementById('capture-form').requestSubmit();
                let x=null; for(let k=0;k<40&&!x;k++){await sl(100); x=window.__all('tasks').find(t=>t.text===v)} o.push(x?x.num:null)}
              return o}"""
            got=await asyncio.gather(*[pg.evaluate(RUN,'ל'+str(i)) for i,(pg,_) in enumerate(pgs)])
            nums=[n for g in got for n in g]
            r['כל 8 המספרים ניתנו']=len(nums)==8 and all(isinstance(n,int) for n in nums)
            r['אין מספר כפול בין שתי הלשוניות']=len(set(nums))==len(nums)
            r['המונה במאגר שווה לגבוה ביותר']=DB['numbers']['last_num']==max([n for n in nums if isinstance(n,int)] or [0])
            pg,_=pgs[0]
            await pg.evaluate("()=>{window.__failSet=(n,id)=>n==='meta'}")
            r['כשל בשמירת המונה – לא נוצרת משימה']=await pg.evaluate("""async()=>{const n0=window.__all('tasks').length; const c=document.getElementById('capture'); c.value='משימה בכשל מונה'; c.dispatchEvent(new Event('input',{bubbles:true}));
              document.getElementById('capture-form').requestSubmit(); await new Promise(r=>setTimeout(r,1500)); return window.__all('tasks').length===n0&&!window.__all('tasks').some(t=>t.text==='משימה בכשל מונה')}""")
            r['אין שגיאות בדף']=not any(e for _,e in pgs)
            bad=[k for k,v in r.items() if not v]
            if bad: print('T113 נכשל:',bad,nums)
            res['T113 שתי לשוניות על אותו מונה: אין מספר כפול, כשל בשמירה – לא נוצרת משימה (פער 3)']= not bad
            await b.close()
    except Exception as e:
        print('T113 קרס:',str(e)[:300]); res['T113 שתי לשוניות על אותו מונה: אין מספר כפול, כשל בשמירה – לא נוצרת משימה (פער 3)']=False
