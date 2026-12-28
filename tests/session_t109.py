import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def pbk(b,w,init):
        pg=await b.new_page(viewport={'width':w,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(init)
        await pg.route('**/*', lambda r: r.fulfill(body=H,content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600); return pg,errs
    # T109 (IMP-343): אנשי קשר ברשימה ארוכה – הפרטים נפתחים ליד השורה שנלחצה, לא בראש העמודה; הראשון – למעלה; בטלפון – המגירה על כל המסך
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        G="""()=>{const R=e=>{const x=e.getBoundingClientRect();return [x.top,x.bottom]};const p=document.querySelector('#view .cpane'),c=document.querySelector('#view .crow[aria-current=true]'),l=document.querySelector('#view .clistc');
          return p&&c&&l?{p:R(p),c:R(c),l:R(l),pos:getComputedStyle(p).position,id:c.id,card:(p.querySelector('.ccard')||{}).id}:null}"""
        pg,eq=await pbk(b,1800,"window.__nC=30"); await tab(pg,'אנשי קשר')
        last=await pg.evaluate("()=>{const a=[...document.querySelectorAll('#view .crow')];return a.length>20?a[a.length-1].id:null}")
        r['1800: רשימה ארוכה']=bool(last)
        if last:
            await pg.click('#'+last); await pg.wait_for_timeout(300); v=await pg.evaluate(G)
            ok=bool(v) and v['id']==last and v['card']=='ccard-'+last[5:] and v['p'][0]<=v['c'][0]+2 and v['p'][1]>=v['c'][1]-2
            if not ok: print('T109',v)
            r['1800: הפרטים ליד השורה האחרונה שנלחצה']=ok
            r['1800: הפרטים לא יורדים מתחת לרשימה']=bool(v) and v['p'][1]<=v['l'][1]+2
            first=await pg.evaluate("()=>document.querySelector('#view .crow').id")
            await pg.click('#'+first); await pg.wait_for_timeout(300); v=await pg.evaluate(G)
            r['1800: לראשון – הפרטים בראש העמודה']=bool(v) and v['id']==first and abs(v['p'][0]-v['l'][0])<4
        r['1800: בלי שגיאות']=not eq; await pg.close()
        pg,eq=await pbk(b,390,"window.__nC=30"); await tab(pg,'אנשי קשר')
        last=await pg.evaluate("()=>{const a=[...document.querySelectorAll('#view .crow')];return a.length?a[a.length-1].id:null}")
        if last: await pg.click('#'+last); await pg.wait_for_timeout(300)
        v=await pg.evaluate(G)
        r['390: מגירה על כל המסך מלמעלה']=bool(v) and v['pos']=='fixed' and abs(v['p'][0])<2
        r['390: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T109 נכשל:',bad)
        res['T109 אנשי קשר ברשימה ארוכה: הפרטים נפתחים ליד השורה שנלחצה (IMP-343)']= not bad
        await b.close()
