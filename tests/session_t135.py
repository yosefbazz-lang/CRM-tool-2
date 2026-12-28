import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T135 (דיווח היזם 20/12, #14 שורה 14; תור הכלי ג5): "HDR-4: בגלילה השדה נעשה צר באמצע והכרטיסים נחתכים מתחתיו".
    # כשהשדה צף בגלילה, שדה ההקלדה נשאר באותו רוחב ובאותו מקום כמו לפני הגלילה (לא מצטמצם לאמצע), והגובה ששמור לו (--cmdh)
    # שווה לגובה האמיתי של הפס הצף, גם כשנכנסים לשדה ונפתחים הכפתורים. כך קפיצה למשימה עוצרת מתחת לפס ולא נחתכת מתחתיו.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            G="()=>{const c=document.getElementById('cmd'),i=document.getElementById('capture').getBoundingClientRect();return {fl:c.classList.contains('floating'),l:Math.round(i.left),w:Math.round(i.width),h:Math.round(c.getBoundingClientRect().height),v:Math.round(parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--cmdh'))||0)}}"
            for w in (390,1024,1400,1800):
                pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות'); await pg.wait_for_timeout(200)
                a=await pg.evaluate(G)
                await pg.evaluate("()=>{document.body.style.minHeight='4000px';window.scrollTo(0,1500)}"); await pg.wait_for_timeout(300)
                f=await pg.evaluate(G)
                r[f'{w}: השדה צף בגלילה']=f['fl']
                if w==390:  # בטלפון הכפתורים מוסתרים כשהשדה צף (T102, IMP-335), ולכן השדה מתרחב למקום שלהם – רק לא מצטמצם
                    r[f'{w}: שדה ההקלדה לא מצטמצם (לפני {a["l"]}/{a["w"]}, צף {f["l"]}/{f["w"]})']=f['w']>=a['w']-2
                else:
                    r[f'{w}: שדה ההקלדה באותו רוחב ובאותו מקום (לפני {a["l"]}/{a["w"]}, צף {f["l"]}/{f["w"]})']=abs(a['l']-f['l'])<=2 and abs(a['w']-f['w'])<=2
                r[f'{w}: הגובה השמור שווה לגובה הפס הצף ({f["v"]} מול {f["h"]})']=abs(f['v']-f['h'])<=2
                await pg.focus('#capture'); await pg.wait_for_timeout(200); g=await pg.evaluate(G)
                r[f'{w}: אחרי כניסה לשדה – הגובה השמור שווה לגובה הפס ({g["v"]} מול {g["h"]})']=abs(g['v']-g['h'])<=2
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T135 נכשל:',bad)
            res['T135 השדה הצף בגלילה לא מצטמצם, והגובה השמור לו נכון (ג5, HDR-4)']= not bad
            await b.close()
    except Exception as e:
        print('T135 קרס:',str(e)[:400]); res['T135 השדה הצף בגלילה לא מצטמצם, והגובה השמור לו נכון (ג5, HDR-4)']=False
