"""בדיקת אופי למקש Esc – חלק 1 (סטטי): מלאי המקומות ושומרי הסדר.

שלב 6 (אושר ב-#14 8106392466, בדיקות בלבד): מקבעים את ההתנהגות הקיימת של Esc
כבדיקה אוטומטית, לפני שמאחדים את 22 המקומות למפזר אחד (שלב 7). הקובץ הזה בודק
בלי דפדפן:
  1. מלאי מדויק של המקומות שבהם הקוד בודק Escape – לכל קובץ ולסך הכול.
  2. ארבעת שומרי הסדר בין החלונות: stopImmediatePropagation של מצב התיקון,
     e.defaultPrevented/e.cancelBubble של מטפל העריכה, הרשימה הידנית
     ['codewin','more-pop'], ומטפל הלכידה של addPopClose.

המלאי זהה למדד js_escape_places ב-tests/structure_guard.py (אותו regex, בלי
הערות בלוק). אחרי שלב 5 הוא היה 22 מקומות ב-12 קבצים. שלב 7 מאחד אותם בהדרגה;
נכון ל-7.2 נשארו 17 מקומות ב-10 קבצים – שכבת הלכידה (addpop, מטפל העריכה,
גרסאות ותצוגת קובץ) ומצב תיקון עברו ל-00-start, ולכן 11-versions ו-12-fixmode
כבר לא בודקים Escape בעצמם. שינוי מלאי, או הסרת שומר, מפילים את הבדיקה. עדכון
המלאי הוא החלטה של הבודק (Alpha), לא תיקון שקט.

לא כאן: ששת המצבים בדפדפן (פתיחה, Esc, ומה נשאר פתוח) – אלה בחלק 2, על
index.html שנבנה מ-src/ ועם נתוני הדמה של tests/stub.js.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, 'src', 'js')

ESCAPE_RE = re.compile(r"""['"]Escape['"]|['"]Esc['"]|keyCode\s*={2,3}\s*27""")
BLOCK_COMMENT_RE = re.compile(r'/\*.*?\*/', re.S)

# מלאי קו הבסיס. כל שינוי כאן מחייב החלטה של הבודק וקישור להחלטה ב-#14.
EXPECTED = {
    '00-start.js': 3,
    '03-stages.js': 2,
    '04-contact-form.js': 1,
    '04-contacts.js': 3,
    '05-task-boxes.js': 1,
    '06-task-card.js': 1,
    '07-task-editor.js': 2,
    '08-screens.js': 2,
    '09-command.js': 1,
    '10-claude.js': 1,
}
EXPECTED_TOTAL = sum(EXPECTED.values())

GUARD_NAMES = {
    'fixmode_capture': "מצב תיקון: Esc יוצא בשלב הלכידה עם stopImmediatePropagation (S-176)",
    'editor_guard': "מטפל העריכה: e.defaultPrevented/e.cancelBubble ומאזין בלכידה (IMP-218)",
    'manual_window_list': "רשימת החלונות הידנית ['codewin','more-pop'] לפני סגירת העריכה",
    'addpop_capture': "addPopClose: Esc סוגר תפריטי הוספה בלכידה עם stopPropagation (S-132)",
}


def _read(js_dir, fn):
    return open(os.path.join(js_dir, fn), encoding='utf-8').read()


def scan(js_dir):
    """מקומות שבהם הקוד בודק Escape, לכל קובץ. זהה לחישוב js_escape_places."""
    per = {}
    for fn in sorted(os.listdir(js_dir)):
        if not fn.endswith('.js'):
            continue
        code = BLOCK_COMMENT_RE.sub('', _read(js_dir, fn))
        n = len(ESCAPE_RE.findall(code))
        if n:
            per[fn] = n
    return per


def guards(js_dir):
    """ארבעת שומרי הסדר שקובעים איזה חלון נסגר ב-Esc אחד."""
    fx = _read(js_dir, '12-fixmode.js')
    boxes = _read(js_dir, '05-task-boxes.js')
    st = _read(js_dir, '00-start.js')
    out = {}

    out['fixmode_capture'] = (
        "escWinCapture(10,e=>{if(fixMode){e.preventDefault();e.stopImmediatePropagation();setFix(false)}})" in fx
        and "window.addEventListener('keydown',escWinCaptureOn,true)" in st
        and "e.key!=='Escape'" in st
    )

    i = fx.find("if(e.defaultPrevented||e.cancelBubble||!openId) return;")
    out['editor_guard'] = (
        i >= 0
        and 'escCapture(20,e=>{' in fx[max(0, i - 80):i]
        and "document.addEventListener('keydown',escCaptureOn,true)" in st
    )

    out['manual_window_list'] = re.search(
        r"for\(const id of \['codewin','more-pop'\]\)", fx) is not None

    # stopPropagation כאן הוא שמעלה את cancelBubble, ולכן מטפל העריכה לא סוגר גם אותו
    out['addpop_capture'] = (
        'escCapture(10,e=>{if(addPopClose){e.stopPropagation();addPopClose()}})' in boxes
        and "document.addEventListener('keydown',escCaptureOn,true)" in st
    )
    return out


def validate(js_dir):
    fails = []
    per = scan(js_dir)
    for fn in sorted(set(per) | set(EXPECTED)):
        got, want = per.get(fn, 0), EXPECTED.get(fn, 0)
        if got != want:
            fails.append(f'מלאי Escape ב-{fn}: {got} (צפוי {want})')
    total = sum(per.values())
    if total != EXPECTED_TOTAL:
        fails.append(f'סך מקומות Escape: {total} (צפוי {EXPECTED_TOTAL})')
    for name, ok in guards(js_dir).items():
        if not ok:
            fails.append('שומר סדר חסר: ' + GUARD_NAMES[name])
    return fails


def selftest():
    """מוטציה אדומה: כל שינוי במלאי או בכל שומר חייב להפיל את הבדיקה, וחזרה מרפאת."""
    import shutil
    import tempfile
    bad = []

    def check(name, cond):
        print(('✓ ' if cond else '✗ ') + name, flush=True)
        if not cond:
            bad.append(name)

    tmp = tempfile.mkdtemp()
    try:
        js = os.path.join(tmp, 'js')
        shutil.copytree(JS, js)
        check('העותק הנקי עובר', not validate(js))

        p = os.path.join(js, '03-stages.js')
        keep = _read(js, '03-stages.js')
        open(p, 'a', encoding='utf-8').write('\nif(k==="Esc"){}\n')
        check('מקום Escape חדש מפיל את המלאי',
              any('03-stages.js' in f for f in validate(js)))
        open(p, 'w', encoding='utf-8').write(keep)
        check('הסרת מקום ה-Escape מחזירה את המלאי', not validate(js))

        p = os.path.join(js, '12-fixmode.js')
        keep = _read(js, '12-fixmode.js')
        open(p, 'w', encoding='utf-8').write(keep.replace('e.stopImmediatePropagation();', '', 1))
        check('הסרת stopImmediatePropagation מפילה את שומר מצב התיקון',
              not guards(js)['fixmode_capture'])
        open(p, 'w', encoding='utf-8').write(keep.replace("['codewin','more-pop']", '[]'))
        check('ריקון רשימת codewin/more-pop מפיל את שומר הרשימה',
              not guards(js)['manual_window_list'])
        open(p, 'w', encoding='utf-8').write(keep)

        p = os.path.join(js, '00-start.js')
        st = _read(js, '00-start.js')
        open(p, 'w', encoding='utf-8').write(
            st.replace("window.addEventListener('keydown',escWinCaptureOn,true)",
                       "window.addEventListener('keydown',escWinCaptureOn)"))
        check('הוצאת מצב התיקון משלב הלכידה מפילה',
              not guards(js)['fixmode_capture'])
        open(p, 'w', encoding='utf-8').write(
            st.replace("document.addEventListener('keydown',escCaptureOn,true)",
                       "document.addEventListener('keydown',escCaptureOn)"))
        check('הוצאת מטפל ההוספה משלב הלכידה מפילה',
              not guards(js)['addpop_capture'])
        open(p, 'w', encoding='utf-8').write(st)

        p = os.path.join(js, '05-task-boxes.js')
        keep = _read(js, '05-task-boxes.js')
        open(p, 'w', encoding='utf-8').write(keep.replace('e.stopPropagation();addPopClose()', 'addPopClose()'))
        check('הסרת stopPropagation מתפריט ההוספה מפילה',
              not guards(js)['addpop_capture'])
        open(p, 'w', encoding='utf-8').write(keep)

        check('אחרי החזרת כל הקבצים העותק נקי', not validate(js))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print('✗ ' + str(len(bad)) + ' בדיקות עצמיות נכשלו' if bad
          else '✓ כל הבדיקות העצמיות עברו')
    return 1 if bad else 0


def main():
    if '--selftest' in sys.argv:
        return selftest()

    per = scan(JS)
    print('מלאי מקומות Escape לפי קובץ (בלי הערות בלוק):')
    for fn in sorted(per):
        print(f'  {per[fn]:>2}  {fn}')
    print(f'  {sum(per.values()):>2}  סה"כ ב-{len(per)} קבצים')

    print()
    g = guards(JS)
    for name, ok in g.items():
        print(('✓ ' if ok else '✗ ') + GUARD_NAMES[name])

    fails = validate(JS)
    print()
    if fails:
        print('✗ ' + str(len(fails)) + ' בעיות:')
        for f in fails:
            print('  - ' + f)
        return 1
    print(f'✓ מלאי ושומרי הסדר תואמים לאופי שנקבע '
          f'({sum(per.values())} מקומות, {len(per)} קבצים, {len(g)} שומרים).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
