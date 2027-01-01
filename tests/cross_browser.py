"""דפדפנים (BROWSERS-001; TEST-PLAN, תאימות › דפדפנים: "כל מה שנבדק ב-Chromium צריך לעבוד גם ב-Firefox וב-Safari").

הרצה: python tests/cross_browser.py index.html [--browsers=chromium,firefox,webkit]
ברירת מחדל: כל שלושת המנועים.
בדיקת שלילה בלי דפדפן: python tests/cross_browser.py --selftest

הרצה ב-CI דורשת קובץ workflow שמתקין את שלושת המנועים, ולכן היא אינה בענף הזה (OH-05:
קבצי tests בלבד, בלי הרשאת workflows). כאן הבדיקה רצה לפי דרישה, ובדיקת השלילה שלה רצה
בלי דפדפן. רשומה ב-tests/expected_tests.json תחת not_tests עם הסיבה.

כל מנוע מריץ את אותו מסלול משתמש בדיוק, וכשל במנוע אחד לא מסתיר את האחרים.
B1  טעינה: שש לשוניות, אין שגיאת דף.
B2  יצירה משורת היצירה: המשימה נשמרת ומופיעה ב"למיון".
B3  פתיחת כרטיס משימה וסגירתו ב-X.
B4  בחירת איש קשר פותחת את הכרטיס שלו.
B5  טלפון (390px): אין חריגה לרוחב, שורת הלשוניות נראית, ולחיצה על לשונית עוברת.

שלושה מצבים לכל מנוע, ורק אחד מהם נחשב עבר (RMG-79.3ב: בדיקה שלא רצה אינה "עברה"):
  עבר     – המנוע עלה והשלים את כל הבדיקות, וכולן עברו.
  נכשל    – המנוע עלה והריץ בדיקות, ולפחות אחת נכשלה (או שהמסלול קרס באמצע).
  לא נבדק – המנוע לא נבחר, לא עלה, או שלא רצה בו אף בדיקה. אין "עבר" בלי בדיקה.
הריצה יוצאת בקוד 0 רק כשכל מנוע שנבחר במצב "עבר". כל מצב אחר – קוד 1.
"""
import asyncio, os, subprocess, sys

ALL_BROWSERS = ('chromium', 'firefox', 'webkit')
STATUS_PASS, STATUS_FAIL, STATUS_NOT = 'עבר', 'נכשל', 'לא נבדק'
EXPECTED_CHECKS = (
    'B1 שש לשוניות נטענו',
    'B1 אין שגיאת דף בטעינה',
    'B2 המשימה נשמרה',
    'B2 חלון העריכה נסגר ב-X',
    'B2 היא מוצגת ב"למיון"',
    'B3 הכרטיס נפתח',
    'B3 הכרטיס נסגר ב-X',
    'B4 כרטיס איש הקשר נפתח',
    'B4 אין שגיאת דף אחרי כל המסלול',
    'B5 טלפון: אין חריגה לרוחב',
    'B5 טלפון: שורת הלשוניות נראית',
    'B5 טלפון: לחיצה על לשונית עוברת',
    'B5 טלפון: אין חריגה לרוחב אחרי מעבר',
    'B5 טלפון: אין שגיאת דף',
)
OVERFLOW = "()=>{const d=document.documentElement; return d.scrollWidth-d.clientWidth}"
TABS = "()=>[...document.querySelectorAll('#tabs button.tab')].map(t=>t.id)"
# נראות אמיתית של שורת הלשוניות: מידות חיוביות וגם visibility/display/opacity (CodeRabbit 5089796207)
TABS_VISIBLE = """()=>{const t=document.getElementById('tabs'); if(!t) return false;
  const b=t.getBoundingClientRect(), cs=getComputedStyle(t);
  return b.width>0&&b.height>0&&cs.visibility==='visible'&&cs.display!=='none'&&parseFloat(cs.opacity||'1')>0.01}"""


class BrowserNotStarted(Exception):
    """המנוע לא עלה, ולכן אף בדיקה לא רצה בו: זה "לא נבדק", לא "עבר" ולא "נכשל"."""


def first_line(e):
    lines = [x.strip() for x in str(e).splitlines() if x.strip()]
    return ' '.join(lines[:2])[:200]


def parse_browsers(spec):
    """מפרק את --browsers=. רשימה ריקה או מנוע לא מוכר – שגיאה, ולא ריצה שמדווחת עבר."""
    names = []
    for part in str(spec).split(','):
        name = part.strip().lower()
        if not name:
            continue
        if name not in ALL_BROWSERS:
            raise ValueError(f'מנוע לא מוכר: {name} (האפשרויות: {", ".join(ALL_BROWSERS)})')
        if name not in names:
            names.append(name)
    if not names:
        raise ValueError(f'לא נבחר אף מנוע (--browsers= ריק); האפשרויות: {", ".join(ALL_BROWSERS)}')
    return tuple(names)


