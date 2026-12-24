# מעבר כמו משתמש (בודק שימושיות, ענף בדיקה בלבד, לא למיזוג). נתוני דמה בלבד (tests/stub.js).
# שימוש: python -I walk.py <stub.js> <תיקיית פלט> name=<index.html> [name=<index.html> ...]
# לכל גרסה, ב-390 וב-1280: צילום אחרי כל צעד, שגיאות בדף, גלילה הצידה, ורשימת צעדים שלא הצליחו.
import asyncio, json, os, sys, zlib, struct
from playwright.async_api import async_playwright

STUB = open(sys.argv[1], encoding='utf-8').read()
OUT = sys.argv[2]
VERS = [a.split('=', 1) for a in sys.argv[3:]]
CHG_OFF = "(()=>{const g=Storage.prototype.getItem;Storage.prototype.getItem=function(k){return String(k).startsWith('chg-off-')?'1':g.call(this,k)}})()"
ERRS = 'window.__errs=[];addEventListener("error",e=>__errs.push(String(e.message||e.type)));addEventListener("unhandledrejection",e=>__errs.push(String(e.reason&&e.reason.message||e.reason)));window.confirm=()=>true;'
MCP = "window.__mcp={callTool:async(s,t,a)=>{(window.__calls=window.__calls||[]).push([s,t,a]); await new Promise(r=>setTimeout(r,1500)); return a&&a.base64Content?{content:[{type:'text',text:JSON.stringify({id:'drvS'})}]}:{}}};window.__bk=new Date(Date.now()-3*864e5).toISOString();"


def png(w, h):
    raw = b''.join(b'\x00' + os.urandom(w * 3) for _ in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 1)) + ch(b'IEND', b'')


BIG = png(1200, 1000)
OVER = """()=>{const W=innerWidth,o=[];const s=document.scrollingElement.scrollWidth;if(s>W+1)o.push('גלילה הצידה: '+s+'>'+W);
 for(const e of document.querySelectorAll('button,input,select,textarea,a')){const r=e.getBoundingClientRect();if(r.width<2||r.height<2)continue;const c=getComputedStyle(e);if(c.visibility==='hidden')continue;
  if(r.right>W+2||r.left<-2)o.push('מחוץ למסך: '+(e.getAttribute('aria-label')||e.title||e.textContent||e.id||e.className).toString().trim().slice(0,40))}
 return [...new Set(o)].slice(0,12)}"""


