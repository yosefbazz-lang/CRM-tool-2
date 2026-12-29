"""דפדפנים (BROWSERS-001; TEST-PLAN, תאימות › דפדפנים: "כל מה שנבדק ב-Chromium צריך לעבוד גם ב-Firefox וב-Safari").

הרצה: python tests/cross_browser.py index.html [--browsers=chromium,firefox,webkit]
ברירת מחדל: כל שלושת המנועים. workflow משלו: .github/workflows/cross-browser.yml.

כל מנוע מריץ את אותו מסלול משתמש בדיוק, וכשל במנוע אחד לא מסתיר את האחרים.
B1  טעינה: שש לשוניות, אין שגיאת דף.
B2  יצירה משורת היצירה: המשימה נשמרת ומופיעה ב"למיון".
B3  פתיחת כרטיס משימה וסגירתו ב-X.
B4  בחירת איש קשר פותחת את הכרטיס שלו.
B5  טלפון (390px): אין חריגה לרוחב, שורת הלשוניות נראית, ולחיצה על לשונית עוברת.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import html, page  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

ALL_BROWSERS = ('chromium', 'firefox', 'webkit')
OVERFLOW = "()=>{const d=document.documentElement; return d.scrollWidth-d.clientWidth}"
TABS = "()=>[...document.querySelectorAll('#tabs .tab')].map(t=>t.id)"


async def click_tab(pg, tab_id):
    await pg.evaluate("(id)=>{const t=document.getElementById(id); if(t) t.click()}", tab_id)
    await pg.wait_for_timeout(300)


async def flow(b, H):
    r = {}
    pg, errs = await page(b, H)
    tabs = await pg.evaluate(TABS)
    r['B1 שש לשוניות נטענו'] = len(tabs) == 6
    r['B1 אין שגיאת דף בטעינה'] = not errs

    await pg.fill('#capture', 'משימה בין-דפדפנית')
    await pg.evaluate("()=>document.getElementById('capture-form').requestSubmit()")
    await pg.wait_for_timeout(800)
    r['B2 המשימה נשמרה'] = await pg.evaluate("()=>window.__all('tasks').some(t=>t.text==='משימה בין-דפדפנית')")
    await click_tab(pg, 'tab-inbox')
    r['B2 היא מוצגת ב"למיון"'] = await pg.evaluate("()=>document.getElementById('view').innerText.includes('משימה בין-דפדפנית')")

    await click_tab(pg, 'tab-all')
    opened = await pg.evaluate("()=>{const li=document.getElementById('task-t1'); const c=li&&li.querySelector('.ccat'); if(c){c.click(); return true} return false}")
    await pg.wait_for_timeout(400)
    r['B3 הכרטיס נפתח'] = opened and await pg.evaluate("()=>!!document.querySelector('#view .twin')")
    r['B3 הכרטיס נסגר ב-X'] = await pg.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x'); if(x)x.click(); return !document.querySelector('#view .twin')}")

    await click_tab(pg, 'tab-contacts')
    await pg.evaluate("()=>{const r=document.getElementById('crow-c1'); if(r) r.click()}")
    await pg.wait_for_timeout(350)
    r['B4 כרטיס איש הקשר נפתח'] = await pg.evaluate("()=>!!document.querySelector('#ccard-c1')")
    r['B4 אין שגיאת דף אחרי כל המסלול'] = not errs
    await pg.close()

    m, merrs = await page(b, H, w=390)
    r['B5 טלפון: אין חריגה לרוחב'] = await m.evaluate(OVERFLOW) <= 0
    r['B5 טלפון: שורת הלשוניות נראית'] = await m.evaluate("()=>{const t=document.getElementById('tabs'); if(!t) return false; const b=t.getBoundingClientRect(); return b.width>0&&b.height>0}")
    await click_tab(m, 'tab-all')
    r['B5 טלפון: לחיצה על לשונית עוברת'] = await m.evaluate("()=>!!document.querySelector('#view section.group')")
    r['B5 טלפון: אין חריגה לרוחב אחרי מעבר'] = await m.evaluate(OVERFLOW) <= 0
    r['B5 טלפון: אין שגיאת דף'] = not merrs
    await m.close()
    return r


async def main(path, browsers):
    H = html(path); bad = 0
    async with async_playwright() as p:
        for name in browsers:
            try:
                b = await getattr(p, name).launch()
            except Exception as e:
                print(f'✗ {name}: הדפדפן לא עלה — {str(e).splitlines()[0][:160]}')
                bad += 1
                continue
            try:
                r = await flow(b, H)
            except Exception as e:
                r = {'המסלול רץ עד הסוף': False}
                print(f'    (שגיאה: {str(e).splitlines()[0][:160]})')
            finally:
                await b.close()
            fails = [k for k, v in r.items() if not v]
            bad += bool(fails)
            print(f'{"✓" if not fails else "✗"} {name}: {len(r) - len(fails)} מתוך {len(r)}')
            for k in fails:
                print(f'    ✗ {k}')
    print(f'דפדפנים: {"עבר" if not bad else f"נכשל ב-{bad} מתוך {len(browsers)} מנועים"}')
    return bad


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    names = ALL_BROWSERS
    for a in sys.argv[2:]:
        if a.startswith('--browsers='):
            names = tuple(x.strip() for x in a.split('=', 1)[1].split(',') if x.strip())
    sys.exit(1 if asyncio.run(main(sys.argv[1], names)) else 0)