def checks_status(checks):
    """חסרה בדיקה צפויה = לא נבדק. עבר רק אם כל 14 הצפויות נוכחות וכולן עברו."""
    if not checks or any(name not in checks for name in EXPECTED_CHECKS):
        return STATUS_NOT
    return STATUS_PASS if all(checks.values()) else STATUS_FAIL


async def run_engines(names, opener):
    """מריץ מנוע-מנוע דרך opener(name). opener זורק BrowserNotStarted כשהוא לא עלה."""
    reports = []
    for name in names:
        try:
            checks = await opener(name)
        except BrowserNotStarted as e:
            reports.append({'name': name, 'status': STATUS_NOT, 'checks': {}, 'note': first_line(e)})
            continue
        except Exception as e:
            checks = {'המסלול רץ עד הסוף': False}
            reports.append({'name': name, 'status': STATUS_FAIL, 'checks': checks, 'note': first_line(e)})
            continue
        reports.append({'name': name, 'status': checks_status(checks), 'checks': dict(checks or {}), 'note': ''})
    return reports


def summary(reports):
    if not reports:
        return f'דפדפנים: {STATUS_NOT} — אף מנוע לא הורץ'
    total = len(reports)
    passed = [r for r in reports if r['status'] == STATUS_PASS]
    failed = [r for r in reports if r['status'] == STATUS_FAIL]
    untested = [r for r in reports if r['status'] == STATUS_NOT]
    if failed:
        extra = f'; גם {len(untested)} מנועים {STATUS_NOT}' if untested else ''
        return f'דפדפנים: {STATUS_FAIL} — {len(failed)} מתוך {total} מנועים{extra}'
    if untested:
        return (f'דפדפנים: {STATUS_NOT} — {len(untested)} מתוך {total} מנועים לא נבדקו '
                f'({", ".join(r["name"] for r in untested)}); {len(passed)} עברו')
    return f'דפדפנים: {STATUS_PASS} — {len(passed)} מתוך {total} מנועים'


def report_lines(reports):
    out = []
    for rep in reports:
        checks = rep['checks']
        if rep['status'] == STATUS_NOT:
            out.append(f'∅ {rep["name"]}: {STATUS_NOT} — {rep["note"] or "אף בדיקה לא רצה"}')
            continue
        fails = [k for k, v in checks.items() if not v]
        out.append(f'{"✓" if not fails else "✗"} {rep["name"]}: {len(checks) - len(fails)} מתוך {len(checks)}')
        if rep['note']:
            out.append(f'    (שגיאה: {rep["note"]})')
        out += [f'    ✗ {k}' for k in fails]
    out.append(summary(reports))
    return out


def exit_code(reports):
    """0 רק כשכל מנוע שנבחר באמת רץ ועבר. רשימה ריקה, 'לא נבדק' או 'נכשל' – 1."""
    return 0 if reports and all(r['status'] == STATUS_PASS for r in reports) else 1


async def click_tab(pg, tab_id):
    # לחיצה אמיתית של המשתמש, עם hit-testing: אלמנט מכוסה או עם pointer-events:none לא "עובר" כאן
    await pg.locator(f'#tabs button#{tab_id}').click(timeout=5000)
    await pg.wait_for_timeout(300)


