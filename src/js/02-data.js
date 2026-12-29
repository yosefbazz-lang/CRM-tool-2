/* ---------- data ---------- */
function lists(){return [...new Set(tasks.filter(t=>t.list).map(t=>t.list))].sort((a,b)=>a.localeCompare(b,'he'))}
const open=()=>tasks.filter(t=>t.status!=='done');
const inbox=()=>tasks.filter(t=>t.status==='inbox');
const todayItems=()=>open().filter(t=>t.status!=='inbox'&&(t.nag||(t.due&&t.due<=today())));
const byDue=(a,b)=>(a.due||'9999').localeCompare(b.due||'9999')||(a.created||'').localeCompare(b.created||'');
const store=name=>name==='tasks'?tasks:contacts;

/* מוגן: א. שמירת הנתונים – לא לשנות בלי אישור מפורש של היזם (I-040A.8) */
async function save(coll,id,patch,opt){
  const arr=store(coll); const t=arr.find(x=>x.id===id); if(!t) return;
  if(coll==='tasks'&&!(opt&&opt.ver==='skip')) keepVersion(t,patch,opt&&opt.ver==='force'); /* IMP-344: גרסה קודמת לפני השינוי (11-versions.js) */
  const prev={}; for(const k in patch) prev[k]=Object.prototype.hasOwnProperty.call(t,k)?t[k]:undefined; /* IMP-207 */
  Object.assign(t,patch); if(coll==='tasks'&&id===openId&&Object.keys(patch).every(k=>k==='files')&&document.querySelector('.efold .fih')) refreshEditFiles(); else render(); /* IMP-248 */
  if(!db) return;
  try{await Store.update(coll,id,patch)}
  catch(e){ /* IMP-207 (מוגן א., "מאשר" 23/11): כשל – המסך חוזר לערכים הקודמים, רק בשדות שלא השתנו מאז ממקור אחר */
    const cur=store(coll).find(x=>x.id===id);
    if(cur){for(const k in prev){if(cur[k]!==patch[k]) continue; if(prev[k]===undefined) delete cur[k]; else cur[k]=prev[k]}}
    render(); showBanner('השינוי לא נשמר, והמסך חזר למצב הקודם. נסה שוב.')}
}
/* S-90: onLocal נקרא מיד אחרי ההוספה במסך, בלי לחכות לשמירה ברשת (רשת איטית / סינון) */
async function create(coll,data,onLocal){
  if(!db){const lid='local'+Date.now();store(coll).push({id:lid,...data});render();onLocal&&onLocal(lid);return lid}
  let rid=null, own=null; const tm=()=>{const T=document.getElementById('toast'),M=document.getElementById('toast-msg'); return T&&!T.hidden&&M?M.textContent:null};
  try{const ref=Store.doc(coll); rid=ref.id; store(coll).push({id:ref.id,...data}); render(); const t0=tm(); onLocal&&onLocal(ref.id); const t1=tm(); if(t1!==null&&t1!==t0) own=t1; await ref.set(data); return ref.id}
  catch(e){ /* IMP-207 (מוגן א., "מאשר" 23/11): כשל – הפריט החדש יורד מהמסך, וחלון העריכה שלו נסגר */
    if(rid){if(coll==='tasks') tasks=tasks.filter(x=>x.id!==rid); else contacts=contacts.filter(x=>x.id!==rid);
      if(openId===rid) openId=null; if(editContact===rid) editContact=null; render()}
    if(own!==null&&tm()===own) hideToast(); /* FIX-CREATE-001 (החלטת צוות COORD-006): ההודעה ש-onLocal פתח ("נוצרה") לא נשארת כשהשמירה נכשלה; הודעה אחרת, וה"בטל" שלה, נשארות */
    showBanner(e&&e.code==='quota_exceeded'?'הגעת למגבלת האחסון. מחק פריטים ישנים כדי לפנות מקום.':'הפריט לא נשמר, והמסך חזר למצב הקודם. נסה שוב.')}
}
/* מוגן: א. שמירת הנתונים – לא לשנות בלי אישור מפורש של היזם (I-040A.8) */
async function remove(coll,id,msg){
  const arr=store(coll); const t=arr.find(x=>x.id===id); if(!t) return;
  undoData={coll,item:{...t}};
  if(coll==='tasks') tasks=tasks.filter(x=>x.id!==id); else contacts=contacts.filter(x=>x.id!==id);
  openId=null; editContact=null; render(); toast(msg);
  if(db){try{await Store.del(coll,id)}
    catch(e){ /* IMP-207 (מוגן א., "מאשר" 23/11): כשל – הפריט חוזר למקומו */
      const arr2=store(coll); if(!arr2.some(x=>x.id===id)) arr2.push({...t});
      if(undoData&&undoData.item&&undoData.item.id===id) hideToast();
      render(); showBanner('המחיקה לא נשמרה, והפריט חזר למקומו. נסה שוב.')}}
}
/* IMP-210 (CNT-10; מוגן ד., "מאשר – ניתוק מהמשימות" 23/11): מחיקת איש קשר מנתקת אותו מכל המשימות שלו (contact_ids). "בטל" מחזיר גם את הקישורים. (ביקורת GPT 2.2) */
async function removeContact(c){
  /* בטיחות ד (T127, חוות דעת 7910793509): משימה מפנה לאיש קשר בשלושה מקומות לפי src/schema.md – contact_ids, "מול מי" (vs_id) ו"עבור מי" בענף (branches[].for_id).
     המחיקה מנתקת את שלושתם, ו"בטל" מחזיר אותם (undoData.refs). הענף עצמו והשם שבו (for) נשארים – רק המזהה מתנקה */
  const has=t=>(t.contact_ids||[]).includes(c.id)||t.vs_id===c.id||(t.branches||[]).some(b=>b&&b.for_id===c.id);
  const linked=tasks.filter(has).map(t=>t.id);
  const refs=tasks.filter(has).map(t=>({id:t.id,ci:(t.contact_ids||[]).includes(c.id),vs:t.vs_id===c.id,br:(t.branches||[]).map((b,i)=>b&&b.for_id===c.id?[i,b.id||null]:null).filter(Boolean)}));
  const p=remove('contacts',c.id,'איש הקשר נמחק'+(linked.length?' ונותק מ'+(linked.length===1?'משימה אחת':'־'+linked.length+' משימות'):''));
  if(undoData&&undoData.item&&undoData.item.id===c.id){undoData.links=refs.filter(x=>x.ci).map(x=>x.id); undoData.refs=refs}
  await p;
  if(contacts.some(x=>x.id===c.id)) return; /* המחיקה נכשלה, או "בטל" – לא מנתקים */
  for(const tid of linked){const t=tasks.find(x=>x.id===tid); if(!t||!has(t)) continue; const pt={};
    if((t.contact_ids||[]).includes(c.id)) pt.contact_ids=(t.contact_ids||[]).filter(x=>x!==c.id);
    if(t.vs_id===c.id) pt.vs_id=null;
    if((t.branches||[]).some(b=>b&&b.for_id===c.id)) pt.branches=(t.branches||[]).map(b=>b&&b.for_id===c.id?{...b,for_id:null}:b);
    await save('tasks',tid,pt)}
}
/* IMP-345 (שלב 4): "בטל" מחזיר רק את מה שהפעולה האחרונה שינתה. after – המצב מיד אחרי הפעולה (נשמר כשההודעה עם "בטל" מופיעה).
   שדה חוזר רק אם הפעולה שינתה אותו (before≠after), ורק אם הוא עדיין כמו אחרי הפעולה (לא שונה מאז ממקור אחר). בלי after – משווים למצב הנוכחי */
