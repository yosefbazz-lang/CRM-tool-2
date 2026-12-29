import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit

async def run(H,res):
    # T33: חלון "כמו בווינדוס" – עם פס גלילה אמיתי הדף לא זז הצידה; פס כותרת עם ─ ☐ ✕; גרירה מזיזה; ✕ סוגר
    async with async_playwright() as p:
        b=await p.chromium.launch(ignore_default_args=['--hide-scrollbars']); r33={}
        pw,ew=await page(b,H,w=1400); await tab(pw,'כל הפתוחות'); await pw.evaluate("scrollTo(0,500)")
        q="()=>{const e=[...document.querySelectorAll('#view section.group li.item.cardrow')][3].getBoundingClientRect();return [e.left,e.top,e.width]}"
        a=await pw.evaluate(q); await edit(pw,'#view section.group li.item.cardrow',2); await pw.wait_for_timeout(400); c=await pw.evaluate(q)
        r33['nojump']=a==c
        r33['bar']=await pw.evaluate("()=>['.tw-min','.tw-max','.tw-x'].every(s=>document.querySelector('#view .twin-bar '+s))&&/#\\d/.test(document.querySelector('#view .twin-ttl').textContent)")
        bb=await pw.locator('#view .twin-ttl').bounding_box(); b0=await pw.locator('#view .twin-box').bounding_box()
        await pw.mouse.move(bb['x']+40,bb['y']+10); await pw.mouse.down(); await pw.mouse.move(bb['x']-60,bb['y']+70,steps=5); await pw.mouse.up(); await pw.wait_for_timeout(150)
        b1=await pw.locator('#view .twin-box').bounding_box(); r33['drag']=abs(b1['x']-b0['x']+100)<3 and abs(b1['y']-b0['y']-60)<3
        r33['drag_size']=abs(b1['width']-b0['width'])<1 and abs(b1['height']-b0['height'])<1  # גרירה לא מגדילה (דיווח היזם, v192)
        for k in range(3):
            bb=await pw.locator('#view .twin-ttl').bounding_box(); await pw.mouse.move(bb['x']+40,bb['y']+10); await pw.mouse.down(); await pw.mouse.move(bb['x']+70,bb['y']+20,steps=8); await pw.mouse.up()
        b2=await pw.locator('#view .twin-box').bounding_box(); r33['drag_size3']=abs(b2['width']-b0['width'])<1 and abs(b2['height']-b0['height'])<1
        bb=await pw.locator('#view .twin-ttl').bounding_box(); await pw.mouse.move(bb['x']+40,bb['y']+10); await pw.mouse.down(); await pw.mouse.move(bb['x']+40,bb['y']-110,steps=6); await pw.mouse.up()
        b2=await pw.locator('#view .twin-box').bounding_box()
        g=await pw.locator('#view .twin-g.g-se').bounding_box(); await pw.mouse.move(g['x']+7,g['y']+7); await pw.mouse.down(); await pw.mouse.move(g['x']-193,g['y']-143,steps=6); await pw.mouse.up(); await pw.wait_for_timeout(100)
        b3=await pw.locator('#view .twin-box').bounding_box(); r33['shrink']=abs(b3['width']-(b2['width']-200))<3 and abs(b3['height']-(b2['height']-150))<3 and abs(b3['x']-b2['x'])<1
        g=await pw.locator('#view .twin-g.g-nw').bounding_box(); await pw.mouse.move(g['x']+7,g['y']+7); await pw.mouse.down(); await pw.mouse.move(g['x']-93,g['y']-43,steps=6); await pw.mouse.up(); await pw.wait_for_timeout(100)
        b4=await pw.locator('#view .twin-box').bounding_box(); r33['grow_nw']=abs(b4['width']-(b3['width']+100))<3 and abs(b4['height']-(b3['height']+50))<3 and abs((b4['x']+b4['width'])-(b3['x']+b3['width']))<2
        if not all(r33.get(k) for k in ('drag_size','drag_size3','shrink','grow_nw')): print('T33 גודל',b0,b1,b2,b3,b4)
        await pw.click('#view .twin-bar .tw-max'); await pw.wait_for_timeout(150); m=await pw.locator('#view .twin-box').bounding_box(); r33['max']=m['width']>=1380
        await pw.click('#view .twin-bar .tw-min'); await pw.wait_for_timeout(150); r33['min']=await pw.evaluate("()=>!!document.querySelector('#view .twin.is-min')&&!document.documentElement.classList.contains('twin-on')")
        await pw.click('#view .twin-bar .tw-min'); await pw.wait_for_timeout(150)
        await pw.click('#view .twin-bar .tw-x'); await pw.wait_for_timeout(300)
        if await pw.locator('.xask .xa-drop').count(): await pw.locator('.xask .xa-drop').first.click(); await pw.wait_for_timeout(300)
        r33['x']=await pw.evaluate("()=>!document.querySelector('#view .twin')") and await pw.evaluate(q)==a
        r33['err']=not ew
        bad=[k for k,v in r33.items() if not v]
        if bad: print('T33 נכשל:',bad)
        res['T33 חלון כמו בווינדוס: הדף לא זז הצידה כשהחלון נפתח (פס גלילה אמיתי); פס כותרת עם ─ ☐ ✕; גרירה מזיזה בלי לשנות גודל, ידיות מגדילות ומקטינות, ☐ מגדיל, ─ ממזער, ✕ סוגר']= not bad
        await b.close()
