# בדיקת קבלה עצמאית, סבב שלישי (22/12/2026), התנהגות בלבד: #55, #57, #58, #59, #60, #61.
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


# ===== סבב שלישי (התנהגות בלבד): #55, #57, #58, #59, #60, #61 =====
async def csel(pg, cid): await pg.evaluate("(i)=>{const r=document.getElementById('crow-'+i);if(r)r.click()}", cid); await pg.wait_for_timeout(300)
async def type_into(pg, sel, txt):
    await pg.click(sel); await pg.keyboard.press('Control+A'); await pg.keyboard.press('Delete'); await pg.keyboard.type(txt, delay=4)
async def blur(pg): await pg.evaluate("()=>{const a=document.activeElement;if(a&&a.blur)a.blur()}"); await pg.wait_for_timeout(150)
async def open_edit(pg, tid='t1'):
    await tab(pg, 'כל הפתוחות')
    await pg.locator(f'#view #task-{tid} .bopen').first.click(); await pg.wait_for_timeout(600)
    return await has(pg, '#edit-text')
async def open_cform(pg, cid):
    await tab(pg, 'אנשי קשר'); await csel(pg, cid)
    card = f'#view #ccard-{cid}'
    if await has(pg, card + ' .foldbtn.fa[aria-expanded="false"]'): await pg.click(card + ' .foldbtn.fa'); await pg.wait_for_timeout(250)
    if await has(pg, card + ' .edbtn'): await pg.locator(card + ' .edbtn').first.click(); await pg.wait_for_timeout(400)
    return await has(pg, '.cform #c-name')
RECT = "(s)=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)]}"

# ---------------- #55: השדה הצף בגלילה ----------------
async def s55(b, v, H, w):
    P = '#55'
    for tn in ('כל הפתוחות', 'אנשי קשר'):
        S = f'א. גלילה למטה בלשונית "{tn}"'
        pg = await newpage(b, H, w, pre='window.__heavy=1;'); await tab(pg, tn)
        await pg.evaluate("()=>scrollTo(0,0)"); await pg.wait_for_timeout(200)
        r0 = await pg.evaluate(RECT, '#capture')
        await pg.mouse.wheel(0, 900); await pg.wait_for_timeout(500)
        st = await pg.evaluate("""()=>{const c=document.getElementById('cmd');const i=document.getElementById('capture').getBoundingClientRect();
          const h=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--cmdh'))||0;
          return {fl:c.classList.contains('floating'), i:[Math.round(i.left),Math.round(i.top),Math.round(i.right),Math.round(i.bottom)], cmdh:h, oh:c.offsetHeight, cb:Math.round(c.getBoundingClientRect().bottom), sw:document.documentElement.scrollWidth<=innerWidth+1, sy:Math.round(scrollY)}}""")
        rec(v, w, P, S, 'הפס צף למעלה אחרי גלילה', st['fl'], st)
        if w >= 1000: ok = r0 and abs(st['i'][0] - r0[0]) <= 2 and abs(st['i'][2] - r0[2]) <= 2
        else: ok = r0 and (st['i'][2] - st['i'][0]) >= (r0[2] - r0[0]) - 2
        rec(v, w, P, S, 'שדה ההקלדה לא מצטמצם' + (' ונשאר באותו מקום' if w >= 1000 else ''), ok, {'לפני': r0, 'אחרי': st['i']})
        rec(v, w, P, S, 'הגובה השמור לפס (--cmdh) שווה לגובה הפס הצף', abs(st['cmdh'] - st['oh']) <= 1, (st['cmdh'], st['oh']))
        rec(v, w, P, S, 'אין גלילה הצידה', st['sw'])
        await shot(pg, v, w, f'55-{"tasks" if tn=="כל הפתוחות" else "contacts"}-scrolled')
        # הקלדה בשדה הצף עובדת (חיפוש)
        await pg.click('#capture'); await pg.keyboard.type('ביטוח', delay=5); await pg.wait_for_timeout(600)
        res = await pg.evaluate("()=>{const r=document.getElementById('cmd-res');return r&&!r.hidden?r.innerText.trim().slice(0,80):''}")
        rec(v, w, P, S, 'הקלדה בשדה הצף מציגה תוצאות חיפוש', 'ביטוח' in res, res)
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>{document.activeElement&&document.activeElement.blur();scrollTo(0,0)}"); await pg.wait_for_timeout(500)
        back = await pg.evaluate("()=>{const c=document.getElementById('cmd');return {fl:c.classList.contains('floating'),pl:c.style.paddingLeft,w:c.style.width}}")
        r1 = await pg.evaluate(RECT, '#capture')
        rec(v, w, P, S, 'חזרה למעלה: הפס חוזר למקומו, בלי סגנון שנשאר', not back['fl'] and not back['pl'] and not back['w'] and r1 and r0 and abs(r1[0]-r0[0]) <= 2 and abs(r1[2]-r0[2]) <= 2, {'מצב': back, 'לפני': r0, 'אחרי': r1})
        rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #57: באנשי קשר, כרטיס לא נפתח לפני בחירה ----------------