const undoNorm=v=>JSON.stringify(v===undefined?null:v);
function undoAfter(u,id){return (u&&u.after&&u.after[id])||null}
function undoFields(before,after,cur){
  const ref=after||cur, p={}; const keys=new Set([...Object.keys(before),...Object.keys(ref),...Object.keys(cur)]); keys.delete('id');
  for(const k of keys){const was=undoNorm(before[k]), did=undoNorm(ref[k]); if(was===did||undoNorm(cur[k])!==did) continue; p[k]=before[k]===undefined?null:before[k]}
  return p }
function undoApply(cur,p,before){const o={...cur}; for(const k in p){if(before[k]===undefined) delete o[k]; else o[k]=p[k]} return o}
function undoKeepAfter(u){ if(!u||u.after) return; u.after={}; for(const x of [{coll:u.coll,item:u.item},...(u.extra||[])]){const c=x.item&&store(x.coll).find(y=>y.id===x.item.id); if(c) u.after[c.id]=JSON.parse(JSON.stringify(c))} }
async function undo(){
  if(!undoData) return; const undoData0=undoData; const {coll,item}=undoData; const links=undoData.links||[]; const extra=undoData.extra||[]; /* IMP-238 */ const {id,...data}=item; undoData=null; hideToast();
  /* IMP-330 (מוגן א., "מאשר" 13/12; ביקורת GPT-003 ממצא 3): כשל בשמירת השחזור – המסך חוזר למצב שלפני "בטל" (כמו save/create/remove),
     והקישורים למשימות חוזרים רק אחרי שהפריט עצמו נשמר */
  const back=(c,rid,prev)=>{const a=store(c); const k=a.findIndex(x=>x.id===rid); if(prev){if(k>=0) a[k]=prev; else a.push(prev)} else if(k>=0) a.splice(k,1)};
  for(const e of extra){const {id:eid,...ed}=e.item; const ea=store(e.coll); const k=ea.findIndex(x=>x.id===eid); const pe=k>=0?ea[k]:null; const eu=pe?undoFields(e.item,undoAfter(undoData0,eid),pe):null; if(k>=0) ea[k]=undoApply(pe,eu,e.item); if(db){try{if(!pe) await Store.set(e.coll,eid,ed); else if(Object.keys(eu).length) await Store.update(e.coll,eid,eu)}catch(er){if(pe) back(e.coll,eid,pe); render(); showBanner('השחזור לא נשמר, והמסך חזר למצב הקודם. נסה שוב.')}}}
  /* IMP-345 (מוגן א., היזם: "מאשר" 14/12, שלב 4; ביקורת Lovable, ממצא 12): פריט שעדיין קיים – חוזרים רק השדות שהפעולה האחרונה שינתה,
     ורק אם לא השתנו מאז ממקור אחר (undoFields). פריט שנמחק – חוזר כולו, כמו קודם */
  const arr=store(coll); const i=arr.findIndex(x=>x.id===id); const o0=i>=0?arr[i]:null; const up=o0?undoFields(item,undoAfter(undoData0,id),o0):null;
  if(o0) arr[i]=undoApply(o0,up,item); else arr.push({id,...data});
  const nf=x=>JSON.stringify({...x,files:0}); if(coll==='tasks'&&id===openId&&o0&&document.querySelector('.efold .fih')&&nf(o0)===nf(arr[i])) refreshEditFiles(); else render(); /* IMP-248 */
  if(db){try{if(!o0) await Store.set(coll,id,data); else if(Object.keys(up).length) await Store.update(coll,id,up)}catch(e){back(coll,id,o0); render(); showBanner('השחזור לא נשמר, והמסך חזר למצב הקודם. נסה שוב.'); return}}
  for(const tid of links){const t=tasks.find(x=>x.id===tid); if(t&&!(t.contact_ids||[]).includes(id)) await save('tasks',tid,{contact_ids:[...(t.contact_ids||[]),id]})} /* IMP-210 */
  /* בטיחות ד (T127): "מול מי" ו"עבור מי" בענף חוזרים רק אם הם עדיין ריקים (לא נבחר מאז איש קשר אחר) */
  for(const x of (undoData0.refs||[])){const t=tasks.find(y=>y.id===x.id); if(!t) continue; const pt={};
    if(x.vs&&!t.vs_id) pt.vs_id=id;
    const same=(b,i)=>b&&!b.for_id&&x.br.some(([j,bid])=>j===i&&(bid==null||b.id===bid)); /* אותו ענף: אותו מקום ואותו מזהה */
    if((x.br||[]).length&&(t.branches||[]).some(same)) pt.branches=(t.branches||[]).map((b,i)=>same(b,i)?{...b,for_id:id}:b);
    if(Object.keys(pt).length) await save('tasks',x.id,pt)}
}
/* IMP-216 (HDR-38): "בטל" מופיע רק כשיש מה לבטל – כשההודעה באה מיד אחרי פעולה ששמרה מצב קודם. הודעה בלי פעולה כזו (למשל "הקוד הועתק") – בלי "בטל", ו"בטל" ישן לא נשאר פעיל */
let toastUndo=null;
function toast(msg){if(undoData&&undoData===toastUndo) undoData=null; toastUndo=undoData; undoKeepAfter(undoData); /* IMP-345 */ document.getElementById('toast-undo').hidden=!undoData;
  document.getElementById('toast-msg').textContent=msg;document.getElementById('toast').hidden=false;placeToast();clearInterval(toastRe);toastRe=setInterval(()=>{const T=document.getElementById('toast');if(T.hidden){clearInterval(toastRe);return} if(toastCovers(T))placeToast()},150);clearTimeout(toastTimer);toastTimer=setTimeout(hideToast,7000)}
