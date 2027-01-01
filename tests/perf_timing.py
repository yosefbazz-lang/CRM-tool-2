"""בדיקת זמן תגובה (OPENHANDS-QUEUE-003 פריט 5): מודדת את העבודה שהכלי עושה, לא את הרשת.

כל מדידה נעשית בתוך הדף עם performance.now(), דרך לחיצות אמיתיות בממשק, ולכן אינה תלויה
במהירות של GitHub או של המכריץ. הבדיקה נכשלת רק בחריגה מתקציב שנקבע לפי מדידה אמיתית
(פי 3 ומעלה), כדי שתתפוס הרגרסיה אמיתית ולא תהיה רועשת.

הרצה:      python3 tests/perf_timing.py <index.html>
בדיקה עצמית: python3 tests/perf_timing.py --selftest <index.html>
             מוכיחה שהמודד תופס האטה מכוונת (ולא עובר תמיד).
"""
import asyncio, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers as H
from playwright.async_api import async_playwright

BUDGET = {
    'טעינה ראשונה': 3000,
    'מעבר לשונית': 900,
    'פתיחת כרטיס משימה': 1200,
    'חיפוש': 900,
    'מעבר לאנשי קשר': 900,
}
SLOW_MS = 1200

# לחיצות אמיתיות בלבד: אין קריאה לפונקציות פנימיות של הכלי (הן בתוך סגור).
MEASURE = """async()=>{
  const t=[]; const now=()=>performance.now();
  const raf=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
  const nav=performance.getEntriesByType('navigation')[0];
  t.push(['טעינה ראשונה', nav && nav.loadEventEnd ? nav.loadEventEnd : now()]);
  const tabBy=(txt)=>[...document.querySelectorAll('#tabs button')].find(b=>b.textContent.includes(txt));
  let t0=now(); tabBy('כל הפתוחות').click(); await raf(); t.push(['מעבר לשונית', now()-t0]);
  t0=now(); document.querySelector('#view section.group li.item.cardrow .ccat').click(); await raf();
  t.push(['פתיחת כרטיס משימה', now()-t0]);
  const x=document.querySelector('#view .twin .tw-x'); if(x){x.click(); await raf();}
  const s=document.getElementById('search');
  t0=now(); s.value='דוד'; s.dispatchEvent(new Event('input',{bubbles:true})); await raf(); t.push(['חיפוש', now()-t0]);
  t0=now(); s.value=''; s.dispatchEvent(new Event('input',{bubbles:true})); tabBy('אנשי קשר').click(); await raf();
  t.push(['מעבר לאנשי קשר', now()-t0]);
  return t}"""

# ההאטה המכוונת: render בונה DOM ב-append, ולכן כל append מאט. render עצמו לא גלובלי.
SLOW = """(ms)=>{const a=Element.prototype.append;let left=200;
  Element.prototype.append=function(){if(left>0){left--;const t=performance.now();while(performance.now()-t<ms/200);}return a.apply(this,arguments)}}"""


def judge(rows):
    bad = []
    for name, ms in rows:
        budget = BUDGET.get(name)
        if budget is None:
            bad.append((name, ms, 'אין תקציב לשם הזה'))
        elif ms > budget:
            bad.append((name, ms, f'מעל התקציב {budget} מ״ש'))
    return not bad, bad


async def measure(index, slow_ms=0):
    page_html = H.html(index)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg, errs = await H.page(b, page_html)
        if slow_ms:
            await pg.evaluate(SLOW, slow_ms)
        rows = await pg.evaluate(MEASURE)
        await pg.close(); await b.close()
    return rows, errs


def report(rows, errs):
    ok, bad = judge(rows)
    for name, ms in rows:
        print(f"  {name}: {ms:.0f} מ״ש (תקציב {BUDGET.get(name, '—')})")
    if errs:
        print('  שגיאות בדף:', errs); ok = False
    for name, ms, why in bad:
        print(f"  ✗ {name}: {ms:.0f} מ״ש — {why}")
    return ok


async def main(argv):
    if '--selftest' in argv:
        index = argv[argv.index('--selftest') + 1] if len(argv) > argv.index('--selftest') + 1 else 'index.html'
        rows, _ = await measure(index, slow_ms=SLOW_MS)
        ok, bad = judge(rows)
        print('בדיקה עצמית: האטה מכוונת של', SLOW_MS, 'מ״ש')
        print('  זוהתה חריגה:', bool(bad), '|', [(n, round(m)) for n, m, _ in bad])
        return 0 if bad else 1
    index = argv[1] if len(argv) > 1 else 'index.html'
    print('בדיקת זמן תגובה —', index)
    rows, errs = await measure(index)
    ok = report(rows, errs)
    print('תוצאה:', 'עבר' if ok else 'לא עבר')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main(sys.argv)))
