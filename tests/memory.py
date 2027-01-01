"""זיכרון (MEMORY-001; TEST-PLAN, יעילות › זיכרון: "האם זיכרון גדל בכל פתיחה/מעבר, או מתייצב").

הרצה: python tests/memory.py index.html   (קוד יציאה 1 אם מקרה נכשל)
workflow משלו: .github/workflows/memory.yml.

מודד דרך Chrome DevTools Protocol (chromium בלבד): JSHeapUsedSize, Nodes ו-JSEventListeners,
אחרי איסוף אשפה מפורש (HeapProfiler.collectGarbage), כדי שהמדידה לא תיפול על זבל שעוד לא נאסף.

הכלל: זיכרון יכול לגדול בפעם הראשונה (מטמונים, אובייקטים שנבנים פעם אחת), אבל לא בכל חזרה.
לכן כל מקרה מודד "אחרי סיבוב אחד" מול "אחרי 30–50 סיבובים", ודורש שההפרש יישאר בתחום.
M1  פתיחה וסגירה של כרטיס משימה 200 פעמים: המדד העיקרי הוא ספירה בעץ – מספר האלמנטים ב-DOM
    ומספר המאזינים החיים (הזרקה שעוטפת addEventListener/removeEventListener ומחזיקה WeakRef ליעד,
    ולכן אינה תלויה במנוע). הזיכרון מ-CDP (Chromium בלבד) נמדד כמדד משני ומדווח.
M2  מעבר בין שש לשוניות 40 פעמים: מספר המאזינים לא גדל ביותר מ-20%, והצמתים ביותר מ-15%.
M3  יצירת 40 משימות: הזיכרון גדל באופן פרופורציוני (עד 60KB למשימה), לא יותר.
M4  100 חיפושים בשורה העליונה: אין גדילה בצמתים ובמאזינים.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import html, page  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

TABS = ('tab-home', 'tab-today', 'tab-inbox', 'tab-all', 'tab-done', 'tab-contacts')


# ספירה בעץ: מספר האלמנטים ב-DOM, ומספר המאזינים החיים. המעקב מחזיק WeakRef ליעד,
# ולכן יעד שנאסף לאשפה לא נספר – כלומר נמדדת גדילה אמיתית, לא רשומות מתות.
LS = """
window.__lsn={total:0};
(()=>{const add=EventTarget.prototype.addEventListener, rem=EventTarget.prototype.removeEventListener;
 const reg=new WeakMap(), refs=[];
 const key=(t,f,o)=>t+'|'+(o===true||(o&&o.capture)?'1':'0')+'|'+(typeof f==='function'?f.name:String(f));
 EventTarget.prototype.addEventListener=function(t,f,o){try{
   let set=reg.get(this); if(!set){set=new Set(); reg.set(this,set); refs.push(new WeakRef(this))}
   set.add(key(t,f,o))}catch(e){} return add.call(this,t,f,o)};
 EventTarget.prototype.removeEventListener=function(t,f,o){try{const set=reg.get(this); if(set) set.delete(key(t,f,o))}catch(e){} return rem.call(this,t,f,o)};
 window.__tree=()=>{let ls=0, live=0;
   for(const r of refs){const t=r.deref(); if(!t) continue; live++;
     const set=reg.get(t); if(set) ls+=set.size}
   return {nodes:document.querySelectorAll('*').length, listeners:ls, liveTargets:live}};
})();
"""


async def tree(pg, c=None):
    """מדד עיקרי: ספירה בעץ (אלמנטים ומאזינים חיים). קודם אוסף אשפה, אחרת WeakRef עדיין מחזיק יעדים מתים."""
    if c is not None:
        await c.send('HeapProfiler.collectGarbage')
        await pg.wait_for_timeout(50)
    return await pg.evaluate("()=>window.__tree()")


async def cdp(pg):
    c = await pg.context.new_cdp_session(pg)
    await c.send('Performance.enable')
    return c


def checked_metrics(m):
    # מדד חסר או אפס אינו "יציב": הוא לא נבדק, ולכן המקרה נכשל במפורש.
    out = {}
    for key, name in (('heap', 'JSHeapUsedSize'), ('nodes', 'Nodes'),
                      ('listeners', 'JSEventListeners')):
        if name not in m or not m[name]:
            raise ValueError(f'מדד חסר או אפס, לא נבדק: {name}')
        out[key] = int(m[name])
    return out


async def metrics(c):
    await c.send('HeapProfiler.collectGarbage')
    m = {x['name']: x['value'] for x in (await c.send('Performance.getMetrics'))['metrics']}
    return checked_metrics(m)


async def go(pg, tab_id):
    await pg.evaluate("(id)=>document.getElementById(id).click()", tab_id)
    await pg.wait_for_timeout(120)
    return await pg.evaluate(
        "(id)=>document.getElementById(id).getAttribute('aria-selected')==='true'", tab_id)


async def open_close_card(pg, tid):
    clicked = await pg.evaluate("(id)=>{const li=document.getElementById('task-'+id); const c=li&&li.querySelector('.ccat'); if(c){c.click(); return true} return false}", tid)
    await pg.wait_for_timeout(120)
    opened = await pg.evaluate("()=>!!document.querySelector('#view .twin')")
    await pg.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x'); if(x) x.click()}")
    await pg.wait_for_timeout(120)
    closed = await pg.evaluate("()=>!document.querySelector('#view .twin')")
    return bool(clicked and opened and closed)


def pct(a, b):
    if not a:
        raise ValueError('בסיס אפס, לא נבדק')
    return round((b - a) * 100 / a, 1)


async def m1_card_cycle(b, H):
    """200 פתיחות וסגירות. הדרישה על המגמה: אחרי חימום, 200 סיבובים לא מוסיפים צמתים או מאזינים."""
    r = {}
    pg, errs = await page(b, H); c = await cdp(pg)
    await pg.add_init_script(LS)
    await pg.reload(); await pg.wait_for_timeout(700)
    r['מעבר מאומת ללשונית הכול'] = await go(pg, 'tab-all')
    r['יש כרטיס לפתיחה וסגירה מאומתת'] = await open_close_card(pg, 't1')
    warm = 0
    for _ in range(5):  # חימום: מטמונים ואובייקטים שנבנים פעם אחת
        warm += await open_close_card(pg, 't1')
    r['חימום: 5 פתיחות וסגירות מאומתות'] = warm == 5
    base = await tree(pg, c); base_m = await metrics(c)
    steps = []; cycles = 0
    for i in range(200):
        cycles += await open_close_card(pg, 't1')
        if (i + 1) % 50 == 0:
            steps.append(await tree(pg, c))
    end = await tree(pg, c); end_m = await metrics(c)
    r['200 פתיחות וסגירות מאומתות בפועל'] = cycles == 200
    r['200 פתיחות וסגירות: הצמתים לא מטפסים (עד 20 מעל החימום)'] = end['nodes'] - base['nodes'] <= 20
    r['200 פתיחות וסגירות: המאזינים לא מטפסים (עד 10 מעל החימום)'] = end['listeners'] - base['listeners'] <= 10
    r['אין גידול קבוע: כל 50 סיבובים לא מוסיפים צמתים (השוואה לחמישים הקודמים)'] = all(
        y['nodes'] - x['nodes'] <= 10 for x, y in zip([base] + steps, steps))
    r['הזיכרון (מדד משני, Chromium): לא מטפס ביותר מ-16MB'] = end_m['heap'] - base_m['heap'] <= 16 * 1024 * 1024
    r['בלי שגיאות בדף'] = not errs
    await pg.close()
    return r, {'base': base, 'end': end, 'steps': [(s['nodes'], s['listeners']) for s in steps],
               'cycles': cycles, 'warm': warm, 'heap_kb': round((end_m['heap'] - base_m['heap']) / 1024),
               'nodes%': pct(base['nodes'], end['nodes']), 'listeners%': pct(base['listeners'], end['listeners'])}


async def m2_tab_cycle(b, H):
    r = {}
    pg, errs = await page(b, H); c = await cdp(pg)
    warm = 0
    for t in TABS:
        warm += await go(pg, t)
    r['חימום: 6 מעברי לשוניות מאומתים'] = warm == 6
    base = await metrics(c)
    moves = 0
    for _ in range(40):
        for t in TABS:
            moves += await go(pg, t)
    end = await metrics(c)
    r['240 מעברי לשוניות מאומתים בפועל'] = moves == 240
    r['40 סיבובים: המאזינים לא גדלו ביותר מ-20%'] = pct(base['listeners'], end['listeners']) <= 20
    r['40 סיבובים: הצמתים לא גדלו ביותר מ-15%'] = pct(base['nodes'], end['nodes']) <= 15
    r['הזיכרון לא מטפס ביותר מ-8MB'] = end['heap'] - base['heap'] <= 8 * 1024 * 1024
    r['בלי שגיאות בדף'] = not errs
    await pg.close()
    return r, {'base': base, 'end': end, 'moves': moves, 'nodes%': pct(base['nodes'], end['nodes']), 'listeners%': pct(base['listeners'], end['listeners'])}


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


async def visible_cards(pg):
    return await pg.evaluate(
        "()=>[...document.querySelectorAll('[id^=task-]')]"
        ".filter(e=>e.getClientRects().length).length")


async def cmd_results(pg):
    """מה שהשורה העליונה מציגה עכשיו: האם רשימת התוצאות פתוחה, ואילו מספרי משימות יש בה."""
    return await pg.evaluate("""()=>{const b=document.getElementById('cmd-res');
      if(!b||b.hidden) return {shown:false,nums:[]};
      return {shown:true,nums:[...b.querySelectorAll('.rtask .rnum')].map(e=>e.textContent.trim())}}""")


async def cmd_type(pg, text, wait=250):
    await pg.fill('#capture', text); await pg.wait_for_timeout(wait)
    return await cmd_results(pg)


async def m4_search_cycle(b, H):
    """100 חיפושים בשורה העליונה.

    השורה העליונה אינה מסננת את רשימת הכרטיסים בזמן הכתיבה – היא מציגה את התוצאות מתחת
    לשדה (BOX-15), והסינון בפועל קורה בלחיצה על "N משימות" (openSearchFilter). לכן המקרה
    מאמת את שני המסלולים בנפרד, ורק אחריהם מודד גדילה.

    מדד הצמתים כאן הוא ספירה בעץ (כמו M1), ולא מונה ה-Nodes של CDP: מונה ה-Nodes גדל
    באותה מידה גם כשההקלדה אינה מפיקה תוצאות בכלל (100 הקלדות של תו אחד, בלי ציור
    תוצאות: +56; 100 חיפושים אמיתיים: +56), כלומר הוא מודד את מנגנון ההקלדה ולא את
    החיפוש. מונה ה-Nodes של CDP מדווח בכל זאת ב-extra, לפיקוח.
    """
    r = {}
    pg, errs = await page(b, H); c = await cdp(pg)
    await pg.add_init_script(LS)
    await pg.reload(); await pg.wait_for_timeout(700)
    r['מעבר מאומת ללשונית הכול'] = await go(pg, 'tab-all')
    cards = await visible_cards(pg)
    want = await pg.evaluate("""()=>{const t=window.__all('tasks').filter(x=>x.text.includes('מזגן'));
      return {nums:t.map(x=>'#'+x.num), count:t.length}}""")
    res = await cmd_type(pg, 'מזגן')
    r['החיפוש בשורה העליונה מחזיר את המשימה המתאימה'] = (
        bool(want['nums']) and res['shown'] and want['nums'][0] in res['nums'])
    r['הקלדה בשורה העליונה לא משנה את רשימת הכרטיסים'] = await visible_cards(pg) == cards
    await pg.evaluate("()=>{const l=document.querySelector('#cmd-res .rlink'); if(l) l.click()}")
    await pg.wait_for_timeout(400)
    r['לחיצה על התוצאה מסננת את הרשימה למספר הכרטיסים המתאים'] = (
        want['count'] > 0 and await visible_cards(pg) == want['count'])
    await pg.evaluate("()=>{const x=document.querySelector('.sfchip'); if(x) x.click()}")
    await pg.wait_for_timeout(400)
    r['ניקוי הסינון מחזיר את כל הכרטיסים'] = await visible_cards(pg) == cards
    base = await tree(pg, c); base_m = await metrics(c)
    for i in range(100):
        await pg.fill('#capture', 'מזגן' if i % 2 == 0 else '')
        await pg.wait_for_timeout(20)
    await pg.fill('#capture', ''); await pg.wait_for_timeout(300)
    end = await tree(pg, c); end_m = await metrics(c)
    r['100 חיפושים: הצמתים לא מטפסים (עד 20)'] = end['nodes'] - base['nodes'] <= 20
    r['100 חיפושים: המאזינים לא מטפסים (עד 10)'] = end['listeners'] - base['listeners'] <= 10
    r['הזיכרון לא מטפס ביותר מ-8MB'] = end_m['heap'] - base_m['heap'] <= 8 * 1024 * 1024
    r['בלי שגיאות בדף'] = not errs
    await pg.close()
    return r, {'base': base, 'end': end, 'nodes': end['nodes'] - base['nodes'],
               'listeners': end['listeners'] - base['listeners'],
               'cdpNodes': end_m['nodes'] - base_m['nodes'], 'cards': cards,
               'filtered': want['count'], 'hit': res['nums']}


CASES = (('M1', 'פתיחה וסגירה של כרטיס 200 פעמים', m1_card_cycle),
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


def selftest():
    cases = []
    def expect_error(name, fn):
        try:
            fn()
        except ValueError:
            cases.append((name, True))
        else:
            cases.append((name, False))
    expect_error('מדד חסר נכשל', lambda: checked_metrics(
        {'JSHeapUsedSize': 1, 'Nodes': 1}))
    expect_error('מדד אפס נכשל', lambda: checked_metrics(
        {'JSHeapUsedSize': 1, 'Nodes': 0, 'JSEventListeners': 1}))
    expect_error('בסיס אפס נכשל', lambda: pct(0, 5))
    cases.append(('מדדים תקינים עוברים', checked_metrics(
        {'JSHeapUsedSize': 3, 'Nodes': 2, 'JSEventListeners': 1})
        == {'heap': 3, 'nodes': 2, 'listeners': 1}))
    for name, ok in cases:
        print(f'{"✓" if ok else "✗"} {name}')
    bad = sum(1 for _, ok in cases if not ok)
    print(f'בדיקת שלילה של מדדי זיכרון: {"עבר" if not bad else "נכשל"}')
    return 1 if bad else 0


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(1 if asyncio.run(main(sys.argv[1])) else 0)