async def s57(b, v, H, w):
    P = '#57'
    S = 'א. פתיחת "אנשי קשר" בלי לבחור'
    pg = await newpage(b, H, w); await tab(pg, 'אנשי קשר')
    st = await pg.evaluate("()=>{const p=document.querySelector('#view .cpane');const s=document.querySelector('#view .csplit');return {card:!!(p&&p.querySelector('.ccard')),hint:p?p.innerText.trim().slice(0,60):null,open:s?s.classList.contains('open'):null}}")
    rec(v, w, P, S, 'אין כרטיס פתוח של איש קשר', not st['card'], st)
    rec(v, w, P, S, 'במחשב: הנחיה לבחור איש קשר' if w >= 1000 else 'בטלפון: המגירה סגורה', (st['hint'] and 'בחר' in st['hint']) if w >= 1000 else not st['open'], st)
    await shot(pg, v, w, '57-contacts-start')
    S = 'ב. בחירה, סגירה, ושוב בחירה'
    await csel(pg, 'c2')
    st = await pg.evaluate("()=>{const p=document.querySelector('#view .cpane');return {name:p&&p.querySelector('.ccard .cname')?p.querySelector('.ccard .cname').textContent.trim():null}}")
    rec(v, w, P, S, 'בחירה ב"משה כהן" מציגה את הכרטיס שלו', st['name'] == 'משה כהן', st)
    if w < 1000:
        await pg.evaluate("()=>{const x=document.querySelector('#view .csplit.open .cpane>.xclose');if(x)x.click()}"); await pg.wait_for_timeout(300)
        rec(v, w, P, S, 'בטלפון, ✕ סוגר את המגירה', await pg.evaluate("()=>!document.querySelector('#view .csplit.open')"))
    await csel(pg, 'c3')
    st = await pg.evaluate("()=>{const p=document.querySelector('#view .cpane');return p&&p.querySelector('.ccard .cname')?p.querySelector('.ccard .cname').textContent.trim():null}")
    rec(v, w, P, S, 'בחירה באיש קשר אחר מציגה אותו', st == 'גזברות העירייה', st)
    S = 'ג. מחיקה של איש הקשר שנבחר'
    card = '#view #ccard-c3'
    if await has(pg, card + ' .foldbtn.fa[aria-expanded="false"]'): await pg.click(card + ' .foldbtn.fa'); await pg.wait_for_timeout(250)
    if await has(pg, card + ' .acts .trash'):
        await pg.locator(card + ' .acts .trash').first.click(); await pg.wait_for_timeout(800)
        st = await pg.evaluate("()=>{const p=document.querySelector('#view .cpane');const s=document.querySelector('#view .csplit');return {card:!!(p&&p.querySelector('.ccard')),open:s?s.classList.contains('open'):null}}")
        rec(v, w, P, S, 'אחרי מחיקה לא מוצג איש קשר אחר כאילו נבחר' + ('' if w >= 1000 else ', והמגירה סגורה'), not st['card'] and (w >= 1000 or not st['open']), st)
        await shot(pg, v, w, '57-after-delete')
        if await pg.locator('#toast-undo').is_visible():
            await pg.click('#toast-undo'); await pg.wait_for_timeout(800)
            rec(v, w, P, S, '"בטל" מחזיר את איש הקשר', await get(pg, 'contacts', 'c3') is not None)
    else: rec(v, w, P, S, 'כפתור מחיקה נמצא', False)
    S = 'ד. "+ איש קשר חדש" ועריכה עדיין נפתחים'
    await pg.evaluate("()=>{const x=document.querySelector('#view .csplit.open .cpane>.xclose');if(x)x.click()}"); await pg.wait_for_timeout(200)
    await pg.click('.cbar .btn.primary'); await pg.wait_for_timeout(400)
    rec(v, w, P, S, '"+ איש קשר חדש" פותח טופס', await has(pg, '.cform #c-name'))
    if await has(pg, '.cform .cf-cancel'): await pg.locator('.cform .cf-cancel').first.click(); await pg.wait_for_timeout(300)
    await close(pg)
    pg = await newpage(b, H, w)
    rec(v, w, P, S, '"ערוך" באיש קשר פותח טופס', await open_cform(pg, 'c2'))
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #58: בלי כפילויות בכרטיס איש קשר ----------------
async def s58(b, v, H, w):
    P = '#58'
    S = 'א. שם שכבר כולל את החברה: "משה כהן – בנק דמו", חברה "בנק דמו", תפקיד "פקיד"'
    pg = await newpage(b, H, w)
    await pg.evaluate("()=>{window.__remote('contacts','c2',{name:'משה כהן – בנק דמו',company:'בנק דמו',role:'פקיד'}); window.__remote('contacts','c1',{company:'חברת דמו',role:'לקוח'})}"); await pg.wait_for_timeout(400)
    await tab(pg, 'אנשי קשר')
    row = await pg.evaluate("()=>{const r=document.getElementById('crow-c2');return r?r.innerText.replace(/\\s+/g,' ').trim():null}")
    rec(v, w, P, S, 'בשורה ברשימה: "פקיד" מופיע, "בנק דמו" רק פעם אחת (בשם)', row and 'פקיד' in row and row.count('בנק דמו') == 1, row)
    await csel(pg, 'c2')
    sub = await pg.evaluate("()=>{const e=document.querySelector('#view #ccard-c2 .csub');return e?e.textContent.trim():null}")
    rec(v, w, P, S, 'בכרטיס: מתחת לשם רק "פקיד", בלי "בנק דמו" שוב', sub and 'פקיד' in sub and 'בנק דמו' not in sub, sub)
    await shot(pg, v, w, '58-contact-card')
    S = 'ב. איש קשר שהחברה לא בשם: "דוד לוי", חברה "חברת דמו"'
    row = await pg.evaluate("()=>{const r=document.getElementById('crow-c1');return r?r.innerText.replace(/\\s+/g,' ').trim():null}")
    await pg.evaluate("()=>{const x=document.querySelector('#view .csplit.open .cpane>.xclose');if(x)x.click()}"); await pg.wait_for_timeout(200)
    await csel(pg, 'c1')
    sub = await pg.evaluate("()=>{const e=document.querySelector('#view #ccard-c1 .csub');return e?e.textContent.trim():null}")
    rec(v, w, P, S, 'בכרטיס: התפקיד והחברה מופיעים כמו קודם', sub and 'לקוח' in sub and 'חברת דמו' in sub, sub)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ג. בריבוע אנשי הקשר של משימה: לחיצה על השם פותחת פרטים בלי לחזור על השם'
    for where in ('card', 'editor'):
        pg = await newpage(b, H, w)
        await pg.evaluate("()=>window.__remote('tasks','t1',{contact_ids:['c2']})"); await pg.wait_for_timeout(300); await tab(pg, 'כל הפתוחות')
        if where == 'card':
            await pg.evaluate("()=>{const li=document.getElementById('task-t1');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
            await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300); R_ = '.ctside:not(.ed) .ctlinked'
        else:
            await pg.locator('#view #task-t1 .bopen').first.click(); await pg.wait_for_timeout(600)
            await pg.evaluate("()=>{const f=document.querySelector('.twin .efold .foldbtn.fc');if(f&&f.getAttribute('aria-expanded')!=='true')f.click()}"); await pg.wait_for_timeout(300); R_ = '.ctside.ed .ctlinked'
        if await has(pg, R_ + ' .lnbtn'):
            await pg.locator(R_ + ' .lnbtn').first.click(); await pg.wait_for_timeout(400)
            d = await pg.evaluate("(r)=>{const row=document.querySelector(r);const n=row&&row.nextElementSibling;if(!(n&&n.classList.contains('ced')))return null;const t=n.innerText;return {n:(t.match(/משה כהן/g)||[]).length,phone:t.includes('050-0000002'),t:t.replace(/\\s+/g,' ').slice(0,80)}}", R_)
            rec(v, w, P, S, f'{"כרטיס המשימה" if where=="card" else "חלון העריכה"}: הפרטים נפתחו, עם הטלפון, והשם לא חוזר בתוכם', bool(d) and d['phone'] and d['n'] == 0, d)
            await shot(pg, v, w, f'58-{where}-details')
        else: rec(v, w, P, S, 'שם איש הקשר מופיע בריבוע', False)
        rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #59: כותרת טופס העריכה ----------------
