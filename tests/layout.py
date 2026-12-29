# בדיקת פריסה ברוחבים שונים (Claude (layout), 14/12/2026)
# למה: הבדיקות הקבועות בודקות התנהגות ב-1800 וב-390 בלבד, ו-T80 משווה צילום לגרסה הקודמת – לא אם המסך נראה תקין.
# כאן: כל מסך של אנשי קשר ומשימות, בשישה רוחבים (טלפון, טלפון גדול, טאבלט לאורך, טאבלט לרוחב, מחשב קטן, מחשב רחב),
# עם נתוני בדיקה בכמות כמו בכלי האמיתי (stub.js, window.__heavy). לכל מסך: צילום, ובדיקה אוטומטית של
#   גלילה הצידה בדף · כפתור או שדה שיוצא מהמסך · כפתור שמוסתר מתחת לרכיב אחר · רכיב שיוצא מהכרטיס שלו ·
#   טקסט שנחתך בלי "..." · טקסטים שעולים זה על זה בתוך כרטיס · שגיאות בדף.
# שימוש: python3 tests/layout.py <index.html> <תיקיית פלט>
#   בתיקייה: <רוחב>/<מסך>.png, report.json, report.md. יוצא בקוד 1 כשיש שגיאה.
import asyncio, json, os, sys
from playwright.async_api import async_playwright

D = os.path.dirname(os.path.abspath(__file__))
STUB = open(os.path.join(D, 'stub.js'), encoding='utf-8').read()
WIDTHS = [(390, 844, 'טלפון'), (600, 900, 'טלפון גדול'), (768, 1024, 'טאבלט לאורך'),
          (1024, 768, 'טאבלט לרוחב'), (1280, 800, 'מחשב קטן'), (1800, 1000, 'מחשב רחב')]
CHG_OFF = "(()=>{const g=Storage.prototype.getItem;Storage.prototype.getItem=function(k){return String(k).startsWith('chg-off-')?'1':g.call(this,k)}})()"
HIDE = "#chg-banner{display:none!important}#fix-tab,.fixtab{visibility:hidden!important}*{caret-color:transparent!important;transition:none!important;animation:none!important}"


def html(p):
    return open(p, encoding='utf-8').read().replace(
        '<script id="src0-s">', '<script>window.__heavy=1</script><script>' + STUB + '</script><script id="src0-s">', 1)


async def js_click(pg, sel, i=0, wait=350):
    ok = await pg.evaluate("([s,i])=>{const e=document.querySelectorAll(s)[i];if(!e)return false;e.scrollIntoView({block:'center'});e.click();return true}", [sel, i])
    if not ok:
        raise Exception('לא נמצא: ' + sel)
    await pg.wait_for_timeout(wait)


async def tab(pg, name):
    await pg.evaluate("()=>{for(const s of ['#view .csplit.open .cpane>.xclose','#view .twin .tw-x','#verwin .verx']){const x=document.querySelector(s);if(x)x.click()}}")
    await pg.wait_for_timeout(150)
    await pg.click(f'#tabs button:has-text("{name}")')
    await pg.wait_for_timeout(400)


TILE = '#view section.group li.item.cardrow.tile'
WIN = '#view .twin li.item.cardrow'


async def all_(pg): await tab(pg, 'כל הפתוחות')
async def peek(pg): await all_(pg); await js_click(pg, TILE + ' .ccat', 0, 500)


def peek_tab(i):
    async def f(pg):
        await peek(pg); await js_click(pg, WIN + ' .tstrip .ttab', i, 400)
    return f


async def edit(pg): await all_(pg); await js_click(pg, TILE + ' .ccat', 0, 400); await js_click(pg, WIN + ' .bopen', 0, 600)  # 291: האריח פותח חלון, ושם "פתיחה ←"


def efold(c):
    async def f(pg):
        await edit(pg); await js_click(pg, '.twin .efold .foldbtn.' + c, 0, 400)
    return f