function hideToast(){clearInterval(toastRe);const T=document.getElementById('toast');T.hidden=true;T.classList.remove('near','up');T.style.cssText='';undoData=null}
/* IMP-251 (HDR-38): ההודעה מופיעה ליד הכפתור שנלחץ (I-040E.17). זוכרים את הלחיצה האחרונה (מחוץ להודעה עצמה);
   אם הכפתור עדיין בדף – לידו, אחרת במקום שבו היה. בלי לחיצה ב-6 השניות האחרונות, או כשהמקום מחוץ למסך – בתחתית, כמו קודם. */
let lastAct=null;
const actFixed=e=>{for(let n=e;n&&n!==document.body;n=n.parentElement){if(getComputedStyle(n).position==='fixed')return true}return false};
document.addEventListener('click',ev=>{const e=ev.target&&ev.target.closest?ev.target:null;if(!e||e.closest('#toast'))return;const r=e.getBoundingClientRect();if(!r.width&&!r.height)return;
  const fx=actFixed(e),oy=fx?0:scrollY; /* IMP-356: כפתור בחלון קבוע נשמר בלי הגלילה, כמו שההודעה ממקמת אותו */
  lastAct={el:e,r:[r.left,r.top+oy,r.right,r.bottom+oy],fixed:fx,t:Date.now()}},true);
