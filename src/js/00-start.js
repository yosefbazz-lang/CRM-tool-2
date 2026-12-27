
(function(){
const TABS=[
  {id:'home',label:'מה מחכה לך',ic:'home',c:'#1F7A55'}, /* IMP-231 (TAB-11): המסך הראשון כלשונית ראשונה (בחירת היזם 24/11: "א – לשונית נפרדת") */
  {id:'today',label:'להיום',ic:'today',c:'#F5B700',ink:'#1B2B3A'},
  {id:'inbox',label:'למיון',ic:'inbox',c:'#6B46C1'},
  {id:'all',label:'כל הפתוחות',ic:'all',c:'#1D4ED8'},
  {id:'done',label:'הסתיימו',ic:'done',c:'#4B5563'},
  {id:'contacts',label:'אנשי קשר',ic:'people',c:'#0F766E'}
];
/* 292ב חלק 2 (#97, "כיוון ב" 7960083689): אייקון לבן בריבוע מעוגל בצבע הלשונית, לפני השם. הסמל 🏠 ירד. */
const TICO={home:'M3 11.2 12 4l9 7.2V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z',
  today:'M7 2v3M17 2v3M4 8h16M5 5h14a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z',
  inbox:'M4 13h4l1.5 2.5h5L16 13h4M4 13 6.5 5h11L20 13v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z',
  all:'M4 6h16M4 12h16M4 18h16', done:'M4 12.5 9.5 18 20 6.5',
  people:'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4.5 21a7.5 7.5 0 0 1 15 0',
  /* 292ב חלק 3 (#98): אותם אייקונים, ללשוניות חלון המשימה ולחלון העריכה – בלי צורות כפולות */
  pin:'M5 21V4h11l-2 4 2 4H5', bolt:'M13 2 4 14h7l-1 8 9-12h-7z',
  person:'M20 21v-1a5 5 0 0 0-5-5H9a5 5 0 0 0-5 5v1M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z',
  link:'M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1',
  swap:'M7 7h13l-4-4M17 17H4l4 4',
  clip:'M21 11l-9 9a5 5 0 0 1-7-7l9-9a3.5 3.5 0 0 1 5 5l-9 9a2 2 0 0 1-3-3l8-8'};
/* ריבוע מעוגל בצבע הנתון, ובתוכו אייקון לבן – המשותף ללשוניות למעלה ולחלון המשימה */
function icoBox(ic,color,ink){
  const NS='http://www.w3.org/2000/svg', s=document.createElementNS(NS,'svg');
  s.setAttribute('viewBox','0 0 24 24'); s.setAttribute('aria-hidden','true');
  const p=document.createElementNS(NS,'path'); p.setAttribute('d',TICO[ic]||'');
  p.setAttribute('fill','none'); p.setAttribute('stroke',ink||'#fff'); p.setAttribute('stroke-width','2');
  p.setAttribute('stroke-linecap','round'); p.setAttribute('stroke-linejoin','round'); s.append(p);
  const w=el('span',{class:'tico','aria-hidden':'true'}); w.style.background=color; w.append(s); return w;
}
const tabIco=t=>icoBox(t.ic,t.c,t.ink);
/* 292ב חלק 3 (#98, "כיוון ב" 7960083689): בלשוניות חלון המשימה ובחלון העריכה הסמל הוחלף באייקון לבן בריבוע בצבע הלשונית */
const CICO={'📌':['pin','#1F7A55'],'⚡':['bolt','#B4500A'],'👤':['person','#1D4ED8'],'🔗':['link','#6B46C1'],'↔':['swap','#0F766E'],'📎':['clip','#1D4ED8']};
const symIco=s=>{const k=CICO[s]; if(!k) return el('i',{class:'ti','aria-hidden':'true'},s);
  const w=icoBox(k[0],k[1]); w.classList.add('ti'); return w};
/* 292ב חלק 3: עדכון תווית של לשונית במקום (כמו lab/tl) – שומר על האייקון, ולא מחזיר את הסמל הישן */
function tabLabel(sp,sym,name,num){
  if(!sp) return;
  sp.replaceChildren(symIco(sym),' ',el('span',{class:'tn'},name),num==null?'':el('span',{class:'tc'},' · '+num));
}
/* S-180: כשהכלי שם את הסמן בשדה שיש בו טקסט – הסמן בסוף הטקסט (בעברית: משמאל), ולא בתחילתו */
for(const P of [HTMLInputElement.prototype,HTMLTextAreaElement.prototype]){const _f=P.focus;P.focus=function(o){_f.call(this,o);try{if(this.value&&this.selectionStart===0&&this.selectionEnd===0&&(this.tagName==='TEXTAREA'||/^(text|search|url|email|tel)$/.test(this.type))){const n=this.value.length;this.setSelectionRange(n,n)}}catch(_){}}}
let cEditForm={}; /* S-174 */ const cActsOpen=new Set(), cTasksOpen=new Set(); /* S-178 */ let tasks=[], contacts=[]; let db=null; let tab='home'; let openId=null; let personOpen=null; let editContact=null;
let showLater=false; let ctxFilter=''; let personFilter=null; let searchFilter=null, sfDoneOpen=false; /* TAB-8: סינון לפי חיפוש (S-72) */ let undoData=null; let toastTimer=null, toastRe=null; let loaded=false; let query='';
/* IMP-231: הכלי נפתח תמיד בלשונית "מה מחכה לך" (קודם: הלשונית האחרונה שנבחרה) */

const pad=n=>String(n).padStart(2,'0');
const ymd=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
const addDays=(n)=>{const d=new Date();d.setDate(d.getDate()+n);return ymd(d)};
const today=()=>ymd(new Date());
const nextSunday=()=>{const d=new Date();d.setDate(d.getDate()+((7-d.getDay())%7||7));return ymd(d)};
const parse=s=>{const [y,m,d]=s.split('-').map(Number);return new Date(y,m-1,d)};
/* IMP-212: תאריך תקין = במבנה YYYY-MM-DD וגם קיים בלוח (לא 30 בפברואר, לא חודש 13) */
const validDate=s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&ymd(parse(s))===s;
const EMAIL_RE=/^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const wd=new Intl.DateTimeFormat('he-IL',{weekday:'long'});
function dueInfo(due){
  if(!due) return null;
  const diff=Math.round((parse(due)-parse(today()))/864e5);
  const d=parse(due); const short=d.getDate()+'.'+(d.getMonth()+1);
  if(diff<0) return {cls:'late',text:'באיחור · '+short};
  if(diff===0) return {cls:'today',text:'היום'};
  if(diff===1) return {cls:'',text:'מחר'};
  if(diff<7) return {cls:'',text:wd.format(d)+' · '+short};
  return {cls:'',text:short+'.'+d.getFullYear()};
}
document.getElementById('today-label').textContent=new Intl.DateTimeFormat('he-IL',{weekday:'long',day:'numeric',month:'long'}).format(new Date());

/* IMP-357 (מעבר בלתי תלוי 15/12: ערכים חתוכים בשדות – חברה, דוא"ל, כתובת קישור, נושא): שדה שורה אחת שגדל לגובה כשהערך ארוך,
   כך שהערך כולו גלוי תמיד. Enter לא יוצר שורה חדשה (הוא ממשיך לשמור, כמו בשדה רגיל); מעבר שורה בהדבקה הופך לרווח (בכתובת – נמחק) */
function growField(attrs,v,{nospace}={}){const t=el('textarea',{rows:1,...attrs,class:((attrs&&attrs.class)||'')+' grow'}); t.value=v||'';
  t.addEventListener('keydown',e=>{if(e.key==='Enter') e.preventDefault()});
  t.addEventListener('input',()=>{if(t.value.includes('\n')) t.value=t.value.replace(/\s*\n\s*/g,nospace?'':' ')});
  if(!(window.CSS&&CSS.supports&&CSS.supports('field-sizing','content'))){let lw=-1; const fit=()=>{if(!t.offsetWidth) return; t.style.height='auto'; t.style.height=(t.scrollHeight+2)+'px'};
    t.addEventListener('input',fit); if(window.ResizeObserver) new ResizeObserver(()=>{if(t.offsetWidth!==lw){lw=t.offsetWidth; fit()}}).observe(t); else requestAnimationFrame(fit)}
  return t}
/* בטיחות ב (חוות דעת 7910793509, T126): כתובת שמוצגת כקישור לחיץ. רק http, https, mailto ו-tel נהיים קישור. כתובת בלי סוג מקבלת https://.
   כל סוג אחר (javascript:, data:, vbscript: ועוד, גם עם רווחים או טאבים באמצע) מחזיר null, ולכן אין href, והשם מוצג כטקסט. הנתונים לא משתנים */
const safeHref=u=>{u=String(u||'').trim(); if(!u) return null; const m=/^([a-z][a-z0-9+.-]*):/i.exec(u.replace(/[\u0000-\u0020]/g,''));
  if(!m||m[1].includes('.')) return /^\/\//.test(u)?'https:'+u:'https://'+u; return /^(https?|mailto|tel)$/i.test(m[1])?u:null};
const el=(tag,attrs={},...kids)=>{const e=document.createElement(tag);for(const[k,v]of Object.entries(attrs)){if(k==='class')e.className=v;else if(k.startsWith('on'))e.addEventListener(k.slice(2),v);else if(v!==false&&v!=null)e.setAttribute(k,v===true?'':v)}for(const c of kids.flat()){if(c==null||c===false)continue;e.append(c.nodeType?c:document.createTextNode(c))}return e};
/* 292 (עיצוב "כיוון ב", בקשה 19): סמל ההורדה – תמיד אותו חץ אל קו, בצבע הטקסט של הכפתור. במקום ⬇️, שנראה אחרת בכל מכשיר */
const icoDown=()=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg'); s.setAttribute('viewBox','0 0 24 24'); s.setAttribute('class','i-down'); s.setAttribute('aria-hidden','true'); s.setAttribute('focusable','false');
  s.innerHTML='<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>'; return s};
/* שלב 7 (Esc dispatcher): מפזר אחד למטפלי Esc בשלב bubble. כל קובץ רושם handler עם עדיפות;
   המאזין נרשם ברישום הראשון, ולכן מקומו בסדר המאזינים נשמר מול מטפלים שעוד לא הועברו. */
const ESC_BUBBLE=[];
let escBubbleOn=null;
function escBubble(order,fn){
  ESC_BUBBLE.push({order,fn}); ESC_BUBBLE.sort((a,b)=>a.order-b.order);
  if(!escBubbleOn){
    escBubbleOn=e=>{if(e.key!=='Escape')return; for(const h of [...ESC_BUBBLE]) h.fn(e)};
    document.addEventListener('keydown',escBubbleOn);
  }
}
/* שכבת לכידה ב-document: addpop, מטפל העריכה, גרסאות ותצוגת קובץ. הרישום מחזיר off
   למטפלים זמניים (חלון גרסאות/קובץ). הסדר נקבע בעדיפות, לא בסדר הטעינה. */
const ESC_CAPTURE=[];
let escCaptureOn=null;
function escCapture(order,fn){
  const h={order,fn}; ESC_CAPTURE.push(h); ESC_CAPTURE.sort((a,b)=>a.order-b.order);
  if(!escCaptureOn){
    escCaptureOn=e=>{if(e.key!=='Escape')return; for(const x of [...ESC_CAPTURE]) x.fn(e)};
    document.addEventListener('keydown',escCaptureOn,true);
  }
  return ()=>{const i=ESC_CAPTURE.indexOf(h); if(i>=0)ESC_CAPTURE.splice(i,1)};
}
/* שכבת לכידה ב-window: מצב תיקון רץ לפני כל השאר, ועוצר את האירוע כולו. */
const ESC_WINCAPTURE=[];
let escWinCaptureOn=null;
function escWinCapture(order,fn){
  const h={order,fn}; ESC_WINCAPTURE.push(h); ESC_WINCAPTURE.sort((a,b)=>a.order-b.order);
  if(!escWinCaptureOn){
    escWinCaptureOn=e=>{if(e.key!=='Escape')return; for(const x of [...ESC_WINCAPTURE]) x.fn(e)};
    window.addEventListener('keydown',escWinCaptureOn,true);
  }
}
/* מטפל Esc מקומי לרכיב (שדה/תפריט שבתוכו): בודק את המקש פעם אחת, עם when/prevent/stop. */
function escLocal(el,fn,{when,prevent=false,stop=true}={}){
  el.addEventListener('keydown',e=>{
    if(e.key!=='Escape') return;
    if(when&&!when(e)) return;
    if(prevent)e.preventDefault();
    if(stop)e.stopPropagation();
    fn(e);
  });
}

