# בדיקת קבלה עצמאית, סבב רביעי (22/12/2026): בדיקה חוזרת של #53 ו-#56 אחרי התיקונים.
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


# ===== סבב רביעי: בדיקה חוזרת של #53 (הודעות על קבצים שלא נוספו) ו-#56 (בלי "(ד2)") אחרי התיקונים =====
C = '#view .twin li.item.cardrow'
PDF = lambda n: {'name': n, 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4 a'}
DOC = lambda n: {'name': n, 'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'buffer': b'PK'}
TOASTVIS = """()=>{const t=document.getElementById('toast');if(!t||t.hidden)return null;const r=t.getBoundingClientRect();const m=document.getElementById('toast-msg');
  return {txt:m.textContent, inView:r.left>=0&&r.right<=innerWidth+1&&r.top>=0&&r.bottom<=innerHeight+1, clip:m.scrollWidth>m.clientWidth+2||m.scrollHeight>m.clientHeight+2, w:Math.round(r.width), h:Math.round(r.height)}}"""
async def s53b(b, v, H, w):
    P = '#53'
    cases = [('א. Word באמצע שלושה', [PDF('קובץ 1.pdf'), DOC('מסמך.docx'), PDF('קובץ 3.pdf')], 2, ['2 מתוך 3', 'לא נוסף', 'מסמך.docx', 'PDF']),
             ('ב. שני קבצי Word בלבד', [DOC('א.docx'), DOC('ב.docx')], 0, ['אף קובץ לא נוסף', 'לא נוספו', 'א.docx', 'ב.docx']),
             ('ג. קובץ Word אחד', [DOC('יחיד.docx')], 0, ['הקובץ לא נוסף', 'יחיד.docx']),
             ('ד. שלושה קבצים תקינים', [PDF('x1.pdf'), PDF('x2.pdf'), PDF('x3.pdf')], 3, ['3 קבצים נוספו']),
             ('ה. קובץ תקין אחד', [PDF('אחד.pdf')], 1, ['אחד.pdf', 'נוסף'])]
    for where in ('card', 'editor'):
        for name, F, want, words in cases:
            S = f'{name} ({"כרטיס המשימה" if where=="card" else "חלון העריכה"})'
            pg = await newpage(b, H, w); await tab(pg, 'כל הפתוחות')
            if where == 'card':
                await pg.evaluate("()=>{const li=document.getElementById('task-t0');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
                if await has(pg, C + ' .foldbtn.ff'): await pg.locator(C + ' .foldbtn.ff').first.click(); await pg.wait_for_timeout(250)
            else:
                await pg.locator('#view #task-t0 .bopen').first.click(); await pg.wait_for_timeout(600)
                if await has(pg, '.twin .efold .foldbtn.ff'): await pg.locator('.twin .efold .foldbtn.ff').first.click(); await pg.wait_for_timeout(250)
            n0 = len((await get(pg, 'tasks', 't0')).get('files') or [])
            await pg.evaluate("()=>{window.__w=[]}")
            await pg.set_input_files('#cfi-in-t0', files=F); await pg.wait_for_timeout(1300)
            t = await get(pg, 'tasks', 't0'); tv = await pg.evaluate(TOASTVIS)
            writes = await pg.evaluate("()=>(window.__w||[]).filter(x=>x[1]==='tasks'&&x[2]==='t0'&&x[3]&&x[3].files).length")
            rec(v, w, P, S, f'נוספו {want} קבצים, ברישום {"אחד" if want else "אפס"}', len(t.get('files') or []) == n0 + want and writes == (1 if want else 0), (len(t.get('files') or []) - n0, writes))
            rec(v, w, P, S, 'ההודעה האחרונה אומרת ' + ', '.join(words), bool(tv) and all(x in tv['txt'] for x in words), tv and tv['txt'])
            rec(v, w, P, S, 'ההודעה כולה על המסך ולא נחתכת', bool(tv) and tv['inView'] and not tv['clip'], tv)
            if name.startswith('א'): await shot(pg, v, w, f'53b-{where}-mix')
            rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)
TIP = "()=>{const t=document.querySelector('.fixtip');return t&&!t.hidden?t.textContent.trim():null}"
async def s56b(b, v, H, w):
    P = '#56'; S = 'ו. השמות במצב תיקון בלי "(ד2)"'
    pg = await newpage(b, H, w); await tab(pg, 'כל הפתוחות')
    await pg.evaluate("()=>document.getElementById('fix-float-btn').click()"); await pg.wait_for_timeout(300)
    for sel, want in (('.ccat', 'TSK-62'), ('.bnext', 'TSK-63'), ('.blastl', 'TSK-64')):
        loc = pg.locator(f'#view #task-t0 {sel}')
        if await loc.count():
            await loc.first.hover(); await pg.wait_for_timeout(250); tp = await pg.evaluate(TIP)
            rec(v, w, P, S, f'"{sel}": {want}, עם שם ובלי "(ד2)"', bool(tp) and tp.startswith('[' + want + ']') and 'ד2' not in tp, tp)
        else: rec(v, w, P, S, f'{sel} קיים', False)
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

PLAN = {'#53': s53b, '#56': s56b}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        base = VERS[0][0]
        for name, _ in VERS:
            H = HTML[name]
            prs = list(PLAN) if name == base else [name.replace('pr', '#')]
            for w in (390, 1280):
                for pr in prs:
                    try: await PLAN[pr](b, name, H, w)
                    except Exception as e: rec(name, w, pr, 'קריסה', 'התרחיש רץ עד הסוף', False, repr(e)[:300])
        await b.close()
    json.dump(R, open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = ['| גרסה | רוחב | PR | תרחיש | בדיקה | תוצאה | פרט |', '|---|---|---|---|---|---|---|']
    for r in R: md.append(f"| {r['v']} | {r['w']} | {r['pr']} | {r['sc']} | {r['name']} | {'✓' if r['ok'] else '✗'} | {r['det'].replace('|','/').replace(chr(10),' ')[:200]} |")
    open(os.path.join(OUT, 'results.md'), 'w', encoding='utf-8').write('\n'.join(md))
    tot = {}
    for r in R: k = (r['v'], r['pr']); tot.setdefault(k, [0, 0]); tot[k][0 if r['ok'] else 1] += 1
    for k, (a, f) in sorted(tot.items()): print(k, 'עבר', a, 'נכשל', f)
    for r in R:
        if not r['ok'] and r['v'] != base: print('✗', r['v'], r['w'], r['pr'], r['sc'][:40], '|', r['name'][:60], '|', r['det'][:250])
asyncio.run(main())
