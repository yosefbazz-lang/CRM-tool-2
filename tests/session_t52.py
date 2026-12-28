import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T52 (IMP-277, BOX-53, BOX-54, LOV-003 ממצא 9): קו דק מעל "פתיחה ←", מקצה לקצה של הכרטיס – במסך הראשון וברשימה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="""(a)=>{const c=document.querySelector(a[0]),f=c&&c.querySelector(a[1]);if(!f)return null;const s=getComputedStyle(f),cr=c.getBoundingClientRect(),fr=f.getBoundingClientRect(),cs=getComputedStyle(c);return {w:s.borderTopWidth,st:s.borderTopStyle,l:Math.abs(fr.left-(cr.left+parseFloat(cs.borderLeftWidth))),rr:Math.abs((cr.right-parseFloat(cs.borderRightWidth))-fr.right),pt:parseFloat(s.paddingTop)}}"""
        for w in [1800,400]:
            pf,ef=await page(b,H,w=w)
            for nm,sel in [('מסך ראשון',['#brief .bcard','.bfootc'])]:
                v=await pf.evaluate(Q,sel); r[f'{nm} {w} יש']=bool(v)
                if v: r[f'{nm} {w} קו דק לכל הרוחב']=v['w']=='1px' and v['st']=='solid' and v['l']<1.5 and v['rr']<1.5 and v['pt']>=6
            await tab(pf,'כל הפתוחות')
            v=await pf.evaluate(Q,['#view li.item.cardrow','.cfoot']); r[f'רשימה {w} יש']=bool(v)
            if v: r[f'רשימה {w} קו דק לכל הרוחב']=v['w']=='1px' and v['st']=='solid' and v['l']<1.5 and v['rr']<1.5 and v['pt']>=6
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T52 נכשל:',bad)
        res['T52 קו דק לכל רוחב הכרטיס מעל "פתיחה ←", במסך הראשון וברשימה (IMP-277)']= not bad
        await b.close()
