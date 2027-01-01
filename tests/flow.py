# מעבר הלחיצות הכתוב (AGENTS.md 5ג, TEST-PLAN ג.1–ג.2).
# כל צעד ב-tests/flow.js: פעולה בלחיצה אמיתית + תוצאה צפויה, בלי שגיאה במסוף.
# כאן: 390 ו-1280, בהיר וכהה, עם נתוני הבדיקה בכמות כמו אצל היזם; ובסוף בדיקת מקלדת הטלפון.
# שימוש: python tests/flow.py <index.html> [קובץ דוח] [--browser=chromium|firefox|webkit] [--shots=DIR].
# יוצא בקוד 1 אם צעד אחד נכשל. ברירת המחדל נשארת chromium, כדי ש"בדיקות קבועות" לא ישתנו.
# עם --shots, כל רוחב/ערכה שיש בה צעד נכשל מקבל צילום מסך של המצב (לתיעוד כשל בדפדפן אחר).
import asyncio, os, sys
from playwright.async_api import async_playwright

D = os.path.dirname(os.path.abspath(__file__))
STUB = open(os.path.join(D, 'stub.js'), encoding='utf-8').read()
FLOW = open(os.path.join(D, 'flow.js'), encoding='utf-8').read()
INJ = 'window.__errs=[];addEventListener("error",e=>__errs.push("שגיאה: "+(e.message||e.type)));addEventListener("unhandledrejection",e=>__errs.push("הבטחה: "+String(e.reason&&e.reason.message||e.reason)));(()=>{const c=console.error;console.error=(...a)=>{__errs.push("מסוף: "+a.map(x=>String(x&&x.message||x)).join(" ").slice(0,160));c.apply(console,a)}})();window.confirm=()=>true;window.__dl=[];document.addEventListener("click",e=>{const a=e.target.closest&&e.target.closest("a[download]");if(a){window.__dl.push(a.download);e.preventDefault()}},true);'
CHG_OFF = "(()=>{const g=Storage.prototype.getItem;Storage.prototype.getItem=function(k){return String(k).startsWith('chg-off-')?'1':g.call(this,k)}})()"
RUNS = [(390, 844, False), (390, 844, True), (1280, 800, False), (1280, 800, True)]

# מקלדת הטלפון: בפתיחת מקלדת גובה המסך הגלוי יורד לכ-450. השדה הפעיל וכפתור "שמור" חייבים להישאר גלויים.
KEYBOARD = """async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));const vis=e=>{if(!e)return false;const r=e.getBoundingClientRect();return r.width>1&&r.height>1&&r.top>=0&&r.bottom<=innerHeight&&getComputedStyle(e).visibility!=='hidden'};
 const f=document.activeElement;f&&f.scrollIntoView&&f.scrollIntoView({block:'nearest'});await sleep(300);
 const save=[...document.querySelectorAll('.cform button,.twin .ebar button')].find(b=>/שמור/.test(b.textContent));
 return [vis(f)?'':'השדה הפעיל מוסתר', vis(save)?'':'"שמור" מוסתר'].filter(Boolean)}"""


def html(p):
    return open(p, encoding='utf-8').read().replace(
        '<script id="src0-s">', '<script>window.__heavy=1</script><script>' + STUB + '</script><script id="src0-s">', 1)


