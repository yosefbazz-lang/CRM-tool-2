"""בדיקת אופי למקש Esc – חלקים 2–3 (התנהגות בדפדפן).

שלב 6 (אישור Alpha, #14 8106392466): בדיקות בלבד, בלי שינוי ב-src/. על
index.html שנבנה מ-src/ ועם נתוני הדמה של tests/stub.js. לכל מצב: פותחים,
לוחצים Esc, ובודקים מה נסגר ומה נשאר פתוח.

חלק 2 – ארבעה מצבי חלון לבישים (חוזה קשיח):
  1. כרטיס בחלון (twin.tpeek) – Esc סוגר את הכרטיס.
  2. חלון עריכה, מיקוד ברקע הדף – Esc סוגר את העריכה ואת הכרטיס שמאחוריה.
  3. חלון עריכה, מיקוד בשדה – Esc סוגר את העריכה.
  4. גרסאות קודמות מעל חלון העריכה – Esc סוגר רק את הגרסאות, העריכה נשארת.

חלק 3 – מצבי קצה (חוזה קשיח):
  5. מצב תיקון + חלון עריכה – Esc מכבה רק את מצב התיקון, העריכה נשארת (S-176).
  6. תפריט "⚙️ עוד" – Esc סוגר אותו.
  7. תפריט ההוספה בקישורים (addpop) – Esc סוגר רק אותו, הכרטיס נשאר.
  8. "לשמור?" (xask) בטופס איש קשר – Esc סוגר רק את השאלה, הטופס נשאר.
  + תצפית (לא חלק מהחוזה): פאנל "שאל את Claude". הוא נפתח, אך Esc אינו
    סוגר אותו, כי אינו חלון. זה ממצא מוכר, וההחלטה עליו היא של שלב 7.

הרצה (אחרי build): python3 tools/build.py && python3 tests/esc_behavior.py index.html
בלי ארגומנט – index.html שבשורש המאגר.

מוטציה אדומה על הבדיקה הזו – חלק 4. חיבור ל-CI ודוח – חלק 5.
"""
import asyncio
import os
import sys

from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB = open(os.path.join(ROOT, 'tests', 'stub.js'), encoding='utf-8').read()
SAMPLE_BOOT = ('<script>window.__sample={json:async()=>({answer:"תשובת דמה"})};</script>')

WIDTHS = (1280, 390)
# (תווית, מפתח, האם צריך יכולת sample מדומה, רוחבים שבהם המצב נבנה בידי משתמש)
SCENARIOS = (
    ('כרטיס בחלון', 'twin', False, (1280, 390)),
    ('חלון עריכה, מיקוד ברקע', 'editor_bg', False, (1280, 390)),
    ('חלון עריכה, מיקוד בשדה', 'editor_field', False, (1280, 390)),
    ('גרסאות מעל העריכה', 'versions_over_editor', False, (1280, 390)),
    ('מצב תיקון + עריכה', 'fixmode_over_editor', False, (1280,)),
    ('תפריט "עוד"', 'more_menu', False, (1280, 390)),
    ('תפריט הוספה בקישורים', 'addpop', False, (1280, 390)),
    ('"לשמור?" בטופס איש קשר', 'xask', False, (1280, 390)),
)

# מצב שלא נבנה ברוחב מסוים – סיבה מפורשת, לא "עבר"
NOT_TESTED = {
    ('fixmode_over_editor', 390): 'בטלפון חלון העריכה ממלא את המסך ומכסה את לשונית מצב התיקון, '
                                  'ולכן אי אפשר להדליק אותה מעל העריכה בלי לעקוף את הממשק',
}

# הוכחת מוטציה אדומה (חלק 4): כל מחרוזת מופיעה פעם אחת ב-index.html.
# כל רשומה מכבה את כל המטפלים שסוגרים את אותו מצב; הבדיקה חייבת להיכשל, וחזרה למקור – לעבור.
MUTATIONS = (
    ('מצב תיקון', 'fixmode_over_editor', (
        ("if(e.key==='Escape'&&fixMode){e.preventDefault();e.stopImmediatePropagation();setFix(false)}",
         "if(false&&e.key==='Escape'&&fixMode){e.preventDefault();e.stopImmediatePropagation();setFix(false)}"),)),
    ('מטפל העריכה', 'editor_bg', (
        ("if(e.key!=='Escape'||e.defaultPrevented||e.cancelBubble||!openId) return;",
         "if(true) return;"),
        ("if(x){e.preventDefault(); x.click(); return}",
         "if(false){e.preventDefault(); x.click(); return}"))),
    ('תפריט "עוד"', 'more_menu', (
        ("if(e.key==='Escape'&&!mp.hidden){setMore(false);mb.focus()}",
         "if(false){setMore(false);mb.focus()}"),)),
    ('גרסאות', 'versions_over_editor', (
        ("const esc=e=>{if(e.key==='Escape'){e.stopPropagation();close()}};",
         "const esc=()=>{};"),)),
    ('תפריט הוספה', 'addpop', (
        ("if(e.key==='Escape'&&addPopClose){e.stopPropagation();addPopClose()}",
         "if(false){e.stopPropagation();addPopClose()}"),)),
)


