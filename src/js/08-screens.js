/* IMP-276 (I-040J.7, RMG-67.3ג): עמידות לשגיאה – תקלה במשימה אחת לא מעלימה את שאר המסך. במקומה כרטיס קטן (TSK-59), ופס הודעה בשורת השגיאה (BOX-6) כשנכשל חלק גדול.
   השגיאה עצמה נזרקת שוב מחוץ לציור (setTimeout), כדי שתופיע בקונסול ובבדיקות. לא משנה נתונים. */
const FAIL_BANNER='חלק מהמסך לא הוצג בגלל תקלה. שאר הכלי עובד. אם זה חוזר – צלם את המסך ושלח.';
function reportErr(e){setTimeout(()=>{throw e},0)}
function failNote(t,tag){return el(tag,{class:'failitem'},'⚠️ משימה '+(t&&t.num?'#'+t.num+' ':'')+'– לא הוצגה בגלל תקלה. שאר המשימות תקינות.')}
function safeItem(t,opts){try{return itemView(t,opts)}catch(e){reportErr(e);return failNote(t,'li')}}
function safePart(f){try{f()}catch(e){reportErr(e);showBanner(FAIL_BANNER)}}
/* PERF-LIST-001: ציור במנות – 80 ראשונים מיד, השאר בפריימים הבאים. המראה והסדר זהים;
   ב-1,000 משימות הציור המלא בבת אחת חרג מ-400 מ"ש (PR182). פריט פתוח תמיד במנה הראשונה. */
function appendChunked(ul,items,opts){
  let i=0; const must=items.findIndex(t=>t.id===openId||t.id===peekId);
  const step=()=>{ if(i&&!ul.isConnected) return;
    const end=Math.min(items.length,Math.max(i+80,must>=i?must+1:0));
    const frag=document.createDocumentFragment();
    for(;i<end;i++) frag.append(safeItem(items[i],opts));
    ul.append(frag);
    if(i<items.length) requestAnimationFrame(step); };
  step(); return ul;
}
function group(title,items,opts={},cls=''){
  if(!items.length) return null;
  return el('section',{class:'group'},el('h2',{class:cls},title+' · '+items.length),appendChunked(el('ul',{}),items,opts));
}
function empty(title,body){return el('div',{class:'empty'},el('strong',{},title),body)}