async def versions(pg):
    await edit(pg)
    await pg.evaluate("()=>{const e=document.querySelector('#edit-details');if(e){e.value='שינוי לבדיקת הגרסאות';e.dispatchEvent(new Event('input',{bubbles:true}))}}")
    await js_click(pg, '.twin .ebar .btn.primary', 0, 600)
    await js_click(pg, TILE + ' .ccat', 0, 400); await js_click(pg, WIN + ' .bopen', 0, 600)  # 291: האריח פותח חלון, ושם "פתיחה ←"
    await js_click(pg, '.twin .ebar .verbtn', 0, 700)
    await pg.evaluate("()=>{const r=document.querySelector('#verwin .verrow');if(r)r.click()}")
    await pg.wait_for_timeout(400)


async def contacts(pg): await tab(pg, 'אנשי קשר')


async def cpick(pg):
    await contacts(pg)
    await js_click(pg, '#view .crow', 14, 500)  # שורה באמצע רשימה ארוכה


async def cacts(pg): await cpick(pg); await js_click(pg, '#view .cpane .foldbtn.fa', 0, 400)
async def ctasks(pg): await cpick(pg); await js_click(pg, '#view .cpane .foldbtn.ft', 0, 400)
async def cedit(pg): await cacts(pg); await js_click(pg, '#view .cpane .edbtn', 0, 500)


async def cnew(pg):
    await contacts(pg)
    await pg.evaluate("()=>{const x=document.querySelector('#view .csplit.open .cpane>.xclose');if(x)x.click()}")
    await js_click(pg, '.cbar .btn.primary', 0, 500)


async def home(pg): pass
def tabn(n):
    async def f(pg): await tab(pg, n)
    return f
async def search(pg):
    await pg.fill('#capture', 'ביטוח'); await pg.wait_for_timeout(600)
async def newtask(pg):
    await pg.fill('#capture', 'משימה חדשה לבדיקת הפריסה עם נושא ארוך שצריך להיכנס בשורה'); await pg.press('#capture', 'Enter'); await pg.wait_for_timeout(800)
async def more(pg): await js_click(pg, '#more-btn', 0, 300)
async def fixmode(pg): await pg.evaluate("()=>document.getElementById('fix-float-btn').click()"); await pg.wait_for_timeout(300)
DARK = {'color_scheme': 'dark'}

async def card_files(pg):
    # ה5 (#63): חלק הקבצים עם שני קבצים לדוגמה (שם קצר ושם ארוך), כדי לראות את מקום הכפתורים ⬇️ ו-🗑️. נתוני בדיקה בלבד.
    await peek(pg); await js_click(pg, WIN + ' .tstrip .ttab', 5, 400)
    F = [{'name': 'א.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4 test'},
         {'name': 'מסמך עם שם ארוך מאוד לבדיקת היישור של הכפתורים.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4 test'}]
    await pg.locator(WIN + ' input[type=file]').first.set_input_files(files=F); await pg.wait_for_timeout(1000)
    await pg.evaluate("(s)=>{const t=document.querySelectorAll(s)[5];if(t&&t.getAttribute('aria-selected')!=='true')t.click()}", WIN + ' .tstrip .ttab'); await pg.wait_for_timeout(400)

async def scrolled(pg): await all_(pg); await pg.evaluate('()=>window.scrollTo(0,700)'); await pg.wait_for_timeout(400)