async def flow(b, H):
    from helpers import page
    r = {}
    pg, errs = await page(b, H)
    tabs = await pg.evaluate(TABS)
    r['B1 שש לשוניות נטענו'] = len(tabs) == 6
    r['B1 אין שגיאת דף בטעינה'] = not errs

    await pg.fill('#capture', 'משימה בין-דפדפנית')
    await pg.click('#cap-submit', timeout=5000)
    await pg.wait_for_timeout(900)
    r['B2 המשימה נשמרה'] = await pg.evaluate("()=>window.__all('tasks').some(t=>t.text==='משימה בין-דפדפנית')")
    # אחרי יצירה נפתח חלון העריכה ומכסה את המסך; משתמש סוגר אותו ב-X לפני שהוא עובר ללשונית
    await pg.click('#view .twin .tw-x', timeout=5000)
    await pg.wait_for_timeout(300)
    r['B2 חלון העריכה נסגר ב-X'] = await pg.locator('#view .twin').count() == 0
    await click_tab(pg, 'tab-inbox')
    r['B2 היא מוצגת ב"למיון"'] = await pg.evaluate("()=>document.getElementById('view').innerText.includes('משימה בין-דפדפנית')")

    await click_tab(pg, 'tab-all')
    await pg.click('#task-t1 .txt', timeout=5000)
    await pg.wait_for_timeout(400)
    r['B3 הכרטיס נפתח'] = await pg.locator('#view .twin').count() > 0
    await pg.click('#view .twin .tw-x', timeout=5000)
    await pg.wait_for_timeout(300)
    r['B3 הכרטיס נסגר ב-X'] = await pg.locator('#view .twin').count() == 0

    await click_tab(pg, 'tab-contacts')
    await pg.locator('#crow-c1').first.click(timeout=5000)
    await pg.wait_for_timeout(350)
    r['B4 כרטיס איש הקשר נפתח'] = await pg.locator('#ccard-c1').count() > 0
    r['B4 אין שגיאת דף אחרי כל המסלול'] = not errs
    await pg.close()

    m, merrs = await page(b, H, w=390)
    r['B5 טלפון: אין חריגה לרוחב'] = await m.evaluate(OVERFLOW) <= 0
    r['B5 טלפון: שורת הלשוניות נראית'] = await m.evaluate(TABS_VISIBLE)
    await click_tab(m, 'tab-all')
    r['B5 טלפון: לחיצה על לשונית עוברת'] = await m.evaluate("()=>!!document.querySelector('#view section.group')")
    r['B5 טלפון: אין חריגה לרוחב אחרי מעבר'] = await m.evaluate(OVERFLOW) <= 0
    r['B5 טלפון: אין שגיאת דף'] = not merrs
    await m.close()
    return r


async def run_in_browsers(path, names):
    # ייבוא עצל: בדיקת השלילה (--selftest) לא צריכה Playwright ולא דפדפן
    from helpers import html
    from playwright.async_api import async_playwright

    H = html(path)
    p = await async_playwright().start()

    async def opener(name):
        try:
            b = await getattr(p, name).launch()
        except Exception as e:
            raise BrowserNotStarted(first_line(e)) from e
        try:
            return await flow(b, H)
        finally:
            await b.close()

    try:
        return await run_engines(names, opener)
    finally:
        await p.stop()


# ---------- בדיקת שלילה: מצב "לא נבדק" לעולם לא מדווח "עבר" (OH-FIX-194-001) ----------
def _opener(checks, failing_name=None):
    async def run(name):
        if name == failing_name:
            raise BrowserNotStarted('הדפדפן לא עלה')
        return dict(checks)
    return run


def _cli(spec):
    here = os.path.dirname(os.path.abspath(__file__))
    cp = subprocess.run([sys.executable, '-I', os.path.abspath(__file__), 'index.html', f'--browsers={spec}'],
                        capture_output=True, text=True, cwd=here, timeout=120)
    out = (cp.stdout + cp.stderr).strip().splitlines()
    last = out[-1] if out else ''
    ok = cp.returncode != 0 and last.startswith(f'דפדפנים: {STATUS_NOT}')
    return ok, f'exit={cp.returncode} / {last[:160]}'


