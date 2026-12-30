import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T43 (IMP-266): בכל לשונית סמל + שם, בלי מספר; כולן בשורה אחת ובלי גלילה במחשב; רוחב הכרטיס לפי הלשוניות (שניים בשורה במסך רחב); בטלפון – הלשונית הפתוחה נראית
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in [1100,1400,1920]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות'); await peek(pf)
            g=await pf.evaluate("()=>[...document.querySelectorAll('#view .twin li.item.cardrow .tstrip')].map(s=>[s.scrollWidth<=s.clientWidth+1,[...s.children].every(t=>{const x=t.textContent.replace('✕','').trim();return /[א-ת]{2}/.test(x)&&!/·\\s*\\d/.test(x)}),new Set([...s.children].map(t=>Math.round(t.getBoundingClientRect().top))).size<=2])")
            r[f'{w} שם בכל לשונית, בלי מספר']=bool(g) and all(x[1] for x in g)
            r[f'{w} כל הלשוניות נכנסות, בלי גלילה']=bool(g) and all(x[0] for x in g)
            r[f'{w} בלי שגיאות']=not ef
            await pf.close()
        pf,ef=await page(b,H,w=400); await tab(pf,'כל הפתוחות')
        i0=await pf.evaluate("()=>document.querySelector('#view li.item.cardrow').id"); await peek(pf,i0[5:])
        await pf.locator(f'#{i0} .ttab.ff').click(); await pf.wait_for_timeout(300)
        r['400 הלשונית הפתוחה (האחרונה) נראית']=await pf.evaluate("(id)=>{const s=document.querySelector('#'+id+' .tstrip'),a=s.querySelector('.ttab[aria-selected=true]'),sr=s.getBoundingClientRect(),ar=a.getBoundingClientRect();return ar.left>=sr.left-1&&ar.right<=sr.right+1}",i0)
        r['400 בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T43 נכשל:',bad)
        res['T43 לשוניות (בחלון הכרטיס, IMP-340): סמל + שם בלי מספר, כולן בשורה אחת במחשב, בטלפון הפתוחה נראית']= not bad
        await b.close()