document.addEventListener('change',()=>{if(lastAct)lastAct.t=Date.now()},true);
/* IMP-356: ההודעה לא מכסה כפתורי שמירה וביטול של חלון או טופס, ולא את השדה שמקלידים בו – גם ליד הכפתור וגם בתחתית המסך
   (בטלפון פס "שמור" של חלון העריכה נצמד לתחתית). נבדק שוב אחרי שחלון שנפתח מצטייר */
const toastCtl=T=>[...document.querySelectorAll('.ebar button,.btn.primary,.btn.ghost,.logwin button,.cform button,input:focus,textarea:focus,select:focus')].filter(e=>!T.contains(e)&&e.offsetParent!==null).map(e=>e.getBoundingClientRect()).filter(q=>q.width&&q.height);
const toastCovers=T=>{const b=T.firstElementChild&&T.firstElementChild.getBoundingClientRect();return !!b&&toastCtl(T).some(q=>q.left<b.right&&q.right>b.left&&q.top<b.bottom&&q.bottom>b.top)}; /* חלון שנפתח אחרי ההודעה – ההודעה זזה */
function placeToast(){const T=document.getElementById('toast');T.classList.remove('near','up');T.style.cssText='';
  if(placeNear(T)) return;
  T.classList.remove('near','up');T.style.cssText='';const box=T.firstElementChild;if(!box)return;
  for(let i=0;i<3;i++){const b=box.getBoundingClientRect();const hit=toastCtl(T).filter(q=>q.left<b.right&&q.right>b.left&&q.top<b.bottom&&q.bottom>b.top);if(!hit.length)break;
    const top=Math.min(...hit.map(q=>q.top));if(top-8-b.height<8)break;T.style.bottom=(innerHeight-top+8)+'px'}}
