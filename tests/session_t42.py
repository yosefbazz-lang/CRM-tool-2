import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T42 (IMP-265, Issue #15): לשוניות כמו בדפדפן – השורה מתחת לכותרת, אזור התוכן בגובה קבוע, "📌 הצעד הבא" מחזיר את גוף הכרטיס
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in [1100,420]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            i0=await pf.evaluate("()=>document.querySelector('#view li.item.cardrow').id"); await peek(pf,i0[5:])
            geo="(id)=>{const q=s=>document.querySelector('#'+id+' '+s);const th=q('.thead'),st=q('.tstrip'),a=q('.tarea');if(!th||!st||!a)return null;return {ok:th.getBoundingClientRect().bottom<=st.getBoundingClientRect().top+1&&st.getBoundingClientRect().bottom<=a.getBoundingClientRect().top+3,h:Math.round(a.getBoundingClientRect().height),nx:!!a.querySelector('.bnext')}}"
            g0=await pf.evaluate(geo,i0); r[f'{w} השורה מתחת לכותרת, התוכן מתחתיה']=bool(g0) and g0['ok'] and g0['nx']
            for c in ['fa','fc','fl','fr','ff']:
                await pf.locator(f'#{i0} .ttab.{c}').click(); await pf.wait_for_timeout(300)
                g=await pf.evaluate(geo,i0); r[f'{w} {c} בלי גלילה פנימית, בלי "הצעד הבא"']=bool(g) and bool(g0) and not g['nx'] and await pf.evaluate("(id)=>{const a=document.querySelector('#'+id+' .tarea');return a.scrollHeight<=a.clientHeight+1&&a.scrollWidth<=a.clientWidth+1}",i0)  # IMP-348: גובה לפי התוכן, בלי מסגרת בתוך מסגרת
            await pf.locator(f'#{i0} .ttab.fn').click(); await pf.wait_for_timeout(300)
            g=await pf.evaluate(geo,i0); r[f'{w} "הצעד הבא" מחזיר']=bool(g) and g['nx'] and await pf.evaluate("(id)=>document.querySelectorAll('#'+id+' .ttab[aria-selected=true]').length===1&&document.querySelector('#'+id+' .ttab.fn').getAttribute('aria-selected')==='true'",i0)
            r[f'{w} בלי חריגה מהכרטיס']=await pf.evaluate("(id)=>{const li=document.getElementById(id),c=li.getBoundingClientRect(),r=li.querySelector('.tstrip').getBoundingClientRect();return r.right<=c.right+2&&r.left>=c.left-2}",i0)  # IMP-266: שורת הלשוניות בתוך הכרטיס (בטלפון – גלילה בתוכה)
            r[f'{w} בלי שגיאות']=not ef
            await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T42 נכשל:',bad)
        res['T42 לשוניות כמו בדפדפן: מתחת לכותרת, אזור תוכן בגובה לפי התוכן בלי גלילה פנימית (IMP-348), "📌 הצעד הבא" מחזיר (טלפון ומחשב)']= not bad
        await b.close()
