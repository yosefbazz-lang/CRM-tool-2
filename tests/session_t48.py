import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T48 (IMP-273, BOX-52, LOV-003 ממצא 1): בכרטיס המשימה – קו דק (1px) ובהיר סביב תוכן הלשונית ועל הלשונית הפתוחה; הלשונית הפתוחה עדיין מחוברת לתוכן
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="""()=>{const li=document.querySelector('#view .twin li.item.cardrow');if(!li)return null;const a=li.querySelector('.tarea'),t=li.querySelector('.ttab[aria-selected="true"]');const sa=getComputedStyle(a),st=getComputedStyle(t);const al=c=>{let m=c.match(/\\/\\s*([\\d.]+)\\s*\\)/);if(m)return parseFloat(m[1]);m=c.match(/rgba\\([^,]+,[^,]+,[^,]+,\\s*([\\d.]+)/);return m?parseFloat(m[1]):1};return {aw:sa.borderTopWidth,tw:st.borderTopWidth,ac:al(sa.borderTopColor),tc:al(st.borderTopColor),gap:a.getBoundingClientRect().top-t.getBoundingClientRect().bottom}}"""
        for w in [1800,400]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות'); await peek(pf); v=await pf.evaluate(Q)
            r[f'יש כרטיס {w}']=bool(v)
            if v:
                r[f'קו דק סביב התוכן {w}']=v['aw']=='1px'
                r[f'קו דק על הלשונית הפתוחה {w}']=v['tw']=='1px'
                r[f'קו בהיר {w}']=v['ac']<0.6 and v['tc']<0.6
                r[f'הלשונית מחוברת לתוכן {w}']=v['gap']<=0
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T48 נכשל:',bad)
        res['T48 כרטיס המשימה: קו דק ובהיר סביב תוכן הלשונית ועל הלשונית הפתוחה, והיא מחוברת לתוכן (IMP-273)']= not bad
        await b.close()
