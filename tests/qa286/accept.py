# בדיקת קבלה עצמאית לגרסה 286 (PR #45). רק נתוני הדגמה (tests/stub.js). לא נוגע בכלי החי.
# python3 tests/qa286/accept.py <before.html> <after.html> <out-dir>
# כל תרחיש רץ על שתי הגרסאות (285 לפני, 286 אחרי) ובשני רוחבים (390, 1280), כמו משתמש: מקלידים במקלדת,
# לוחצים במקום ריק בחלון כדי שהסמן ייצא מהשדה, ואז מגיע עדכון ברקע (כמו מהמייל).
import asyncio, json, os, sys
from playwright.async_api import async_playwright
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB = open(os.path.join(D, 'stub.js'), encoding='utf-8').read()
def html(p): return open(p, encoding='utf-8').read().replace('<script id="src0-s">', '<script>' + STUB + '</script><script id="src0-s">', 1)
BEFORE, AFTER, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
R = []  # [גרסה, רוחב, תרחיש, בדיקה, עבר, פרט]
def rec(v, w, sc, name, ok, det=''): R.append([v, w, sc, name, bool(ok), str(det)[:200]])

# נקודה בלי שדה/כפתור בתוך התיבה – לחיצה שם מוציאה את הסמן מהשדה, כמו משתמש שלוחץ במקום ריק
FREE = """(sel)=>{const box=document.querySelector(sel); if(!box) return null; const r=box.getBoundingClientRect();
 const bad=e=>!e||!!e.closest('input,textarea,select,button,a,label,[contenteditable],[role=button],[tabindex],summary,.fdd-btn');
 for(let y=r.top+6;y<Math.min(r.bottom,innerHeight)-4;y+=12) for(let x=r.left+6;x<r.right-4;x+=14){const e=document.elementFromPoint(x,y); if(e&&box.contains(e)&&!bad(e)) return [x,y]} return null}"""
ACT = "()=>{const a=document.activeElement;return a?(a.id||a.tagName):null}"
VAL = "(s)=>{const e=document.querySelector(s);return e?e.value:null}"

async def focus_out(pg, sel):
    pt = await pg.evaluate(FREE, sel)
    how = 'לחיצה במקום ריק'
    if pt: await pg.mouse.click(pt[0], pt[1]); await pg.wait_for_timeout(200)
    a = await pg.evaluate(ACT)
    if a and a not in ('BODY', 'HTML') and (await pg.evaluate("()=>{const a=document.activeElement;return !!(a&&a.matches&&a.matches('input,textarea,select'))}")):
        await pg.evaluate("()=>document.activeElement.blur()"); how = 'blur (לא נמצא מקום ריק)'
    return how, await pg.evaluate(ACT)

