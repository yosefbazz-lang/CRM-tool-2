# בדיקת קבלה עצמאית, סבב שביעי (22/12/2026): #63 (כפתורי הקובץ באותו מקום בכל שורה) ו-#66 (רוחב שדה "נושא המשימה").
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

# ===== #63: ⬇️ ו-🗑️ באותו מקום ובאותו מרחק בכל שורת קובץ =====
FILES = [{'id': 'asfile000000000000000000000071', 'name': 'א.pdf', 'type': 'application/pdf', 'size': 1200},
         {'id': 'asfile000000000000000000000072', 'name': 'סיכום פגישה עם רואה החשבון לגבי הדוח השנתי והקבלות של השנה כולה.pdf', 'type': 'application/pdf', 'size': 245000},
         {'id': 'asfile000000000000000000000073', 'name': 'scan_2026_12_invoice-final-version.pdf', 'type': 'application/pdf', 'size': 99000},
         {'id': 'asfile000000000000000000000074', 'name': 'תמונה.png', 'type': 'image/png', 'size': 5000}]
ROWS = """(s)=>{const box=document.querySelector(s);if(!box)return null;const B=box.getBoundingClientRect();
  return {box:[Math.round(B.left),Math.round(B.right)], vw:innerWidth, docw:document.documentElement.scrollWidth, rows:[...box.querySelectorAll('.lrow')].filter(r=>r.querySelector('.fdown')).map(r=>{const R=r.getBoundingClientRect(),
   n=r.querySelector('.lnk').getBoundingClientRect(), d=r.querySelector('.fdown').getBoundingClientRect(), x=r.querySelector('.lkdel').getBoundingClientRect();
   return {row:[Math.round(R.left),Math.round(R.right)], name:[Math.round(n.left),Math.round(n.right)], down:[Math.round(d.left),Math.round(d.right)], del:[Math.round(x.left),Math.round(x.right)], h:Math.round(R.height)}})}}"""
