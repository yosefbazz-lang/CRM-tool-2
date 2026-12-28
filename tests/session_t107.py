import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T107 (IMP-341): קובץ מצורף מעל 3 מגה – לא נשלח לדרייב, נרשם big ב-meta/filebackup, ובשורת הגיבוי במסך הראשון כתוב שיש קובץ גדול שלא בגיבוי
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg=await b.new_page(viewport={'width':1400,'height':900})
        await pg.add_init_script("window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}};window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        BIG=b'%PDF-'+b'0'*(3*1024*1024+10)
        async def rt(q):
            u=q.request.url
            if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
            elif '/_blob/' in u: await q.fulfill(body=BIG,content_type='application/pdf')
            else: await q.abort()
        await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(3500)
        c=[x for x in await pg.evaluate("()=>window.__calls||[]") if x[0]=='Google Drive' and x[2].get('parentId')=='1XUxcdVAuQi2jxStgcZ6Mx231ArOkVKKC']
        r['קובץ גדול לא נשלח לתיקיית הקבצים']=len(c)==0
        r['נרשם big ב-meta/filebackup']=await pg.evaluate("()=>{const w=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='filebackup'); const f=w.length&&w[w.length-1][3].files&&w[w.length-1][3].files['asfile000000000000000000000001']; return !!f&&f.st==='big'&&f.size>3*1024*1024}")
        r['הגיבוי היומי עצמו נשמר']=any(x[0]=='Google Drive' and x[2].get('parentId')=='1UpXhL4i94JdqynzxEN5D38GhAvtezXEx' for x in await pg.evaluate("()=>window.__calls||[]"))
        r['בשורת הגיבוי: קובץ גדול אחד לא בגיבוי']='קובץ גדול אחד לא בגיבוי' in (await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e&&!e.hidden?e.textContent:''}"))
        await pg.close()
        pg,e7=await page(b,H); r['בלי קובץ גדול – אין הערה בשורת הגיבוי']='לא בגיבוי' not in (await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e?e.textContent:''}")); await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T107 נכשל:',bad)
        res['T107 קובץ מצורף גדול מדי – לא נשלח, ובשורת הגיבוי כתוב שהוא לא בגיבוי (IMP-341)']= not bad
