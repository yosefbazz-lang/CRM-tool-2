import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T54 (IMP-279, BOX-55): תזכורת לגיבוי – פס במסך הראשון כשעברו 7 ימים או שאין גיבוי; "גיבוי עכשיו" שומר, כותב meta/backup, והפס נעלם
    async def pbk(b,w,init):
        pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(init)
        await pg.route('**/*', lambda r: r.fulfill(body=H,content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600); return pg,errs
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        TX="()=>{const e=document.querySelector('#brief .bkbar');return e?e.textContent:''}"
        pg,e1=await pbk(b,1800,'')
        r['אין גיבוי – יש פס']='עוד לא נשמר גיבוי' in await pg.evaluate(TX)
        r['הפס בתוך המסך הראשון, לפני הכרטיסים']=await pg.evaluate("()=>{const k=document.querySelector('#brief .bkbar'),c=document.querySelector('#brief .bcard');return !!k&&!!c&&k.getBoundingClientRect().bottom<=c.getBoundingClientRect().top+1}")
        r['בלי שגיאות']=not e1; await pg.close()
        pg,_=await pbk(b,1800,"window.__bk=new Date(Date.now()-10*864e5).toISOString()")
        r['10 ימים – הפס עם המספר']='עברו 10 ימים' in await pg.evaluate(TX); await pg.close()
        pg,_=await pbk(b,1800,"window.__bk=new Date(Date.now()-2*864e5).toISOString()")
        r['2 ימים – יש פס (IMP-299, היה 7)']='עברו 2 ימים' in await pg.evaluate(TX); await pg.close()
        pg,_=await pbk(b,1800,"window.__bk=new Date(Date.now()-864e5).toISOString()")
        r['יום אחד – אין פס']=await pg.evaluate(TX)==''; await pg.close()
        pg,_=await pbk(b,390,"window.__dlOn=true")
        r['טלפון – הפס בתוך הרוחב']=await pg.evaluate("()=>{const k=document.querySelector('#brief .bkbar');return !!k&&k.getBoundingClientRect().right<=innerWidth+1&&document.documentElement.scrollWidth<=innerWidth+1}")
        await pg.locator('#brief .bkbar .bkgo').click(); await pg.wait_for_timeout(500)
        r['גיבוי עכשיו – הקובץ נשמר']=await pg.evaluate("()=>(window.__dl||[]).length===1")
        r['נכתב meta/backup']=await pg.evaluate("()=>(window.__w||[]).some(x=>x[0]==='set'&&x[1]==='meta'&&x[2]==='backup'&&x[3]&&x[3].last)")
        r['הפס נעלם']=await pg.evaluate(TX)==''
        await pg.close()
        pg,_=await pbk(b,1400,"window.__dlOn=true;window.claude_x=1")
        await pg.evaluate("()=>{const u=window.claude.use;window.claude.use=async k=>k==='downloads'?{save:async()=>{throw {code:'declined'}}}:u(k)}")
        await pg.locator('#brief .bkbar .bkgo').click(); await pg.wait_for_timeout(500)
        r['ביטול – לא נכתב והפס נשאר']=not await pg.evaluate("()=>(window.__w||[]).some(x=>x[1]==='meta'&&x[2]==='backup')") and 'עוד לא נשמר' in await pg.evaluate(TX)
        await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T54 נכשל:',bad)
        res['T54 תזכורת לגיבוי: פס אחרי יומיים (IMP-299; היה 7) או בלי גיבוי, "גיבוי עכשיו" שומר והפס נעלם (IMP-279)']= not bad
        await b.close()
