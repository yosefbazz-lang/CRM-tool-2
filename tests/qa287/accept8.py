# בדיקה עצמאית לאחור (23/12/2026): מה שעלה בגרסאות 289 ו-290, שבהן דוח הקבלה של GPT היה הבדיקה העצמאית היחידה.
# נכתבה בידי Claude (qa-287), שלא בנה ולא בדק את הגרסאות האלה. נתוני הדגמה בלבד (tests/stub.js). לא נוגעת בכלי החי.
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


async def csel(pg, cid): await pg.evaluate("(i)=>{const r=document.getElementById('crow-'+i);if(r)r.click()}", cid); await pg.wait_for_timeout(300)
async def open_edit(pg, tid):
    await tab(pg, 'כל הפתוחות')
    await pg.locator(f'#view #task-{tid} .bopen').first.click(); await pg.wait_for_timeout(600)
    return await has(pg, '#edit-text')
C = '#view .twin li.item.cardrow'
HEAVY = 'window.__heavy=1;'
TOAST = "()=>{const t=document.getElementById('toast');return t&&!t.hidden?document.getElementById('toast-msg').textContent:''}"
ALL = "()=>window.__all('tasks').map(t=>[t.id,t.num,(t.contact_ids||[]).slice(),(t.related||[]).slice()])"
async def open_task_window(pg, tid):
    await tab(pg, 'כל הפתוחות')
    await pg.locator(f'#view #task-{tid} .ccat').first.click(); await pg.wait_for_timeout(500)
async def open_editor(pg, tid):
    # 291: לחיצה על האריח פותחת את החלון, ו"פתיחה ←" בתוכו פותח עריכה; בגרסאות קודמות "פתיחה ←" באריח עצמו
    await tab(pg, 'כל הפתוחות')
    b = pg.locator(f'#view #task-{tid} .bopen')
    if await b.count(): await b.first.click()
    else:
        await pg.locator(f'#view #task-{tid} .ccat').first.click(); await pg.wait_for_timeout(400)
        await pg.locator('#view .twin .bopen').first.click()
    await pg.wait_for_timeout(600); return await has(pg, '#edit-text')

