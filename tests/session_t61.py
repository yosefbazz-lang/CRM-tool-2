import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T61 (IMP-287, IMP-291, CNT-51/54): שדה "חפש איש קשר" פתוח תמיד ליד "+ איש קשר חדש" – מסנן לפי שם / טלפון, "לא נמצא", ✕ ו-Esc מנקים
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר')
        cnt="()=>document.querySelectorAll('#view .crow').length"  # IMP-339: שורות ברשימה
        n0=await pg.evaluate(cnt)
        r['שדה פתוח ליד "איש קשר חדש", בלי כפתור']=await pg.evaluate("()=>{const f=document.getElementById('c-search');return !!f&&!!f.closest('.cbar')&&!!f.closest('.cbar').querySelector('.btn.primary')&&!document.querySelector('.csbtn')}")
        r['רוחב מוגבל במחשב']=await pg.evaluate("()=>document.querySelector('.cbar .csearch').getBoundingClientRect().width<=520")
        await pg.click('#c-search'); await pg.keyboard.type('משה'); await pg.wait_for_timeout(200)
        r['לפי שם']=await pg.evaluate(cnt)==1 and 'משה כהן' in await pg.evaluate("()=>document.querySelector('#view .crow .crn').textContent")
        r['המיקוד נשאר בשדה']=await pg.evaluate("()=>document.activeElement&&document.activeElement.id==='c-search'&&document.activeElement.value==='משה'")
        await pg.fill('#c-search','0000003'); await pg.wait_for_timeout(200)
        r['לפי טלפון']=await pg.evaluate(cnt)==1 and 'גזברות' in await pg.evaluate("()=>document.querySelector('#view .crow .crn').textContent")
        await pg.fill('#c-search','אאאא'); await pg.wait_for_timeout(200)
        r['לא נמצא']=await pg.evaluate(cnt)==0 and 'לא נמצא איש קשר' in await pg.evaluate("()=>document.getElementById('view').textContent")
        await pg.click('.csearch .csclr'); await pg.wait_for_timeout(200)
        r['✕ מנקה ומחזיר את כולם']=n0==3 and await pg.evaluate(cnt)==n0 and await pg.evaluate("()=>document.getElementById('c-search').value===''&&!document.querySelector('.csclr')")
        await pg.fill('#c-search','משה'); await pg.wait_for_timeout(150); await pg.press('#c-search','Escape'); await pg.wait_for_timeout(200)
        r['Esc מנקה']=await pg.evaluate(cnt)==n0
        r['בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=390); await tab(pg,'אנשי קשר')
        r['390 – בתוך המסך']=await pg.evaluate("()=>{const q=document.querySelector('.csearch').getBoundingClientRect();return q.left>=0&&q.right<=innerWidth}")
        r['בלי שגיאות 390']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T61 נכשל:',bad)
        res['T61 שדה "חפש איש קשר" פתוח תמיד: מסנן לפי שם וטלפון, ✕ ו-Esc מנקים (IMP-287, IMP-291)']= not bad
        await b.close()