function renderSearch(v){
  const q=norm(query);
  const cs=contacts.filter(c=>contactMatch(c,q));
  const n=q.replace(/^#/,'');
  /* IMP-358 (דוח הבודק הנוסף על 285): גם החיפוש הראשי – אליו מגיעים בלחיצה על איש קשר בתוצאות – מציג את המשימות של איש קשר שהשם שלו מתאים, כמו שדה היצירה */
  const ts=tasks.filter(taskHit(q,n))
    .sort((a,b)=>(String(b.num)===n)-(String(a.num)===n));
  v.append(el('div',{class:'results-head'},
    el('span',{},'תוצאות חיפוש: '+(cs.length+ts.length)),
    el('button',{class:'btn ghost',type:'button',onclick:()=>{query='';document.getElementById('search').value='';render()}},'נקה חיפוש')));
  if(!cs.length&&!ts.length){v.append(empty('לא נמצא דבר','נסה מילה אחרת, או חלק משם.'));return}
  if(cs.length) v.append(el('section',{class:'group sgroup'},el('h2',{},'אנשי קשר · '+cs.length),...cs.map(c=>editContact===c.id?contactForm(c):searchCard(c))));
  const g1=group('פתוחות',ts.filter(t=>t.status!=='done').sort(byDue)); if(g1){g1.classList.add('sgroup');v.append(g1)}
  const g2=group('הסתיימו',ts.filter(t=>t.status==='done')); if(g2){g2.classList.add('sgroup');v.append(g2)}
}

let briefAuto=true;
let briefOpen=(()=>{try{return localStorage.getItem('brief-open')||''}catch(_){return ''}})();
let syncMeta=null, syncBusy=false, syncStart=null, syncPrev=null, syncTimer=null;
function syncLabel(){
  if(syncBusy) return 'בודק עכשיו… (התחיל '+pad(syncStart.getHours())+':'+pad(syncStart.getMinutes())+', לוקח כ-3–6 דקות)';
  const m=syncMeta; if(!m||!m.last_run) return 'נבדק לאחרונה: עדיין לא נרשם';
  const d=new Date(m.last_run); const ds=ymd(d); const hm=pad(d.getHours())+':'+pad(d.getMinutes());
  const day=ds===today()?'היום':(ds===addDays(-1)?'אתמול':d.getDate()+'.'+(d.getMonth()+1));
  return 'נבדק לאחרונה: '+day+' '+hm+' ('+(m.mode==='manual'?'ידנית':'אוטומטית')+')';
}
/* IMP-279 (BOX-55): תזכורת לגיבוי (RMG-69.1) – כשעברו 7 ימים מהגיבוי האחרון, או שעוד לא נשמר גיבוי, פס במסך הראשון עם "גיבוי עכשיו".
   התאריך נשמר ב-meta/backup (שדה חדש, לא רכיב מוגן). בלי גיבוי אוטומטי. בלי מאגר (תצוגה מקדימה) – לא מוצג. */
let lastBackup=null, bkKnown=false, bkAutoErr=null, lastDrive=null; /* IMP-342: lastDrive – הגיבוי האחרון לדרייב בלבד (לא הורדה ידנית) */
/* IMP-341: קבצים מצורפים גדולים מדי לגיבוי האוטומטי (meta/filebackup, st:'big') – רק כאלה שעדיין מצורפים למשימה */
let fbRec={};
/* ג4 (בקשת היזם 16, BOX-5): כרטיס איש קשר בתוצאות החיפוש – לחיצה על הכרטיס (לא על כפתור או קישור בתוכו) פותחת אותו במסך אנשי הקשר */
function searchCard(c){ const k=contactCard(c,{manage:true}); k.classList.add('cgo'); k.title='פתיחת '+c.name+' באנשי קשר';
  k.addEventListener('click',e=>{if(e.target.closest('button,a,input,textarea,select,label,summary'))return;
    tab='contacts';cSel=c.id;cDrawer=true;personFilter=null;searchFilter=null;query='';document.getElementById('search').value='';openId=null;peekId=null;render();
    setTimeout(()=>{const r=document.getElementById('crow-'+c.id);if(r)r.scrollIntoView({block:'nearest'})},50)});
  return k }
function bigNote(){ const ids=new Set(); for(const t of tasks) for(const f of (t.files||[])) if(f&&f.id&&fbRec[f.id]&&fbRec[f.id].st==='big') ids.add(f.id);
  const n=ids.size; return n?' · 📎 '+(n===1?'קובץ גדול אחד':n+' קבצים גדולים')+' לא בגיבוי – להעלות לדרייב ידנית':'' }
function backupDue(){ if(!db||!bkKnown) return 0; if(!lastBackup) return -1;
  const d=Math.floor((Date.now()-Date.parse(lastBackup))/864e5); return d>=2?d:0 } /* IMP-299: אזהרה אחרי יומיים (היה 7), כי יש גיבוי יומי אוטומטי */
function bkLabel(){ if(!db||!bkKnown) return ''; if(!lastBackup) return '💾 גיבוי אחרון: עוד לא';
  const d=Math.round((Date.parse(today())-Date.parse(ymd(new Date(lastBackup))))/864e5);
  return '💾 גיבוי אחרון: '+(d<=0?'היום':d===1?'אתמול':'לפני '+d+' ימים') }
function backupBar(){ const d=backupDue(); if(!d&&!bkAutoErr) return null; /* IMP-342: כשל בגיבוי לדרייב מוצג מיד, גם כשהגיבוי האחרון (הורדה ידנית) מהיום */
  return el('div',{class:'bkbar',role:'status'},el('span',{},(d<0?'💾 עוד לא נשמר גיבוי של הנתונים.':d?'💾 עברו '+d+' ימים מהגיבוי האחרון.':'💾')+(bkAutoErr?' הגיבוי האוטומטי לדרייב לא הצליח.':'')),
    el('button',{class:'bkgo',type:'button',onclick:()=>{const x=document.getElementById('backup-btn'); x&&x.click()}},'גיבוי עכשיו')) }
function renderBrief(){
  const w=document.getElementById('bwrap'), b=document.getElementById('brief');
  if(!loaded||tab!=='home'||query.trim()){w.hidden=true;return} /* IMP-231: רק בלשונית "מה מחכה לך" */
  w.hidden=false;
  const sync=document.getElementById('bsync'), ms=document.getElementById('mail-sync');
  if(ms&&ms.parentElement!==sync) sync.prepend(ms);
  document.getElementById('last-sync').textContent=syncLabel();
  /* IMP-299 (HDR-64): "💾 גיבוי אחרון" תמיד במסך הראשון; אדום אחרי יומיים */
  let lb=document.getElementById('last-backup'); if(!lb){lb=el('span',{class:'blast lbk',id:'last-backup'}); sync.append(lb)}
  lb.textContent=bkLabel()+(bkLabel()?bigNote():''); lb.classList.toggle('late',backupDue()!==0);
  lb.hidden=backupDue()!==0; /* IMP-337 (HDR-64): כשפס הגיבוי האדום (BOX-55) מוצג – השורה מוסתרת, כדי שהאזהרה לא תופיע פעמיים */
  /* S-201 (IMP-201): המסך הראשון בכרטיסים – מועד אחרון / הגיע הזמן / השבוע (שיטת הסידור, 22/11) */
  const t0=today(), wk=addDays(7), tm=addDays(1);
  const opn=open().filter(t=>t.status!=='inbox');
  const dl=opn.filter(t=>t.deadline&&t.deadline<=wk).sort((a,c)=>a.deadline.localeCompare(c.deadline));
  const inDl=new Set(dl.map(t=>t.id));
  const now=opn.filter(t=>!inDl.has(t.id)&&t.due&&t.due<=t0).sort(byDue);
  const week=opn.filter(t=>!inDl.has(t.id)&&t.due&&t.due>t0&&t.due<=wk).sort(byDue);
  const nodate=opn.filter(t=>!t.due&&!inDl.has(t.id)).sort((a,c)=>(a.num||0)-(c.num||0));
  const laterN=opn.filter(t=>t.due&&t.due>wk&&!inDl.has(t.id)).length;
  const inb=inbox().sort((a,c)=>(a.num||0)-(c.num||0));
  /* IMP-231: בלי מעבר אוטומטי ל"להיום" – המסך הראשון הוא לשונית משלו */
  const goTab=id=>{tab=id;personFilter=null;searchFilter=null;query='';document.getElementById('search').value='';openId=null;render();document.getElementById('tabs').scrollIntoView({behavior:'smooth',block:'start'})};
  const toggle=k=>{briefOpen=briefOpen===k?'':k;try{localStorage.setItem('brief-open',briefOpen)}catch(_){};render()};
  const row=(t,extra)=>el('div',{class:'brow'},el('button',{class:'blink',type:'button','aria-label':'פתיחת משימה #'+t.num+' '+t.text,onclick:()=>openTask(t)},el('span',{class:'bnum'},'#'+t.num),' ',el('bdi',{dir:'rtl'},t.text)),extra?el('span',{class:'d'},extra):null);
  /* IMP-322: סוג, הצעד הבא והעדכון האחרון – אותם כללים כמו בכרטיס (01-rules.js). IMP-205, IMP-259: "מול ... · עבור ..." – whoOf(t) */
  const kindOf=RULES.kindOf, KN=RULES.KIND_NAMES, nextOf=RULES.nextStep, lastOf=RULES.lastNote;
  const WD=['ראשון','שני','שלישי','רביעי','חמישי','שישי','שבת'];
  const tagOf=(t,k)=>{
    if(t.deadline&&inDl.has(t.id)) return ['t-late','מועד אחרון '+shortD(t.deadline)];
    if(t.due<t0) return ['t-late','באיחור מ-'+shortD(t.due)];
    if(t.due===t0) return ['t-now',k==='follow'?'לבדוק היום':'היום'];
    if(t.due===tm) return ['','מחר '+shortD(t.due)];
    return ['',WD[parse(t.due).getDay()]+' '+shortD(t.due)]};
  const card=t=>{const k=kindOf(t), [tc,tt]=tagOf(t,k), nx=nextOf(t), ls=lastOf(t);
    return el('div',{class:'bcard k-'+k,id:'bcard-'+t.id},
      el('div',{class:'btop'},el('div',{},catEl('bcat','',[KN[k],t.list,'#'+t.num].filter(Boolean).join(' · '),k),el('div',{class:'bttl'},el('bdi',{dir:'rtl'},titleOf(t)))),el('span',{class:'btag '+tc},tt)),
      el('div',{class:'bnext'+(nx?'':' none')},el('b',{},'הצעד הבא: '),nx||'עוד לא נקבע'),
      el('div',{class:'bfootc'},el('span',{class:'blastl',title:ls},ls),el('span',{class:'bends'},doneBtn(t),el('button',{class:'bopen',type:'button','aria-label':'פתיחת משימה #'+t.num+' '+t.text,onclick:()=>openTask(t)},'פתיחה ←'))))};
  const G=[{k:'dl',cls:'g-late',name:'מועד אחרון בעוד 7 ימים או פחות',list:dl},{k:'now',cls:'g-late',name:'הגיע הזמן',list:now},{k:'week',cls:'g-wait',name:'השבוע',list:week}];
  const groups=G.filter(g=>g.list.length).map(g=>el('div',{class:'bgrp '+g.cls},el('div',{class:'bgh'},g.name+' · '+g.list.length),el('div',{class:'bcards'},...g.list.map(t=>{try{return card(t)}catch(e){reportErr(e);return failNote(t,'div')}}))));
  const fb=(k,label,n,act)=>el('button',{type:'button','aria-expanded':act?null:String(briefOpen===k),onclick:act||(()=>toggle(k))},label+' · '+n+(act?' ←':(briefOpen===k?' ▾':' ▸')));
  const foot=el('div',{class:'bfoot'},fb('inb','למיון',inb.length,()=>goTab('inbox')),fb('nodate','בלי תאריך',nodate.length),fb('later','בהמשך',laterN,()=>goTab('all')));
  const D={nodate:{cls:'g-wait',name:'בלי תאריך',list:nodate,more:'all'}};
  const og=D[briefOpen];
  const drop=og?el('div',{class:'bgrp bdrop '+og.cls},el('div',{class:'bgh',style:'margin-top:0'},og.name+' · '+og.list.length+' ▾'),
      ...(og.list.length?og.list.map(t=>row(t)):[el('div',{class:'small-hint',style:'margin:0'},'אין כרגע.')]),
      el('button',{class:'bmore',type:'button',onclick:()=>goTab(og.more)},'לכל המשימות בלשונית ←')):null;
  /* IMP-310, HDR-65: ריבועי סיכום בראש המסך הראשון (חלק 3 מהעיצוב של Lovable) – דורש טיפול / ממתין למיון / בלי תאריך.
     היזם, 10/12/2026: בחר "ב: כמו ב-Lovable". לחיצה: דורש טיפול → החלק הראשון במסך; ממתין למיון → לשונית "למיון"; בלי תאריך → פותח את הרשימה בתחתית. */
  const tile=(cls,ic,n,label,fn)=>el('button',{type:'button',class:'btile '+cls+(n?'':' zero'),'aria-label':label+': '+n,onclick:fn},el('span',{class:'ti','aria-hidden':'true'},ic),el('span',{class:'tn'},String(n)),el('span',{class:'tl'},label));
  const tiles=el('div',{class:'btiles'},
    tile('red','⏰',dl.length+now.length,'דורש טיפול',()=>{const g=b.querySelector('.bgrp');g&&g.scrollIntoView({behavior:'smooth',block:'start'})}),
    tile('org','📥',inb.length,'ממתין למיון',()=>goTab('inbox')),
    tile('gry','🗂️',nodate.length,'בלי תאריך',()=>{if(briefOpen!=='nodate')toggle('nodate');const d=document.querySelector('#brief .bdrop');d&&d.scrollIntoView({behavior:'smooth',block:'start'})}));
  b.replaceChildren(...[backupBar(),tiles,...groups,groups.length?null:el('div',{class:'small-hint',style:'margin:0'},'אין משימות לשבוע הקרוב.'),foot,drop,document.getElementById('mail-sync-msg')].filter(Boolean));
}
/* IMP-214 (TSK-2): פתיחה או סגירה של משימה לא מזיזה אותה במסך. כשנפתחת משימה וחלון עריכה של משימה אחרת מעליה נסגר, הדף נגלל כך שהמשימה שנלחצה נשארת במקום (LVB-5, 1) */
function keepRow(id,fn){
  const e=document.getElementById('task-'+id); const top=e?e.getBoundingClientRect().top:null;
  fn();
  if(top==null) return; const e2=document.getElementById('task-'+id); if(!e2) return;
  if(e2.closest('.twin')) return; /* IMP-253, WIN-10: משימה שנפתחה בחלון – הדף לא זז */
  const d=e2.getBoundingClientRect().top-top; if(Math.abs(d)>1) window.scrollBy(0,d);
}
/* IMP-231: שורת הלשוניות למעלה, מעל "מה מחכה לך" (קודם: מתחת לו, כ-1,300 נקודות מראש הדף) */
{const tb=document.getElementById('tabs'),bw=document.getElementById('bwrap'); if(tb&&bw) bw.parentElement.insertBefore(tb,bw);}
function render(){
  if(tab!=='inbox') document.body.style.minHeight=''; /* IMP-222 */
  try{safePart(renderMain);safePart(taskWin) /* IMP-253, WIN-10; IMP-276 */}finally{attachAsk();capBtn() /* IMP-206 */}
}
/* IMP-253, WIN-10 (Issue #1): משימה פתוחה – בחלון מעל הרשימה. הרשימה נשארת במקומה (הכרטיס עצמו נשאר בה, סגור), והדף לא זז.
   היזם 01/12/2026: "כאשר לוחצים על משימה כל המסך נגלל במקום לפתוח חלון"; על ההצעה: "כן, בחלון". */
escBubble(5,e=>{if(e.defaultPrevented||document.querySelector('.xask'))return; {const d=document.querySelector('.fdd.open'); if(d&&d._close){e.preventDefault(); d._close(); return}} if(document.querySelector('#view .twin.is-min'))return; const x=document.querySelector('#view .twin li.item.editing>.xclose'); if(x){e.preventDefault(); x.click(); return} const px=document.querySelector('#view .twin.tpeek .tw-x'); if(px){e.preventDefault(); px.click()}}); /* IMP-340: גם חלון הכרטיס */ /* IMP-253, WIN-10: Escape סוגר את החלון (עם "לשמור?" אם שונה משהו) */
/* IMP-254, WIN-11: חלון "כמו בווינדוס" – פס כותרת עם שם המשימה ו-─ ☐ ✕; גוררים את הפס להזזה, מושכים את הפינה לשינוי גודל; בטלפון – מסך מלא.
   היזם, 01/12/2026: "זה נפתח במקום אבל 'זה לא זה'... זה לא נפתח כמו בווינדוס"; בחירה: "א. חלון עם פס כותרת". */
const twS={x:null,y:null,w:null,h:null,max:false,min:false};
function taskWin(){
  /* IMP-340 (BOX-63): אותו חלון גם לכרטיס המלא של אריח שנלחץ (peekId), בלי עריכה; "פתיחה ←" בתוכו עובר לעריכה */
  if(openId) peekId=null; /* עריכה נפתחה – חלון הכרטיס לא חוזר אחריה */
  const peek=!!peekId, wid=openId||peekId;
  const old=document.querySelector('.twin-body'), st=old?old.scrollTop:0, same=old&&old.closest('.twin-box').dataset.id===wid;
  document.querySelectorAll('.twin').forEach(e=>e.remove()); document.documentElement.classList.remove('twin-on');
  if(!wid) return; const li=document.getElementById('task-'+wid);
  if(!li||(peek?!li.classList.contains('cardrow')||li.classList.contains('tile'):!li.classList.contains('editing'))){if(peek) peekId=null; return}
  const t=tasks.find(x=>x.id===wid); if(!t){if(peek) peekId=null; return}
  if(!same) twS.min=false;
  /* IMP-262 (TSK-40, BOX-38, TSK-2): כשהמשימה נפתחת בחלון – מה שפתוח בכרטיס שלה נסגר (היזם 01/12: "...ונפתחת המשימה זה לא סוגר אותו") */
  if(!peek) closeCardTabs(openId);
  const id=wid, o0=openId, p0=peekId; let ph=null; openId=null; peekId=null; try{ph=itemView(t,{inboxMode:t.status==='inbox'&&tab==='inbox'})}catch(e){ph=null}finally{openId=o0; peekId=p0}
  if(ph){ph.id='task-'+id+'-bg'; ph.classList.add('twin-ph'); ph.setAttribute('aria-hidden','true'); ph.inert=true; li.replaceWith(ph)} else li.remove();
  const phone=NARROW.matches;
  const close=peek?()=>{peekId=null; render()}:()=>{const x=li.querySelector(':scope>.xclose'); x&&x.click()};
  const tb=(cls,txt,label,fn)=>el('button',{class:'twin-b '+cls,type:'button','aria-label':label,title:label,onclick:e=>{e.stopPropagation();fn()}},txt);
  const bMin=tb('tw-min','─',twS.min?'שחזר את החלון':'מזער את החלון',()=>{twS.min=!twS.min;apply()});
  const bMax=phone?null:tb('tw-max',twS.max?'❐':'☐',twS.max?'החזר לגודל הקודם':'הגדל למסך מלא',()=>{twS.max=!twS.max;twS.min=false;apply()});
  const bX=tb('tw-x','✕',peek?'סגור':'סגור את המשימה',close);
  const bar=el('div',{class:'twin-bar'},el('span',{class:'twin-ttl'},el('b',{},'#'+(t.num||'')),' ',peek?'':el('bdi',{dir:'rtl'},titleOf(t))) /* IMP-348: בחלון הכרטיס הנושא כבר כתוב בכרטיס – לא פעמיים */,el('span',{class:'twin-btns'},bMin,bMax,bX));
  const body=el('div',{class:'twin-body'},el('ul',{class:'twin-ul'},li));
  { const ul=body.firstChild; /* IMP-352: חלון צר (עד 720) – לשוניות בסמל בלבד; במחלקה ולא ב-container, כדי שרשימות צפות בחלון לא ייחתכו */
    if(window.ResizeObserver) new ResizeObserver(es=>{for(const e of es) ul.classList.toggle('tw-narrow',e.contentRect.width<=720)}).observe(ul); }
  hintIcons(body); /* IMP-309, EDT-89 */
  const box=el('div',{class:'twin-box',role:'dialog','aria-modal':'true','aria-label':'משימה #'+(t.num||'')+' '+(t.text||''),'data-id':id},bar,body);
  const w=el('div',{class:'twin'+(peek?' tpeek':'')},box);
  if(peek) w.addEventListener('click',e=>{if(e.target===w) close()}); /* IMP-340: לחיצה מחוץ לחלון הכרטיס סוגרת אותו */
  function apply(){
    const vw=innerWidth, vh=innerHeight;
    w.classList.toggle('is-min',twS.min); w.classList.toggle('is-max',!twS.min&&(twS.max||phone));
    document.documentElement.classList.toggle('twin-on',!twS.min);
    bMin.title=bMin.ariaLabel=twS.min?'שחזר את החלון':'מזער את החלון';
    if(bMax){bMax.textContent=twS.max?'❐':'☐'; bMax.title=bMax.ariaLabel=twS.max?'החזר לגודל הקודם':'הגדל למסך מלא'}
    if(twS.min||twS.max||phone){box.style.cssText=''; return}
    if(twS.w==null){twS.w=Math.min(860,vw-32); twS.h=Math.min(Math.round(vh*.9),vh-24); twS.x=Math.round((vw-twS.w)/2); twS.y=Math.round(vh*.04)}
    twS.w=Math.min(twS.w,vw-8); twS.h=Math.min(twS.h,vh-8);
    twS.x=Math.max(8-twS.w+120,Math.min(twS.x,vw-120)); twS.y=Math.max(0,Math.min(twS.y,vh-40)); /* פס הכותרת נשאר תמיד על המסך */
    box.style.cssText='left:'+twS.x+'px;top:'+twS.y+'px;width:'+twS.w+'px;'+((peek&&!twS.fixH)?'max-height:':'height:')+twS.h+'px'; /* IMP-348: חלון הכרטיס בגובה התוכן, בלי שטח ריק, עד ששינו את גודלו ביד */
  }
  /* גרירה בפס הכותרת; לחיצה כפולה – מסך מלא / חזרה */
  bar.addEventListener('pointerdown',e=>{if(phone||twS.max||twS.min||e.button!==0||e.target.closest('button'))return; e.preventDefault();
    const sx=e.clientX, sy=e.clientY, ox=twS.x, oy=twS.y; bar.setPointerCapture(e.pointerId); w.classList.add('drag');
    const mv=ev=>{twS.x=ox+ev.clientX-sx; twS.y=oy+ev.clientY-sy; apply()};
    const up=()=>{bar.removeEventListener('pointermove',mv); bar.removeEventListener('pointerup',up); bar.removeEventListener('pointercancel',up); w.classList.remove('drag')};
    bar.addEventListener('pointermove',mv); bar.addEventListener('pointerup',up); bar.addEventListener('pointercancel',up)});
  bar.addEventListener('dblclick',e=>{if(phone||e.target.closest('button'))return; if(twS.min){twS.min=false}else twS.max=!twS.max; apply()});
  /* IMP-256, WIN-12: שינוי גודל – ידיות בכל הקצוות והפינות (כמו בווינדוס); אפשר להגדיל ולהקטין. הגודל נשמר לפתיחה הבאה.
     (קודם: resize של הדפדפן – לא מקטין מתחת לגודל ההתחלתי, ו-ResizeObserver הגדיל את החלון בכל גרירה) */
  if(!phone) for(const d of ['n','s','e','w','ne','nw','se','sw']){
    const g=el('div',{class:'twin-g g-'+d,'aria-hidden':'true'}); box.append(g);
    g.addEventListener('pointerdown',e=>{if(twS.max||twS.min||e.button!==0)return; e.preventDefault(); e.stopPropagation();
      if(!twS.fixH){twS.h=Math.round(box.getBoundingClientRect().height); twS.fixH=true}
      const sx=e.clientX, sy=e.clientY, o={...twS}; g.setPointerCapture(e.pointerId); w.classList.add('drag');
      const MW=360, MH=200;
      const mv=ev=>{const dx=ev.clientX-sx, dy=ev.clientY-sy;
        if(d.includes('e')) twS.w=Math.max(MW,o.w+dx);
        if(d.includes('w')){const nw=Math.max(MW,o.w-dx); twS.x=o.x+o.w-nw; twS.w=nw}
        if(d.includes('s')) twS.h=Math.max(MH,o.h+dy);
        if(d.includes('n')){const nh=Math.max(MH,o.h-dy); twS.y=o.y+o.h-nh; twS.h=nh}
        apply()};
      const up=()=>{g.removeEventListener('pointermove',mv); g.removeEventListener('pointerup',up); g.removeEventListener('pointercancel',up); w.classList.remove('drag')};
      g.addEventListener('pointermove',mv); g.addEventListener('pointerup',up); g.addEventListener('pointercancel',up)});
  }
  document.getElementById('view').append(w); apply();
  if(same) body.scrollTop=st;
  requestAnimationFrame(()=>fitTabs()); /* IMP-340: בחלון – הלשונית הפתוחה נראית גם בטלפון (אחרי שהחלון קיבל את גודלו) */
}
function renderMain(){
  safePart(renderBrief); /* IMP-276 */
  {const ab=document.getElementById('ask-btn'); if(ab) ab.hidden=!sampleFn||askMode;}
  const tabsEl=document.getElementById('tabs'); tabsEl.replaceChildren();
  const counts={home:open().filter(t=>t.status!=='inbox'&&((t.deadline&&t.deadline<=addDays(7))||(t.due&&t.due<=today()))).length,today:todayItems().length,inbox:inbox().length,all:open().length,done:tasks.filter(t=>t.status==='done').length,contacts:contacts.length};
  for(const t of TABS){
    tabsEl.append(el('button',{class:'tab',role:'tab',id:'tab-'+t.id,'aria-selected':String(!query&&tab===t.id),onkeydown:e=>{if(e.key==='Enter')e.preventDefault()} /* PR219-NEG3 זמני */,onclick:()=>{tab=t.id;personFilter=null;searchFilter=null;openId=null;peekId=null;editContact=null;cDrawer=false;query='';document.getElementById('search').value='';try{localStorage.setItem('tab',tab)}catch(e){}render()}},
      tabIco(t),t.label,el('span',{class:'count'+((t.id==='inbox'&&counts.inbox)||(t.id==='today'&&counts.today)?' hot':'')},String(counts[t.id]))));
  }
  const v=document.getElementById('view'); v.replaceChildren();
  v.hidden=loaded&&tab==='home'&&!query.trim(); if(v.hidden) return; /* IMP-231 */
  if(!loaded){v.append(empty('טוען את המשימות…',''));return}
  if(query.trim()){renderSearch(v);return}
  const t0=today();
  if(tab==='inbox'){
    const items=inbox().sort((a,b)=>(a.created||'').localeCompare(b.created||''));
    if(!items.length) v.append(empty('אין משימות למיון','כל משימה שעולה לך, ממייל, מפתק או מהזיכרון, כתוב אותה בשדה למעלה.'));
    else v.append(group('ממתינות למיון',items,{inboxMode:true}));
  } else if(tab==='today'){
    const items=todayItems().sort(byDue);
    const tomorrow=open().filter(t=>t.due===addDays(1));
    if(!items.length&&!tomorrow.length) v.append(empty('אין משימות להיום','משימות שתקבע להן את התאריך של היום יופיעו כאן.'));
    v.append(...[group('מנדנד כל יום עד שתטפל',items.filter(t=>t.nag),{},'late'),group('באיחור',items.filter(t=>!t.nag&&t.due<t0),{},'late'),group('היום',items.filter(t=>!t.nag&&t.due===t0)),group('מחר',tomorrow)].filter(Boolean));
  } else if(tab==='all'){
    const pf=personFilter&&contacts.find(c=>c.id===personFilter);
    const sq=searchFilter?norm(searchFilter):null, sn=sq?sq.replace(/^#/,''):null;
    const hit=sq?taskHit(sq,sn):null; /* IMP-358 */ const base=sq?open().filter(hit):(pf?open().filter(t=>taskOfContact(t,pf)):open().filter(t=>t.status!=='inbox'));
    const all=base.filter(t=>!ctxFilter||t.ctx===ctxFilter).sort(byDue);
    const fb=(k,label)=>el('button',{class:'fbtn',type:'button','aria-pressed':String(ctxFilter===k),onclick:()=>{ctxFilter=k;render()}},label+' · '+(k?base.filter(t=>t.ctx===k).length:base.length));
    v.append(el('div',{class:'filters'},el('span',{class:'lbl'},'הצג:'),
      sq?el('button',{class:'fbtn sfchip',type:'button','aria-pressed':'true','aria-label':'בטל סינון לפי החיפוש '+searchFilter,onclick:()=>{searchFilter=null;render()}},'חיפוש: '+searchFilter+' ✕'):null,
      (pf&&!sq)?el('button',{class:'fbtn pfchip',type:'button','aria-pressed':'true','aria-label':'בטל סינון לפי '+pf.name,onclick:()=>{personFilter=null;render()}},'איש קשר: '+pf.name+' ✕'):null,
      fb('','הכל'),...Object.entries(CTX).map(([k,l])=>fb(k,l))));
    const horizon=addDays(14);
    const later=all.filter(t=>t.due&&t.due>horizon), items=all.filter(t=>!(t.due&&t.due>horizon));
    if(!all.length&&sq) v.append(empty('אין משימות פתוחות שמתאימות ל"'+searchFilter+'"','משימות שהסתיימו, אם יש, מופיעות למטה תחת "הסתיימו".'));
    else if(!all.length) v.append(empty('אין עדיין משימות ממוינות','אחרי שתמיין משימות מ"למיון", הן יופיעו כאן לפי רשימה.'));
    else if(!items.length) v.append(empty('אין משימות לשבועיים הקרובים','משימות עם תאריך רחוק יותר מחכות למטה, תחת "בהמשך".'));
    for(const n of lists()){const g=group(n,items.filter(t=>t.list===n)); if(g) v.append(g)}
    const g=group('ללא רשימה',items.filter(t=>!t.list)); if(g) v.append(g);
    if(later.length){
      v.append(el('button',{class:'later-toggle',type:'button','aria-expanded':String(showLater),onclick:()=>{showLater=!showLater;render()}},
        (showLater?'▾ ':'◂ ')+'בהמשך (בעוד יותר משבועיים) · '+later.length));
      if(showLater) v.append(appendChunked(el('ul',{}),later));
    }
    if(sq){const dn=tasks.filter(t=>t.status==='done'&&hit(t)&&(!ctxFilter||t.ctx===ctxFilter)).sort((a,b)=>(b.done_at||'').localeCompare(a.done_at||''));
      if(dn.length){v.append(el('button',{class:'later-toggle sfdone',type:'button','aria-expanded':String(sfDoneOpen),onclick:()=>{sfDoneOpen=!sfDoneOpen;render()}},(sfDoneOpen?'▾ ':'◂ ')+'הסתיימו · '+dn.length));
        if(sfDoneOpen) v.append(appendChunked(el('ul',{}),dn))}}
  } else if(tab==='done'){
    const items=tasks.filter(t=>t.status==='done').sort((a,b)=>(b.done_at||'').localeCompare(a.done_at||'')).slice(0,100);
    if(!items.length) v.append(empty('עוד לא הסתיימו משימות',''));
    else v.append(group('הסתיימו לאחרונה',items));
  } else {
    if(editContact==='new') v.append(contactForm(null));
    /* IMP-291 (CNT-51, CNT-54): שדה החיפוש פתוח תמיד, באותה שורה עם "+ איש קשר חדש" (במקום כפתור CNT-50 שפותח שורה מתחתיו) */
    const csq=norm(cSearch||''), csd=digits(cSearch||'');
    if(editContact!=='new'){
      const clr=()=>{cSearch='';render();const f=document.getElementById('c-search');f&&f.focus()};
      const inp=el('input',{id:'c-search',type:'text',value:cSearch||'',placeholder:'חפש איש קשר…',title:'חיפוש לפי שם, חברה, מחלקה, תפקיד, טלפון או דוא"ל','aria-label':'חפש איש קשר',
        oninput:()=>{const p=inp.selectionStart;cSearch=inp.value;render();const f=document.getElementById('c-search');if(f){f.focus();try{f.setSelectionRange(p,p)}catch(_){}}}});
      escLocal(inp,()=>clr(),{prevent:true,stop:false,when:()=>!!inp.value});
      v.append(el('div',{class:'cbar'},el('button',{class:'btn primary',type:'button',onclick:()=>{editContact='new';render();requestAnimationFrame(()=>{const f=document.querySelector('#view .cform'),h=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--cmdh'))||0;if(f&&f.getBoundingClientRect().top<h+10)f.scrollIntoView({block:'start'})})}},'+ איש קשר חדש') /* IMP-350: ראש הטופס וה-X גלויים, לא מתחת לשורת החיפוש הצפה (קודם reveal – גלל רק כשהטופס מעל המסך) */,
        el('div',{class:'csearch'},el('span',{class:'csico','aria-hidden':'true'},'🔍'),inp,csq?el('button',{class:'csclr',type:'button','aria-label':'נקה את החיפוש',title:'נקה את החיפוש',onclick:clr},'✕'):null)));
    }
    const cHit=c=>!csq||norm([c.name,c.company,c.department,c.role,...allEmails(c).map(x=>x.v)].join(' ')).includes(csq)||(csd.length>=3&&allPhones(c).some(x=>digits(x.v).includes(csd)));
    const cs=[...contacts].filter(c=>c.id===editContact||cHit(c)).sort((a,b)=>(a.name||'').localeCompare(b.name||'','he'));
    if(csq&&!cs.length) v.append(empty('לא נמצא איש קשר','נסה מילה אחרת, או חלק ממספר הטלפון.'));
    else if(csq) v.append(el('div',{class:'small-hint csres',role:'status'},cs.length===1?'נמצא איש קשר אחד':'נמצאו '+cs.length+' אנשי קשר'));
    if(!contacts.length&&editContact!=='new') v.append(empty('אין עדיין אנשי קשר','הוסף איש קשר עם טלפון ודוא"ל. כשהשם שלו יופיע במשימה, הפרטים יהיו זמינים בלחיצה.'));
        /* S-174: בעריכה – הטופס במקום הפרטים, ותיבת המשימות (BOX-13) נשארת בצד */
        const card=c=>{if(editContact!==c.id){if(cEditForm.id===c.id)cEditForm={};return contactCard(c,{manage:true})}const k=contactCard(c,{manage:true});const m=k.querySelector('.cmain');if(cEditForm.id!==c.id)cEditForm={id:c.id,el:contactForm(c)}; /* מיקום הטופס – ב-IMP-343 למטה */if(!m)return cEditForm.el;m.replaceChildren(cEditForm.el);
          /* IMP-349 (במקום S-182): הכפתורים נשארים בתחתית הטופס; בזמן עריכה הטופס ברוחב כל הכרטיס ותיבות הצד מתחתיו */
          k.classList.add('editing');
          return k}; /* אותו טופס בין ציורים – מה שהוקלד לא נמחק כשלוחצים בתיבת המשימות */
    const gh=(t,n)=>el('h3',{class:'cgh'},t,el('span',{class:'cnt'},String(n)));
    /* IMP-339 (CNT-65, BOX-61, BOX-62): רשימה + פרטים בצד (היזם 13/12: "בוחר את 3 עבור אנשי קשר"). מימין רשימה צרה של שורות (שם, סוג, חברה, מספר משימות);
       משמאל הכרטיס המלא של איש הקשר שנבחר (אותו כרטיס, עם "⚡ פעולות" ו"📋 משימות"). בטלפון – הרשימה בלבד, ולחיצה פותחת את הכרטיס במגירה על כל המסך עם X */
    if(cs.length){
      /* ה6 (T137, היזם 17/12: "BOX-5: כרטיס איש קשר פתוח בלי שלחצו עליו"): לפני שבוחרים איש קשר – אזור הפרטים מציג הנחיה, ולא את הראשון ברשימה */
      const sel=cs.find(c=>c.id===editContact)||cs.find(c=>c.id===cSel)||null;
      const nOpen=c=>open().filter(t=>taskOfContact(t,c)).length; /* IMP-358 */
      const row=c=>{const sub=subLine(c,[c.role,c.department]), n=nOpen(c); /* ח3 (T140) */
        return el('button',{class:'crow',type:'button',id:'crow-'+c.id,'aria-current':String(c===sel),'aria-label':'פרטי '+c.name,
          onclick:()=>{cSel=c.id;cDrawer=true;if(editContact&&editContact!=='new'&&editContact!==c.id)editContact=null;render()}},
          el('span',{class:'crn'},c.name),n?el('span',{class:'crc',title:n===1?'משימה פתוחה אחת':n+' משימות פתוחות'},String(n)):null,
          c.kind==='client'||sub?el('span',{class:'crs'},[c.kind==='client'?'עבורו אני מטפל':'',sub].filter(Boolean).join(' · ')):null)};
      const lst=el('div',{class:'clistc'});
      const cl=cs.filter(c=>c.kind==='client'); if(cl.length) lst.append(gh('עבורם אני מטפל',cl.length),...cl.map(row));
      const by={}; cs.filter(c=>c.kind!=='client').forEach(c=>{const k=c.company||'';(by[k]=by[k]||[]).push(c)});
      Object.keys(by).sort((a,b)=>a===''?1:b===''?-1:a.localeCompare(b,'he')).forEach(k=>{lst.append(gh(k?'🏢 '+k:'בלי חברה',by[k].length),...by[k].map(row))});
      const pane=sel?el('div',{class:'cpane',role:'region','aria-label':'פרטי '+sel.name},xBtn('סגור',()=>{cDrawer=false;render()}),card(sel))
        :el('div',{class:'cpane cpempty',role:'region','aria-label':'פרטי איש קשר'},el('p',{class:'cpick small-hint'},'בחר איש קשר מהרשימה כדי לראות את הפרטים שלו.'));
      v.append(el('div',{class:'csplit'+(cDrawer&&sel?' open':'')},lst,pane));
      /* IMP-343 (BOX-61): הפרטים ליד השורה שנבחרה ולא בראש העמודה – ברשימה ארוכה הם נפתחו למעלה, רחוק מהשורה (היזם 14/12: "הפרטים שלו נפתחים למעלה ולא לידו") */
      requestAnimationFrame(()=>{if(!sel||!pane.isConnected||getComputedStyle(pane).position==='fixed')return; const rw=document.getElementById('crow-'+sel.id); pane.style.marginTop='0px'; if(!rw||(cSel!==sel.id&&editContact!==sel.id))return; /* בפתיחת המסך, לפני שנבחר מישהו – הפרטים בראש העמודה */
        const f0=lst.querySelector('.crow'), L=(f0||lst).getBoundingClientRect().top /* מהשורה הראשונה, כך שלראשון הפרטים בראש העמודה */, room=lst.offsetHeight-pane.offsetHeight;
        /* IMP-350: בעריכה הטופס ארוך – הוא מתחיל בראש האזור הגלוי, מתחת לשורת החיפוש הצפה, ולא ליד השורה (היזם 15/12: שטח ריק גדול מעל הטופס במחשב) */
        const y=editContact===sel.id?(parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--cmdh'))||0)+16-L:rw.getBoundingClientRect().top-L;
        pane.style.marginTop=Math.max(0,Math.min(y,room))+'px'});
    }
  }
}

/* מצב שאלה (S-75): אחרי "שאל" (TSK-13) – Enter שולח ל-Claude, ולא יוצר משימה */
let askMode=false;
