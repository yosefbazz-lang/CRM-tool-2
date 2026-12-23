
(function(){
const TABS=[
  {id:'home',label:'מה מחכה לך',ic:'M3 11l9-7 9 7M5 10v10h14V10'}, /* IMP-231 (TAB-11): המסך הראשון כלשונית ראשונה (בחירת היזם 24/11: "א – לשונית נפרדת"); 292ב: האייקון בריבוע במקום 🏠 */
  {id:'today',label:'להיום',ic:'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4'},
  {id:'inbox',label:'למיון',ic:'M3 13h5l2 3h4l2-3h5M5 5h14l2 8v6H3v-6z'},
  {id:'all',label:'כל הפתוחות',ic:'M9 6h12M9 12h12M9 18h12M4 6h.01M4 12h.01M4 18h.01'},
  {id:'done',label:'הסתיימו',ic:'M9 12l2 2 4-4M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z'},
  {id:'contacts',label:'אנשי קשר',ic:'M16 20v-1a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v1M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM22 20v-1a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8'}
];
/* 292ב (עיצוב "כיוון ב" שהיזם בחר): אייקון לבן בריבוע מעוגל בצבע הלשונית. הצבעים ב-CSS (.tico.t-<id>); הצורות מהעיצוב */
const tabIco=t=>{const s=el('span',{class:'tico t-'+t.id,'aria-hidden':'true'}); s.innerHTML='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" focusable="false"><path d="'+t.ic+'"/></svg>'; return s};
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

