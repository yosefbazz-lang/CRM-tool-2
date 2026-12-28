import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T70 (IMP-297, בדיקה 5): שדות קריאים – במסך רחב (1800) טופס איש קשר לא רחב מ-780 ואף שדה בו לא רחב מ-780; שם כל שדה בתוך השדה (תווית צפה) ולא חורג ממנו, גם ב-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        IN="()=>[...document.querySelectorAll('.cform label[for]')].filter(l=>l.offsetParent).map(l=>{const f=document.getElementById(l.htmlFor);if(!f)return l.htmlFor+': אין שדה';const a=l.getBoundingClientRect(),q=f.getBoundingClientRect();return (a.top>=q.top-1&&a.bottom<=q.bottom+1&&a.left>=q.left-1&&a.right<=q.right+1)?'':l.htmlFor}).filter(Boolean)"
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר')
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await csel(pg,'c2'); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
            if w==1800:
                wd=await pg.evaluate("()=>[Math.round(document.querySelector('.cform').getBoundingClientRect().width),Math.max(...[...document.querySelectorAll('.cform input,.cform select,.cform textarea')].filter(x=>x.offsetParent).map(x=>x.getBoundingClientRect().width))]")
                r['1800: הטופס עד 780']=wd[0]<=782
                r['1800: אף שדה לא רחב מ-780']=wd[1]<=780
                if not (wd[0]<=782 and wd[1]<=780): print('T70 רוחב (טופס, שדה):',wd)
            out=await pg.evaluate(IN)
            if out: print('T70 שם שדה מחוץ לשדה ('+str(w)+'):',out)
            r[f'{w}: כל שם בתוך השדה שלו']=not out
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=1800); await tab(pg,'אנשי קשר'); await cnew(pg); await pg.wait_for_timeout(300)
        r['1800: גם טופס איש קשר חדש']=await pg.evaluate("()=>document.querySelector('.cform').getBoundingClientRect().width<=782")
        await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T70 נכשל:',bad)
        res['T70 שדות קריאים: טופס איש קשר עד 780, שם השדה בתוכו (IMP-297)']= not bad
        await b.close()