function placeNear(T){
  const a=lastAct;if(!a||Date.now()-a.t>6000)return false;
  let r=null;if(a.el.isConnected){const q=a.el.getBoundingClientRect();if(q.width||q.height)r=[q.left,q.top,q.right,q.bottom]}
  if(!r)r=[a.r[0],a.r[1]-(a.fixed?0:scrollY),a.r[2],a.r[3]-(a.fixed?0:scrollY)];
  if(r[3]<0||r[1]>innerHeight)return false;
  T.classList.add('near');T.style.position=a.fixed?'fixed':'absolute';
  const w=T.offsetWidth,h=T.offsetHeight;let x=r[2]-w;x=Math.max(8,Math.min(x,innerWidth-8-w));
  /* מתחת לכפתור, אחרת מעליו; אם שניהם מכסים – בתחתית המסך */
  const ar=a.el.isConnected?a.el.getBoundingClientRect():null,ctl=toastCtl(T).filter(q=>!ar||q.left!==ar.left||q.top!==ar.top);
  /* 292ב חלק 2 (#97): ההודעה לא מכסה את הלשוניות למעלה ולא את כפתור "בטל" שבתוכה.
     מיקום פנוי: קודם מתחת לכפתור, אחר כך מעליו, ואם אין – המקום הפנוי הקרוב לתחתית המסך.
     בין שווים, הסדר נשמר (מתחת לפני מעל). אין שום מקום פנוי – כמו קודם */
  /* הלשוניות נחשבות מכשול רק כשהן גלויות: חלון משימה, יומן או חלון קוד מכסים אותן, ואז אין מה להגן עליהן */
  const nb=document.getElementById('tabs'),tq=nb&&nb.getBoundingClientRect();
  const cov=document.documentElement.classList.contains('twin-on')||[...document.querySelectorAll('.logwin,.fview')].some(e=>e.offsetParent!==null);
  const tb=cov?null:(tq&&tq.height?tq:null);
  const ctlAll=[...document.querySelectorAll('button,input,textarea,select,a[href]')].filter(e=>!T.contains(e)&&e.offsetParent!==null&&!e.disabled).map(e=>e.getBoundingClientRect()).filter(q=>q.width&&q.height);
  const inter=(q,y)=>q.left<x+w&&q.right>x&&q.top<y+h&&q.bottom>y;
  const overlap=y=>ctlAll.filter(q=>inter(q,y)).length+(tb&&inter(tb,y)?999:0);
  const hits=y=>ctl.some(q=>inter(q,y));
  const below=r[3]+10,above=r[1]-10-h;
  const fits=v=>v>=8&&v+h<=innerHeight-8;
  const overTabs=v=>!!tb&&inter(tb,v);
  const fitB=fits(below),fitA=fits(above);
  let best=null;
  if(fitB&&!hits(below)&&!overTabs(below))best=below;                            /* כמו קודם: מתחת לכפתור */
  else if(fitA&&!hits(above)&&!overTabs(above))best=above;                       /* כמו קודם: מעליו */
  if(best==null){                                                                /* אין מקום ליד הכפתור בלי לכסות לשוניות – מקום פנוי אחר */
    let bn=Infinity;for(let v=innerHeight-8-h;v>=8;v-=8){if(!fits(v)||overTabs(v))continue;const n=overlap(v);if(n<bn){bn=n;best=v;if(!n)break}}
    if(bn===Infinity)best=null}
  if(best==null&&fitB&&!hits(below))best=below;                                   /* כמו קודם, אם אין שום מקום פנוי */
  else if(best==null&&fitA&&!hits(above))best=above;
  if(best==null)return false;
  const y=best,up=y<r[1];
  if(up)T.classList.add('up');
  const oy=a.fixed?0:scrollY;T.style.left=x+'px';T.style.top=(y+oy)+'px';T.style.setProperty('--ax',Math.round(Math.min(w-20,Math.max(8,(r[0]+r[2])/2-x-6)))+'px');return true}
document.getElementById('toast-undo').addEventListener('click',undo);
function showBanner(msg){const b=document.getElementById('banner');b.textContent=msg;b.hidden=false}

const CTX={phone:'טלפון',web:'אתר / מחשב',mail:'מייל',out:'בחוץ / קניות'};
let lastNum=0;  // המספר הגבוה ביותר שניתן אי פעם (meta/numbers). מספר של משימה שנמחקה לא ניתן שוב (ש-59)
const nextNum=()=>{const n=Math.max(lastNum,0,...tasks.map(t=>t.num||0))+1; lastNum=n; saveLastNum(n); return n};

/* IMP-275 (HDR-57): גיבוי נתונים (I-040A.6, RMG-67.3ב) – קורא בלבד, לא כותב לנתונים. קובץ אחד: כל המשימות, כל אנשי הקשר, והמספר הגבוה של המשימות. הקבצים המצורפים – רק הרשימה שלהם, בלי התוכן */
function backupData(){
  const t=new Date(), p=x=>String(x).padStart(2,'0');
  const data={kind:'CRM backup',schema_version:1 /* IMP-284: מבנה הנתונים – src/schema.md */,version:APP_VERSION,made:t.toISOString(),counts:{tasks:tasks.length,contacts:contacts.length},meta:{last_num:lastNum},tasks:JSON.parse(JSON.stringify(tasks)),contacts:JSON.parse(JSON.stringify(contacts))};
  return {filename:'CRM גיבוי נתונים ('+p(t.getDate())+'-'+p(t.getMonth()+1)+'-'+t.getFullYear()+').json',data:JSON.stringify(data),n:data.counts};
}
/* IMP-298 (HDR-60; מוגן א.+ב., "מאשר" 08/12): שחזור מגיבוי. לא מוחק כלום (Lovable, Issue #19).
   restorePlan בודק את הקובץ ומחזיר מה יתווסף; restoreRun מוסיף את החסרים עם המזהה המקורי שלהם (כך הקישורים למשימות חוזרים מעצמם),
   ומעלה את המספר הגבוה (meta/numbers) אם צריך – אף פעם לא מוריד אותו.
   IMP-346 (שלב 5; מוגן א.+ב., "מאשר" 14/12): (1) כל רשומה נבדקת לפני השחזור (restoreBad) – רשומה לא תקינה לא נכנסת ומוצגת ברשימה;
   קובץ שבו מספר הרשומות לא תואם למה שכתוב בו – אזהרה. (2) הספירה נכונה: כשל בשמירת המספר הגבוה לא נספר כרשומה.
   (3) אפשר לבחור מה להוסיף, ולהחזיר משימה קיימת למצב שבגיבוי (restoreTask) – רק אם סימנת אותה. לפני השינוי נשמרת גרסה קודמת,
   ושדה שנראה כמו סיסמה נשאר כמו עכשיו. */
