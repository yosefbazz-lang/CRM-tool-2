import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T36 (Issue #14): "מול מי" – שדה אחד, בחירה אחת, נשמר ב"שמור"; "מול ... · עבור ..." בכחול מעל הכותרת בכרטיס ובמסך הראשון; ✕ מנקה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1400,420):
            pf,ef=await page(b,H,w=w); await tab(pf,'כל הפתוחות')
            r[f'{w} עבור בלי מול']=await pf.evaluate("()=>{const li=document.querySelector('#view li.item.cardrow'),c=li&&li.querySelector('.thead .txt'),v=li&&li.querySelector('.tvs');const s=c?c.textContent+(v?' · '+v.textContent.replace('🏢 ',''):''):'';return !!c&&/ · עבור /.test(s)&&!/מול /.test(s)}")  # ה2: באריח "מול/עבור" בשורה נפרדת (.tvs)
            await edit(pf,'#view li.item.cardrow',0); await pf.wait_for_timeout(400)
            r[f'{w} השדה אחרי הנושא']=await pf.evaluate("()=>{const v=document.querySelector('.twin .vsrow'),f=document.querySelector('.twin .forpick');return !!v&&!!f&&(v.compareDocumentPosition(f)&4)>0&&v.querySelector('.fdd-v').textContent==='לא נבחר'}")
            await pf.click('.twin .vspick .fdd-btn'); await pf.wait_for_timeout(150)
            await pf.keyboard.type('גזבר'); await pf.wait_for_timeout(150)
            n=await pf.evaluate("()=>[...document.querySelectorAll('.twin .vspick .fdd-o')].map(o=>o.textContent)")
            r[f'{w} חיפוש']=n==['גזברות העירייה']
            await pf.click('.twin .vspick .fdd-o:has-text("גזברות")'); await pf.wait_for_timeout(150)
            r[f'{w} נבחר ונסגר']=await pf.evaluate("()=>!document.querySelector('.twin .vspick.open')&&document.querySelector('.twin .vspick .fdd-v').textContent==='גזברות העירייה'&&!!document.querySelector('.twin')")
            await pf.click('.twin .vspick .fdd-btn'); await pf.wait_for_timeout(100); await pf.keyboard.press('Escape'); await pf.wait_for_timeout(150)
            r[f'{w} Escape סוגר רק את הרשימה']=await pf.evaluate("()=>!document.querySelector('.twin .vspick.open')&&!!document.querySelector('.twin')")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} בכרטיס']=await pf.evaluate("()=>{const c=[...document.querySelectorAll('#view li.item.cardrow')].map(li=>{const t=li.querySelector('.thead .txt'),v=li.querySelector('.tvs');return {t,s:(t?t.textContent:'')+(v?' · '+v.textContent.replace('🏢 ',''):'')}}).filter(o=>o.t&&o.s.includes(' · מול '));return c.length===1&&c[0].s.includes(' · מול גזברות העירייה · עבור ')&&getComputedStyle(c[0].t).fontWeight>=600}")  # ה2: באריח "מול מי" בשורה נפרדת (.tvs)
            r[f'{w} בלי חריגה']=await pf.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1")
            await tab(pf,'מה מחכה לך')
            r[f'{w} במסך הראשון']=await pf.evaluate("()=>[...document.querySelectorAll('#brief .bttl')].some(c=>c.textContent.includes(' · מול גזברות העירייה'))")
            await tab(pf,'כל הפתוחות')
            await edit(pf,'#view li.item.cardrow:has-text("מול גזברות")',0); await pf.wait_for_timeout(400)
            await pf.click('.twin .vspick .fdd-x'); await pf.wait_for_timeout(150)
            r[f'{w} ✕ מנקה']=await pf.evaluate("()=>document.querySelector('.twin .vspick .fdd-v').textContent==='לא נבחר'&&!document.querySelector('.twin .vspick .fdd-x')")
            await pf.click('.twin .ebar button:has-text("שמור")'); await pf.wait_for_timeout(400)
            r[f'{w} נוקה בכרטיס']=await pf.evaluate("()=>![...document.querySelectorAll('#view li.item.cardrow .thead .txt, #view li.item.cardrow .tvs')].some(c=>c.textContent.includes('מול '))")
            r[f'{w} בלי שגיאות']=not ef
        bad=[k for k,v in r.items() if not v]
        if bad: print('T36 נכשל:',bad)
        res['T36 "מול מי": שדה עם רשימה נפתחת, בחירה אחת, חיפוש, Escape, ✕; נשמר ב"שמור" ומופיע בכותרת "נושא · מול ... · עבור ..." בכרטיס ובמסך הראשון (IMP-268; טלפון ומחשב)']= not bad
        await b.close()
