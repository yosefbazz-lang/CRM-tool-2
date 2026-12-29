import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T39 (Issue #15): ריבוע פתוח בכרטיס נסגר כשפותחים את המשימה (מהכותרת TSK-2 או מ"פתיחה ←")
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for how,sel in [('כותרת','.txt'),('פתיחה','.bopen')]:
            for c in ['fa','fc']:
                pf,ef=await page(b,H); await tab(pf,'כל הפתוחות')
                tid=await pf.evaluate("()=>document.querySelector('#view li.item.cardrow').id"); await peek(pf,tid[5:])
                await pf.locator(f'#{tid} .foldbtn.{c}').click(); await pf.wait_for_timeout(250)
                await pf.evaluate("(s)=>document.querySelector(s).click()",f'#{tid} {sel}'); await pf.wait_for_timeout(400)  # IMP-263: "פתיחה" מכוסה בריבוע הצף – לחיצה ישירה (גם מקלדת)
                r[f'{how} {c} חלון נפתח']=await pf.evaluate("()=>!!document.querySelector('.twin li.item.editing')")
                r[f'{how} {c} הכרטיס מאחור סגור']=await pf.evaluate("(id)=>{const e=document.getElementById(id+'-bg');return !!e&&!e.querySelector('.cfoot .ftab,.cfoot .fold>.cbox')}",tid)
                await pf.click('.twin .tw-x'); await pf.wait_for_timeout(400)
                r[f'{how} {c} אחרי סגירה – סגור']=await pf.evaluate("(id)=>{const e=document.getElementById(id);return !!e&&!e.querySelector('.cfoot .ftab,.cfoot .fold>.cbox')}",tid)
                r[f'{how} {c} בלי שגיאות']=not ef
                await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T39 נכשל:',bad)
        res['T39 ריבוע פתוח בכרטיס ("⚡ פעולות", "אנשי קשר") נסגר כשפותחים את המשימה מהכותרת או מ"פתיחה ←"']= not bad
        await b.close()
