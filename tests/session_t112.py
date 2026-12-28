import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T112 (IMP-346, שלב 5): שחזור מגיבוי – רשומות לא תקינות לא נכנסות ומוצגות; קובץ חלקי – אזהרה; מה שהורדת ממנו את הסימון לא נוסף;
    # משימה קיימת שסימנת חוזרת למצב שבגיבוי, נשמרת לפניה גרסה קודמת, ושדה שנראה כמו סיסמה נשאר כמו עכשיו; כשל בשמירת המספר הגבוה לא נספר כרשומה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        BK="""()=>{const T=['t0','t1','t2','t3','t4','t5','t6','t7','t8','t9','t10','t11','tin'].map(i=>window.__get('tasks',i)), C=['c1','c2','c3'].map(i=>window.__get('contacts',i));
          T[1].text='טקסט ישן מהגיבוי'; T[2].text='נושא ישן 2'; T[2].details='קוד כניסה Qz7test9Xk';
          T.push({id:'tz',num:30,text:'משימה שנמחקה',status:'open',contact_ids:['cz']},{id:'bad one',text:'x'},{id:'tb2',num:-3,text:'y'},{id:'tb3',text:'z',stages:'abc'},5,{id:'tz',num:31,text:'כפול'},{id:'tw',num:30,text:'מספר כפול בקובץ'});
          C.push({id:'cz',name:'איש קשר שנמחק'});
          return JSON.stringify({kind:'CRM backup',schema_version:1,made:new Date().toISOString(),counts:{tasks:99,contacts:4},meta:{last_num:40},tasks:T,contacts:C})}"""
        PICK="(k)=>{const l=[...document.querySelectorAll('#restbody .rpick')].find(x=>x.textContent.includes(k)); const i=l&&l.querySelector('input'); if(!i) return false; i.click(); return i.checked}"
        for w in (1400,390):
            pg,eq=await page(b,H,w=w)
            bk=(await pg.evaluate(BK)).encode()
            await pg.evaluate("()=>{window.__w=[]}")
            await pg.set_input_files('#restore-in',files=[{'name':'b.json','mimeType':'application/json','buffer':bk}]); await pg.wait_for_timeout(300)
            txt=await pg.inner_text('#restbody')
            r[f'{w}: אזהרה על קובץ חלקי']='ייתכן שהקובץ לא נשמר עד הסוף' in txt
            r[f'{w}: 5 רשומות לא תקינות מוצגות']='5 רשומות בקובץ לא תקינות ולא יתווספו' in txt and 'מזהה לא תקין' in txt and 'מופיע פעמיים בקובץ' in txt
            r[f'{w}: מספר שכפול בקובץ לא נוסף']='מספר כפול בקובץ' in await pg.text_content('#restbody') and '1 משימות לא יתווספו' in txt  # הרשימה סגורה – inner_text לא כולל אותה
            r[f'{w}: ליד משימה ששונתה כתוב מה שונה']='שונה: נושא' in txt
            r[f'{w}: כפתור מתחיל עם 2']=(await pg.inner_text('#rest-go')).strip()=='➕ הוסף את החסרים (2)'
            r[f'{w}: לכל סימון יש מזהה']=await pg.evaluate("()=>[...document.querySelectorAll('#restbody input')].every(x=>/^HDR-7[12]$/.test(x.dataset.cid||''))")
            r[f'{w}: הסרת סימון מאיש הקשר']=await pg.evaluate(PICK,'איש קשר שנמחק') is False
            r[f'{w}: סימון משימה 2 ו-3 להחזרה']=await pg.evaluate(PICK,'#2 ') and await pg.evaluate(PICK,'#3 ')
            r[f'{w}: הכפתור סופר את מה שסומן']=(await pg.inner_text('#rest-go')).strip()=='♻️ שחזר את מה שסימנת (3)'
            ov=await pg.evaluate("()=>{const B=document.querySelector('#restwin .logbox').getBoundingClientRect();return B.right<=innerWidth+1&&B.left>=-1&&[...document.querySelectorAll('#restwin .logbox *')].every(e=>{const q=e.getBoundingClientRect();return !q.width||(q.left>=B.left-1&&q.right<=B.right+1)})}")
            r[f'{w}: בלי חריגה']=ov
            r[f'{w}: לפני האישור לא נכתב כלום']=await pg.evaluate("()=>!(window.__w||[]).length")
            await pg.click('#rest-go'); await pg.wait_for_timeout(600)
            W=await pg.evaluate("()=>(window.__w||[]).map(x=>[x[0],x[1],x[2],x[1]==='versions'?null:x[3]])")
            sets=sorted((x[1],x[2]) for x in W if x[0]=='set' and x[1]!='versions')
            r[f'{w}: נוספה רק המשימה (ואיש הקשר לא)']=sets==[('meta','numbers'),('tasks','tz')]
            ups={x[2]:x[3] for x in W if x[0]=='update' and x[1]=='tasks'}
            r[f'{w}: משימה 2 חזרה לנושא שבגיבוי']=ups.get('t1')=={'text':'טקסט ישן מהגיבוי'}
            r[f'{w}: במשימה 3 שדה שנראה כמו סיסמה לא נכתב']=ups.get('t2')=={'text':'נושא ישן 2'}
            r[f'{w}: נשמרה גרסה קודמת לפני ההחזרה']=sorted(x[2] for x in W if x[0]=='set' and x[1]=='versions')==['t1','t2']
            r[f'{w}: שום רשומה לא תקינה לא נכתבה']=not any(x[2] in ('bad one','tb2','tb3','tw') for x in W)
            tt=await pg.inner_text('#toast')
            r[f'{w}: ההודעה סופרת נכון']='נוספו 1.' in tt and '2 משימות הוחזרו' in tt and 'סיסמה נשארו כמו עכשיו' in tt
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        # כשל בשמירת המספר הגבוה: נוספו 2 (המשימה ואיש הקשר), והכשל מוצג לחוד ולא נספר כרשומה
        pg,eq=await page(b,H,w=1400)
        bk=(await pg.evaluate(BK)).encode()
        await pg.evaluate("()=>{window.__w=[]; window.__failSet=(n)=>n==='meta'}")
        await pg.set_input_files('#restore-in',files=[{'name':'b.json','mimeType':'application/json','buffer':bk}]); await pg.wait_for_timeout(300)
        await pg.click('#rest-go'); await pg.wait_for_timeout(500)
        tt=await pg.inner_text('#toast')
        r['כשל במספר הגבוה: נוספו 2, והכשל לחוד']='נוספו 2.' in tt and 'המספר הגבוה של המשימות לא נשמר' in tt and 'חלק לא נשמרו' not in tt
        r['כשל במספר הגבוה: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T112 נכשל:',bad)
        res['T112 שחזור מגיבוי: בדיקת הקובץ, ספירה נכונה, החזרת משימה למצב שבגיבוי (IMP-346)']= not bad
        await b.close()
