# בדיקת קבלה עצמאית, סבב חמישי (22/12/2026): #64 ו-#65 (מספר משימה מלא בראש רשימות החיפוש).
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


async def csel(pg, cid): await pg.evaluate("(i)=>{const r=document.getElementById('crow-'+i);if(r)r.click()}", cid); await pg.wait_for_timeout(300)
async def open_edit(pg, tid):
    await tab(pg, 'כל הפתוחות')
    await pg.locator(f'#view #task-{tid} .bopen').first.click(); await pg.wait_for_timeout(600)
    return await has(pg, '#edit-text')
C = '#view .twin li.item.cardrow'
HEAVY = 'window.__heavy=1;'
LISTS = {}  # (גרסה, רוחב, מפתח) -> רשימת התוצאות, להשוואה מול main
ALL = "()=>window.__all('tasks').map(t=>[t.id,t.num,t.status,(t.contact_ids||[]).slice(),(t.related||[]).slice()])"

# ===== #64: "🔗 קשר למשימה קיימת" בכרטיס איש קשר =====
async def open_clink(pg, cid):
    await tab(pg, 'אנשי קשר'); await csel(pg, cid)
    if await has(pg, f'#view #ccard-{cid} .foldbtn.ft[aria-expanded="false"]'): await pg.click(f'#view #ccard-{cid} .foldbtn.ft'); await pg.wait_for_timeout(250)
    await pg.click(f'#view #ccard-{cid} .ct-tadd'); await pg.wait_for_timeout(200)
    await pg.click(f'#view #ccard-{cid} .addpop .clinkbtn'); await pg.wait_for_timeout(250)
    return await has(pg, f'#clink-{cid}')
