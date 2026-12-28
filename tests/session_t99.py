import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T99 (IMP-339, החליף את IMP-332): אנשי קשר – רשימה מימין ופרטים משמאל (1800); לחיצה על שורה מחליפה את הפרטים; בטלפון (390) – רשימה, ולחיצה פותחת מגירה על כל המסך עם X
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        G="""()=>{const R=e=>{if(!e)return null;const x=e.getBoundingClientRect();return [x.left,x.top,x.right,x.bottom]};
          const p=document.querySelector('#view .cpane'),k=p&&p.querySelector('.ccard');
          return {rows:document.querySelectorAll('#view .crow').length,cur:[...document.querySelectorAll('#view .crow[aria-current=true]')].map(e=>e.id),
            list:R(document.querySelector('#view .clistc')),pane:R(p),card:k?k.id:null,pvis:!!p&&getComputedStyle(p).display!=='none'&&R(p)[2]-R(p)[0]>0,
            pfix:!!p&&getComputedStyle(p).position==='fixed',x:!!p&&!!p.querySelector(':scope>.xclose')&&getComputedStyle(p.querySelector(':scope>.xclose')).display!=='none',
            sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}}"""
        pg,eq=await page(b,H,w=1800); await tab(pg,'אנשי קשר'); v=await pg.evaluate(G)
        r['1800: שורה לכל איש קשר']=v['rows']==3
        r['1800: הרשימה מימין, הפרטים משמאל, באותו גובה']=bool(v['list'] and v['pane']) and v['list'][0]>=v['pane'][2]-1 and abs(v['list'][1]-v['pane'][1])<4
        r['1800: הרשימה צרה (עד 400)']=bool(v['list']) and v['list'][2]-v['list'][0]<=400
        r['1800: לפני בחירה – אזור הפרטים ריק, בלי כרטיס ובלי שורה מסומנת (ה6, היזם 17/12: "כרטיס איש קשר פתוח בלי שלחצו עליו"; היה: הראשון מוצג)']=v['pvis'] and not v['cur'] and v['card'] is None
        await pg.click('#crow-c2'); await pg.wait_for_timeout(250); v=await pg.evaluate(G)
        r['1800: לחיצה על שורה מחליפה את הפרטים']=v['card']=='ccard-c2' and v['cur']==['crow-c2']
        r['1800: בלי X ובלי מגירה במחשב']=not v['x'] and not v['pfix']
        r['1800: בלי גלילה הצידה']=v['sw']<=v['cw']
        r['1800: בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=390); await tab(pg,'אנשי קשר'); v=await pg.evaluate(G)
        r['390: רק הרשימה']=v['rows']==3 and not v['pvis']
        await pg.click('#crow-c2'); await pg.wait_for_timeout(250); v=await pg.evaluate(G)
        r['390: לחיצה פותחת מגירה על כל המסך עם X']=v['pvis'] and v['pfix'] and v['x'] and v['card']=='ccard-c2' and bool(v['pane']) and v['pane'][2]-v['pane'][0]>=min(v['sw'],v['cw'])-1
        await pg.click('#view .cpane>.xclose'); await pg.wait_for_timeout(250); v=await pg.evaluate(G)
        r['390: X סוגר וחוזרים לרשימה']=not v['pvis'] and v['rows']==3
        r['390: בלי גלילה הצידה']=v['sw']<=v['cw']
        r['390: בלי שגיאות']=not eq
        if not all(r.values()): print('T99',v)
        await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T99 נכשל:',bad)
        res['T99 אנשי קשר: רשימה מימין ופרטים בצד, בטלפון מגירה (IMP-339)']= not bad
        await b.close()