async def newpage(b, H, w):
    pg = await b.new_page(viewport={'width': w, 'height': 900 if w > 500 else 844})
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)  # טעינות חיצוניות חסומות בכוונה בבדיקה
    await pg.route('**/*', lambda r: r.fulfill(body=H, content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
    await pg.goto('https://t.test/app'); await pg.wait_for_timeout(700)
    return pg, errs

async def tab(pg, name):
    await pg.evaluate("()=>{for(const s of ['#view .csplit.open .cpane>.xclose','#view .twin.tpeek .tw-x']){const x=document.querySelector(s);if(x)x.click()}}")
    await pg.click(f'#tabs button:has-text("{name}")'); await pg.wait_for_timeout(350)

async def has(pg, s): return await pg.locator(s).count() > 0
async def shot(pg, v, w, name):
    try: await pg.screenshot(path=os.path.join(OUT, f'{v}-{w}-{name}.png'))
    except Exception as e: rec(v, w, 'צילום', name, False, e)
GET = "([c,i,k])=>(window.__get(c,i)||{})[k]"

async def open_task(pg, tid='t1'):
    await tab(pg, 'כל הפתוחות')
    await pg.locator(f'#view #task-{tid} .bopen').first.click(); await pg.wait_for_timeout(600)

async def type_into(pg, sel, txt, clear=True):
    await pg.click(sel)
    if clear: await pg.keyboard.press('Control+A'); await pg.keyboard.press('Delete')
    await pg.keyboard.type(txt, delay=5)

async def close_editor(pg):
    for s in ('.twin .ebar .btn.ghost', '#edit-close'):
        if await has(pg, s):
            await pg.locator(s).first.click(); await pg.wait_for_timeout(400); break
    # אם נשאלה שאלה "לצאת בלי לשמור?" – עונים כן
    for s in ('.xask .btn.danger', '.xask button:has-text("בלי")', '.xask button:has-text("כן")'):
        if await has(pg, s): await pg.locator(s).first.click(); await pg.wait_for_timeout(300); break

async def run(b, v, H, w):
    S = 'א. עריכת משימה, טקסט לא שמור, עדכון ברקע בשדה אחר'
    pg, errs = await newpage(b, H, w)
    await open_task(pg)
    ok = await has(pg, '#edit-text'); rec(v, w, S, 'חלון העריכה נפתח', ok)
    if ok:
        await type_into(pg, '#edit-text', 'נושא שהקלדתי ולא שמרתי')
        await type_into(pg, '#edit-details', 'פרטים שהקלדתי ולא שמרתי')
        how, act = await focus_out(pg, '.twin .twin-box, .editor')
        rec(v, w, S, 'הסמן יצא מהשדה', act in ('BODY', 'HTML') or how.startswith('blur'), f'{how}; פוקוס: {act}')
        await shot(pg, v, w, 'task-1-typed')
        await pg.evaluate("()=>{window.__remote('tasks','t1',{notes:'21/12 מהמייל: התקבלה תשובה מהבנק\\n'+(window.__get('tasks','t1').notes||'')}); window.__remote('tasks','t5',{details:'עדכון ברקע למשימה אחרת'}); window.__remote('contacts','c1',{role:'עדכון ברקע'})}")
        await pg.wait_for_timeout(700)
        st = await pg.evaluate("()=>({open:!!document.getElementById('edit-text'),t:(document.getElementById('edit-text')||{}).value,d:(document.getElementById('edit-details')||{}).value})")
        rec(v, w, S, 'החלון עדיין פתוח אחרי העדכון', st['open'])
        rec(v, w, S, 'הנושא שהוקלד נשאר', st['t'] == 'נושא שהקלדתי ולא שמרתי', st['t'])
        rec(v, w, S, 'הפרטים שהוקלדו נשארו', st['d'] == 'פרטים שהקלדתי ולא שמרתי', st['d'])
        await shot(pg, v, w, 'task-2-after-update')
        S2 = 'ב. "שמור" אחרי העדכון ברקע'
        if st['open'] and await has(pg, '.twin .ebar .btn.primary'):
            await pg.locator('.twin .ebar .btn.primary').first.click(); await pg.wait_for_timeout(700)
            rec(v, w, S2, 'הנושא שהוקלד נשמר', await pg.evaluate(GET, ['tasks', 't1', 'text']) == 'נושא שהקלדתי ולא שמרתי', await pg.evaluate(GET, ['tasks', 't1', 'text']))
            rec(v, w, S2, 'הפרטים שהוקלדו נשמרו', await pg.evaluate(GET, ['tasks', 't1', 'details']) == 'פרטים שהקלדתי ולא שמרתי')
            rec(v, w, S2, 'העדכון מהמייל לא נדרס', 'התקבלה תשובה מהבנק' in (await pg.evaluate(GET, ['tasks', 't1', 'notes']) or ''))
            await shot(pg, v, w, 'task-3-saved')
        else:
            rec(v, w, S2, 'אפשר ללחוץ "שמור"', False, 'החלון נסגר או שהטקסט אבד')
    await pg.close()

    S = 'ג. אותו שדה השתנה גם ברקע'
    pg, e2 = await newpage(b, H, w); errs += e2
    await open_task(pg)
    if await has(pg, '#edit-text'):
        await type_into(pg, '#edit-text', 'הנושא שלי')
        await focus_out(pg, '.twin .twin-box, .editor')
        n0 = await pg.evaluate("()=>(window.__w||[]).length")
        await pg.evaluate("()=>window.__remote('tasks','t1',{text:'נושא שהגיע מהמייל'})"); await pg.wait_for_timeout(700)
        kept = await pg.evaluate(VAL, '#edit-text')
        rec(v, w, S, 'מה שהוקלד עדיין בחלון', kept == 'הנושא שלי', kept)
        rec(v, w, S, 'שום דבר לא נשמר בלי לחיצה', await pg.evaluate("()=>(window.__w||[]).length") == n0)
        await shot(pg, v, w, 'task-4-same-field')
        if await has(pg, '.twin .ebar .btn.primary'):
            await pg.locator('.twin .ebar .btn.primary').first.click(); await pg.wait_for_timeout(700)
        msg = await pg.evaluate("()=>[...document.querySelectorAll('.banner,[role=alert],#toast')].filter(e=>!e.hidden&&e.offsetParent!==null).map(e=>e.textContent.trim()).join(' | ')")
        rec(v, w, S, 'אחרי "שמור" – מופיעה הודעה', bool(msg), msg)
        VIS = """()=>{const L=[...document.querySelectorAll('.banner,[role=alert],#toast')].filter(e=>!e.hidden&&e.offsetParent!==null&&e.textContent.trim());
          return L.map(e=>{const r=e.getBoundingClientRect(); const cx=r.left+r.width/2, cy=r.top+Math.min(r.height/2,10);
            const inView=r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth; const top=inView?document.elementFromPoint(cx,cy):null;
            return {cls:e.className,id:e.id,top:Math.round(r.top),h:Math.round(r.height),inView,covered:inView?!(top&&(e===top||e.contains(top))):null,by:top&&top!==e&&!e.contains(top)?(top.className||top.tagName):''}})}"""
        vis = await pg.evaluate(VIS)
        seen = any(x['inView'] and not x['covered'] for x in vis)
        rec(v, w, S, 'אחרי "שמור" – ההודעה נראית על המסך (לא מוסתרת מאחורי החלון ולא מחוץ למסך)', seen, json.dumps(vis, ensure_ascii=False))
        rec(v, w, S, 'אחרי "שמור" – הנושא מהמייל לא נדרס בשקט', await pg.evaluate(GET, ['tasks', 't1', 'text']) == 'נושא שהגיע מהמייל' or bool(msg), await pg.evaluate(GET, ['tasks', 't1', 'text']))
        await shot(pg, v, w, 'task-5-same-field-save')
    else: rec(v, w, S, 'חלון העריכה נפתח', False)
    await pg.close()

    S = 'ד. עריכת איש קשר, טקסט לא שמור, עדכון ברקע'
    pg, e2 = await newpage(b, H, w); errs += e2
    await tab(pg, 'אנשי קשר')
    await pg.evaluate("()=>{const r=document.getElementById('crow-c2');if(r)r.click()}"); await pg.wait_for_timeout(300)
    if await has(pg, '#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
    if await has(pg, '#view #ccard-c2 .edbtn'): await pg.click('#view #ccard-c2 .edbtn'); await pg.wait_for_timeout(400)
    ok = await has(pg, '.cform #c-name'); rec(v, w, S, 'טופס איש הקשר נפתח', ok)
    if ok:
        await type_into(pg, '.cform #c-name', 'משה כהן-לוי')
        await type_into(pg, '.cform #c-phone', '0000009')  # הקידומת 050 נבחרת בשדה נפרד
        how, act = await focus_out(pg, '.cform')
        rec(v, w, S, 'הסמן יצא מהשדה', act in ('BODY', 'HTML') or how.startswith('blur'), f'{how}; פוקוס: {act}')
        await shot(pg, v, w, 'contact-1-typed')
        await pg.evaluate("()=>{window.__remote('contacts','c2',{role:'תפקיד שהגיע מהמייל'}); window.__remote('tasks','t1',{details:'עדכון ברקע'})}"); await pg.wait_for_timeout(700)
        st = await pg.evaluate("()=>({open:!!document.querySelector('.cform #c-name'),n:(document.querySelector('.cform #c-name')||{}).value,p:(document.querySelector('.cform #c-phone')||{}).value})")
        rec(v, w, S, 'הטופס עדיין פתוח', st['open'])
        rec(v, w, S, 'השם שהוקלד נשאר', st['n'] == 'משה כהן-לוי', st['n'])
        rec(v, w, S, 'הטלפון שהוקלד נשאר', st['p'] == '0000009', st['p'])
        await shot(pg, v, w, 'contact-2-after-update')
        if st['open'] and await has(pg, '.cform .cf-save'):
            await pg.locator('.cform .cf-save').first.click(); await pg.wait_for_timeout(700)
            c = await pg.evaluate("()=>window.__get('contacts','c2')")
            rec(v, w, 'ה. "שמור" באיש קשר אחרי העדכון', 'השם והטלפון נשמרו', c.get('name') == 'משה כהן-לוי' and c.get('phone') in ('050-0000009','0500000009'), f"{c.get('name')} / {c.get('phone')}")
            rec(v, w, 'ה. "שמור" באיש קשר אחרי העדכון', 'התפקיד מהמייל לא נדרס', c.get('role') == 'תפקיד שהגיע מהמייל', c.get('role'))
            await shot(pg, v, w, 'contact-3-saved')
    await pg.close()

    S = 'ו. איש קשר חדש, טקסט לא שמור, עדכון ברקע'
    pg, e2 = await newpage(b, H, w); errs += e2
    await tab(pg, 'אנשי קשר')
    await pg.evaluate("()=>{const x=document.querySelector('#view .csplit.open .cpane>.xclose');if(x)x.click()}")
    if await has(pg, '.cbar .btn.primary'): await pg.click('.cbar .btn.primary'); await pg.wait_for_timeout(400)
    if await has(pg, '.cform #c-name'):
        await type_into(pg, '.cform #c-name', 'איש קשר חדש לבדיקה')
        await focus_out(pg, '.cform')
        await pg.evaluate("()=>window.__remote('contacts','c1',{role:'עוד עדכון ברקע'})"); await pg.wait_for_timeout(700)
        n = await pg.evaluate(VAL, '.cform #c-name')
        rec(v, w, S, 'השם שהוקלד נשאר', n == 'איש קשר חדש לבדיקה', n)
        await shot(pg, v, w, 'contact-new-after-update')
    else: rec(v, w, S, 'הטופס נפתח', False)
    await pg.close()

    S = 'ז. שמירה רגילה (בלי עדכון ברקע)'
    pg, e2 = await newpage(b, H, w); errs += e2
    await open_task(pg, 't2')
    if await has(pg, '#edit-text'):
        await type_into(pg, '#edit-text', 'נושא חדש בשמירה רגילה')
        await pg.locator('.twin .ebar .btn.primary').first.click(); await pg.wait_for_timeout(700)
        rec(v, w, S, 'משימה: הנושא נשמר', await pg.evaluate(GET, ['tasks', 't2', 'text']) == 'נושא חדש בשמירה רגילה')
        rec(v, w, S, 'משימה: החלון נסגר אחרי שמירה', not await has(pg, '#edit-text'))
        await tab(pg, 'כל הפתוחות')
        rec(v, w, S, 'משימה: הנושא החדש מופיע ברשימה', await pg.locator('#view #task-t2').first.inner_text() if await has(pg, '#view #task-t2') else '', '')
        R[-1][4] = 'נושא חדש בשמירה רגילה' in (await pg.locator('#view #task-t2').first.inner_text() if await has(pg, '#view #task-t2') else '')
    # חלון פתוח בלי שינוי: העדכון מהרקע לא הולך לאיבוד
    await open_task(pg, 't3')
    if await has(pg, '#edit-text'):
        await focus_out(pg, '.twin .twin-box, .editor')
        await pg.evaluate("()=>window.__remote('tasks','t3',{text:'נושא שהשתנה ברקע כשהחלון פתוח בלי שינוי'})"); await pg.wait_for_timeout(700)
        inwin = await pg.evaluate(VAL, '#edit-text')
        rec(v, w, S, 'חלון בלי שינוי: העדכון מהרקע מוצג בחלון', inwin == 'נושא שהשתנה ברקע כשהחלון פתוח בלי שינוי', inwin)
        await close_editor(pg); await tab(pg, 'כל הפתוחות')
        txt = await pg.locator('#view #task-t3').first.inner_text() if await has(pg, '#view #task-t3') else ''
        rec(v, w, S, 'חלון בלי שינוי: אחרי סגירה העדכון מהרקע מופיע ברשימה', 'נושא שהשתנה ברקע' in txt)
    await tab(pg, 'אנשי קשר')
    await pg.evaluate("()=>{const r=document.getElementById('crow-c3');if(r)r.click()}"); await pg.wait_for_timeout(300)
    if await has(pg, '#view #ccard-c3 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c3 .foldbtn.fa'); await pg.wait_for_timeout(250)
    if await has(pg, '#view #ccard-c3 .edbtn'): await pg.click('#view #ccard-c3 .edbtn'); await pg.wait_for_timeout(400)
    if await has(pg, '.cform #c-phone'):
        await type_into(pg, '.cform #c-phone', '0000099')
        await pg.locator('.cform .cf-save').first.click(); await pg.wait_for_timeout(700)
        rec(v, w, S, 'איש קשר: הטלפון נשמר', await pg.evaluate(GET, ['contacts', 'c3', 'phone']) in ('02-0000099','020000099'), await pg.evaluate(GET, ['contacts', 'c3', 'phone']))
    else: rec(v, w, S, 'איש קשר: הטופס נפתח', False)
    await pg.close()

    S = 'ח. המסכים הראשיים ומספר הגרסה'
    pg, e2 = await newpage(b, H, w); errs += e2
    for name in ('מה מחכה לך', 'להיום', 'למיון', 'כל הפתוחות', 'הסתיימו', 'אנשי קשר'):
        n0 = len(e2)
        try:
            await tab(pg, name)
            ln = len((await pg.evaluate("()=>[...document.querySelectorAll('#brief,#view')].map(e=>e.innerText).join('')")).strip())
            rec(v, w, S, f'המסך "{name}" נפתח ויש בו תוכן', ln > 20 and len(e2) == n0, f'{ln} תווים' + ('; ' + '; '.join(e2[n0:]) if len(e2) > n0 else ''))
            await shot(pg, v, w, 'screen-' + {'מה מחכה לך': 'home', 'להיום': 'today', 'למיון': 'inbox', 'כל הפתוחות': 'all', 'הסתיימו': 'done', 'אנשי קשר': 'contacts'}[name])
        except Exception as ex: rec(v, w, S, f'המסך "{name}" נפתח', False, ex)
    ver = 286 if v.startswith('286') else 285
    banner = await pg.evaluate("()=>{const e=document.getElementById('chg-banner');return e&&!e.hidden?e.textContent.trim():''}")
    rec(v, w, S, 'הפס בראש המסך מציג את מספר הגרסה', ('בגרסה ' + str(ver)) in banner, banner[:120])
    await pg.evaluate("()=>{const e=document.getElementById('chg-banner'); if(e) e.scrollIntoView()}"); await shot(pg, v, w, 'version-banner')
    await pg.close()
    rec(v, w, 'ט. שגיאות בדף', 'אין שגיאות בכל ההרצה', not errs, '; '.join(errs)[:200])

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for v, f in (('285-לפני', BEFORE), ('286-אחרי', AFTER)):
            H = html(f)
            for w in (390, 1280):
                try: await run(b, v, H, w)
                except Exception as ex: rec(v, w, 'הרצה', 'ההרצה הושלמה', False, ex)
        await b.close()
    json.dump(R, open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, 'results.md'), 'w', encoding='utf-8') as f:
        f.write('| גרסה | רוחב | תרחיש | בדיקה | תוצאה | פרט |\n|---|---|---|---|---|---|\n')
        for r in R: f.write(f'| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {"✓" if r[4] else "✗"} | {r[5].replace("|", "/")} |\n')
    print(open(os.path.join(OUT, 'results.md'), encoding='utf-8').read())
    gh = os.environ.get('GITHUB_STEP_SUMMARY')
    if gh: open(gh, 'a', encoding='utf-8').write(open(os.path.join(OUT, 'results.md'), encoding='utf-8').read())
asyncio.run(main())
