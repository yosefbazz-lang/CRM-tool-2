# IMP-307 (בדיקת רוחב ב): צילומי מסך קבועים להשוואה – מוצאים שינוי שלא תוכנן.
# python3 tests/shots.py <index.html> <תיקייה>   – מצלם את כל המסכים לתיקייה (השעה קבועה: 08/12/2026 10:00)
# python3 tests/shots.py <index.html> <תיקייה> --sequential – המסלול הישן, רוחב אחרי רוחב (לבדיקה/השוואה)
# python3 tests/shots.py <index.html> --update    – מעדכן את tests/baseline (רק אחרי שינוי מתוכנן שאושר)
import asyncio,os,sys
from playwright.async_api import async_playwright
D=os.path.dirname(os.path.abspath(__file__))
STUB=open(os.path.join(D,'stub.js'),encoding='utf-8').read()
def html(p): return open(p,encoding='utf-8').read().replace('<script id="src0-s">','<script>'+STUB+'</script><script id="src0-s">',1)
# IMP-347: פס "בגרסה N השתנו" וסימוני השינוי מכובים בצילום (קודם הוסתר בלבד ותפס מקום, ובגללו נמחקו צילומי בסיס בכל גרסה)
CHG_OFF="(()=>{const g=Storage.prototype.getItem;Storage.prototype.getItem=function(k){return String(k).startsWith('chg-off-')?'1':g.call(this,k)}})()"
HIDE="#chg-banner{display:none!important}#fix-tab,.fixtab,#toast{visibility:hidden!important}*{caret-color:transparent!important;transition:none!important;animation:none!important}"
async def tab(pg,name): await pg.click(f'#tabs button:has-text("{name}")'); await pg.wait_for_timeout(300)
async def edit_contact(pg):
    await tab(pg,'אנשי קשר'); await pg.click('#crow-c2'); await pg.wait_for_timeout(200); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(150); await pg.click('#ccard-c2 .edbtn'); await pg.wait_for_timeout(300)
async def open_task(pg):
    await tab(pg,'כל הפתוחות'); await pg.locator('#view section.group li.item.cardrow .ccat').first.click(); await pg.wait_for_timeout(400); await pg.locator('#view .twin .bopen').first.click(); await pg.wait_for_timeout(600)  # 291
SCREENS=[('home',None),('all',lambda pg:tab(pg,'כל הפתוחות')),('contacts',lambda pg:tab(pg,'אנשי קשר')),('contact-form',edit_contact),('task',open_task)]
# IMP-317 (היזם 11/12: "א+ב, ועוד מצב סימון וכהה"): גם מצבים פתוחים – כל כפתור קיפול בחלון המשימה, כל לשונית בכרטיס, "＋ הוסף" פתוח,
# "⚡ פעולות" של איש קשר, מצב סימון, הודעה קופצת, ומצב כהה. מסך שלא נפתח (הכפתור חסר) – שגיאה, לא דילוג.
async def _click(pg,sel,i=0,wait=250):
    b=pg.locator(sel)
    if await b.count()<=i: raise Exception('לא נמצא: '+sel)
    await b.nth(i).click(); await pg.wait_for_timeout(wait)
def efold(c):
    async def f(pg): await open_task(pg); await _click(pg,f'.twin .efold .foldbtn.{c}')
    return f
async def peek(pg):
    # IMP-340: משימה ברשימה היא אריח; לחיצה עליו פותחת חלון עם הכרטיס המלא (הלשוניות)
    await tab(pg,'כל הפתוחות'); await _click(pg,'#view section.group li.item.cardrow.tile >> nth=0 >> .ccat',wait=300)
async def _card_tab(pg,i):
    await peek(pg); await _click(pg,'#view .twin li.item.cardrow .tstrip .ttab',i)
def ttab(i):
    async def f(pg): await _card_tab(pg,i)
    return f
async def card_add(pg):
    await peek(pg); card=pg.locator('#view .twin li.item.cardrow').first
    t=card.locator('.tstrip .ttab.fc')
    if not await t.count(): raise Exception('לא נמצא: לשונית אנשי קשר בכרטיס')
    await t.first.click(); await pg.wait_for_timeout(250)
    a=card.locator('.tarea .addmenu-btn')
    if not await a.count(): raise Exception('לא נמצא: "＋ הוסף" בלשונית')
    await a.first.click(); await pg.wait_for_timeout(300)
