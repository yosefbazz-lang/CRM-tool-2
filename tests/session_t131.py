import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
    async def failshot(*a,**k): pass
    # T131 (בקשת היזם 22/12 01:19: "כל יומן השיפורים לא צריך להיות בכלי בשבילי כי אני לא קורא ולא מבין מה כתוב, התיעוד צריך להיות
    # במאגר/קוד"; תור הכלי ו2): אין בכלי מסך "יומן שיפורים" (WIN-7) ואין כפתור שפותח אותו (HDR-44). היומן עצמו נשאר בקוד (implog-src,
    # מתוך src/implog.md), כי T67 ו-T93 בודקות אותו והעתקת הקוד מסתירה בו שמות.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await pg.wait_for_timeout(400)
                v=await pg.evaluate("""()=>({btn:[...document.querySelectorAll('button')].some(x=>(x.textContent||'').includes('יומן שיפורים')),
                    win:!!document.getElementById('logwin')||[...document.querySelectorAll('h2')].some(x=>(x.textContent||'').includes('יומן שיפורים')),
                    src:/IMP-\\d+/.test((document.getElementById('implog-src')||{}).textContent||'')})""")
                r[f'{w}: אין כפתור "יומן שיפורים"']=not v['btn']
                r[f'{w}: אין מסך "יומן שיפורים"']=not v['win']
                r[f'{w}: היומן נשאר בקוד (implog-src)']=v['src']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T131 נכשל:',bad)
            res['T131 אין בכלי מסך "יומן שיפורים" ולא כפתור אליו; היומן נשאר בקוד (ו2)']= not bad
            await b.close()
    except Exception as e:
        print('T131 קרס:',str(e)[:400]); res['T131 אין בכלי מסך "יומן שיפורים" ולא כפתור אליו; היומן נשאר בקוד (ו2)']=False
    # T142 (ביקורת הקבלה של GPT על 284, סעיף 3א ממצא 2; תור הכלי ב5): שיוך איש קשר בכרטיס המשימה נשמר מיד. אם השמירה נכשלת – מופיעה הודעה,
    # והכרטיס חוזר למצב שנשמר באמת (איש הקשר לא נשאר משויך על המסך בלבד). כשהשמירה מצליחה – איש הקשר משויך גם באחסון.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for fail in (True,False):
                pg,eq=await page(b,H,w=1400)
                tid=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox');window.__remote('tasks',t.id,{contact_ids:null,vs_id:null});return t.id}")
                await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות'); await peek(pg,tid); await pg.wait_for_timeout(300)
                await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                if fail: await pg.evaluate("()=>{window.__failUpd=(n,id,d)=>n==='tasks'&&d&&'contact_ids' in d}")
                B='#view .twin .ctside:not(.ed)'
                ok=await has(pg,B+' .ct-add'); r[f'{fail}: יש "＋ הוסף" בריבוע אנשי הקשר']=ok
                if ok:
                    await pg.click(B+' .ct-add'); await pg.wait_for_timeout(200)
                    await pg.click(B+' .addpop button:has-text("שייך איש קשר קיים")'); await pg.wait_for_timeout(250)
                    await pg.keyboard.type('משה'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(900)
                    shown=await pg.evaluate("(s)=>[...document.querySelectorAll(s+' .ctlinked')].filter(e=>e.getClientRects().length).length",B)
                    st=await pg.evaluate("(i)=>(window.__get('tasks',i)||{}).contact_ids||[]",tid)
                    if fail:
                        r['כשל: מופיעה הודעה שהשינוי לא נשמר']=await pg.evaluate("()=>document.body.innerText.includes('לא נשמר')")
                        r[f'כשל: איש הקשר לא נשאר משויך על המסך ({shown})']=shown==0
                        r[f'כשל: באחסון אין שיוך ({st})']=not st
                    else:
                        r[f'הצלחה: איש הקשר משויך על המסך ({shown})']=shown==1
                        r[f'הצלחה: איש הקשר משויך באחסון ({st})']=st==['c2']
                r[f'{fail}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T142 נכשל:',bad)
            res['T142 שיוך איש קשר בכרטיס המשימה שנכשל בשמירה לא נשאר על המסך (ב5, GPT 284 3א-2)']= not bad
            await b.close()
    except Exception as e:
        print('T142 קרס:',str(e)[:400]); res['T142 שיוך איש קשר בכרטיס המשימה שנכשל בשמירה לא נשאר על המסך (ב5, GPT 284 3א-2)']=False