async def s59(b, v, H, w):
    P = '#59'
    S = 'א. כותרת טופס איש קשר'
    pg = await newpage(b, H, w)
    if await open_cform(pg, 'c2'):
        h = await pg.evaluate("()=>{const e=document.querySelector('.cform .cf-head h3');return e?e.textContent.trim():null}")
        rec(v, w, P, S, 'עריכה במסך אנשי קשר: הכותרת היא "משה כהן"', h == 'משה כהן', h)
        await shot(pg, v, w, '59-edit-title')
        await pg.locator('.cform .cf-cancel').first.click(); await pg.wait_for_timeout(300)
    else: rec(v, w, P, S, 'טופס העריכה נפתח', False)
    await pg.evaluate("()=>{const x=document.querySelector('#view .csplit.open .cpane>.xclose');if(x)x.click()}"); await pg.wait_for_timeout(200)
    await pg.click('.cbar .btn.primary'); await pg.wait_for_timeout(400)
    h = await pg.evaluate("()=>{const e=document.querySelector('.cform .cf-head h3');return e?e.textContent.trim():null}")
    rec(v, w, P, S, 'איש קשר חדש: הכותרת "איש קשר חדש"', h == 'איש קשר חדש', h)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ב. אחרי שינוי השם ו"שמור", הכרטיס מציג את השם החדש'
    pg = await newpage(b, H, w)
    if await open_cform(pg, 'c2'):
        await type_into(pg, '.cform #c-name', 'משה כהן מתוקן'); await pg.locator('.cform .cf-save').first.click(); await pg.wait_for_timeout(700)
        c = await get(pg, 'contacts', 'c2'); rec(v, w, P, S, 'השם נשמר', c.get('name') == 'משה כהן מתוקן', c.get('name'))
        await open_cform(pg, 'c2')
        h = await pg.evaluate("()=>{const e=document.querySelector('.cform .cf-head h3');return e?e.textContent.trim():null}")
        rec(v, w, P, S, 'בפתיחה הבאה, הכותרת היא השם החדש', h == 'משה כהן מתוקן', h)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #60: הקידומת בטופס איש קשר ----------------