const RST_ID=/^[A-Za-z0-9_-]{1,80}$/, RST_DAY=/^\d{4}-\d{2}-\d{2}/;
function restoreBad(coll,it){
  if(!it||typeof it!=='object'||Array.isArray(it)) return 'רשומה שאינה בפורמט של הכלי';
  if(typeof it.id!=='string'||!RST_ID.test(it.id)) return 'מזהה לא תקין';
  if(Object.prototype.hasOwnProperty.call(it,'__proto__')||Object.prototype.hasOwnProperty.call(it,'constructor')) return 'רשומה שאינה בפורמט של הכלי';
  const no=v=>v===undefined||v===null, str=(...k)=>k.every(x=>no(it[x])||typeof it[x]==='string'), list=(...k)=>k.every(x=>no(it[x])||Array.isArray(it[x]));
  const obj=v=>v&&typeof v==='object'&&!Array.isArray(v);
  if(coll==='contacts'){
    if(!str('name','first_name','last_name','phone','email','role','company','department','site','site_title','kind')||!list('phones','emails')) return 'שדה עם תוכן מסוג לא נכון';
    return null }
  if(typeof it.text!=='string') return 'משימה בלי נושא';
  if(!no(it.num)&&!(Number.isInteger(it.num)&&it.num>0)) return 'מספר משימה לא תקין';
  if(!no(it.status)&&!['open','inbox','done'].includes(it.status)) return 'מצב משימה לא מוכר';
  for(const k of ['due','deadline','starts','period_end']) if(!no(it[k])&&it[k]!==''&&!(typeof it[k]==='string'&&RST_DAY.test(it[k]))) return 'תאריך לא תקין';
  if(!str('notes','details','list','ctx','vs_id','created','done_at','prev_status','repeat_mode')) return 'שדה עם תוכן מסוג לא נכון';
  if(!list('contact_ids','related','stages','branches','links','files')) return 'שדה עם תוכן מסוג לא נכון';
  if((it.contact_ids||[]).some(x=>typeof x!=='string')||(it.related||[]).some(x=>typeof x!=='string')) return 'קישור לא תקין לאיש קשר או למשימה';
  if((it.stages||[]).some(x=>!obj(x)||typeof x.text!=='string')||(it.branches||[]).some(x=>!obj(x))||(it.links||[]).some(x=>!obj(x))||(it.files||[]).some(x=>!obj(x))) return 'שלב, ענף, קישור או קובץ לא תקין';
  return null;
}
function restorePlan(txt){
  let b; try{b=JSON.parse(txt)}catch(_){return {err:'הקובץ הזה אינו קובץ גיבוי של הכלי.'}}
  if(!b||b.kind!=='CRM backup'||!Array.isArray(b.tasks)||!Array.isArray(b.contacts)) return {err:'הקובץ הזה אינו קובץ גיבוי של הכלי.'};
  if((b.schema_version||1)>1) return {err:'הגיבוי נוצר בגרסה חדשה יותר של הכלי. עדכן את הכלי ונסה שוב.'};
  const ln=Number(b.meta&&b.meta.last_num);
  const P={made:b.made||'',total:{tasks:b.tasks.length,contacts:b.contacts.length},add:{tasks:[],contacts:[]},diff:[],same:0,clash:[],bad:[],files:0,last_num:Number.isInteger(ln)&&ln>0?ln:0,partial:false};
  const c=b.counts; if(c&&typeof c==='object'&&((Number.isInteger(c.tasks)&&c.tasks!==b.tasks.length)||(Number.isInteger(c.contacts)&&c.contacts!==b.contacts.length))) P.partial={tasks:c.tasks,contacts:c.contacts};
  const eq=(a,c)=>{const k=x=>JSON.stringify(Object.keys(x).sort().reduce((o,n)=>(o[n]=x[n],o),{})); return k(a)===k(c)};
  const seen=new Set(), nums=new Set(tasks.map(t=>t.num).filter(Boolean));
  for(const [coll,arr] of [['contacts',b.contacts],['tasks',b.tasks]]){
    for(const it of arr){
      const why=restoreBad(coll,it); if(why){P.bad.push({coll,item:it,why}); continue}
      if(seen.has(coll+':'+it.id)){P.bad.push({coll,item:it,why:'מופיע פעמיים בקובץ'}); continue} seen.add(coll+':'+it.id);
      const cur=store(coll).find(x=>x.id===it.id);
      if(cur){ if(eq(cur,it)) P.same++; else P.diff.push({coll,item:it}); continue }
      if(coll==='tasks'&&it.num&&nums.has(it.num)){P.clash.push(it); continue}
      if(coll==='tasks'&&it.num) nums.add(it.num);
      P.add[coll].push(it); if(coll==='tasks'&&(it.files||[]).length) P.files++ } }
  P.pick=new Set([...P.add.contacts.map(x=>'contacts:'+x.id),...P.add.tasks.map(x=>'tasks:'+x.id)]); /* ברירת מחדל: כל החסרים, ושום משימה קיימת */
  return P;
}
/* משימה קיימת חוזרת למצב שבגיבוי: כל השדות חוץ מהמספר, מועד היצירה והקבצים (VER_SKIP). שדה שנראה כמו סיסמה – בגיבוי או עכשיו – נשאר כמו עכשיו.
   השמירה עם ver:'force' – לפני השינוי נשמרת גרסה קודמת (11-versions.js). מחזיר {ok, kept} */
