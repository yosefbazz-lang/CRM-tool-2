import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T47 (IMP-272, TAB-12, Issue #4; שונה ב-IMP-358): שורת הלשוניות – בכל רוחב כל הלשוניות גלויות במלואן, בלי גלילה הצידה ובלי דהייה בקצה.
    # קודם (IMP-272): במסך צר הלשוניות נגללו הצידה עם דהייה בקצה השמאלי. היזם 16/12/2026 (צילום ברוחב של מחשב צר): הלשונית הראשונה נחתכה
    # ("ה מחכה לך") ופס הגלילה נראה. עכשיו מה שלא נכנס בשורה אחת יורד לשורה נוספת. הבדיקה המלאה בששת הרוחבים – T119.
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="()=>{const n=document.getElementById('tabs'),s=getComputedStyle(n),q=n.getBoundingClientRect();return {m:(s.maskImage||s.webkitMaskImage||'none'),sc:n.scrollWidth>n.clientWidth+1,out:[...n.querySelectorAll('.tab')].filter(t=>{const r=t.getBoundingClientRect();return r.left<q.left-1||r.right>q.right+1}).length}}"
        for w in [400,600,1400]:
            pf,ef=await page(b,H,w=w); await pf.wait_for_timeout(300); v=await pf.evaluate(Q)
            r[f'בלי דהייה {w}']=v['m']=='none'
            r[f'בלי גלילה הצידה {w}']=not v['sc']
            r[f'כל הלשוניות בתוך השורה {w}']=v['out']==0
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T47 נכשל:',bad)
        res['T47 שורת הלשוניות: כל הלשוניות גלויות, בלי גלילה הצידה ובלי דהייה (IMP-272, שונה ב-IMP-358)']= not bad
        await b.close()
