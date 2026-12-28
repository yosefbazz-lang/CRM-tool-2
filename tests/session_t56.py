import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T56 (IMP-282, ביקורת GPT 1.2): פעולות Claude – "done" במשימה עם שלב פעיל כתוב באישור כ"השלב הפעיל בוצע"; "complete" מסיים את כל המשימה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg=await b.new_page(viewport={'width':1400,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
        await pg.add_init_script("window.__sample={json:async()=>({answer:'',actions:[{op:'done',num:1},{op:'complete',num:1}]})}")
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600)
        await pg.fill('#capture','בדיקה'); await pg.click('#ask-btn'); await pg.wait_for_timeout(600)
        L=await pg.evaluate("()=>[...document.querySelectorAll('#ai-acts label')].map(x=>x.textContent)")
        r['done – כתוב שרק השלב']=len(L)==2 and 'השלב הפעיל בוצע' in L[0]
        r['complete – כל המשימה']=len(L)==2 and 'סיים את כל המשימה' in L[1]
        await pg.uncheck('#ai-a-0'); await pg.click('#ai-acts button:has-text("בצע את המסומן")'); await pg.wait_for_timeout(500)
        r['המשימה הסתיימה']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[0]==='update'&&x[2]==='t0'&&x[3].status==='done')")
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T56 נכשל:',bad)
        res['T56 פעולות Claude: "השלב הפעיל בוצע" מול "סיים את כל המשימה" (IMP-282)']= not bad
        await b.close()
