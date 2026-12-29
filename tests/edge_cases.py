"""מקרי קצה (TEST-PLAN, אמינות › מקרי קצה: "שם ריק, 500 תווים, משימה בלי תאריך" + ריק, אמוג'י, ארוך, כפולים, חיפוש).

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
- **תאריך 29/2 בשנה לא מעוברת** – אותה מגבלה כמו 29/2: אין מסלול עריכה יציב מהשורה ב"למיון".

נוספו (OPENHANDS-QUEUE-005 פריט 5): ריק לגמרי, אמוג'י וערבוב שפות, מילה ארוכה בלי רווחים,
שני אנשי קשר עם אותו שם, וחיפוש בתווים מיוחדים. כל אחת מהן בודקת את מה שנשמר, לא רק "אין שגיאה".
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
CONTACTS = 'tab-contacts'
OVERFLOW = "()=>{const d=document.documentElement; return d.scrollWidth-d.clientWidth}"   # >0 = חריגה לרוחב
BROKEN = "()=>!/\\bundefined\\b|\\bnull\\b|\\bNaN\\b/.test(document.body.innerText)"
STORED = "(v)=>window.__all('tasks').some(t=>t.text===v)"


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


def html_empty(Hhtml, STUB):
    """דף עם מסד נתונים ריק. הדגל נקרא באתחול ה-stub, ולכן הוא חייב להיכנס לפניו"""
    return Hhtml.replace('<script>' + STUB, '<script>window.__emptyDB=true;</script><script>' + STUB, 1)


async def case_empty_db(b, Hhtml):
    pg, errs = await H.page(b, html_empty(Hhtml, H.STUB))
    counts = await pg.evaluate("()=>[...document.querySelectorAll('#tabs .tab .count')].map(e=>e.textContent.trim())")
    empty = await pg.evaluate("()=>document.querySelectorAll('#view section.group li.item').length")
    await add(pg, 'המשימה הראשונה במערכת ריקה')
    after = await count(pg, INBOX)
    stored = await pg.evaluate(STORED, 'המשימה הראשונה במערכת ריקה')
    await pg.close()
    ok = not errs and counts and all(c == '0' for c in counts) and empty == 0 and after == 1 and stored
    return ('מסד נתונים ריק נטען, ואפשר ליצור בו את המשימה הראשונה', ok,
            f'מונים: {counts}, פריטים לפני: {empty}, אחרי: {after}, נשמר: {stored}, שגיאות: {errs}')


async def case_emoji(b, Hhtml):
    v = 'abc שלום 123 🎉🚀 العربية 42 %'
    pg, errs = await H.page(b, Hhtml)
    await add(pg, v)
    stored = await pg.evaluate(STORED, v)
    tiles = await pg.evaluate(TILES)
    rtl = await pg.evaluate("()=>getComputedStyle(document.getElementById('view')).direction")
    over = await pg.evaluate(OVERFLOW)
    await pg.close()
    ok = stored and any(v in t for t in tiles) and rtl == 'rtl' and over <= 0 and not errs
    return ("אמוג'י וערבוב עברית/אנגלית/ערבית נשמרים ומוצגים כמו שהם, מימין לשמאל", ok,
            f'נשמר: {stored}, בתצוגה: {any(v in t for t in tiles)}, כיוון: {rtl}, חריגה: {over}px, שגיאות: {errs}')


async def case_long_word(b, Hhtml):
    v = 'א' * 300 + ' https://t.test/' + 'a' * 200
    pg, errs = await H.page(b, Hhtml)
    await add(pg, v)
    stored = await pg.evaluate(STORED, v)
    over_inbox = await pg.evaluate(OVERFLOW)
    await go(pg, ALL)
    over_all = await pg.evaluate(OVERFLOW)
    await pg.close()
    ok = stored and over_inbox <= 0 and over_all <= 0 and not errs
    return ('מילה של 300 תווים וקישור ארוך לא גורמים לחריגה לרוחב', ok,
            f'נשמר: {stored}, חריגה בלמיון: {over_inbox}px, בכל הפתוחות: {over_all}px, שגיאות: {errs}')


async def case_duplicate_contacts(b, Hhtml):
    pg, errs = await H.page(b, Hhtml)
    await pg.evaluate("()=>{window.__remote('contacts','c1',{name:'כפול'}); window.__remote('contacts','c2',{name:'כפול'})}")
    await pg.wait_for_timeout(400)
    await go(pg, CONTACTS)
    rows = await pg.evaluate("()=>['c1','c2'].map(id=>document.querySelectorAll('#crow-'+id).length)")
    n0 = await pg.evaluate("()=>window.__all('contacts').length")
    await pg.evaluate("()=>{const r=document.getElementById('crow-c2'); if(r) r.click()}")
    await pg.wait_for_timeout(400)
    # "מחק" יושב באזור המקופל של כרטיס איש הקשר (כמו ב-T127), ולכן פותחים אותו קודם
    await pg.evaluate("()=>{const f=document.querySelector('#view #ccard-c2 .foldbtn.fa[aria-expanded=\"false\"]'); if(f) f.click()}")
    await pg.wait_for_timeout(300)
    await pg.evaluate("()=>{const b=document.querySelector('#view #ccard-c2 .trash'); if(b) b.click()}")
    await pg.wait_for_timeout(800)
    n1 = await pg.evaluate("()=>window.__all('contacts').length")
    left = await pg.evaluate("()=>window.__all('contacts').filter(c=>c.name==='כפול').length")
    await pg.close()
    ok = rows == [1, 1] and n1 == n0 - 1 and left == 1 and not errs
    return ('שני אנשי קשר עם אותו שם: כל אחד בנפרד, ומחיקת אחד לא נוגעת בשני', ok,
            f'שורות: {rows}, אנשי קשר: {n0}→{n1}, נשארו בשם "כפול": {left}, שגיאות: {errs}')


async def case_search_specials(b, Hhtml):
    pg, errs = await H.page(b, Hhtml)
    before = await count(pg, ALL)
    for q in ('%', '_', "'", '\\\\', '.*', '(', '[', ']'):
        await pg.fill('#capture', q)
        await pg.wait_for_timeout(150)
    broken = await pg.evaluate(BROKEN)
    over = await pg.evaluate(OVERFLOW)
    await pg.fill('#capture', '')
    await pg.wait_for_timeout(300)
    after = await pg.evaluate(COUNT)
    await pg.close()
    ok = before == after and broken and over <= 0 and not errs
    return ('חיפוש בתווים מיוחדים (%, _, \', \\, .*, סוגריים) לא מפיל את המסך ולא משנה את הרשימה', ok,
            f'פריטים לפני: {before}, אחרי: {after}, בלי טקסט שבור: {broken}, חריגה: {over}px, שגיאות: {errs}')


CASES = [
    ('שם ריק', case_empty),
    ('500 תווים', case_500),
    ('בלי תאריך', case_no_date),
    ('ריק לגמרי', case_empty_db),
    ('אמוג\'י וערבוב שפות', case_emoji),
    ('מילה ארוכה בלי רווחים', case_long_word),
    ('שמות כפולים', case_duplicate_contacts),
    ('חיפוש בתווים מיוחדים', case_search_specials),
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
