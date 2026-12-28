import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T68 (IMP-295): טלפון (390) – שום דבר לא יוצא מהמסך ואין גלילה הצידה: המסך הראשון, כל הלשוניות, טופס איש קשר, כל לשונית בכרטיס, חלון המשימה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        OV="()=>{const W=document.documentElement.clientWidth;const o=[...document.querySelectorAll('body *')].filter(e=>{if(!e.offsetParent&&getComputedStyle(e).position!=='fixed')return false;const q=e.getBoundingClientRect();if(q.width===0||q.height===0)return false;let x=e.parentElement;while(x&&x!==document.body){if(/(auto|scroll|hidden|clip)/.test(getComputedStyle(x).overflowX))return false;x=x.parentElement}return q.right>W+1||q.left<-1});return {ok:document.documentElement.scrollWidth<=W+1&&!o.length,els:o.slice(0,5).map(e=>e.tagName+'.'+String(e.className).slice(0,40))}}"
        clk="(t)=>{const b=[...document.querySelectorAll('#tabs button')].find(x=>x.textContent.includes(t));b&&b.click()}"
        pg,eq=await page(b,H,w=390); out={}
        out['המסך הראשון']=await pg.evaluate(OV)
        for t in ['להיום','למיון','כל הפתוחות','הסתיימו','אנשי קשר']:
            await pg.evaluate(clk,t); await pg.wait_for_timeout(300); out[t]=await pg.evaluate(OV)
        await cnew(pg); await pg.wait_for_timeout(300); out['טופס איש קשר']=await pg.evaluate(OV)
        await pg.evaluate(clk,'כל הפתוחות'); await pg.wait_for_timeout(300); await peek(pg); out['חלון הכרטיס']=await pg.evaluate(OV)
        for cls in ['fa','fc','fl','fr','ff']:
            bs=await pg.query_selector_all(f'{C} .foldbtn.{cls}')
            if bs: await bs[0].scroll_into_view_if_needed(); await bs[0].click(); await pg.wait_for_timeout(300); out['כרטיס '+cls]=await pg.evaluate(OV)
        await pg.locator(C+' .bopen').click(); await pg.wait_for_timeout(500); out['חלון המשימה']=await pg.evaluate(OV)
        for k,v in out.items():
            r[k]=v['ok']
            if not v['ok']: print('T68 יוצא מהמסך ('+k+'):',v['els'])
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T68 נכשל:',bad)
        res['T68 טלפון (390): שום דבר לא יוצא מהמסך, בכל הלשוניות, הכרטיסים והחלון (IMP-295)']= not bad
        await b.close()
