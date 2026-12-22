# בדיקת קבלה עצמאית לחמשת תיקוני הלילה (22/12/2026): #49, #46, #47, #50, #51.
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

# ---------------- #49: הודעת "שמור" כשאותו שדה השתנה גם במייל ----------------
VISMSG = """()=>{const e=[...document.querySelectorAll('.banner,[role=alert]')].find(x=>!x.hidden&&x.offsetParent!==null&&(x.textContent||'').includes('באותו שדה'));
 if(!e) return {found:false}; const r=e.getBoundingClientRect(); const pts=[[r.left+r.width/2,r.top+Math.min(r.height/2,12)],[r.left+12,r.top+6],[r.right-12,r.top+6]];
 const inView=r.top>=0&&r.bottom<=innerHeight+2&&r.left>=0&&r.right<=innerWidth+2;
 const cov=pts.map(([x,y])=>{if(y<0||y>innerHeight)return 'out';const t=document.elementFromPoint(x,y);return t&&(t===e||e.contains(t))?'':(t?(t.className||t.tagName):'none')});
 return {found:true,top:Math.round(r.top),bottom:Math.round(r.bottom),h:innerHeight,inView,cov,text:e.textContent.trim().slice(0,60)}}"""
async def blur_click(pg):
    # הסמן יוצא מהשדה בלחיצה על כותרת החלון/מקום ריק, ואם אין – blur
    pt = await pg.evaluate("""()=>{const box=document.querySelector('.twin .twin-box')||document.querySelector('.editor'); if(!box) return null; const r=box.getBoundingClientRect();
      const bad=e=>!e||!!e.closest('input,textarea,select,button,a,label,[contenteditable],[role=button],[tabindex],summary,.fdd-btn');
      for(let y=r.top+6;y<Math.min(r.bottom,innerHeight)-4;y+=10) for(let x=r.left+6;x<r.right-4;x+=12){const e=document.elementFromPoint(x,y); if(e&&box.contains(e)&&!bad(e)) return [x,y]} return null}""")
    if pt: await pg.mouse.click(pt[0], pt[1]); await pg.wait_for_timeout(200)
    if await pg.evaluate("()=>{const a=document.activeElement;return !!(a&&a.matches&&a.matches('input,textarea,select'))}"):
        await pg.evaluate("()=>document.activeElement.blur()"); return 'blur'
    return 'לחיצה'
async def open_edit(pg, tid='t1'):
    await tab(pg, 'כל הפתוחות')
    await pg.locator(f'#view #task-{tid} .bopen').first.click(); await pg.wait_for_timeout(600)
    return await has(pg, '#edit-text')
async def type_into(pg, sel, txt):
    await pg.click(sel); await pg.keyboard.press('Control+A'); await pg.keyboard.press('Delete'); await pg.keyboard.type(txt, delay=4)

