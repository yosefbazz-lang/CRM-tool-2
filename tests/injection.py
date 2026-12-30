"""בדיקות שלמות ועמידות: הזרקת HTML ו-JS (TEST-PLAN, "שלמות" ו"עמידות").

שלושה מצבים, בדפדפן אמיתי, על index.html שנבנה מ-src/ ועם נתוני הדמה של tests/stub.js:
  1. שם משימה `<img src=x onerror="window.__xss=1">` – לא מריץ קוד, ומוצג כטקסט (שורת "למיון").
  2. אותו שם בכרטיס המשימה וב"כל הפתוחות" – המסלול שבו הכרטיס מצייר את הכותרת בנפרד.
  3. אתר איש קשר `javascript:alert(1)` – אינו נשמר כקישור שאפשר להריץ.

מצב 2 נוסף אחרי בדיקת מוטציה (OPENHANDS-QUEUE-007 פרוסה 9): החלפת `textContent` ב-`innerHTML`
בציור כותרת הכרטיס לא הפילה את הבדיקה, כי היא הסתכלה רק על שורת "למיון".

הרצה: python3 tools/build.py && python3 tests/injection.py index.html
       python3 tests/injection.py --selftest   # מוכיח שהבדיקה נכשלת על מצב שבור
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright  # noqa: E402

import helpers as H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD = '<img src=x onerror="window.__xss=1">'
PAYLOAD_SITE = 'javascript:alert(1)'


async def close_all(pg):
    """יוצר משימה פותח את חלון העריכה. סוגרים לפני מעבר ללשונית."""
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(200)
    await pg.evaluate("""()=>{for(const s of ['#view .twin .tw-x','#view .twin .bclose','#view .csplit.open .cpane>.xclose']){const x=document.querySelector(s);if(x)x.click()}}""")
    await pg.wait_for_timeout(300)


async def new_task(pg, text):
    await pg.fill('#capture', text)
    await pg.evaluate("()=>document.getElementById('capture-form').requestSubmit()")
    await pg.wait_for_timeout(800)


async def case_task(pg):
    """שם משימה עם HTML: אין הרצה, אין רכיב שנוצר, והטקסט מוצג כמו שהוא."""
    out = {}
    await new_task(pg, PAYLOAD)
    out['לא רץ קוד (window.__xss לא הוגדר)'] = await pg.evaluate("()=>window.__xss===undefined")
    out['לא נוצר רכיב img[src=x]'] = await pg.evaluate(
        """()=>document.querySelectorAll('img[src="x"]').length===0""")
    out['הטקסט מוצג כמו שהוא, עם <img'] = await pg.evaluate(
        """()=>{const t=document.getElementById('view').textContent||'';return t.includes('<img src=x')}""")
    return out


async def case_card(pg):
    """אותו מטען בכרטיס: משייכים את המשימה ("להיום") ופותחים אותה ב"כל הפתוחות" ובחלון הכרטיס."""
    out = {}
    await close_all(pg)
    await H.tab(pg, 'למיון')
    clicked = await pg.evaluate("""()=>{const li=[...document.querySelectorAll('#view li.item')].find(x=>x.textContent.includes('<img src=x'));
      if(!li)return 'no-row'; const b=[...li.querySelectorAll('button.btn')].find(b=>b.textContent.trim()==='להיום');
      if(!b)return 'no-btn'; b.click(); return 'ok'}""")
    await pg.wait_for_timeout(600)
    out['המשימה שויכה ל"היום" (הבדיקה לא ריקה)'] = clicked == 'ok'
    await H.tab(pg, 'כל הפתוחות')
    out['בכרטיס ב"כל הפתוחות": אין רכיב img[src=x]'] = await pg.evaluate(
        """()=>document.querySelectorAll('img[src="x"]').length===0""")
    out['בכרטיס ב"כל הפתוחות": הטקסט מוצג כמו שהוא'] = await pg.evaluate(
        """()=>{const li=[...document.querySelectorAll('#view li.item')].find(x=>x.textContent.includes('<img src=x'));
          const t=li&&li.querySelector('.txt'); return !!t && t.textContent.includes('<img src=x')}""")
    await pg.evaluate("""()=>{const li=[...document.querySelectorAll('#view li.item')].find(x=>x.textContent.includes('<img src=x'));
      const c=li&&li.querySelector('.ccat'); if(c) c.click()}""")
    await pg.wait_for_timeout(500)
    out['בחלון הכרטיס: אין רכיב img[src=x]'] = await pg.evaluate(
        """()=>document.querySelectorAll('img[src="x"]').length===0""")
    out['בחלון הכרטיס: הכותרת מוצגת כטקסט'] = await pg.evaluate(
        """()=>{const t=document.querySelector('#view .twin'); return !!t && t.textContent.includes('<img src=x')}""")
    out['בכרטיס לא רץ קוד (window.__xss לא הוגדר)'] = await pg.evaluate("()=>window.__xss===undefined")
    return out


async def case_site(pg):
    """אתר איש קשר עם javascript: — אין קישור שאפשר להריץ בדף."""
    out = {}
    await close_all(pg)
    await H.tab(pg, 'אנשי קשר')
    await H.cnew(pg)
    await pg.fill('#c-name', 'איש קשר בדיקה')
    await pg.fill('#c-site', PAYLOAD_SITE)
    await pg.click('.cf-save')
    await pg.wait_for_timeout(600)
    cid = await pg.evaluate(
        """()=>{const r=[...document.querySelectorAll('[id^=crow-]')].find(x=>x.textContent.includes('בדיקה'));return r?r.id.replace('crow-',''):null}""")
    out['איש הקשר נוצר והוא ברשימה (הבדיקה לא ריקה)'] = cid is not None
    if cid:
        await H.csel(pg, cid)
        await pg.wait_for_timeout(500)
    out['אין קישור javascript: בדף'] = await pg.evaluate(
        r"""()=>[...document.querySelectorAll('a[href]')].every(a=>!/^\s*javascript:/i.test(a.getAttribute('href')||''))""")
    out['קישור האתר, אם מוצג, הוא https'] = await pg.evaluate(
        r"""()=>{const a=document.querySelector('a.csite');return !a||/^https:\/\//i.test(a.getAttribute('href')||'')}""")
    return out


async def run(index_path):
    html = H.html(index_path)
    results = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg, errs = await H.page(b, html, 1280)
        results.update(await case_task(pg))
        results.update(await case_card(pg))
        results.update(await case_site(pg))
        results['אין שגיאת קוד במסך'] = not errs
        if errs:
            results['פירוט שגיאות'] = '; '.join(errs[:3])
        await b.close()
    return results


def report(results):
    bad = 0
    for name, value in results.items():
        ok = value is True
        bad += 0 if ok else 1
        print(f"{'✓' if ok else '✗'} {name}" + ('' if ok else f' — {value}'))
    print(f'סה"כ: {len(results) - bad} עברו, {bad} נכשלו')
    return 0 if bad == 0 else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    index_path = argv[0] if argv and not argv[0].startswith('-') else os.path.join(ROOT, 'index.html')
    return report(asyncio.run(run(index_path)))


MUTATIONS = (
    ('innerHTML במקום טקסט ב-el (כל טקסט במסך)',
     'e.append(c.nodeType?c:document.createTextNode(c))',
     "e.insertAdjacentHTML('beforeend',c.nodeType?'':String(c));if(c.nodeType)e.append(c)"),
    ('href בלי הגנת https בקישור האתר',
     "const href=/^https?:\\/\\//i.test(url)?url:'https://'+url;",
     'const href=url;'),
    ('innerHTML בציור כותרת הכרטיס',
     'if(bd) bd.textContent=titleOf(t)',
     'if(bd) bd.innerHTML=titleOf(t)'),
)


def selftest():
    """הבדיקה חייבת להיכשל על כלי שבור. מוטציה אחת לכל מצב, כל אחת בעותק נפרד."""
    src = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    path = os.path.join(ROOT, 'tests', '.injection-selftest.html')
    bad, proven = 0, 0
    for name, old, new in MUTATIONS:
        if old not in src:
            print(f'✗ נקודת המוטציה לא נמצאה: {name} — הבדיקה העצמית של המצב הזה לא רצה')
            bad += 1
            continue
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(src.replace(old, new, 1))
        try:
            results = asyncio.run(run(path))
        finally:
            os.remove(path)
        red = [n for n, v in results.items() if v is not True]
        if red:
            print(f'✓ {name}: הבדיקה נופלת — {red[0]}')
            proven += 1
        else:
            print(f'✗ {name}: הכלי השבור עבר — הבדיקה לא תופסת את המצב הזה')
            bad += 1
    if bad:
        return 1
    print(f'✓ הבדיקה העצמית: {proven} מוטציות, כל אחת מפילה את הבדיקה')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
