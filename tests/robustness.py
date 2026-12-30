"""עמידות (TEST-PLAN, אמינות › עמידות: "קישור באתר איש קשר רק http(s); קובץ מצורף לפי סוג; אין eval על נתונים").

הרצה: python3 tests/robustness.py index.html   (קוד יציאה 1 אם מקרה אחד נכשל)

שני חלקים, ובלי לגעת בכלי:
א. safeHref – הפונקציה שמחליטה אם כתובת נהיית קישור לחיץ. נבדקת על המטריצה: רק http, https, mailto ו-tel
   מקבלים קישור; javascript:, data:, vbscript: (גם עם רווח, טאב או תו בקרה באמצע) מחזירים null.
ב. סריקה סטטית של src/js: אין eval, אין new Function ואין document.write על נתונים.

המקרה של קובץ מצורף לפי סוג לא נבדק כאן: הוא דורש בחירת קובץ אמיתית, ו-tests/stub.js לא מדמה העלאה.

הכלי עוטף את src/js ב-(function(){…})(), ולכן safeHref אינה נגישה מהעמוד. הבדיקה מחלצת את
השורה `const safeHref=…` מתוך index.html עצמו (הקוד שנשלח) ומריצה אותה בדף. אם השורה תשנה שם
או תיעלם – הבדיקה נכשלת, ולא מדלגת.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers as H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src', 'js')

MARK = 'const safeHref='
CASES = [
    # (קלט, צפוי: None = אין קישור, אחרת הקישור שנשמר)
    ('https://example.com/a?b=1', 'https://example.com/a?b=1'),
    ('http://example.com', 'http://example.com'),
    ('mailto:test@example.com', 'mailto:test@example.com'),
    ('tel:+9721234567', 'tel:+9721234567'),
    ('example.com', 'https://example.com'),
    ('//example.com/x', 'https://example.com/x'),
    ('javascript:alert(1)', None),
    ('JavaScript:alert(1)', None),
    ('java\tscript:alert(1)', None),
    ('java script:alert(1)', None),
    (' javascript:alert(1) ', None),
    ('data:text/html,<script>alert(1)</script>', None),
    ('vbscript:msgbox(1)', None),
    ('file:///etc/passwd', None),
    ('', None),
]
BAD_CODE = [
    (re.compile(r'(?<![\w.$])eval\s*\('), 'eval('),
    (re.compile(r'new\s+Function\s*\('), 'new Function('),
    (re.compile(r'\bdocument\s*\.\s*write(?:ln)?\s*\('), 'document.write('),
]


def scan(folder=SRC):
    """מחזיר [(קובץ, שורה, מה)] לכל מופעי הקוד המסוכן."""
    found = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith('.js'):
            continue
        with open(os.path.join(folder, name), encoding='utf-8') as fh:
            for i, line in enumerate(fh, 1):
                code = re.sub(r'/\*.*?\*/', '', line)
                code = re.sub(r'//.*$', '', code)
                for pat, label in BAD_CODE:
                    if pat.search(code):
                        found.append((name, i, label))
    return found


def source(index):
    """גוף הפונקציה safeHref כפי שהוא בקובץ שנשלח, או None אם אינה שם.
    הפונקציה נפרסת על שתי שורות, ולכן הגוף נגזר לפי ספירת סוגריים מסולסלים ולא לפי שורה."""
    with open(index, encoding='utf-8') as fh:
        text = fh.read()
    i = text.find(MARK)
    if i < 0:
        return None
    start = i + len(MARK)
    body = text[start:]
    depth = 0
    for j, ch in enumerate(body):
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return body[:j + 1]
    return None


async def hrefs(b, Hhtml, index):
    pg, errs = await H.page(b, Hhtml)
    body = source(index)
    if body is None:
        await pg.close()
        return None, ['לא נמצאה השורה const safeHref=… ב-' + os.path.basename(index)]
    out = []
    for value, want in CASES:
        got = await pg.evaluate("([src,v])=>{const f=(0,eval)('(' + src + ')'); const r=f(v); return r==null?null:String(r)}", [body, value])
        out.append((value, want, got))
    await pg.close()
    return out, (['שגיאות בדף: %s' % errs] if errs else [])


def main(argv):
    index = argv[0] if argv and not argv[0].startswith('--') else os.path.join(ROOT, 'index.html')
    import asyncio
    from playwright.async_api import async_playwright

    async def run():
        async with async_playwright() as p:
            b = await p.chromium.launch()
            return await hrefs(b, H.html(index), index)

    rows, errs = asyncio.run(run())
    bad = 0
    if rows is None:
        print('✗', errs)
        return 1
    print('א. safeHref (מתוך index.html) – איזה קישור נשמר')
    for value, want, got in rows:
        ok = got == want
        bad += not ok
        shown = 'אין קישור' if got is None else got
        print(('✓' if ok else '✗'), f'{value!r} → {shown}' + ('' if ok else f' (צריך: {want!r})'))
    print('ב. סריקת src/js – אין eval, אין new Function, אין document.write')
    found = scan()
    for name, line, label in found:
        print('✗', f'{name}:{line} – {label}')
    print(('✓' if not found else '✗'), f'מופעים: {len(found)}')
    bad += len(found)
    for e in errs:
        print('✗', e)
        bad += 1
    print('עמידות:', 'עבר' if not bad else f'נכשל ב-{bad} מקרים')
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