async function restoreTask(it){
  const cur=tasks.find(x=>x.id===it.id); if(!cur) return {ok:false,kept:0};
  const patch={}; let kept=0;
  for(const k of new Set([...Object.keys(cur),...Object.keys(it)])){ if(VER_SKIP.includes(k)) continue;
    const nv=it[k]===undefined?null:clone(it[k]); if(verN(cur[k])===verN(nv)) continue;
    if(verSecret(k,nv)||verSecret(k,cur[k])){kept++; continue}
    patch[k]=nv }
  if(!Object.keys(patch).length) return {ok:true,kept,none:true};
  const before=clone(cur);
  await save('tasks',it.id,patch,{ver:'force'});
  const now=tasks.find(x=>x.id===it.id); const ok=!!now&&Object.keys(patch).every(k=>verN(now[k])===verN(patch[k]));
  return {ok,kept,before};
}
async function restoreRun(P){
  const pick=P.pick||new Set([...P.add.contacts,...P.add.tasks].map(x=>(P.add.tasks.includes(x)?'tasks:':'contacts:')+x.id));
  let n=0, bad=0, numFail=false, rep=0, repBad=0, kept=0, one=null;
  for(const coll of ['contacts','tasks']) for(const it of P.add[coll]){
    if(!pick.has(coll+':'+it.id)) continue;
    const {id,...data}=it; if(store(coll).some(x=>x.id===id)) continue; /* נוסף בינתיים ממקום אחר – לא דורסים */
    store(coll).push({id,...data});
    if(db){try{await Store.set(coll,id,data); n++}catch(e){bad++; if(coll==='tasks') tasks=tasks.filter(x=>x.id!==id); else contacts=contacts.filter(x=>x.id!==id)}} else n++ }
  const top=Math.max(P.last_num,0,...tasks.map(t=>t.num||0));
  if(top>lastNum){ if(db){try{const ref=Store.doc('meta','numbers'); const d=Store.data(await ref.get());
      const m=Math.max(top,Number(d&&d.last_num)||0); await ref.set({last_num:m}); lastNum=m}catch(_){numFail=true}} else lastNum=top }
  for(const x of P.diff){ if(x.coll!=='tasks'||!pick.has('tasks:'+x.item.id)) continue;
    const r=await restoreTask(x.item); kept+=r.kept; if(r.none) continue; if(r.ok){rep++; one=r.before} else repBad++ }
  render(); return {n,bad,numFail,rep,repBad,kept,undo:rep===1&&!n&&!bad&&!repBad?one:null};
}
/* מוגן: ב. מספרי המשימות – לא לשנות בלי אישור מפורש של היזם (I-040A.8) */
async function saveLastNum(n){ if(!db) return; try{await Store.set('meta','numbers',{last_num:n})}catch(_){} }
/* IMP-208 (מוגן ב., "מאשר – א, נעילה קצרה" 23/11): מספר למשימה חדשה ניתן רק תחת נעילה קצרה של המונה במאגר (acquire על meta/numbers):
   קוראים את המספר האחרון מהמאגר, נותנים את הבא, שומרים, ורק אז יוצרים. כך שתי לשוניות לא יקבלו אותו מספר (ביקורת GPT 1.2).
   בלי מאגר (תצוגה מקדימה) – nextNum כמו קודם. כשל – הודעה, ומחזירים null (לא יוצרים). */