async def run(b, name, path, w, dark, script, extra=''):
    H = open(path, encoding='utf-8').read().replace('<script id="src0-s">', '<script>window.__heavy=1;' + extra + '</script><script>' + STUB + '</script><script id="src0-s">', 1)
    pg = await b.new_page(viewport={'width': w, 'height': 844 if w < 600 else 800}, is_mobile=w < 600, has_touch=w < 1024, color_scheme='dark' if dark else 'light')
    await pg.clock.set_fixed_time('2026-12-08T10:00:00+02:00')
    await pg.add_init_script(CHG_OFF); await pg.add_init_script(ERRS)
    if extra: await pg.add_init_script(extra)

    async def rt(q):
        u = q.request.url
        if u.startswith('https://t.test/app'): await q.fulfill(body=H, content_type='text/html')
        elif '/_blob/' in u: await q.fulfill(body=BIG, content_type='image/png')
        elif u.startswith('https://fonts.googleapis.com/') or u.startswith('https://fonts.gstatic.com/'): await q.continue_()
        else: await q.abort()
    pg._freq = []
    pg.on('response', lambda r: pg._freq.append([r.url[:70], r.status]) if 'fonts.g' in r.url else None)
    pg.on('requestfailed', lambda r: pg._freq.append([r.url[:70], 'failed:' + str(r.failure)]) if 'fonts.g' in r.url else None)
    await pg.route('**/*', rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(2500)
    log = []
    tag = f'{name}-{w}{"-dark" if dark else ""}'
    os.makedirs(os.path.join(OUT, tag), exist_ok=True)
    n = [0]

    async def shot(label, full=False):
        n[0] += 1
        f = f'{n[0]:02d}-{label}.png'
        await pg.screenshot(path=os.path.join(OUT, tag, f), full_page=full)
        e = await pg.evaluate('()=>{const a=window.__errs.slice();window.__errs.length=0;return a}')
        o = await pg.evaluate(OVER)
        log.append({'step': f, 'errors': e, 'layout': o})

    async def do(label, fn, full=False):
        try:
            await fn(); await pg.wait_for_timeout(500)
        except Exception as e:
            log.append({'step': label, 'fail': str(e)[:200]})
        await shot(label, full)
    await script(pg, do, shot)
    await pg.close()
    return tag, log


async def tabn(pg, t):
    await pg.locator('#tabs button', has_text=t).first.click(timeout=4000)


async def closeall(pg):
    for _ in range(3):
        x = pg.locator('.twin .tw-x:visible')
        if await x.count(): await x.first.click(timeout=2000); await pg.wait_for_timeout(300)
        c = pg.locator('.twin .ebar button:visible', has_text='ביטול')
        if await c.count(): await c.first.click(timeout=2000); await pg.wait_for_timeout(300)


async def journey(pg, do, shot):
    await shot('בית', True)
    names = [x.strip() for x in await pg.locator('#tabs button').all_inner_texts()]
    for i, t in enumerate(names[:8]):
        await do('לשונית-' + str(i + 1), lambda t=t: pg.locator('#tabs button').nth(names.index(t)).click(timeout=4000))
    # חיפוש
    await do('חיפוש-ביטוח', lambda: pg.fill('#capture', 'ביטוח'))
    await do('חיפוש-בחירה-ראשונה', lambda: pg.locator('#cmd-res .ritem').first.click(timeout=4000))
    await closeall(pg); await pg.keyboard.press('Escape')
    # משימה חדשה מהשורה הראשית
    async def newtask():
        await pg.fill('#capture', 'לבדוק את המזגן בחדר הקטן'); await pg.press('#capture', 'Enter')
    await do('משימה-חדשה-אנטר', newtask)
    await closeall(pg)
    # כרטיס משימה ולשוניות
    await do('כל-הפתוחות', lambda: tabn(pg, 'כל הפתוחות'))
    await do('כרטיס-משימה', lambda: pg.locator('#view section.group li.item.cardrow.tile .ccat').first.click(timeout=4000))
    tabs = pg.locator('.twin .tstrip .ttab:visible')
    for i in range(await tabs.count()):
        await do('כרטיס-לשונית-' + str(i + 1), lambda i=i: tabs.nth(i).click(timeout=3000))
    await closeall(pg)
    # עריכה ושמירה
    async def edit():
        await tabn(pg, 'כל הפתוחות'); await pg.wait_for_timeout(300)
        b = pg.locator('#view section.group li.item.cardrow.tile .bopen:visible')
        if await b.count(): await b.first.click(timeout=4000)
        else:
            await pg.locator('#view section.group li.item.cardrow.tile .ccat').first.click(timeout=4000); await pg.wait_for_timeout(500)
            await pg.locator('.twin .bopen:visible').first.click(timeout=4000)
    await do('עריכת-משימה', edit)
    async def retitle():
        i = pg.locator('.twin input[type=text]:visible, .twin input:not([type]):visible').first
        await i.fill('לחדש ביטוח רכב – נוסח חדש לבדיקה')
    await do('עריכה-שינוי-כותרת', retitle)
    await do('עריכה-שמירה', lambda: pg.locator('.twin .ebar button:visible', has_text='שמור').first.click(timeout=4000))
    await closeall(pg)
    # אנשי קשר
    await do('אנשי-קשר', lambda: tabn(pg, 'אנשי קשר'))
    await do('איש-קשר-נבחר', lambda: pg.click('#crow-c2', timeout=4000))
    async def newc():
        x = pg.locator('#view .csplit.open .cpane>.xclose:visible, #view .ccard .xclose:visible')
        if await x.count(): await x.first.click(timeout=2000); await pg.wait_for_timeout(400)
        await pg.locator('.cbar .btn.primary').first.click(timeout=4000)
    await do('איש-קשר-חדש', newc)
    async def fillc():
        await pg.fill('#c-name', 'בודק שימושיות דמה'); await pg.fill('#c-phone', '035555555')
    await do('איש-קשר-מילוי', fillc)
    await do('איש-קשר-שמירה', lambda: pg.locator('.cform button:visible', has_text='שמור').first.click(timeout=4000))
    await do('חיפוש-איש-קשר', lambda: pg.fill('#capture', 'בודק שימושיות'))


async def bigimg(pg, do, shot):
    # ח5: משימה 4 עם תמונה גדולה מ-3 מגה, לשונית הקבצים, ולחיצה על 🗜
    await shot('בית-שורת-הגיבוי')
    await do('כל-הפתוחות', lambda: tabn(pg, 'כל הפתוחות'))
    await do('כרטיס-משימה-4', lambda: pg.evaluate("()=>document.getElementById('task-t3').querySelector('.ccat').click()"))
    await do('לשונית-קבצים', lambda: pg.locator('.twin .tstrip .ttab.ff:visible').first.click(timeout=3000))
    row = pg.locator('.twin .fibox .lrow:visible').first
    info = await pg.evaluate("""()=>{const r=document.querySelector('.twin .fibox .lrow');if(!r)return null;return [...r.children].map(e=>{const b=e.getBoundingClientRect();return {t:(e.textContent||'').trim().slice(0,40),cls:e.className,title:e.title||'',w:Math.round(b.width),h:Math.round(b.height)}})}""")
    print(pg.viewport_size, json.dumps(info, ensure_ascii=False))
    await do('לחיצה-על-הקטנה', lambda: pg.locator('.twin .fibox .lrow .fshrink:visible').first.click(timeout=3000))
    await pg.wait_for_timeout(300); await shot('מיד-אחרי-הלחיצה')
    await pg.wait_for_timeout(3500); await shot('אחרי-השליחה')
    print('drive-calls', pg.viewport_size, json.dumps([[c[0], c[1], {k: (v if k != 'base64Content' else len(v)) for k, v in c[2].items()}] for c in await pg.evaluate('()=>window.__calls||[]') if c[1] == 'create_file'], ensure_ascii=True))
    await closeall(pg); await shot('בית-אחרי')


DRAGJS = """async([sel,names,phase,pt])=>{const box=pt?document.body:[...document.querySelectorAll(sel)].find(e=>e.getBoundingClientRect().width>2);if(!box)throw new Error('אין חלק קבצים גלוי');
 const dt=new DataTransfer();for(const n of names){const t=n.endsWith('.pdf')?'application/pdf':'image/png';dt.items.add(new File([new Uint8Array(2048)],n,{type:t}))}
 const r=box.getBoundingClientRect(),o={bubbles:true,cancelable:true,dataTransfer:dt,clientX:pt?pt[0]:r.left+r.width/2,clientY:pt?pt[1]:r.top+r.height/2};
 const tgt=document.elementFromPoint(o.clientX,o.clientY)||box;
 tgt.dispatchEvent(new DragEvent('dragenter',o));tgt.dispatchEvent(new DragEvent('dragover',o));
 if(phase==='drop')tgt.dispatchEvent(new DragEvent('drop',o));
 window.__dropAt=(tgt.className||tgt.tagName).toString().slice(0,60); return [box.className, tgt.className]}"""


async def drag(pg, do, shot):
    # 26: גרירת קובץ לחלק הקבצים, בכרטיס ובחלון העריכה
    await do('כל-הפתוחות', lambda: tabn(pg, 'כל הפתוחות'))
    await do('כרטיס-משימה-4', lambda: pg.evaluate("()=>document.getElementById('task-t3').querySelector('.ccat').click()"))
    await do('לשונית-קבצים', lambda: pg.locator('.twin .tstrip .ttab.ff:visible').first.click(timeout=3000))
    await do('גרירה-מעל-החלק', lambda: pg.evaluate(DRAGJS, ['.twin .fibox', ['חוזה סרוק.pdf'], 'over']))
    await do('שחרור-קובץ-אחד', lambda: pg.evaluate(DRAGJS, ['.twin .fibox', ['חוזה סרוק.pdf'], 'drop']))
    await pg.wait_for_timeout(1500); await shot('אחרי-השחרור')
    await do('שחרור-שני-קבצים', lambda: pg.evaluate(DRAGJS, ['.twin .fibox', ['קבלה 1.png', 'קבלה 2.png'], 'drop']))
    await pg.wait_for_timeout(1500); await shot('אחרי-שני-קבצים')
    await do('שחרור-אותו-קובץ-שוב', lambda: pg.evaluate(DRAGJS, ['.twin .fibox', ['חוזה סרוק.pdf'], 'drop']))
    await pg.wait_for_timeout(1500); await shot('אחרי-כפול')
    # החטאה ליד המסגרת: על הלשוניות שבחלון (מעל חלק הקבצים)
    await do('שחרור-על-לשוניות-החלון', lambda: pg.evaluate(DRAGJS, ['.twin .tstrip', ['נפל על הלשוניות.pdf'], 'drop']))
    print('drop-at', pg.viewport_size, await pg.evaluate('()=>window.__dropAt'))
    await pg.wait_for_timeout(800); await shot('אחרי-שחרור-על-הלשוניות')
    # החטאה רחוקה: נקודה בתחתית המסך, מחוץ לחלון
    vs = pg.viewport_size
    await do('שחרור-מחוץ-לחלון', lambda: pg.evaluate(DRAGJS, ['', ['נפל בחוץ.pdf'], 'drop', [60, vs['height'] - 40]]))
    print('drop-at', pg.viewport_size, await pg.evaluate('()=>window.__dropAt'))
    await pg.wait_for_timeout(800); await shot('אחרי-שחרור-בחוץ')
    await closeall(pg)
    async def edit():
        await tabn(pg, 'כל הפתוחות'); await pg.wait_for_timeout(300)
        b = pg.locator('#task-t3 .bopen:visible')
        if await b.count(): await b.first.click(timeout=3000)
        else:
            await pg.evaluate("()=>document.getElementById('task-t3').querySelector('.ccat').click()"); await pg.wait_for_timeout(500)
            await pg.locator('.twin .bopen:visible').first.click(timeout=3000)
    await do('עריכת-משימה-4', edit)
    await do('עריכה-קבצים', lambda: pg.locator('.twin .efold .foldbtn.ff:visible').first.click(timeout=3000))
    await do('עריכה-גרירה-מעל', lambda: pg.evaluate(DRAGJS, ['.twin .fibox', ['תמונה מהעריכה.png'], 'over']))
    await do('עריכה-שחרור', lambda: pg.evaluate(DRAGJS, ['.twin .fibox', ['תמונה מהעריכה.png'], 'drop']))
    await pg.wait_for_timeout(1500); await shot('עריכה-אחרי-השחרור')


TINFO = """()=>{const L=[...document.querySelectorAll('#view section.group li.item.cardrow.tile')].filter(e=>e.getBoundingClientRect().height>2);
 const li=L[0]; if(!li) return {tiles:0};
 return {tiles:L.length, y:Math.round(scrollY), bopenInTile:L.filter(x=>x.querySelector('.bopen')).length, lastInTile:L.filter(x=>x.querySelector('.blastl')).length,
  cursor:getComputedStyle(li).cursor, cursorNext:getComputedStyle(li.querySelector('.bnext')||li).cursor, win:!!document.querySelector('.twin'), edit:!!document.querySelector('.twin .ebar'),
  winTabs:[...document.querySelectorAll('.twin .tstrip .ttab')].filter(e=>e.getBoundingClientRect().width>2).length}}"""


async def tiles(pg, do, shot):
    # 291: לחיצה על אריח פותחת את חלון המשימה; "פתיחה ←" בתוך החלון; חזרה לרשימה בלי קפיצה
    async def info(label):
        print('tile', pg.viewport_size['width'], label, json.dumps(await pg.evaluate(TINFO), ensure_ascii=False))
    await do('כל-הפתוחות', lambda: tabn(pg, 'כל הפתוחות'), True)
    await info('list')
    await do('גלילה-למטה', lambda: pg.evaluate('()=>scrollTo(0,700)'))
    await info('scrolled')
    async def clicknext():
        L = pg.locator('#view section.group li.item.cardrow.tile')
        for i in range(await L.count()):
            t = L.nth(i); bb = await t.bounding_box()
            if bb and bb['y'] > 80: await t.locator('.bnext').first.click(timeout=3000); return
    await do('לחיצה-על-אמצע-האריח', clicknext)
    await info('after-tile-click')
    await do('לשונית-אנשי-קשר-בחלון', lambda: pg.locator('.twin .tstrip .ttab.fc:visible').first.click(timeout=3000))
    await do('פתיחה-בחלון', lambda: pg.locator('.twin .bopen:visible').first.click(timeout=3000))
    await info('after-open-edit')
    await closeall(pg); await pg.wait_for_timeout(400); await shot('חזרה-לרשימה')
    await info('after-close')
    # כפתור "השלב בוצע" באריח לא אמור לפתוח את החלון
    async def donebtn():
        L = pg.locator('#view section.group li.item.cardrow.tile .bdone:visible')
        await L.first.click(timeout=3000)
    await do('השלב-בוצע-באריח', donebtn)
    await info('after-done')
    await do('מה-מחכה-לך', lambda: tabn(pg, 'מה מחכה לך'), True)
    async def homeclick():
        c = pg.locator('#view li.item.cardrow:visible').first
        await c.locator('.bnext, .txt').first.click(timeout=3000)
    await do('מה-מחכה-לך-לחיצה-על-כרטיס', homeclick)
    await info('home-after-click')


ICO = """()=>[...document.querySelectorAll('.twin .fibox .fdown, .fview .fvhead button, #dl-code')].filter(e=>e.getBoundingClientRect().width>1).map(e=>{const r=e.getBoundingClientRect(),s=e.querySelector('svg');const sr=s?s.getBoundingClientRect():null;
 return {cls:e.className||e.id,id:e.id,txt:e.textContent.trim().slice(0,20),w:Math.round(r.width),h:Math.round(r.height),svg:sr?[Math.round(sr.width),Math.round(sr.height)]:null,stroke:s?getComputedStyle(s).stroke:null,color:getComputedStyle(e).color,bg:getComputedStyle(e).backgroundColor}})"""


async def dlicon(pg, do, shot):
    # 292: סמל ההורדה – שורת הקובץ, חלון הצגת הקובץ, "הורד קוד" בתפריט "עוד"
    async def info(label): print('ico', pg.viewport_size['width'], label, json.dumps(await pg.evaluate(ICO), ensure_ascii=False))
    await do('כל-הפתוחות', lambda: tabn(pg, 'כל הפתוחות'))
    await do('כרטיס-משימה-4', lambda: pg.evaluate("()=>document.getElementById('task-t3').querySelector('.ccat').click()"))
    await do('לשונית-קבצים', lambda: pg.locator('.twin .tstrip .ttab.ff:visible').first.click(timeout=3000))
    await info('row')
    await do('הצגת-הקובץ', lambda: pg.locator('.twin .fibox .lrow .lnk:visible').first.click(timeout=3000))
    await pg.wait_for_timeout(800); await shot('חלון-הצגה'); await info('view')
    await do('הורד-בחלון', lambda: pg.locator('.fview .fvhead button:visible').first.click(timeout=3000))
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    await do('הורד-בשורה', lambda: pg.locator('.twin .fibox .lrow .fdown:visible').first.click(timeout=3000))
    print('downloads', pg.viewport_size['width'], await pg.evaluate('()=>(window.__dl||[]).length'))
    await closeall(pg)
    await do('תפריט-עוד', lambda: pg.click('#more-btn', timeout=3000))
    await info('more')


LOOKJS = """()=>{const lum=c=>{const m=c.match(/[\\d.]+/g);if(!m)return null;const [r,g,b]=m.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*r+.7152*g+.0722*b};
 const bgOf=e=>{for(;e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;if(c&&!/rgba\\(.*, 0\\)$/.test(c)&&c!=='transparent')return c}return 'rgb(255,255,255)'};
 const cr=(a,b)=>{const x=lum(a),y=lum(b);if(x==null||y==null)return null;return Math.round(((Math.max(x,y)+.05)/(Math.min(x,y)+.05))*100)/100};
 const T=[...document.querySelectorAll('#brief .btile')].map(t=>({cls:t.className,txt:t.textContent.trim().replace(/\\s+/g,' ').slice(0,30),
   tn:(()=>{const e=t.querySelector('.tn');return e?cr(getComputedStyle(e).color,bgOf(e)):null})(),tl:(()=>{const e=t.querySelector('.tl');return e?cr(getComputedStyle(e).color,bgOf(e)):null})(),bg:bgOf(t)}));
 const tabs=[...document.querySelectorAll('#tabs button')].map(b=>({t:b.textContent.trim().replace(/\\s+/g,' ').slice(0,24),cr:cr(getComputedStyle(b).color,bgOf(b)),h:Math.round(b.getBoundingClientRect().height)}));
 return {font:getComputedStyle(document.body).fontFamily.slice(0,60), rubik:document.fonts?document.fonts.check('16px Rubik'):null, tiles:T, tabs}}"""


async def look(pg, do, shot):
    # 292/292ב: מראה – ריבועי הסיכום, הלשוניות למעלה, צבע לפי סוג, הגופן, אייקונים בחלון
    await pg.wait_for_timeout(1500)
    print('look', pg.viewport_size['width'], json.dumps(await pg.evaluate(LOOKJS), ensure_ascii=False))
    await shot('בית', True)
    await do('כל-הפתוחות', lambda: tabn(pg, 'כל הפתוחות'))
    await do('כרטיס-משימה', lambda: pg.locator('#view section.group li.item.cardrow.tile .ccat').first.click(timeout=4000))
    tabs = pg.locator('.twin .tstrip .ttab:visible')
    for i in range(min(await tabs.count(), 6)):
        await do('חלון-לשונית-' + str(i + 1), lambda i=i: tabs.nth(i).click(timeout=3000))
    await do('עריכה', lambda: pg.locator('.twin .bopen:visible').first.click(timeout=3000))
    await closeall(pg)
    await do('להיום', lambda: tabn(pg, 'להיום'))
    await do('אנשי-קשר', lambda: tabn(pg, 'אנשי קשר'))
    await do('איש-קשר', lambda: pg.click('#crow-c2', timeout=4000))


async def moremenu(pg, do, shot):
    # תפריט "עוד": שורת הגרסה
    await do('תפריט-עוד', lambda: pg.click('#more-btn', timeout=3000))
    print('more', pg.viewport_size['width'], json.dumps(await pg.evaluate("()=>{const e=document.getElementById('more-ver');if(!e)return null;const r=e.getBoundingClientRect(),p=e.parentElement.getBoundingClientRect();return {t:e.textContent,dir:getComputedStyle(e).direction,w:Math.round(r.width),h:Math.round(r.height),inside:r.left>=p.left-1&&r.right<=p.right+1}}"), ensure_ascii=False))
    await pg.screenshot(path=os.path.join(OUT, 'more-%d%s.png' % (pg.viewport_size['width'], '-dark' if await pg.evaluate("()=>matchMedia('(prefers-color-scheme: dark)').matches") else '')), clip={'x': 0, 'y': 0, 'width': min(pg.viewport_size['width'], 520), 'height': 330})


async def brief(pg, do, shot):
    # "מה מחכה לך": ריבועי הסיכום
    await pg.wait_for_timeout(1200)
    print('brief', pg.viewport_size['width'], json.dumps(await pg.evaluate(LOOKJS), ensure_ascii=False))
    await shot('בית', True)
    async def clickfirst():
        await pg.locator('#brief .btile').first.click(timeout=3000)
    await do('לחיצה-על-ריבוע', clickfirst)


FONTJS = """async()=>{await document.fonts.ready; const fam=[...document.fonts].map(f=>f.family.replace(/["']/g,'')+':'+f.status);
 const m=f=>{const c=document.createElement('canvas').getContext('2d');c.font='32px '+f;return Math.round(c.measureText('המשימות שלי — בדיקת גופן 0123').width)};
 const used=getComputedStyle(document.body).fontFamily; const h1=getComputedStyle(document.querySelector('h1')).fontFamily;
 return {body:used.slice(0,50), h1:h1.slice(0,50), faces:[...new Set(fam)].slice(0,12), rubikLoaded:[...document.fonts].some(f=>/Rubik/.test(f.family)&&f.status==='loaded'),
  assistantLoaded:[...document.fonts].some(f=>/Assistant/.test(f.family)&&f.status==='loaded'), wRubik:m('Rubik, monospace'), wAssistant:m('Assistant, monospace'), wMono:m('monospace')}}"""


async def fontcheck(pg, do, shot):
    await pg.wait_for_timeout(2500)
    print('font', pg.viewport_size['width'], json.dumps(await pg.evaluate(FONTJS), ensure_ascii=False))
    print('fontreq', pg.viewport_size['width'], json.dumps(getattr(pg, '_freq', []), ensure_ascii=False)[:600])
    await shot('בית')
    await do('כל-הפתוחות', lambda: tabn(pg, 'כל הפתוחות'))
    await do('כרטיס-משימה', lambda: pg.locator('#view section.group li.item.cardrow.tile .ccat').first.click(timeout=4000))
    await do('עריכה', lambda: pg.locator('.twin .bopen:visible').first.click(timeout=3000))


async def main():
    res = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, path in VERS:
            if os.environ.get('QA_MODE') == 'font':
                for w, dk in ((1280, False), (390, False), (1280, True), (390, True)):
                    tag, log = await run(b, name + '-font', path, w, dk, fontcheck)
                    res[tag] = log
                continue
            if os.environ.get('QA_MODE') == 'brief':
                for w, dk in ((390, False), (1280, False), (390, True), (1280, True)):
                    tag, log = await run(b, name + '-brief', path, w, dk, brief)
                    res[tag] = log
                    tag, log = await run(b, name + '-brief0', path, w, dk, brief, 'window.__emptyDB=1;')
                    res[tag] = log
                continue
            if os.environ.get('QA_MODE') == 'more':
                for w, dk in ((390, False), (1280, False), (390, True), (1280, True)):
                    tag, log = await run(b, name + '-more', path, w, dk, moremenu)
                    res[tag] = log
                continue
            for w in (390, 1280):
                tag, log = await run(b, name, path, w, False, journey)
                res[tag] = log
            for w, dk in ((390, False), (1280, False), (390, True), (1280, True)):
                tag, log = await run(b, name + '-look', path, w, dk, look)
                res[tag] = log
            if os.environ.get('QA_DL'):
                for w, dk in ((390, False), (1280, False), (390, True)):
                    tag, log = await run(b, name + '-dl', path, w, dk, dlicon, MCP + 'window.__imgFile=true;window.__dlOn=true;')
                    res[tag] = log
        await b.close()
    json.dump(res, open(os.path.join(OUT, 'log.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, 'report.md'), 'w', encoding='utf-8') as f:
        for tag, log in res.items():
            f.write(f'## {tag}\n')
            for x in log:
                bad = x.get('fail') or x.get('errors') or x.get('layout')
                f.write(('✗ ' if bad else '✓ ') + x['step'] + (' — ' + json.dumps({k: v for k, v in x.items() if k != 'step' and v}, ensure_ascii=False) if bad else '') + '\n')
            f.write('\n')

asyncio.run(main())