SCREENS = [('home', home, 'המסך הראשון'), ('tasks', all_, 'כל הפתוחות – אריחים'), ('tasks-scrolled', scrolled, 'כל הפתוחות – אחרי גלילה (שורת החיפוש צפה)'),
           ('task-card', peek, 'חלון הכרטיס של אריח')] + \
          [(f'task-card-tab{i}', peek_tab(i), f'חלון הכרטיס – לשונית {i + 1}') for i in range(1, 6)] + \
          [('task-card-files', card_files, 'חלון הכרטיס – קבצים, עם שני קבצים לדוגמה')] + \
          [('task-edit', edit, 'חלון עריכת משימה')] + \
          [('task-edit-' + c, efold(c), 'חלון עריכה – ' + t) for c, t in (('fa', 'פעולות'), ('fc', 'אנשי קשר'), ('fl', 'קישורים'), ('fr', 'משימות קשורות'), ('ff', 'קבצים'))] + \
          [('task-versions', versions, 'גרסאות קודמות'),
           ('contacts', contacts, 'אנשי קשר – רשימה'), ('contact', cpick, 'איש קשר נבחר'),
           ('contact-acts', cacts, 'איש קשר – פעולות'), ('contact-tasks', ctasks, 'איש קשר – משימות'),
           ('contact-edit', cedit, 'עריכת איש קשר'), ('contact-new', cnew, 'איש קשר חדש'),
           ('today', tabn('להיום'), 'להיום'), ('inbox', tabn('למיון'), 'למיון'), ('done', tabn('הסתיימו'), 'הסתיימו'),
           ('search', search, 'חיפוש'), ('new-task', newtask, 'משימה חדשה'), ('more', more, 'תפריט "עוד"'),
           ('fix', fixmode, 'מצב תיקון'),
           ('dark-tasks', all_, 'כהה – כל הפתוחות', DARK), ('dark-task-card', peek_tab(1), 'כהה – חלון הכרטיס', DARK),
           ('dark-contact-edit', cedit, 'כהה – עריכת איש קשר', DARK), ('dark-task-edit', edit, 'כהה – חלון עריכה', DARK)]

