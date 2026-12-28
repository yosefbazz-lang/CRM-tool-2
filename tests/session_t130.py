import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T130 (בקשת היזם 17/12, 21/12 ו-22/12: "לבטל את כפתור כבה סימון", ו-22/12 01:17: "אני לא צריך גם את התיבה מה השתנה, אני לא עוקב אחרי זה,
    # ממילא הכל נמצא במאגר"; תור הכלי ו1): אין סימון שינויים בכלי – לא התיבה "בגרסה N השתנו" (BOX-1), לא הכפתור "כבה סימון" (HDR-39),
    # לא המסגרות המקווקוות ולא התגיות סביב רכיבים שהשתנו. מספר הגרסה נשאר במקום צנוע, בתפריט "⚙️ עוד", כדי שאפשר יהיה לבדוק איזו גרסה רצה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await pg.wait_for_timeout(400)
                v=await pg.evaluate("""()=>{const bar=document.getElementById('chg-banner');
                  return {bar:!!bar&&!bar.hidden&&bar.offsetParent!==null,btn:[...document.querySelectorAll('button')].some(x=>(x.textContent||'').includes('כבה סימון')),
                    mark:document.querySelectorAll('.cid-chg').length,tags:document.querySelectorAll('.chgtag').length,
                    ver:[...document.querySelectorAll('#more-pop *')].some(x=>/גרסה \\d+/.test(x.textContent||''))}}""")
                r[f'{w}: אין את התיבה "בגרסה N השתנו"']=not v['bar']
                r[f'{w}: אין כפתור "כבה סימון"']=not v['btn']
                r[f'{w}: אין מסגרות ותגיות סביב רכיבים ({v["mark"]}, {v["tags"]})']=v['mark']==0 and v['tags']==0
                r[f'{w}: מספר הגרסה מופיע בתפריט "⚙️ עוד"']=v['ver']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T130 נכשל:',bad)
            res['T130 אין סימון שינויים בכלי (BOX-1, HDR-39, מסגרות), ומספר הגרסה בתפריט "עוד" (ו1)']= not bad
            await b.close()
    except Exception as e:
        print('T130 קרס:',str(e)[:400]); res['T130 אין סימון שינויים בכלי (BOX-1, HDR-39, מסגרות), ומספר הגרסה בתפריט "עוד" (ו1)']=False
