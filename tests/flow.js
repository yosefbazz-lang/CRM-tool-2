// מעבר הלחיצות הכתוב (AGENTS.md 5ג, TEST-PLAN ג.1). כל צעד = פעולה + תוצאה צפויה.
// לחיצה אמיתית בנקודת המרכז של הכפתור; נכשלת אם משהו מכסה אותו, אם הוא מחוץ למסך, או אם יש שגיאה במסוף.
// מורץ מ-tests/flow.py ב-390 וב-1280, בבהיר ובכהה.
window.__flow = async (w, dark) => {
 window.__flowRuns=(window.__flowRuns||0)+1; /* flow.py בודק שהמעבר רץ פעם אחת בדיוק */
 const res=[];
 const sleep=ms=>new Promise(r=>setTimeout(r,ms));
 const TILE='#view section.group li.item.cardrow.tile';
 const TN={fn:'הצעד הבא',fa:'פעולות',fc:'אנשי קשר',fl:'קישורים',fr:'משימות קשורות',ff:'קבצים'};
 const W=window,d=document;
 const vis=e=>{if(!e||!e.isConnected)return false;const r=e.getBoundingClientRect();const c=W.getComputedStyle(e);return r.width>1&&r.height>1&&c.visibility!=='hidden'&&c.display!=='none'&&!e.closest('[hidden]')};
 const q=s=>[...d.querySelectorAll(s)].find(vis)||null,qa=s=>[...d.querySelectorAll(s)].filter(vis);
 const byT=(s,re)=>qa(s).find(e=>re.test(e.textContent.trim()))||null;
 const path=n=>{const o=[];for(let i=0;n&&n!==d.body&&i<5;i++,n=n.parentElement){const c=W.getComputedStyle(n);o.push(n.tagName.toLowerCase()+(n.id?'#'+n.id:'')+((n.className||'').toString().trim()?'.'+(n.className||'').toString().trim().split(/\s+/).slice(0,2).join('.'):'')+(c.position!=='static'?'['+c.position+']':''))}return o.join('<')};
 const real=async(e,wait=350)=>{if(!e)throw new Error('הכפתור לא נמצא');if(!vis(e))throw new Error('הכפתור לא גלוי');e.scrollIntoView({block:'center',inline:'nearest'});await sleep(60);const r=e.getBoundingClientRect();const x=r.left+r.width/2,y=r.top+r.height/2;if(x<0||y<0||x>W.innerWidth||y>W.innerHeight)throw new Error('הכפתור מחוץ למסך');const t=d.elementFromPoint(x,y);if(!t||!(t===e||e.contains(t)||t.contains(e)&&t.tagName!=='BODY')){if(W.__shot)await W.__shot(res.length);throw new Error('הכפתור מכוסה ע"י '+(t?path(t):'כלום')+' · הכפתור '+path(e)+' ב-'+[x,y].map(Math.round)+' · '+(t?JSON.stringify(t.getBoundingClientRect()).replace(/"/g,'').slice(0,90):''))}const o={bubbles:true,cancelable:true,clientX:x,clientY:y,view:W,button:0};for(const k of ['pointerdown','mousedown'])t.dispatchEvent(new (k[0]==='p'?W.PointerEvent:W.MouseEvent)(k,o));if(t.focus)t.focus();for(const k of ['pointerup','mouseup','click'])t.dispatchEvent(new (k[0]==='p'?W.PointerEvent:W.MouseEvent)(k,o));await sleep(wait)};
 const key=(k,el)=>{const t=el||d.activeElement||d.body;const ok=t.dispatchEvent(new W.KeyboardEvent('keydown',{key:k,bubbles:true,cancelable:true}));if(ok&&k==='Enter'&&t.tagName==='INPUT'&&t.form)t.form.requestSubmit()}; /* Enter בשדה שבתוך טופס שולח אותו, כמו בדפדפן */
 const typeIn=(inp,v)=>{if(!inp)throw new Error('השדה לא נמצא');inp.focus();inp.value=v;inp.dispatchEvent(new W.Event('input',{bubbles:true}));inp.dispatchEvent(new W.Event('change',{bubbles:true}))};
 const toastOn=()=>vis(d.getElementById('toast'));
 const undo=()=>real(d.getElementById('toast-undo'),500);
 const step=async(name,expect,fn,check)=>{const e0=W.__errs.length;let ok=false,why='';
  try{await fn();await sleep(250);const c=await check();ok=c===true;why=c===true?'':String(c||'לא קרה')}catch(e){why=String(e&&e.message||e).slice(0,160)}
  const ne=W.__errs.slice(e0);if(ne.length){ok=false;why+=' '+ne.join(' | ')}
  res.push((ok?'✓ ':'✗ ')+name+' → '+expect+(why?' — '+why:''))};
 const tabB=re=>byT('#tabs button',re);
 const allTab=()=>real(tabB(/כל הפתוחות/),500);
 const closeWins=async()=>{for(let i=0;i<4;i++){const x=q('.twin .tw-x');if(!x)break;await real(x,300);const c=byT('.twin .ebar button',/^ביטול|סגור בלי/);if(c)await real(c,300)}};
 const openCard=async(i=0)=>{await allTab();await real(qa(TILE+' .ccat')[i],600)};
 const cardTab=async c=>{const t=q('.twin.tpeek .ttab.'+c);if(t&&t.getAttribute('aria-selected')==='true')return;await real(t,400)};
 const data=li=>W.__get&&li&&li.id?W.__get('tasks',li.id.replace(/^task-/,'')):null; /* בחירת משימה מתאימה מנתוני הבדיקה */
 const pick=f=>qa(TILE).find(li=>{const x=data(li);return x&&f(x)})||null;
 const openPick=async f=>{await closeWins();await allTab();const li=pick(f);if(!li)throw new Error('אין בנתוני הבדיקה משימה מתאימה');await real(li.querySelector('.ccat'),600);return li};
 const cOpen=async c=>{const t=q('#view .cpane .foldbtn.'+c);if(t&&(t.getAttribute('aria-expanded')==='true'||t.getAttribute('aria-selected')==='true'))return;await real(t,400)};
 const cfMsg=()=>{const f=q('.cform');if(!f)return '';const e=[...f.querySelectorAll('*')].find(x=>vis(x)&&/^⚠️/.test(x.textContent.trim()));return e?' · בטופס: '+e.textContent.trim().slice(0,90):' · הטופס עדיין פתוח'};
 const newForm=async()=>{const cb=byT('.cform button',/^ביטול/);if(cb)await real(cb,300);const x=q('#view .csplit.open .cpane>.xclose');if(x)await real(x,300);await real(q('.cbar .btn.primary'),600)};
 const tilesN=()=>qa(TILE).length;

 await step('טעינת הכלי','לשוניות למעלה, בלי שגיאות',async()=>{},()=>qa('#tabs button').length>2||'אין לשוניות');
 if(W.__errs.length)res.push('✗ שגיאות בטעינה: '+W.__errs.join(' | '));

 // חיפוש ראשי
 await step('חיפוש בשורה הראשית: "מזגן"','מופיעות תוצאות חיפוש',async()=>{typeIn(d.getElementById('capture'),'מזגן');await sleep(500)},()=>qa('#cmd-res .ritem').length>0||'אין תוצאות');
 await step('Escape בשורה הראשית','התוצאות נסגרות, הטקסט נשאר',async()=>{key('Escape',d.getElementById('capture'));await sleep(300)},()=>(!qa('#cmd-res .ritem').length&&d.getElementById('capture').value==='מזגן')||'תוצאות: '+qa('#cmd-res .ritem').length);
 await step('Escape שני בשורה הראשית','השדה מתרוקן',async()=>{key('Escape',d.getElementById('capture'));await sleep(300)},()=>d.getElementById('capture').value===''||'נשאר: '+d.getElementById('capture').value);

 // יצירת משימה
 const nn='משימת לחיצה '+w+(dark?'כ':'ב');
 await step('יצירת משימה: הקלדה בשורה הראשית ו-Enter','נפתח חלון עריכה של משימה חדשה',async()=>{typeIn(d.getElementById('capture'),nn);await sleep(300);key('Enter',d.getElementById('capture'));await sleep(900)},()=>!!q('.twin .ebar')||'חלון העריכה לא נפתח');
 await step('משימה חדשה: "שמור"','החלון נסגר והמשימה ברשימה',async()=>{await real(byT('.twin .ebar button',/שמור/),900);await allTab()},()=>(!q('.twin .ebar')&&d.getElementById('view').textContent.includes(nn))||'המשימה לא נשמרה');

 // עריכה ושמירה
 const nt='כותרת לחיצה '+w;
 await step('עריכת משימה: "פתיחה ←"','חלון עריכה נפתח',async()=>{await allTab();await real(q(TILE+' .bopen'),700)},()=>!!q('.twin .ebar')||'לא נפתח');
 for(const c of ['fa','fc','fl','fr','ff']) await step('עריכה: לשונית '+TN[c],'הלשונית נבחרת, תוכן אחד באותו מקום',()=>real(q('.twin .efold .foldbtn.'+c),350),()=>{const t=q('.twin .efold .foldbtn.'+c);const on=t&&(t.getAttribute('aria-expanded')==='true'||t.getAttribute('aria-selected')==='true');if(!on)return 'לא נבחרה';const p=qa('.twin .efold>.cbox');if(p.length!==1)return p.length+' אזורי תוכן';if(t.querySelector('.tx,.xclose'))return 'יש X';return true});
 await step('עריכה: שינוי כותרת ו"שמור"','החלון נסגר והכותרת החדשה ברשימה',async()=>{const inp=q('.twin #edit-text');typeIn(inp,nt);await real(byT('.twin .ebar button',/שמור/),900);await allTab()},()=>(!q('.twin .ebar')&&d.getElementById('view').textContent.includes(nt))||'לא נשמר');
 await step('גרסאות משימה: פתיחה','חלון גרסאות עם לפחות גרסה אחת',async()=>{await real(q(TILE+' .bopen'),700);await real(byT('.twin .ebar button',/גרסאות/),600)},()=>(vis(d.getElementById('verwin'))&&qa('#verwin .verrow, #verwin li, #verwin .ver').length>0)||'אין גרסאות בחלון');
 await step('גרסאות: סגירה','החלון נסגר',async()=>{await real(q('#verwin .verx'),400)},()=>!vis(d.getElementById('verwin'))||'לא נסגר');
 await step('עריכה: "ביטול"','החלון נסגר',async()=>{await real(byT('.twin .ebar button',/ביטול/),500)},()=>!q('.twin .ebar')||'לא נסגר');

 // סיום
 await step('"✓ בוצע" בלי שלב','המשימה יורדת מהרשימה + הודעה עם "בטל"',async()=>{await allTab();window.__n0=tilesN();await real(byT('#view .bdone',/^✓ בוצע$/),600)},()=>(tilesN()===window.__n0-1&&toastOn())||('אריחים '+window.__n0+'→'+tilesN()));
 await step('"בטל" אחרי בוצע','המשימה חוזרת',()=>undo(),()=>tilesN()===window.__n0||('אריחים '+tilesN()));
 await step('"✓ השלב בוצע" במשימה עם שלב','השלב מסומן, המשימה נשארת + "בטל"',async()=>{await allTab();window.__n0=tilesN();const li=pick(x=>(x.stages||[]).filter(s=>!s.done_at).length>=2);if(!li)throw new Error('אין בנתוני הבדיקה משימה עם שני שלבים פתוחים');window.__sid=li.id;await real(li.querySelector('.bdone'),600)},()=>{const x=W.__get('tasks',window.__sid.replace(/^task-/,''));return (tilesN()===window.__n0&&toastOn()&&!!d.getElementById(window.__sid)&&(x.stages||[]).filter(s=>!s.done_at).length>=1)||('אריחים '+window.__n0+'→'+tilesN()+' · '+(d.getElementById('toast-msg')||{}).textContent)});
 await step('"בטל" אחרי השלב','השלב חוזר לפעיל',async()=>{await undo()},()=>!!byT('#view .bdone',/השלב בוצע/)||'השלב לא חזר');
 await step('"✓ בוצע" במשימה חוזרת','המשימה נשארת פתוחה לסבב הבא + "בטל"',async()=>{await allTab();const rep=pick(x=>!!x.repeat);if(!rep)throw new Error('אין משימה חוזרת ברשימה');window.__rid=rep.id;window.__n0=tilesN();window.__rst=JSON.stringify((data(rep)||{}).stages);await real(rep.querySelector('.bdone'),700)},()=>{const x=W.__get('tasks',window.__rid.replace(/^task-/,''));return (toastOn()&&x&&x.status!=='done')||('הפעם הבאה לא נוצרה · '+(x&&x.status)+' · הודעה: '+toastOn()+' · '+(d.getElementById('toast-msg')||{}).textContent)});
 await step('"בטל" אחרי משימה חוזרת','חוזר למצב הקודם',()=>undo(),()=>{const x=W.__get('tasks',window.__rid.replace(/^task-/,''));return (tilesN()===window.__n0&&x&&JSON.stringify(x.stages)===window.__rst)||'אריחים '+tilesN()+' · השלבים לא חזרו'});

 // לשוניות בכרטיס
 await step('פתיחת כרטיס משימה','הכרטיס נפתח',()=>openCard(0),()=>!!q('.twin.tpeek')||'לא נפתח');
 for(const c of ['fn','fa','fc','fl','fr','ff']) await step('כרטיס: לשונית '+TN[c],'נבחרת, התוכן מתחלף באותו מקום, בלי X ובלי מסגרת נפרדת',()=>cardTab(c),()=>{const t=q('.twin.tpeek .ttab.'+c);if(!t||t.getAttribute('aria-selected')!=='true')return 'לא נבחרה';const ar=qa('.twin.tpeek .tarea');if(ar.length!==1)return ar.length+' אזורי תוכן';if(t.querySelector('.tx,.xclose'))return 'יש X';const cs=W.getComputedStyle(ar[0]);if(cs.position==='absolute'||cs.position==='fixed')return 'התוכן צף';if(/auto|scroll/.test(cs.overflowY)&&ar[0].scrollHeight>ar[0].clientHeight+2)return 'פס גלילה פנימי';return true});
 await step('כרטיס: לחיצה על הלשונית הפתוחה','הלשונית נשארת פתוחה, כמו בדפדפן',async()=>{await real(q('.twin.tpeek .ttab.ff'),400)},()=>{const t=q('.twin.tpeek .ttab.ff');return (t&&t.getAttribute('aria-selected')==='true')||'הלשונית נסגרה'});
 // קישורים
 await step('קישורים: "＋ הוסף" ← "קישור חדש"','נפתחת שורת הוספה',async()=>{await cardTab('fl');await real(q('.twin.tpeek .addmenu-btn.lnk-add'),300);await real(byT('.twin.tpeek .addpop button, .addpop button, [role=menuitem]',/קישור חדש/),300)},()=>!!q('.twin.tpeek .lkadd')||'השורה לא נפתחה');
 await step('קישורים: מילוי ו"שמור"','הקישור מופיע ברשימה',async()=>{const ins=qa('.twin.tpeek .lkadd input,.twin.tpeek .lkadd textarea');typeIn(ins[0],'קישור בדיקה');typeIn(ins[1],'https://example.org/x');await real(byT('.twin.tpeek .lkadd button',/שמור/),500)},()=>qa('.twin.tpeek .lnk').some(a=>a.textContent.includes('קישור בדיקה'))||'לא נוסף');
 await step('קישורים: 🗑️ מחיקה','הקישור יורד + "בטל"',async()=>{window.__l0=qa('.twin.tpeek .lnk').length;await real(qa('.twin.tpeek .lkbox .lkdel, .twin.tpeek .lkdel').pop(),500)},()=>(qa('.twin.tpeek .lnk').length===window.__l0-1&&toastOn())||'לא נמחק');
 await step('קישורים: "בטל"','הקישור חוזר',async()=>{await undo();await cardTab('fl')},()=>qa('.twin.tpeek .lnk').length===window.__l0||'לא חזר');
 // קבצים
 await step('קבצים: הוספת קובץ מהמחשב','הקובץ מופיע ברשימה',async()=>{await cardTab('ff');const inp=d.querySelector('.twin.tpeek input[type=file]');if(!inp)throw new Error('אין שדה קובץ');const dt=new W.DataTransfer();dt.items.add(new W.File(['%PDF-1.4 test'],'קובץ-בדיקה.pdf',{type:'application/pdf'}));inp.files=dt.files;inp.dispatchEvent(new W.Event('change',{bubbles:true}));await sleep(900)},()=>d.querySelector('.twin.tpeek').textContent.includes('קובץ-בדיקה')||'לא נוסף');
 await step('קבצים: 🗑️ הוצאה','הקובץ יורד + "בטל"',async()=>{window.__f0=qa('.twin.tpeek .fibox .lrow').length;await real(qa('.twin.tpeek .fibox .lkdel').pop(),500)},()=>(qa('.twin.tpeek .fibox .lrow').length===window.__f0-1&&toastOn())||'לא ירד');
 await step('קבצים: "בטל"','הקובץ חוזר',async()=>{await undo();await cardTab('ff')},()=>qa('.twin.tpeek .fibox .lrow').length===window.__f0||'לא חזר');
 // משימות קשורות
 await step('משימות קשורות: 🗑️ ניתוק','הקשר יורד + "בטל"',async()=>{await openPick(x=>(x.related||[]).length>0);await cardTab('fr');window.__r0=qa('.twin.tpeek .crbox .lkdel').length;if(!window.__r0)throw new Error('אין משימה קשורה בכרטיס הזה');await real(qa('.twin.tpeek .crbox .lkdel')[0],500)},()=>(qa('.twin.tpeek .crbox .lkdel').length===window.__r0-1&&toastOn())||'לא נותק');
 await step('משימות קשורות: "בטל"','הקשר חוזר',async()=>{await undo();await cardTab('fr')},()=>qa('.twin.tpeek .crbox .lkdel').length===window.__r0||'לא חזר');
 // מחיקת משימה
 await step('מחיקת משימה: 🗑️ מחק','המשימה יורדת + "בטל"',async()=>{await closeWins();await allTab();window.__n0=tilesN();await openCard(0);await cardTab('fa');const b=q('.twin.tpeek .trash');if(!b)throw new Error('אין כפתור מחק בלשונית פעולות');await real(b,700)},()=>toastOn()||'אין הודעה');
 await step('מחיקת משימה: התוצאה','יש משימה אחת פחות',async()=>{await allTab()},()=>tilesN()===window.__n0-1||('אריחים '+window.__n0+'→'+tilesN()));
 await step('מחיקת משימה: "בטל"','המשימה חוזרת',async()=>{await undo();await allTab()},()=>tilesN()===window.__n0||'אריחים '+tilesN());
 await closeWins();

 // תפריט עוד, יומן, מצב תיקון, גיבוי, שחזור
 await step('"⚙️ עוד": פתיחה','התפריט נפתח',()=>real(d.getElementById('more-btn'),400),()=>!!q('.morepop')||'לא נפתח');
 await step('"📒 יומן שיפורים"','חלון היומן נפתח עם רשימה',()=>real(d.getElementById('log-btn'),600),()=>(vis(d.getElementById('logwin'))&&d.getElementById('loglist').children.length>0)||'לא נפתח');
 await step('חיפוש ביומן','הרשימה מסתננת',async()=>{window.__g0=qa('#loglist > *').length;typeIn(d.getElementById('logq'),'גיבוי');await sleep(400)},()=>(qa('#loglist > *').length>0&&qa('#loglist > *').length<=window.__g0)||'לא סונן');
 await step('סגירת היומן','החלון נסגר',()=>real(d.getElementById('logwin-x'),400),()=>!vis(d.getElementById('logwin'))||'לא נסגר');
 await step('"💾 גיבוי נתונים"','נשמר קובץ גיבוי',async()=>{await real(d.getElementById('more-btn'),400);await real(d.getElementById('backup-btn'),800)},()=>(W.__dl.length>0||toastOn())||'לא נשמר קובץ');
 await step('"♻️ שחזור מגיבוי" מקובץ בדיקה','נפתח חלון שחזור עם רשימה',async()=>{const tk=[{id:'zz1',num:999,text:'משימה מהגיבוי',status:'open'}];const bk={schema_version:1,app:'crm',tasks:tk,contacts:[]};const inp=d.getElementById('restore-in');const dt=new W.DataTransfer();dt.items.add(new W.File([JSON.stringify(bk)],'b.json',{type:'application/json'}));inp.files=dt.files;inp.dispatchEvent(new W.Event('change',{bubbles:true}));await sleep(800)},()=>(vis(d.getElementById('restwin'))&&d.getElementById('restbody').textContent.trim().length>0)||'החלון לא נפתח');
 await step('שחזור: "ביטול"','החלון נסגר בלי שינוי',async()=>{window.__n0=null;await real(d.getElementById('rest-no'),400)},()=>!vis(d.getElementById('restwin'))||'לא נסגר');
 await step('מצב תיקון: הפעלה','הכלי במצב תיקון',async()=>{const b=d.getElementById('fix-float-btn')||(await real(d.getElementById('more-btn'),400),byT('.morepop button',/מצב תיקון/));await real(b,400)},()=>d.body.classList.contains('fixmode')||'לא הופעל');
 await step('מצב תיקון: Escape','יוצא ממצב תיקון',async()=>{key('Escape');await sleep(300)},()=>!d.body.classList.contains('fixmode')||'נשאר');
 await step('לשונית "להיום"','נבחרת',()=>real(tabB(/להיום/),500),()=>tabB(/להיום/).getAttribute('aria-selected')==='true'||'לא נבחרה');

 // אנשי קשר
 await step('לשונית "אנשי קשר"','רשימת אנשי קשר',()=>real(tabB(/אנשי קשר/),600),()=>qa('#view .crow').length>0||'אין רשימה');
 await step('חיפוש אנשי קשר: "משה"','הרשימה מסתננת',async()=>{window.__c0=qa('#view .crow').length;typeIn(d.getElementById('c-search'),'משה');await sleep(400)},()=>(qa('#view .crow').length>0&&qa('#view .crow').length<window.__c0)||'לא סונן');
 await step('חיפוש אנשי קשר: ✕','חוזרים כולם',()=>real(q('.csearch .csclr'),400),()=>qa('#view .crow').length===window.__c0||'לא חזרו');
 await step('בחירת איש קשר','הפרטים נפתחים',()=>real(qa('#view .crow')[0],600),()=>!!q('#view .cpane')||'לא נפתח');
 for(const b of ['fa','ft']) await step('איש קשר: לשונית '+(b==='fa'?'פעולות':'משימות'),'נבחרת, תוכן אחד, בלי X',()=>real(q('#view .cpane .foldbtn.'+b),400),()=>{const t=q('#view .cpane .foldbtn.'+b);if(!(t&&(t.getAttribute('aria-expanded')==='true'||t.getAttribute('aria-selected')==='true')))return 'לא נבחרה';if(t.querySelector('.tx,.xclose'))return 'יש X';return true});
 await step('עריכת איש קשר: "✏️ ערוך"','הטופס נפתח',async()=>{await cOpen('fa');await real(q('#view .cpane .edbtn'),600)},()=>!!q('.cform')||'לא נפתח');
 await step('עריכת איש קשר: שינוי תפקיד ו"שמור"','הטופס נסגר והתפקיד מוצג',async()=>{typeIn(d.getElementById('c-role'),'תפקיד לחיצה');await real(byT('.cform button',/שמור/),700)},()=>(!q('.cform')&&d.getElementById('view').textContent.includes('תפקיד לחיצה'))||('לא נשמר'+cfMsg()));
 await step('איש קשר חדש: פתיחה','טופס חדש',async()=>{await newForm()},()=>!!q('.cform')||'לא נפתח');
 const cn='אדם בדיקה '+w;
 await step('איש קשר חדש: אדם + קידומת טלפון ו"שמור"','נוסף איש קשר עם הטלפון בקידומת שנבחרה',async()=>{typeIn(d.getElementById('c-name'),cn);const p=d.getElementById('c-phone-pfx');if(!p)throw new Error('אין בורר קידומת');const o=[...p.options].find(o=>/^0\d/.test(o.value));p.value=o.value;p.dispatchEvent(new W.Event('change',{bubbles:true}));window.__pfx=o.value;typeIn(d.getElementById('c-phone'),'1234567');await real(byT('.cform button',/שמור/),800)},()=>{const x=(W.__all?W.__all('contacts'):[]).find(c=>JSON.stringify(c).includes(window.__pfx+'-1234567'));return (!q('.cform')&&!!x&&(x.name||'').includes('אדם בדיקה'))||('לא נשמר כמו שצריך'+(x?' · השם: '+x.name:' · אין איש קשר עם הטלפון')+cfMsg())});
 await step('איש קשר חדש: "🏢 חברה / מחלקה"','שדות חברה ומחלקה במקום שם פרטי ומשפחה',async()=>{await newForm();await real(byT('.cform button, .cform label',/חברה \/ מחלקה/),300)},()=>(!!q('#c-company')&&!q('#c-last'))||'הבורר לא החליף שדות');
 const on='חברת בדיקה'+w;
 await step('חברה: "שמור"','נוספה חברה',async()=>{typeIn(d.getElementById('c-company'),on);await real(byT('.cform button',/שמור/),800)},()=>(!q('.cform')&&d.getElementById('view').textContent.includes(on))||('לא נשמרה'+cfMsg()));
 await step('מחיקת איש קשר: 🗑️ מחק','איש הקשר יורד + "בטל"',async()=>{window.__c0=qa('#view .crow').length;if(!q('#view .cpane'))await real(qa('#view .crow')[0],600);await cOpen('fa');const b=q('#view .cpane .trash');if(!b)throw new Error('אין כפתור מחק');await real(b,600)},()=>(qa('#view .crow').length===window.__c0-1&&toastOn())||'לא נמחק');
 await step('מחיקת איש קשר: "בטל"','איש הקשר חוזר',async()=>{await undo()},()=>qa('#view .crow').length===window.__c0||'לא חזר');
 if(w>600) res.push('· סגירת פרטי איש קשר – לא רלוונטי ב-'+w+': הרשימה והפרטים זה לצד זה, בלי חלון לסגור'); else await step('סגירת פרטי איש קשר','הפרטים נסגרים',async()=>{if(!q('#view .cpane'))await real(qa('#view .crow')[0],600);const x=q('#view .csplit.open .cpane>.xclose');if(!x)throw new Error('אין כפתור סגירה');await real(x,400)},()=>!q('#view .csplit.open .cpane')||'לא נסגר');

 // ג.2: תפריטים קופצים – ליד הכפתור, בתוך המסך, נסגרים בלחיצה בחוץ וב-Esc
 const inView=e=>{const r=e.getBoundingClientRect();return r.left>=-1&&r.top>=-1&&r.right<=W.innerWidth+1&&r.bottom<=W.innerHeight+1};
 const popTest=async(label,openFn,sel,btn)=>{
  await step(label+': נפתח ליד הכפתור ובתוך המסך','התפריט גלוי כולו',openFn,()=>{const p=q(sel);if(!p)return 'לא נפתח';if(!inView(p))return 'יוצא מהמסך';const b=btn();if(b){const a=b.getBoundingClientRect(),r=p.getBoundingClientRect();const gap=Math.max(r.top-a.bottom,a.top-r.bottom,r.left-a.right,a.left-r.right,0);if(gap>40)return 'רחוק מהכפתור '+Math.round(gap)+'px'}return true});
  await step(label+': Esc','התפריט נסגר',async()=>{key('Escape');await sleep(300)},()=>!q(sel)||'נשאר פתוח');
  await step(label+': לחיצה בחוץ','התפריט נסגר ולא נשאר צף',async()=>{await openFn();const t=d.querySelector('header')||d.body;t.dispatchEvent(new W.PointerEvent('pointerdown',{bubbles:true,clientX:5,clientY:5}));t.dispatchEvent(new W.MouseEvent('mousedown',{bubbles:true,clientX:5,clientY:5}));t.dispatchEvent(new W.MouseEvent('click',{bubbles:true,clientX:5,clientY:5}));await sleep(300)},()=>!q(sel)||'נשאר פתוח');
 };
 await closeWins();
 await popTest('תפריט "עוד"',()=>real(d.getElementById('more-btn'),400),'.morepop',()=>d.getElementById('more-btn'));
 await popTest('תפריט "＋ הוסף" בקישורים',async()=>{if(!q('.twin.tpeek'))await openCard(0);await cardTab('fl');await real(q('.twin.tpeek .addmenu-btn.lnk-add'),300)},'.addpop',()=>q('.twin.tpeek .addmenu-btn.lnk-add'));
 await closeWins();

 // ג.2: גלילה בתוך חלונות – תוכן ארוך נגיש, בלי פס כפול, הדף מאחור לא זז, בלי קפיצה במעבר לשונית
 const scrollers=root=>[root,...root.querySelectorAll('*')].filter(e=>{if(!vis(e))return false;const c=W.getComputedStyle(e);return /auto|scroll/.test(c.overflowY)&&e.scrollHeight>e.clientHeight+2});
 const scrollTest=async(label,openFn,rootSel)=>{
  await step(label+': גלילה עד הסוף ובחזרה','התוכן כולו נגיש, פס גלילה אחד, הדף מאחור לא זז',openFn,async()=>{const root=q(rootSel);if(!root)return 'החלון לא נפתח';const s=scrollers(root);if(s.length>1)return s.length+' פסי גלילה בתוך החלון';const pg0=(d.scrollingElement||d.documentElement).scrollTop;const el=s[0]||root;el.scrollTop=el.scrollHeight;await sleep(200);if(el.scrollTop+el.clientHeight<el.scrollHeight-2)return 'הסוף לא נגיש';const last=[...root.querySelectorAll('button,input,textarea,select,a')].filter(vis).pop();if(last&&!inView(last)&&!(W.innerHeight<last.getBoundingClientRect().bottom&&el===root))return 'הרכיב האחרון לא גלוי בסוף הגלילה';el.scrollTop=0;await sleep(150);if(el.scrollTop!==0)return 'לא חוזר למעלה';const pg1=(d.scrollingElement||d.documentElement).scrollTop;if(Math.abs(pg1-pg0)>1)return 'הדף מאחור זז';return true});
 };
 await scrollTest('כרטיס משימה',async()=>{await openCard(0);await cardTab('fc')},'.twin.tpeek');
 await step('כרטיס משימה: מעבר לשונית לא מקפיץ את הגלילה','מיקום הגלילה של הדף נשאר',async()=>{window.__y0=(d.scrollingElement||d.documentElement).scrollTop;await cardTab('ff');await cardTab('fl')},()=>Math.abs((d.scrollingElement||d.documentElement).scrollTop-window.__y0)<=1||'הדף קפץ');
 await closeWins();
 await scrollTest('חלון עריכה',async()=>{await allTab();await real(q(TILE+' .bopen'),700)},'.twin');
 await step('חלון עריכה: סגירה ב-Esc','החלון נסגר',async()=>{key('Escape');await sleep(400);const c=byT('.twin .ebar button',/^ביטול|סגור בלי/);if(c)await real(c,300)},()=>!q('.twin .ebar')||'לא נסגר');
 await closeWins();
 return res;
};