async def card_files(pg):
    # הבודק העצמאי (#14, דוח #63): בצילומי הבסיס לא היו קבצים, ולכן שינוי במראה של שורת קובץ לא נתפס. שני קבצים לדוגמה (שם קצר ושם ארוך), נתוני בדיקה בלבד
    await _card_tab(pg,5)
    F=[{'name':'א.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'},{'name':'מסמך עם שם ארוך מאוד לבדיקת היישור של הכפתורים.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 test'}]
    await pg.locator('#view .twin li.item.cardrow input[type=file]').first.set_input_files(files=F); await pg.wait_for_timeout(1000)
    await pg.evaluate("()=>{const t=document.querySelectorAll('#view .twin li.item.cardrow .tstrip .ttab')[5];if(t&&t.getAttribute('aria-selected')!=='true')t.click()}"); await pg.wait_for_timeout(300)
    # הבודק העצמאי (GPT, #14 7947910151... 7947911125): לפני הצילום – לוודא ששני הקבצים באמת נוספו ושתי שורות הקובץ מוצגות. אחרת הצילום היה של מסך ריק, ו-T80 הייתה ירוקה בלי לכסות את המקרה
    n=await pg.locator('#view .twin li.item.cardrow .fibox .lbody .lrow').count()
    if n!=2: raise Exception(f'בכרטיס צריכות להיות 2 שורות קובץ לפני הצילום, ויש {n}')
    await pg.evaluate("()=>{const t=document.getElementById('toast');if(t)t.hidden=true}")  # ההודעה על הקבצים לא נכנסת לצילום, כדי שהצילום לא ישתנה בגלל טקסט ההודעה
async def contact_acts(pg): await tab(pg,'אנשי קשר'); await _click(pg,'#crow-c2',wait=200); await _click(pg,'#ccard-c2 .foldbtn.fa',wait=200)
async def fixmode(pg): await pg.evaluate("()=>document.getElementById('fix-float-btn').click()"); await pg.wait_for_timeout(200)
async def toast_on(pg):
    await pg.add_style_tag(content='#toast{visibility:visible!important}'); await tab(pg,'כל הפתוחות'); await _click(pg,'#view li.item.cardrow .bdone',wait=400)  # הודעה אמיתית: "סיים" ו"בטל"
async def fix_task(pg): await open_task(pg); await fixmode(pg)
DARK={'color_scheme':'dark'}
SCREENS=SCREENS+[('task-'+c,efold(c)) for c in ('fa','fc','fl','fr','ff')]+[('card-tab%d'%i,ttab(i)) for i in range(6)]+[
    ('card-add',card_add),('card-files',card_files),('contact-acts',contact_acts),('fix-home',fixmode),('fix-task',fix_task),('toast',toast_on),
    ('dark-home',None,DARK),('dark-all',lambda pg:tab(pg,'כל הפתוחות'),DARK),('dark-task',open_task,DARK),('dark-contact-form',edit_contact,DARK)]
WIDTHS=(390,600,768,1024,1280,1800)  # IMP-347: שישה רוחבים (טלפון, טלפון גדול, טאבלט לאורך ולרוחב, מחשב קטן ורחב)
async def _shoot_width(b,H,out,w,errs):
    for sc in SCREENS:
        name,act=sc[0],sc[1]; opt=sc[2] if len(sc)>2 else {}
        pg=await b.new_page(viewport={'width':w,'height':900},**opt)
        await pg.clock.set_fixed_time('2026-12-08T10:00:00+02:00')
        await pg.add_init_script(CHG_OFF)
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.route('**/*', lambda r: r.fulfill(body=H,content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
        await pg.goto('https://t.test/app'); await pg.wait_for_timeout(700)
        await pg.add_style_tag(content=HIDE)
        try:
            if act: await act(pg)
        except Exception as e: errs.append(f'{name}-{w}: {e}')
        await pg.wait_for_timeout(200)
        await pg.screenshot(path=os.path.join(out,f'{name}-{w}.png'))
        await pg.close()
async def shoot(path,out,ws=WIDTHS,sequential=False):
    H=html(path); os.makedirs(out,exist_ok=True); errs=[]
    async with async_playwright() as p:
        kw={'executable_path':'/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') and not os.environ.get('PW_BUNDLED') else {}
        b=await p.chromium.launch(**kw)
        try:
            # כל רוחב הוא צילום עצמאי (עמוד חדש, שעה קבועה); שישה רוחבים במקביל במקום שישה ברצף.
            # --sequential משאיר את המסלול הישן לבדיקה/השוואה.
            if sequential:
                for w in ws: await _shoot_width(b,H,out,w,errs)
            else:
                await asyncio.gather(*(_shoot_width(b,H,out,w,errs) for w in ws))
        finally:
            await b.close()
    return errs
def diff(a,b):
    from PIL import Image,ImageChops
    A=Image.open(a).convert('RGB'); B=Image.open(b).convert('RGB')
    if A.size!=B.size: return 1.0
    r,g,b=ImageChops.difference(A,B).split(); d=ImageChops.lighter(ImageChops.lighter(r,g),b).point(lambda v:255 if v>16 else 0)  # הערוץ שהשתנה הכי הרבה
    return sum(1 for v in d.getdata() if v)/(A.size[0]*A.size[1])
if __name__=='__main__':
    flags={a for a in sys.argv[1:] if a.startswith('--')}; args=[a for a in sys.argv[1:] if not a.startswith('--')]
    path=args[0]; up='--update' in flags
    out=os.path.join(D,'baseline') if up else args[1]
    print(asyncio.run(shoot(path,out,sequential='--sequential' in flags)) or 'נשמר: '+out)
