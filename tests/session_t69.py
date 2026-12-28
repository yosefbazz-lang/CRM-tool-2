import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T69 (IMP-296, בדיקת רוחב א): מעבר על כל הכלי, במחשב (1800) ובטלפון (390) – כל לשונית, כל לשונית בכל כרטיס, כל תפריט "＋ הוסף", חלון המשימה וכל לשונית בו, טופס איש קשר ועריכה – בלי שגיאה אחת
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); cons=[]
            pg.on('console',lambda m: cons.append(m.text) if m.type=='error' else None)
            clk="(t)=>{const b=[...document.querySelectorAll('#tabs button')].find(x=>x.textContent.includes(t));b&&b.click()}"
            steps=0
            for t in ['להיום','למיון','הסתיימו','אנשי קשר','כל הפתוחות']:
                await pg.evaluate(clk,t); await pg.wait_for_timeout(250); steps+=1
            n=await pg.evaluate("()=>document.querySelectorAll('#view section.group li.item.cardrow.tile').length")
            for i in range(min(n,6)):
                await peek(pg,nth=i); steps+=1  # IMP-340: הלשוניות בחלון הכרטיס
                for cls in ['fa','fc','fl','fr','ff']:
                    ok=await pg.evaluate("([i,c])=>{const li=document.querySelector('#view .twin li.item.cardrow');const b=li&&li.querySelector('.foldbtn.'+c);if(!b)return false;b.click();return true}",[i,cls])
                    if ok:
                        await pg.wait_for_timeout(120); steps+=1
                        if await pg.evaluate("()=>{const a=document.querySelector('#view .addmenu-btn');if(!a)return false;a.click();return true}"):
                            await pg.wait_for_timeout(100); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(80); steps+=1
            await pg.evaluate("()=>document.querySelector('#view .twin li.item.cardrow .bopen').click()"); await pg.wait_for_timeout(500); steps+=1
            for cls in ['fa','fc','fl','fr','ff']:
                if await pg.evaluate("(c)=>{const b=document.querySelector('.twin .foldbtn.'+c);if(!b)return false;b.click();return true}",cls):
                    await pg.wait_for_timeout(150); steps+=1
            for t in ['הצג את העדכונים כטבלה','ערוך את כל העדכונים כטקסט']:
                if await pg.evaluate("(t)=>{const b=document.querySelector('button[title=\"'+t+'\"]');if(!b)return false;b.click();return true}",t):
                    await pg.wait_for_timeout(120); steps+=1
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            try:
                await pg.evaluate(clk,'אנשי קשר'); await pg.wait_for_timeout(250)
                await pg.fill('#c-search','כ',timeout=5000); await pg.wait_for_timeout(150); await pg.fill('#c-search','',timeout=5000); await pg.wait_for_timeout(150)
                await cnew(pg,timeout=5000); await pg.wait_for_timeout(250); await pg.click('.cform .cf-cancel',timeout=5000); await pg.wait_for_timeout(200)
                await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa',timeout=5000); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn',timeout=5000); await pg.wait_for_timeout(250)
                await pg.click('.cform .xadd.xphone-add',timeout=5000); await pg.wait_for_timeout(100); steps+=4
            except Exception as ex:
                eq.append('אנשי קשר: '+str(ex).splitlines()[0])
            await pg.evaluate(clk,'מה מחכה'); await pg.wait_for_timeout(300)
            if eq or cons: print('T69 שגיאות ב-'+str(w)+':',(eq+cons)[:5])
            r[f'{w}: בלי שגיאות']=not eq and not cons
            r[f'{w}: עבר על מספיק מקומות']=steps>=20
            await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T69 נכשל:',bad)
        res['T69 מעבר על כל הכלי (1800, 390): כל לשונית, כרטיס, תפריט, חלון וטופס – בלי שגיאה (IMP-296)']= not bad
        await b.close()