CHECK = r"""()=>{
 const W=innerWidth,H=innerHeight,out=[];
 const vis=e=>{const r=e.getBoundingClientRect(); if(r.width<1||r.height<1) return false; for(let p=e;p&&p.nodeType===1;p=p.parentElement){const s=getComputedStyle(p); if(s.visibility==='hidden'||s.display==='none'||+s.opacity<0.05) return false} return true};
 const nm=e=>{let s=e.tagName.toLowerCase(); if(e.id) s+='#'+e.id; const c=[...e.classList].filter(x=>!/^(on|open)$/.test(x)).slice(0,3); if(c.length) s+='.'+c.join('.');
   const t=(e.getAttribute('aria-label')||e.title||e.textContent||'').trim().replace(/\s+/g,' ').slice(0,45); return s+(t?' «'+t+'»':'')};
 const scroller=e=>{for(let p=e.parentElement;p&&p!==document.body&&p!==document.documentElement;p=p.parentElement){const s=getComputedStyle(p); if(/(auto|scroll)/.test(s.overflowX+s.overflowY)&&(p.scrollWidth>p.clientWidth+1||p.scrollHeight>p.clientHeight+1)) return p} return null};
 /* פס דביק (למשל שמור/ביטול בתחתית חלון) וידיות שינוי גודל: מה שמתחתיו נגלל ואפשר להגיע אליו – לא נחשב "מכוסה" */
 const rides=(t,e)=>{if(t.closest('.twin-g')) return true; if(t.closest('.cmd.floating')&&scrollY>0&&!e.closest('.cmd')) return true; /* IMP-358: שורת החיפוש הצפה היא פס קבוע בראש המסך, כמו פס דביק – מה שמתחתיה נגלל ואפשר להגיע אליו. בלי זה התוצאה תלויה בגובה שורת הלשוניות ולא בתקלה */ for(let p=t;p&&p!==document.body;p=p.parentElement){if(getComputedStyle(p).position==='sticky'){const sc=scroller(p); return sc?sc.contains(e):true}} return false};  /* בלי אזור גלילה פנימי – הדף עצמו נגלל, ואפשר להגיע למה שמתחת */
 const modals=[...document.querySelectorAll('.logwin:not([hidden]) .logbox,#verwin .logbox,#view .twin:not(.is-min) .twin-box,#view .csplit.open .cpane')].filter(vis);
 const root=modals.at(-1)||document.body;
 const se=document.scrollingElement; if(se.scrollWidth>W+1) out.push(['error','גלילה הצידה בכל הדף','הדף רחב מהמסך ב-'+(se.scrollWidth-W)+' נקודות']);
 const I=[...root.querySelectorAll('button,a[href],input:not([type=hidden]),select,textarea,[role=tab]')].filter(vis);
 for(const e of I){const r=e.getBoundingClientRect(), sc=scroller(e);
   if(!sc&&(r.right>W+1||r.left<-1)) out.push(['error','כפתור או שדה יוצא מהמסך',nm(e)+' ('+Math.round(r.left)+'..'+Math.round(r.right)+' ברוחב '+W+')']);
   let cl=r; if(sc){const q=sc.getBoundingClientRect(); cl={left:Math.max(r.left,q.left),right:Math.min(r.right,q.right),top:Math.max(r.top,q.top),bottom:Math.min(r.bottom,q.bottom)}}
   if(cl.right-cl.left<6||cl.bottom-cl.top<6) continue;
   if(cl.top>=0&&cl.bottom<=H&&cl.left>=0&&cl.right<=W){const x=(cl.left+cl.right)/2,y=(cl.top+cl.bottom)/2,t=document.elementFromPoint(x,y);
     if(t&&t!==e&&!e.contains(t)&&!t.contains(e)&&!(e.labels&&[...e.labels].some(l=>l.contains(t)))&&!rides(t,e)&&!t.closest('.morepop,.addpop,[role=menu],[role=listbox]')) /* תפריט פתוח מכסה את מה שמתחתיו בכוונה – כמו בכל תוכנה */ out.push(['error','כפתור מוסתר מתחת לרכיב אחר',nm(e)+' ← מכוסה ב: '+nm(t)])}
   if(W<=600&&(r.height<23||r.width<23)&&e.tagName!=='A'&&e.type!=='checkbox'&&e.type!=='radio') out.push(['warn','כפתור קטן מדי ללחיצה בטלפון',nm(e)+' ('+Math.round(r.width)+'×'+Math.round(r.height)+')'])}
 const cv=document.createElement('canvas').getContext('2d');
 for(const e of root.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=file]),select,textarea')){ if(!vis(e)) continue; const r=e.getBoundingClientRect();
   /* קריטריון 2 (AGENTS.md 5ב): שדה מספר קטן (מונה, קידומת) – לפחות 60; שאר השדות – 90 */
   if(r.width<((e.type==='number'||e.inputMode==='numeric'||e.inputMode==='tel')?60:90)) out.push(['error','שדה צר מדי',nm(e)+(e.placeholder?' «'+e.placeholder.slice(0,30)+'»':'')+' ('+Math.round(r.width)+' נקודות)']);
   else{const s=getComputedStyle(e); cv.font=s.font; const pad=parseFloat(s.paddingLeft)+parseFloat(s.paddingRight)+(e.tagName==='SELECT'?22:0);
     /* IMP-357: ערך חתוך בשדה – שגיאה (המשתמש לא רואה את מה שנשמר). נמדד פעמיים: רוחב הטקסט, ו-scrollWidth של הדפדפן.
        שדה שגדל לגובה (textarea.grow) – חתוך אם התוכן גבוה מהשדה. דוגמה (placeholder) חתוכה – גם שגיאה (מעבר בלתי תלוי 2) */
     if(e.tagName==='TEXTAREA'){if(e.classList.contains('grow')&&e.value&&e.scrollHeight>e.clientHeight+2) out.push(['error','הערך בשדה חתוך',nm(e)+' «'+e.value.slice(0,30)+'»'])}
     else{const val=e.tagName==='SELECT'?(e.selectedOptions[0]||{}).text||'':e.value;
       if(val&&(cv.measureText(val).width>r.width-pad+1||(e.tagName==='INPUT'&&e.scrollWidth>e.clientWidth+1))) out.push(['error','הערך בשדה חתוך',nm(e)+' «'+val.slice(0,30)+'»']);
       else if(!val&&e.placeholder&&cv.measureText(e.placeholder).width>r.width-pad+1) out.push(['error','הדוגמה בשדה חתוכה',nm(e)+' «'+e.placeholder.slice(0,30)+'»'])}}}
 /* IMP-357: תווית צפה (שם השדה בתוך השדה) – מעל אזור הכתיבה, לא על הערך */
 for(const lb of root.querySelectorAll('label[for]')){ if(!vis(lb)||getComputedStyle(lb).position!=='absolute') continue; const c=document.getElementById(lb.htmlFor); if(!c||!vis(c)) continue;
   const cs=getComputedStyle(c), rc=c.getBoundingClientRect(), rl=lb.getBoundingClientRect(); if(rl.bottom<=rc.top||rl.top>=rc.bottom) continue;
   if(rl.bottom>rc.top+parseFloat(cs.borderTopWidth)+parseFloat(cs.paddingTop)+1) out.push(['error','שם השדה מונח על הערך',nm(lb)+' על '+nm(c)])}
 for(const p of root.querySelectorAll('*')){ if(!vis(p)||p.closest('.tstrip,nav,#tabs')) continue; const s=getComputedStyle(p);
   if(/(auto|scroll)/.test(s.overflowX)&&p.scrollWidth>p.clientWidth+2&&p.clientWidth>0) out.push(['error','גלילה הצידה בתוך חלון או אזור',nm(p)+' (רחב ב-'+(p.scrollWidth-p.clientWidth)+' נקודות)'])}
 const CARD='li.item,.crow,.ccard,.bcard,.btile,.verrow,.logbox,.twin-box,.cform';
 const clipped=(e,c)=>{for(let q=e.parentElement;q&&q!==c;q=q.parentElement){if(/(hidden|clip)/.test(getComputedStyle(q).overflowX)) return true} return false};
 const own=e=>[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
 for(const e of root.querySelectorAll('*')){ if(!vis(e)) continue; const s=getComputedStyle(e);
   if(own(e)&&!(e.getBoundingClientRect().width<=1&&/rect\(0/.test(s.clip))){ /* טקסט לקורא מסך בלבד (רוחב 1, clip) – לא נראה ולא נחתך */
     if(e.scrollWidth>e.clientWidth+2&&/(hidden|clip)/.test(s.overflowX)&&s.textOverflow!=='ellipsis'&&s.webkitLineClamp==='none') out.push(['error','טקסט נחתך באמצע (בלי "...")',nm(e)]);
     else if(e.scrollWidth>e.clientWidth+2&&s.textOverflow==='ellipsis') out.push(['info','טקסט מקוצר ב-"..."',nm(e)]);
     if(e.scrollHeight>e.clientHeight+3&&/(hidden|clip)/.test(s.overflowY)&&s.webkitLineClamp==='none'&&s.whiteSpace!=='nowrap') out.push(['error','טקסט נחתך מלמטה',nm(e)]);
   }
   const c=e.parentElement&&e.parentElement.closest(CARD);
   const sx=c&&scroller(e);
   if(c&&root.contains(c)&&!(sx&&c.contains(sx))&&!clipped(e,c)){const r=e.getBoundingClientRect(),q=c.getBoundingClientRect();
     if(r.width>2&&s.position!=='fixed'&&(r.right>q.right+2||r.left<q.left-2)) out.push(['error','רכיב יוצא מהכרטיס שלו',nm(e)+' בתוך '+nm(c)])}
 }
 for(const c of [...root.querySelectorAll(CARD)].filter(vis)){
   const L=[...c.querySelectorAll('*')].filter(e=>vis(e)&&own(e)&&!scroller(e)).map(e=>[e,e.getBoundingClientRect()]);
   for(let i=0;i<L.length;i++)for(let j=i+1;j<L.length;j++){const [a,ra]=L[i],[b,rb]=L[j]; if(a.contains(b)||b.contains(a)) continue; if(rides(a,b)||rides(b,a)) continue; /* פס דביק: מה שמתחתיו נגלל */
     const ox=Math.min(ra.right,rb.right)-Math.max(ra.left,rb.left), oy=Math.min(ra.bottom,rb.bottom)-Math.max(ra.top,rb.top);
     if(ox>4&&oy>4) out.push(['error','טקסטים עולים זה על זה',nm(a)+' ✕ '+nm(b)])}}
 /* IMP-353: (א) רוחב מרבי לתוכן במסך רחב – טופס, כרטיס איש קשר ושדה החיפוש לא נמתחים לכל הרוחב */
 if(W>=1200){for(const [sel,max,what] of [['.cform',820,'טופס'],['#view .cpane>.ccard',800,'כרטיס איש קשר'],['#cmd input,#cmd textarea',800,'שדה החיפוש'],['#view',1420,'אזור התוכן']])
   for(const e of [...document.querySelectorAll(sel)].filter(vis)){const w=e.getBoundingClientRect().width; if(w>max+1) out.push(['error','תוכן רחב מדי במסך רחב',what+' '+Math.round(w)+'px (עד '+max+') – '+nm(e)])}}
 /* (ב) רכיב צף (fixed) שמונח על התוכן: מותר רק פס עליון/תחתון לכל הרוחב, חלון, תפריט פתוח או הודעה */
 for(const f of [...document.querySelectorAll('body *')].filter(e=>getComputedStyle(e).position==='fixed'&&vis(e))){
   if(f.closest('.twin,.logwin,#verwin,#restwin,.morepop,.addpop,[role=menu],[role=listbox],[role=dialog],#toast,.fixtab,#fix-tab,#fix-float-btn,#chg-banner')) continue;
   const r=f.getBoundingClientRect(); if(r.width>=W*0.98) continue;
   const under=[...document.querySelectorAll('#view li.item,#view .crow,#view .ccard,#view button,#view input')].filter(e=>vis(e)&&!f.contains(e)).find(e=>{const q=e.getBoundingClientRect(); const ox=Math.min(q.right,r.right)-Math.max(q.left,r.left), oy=Math.min(q.bottom,r.bottom)-Math.max(q.top,r.top); if(!(ox>4&&oy>4)) return false;
     /* נחשב רק כשהרכיב באמת נראה מתחת לרכיב הצף – לא כשחלון מלא מכסה אותו */
     const cx=(Math.max(q.left,r.left)+Math.min(q.right,r.right))/2, cy=(Math.max(q.top,r.top)+Math.min(q.bottom,r.bottom))/2;
     const first=document.elementsFromPoint(cx,cy).find(x=>!f.contains(x)); return !!first&&(e.contains(first)||first.contains(e))});
   if(under) out.push(['error','רכיב צף מונח על התוכן',nm(f)+' ('+Math.round(r.width)+'px) מעל '+nm(under)])}
 /* (ג) ✕ אדום מנותק: עיגול/ריבוע אדום עם ✕ שאינו כפתור הסגירה בשורת הכותרת של חלון */
 for(const b of [...document.querySelectorAll('button')].filter(vis)){const t=(b.textContent||'').trim(); if(!/^[✕×xX✖]$/.test(t)||b.closest('.twin-btns,.logbox>.loghead,.verhead')) continue;
   const m=getComputedStyle(b).backgroundColor.match(/\d+/g); if(m&&+m[0]>170&&+m[1]<90&&+m[2]<90&&(m[3]===undefined||+m[3]>0)) out.push(['error','כפתור סגירה אדום מנותק',nm(b)])}
 /* ח1 (#14 שורה 38, היזם 21/12): שדה רחב בהרבה מהתוכן שלו – אזהרה בלבד, רשימה לסקירה. שדה מעל 420 נקודות, שהתוכן שלו (הערך, או הדוגמה כשהוא ריק) תופס פחות מחצי ממנו */
 {const cv=document.createElement('canvas').getContext('2d');
  for(const f of [...root.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=file]):not([type=date]):not([type=time]):not([type=range]),textarea.grow,select')].filter(vis)){
   const r=f.getBoundingClientRect(); if(r.width<420) continue;
   const s=getComputedStyle(f); cv.font=s.font||(s.fontSize+' '+s.fontFamily);
   const txt=f.tagName==='SELECT'?((f.options[f.selectedIndex]||{}).text||''):(f.value||f.placeholder||'');
   const tw=Math.max(0,...txt.split('\n').map(x=>cv.measureText(x).width))+parseFloat(s.paddingLeft||0)+parseFloat(s.paddingRight||0)+30;
   if(tw<r.width*0.5) out.push(['warn','שדה רחב בהרבה מהתוכן שלו (ח1)',nm(f)+' «'+(f.getAttribute('aria-label')||(f.labels&&f.labels[0]&&f.labels[0].textContent)||'').trim().slice(0,30)+'» ('+Math.round(r.width)+' נקודות, התוכן '+Math.round(tw)+')'])}}
 const seen=new Set(); return out.filter(x=>{const k=x.join('|'); if(seen.has(k)) return false; seen.add(k); return true}).slice(0,80);
}"""


