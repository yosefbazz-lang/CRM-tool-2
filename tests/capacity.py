"""קיבולת (CAPACITY-001; TEST-PLAN, יעילות › קיבולת: "1,000 משימות, 300 אנשי קשר ... טקסט ארוך מאוד", "השאר **חסר**").

הרצה: python tests/capacity.py index.html   (קוד יציאה 1 אם תנאי אחד נכשל)
workflow משלו: .github/workflows/capacity.yml.

רק בדיקה. לא משנה את הכלי, לא נוגע ברכיב מוגן ולא משנה את tests/stub.js.
הנתונים נוצרים בבדיקה עצמה: סקריפט שנכנס בין stub.js לבין הכלי כותב למאגר המדומה, דרך הממשק שלו
(window.claude.use('db') → collection(...).doc(id).set), לפני שהכלי קורא את הנתונים. כך הכלי טוען אותם כמו מאגר אמיתי.
כל הנתונים בדויים (שמות "איש קשר 17", "משימה 412").

עבר כש (TEST-PLAN): "אין שגיאה, אין חריגה מהמסך, זמנים עד פי 2 מהרגיל".
"הרגיל" הוא הספים של זמן התגובה ב-TEST-PLAN (טעינה 1.5 ש', לשונית / חלון / חיפוש 200 מ"ש), ולכן הסף כאן 3,000 ו-400 מ"ש.
לצד כל זמן מודפסת גם ריצה בכמות של הכלי האמיתי (window.__heavy, כ-30 אנשי קשר וכ-40 משימות), למידע.
כל זמן נמדד בתוך הדף (performance.now) מהלחיצה ועד אחרי שני פריימים, חציון של שלוש ריצות. התוצאה המלאה ב-/tmp/capacity.json.
"""
import asyncio, json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import STUB, html  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

N_TASKS, N_CONTACTS, LONG = 1000, 300, 5000
RATIO = 2.0  # TEST-PLAN, קיבולת: "זמנים עד פי 2 מהרגיל"
# "הרגיל" לפי TEST-PLAN, זמן תגובה (חלק א.2, והשורה "ביצועים וקיבולת: ... עם הספים שבחלק א.2"):
# טעינה עד 1.5 ש'; פתיחת חלון / לשונית / חיפוש עד 200 מ"ש. כאן הסף הוא פי 2 מהם: 3,000 ו-400 מ"ש.
# היחס לריצה הרגילה מודפס ליד כל זמן, למידע. הוא לא התנאי, כי ברגיל הזמנים 10–50 מ"ש, ופי 2 מהם הוא רעש של מכונה.
LIMIT_LOAD, LIMIT_ACT = 1500 * RATIO, 200 * RATIO
RUNS = 3

# זמן הטעינה: מתחילת הטעינה ועד שהלשונית "כל הפתוחות" מציגה מספר (הכלי טען את הנתונים וצייר אותם)
FIRST = """<script>(function(){const ok=()=>{const c=document.querySelector('#tab-all .count'); return c&&Number(c.textContent)>0};
const o=new MutationObserver(()=>{if(!window.__loadedAt&&ok()){window.__loadedAt=performance.now();o.disconnect()}}); o.observe(document.documentElement,{childList:true,subtree:true,characterData:true})})()</script>"""

# הנתונים הגדולים: נכתבים למאגר המדומה לפני שהכלי נטען (microtask אחרי ה-stub, לפני הסקריפט של הכלי)
GEN = """<script>(async function(){const db=await window.claude.use('db'); const D=n=>{const d=new Date();d.setDate(d.getDate()+n);return d.toISOString().slice(0,10)};
const C=db.collection('contacts'), T=db.collection('tasks'), NC=%(nc)d, NT=%(nt)d, LONG='א'.repeat(%(long)d);
for(let i=0;i<NC;i++) C.doc('cap-c'+i).set({name:(i===7?'איש קשר עם שם ארוך מאוד '+LONG.slice(0,300):'איש קשר '+i),phone:'05'+(i%%9)+'-'+String(1000000+i).slice(1),
  company:i%%3?'חברה '+(i%%17):'',email:i%%2?'p'+i+'@example.test':undefined});
for(let i=0;i<NT;i++){const st=i%%20===0?'inbox':(i%%7===0?'done':'open');
  T.doc('cap-t'+i).set({num:1000+i,text:i===3?'משימה עם נושא ארוך מאוד '+LONG:'משימה '+i,status:st,created:D(-30+i%%30),due:i%%3===0?D(i%%21-10):null,
    done_at:st==='done'?D(-(i%%30)):undefined,contact_ids:['cap-c'+(i%%NC),'cap-c'+((i*7)%%NC)],notes:i===5?LONG:'נוצרה\\nשיחה '+i,
    stages:[{text:'שלב ראשון '+i,done_at:D(-2)},{text:'שלב שני '+i,due:D(1+i%%5)}]})}
})()</script>"""