async def page(b, H, w, h, dark):
    pg = await b.new_page(viewport={'width': w, 'height': h}, is_mobile=w <= 600, has_touch=w <= 1024,
                          color_scheme='dark' if dark else 'light')
    await pg.clock.set_fixed_time('2026-12-08T10:00:00+02:00')
    await pg.add_init_script(CHG_OFF)
    await pg.add_init_script(INJ)
    await pg.route('**/*', lambda r: r.fulfill(body=H, content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
    await pg.goto('https://t.test/app'); await pg.wait_for_timeout(1200)
    return pg


async def keyboard(b, H, dark):
    out = []
    for name, opener in [('איש קשר חדש: שדה השם', "async()=>{[...document.querySelectorAll('#tabs button')].find(b=>/אנשי קשר/.test(b.textContent)).click();await new Promise(r=>setTimeout(r,600));document.querySelector('.cbar .btn.primary').click();await new Promise(r=>setTimeout(r,600));document.getElementById('c-name').focus()}"),
                         ('איש קשר חדש: שדה הטלפון', "async()=>{[...document.querySelectorAll('#tabs button')].find(b=>/אנשי קשר/.test(b.textContent)).click();await new Promise(r=>setTimeout(r,600));document.querySelector('.cbar .btn.primary').click();await new Promise(r=>setTimeout(r,600));document.getElementById('c-phone').focus()}"),
                         ('עריכת משימה: הכותרת', "async()=>{[...document.querySelectorAll('#tabs button')].find(b=>/כל הפתוחות/.test(b.textContent)).click();await new Promise(r=>setTimeout(r,600));document.querySelector('#view section.group li.item.cardrow.tile .ccat').click();await new Promise(r=>setTimeout(r,500));document.querySelector('.twin .bopen').click();await new Promise(r=>setTimeout(r,800));const i=[...document.querySelectorAll('.twin input[type=text],.twin input:not([type])')][0];i.focus()}")]:
        pg = await page(b, H, 390, 844, dark)
        try:
            await pg.evaluate(opener)
            await pg.set_viewport_size({'width': 390, 'height': 450})
            await pg.wait_for_timeout(400)
            bad = await pg.evaluate(KEYBOARD)
            out.append(('✗ ' if bad else '✓ ') + 'מקלדת טלפון פתוחה – ' + name + ' → השדה ו"שמור" גלויים' + (' — ' + ', '.join(bad) if bad else ''))
        except Exception as e:
            out.append('✗ מקלדת טלפון – ' + name + ' — ' + str(e)[:160])
        await pg.close()
    return out


async def main(path, rep_path, browser='chromium', shots=None):
    H = html(path); lines = []; fails = 0
    async with async_playwright() as p:
        b = await getattr(p, browser).launch()
        for w, h, dark in RUNS:
            pg = await page(b, H, w, h, dark)
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.add_script_tag(content=FLOW)  # evaluate על מחרוזת שמחזירה פונקציה מריץ אותה מיד – המעבר רץ פעמיים, פעם בלי רוחב
            res = await pg.evaluate('([w,d])=>window.__flow(w,d)', [w, dark])
            res += ['✗ שגיאה בדף: ' + e for e in errs]
            runs = await pg.evaluate('window.__flowRuns||0')
            if runs != 1: res.append('✗ המעבר רץ %d פעמים ברוחב הזה, ולא פעם אחת בדיוק' % runs)
            if shots and any(r.startswith('✗') for r in res):
                try:
                    os.makedirs(shots, exist_ok=True)
                    shot = os.path.join(shots, 'flow-%s-%d-%s.png' % (browser, w, 'dark' if dark else 'light'))
                    await pg.screenshot(path=shot)
                    res.append('📷 צילום מצב: ' + shot)
                except Exception as e:
                    res.append('📷 צילום המצב נכשל: ' + str(e)[:120])
            head = '### %d, %s' % (w, 'כהה' if dark else 'בהיר')
            lines.append(head); lines += res; lines.append('')
            fails += sum(1 for r in res if r.startswith('✗'))
            await pg.close()
        for dark in (False, True):
            r = await keyboard(b, H, dark)
            lines.append('### מקלדת טלפון (390), %s' % ('כהה' if dark else 'בהיר')); lines += r; lines.append('')
            fails += sum(1 for x in r if x.startswith('✗'))
        await b.close()
    total = sum(1 for l in lines if l[:1] in '✓✗')
    lines.insert(0, '## מעבר הלחיצות: %d צעדים, %d נכשלו\n' % (total, fails))
    text = '\n'.join(lines)
    print(text)
    if rep_path:
        with open(rep_path, 'a', encoding='utf-8') as f: f.write(text + '\n')
    sys.exit(1 if fails else 0)


def opt(name, default=None):
    return next((a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--%s=' % name)), default)


ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
asyncio.run(main(ARGS[0], ARGS[1] if len(ARGS) > 1 else None, opt('browser', 'chromium'), opt('shots')))
