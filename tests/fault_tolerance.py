"""סבילות לתקלה (FAULT-TOL-001; TEST-PLAN, אמינות › סבילות לתקלה: "חסר: אחסון מדומה שנכשל באמצע, ושני חלונות על אותם נתונים").

הרצה: python tests/fault_tolerance.py index.html   (קוד יציאה 1 אם מקרה אחד נכשל)
workflow משלו: .github/workflows/fault-tolerance.yml.

רק בדיקה. לא משנה את הכלי, לא נוגע ברכיב מוגן ולא משנה את tests/stub.js: משתמשת בווים שכבר קיימים בו
(__failSet, __failUpd, __failDel ו-__remote, שמדמה עדכון שהאחסון דוחף מחלון אחר) ובפונקציות של הכלי עצמו
(save, remove, ושורת היצירה) – אותן פונקציות שהכפתורים קוראים להן.

עבר כש (TEST-PLAN): "כשל מוצג מיד, בלי שהמסך מראה 'נשמר'; אין אובדן ואין כפילות".
F1  יצירה שנכשלת: הודעת כשל, המשימה לא במסך ולא באחסון, ואין הודעת הצלחה שנשארת על המסך. ניסיון חוזר יוצר בדיוק אחת.
F2  אחסון שנכשל באמצע רצף שמירות: השמירה הראשונה נשארת, השנייה חוזרת אחורה, והמסך שווה לאחסון.
F3  מחיקה שנכשלת: המשימה חוזרת למסך פעם אחת, נשארת באחסון, והודעת כשל.
F4  שני חלונות על אותה משימה, כל אחד משנה שדה אחר: אחרי העדכונים בין החלונות לשניהם יש את שני השינויים. אין אובדן ואין כפילות.
F5  שני חלונות, אותו שדה: השמירה של חלון ב נכשלת אחרי שהגיע השינוי של חלון א. החזרה אחורה לא מוחקת את השינוי של א.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import html, page  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

UI = """()=>{const b=document.getElementById('banner'), t=document.getElementById('toast'), m=document.getElementById('toast-msg');
  return {banner:b&&!b.hidden?b.textContent:'', toast:t&&!t.hidden&&m?m.textContent:''}}"""
OK_WORDS = ('נשמר', 'נשמרה', 'נוצרה', 'נמחקה')  # הודעות הצלחה של הכלי


def success_shown(ui):
    """הודעת הצלחה גלויה על המסך: בטוסט, או בפס, בלי "לא" לפני המילה"""
    for s in (ui['toast'], ui['banner']):
        if any(w in s for w in OK_WORDS) and 'לא נשמר' not in s and 'לא נוצר' not in s and 'לא נמחק' not in s:
            return s
    return ''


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
    r['המשימה לא במצב המסך'] = await pg.evaluate("(v)=>!tasks.some(t=>t.text===v)", v)
    r['המשימה לא מוצגת'] = await pg.evaluate("(v)=>!document.getElementById('view').textContent.includes(v)", v)
    r['מספר המשימות באחסון לא השתנה'] = await pg.evaluate("()=>window.__all('tasks').length") == n0
    # ניסיון חוזר אחרי שהתקלה עברה: בדיוק משימה אחת, בלי כפילות
    await pg.evaluate("()=>{window.__failSet=null; const b=document.getElementById('banner'); b.hidden=true}")
    await pg.fill('#capture', v); await pg.evaluate("()=>document.getElementById('capture-form').requestSubmit()")
    await pg.wait_for_timeout(1200)
    r['ניסיון חוזר: בדיוק משימה אחת באחסון'] = await pg.evaluate("(v)=>window.__all('tasks').filter(t=>t.text===v).length===1", v)
    r['ניסיון חוזר: בדיוק משימה אחת במסך'] = await pg.evaluate("(v)=>tasks.filter(t=>t.text===v).length===1", v)
    r['בלי שגיאות בדף'] = not errs
    await pg.close(); return r, ui


async def f2_mid_sequence(b, H):
    r = {}; pg, errs = await page(b, H)
    t0 = await pg.evaluate("()=>window.__get('tasks','t0')")
    # האחסון עובד בשמירה הראשונה ונכשל מהשנייה והלאה
    await pg.evaluate("()=>{window.__k=0; window.__failUpd=(n,id)=>n==='tasks'&&id==='t0'&&(++window.__k)>=2}")
    await pg.evaluate("async()=>{await save('tasks','t0',{notes:'שינוי ראשון שנשמר'}); await save('tasks','t0',{text:'שינוי שני שנכשל'})}")
    await pg.wait_for_timeout(500)
    st = await pg.evaluate("()=>window.__get('tasks','t0')")
    sc = await pg.evaluate("()=>{const t=tasks.find(x=>x.id==='t0'); return {text:t.text, notes:t.notes}}")
    ui = await pg.evaluate(UI)
    r['השמירה הראשונה נשארה באחסון'] = st['notes'] == 'שינוי ראשון שנשמר'
    r['השמירה השנייה לא באחסון'] = st['text'] == t0['text']
    r['המסך חזר אחורה רק בשדה שנכשל'] = sc == {'text': t0['text'], 'notes': 'שינוי ראשון שנשמר'}
    r['המסך שווה לאחסון'] = sc == {'text': st['text'], 'notes': st['notes']}
    r['הטקסט שנכשל לא מוצג'] = await pg.evaluate("()=>!document.getElementById('view').textContent.includes('שינוי שני שנכשל')")
    r['הודעת כשל גלויה'] = 'לא נשמר' in ui['banner']
    r['אין הודעת הצלחה'] = not success_shown(ui)
    r['שתי שמירות נוסו (התקלה באמת הייתה באמצע)'] = await pg.evaluate("()=>window.__k") == 2
    r['בלי שגיאות בדף'] = not errs
    await pg.close(); return r, ui


async def f3_delete(b, H):
    r = {}; pg, errs = await page(b, H)
    await pg.evaluate("()=>{window.__failDel=(n,id)=>n==='tasks'&&id==='t1'}")
    await pg.evaluate("async()=>{await remove('tasks','t1','המשימה נמחקה')}")
    await pg.wait_for_timeout(500)
    ui = await pg.evaluate(UI)
    r['המשימה חזרה למסך פעם אחת'] = await pg.evaluate("()=>tasks.filter(t=>t.id==='t1').length===1")
    r['המשימה נשארה באחסון'] = await pg.evaluate("()=>!!window.__get('tasks','t1')")
    r['הודעת כשל גלויה'] = 'לא נשמרה' in ui['banner']
    r['אין הודעת הצלחה ("נמחקה")'] = not success_shown(ui)
    r['בלי שגיאות בדף'] = not errs
    await pg.close(); return r, ui


async def two(b, H):
    a, ea = await page(b, H); c, ec = await page(b, H, w=390)
    return (a, ea), (c, ec)


async def f4_two_windows_fields(b, H):
    r = {}; (A, ea), (B, eb) = await two(b, H)
    # חלון א משנה את ההערות; האחסון דוחף את השינוי לחלון ב. חלון ב משנה את התאריך; האחסון דוחף לחלון א
    await A.evaluate("async()=>{await save('tasks','t2',{notes:'הערה מחלון א'})}")
    await B.evaluate("()=>window.__remote('tasks','t2',{notes:'הערה מחלון א'})"); await B.wait_for_timeout(200)
    await B.evaluate("async()=>{await save('tasks','t2',{due:'2027-01-15'})}")
    await A.evaluate("()=>window.__remote('tasks','t2',{due:'2027-01-15'})"); await A.wait_for_timeout(200)
    want = {'notes': 'הערה מחלון א', 'due': '2027-01-15'}
    for name, pg in (('א', A), ('ב', B)):
        sc = await pg.evaluate("()=>{const t=tasks.find(x=>x.id==='t2'); return {notes:t.notes, due:t.due}}")
        st = await pg.evaluate("()=>{const t=window.__get('tasks','t2'); return {notes:t.notes, due:t.due}}")
        r[f'חלון {name}: שני השינויים במסך'] = sc == want
        r[f'חלון {name}: שני השינויים באחסון'] = st == want
        r[f'חלון {name}: המשימה פעם אחת'] = await pg.evaluate("()=>tasks.filter(t=>t.id==='t2').length===1")
        ui = await pg.evaluate(UI)
        r[f'חלון {name}: אין הודעת כשל'] = not ui['banner']
    r['בלי שגיאות בדף'] = not ea and not eb
    await A.close(); await B.close(); return r, None


async def f5_two_windows_same_field(b, H):
    r = {}; (A, ea), (B, eb) = await two(b, H)
    t3 = await A.evaluate("()=>window.__get('tasks','t3')")
    await A.evaluate("async()=>{await save('tasks','t3',{text:'שם מחלון א'})}")
    # חלון ב משנה את אותו שדה. בזמן שהשמירה שלו בדרך, מגיע השינוי של חלון א, ואז השמירה של ב נכשלת
    await B.evaluate("""()=>{window.__failUpd=(n,id,d)=>{if(n==='tasks'&&id==='t3'&&d&&'text' in d){window.__remote('tasks','t3',{text:'שם מחלון א'}); return true} return false}}""")
    await B.evaluate("async()=>{await save('tasks','t3',{text:'שם מחלון ב'})}"); await B.wait_for_timeout(300)
    ui = await B.evaluate(UI)
    sb = await B.evaluate("()=>tasks.find(x=>x.id==='t3').text")
    r['חלון ב: המסך מראה את השינוי של חלון א'] = sb == 'שם מחלון א'
    r['חלון ב: לא חזר לשם הישן'] = sb != t3['text']
    r['חלון ב: השינוי שנכשל לא מוצג'] = await B.evaluate("()=>!document.getElementById('view').textContent.includes('שם מחלון ב')")
    r['חלון ב: הודעת כשל גלויה'] = 'לא נשמר' in ui['banner']
    r['חלון א: השינוי שלו נשאר באחסון'] = (await A.evaluate("()=>window.__get('tasks','t3').text")) == 'שם מחלון א'
    r['בלי שגיאות בדף'] = not ea and not eb
    await A.close(); await B.close(); return r, ui


CASES = (('F1', 'יצירה שנכשלת', f1_create), ('F2', 'אחסון שנכשל באמצע רצף שמירות', f2_mid_sequence),
         ('F3', 'מחיקה שנכשלת', f3_delete), ('F4', 'שני חלונות, שדות שונים', f4_two_windows_fields),
         ('F5', 'שני חלונות, אותו שדה, שמירה שנכשלת אחרי שינוי מהחלון השני', f5_two_windows_same_field))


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
