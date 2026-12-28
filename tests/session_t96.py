import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T96 (IMP-327): אחרי הגיבוי היומי – הקובץ המצורף (משימה #4 בנתוני הבדיקה) מועתק לתיקיית "קבצים מצורפים", ונרשם ב-meta/filebackup.
    # בלי גיבוי יומי (כבר נעשה היום) – אין העתקה. כשל בקריאת הקובץ – לא נרשם כמועתק.
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        import base64 as _b64
        async def pm2(init,blob=True):
            pg=await b.new_page(viewport={'width':1400,'height':900}); await pg.add_init_script(init)
            async def rt(q):
                u=q.request.url
                if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                elif '/_blob/' in u and blob: await q.fulfill(body=b'%PDF-test',content_type='application/pdf')
                else: await q.abort()
            await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(3000); return pg
        OK2="window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}};"
        pg=await pm2(OK2+"window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        c=[x for x in await pg.evaluate("()=>window.__calls||[]") if x[0]=='Google Drive' and x[2].get('parentId')=='1XUxcdVAuQi2jxStgcZ6Mx231ArOkVKKC']
        r['הקובץ הועתק פעם אחת לתיקיית הקבצים']=len(c)==1 and c[0][1]=='create_file'
        r['שם: #4 – חשבונית.pdf, תוכן נכון']=bool(c) and c[0][2].get('title')=='#4 – חשבונית.pdf' and c[0][2].get('base64Content')==_b64.b64encode(b'%PDF-test').decode() and c[0][2].get('contentMimeType')=='application/pdf'
        r['נרשם ב-meta/filebackup']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='filebackup'&&x[3].files&&x[3].files['asfile000000000000000000000001']&&x[3].files['asfile000000000000000000000001'].st==='ok'&&x[3].files['asfile000000000000000000000001'].num===4)")
        await pg.close()
        pg=await pm2(OK2+"window.__bk=new Date().toISOString()")
        r['גיבוי של היום כבר נעשה – אין העתקה']=not any(x[0]=='Google Drive' for x in await pg.evaluate("()=>window.__calls||[]")); await pg.close()
        pg=await pm2(OK2+"window.__bk=new Date(Date.now()-3*864e5).toISOString()",blob=False)
        r['קריאת הקובץ נכשלה – נרשם missing ולא ok, ובלי העתקה']=await pg.evaluate("()=>{const w=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='filebackup'); const f=w.length&&w[w.length-1][3].files&&w[w.length-1][3].files['asfile000000000000000000000001']; return !!f&&f.st==='missing'}") and not any(x[0]=='Google Drive' and x[2].get('parentId')=='1XUxcdVAuQi2jxStgcZ6Mx231ArOkVKKC' for x in await pg.evaluate("()=>window.__calls||[]")); await pg.close()
        pg=await pm2("window.__mcp={callTool:async(s,t,a)=>{(window.__calls=window.__calls||[]).push([s,t,a]); if(a&&a.base64Content) throw {code:'too_large'}; return {}}};window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        r['העלאה נכשלה – נרשם fail עם הסיבה']=await pg.evaluate("()=>{const w=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='filebackup'); const f=w.length&&w[w.length-1][3].files&&w[w.length-1][3].files['asfile000000000000000000000001']; return !!f&&f.st==='fail'&&f.err==='too_large'}"); await pg.close()
        pg=await pm2("window.__mcp={callTool:async(s,t,a)=>{(window.__calls=window.__calls||[]).push([s,t,a]); return a&&a.base64Content?{content:[{type:'text',text:JSON.stringify({id:'drv123'})}]}:{}}};window.__bk=new Date(Date.now()-3*864e5).toISOString()")
        r['נשמר מזהה העותק בדרייב']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='filebackup'&&x[3].files&&x[3].files['asfile000000000000000000000001']&&x[3].files['asfile000000000000000000000001'].drive==='drv123')"); await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T96 נכשל:',bad)
        res['T96 גיבוי תוכן הקבצים המצורפים לדרייב (IMP-327)']= not bad
