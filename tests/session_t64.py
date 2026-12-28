import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T64 (IMP-290): מזהים – אין מזהה ברשימת BYLABEL במקום הטקסט; כל כפתור ושדה גלוי בלשונית אנשי קשר (שורה עליונה, חיפוש, טופס חדש, עריכה עם טלפון נוסף) עם מזהה; הרכיבים החדשים עם המזהה שלהם
    async with async_playwright() as p:
        import re as _re
        b=await p.chromium.launch(); r={}
        m=_re.search(r"const BYLABEL=\[(.*?)\n\];",H,_re.S)
        wrong=_re.findall(r"\['[^']*','([A-Z]+-\d+)'",m.group(1)) if m else ['?']
        if wrong: print('T64 מזהים ב-BYLABEL במקום טקסט:',wrong)
        r['BYLABEL – טקסט ואז מזהה']=not wrong
        miss="()=>[...document.querySelectorAll('#view button,#view input,#view select,#view textarea')].filter(x=>x.offsetParent&&x.type!=='hidden'&&!x.dataset.cid).map(x=>x.id||x.className||x.textContent.trim().slice(0,20))"
        cid="(s)=>{const e=document.querySelector(s);return e?e.dataset.cid||'':null}"
        pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר')
        a=await pg.evaluate(miss); r['שורה עליונה']=not a
        r['CNT-51']=await pg.evaluate(cid,'#c-search')=='CNT-51'
        await pg.fill('#c-search','משה'); await pg.wait_for_timeout(200)
        b1=await pg.evaluate(miss); r['חיפוש עם טקסט']=not b1
        r['CNT-54']=await pg.evaluate(cid,'.csearch .csclr')=='CNT-54'
        await pg.click('.csearch .csclr'); await pg.wait_for_timeout(150)
        await cnew(pg); await pg.wait_for_timeout(300)
        c1=await pg.evaluate(miss); r['טופס חדש']=not c1
        r['CNT-53']=await pg.evaluate(cid,'#c-dept')=='CNT-53'
        await pg.click('.cform .cf-cancel'); await pg.wait_for_timeout(200)
        await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(200)
        await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
        await pg.click('.cform .xadd.xphone-add'); await pg.wait_for_timeout(150)
        d1=await pg.evaluate(miss); r['עריכה']=not d1
        r['CNT-52 ל-🗑️ הראשון, CNT-31 לנוסף']=await pg.evaluate(cid,'.cform .xdel-main')=='CNT-52' and await pg.evaluate(cid,'.cform .xdel:not(.xdel-main)')=='CNT-31'
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T64 נכשל:',bad,a,b1,c1,d1)
        res['T64 מזהים: כל כפתור ושדה בלשונית אנשי קשר עם מזהה משלו (IMP-290)']= not bad
        await b.close()