async def s60(b, v, H, w):
    P = '#60'
    S = 'א. שדה הקידומת והטלפון בטופס עריכה'
    pg = await newpage(b, H, w)
    if await open_cform(pg, 'c2'):
        g = await pg.evaluate("""()=>{const f=document.getElementById('c-phone-pfx'), p=document.getElementById('c-phone'), n=document.getElementById('c-name');
          const R=e=>{const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)]};
          const lab=document.querySelector('label[for="c-phone-pfx"]');
          return {pf:R(f),ph:R(p),nm:R(n),val:f.value,first:f.options?f.options[0].textContent:null,label:lab?lab.textContent.trim():null,sw:document.documentElement.scrollWidth<=innerWidth+1}}""")
        rec(v, w, P, S, 'לקידומת יש תווית "קידומת" והערך הקיים "050" נשמר בה', g['label'] == 'קידומת' and g['val'] == '050', g)
        rec(v, w, P, S, 'הקידומת והמספר באותה שורה ובאותו גובה (עד 2 נקודות)', abs(g['pf'][1]-g['ph'][1]) <= 2 and abs(g['pf'][3]-g['ph'][3]) <= 2, g)
        rec(v, w, P, S, 'הקידומת רחבה לפחות 60 נקודות, ואין גלילה הצידה', g['pf'][2]-g['pf'][0] >= 60 and g['sw'], g)
        await shot(pg, v, w, '60-phone-field')
        S = 'ב. שינוי קידומת מהרשימה, ו"קידומת אחרת"'
        opts = await pg.evaluate("()=>[...document.getElementById('c-phone-pfx').options].map(o=>o.value)")
        alt = next((o for o in opts if o not in ('', '+', '050')), None)
        if alt:
            await pg.select_option('#c-phone-pfx', alt); await pg.locator('.cform .cf-save').first.click(); await pg.wait_for_timeout(700)
            c = await get(pg, 'contacts', 'c2'); rec(v, w, P, S, f'בחירה ב-"{alt}" נשמרת בטלפון', (c.get('phone') or '').startswith(alt), c.get('phone'))
            await open_cform(pg, 'c2')
        await pg.select_option('#c-phone-pfx', '+'); await pg.wait_for_timeout(300)
        own = await pg.evaluate("()=>{const e=document.getElementById('c-phone-pfx');return e?e.tagName:null}")
        rec(v, w, P, S, '"קידומת אחרת" הופכת את התיבה לשדה כתיבה', own == 'INPUT', own)
        if own == 'INPUT':
            await pg.fill('#c-phone-pfx', '077'); await pg.locator('.cform .cf-save').first.click(); await pg.wait_for_timeout(700)
            c = await get(pg, 'contacts', 'c2'); rec(v, w, P, S, 'קידומת "077" שנכתבה נשמרת בטלפון', (c.get('phone') or '').startswith('077'), c.get('phone'))
    else: rec(v, w, P, S, 'טופס העריכה נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ג. איש קשר חדש בלי קידומת'
    pg = await newpage(b, H, w); await tab(pg, 'אנשי קשר')
    await pg.evaluate("()=>{const x=document.querySelector('#view .csplit.open .cpane>.xclose');if(x)x.click()}"); await pg.wait_for_timeout(150)
    await pg.click('.cbar .btn.primary'); await pg.wait_for_timeout(400)
    if await has(pg, '.cform #c-name'):
        first = await pg.evaluate("()=>{const f=document.getElementById('c-phone-pfx');return f&&f.options?f.options[f.selectedIndex].textContent:null}")
        rec(v, w, P, S, 'בתיבת הקידומת הריקה לא כתוב שוב "קידומת"', first != 'קידומת', first)
        await type_into(pg, '.cform #c-name', 'איש קשר עם טלפון'); await type_into(pg, '.cform #c-phone', '0501234567')
        await pg.locator('.cform .cf-save').first.click(); await pg.wait_for_timeout(700)
        nc = await pg.evaluate("()=>window.__all('contacts').find(c=>c.name==='איש קשר עם טלפון')||null")
        rec(v, w, P, S, 'איש הקשר נשמר עם הטלפון', bool(nc) and '1234567' in (nc.get('phone') or '').replace('-', ''), nc and nc.get('phone'))
        await shot(pg, v, w, '60-new-contact')
    else: rec(v, w, P, S, 'טופס חדש נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #61: שיוך איש קשר שנכשל בשמירה ----------------
async def link_c2(pg, B):
    await pg.click(B + ' .ct-add'); await pg.wait_for_timeout(200)
    await pg.click(B + ' .addpop button:has-text("שייך איש קשר קיים")'); await pg.wait_for_timeout(250)
    await pg.keyboard.type('משה'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(900)
async def s61(b, v, H, w):
    P = '#61'
    B = '#view .twin .ctside:not(.ed)'
    for mode in ('ok', 'fail', 'fail-then-ok'):
        S = {'ok': 'א. שיוך רגיל בכרטיס המשימה', 'fail': 'ב. שיוך שנכשל בשמירה', 'fail-then-ok': 'ג. שיוך שנכשל, ואחר כך ניסיון שני שמצליח'}[mode]
        pg = await newpage(b, H, w)
        await pg.evaluate("()=>window.__remote('tasks','t1',{contact_ids:null,vs_id:null})"); await pg.wait_for_timeout(300)
        await tab(pg, 'כל הפתוחות')
        await pg.evaluate("()=>{const li=document.getElementById('task-t1');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
        await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
        if not await has(pg, B + ' .ct-add'): rec(v, w, P, S, 'יש "＋ הוסף" בריבוע', False); await close(pg); continue
        if mode != 'ok': await pg.evaluate("()=>{window.__failUpd=(n,id,d)=>n==='tasks'&&d&&'contact_ids' in d}")
        await link_c2(pg, B)
        shown = await pg.evaluate("(s)=>[...document.querySelectorAll(s+' .ctlinked')].filter(e=>e.getClientRects().length).length", B)
        st = (await get(pg, 'tasks', 't1')).get('contact_ids') or []
        cnt = await pg.evaluate("()=>{const b=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');return b?b.textContent.trim():null}")
        msg = await pg.evaluate("()=>document.body.innerText.includes('לא נשמר')")
        if mode == 'ok':
            rec(v, w, P, S, 'איש הקשר משויך על המסך ובאחסון, בלי הודעת כשל', shown == 1 and st == ['c2'] and not msg, (shown, st, msg))
        else:
            rec(v, w, P, S, 'מופיעה הודעה שהשינוי לא נשמר', msg)
            rec(v, w, P, S, 'איש הקשר לא נשאר משויך על המסך, והמונה בלשונית חוזר ל-0', shown == 0 and (cnt or '').endswith('0'), (shown, cnt))
            rec(v, w, P, S, 'באחסון אין שיוך', not st, st)
            await shot(pg, v, w, '61-after-fail')
            if mode == 'fail-then-ok':
                await pg.evaluate("()=>{window.__failUpd=null}")
                await link_c2(pg, B)
                shown = await pg.evaluate("(s)=>[...document.querySelectorAll(s+' .ctlinked')].filter(e=>e.getClientRects().length).length", B)
                st = (await get(pg, 'tasks', 't1')).get('contact_ids') or []
                rec(v, w, P, S, 'הניסיון השני משייך ונשמר', shown == 1 and st == ['c2'], (shown, st))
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

PLAN = {'#55': s55, '#57': s57, '#58': s58, '#59': s59, '#60': s60, '#61': s61}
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
        if not r['ok']: print('✗', r['v'], r['w'], r['pr'], r['sc'][:40], '|', r['name'][:60], '|', r['det'][:220])
asyncio.run(main())