def selftest():
    cases = []

    def case(name):
        def deco(fn):
            try:
                ok, detail = fn()
            except Exception as e:
                ok, detail = False, 'שגיאה: ' + first_line(e)
            cases.append((name, ok, detail))
            return fn
        return deco

    @case('רשימת מנועים ריקה – שגיאה, לא ריצה')
    def _():
        try:
            parse_browsers('')
        except ValueError:
            return True, ''
        return False, 'parse_browsers("") לא זרקה שגיאה'

    @case('רשימת מנועים עם רווחים בלבד – שגיאה')
    def _():
        try:
            parse_browsers(' , ')
        except ValueError:
            return True, ''
        return False, 'רשימה ריקה לא נדחתה'

    @case('מנוע לא מוכר – שגיאה')
    def _():
        try:
            parse_browsers('chromium,netscape')
        except ValueError:
            return True, ''
        return False, 'מנוע לא מוכר לא נדחה'

    @case('רשימת מנועים תקינה – מנוקה וממוינת')
    def _():
        return parse_browsers(' Chromium , firefox,chromium ') == ('chromium', 'firefox'), ''

    @case('אפס בדיקות במנוע – "לא נבדק", לא "עבר"')
    def _():
        reps = asyncio.run(run_engines(['chromium'], _opener({})))
        line = summary(reps)
        return line.startswith(f'דפדפנים: {STATUS_NOT}') and exit_code(reps) == 1, line

    @case('דפדפן שלא עלה – "לא נבדק", לא "עבר"')
    def _():
        async def dead(_name):
            raise BrowserNotStarted('הדפדפן לא עלה')
        reps = asyncio.run(run_engines(['firefox'], dead))
        line = summary(reps)
        ok = reps[0]['status'] == STATUS_NOT and line.startswith(f'דפדפנים: {STATUS_NOT}') and exit_code(reps) == 1
        return ok, line

    @case('מנוע אחד עבר ומנוע שני לא נבדק – הכול "לא נבדק", לא "עבר"')
    def _():
        reps = asyncio.run(run_engines(['chromium', 'webkit'], _opener(dict.fromkeys(EXPECTED_CHECKS, True), 'webkit')))
        line = summary(reps)
        return line.startswith(f'דפדפנים: {STATUS_NOT}') and exit_code(reps) == 1, line

    @case('כל המנועים עברו – "עבר", קוד 0')
    def _():
        reps = asyncio.run(run_engines(['chromium', 'firefox'], _opener(dict.fromkeys(EXPECTED_CHECKS, True))))
        line = summary(reps)
        return line.startswith(f'דפדפנים: {STATUS_PASS}') and exit_code(reps) == 0, line

    @case('בדיקה שנכשלה – "נכשל", קוד 1')
    def _():
        reps = asyncio.run(run_engines(['chromium'], _opener({**dict.fromkeys(EXPECTED_CHECKS, True), EXPECTED_CHECKS[0]: False})))
        line = summary(reps)
        return line.startswith(f'דפדפנים: {STATUS_FAIL}') and exit_code(reps) == 1, line

    @case('מסלול שקרס באמצע – "נכשל", קוד 1')
    def _():
        async def boom(_name):
            raise RuntimeError('הדף לא נטען')
        reps = asyncio.run(run_engines(['webkit'], boom))
        return reps[0]['status'] == STATUS_FAIL and exit_code(reps) == 1, summary(reps)

    @case('דיווח המנוע מפריד בין עבר, נכשל ולא נבדק')
    def _():
        async def mixed(name):
            if name == 'webkit':
                raise BrowserNotStarted('הדפדפן לא עלה')
            full = dict.fromkeys(EXPECTED_CHECKS, True)
            if name != 'chromium':
                full[EXPECTED_CHECKS[0]] = False
            return full
        reps = asyncio.run(run_engines(['chromium', 'firefox', 'webkit'], mixed))
        text = '\n'.join(report_lines(reps))
        ok = '✓ chromium' in text and '✗ firefox' in text and '∅ webkit' in text and f'דפדפנים: {STATUS_FAIL}' in text
        return ok, text

    @case('חסרה בדיקה צפויה אחת מתוך 14 – "לא נבדק", קוד 1')
    def _():
        partial = dict.fromkeys(EXPECTED_CHECKS[:-1], True)
        reps = asyncio.run(run_engines(['chromium'], _opener(partial)))
        line = summary(reps)
        ok = reps[0]['status'] == STATUS_NOT and line.startswith(f'דפדפנים: {STATUS_NOT}') and exit_code(reps) == 1
        return ok, line

    @case('בדיקה חלקית בלבד – "לא נבדק", לא "עבר"')
    def _():
        reps = asyncio.run(run_engines(['chromium'], _opener({'ב1': True})))
        return reps[0]['status'] == STATUS_NOT and exit_code(reps) == 1, summary(reps)

    @case('שורת פקודה עם --browsers= ריק – "לא נבדק", קוד לא אפס (הבאג המקורי)')
    def _():
        return _cli('')

    @case('שורת פקודה עם מנוע לא מוכר – "לא נבדק", קוד לא אפס')
    def _():
        return _cli('netscape')

    bad = sum(1 for _, ok, _ in cases if not ok)
    for name, ok, detail in cases:
        print(f'{"✓" if ok else "✗"} {name}' + ('' if ok else f' — {detail}'))
    print(f'בדיקת שלילה של דפדפנים: {"עבר" if not bad else f"נכשל ב-{bad} מתוך {len(cases)}"}')
    return 0 if not bad else 1


def cli(argv):
    if '--selftest' in argv:
        return selftest()
    args = [a for a in argv[1:] if not a.startswith('--')]
    spec = next((a.split('=', 1)[1] for a in argv[1:] if a.startswith('--browsers=')), ','.join(ALL_BROWSERS))
    try:
        names = parse_browsers(spec)
    except ValueError as e:
        print(f'דפדפנים: {STATUS_NOT} — {e}')
        return 1
    if not args:
        print(__doc__)
        return 2
    reports = asyncio.run(run_in_browsers(args[0], names))
    print('\n'.join(report_lines(reports)))
    return exit_code(reports)


if __name__ == '__main__':
    sys.exit(cli(sys.argv))
