import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T57 (IMP-283, ביקורת GPT 1.1): פרטיות – שאלה כללית שולחת ל-Claude רק תקציר; שאלה על משימה – רק אותה ואת הקשורות אליה (כרגע אין בכלי כפתור לשאלה על משימה; נבדקת השאלה הכללית)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg=await b.new_page(viewport={'width':1400,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
        await pg.add_init_script("window.__sample={json:async(p)=>{(window.__pr=window.__pr||[]).push(String(p));return {answer:'בסדר',actions:[]}}}")
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600)
        await pg.fill('#capture','מה דחוף?'); await pg.click('#ask-btn'); await pg.wait_for_timeout(600)
        g=await pg.evaluate("()=>(window.__pr||[]).at(-1)||''")
        r['כללית: נשלחה']='לשלם ארנונה' in g
        r['כללית: בלי עדכונים ואנשי קשר']=bool(g) and 'שוחחתי בטלפון' not in g and 'משה כהן' not in g and 'אתר הבנק' not in g
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T57 נכשל:',bad)
        res['T57 פרטיות: ל-Claude נשלח רק מה שצריך (IMP-283)']= not bad
        await b.close()
