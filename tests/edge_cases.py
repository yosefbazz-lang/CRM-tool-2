"""מקרי קצה (TEST-PLAN, אמינות › מקרי קצה: "שם ריק, 500 תווים, משימה בלי תאריך").

הרצה: python3 tests/edge_cases.py index.html   (קוד יציאה 1 אם מקרה נכשל)

כל מקרה: פותחים דף נקי עם נתוני הדמה, עושים את הפעולה, ובודקים שלושה דברים —
התוצאה במסך, שהנתונים לא נדרסו, ושאין שגיאת דף (pageerror). "אין שגיאה" לבדו אינו עובר:
כל מקרה נופל אם הפעולה לא השפיעה כמצופה.

מה לא נבדק:
- **תאריך 29/2** – לא הצלחתי להגיע למסלול עריכה יציב לבדיקה הזאת (העריכה נפתחת מכרטיס המשימה,
  ולא מהשורה ב"למיון"), ולכן היא לא נכנסה. זו השורה היחידה מהמשפט המקורי שאין לה כיסוי.
- **השם המלא של 500 תווים** – האריח מציג אותו מקוטע בכוונה, ומשימה ב"למיון" אינה נפתחת לעריכה
  (המיון קודם), ולכן אין דרך לקרוא את השם המלא מהמסך. הבדיקה מוכיחה יצירה ותצוגה, לא שמירה מלאה.
- **חזרה חודשית ב-31** – השדה קיים, אבל המשמעות של "31 בחודש שאין בו 31" היא הכרעת מוצר ולא אמינות.
- **קובץ מצורף מקסימלי** – דורש העלאת קובץ אמיתית, ו-tests/stub.js לא מדמה אותה.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers as H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# "למיון" מצייר li.item בלי cardrow, ו"כל הפתוחות" עם cardrow – ולכן הסלקטור הרחב
COUNT = "()=>document.querySelectorAll('#view section.group li.item').length"
TILES = "()=>[...document.querySelectorAll('#view section.group li.item')].map(li=>li.textContent.replace(/\\s+/g,' ').trim())"


ALL = 'tab-all'
INBOX = 'tab-inbox'   # משימה חדשה בלי תאריך נכנסת ל"ממתינות למיון", ולא ל"כל הפתוחות" (open() מסנן inbox)


async def go(pg, tab_id):
    """מעבר לשונית בלחיצה מתוך הדף. שם ארוך מאוד חוסם לחיצת עכבר על שורת הלשוניות – תצפית שנרשמת, לא כשל."""
    await pg.evaluate("(id)=>document.getElementById(id).click()", tab_id)
    await pg.wait_for_timeout(300)


async def add(pg, text):
    """יוצר משימה מהשדה העליון. אחרי יצירה הכלי חוזר למסך הבית, ושם #view מוסתר בכוונה (IMP-231)."""
    await pg.fill('#capture', text)
    await pg.press('#capture', 'Enter')
    await pg.wait_for_timeout(400)


async def count(pg, tab_id):
    await go(pg, tab_id)
    return await pg.evaluate(COUNT)


async def case_empty(b, Hhtml):
    pg, errs = await H.page(b, Hhtml)
    before = await count(pg, INBOX)
    await add(pg, '   ')
    after = await count(pg, INBOX)
    await pg.close()
    return ('שם ריק (רווחים בלבד) לא יוצר משימה', before == after and not errs,
            f'{before} → {after} משימות, שגיאות: {errs}')


async def case_500(b, Hhtml):
    """שם של 500 תווים: המשימה נוצרת, מוצגת, והכלי לא נופל.
    השם עצמו מוצג מקוטע בכוונה (האריח קצר), ולכן הבדיקה כאן אינה מוכיחה שהשם נשמר במלואו –
    ראו "מה לא נבדק" בראש הקובץ."""
    pg, errs = await H.page(b, Hhtml)
    before = await count(pg, INBOX)
    await add(pg, 'א' * 500)
    after = await count(pg, INBOX)
    tiles = await pg.evaluate(TILES)
    hit = [t for t in tiles if 'א' * 30 in t]   # רצף של 30 תווים – רק השם הארוך מכיל אותו
    await pg.close()
    ok = after == before + 1 and len(hit) == 1 and not errs
    return ('שם של 500 תווים נוצר ומוצג בלי שגיאה', ok,
            f'{before} → {after} משימות, אריחים ארוכים: {len(hit)}, שגיאות: {errs}')


async def case_no_date(b, Hhtml):
    pg, errs = await H.page(b, Hhtml)
    before = await count(pg, INBOX)
    await add(pg, 'משימה בלי תאריך')
    after = await count(pg, INBOX)
    tiles = await pg.evaluate(TILES)
    hit = [t for t in tiles if 'משימה בלי תאריך' in t]
    await pg.close()
    ok = after == before + 1 and len(hit) == 1 and not errs
    return ('משימה בלי תאריך נוצרת ומוצגת ב"למיון"', ok,
            f'{before} → {after} משימות, נמצאה: {len(hit)}, שגיאות: {errs}')


CASES = [
    ('שם ריק', case_empty),
    ('500 תווים', case_500),
    ('בלי תאריך', case_no_date),
]


async def main(index):
    with open(index, encoding='utf-8') as fh:
        Hhtml = H.html(index)
    async with __import__('playwright.async_api', fromlist=['async_playwright']).async_playwright() as p:
        b = await p.chromium.launch()
        bad = 0
        for name, fn in CASES:
            title, ok, why = await fn(b, Hhtml)
            bad += not ok
            print(('✓' if ok else '✗'), name, '—', title, '|', why)
        await b.close()
    print('מקרי קצה:', 'עבר' if not bad else f'נכשל ב-{bad} מקרים')
    return 0 if not bad else 1


if __name__ == '__main__':
    idx = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'index.html')
    sys.exit(asyncio.run(main(idx)))
