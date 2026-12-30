"""גיבוי ושחזור – סבב שלם (OPENHANDS-QUEUE-007 פרוסה 10): מייצאים גיבוי, מוחקים משימה מהכלי,
מייבאים את אותו קובץ בחזרה, ובודקים שהמשימה חזרה כמו שהייתה.

הרצה: python3 tests/backup_roundtrip.py index.html   (קוד יציאה 1 אם נכשל)
       python3 tests/backup_roundtrip.py --selftest   # מוכיח שהבדיקה נופלת על כלי שבור
workflow משלו: .github/workflows/backup-roundtrip.yml.

למה זה לא כפול מ-T71 (tests/test.py): T71 בודק את חוקי השחזור על קובץ שנבנה ביד (מה נוסף, מה לא נדרס,
מספר תפוס). כאן נבדק הסבב שהמשתמש עושה בפועל – הקובץ יוצא מהכלי עצמו, המשימה נמחקת בכלי,
והקובץ הזה מוחזר בכלי. הבדיקה גם נועלת שהמחיקה באמת קרתה לפני השחזור, אחרת היא לא בודקת כלום.
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers as H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TID = 't1'  # משימה מנתוני הדמה


async def open_more(pg):
    """פותח את "⚙️ עוד" רק אם הוא סגור – הקליק על הכפתור כשהתפריט פתוח נופל על החלון שמעליו."""
    opened = await pg.evaluate("()=>{const p=document.getElementById('more-pop'); return !!p && !p.hidden}")
    if not opened:
        await pg.click('#more-btn')
        await pg.wait_for_timeout(250)


async def run(index_path):
    doc = H.html(index_path)
    res = {}
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg, errs = await H.page(b, doc, 1400)
        await pg.evaluate("()=>{window.__dlOn=1}")

        before = await pg.evaluate("()=>window.__all('tasks').length")
        await open_more(pg)
        await pg.click('#backup-btn')
        await pg.wait_for_timeout(600)
        bk = await pg.evaluate("()=>{const d=(window.__dl||[]).at(-1); return d?d.data:null}")
        res['הגיבוי נוצר (יש קובץ JSON)'] = bool(bk)
        data = json.loads(bk) if bk else {}
        orig = next((t for t in data.get('tasks', []) if t.get('id') == TID), None)
        res['בגיבוי יש את המשימה שנמחק אחר כך'] = orig is not None

        # מוחקים את המשימה בכלי: פותחים את הכרטיס, פורשים "פעולות", ולוחצים פח
        await H.tab(pg, 'כל הפתוחות')
        deleted = await pg.evaluate("""(id)=>{const li=document.getElementById('task-'+id);
          if(!li)return 'no-row'; li.querySelector('.ccat').click(); return 'opened'}""", TID)
        await pg.wait_for_timeout(400)
        deleted = await pg.evaluate("""()=>{const f=document.querySelector('#view .twin .foldbtn.fa');
          if(!f)return 'no-fold'; f.click(); return 'ok'}""")
        await pg.wait_for_timeout(400)
        if deleted == 'ok':
            deleted = await pg.evaluate("""()=>{const x=document.querySelector('#view .twin .acts .trash');
              if(!x)return 'no-trash'; x.click(); return 'ok'}""")
        await pg.wait_for_timeout(800)
        res['המחיקה רצה'] = deleted == 'ok'
        res['המשימה לא בנתונים אחרי המחיקה'] = await pg.evaluate(
            "(id)=>!window.__all('tasks').some(t=>t.id===id)", TID)
        res['המשימה לא במסך אחרי המחיקה'] = not await pg.evaluate(
            "(t)=>document.body.innerText.includes(t)", (orig or {}).get('text', '\u0000'))

        # משחזרים את אותו קובץ (שדה הקובץ של השחזור יושב בתפריט "⚙️ עוד")
        await pg.set_input_files('#restore-in', files=[{
            'name': 'roundtrip.json', 'mimeType': 'application/json',
            'buffer': bk.encode() if bk else b'{}'}])
        await pg.wait_for_timeout(500)
        body = await pg.inner_text('#restbody') if await pg.evaluate("()=>!!document.getElementById('restbody')") else ''
        res['חלון השחזור מזהה משימה אחת להוספה'] = 'יתווספו 1 משימות' in body
        go = await pg.evaluate("()=>{const b=document.getElementById('rest-go'); return !!b && !b.hidden && !b.disabled}")
        res['אפשר לאשר את השחזור'] = go
        if go:
            await pg.click('#rest-go')
            await pg.wait_for_timeout(900)
        else:
            await pg.evaluate("()=>{const b=document.getElementById('rest-no'); if(b&&!b.hidden)b.click()}")
            await pg.wait_for_timeout(400)
        await pg.evaluate("""()=>{const w=document.getElementById('restwin'); if(w&&!w.hidden){const x=document.getElementById('restwin-x'); if(x)x.click()}}""")
        await pg.wait_for_timeout(300)

        rows = await pg.evaluate("(id)=>window.__all('tasks').filter(t=>t.id===id).map(t=>[t.id,t.num,t.text])", TID)
        res['המשימה חזרה בדיוק פעם אחת'] = len(rows) == 1
        res['המשימה חזרה עם אותו מספר ואותו טקסט'] = bool(orig) and rows == [[TID, orig.get('num'), orig.get('text')]]
        res['סך המשימות חזר למספר שהיה לפני המחיקה'] = await pg.evaluate(
            "()=>window.__all('tasks').length") == before
        await H.tab(pg, 'כל הפתוחות')
        res['המשימה מוצגת שוב בכלי'] = await pg.evaluate(
            "(t)=>document.body.innerText.includes(t)", (orig or {}).get('text', '\u0000'))
        res['אין שגיאת קוד במסך'] = not errs
        if errs:
            res['פירוט שגיאות'] = '; '.join(errs[:3])
        await pg.close()
        await b.close()
    return res


MUTATIONS = (
    ('מחיקה שלא מוחקת (הבדיקה הייתה עוברת בלי לבדוק כלום)',
     "async function remove(coll,id,msg){",
     "async function remove(coll,id,msg){ return;"),
    ('שחזור שמדלג על משימות (רק אנשי קשר)',
     "for(const coll of ['contacts','tasks']) for(const it of P.add[coll]){",
     "for(const coll of ['contacts']) for(const it of P.add[coll]){"),
)


def report(results):
    bad = 0
    for name, value in results.items():
        ok = value is True
        bad += 0 if ok else 1
        print(f"{'✓' if ok else '✗'} {name}" + ('' if ok else f' — {value}'))
    print(f'גיבוי ושחזור: {"עבר" if not bad else f"נכשל ב-{bad}"}')
    return 0 if bad == 0 else 1


def selftest():
    src = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    path = os.path.join(ROOT, 'tests', '.backup-selftest.html')
    bad = 0
    for name, old, new in MUTATIONS:
        if old not in src:
            print(f'✗ נקודת המוטציה לא נמצאה: {name}')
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
        else:
            print(f'✗ {name}: הכלי השבור עבר — הבדיקה לא תופסת את המצב הזה')
            bad += 1
    if bad:
        return 1
    print(f'✓ הבדיקה העצמית: {len(MUTATIONS)} מוטציות, כל אחת מפילה את הבדיקה')
    return 0


def main(argv):
    if '--selftest' in argv:
        return selftest()
    idx = argv[0] if argv and not argv[0].startswith('-') else os.path.join(ROOT, 'index.html')
    return report(asyncio.run(run(idx)))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
