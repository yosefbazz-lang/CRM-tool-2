import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T97 (IMP-330): "בטל" כשהשמירה נכשלת – המסך חוזר למצב שלפני "בטל" (הקישור שנמחק לא חוזר), והודעה. בלי כשל – הקישור חוזר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for fail in (True,False):
            pg=await b.new_page(viewport={'width':1400,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
            await pg.goto('https://t.test/app'); await pg.wait_for_timeout(500); await tab(pg,'כל הפתוחות'); await peek(pg)
            await pg.locator(C+' .foldbtn.fl').first.click(); await pg.wait_for_timeout(200)
            n0=await pg.locator(C+' .lkbox .lnk').count()
            await pg.locator(C+' .lkbox .lkdel').first.click(); await pg.wait_for_timeout(300)
            if fail: await pg.evaluate("()=>{window.__failSet=(n)=>n==='tasks'; window.__failUpd=(n)=>n==='tasks'}")  # IMP-345: "בטל" של פריט קיים שומר ב-update
            await pg.click('#toast-undo'); await pg.wait_for_timeout(400)
            if not await pg.locator(C+' .lkbox').count():
                await pg.locator(C+' .foldbtn.fl').first.click(); await pg.wait_for_timeout(200)
            n2=await pg.locator(C+' .lkbox .lnk').count()
            ban=await pg.evaluate("()=>{const e=document.getElementById('banner');return e.hidden?'':e.textContent}")
            if fail:
                r['כשל: הקישור לא חוזר למסך']=n0>0 and n2==n0-1
                r['כשל: הודעה "השחזור לא נשמר"']='השחזור לא נשמר' in ban
            else:
                r['הצלחה: הקישור חוזר']=n0>0 and n2==n0
            r[('כשל' if fail else 'הצלחה')+': בלי שגיאות']=not errs; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T97 נכשל:',bad)
        res['T97 "בטל" בכשל שמירה – המסך חוזר למצב הקודם (IMP-330)']= not bad
        await b.close()
