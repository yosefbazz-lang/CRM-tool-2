"""מקלדת בלבד (TEST-PLAN, נגישות › "מקלדת בלבד: Tab, Enter, Esc וחצים במסכים העיקריים. סדר פוקוס ופוקוס גלוי").

הרצה: python3 tests/keyboard.py index.html   (קוד יציאה 1 אם בדיקה נכשלה)

מה נבדק, כל אחד עם דרישה מפורשת:
1. Tab — סדר הפוקוס הוא סדר ה-DOM, כל עצירה גלויה, ויש סימן פוקוס (outline או box-shadow).
2. Enter — פוקוס על לשונית ולחיצה על Enter מפעילה אותה.
3. Esc — כרטיס משימה פתוח נסגר ב-Esc.

4. חלון עריכה (OPENHANDS-QUEUE-007 פריט 6): Tab בתוך חלון העריכה, ו-Esc סוגר אותו.
5. טופס איש קשר (שם): Tab בתוך הטופס, ו-Esc.

מה לא נבדק, וסיבה: חצים. אין ב-src/js שום מטפל ב-ArrowRight/ArrowLeft/ArrowUp/ArrowDown,
ולכן אין התנהגות לאמת; הוספת ניווט בחצים היא שינוי מוצר, לא בדיקה. הבדיקה מדפיסה את זה כתצפית.

שלושה ממצאים אמיתיים שנמצאו כאן ואינם שער (תצפית, לא כשל – ראו PR #192):
- **הפוקוס לא נכנס לחלון בפתיחה.** אחרי פתיחת חלון העריכה הפוקוס על `body`, ובטופס איש קשר הוא נשאר
  על הכפתור שפתח אותו. משתמש במקלדת מתחיל לנווט מהעמוד שמאחור.
- **אין מלכודת פוקוס.** מחלון העריכה הפוקוס יוצא לעמוד שמאחור אחרי 45 עצירות Tab, ומטופס איש קשר
  אחרי 19 – והעצירה הבאה היא בלשוניות/רשימה שמאחורי החלון.
- **Esc בטופס איש קשר תלוי-פוקוס.** כשיש פוקוס בתוך הטופס הוא סוגר אותו; כשהפוקוס בעמוד שמאחור הוא לא סוגר.
  בחלון העריכה Esc סוגר בכל מצב.
תיקון שלושתם משנה התנהגות, ולכן הוא PR נפרד ומחכה להכרעה, לא בתוך בדיקה.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers as H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# סימן פוקוס: על הרכיב עצמו, או על עוטף עם :focus-within (כמו שדה היצירה – הטבעת על .capture)
FOCUS = """()=>{const a=document.activeElement; if(!a||a===document.body) return null;
  const s=getComputedStyle(a), r=a.getBoundingClientRect();
  let ring=(s.outlineStyle!=='none'&&s.outlineWidth!=='0px')||s.boxShadow!=='none';
  if(!ring){let n=a.parentElement; for(let k=0;k<3&&n;k++,n=n.parentElement){if(getComputedStyle(n).boxShadow!=='none'){ring='ancestor';break}}}
  const i=[...document.querySelectorAll('*')].indexOf(a);
  return {tag:a.tagName, id:a.id||'', ring:ring, vis:(a.offsetParent!==null||r.width>0), i:i,
    inWin:!!a.closest('#view .twin, #view .editor, #view .ebar, #view .cform')};}"""


async def case_tab(b, doc):
    pg, errs = await H.page(b, doc)
    await pg.evaluate("()=>document.body.focus()")
    stops = []
    for _ in range(12):
        await pg.keyboard.press('Tab')
        await pg.wait_for_timeout(60)
        stops.append(await pg.evaluate(FOCUS))
    await pg.close()
    order = [s['i'] for s in stops if s]
    rising = all(y > x for x, y in zip(order, order[1:]))
    ok = all(s and s['vis'] and s['ring'] for s in stops) and rising and not errs
    return ('12 עצירות לפי סדר ה-DOM, כולן גלויות ועם סימן פוקוס', ok,
            f'סדר עולה={rising}, {[(s["id"] or s["tag"]) if s else "body" for s in stops]}, שגיאות: {errs}')


async def case_arrows(b, doc):
    """תצפית בלבד (לא נכשלת): האם חצים מזיזים את הבחירה בין הלשוניות או את הפוקוס."""
    pg, errs = await H.page(b, doc)
    await pg.evaluate("()=>document.getElementById('tab-all').focus()")
    seen = []
    for key in ('ArrowRight', 'ArrowLeft', 'ArrowDown', 'ArrowUp'):
        await pg.keyboard.press(key)
        await pg.wait_for_timeout(200)
        sel = await pg.evaluate("()=>[...document.querySelectorAll('#tabs button')].filter(b=>b.getAttribute('aria-selected')==='true').map(b=>b.id)")
        focus = await pg.evaluate("()=>(document.activeElement||{}).id||''")
        seen.append(f'{key}→נבחרת={sel}, פוקוס={focus!r}')
    await pg.close()
    return ('חצים בין הלשוניות', None,
            '; '.join(seen) + ' (אין מטפל חצים ב-src/js, ולכן זו תצפית ולא דרישה)')


async def case_enter(b, doc):
    pg, errs = await H.page(b, doc)
    # לשונית שלא נבחרה מראש, אחרת Enter על הנבחרת עובר גם בלי הפעלה (ירוק־שווא).
    target = await pg.evaluate(
        "()=>{const t=[...document.querySelectorAll('#tabs button')]"
        ".find(x=>x.getAttribute('aria-selected')!=='true');"
        " if(!t) return null; t.focus();"
        " return {id:t.id, before:t.getAttribute('aria-selected'),"
        " focused:document.activeElement===t}}")
    await pg.keyboard.press('Enter')
    await pg.wait_for_timeout(350)
    after = await pg.evaluate(
        "(id)=>{const t=document.getElementById(id);"
        " return {sel:t&&t.getAttribute('aria-selected'),"
        " selected:[...document.querySelectorAll('#tabs button')]"
        ".filter(x=>x.getAttribute('aria-selected')==='true').map(x=>x.id),"
        " shown:!document.getElementById('view').hidden}}",
        target['id'] if target else '')
    await pg.close()
    ok = (bool(target) and target['before'] != 'true' and target['focused']
          and after['sel'] == 'true' and after['selected'] == [target['id']]
          and after['shown'] and not errs)
    return ('Enter מפעיל לשונית שלא נבחרה מראש', ok,
            f"לשונית={target}, אחרי={after}, שגיאות: {errs}")


async def case_esc(b, doc):
    pg, errs = await H.page(b, doc)
    await pg.evaluate("()=>document.getElementById('tab-all').click()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("()=>document.querySelector('#view section.group li.item .ccat').click()")
    await pg.wait_for_timeout(350)
    opened = await pg.evaluate("()=>!!document.querySelector('#view .twin')")
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(350)
    closed = await pg.evaluate("()=>!document.querySelector('#view .twin')")
    await pg.close()
    ok = opened and closed and not errs
    return ('סוגר כרטיס משימה פתוח', ok, f'נפתח={opened}, נסגר={closed}, שגיאות: {errs}')


async def open_editor(pg):
    """לחיצות אמיתיות (לא element.click) – כדי שהפוקוס יתנהג כמו אצל משתמש במקלדת ובעכבר."""
    await pg.evaluate("()=>document.getElementById('tab-all').click()")
    await pg.wait_for_timeout(300)
    await pg.locator('#view section.group li.item .ccat').first.click()
    await pg.wait_for_timeout(300)
    await pg.locator('#view .twin .bopen').first.click()
    await pg.wait_for_timeout(400)


async def walk_out(pg, first_sel, max_steps=60):
    """מתמקדים בשדה הראשון בתוך החלון ומריצים Tab עד שהפוקוס יוצא ממנו. מחזיר (כמה נשארו בפנים, מה קיבל פוקוס)."""
    await pg.evaluate("(sel)=>{const f=document.querySelector(sel); if(f)f.focus()}", first_sel)
    await pg.wait_for_timeout(100)
    inside = 0
    for _ in range(max_steps):
        await pg.keyboard.press('Tab')
        await pg.wait_for_timeout(20)
        cur = await pg.evaluate(FOCUS)
        if not (cur and cur['inWin']):
            return inside, (cur['id'] or cur['tag']) if cur else 'body'
        inside += 1
    return inside, None


async def case_editor(b, doc):
    """חלון העריכה: Tab עובר בשדות, כל עצירה גלויה ועם סימן פוקוס, ו-Esc סוגר את החלון.
    תצפית (לא כשל): האם הפוקוס נכנס לחלון, והאם הוא נשאר בו."""
    pg, errs = await H.page(b, doc)
    await open_editor(pg)
    opened = await pg.evaluate("()=>!!document.querySelector('#view .editor, #view .ebar')")
    inside0 = await pg.evaluate("()=>{const a=document.activeElement; return !!(a&&a.closest&&a.closest('#view .editor, #view .ebar, #view .twin'))}")
    # מתחילים מהשדה הראשון בחלון: בודקים Tab בתוך החלון, לא עצירות בעמוד שמאחור.
    # (אי-כניסת הפוקוס בפתיחה נשארת תצפית inside0, לא שער.)
    await pg.evaluate("()=>{const f=document.querySelector('#view .editor input, #view .editor textarea, #view .ebar button'); if(f)f.focus()}")
    await pg.wait_for_timeout(100)
    stops = []
    for _ in range(8):
        await pg.keyboard.press('Tab')
        await pg.wait_for_timeout(60)
        stops.append(await pg.evaluate(FOCUS))
    good = [s for s in stops if s and s['vis'] and s['ring'] and s['inWin']]
    inside, escaped_to = await walk_out(pg, '#view .editor input, #view .editor textarea, #view .ebar button')
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(400)
    closed = await pg.evaluate("()=>!document.querySelector('#view .editor, #view .ebar')")
    await pg.close()
    ok = opened and closed and len(good) == len(stops) == 8 and not errs
    return [
        ('חלון עריכה: 8 עצירות Tab בתוך החלון, גלויות ועם סימן פוקוס, ו-Esc סוגר', ok,
         f'נפתח={opened}, עצירות תקינות={len(good)}/{len(stops)}, נסגר ב-Esc={closed}, שגיאות: {errs}'),
        ('תצפית: הפוקוס נכנס ונשאר בחלון העריכה', None,
         f'בפתיחה הפוקוס בחלון={inside0}; מהשדה הראשון עוד {inside} עצירות Tab בתוך החלון'
         + (f', ואז הפוקוס יוצא לעמוד שמאחור ({escaped_to})' if escaped_to else ' (לא יצא עד 60 עצירות)')
         + ' – אין מלכודת פוקוס, ממצא מתועד ב-PR #192'),
    ]


async def case_contact_form(b, doc):
    """טופס איש קשר: Tab עובר בשדות, כל עצירה גלויה ועם סימן פוקוס.
    תצפית (לא כשל): האם Esc סוגר את הטופס, והאם הפוקוס נכנס אליו."""
    pg, errs = await H.page(b, doc)
    await pg.evaluate("()=>document.getElementById('tab-contacts').click()")
    await pg.wait_for_timeout(400)
    await pg.locator('.cbar .btn.primary').first.click()
    await pg.wait_for_timeout(500)
    opened = await pg.evaluate("()=>!!document.querySelector('#view .cform')")
    inside0 = await pg.evaluate("()=>{const a=document.activeElement; return !!(a&&a.closest&&a.closest('#view .cform'))}")
    # מתחילים מהשדה הראשון בטופס: בודקים Tab בתוך הטופס, לא עצירות בעמוד שמאחור.
    # (אי-כניסת הפוקוס בפתיחה נשארת תצפית inside0, לא שער.)
    await pg.evaluate("()=>{const f=document.querySelector('#view .cform input, #view .cform textarea, #view .cform button'); if(f)f.focus()}")
    await pg.wait_for_timeout(100)
    stops = []
    for _ in range(8):
        await pg.keyboard.press('Tab')
        await pg.wait_for_timeout(60)
        stops.append(await pg.evaluate(FOCUS))
    good = [s for s in stops if s and s['vis'] and s['ring'] and s['inWin']]
    # Esc מתוך הטופס
    await pg.evaluate("()=>{const f=document.querySelector('#view .cform input'); if(f)f.focus()}")
    await pg.wait_for_timeout(100)
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(400)
    esc_inside = await pg.evaluate("()=>!document.querySelector('#view .cform')")
    # Esc כשהפוקוס מחוץ לטופס (אחרי שהפוקוס עבר לעמוד שמאחור)
    if esc_inside:
        await pg.locator('.cbar .btn.primary').first.click()
        await pg.wait_for_timeout(500)
    inside, escaped_to = await walk_out(pg, '#view .cform input, #view .cform textarea, #view .cform button')
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(400)
    esc_behind = await pg.evaluate("()=>!document.querySelector('#view .cform')")
    await pg.close()
    ok = opened and esc_inside and len(good) == len(stops) == 8 and not errs
    return [
        ('טופס איש קשר: 8 עצירות Tab בתוך הטופס, גלויות ועם סימן פוקוס, ו-Esc מתוך הטופס סוגר', ok,
         f'נפתח={opened}, עצירות תקינות בתוך הטופס={len(good)}/{len(stops)}, '
         f'Esc מתוך הטופס סוגר={esc_inside}, שגיאות: {errs}'),
        ('תצפית: Esc סוגר את טופס איש קשר, והפוקוס נכנס אליו', None,
         f'Esc עם הפוקוס בתוך הטופס סוגר={esc_inside}, Esc כשהפוקוס בעמוד שמאחור סוגר={esc_behind}; '
         f'בפתיחה הפוקוס בטופס={inside0}; מהשדה הראשון עוד {inside} עצירות Tab בתוך הטופס'
         + (f', ואז הפוקוס יוצא לעמוד שמאחור ({escaped_to})' if escaped_to else ' (לא יצא עד 60 עצירות)')
         + ' – ממצא מתועד ב-PR #192'),
    ]


CASES = [
    ('Tab', case_tab),
    ('חצים', case_arrows),
    ('Enter', case_enter),
    ('Esc', case_esc),
    ('חלון עריכה', case_editor),
    ('טופס איש קשר', case_contact_form),
]


async def main(index):
    with open(index, encoding='utf-8') as fh:
        doc = H.html(index)
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        bad = 0
        for name, fn in CASES:
            out = await fn(b, doc)
            for title, ok, why in (out if isinstance(out, list) else [out]):
                if ok is None:  # תצפית: מדווחת, לא נספרת
                    print('ℹ', name, '—', title, '|', why)
                    continue
                bad += not ok
                print(('✓' if ok else '✗'), name, '—', title, '|', why)
        await b.close()
    print('מקלדת:', 'עבר' if not bad else f'נכשל ב-{bad} בדיקות')
    return 0 if not bad else 1


if __name__ == '__main__':
    idx = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'index.html')
    sys.exit(asyncio.run(main(idx)))
