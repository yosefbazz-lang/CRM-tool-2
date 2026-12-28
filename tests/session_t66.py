import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T66 (IMP-293): מזהה כפול – אין מזהה אחד לשני רכיבים שונים (מותר רק לאותו רכיב במקומות שונים: אותו שם, בתוספת "(...)" שונה), וכל רכיב עם המזהה שלו בדף
    async with async_playwright() as p:
        import re as _re
        from collections import defaultdict as _dd
        b=await p.chromium.launch(); r={}
        c=_re.search(r"const CIDS=\[(.*?)\n\];",H,_re.S); bl=_re.search(r"const BYLABEL=\[(.*?)\n\];",H,_re.S)
        d=_dd(set)
        if c:
            for m in _re.finditer(r"\['((?:[^'\\]|\\.)*)','([A-Z]+-\d+)','((?:[^'\\]|\\.)*)'",c.group(1)): d[m.group(2)].add(m.group(3))
        if bl:
            for m in _re.finditer(r"\['((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)','([A-Z]+-\d+)','((?:[^'\\]|\\.)*)'",bl.group(1)): d[m.group(3)].add(m.group(4))
        base=lambda x:_re.sub(r"\s*\([^()]*\)\s*$","",x).strip()
        dup={k:v for k,v in d.items() if len({base(x) for x in v})>1}
        if dup: print('T66 מזהה לשני רכיבים שונים:',dup)
        r['נמצאו מזהים']=len(d)>250
        r['אין מזהה כפול']=not dup
        pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר'); await csel(pg,'c1')
        r['CNT-55 לסימון "עבורו אני מטפל"']=await pg.evaluate("()=>{const e=document.querySelector('.ccard .ckind');return !!e&&e.dataset.cid==='CNT-55'}")
        r['CNT-38 לשורת החברה']=await pg.evaluate("()=>[...document.querySelectorAll('.ccard .csub')].every(e=>e.dataset.cid==='CNT-38')")
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T66 נכשל:',bad)
        res['T66 מזהה כפול: אין מזהה אחד לשני רכיבים שונים (IMP-293)']= not bad
        await b.close()