async def s63(b, v, H, w):
    P = '#63'
    for where in ('card', 'editor'):
        WH = 'כרטיס המשימה' if where == 'card' else 'חלון העריכה'
        S = f'א. {WH}: ארבעה קבצים, שמות קצרים וארוכים'
        pg = await newpage(b, H, w)
        await pg.evaluate("(F)=>window.__remote('tasks','t0',{files:F})", FILES); await pg.wait_for_timeout(400)
        await tab(pg, 'כל הפתוחות')
        if where == 'card':
            await pg.evaluate("()=>{const li=document.getElementById('task-t0');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
            if await has(pg, C + ' .foldbtn.ff'): await pg.locator(C + ' .foldbtn.ff').first.click(); await pg.wait_for_timeout(300)
            box = C + ' .fibox'
        else:
            await pg.locator('#view #task-t0 .bopen').first.click(); await pg.wait_for_timeout(600)
            if await has(pg, '.twin .efold .foldbtn.ff'): await pg.locator('.twin .efold .foldbtn.ff').first.click(); await pg.wait_for_timeout(300)
            box = '.twin .efold .fibox'
        m = await pg.evaluate(ROWS, box)
        rows = (m or {}).get('rows') or []
        rec(v, w, P, S, 'ארבע שורות קבצים, בכל אחת ⬇️ ו-🗑️', len(rows) == 4, len(rows))
        if len(rows) == 4:
            dl = {r['down'][0] for r in rows}; xl = {r['del'][0] for r in rows}
            rec(v, w, P, S, '⬇️ באותו מקום בכל השורות', max(dl) - min(dl) <= 1, [r['down'] for r in rows])
            rec(v, w, P, S, '🗑️ באותו מקום בכל השורות', max(xl) - min(xl) <= 1, [r['del'] for r in rows])
            gaps = {r['down'][0] - r['del'][1] for r in rows}
            rec(v, w, P, S, 'אותו מרחק בין ⬇️ ל-🗑️ בכל השורות', max(gaps) - min(gaps) <= 1, sorted(gaps))
            rec(v, w, P, S, 'הכפתורים בצד שמאל (סוף השורה), והשם מימין להם בלי חפיפה',
                all(r['del'][0] - r['row'][0] <= 24 and r['name'][0] >= r['down'][1] - 1 for r in rows), [(r['row'], r['name'], r['down'], r['del']) for r in rows])
            rec(v, w, P, S, 'כל שורה בתוך הריבוע, והדף לא רחב מהמסך', all(r['row'][0] >= m['box'][0] - 1 and r['row'][1] <= m['box'][1] + 1 for r in rows) and m['docw'] <= m['vw'], (m['box'], m['docw'], m['vw']))
            await shot(pg, v, w, f'63-{where}')
            # הכפתור 🗑️ עדיין עובד: הקובץ השני יוצא מהמשימה
            await pg.locator(box + ' .lrow .lkdel').nth(1).click(); await pg.wait_for_timeout(600)
            t = await get(pg, 'tasks', 't0'); fs = [f['id'] for f in (t.get('files') or [])]
            if where == 'card': rec(v, w, P, S, '🗑️ בשורה השנייה מוציא את הקובץ השני ורק אותו', fs == [FILES[0]['id'], FILES[2]['id'], FILES[3]['id']], fs)
            else:
                rows2 = (await pg.evaluate(ROWS, box) or {}).get('rows') or []
                rec(v, w, P, S, '🗑️ בשורה השנייה מוריד אותה מהרשימה', len(rows2) == 3, len(rows2))
        rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

# ===== #66: רוחב שדה "נושא המשימה" לפי התוכן =====
M = """()=>{const f=document.getElementById('edit-text'),e=f&&f.closest('.editor');if(!f||!e)return null;const a=f.getBoundingClientRect(),c=e.getBoundingClientRect();
  const vs=document.querySelector('.editor .vspick')||null, V=vs&&vs.getBoundingClientRect();
  return {w:Math.round(a.width),h:Math.round(a.height),ew:Math.round(c.width),out:Math.round(Math.max(c.left-a.left,a.right-c.right)),hid:f.scrollHeight-f.clientHeight,sw:f.scrollWidth-f.clientWidth,
          right:Math.round(c.right-a.right), vsw:V?Math.round(V.width):null, docw:document.documentElement.scrollWidth, vw:innerWidth}}"""
async def s66(b, v, H, w):
    P = '#66'
    S = 'א. חלון העריכה: נושא קצר, מקלידים עוד, נושא ארוך מאוד, ושמירה'
    pg = await newpage(b, H, w)
    if not await open_edit(pg, 't1'): rec(v, w, P, S, 'חלון העריכה נפתח', False); await close(pg); return
    f = pg.locator('#edit-text'); s0 = await pg.evaluate(M)
    await f.click(); await pg.keyboard.press('Control+A'); await pg.keyboard.type('מכתב', delay=10); await pg.wait_for_timeout(250); s1 = await pg.evaluate(M)
    await shot(pg, v, w, '66-short')
    rec(v, w, P, S, f'נושא קצר: השדה צר, בערך ברוחב "מול מי" ({s1["w"]}; מול מי {s1["vsw"]}; החלון {s1["ew"]})', s1['w'] <= 380 if w >= 700 else s1['w'] <= s1['ew'], s1)
    rec(v, w, P, S, 'נושא קצר: השדה מיושר לימין, כמו שאר השדות', s1['right'] <= 30, s1['right'])
    await pg.keyboard.type(' לרואה החשבון על הדוח השנתי', delay=5); await pg.wait_for_timeout(250); s2 = await pg.evaluate(M)
    rec(v, w, P, S, 'כשמקלידים עוד, השדה גדל ולא מסתיר טקסט', s2['w'] >= s1['w'] and s2['hid'] <= 2 and s2['sw'] <= 1, (s1['w'], s2))
    L = 'לברר מול חברת הביטוח למה לא התקבל עדיין ההחזר על תיקון הרכב מחודש שעבר, ולבקש מספר פנייה, ולשלוח את האישור לרואה החשבון לפני סוף השנה, ולא לשכוח את הקבלות'
    await pg.keyboard.press('Control+A'); await pg.keyboard.type(L, delay=1); await pg.wait_for_timeout(300); s3 = await pg.evaluate(M)
    await shot(pg, v, w, '66-long')
    rec(v, w, P, S, 'נושא ארוך: השדה עד רוחב החלון ולא יוצא ממנו', s3['out'] <= 1 and s3['w'] >= s3['ew'] - 60, s3)
    rec(v, w, P, S, 'נושא ארוך: כל הטקסט גלוי (עובר שורה, בלי גלילה בתוך השדה)', s3['hid'] <= 2 and s3['sw'] <= 1 and s3['h'] > s1['h'], (s1['h'], s3))
    rec(v, w, P, S, 'הדף לא רחב מהמסך', s3['docw'] <= s3['vw'], (s3['docw'], s3['vw']))
    await pg.keyboard.press('Control+A'); await pg.keyboard.press('Delete'); await pg.wait_for_timeout(200); s4 = await pg.evaluate(M)
    rec(v, w, P, S, 'שדה ריק: לא מתכווץ לאפס', s4['w'] >= min(300, s4['ew'] - 40), s4)
    await pg.keyboard.type('נושא חדש לבדיקה'); await pg.locator('.twin .ebar .btn.primary').first.click(); await pg.wait_for_timeout(900)
    t = await get(pg, 'tasks', 't1'); rec(v, w, P, S, '"שמור" שומר את הנושא החדש', t.get('text') == 'נושא חדש לבדיקה', t.get('text'))
    rec(v, w, P, S, 'בלי שגיאות בדף', not noerr(pg), noerr(pg)); await close(pg)

PLAN = {'#63': s63, '#66': s66}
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
    json.dump(R, open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = ['| גרסה | רוחב | PR | תרחיש | בדיקה | תוצאה | פרט |', '|---|---|---|---|---|---|---|']
    for r in R: md.append(f"| {r['v']} | {r['w']} | {r['pr']} | {r['sc']} | {r['name']} | {'✓' if r['ok'] else '✗'} | {r['det'].replace('|','/').replace(chr(10),' ')[:200]} |")
    open(os.path.join(OUT, 'results.md'), 'w', encoding='utf-8').write('\n'.join(md))
    tot = {}
    for r in R: k = (r['v'], r['pr']); tot.setdefault(k, [0, 0]); tot[k][0 if r['ok'] else 1] += 1
    for k, (a, f) in sorted(tot.items()): print(k, 'עבר', a, 'נכשל', f)
    for r in R:
        if not r['ok']: print('✗', r['v'], r['w'], r['pr'], r['sc'][:50], '|', r['name'][:70], '|', r['det'][:300])
asyncio.run(main())
