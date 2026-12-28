import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T136 (היזם 21/12 00:19, #14 שורה 28; תור הכלי ד2): "BOX-63, אריח משימה 30: במצב תיקון אי אפשר להצביע על כל שדה באריח ולקבל לו מזהה".
    # הכללה (I-040B.1): בכל מסך ראשי, בכל חלק שיש בו טקסט משלו או שאפשר ללחוץ עליו, בתוך אריח משימה, כרטיס במסך הראשון או כרטיס איש קשר,
    # המזהה הקרוב הוא של החלק עצמו ולא של האריח או הכרטיס כולו. חריגים, עם סיבה: טקסט בתוך חלק שכבר יש לו מזהה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            BAD="""()=>{const C='li.item, #brief .bcard, .ccard';const out=[];
              for(const e of document.querySelectorAll('#view *')){
                if(!e.getClientRects().length) continue;
                const own=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim().length>1), act=e.matches('button,a,input,select,textarea');
                if(!own&&!act) continue;
                const c=e.closest('[data-cid]'); if(!c||!c.matches(C)||!e.closest(C)||c!==e.closest(C)) continue;
                if(e===c) continue;
                out.push(c.dataset.cid+' > '+(e.className||e.tagName)+': '+(e.textContent||'').trim().slice(0,20))}
              return [...new Set(out)].slice(0,12)}"""
            for w in (1400,390):
                for nm in ('מה מחכה לך','כל הפתוחות','אנשי קשר'):
                    pg,eq=await page(b,H,w=w); await tab(pg,nm)
                    if nm=='אנשי קשר': await csel(pg,'c1')
                    await pg.wait_for_timeout(300); v=await pg.evaluate(BAD)
                    r[f'{w} {nm}: חלקים בלי מזהה משלהם: {v or "אין"}']=not v
                    r[f'{w} {nm}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T136 נכשל:',bad)
            res['T136 לכל חלק באריח ובכרטיס מזהה משלו במצב תיקון, לא של האריח כולו (ד2, I-040B.1)']= not bad
            await b.close()
    except Exception as e:
        print('T136 קרס:',str(e)[:400]); res['T136 לכל חלק באריח ובכרטיס מזהה משלו במצב תיקון, לא של האריח כולו (ד2, I-040B.1)']=False
