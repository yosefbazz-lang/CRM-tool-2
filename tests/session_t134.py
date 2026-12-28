import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T134 (תור הכלי ד1; נכתבה כ-T126 בענף הישן fixmode-missing-id, מספר חדש כי T126 תפוס; היזם 20/12/2026: "כאשר אני לוחץ על [b8cjex56pd3ctop2dqea] undefined – בשורה של משימה 30. אין לזה מזהה - איך הבדיקה לא תפסה את זה"):
    # כל רכיב שמסומן למצב תיקון (data-cid) – המזהה בתבנית של הכלי (אותיות-מספר) ויש לו שם. קודם השם של איש קשר בריבוע אנשי הקשר
    # השתמש ב-data-cid לשמירת מזהה איש הקשר, ולכן במצב תיקון הוצג מזהה איש הקשר ו-undefined. נבדק בכרטיס המשימה, בחלון העריכה, באנשי קשר ובבית.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            BAD="()=>[...document.querySelectorAll('[data-cid]')].filter(e=>!/^[A-Z]{2,5}-\\d+$/.test(e.dataset.cid||'')||!e.dataset.cname||e.dataset.cname==='undefined').map(e=>(e.dataset.cid||'')+' '+(e.className||e.tagName)).slice(0,6)"
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                tid=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox');window.__remote('tasks',t.id,{contact_ids:['c1']});return t.id}")
                await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות'); await peek(pg,tid); await pg.wait_for_timeout(300)
                await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                n=await pg.locator('.ctside:not(.ed) .ctlinked .lnbtn').count()
                r[f'{w}: שם איש הקשר מופיע בריבוע אנשי הקשר של המשימה']=n>0
                if n: await pg.locator('.ctside:not(.ed) .ctlinked .lnbtn').first.click(timeout=5000); await pg.wait_for_timeout(300)
                v=await pg.evaluate(BAD); r[f'{w}: כרטיס המשימה – רכיבים בלי מזהה תקין: {v or "אין"}']=not v
                # הבודק העצמאי (#14, דוח #54): הלחיצה על השם באמת פותחת את הפרטים, ו-✏️ באמת פותח את הטופס – בלחיצת עכבר, כדי לתפוס גם כפתור מכוסה
                r[f'{w}: כרטיס המשימה – לחיצה על השם פתחה את הפרטים']=await pg.evaluate("()=>[...document.querySelectorAll('.ctside:not(.ed) .ced .ccard')].some(e=>e.getClientRects().length)")
                if await pg.locator('.ctside:not(.ed) .ctlinked .led').count(): await pg.locator('.ctside:not(.ed) .ctlinked .led').first.click(timeout=5000); await pg.wait_for_timeout(300)
                r[f'{w}: כרטיס המשימה – ✏️ פתח את טופס העריכה']=await pg.evaluate("()=>[...document.querySelectorAll('.ctside:not(.ed) .ced .cform')].some(e=>e.getClientRects().length)")
                if v: await failshot(pg,f'T134_card_{w}')
                await pg.close(); pg,eq2=await page(b,H,w=w); eq=eq or eq2  # חלון העריכה נפתח בדף חדש, בכפתור "פתיחה" (.bopen)
                await pg.evaluate("(i)=>window.__remote('tasks',i,{contact_ids:['c1']})",tid); await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות')
                await edit(pg,f'#task-{tid}',0); await pg.wait_for_timeout(500)
                await pg.evaluate("()=>{const f=document.querySelector('.twin .efold .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                r[f'{w}: חלון העריכה נפתח, עם שם איש הקשר']=await pg.locator('.twin #edit-text').count()==1 and await pg.locator('.ctside.ed .ctlinked .lnbtn').count()>0
                if await pg.locator('.ctside.ed .ctlinked .lnbtn').count(): await pg.locator('.ctside.ed .ctlinked .lnbtn').first.click(timeout=5000); await pg.wait_for_timeout(300)
                r[f'{w}: חלון העריכה – לחיצה על השם פתחה את הפרטים']=await pg.evaluate("()=>[...document.querySelectorAll('.ctside.ed .ced .ccard')].some(e=>e.getClientRects().length)")
                v=await pg.evaluate(BAD); r[f'{w}: חלון העריכה – רכיבים בלי מזהה תקין: {v or "אין"}']=not v
                if await pg.locator('.ctside.ed .ctlinked .led').count(): await pg.locator('.ctside.ed .ctlinked .led').first.click(timeout=5000); await pg.wait_for_timeout(300)
                r[f'{w}: חלון העריכה – ✏️ פתח את טופס העריכה']=await pg.evaluate("()=>[...document.querySelectorAll('.ctside.ed .ced .cform')].some(e=>e.getClientRects().length)")
                await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
                # טופס איש הקשר שנפתח ב-✏️ נסגר ב-Escape, וחלון העריכה עצמו נסגר ב-X, כמו שהמשתמש עושה, לפני המעבר ללשונית
                await pg.evaluate("()=>{const x=document.querySelector('.twin .tw-x');if(x)x.click()}"); await pg.wait_for_timeout(300)
                for nm in ('אנשי קשר',):
                    await tab(pg,nm); await csel(pg,'c1'); v=await pg.evaluate(BAD); r[f'{w}: {nm} – רכיבים בלי מזהה תקין: {v or "אין"}']=not v
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T134 נכשל:',bad)
            res['T134 במצב תיקון לכל רכיב מסומן יש מזהה ושם, גם לשם איש קשר בריבוע אנשי הקשר של משימה (TSK-5, EDT-72)']= not bad
            await b.close()
    except Exception as e:
        print('T134 קרס:',str(e)[:400]); res['T134 במצב תיקון לכל רכיב מסומן יש מזהה ושם, גם לשם איש קשר בריבוע אנשי הקשר של משימה (TSK-5, EDT-72)']=False
    await session_t130.run(H,res)
    await session_t131.run(H,res)
    await session_t133.run(H,res)
    # T135 (דיווח היזם 20/12, #14 שורה 14; תור הכלי ג5): "HDR-4: בגלילה השדה נעשה צר באמצע והכרטיסים נחתכים מתחתיו".
    # כשהשדה צף בגלילה, שדה ההקלדה נשאר באותו רוחב ובאותו מקום כמו לפני הגלילה (לא מצטמצם לאמצע), והגובה ששמור לו (--cmdh)
    # שווה לגובה האמיתי של הפס הצף, גם כשנכנסים לשדה ונפתחים הכפתורים. כך קפיצה למשימה עוצרת מתחת לפס ולא נחתכת מתחתיו.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            G="()=>{const c=document.getElementById('cmd'),i=document.getElementById('capture').getBoundingClientRect();return {fl:c.classList.contains('floating'),l:Math.round(i.left),w:Math.round(i.width),h:Math.round(c.getBoundingClientRect().height),v:Math.round(parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--cmdh'))||0)}}"
            for w in (390,1024,1400,1800):
                pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות'); await pg.wait_for_timeout(200)
                a=await pg.evaluate(G)
                await pg.evaluate("()=>{document.body.style.minHeight='4000px';window.scrollTo(0,1500)}"); await pg.wait_for_timeout(300)
                f=await pg.evaluate(G)
                r[f'{w}: השדה צף בגלילה']=f['fl']
                if w==390:  # בטלפון הכפתורים מוסתרים כשהשדה צף (T102, IMP-335), ולכן השדה מתרחב למקום שלהם – רק לא מצטמצם
                    r[f'{w}: שדה ההקלדה לא מצטמצם (לפני {a["l"]}/{a["w"]}, צף {f["l"]}/{f["w"]})']=f['w']>=a['w']-2
                else:
                    r[f'{w}: שדה ההקלדה באותו רוחב ובאותו מקום (לפני {a["l"]}/{a["w"]}, צף {f["l"]}/{f["w"]})']=abs(a['l']-f['l'])<=2 and abs(a['w']-f['w'])<=2
                r[f'{w}: הגובה השמור שווה לגובה הפס הצף ({f["v"]} מול {f["h"]})']=abs(f['v']-f['h'])<=2
                await pg.focus('#capture'); await pg.wait_for_timeout(200); g=await pg.evaluate(G)
                r[f'{w}: אחרי כניסה לשדה – הגובה השמור שווה לגובה הפס ({g["v"]} מול {g["h"]})']=abs(g['v']-g['h'])<=2
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T135 נכשל:',bad)
            res['T135 השדה הצף בגלילה לא מצטמצם, והגובה השמור לו נכון (ג5, HDR-4)']= not bad
            await b.close()
    except Exception as e:
        print('T135 קרס:',str(e)[:400]); res['T135 השדה הצף בגלילה לא מצטמצם, והגובה השמור לו נכון (ג5, HDR-4)']=False
    # T137 (היזם 17/12, #14 שורה 1; תור הכלי ה6): "BOX-5: כרטיס איש קשר פתוח בלי שלחצו עליו". במסך "אנשי קשר", לפני שבוחרים מישהו
    # מהרשימה, לא נפתח כרטיס של איש קשר (קודם נפתח הראשון ברשימה), ובמקומו הנחיה קצרה. בחירה בשורה פותחת את הכרטיס שלה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,1024):
                pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר'); await pg.wait_for_timeout(300)
                v=await pg.evaluate("()=>({card:[...document.querySelectorAll('#view .cpane .ccard')].filter(e=>e.getClientRects().length).length,cur:document.querySelectorAll('#view .crow[aria-current=\"true\"]').length,hint:!!document.querySelector('#view .cpane .cpick')})")
                r[f'{w}: לפני בחירה – אין כרטיס פתוח ({v["card"]})']=v['card']==0
                r[f'{w}: לפני בחירה – אף שורה לא מסומנת כנבחרת ({v["cur"]})']=v['cur']==0
                r[f'{w}: לפני בחירה – הנחיה לבחור איש קשר']=v['hint']
                await csel(pg,'c1'); await pg.wait_for_timeout(300)
                n=await pg.evaluate("()=>[...document.querySelectorAll('#view .cpane .ccard')].filter(e=>e.getClientRects().length).length")
                r[f'{w}: אחרי בחירה – הכרטיס של איש הקשר שנבחר פתוח']=n==1 and await pg.locator('#view .cpane #ccard-c1').count()==1
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            # הבודק העצמאי (#14, דוח #47): בטלפון, אחרי מחיקת איש קשר מהמגירה, המגירה לא מציגה מיד איש קשר אחר כאילו נבחר
            pg,eq=await page(b,H,w=390); await tab(pg,'אנשי קשר'); await pg.click('#crow-c2'); await pg.wait_for_timeout(300)
            if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
            ok=await has(pg,'#view #ccard-c2 .trash'); r['390: יש "מחק" במגירה']=ok
            if ok:
                await pg.click('#view #ccard-c2 .trash'); await pg.wait_for_timeout(600)
                v=await pg.evaluate("()=>({open:!!document.querySelector('#view .csplit.open'),card:[...document.querySelectorAll('#view .cpane .ccard')].filter(e=>e.getClientRects().length).map(e=>e.id)})")
                r[f'390: אחרי מחיקה המגירה סגורה, בלי איש קשר אחר ({v})']=not v['open'] and not v['card']
            r['390 מחיקה: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T137 נכשל:',bad)
            res['T137 באנשי קשר, כרטיס לא נפתח לפני שבוחרים איש קשר (ה6, BOX-5)']= not bad
            await b.close()
    except Exception as e:
        print('T137 קרס:',str(e)[:400]); res['T137 באנשי קשר, כרטיס לא נפתח לפני שבוחרים איש קשר (ה6, BOX-5)']=False
    # T139 (היזם 16/12, #14 שורה 35; תור הכלי ח2): כותרת טופס העריכה של איש קשר אומרת על מי הטופס – שם איש הקשר, ולא "עריכת איש קשר".
    # בשני המקומות שבהם הטופס נפתח: מסך "אנשי קשר", ובחלון העריכה של משימה (✏️ ליד איש קשר משויך). חלון העריכה של משימה כבר מציג מספר ונושא.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            HD="()=>{const h=[...document.querySelectorAll('.cform .cf-head h3')].find(e=>e.getClientRects().length);return h?h.textContent.trim():null}"
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                if await has(pg,'#view #ccard-c2 .edbtn'): await pg.click('#view #ccard-c2 .edbtn'); await pg.wait_for_timeout(400)
                h=await pg.evaluate(HD); r[f'{w}: אנשי קשר – הכותרת היא שם איש הקשר (נמצא: {h})']=h=='משה כהן'
                await pg.close(); pg,eq2=await page(b,H,w=w)
                tid=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox');window.__remote('tasks',t.id,{contact_ids:['c2']});return t.id}")
                await pg.wait_for_timeout(400); await tab(pg,'כל הפתוחות')
                await edit(pg,f'#task-{tid}',0); await pg.wait_for_timeout(500)
                await pg.evaluate("()=>{const f=document.querySelector('.twin .efold .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                if await pg.locator('.ctside.ed .ctlinked .led').count(): await pg.locator('.ctside.ed .ctlinked .led').first.click(); await pg.wait_for_timeout(400)
                h=await pg.evaluate(HD); r[f'{w}: חלון העריכה – הכותרת היא שם איש הקשר (נמצא: {h})']=h=='משה כהן'
                r[f'{w}: בלי שגיאות']=not eq and not eq2; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T139 נכשל:',bad)
            res['T139 כותרת טופס העריכה של איש קשר היא השם שלו (ח2)']= not bad
            await b.close()
    except Exception as e:
        print('T139 קרס:',str(e)[:400]); res['T139 כותרת טופס העריכה של איש קשר היא השם שלו (ח2)']=False
    # T141 (היזם 20/12, #14 שורה 17; תור הכלי ה4): "CNT-22 ו-CNT-56: טלפון וקידומת לא אחידים". בטופס איש קשר, הקידומת נראית כמו שאר השדות:
    # תווית קטנה "קידומת" בתוך התיבה למעלה והערך מתחתיה, באותו ריווח ובאותו גובה כמו שדה הטלפון שלידה ושדה הבחירה "סוג".
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            G="""()=>{const P=document.getElementById('c-phone-pfx'),T=document.getElementById('c-phone'),K=document.getElementById('c-kind');if(!P||!T||!K)return null;
              const cs=e=>getComputedStyle(e),R=e=>e.getBoundingClientRect(),rp=R(P);
              const lab=[...document.querySelectorAll('.cform label')].find(l=>l.textContent.trim()==='קידומת'&&l.getClientRects().length);
              const lr=lab&&R(lab);
              return {pt:[cs(P).paddingTop,cs(K).paddingTop],h:[Math.round(rp.height),Math.round(R(T).height)],
                lab:!!lab&&lr.top>=rp.top-1&&lr.bottom<=rp.bottom+1&&lr.left>=rp.left-1&&lr.right<=rp.right+1}}"""
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                if await has(pg,'#view #ccard-c2 .edbtn'): await pg.click('#view #ccard-c2 .edbtn'); await pg.wait_for_timeout(400)
                v=await pg.evaluate(G); r[f'{w}: הטופס נפתח']=bool(v)
                if v:
                    r[f'{w}: תווית "קידומת" בתוך התיבה של הקידומת']=v['lab']
                    r[f'{w}: אותו ריווח עליון כמו "סוג" ({v["pt"]})']=v['pt'][0]==v['pt'][1]
                    r[f'{w}: אותו גובה כמו שדה הטלפון ({v["h"]})']=abs(v['h'][0]-v['h'][1])<=2
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T141 נכשל:',bad)
            res['T141 הקידומת בטופס איש קשר נראית כמו שאר השדות (ה4, CNT-22, CNT-56)']= not bad
            await b.close()
    except Exception as e:
        print('T141 קרס:',str(e)[:400]); res['T141 הקידומת בטופס איש קשר נראית כמו שאר השדות (ה4, CNT-22, CNT-56)']=False
    # T147 (היזם 21/12, #14 שורה 38; תור הכלי ח1): "[EDT-1] שדה "נושא המשימה" – בשורה של משימה 30". רוחב השדה לפי התוכן:
    # נושא קצר – השדה צר (לא יותר מ-380, כמו "מול מי" ו"עבור מי"), נושא ארוך – השדה עד רוחב החלון, לא יוצא ממנו, וכל הטקסט גלוי.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            M="""()=>{const f=document.getElementById('edit-text'),e=f&&f.closest('.editor');if(!f||!e)return null;const a=f.getBoundingClientRect(),c=e.getBoundingClientRect();
              return {w:Math.round(a.width),ew:Math.round(c.width),out:Math.round(Math.max(c.left-a.left,a.right-c.right)),hid:f.scrollHeight-f.clientHeight,sw:f.scrollWidth-f.clientWidth}}"""
            for w in (1400,390):
                pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                await edit(pg,'#task-t0',0); await pg.wait_for_timeout(500)
                f=pg.locator('#edit-text')
                await f.fill('קצר'); await pg.wait_for_timeout(200); s1=await pg.evaluate(M)
                r[f'{w}: שדה הנושא נמצא']=bool(s1)
                if s1:
                    r[f'{w}: נושא קצר – השדה צר ({s1["w"]} מתוך {s1["ew"]})']=s1['w']<=380
                    r[f'{w}: נושא קצר – לא יוצא מהחלון ({s1["out"]})']=s1['out']<=1
                L='לברר מול חברת הביטוח למה לא התקבל עדיין ההחזר על תיקון הרכב מחודש שעבר ולבקש מספר פנייה, ולשלוח את האישור לרואה החשבון'
                await f.fill(L); await pg.wait_for_timeout(200); s2=await pg.evaluate(M)
                if s2:
                    r[f'{w}: נושא ארוך – השדה גדל עד רוחב החלון ({s2["w"]} מתוך {s2["ew"]})']=s2['w']>=(s1['w'] if s1 else 0) and s2['w']>=s2['ew']-60
                    r[f'{w}: נושא ארוך – לא יוצא מהחלון ({s2["out"]})']=s2['out']<=1
                    r[f'{w}: נושא ארוך – כל הטקסט גלוי ({s2["hid"]}, {s2["sw"]})']=s2['hid']<=2 and s2['sw']<=1
                r[f'{w}: בלי שגיאות']=not eq
                if not all(r.values()): await failshot(pg,f't147_{w}')
                await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T147 נכשל:',bad)
            res['T147 רוחב שדה "נושא המשימה" לפי התוכן (ח1, EDT-1)']= not bad
            await b.close()
    except Exception as e:
        print('T147 קרס:',str(e)[:400]); res['T147 רוחב שדה "נושא המשימה" לפי התוכן (ח1, EDT-1)']=False
    # T148 (היזם 21/12, #14 שורה 38; תור הכלי ח1, לפי סריקת השדות ב-#67): בטופס איש קשר ובחיפוש אנשי הקשר, שדה ברוחב התוכן שלו.
    # ערך קצר – השדה לא רחב מ-330 (רוחב מינימום 300). "סוג" – לא רחב מ-420 (האפשרות הארוכה). ערך ארוך – השדה גדל, ולא יוצא מהטופס.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            M="""(id)=>{const f=document.getElementById(id);if(!f||!f.getClientRects().length)return null;const a=f.getBoundingClientRect(),c=(f.closest('.cform')||f.closest('#view')).getBoundingClientRect();
              return {w:Math.round(a.width),pw:Math.round(f.parentElement.getBoundingClientRect().width),out:Math.round(Math.max(c.left-a.left,a.right-c.right))}}"""
            pg,eq=await page(b,H,w=1400); await tab(pg,'אנשי קשר')
            s0=await pg.evaluate(M,'c-search'); r[f'חיפוש אנשי קשר ריק – השדה צר ({s0 and s0["w"]})']=bool(s0) and s0['w']<=330
            await cnew(pg); await pg.wait_for_timeout(400)
            for fid in ('c-name','c-company','c-site-title'):  # "דוא"ל" בשורה עם 🗑️, כמו הטלפון, ולכן לא נבדק כאן (T68 בודקת שהשורה לא יוצאת מהמסך)
                if await pg.locator('#'+fid).count()==0: r[f'{fid}: השדה נמצא']=False; continue
                await pg.fill('#'+fid,'קצר'); await pg.wait_for_timeout(120); s1=await pg.evaluate(M,fid)
                r[f'{fid}: ערך קצר – השדה צר ({s1 and s1["w"]})']=bool(s1) and s1['w']<=330
                await pg.fill('#'+fid,'ערך ארוך מאוד שנכתב בשדה כדי לראות שהשדה גדל לפי התוכן שלו ולא יוצא מהטופס'); await pg.wait_for_timeout(120); s2=await pg.evaluate(M,fid)
                r[f'{fid}: ערך ארוך – השדה גדל, או כבר ברוחב המקום שלו ({s2 and s2["w"]} מתוך {s2 and s2["pw"]})']=bool(s2) and bool(s1) and (s2['w']>s1['w'] or s2['w']>=s2['pw']-2)
                r[f'{fid}: ערך ארוך – לא יוצא מהטופס ({s2 and s2["out"]})']=bool(s2) and s2['out']<=1
            sk=await pg.evaluate(M,'c-kind'); r[f'סוג – לא רחב מהאפשרות הארוכה ({sk and sk["w"]})']=bool(sk) and sk['w']<=420
            r['בלי שגיאות']=not eq
            if not all(r.values()): await failshot(pg,'t148')
            await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T148 נכשל:',bad)
            res['T148 רוחב השדות בטופס איש קשר ובחיפוש אנשי הקשר לפי התוכן (ח1)']= not bad
            await b.close()
    except Exception as e:
        print('T148 קרס:',str(e)[:400]); res['T148 רוחב השדות בטופס איש קשר ובחיפוש אנשי הקשר לפי התוכן (ח1)']=False
    # T152 (ח5, PR 42 במאגר הקודם, בקשת היזם 15/12 "לבנות עכשיו"): קובץ מצורף שהוא תמונה גדולה מ-3 מגה לא נכנס לגיבוי (big).
    # בשורת הקובץ בכרטיס יש "🗜 הקטן ושלח לדרייב": עותק JPEG עד 3 מגה נשלח לתיקיית הקבצים, נרשם ok ב-meta/filebackup, הקובץ במשימה לא משתנה,
    # וההערה "לא בגיבוי" נעלמת. קובץ גדול שאינו תמונה – בלי הכפתור.
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        import zlib as _z, struct as _st, base64 as _b64
        def _png(w,h):
            raw=b''.join(b'\x00'+os.urandom(w*3) for _ in range(h))
            ch=lambda t,d:_st.pack('>I',len(d))+t+d+_st.pack('>I',_z.crc32(t+d)&0xffffffff)
            return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',_st.pack('>IIBBBBB',w,h,8,2,0,0,0))+ch(b'IDAT',_z.compress(raw,1))+ch(b'IEND',b'')
        BIGPNG=_png(1200,1000)
        r['תמונת הבדיקה גדולה מ-3 מגה']=len(BIGPNG)>3*1024*1024
        async def pm(init,body,ct):
            pg=await b.new_page(viewport={'width':1400,'height':950}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.add_init_script(init)
            async def rt(q):
                u=q.request.url
                if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                elif '/_blob/' in u: await q.fulfill(body=body,content_type=ct)
                else: await q.abort()
            await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(3500); return pg,errs
        MC="window.__mcp={callTool:async(s,t,a)=>{(window.__calls=window.__calls||[]).push([s,t,a]); return a&&a.base64Content?{content:[{type:'text',text:JSON.stringify({id:'drvS'})}]}:{}}};window.__bk=new Date(Date.now()-3*864e5).toISOString();"
        pg,errs=await pm(MC+"window.__imgFile=true;",BIGPNG,'image/png')
        fb="()=>{const w=(window.__w||[]).filter(x=>x[1]==='meta'&&x[2]==='filebackup'); const f=w.length&&w[w.length-1][3].files&&w[w.length-1][3].files['asfile000000000000000000000001']; return f||null}"
        f0=await pg.evaluate(fb)
        r['לפני: התמונה נרשמה big']=bool(f0) and f0.get('st')=='big'
        r['לפני: בשורת הגיבוי כתוב שהקובץ לא בגיבוי']='לא בגיבוי' in (await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e?e.textContent:''}"))
        await tab(pg,'כל הפתוחות'); await peek(pg,'t3')
        await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
        btn=pg.locator('#task-t3 .fibox .lrow .fshrink')
        r['בשורת הקובץ יש כפתור הקטנה']=await btn.count()==1
        if await btn.count():  # בדיקת השימושיות (#14 7960290542): מילים בכפתור, לא רק סמל; גובה 36 לפחות
            bt=await btn.first.evaluate("e=>({t:e.textContent,h:e.getBoundingClientRect().height})")
            r[f'בכפתור כתוב "לא בגיבוי" ({bt["t"]})']='לא בגיבוי' in bt['t'] and 'הקטן' in bt['t']
            r[f'גובה הכפתור 36 לפחות ({bt["h"]:.0f})']=bt['h']>=35.5
        # סבב 2 של בודק השימושיות: במצב כהה הכפתור קריא (טקסט בהיר על רקע כהה); בטלפון הכפתור בשורה משלו, והפח נשאר בשורה של הקובץ
        for th,w in (('dark',1400),('light',390)):
            await pg.evaluate("(t)=>document.documentElement.setAttribute('data-theme',t)",th); await pg.set_viewport_size({'width':w,'height':950}); await pg.wait_for_timeout(300)
            if await btn.count():
                cv=await btn.first.evaluate('''e=>{const L=c=>{const m=(c.match(/[\\d.]+/g)||[0,0,0]).slice(0,3).map(Number).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*m[0]+.7152*m[1]+.0722*m[2]};
                  let b=e, bg=getComputedStyle(b).backgroundColor; while(b&&/rgba\\(0, 0, 0, 0\\)|transparent/.test(bg)){b=b.parentElement; bg=b?getComputedStyle(b).backgroundColor:'rgb(255,255,255)'}
                  const a=L(getComputedStyle(e).color), c=L(bg); const ratio=(Math.max(a,c)+.05)/(Math.min(a,c)+.05);
                  const row=e.closest('.lrow'), dl=row.querySelector('.lkdel'), lk=row.querySelector('.lnk'), r=e.getBoundingClientRect();
                  return {ratio, own: !lk || r.top>=lk.getBoundingClientRect().bottom-1, del: !dl || Math.abs(dl.getBoundingClientRect().top-lk.getBoundingClientRect().top)<8}}''')
                if th=='dark': r[f'מצב כהה: הכפתור קריא (ניגוד {cv["ratio"]:.1f})']=cv['ratio']>=4.5
                else:
                    r['טלפון: הכפתור בשורה משלו']=cv['own']
                    r['טלפון: הפח נשאר בשורה של שם הקובץ']=cv['del']
        await pg.evaluate("()=>document.documentElement.removeAttribute('data-theme')"); await pg.set_viewport_size({'width':1400,'height':950}); await pg.wait_for_timeout(300)
        n0=len(await pg.evaluate("()=>window.__calls||[]"))
        if await btn.count(): await btn.first.click(); await pg.wait_for_timeout(4000)
        c=[x for x in (await pg.evaluate("()=>window.__calls||[]"))[n0:] if x[0]=='Google Drive' and x[1]=='create_file' and x[2].get('parentId')=='1XUxcdVAuQi2jxStgcZ6Mx231ArOkVKKC']
        r['נשלח עותק אחד לתיקיית הקבצים']=len(c)==1
        a=c[0][2] if c else {}
        data=_b64.b64decode(a.get('base64Content') or '') if a else b''
        r['העותק הוא JPEG עד 3 מגה']=a.get('contentMimeType')=='image/jpeg' and data[:2]==b'\xff\xd8' and 0<len(data)<=3*1024*1024
        r['שם העותק: #4 – צילום (מוקטן).jpg']=a.get('title')=='#4 – צילום (מוקטן).jpg'
        r['בשם העותק אין תווים נסתרים']=not any(ch in (a.get('title') or '') for ch in '\u2066\u2067\u2068\u2069\u200e\u200f')
        f1=await pg.evaluate(fb)
        r['נרשם ok עם מזהה העותק, מוקטן']=bool(f1) and f1.get('st')=='ok' and f1.get('drive')=='drvS' and f1.get('shrunk') is True and f1.get('orig')==3400000
        t3=[x for x in await pg.evaluate("()=>window.__all('tasks')") if x['id']=='t3'][0]
        r['הקובץ במשימה לא השתנה']=t3.get('files')==[{'id':'asfile000000000000000000000001','name':'צילום.png','type':'image/png','size':3400000}]
        r['ההערה "לא בגיבוי" נעלמה']='לא בגיבוי' not in (await pg.evaluate("()=>{const e=document.getElementById('last-backup');return e?e.textContent:''}"))
        r['הכפתור ירד מהשורה']=await pg.locator('#task-t3 .fibox .lrow .fshrink').count()==0
        tt=await pg.evaluate("()=>document.getElementById('toast').textContent")
        r['הודעה שהעותק המוקטן נשמר בדרייב']='מוקטן' in tt
        r['בהודעה שם הקובץ בבידוד כיוון, כדי שהסיומת לא תתחלף']='\u2068צילום.png\u2069' in tt
        r['בלי שגיאות בדף']=not errs
        await pg.close()
        # ביקורת GPT (#14 7960289622): נעילה תפוסה – לא שולחים לדרייב ולא כותבים רישום; כשל בשמירת הרישום – לא מדווחים הצלחה
        for case in ('busy','setfail'):
            pg,errs=await pm(MC+"window.__imgFile=true;",BIGPNG,'image/png')
            await pg.evaluate("""(c)=>{if(c==='busy') window.__acquire=async()=>({acquired:false});
                if(c==='setfail') window.__failSet=(n,id,d)=>n==='meta'&&id==='filebackup'&&!!d&&!!d.files&&Object.values(d.files).some(x=>x&&x.shrunk)}""",case)
            await tab(pg,'כל הפתוחות'); await peek(pg,'t3'); await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
            n0=len(await pg.evaluate("()=>window.__calls||[]"))
            bx=pg.locator('#task-t3 .fibox .lrow .fshrink')
            if await bx.count(): await bx.first.click(); await pg.wait_for_timeout(8000)
            calls=[x for x in (await pg.evaluate("()=>window.__calls||[]"))[n0:] if x[0]=='Google Drive' and x[1]=='create_file']
            tt=await pg.evaluate("()=>document.getElementById('toast').textContent")
            if case=='busy':
                r['נעילה תפוסה: לא נשלח לדרייב']=len(calls)==0
                r['נעילה תפוסה: הודעה לנסות שוב']='נסה שוב' in tt
                r['נעילה תפוסה: הכפתור שוב לחיץ']=await bx.count()==1 and not await bx.first.is_disabled()
            else:
                r['כשל ברישום: נשלח עותק אחד']=len(calls)==1
                r['כשל ברישום: ההודעה אומרת שהרישום לא נשמר']='לא נשמר' in tt and 'נשמר בדרייב' not in tt
            await pg.close()
        # אחרי כישלון השליחה לדרייב הכפתור חוזר ללחיץ, כדי שאפשר לנסות שוב מיד
        MF="window.__mcp={callTool:async(s,t,a)=>{if(a&&a.base64Content) throw {code:'boom'}; return {}}};window.__bk=new Date(Date.now()-3*864e5).toISOString();"
        pg,errs=await pm(MF+"window.__imgFile=true;",BIGPNG,'image/png')
        await tab(pg,'כל הפתוחות'); await peek(pg,'t3'); await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
        bf=pg.locator('#task-t3 .fibox .lrow .fshrink')
        if await bf.count(): await bf.first.click(); await pg.wait_for_timeout(4000)
        r['אחרי כישלון: הכפתור שוב לחיץ']=await bf.count()==1 and not await bf.first.is_disabled()
        r['אחרי כישלון: הודעה שהשליחה לא הצליחה']='לא הצליחה' in (await pg.evaluate("()=>document.getElementById('toast').textContent"))
        await pg.close()
        pg,errs=await pm(MC,b'%PDF-'+b'0'*(3*1024*1024+10),'application/pdf')
        await tab(pg,'כל הפתוחות'); await peek(pg,'t3'); await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
        r['קובץ PDF גדול – בלי כפתור הקטנה']=await pg.locator('#task-t3 .fibox .lrow .fshrink').count()==0 and (await pg.evaluate(fb) or {}).get('st')=='big'
        await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T152 נכשל:',bad)
        res['T152 תמונה גדולה מ-3 מגה: "🗜 הקטן ושלח לדרייב" שולח עותק מוקטן לגיבוי (ח5)']= not bad
    # T151 (סעיף 3 בביקורת 284, שורה 6; תור הכלי ב7): מחיקת איש קשר מנתקת אותו מכמה משימות, שמירה אחרי שמירה. כשהשמירה של אחת
    # המשימות נכשלת באמצע: איש הקשר נמחק, המשימות האחרות נותקו, מופיעה הודעה שהשינוי לא נשמר, ובמשימה שנכשלה לא מופיע "undefined"
    # ולא שגיאה בדף. (בדיקה בלבד: הרכיב "ד. removeContact" מוגן.)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                ids=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.status!=='inbox');
                  for(const t of window.__all('tasks')) window.__remote('tasks',t.id,{contact_ids:(t.contact_ids||[]).filter(i=>i!=='c2'),vs_id:t.vs_id==='c2'?null:(t.vs_id||null),
                    branches:(t.branches||[]).map(x=>x&&x.for_id==='c2'?{...x,for_id:null}:x)});
                  window.__remote('contacts','c2',{name:'נטע מחיקה'});
                  for(const t of T.slice(0,3)) window.__remote('tasks',t.id,{contact_ids:['c2']});
                  window.__failUpd=(n,id,d)=>n==='tasks'&&id===T[1].id&&d&&'contact_ids' in d;
                  return [T[0].id,T[1].id,T[2].id,T[1].num]}""")
                await pg.wait_for_timeout(400)
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                d=pg.locator('#view #ccard-c2 .trash')
                r[f'{w}: כפתור "מחק" של איש הקשר']=await d.count()>0
                if await d.count():
                    await d.first.click(); await pg.wait_for_timeout(1200)
                    v=await pg.evaluate("""(ids)=>{const g=i=>(window.__get('tasks',i)||{}).contact_ids||[];
                      return {c:!!window.__get('contacts','c2'),a:g(ids[0]).includes('c2'),b:g(ids[1]).includes('c2'),cc:g(ids[2]).includes('c2'),t:document.body.innerText}}""",ids)
                    r[f'{w}: איש הקשר נמחק']=not v['c']
                    r[f'{w}: המשימות האחרות נותקו']=not v['a'] and not v['cc']
                    r[f'{w}: הודעה שהשינוי לא נשמר']='לא נשמר' in v['t']
                    await tab(pg,'כל הפתוחות'); await peek(pg,ids[1]); await pg.wait_for_timeout(300)
                    await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                    txt=await pg.evaluate("()=>{const e=document.querySelector('#view .twin');return e?e.innerText:''}")
                    r[f'{w}: במשימה שנכשלה אין "undefined" ({ids[3]})']='undefined' not in txt
                    if not all(r.values()): await failshot(pg,f't151_{w}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T151 נכשל:',bad)
            res['T151 מחיקת איש קשר: כשל שמירה באמצע הניתוק – השאר נותקו, הודעה, ובלי "undefined" (ב7)']= not bad
            await b.close()
    except Exception as e:
        print('T151 קרס:',str(e)[:400]); res['T151 מחיקת איש קשר: כשל שמירה באמצע הניתוק – השאר נותקו, הודעה, ובלי "undefined" (ב7)']=False
    # T149 (ממצא הבודק על #65, תור הכלי ט5): כשמקלידים מספר משימה מלא, ו-Enter, והמשימה הזו כבר מקושרת – לא מקשרים משימה אחרת
    # (קודם Enter קישר את הבאה ברשימה, למשל #12 במקום #1), ומופיעה הודעה שהמשימה כבר מקושרת. נבדק ב"קשר למשימה קיימת" בכרטיס איש קשר,
    # וב"＋ הוסף" ← "קשר למשימה קיימת" במשימות קשורות בחלון העריכה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                pick=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.num&&t.id!=='t2');
                  const t=T.find(a=>T.some(x=>x!==a&&String(x.num).startsWith(String(a.num))));if(!t) return null;
                  window.__remote('tasks',t.id,{contact_ids:[...new Set([...(t.contact_ids||[]),'c2'])]});return [t.id,t.num]}""")
                r[f'{w}: יש משימה שהמספר שלה הוא תחילת מספר של משימה אחרת (תנאי הבדיקה)']=bool(pick)
                if pick:
                    tid,num=pick; await pg.wait_for_timeout(400)
                    linked=lambda: pg.evaluate("()=>window.__all('tasks').filter(t=>(t.contact_ids||[]).includes('c2')).map(t=>t.id).sort().join(',')")
                    before=await linked()
                    await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                    if await has(pg,'#view #ccard-c2 .foldbtn.ft[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                    await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
                    await pg.click('#view #ccard-c2 .addpop .clinkbtn'); await pg.wait_for_timeout(250)
                    await pg.fill('#clink-c2',str(num)); await pg.wait_for_timeout(200)
                    await pg.press('#clink-c2','Enter'); await pg.wait_for_timeout(800)
                    after=await linked()
                    r[f'{w}: כרטיס איש קשר – Enter לא קישר משימה אחרת']=after==before
                    msg=await pg.evaluate("()=>document.body.innerText")
                    r[f'{w}: כרטיס איש קשר – הודעה ש-#{num} כבר מקושרת']=('#%d כבר מקושרת'%num) in msg
                    if after!=before or ('#%d כבר מקושרת'%num) not in msg: await failshot(pg,f't149_c_{w}')
                    # חלון העריכה, משימות קשורות
                    await pg.close(); pg,eq2=await page(b,H,w=w); eq=eq or eq2
                    big=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.num&&t.id!=='t2');
                      const t=T.find(a=>T.some(x=>x!==a&&String(x.num).startsWith(String(a.num))));return t?t.num:null}""")
                    await tab(pg,'כל הפתוחות'); await edit(pg,'#task-t2',0); await pg.wait_for_timeout(500)
                    await pg.locator('.twin .efold .foldbtn.fr').click(); await pg.wait_for_timeout(300)
                    cnt=lambda: pg.evaluate("()=>{const f=[...document.querySelectorAll('.twin .efold')].map(e=>{const c=e.cloneNode(true);c.querySelectorAll('.addpop').forEach(x=>x.remove());return c.innerText}).join(' ');return (f.match(/#\\d+/g)||[]).length}")
                    async def addexist():
                        ad=pg.locator('.twin .efold .cbox .addmenu-btn, .twin .efold .cbox button:has-text("הוסף")').first
                        if await ad.count(): await ad.click(); await pg.wait_for_timeout(200)
                        await pg.locator('.addpop-item:has-text("קשר למשימה קיימת")').first.click(); await pg.wait_for_timeout(250)
                        await pg.keyboard.type(str(big)); await pg.wait_for_timeout(250); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
                    if big:
                        await addexist(); c1=await cnt()
                        await addexist(); c2=await cnt()
                        r[f'{w}: משימות קשורות – Enter שני על #{big} לא הוסיף משימה אחרת ({c1} → {c2})']=c1==c2
                        msg=await pg.evaluate("()=>document.body.innerText")
                        r[f'{w}: משימות קשורות – הודעה ש-#{big} כבר מקושרת']=('#%d כבר מקושרת'%big) in msg
                        if c1!=c2: await failshot(pg,f't149_r_{w}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T149 נכשל:',bad)
            res['T149 מספר משימה מלא ו-Enter: משימה שכבר מקושרת לא גורמת לקישור של משימה אחרת (ט5)']= not bad
            await b.close()
    except Exception as e:
        print('T149 קרס:',str(e)[:400]); res['T149 מספר משימה מלא ו-Enter: משימה שכבר מקושרת לא גורמת לקישור של משימה אחרת (ט5)']=False
    # T150 (ממצאי הבודק על #49 ו-#47, תור הכלי ט1 ו-ט2): הטקסטים אומרים את מה שעל המסך. בחלון העריכה הכפתור נקרא "ביטול", ולכן
    # שום הודעה לא אומרת ללחוץ "סגור". ובהודעה על מחיקת איש קשר, מספר המשימות כתוב עם מקף ("מ־3 משימות"), ולא "מ3".
    if True:
        r={}
        r['אין הודעה שאומרת ללחוץ "סגור"']='לחץ "סגור"' not in H
        r['בחלון העריכה יש כפתור "ביטול"']="' ביטול')" in H or "'ביטול')" in H
        r['מחיקת איש קשר: "מ־3 משימות" עם מקף']="'־'+linked.length+' משימות'" in H and "' ונותק מ'+(linked.length===1?'משימה אחת':linked.length+' משימות')" not in H
        bad=[k for k,v in r.items() if not v]
        if bad: print('T150 נכשל:',bad)
        res['T150 הטקסטים תואמים למסך: "ביטול" ולא "סגור", ו"מ־3 משימות" עם מקף (ט1, ט2)']= not bad
    # T153 (ג1 ו-ג4, בקשות היזם 45 ו-16): בחירה במשימה בתוצאות שדה היצירה פותחת את חלון המשימה עצמה (ולא רק עוברת לשונית וגוללת),
    # ולחיצה על כרטיס איש קשר בתוצאות החיפוש פותחת אותו במסך אנשי הקשר (ולא רק "⚡ פעולות"). לחיצה על כפתור בתוך הכרטיס לא עוברת מסך.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                t1=await pg.evaluate("()=>window.__all('tasks').find(t=>t.id==='t1')")
                await pg.fill('#capture',t1['text']); await pg.wait_for_timeout(600)
                sel=f'#cmd-res .ritem:has-text("#{t1["num"]} ")'
                if await pg.locator(sel).count():
                    await pg.locator(sel).first.click(); await pg.wait_for_timeout(700)
                    r[f'{w}: בחירה במשימה בתוצאות פותחת את חלון המשימה']=await pg.locator('#view .twin.tpeek #task-t1').count()==1
                else: r[f'{w}: המשימה מופיעה בתוצאות']=False
                await pg.evaluate("()=>{const x=document.querySelector('#view .twin.tpeek .tw-x');if(x)x.click()}"); await pg.wait_for_timeout(300)
                await pg.fill('#capture','משה כהן'); await pg.wait_for_timeout(600)
                if await pg.locator('#cmd-res .ritem.rmore').count(): await pg.locator('#cmd-res .ritem.rmore').first.click(); await pg.wait_for_timeout(400)  # המשימות של איש הקשר באות קודם; איש הקשר אחרי "הצג את כל התוצאות"
                cs='#cmd-res .ritem:has-text("👤 משה כהן")'
                if await pg.locator(cs).count():
                    await pg.locator(cs).first.click(); await pg.wait_for_timeout(600)
                    r[f'{w}: מסך החיפוש מציג את כרטיס איש הקשר']=await pg.locator('#view .sgroup #ccard-c2').count()==1
                    fa=pg.locator('#view .sgroup #ccard-c2 .foldbtn.fa')
                    if await fa.count(): await fa.first.click(); await pg.wait_for_timeout(300)
                    r[f'{w}: "⚡ פעולות" בכרטיס לא עובר מסך']=await pg.locator('#view .sgroup #ccard-c2').count()==1
                    await pg.evaluate("()=>{const m=document.querySelector('#view .sgroup #ccard-c2 .cmain');if(m)m.click()}"); await pg.wait_for_timeout(600)
                    r[f'{w}: לחיצה על הכרטיס פותחת את איש הקשר במסך אנשי הקשר']=await pg.locator('#tab-contacts[aria-selected="true"]').count()==1 and await pg.locator('#crow-c2[aria-current="true"]').count()==1
                else: r[f'{w}: איש הקשר מופיע בתוצאות']=False
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T153 נכשל:',bad)
            res['T153 חיפוש: בחירה במשימה פותחת אותה, ולחיצה על כרטיס איש קשר פותחת אותו (ג1, ג4)']= not bad
            await b.close()
    except Exception as e:
        print('T153 קרס:',str(e)[:400]); res['T153 חיפוש: בחירה במשימה פותחת אותה, ולחיצה על כרטיס איש קשר פותחת אותו (ג1, ג4)']=False
    # T154 (ג2, בקשת היזם 24, 20/12/2026: "כאשר אני רושם ... מילת חיפוש וזה מציג לי תוצאות ולאחר מכן אני לוחץ על [HDR-40] ... זה מכבה את התוצאות
    # וככה אני לא יכול לשלוח לך ביקורת"): הכפתור הצף "מצב תיקון", ולחיצה בזמן מצב תיקון, לא סוגרים את תוצאות החיפוש, את "＋ הוסף" ואת הרשימה הנפתחת "עבור מי"
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.fill('#capture','משה כהן'); await pg.wait_for_timeout(600)
                vis="()=>{const b=document.getElementById('cmd-res');return !!b&&!b.hidden&&b.getBoundingClientRect().height>0&&b.querySelectorAll('.ritem').length>0}"
                r[f'{w}: יש תוצאות לפני מצב תיקון']=await pg.evaluate(vis)
                await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
                r[f'{w}: מצב תיקון פועל']=await pg.evaluate("()=>document.body.classList.contains('fixmode')")
                r[f'{w}: התוצאות נשארו אחרי כניסה למצב תיקון']=await pg.evaluate(vis)
                await pg.mouse.click(5,await pg.evaluate("()=>innerHeight-5")); await pg.wait_for_timeout(300)
                r[f'{w}: התוצאות נשארו אחרי לחיצה בזמן מצב תיקון']=await pg.evaluate(vis)
                await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
                r[f'{w}: התוצאות נשארו אחרי יציאה ממצב תיקון']=await pg.evaluate(vis)
                await pg.close(); e2=[]; e3=[]
                if w!=1400: r[f'{w}: בלי שגיאות']=not eq; continue  # בטלפון הכפתור הצף מוסתר כשחלון פתוח (IMP-348), ולכן החלונות נבדקים רק במחשב
                pg,e2=await page(b,H,w=w); await tab(pg,'כל הפתוחות'); await peek(pg)
                if await pg.locator(C+' .foldbtn.fl').count():
                    await pg.locator(C+' .foldbtn.fl').first.click(); await pg.wait_for_timeout(200)
                    await pg.locator(C+' .lkbox .addmenu-btn').first.click(); await pg.wait_for_timeout(200)
                    r[f'{w}: "＋ הוסף" פתוח']=await pg.locator('.addpop').count()>0
                    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
                    r[f'{w}: "＋ הוסף" נשאר פתוח אחרי כניסה למצב תיקון']=await pg.locator('.addpop').count()>0
                    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(200)
                else: r[f'{w}: לשונית הקישורים בכרטיס']=False
                await pg.close()
                pg,e3=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                await edit(pg,'#view section.group li.item.cardrow',0); await pg.wait_for_timeout(400)
                if await pg.locator('.twin .forpick .fdd-btn').count():
                    await pg.click('.twin .forpick .fdd-btn'); await pg.wait_for_timeout(200)
                    r[f'{w}: הרשימה "עבור מי" פתוחה']=await pg.locator('.fdd.open').count()>0
                    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
                    r[f'{w}: הרשימה "עבור מי" נשארה פתוחה אחרי כניסה למצב תיקון']=await pg.locator('.fdd.open').count()>0
                else: r[f'{w}: השדה "עבור מי" בחלון העריכה']=False
                r[f'{w}: בלי שגיאות']=not eq and not e2 and not e3; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T154 נכשל:',bad)
            res['T154 מצב תיקון לא סוגר את תוצאות החיפוש, את "＋ הוסף" ואת הרשימה הנפתחת (ג2, HDR-40)']= not bad
            await b.close()
    except Exception as e:
        print('T154 קרס:',str(e)[:400]); res['T154 מצב תיקון לא סוגר את תוצאות החיפוש, את "＋ הוסף" ואת הרשימה הנפתחת (ג2, HDR-40)']=False
    # T155 (ג3, בקשת היזם 25, 20/12/2026: "תוצאות החיפוש מוצגות בצורה מאד קטנה ולא ברורה"): כל תוצאה בשדה היצירה היא שורה ברורה –
    # טקסט 16 לפחות, גובה 44 לפחות, תגית סוג ("משימה" / "איש קשר"), ומספר המשימה מודגש
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.fill('#capture','משה כהן'); await pg.wait_for_timeout(600)
                if await pg.locator('#cmd-res .ritem.rmore').count(): await pg.locator('#cmd-res .ritem.rmore').first.click(); await pg.wait_for_timeout(400)
                v=await pg.evaluate("""()=>{const L=[...document.querySelectorAll('#cmd-res .ritem:not(.rmore)')];
                  const one=e=>{const cs=getComputedStyle(e),bf=getComputedStyle(e,'::before'),r=e.getBoundingClientRect();
                    return {t:e.textContent.trim().slice(0,30),fs:parseFloat(cs.fontSize),h:r.height,tag:(bf.content||'').replace(/["']/g,''),num:!!e.querySelector('.rnum'),
                      nb:e.querySelector('.rnum')?parseInt(getComputedStyle(e.querySelector('.rnum')).fontWeight):0}};
                  return L.map(one)}""")
                tasks=[x for x in v if x['t'].startswith('#') or x['num']]; conts=[x for x in v if 'משה כהן' in x['t'] and not x['num']]
                r[f'{w}: יש תוצאות משימה ואיש קשר']=bool(tasks) and bool(conts)
                r[f'{w}: טקסט 16 לפחות בכל התוצאות']=bool(v) and all(x['fs']>=16 for x in v)
                r[f'{w}: גובה 44 לפחות בכל התוצאות']=bool(v) and all(x['h']>=44 for x in v)
                r[f'{w}: תגית "משימה" בכל תוצאת משימה, ומספר מודגש']=bool(tasks) and all(x['tag']=='משימה' and x['num'] and x['nb']>=700 for x in tasks)
                r[f'{w}: תגית "איש קשר" בתוצאת איש קשר']=bool(conts) and all(x['tag']=='איש קשר' for x in conts)
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T155 נכשל:',bad)
            res['T155 תוצאות החיפוש בשדה היצירה ברורות: טקסט 16, גובה 44, תגית סוג ומספר מודגש (ג3)']= not bad
            await b.close()
    except Exception as e:
        print('T155 קרס:',str(e)[:400]); res['T155 תוצאות החיפוש בשדה היצירה ברורות: טקסט 16, גובה 44, תגית סוג ומספר מודגש (ג3)']=False
    # T156 (ה1, בקשת היזם 43, 21/12: "בתגית איש קשר במשימה מוצגת החברה בלי המחלקה"): בשורת איש הקשר בכרטיס המשימה מופיעה גם המחלקה,
    # וגם ברשימת הבחירה "שייך איש קשר קיים". מה שכבר כתוב בשם לא חוזר (subLine, ח3)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.evaluate("()=>window.__remote('contacts','c2',{company:'חברת בדיקה',department:'מחלקת שירות',role:'נציג'})"); await pg.wait_for_timeout(300)
                await tab(pg,'כל הפתוחות'); await peek(pg,'t1')
                if await pg.locator(C+' .foldbtn.fc').count():
                    await pg.locator(C+' .foldbtn.fc').first.click(); await pg.wait_for_timeout(300)
                    sub=await pg.evaluate("()=>{const b=document.querySelector('#view .twin .lnbtn[data-contact=\"c2\"] .lsub');return b?b.textContent:''}")
                    r[f'{w}: בשורת איש הקשר: תפקיד, מחלקה וחברה ("{sub}")']='מחלקת שירות' in sub and 'חברת בדיקה' in sub and 'נציג' in sub
                    await pg.evaluate("()=>{const b=document.querySelector('#view .twin .lnbtn[data-contact=\"c2\"]');const x=b&&b.closest('.lbox')&&b.closest('.lbox').querySelector('.addmenu-btn');if(x)x.click()}"); await pg.wait_for_timeout(250)
                    it=pg.locator('.addpop-item:has-text("שייך איש קשר קיים")')
                    if await it.count():
                        await it.first.click(); await pg.wait_for_timeout(300)
                        lab=await pg.evaluate("()=>{const e=[...document.querySelectorAll('.addpop-item')].find(x=>x.textContent.includes('משה כהן'));return e?e.textContent:''}")
                        r[f'{w}: ברשימת הבחירה גם המחלקה ("{lab}")']='מחלקת שירות' in lab
                    else: r[f'{w}: "שייך איש קשר קיים" ברשימה']=False
                else: r[f'{w}: לשונית אנשי הקשר בכרטיס']=False
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T156 נכשל:',bad)
            res['T156 המחלקה של איש הקשר מופיעה בשורה שלו בכרטיס המשימה וברשימת הבחירה (ה1)']= not bad
            await b.close()
    except Exception as e:
        print('T156 קרס:',str(e)[:400]); res['T156 המחלקה של איש הקשר מופיעה בשורה שלו בכרטיס המשימה וברשימת הבחירה (ה1)']=False
    # T157 (ה2, בקשת היזם 44, 21/12: "באריח, נושא המשימה ושם המחלקה של 'מול מי' נראים אותו דבר"): באריח הנושא לבד בשורה הראשונה,
    # ו"מול מי" / "עבור מי" בשורה נפרדת מתחתיו, עם 🏢. בכרטיס המלא (בחלון) הכותרת לא משתנה
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.evaluate("()=>{window.__remote('contacts','c3',{name:'גזברות העירייה · מחלקת גבייה',department:'מחלקת גבייה'});window.__remote('tasks','t1',{vs_id:'c3'})}"); await pg.wait_for_timeout(300)
                await tab(pg,'כל הפתוחות')
                v=await pg.evaluate("""()=>{const li=document.getElementById('task-t1'); if(!li) return null; const bd=li.querySelector('.txt bdi'), vs=li.querySelector('.tvs');
                  const t=window.__all('tasks').find(x=>x.id==='t1'); const a=bd&&bd.getBoundingClientRect(), c=vs&&vs.getBoundingClientRect();
                  return {tile:li.classList.contains('tile'),title:bd?bd.textContent:'',text:t.text,vs:vs?vs.textContent:'',below:!!(a&&c&&c.top>=a.bottom-1)}}""")
                if not v: r[f'{w}: האריח של משימה #2']=False; await pg.close(); continue
                r[f'{w}: באריח – הנושא לבד בשורה הראשונה ("{v["title"]}")']=v['tile'] and v['title']==v['text']
                r[f'{w}: באריח – "מול מי" בשורה נפרדת עם 🏢 ("{v["vs"]}")']='🏢' in v['vs'] and 'מול גזברות העירייה' in v['vs'] and v['below']
                await peek(pg,'t1')
                full=await pg.evaluate("()=>{const b=document.querySelector('#view .twin #task-t1 .txt bdi');return b?b.textContent:''}")
                r[f'{w}: בכרטיס המלא הכותרת עם "מול מי", כמו קודם']='מול גזברות העירייה' in full
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T157 נכשל:',bad)
            res['T157 באריח: הנושא לבד, ו"מול מי" בשורה נפרדת עם 🏢 (ה2)']= not bad
            await b.close()
    except Exception as e:
        print('T157 קרס:',str(e)[:400]); res['T157 באריח: הנושא לבד, ו"מול מי" בשורה נפרדת עם 🏢 (ה2)']=False
    await visual_late.run(H,res)
    await dom_drag.run(H,res)
    await visual_292b.run(H,res)
    for k,v in res.items(): print('✓' if v else '✗',k)
    return all(res.values())
sys.exit(0 if asyncio.run(main(sys.argv[1])) else 1)
