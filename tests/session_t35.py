import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T35 (Issue #13): "עבור מי מטפלים" – גם שאר אנשי הקשר; הסימון "עבורו אני מטפל" נשמר רק ב"שמור", ושינויים שלא נשמרו לא נמחקים
    async with async_playwright() as p:
        b=await p.chromium.launch(); r35={}
        pf,ef=await page(b,H,w=1400); await tab(pf,'כל הפתוחות')
        await edit(pf,'#view section.group li.item.cardrow',0); await pf.wait_for_timeout(400)
        await pf.fill('.twin #edit-text','שם שלא נשמר T35')
        await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150)
        r35['others']=await pf.evaluate("()=>{const h=[...document.querySelectorAll('.twin .forpick .fdd-h')].map(e=>e.textContent);return h.some(x=>x.includes('שאר אנשי הקשר'))&&[...document.querySelectorAll('.twin .forpick .fdd-o')].some(e=>e.textContent.includes('משה כהן'))}")
        await pf.evaluate("window.__w=[]")
        await pf.locator('.twin .forpick .fdd-o:has-text("משה כהן")').click(); await pf.wait_for_timeout(300)
        r35['picked']=await pf.evaluate("()=>document.querySelector('.twin .forpick .fdd-btn').textContent.includes('משה כהן')&&document.querySelector('.twin #edit-text').value==='שם שלא נשמר T35'")
        r35['nowrite']=await pf.evaluate("()=>!(window.__w||[]).some(x=>x[1]==='contacts')")
        await pf.keyboard.press('Escape'); await pf.wait_for_timeout(150)
        await pf.locator('.twin .ebar .btn.primary').click(); await pf.wait_for_timeout(400)
        r35['saved']=await pf.evaluate("()=>{const w=window.__w||[];return w.some(x=>x[1]==='contacts'&&x[2]==='c2'&&x[3]&&x[3].kind==='client')&&w.some(x=>x[1]==='tasks'&&x[3]&&(x[3].branches||[]).some(b=>b&&b.for_id==='c2'))}")
        # ✕ בשדה מנקה את הבחירה וחוזר ל"בשבילי"
        await edit(pf,'#view section.group li.item.cardrow',0); await pf.wait_for_timeout(400)
        await pf.click('.twin .forpick .fdd-btn'); await pf.wait_for_timeout(150); await pf.evaluate("()=>{if(!document.querySelector('.twin .forpick .fdd-o.on:not(:first-child)')){const o=[...document.querySelectorAll('.twin .forpick .fdd-o')].find(e=>!e.textContent.includes('בשבילי'));o&&o.click()}}"); await pf.wait_for_timeout(200); await pf.keyboard.press('Escape'); await pf.wait_for_timeout(150)
        await pf.click('.twin .forpick .fdd-x'); await pf.wait_for_timeout(200)
        r35['clear']=await pf.evaluate("()=>document.querySelector('.twin .forpick .fdd-btn').textContent.includes('בשבילי')&&!document.querySelector('.twin .forpick .fdd-x')")
        r35['err']=not ef
        bad=[k for k,v in r35.items() if not v]
        if bad: print('T35 נכשל:',bad)
        res['T35 "עבור מי מטפלים": גם שאר אנשי הקשר; "עבורו אני מטפל" נשמר רק ב"שמור", ושינוי שלא נשמר במשימה לא נמחק']= not bad
        await b.close()
