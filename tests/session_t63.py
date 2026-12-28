import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T63 (IMP-289, CNT-53; IMP-357): שדה "מחלקה" – חברה בשורה משלה, מחלקה ותפקיד בשורה אחת מתחתיה (1400; לכל היותר שתי עמודות, IMP-349), נשמר כ-department, מופיע בכרטיס ונמצא בחיפוש
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר')
        await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(200)
        await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
        r['חברה בשורה משלה, מחלקה ותפקיד בשורה אחת מתחתיה']=await pg.evaluate("()=>{const t=['c-company','c-dept','c-role'].map(i=>{const e=document.getElementById(i);return e?Math.round(e.getBoundingClientRect().top):null});return t[1]!==null&&t[0]<t[1]&&t[1]===t[2]}")
        await pg.evaluate("window.__w=[]")
        await pg.fill('#c-dept','שירות לקוחות')
        await pg.click('.cform .cf-save, .accard .cf-save'); await pg.wait_for_timeout(400)
        w=__import__('json').loads(await pg.evaluate("()=>JSON.stringify(window.__w||[])"))
        c=[x for x in w if x[1]=='contacts']
        r['נשמר כ-department']=bool(c) and c[-1][3].get('department')=='שירות לקוחות'
        r['בכרטיס']='שירות לקוחות' in await pg.evaluate("()=>{const e=document.querySelector('#ccard-c2 .csub');return e?e.textContent:''}")
        await pg.fill('#c-search','שירות'); await pg.wait_for_timeout(200)
        r['נמצא בחיפוש']=await pg.evaluate("()=>[...document.querySelectorAll('#view .crow')].map(e=>e.id).join()==='crow-c2'")
        r['בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=390); await tab(pg,'אנשי קשר')
        await cnew(pg); await pg.wait_for_timeout(300)
        r['390 – אחד מתחת לשני']=await pg.evaluate("()=>{const a=document.getElementById('c-company').getBoundingClientRect(),d=document.getElementById('c-dept').getBoundingClientRect();return d.top>a.bottom&&d.right<=innerWidth}")
        r['בלי שגיאות 390']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T63 נכשל:',bad)
        res['T63 שדה "מחלקה": חברה מעל, מחלקה ותפקיד בשורה אחת, נשמר, בכרטיס ובחיפוש (IMP-289)']= not bad
        await b.close()
