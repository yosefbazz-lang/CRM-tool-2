import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T59 (IMP-285, שלב 2): "עדכן מהמייל עכשיו" עובר דרך MailSync – מפעיל את אותה משימה מתוזמנת ומציג את אותה הודעה; בלי mcp – הכפתור מוסתר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400)
        r['בלי mcp – מוסתר']=await pg.evaluate("()=>{const x=document.getElementById('mail-sync');return !!x&&x.hidden}")
        await pg.close()
        pg=await b.new_page(viewport={'width':1400,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
        await pg.add_init_script("window.__bk=new Date().toISOString();window.__mcp={callTool:async(...a)=>{(window.__calls=window.__calls||[]).push(a);return {}}}")  # IMP-299: גיבוי של היום – בלי גיבוי אוטומטי באמצע
        await pg.route('**/*', lambda q: q.fulfill(body=H,content_type='text/html') if q.request.url.startswith('https://t.test/app') else q.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600)
        await pg.click('#mail-sync'); await pg.wait_for_timeout(400)
        c=await pg.evaluate("()=>window.__calls||[]")
        r['הופעלה המשימה המתוזמנת']=len(c)==1 and c[0][0]=='Claude Code Remote' and c[0][1]=='fire_trigger' and c[0][2].get('trigger_id')=='trig_01Cr1NiXsa6Jz6kHrHdkyKt2'
        r['אותה הודעה']='הבדיקה התחילה' in await pg.evaluate("()=>document.getElementById('mail-sync-msg').textContent")
        r['הכפתור נעול בזמן הבדיקה']=await pg.evaluate("()=>document.getElementById('mail-sync').disabled")
        r['fire_trigger רק פעם אחת בקוד']=H.count("'fire_trigger'")==1
        r['הכול בתוך MailSync']='const MailSync=' in H and H.count("Store.doc('meta','mailsync')")==1
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T59 נכשל:',bad)
        res['T59 "עדכן מהמייל עכשיו" דרך MailSync, בלי שינוי בהתנהגות (IMP-285)']= not bad
        await b.close()
