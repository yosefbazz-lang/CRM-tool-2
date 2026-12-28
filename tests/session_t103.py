import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T103 (IMP-336): טלפון – שורת העדכון האחרון בכרטיס המשימה עד שתי שורות (לא נחתכת בשורה אחת); במחשב שורה אחת
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (390,1800):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            # 291: באריח אין יותר שורת עדכון אחרון; הכלל נבדק בחלון המשימה, שם השורה מופיעה
            tid=await pg.evaluate("()=>{const L=[...document.querySelectorAll('#view section.group li.item.cardrow.tile')].map(e=>e.id.slice(5));const t=window.__all('tasks').find(x=>L.includes(x.id)&&String(x.notes||'').trim());return t?t.id:null}")
            if tid: await peek(pg,tid)
            v=await pg.evaluate("()=>{const e=document.querySelector('#view .twin li.item.cardrow .blastl');if(!e)return null;const s=getComputedStyle(e);return {ws:s.whiteSpace,lc:s.webkitLineClamp||s.getPropertyValue('-webkit-line-clamp'),sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}}")
            if w==390:
                r['390: עד שתי שורות']=bool(v) and v['ws']=='normal' and str(v['lc'])=='2'
                r['390: בלי גלילה הצידה']=bool(v) and v['sw']<=v['cw']
            else:
                r['1800: שורה אחת כמו קודם']=bool(v) and v['ws']=='nowrap'
            r[f'{w}: בלי שגיאות']=not eq
            if not all(r.values()): print('T103',w,v)
            await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T103 נכשל:',bad)
        res['T103 טלפון: שורת העדכון בכרטיס המשימה עד שתי שורות (IMP-336)']= not bad
        await b.close()
