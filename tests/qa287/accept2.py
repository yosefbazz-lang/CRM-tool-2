# בדיקת קבלה עצמאית, סבב שני (22/12/2026): #48, #52, #53, #54, #56, ובדיקה חוזרת של #51.
# נכתבה בידי הבודק העצמאי, Claude (qa-287), שלא בנה אף אחד מהתיקונים. נתוני הדגמה בלבד (tests/stub.js). לא נוגעת בכלי החי.
# python3 accept.py <stub.js> <out-dir> <name=index.html> ...   (השם הראשון הוא "לפני" = main)
# כל תרחיש רץ על main (לפני), על ה-PR שלו (אחרי) ועל מיזוג ניסיון של חמשתם יחד (משולב), ברוחב 390 וברוחב 1280.
import asyncio, json, os, sys, re
from playwright.async_api import async_playwright

STUB = open(sys.argv[1], encoding='utf-8').read()
OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
VERS = [a.split('=', 1) for a in sys.argv[3:]]
HTML = {n: open(p, encoding='utf-8').read() for n, p in VERS}
R = []  # גרסה, רוחב, PR, תרחיש, בדיקה, עבר, פרט
def rec(v, w, pr, sc, name, ok, det=''):
    R.append({'v': v, 'w': w, 'pr': pr, 'sc': sc, 'name': name, 'ok': bool(ok), 'det': str(det)[:300]})

def inject(H, pre=''):
    return H.replace('<script id="src0-s">', '<script>' + pre + STUB + '</script><script id="src0-s">', 1)

async def newpage(b, H, w, dark=False, pre=''):
    ctx = await b.new_context(viewport={'width': w, 'height': 844 if w < 500 else 900}, color_scheme='dark' if dark else 'light')
    pg = await ctx.new_page(); errs = []; dialogs = []; navs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_FAILED' not in m.text else None)
    async def on_dialog(d):
        dialogs.append(d.type + ':' + d.message)
        await d.dismiss()
    pg.on('dialog', lambda d: asyncio.ensure_future(on_dialog(d)))
    pg.on('popup', lambda p: navs.append('popup:' + p.url))
    body = inject(H, pre)
    async def route(r):
        u = r.request.url
        if u.startswith('https://t.test/app'): await r.fulfill(body=body, content_type='text/html')
        else:
            if r.request.is_navigation_request(): navs.append('nav:' + u)
            await r.abort()
    await pg.route('**/*', route)
    await pg.goto('https://t.test/app'); await pg.wait_for_timeout(800)
    pg._qa = {'errs': errs, 'dialogs': dialogs, 'navs': navs, 'ctx': ctx}
    return pg

async def close(pg): await pg._qa['ctx'].close()
async def has(pg, s): return await pg.locator(s).count() > 0
async def shot(pg, v, w, name, full=False):
    try: await pg.screenshot(path=os.path.join(OUT, f'{v}-{w}-{name}.png'), full_page=full)
    except Exception as e: rec(v, w, '-', 'צילום', name, False, e)
async def tab(pg, name):
    await pg.evaluate("()=>{for(const s of ['#view .csplit.open .cpane>.xclose','#view .twin.tpeek .tw-x']){const x=document.querySelector(s);if(x)x.click()}}")
    await pg.click(f'#tabs button:has-text("{name}")'); await pg.wait_for_timeout(400)
GET = "([c,i])=>window.__get(c,i)"
async def get(pg, c, i): return await pg.evaluate(GET, [c, i])
def noerr(pg): return [e for e in pg._qa['errs']]


# ===== סבב שני: #48, #52, #53, #54, #56, ובדיקה חוזרת של #51 =====
async def open_edit(pg, tid='t1'):
    await tab(pg, 'כל הפתוחות')
    await pg.locator(f'#view #task-{tid} .bopen').first.click(); await pg.wait_for_timeout(600)
    return await has(pg, '#edit-text')
async def csel(pg, cid): await pg.evaluate("(i)=>{const r=document.getElementById('crow-'+i);if(r)r.click()}", cid); await pg.wait_for_timeout(300)
async def type_into(pg, sel, txt):
    await pg.click(sel); await pg.keyboard.press('Control+A'); await pg.keyboard.press('Delete'); await pg.keyboard.type(txt, delay=4)
