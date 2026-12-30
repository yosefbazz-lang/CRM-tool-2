import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T49 (IMP-274, TSK-57, LOV-003 ממצא 2): בכרטיס המשימה – כל הלשוניות הסגורות באותו צבע שקט; הלשונית הפתוחה בצבע אחר (שלה)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        Q="""()=>{const li=document.querySelector('#view .twin li.item.cardrow');if(!li)return null;const c=[...li.querySelectorAll('.ttab:not([aria-selected="true"])')].map(t=>{const s=getComputedStyle(t);return s.color+'|'+s.borderTopColor+'|'+s.backgroundColor});const o=li.querySelector('.ttab[aria-selected="true"]');return {n:c.length,u:new Set(c).size,cls:o.className,oc:getComputedStyle(o).color,closed:(c[0]||'').split('|')[0]}}"""
        for w in [1800,400]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            await peek(pf); await pf.click(C+' .ttab.fc'); await pf.wait_for_timeout(300); v=await pf.evaluate(Q)
            r[f'יש כרטיס {w}']=bool(v)
            if v:
                r[f'הסגורות באותו מראה {w}']=v['n']>=4 and v['u']==1
                r[f'הפתוחה בצבע אחר {w}']=('fc' in v['cls']) and v['oc']!=v['closed']
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T49 נכשל:',bad)
        res['T49 כרטיס המשימה: הלשוניות הסגורות שקטות ואחידות, רק הפתוחה בצבע שלה (IMP-274)']= not bad
        await b.close()
