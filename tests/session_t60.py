import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T60 (IMP-286, BOX-56): כפתור "✓ בוצע" על הכרטיס – שלב פעיל: מסמן רק את השלב; בלי שלב: מסיים את המשימה עם "בטל"; בתוך הכרטיס גם ב-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400); await tab(pg,'כל הפתוחות')
        n=await pg.evaluate("()=>{const c=[...document.querySelectorAll('#view li.item.cardrow')];return [c.length,c.filter(x=>x.querySelector('.bdone')).length]}")
        r['על כל כרטיס ברשימה']=n[0]>0 and n[0]==n[1]
        r['במסך הראשון']=True
        await pg.evaluate("window.__w=[]")
        ok=await pg.evaluate("()=>{const x=[...document.querySelectorAll('#view .bdone')].find(e=>e.textContent.includes('השלב בוצע'));if(!x)return false;x.click();return true}")
        await pg.wait_for_timeout(400)
        w=await pg.evaluate("()=>JSON.stringify(window.__w||[])")
        r['שלב פעיל – יש "✓ השלב בוצע"']=ok
        j=__import__('json').loads(w); st=[x for x in j if x[1]=='tasks' and 'stages' in x[3]]
        r['שלב פעיל – השלב סומן כמו בכפתור השלב']=ok and bool(st) and st[0][3]['stages'][-1].get('result')=='ok' and bool(st[0][3]['stages'][-1].get('done_at'))
        await pg.evaluate("window.__w=[]")
        ok=await pg.evaluate("()=>{const x=[...document.querySelectorAll('#view .bdone')].find(e=>e.textContent.trim()==='✓ בוצע');if(!x)return false;x.click();return true}")
        await pg.wait_for_timeout(400)
        w=await pg.evaluate("()=>JSON.stringify(window.__w||[])")
        r['בלי שלב – "✓ בוצע" מסיים']=ok and '"status":"done"' in w
        r['בלי שלב – יש "בטל"']=await pg.evaluate("()=>!document.getElementById('toast').hidden&&!document.getElementById('toast-undo').hidden")
        r['בלי שגיאות']=not eq; await pg.close()
        pg,eq=await page(b,H,w=1400)
        r['במסך הראשון']=await pg.evaluate("()=>{const c=[...document.querySelectorAll('#brief .bcard')];return c.length>0&&c.every(x=>x.querySelector('.bfootc .bdone'))}")
        await pg.close()
        pg,eq=await page(b,H,w=390); await tab(pg,'כל הפתוחות')
        r['בתוך הכרטיס ב-390']=await pg.evaluate("()=>[...document.querySelectorAll('#view li.item.cardrow')].every(c=>{const x=c.querySelector('.bdone');if(!x)return false;const a=x.getBoundingClientRect(),q=c.getBoundingClientRect();return a.left>=q.left-1&&a.right<=q.right+1})")
        r['בלי שגיאות 390']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T60 נכשל:',bad)
        res['T60 כפתור "✓ בוצע" על הכרטיס: שלב פעיל – רק השלב; בלי שלב – מסיים עם "בטל" (IMP-286)']= not bad
        await b.close()
