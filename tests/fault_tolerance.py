"""סבילות לתקלה (FAULT-TOL-001; TEST-PLAN, אמינות › סבילות לתקלה: "חסר: אחסון מדומה שנכשל באמצע, ושני חלונות על אותם נתונים").

הרצה: python tests/fault_tolerance.py index.html   (קוד יציאה 1 אם מקרה אחד נכשל)
workflow משלו: .github/workflows/fault-tolerance.yml.

רק בדיקה. לא משנה את הכלי, לא נוגע ברכיב מוגן ולא משנה את tests/stub.js: משתמשת בווים שכבר קיימים בו
(__failSet, __failUpd, __failDel ו-__remote, שמדמה עדכון שהאחסון דוחף מחלון אחר) ובפונקציות של הכלי עצמו
דרך המסך בלבד: שורת היצירה, חלון העריכה (שמירה) וכפתור "מחק", כמו שהמשתמש עושה.

עבר כש (TEST-PLAN): "כשל מוצג מיד, בלי שהמסך מראה 'נשמר'; אין אובדן ואין כפילות".
F1  יצירה שנכשלת: הודעת כשל, המשימה לא במסך ולא באחסון, ואין הודעת הצלחה שנשארת על המסך. ניסיון חוזר יוצר בדיוק אחת.
F2  אחסון שנכשל באמצע רצף שמירות: השמירה הראשונה נשארת, השנייה חוזרת אחורה, והמסך שווה לאחסון.
F3  מחיקה שנכשלת (איש קשר; בכרטיס משימה אין היום "מחק"): חוזר למסך פעם אחת, נשאר באחסון עם הקישורים שלו, והודעת כשל.
F4  שני חלונות על אותה משימה, כל אחד משנה שדה אחר: אחרי העדכונים בין החלונות לשניהם יש את שני השינויים. אין אובדן ואין כפילות.
F5  שני חלונות, אותו שדה: השמירה של חלון ב נכשלת אחרי שהגיע השינוי של חלון א. החזרה אחורה לא מוחקת את השינוי של א.
F6  טעינה איטית (TEST-PLAN: "טעינה איטית"): המשימות מגיעות מהאחסון אחרי 3 שניות, ואנשי הקשר אחרי 0.3.
    בזמן הטעינה המסך אומר שהוא טוען ולא מראה רשימה ריקה, כפתור היצירה מסומן כ"נטען", ושליחה לא יוצרת משימה
    ולא מוחקת את מה שהוקלד. אחרי הטעינה כל המשימות במסך, פעם אחת כל אחת, ושליחה של אותו טקסט יוצרת בדיוק אחת.
    האיטיות מדומה בסקריפט של הבדיקה עצמה (SLOW), שעוטף את onSnapshot של הדמה ומעכב כל עדכון, בלי לשנות את סדרם.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import html, page, tab, edit, csel  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

UI = """()=>{const b=document.getElementById('banner'), t=document.getElementById('toast'), m=document.getElementById('toast-msg');
  return {banner:b&&!b.hidden?b.textContent:'', toast:t&&!t.hidden&&m?m.textContent:''}}"""
OK_WORDS = ('נשמר', 'נשמרה', 'נוצרה', 'נמחקה')  # הודעות הצלחה של הכלי
SAVE = '.twin .ebar .btn.primary'
TILE = "(i)=>{const e=document.getElementById('task-'+i); return e?e.textContent:null}"


# F6: עוטף את claude.use('db') של הדמה, כך שכל עדכון מ-onSnapshot של אוסף מגיע לא לפני הזמן שנקבע לו.
# הסדר נשמר: כל עדכון מתעכב עד אותה נקודת זמן, ולכן עדכון מאוחר לא מקדים עדכון מוקדם.
SLOW = """<script>(function(){const D={tasks:3000,contacts:300}; const use=window.claude.use;
 window.claude.use=async k=>{const r=await use(k); if(k!=='db'||!r) return r;
  return {...r, collection:n=>{const c=r.collection(n); const t0=Date.now()+(D[n]||0);
   return {...c, onSnapshot(f,e){return c.onSnapshot(s=>setTimeout(()=>f(s),Math.max(0,t0-Date.now())),e)}}}}}})()</script>"""


def success_shown(ui):
    """הודעת הצלחה גלויה על המסך: בטוסט, או בפס, בלי "לא" לפני המילה"""
    for s in (ui['toast'], ui['banner']):
        if any(w in s for w in OK_WORDS) and 'לא נשמר' not in s and 'לא נוצר' not in s and 'לא נמחק' not in s:
            return s
    return ''


async def editor_values(pg, tid):
    """פותח את חלון העריכה של המשימה וקורא את מה שהמסך מראה בשדות, וסוגר בלי לשמור"""
    await edit(pg, f'#task-{tid}'); await pg.wait_for_timeout(400)
    v = await pg.evaluate("()=>{const t=document.querySelector('.twin #edit-text'), d=document.querySelector('.twin #edit-list'); return {text:t?t.value:null, list:d?(d.value||null):'(אין שדה)'}}")
    await pg.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x'); if(x) x.click()}"); await pg.wait_for_timeout(300)
    return v


async def edit_and_save(pg, tid, sel, value):
    await edit(pg, f'#task-{tid}'); await pg.wait_for_timeout(400)
    await pg.fill(f'.twin {sel}', value); await pg.click(SAVE); await pg.wait_for_timeout(600)


async def f1_create(b, H):
    r = {}; pg, errs = await page(b, H)
    v = 'משימה שהשמירה שלה נכשלת'
    await pg.evaluate("()=>{window.__failSet=(n)=>n==='tasks'}")
    n0 = await pg.evaluate("()=>window.__all('tasks').length")
    await pg.fill('#capture', v); await pg.evaluate("()=>document.getElementById('capture-form').requestSubmit()")
    await pg.wait_for_timeout(1200)
    ui = await pg.evaluate(UI)
    r['הודעת כשל גלויה מיד'] = 'לא נשמר' in ui['banner']
    r['אין הודעת הצלחה שנשארת על המסך'] = not success_shown(ui)
    r['המשימה לא באחסון'] = await pg.evaluate("(v)=>!window.__all('tasks').some(t=>t.text===v)", v)
    r['המשימה לא מוצגת'] = await pg.evaluate("(v)=>![...document.querySelectorAll('#view li.item')].some(li=>li.textContent.includes(v))", v)
    r['חלון עריכה של המשימה שנכשלה לא נשאר פתוח'] = await pg.evaluate("(v)=>{const t=document.querySelector('.twin #edit-text'); return !t||t.value!==v}", v)
    r['מספר המשימות באחסון לא השתנה'] = await pg.evaluate("()=>window.__all('tasks').length") == n0
    # ניסיון חוזר אחרי שהתקלה עברה: בדיוק משימה אחת, בלי כפילות
    await pg.evaluate("()=>{window.__failSet=null; document.getElementById('banner').hidden=true; const x=document.querySelector('#view .twin .tw-x'); if(x) x.click()}")
    await pg.fill('#capture', v); await pg.evaluate("()=>document.getElementById('capture-form').requestSubmit()")
    await pg.wait_for_timeout(1200)
    r['ניסיון חוזר: בדיוק משימה אחת באחסון'] = await pg.evaluate("(v)=>window.__all('tasks').filter(t=>t.text===v).length===1", v)
    r['בלי שגיאות בדף'] = not errs
    await pg.close(); return r, ui


async def f2_mid_sequence(b, H):
    r = {}; pg, errs = await page(b, H); await tab(pg, 'כל הפתוחות')
    t0 = await pg.evaluate("()=>window.__get('tasks','t0')")
    # האחסון עובד בשמירה הראשונה (הנושא) ונכשל בשנייה (הרשימה): תקלה באמצע רצף שמירות
    await pg.evaluate("()=>{window.__calls=[]; window.__failUpd=(n,id,d)=>{if(n!=='tasks'||id!=='t0') return false; window.__calls.push(Object.keys(d)); return 'list' in d}}")
    await edit_and_save(pg, 't0', '#edit-text', 'שינוי ראשון שנשמר')
    await edit_and_save(pg, 't0', '#edit-list', 'רשימה שנכשלה')
    ui = await pg.evaluate(UI)
    st = await pg.evaluate("()=>window.__get('tasks','t0')")
    sc = await editor_values(pg, 't0')
    r['שתי השמירות נוסו (התקלה באמת הייתה באמצע)'] = await pg.evaluate("()=>window.__calls.some(k=>k.includes('text'))&&window.__calls.some(k=>k.includes('list'))")
    r['השמירה הראשונה נשארה באחסון'] = st['text'] == 'שינוי ראשון שנשמר'
    r['השמירה השנייה לא באחסון'] = st.get('list') == t0.get('list')
    r['המסך: הנושא החדש נשאר'] = sc['text'] == 'שינוי ראשון שנשמר'
    r['המסך: הרשימה חזרה למה שבאחסון'] = (sc['list'] or None) == (st.get('list') or None)
    r['הודעת כשל גלויה'] = 'לא נשמר' in ui['banner']
    r['אין הודעת הצלחה'] = not success_shown(ui)
    r['בלי שגיאות בדף'] = not errs
    await pg.close(); return r, {**ui, 'screen': sc, 'stored': {'text': st['text'], 'list': st.get('list')}}


async def f3_delete(b, H):
    # במסך של היום אין כפתור "מחק" בכרטיס משימה, ויש בכרטיס איש קשר (כמו ב-T127). שניהם עוברים באותה פונקציית מחיקה (remove)
    r = {}; pg, errs = await page(b, H)
    await pg.evaluate("()=>{window.__failDel=(n,id)=>n==='contacts'&&id==='c3'}")
    await tab(pg, 'אנשי קשר'); await csel(pg, 'c3')
    if await pg.locator('#view #ccard-c3 .foldbtn.fa[aria-expanded="false"]').count():
        await pg.click('#view #ccard-c3 .foldbtn.fa'); await pg.wait_for_timeout(250)
    d = pg.locator('#view #ccard-c3 .trash')
    r['יש כפתור "מחק" לאיש הקשר'] = await d.count() > 0
    if await d.count():
        await d.first.click(); await pg.wait_for_timeout(900)
    ui = await pg.evaluate(UI)
    r['איש הקשר חזר למסך פעם אחת'] = await pg.evaluate("()=>document.querySelectorAll('#crow-c3').length===1")
    r['איש הקשר נשאר באחסון'] = await pg.evaluate("()=>!!window.__get('contacts','c3')")
    r['הקישורים שלו למשימות נשארו באחסון'] = await pg.evaluate("()=>window.__all('tasks').some(t=>(t.contact_ids||[]).includes('c3'))")
    r['הודעת כשל גלויה'] = 'לא נשמרה' in ui['banner']
    r['אין הודעת הצלחה ("נמחק")'] = not success_shown(ui) and 'נמחק' not in ui['toast']
    r['בלי שגיאות בדף'] = not errs
    await pg.close(); return r, ui


async def two(b, H):
    a, ea = await page(b, H); c, ec = await page(b, H)
    await tab(a, 'כל הפתוחות'); await tab(c, 'כל הפתוחות')
    return (a, ea), (c, ec)


async def f4_two_windows_fields(b, H):
    r = {}; (A, ea), (B, eb) = await two(b, H)
    # חלון א משנה את הנושא; האחסון דוחף את השינוי לחלון ב. חלון ב משנה את הרשימה; האחסון דוחף לחלון א
    await edit_and_save(A, 't2', '#edit-text', 'נושא מחלון א')
    await B.evaluate("()=>window.__remote('tasks','t2',{text:'נושא מחלון א'})"); await B.wait_for_timeout(300)
    await edit_and_save(B, 't2', '#edit-list', 'רשימה מחלון ב')
    await A.evaluate("()=>window.__remote('tasks','t2',{list:'רשימה מחלון ב'})"); await A.wait_for_timeout(300)
    want = {'text': 'נושא מחלון א', 'list': 'רשימה מחלון ב'}
    for name, pg in (('א', A), ('ב', B)):
        ui = await pg.evaluate(UI)
        st = await pg.evaluate("()=>{const t=window.__get('tasks','t2'); return {text:t.text, list:t.list}}")
        sc = await editor_values(pg, 't2')
        r[f'חלון {name}: שני השינויים במסך'] = sc == want
        r[f'חלון {name}: שני השינויים באחסון'] = st == want
        r[f'חלון {name}: המשימה פעם אחת'] = await pg.evaluate("()=>document.querySelectorAll('#task-t2').length===1")
        r[f'חלון {name}: אין הודעת כשל'] = not ui['banner']
    r['בלי שגיאות בדף'] = not ea and not eb
    await A.close(); await B.close(); return r, None


async def f5_two_windows_same_field(b, H):
    r = {}; (A, ea), (B, eb) = await two(b, H)
    t3 = await A.evaluate("()=>window.__get('tasks','t3')")
    await edit_and_save(A, 't3', '#edit-text', 'שם מחלון א')
    # חלון ב משנה את אותו שדה. בזמן שהשמירה שלו בדרך מגיע השינוי של חלון א, ואז השמירה של ב נכשלת
    await B.evaluate("""()=>{window.__failUpd=(n,id,d)=>{if(n==='tasks'&&id==='t3'&&d&&'text' in d){window.__remote('tasks','t3',{text:'שם מחלון א'}); return true} return false}}""")
    await edit_and_save(B, 't3', '#edit-text', 'שם מחלון ב')
    ui = await B.evaluate(UI)
    tile = await B.evaluate(TILE, 't3') or ''
    r['חלון ב: המסך מראה את השינוי של חלון א'] = 'שם מחלון א' in tile
    r['חלון ב: לא חזר לשם הישן'] = t3['text'] not in tile
    r['חלון ב: השינוי שנכשל לא מוצג'] = 'שם מחלון ב' not in tile
    r['חלון ב: הודעת כשל גלויה'] = 'לא נשמר' in ui['banner']
    r['חלון א: השינוי שלו נשאר באחסון'] = (await A.evaluate("()=>window.__get('tasks','t3').text")) == 'שם מחלון א'
    r['בלי שגיאות בדף'] = not ea and not eb
    await A.close(); await B.close(); return r, {**ui, 'tile': tile[:120]}


async def f6_slow_load(b, H):
    r = {}; Hs = H.replace('<script id="src0-s">', SLOW + '<script id="src0-s">', 1)
    pg, errs = await page(b, Hs)  # page() מחכה 0.5 שניות: אנשי הקשר הגיעו, המשימות עוד לא
    v = 'משימה שנכתבה בזמן הטעינה'
    st = await pg.evaluate("""()=>{const b=document.getElementById('cap-submit'), vw=document.getElementById('view');
      return {btn:b?b.textContent:'', view:vw&&!vw.hidden?vw.textContent:'', tiles:document.querySelectorAll('#view [id^="task-"]').length}}""")
    r['בזמן הטעינה: המסך אומר "טוען את המשימות"'] = 'טוען את המשימות' in st['view']
    r['בזמן הטעינה: אין רשימה במסך (לא ריקה ולא חלקית)'] = st['tiles'] == 0
    r['בזמן הטעינה: כפתור היצירה מסומן "הכלי נטען"'] = 'נטען' in st['btn']
    n0 = await pg.evaluate("()=>window.__all('tasks').length")
    await pg.fill('#capture', v); await pg.evaluate("()=>document.getElementById('capture-form').requestSubmit()")
    await pg.wait_for_timeout(400)
    r['בזמן הטעינה: שליחה לא יוצרת משימה באחסון'] = await pg.evaluate("()=>window.__all('tasks').length") == n0
    r['בזמן הטעינה: מה שהוקלד נשאר בשדה'] = await pg.evaluate("()=>document.getElementById('capture').value") == v
    ui0 = await pg.evaluate(UI)
    r['בזמן הטעינה: אין הודעת הצלחה'] = not success_shown(ui0)
    await pg.wait_for_timeout(3200)
    r['אחרי הטעינה: מה שהוקלד עדיין בשדה'] = await pg.evaluate("()=>document.getElementById('capture').value") == v
    r['אחרי הטעינה: הכפתור חזר ל"צור משימה"'] = 'צור משימה' in await pg.evaluate("()=>document.getElementById('cap-submit').textContent")
    # שדה היצירה הוא גם חיפוש: מנקים אותו, בודקים את הרשימה המלאה, ורק אז יוצרים
    await pg.fill('#capture', ''); await pg.wait_for_timeout(300)
    await tab(pg, 'כל הפתוחות')
    ids = await pg.evaluate("()=>[...document.querySelectorAll('#view [id^=\"task-\"]')].map(e=>e.id)")
    want = await pg.evaluate("()=>window.__all('tasks').filter(t=>t.status==='open').map(t=>'task-'+t.id)")
    r['אחרי הטעינה: כל המשימות הפתוחות במסך'] = bool(want) and set(want) <= set(ids)
    r['אחרי הטעינה: אין משימה שמופיעה פעמיים'] = len(ids) == len(set(ids))
    await pg.fill('#capture', v); await pg.evaluate("()=>document.getElementById('capture-form').requestSubmit()")
    await pg.wait_for_timeout(1200)
    same = await pg.evaluate("(v)=>window.__all('tasks').filter(t=>t.text===v).length", v)
    r['אחרי הטעינה: שליחה יוצרת בדיוק משימה אחת'] = same == 1
    r['אין שגיאות בדף'] = not errs
    ui = await pg.evaluate(UI); await pg.close()
    return r, {**ui, 'errs': errs[:3], 'ids': len(ids), 'want': len(want)}


CASES = (('F1', 'יצירה שנכשלת', f1_create), ('F2', 'אחסון שנכשל באמצע רצף שמירות', f2_mid_sequence),
         ('F3', 'מחיקה שנכשלת (איש קשר)', f3_delete), ('F4', 'שני חלונות, שדות שונים', f4_two_windows_fields),
         ('F5', 'שני חלונות, אותו שדה, שמירה שנכשלת אחרי שינוי מהחלון השני', f5_two_windows_same_field),
         ('F6', 'טעינה איטית (המשימות אחרי 3 שניות)', f6_slow_load))


async def main(path):
    H = html(path); bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for key, name, fn in CASES:
            try:
                r, ui = await fn(b, H)
            except Exception as e:  # מקרה שקרס הוא כישלון, לא דילוג
                r, ui = {'המקרה רץ עד הסוף': False}, {'error': str(e)[:300]}
            fails = [k for k, v in r.items() if not v]
            bad += bool(fails)
            print(f'{"✓" if not fails else "✗"} {key} {name}: {len(r) - len(fails)} מתוך {len(r)}')
            for k in fails:
                print(f'    ✗ {k}')
            if fails and ui:
                print(f'    מה היה על המסך: {ui}')
        await b.close()
    print(f'סבילות לתקלה: {"עבר" if not bad else f"נכשל ב-{bad} מתוך {len(CASES)} מקרים"}')
    return bad


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(1 if asyncio.run(main(sys.argv[1])) else 0)
