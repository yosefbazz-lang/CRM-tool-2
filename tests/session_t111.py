import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T111 (IMP-345, שלב 4): חלון העריכה שומר רק את השדות ששינית; עדכון ממקור אחר (מדומה ב-__remote) בשדה אחר נשאר, ובאותו שדה – לא נשמר כלום והודעה.
    # "בטל" מחזיר רק את מה שהפעולה האחרונה שינתה, ושדה שהשתנה מאז ממקור אחר נשאר. 1400 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        UPD="()=>(window.__w||[]).filter(x=>x[0]==='update'&&x[1]==='tasks'&&x[2]==='t1').map(x=>x[3])"
        GET="(k)=>(window.__get('tasks','t1')||{})[k]"
        UPD4=UPD.replace("'t1'","'t4'"); GET4=GET.replace("'t1'","'t4'")
        for w in (1400,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            async def open_edit():
                await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
            async def set_text(v):
                await pg.fill('#edit-text',v)  # השדה בפוקוס, כמו כשמקלידים – ולכן עדכון מבחוץ לא מצייר את החלון מחדש
            # א. שינוי בנושא, ובינתיים עדכון ממקור אחר בפרטים הקבועים
            await open_edit()
            n0=len(await pg.evaluate(UPD)); await set_text('נושא חדש לבדיקה')
            await pg.evaluate("()=>window.__remote('tasks','t1',{details:'עודכן מהמייל'})"); await pg.wait_for_timeout(300)
            await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(500)
            u=await pg.evaluate(UPD)
            r[f'{w}: נשמר רק הנושא']= len(u)==n0+1 and list(u[-1].keys())==['text'] and u[-1]['text']=='נושא חדש לבדיקה'
            r[f'{w}: העדכון מהמייל נשאר']= await pg.evaluate(GET,'details')=='עודכן מהמייל'
            # ב. אותו שדה שונה גם ממקור אחר – לא נשמר כלום, והודעה
            await open_edit()
            n1=len(await pg.evaluate(UPD)); await set_text('נושא שלי')
            await pg.evaluate("()=>window.__remote('tasks','t1',{text:'נושא מהמייל'})"); await pg.wait_for_timeout(300)
            await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(400)
            r[f'{w}: התנגשות באותו שדה – לא נשמר']= len(await pg.evaluate(UPD))==n1 and await pg.evaluate(GET,'text')=='נושא מהמייל'
            r[f'{w}: התנגשות – הודעה גלויה']= await pg.evaluate("()=>[...document.querySelectorAll('.banner[role=alert]')].some(e=>!e.hidden&&e.textContent.includes('באותו שדה'))")
            await pg.focus('#edit-text'); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            # ג. "בטל" מחזיר רק את השינוי האחרון
            # משימה #5 (t4) בלי שלבים: "✓ בוצע" מסיים את כל המשימה
            await pg.evaluate("()=>document.querySelector('#view #task-t4 .bdone').click()"); await pg.wait_for_timeout(400)
            done=await pg.evaluate(GET4,'status')=='done'
            await pg.evaluate("()=>window.__remote('tasks','t4',{details:'עדכון אחרי בוצע'})"); await pg.wait_for_timeout(300)
            n2=len(await pg.evaluate(UPD4))
            await pg.click('#toast-undo'); await pg.wait_for_timeout(400)
            u=await pg.evaluate(UPD4); last=u[-1] if len(u)>n2 else {}
            r[f'{w}: "סיים משימה" נשמר']= done
            r[f'{w}: "בטל" החזיר את המשימה לפתוחות']= await pg.evaluate(GET4,'status')!='done' and last.get('status') not in (None,'done')
            r[f'{w}: "בטל" שמר רק את שדות הפעולה']= bool(last) and 'details' not in last and 'text' not in last
            r[f'{w}: "בטל" לא מחק את העדכון שאחרי']= await pg.evaluate(GET4,'details')=='עדכון אחרי בוצע'
            r[f'{w}: בלי שגיאות']= not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T111 נכשל:',bad)
        res['T111 שמירה רק של מה ששינית, ו"בטל" רק לשינוי האחרון (IMP-345)']= not bad
        await b.close()
