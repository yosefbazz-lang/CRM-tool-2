import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T126 (בטיחות ב, חוות דעת 7910793509; עדיפות היזם 22/12: "שתי תקלות הבטיחות"): קישור במשימה עם כתובת מסוכנת
    # (javascript:, data:, vbscript:, גם באותיות מעורבות, עם רווח בהתחלה או עם טאב באמצע) לא נהיה קישור לחיץ – בשום מקום שמוצג בו קישור:
    # שורת הקישורים בכרטיס ברשימה, וריבוע "🔗 קישורים" בחלון המשימה. השם או הכתובת עדיין מוצגים כטקסט, כדי שלא ייעלם מידע.
    # קישורים רגילים (https, כתובת בלי סוג, mailto, tel) נשארים לחיצים. כתובת כזו יכולה להגיע מגיבוי, ממכשיר אחר או מנתונים ישנים,
    # כי ההוספה בטופס כבר מוסיפה https:// (normUrl, getLinks).
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            BAD=['javascript:alert(1)','JaVaScRiPt:alert(2)',' javascript:alert(3)','java\tscript:alert(4)','data:text/html,<b>x</b>','vbscript:msgbox(5)']
            GOOD=[('https://ok.example/a','https://ok.example/a'),('ok2.example/b','https://ok2.example/b'),('mailto:a@example.com','mailto:a@example.com'),('tel:+97250000000','tel:+97250000000')]
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                tid=await pg.evaluate("""([bad,good])=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.status!=='inbox')[0];
                  window.__remote('tasks',T.id,{links:[...bad.map((u,i)=>({title:'מסוכן '+i,url:u})),...good.map((g,i)=>({title:'רגיל '+i,url:g[0]}))]});return T.id}""",[BAD,GOOD])
                await pg.wait_for_timeout(500); await tab(pg,'כל הפתוחות')
                chk="""(good)=>{const A=[...document.querySelectorAll('a')];const hrefs=A.map(a=>a.getAttribute('href')).filter(h=>h!=null);
                  const bad=hrefs.filter(h=>/^(javascript|data|vbscript):/i.test(h.replace(/[\u0000-\u0020]/g,'')));
                  const shown=t=>[...document.querySelectorAll('.lnk,.lrow')].some(e=>(e.textContent||'').includes(t));
                  return {bad,okHref:good.filter(g=>hrefs.includes(g[1])).length,shownBad:[0,1,2,3,4,5].filter(i=>shown('מסוכן '+i)).length,
                          shownGood:[0,1,2,3].filter(i=>shown('רגיל '+i)).length}}"""
                await peek(pg,tid); await pg.wait_for_timeout(400)
                fl=pg.locator(C+' .foldbtn.fl')
                if await fl.count(): await fl.first.click(); await pg.wait_for_timeout(400)
                v=await pg.evaluate(chk,GOOD)
                r[f'{w}: בחלון המשימה, ריבוע הקישורים: אין קישור לחיץ מסוכן (נמצאו: {v["bad"] or "אין"})']=not v['bad']
                r[f'{w}: בחלון המשימה: ארבעת הקישורים הרגילים לחיצים, עם הכתובת הנכונה ({v["okHref"]}/4)']=v['okHref']==4
                r[f'{w}: בחלון המשימה: שמות כל ששת הקישורים המסוכנים עדיין מוצגים ({v["shownBad"]}/6)']=v['shownBad']==6
                if v['bad'] or v['okHref']<4: await failshot(pg,f'T126_win_{w}')
                await pg.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x');if(x)x.click()}"); await pg.wait_for_timeout(300)
                # שורת הקישורים בכרטיס ברשימה (06-task-card.js): בתצוגת כל הפתוחות
                await tab(pg,'כל הפתוחות'); await pg.wait_for_timeout(400)
                v2=await pg.evaluate(chk,GOOD)
                r[f'{w}: בכל מקום אחר בדף: אין קישור לחיץ מסוכן (נמצאו: {v2["bad"] or "אין"})']=not v2['bad']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T126 נכשל:',bad)
            res['T126 קישור עם כתובת מסוכנת (javascript:, data: ועוד) לא נהיה לחיץ, ושמו עדיין מוצג (בטיחות ב)']= not bad
            await b.close()
    except Exception as e:
        print('T126 קרס:',str(e)[:400]); res['T126 קישור עם כתובת מסוכנת (javascript:, data: ועוד) לא נהיה לחיץ, ושמו עדיין מוצג (בטיחות ב)']=False
