import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T133 (דיווח היזם 20/12, #14 שורה 21; תור הכלי ב3): כמה קבצים בבת אחת – הכרטיס לא נסגר ונפתח בין קובץ לקובץ.
    # כל הקבצים נוספים, ברישום אחד של המשימה (לא רישום וציור מחדש לכל קובץ), וחלק הקבצים נשאר פתוח, בכרטיס ובחלון העריכה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            F=[{'name':f'קובץ {i}.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'} for i in (1,2,3)]
            for where in ('card','editor'):
                pg,eq=await page(b,H,w=1400); await tab(pg,'כל הפתוחות')
                if where=='card':
                    await peek(pg,'t0'); B='#task-t0'
                    await pg.locator(B+' .foldbtn.ff').click(); await pg.wait_for_timeout(200)
                else:
                    await edit(pg,'#task-t0',0); await pg.wait_for_timeout(500); B='.twin'
                    await pg.locator(B+' .efold .foldbtn.ff').click(); await pg.wait_for_timeout(200)
                n0=await pg.evaluate("()=>((window.__get('tasks','t0')||{}).files||[]).length")
                await pg.evaluate("()=>{window.__w=[]; window.__redraw=0; const v=document.getElementById('view'); new MutationObserver(m=>{for(const x of m) for(const n of x.removedNodes) if(n.nodeType===1&&(n.id==='task-t0'||n.querySelector&&n.querySelector('.fibox'))) window.__redraw++}).observe(document.body,{childList:true,subtree:true})}")
                await pg.set_input_files('#cfi-in-t0',files=F); await pg.wait_for_timeout(1200)
                st=await pg.evaluate("()=>({n:((window.__get('tasks','t0')||{}).files||[]).length,w:(window.__w||[]).filter(x=>x[1]==='tasks'&&x[2]==='t0'&&x[3]&&x[3].files).length,rd:window.__redraw})")
                r[f'{where}: שלושת הקבצים נוספו ({n0} ← {st["n"]})']=st['n']==n0+3
                r[f'{where}: רישום אחד של המשימה, לא אחד לכל קובץ (נמצאו {st["w"]})']=st['w']==1
                r[f'{where}: הכרטיס לא נבנה מחדש בין קובץ לקובץ (נבנה {st["rd"]} פעמים, 3 קבצים)']=st['rd']<len(F)
                r[f'{where}: חלק הקבצים נשאר פתוח']=await pg.locator(B+' .fibox').count()>=1
                if where=='card':  # הבודק העצמאי (#14, דוח #53): קובץ שלא נשמר מופיע בהודעה האחרונה, עם השם והסיבה
                    await pg.set_input_files('#cfi-in-t0',files=[{'name':'עוד.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'},{'name':'טופס.docx','mimeType':'application/octet-stream','buffer':b'PK'}]); await pg.wait_for_timeout(900)
                    tt=await pg.evaluate("()=>{const t=document.getElementById('toast');return t?t.innerText:''}")
                    r[f'card: ההודעה האחרונה אומרת שקובץ אחד לא נוסף ולמה (נמצא: {tt[:60]})']='טופס.docx' in tt and 'סוג קובץ' in tt
                    # הבודק העצמאי (#14, דוח #53 שני): ההודעה הקופצת מימין לשמאל, כדי שהודעה שמתחילה במספר לא תוצג עם המספר בסוף. צילום לתיאור ה-PR.
                    dr=await pg.evaluate("()=>{const t=document.getElementById('toast-msg');return t?getComputedStyle(t).direction:''}")
                    r[f'card: ההודעה הקופצת מימין לשמאל ({dr})']=dr=='rtl'
                    try: await pg.locator('#toast').screenshot(path='tests/proof_t133_toast.png')
                    except Exception: pass
                r[f'{where}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T133 נכשל:',bad)
            res['T133 כמה קבצים בבת אחת: רישום אחד והכרטיס לא נסגר ונפתח בין קובץ לקובץ (ב3)']= not bad
            await b.close()
    except Exception as e:
        print('T133 קרס:',str(e)[:400]); res['T133 כמה קבצים בבת אחת: רישום אחד והכרטיס לא נסגר ונפתח בין קובץ לקובץ (ב3)']=False
    # T144 (היזם 20/12, #14 שורה 20; תור הכלי ה5): "TSK-54 ו-TSK-49 לא מיושרים, והמרחק ביניהם משתנה". בחלק הקבצים, בכרטיס ובחלון המשימה,
    # כפתור ההורדה (⬇️) ופח ההוצאה (🗑️) באותו מקום בכל שורה, ובאותו מרחק זה מזה, בלי קשר לאורך שם הקובץ.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            F=[{'name':'א.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'},{'name':'מסמך עם שם ארוך מאוד לבדיקת היישור של הכפתורים.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'}]
            G="""(B)=>[...document.querySelectorAll(B+' .fibox .lrow')].filter(e=>e.getClientRects().length).map(row=>{const d=row.querySelector('.fdown'),x=row.querySelector('.lkdel');
              if(!d||!x)return null;const a=d.getBoundingClientRect(),c=x.getBoundingClientRect();return [Math.round(a.left),Math.round(c.left),Math.round(Math.abs(c.left-a.right))]})"""
            for w in (1400,390):
                for where in ('card','editor'):
                    pg,eq=await page(b,H,w=w); await tab(pg,'כל הפתוחות')
                    if where=='card':
                        await peek(pg,'t0'); await pg.wait_for_timeout(300); B='#view .twin li.item.cardrow'
                    else:
                        await edit(pg,'#task-t0',0); await pg.wait_for_timeout(500); B='.twin .efold'
                    FF=B+' .foldbtn.ff'
                    await pg.evaluate("(s)=>{const f=document.querySelector(s);if(f)f.click()}",FF); await pg.wait_for_timeout(250)
                    await pg.set_input_files('#cfi-in-t0',files=F); await pg.wait_for_timeout(1000)
                    await pg.evaluate("(s)=>{const f=document.querySelector(s);if(f&&f.getAttribute('aria-expanded')==='false')f.click()}",FF); await pg.wait_for_timeout(250)
                    v=[x for x in await pg.evaluate(G,B) if x]
                    # צילום חלק הקבצים לתיאור ה-PR (לפני ואחרי), נשמר בתוצאות הריצה (demo-and-screenshots). נתוני בדיקה בלבד.
                    try: await pg.locator(B+' .fibox').first.screenshot(path=f'tests/proof_t144_{w}_{where}.png')
                    except Exception: pass
                    r[f'{w} {where}: שתי שורות קבצים ({len(v)})']=len(v)>=2
                    if len(v)>=2:
                        r[f'{w} {where}: ⬇️ באותו מקום בכל שורה ({[x[0] for x in v]})']=max(x[0] for x in v)-min(x[0] for x in v)<=2
                        r[f'{w} {where}: 🗑️ באותו מקום בכל שורה ({[x[1] for x in v]})']=max(x[1] for x in v)-min(x[1] for x in v)<=2
                        r[f'{w} {where}: אותו מרחק ביניהם ({[x[2] for x in v]})']=max(x[2] for x in v)-min(x[2] for x in v)<=2
                    r[f'{w} {where}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T144 נכשל:',bad)
            res['T144 כפתורי הקובץ (⬇️, 🗑️) באותו מקום ובאותו מרחק בכל שורה (ה5, TSK-54, TSK-49)']= not bad
            await b.close()
    except Exception as e:
        print('T144 קרס:',str(e)[:400]); res['T144 כפתורי הקובץ (⬇️, 🗑️) באותו מקום ובאותו מרחק בכל שורה (ה5, TSK-54, TSK-49)']=False