async def run(path, out, workers=3):
    # OPENHANDS-LAYOUT-WIDTH-PARALLEL-001: הרוחבים רצים במקביל (ברירת מחדל 3), ולא בזה אחר זה.
    # 3 ולא 6: לרץ יש 4 ליבות, ו-2 כבר הוכח (ריצה 52269573576: 4:51 לאודיט). שלושה ממלא את הליבות
    # בלי לרעב את הצילום והמדידה – ראו המסמך WIDTH-PARALLEL (בלי נתיב, כדי שהמסלול המהיר יישאר תקין).
    # התוצאה זהה: כל רוחב נכתב לאותה תיקייה ובאותו סדר, ו-rep נבנה לפי סדר WIDTHS כמו קודם.
    H = html(path); os.makedirs(out, exist_ok=True); rep = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        sem = asyncio.Semaphore(workers)

        async def width_run(w, h, label):
            async with sem:
                recs = []
                os.makedirs(os.path.join(out, str(w)), exist_ok=True)
                for sc in SCREENS:
                    name, act, title = sc[:3]; opt = sc[3] if len(sc) > 3 else {}
                    pg = await b.new_page(viewport={'width': w, 'height': h}, is_mobile=w <= 600, has_touch=w <= 1024, **opt)
                    await pg.clock.set_fixed_time('2026-12-08T10:00:00+02:00')
                    errs = []
                    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    await pg.add_init_script(CHG_OFF)
                    await pg.route('**/*', lambda r: r.fulfill(body=H, content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
                    await pg.goto('https://t.test/app'); await pg.wait_for_timeout(800)
                    await pg.add_style_tag(content=HIDE)
                    issues = []
                    try:
                        await act(pg)
                        await pg.wait_for_timeout(300)
                        issues = await pg.evaluate(CHECK)
                    except Exception as e:
                        issues.append(['error', 'המסך לא נפתח', str(e)[:200]])
                    for e in errs:
                        issues.append(['error', 'שגיאה בדף', e])
                    shot = os.path.join(str(w), name + '.png')
                    full = name in ('tasks', 'contacts', 'home', 'today', 'done', 'search', 'dark-tasks')
                    await pg.screenshot(path=os.path.join(out, shot), full_page=full)
                    recs.append({'width': w, 'device': label, 'screen': name, 'title': title, 'shot': shot, 'issues': issues})
                    await pg.close()
                return recs

        for recs in await asyncio.gather(*(width_run(*x) for x in WIDTHS)):
            rep.extend(recs)
        await b.close()
    json.dump(rep, open(os.path.join(out, 'report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    n_err = sum(1 for r in rep for i in r['issues'] if i[0] == 'error')
    n_warn = sum(1 for r in rep for i in r['issues'] if i[0] == 'warn')
    md = [f'# בדיקת פריסה: {n_err} שגיאות, {n_warn} אזהרות', '']
    for r in rep:
        bad = [i for i in r['issues'] if i[0] != 'info']
        if not bad:
            continue
        md.append(f"## {r['title']} – {r['device']} ({r['width']})")
        md += [f"- {'❌' if i[0] == 'error' else '⚠️'} {i[1]}: {i[2]}" for i in bad]
        md.append('')
    open(os.path.join(out, 'report.md'), 'w', encoding='utf-8').write('\n'.join(md))
    print('\n'.join(md[:400]))
    return n_err


FAULTS = r"""()=>{
 const host=document.querySelector('#view')||document.body;
 const a=document.createElement('input'); a.id='fault-narrow'; a.style.cssText='width:40px'; host.prepend(a);
 const b=document.createElement('button'); b.id='fault-covered'; b.textContent='כפתור מכוסה'; b.style.cssText='position:fixed;top:300px;left:300px;width:120px;height:40px';
 const c=document.createElement('div'); c.id='fault-cover'; c.style.cssText='position:fixed;top:290px;left:290px;width:160px;height:60px;background:#888;z-index:999';
 const d=document.createElement('button'); d.id='fault-offscreen'; d.textContent='מחוץ למסך'; d.style.cssText='position:absolute;top:200px;left:'+(innerWidth+40)+'px';
 document.body.append(b,c,d);
 /* IMP-353: שלוש תקלות נוספות – ✕ אדום מנותק, וטופס שנמתח לכל הרוחב במסך רחב (הרכיב הצף fault-cover כבר למעלה) */
 const x=document.createElement('button'); x.id='fault-redx'; x.textContent='✕'; x.style.cssText='background:#c62828;color:#fff;border-radius:50%;width:24px;height:24px;border:0'; host.prepend(x);
 /* IMP-357: ערך ארוך בשדה צר, ושדה גדל שהגובה שלו נעול */
 const v=document.createElement('input'); v.id='fault-cutval'; v.value='ערך ארוך מאוד שלא נכנס בשדה הצר הזה בכלל'; v.style.cssText='width:120px'; host.prepend(v);
 const g=document.createElement('textarea'); g.id='fault-cutgrow'; g.className='grow'; g.rows=1; g.value='https://t.test/'+'x'.repeat(120); g.style.cssText='width:120px;height:30px;field-sizing:fixed'; host.prepend(g);
 const ph=document.createElement('input'); ph.id='fault-cutph'; ph.placeholder='דוגמה ארוכה מאוד שלא נכנסת בשדה הצר הזה בכלל'; ph.style.cssText='width:120px'; host.prepend(ph);
 const lw=document.createElement('div'); lw.style.cssText='position:relative;width:200px'; lw.innerHTML='<label for="fault-lblover" style="position:absolute;top:4px;right:11px;font-size:11.5px">שם השדה</label><textarea id="fault-lblover" class="grow" rows="1" style="width:200px;padding:6px 10px">ערך</textarea>'; host.prepend(lw);
 const f=document.createElement('div'); f.id='fault-wide'; f.className='cform'; f.textContent='טופס רחב'; f.style.cssText='width:1100px;max-width:none;height:30px'; host.prepend(f);
}"""


async def selftest(path):
    """מוכיח שהבדיקה נכשלת על תקלות שמוכנסות בכוונה (שלוש, ומ-IMP-353 עוד שלוש), ושבלעדיהן היא לא מדווחת עליהן."""
    H = html(path); ok = True
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1280, 800), (390, 844)):
            for inject in (False, True):
                pg = await b.new_page(viewport={'width': w, 'height': h}, is_mobile=w <= 600)
                await pg.add_init_script(CHG_OFF)
                await pg.route('**/*', lambda r: r.fulfill(body=H, content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
                await pg.goto('https://t.test/app'); await pg.wait_for_timeout(800)
                await pg.add_style_tag(content=HIDE)
                await tab(pg, 'כל הפתוחות'); await pg.wait_for_timeout(300)
                if inject:
                    await pg.evaluate(FAULTS); await pg.wait_for_timeout(100)
                got = await pg.evaluate(CHECK)
                txt = '\n'.join(' '.join(map(str, x)) for x in got)
                want = {'שדה צר': 'fault-narrow', 'כפתור מכוסה': 'fault-covered', 'מחוץ למסך': 'fault-offscreen',
                        'רכיב צף על התוכן': 'fault-cover', 'סגירה אדום מנותק': 'fault-redx',
                        'ערך חתוך בשדה': 'fault-cutval', 'ערך חתוך בשדה שגדל': 'fault-cutgrow', 'שם השדה על הערך': 'fault-lblover', 'דוגמה חתוכה בשדה': 'fault-cutph'}
                if w >= 1200: want['תוכן רחב מדי'] = 'fault-wide'
                for what, fid in want.items():
                    hit = any(x[0] == 'error' and fid in x[2] for x in got)
                    if hit != inject:
                        ok = False
                        print(f'❌ בדיקה עצמית {w}: "{what}" ' + ('לא נתפס' if inject else 'דווח בלי תקלה'))
                    elif inject:
                        print(f'✓ בדיקה עצמית {w}: "{what}" נתפס')
                await pg.close()
        await b.close()
    return ok


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        sys.exit(0 if asyncio.run(selftest(sys.argv[1])) else 1)
    n = asyncio.run(run(sys.argv[1], sys.argv[2]))
    sys.exit(1 if n else 0)
