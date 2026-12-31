"""מקרי קצה (TEST-PLAN, אמינות › מקרי קצה: "שם ריק, 500 תווים, משימה בלי תאריך" + ריק, אמוג'י, ארוך, כפולים, חיפוש).

הרצה: python3 tests/edge_cases.py index.html   (קוד יציאה 1 אם מקרה נכשל)

כל מקרה: פותחים דף נקי עם נתוני הדמה, עושים את הפעולה, ובודקים שלושה דברים —
התוצאה במסך, שהנתונים לא נדרסו, ושאין שגיאת דף (pageerror). "אין שגיאה" לבדו אינו עובר:
כל מקרה נופל אם הפעולה לא השפיעה כמצופה.

מה לא נבדק:
- **השם המלא של 500 תווים** – האריח מציג אותו מקוטע בכוונה, ומשימה ב"למיון" אינה נפתחת לעריכה
  (המיון קודם), ולכן אין דרך לקרוא את השם המלא מהמסך. הבדיקה מוכיחה יצירה ותצוגה, לא שמירה מלאה.
- **קובץ מצורף מקסימלי** – דורש העלאת קובץ אמיתית, ו-tests/stub.js לא מדמה אותה.

תאריך 29/2 וחזרה חודשית ב-31 (OPENHANDS-QUEUE-007 פריט 5) – נכנסו: מסלול העריכה נמצא יציב דרך
"תאריך / רשימה…" בשורת "למיון", שממנו נפתח חלון העריכה עם שדות התאריך והחזרה. שתי הבדיקות
קובעות את התאריך מראש (2028-02-29, 2027-01-31), לוחצות "✓ בוצע" וקוראות את המועד הבא מהנתונים.
הן בודקות את מה שהכלי עושה בפועל; אם ההתנהגות מוזרה למשתמש – זו שאלת מוצר פתוחה ב-PR, לא כשל כאן.

נוספו (OPENHANDS-QUEUE-005 פריט 5): ריק לגמרי, אמוג'י וערבוב שפות, מילה ארוכה בלי רווחים,
שני אנשי קשר עם אותו שם, וחיפוש בתווים מיוחדים. כל אחת מהן בודקת את מה שנשמר, לא רק "אין שגיאה".

חיפוש בתווים מיוחדים: לכל תו שנראה כביטוי רגולרי נוצרת משימה שהטקסט שלה מכיל אותו, והחיפוש
חייב להחזיר בדיוק אותה (ולא עוד). תו בודד אינו מפעיל חיפוש בכלי (נדרשים שני תווים), ולכן בו
נבדק רק שאין קריסה – זו הטענה המדויקת, ולא "תוצאות נכונות לתו בודד".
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
# שורות תוצאות החיפוש שמתחת לשדה (09-command.js, updateCmd). כשהתיבה מוסתרת נשארות בה שורות
# מהשאילתה הקודמת, ולכן קוראים hidden יחד עם השורות ולא מסתמכים עליהן לבד.
RESULT_ROWS = ("()=>{const b=document.getElementById('cmd-res');"
               "return {hidden:b.hidden, rows:[...b.querySelectorAll('.ritem.rtask')]"
               ".map(e=>e.innerText.replace(/\\s+/g,' ').trim())}}")
# (שאילתה, טקסט המשימה שנוצרת להשוואה) – השאילתה חייבת להחזיר בדיוק את המשימה הזאת
SEARCH_SPECIALS = [
    ('100%', 'סיום פרויקט 100% בדיקה'),
    ('a_b', 'קובץ a_b.log'),
    ('c:\\temp', 'נתיב c:\\temp\\x'),
    ('a.*', 'regex a.* בדיקה'),
    ('(סוגריים)', 'בדיקת (סוגריים) כאן'),
    ('[סוגריים]', 'בדיקת [סוגריים] כאן'),
    ("דוד'ס", "דוד'ס בדיקה"),
]
SINGLE_SPECIALS = ('%', '_', "'", '\\', '(', '[', ']')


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

async def later(pg):
    """משימה שמועדה רחוק יותר משבועיים יושבת תחת "בהמשך", מקופל כברירת מחדל."""
    await pg.evaluate("()=>{const b=document.querySelector('#view .later-toggle'); if(b&&b.getAttribute('aria-expanded')!=='true') b.click()}")
    await pg.wait_for_timeout(300)


async def repeat_task(pg, text, due, rep):
    """משימה עם תאריך וחזרה: יצירה → "למיון" → "תאריך / רשימה…" (פותח את חלון העריכה) → שמירה.
    כשחלון העריכה לא נפתח אין ממשיכים למלא שדות שלא קיימים – מחזירים את הסיבה לכשל ברור."""
    await add(pg, text)
    await go(pg, INBOX)
    opened = await pg.evaluate("""(t)=>{const li=[...document.querySelectorAll('#view li.item')].find(x=>x.innerText.includes(t));
      if(!li)return 'no-row'; const b=[...li.querySelectorAll('button.btn')].find(b=>b.textContent.includes('תאריך'));
      if(!b)return 'no-btn'; b.click(); return 'ok'}""", text)
    if opened != 'ok':
        return opened
    await pg.wait_for_timeout(450)
    await pg.fill('#edit-due', due)
    await pg.select_option('#edit-kind', 'fixed')
    await pg.select_option('#edit-repeat', rep)
    await pg.click('.ebar .btn.primary')
    await pg.wait_for_timeout(700)
    return opened


async def complete(pg, text):
    """לוחץ "✓ בוצע" על הכרטיס ב"כל הפתוחות" (גם אם המשימה יושבת תחת "בהמשך")."""
    await go(pg, ALL)
    await later(pg)
    return await pg.evaluate("""(t)=>{const li=[...document.querySelectorAll('#view li.item')].find(x=>x.innerText.includes(t));
      if(!li)return 'no-row'; const b=li.querySelector('.bdone'); if(!b)return 'no-btn'; b.click(); return 'ok'}""", text)


async def due_of(pg, text):
    """המועד והמצב שנשמרו, ישר מהנתונים – המשימה נשארת פתוחה עם המועד הבא."""
    rows = await pg.evaluate("(t)=>window.__all('tasks').filter(y=>y.text===t).map(y=>[y.due,y.status,y.repeat_day])", text)
    return rows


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
    """חיפוש בתווים מיוחדים: תוצאה צפויה לכל אחד מהם, ולא רק "לא נפל".

    לכל תו שנראה כמו ביטוי רגולרי נוצר מקרה שהטקסט שלו מכיל אותו, והחיפוש באותו רצף חייב
    להחזיר בדיוק את אותו פריט. במצב שבו החיפוש מתייחס לשאילתה כביטוי (regex) ‏`a.*` מחזיר
    עוד משימות, ‏`c:\\temp` מחזיר אפס, ולכן הבדיקה נכשלת – כלומר היא בודקת את ההתאמה המדויקת.

    תו בודד (%, _, ', \\, (, [, ]) לא מפעיל חיפוש בכלל: updateCmd מחייב שני תווים.
    לכן בו נבדק רק שאין קריסה ואין טקסט שבור, וזו הטענה המדויקת – לא "תוצאות נכונות".
    """
    pg, errs = await H.page(b, Hhtml)
    before = await count(pg, INBOX)
    for _, text in SEARCH_SPECIALS:
        await add(pg, text)
    stored = all([await pg.evaluate(STORED, text) for _, text in SEARCH_SPECIALS])
    seen, failed = [], []
    for q, text in SEARCH_SPECIALS:
        await pg.fill('#capture', q)
        await pg.wait_for_timeout(350)
        res = await pg.evaluate(RESULT_ROWS)
        broken = await pg.evaluate(BROKEN)
        over = await pg.evaluate(OVERFLOW)
        seen.append(f'{q} → {res["rows"]}')
        if res['hidden'] or len(res['rows']) != 1 or text not in res['rows'][0] or not broken or over > 0:
            failed.append(q)
        await pg.fill('#capture', '')
        await pg.wait_for_timeout(250)
    for ch in SINGLE_SPECIALS:
        await pg.fill('#capture', ch)
        await pg.wait_for_timeout(200)
    broken_single = await pg.evaluate(BROKEN)
    over_single = await pg.evaluate(OVERFLOW)
    await pg.fill('#capture', '')
    await pg.wait_for_timeout(300)
    after = await count(pg, INBOX)
    await pg.close()
    ok = (not failed and stored and broken_single and over_single <= 0
          and after == before + len(SEARCH_SPECIALS) and not errs)
    return ('חיפוש בתווים מיוחדים (%, _, \', \\, .*, סוגריים): כל רצף מחזיר בדיוק את הפריט שלו, ותו בודד לא מפיל את המסך', ok,
            f'תוצאות: {seen}; נכשלו: {failed}; נשמרו: {stored}; פריטים לפני: {before}, אחרי: {after}, '
            f'בלי טקסט שבור: {broken_single}, חריגה: {over_single}px, שגיאות: {errs}')


async def case_leap_year(b, Hhtml):
    """29/2 בחזרה שנתית: 2028-02-29 → 2029-02-28 → 2030-02-28, ובשנה מעוברת חוזר ל-29/2 (2032-02-29).
    הדרישה: אין קריסה, אין אובדן משימה, והמועד נשמר עם היום המקורי."""
    pg, errs = await H.page(b, Hhtml)
    opened = await repeat_task(pg, 'שנתית 29/2', '2028-02-29', 'yearly')
    start = await due_of(pg, 'שנתית 29/2')
    await complete(pg, 'שנתית 29/2'); await pg.wait_for_timeout(700)
    first = await due_of(pg, 'שנתית 29/2')
    await complete(pg, 'שנתית 29/2'); await pg.wait_for_timeout(700)
    second = await due_of(pg, 'שנתית 29/2')
    # שנה קדימה ל-2031 (לא מעוברת) – החזרה הבאה נופלת על שנה מעוברת וחייבת לחזור ל-29/2
    await go(pg, ALL); await later(pg)
    reopened = await pg.evaluate("""()=>{const li=[...document.querySelectorAll('#view li.item')].find(x=>x.innerText.includes('שנתית 29/2'));
      if(!li)return 'no-row'; const c=li.querySelector('.ccat'); if(!c)return 'no-cat'; c.click(); return 'ok'}""")
    await pg.wait_for_timeout(400)
    if reopened == 'ok':
        reopened = await pg.evaluate("""()=>{const b=document.querySelector('#view .twin .bopen'); if(!b)return 'no-open'; b.click(); return 'ok'}""")
        await pg.wait_for_timeout(450)
    else:
        await pg.wait_for_timeout(250)
    if reopened != 'ok':
        await pg.close()
        return ('חזרה שנתית מתאריך 29/2: 28/2 בשנה לא מעוברת, וחזרה ל-29/2 בשנה מעוברת', False,
                f'עריכה: {opened}, פתיחה מחדש לעריכת התאריך: {reopened}, מועדים: {[start, first, second]}, שגיאות: {errs}')
    await pg.fill('#edit-due', '2031-02-28')
    await pg.click('.ebar .btn.primary'); await pg.wait_for_timeout(700)
    await complete(pg, 'שנתית 29/2'); await pg.wait_for_timeout(700)
    third = await due_of(pg, 'שנתית 29/2')
    await pg.close()
    want = [['2028-02-29', 'open', 29], ['2029-02-28', 'open', 29], ['2030-02-28', 'open', 29], ['2032-02-29', 'open', 29]]
    ok = opened == 'ok' and reopened == 'ok' and [start, first, second, third] == [[w] for w in want] and not errs
    return ('חזרה שנתית מתאריך 29/2: 28/2 בשנה לא מעוברת, וחזרה ל-29/2 בשנה מעוברת', ok,
            f'עריכה: {opened}/{reopened}, מועדים: {[start, first, second, third]}, שגיאות: {errs}')


async def case_monthly_31(b, Hhtml):
    """חזרה חודשית ב-31: 2027-01-31 → 2027-02-28 → 2027-03-31 – היום המקורי לא הולך לאיבוד."""
    pg, errs = await H.page(b, Hhtml)
    opened = await repeat_task(pg, 'חודשית 31', '2027-01-31', 'monthly')
    start = await due_of(pg, 'חודשית 31')
    await complete(pg, 'חודשית 31'); await pg.wait_for_timeout(700)
    first = await due_of(pg, 'חודשית 31')
    await complete(pg, 'חודשית 31'); await pg.wait_for_timeout(700)
    second = await due_of(pg, 'חודשית 31')
    await pg.close()
    want = [['2027-01-31', 'open', 31], ['2027-02-28', 'open', 31], ['2027-03-31', 'open', 31]]
    ok = opened == 'ok' and [start, first, second] == [[w] for w in want] and not errs
    return ('חזרה חודשית ב-31: פברואר מקבל 28, ומרץ חוזר ל-31', ok,
            f'עריכה: {opened}, מועדים: {[start, first, second]}, שגיאות: {errs}')


CASES = [
    ('שם ריק', case_empty),
    ('500 תווים', case_500),
    ('בלי תאריך', case_no_date),
    ('ריק לגמרי', case_empty_db),
    ('אמוג\'י וערבוב שפות', case_emoji),
    ('מילה ארוכה בלי רווחים', case_long_word),
    ('שמות כפולים', case_duplicate_contacts),
    ('חיפוש בתווים מיוחדים', case_search_specials),
    ('29/2 בחזרה שנתית', case_leap_year),
    ('חזרה חודשית ב-31', case_monthly_31),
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