def build(H, heavy):
    """heavy=False: כמות הכלי האמיתי (__heavy). heavy=True: 1,000 משימות ו-300 אנשי קשר"""
    pre = FIRST + ('<script>window.__heavy=1</script>' if not heavy else '')
    h = H.replace('<script>' + STUB, pre + '<script>' + STUB, 1)
    if heavy:
        h = h.replace('<script id="src0-s">', GEN % {'nc': N_CONTACTS, 'nt': N_TASKS, 'long': LONG} + '<script id="src0-s">', 1)
    assert h != H
    return h


MEASURE = """async(sel)=>{const two=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
  const t0=performance.now(); const e=document.querySelector(sel); if(!e) return null; e.click(); await two(); return performance.now()-t0}"""
SEARCH = """async(q)=>{const two=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
  const i=document.getElementById('capture'); const t0=performance.now(); i.value=q; i.dispatchEvent(new Event('input',{bubbles:true})); await two(); const t=performance.now()-t0;
  i.value=''; i.dispatchEvent(new Event('input',{bubbles:true})); return t}"""
OVERFLOW = "()=>({doc:document.documentElement.scrollWidth-document.documentElement.clientWidth, body:document.body.scrollWidth-document.body.clientWidth})"


async def one_run(b, H, w):
    pg = await b.new_page(viewport={'width': w, 'height': 950}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route('**/*', lambda r: r.fulfill(body=H, content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
    await pg.goto('https://t.test/app')
    await pg.wait_for_function("()=>window.__loadedAt", timeout=60000)
    await pg.wait_for_timeout(500)
    t = {'טעינה: עד שהנתונים מוצגים': await pg.evaluate("()=>window.__loadedAt")}
    over = {'מה מחכה לך': await pg.evaluate(OVERFLOW)}
    for tid, name in (('all', 'כל הפתוחות'), ('done', 'הסתיימו'), ('contacts', 'אנשי קשר'), ('inbox', 'למיון'), ('today', 'להיום'), ('home', 'מה מחכה לך')):
        t[f'מעבר ללשונית "{name}"'] = await pg.evaluate(MEASURE, '#tab-' + tid)
        await pg.wait_for_timeout(150); over[name] = await pg.evaluate(OVERFLOW)
    t['חיפוש בשורה הראשית'] = await pg.evaluate(SEARCH, 'משימה 41')
    await pg.evaluate(MEASURE, '#tab-all')
    t['פתיחת כרטיס משימה מהרשימה'] = await pg.evaluate("""async()=>{const two=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      const c=document.querySelector('#view section.group li.item.cardrow.tile .ccat'); if(!c) return null; const t0=performance.now(); c.click(); await two(); return performance.now()-t0}""")
    await pg.wait_for_timeout(200); over['כרטיס משימה'] = await pg.evaluate(OVERFLOW)
    counts = await pg.evaluate("()=>({tasks:window.__all('tasks').length, contacts:window.__all('contacts').length})")
    await pg.close()
    return t, over, errs, counts


async def main(path):
    H = html(path); out = {'runs': {}}; r = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for heavy in (False, True):
            key = 'גדול' if heavy else 'רגיל'
            Hx = build(H, heavy); runs = []
            for _ in range(RUNS):
                runs.append(await one_run(b, Hx, 1400))
            med = {k: statistics.median([x[0][k] for x in runs if x[0][k] is not None] or [float('nan')]) for k in runs[0][0]}
            out['runs'][key] = {'median_ms': med, 'counts': runs[0][3], 'overflow_1400': runs[0][1], 'errors': sorted({e for x in runs for e in x[2]})}
            if heavy:
                t390, o390, e390, _ = await one_run(b, Hx, 390)
                out['runs']['גדול 390'] = {'ms': t390, 'overflow_390': o390, 'errors': e390}
        await b.close()
    big, base = out['runs']['גדול'], out['runs']['רגיל']
    r[f'נטענו {N_TASKS} משימות ו-{N_CONTACTS} אנשי קשר (נוספו לנתוני הדמה)'] = big['counts']['tasks'] >= N_TASKS and big['counts']['contacts'] >= N_CONTACTS
    r['אין שגיאות בדף (1400)'] = not big['errors']
    r['אין שגיאות בדף (390)'] = not out['runs']['גדול 390']['errors']
    for w, ov in (('1400', big['overflow_1400']), ('390', out['runs']['גדול 390']['overflow_390'])):
        for scr, v in ov.items():
            r[f'{w}: אין חריגה לרוחב ב"{scr}"'] = v['doc'] <= 1 and v['body'] <= 1
    for k, v in big['median_ms'].items():
        b0 = base['median_ms'].get(k); lim = LIMIT_LOAD if k.startswith('טעינה') else LIMIT_ACT
        ok = v == v and v <= lim
        r[f'{k}: {v:.0f} מ"ש (סף {lim:.0f}; ברגיל {b0:.0f}, פי {v / max(b0, 1.0):.1f})'] = ok
    out['checks'] = r
    json.dump(out, open('/tmp/capacity.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    fails = [k for k, v in r.items() if not v]
    for k, v in r.items():
        print(f'{"✓" if v else "✗"} {k}')
    print(f'קיבולת: {"עבר" if not fails else f"נכשל ב-{len(fails)} מתוך {len(r)} תנאים"}')
    return bool(fails)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(1 if asyncio.run(main(sys.argv[1])) else 0)
