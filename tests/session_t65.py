import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T65 (IMP-292): מזהים בכל הכלי – כל כפתור, שדה וקישור גלוי עם מזהה: המסך הראשון, כל הלשוניות, כל לשונית בכרטיס, חלון המשימה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        MISS="()=>[...document.querySelectorAll('button,input,select,textarea,a[href]')].filter(x=>x.offsetParent&&x.type!=='hidden'&&!x.dataset.cid).map(x=>(x.id?'#'+x.id:'')+'.'+String(x.className).replace(/ /g,'.')+' «'+(x.textContent||x.placeholder||'').trim().slice(0,25)+'»')"
        pg,eq=await page(b,H,w=1400); miss={}
        miss['המסך הראשון']=await pg.evaluate(MISS)
        for t in ['להיום','למיון','כל הפתוחות','הסתיימו','אנשי קשר']:
            await tab(pg,t); miss[t]=await pg.evaluate(MISS)
        await tab(pg,'כל הפתוחות'); await peek(pg); miss['חלון הכרטיס']=await pg.evaluate(MISS)
        for cls in ['fa','fc','fl','fr','ff']:
            bs=await pg.query_selector_all(f'{C} .foldbtn.{cls}')
            if bs: await bs[0].click(); await pg.wait_for_timeout(300); miss['כרטיס '+cls]=await pg.evaluate(MISS)
        await pg.locator(C+' .bopen').click(); await pg.wait_for_timeout(500)
        miss['חלון המשימה']=await pg.evaluate(MISS)
        for k,v in miss.items():
            r[k]=not v
            if v: print('T65 בלי מזהה ('+k+'):',sorted(set(v))[:10])
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T65 נכשל:',bad)
        res['T65 מזהים בכל הכלי: כל כפתור, שדה וקישור גלוי עם מזהה (IMP-292)']= not bad
        await b.close()
