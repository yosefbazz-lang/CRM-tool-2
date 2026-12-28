import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T110 (IMP-344, גרסאות קודמות של משימה): לפני שמירה נשמרת גרסה (אוסף versions, בלי קבצים), שמירה שנייה בתוך 5 דקות לא מוסיפה גרסה,
    # החלון מראה את ההבדל, "החזר לגרסה הזו" מחזיר את השדה ושומר את המצב שלפני ההחזרה כגרסה חדשה, ו"בטל" זמין.
    # שדה שנראה כמו סיסמה לא נשמר בגרסה (רק שמו, ב-hid), ובהחזרה נשאר כמו עכשיו. 1400 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1400,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
            async def edit_details(txt):
                await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
                await pg.evaluate("(v)=>{const e=document.querySelector('#edit-details');e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}",txt)
                await pg.locator('.twin .ebar .btn.primary').click(); await pg.wait_for_timeout(500)
            VW="()=>(window.__w||[]).filter(x=>x[1]==='versions'&&x[2]==='t1').map(x=>x[3].list)"
            await edit_details('פרט בדיקה 1'); v1=await pg.evaluate(VW)
            r[f'{w}: גרסה נשמרה לפני השינוי, בלי פרט חדש ובלי קבצים']= len(v1)==1 and len(v1[0])==1 and v1[0][0]['data'].get('text')=='להזמין תיקון מזגן' and 'details' not in v1[0][0]['data'] and 'files' not in v1[0][0]['data']
            await edit_details('פרט בדיקה 2'); v2=await pg.evaluate(VW)
            r[f'{w}: שמירה שנייה בתוך 5 דקות – בלי גרסה נוספת']= len(v2)==1
            await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
            r[f'{w}: כפתור "גרסאות קודמות" גלוי בחלון העריכה']= await pg.locator('.twin .ebar .verbtn').is_visible()
            r[f'{w}: שורת השמירה לא חורגת מהחלון']= await pg.evaluate("()=>{const b=document.querySelector('.twin .ebar');const q=b.getBoundingClientRect();return [...b.children].every(c=>{const x=c.getBoundingClientRect();return x.left>=q.left-1&&x.right<=q.right+1})}")
            await pg.locator('.twin .ebar .verbtn').click(); await pg.wait_for_timeout(400)
            r[f'{w}: החלון נפתח עם גרסה אחת']= await pg.locator('#verwin .verrow').count()==1
            await pg.locator('#verwin .verrow').first.click(); await pg.wait_for_timeout(200)
            txt=await pg.locator('#verwin .verbody').inner_text()
            r[f'{w}: ההשוואה מראה את "פרטים קבועים"']= 'פרטים קבועים' in txt and 'פרט בדיקה 2' in txt
            await pg.locator('#verwin .vergo').click(); await pg.wait_for_timeout(600)
            last=await pg.evaluate("()=>(window.__w||[]).filter(x=>x[1]==='tasks'&&x[2]==='t1').pop()[3]")
            r[f'{w}: ההחזרה מחקה את הפרט החדש']= 'details' in last and last['details'] is None
            v3=await pg.evaluate(VW)
            r[f'{w}: המצב שלפני ההחזרה נשמר כגרסה']= len(v3)==2 and v3[-1][0]['data'].get('details')=='פרט בדיקה 2'
            r[f'{w}: "בטל" זמין אחרי ההחזרה']= await pg.locator('#toast-undo').is_visible()
            r[f'{w}: אין חלון גרסאות פתוח']= await pg.locator('#verwin').count()==0
            # סיסמה (היזם: "להוסיף" 14/12): שדה שנראה כמו סיסמה לא נשמר בגרסה, ובהחזרה נשאר כמו עכשיו
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            await edit_details('הסיסמה: Abc12345x')
            async def open_top():
                await edit(pg,'#view #task-t1',0); await pg.wait_for_timeout(500)
                await pg.locator('.twin .ebar .verbtn').click(); await pg.wait_for_timeout(400)
                await pg.locator('#verwin .verrow').first.click(); await pg.wait_for_timeout(200)
            await open_top(); await pg.locator('#verwin .vergo').click(); await pg.wait_for_timeout(600)
            v4=await pg.evaluate(VW); top=v4[-1][0]['data']
            r[f'{w}: סיסמה לא נשמרה בגרסה']= top.get('hid')==['details'] and 'details' not in top and 'Abc12345x' not in json.dumps(v4,ensure_ascii=False)
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            await open_top(); txt=await pg.locator('#verwin .verbody').inner_text()
            r[f'{w}: בגרסה כתוב שהשדה לא נשמר, ואין מה להחזיר']= 'נראה כמו סיסמה' in txt and await pg.locator('#verwin .vergo').count()==0
            await pg.locator('#verwin .verx').click(); await pg.wait_for_timeout(200)
            r[f'{w}: בלי שגיאות']= not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T110 נכשל:',bad)
        res['T110 גרסאות קודמות של משימה: נשמרת לפני שינוי, נראית בחלון, וחוזרת (IMP-344)']= not bad
