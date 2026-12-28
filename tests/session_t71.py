import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T71 (IMP-298): שחזור מגיבוי – רק מוסיף. משימה ואיש קשר שחסרים נוספים עם המזהה שלהם, משימה ששונתה לא נדרסת, מספר תפוס לא נוסף, המספר הגבוה רק עולה; קובץ לא נכון – הודעה; 1800 ו-390 בלי חריגה
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in (1800,390):
            pg,eq=await page(b,H,w=w)
            has=await pg.evaluate("()=>!!document.getElementById('restore-btn')&&!!document.getElementById('restore-in')")
            r[f'{w}: יש כפתור שחזור']=has
            if not has: await pg.close(); continue
            await pg.evaluate("()=>{window.__dlOn=1}"); await pg.click('#more-btn'); await pg.wait_for_timeout(150)
            r[f'{w}: הכפתור ברשימת עוד']=await pg.is_visible('#restore-btn')
            await pg.click('#backup-btn'); await pg.wait_for_timeout(300)
            bk=json.loads(await pg.evaluate("()=>window.__dl[0].data"))
            t1=next(t for t in bk['tasks'] if t['id']=='t1'); t1['text']='טקסט ישן מהגיבוי'
            bk['tasks']+= [{'id':'tz','num':30,'text':'משימה שנמחקה','status':'open','contact_ids':['cz']},{'id':'tq','num':5,'text':'מספר תפוס','status':'open'}]
            bk['contacts'].append({'id':'cz','name':'איש קשר שנמחק'}); bk['meta']['last_num']=40
            await pg.evaluate("()=>{window.__w=[]}")
            await pg.set_input_files('#restore-in',files=[{'name':'b.json','mimeType':'application/json','buffer':json.dumps(bk).encode()}]); await pg.wait_for_timeout(300)
            txt=await pg.inner_text('#restbody')
            r[f'{w}: החלון מראה 1 משימה ו-1 איש קשר להוספה']='יתווספו 1 משימות' in txt and 'יתווספו 1 אנשי קשר' in txt
            r[f'{w}: מראה שונה ותפוס']='1 שונים מהגיבוי' in txt and '1 משימות לא יתווספו' in txt
            ov=await pg.evaluate("()=>{const B=document.querySelector('#restwin .logbox').getBoundingClientRect();return B.right<=innerWidth+1&&B.left>=-1&&[...document.querySelectorAll('#restwin .logbox *')].every(e=>{const q=e.getBoundingClientRect();return !q.width||(q.left>=B.left-1&&q.right<=B.right+1)})}")
            r[f'{w}: בלי חריגה']=ov
            await pg.screenshot(path=os.path.join(tempfile.gettempdir(),f't71_{w}.png'))
            r[f'{w}: לפני האישור לא נכתב כלום']=await pg.evaluate("()=>!(window.__w||[]).length")
            await pg.click('#rest-go'); await pg.wait_for_timeout(400)
            W=await pg.evaluate("()=>window.__w||[]")
            sets=[(x[1],x[2]) for x in W if x[0]=='set']
            r[f'{w}: נוספו בדיוק המשימה ואיש הקשר (ומספר)']=sorted(sets)==sorted([('tasks','tz'),('contacts','cz'),('meta','numbers')])
            r[f'{w}: בלי עדכון ובלי דריסה']=not any(x[0]!='set' for x in W)
            r[f'{w}: המספר הגבוה עלה ל-40']=any(x[1]=='meta' and x[3].get('last_num')==40 for x in W)
            r[f'{w}: החלון נסגר']=await pg.evaluate("()=>document.getElementById('restwin').hidden")
            await tab(pg,'כל הפתוחות'); r[f'{w}: המשימה מופיעה בכלי']=await pg.evaluate("()=>document.body.innerText.includes('משימה שנמחקה')")
            await pg.set_input_files('#restore-in',files=[{'name':'x.json','mimeType':'application/json','buffer':b'{"a":1}'}]); await pg.wait_for_timeout(200)
            r[f'{w}: קובץ לא נכון – הודעה, בלי כפתור הוספה']='אינו קובץ גיבוי' in await pg.inner_text('#restbody') and not await pg.is_visible('#rest-go')
            await pg.click('#rest-no')
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T71 נכשל:',bad)
        res['T71 שחזור מגיבוי: רק מוסיף, לא דורס, מספר תפוס לא נוסף (IMP-298)']= not bad
        await b.close()