async def clist(pg, cid): return await pg.evaluate("(c)=>[...document.querySelectorAll('#view #ccard-'+c+' .clinkitem')].map(b=>b.textContent)", cid)
async def s64(b, v, H, w):
    P = '#64'; cid = 'c2'
    pg = await newpage(b, H, w, pre=HEAVY)
    T = await pg.evaluate(ALL)
    elig = [t for t in T if t[2] != 'done' and cid not in t[3] and t[1]]
    nums = sorted(t[1] for t in elig)
    coll = [n for n in nums if any(m != n and str(m).startswith(str(n)) for m in nums)]
    await close(pg)
    cases = [(str(n), n, f'{n}') for n in coll[:2]] + [('#' + str(coll[0]), coll[0], f'#{coll[0]} (עם סולמית)')] if coll else []
    if not coll: rec(v, w, P, 'תנאי', 'יש משימה שהמספר שלה הוא תחילת מספר של משימה אחרת', False, nums[:20]); return
    for q, n, lab in cases:
        S = f'א. מקלידים {lab} ולוחצים Enter'
        pg = await newpage(b, H, w, pre=HEAVY)
        if not await open_clink(pg, cid): rec(v, w, P, S, 'השדה "קשר למשימה קיימת" נפתח', False); await close(pg); continue
        await pg.fill(f'#clink-{cid}', q); await pg.wait_for_timeout(250)
        L = await clist(pg, cid)
        rec(v, w, P, S, f'#{n} ראשונה ברשימה', bool(L) and L[0].startswith(f'#{n} '), L[:4])
        rest = [int(x.split()[0][1:]) for x in L if not x.startswith(f'#{n} ')]
        rec(v, w, P, S, 'שאר הרשימה מהמספר הגבוה לנמוך, כמו קודם', rest == sorted(rest, reverse=True), rest)
        if q == str(n): await shot(pg, v, w, f'64-{n}')
        before = {t[0]: t[3] for t in await pg.evaluate(ALL)}
        await pg.press(f'#clink-{cid}', 'Enter'); await pg.wait_for_timeout(900)
        after = {t[0]: t[3] for t in await pg.evaluate(ALL)}
        tid = next(t[0] for t in T if t[1] == n)
        chg = [k for k in after if after[k] != before.get(k)]
        rec(v, w, P, S, f'Enter שייך את משה כהן ל-#{n}, ורק לה', chg == [tid] and cid in after[tid], chg)
        tt = await pg.evaluate("()=>{const t=document.getElementById('toast');return t&&!t.hidden?document.getElementById('toast-msg').textContent:''}")
        rec(v, w, P, S, f'ההודעה אומרת #{n}', f'#{n}.' in tt, tt)
        rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    # מספר חלקי שאין משימה בדיוק במספר הזה: הסדר לא משתנה
    part = next((p for p in [str(x) for x in range(10, 130)] if not any(str(m) == p for m in nums) and sum(str(m).startswith(p) for m in nums) >= 2), None)
    for q, lab in ([(part, f'ב. מספר חלקי {part}, בלי משימה במספר הזה')] if part else []) + [('לברר', 'ג. חיפוש במילה "לברר"')]:
        pg = await newpage(b, H, w, pre=HEAVY)
        if await open_clink(pg, cid):
            await pg.fill(f'#clink-{cid}', q); await pg.wait_for_timeout(250)
            L = await clist(pg, cid); LISTS[(v, w, '64:' + q)] = L
            ns = [int(x.split()[0][1:]) for x in L if x.startswith('#')]
            rec(v, w, P, lab, 'הרשימה מהמספר הגבוה לנמוך, כמו קודם', bool(ns) and ns == sorted(ns, reverse=True), L[:5])
        else: rec(v, w, P, lab, 'השדה נפתח', False)
        rec(v, w, P, lab, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ===== #65: רשימות "＋ הוסף" בתוך משימה =====
async def pick_pair(pg, tgt):
    # big: משימה פתוחה עם מספר דו-ספרתי; low: משימה עם מספר נמוך יותר, שנושאה מזכיר את big
    return await pg.evaluate("""(g)=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.num&&t.id!==g).sort((a,b)=>a.num-b.num);
      const big=T.filter(t=>t.num>=10&&t.num<100).pop()||T.find(t=>t.num>=10), low=T.find(t=>t.num<big.num&&t.id!==big.id);
      window.__remote('tasks',low.id,{text:'לבדוק את סעיף '+big.num+' במכתב'}); return [big.id,big.num,low.id,low.num]}""", tgt)
async def open_add(pg, scope, item):
    ad = pg.locator(f'{scope} .addmenu-btn.rel-add').first
    if not await ad.count(): return False
    await ad.click(); await pg.wait_for_timeout(200)
    it = pg.locator(f'.addpop-item:has-text("{item}")').first
    if not await it.count(): return False
    await it.click(); await pg.wait_for_timeout(250); return True
VIS = "()=>[...document.querySelectorAll('.addpop .addpop-res .addpop-item')].filter(x=>x.getClientRects().length).map(x=>(x.disabled?'[x] ':'')+x.textContent)"
async def s65(b, v, H, w):
    P = '#65'; tgt = 't2'
    for where in ('editor', 'card'):
        WH = 'חלון העריכה' if where == 'editor' else 'כרטיס המשימה'
        for q_mode in ('num', 'hash'):
            pg = await newpage(b, H, w)
            bid, bn, lid, ln = await pick_pair(pg, tgt); await pg.wait_for_timeout(400)
            q = str(bn) if q_mode == 'num' else '#' + str(bn)
            S = f'א. {WH}, "קשר למשימה קיימת": מקלידים {q}, ו-#{ln} מזכירה את {bn} בנושא'
            if where == 'editor':
                ok = await open_edit(pg, tgt)
                if ok and await has(pg, '.twin .efold .foldbtn.fr'): await pg.locator('.twin .efold .foldbtn.fr').click(); await pg.wait_for_timeout(300)
                scope = '.twin .efold'
            else:
                await tab(pg, 'כל הפתוחות')
                await pg.evaluate("(t)=>{const li=document.getElementById('task-'+t);li&&li.querySelector('.ccat').click()}", tgt); await pg.wait_for_timeout(400)
                if await has(pg, C + ' .foldbtn.fr'): await pg.locator(C + ' .foldbtn.fr').first.click(); await pg.wait_for_timeout(300)
                scope = C; ok = True
            if not (ok and await open_add(pg, scope, 'קשר למשימה קיימת')): rec(v, w, P, S, 'הרשימה נפתחה', False); await close(pg); continue
            await pg.keyboard.type(q); await pg.wait_for_timeout(300)
            L = await pg.evaluate(VIS)
            rec(v, w, P, S, f'#{bn} ראשונה ברשימה', bool(L) and L[0].startswith(f'#{bn} '), L[:3])
            if q_mode == 'num': await shot(pg, v, w, f'65-{where}')
            await pg.keyboard.press('Enter'); await pg.wait_for_timeout(700)
            if where == 'editor':
                rows = await pg.evaluate("()=>[...document.querySelectorAll('.twin .efold .rbox .lnum, .twin .efold .lbox .lnum')].map(x=>x.textContent)")
                rec(v, w, P, S, f'Enter הוסיף לרשימה את #{bn} ולא את #{ln}', f'#{bn}' in rows and f'#{ln}' not in rows, rows)
                await pg.locator('.twin .ebar .btn.primary').first.click(); await pg.wait_for_timeout(900)
            t = await get(pg, 'tasks', tgt); rl = t.get('related') or []
            rec(v, w, P, S, f'נשמר: #{tgt[1:]} קשורה ל-#{bn} ולא ל-#{ln}', bid in rl and lid not in rl, rl)
            rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
    # רשימות שלא אמורות להשתנות: מילה, ו"קישור קיים" / "קובץ קיים" עם מספר
    for key, item, q, lab in (('rel', 'קשר למשימה קיימת', 'לשלוח', 'ב. "קשר למשימה קיימת", חיפוש במילה "לשלוח"'),
                              ('lnk', 'קישור קיים', '1', 'ג. "קישור קיים ממשימה אחרת", חיפוש 1'),
                              ('fil', 'קובץ קיים', '1', 'ד. "קובץ קיים ממשימה אחרת", חיפוש 1')):
        pg = await newpage(b, H, w, pre=HEAVY)
        ok = await open_edit(pg, tgt)
        fb = {'rel': 'fr', 'lnk': 'fl', 'fil': 'ff'}[key]
        if ok and await has(pg, f'.twin .efold .foldbtn.{fb}'): await pg.locator(f'.twin .efold .foldbtn.{fb}').click(); await pg.wait_for_timeout(300)
        btn = {'rel': 'rel-add', 'lnk': 'lnk-add', 'fil': 'fil-add'}[key]
        ad = pg.locator(f'.twin .efold .addmenu-btn.{btn}').first
        if ok and await ad.count():
            await ad.click(); await pg.wait_for_timeout(200)
            await pg.locator(f'.addpop-item:has-text("{item}")').first.click(); await pg.wait_for_timeout(250)
            await pg.keyboard.type(q); await pg.wait_for_timeout(300)
            L = await pg.evaluate(VIS); LISTS[(v, w, '65:' + key)] = L
            rec(v, w, P, lab, 'יש תוצאות', bool(L), L[:4])
        else: rec(v, w, P, lab, 'הרשימה נפתחה', False)
        rec(v, w, P, lab, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

PLAN = {'#64': s64, '#65': s65}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        base = VERS[0][0]
        for name, _ in VERS:
            H = HTML[name]
            prs = list(PLAN) if name in (base, 'combo') else [name.replace('pr', '#')]
            for w in (390, 1280):
                for pr in prs:
                    try: await PLAN[pr](b, name, H, w)
                    except Exception as e: rec(name, w, pr, 'קריסה', 'התרחיש רץ עד הסוף', False, repr(e)[:300])
        await b.close()
    # הרשימות שלא אמורות להשתנות: אותו סדר בדיוק כמו ב-main
    for (vv, ww, k), L in list(LISTS.items()):
        if vv == base: continue
        m = LISTS.get((base, ww, k))
        rec(vv, ww, '#' + k.split(':')[0], 'השוואה ל-main', f'הרשימה "{k.split(":",1)[1]}" באותו סדר בדיוק כמו ב-main', m is not None and L == m, (L[:4], (m or [])[:4]))
    json.dump(R, open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = ['| גרסה | רוחב | PR | תרחיש | בדיקה | תוצאה | פרט |', '|---|---|---|---|---|---|---|']
    for r in R: md.append(f"| {r['v']} | {r['w']} | {r['pr']} | {r['sc']} | {r['name']} | {'✓' if r['ok'] else '✗'} | {r['det'].replace('|','/').replace(chr(10),' ')[:200]} |")
    open(os.path.join(OUT, 'results.md'), 'w', encoding='utf-8').write('\n'.join(md))
    tot = {}
    for r in R: k = (r['v'], r['pr']); tot.setdefault(k, [0, 0]); tot[k][0 if r['ok'] else 1] += 1
    for k, (a, f) in sorted(tot.items()): print(k, 'עבר', a, 'נכשל', f)
    for r in R:
        if not r['ok']: print('✗', r['v'], r['w'], r['pr'], r['sc'][:50], '|', r['name'][:60], '|', r['det'][:250])
asyncio.run(main())