def html(path, sample=False):
    """מזריק את נתוני הדמה של tests/stub.js (ולפעמים sample מדומה) לפני קוד הכלי."""
    boot = '<script>' + STUB + '</script>' + (SAMPLE_BOOT if sample else '')
    return open(path, encoding='utf-8').read().replace(
        '<script id="src0-s">', boot + '<script id="src0-s">', 1)


async def page(browser, doc, width):
    pg = await browser.new_page(viewport={'width': width, 'height': 950})
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    # נתיב הבדיקה חוסם בקשות חיצוניות (למשל favicon), ולכן רק כשל טעינה כזה מסונן
    pg.on('console', lambda m: errs.append('console: ' + m.text)
          if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    await pg.route('**/*', lambda r: r.fulfill(body=doc, content_type='text/html')
                   if r.request.url.startswith('https://t.test/app') else r.abort())
    await pg.goto('https://t.test/app')
    await pg.wait_for_timeout(500)
    return pg, errs


async def tab(pg, name):
    await pg.evaluate("()=>{for(const s of ['#view .csplit.open .cpane>.xclose','#view .twin.tpeek .tw-x'])"
                      "{const x=document.querySelector(s);if(x)x.click()}}")
    await pg.click(f'#tabs button:has-text("{name}")')
    await pg.wait_for_timeout(300)


async def peek(pg):
    await pg.evaluate("()=>document.querySelector('#view section.group li.item.cardrow.tile .ccat').click()")
    await pg.wait_for_timeout(350)


async def open_editor(pg):
    await peek(pg)
    await pg.evaluate("()=>document.querySelector('#view .twin .bopen').click()")
    await pg.wait_for_timeout(400)


async def csel(pg, cid):
    await pg.evaluate("(i)=>{const r=document.getElementById('crow-'+i);if(r)r.click()}", cid)
    await pg.wait_for_timeout(250)


async def open_contact_form(pg):
    await tab(pg, 'אנשי קשר')
    await csel(pg, 'c2')
    if await pg.locator('#ccard-c2 .foldbtn.fa').count():
        await pg.locator('#ccard-c2 .foldbtn.fa').first.click()
        await pg.wait_for_timeout(200)
        await csel(pg, 'c2')
    if await pg.locator('#ccard-c2 .edbtn').count() == 0:
        return False
    await pg.click('#ccard-c2 .edbtn')
    await pg.wait_for_timeout(300)
    return True


async def state(pg):
    return await pg.evaluate("""()=>{const a=document.activeElement;return {
      twin:document.querySelectorAll('#view .twin').length,
      tpeek:document.querySelectorAll('#view .twin.tpeek').length,
      editing:document.querySelectorAll('#view .twin li.item.editing').length,
      ebar:document.querySelectorAll('.twin .ebar').length,
      verwin:document.querySelectorAll('#verwin').length,
      twinon:document.documentElement.classList.contains('twin-on'),
      fix:document.body.classList.contains('fixmode'),
      more:!document.getElementById('more-pop').hidden,
      xask:document.querySelectorAll('.xask').length,
      cform:document.querySelectorAll('.cform').length,
      addpop:document.querySelectorAll('.addpop').length,
      ai:!document.getElementById('ai').hidden,
      act:a?(a.tagName+(a.id?'#'+a.id:'')+'.'+([...a.classList||[]]).join('.')):null,
      actInEditor:!!(a&&a.closest&&a.closest('.editor'))}}""")


async def scenario_twin(pg):
    await peek(pg)
    s = await state(pg)
    if not (s['tpeek'] == 1 and s['twin'] == 1):
        return False, f'הכרטיס לא נפתח: {s}'
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(350)
    s = await state(pg)
    return s['twin'] == 0 and not s['twinon'], f'אחרי Esc: {s}'


async def scenario_editor_bg(pg):
    await open_editor(pg)
    s = await state(pg)
    if not (s['editing'] == 1 and s['ebar'] == 1):
        return False, f'העריכה לא נפתחה: {s}'
    await pg.evaluate("()=>{const a=document.activeElement;if(a&&a.blur)a.blur()}")
    await pg.wait_for_timeout(80)
    s = await state(pg)
    if s['actInEditor']:
        return False, f'המיקוד נשאר בעריכה: {s}'
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(400)
    s = await state(pg)
    return s['twin'] == 0 and s['editing'] == 0, f'אחרי Esc: {s}'


async def scenario_editor_field(pg):
    await open_editor(pg)
    if await pg.locator('#edit-text').count() == 0:
        return False, 'השדה #edit-text לא נמצא'
    await pg.focus('#edit-text')
    await pg.wait_for_timeout(80)
    s = await state(pg)
    if not (s['actInEditor'] and (s['act'] or '').startswith('TEXTAREA#edit-text')):
        return False, f'המיקוד לא בשדה: {s}'
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(400)
    s = await state(pg)
    return s['twin'] == 0 and s['editing'] == 0, f'אחרי Esc: {s}'


async def scenario_versions_over_editor(pg):
    await open_editor(pg)
    if await pg.locator('.twin .ebar .verbtn').count() == 0:
        return False, 'כפתור "גרסאות קודמות" לא נמצא'
    await pg.locator('.twin .ebar .verbtn').click()
    await pg.wait_for_timeout(500)
    s = await state(pg)
    if not (s['verwin'] == 1 and s['editing'] == 1):
        return False, f'חלון הגרסאות לא נפתח מעל העריכה: {s}'
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(400)
    s = await state(pg)
    ok = s['verwin'] == 0 and s['editing'] == 1 and s['twin'] == 1
    return ok, f'אחרי Esc: {s}'


async def scenario_fixmode_over_editor(pg):
    await open_editor(pg)
    s = await state(pg)
    if s['editing'] != 1:
        return False, f'העריכה לא נפתחה: {s}'
    await pg.click('#fix-float-btn')
    await pg.wait_for_timeout(250)
    s = await state(pg)
    if not (s['fix'] and s['editing'] == 1):
        return False, f'מצב תיקון לא נדלק מעל העריכה: {s}'
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(350)
    s = await state(pg)
    ok = (not s['fix']) and s['editing'] == 1 and s['twin'] == 1
    return ok, f'אחרי Esc: {s}'


async def scenario_more_menu(pg):
    await pg.click('#more-btn')
    await pg.wait_for_timeout(200)
    s = await state(pg)
    if not s['more']:
        return False, f'התפריט לא נפתח: {s}'
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(250)
    s = await state(pg)
    return (not s['more']), f'אחרי Esc: {s}'


async def scenario_addpop(pg):
    await peek(pg)
    if await pg.locator('#view .twin .foldbtn.fl').count() == 0:
        return False, 'אין כפתור "קישורים" בכרטיס (לנתוני הדמה יש קישורים)'
    await pg.locator('#view .twin .foldbtn.fl').first.click()
    await pg.wait_for_timeout(250)
    if await pg.locator('#view .twin .lkbox .addmenu-btn').count() == 0:
        return False, 'כפתור ההוספה בקישורים לא נמצא'
    await pg.locator('#view .twin .lkbox .addmenu-btn').first.click()
    await pg.wait_for_timeout(250)
    s = await state(pg)
    if not (s['addpop'] == 1 and s['twin'] == 1):
        return False, f'תפריט ההוספה לא נפתח: {s}'
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(300)
    s = await state(pg)
    return (s['addpop'] == 0 and s['twin'] == 1), f'אחרי Esc: {s}'


async def scenario_xask(pg):
    if not await open_contact_form(pg):
        return False, 'כפתור העריכה של איש הקשר לא נמצא'
    if await pg.locator('.cform').count() == 0:
        return False, 'טופס איש הקשר לא נפתח'
    await pg.click('.cform .xadd.xphone-add')
    await pg.wait_for_timeout(150)
    await pg.locator('.cform>.xclose').click()
    await pg.wait_for_timeout(300)
    s = await state(pg)
    if not (s['xask'] == 1 and s['cform'] == 1):
        return False, f'"לשמור?" לא נפתח: {s}'
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(300)
    s = await state(pg)
    ok = s['xask'] == 0 and s['cform'] == 1
    return ok, f'אחרי Esc: {s}'


async def observe_ask_panel(pg):
    """תצפית בלבד: פאנל "שאל את Claude" אינו חלון, ו-Esc אינו סוגר אותו."""
    if not await pg.locator('#ask-btn').is_visible():
        return 'לא נפתח (אין sample)'
    await pg.fill('#capture', 'מה דחוף היום?')
    await pg.click('#ask-btn')
    await pg.wait_for_timeout(600)
    s = await state(pg)
    if not s['ai']:
        return '"שאל את Claude" לא נפתח'
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(300)
    s = await state(pg)
    return 'נשאר פתוח אחרי Esc (אינו חלון)' if s['ai'] else 'נסגר ב-Esc'


FN = {
    'twin': scenario_twin,
    'editor_bg': scenario_editor_bg,
    'editor_field': scenario_editor_field,
    'versions_over_editor': scenario_versions_over_editor,
    'fixmode_over_editor': scenario_fixmode_over_editor,
    'more_menu': scenario_more_menu,
    'addpop': scenario_addpop,
    'xask': scenario_xask,
}


async def run_scenario(browser, doc, width, key):
    pg, errs = await page(browser, doc, width)
    await tab(pg, 'כל הפתוחות')
    ok, detail = await FN[key](pg)
    if errs:
        ok = False
        detail = (detail + ' · ') if detail else ''
        detail += 'שגיאות בדף: ' + ', '.join(errs)
    await pg.close()
    return ok, detail


async def run(path):
    docs = {False: html(path), True: html(path, sample=True)}
    results = {}
    observations = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for width in WIDTHS:
            for label, key, sample, widths in SCENARIOS:
                if width not in widths:
                    continue
                ok, detail = await run_scenario(browser, docs[sample], width, key)
                results[f'{key}@{width}'] = (ok, label, detail)
                if not ok:
                    print(f'✗ {label} @{width}: {detail}', flush=True)
            pg, errs = await page(browser, docs[True], width)
            note = await observe_ask_panel(pg)
            if errs:
                note += ' · שגיאות בדף: ' + ', '.join(errs)
            observations[f'ask@{width}'] = note
            await pg.close()
        await browser.close()

    focus = [k for k, v in results.items() if not v[0]]
    n = len(WIDTHS)
    print()
    print('| מצב | ' + ' | '.join(str(w) for w in WIDTHS) + ' |')
    print('|---' * (n + 1) + '|')
    mark = {True: '✓', False: '✗'}
    for label, key, _, widths in SCENARIOS:
        cells = [mark[results[f'{key}@{w}'][0]] if w in widths else '—' for w in WIDTHS]
        print(f'| {label} | ' + ' | '.join(cells) + ' |')
    print()
    for (key, w), reason in NOT_TESTED.items():
        label = next(lb for lb, k, _, _ in SCENARIOS if k == key)
        print(f'— לא נבדק · {label} @{w}: {reason}')
    for key, note in observations.items():
        print(f'ℹ תצפית · "שאל את Claude" @{key.split("@")[1]}: {note}')
    print()

    if focus:
        print(f'✗ {len(focus)} בדיקות נכשלו: ' + ', '.join(focus))
        return False
    print(f'✓ {len(results)}/{len(results)} בדיקות החוזה עברו '
          f'({len(SCENARIOS)} מצבי Esc, {n} רוחבים), בלי שגיאות בדף.')
    return True


async def selftest(path):
    """מוטציה אדומה: כיבוי מטפל Esc מפיל את הבדיקה, והמקור חוזר לירוק."""
    base = html(path)
    bad = []

    def check(name, cond, detail=''):
        print(('✓ ' if cond else '✗ ') + name + ((' — ' + detail) if detail else ''), flush=True)
        if not cond:
            bad.append(name)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for label, key, pairs in MUTATIONS:
            mutated = base
            for old, new in pairs:
                if old not in mutated:
                    mutated = None
                    break
                mutated = mutated.replace(old, new, 1)
            if mutated is None:
                check(f'מוטציה "{label}" – כל מחרוזות העוגן נמצאו', False,
                      'אחת המחרוזות לא נמצאה ב-index.html')
                continue
            ok, detail = await run_scenario(browser, mutated, 1280, key)
            check(f'מוטציה "{label}": "{key}" נכשל כצפוי', not ok, detail)
            ok, detail = await run_scenario(browser, base, 1280, key)
            check(f'חזרה למקור: "{key}" עובר', ok, detail)
        await browser.close()

    print('✗ ' + str(len(bad)) + ' בדיקות מוטציה נכשלו' if bad
          else '✓ כל בדיקות המוטציה עברו: ' + str(len(MUTATIONS)) + ' מטפלים כבויים – אדום, והמקור ירוק.')
    return not bad


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    path = args[0] if args else os.path.join(ROOT, 'index.html')
    if not os.path.exists(path):
        print(f'✗ לא נמצא קובץ: {path}. הרץ python3 tools/build.py קודם.')
        return 2
    if '--selftest' in sys.argv:
        return 0 if asyncio.run(selftest(path)) else 1
    return 0 if asyncio.run(run(path)) else 1


if __name__ == '__main__':
    sys.exit(main())
