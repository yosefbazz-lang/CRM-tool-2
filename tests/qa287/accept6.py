# בדיקת קבלה עצמאית, סבב שישי (22/12/2026): #54 אחרי התיקון, עם #58 ועם עריכה מתוך משימה ב-#48; ו-#53 אחרי תיקון הכיוון.
# נכתבה בידי הבודק העצמאי, Claude (qa-287). מריצה שוב את התרחישים של הסבבים הקודמים (accept2-4) על הגרסאות החדשות, ומוסיפה בדיקת כיוון להודעה.
# python3 -I accept6.py <stub.js> <out-dir> main=... pr54=... pr53=... combo=...   (combo = main + #54 + #48 + #58)
import sys, os, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__))
STUB, OUT = sys.argv[1], sys.argv[2]; VERS = dict(a.split('=', 1) for a in sys.argv[3:])
def load(fn, out, names):
    src = open(os.path.join(HERE, fn), encoding='utf-8').read().rsplit('asyncio.run(main())', 1)[0]
    sys.argv = [fn, STUB, out] + [f'{n}={VERS[n]}' for n in names]
    ns = {'__name__': 'qa'}; exec(compile(src, fn, 'exec'), ns); return ns
N2 = load('accept2.py', OUT + '/a2', ['main', 'pr54', 'combo'])
N3 = load('accept3.py', OUT + '/a3', ['main', 'combo'])
N4 = load('accept4.py', OUT + '/a4', ['main', 'pr53'])
R = []
FIRST = """()=>{const m=document.getElementById('toast-msg');const t=document.getElementById('toast');if(!m||!m.firstChild||t.hidden)return null;
  const tn=m.firstChild, r=document.createRange(); r.setStart(tn,0); r.setEnd(tn,1); const a=r.getBoundingClientRect(); const R=m.getBoundingClientRect();
  return {dir:getComputedStyle(m).direction, first:tn.textContent[0], fromRight:Math.round(R.right-a.right), fromLeft:Math.round(a.left-R.left), txt:m.textContent}}"""
async def dir53(b, v, H, w):
    ns = N4; pg = await ns['newpage'](b, H, w); await ns['tab'](pg, 'כל הפתוחות')
    await pg.evaluate("()=>{const li=document.getElementById('task-t0');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(400)
    if await ns['has'](pg, ns['C'] + ' .foldbtn.ff'): await pg.locator(ns['C'] + ' .foldbtn.ff').first.click(); await pg.wait_for_timeout(250)
    await pg.set_input_files('#cfi-in-t0', files=[ns['PDF']('קובץ 1.pdf'), ns['DOC']('מסמך.docx'), ns['PDF']('קובץ 3.pdf')]); await pg.wait_for_timeout(1300)
    f = await pg.evaluate(FIRST); S = 'ז. ההודעה "2 מתוך 3..." מוצגת מימין לשמאל'
    R.append({'v': v, 'w': w, 'pr': '#53', 'sc': S, 'name': 'ההודעה כתובה מימין לשמאל', 'ok': bool(f) and f['dir'] == 'rtl', 'det': str(f)})
    R.append({'v': v, 'w': w, 'pr': '#53', 'sc': S, 'name': 'ה-"2" שבתחילת ההודעה מוצג בצד ימין, בתחילת השורה', 'ok': bool(f) and f['first'] == '2' and f['fromRight'] <= 4, 'det': str(f)})
    try: await pg.locator('#toast').screenshot(path=os.path.join(OUT, f'{v}-{w}-53-toast.png'))
    except Exception: pass
    await ns['close'](pg)
async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        H = {n: open(VERS[n], encoding='utf-8').read() for n in VERS}
        jobs = [(N2, 's54', ['main', 'pr54', 'combo']), (N2, 's48', ['main', 'combo']), (N3, 's58', ['main', 'combo']), (N4, 's53b', ['main', 'pr53'])]
        for ns, fn, names in jobs:
            for n in names:
                for w in (390, 1280):
                    try: await ns[fn](b, n, H[n], w)
                    except Exception as e: ns['rec'](n, w, fn, 'קריסה', 'התרחיש רץ עד הסוף', False, repr(e)[:300])
        for n in ('main', 'pr53'):
            for w in (390, 1280):
                try: await dir53(b, n, H[n], w)
                except Exception as e: R.append({'v': n, 'w': w, 'pr': '#53', 'sc': 'קריסה', 'name': 'כיוון', 'ok': False, 'det': repr(e)[:300]})
        await b.close()
    allR = N2['R'] + N3['R'] + N4['R'] + R
    os.makedirs(OUT, exist_ok=True)
    json.dump(allR, open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = ['| גרסה | רוחב | PR | תרחיש | בדיקה | תוצאה | פרט |', '|---|---|---|---|---|---|---|']
    for r in allR: md.append(f"| {r['v']} | {r['w']} | {r['pr']} | {r['sc']} | {r['name']} | {'✓' if r['ok'] else '✗'} | {r['det'].replace('|','/').replace(chr(10),' ')[:200]} |")
    open(os.path.join(OUT, 'results.md'), 'w', encoding='utf-8').write('\n'.join(md))
    tot = {}
    for r in allR: k = (r['v'], r['pr']); tot.setdefault(k, [0, 0]); tot[k][0 if r['ok'] else 1] += 1
    for k, (a, f) in sorted(tot.items()): print(k, 'עבר', a, 'נכשל', f)
    for r in allR:
        if not r['ok']: print('✗', r['v'], r['w'], r['pr'], r['sc'][:50], '|', r['name'][:60], '|', r['det'][:250])
asyncio.run(main())