async def blur(pg): await pg.evaluate("()=>{const a=document.activeElement;if(a&&a.blur)a.blur()}"); await pg.wait_for_timeout(150)
C = '#view .twin li.item.cardrow'

# ---------------- #48: "שמור" בטופס איש קשר לא דורס שדה שהגיע מהמייל ----------------
async def open_cform(pg, cid):
    await tab(pg, 'אנשי קשר'); await csel(pg, cid)
    card = f'#view #ccard-{cid}'
    if await has(pg, card + ' .foldbtn.fa[aria-expanded="false"]'): await pg.click(card + ' .foldbtn.fa'); await pg.wait_for_timeout(250)
    if await has(pg, card + ' .edbtn'): await pg.locator(card + ' .edbtn').first.click(); await pg.wait_for_timeout(400)
    return await has(pg, '.cform #c-name')
async def cform_save(pg):
    await pg.locator('.cform .cf-save').first.click(); await pg.wait_for_timeout(800)
async def s48(b, v, H, w):
    P = '#48'
    S = 'א. מסך אנשי קשר: משנים שם, בינתיים מגיע מהמייל תפקיד, "שמור"'
    pg = await newpage(b, H, w)
    if await open_cform(pg, 'c2'):
        await type_into(pg, '.cform #c-name', 'משה כהן החדש'); await blur(pg)
        await pg.evaluate("()=>window.__remote('contacts','c2',{role:'תפקיד מהמייל'})"); await pg.wait_for_timeout(500)
        kept = await pg.evaluate("()=>(document.querySelector('.cform #c-name')||{}).value")
        rec(v, w, P, S, 'הטופס נשאר פתוח עם השם שהוקלד', kept == 'משה כהן החדש', kept)
        await cform_save(pg); c = await get(pg, 'contacts', 'c2')
        rec(v, w, P, S, 'השם החדש נשמר', c.get('name') == 'משה כהן החדש', c.get('name'))
        rec(v, w, P, S, 'התפקיד שהגיע מהמייל נשאר', c.get('role') == 'תפקיד מהמייל', c.get('role'))
        rec(v, w, P, S, 'הטלפון והדוא"ל לא נפגעו', c.get('phone') == '050-0000002' and c.get('email') == 'm@test.t', (c.get('phone'), c.get('email')))
        await shot(pg, v, w, '48-after-save')
    else: rec(v, w, P, S, 'טופס העריכה נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ב. אותו שדה השתנה גם במייל: מה שהמשתמש כתב נשמר'
    pg = await newpage(b, H, w)
    if await open_cform(pg, 'c2'):
        await type_into(pg, '.cform #c-role', 'התפקיד שלי'); await blur(pg)
        await pg.evaluate("()=>window.__remote('contacts','c2',{role:'תפקיד מהמייל'})"); await pg.wait_for_timeout(500)
        await cform_save(pg); c = await get(pg, 'contacts', 'c2')
        rec(v, w, P, S, 'נשמר מה שהמשתמש הקליד', c.get('role') == 'התפקיד שלי', c.get('role'))
    else: rec(v, w, P, S, 'טופס העריכה נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ג. בלי עדכון ברקע: עריכה רגילה, כולל מחיקת שדה'
    pg = await newpage(b, H, w)
    await pg.evaluate("()=>window.__remote('contacts','c2',{role:'תפקיד ישן',company:'חברה ישנה'})"); await pg.wait_for_timeout(300)
    if await open_cform(pg, 'c2'):
        await type_into(pg, '.cform #c-role', 'תפקיד חדש')
        await pg.click('.cform #c-company'); await pg.keyboard.press('Control+A'); await pg.keyboard.press('Delete'); await blur(pg)
        await cform_save(pg); c = await get(pg, 'contacts', 'c2')
        rec(v, w, P, S, 'התפקיד החדש נשמר, והחברה שנמחקה נשמרה ריקה', c.get('role') == 'תפקיד חדש' and not c.get('company'), (c.get('role'), c.get('company')))
        rec(v, w, P, S, 'הטופס נסגר', not await has(pg, '.cform #c-name'))
    else: rec(v, w, P, S, 'טופס העריכה נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ד. איש קשר חדש נשמר כרגיל'
    pg = await newpage(b, H, w)
    await tab(pg, 'אנשי קשר')
    await pg.evaluate("()=>{const x=document.querySelector('#view .csplit.open .cpane>.xclose');if(x)x.click()}"); await pg.wait_for_timeout(150)
    await pg.click('.cbar .btn.primary'); await pg.wait_for_timeout(400)
    if await has(pg, '.cform #c-name'):
        await type_into(pg, '.cform #c-name', 'איש קשר חדש לבדיקה'); await type_into(pg, '.cform #c-role', 'בודק')
        await cform_save(pg)
        nc = await pg.evaluate("()=>window.__all('contacts').find(c=>c.name==='איש קשר חדש לבדיקה')||null")
        rec(v, w, P, S, 'נוצר עם השם והתפקיד', bool(nc) and nc.get('role') == 'בודק', nc)
    else: rec(v, w, P, S, 'טופס איש קשר חדש נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ה. מתוך חלון העריכה של משימה (✏️ ליד איש הקשר): משנים שם, מגיע תפקיד מהמייל, "שמור"'
    pg = await newpage(b, H, w)
    await pg.evaluate("()=>window.__remote('tasks','t1',{contact_ids:['c2']})"); await pg.wait_for_timeout(300)
    if await open_edit(pg, 't1'):
        await pg.evaluate("()=>{const f=document.querySelector('.twin .efold .foldbtn.fc');if(f&&f.getAttribute('aria-expanded')!=='true')f.click()}"); await pg.wait_for_timeout(300)
        if await has(pg, '.ctside.ed .ctlinked .led'):
            await pg.locator('.ctside.ed .ctlinked .led').first.click(); await pg.wait_for_timeout(400)
        if await has(pg, '.ctside.ed .cform #c-name'):
            await type_into(pg, '.ctside.ed .cform #c-name', 'משה כהן מהחלון'); await blur(pg)
            await pg.evaluate("()=>window.__remote('contacts','c2',{role:'תפקיד מהמייל'})"); await pg.wait_for_timeout(500)
            if await has(pg, '.ctside.ed .cform #c-name'):
                await pg.locator('.ctside.ed .cform .cf-save').first.click(); await pg.wait_for_timeout(800)
                c = await get(pg, 'contacts', 'c2')
                rec(v, w, P, S, 'השם החדש נשמר והתפקיד מהמייל נשאר', c.get('name') == 'משה כהן מהחלון' and c.get('role') == 'תפקיד מהמייל', (c.get('name'), c.get('role')))
            else: rec(v, w, P, S, 'הטופס נשאר פתוח אחרי העדכון ברקע', False)
        else: rec(v, w, P, S, 'טופס איש הקשר נפתח מתחת לשורה שלו (✏️)', False)
        await shot(pg, v, w, '48-from-task')
    else: rec(v, w, P, S, 'חלון העריכה נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #52: "מול מי" במשימה מכרטיס איש קשר, ובמשימה קשורה ----------------
async def s52(b, v, H, w):
    P = '#52'
    S = 'א. "📋 משימה חדשה" בכרטיס איש קשר'
    pg = await newpage(b, H, w); TX = 'משימה מכרטיס ' + str(w)
    await tab(pg, 'אנשי קשר'); await csel(pg, 'c2')
    ok = True
    for s in ('#view #ccard-c2 .foldbtn.ft', '#view #ccard-c2 .ct-tadd', '#view #ccard-c2 .addpop .cnewbtn'):
        if await has(pg, s): await pg.click(s); await pg.wait_for_timeout(250)
        else: ok = False
    if ok and await has(pg, '#cnew-c2'):
        await pg.fill('#cnew-c2', TX); await pg.press('#cnew-c2', 'Enter'); await pg.wait_for_timeout(900)
        t = await pg.evaluate("(x)=>window.__all('tasks').find(t=>t.text===x)||null", TX)
        rec(v, w, P, S, 'המשימה נוצרה ומקושרת לאיש הקשר', bool(t) and 'c2' in (t.get('contact_ids') or []), t and t.get('contact_ids'))
        rec(v, w, P, S, '"מול מי" נשמר כאיש הקשר', bool(t) and t.get('vs_id') == 'c2', t and t.get('vs_id'))
        shown = await pg.evaluate("()=>{const e=document.querySelector('.twin .vspick .fdd-v');return e?e.textContent.trim():null}")
        rec(v, w, P, S, 'בחלון העריכה שנפתח, "מול מי" מציג "משה כהן"', shown == 'משה כהן', shown)
        await shot(pg, v, w, '52-new-from-contact')
        S2 = 'ב. אפשר לנקות את "מול מי" ולשמור'
        if await has(pg, '.twin .vspick .fdd-x'):
            await pg.click('.twin .vspick .fdd-x'); await pg.wait_for_timeout(300)
            await pg.locator('.twin .ebar .btn.primary').first.click(); await pg.wait_for_timeout(800)
            t = await pg.evaluate("(x)=>window.__all('tasks').find(t=>t.text===x)||null", TX)
            rec(v, w, P, S2, '"מול מי" ריק אחרי ניקוי ושמירה, ואיש הקשר עדיין מקושר', bool(t) and not t.get('vs_id') and 'c2' in (t.get('contact_ids') or []), t and (t.get('vs_id'), t.get('contact_ids')))
        else: rec(v, w, P, S2, 'יש כפתור ניקוי ל"מול מי"', False, 'אין "מול מי" לנקות')
    else: rec(v, w, P, S, 'שדה המשימה החדשה בכרטיס נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    for people in (True, False):
        S = f'ג. "➕ משימה קשורה חדשה" {"עם" if people else "בלי"} "אנשי הקשר" מסומן'
        pg = await newpage(b, H, w); TX = ('קשורה עם' if people else 'קשורה בלי') + ' ' + str(w)
        await pg.evaluate("()=>window.__remote('tasks','t2',{vs_id:'c3'})"); await pg.wait_for_timeout(300)
        if await open_edit(pg, 't2'):
            if await has(pg, '.twin .efold .foldbtn.fr'): await pg.locator('.twin .efold .foldbtn.fr').click(); await pg.wait_for_timeout(300)
            ad = pg.locator('.twin .efold .cbox .addmenu-btn, .twin .efold .cbox button:has-text("הוסף")').first
            if await ad.count(): await ad.click(); await pg.wait_for_timeout(200)
            if await has(pg, '#newrel-open'):
                await pg.locator('#newrel-open').click(); await pg.wait_for_timeout(300)
                await pg.fill('#newrel-text', TX)
                if not people: await pg.uncheck('#newrel-people')
                await pg.click('#newrel-go'); await pg.wait_for_timeout(1000)
                t = await pg.evaluate("(x)=>window.__all('tasks').find(t=>t.text===x)||null", TX)
                rec(v, w, P, S, 'המשימה הקשורה נוצרה', bool(t))
                if people: rec(v, w, P, S, '"מול מי" הועתק מהמשימה המקורית', bool(t) and t.get('vs_id') == 'c3', t and t.get('vs_id'))
                else: rec(v, w, P, S, '"מול מי" לא הועתק (כמו אנשי הקשר)', bool(t) and not t.get('vs_id') and not t.get('contact_ids'), t and (t.get('vs_id'), t.get('contact_ids')))
                o = await get(pg, 'tasks', 't2')
                rec(v, w, P, S, 'המשימה המקורית לא השתנתה ב"מול מי"', o.get('vs_id') == 'c3', o.get('vs_id'))
            else: rec(v, w, P, S, 'הכפתור "משימה קשורה חדשה" נמצא', False)
        else: rec(v, w, P, S, 'חלון העריכה נפתח', False)
        rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #53: כמה קבצים בבת אחת ----------------
WATCH = """()=>{window.__w=[]; window.__rd=0; new MutationObserver(m=>{for(const x of m) for(const n of x.removedNodes) if(n.nodeType===1&&(n.id==='task-t0'||(n.querySelector&&n.querySelector('.fibox')))) window.__rd++}).observe(document.body,{childList:true,subtree:true})}"""
async def s53(b, v, H, w):
    P = '#53'
    for where in ('card', 'editor'):
        for mix in (False, True):
            S = f'{"א" if where=="card" else "ב"}{"2" if mix else ""}. שלושה קבצים בבת אחת, {"בכרטיס המשימה" if where=="card" else "בחלון העריכה"}' + (' (האמצעי מסוג שלא נשמר)' if mix else '')
            F = [{'name': 'קובץ 1.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4 a'},
                 ({'name': 'מסמך.docx', 'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'buffer': b'PK'} if mix else {'name': 'תמונה.png', 'mimeType': 'image/png', 'buffer': b'\x89PNG\r\n'}),
                 {'name': 'קובץ 3.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4 c'}]
            want = 2 if mix else 3
            pg = await newpage(b, H, w); await tab(pg, 'כל הפתוחות')
            if where == 'card':
                await pg.evaluate("()=>{const li=document.getElementById('task-t0');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
                if await has(pg, C + ' .foldbtn.ff'): await pg.locator(C + ' .foldbtn.ff').first.click(); await pg.wait_for_timeout(250)
                box = C
            else:
                await pg.locator('#view #task-t0 .bopen').first.click(); await pg.wait_for_timeout(600)
                if await has(pg, '.twin .efold .foldbtn.ff'): await pg.locator('.twin .efold .foldbtn.ff').first.click(); await pg.wait_for_timeout(250)
                await type_into(pg, '#edit-text', 'נושא שלא נשמר עדיין'); await blur(pg)
                box = '.twin'
            n0 = len((await get(pg, 'tasks', 't0')).get('files') or [])
            if not await has(pg, '#cfi-in-t0'): rec(v, w, P, S, 'כפתור הוספת קובץ קיים', False); await close(pg); continue
            await pg.evaluate(WATCH)
            toasts = []
            await pg.expose_function('__qaToast', lambda t: toasts.append(t))
            await pg.evaluate("()=>{const m=document.getElementById('toast-msg'); new MutationObserver(()=>window.__qaToast(m.textContent)).observe(m,{childList:true,characterData:true,subtree:true})}")
            await pg.set_input_files('#cfi-in-t0', files=F); await pg.wait_for_timeout(1500)
            t = await get(pg, 'tasks', 't0')
            st = await pg.evaluate("()=>({w:(window.__w||[]).filter(x=>x[1]==='tasks'&&x[2]==='t0'&&x[3]&&x[3].files).length, rd:window.__rd})")
            names = [f['name'] for f in (t.get('files') or [])]
            rec(v, w, P, S, f'נוספו {want} קבצים', len(names) == n0 + want and 'קובץ 3.pdf' in names and 'קובץ 1.pdf' in names, names)
            rec(v, w, P, S, 'נרשם במשימה פעם אחת, לא פעם לכל קובץ', st['w'] == 1, st)
            rec(v, w, P, S, 'הכרטיס לא נבנה מחדש בין קובץ לקובץ', st['rd'] <= 1, st)
            rec(v, w, P, S, 'חלק הקבצים נשאר פתוח ומציג את הקבצים', await pg.locator(box + ' .fibox').count() >= 1)
            last = await pg.evaluate("()=>document.getElementById('toast-msg').textContent")
            if mix: rec(v, w, P, S, 'נאמר מה לא נשמר, וההודעה האחרונה אומרת כמה נוספו', any('מסמך.docx' in x for x in toasts) and ('2 קבצים' in last), {'כל ההודעות': toasts[-6:], 'אחרונה': last})
            else: rec(v, w, P, S, 'ההודעה האחרונה אומרת שנוספו 3 קבצים', '3 קבצים' in last, last)
            if where == 'editor':
                val = await pg.evaluate("()=>(document.getElementById('edit-text')||{}).value")
                rec(v, w, P, S, 'הנושא שהוקלד בחלון ועוד לא נשמר נשאר', val == 'נושא שלא נשמר עדיין', val)
            await shot(pg, v, w, f'53-{where}{"-mix" if mix else ""}')
            rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ג. קובץ אחד: מתנהג כמו קודם'
    pg = await newpage(b, H, w); await tab(pg, 'כל הפתוחות')
    await pg.evaluate("()=>{const li=document.getElementById('task-t0');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
    if await has(pg, C + ' .foldbtn.ff'): await pg.locator(C + ' .foldbtn.ff').first.click(); await pg.wait_for_timeout(250)
    n0 = len((await get(pg, 'tasks', 't0')).get('files') or [])
    await pg.set_input_files('#cfi-in-t0', files=[{'name': 'יחיד.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4 x'}]); await pg.wait_for_timeout(1000)
    t = await get(pg, 'tasks', 't0'); last = await pg.evaluate("()=>document.getElementById('toast-msg').textContent")
    rec(v, w, P, S, 'הקובץ נוסף וההודעה נותנת את שמו', len(t.get('files') or []) == n0 + 1 and 'יחיד.pdf' in last, last)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #54: מצב תיקון על שם איש קשר בריבוע אנשי הקשר ----------------
BADCID = "()=>[...document.querySelectorAll('[data-cid]')].filter(e=>!/^[A-Z]{2,5}-\\d+$/.test(e.dataset.cid||'')||!e.dataset.cname||e.dataset.cname==='undefined').map(e=>(e.dataset.cid||'')+' '+(e.className||e.tagName)).slice(0,6)"
TIP = "()=>{const t=document.querySelector('.fixtip');return t&&!t.hidden?t.textContent.trim():null}"
async def s54(b, v, H, w):
    P = '#54'
    for where in ('card', 'editor'):
        S = f'{"א" if where=="card" else "ב"}. {"כרטיס המשימה" if where=="card" else "חלון העריכה"}: מצב תיקון על שם איש הקשר ועל ✏️, ואחר כך הפעולות עצמן'
        pg = await newpage(b, H, w)
        await pg.evaluate("()=>window.__remote('tasks','t1',{contact_ids:['c2']})"); await pg.wait_for_timeout(300)
        await tab(pg, 'כל הפתוחות')
        if where == 'card':
            await pg.evaluate("()=>{const li=document.getElementById('task-t1');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
            await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
            R = '.ctside:not(.ed) .ctlinked'
        else:
            await pg.locator('#view #task-t1 .bopen').first.click(); await pg.wait_for_timeout(600)
            await pg.evaluate("()=>{const f=document.querySelector('.twin .efold .foldbtn.fc');if(f&&f.getAttribute('aria-expanded')!=='true')f.click()}"); await pg.wait_for_timeout(300)
            R = '.ctside.ed .ctlinked'
        n = await pg.locator(R + ' .lnbtn').count()
        rec(v, w, P, S, 'שם איש הקשר מופיע בריבוע', n > 0, n)
        if n:
            await pg.evaluate("()=>document.getElementById('fix-float-btn').click()")  # בטלפון החלון מכסה את הלשונית הצפה; await pg.wait_for_timeout(300)
            tips = {}
            for sel in ('.lnbtn', '.led'):
                if await has(pg, R + ' ' + sel):
                    await pg.locator(R + ' ' + sel).first.hover(); await pg.wait_for_timeout(250); tips[sel] = await pg.evaluate(TIP)
            rec(v, w, P, S, 'במצב תיקון: לשם ול-✏️ יש מזהה של רכיב ושם, בלי undefined', all(t and 'undefined' not in t and t.startswith('[') and not t.startswith('[c') for t in tips.values()) and len(tips) == 2, tips)
            bad = await pg.evaluate(BADCID)
            rec(v, w, P, S, 'בכל המסך אין רכיב מסומן בלי מזהה תקין', not bad, bad)
            await shot(pg, v, w, f'54-{where}-fixtip')
            await pg.evaluate("()=>document.getElementById('fix-float-btn').click()")  # בטלפון החלון מכסה את הלשונית הצפה; await pg.wait_for_timeout(300)
            # הפעולות עצמן, בלי מצב תיקון
            await pg.locator(R + ' .lnbtn').first.click(); await pg.wait_for_timeout(400)
            det = await pg.evaluate("(r)=>{const row=document.querySelector(r);const n=row&&row.nextElementSibling;return !!(n&&n.classList.contains('ced')&&n.querySelector('.ccard'))}", R)
            rec(v, w, P, S, 'לחיצה על השם פותחת את פרטי איש הקשר מתחת לשורה', det)
            await shot(pg, v, w, f'54-{where}-details')
            if det: await pg.locator(R + ' .lnbtn').first.click(); await pg.wait_for_timeout(300)
            if await has(pg, R + ' .led'):
                await pg.locator(R + ' .led').first.click(); await pg.wait_for_timeout(400)
                form = await pg.evaluate("(r)=>{const row=document.querySelector(r);const n=row&&row.nextElementSibling;return !!(n&&n.classList.contains('ced')&&n.querySelector('.cform #c-name'))}", R)
                rec(v, w, P, S, 'לחיצה על ✏️ פותחת את טופס איש הקשר מתחת לשורה', form)
                if form:
                    await pg.locator('.ced .cform .cf-cancel').first.click(); await pg.wait_for_timeout(300)
                    rec(v, w, P, S, '"ביטול" בטופס סוגר אותו', not await has(pg, '.ced .cform'))
        rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #56: מזהה לכל חלק באריח ----------------
CIDMAP = "()=>{const m={};document.querySelectorAll('[data-cid]').forEach(e=>{if(e.getBoundingClientRect().width){const k=e.dataset.cid;m[k]=(m[k]||0)+1}});return m}"
async def s56(b, v, H, w):
    P = '#56'
    S = 'א. מצב תיקון על חלקי אריח ב"כל הפתוחות"'
    pg = await newpage(b, H, w); await tab(pg, 'כל הפתוחות')
    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
    tips = {}
    for sel, want in (('.ccat', 'TSK-62'), ('.bnext', 'TSK-63'), ('.blastl', 'TSK-64'), ('.tdue', 'TSK-61')):
        loc = pg.locator(f'#view #task-t0 {sel}')
        if await loc.count():
            await loc.first.hover(); await pg.wait_for_timeout(250); tips[sel] = await pg.evaluate(TIP)
            rec(v, w, P, S, f'"{sel}" מראה את {want} ושם', bool(tips[sel]) and tips[sel].startswith('[' + want + ']') and len(tips[sel]) > len(want) + 4, tips[sel])
        else: rec(v, w, P, S, f'החלק {sel} קיים באריח', False)
    await pg.locator('#view #task-t0 .bnext').first.click(); await pg.wait_for_timeout(300)
    opened = await has(pg, '#view .twin.tpeek')
    rec(v, w, P, S, 'במצב תיקון, לחיצה על "הצעד הבא" לא פותחת את הכרטיס', not opened)
    await shot(pg, v, w, '56-fixmode-tile')
    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
    # בלי מצב תיקון: לחיצה על החלק פותחת את הכרטיס כרגיל
    await pg.evaluate("()=>{const li=document.getElementById('task-t0');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
    rec(v, w, P, S, 'בלי מצב תיקון, לחיצה על האריח פותחת את הכרטיס', await has(pg, '#view .twin.tpeek'))
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg))
    # ב. רשימת המזהים בשאר המסכים – תיעוד להשוואה בין הגרסאות
    S = 'ב. המזהים במסך הראשון, באנשי קשר ובחלון העריכה (להשוואה לפני ואחרי)'
    m = {}
    for tn in ('🏠', 'אנשי קשר'):
        await tab(pg, tn); await pg.wait_for_timeout(300); m[tn] = await pg.evaluate(CIDMAP)
    if await open_edit(pg, 't1'): m['עריכה'] = await pg.evaluate(CIDMAP)
    rec(v, w, P, S, 'נרשמו המזהים', True, json.dumps(m, ensure_ascii=False, sort_keys=True))
    bad = await pg.evaluate(BADCID)
    rec(v, w, P, S, 'בחלון העריכה אין רכיב מסומן בלי מזהה תקין', not bad, bad)
    await close(pg)

# ---------------- #51 (head חדש): התיאור של "⚙️ עוד" במצב תיקון ----------------
async def s51b(b, v, H, w):
    P = '#51'
    S = 'ה. במצב תיקון, התיאור של "⚙️ עוד" בלי "יומן שיפורים"'
    pg = await newpage(b, H, w)
    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
    await pg.locator('#more-btn').hover(); await pg.wait_for_timeout(250); t = await pg.evaluate(TIP)
    rec(v, w, P, S, 'התיאור לא מזכיר "יומן שיפורים"', bool(t) and 'יומן' not in t, t)
    await pg.click('#fix-float-btn'); await pg.wait_for_timeout(200)
    await pg.click('#more-btn'); await pg.wait_for_timeout(250)
    items = await pg.evaluate("()=>[...document.querySelectorAll('#more-pop button')].filter(b=>!b.hidden).map(b=>b.textContent.trim())")
    rec(v, w, P, S, 'התפריט בלי "יומן שיפורים"', not any('יומן' in x for x in items), items)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

async def screens(b, v, H, w):
    pg = await newpage(b, H, w)
    tabs = await pg.evaluate("()=>[...document.querySelectorAll('#tabs button')].map(b=>b.textContent.trim())")
    for i, tname in enumerate(tabs):
        await pg.evaluate("(i)=>{for(const s of ['#view .csplit.open .cpane>.xclose','#view .twin.tpeek .tw-x']){const x=document.querySelector(s);if(x)x.click()} document.querySelectorAll('#tabs button')[i].click()}", i); await pg.wait_for_timeout(500)
        st = await pg.evaluate("()=>({txt:((document.getElementById('brief')&&document.getElementById('brief').offsetParent?document.getElementById('brief').innerText:'')+(document.getElementById('view')?document.getElementById('view').innerText:'')).trim().length, sw:document.documentElement.scrollWidth<=innerWidth+1})")
        rec(v, w, 'כללי', 'מסכים ראשיים', f'לשונית "{tname[:18]}" נפתחת עם תוכן ובלי גלילה הצידה', st['txt'] > 0 and st['sw'], st)
        await shot(pg, v, w, f'screen-{i}')
    rec(v, w, 'כללי', 'מסכים ראשיים', 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

PLAN = {'#48': s48, '#52': s52, '#53': s53, '#54': s54, '#56': s56, '#51': s51b}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        base = VERS[0][0]
        for name, _ in VERS:
            H = HTML[name]
            prs = list(PLAN) if name in (base, 'combined') else [name.replace('pr', '#')]
            for w in (390, 1280):
                for pr in prs:
                    fn = PLAN.get(pr)
                    if not fn: continue
                    try: await fn(b, name, H, w)
                    except Exception as e: rec(name, w, pr, 'קריסה', 'התרחיש רץ עד הסוף', False, repr(e)[:300])
                if name in (base, 'combined'):
                    try: await screens(b, name, H, w)
                    except Exception as e: rec(name, w, 'כללי', 'קריסה', 'המסכים', False, repr(e)[:300])
        await b.close()
    json.dump(R, open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = ['| גרסה | רוחב | PR | תרחיש | בדיקה | תוצאה | פרט |', '|---|---|---|---|---|---|---|']
    for r in R: md.append(f"| {r['v']} | {r['w']} | {r['pr']} | {r['sc']} | {r['name']} | {'✓' if r['ok'] else '✗'} | {r['det'].replace('|','/').replace(chr(10),' ')[:160]} |")
    open(os.path.join(OUT, 'results.md'), 'w', encoding='utf-8').write('\n'.join(md))
    tot = {}
    for r in R: k = (r['v'], r['pr']); tot.setdefault(k, [0, 0]); tot[k][0 if r['ok'] else 1] += 1
    for k, (a, f) in sorted(tot.items()): print(k, 'עבר', a, 'נכשל', f)
    for r in R:
        if not r['ok']: print('✗', r['v'], r['w'], r['pr'], r['sc'][:40], '|', r['name'][:60], '|', r['det'][:200])
asyncio.run(main())