async def s49(b, v, H, w):
    P = '#49'
    for field, sel, remote in (('נושא', '#edit-text', "{text:'נושא שהגיע מהמייל'}"), ('פרטים קבועים', '#edit-details', "{details:'פרטים שהגיעו מהמייל'}")):
        S = f'א. התנגשות בשדה "{field}": הקלדה, עדכון מהמייל לאותו שדה, "שמור"'
        pg = await newpage(b, H, w)
        if not await open_edit(pg): rec(v, w, P, S, 'חלון העריכה נפתח', False); await close(pg); continue
        await type_into(pg, sel, 'מה שאני הקלדתי'); how = await blur_click(pg)
        await pg.evaluate(f"()=>window.__remote('tasks','t1',{remote})"); await pg.wait_for_timeout(600)
        sy0 = await pg.evaluate("()=>scrollY")
        n0 = await pg.evaluate("()=>(window.__w||[]).length")
        await pg.locator('.twin .ebar .btn.primary').first.click(); await pg.wait_for_timeout(900)
        m = await pg.evaluate(VISMSG)
        rec(v, w, P, S, 'יש הודעה על ההתנגשות', m.get('found'), json.dumps(m, ensure_ascii=False))
        rec(v, w, P, S, 'ההודעה כולה בתוך המסך, בלי לגלול', m.get('found') and m.get('inView'), f"למעלה {m.get('top')}, למטה {m.get('bottom')}, גובה מסך {m.get('h')}")
        rec(v, w, P, S, 'ההודעה לא מוסתרת מאחורי רכיב אחר', m.get('found') and all(c == '' for c in m.get('cov', ['x'])), m.get('cov'))
        rec(v, w, P, S, 'שום דבר לא נשמר (לא נדרס העדכון מהמייל)', await pg.evaluate("()=>(window.__w||[]).length") == n0)
        kept = await pg.evaluate("(s)=>{const e=document.querySelector(s);return e?e.value:null}", sel)
        rec(v, w, P, S, 'החלון נשאר פתוח ומה שהוקלד עדיין בשדה', kept == 'מה שאני הקלדתי', kept)
        await shot(pg, v, w, f'49-{"text" if sel=="#edit-text" else "details"}-after-save')
        if sel == '#edit-text':
            # "סגור" אחרי ההודעה – החלון נסגר, והמשימה מציגה את מה שהגיע מהמייל
            for s in ('.twin .ebar .btn.ghost', '#edit-close'):
                if await has(pg, s): await pg.locator(s).first.click(); await pg.wait_for_timeout(400); break
            for s in ('.xask .btn.danger', '.xask button:has-text("בלי")', '.xask button:has-text("כן")'):
                if await has(pg, s): await pg.locator(s).first.click(); await pg.wait_for_timeout(300); break
            t = await get(pg, 'tasks', 't1')
            rec(v, w, P, S, '"סגור" אחרי ההודעה סוגר את החלון, והערך מהמייל נשאר', (not await has(pg, '#edit-text')) and t['text'] == 'נושא שהגיע מהמייל', t['text'])
        rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    # ב. בלי התנגשות: שמירה רגילה, בלי הודעה ובלי קפיצה
    S = 'ב. שמירה רגילה בלי התנגשות (שדה אחר השתנה במייל)'
    pg = await newpage(b, H, w)
    if await open_edit(pg):
        await type_into(pg, '#edit-text', 'נושא חדש שלי'); await blur_click(pg)
        await pg.evaluate("()=>window.__remote('tasks','t1',{details:'עדכון מהמייל לשדה אחר'})"); await pg.wait_for_timeout(600)
        await pg.locator('.twin .ebar .btn.primary').first.click(); await pg.wait_for_timeout(900)
        t = await get(pg, 'tasks', 't1'); m = await pg.evaluate(VISMSG)
        rec(v, w, P, S, 'הנושא נשמר והעדכון מהמייל נשאר', t['text'] == 'נושא חדש שלי' and t.get('details') == 'עדכון מהמייל לשדה אחר', (t['text'], t.get('details')))
        rec(v, w, P, S, 'אין הודעת התנגשות, והחלון נסגר', (not m.get('found')) and not await has(pg, '#edit-text'))
    else: rec(v, w, P, S, 'חלון העריכה נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    # ג. שמירה בלי שום עדכון – המסך לא קופץ ולא מופיעה הודעה
    S = 'ג. עריכה ושמירה רגילה, בלי עדכון ברקע'
    pg = await newpage(b, H, w)
    if await open_edit(pg, 't2'):
        await type_into(pg, '#edit-text', 'נושא רגיל'); await pg.locator('.twin .ebar .btn.primary').first.click(); await pg.wait_for_timeout(800)
        t = await get(pg, 'tasks', 't2')
        rec(v, w, P, S, 'נשמר והחלון נסגר, בלי הודעה', t['text'] == 'נושא רגיל' and not await has(pg, '#edit-text') and not (await pg.evaluate(VISMSG)).get('found'), t['text'])
    else: rec(v, w, P, S, 'חלון העריכה נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #46: קישור עם כתובת מסוכנת ----------------
LINKS = [('JS', 'javascript:alert(1)'), ('JS-רישיות-ורווח', '  JaVaScRiPt:alert(2)'), ('JS-טאב', 'java\tscript:alert(3)'), ('JS-שורה', 'java\nscript:alert(4)'),
         ('JS-תו-בקרה', '\u0001javascript:alert(5)'), ('DATA', 'data:text/html,<script>alert(6)</script>'), ('VB', 'vbscript:msgbox(7)'), ('FILE', 'file:///etc/hosts'),
         ('BLOB', 'blob:https://t.test/x'), ('HTTP', 'https://t.test/ok'), ('BARE', 'www.example.com/x'), ('PORT', 'example.com:8080/x'),
         ('PROTOREL', '//t.test/p'), ('MAIL', 'mailto:a@test.t'), ('TEL', 'tel:050-0000001')]
SAFE_OK = {'HTTP', 'BARE', 'PORT', 'PROTOREL', 'MAIL', 'TEL'}
async def s46(b, v, H, w):
    P = '#46'
    pg = await newpage(b, H, w)
    L = [{'title': t, 'url': u} for t, u in LINKS]
    await pg.evaluate("(L)=>window.__remote('tasks','t1',{links:L})", L); await pg.wait_for_timeout(500)
    HREFS = "()=>[...document.querySelectorAll('a.lnk')].filter(a=>a.offsetParent!==null).map(a=>({t:(a.textContent||'').replace('🔗','').trim(),h:a.getAttribute('href'),p:a.href}))"
    places = []
    # מקום 1: כרטיס המשימה בחלון (לחיצה על אריח), לשונית הקישורים
    await tab(pg, 'כל הפתוחות')
    await pg.evaluate("()=>{const li=document.getElementById('task-t1');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
    C = '#view .twin li.item.cardrow'
    if await has(pg, C + ' .foldbtn.fl'): await pg.locator(C + ' .foldbtn.fl').first.click(); await pg.wait_for_timeout(400)
    places.append(('כרטיס המשימה בחלון, לשונית קישורים', await pg.evaluate(HREFS)))
    await shot(pg, v, w, '46-card-links')
    # מקום 2: כל קישור גלוי בכל מסך (המסך הראשון, להיום, כל הפתוחות)
    for tb in ('🏠', 'להיום', 'כל הפתוחות'):
        try: await tab(pg, tb)
        except Exception: continue
        places.append((f'לשונית {tb}', await pg.evaluate(HREFS)))
    # מקום 3: חלון העריכה
    try:
        if await open_edit(pg):
            places.append(('חלון העריכה', await pg.evaluate(HREFS)))
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    except Exception as e: rec(v, w, P, 'א', 'חלון העריכה נפתח', False, e)
    seen = {}
    for pl, hs in places:
        for x in hs:
            for t, u in LINKS:
                if x['t'] == t or x['t'].startswith(t + ' '): seen.setdefault(t, []).append((pl, x['h'], x['p']))
    S = 'א. 15 כתובות במשימה אחת: מה לחיץ ומה לא'
    rec(v, w, P, S, 'הקישורים מוצגים (נמצא מקום שמציג אותם)', len(seen) >= 10, sorted(seen))
    for t, u in LINKS:
        occ = seen.get(t, [])
        if not occ: rec(v, w, P, S, f'{t}: השם מוצג', False, 'לא נמצא על המסך'); continue
        hrefs = {h for _, h, _ in occ}; abs_ = {p for _, _, p in occ}
        if t in SAFE_OK:
            good = all(h and re.match(r'^(https?:|mailto:|tel:)', p or '') for _, h, p in occ)
            rec(v, w, P, S, f'{t} ({u.strip()[:25]}): נשאר לחיץ, לכתובת נכונה', good, sorted(abs_))
        else:
            bad = [p for _, h, p in occ if h and not re.match(r'^https?://', p or '')]
            rec(v, w, P, S, f'{t} ({u.strip()[:25]!r}): לא לחיץ (אין כתובת מסוכנת), והשם עדיין מוצג', not bad, sorted(hrefs, key=str))
    # ב. לחיצה בפועל על כל קישור מסוכן: לא קופצת הודעה, לא נפתח חלון, לא יוצאים מהדף
    S = 'ב. לחיצה בפועל על הקישורים המסוכנים'
    await tab(pg, 'כל הפתוחות')
    await pg.evaluate("()=>{const li=document.getElementById('task-t1');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
    if await has(pg, C + ' .foldbtn.fl[aria-expanded="false"]'): await pg.locator(C + ' .foldbtn.fl').first.click(); await pg.wait_for_timeout(300)
    clicked = 0
    for t, u in LINKS:
        if t in SAFE_OK: continue
        loc = pg.locator(f'{C} a.lnk:has-text("{t}")')
        if await loc.count():
            try: await loc.first.click(timeout=2000, modifiers=[]); clicked += 1
            except Exception: pass
            await pg.wait_for_timeout(300)
    url_now = pg.url
    rec(v, w, P, S, f'לחצתי על {clicked} קישורים מסוכנים: לא קפצה שום הודעת דפדפן (alert)', not pg._qa['dialogs'], pg._qa['dialogs'])
    rec(v, w, P, S, 'לא נפתח חלון חדש לכתובת מסוכנת, והדף נשאר במקום', url_now.startswith('https://t.test/app') and not [n for n in pg._qa['navs'] if not re.match(r'^(popup|nav):https?://', n)], pg._qa['navs'])
    t = await get(pg, 'tasks', 't1')
    rec(v, w, P, S, 'הנתונים לא השתנו: 15 הקישורים נשמרו כמו שהם', len(t.get('links') or []) == len(LINKS) and [l['url'] for l in t['links']] == [u for _, u in LINKS])
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg))
    await close(pg)
    # ג. הוספת קישור מסוכן מהטופס בכרטיס (כמו משתמש שמדביק כתובת)
    S = 'ג. הוספת "javascript:" מטופס הקישור בכרטיס'
    pg = await newpage(b, H, w)
    await tab(pg, 'כל הפתוחות')
    await pg.evaluate("()=>{const li=document.getElementById('task-t3');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
    for s in (C + ' .foldbtn.fl', C + ' .lkbox .addmenu-btn', '.addpop-item:has-text("קישור חדש")'):
        if await has(pg, s): await pg.locator(s).first.click(); await pg.wait_for_timeout(250)
    if await has(pg, '#clk-url-t3'):
        await pg.fill('#clk-title-t3', 'מודבק'); await pg.fill('#clk-url-t3', 'javascript:alert(9)'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600)
        t = await get(pg, 'tasks', 't3'); sv = [l['url'] for l in (t.get('links') or [])]
        hs = await pg.evaluate("()=>[...document.querySelectorAll('a.lnk')].filter(a=>(a.textContent||'').includes('מודבק')).map(a=>a.href)")
        rec(v, w, P, S, 'מה שנשמר / מוצג לא מפעיל קוד', all(re.match(r'^https?://', h) for h in hs) and not any(h.lower().startswith('javascript') for h in hs), {'נשמר': sv, 'מוצג': hs})
    else: rec(v, w, P, S, 'טופס הקישור נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #47: מחיקת איש קשר ----------------
async def csel(pg, cid): await pg.evaluate("(i)=>{const r=document.getElementById('crow-'+i);if(r)r.click()}", cid); await pg.wait_for_timeout(300)
async def del_contact(pg, cid):
    await tab(pg, 'אנשי קשר'); await csel(pg, cid)
    card = f'#view #ccard-{cid}'
    if await has(pg, card + ' .foldbtn.fa[aria-expanded="false"]'): await pg.click(card + ' .foldbtn.fa'); await pg.wait_for_timeout(250)
    if not await has(pg, card + ' .acts .trash'): return False
    await pg.locator(card + ' .acts .trash').first.click(); await pg.wait_for_timeout(900); return True
SETUP47 = """()=>{const t1=window.__get('tasks','t1'), t4=window.__get('tasks','t4');
  window.__remote('tasks','t1',{vs_id:'c4'});
  window.__remote('tasks','t4',{branches:[{id:'b1',title:'ענף א',wait:'מחכה',for:'איש קשר 4',for_id:'c4'},{id:'b2',title:'ענף ב',for:'משה כהן',for_id:'c2'}]});
  window.__remote('tasks','t6',{vs_id:'c2',branches:[{id:'b9',title:'ענף ג',for:'איש קשר 4',for_id:'c4'}]}) }"""
async def s47(b, v, H, w):
    P = '#47'
    S = 'א. איש קשר שהוא רק "מול מי" במשימה אחת ו"עבור מי" בענפים של שתי משימות אחרות'
    pg = await newpage(b, H, w, pre='window.__nC=1;')
    await pg.evaluate(SETUP47); await pg.wait_for_timeout(500)
    before_all = await pg.evaluate("()=>window.__all('tasks')")
    ok = await del_contact(pg, 'c4'); rec(v, w, P, S, 'מחיקה מהכרטיס (⚡ פעולות ← מחק)', ok)
    await pg.wait_for_timeout(500)
    c4 = await get(pg, 'contacts', 'c4'); t1 = await get(pg, 'tasks', 't1'); t4 = await get(pg, 'tasks', 't4'); t6 = await get(pg, 'tasks', 't6')
    msg = await pg.evaluate("()=>document.getElementById('toast-msg').textContent")
    rec(v, w, P, S, 'איש הקשר נמחק', c4 is None)
    rec(v, w, P, S, '"מול מי" במשימה 1 כבר לא מפנה אליו', t1.get('vs_id') != 'c4', t1.get('vs_id'))
    rec(v, w, P, S, '"עבור מי" בענף א של משימה 5 כבר לא מפנה אליו, והענף והשם שבו נשארו', t4['branches'][0].get('for_id') != 'c4' and t4['branches'][0]['title'] == 'ענף א' and t4['branches'][0].get('wait') == 'מחכה', t4['branches'][0])
    rec(v, w, P, S, 'ענף ב (איש קשר אחר) לא השתנה', t4['branches'][1].get('for_id') == 'c2', t4['branches'][1])
    rec(v, w, P, S, 'במשימה 7: "עבור מי" נותק, ו"מול מי" (איש קשר אחר) לא השתנה', t6['branches'][0].get('for_id') != 'c4' and t6.get('vs_id') == 'c2', (t6.get('vs_id'), t6['branches'][0]))
    others = [x['id'] for x in before_all if x['id'] not in ('t1', 't4', 't6') and json.dumps(x, sort_keys=True) != json.dumps(await get(pg, 'tasks', x['id']), sort_keys=True)]
    rec(v, w, P, S, 'שאר המשימות לא השתנו', not others, others)
    rec(v, w, P, S, 'ההודעה אומרת מכמה משימות נותק', 'נותק' in msg, msg)
    await shot(pg, v, w, '47-after-delete')
    # המסך: משימה 1 נפתחת בלי שגיאה ובלי "מול מי" שבור
    await tab(pg, 'כל הפתוחות')
    await pg.evaluate("()=>{const li=document.getElementById('task-t1');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
    await shot(pg, v, w, '47-task1-card-after-delete')
    # "בטל"
    S2 = 'ב. "בטל" אחרי המחיקה'
    await tab(pg, 'אנשי קשר')
    if await pg.locator('#toast-undo').is_visible():
        await pg.click('#toast-undo'); await pg.wait_for_timeout(1000)
        c4 = await get(pg, 'contacts', 'c4'); t1 = await get(pg, 'tasks', 't1'); t4 = await get(pg, 'tasks', 't4'); t6 = await get(pg, 'tasks', 't6')
        rec(v, w, P, S2, 'איש הקשר חזר', c4 is not None)
        rec(v, w, P, S2, '"מול מי" במשימה 1 חזר אליו', t1.get('vs_id') == 'c4', t1.get('vs_id'))
        rec(v, w, P, S2, '"עבור מי" בענף א חזר אליו, וענף ב לא השתנה', t4['branches'][0].get('for_id') == 'c4' and t4['branches'][1].get('for_id') == 'c2', t4['branches'])
        rec(v, w, P, S2, '"עבור מי" במשימה 7 חזר, ו"מול מי" שם לא נדרס', t6['branches'][0].get('for_id') == 'c4' and t6.get('vs_id') == 'c2', (t6.get('vs_id'), t6['branches']))
    else: rec(v, w, P, S2, 'כפתור "בטל" מופיע', False)
    await shot(pg, v, w, '47-after-undo')
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    # ג. בין המחיקה ל"בטל" מישהו בחר "מול מי" אחר – "בטל" לא דורס
    S = 'ג. "בטל" לא דורס בחירה חדשה שנעשתה בינתיים'
    pg = await newpage(b, H, w, pre='window.__nC=1;')
    await pg.evaluate(SETUP47); await pg.wait_for_timeout(400)
    await del_contact(pg, 'c4')
    await pg.evaluate("()=>{window.__remote('tasks','t1',{vs_id:'c3'}); const t=window.__get('tasks','t4'); t.branches[0].for_id='c1'; t.branches[0].for='דוד לוי'; window.__remote('tasks','t4',{branches:t.branches})}"); await pg.wait_for_timeout(500)
    if await pg.locator('#toast-undo').is_visible():
        await pg.click('#toast-undo'); await pg.wait_for_timeout(1000)
        t1 = await get(pg, 'tasks', 't1'); t4 = await get(pg, 'tasks', 't4'); t6 = await get(pg, 'tasks', 't6')
        rec(v, w, P, S, '"מול מי" שנבחר בינתיים נשאר', t1.get('vs_id') == 'c3', t1.get('vs_id'))
        rec(v, w, P, S, '"עבור מי" שנבחר בינתיים בענף א נשאר', t4['branches'][0].get('for_id') == 'c1', t4['branches'][0])
        rec(v, w, P, S, 'מה שלא שונה בינתיים (משימה 7) כן חזר', t6['branches'][0].get('for_id') == 'c4', t6['branches'][0])
    else: rec(v, w, P, S, 'כפתור "בטל" מופיע', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    # ד. מה שעבד קודם: איש קשר ברשימת אנשי הקשר של משימות (contact_ids) – מחיקה ו"בטל"
    S = 'ד. איש קשר רגיל (ברשימת אנשי הקשר של 6 משימות): מחיקה ו"בטל"'
    pg = await newpage(b, H, w)
    lk0 = [x['id'] for x in await pg.evaluate("()=>window.__all('tasks')") if 'c2' in (x.get('contact_ids') or [])]
    await del_contact(pg, 'c2'); await pg.wait_for_timeout(400)
    lk1 = [x['id'] for x in await pg.evaluate("()=>window.__all('tasks')") if 'c2' in (x.get('contact_ids') or [])]
    rec(v, w, P, S, f'נותק מכל {len(lk0)} המשימות', len(lk0) > 0 and not lk1, (lk0, lk1))
    if await pg.locator('#toast-undo').is_visible():
        await pg.click('#toast-undo'); await pg.wait_for_timeout(1000)
    lk2 = [x['id'] for x in await pg.evaluate("()=>window.__all('tasks')") if 'c2' in (x.get('contact_ids') or [])]
    rec(v, w, P, S, '"בטל" מחזיר אותו לכל המשימות', sorted(lk2) == sorted(lk0) and await get(pg, 'contacts', 'c2') is not None, lk2)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    # ה. כשל שמירה במחיקה – איש הקשר חוזר, ושום משימה לא נותקה
    S = 'ה. המחיקה נכשלת בשמירה: איש הקשר חוזר ושום הפניה לא נמחקת'
    pg = await newpage(b, H, w, pre="window.__nC=1;window.__failDel=(c,i)=>c==='contacts'&&i==='c4';")
    await pg.evaluate(SETUP47); await pg.wait_for_timeout(400)
    await del_contact(pg, 'c4'); await pg.wait_for_timeout(600)
    t1 = await get(pg, 'tasks', 't1'); t4 = await get(pg, 'tasks', 't4')
    rec(v, w, P, S, 'איש הקשר חזר, ו"מול מי" ו"עבור מי" נשארו', await get(pg, 'contacts', 'c4') is not None and t1.get('vs_id') == 'c4' and t4['branches'][0].get('for_id') == 'c4', (t1.get('vs_id'), t4['branches'][0].get('for_id')))
    await close(pg)

# ---------------- #50: הסרת סימון השינויים ----------------
MARKS = """()=>{const vis=e=>e&&!e.hidden&&e.offsetParent!==null&&getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().height>0;
  const ban=document.getElementById('chg-banner');
  return {banner:vis(ban), bannerText:ban?ban.textContent.trim().slice(0,80):null, chgoff:[...document.querySelectorAll('button')].filter(b=>vis(b)&&(b.textContent||'').includes('כבה סימון')).length,
   frames:[...document.querySelectorAll('.cid-chg')].filter(vis).length, tags:[...document.querySelectorAll('.chgtag')].length,
   textHit:(document.body.innerText||'').includes('השתנו (לחיצה')}}"""
async def s50(b, v, H, w, dark=False):
    P = '#50'; mode = 'כהה' if dark else 'בהיר'
    pg = await newpage(b, H, w, dark=dark)
    S = f'א. כל המסכים בלי תיבת "בגרסה N השתנו", בלי "כבה סימון" ובלי מסגרות ({mode})'
    tabs = await pg.evaluate("()=>[...document.querySelectorAll('#tabs button')].map(b=>b.textContent.trim())")
    for i, tname in enumerate(tabs):
        await pg.evaluate("(i)=>{for(const s of ['#view .csplit.open .cpane>.xclose','#view .twin.tpeek .tw-x']){const x=document.querySelector(s);if(x)x.click()} document.querySelectorAll('#tabs button')[i].click()}", i); await pg.wait_for_timeout(500)
        m = await pg.evaluate(MARKS)
        rec(v, w, P, S, f'לשונית "{tname[:18]}"', not m['banner'] and not m['chgoff'] and not m['frames'] and not m['tags'] and not m['textHit'], m)
        if i == 0: await shot(pg, v, w, f'50-home-{"dark" if dark else "light"}')
    # בחלון משימה ובכרטיס איש קשר
    await tab(pg, 'כל הפתוחות'); await pg.locator('#view #task-t1 .bopen').first.click(); await pg.wait_for_timeout(500)
    m = await pg.evaluate(MARKS); rec(v, w, P, S, 'חלון עריכת משימה', not m['banner'] and not m['frames'] and not m['tags'], m)
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    # ב. מספר הגרסה בתפריט "⚙️ עוד"
    S = f'ב. "⚙️ עוד" מציג את מספר הגרסה ({mode})'
    await pg.click('#more-btn'); await pg.wait_for_timeout(300)
    info = await pg.evaluate("""()=>{const p=document.getElementById('more-pop'); const e=document.getElementById('more-ver'); const r=e?e.getBoundingClientRect():null; const pr=p.getBoundingClientRect();
      const cs=e?getComputedStyle(e):null; const bg=getComputedStyle(p).backgroundColor;
      return {open:!p.hidden, txt:e?e.textContent.trim():null, inside:!!r&&r.left>=pr.left-1&&r.right<=pr.right+1&&r.bottom<=pr.bottom+1&&r.width>0, color:cs&&cs.color, bg,
        isButton:!!(e&&e.closest('button')), sw:document.documentElement.scrollWidth<=innerWidth+1}}""")
    mv = re.search(r'const APP_VERSION=(\d+)', H); info['ver'] = mv.group(1) if mv else None
    rec(v, w, P, S, 'התפריט נפתח ומופיעה שורת "גרסה N" עם המספר הנכון', info['open'] and info['txt'] == f"גרסה {info['ver']}", info)
    rec(v, w, P, S, 'השורה בתוך התפריט, לא כפתור, ואין גלילה הצידה', info['inside'] and not info['isButton'] and info['sw'], info)
    await shot(pg, v, w, f'50-more-{"dark" if dark else "light"}')
    # לחיצה על שורת הגרסה לא שוברת כלום; לחיצה על כפתור בתפריט עדיין סוגרת אותו
    if await has(pg, '#more-ver'):
        await pg.click('#more-ver'); await pg.wait_for_timeout(200)
    await pg.click('#more-btn'); await pg.wait_for_timeout(250)
    rec(v, w, P, S, 'לחיצה נוספת על "⚙️ עוד" סוגרת את התפריט', await pg.evaluate("()=>document.getElementById('more-pop').hidden"))
    # ג. מצב תיקון עדיין עובד (משתמש באותה רשימת מזהים)
    S = f'ג. מצב תיקון עדיין עובד ({mode})'
    if await has(pg, '#fix-float-btn'):
        await pg.click('#fix-float-btn'); await pg.wait_for_timeout(300)
        on = await pg.evaluate("()=>document.body.classList.contains('fixmode')")
        box = await pg.evaluate("()=>{const e=document.querySelector('#tab-all')||document.querySelector('#tabs button');const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2, e.dataset.cid||null]}")
        await pg.mouse.move(box[0], box[1]); await pg.wait_for_timeout(300)
        tip = await pg.evaluate("()=>{const t=document.querySelector('.fixtip');return t&&!t.hidden?t.textContent.trim():null}")
        rec(v, w, P, S, 'מצב תיקון נדלק, ומעבר עם העכבר על לשונית מראה את המזהה שלה', on and bool(tip) and (box[2] or '') in (tip or ''), {'tip': tip, 'cid': box[2]})
        await pg.click('#fix-float-btn'); await pg.wait_for_timeout(200)
        rec(v, w, P, S, 'מצב תיקון נכבה', not await pg.evaluate("()=>document.body.classList.contains('fixmode')"))
    else: rec(v, w, P, S, 'כפתור מצב תיקון קיים', False)
    rec(v, w, P, 'כללי', f'בלי שגיאות בדף ({mode})', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- #51: הסרת "יומן שיפורים" ----------------
async def s51(b, v, H, w):
    P = '#51'
    pg = await newpage(b, H, w)
    S = 'א. "⚙️ עוד" בלי "יומן שיפורים"'
    await pg.click('#more-btn'); await pg.wait_for_timeout(300)
    items = await pg.evaluate("()=>[...document.querySelectorAll('#more-pop button')].filter(b=>!b.hidden).map(b=>b.textContent.trim())")
    rec(v, w, P, S, 'אין בתפריט "יומן שיפורים"', not any('יומן' in x for x in items), items)
    rec(v, w, P, S, 'שאר הפריטים בתפריט נשארו: העתק קוד, גיבוי, שחזור', all(any(k in x for x in items) for k in ('העתק קוד', 'גיבוי נתונים', 'שחזור מגיבוי')), items)
    rec(v, w, P, S, 'אין בדף חלון יומן (גם לא מוסתר)', not await has(pg, '#logwin') and not await has(pg, '#log-btn'))
    await shot(pg, v, w, '51-more-menu')
    # ב. שאר התפריט עובד: שחזור מגיבוי נפתח ונסגר; Esc סוגר את התפריט
    S = 'ב. הפריטים הסמוכים בתפריט עדיין עובדים'
    if await has(pg, '#restore-btn'):
        await pg.click('#restore-btn'); await pg.wait_for_timeout(500)
        rec(v, w, P, S, 'התפריט נסגר אחרי בחירה', await pg.evaluate("()=>document.getElementById('more-pop').hidden"))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    await pg.click('#more-btn'); await pg.wait_for_timeout(200); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
    rec(v, w, P, S, 'Esc סוגר את "⚙️ עוד"', await pg.evaluate("()=>document.getElementById('more-pop').hidden"))
    # ג. היומן עדיין בתוך הקוד
    S = 'ג. היומן נשאר בתוך הקוד של הכלי'
    n = await pg.evaluate("()=>{const s=document.getElementById('implog-src');return s?(s.textContent.match(/^\\| *IMP-\\d+/gm)||[]).length:0}")
    rec(v, w, P, S, 'בקוד יש את היומן (implog-src) עם השורות', n > 100, n)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    # ד. "העתק קוד" עדיין מסתיר שמות של אנשי קשר ביומן שבתוך הקוד
    S = 'ד. "העתק קוד" מסתיר שם של איש קשר שמופיע ביומן'
    H2 = H.replace('<script type="text/markdown" id="implog-src">', '<script type="text/markdown" id="implog-src">\n| IMP-9999 | 22/12 | בדיקה: שיחה עם דוד לוי | בדיקת קבלה | – | – | – | – |', 1)
    pg = await newpage(b, H2, w)
    await pg.evaluate("()=>{window.__clip=null; try{navigator.clipboard.writeText=async t=>{window.__clip=t}}catch(_){}}")
    await pg.click('#more-btn'); await pg.wait_for_timeout(200); await pg.click('#copy-code'); await pg.wait_for_timeout(1500)
    code = await pg.evaluate("()=>window.__clip||(document.getElementById('codebox')||{}).value||''")
    seg = code[code.find('IMP-9999'):code.find('IMP-9999') + 80] if 'IMP-9999' in code else ''
    rec(v, w, P, S, 'בקוד שהועתק, השורה ביומן קיימת והשם הוחלף', bool(seg) and 'דוד לוי' not in seg, seg)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ---------------- זרימות סמוכות: מסכים ראשיים ----------------
async def screens(b, v, H, w):
    pg = await newpage(b, H, w)
    tabs = await pg.evaluate("()=>[...document.querySelectorAll('#tabs button')].map(b=>b.textContent.trim())")
    for i, tname in enumerate(tabs):
        await pg.evaluate("(i)=>{for(const s of ['#view .csplit.open .cpane>.xclose','#view .twin.tpeek .tw-x']){const x=document.querySelector(s);if(x)x.click()} document.querySelectorAll('#tabs button')[i].click()}", i); await pg.wait_for_timeout(500)
        st = await pg.evaluate("(i)=>({sel:document.querySelectorAll('#tabs button')[i].getAttribute('aria-selected')||document.querySelectorAll('#tabs button')[i].className, txt:((document.getElementById('brief')&&document.getElementById('brief').offsetParent?document.getElementById('brief').innerText:'')+(document.getElementById('view')?document.getElementById('view').innerText:'')).trim().length, sw:document.documentElement.scrollWidth<=innerWidth+1})", i)
        rec(v, w, 'כללי', 'מסכים ראשיים', f'לשונית "{tname[:18]}" נפתחת עם תוכן ובלי גלילה הצידה', st['txt'] > 0 and st['sw'], st)
        await shot(pg, v, w, f'screen-{i}')
    rec(v, w, 'כללי', 'מסכים ראשיים', 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

PLAN = {'#49': s49, '#46': s46, '#47': s47, '#50': s50, '#51': s51}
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
                    try:
                        await fn(b, name, H, w)
                        if pr == '#50': await fn(b, name, H, w, dark=True)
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
asyncio.run(main())