const NUM_HOLDER='tab-'+Math.random().toString(36).slice(2,10);
async function allocNum(){
  if(!db) return nextNum();
  const ref=Store.doc('meta','numbers');
  try{
    if(typeof ref.acquire==='function'){
      let got=false;
      for(let i=0;i<25&&!got;i++){const r=await ref.acquire({holder:NUM_HOLDER,ttlMs:1000}); got=!!(r&&r.acquired); if(!got) await new Promise(ok=>setTimeout(ok,120+Math.random()*120))}
      if(!got) throw {code:'busy'};
    }
    const d=Store.data(await ref.get());
    const n=Math.max(Number(d&&d.last_num)||0,lastNum,0,...tasks.map(t=>t.num||0))+1;
    await ref.set({last_num:n}); lastNum=n; return n;
  }catch(e){showBanner('המשימה לא נוצרה: לא התקבל מספר מהמאגר. נסה שוב.'); return null}
}
const REPEAT={weekly:'כל שבוע',monthly:'כל חודש',yearly:'כל שנה'};
function nextDue(t){return RULES.nextDue(t,today())} /* IMP-321: הכלל ב-01-rules.js */
const LEAD={0:'בלי',7:'שבוע',14:'שבועיים',30:'חודש',60:'חודשיים'};
const fullD=s=>{const d=parse(s);return d.getDate()+'.'+(d.getMonth()+1)+'.'+d.getFullYear()};
function addInterval(s,rep){return RULES.addInterval(s,rep)}
function nextCycle(t){return RULES.nextCycle(t,today())}
function repeatLabel(t){
  if(!t.repeat) return null;
  if(t.repeat_mode==='done') return '↻ '+REPEAT[t.repeat]+' מיום הביצוע'+(t.lead_days?' · תזכורת '+LEAD[t.lead_days]+' לפני':'')+(t.period_end?' · בתוקף עד '+fullD(t.period_end):'');
  if(t.repeat==='yearly'&&t.due) return '↻ כל שנה ב־'+shortD(t.due);
  if(t.repeat==='monthly') return '↻ כל חודש ב־'+(t.repeat_day||(t.due?parse(t.due).getDate():''));
  return '↻ '+REPEAT[t.repeat];
}
function complete(t){
  if(t.status!=='done'&&t.repeat){
    undoData={coll:'tasks',item:{...t}};
    const nc=nextCycle(t); const patch={due:nc.due,status:'open',nag:false,last_done:new Date().toISOString()};
    if(t.repeat_mode==='done') patch.period_end=nc.period_end;
    save('tasks',t.id,patch);
    toast(t.repeat_mode==='done'?'בוצע. בתוקף עד '+fullD(nc.period_end)+', תזכורת ב־'+fullD(nc.due):'בוצע. המשימה תחזור ב־'+fullD(nc.due));
    return;
  }
  save('tasks',t.id,t.status==='done'?{status:t.prev_status||'open',done_at:null}:{status:'done',prev_status:t.status,done_at:new Date().toISOString()});
}
/* S-155: "בוצע" / "החזר" אומרים לאן המשימה עברה, ו"בטל" מחזיר. "החזר" פותח את המשימה בלשונית "כל הפתוחות" */
function doneToggle(t){
  const was=t.status==='done'; const rep=!was&&t.repeat; const before=clone(t);
  complete(t);
  if(rep) return;
  if(was){goTask(t);openId=t.id;render()}
  undoData={coll:'tasks',item:before};
  toast(was?'משימה #'+t.num+' הוחזרה לפתוחות':'משימה #'+t.num+' הסתיימה – נמצאת בלשונית "הסתיימו"');
}
/* IMP-305 (בדיקה ד): הוסרה setDue – לא היה בה שימוש */
/* IMP-222 (TSK-19, TSK-20, TSK-22, TSK-23): מיון מלשונית "למיון" – הודעה עם "בטל", והדף לא קופץ: המשימה הבאה עולה למקום של זו שמוינה, מתחת לעכבר */
async function triage(t,patch,label){
  const before={...t}; const h=document.documentElement.scrollHeight;
  document.body.style.minHeight=h+'px'; /* הדף לא מתקצר מיד, ולכן הדפדפן לא גולל למעלה */
  undoData=null; await save('tasks',t.id,patch);
  const cur=tasks.find(x=>x.id===t.id);
  if(!cur||Object.keys(patch).some(k=>cur[k]!==patch[k])) return; /* השמירה נכשלה – יש כבר הודעה (IMP-207) */
  undoData={coll:'tasks',item:before}; toast('משימה #'+t.num+' מוינה: '+label+'.');
}

