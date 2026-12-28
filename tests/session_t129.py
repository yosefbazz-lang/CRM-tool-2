import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
    # T129 (דוח הקבלה של 286, תקלה 2, #14 7929227019; תור הכלי ב2): כשאותו שדה השתנה גם ברקע ו"שמור" לא שומר,
    # ההודעה שמסבירה את זה נראית על המסך: בתוך החלון הנראה, ולא מתחת לקצה (קודם: כ-1,950 פיקסלים מלמעלה בטלפון, והמסך לא גלל אליה).
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            BLUR="()=>{const a=document.activeElement;if(a&&a.blur)a.blur();return document.activeElement===document.body}"
            VIS="""()=>{const e=[...document.querySelectorAll('.banner[role=alert]')].find(x=>!x.hidden&&(x.textContent||'').includes('באותו שדה'));
              if(!e) return {found:false};const r=e.getBoundingClientRect();const cx=r.left+r.width/2, cy=r.top+Math.min(r.height/2,20);
              const top=document.elementFromPoint(cx,cy);return {found:true,top:Math.round(r.top),bottom:Math.round(r.bottom),h:innerHeight,inView:r.top>=0&&r.top<innerHeight-10,
                notCovered:!!top&&(top===e||e.contains(top))}}"""
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
                ok=await has(pg,'#edit-text'); r[f'{w}: חלון העריכה נפתח (תנאי הבדיקה)']=ok
                if ok:
                    await pg.fill('#edit-text','נושא שלי'); await pg.evaluate(BLUR)
                    await pg.evaluate("()=>window.__remote('tasks','t1',{text:'נושא שהגיע מהמייל'})"); await pg.wait_for_timeout(400)
                    await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(700)
                    v=await pg.evaluate(VIS)
                    r[f'{w}: ההודעה "באותו שדה" קיימת']=v['found']
                    if v['found']:
                        r[f'{w}: ההודעה בתוך המסך (למעלה ב-{v["top"]}, גובה המסך {v["h"]})']=v['inView']
                        r[f'{w}: ההודעה לא מוסתרת מאחורי רכיב אחר']=v['notCovered']
                        if not (v['inView'] and v['notCovered']): await failshot(pg,f'T129_{w}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T129 נכשל:',bad)
            res['T129 ההודעה על עדכון באותו שדה נראית על המסך אחרי "שמור" (ב2)']= not bad
            await b.close()
    except Exception as e:
        print('T129 קרס:',str(e)[:400]); res['T129 ההודעה על עדכון באותו שדה נראית על המסך אחרי "שמור" (ב2)']=False
