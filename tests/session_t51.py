import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T51 (IMP-276, TSK-59, I-040J.7): משימה אחת עם שדה פגום – במקומה כרטיס "לא הוצגה בגלל תקלה", ושאר המשימות מוצגות (במסך הראשון וברשימה)
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for bad in ["branches:5","notes:{}"]:
            HB=H.replace("T.push({id:'tin'","T.push({id:'tbad',num:30,text:'משימה שבורה',status:'open',created:D(-1),due:D(0),"+bad+"});T.push({id:'tin'",1)
            pf,ef=await page(b,HB,w=1800)
            v=await pf.evaluate("()=>({cards:document.querySelectorAll('#brief .bcard').length,fail:[...document.querySelectorAll('#brief .failitem')].map(x=>x.textContent)})")
            r[f'{bad}: המסך הראשון מוצג']=v['cards']>=5
            if bad=='branches:5': r[f'{bad}: כרטיס תקלה במסך הראשון']=len(v['fail'])==1 and '#30' in v['fail'][0]  # notes:{} לא מפיל את המסך הראשון
            await tab(pf,'כל הפתוחות')
            v=await pf.evaluate("()=>({items:document.querySelectorAll('#view li.item').length,fail:[...document.querySelectorAll('#view .failitem')].map(x=>x.textContent)})")
            r[f'{bad}: הרשימה מוצגת']=v['items']>=12
            r[f'{bad}: כרטיס תקלה ברשימה']=len(v['fail'])==1 and '#30' in v['fail'][0]
            r[f'{bad}: השגיאה נרשמת']=len(ef)>0
            await pf.close()
        pf,ef=await page(b,H,w=1800); r['בלי משימה פגומה – אין כרטיס תקלה']=await pf.evaluate("()=>!document.querySelector('.failitem')") and not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T51 נכשל:',bad)
        res['T51 משימה פגומה: כרטיס "לא הוצגה בגלל תקלה", ושאר המסך מוצג (IMP-276)']= not bad
        await b.close()
