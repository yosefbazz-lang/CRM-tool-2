import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T34 (Issue #13): "עבור מי מטפלים" – שדה אחד עם רשימה נפתחת; בחירה מסמנת ומקשרת; Escape סוגר את הרשימה ולא את החלון
    async with async_playwright() as p:
        b=await p.chromium.launch(); r34={}
        for w in (400,1400):
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            await edit(pf,'#view section.group li.item.cardrow',0); await pf.wait_for_timeout(400)
            await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150); await pf.locator('.twin .forpick .fdd-o:has-text("בשבילי")').click(); await pf.wait_for_timeout(300)
            r34[f'closed_{w}']=await pf.evaluate("()=>{const f=document.querySelector('.twin .forpick');return !!f&&f.querySelectorAll('button').length===1&&!f.querySelector('.fchip')&&f.querySelector('.fdd-btn').textContent.includes('בשבילי')}")
            await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150)
            r34[f'list_{w}']=await pf.evaluate("()=>{const o=[...document.querySelectorAll('.twin .forpick .fdd-o')].map(e=>e.textContent);return o.some(x=>x.includes('בשבילי'))&&o.some(x=>x.includes('דוד לוי'))&&document.activeElement.classList.contains('fdd-q')}")
            await pf.fill('.twin .forpick .fdd-q','דוד'); await pf.wait_for_timeout(150)
            r34[f'filter_{w}']=await pf.evaluate("()=>[...document.querySelectorAll('.twin .forpick .fdd-o')].length===1")
            await pf.locator('.twin .forpick .fdd-o:has-text("דוד לוי")').click(); await pf.wait_for_timeout(200)
            await pf.keyboard.press('Escape'); await pf.wait_for_timeout(200)
            r34[f'pick_{w}']=await pf.evaluate("()=>!!document.querySelector('#view .twin')&&!document.querySelector('.twin .forpick .fdd-pop')&&document.querySelector('.twin .forpick .fdd-btn').textContent.includes('דוד לוי')")
            await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150); await pf.locator('.twin .forpick .fdd-o:has-text("בשבילי")').click(); await pf.wait_for_timeout(200)
            r34[f'me_{w}']=await pf.evaluate("()=>document.querySelector('.twin .forpick .fdd-btn').textContent.includes('בשבילי')&&!document.querySelector('.twin .forpick .fdd-pop')")
            r34[f'err_{w}']=not ef
        bad=[k for k,v in r34.items() if not v]
        if bad: print('T34 נכשל:',bad)
        res['T34 "עבור מי מטפלים": שדה אחד עם רשימה נפתחת (בשבילי + מי שמטפל עבורם), חיפוש בהקלדה, בחירה ו"בשבילי", Escape סוגר רק את הרשימה (טלפון ומחשב)']= not bad
        await b.close()
