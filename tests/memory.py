"""זיכרון (MEMORY-001; TEST-PLAN, יעילות › זיכרון: "האם זיכרון גדל בכל פתיחה/מעבר, או מתייצב").

הרצה: python tests/memory.py index.html   (קוד יציאה 1 אם מקרה נכשל)
workflow משלו: .github/workflows/memory.yml.

מודד דרך Chrome DevTools Protocol (chromium בלבד): JSHeapUsedSize, Nodes ו-JSEventListeners,
אחרי איסוף אשפה מפורש (HeapProfiler.collectGarbage), כדי שהמדידה לא תיפול על זבל שעוד לא נאסף.

הכלל: זיכרון יכול לגדול בפעם הראשונה (מטמונים, אובייקטים שנבנים פעם אחת), אבל לא בכל חזרה.
לכן כל מקרה מודד "אחרי סיבוב אחד" מול "אחרי 30–50 סיבובים", ודורש שההפרש יישאר בתחום.
M1  פתיחה וסגירה של כרטיס משימה 50 פעמים: מספר הצמתים והמאזינים לא מטפסים.
M2  מעבר בין שש לשוניות 40 פעמים: מספר המאזינים לא גדל ביותר מ-20%, והצמתים ביותר מ-15%.
M3  יצירת 40 משימות: הזיכרון גדל באופן פרופורציוני (עד 60KB למשימה), לא יותר.
M4  100 חיפושים בשורה העליונה: אין גדילה בצמתים ובמאזינים.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import html, page  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

TABS = ('tab-home', 'tab-today', 'tab-inbox', 'tab-all', 'tab-done', 'tab-contacts')


async def cdp(pg):
    c = await pg.context.new_cdp_session(pg)
    await c.send('Performance.enable')
    return c


async def metrics(c):
    await c.send('HeapProfiler.collectGarbage')
    m = {x['name']: x['value'] for x in (await c.send('Performance.getMetrics'))['metrics']}
    return {'heap': int(m.get('JSHeapUsedSize', 0)), 'nodes': int(m.get('Nodes', 0)),
            'listeners': int(m.get('JSEventListeners', 0))}


async def go(pg, tab_id):
    await pg.evaluate("(id)=>document.getElementById(id).click()", tab_id)
    await pg.wait_for_timeout(120)


async def open_close_card(pg, tid):
    ok = await pg.evaluate("(id)=>{const li=document.getElementById('task-'+id); const c=li&&li.querySelector('.ccat'); if(c){c.click(); return true} return false}", tid)
    await pg.wait_for_timeout(120)
    await pg.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x'); if(x) x.click()}")
    await pg.wait_for_timeout(120)
    return ok


def pct(a, b):
    return 0 if not a else round((b - a) * 100 / a, 1)


async def m1_card_cycle(b, H):
    r = {}
    pg, errs = await page(b, H); c = await cdp(pg)
    await go(pg, 'tab-all')
    r['יש כרטיס לפתיחה'] = await open_close_card(pg, 't1')
    base = await metrics(c)
    for _ in range(50):
        await open_close_card(pg, 't1')
    end = await metrics(c)
    r['50 פתיחות וסגירות: הצמתים לא מטפסים (עד 80)'] = end['nodes'] - base['nodes'] <= 80
    r['50 פתיחות וסגירות: המאזינים לא מטפסים (עד 40)'] = end['listeners'] - base['listeners'] <= 40
    r['הזיכרון לא מטפס ביותר מ-8MB'] = end['heap'] - base['heap'] <= 8 * 1024 * 1024
    r['בלי שגיאות בדף'] = not errs
    await pg.close()
    return r, {'base': base, 'end': end, 'nodes%': pct(base['nodes'], end['nodes']), 'listeners%': pct(base['listeners'], end['listeners'])}


async def m2_tab_cycle(b, H):
    r = {}
    pg, errs = await page(b, H); c = await cdp(pg)
    for t in TABS:
        await go(pg, t)
    base = await metrics(c)
    for _ in range(40):
        for t in TABS:
            await go(pg, t)
    end = await metrics(c)
    r['40 סיבובים: המאזינים לא גדלו ביותר מ-20%'] = pct(base['listeners'], end['listeners']) <= 20
    r['40 סיבובים: הצמתים לא גדלו ביותר מ-15%'] = pct(base['nodes'], end['nodes']) <= 15
    r['הזיכרון לא מטפס ביותר מ-8MB'] = end['heap'] - base['heap'] <= 8 * 1024 * 1024
    r['בלי שגיאות בדף'] = not errs
    await pg.close()
    return r, {'base': base, 'end': end, 'nodes%': pct(base['nodes'], end['nodes']), 'listeners%': pct(base['listeners'], end['listeners'])}


async def m3_create_many(b, H):
    r = {}
    pg, errs = await page(b, H); c = await cdp(pg)
    base = await metrics(c)
    for i in range(40):
        await pg.fill('#capture', f'משימת זיכרון {i}')
        await pg.evaluate("()=>document.getElementById('capture-form').requestSubmit()")
        await pg.wait_for_timeout(150)
    await pg.wait_for_timeout(1200)
    end = await metrics(c)
    n = await pg.evaluate("()=>window.__all('tasks').filter(t=>/^משימת זיכרון /.test(t.text)).length")
    per = (end['heap'] - base['heap']) / 40
    r['40 המשימות נשמרו'] = n == 40
    r['עלות למשימה עד 60KB'] = per <= 60 * 1024
    r['הזיכרון לא מטפס ביותר מ-16MB'] = end['heap'] - base['heap'] <= 16 * 1024 * 1024
    r['בלי שגיאות בדף'] = not errs
    await pg.close()
    return r, {'base': base, 'end': end, 'per_task_kb': round(per / 1024, 1), 'saved': n}


async def m4_search_cycle(b, H):
    r = {}
    pg, errs = await page(b, H); c = await cdp(pg)
    await go(pg, 'tab-all')
    await pg.fill('#capture', 'מזגן'); await pg.wait_for_timeout(200)
    await pg.fill('#capture', ''); await pg.wait_for_timeout(200)
    base = await metrics(c)
    for i in range(100):
        await pg.fill('#capture', 'מזגן' if i % 2 == 0 else '')
        await pg.wait_for_timeout(20)
    await pg.fill('#capture', ''); await pg.wait_for_timeout(300)
    end = await metrics(c)
    r['100 חיפושים: הצמתים לא מטפסים (עד 80)'] = end['nodes'] - base['nodes'] <= 80
    r['100 חיפושים: המאזינים לא מטפסים (עד 40)'] = end['listeners'] - base['listeners'] <= 40
    r['הזיכרון לא מטפס ביותר מ-8MB'] = end['heap'] - base['heap'] <= 8 * 1024 * 1024
    r['בלי שגיאות בדף'] = not errs
    await pg.close()
    return r, {'base': base, 'end': end, 'nodes': end['nodes'] - base['nodes'], 'listeners': end['listeners'] - base['listeners']}


CASES = (('M1', 'פתיחה וסגירה של כרטיס 50 פעמים', m1_card_cycle),
         ('M2', 'מעבר בין שש לשוניות 40 פעמים', m2_tab_cycle),
         ('M3', 'יצירת 40 משימות', m3_create_many),
         ('M4', '100 חיפושים', m4_search_cycle))


async def main(path):
    H = html(path); bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for key, name, fn in CASES:
            try:
                r, extra = await fn(b, H)
            except Exception as e:
                r, extra = {'המקרה רץ עד הסוף': False}, {'error': str(e)[:200]}
            fails = [k for k, v in r.items() if not v]
            bad += bool(fails)
            print(f'{"✓" if not fails else "✗"} {key} {name}: {len(r) - len(fails)} מתוך {len(r)} | {extra}')
            for k in fails:
                print(f'    ✗ {k}')
        await b.close()
    print(f'זיכרון: {"עבר" if not bad else f"נכשל ב-{bad} מתוך {len(CASES)} מקרים"}')
    return bad


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(1 if asyncio.run(main(sys.argv[1])) else 0)
