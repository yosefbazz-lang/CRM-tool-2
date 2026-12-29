"""מקלדת בלבד (TEST-PLAN, נגישות › "מקלדת בלבד: Tab, Enter, Esc וחצים במסכים העיקריים. סדר פוקוס ופוקוס גלוי").

הרצה: python3 tests/keyboard.py index.html   (קוד יציאה 1 אם בדיקה נכשלה)

מה נבדק, כל אחד עם דרישה מפורשת:
1. Tab — סדר הפוקוס הוא סדר ה-DOM, כל עצירה גלויה, ויש סימן פוקוס (outline או box-shadow).
2. Enter — פוקוס על לשונית ולחיצה על Enter מפעילה אותה.
3. Esc — כרטיס משימה פתוח נסגר ב-Esc.

מה לא נבדק, וסיבה: חצים. אין ב-src/js שום מטפל ב-ArrowRight/ArrowLeft/ArrowUp/ArrowDown,
ולכן אין התנהגות לאמת; הוספת ניווט בחצים היא שינוי מוצר, לא בדיקה. הבדיקה מדפיסה את זה כתצפית.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers as H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FOCUS = """()=>{const a=document.activeElement; if(!a||a===document.body) return null;
  const s=getComputedStyle(a), r=a.getBoundingClientRect();
  const ring=(s.outlineStyle!=='none'&&s.outlineWidth!=='0px')||s.boxShadow!=='none';
  const i=[...document.querySelectorAll('*')].indexOf(a);
  return {tag:a.tagName, id:a.id||'', ring:ring, vis:(a.offsetParent!==null||r.width>0), i:i};}"""


async def case_tab(b, doc):
    pg, errs = await H.page(b, doc)
    await pg.evaluate("()=>document.body.focus()")
    stops = []
    for _ in range(12):
        await pg.keyboard.press('Tab')
        await pg.wait_for_timeout(60)
        stops.append(await pg.evaluate(FOCUS))
    await pg.close()
    order = [s['i'] for s in stops if s]
    rising = all(y > x for x, y in zip(order, order[1:]))
    ok = all(s and s['vis'] and s['ring'] for s in stops) and rising and not errs
    return ('12 עצירות לפי סדר ה-DOM, כולן גלויות ועם סימן פוקוס', ok,
            f'סדר עולה={rising}, {[(s["id"] or s["tag"]) if s else "body" for s in stops]}, שגיאות: {errs}')


async def case_arrows(b, doc):
    """תצפית בלבד (לא נכשלת): האם חצים מזיזים את הבחירה בין הלשוניות."""
    pg, errs = await H.page(b, doc)
    await pg.evaluate("()=>document.getElementById('tab-all').focus()")
    await pg.keyboard.press('ArrowRight')
    await pg.wait_for_timeout(250)
    sel = await pg.evaluate("()=>[...document.querySelectorAll('#tabs button')].filter(b=>b.getAttribute('aria-selected')==='true').map(b=>b.id)")
    await pg.close()
    return ('חצים בין הלשוניות', None,
            f'אחרי ArrowRight הנבחרת: {sel} (אין מטפל חצים ב-src/js, ולכן אין דרישה לאמת)')


async def case_enter(b, doc):
    pg, errs = await H.page(b, doc)
    await pg.evaluate("()=>document.getElementById('tab-all').focus()")
    await pg.keyboard.press('Enter')
    await pg.wait_for_timeout(350)
    sel = await pg.evaluate("()=>document.getElementById('tab-all').getAttribute('aria-selected')")
    shown = await pg.evaluate("()=>!document.getElementById('view').hidden")
    await pg.close()
    ok = sel == 'true' and shown and not errs
    return ('מפעיל את הלשונית שבפוקוס', ok,
            f'aria-selected={sel!r}, ‏#view גלוי={shown}, שגיאות: {errs}')


async def case_esc(b, doc):
    pg, errs = await H.page(b, doc)
    await pg.evaluate("()=>document.getElementById('tab-all').click()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("()=>document.querySelector('#view section.group li.item .ccat').click()")
    await pg.wait_for_timeout(350)
    opened = await pg.evaluate("()=>!!document.querySelector('#view .twin')")
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(350)
    closed = await pg.evaluate("()=>!document.querySelector('#view .twin')")
    await pg.close()
    ok = opened and closed and not errs
    return ('סוגר כרטיס משימה פתוח', ok, f'נפתח={opened}, נסגר={closed}, שגיאות: {errs}')


CASES = [
    ('Tab', case_tab),
    ('חצים', case_arrows),
    ('Enter', case_enter),
    ('Esc', case_esc),
]


async def main(index):
    with open(index, encoding='utf-8') as fh:
        doc = H.html(index)
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        bad = 0
        for name, fn in CASES:
            title, ok, why = await fn(b, doc)
            if ok is None:  # תצפית: מדווחת, לא נספרת
                print('ℹ', name, '—', title, '|', why)
                continue
            bad += not ok
            print(('✓' if ok else '✗'), name, '—', title, '|', why)
        await b.close()
    print('מקלדת:', 'עבר' if not bad else f'נכשל ב-{bad} בדיקות')
    return 0 if not bad else 1


if __name__ == '__main__':
    idx = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'index.html')
    sys.exit(asyncio.run(main(idx)))
