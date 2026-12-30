"""בדיקת נגישות עם axe-core (OPENHANDS-QUEUE-003 פריט 6).

מריץ axe-core על מסכי הכלי עם נתוני הדמה, ונכשל על ממצאים בחומרה serious/critical.
axe-core אינו נשמר במאגר: ה-workflow מוריד אותו, והבדיקה מקבלת את הנתיב ב---axe.

הרצה:       python3 tests/a11y_axe.py index.html --axe /path/axe.min.js
בדיקה עצמית: python3 tests/a11y_axe.py --selftest index.html --axe /path/axe.min.js
             מוכיחה שהבדיקה נכשלת על הפרה מושתלת, ולא עוברת תמיד.
"""
import asyncio, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers as H
from playwright.async_api import async_playwright

BLOCKING = ('serious', 'critical')
# חריגה מוצהרת ומתוארכת: ניגודיות הטקסט האפרפר (#more-btn, #today-label, #tab-*) נמוכה מ-4.5:1.
# זו תקלה אמיתית שקיימת ב-main, ותיקונה משנה מראה (דורש אישור מראה) – לכן היא מחוץ לשער כאן,
# וב-PR נפרד. כל ממצא אחר חוסם. אין כאן "בסיס שמתעדכן כדי לעבור".
KNOWN = {'color-contrast'}

# מסכים שנבדקים: כל אחד = (שם, פעולה שמובילה אליו)
SCREENS = [
    ('מסך ראשון', None),
    ('כל הפתוחות', 'כל הפתוחות'),
    ('אנשי קשר', 'אנשי קשר'),
    ('כרטיס משימה', 'CARD'),
    ('חלון עריכה', 'EDIT'),
]

RUN = """async()=>{
  const r = await axe.run(document, {runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});
  return r.violations.map(v=>({id:v.id, impact:v.impact, help:v.help,
    nodes:v.nodes.slice(0,3).map(n=>n.target.join(' '))}))}"""

# הפרה מושתלת: כפתור בלי שם נגיש וטקסט בניגוד נמוך
BAD = """()=>{
  const b=document.createElement('button'); b.id='a11y-bad'; document.body.appendChild(b);
  const s=document.createElement('span'); s.id='a11y-low'; s.textContent='טקסט אפור על אפור';
  s.style.color='#cccccc'; s.style.background='#dddddd'; s.style.fontSize='14px'; document.body.appendChild(s)}"""


def summarize(screen, violations):
    out = []
    for v in violations:
        if v['impact'] in BLOCKING and v['id'] not in KNOWN:
            out.append((screen, v['id'], v['impact'], v['help'], v['nodes']))
    return out


async def run(index, axe_path, inject_bad=False):
    page_html = H.html(index)
    axe_src = open(axe_path, encoding='utf-8').read()
    results = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, action in SCREENS:
            pg, errs = await H.page(b, page_html)
            await pg.add_script_tag(content=axe_src)
            if action and action not in ('CARD', 'EDIT'):
                await H.tab(pg, action)
            elif action == 'CARD':
                await H.tab(pg, 'כל הפתוחות'); await H.peek(pg)
            elif action == 'EDIT':
                await H.tab(pg, 'כל הפתוחות'); await H.edit(pg, '#view section.group li.item.cardrow')
            if inject_bad:
                await pg.evaluate(BAD)
            violations = await pg.evaluate(RUN)
            results.append((name, violations, errs))
            await pg.close()
        await b.close()
    return results


def report(results):
    bad = []
    for name, violations, errs in results:
        bad += summarize(name, violations)
        if errs:
            print(f'  שגיאות בדף ב"{name}":', errs)
    for name, violations, _ in results:
        blocking = [v['id'] for v in violations if v['impact'] in BLOCKING and v['id'] not in KNOWN]
        print(f'  {name}: {len(violations)} ממצאים, {len(blocking)} חוסמים' + (f' — {blocking}' if blocking else ''))
    return not bad, bad


async def main(argv):
    axe = argv[argv.index('--axe') + 1] if '--axe' in argv else None
    if not axe or not os.path.exists(axe):
        print('חסר --axe <axe.min.js>; ה-workflow מוריד אותו מ-unpkg (axe-core@4)')
        return 2
    if '--selftest' in argv:
        i = argv.index('--selftest') + 1
        index = argv[i] if len(argv) > i and not argv[i].startswith('--') else 'index.html'
        res = await run(index, axe, inject_bad=True)
        ok, bad = report(res)
        print('בדיקה עצמית: הפרה מושתלת זוהתה:', bool(bad), '|', sorted({b[1] for b in bad}))
        return 0 if bad else 1
    index = argv[1] if len(argv) > 1 and not argv[1].startswith('--') else 'index.html'
    print('בדיקת נגישות (axe-core) —', index)
    res = await run(index, axe)
    ok, bad = report(res)
    for screen, vid, impact, help_, nodes in bad:
        print(f'  ✗ {screen} · {vid} ({impact}) — {help_} · {nodes}')
    print('תוצאה:', 'עבר' if ok else 'לא עבר')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main(sys.argv)))
