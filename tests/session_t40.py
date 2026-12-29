import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T40 (Issue #15): ריבוע צף – מה שנפתח מכפתור לא דוחף כלום (בכרטיס ובחלון), והלשונית באותו צבע כמו הריבוע וצמודה אליו
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in [1100,420]:
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            ids=await pf.evaluate("()=>[...document.querySelectorAll('#view li.item.cardrow')].slice(0,3).map(e=>e.id)")
            pos="(ids)=>ids.map(i=>{const e=document.getElementById(i).getBoundingClientRect();return [Math.round(e.top+scrollY),Math.round(e.height)]})"
            await peek(pf,ids[0][5:]); L3=[ids[0]+'-bg']+ids[1:]  # IMP-340: הלשוניות בחלון; האריחים ברשימה לא זזים
            p0=await pf.evaluate(pos,L3); y0=await pf.evaluate("()=>scrollY")
            for c in ['ff','fa','fc']:
                await pf.locator(f'#{ids[0]} .foldbtn.{c}').click(); await pf.wait_for_timeout(350)
                await pf.evaluate("(y)=>scrollTo(0,y)",y0); await pf.wait_for_timeout(50)
                r[f'{w} {c} שום כרטיס לא זז ולא גדל']=await pf.evaluate(pos,L3)==p0
                g=await pf.evaluate("(id)=>{const t=document.querySelector('#'+id+' .tstrip>.ttab[aria-selected=true]'),a=document.querySelector('#'+id+' .tarea');if(!t||!a)return null;const st=getComputedStyle(t);return {gap:a.getBoundingClientRect().top-t.getBoundingClientRect().bottom,bw:st.borderTopWidth,bg:st.backgroundColor}}",ids[0])
                # COORD-005 (PR178): הלשונית הפתוחה אינה מחוברת לתוכן – מרווח, בלי מסגרת, ועם רקע צבעוני
                r[f'{w} {c} הלשונית הפתוחה נפרדת מהתוכן וברקע צבעוני']=bool(g) and g['gap']>=4 and g['bw']=='0px' and g['bg']!='rgba(0, 0, 0, 0)'
            await pf.locator(f'#{ids[0]} .ttab.fn').click(); await pf.wait_for_timeout(300)
            await edit(pf,f'#{ids[0]}',0); await pf.wait_for_timeout(400)
            nx="()=>{const n=document.querySelector('.twin #edit-text');return n?Math.round(n.getBoundingClientRect().top):null}"
            a=await pf.evaluate(nx)
            await pf.locator('.twin .efold .foldbtn.ff').click(); await pf.wait_for_timeout(350)
            # IMP-348 (בדיקת התצוגה 14/12): החלונית בחלון המשימה בתוך הזרימה, מתחת לכפתורים, ולא מכסה שום שדה (במקום IMP-263 "צף")
            r[f'{w} חלון: החלונית לא מכסה שדות']=a is not None and await pf.evaluate("""()=>{const bx=document.querySelector('.twin .efold>.cbox');if(!bx||getComputedStyle(bx).position!=='static')return false;const R=bx.getBoundingClientRect();return [...document.querySelectorAll('.twin .editor input,.twin .editor textarea,.twin .editor select')].filter(f=>!bx.contains(f)&&f.offsetParent).every(f=>{const q=f.getBoundingClientRect();return q.bottom<=R.top+1||q.top>=R.bottom-1||q.right<=R.left||q.left>=R.right})}""")
            r[f'{w} בלי שגיאות']=not ef
            await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T40 נכשל:',bad)
        res['T40 מה שנפתח (קבצים, פעולות, אנשי קשר) לא מזיז כרטיסים ברשימה; בחלון המשימה החלונית לא מכסה שדות (IMP-348); בכרטיס – הלשונית הפתוחה נפרדת מהתוכן וברקע צבעוני (COORD-005, במקום IMP-265) (טלפון ומחשב)']= not bad
        await b.close()