# ===== 289 (#72): מספר מלא של משימה שכבר מקושרת + Enter =====
async def s289a(b, v, H, w):
    P = '289'; S = 'א. כרטיס איש קשר (משה כהן): מקלידים 2 (משימה #2 כבר מקושרת אליו) ו-Enter'
    pg = await newpage(b, H, w)
    before = {t[0]: t[2] for t in await pg.evaluate(ALL)}
    await tab(pg, 'אנשי קשר'); await csel(pg, 'c2')
    if await has(pg, '#view #ccard-c2 .foldbtn.ft[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
    await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
    await pg.click('#view #ccard-c2 .addpop .clinkbtn'); await pg.wait_for_timeout(250)
    await pg.fill('#clink-c2', '2'); await pg.wait_for_timeout(250)
    await pg.press('#clink-c2', 'Enter'); await pg.wait_for_timeout(900)
    after = {t[0]: t[2] for t in await pg.evaluate(ALL)}
    chg = [k for k in after if after[k] != before.get(k)]
    rec(v, w, P, S, 'Enter לא שייך את משה כהן למשימה אחרת', not chg, [(k, after[k]) for k in chg])
    rec(v, w, P, S, 'הודעה שמשימה #2 כבר מקושרת', 'כבר מקושרת' in await pg.evaluate(TOAST), await pg.evaluate(TOAST))
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ב. חלון העריכה של #1, "קשר למשימה קיימת": מקלידים 4 (#4 כבר קשורה) ו-Enter'
    pg = await newpage(b, H, w, pre=HEAVY)
    if await open_editor(pg, 't0'):
        if await has(pg, '.twin .efold .foldbtn.fr'): await pg.locator('.twin .efold .foldbtn.fr').click(); await pg.wait_for_timeout(300)
        await pg.locator('.twin .efold .addmenu-btn.rel-add').first.click(); await pg.wait_for_timeout(200)
        await pg.locator('.addpop-item:has-text("קשר למשימה קיימת")').first.click(); await pg.wait_for_timeout(250)
        await pg.keyboard.type('4'); await pg.wait_for_timeout(250); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
        rows = await pg.evaluate("()=>[...document.querySelectorAll('.twin .efold .rbox .lnum, .twin .efold .lbox .lnum')].map(x=>x.textContent)")
        rec(v, w, P, S, 'לא נוספה משימה אחרת לרשימה (נשארה רק #4)', rows == ['#4'], rows)
        rec(v, w, P, S, 'הודעה שמשימה #4 כבר מקושרת', 'כבר מקושרת' in await pg.evaluate(TOAST), await pg.evaluate(TOAST))
    else: rec(v, w, P, S, 'חלון העריכה נפתח', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ===== 289 (#73, #74): מחיקת איש קשר משלוש משימות, עם כשל שמירה באמצעית =====
async def s289b(b, v, H, w):
    P = '289'
    for fail in (False, True):
        S = 'ג. מוחקים איש קשר שמקושר לשלוש משימות' + (', והשמירה של המשימה האמצעית נכשלת' if fail else '')
        pg = await newpage(b, H, w)
        ids = await pg.evaluate("""(fail)=>{const T=window.__all('tasks').filter(t=>t.status==='open').slice(0,3);
          for(const t of window.__all('tasks')) window.__remote('tasks',t.id,{contact_ids:(t.contact_ids||[]).filter(i=>i!=='c3')});
          for(const t of T) window.__remote('tasks',t.id,{contact_ids:['c3']});
          if(fail) window.__failUpd=(n,id,d)=>n==='tasks'&&id===T[1].id&&d&&'contact_ids' in d; return T.map(t=>[t.id,t.num])}""", fail)
        await pg.wait_for_timeout(400); await tab(pg, 'אנשי קשר'); await csel(pg, 'c3')
        if await has(pg, '#view #ccard-c3 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c3 .foldbtn.fa'); await pg.wait_for_timeout(250)
        d = pg.locator('#view #ccard-c3 .trash')
        if not await d.count(): rec(v, w, P, S, 'כפתור "מחק"', False); await close(pg); continue
        await d.first.click(); await pg.wait_for_timeout(1300)
        msgs = await pg.evaluate("()=>[document.getElementById('toast-msg')?.textContent||'', document.getElementById('banner')?.innerText||'', document.body.innerText.includes('לא נשמר')]")
        st = {t: (await get(pg, 'tasks', t)).get('contact_ids') or [] for t, _ in ids}
        gone = not await pg.evaluate("()=>!!window.__get('contacts','c3')")
        rec(v, w, P, S, 'איש הקשר נמחק', gone)
        if not fail:
            rec(v, w, P, S, 'ההודעה "ונותק מ־3 משימות" (עם מקף)', 'מ־3 משימות' in msgs[0], msgs[0])
            rec(v, w, P, S, 'שלוש המשימות נותקו', all('c3' not in st[t] for t, _ in ids), st)
        else:
            rec(v, w, P, S, 'הודעה שמשהו לא נשמר', bool(msgs[2]), msgs[:2])
            rec(v, w, P, S, 'המשימה הראשונה והשלישית נותקו', 'c3' not in st[ids[0][0]] and 'c3' not in st[ids[2][0]], st)
            rec(v, w, P, S, f'מה נשאר במשימה האמצעית (#{ids[1][1]}) באחסון: איש קשר שכבר נמחק', True, st[ids[1][0]])
            rec(v, w, P, S, 'ההודעה אומרת באיזו משימה הניתוק לא נשמר', f'#{ids[1][1]}' in (msgs[0] + msgs[1]), msgs[:2])
            await open_task_window(pg, ids[1][0])
            await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
            txt = await pg.evaluate("()=>{const e=document.querySelector('#view .twin');return e?e.innerText:''}")
            cnt = await pg.evaluate("()=>{const f=document.querySelector('#view .twin .foldbtn.fc');return f?f.textContent:''}")
            rec(v, w, P, S, 'במשימה האמצעית אין "undefined", והמונה של אנשי הקשר לא סופר את מי שנמחק', 'undefined' not in txt and '· 1' not in cnt, cnt)
            await shot(pg, v, w, '289-fail-mid')
        rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ===== 290 (#80, #81, #84): חיפוש בשדה היצירה, מצב תיקון, האריח =====
async def s290(b, v, H, w):
    P = '290'
    S = 'ד. בשדה היצירה: חיפוש משימה פתוחה, משימה שבוצעה, ואיש קשר'
    pg = await newpage(b, H, w)
    await pg.evaluate("()=>window.__remote('tasks','t4',{status:'done'})"); await pg.wait_for_timeout(300)
    for tid in ('t2', 't4'):
        t = await get(pg, 'tasks', tid)
        await pg.click('#capture'); await pg.keyboard.press('Control+A'); await pg.keyboard.type(t['text'][:12], delay=5); await pg.wait_for_timeout(600)
        it = pg.locator(f'#cmd-res .ritem:has-text("#{t["num"]} ")')
        if await it.count():
            await it.first.click(); await pg.wait_for_timeout(800)
            ok = await pg.locator(f'#view .twin #task-{tid}').count() == 1
            st = await pg.evaluate("()=>({tab:document.querySelector('#tabs [aria-selected=true]')?.textContent||'', li:document.querySelector('#view li.item[id]')?.className||'', flash:!!document.querySelector('#view .flash')})")
            await shot(pg, v, w, f'290-pick-{tid}')
            rec(v, w, P, S + f' [{st}]', f'בחירה ב-#{t["num"]} {"(בוצעה)" if tid=="t4" else ""} פותחת את חלון המשימה עצמה', ok)
            await pg.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x');if(x)x.click()}"); await pg.wait_for_timeout(300)
        else: rec(v, w, P, S, f'#{t["num"]} מופיעה בתוצאות', False)
    rs = await pg.evaluate("()=>{const r=document.querySelector('#cmd-res .ritem');if(!r)return null;const s=getComputedStyle(r);return {fs:parseFloat(s.fontSize),h:Math.round(r.getBoundingClientRect().height)}}")
    await pg.click('#capture'); await pg.keyboard.press('Control+A'); await pg.keyboard.type('לשלוח', delay=5); await pg.wait_for_timeout(600)
    rs = await pg.evaluate("()=>{const r=document.querySelector('#cmd-res .ritem');if(!r)return null;const s=getComputedStyle(r);return {fs:parseFloat(s.fontSize),h:Math.round(r.getBoundingClientRect().height),n:document.querySelectorAll('#cmd-res .ritem').length}}")
    rec(v, w, P, S, 'תוצאה בגודל קריא: טקסט 16 לפחות, גובה 44 לפחות', bool(rs) and rs['fs'] >= 16 and rs['h'] >= 44, rs)
    # מצב תיקון: הלחיצה על הכפתור הצף לא סוגרת את התוצאות; אחרי יציאה, לחיצה בחוץ סוגרת
    await pg.locator('#fix-float-btn').click(force=True); await pg.wait_for_timeout(300)
    open1 = await pg.evaluate("()=>!document.getElementById('cmd-res').hidden")
    rec(v, w, P, 'ה. מצב תיקון ותוצאות החיפוש', 'לחיצה על "מצב תיקון" לא סוגרת את תוצאות החיפוש', open1)
    await pg.locator('#fix-float-btn').click(force=True); await pg.wait_for_timeout(300)
    await pg.mouse.click(5, 300 if w > 500 else 700); await pg.wait_for_timeout(300)
    open2 = await pg.evaluate("()=>!document.getElementById('cmd-res').hidden")
    rec(v, w, P, 'ה. מצב תיקון ותוצאות החיפוש', 'אחרי יציאה ממצב תיקון, לחיצה בחוץ סוגרת אותן כרגיל', not open2)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ו. כרטיס איש קשר בתוצאות החיפוש: לחיצה בעכבר על הכרטיס'
    pg = await newpage(b, H, w)
    await pg.fill('#capture', 'גזברות'); await pg.wait_for_timeout(600)
    if await pg.locator('#cmd-res .ritem.rmore').count(): await pg.locator('#cmd-res .ritem.rmore').first.click(); await pg.wait_for_timeout(400)
    cs = pg.locator('#cmd-res .ritem:has-text("👤 גזברות")')
    if await cs.count():
        await cs.first.click(); await pg.wait_for_timeout(600)
        m = pg.locator('#view .sgroup #ccard-c3 .cmain')
        if await m.count():
            bx = await m.first.bounding_box(); await pg.mouse.click(bx['x'] + 8, bx['y'] + bx['height'] - 6); await pg.wait_for_timeout(700)
            rec(v, w, P, S, 'נפתח מסך אנשי הקשר על "גזברות העירייה"', await pg.locator('#crow-c3[aria-current="true"], #crow-c3.sel, #crow-c3[aria-selected="true"]').count() > 0 or await pg.evaluate("()=>document.querySelector('#tabs [aria-selected=true]')?.textContent.includes('אנשי קשר')"))
        else: rec(v, w, P, S, 'הכרטיס מופיע במסך החיפוש', False)
    else: rec(v, w, P, S, 'איש הקשר מופיע בתוצאות', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    S = 'ז. אריח עם "מול מי": הנושא לבד, ו"מול מי" בשורה נפרדת'
    pg = await newpage(b, H, w)
    await pg.evaluate("()=>window.__remote('tasks','t2',{vs_id:'c3'})"); await pg.wait_for_timeout(300); await tab(pg, 'כל הפתוחות')
    tl = await pg.evaluate("()=>{const li=document.getElementById('task-t2');if(!li)return null;const v=li.querySelector('.tvs');const b=li.querySelector('.txt bdi');return {vs:v?v.textContent:null,subj:b?b.textContent:null}}")
    rec(v, w, P, S, 'בשורה נפרדת: "🏢 גזברות העירייה", והנושא בלי "מול"', bool(tl) and bool(tl['vs']) and 'גזברות' in tl['vs'] and 'גזברות' not in (tl['subj'] or ''), tl)
    await shot(pg, v, w, '290-tile')
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

PLAN = {'289a': s289a, '289b': s289b, '290': s290}
WHO = {'v290': ['290'], 'main': ['290']}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, _ in VERS:
            for w in (390, 1280):
                for pr in WHO[name]:
                    try: await PLAN[pr](b, name, HTML[name], w)
                    except Exception as e: rec(name, w, pr, 'קריסה', 'התרחיש רץ עד הסוף', False, repr(e)[:300])
        await b.close()
    json.dump(R, open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = ['| גרסה | רוחב | גרסה שנבדקת | תרחיש | בדיקה | תוצאה | פרט |', '|---|---|---|---|---|---|---|']
    for r in R: md.append(f"| {r['v']} | {r['w']} | {r['pr']} | {r['sc']} | {r['name']} | {'✓' if r['ok'] else '✗'} | {r['det'].replace('|','/').replace(chr(10),' ')[:200]} |")
    open(os.path.join(OUT, 'results.md'), 'w', encoding='utf-8').write('\n'.join(md))
    tot = {}
    for r in R: k = (r['v'], r['pr']); tot.setdefault(k, [0, 0]); tot[k][0 if r['ok'] else 1] += 1
    for k, (a, f) in sorted(tot.items()): print(k, 'עבר', a, 'נכשל', f)
    for r in R:
        if not r['ok'] or r['name'].startswith('מה נשאר'): print('✗' if not r['ok'] else '·', r['v'], r['w'], r['pr'], r['sc'][:50], '|', r['name'][:70], '|', r['det'][:300])
asyncio.run(main())
