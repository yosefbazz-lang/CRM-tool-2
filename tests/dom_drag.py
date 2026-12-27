"""T158: הוספת קובץ בגרירה לחלק הקבצים, בכרטיס ובחלון העריכה (בקשה 26).

הועברה מ-tests/test.py בלי שינוי בדיקה או בשם. test.py נשאר נקודת הכניסה היחידה.
"""

from playwright.async_api import async_playwright
from helpers import page, tab, peek, edit


async def run(H, res):
    # T158 (בקשת היזם 26, 20/12; שלב ז, D-042): הוספת קובץ בגרירה לחלק הקבצים – בכרטיס ובחלון העריכה.
    # גרירה של שני קבצים על חלק הקבצים מוסיפה את שניהם, ברישום אחד, כמו בחירה מהמחשב. בזמן הגרירה יש סימן שאפשר לשחרר.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for where in ('card','editor'):
                pg,eq=await page(b,H,w=1400); await tab(pg,'כל הפתוחות')
                if where=='card':
                    await peek(pg,'t0'); B='#task-t0'
                    await pg.locator(B+' .foldbtn.ff').click(); await pg.wait_for_timeout(200)
                else:
                    await edit(pg,'#task-t0'); await pg.wait_for_timeout(500); B='.twin'  # 291: דרך החלון
                    await pg.locator(B+' .efold .foldbtn.ff').click(); await pg.wait_for_timeout(200)
                n0=await pg.evaluate("()=>((window.__get('tasks','t0')||{}).files||[]).length")
                await pg.evaluate("()=>{window.__w=[]}")
                st=await pg.evaluate("""(B)=>{const box=document.querySelector(B+' .fibox'); if(!box) return {err:'אין חלק קבצים'};
                    const dt=new DataTransfer(); dt.items.add(new File(['%PDF-1.4 a'],'גרור 1.pdf',{type:'application/pdf'})); dt.items.add(new File(['%PDF-1.4 b'],'גרור 2.pdf',{type:'application/pdf'}));
                    const ov=new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:dt}); box.dispatchEvent(ov);
                    const mark=box.classList.contains('fdrop');
                    const dr=new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}); box.dispatchEvent(dr);
                    return {prevented:ov.defaultPrevented&&dr.defaultPrevented,mark,after:box.classList.contains('fdrop')}}""",B)
                await pg.wait_for_timeout(1200)
                n1=await pg.evaluate("()=>((window.__get('tasks','t0')||{}).files||[]).length")
                w=await pg.evaluate("()=>(window.__w||[]).filter(x=>x[1]==='tasks'&&x[2]==='t0'&&x[3]&&x[3].files).length")
                r[f'{where}: חלק הקבצים מקבל גרירה ({st})']=not st.get('err') and st.get('prevented')
                r[f'{where}: בזמן הגרירה יש סימן, ואחרי השחרור הוא נעלם']=bool(st.get('mark')) and not st.get('after')
                r[f'{where}: שני הקבצים נוספו ({n0} ← {n1})']=n1==n0+2
                r[f'{where}: רישום אחד של המשימה (נמצאו {w})']=w==1
                r[f'{where}: חלק הקבצים נשאר פתוח']=await pg.locator(B+' .fibox').count()>=1
                if where=='card':  # סבב 2 של בודק השימושיות: שחרור מחוץ לחלק הקבצים – הדפדפן לא פותח את הקובץ, ולא נוסף קובץ
                    n2=n1
                    o=await pg.evaluate("""()=>{const dt=new DataTransfer(); dt.items.add(new File(['%PDF-1.4 c'],'בחוץ.pdf',{type:'application/pdf'}));
                        const t=document.querySelector('#tabs')||document.body; const ov=new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:dt}); t.dispatchEvent(ov);
                        const dr=new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}); t.dispatchEvent(dr); return ov.defaultPrevented&&dr.defaultPrevented}""")
                    await pg.wait_for_timeout(600)
                    n3=await pg.evaluate("()=>((window.__get('tasks','t0')||{}).files||[]).length")
                    r['card: שחרור מחוץ לחלק הקבצים לא נפתח בדפדפן']=o
                    r['card: שחרור מחוץ לחלק הקבצים לא מוסיף קובץ']=n3==n2
                    r['card: הודעה איפה לשחרר']='חלק הקבצים' in (await pg.evaluate("()=>document.getElementById('toast').textContent"))
                r[f'{where}: בלי שגיאות']=not eq
                await pg.close()
            await b.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T158 נכשל:',bad)
        res['T158 הוספת קובץ בגרירה לחלק הקבצים, בכרטיס ובחלון העריכה (בקשה 26)']= not bad
    except Exception as e:
        print('T158 קרס:',e); res['T158 הוספת קובץ בגרירה לחלק הקבצים, בכרטיס ובחלון העריכה (בקשה 26)']=False
