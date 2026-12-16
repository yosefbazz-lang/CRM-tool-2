/* ---------- גרסאות קודמות של משימה (IMP-344; מוגן א., היזם: "מאשר" 13/12/2026) ----------
   לפני כל שינוי במשימה (save) נשמר עותק של המצב הקודם שלה, באוסף נפרד במאגר: versions/<מזהה המשימה> = {list:[{at,data}]}, מהחדש לישן.
   - עד VER_MAX גרסאות לכל משימה. הישנות נמחקות.
   - כמה שינויים רצופים בתוך VER_GAP נשמרים כגרסה אחת (המצב שלפני הרצף).
   - בלי הקבצים המצורפים (נשמרים מיד ולא חוזרים), בלי המספר והמזהה.
   - לא נכנס לגיבוי לדרייב (backupData קורא רק tasks ו-contacts).
   - שדה שנראה כמו סיסמה (RULES.looksSecret) לא נשמר בגרסה. שמו נרשם ב-hid, ובהחזרה הוא נשאר כמו עכשיו (היזם: "להוסיף" 14/12/2026).
   - שמירת הגרסה לא עוצרת ולא מכשילה את השמירה עצמה: כשל – בשקט. */
const VER_MAX=20, VER_GAP=5*60*1000;
const VER_SKIP=['id','num','created','files'];
const verCache=new Map();
let verQ=Promise.resolve();
/* האם שדה נראה כמו סיסמה: כל הטקסטים שבו, בלי מזהים (מזהה ארוך יכול להיראות כמו סיסמה) */
const VER_NOCHK=['contact_ids','related','vs_id'];
function verSecret(k,v){
  if(VER_NOCHK.includes(k)) return false;
  const out=[]; const walk=(x,key)=>{if(typeof x==='string'){if(!/^(id|for|url)$/.test(key||'')) out.push(x)} else if(Array.isArray(x)) x.forEach(y=>walk(y,key)); else if(x&&typeof x==='object') for(const n in x) walk(x[n],n)};
  walk(v,''); return out.length>0&&RULES.looksSecret(out.join('\n'));
}
const verSnap=t=>{const o={}, hid=[]; for(const k in t) if(!VER_SKIP.includes(k)&&t[k]!==undefined&&t[k]!==null){if(verSecret(k,t[k])) hid.push(k); else o[k]=clone(t[k])} if(hid.length) o.hid=hid; return o};
const verHid=v=>Array.isArray(v&&v.hid)?v.hid:[];
const verSame=(a,b)=>{const k=x=>JSON.stringify(Object.keys(x).sort().reduce((o,n)=>(o[n]=x[n],o),{})); return k(a)===k(b)};
/* קוראים מהמאגר בכל פעם (גם לפני כתיבה), כדי לא לדרוס גרסאות שנשמרו ממחשב או טלפון אחר. בלי מאגר / כשל קריאה – מה שיש בזיכרון */
async function verLoad(id){
  let L=verCache.get(id)||[];
  if(db){try{const d=Store.data(await Store.doc('versions',id).get()); if(d&&Array.isArray(d.list)) L=d.list}catch(_){}}
  verCache.set(id,L); return L;
}
/* נקרא מ-save לפני שהשינוי נכנס. force – תמיד גרסה חדשה (לפני "החזר לגרסה הזו", כדי שאפשר יהיה לחזור ממנה) */
function keepVersion(t,patch,force){
  if(!t||!t.id||Object.keys(patch).every(k=>VER_SKIP.includes(k))) return;
  const data=verSnap(t), at=new Date().toISOString(), id=t.id;
  verQ=verQ.then(async()=>{
    const L=await verLoad(id); const top=L[0];
    if(top&&verSame(top.data,data)) return;
    if(!force&&top&&Date.now()-Date.parse(top.at)<VER_GAP) return;
    L.unshift({at,data}); L.splice(VER_MAX);
    if(db){try{await Store.set('versions',id,{list:L})}catch(_){}}
  }).catch(()=>{});
}
async function dropVersions(id){
  verCache.set(id,[]);
  if(db){try{await Store.del('versions',id)}catch(_){showBanner('הגרסאות הקודמות לא נמחקו. נסה שוב.');return false}}
  return true;
}
/* מה ההבדל בין גרסה לבין המצב עכשיו – לפי שדה, בשפה של הכלי */
const VER_F=[['text','נושא'],['status','מצב'],['details','פרטים קבועים'],['notes','עדכונים'],['due','תאריך'],['deadline','מועד אחרון'],['nag','מנדנדת כל יום'],
  ['list','רשימה'],['ctx','איך מבצעים'],['vs_id','מול מי'],['contact_ids','אנשי קשר'],['stages','שלבים'],['branches','ענפים'],['links','קישורים'],['related','משימות קשורות'],
  ['repeat','חזרה']];
const VER_ST={open:'פתוחה',inbox:'למיון',done:'הסתיימה'};
function verShow(k,v){
  if(v===undefined||v===null||v===''||(Array.isArray(v)&&!v.length)) return [];
  const cn=id=>{const c=contacts.find(x=>x.id===id); return c?c.name:'(איש קשר שנמחק)'};
  switch(k){
    case 'details': case 'notes': return String(v).split('\n').filter(x=>x.trim());
    case 'due': case 'deadline': return [fullD(v)];
    case 'status': return [VER_ST[v]||v];
    case 'nag': return [v?'כן':'לא'];
    case 'ctx': return [CTX[v]||v];
    case 'vs_id': return [cn(v)];
    case 'contact_ids': return v.map(cn);
    case 'stages': return v.map(s=>(s.done_at?'✓ ':'○ ')+(s.text||''));
    case 'branches': return v.map(b=>(b.done_at?'✓ ':'○ ')+(b.title||''));
    case 'links': return v.map(l=>l.title||l.url||'');
    case 'related': return v.map(id=>{const x=tasks.find(y=>y.id===id); return x?'#'+x.num+' '+x.text:'(משימה שנמחקה)'});
    case 'repeat': return [REPEAT[v]||(v&&v.every)||String(v)];
    default: return [typeof v==='object'?JSON.stringify(v):String(v)];
  }
}
/* ריק = אין: null, false, טקסט ריק ורשימה ריקה נחשבים אותו דבר (כמו בשאר הכלי) */
const verN=v=>JSON.stringify(v===undefined||v===false||v===''||(Array.isArray(v)&&!v.length)?null:v);
function verDiff(old,cur){
  const out=[]; const known=new Set(VER_F.map(x=>x[0]));
  const hid=verHid(old);
  for(const [k,lab] of VER_F){ if(hid.includes(k)||verN(old[k])===verN(cur[k])) continue; const was=verShow(k,old[k]), now=verShow(k,cur[k]);
    if(JSON.stringify(was)===JSON.stringify(now)) continue; /* הבדל פנימי בלבד (למשל מזהה של שלב) – לא מציגים */
    out.push({k,lab,was,now})}
  const other=[...new Set([...Object.keys(old),...Object.keys(cur)])].filter(k=>k!=='hid'&&!hid.includes(k)&&!known.has(k)&&!VER_SKIP.includes(k)&&verN(old[k])!==verN(cur[k]));
  if(other.length) out.push({k:'other',lab:'הגדרות נוספות',was:[],now:[],other:true});
  return out;
}
const verWhen=iso=>{const d=new Date(iso), p=x=>String(x).padStart(2,'0'); const days=Math.round((new Date(today())-new Date(d.toISOString().slice(0,10)))/864e5);
  return (days===0?'היום':days===1?'אתמול':d.getDate()+'.'+(d.getMonth()+1)+'.'+d.getFullYear())+', '+p(d.getHours())+':'+p(d.getMinutes())};
const verFrom=iso=>{const s=verWhen(iso); return /^\d/.test(s)?'מ־'+s:'מ'+s}; /* "מהיום, 15:27" · "מ־9.12.2026, 09:15" */
/* החזרה לגרסה: כל השדות חוזרים למה שהיו בה (חוץ מהקבצים). המצב שלפני ההחזרה נשמר כגרסה, ו"בטל" זמין 7 שניות */
async function restoreVersion(t,v){
  const cur=tasks.find(x=>x.id===t.id); if(!cur) return;
  const before=clone(cur), patch={};
  const hid=verHid(v.data); /* שדה שלא נשמר כי נראה כמו סיסמה – נשאר כמו עכשיו */
  for(const k of new Set([...Object.keys(cur),...Object.keys(v.data)])){ if(VER_SKIP.includes(k)||k==='hid'||hid.includes(k)) continue; const nv=v.data[k]===undefined?null:clone(v.data[k]); if(verN(cur[k])!==verN(nv)) patch[k]=nv }
  if(!Object.keys(patch).length){toast('המשימה כבר זהה לגרסה הזו.');return}
  await save('tasks',t.id,patch,{ver:'force'});
  const now=tasks.find(x=>x.id===t.id); if(!now||Object.keys(patch).some(k=>verN(now[k])!==verN(patch[k]))) return; /* השמירה נכשלה – יש כבר הודעה */
  undoData={coll:'tasks',item:before}; toast('משימה #'+t.num+' הוחזרה לגרסה '+verFrom(v.at)+'.');
}
/* החלון: רשימת הגרסאות (מהחדשה לישנה), ולחיצה על גרסה מראה מה ישתנה אם מחזירים אותה */
async function versionsWin(t,dirty){
  document.querySelectorAll('#verwin').forEach(e=>e.remove());
  const body=el('div',{class:'restbody verbody'},el('p',{},'טוען…'));
  const ttl=el('h2',{id:'verwin-t'},'🕘 גרסאות קודמות – #'+t.num);
  const close=()=>{w.remove(); document.removeEventListener('keydown',esc,true)};
  const esc=e=>{if(e.key==='Escape'){e.stopPropagation();close()}};
  const w=el('div',{class:'logwin',id:'verwin',dir:'rtl',role:'dialog','aria-modal':'true','aria-labelledby':'verwin-t'},
    el('div',{class:'logbox restbox'},el('div',{class:'loghead'},ttl,el('button',{class:'xclose xstatic verx',type:'button','aria-label':'סגור את חלון הגרסאות',title:'סגור',onclick:close},'✕')),body));
  w.addEventListener('click',e=>{if(e.target===w) close()});
  document.addEventListener('keydown',esc,true);
  document.body.append(w);
  const L=await verLoad(t.id);
  const list=()=>{
    const cur=tasks.find(x=>x.id===t.id)||t;
    const parts=[el('p',{class:'rnote'},'לפני כל שינוי במשימה נשמר עותק של מה שהיה בה, עד '+VER_MAX+' עותקים. בחר גרסה כדי לראות מה ישתנה אם תחזיר אותה.')];
    if(!L.length) parts.push(el('p',{},'עוד אין גרסאות קודמות למשימה הזו. הן יתחילו להישמר מהשינוי הבא.'));
    else parts.push(el('ul',{class:'verlist'},...L.map(v=>{const d=verDiff(v.data,cur);
      return el('li',{},el('button',{class:'verrow',type:'button',onclick:()=>one(v)},el('b',{},verWhen(v.at)),el('span',{class:'vsum'},d.length?'שונה עכשיו: '+d.map(x=>x.lab).join(', '):'זהה למצב עכשיו')))})));
    if(L.length) parts.push(el('button',{class:'btn ghost small verdrop',type:'button',onclick:async()=>{if(!confirm('למחוק את כל הגרסאות הקודמות של משימה #'+t.num+'? אי אפשר לבטל.')) return; if(await dropVersions(t.id)){L.length=0; list(); toast('הגרסאות הקודמות נמחקו.')}}},'🗑 מחק את הגרסאות הקודמות של המשימה'));
    body.replaceChildren(...parts); ttl.textContent='🕘 גרסאות קודמות – #'+t.num;
  };
  const one=v=>{
    const cur=tasks.find(x=>x.id===t.id)||t; const d=verDiff(v.data,cur);
    const lines=(arr,other,cls)=>el('ul',{class:'vlines'},...(arr.length?arr.map(x=>el('li',{class:other.includes(x)?'':cls},x)):[el('li',{class:'vempty'},'(ריק)')]));
    const parts=[el('p',{},'הגרסה '+verFrom(v.at)+', לעומת המשימה עכשיו:')];
    if(!d.length) parts.push(el('p',{},'✅ זהה למצב עכשיו. אין מה להחזיר.'));
    for(const x of d){
      if(x.other){parts.push(el('div',{class:'vfield'},el('b',{},x.lab),el('p',{class:'rnote'},'הגדרות פנימיות (למשל חזרה או תזכורת) – יחזרו גם הן.')));continue}
      parts.push(el('div',{class:'vfield'},el('b',{},x.lab),el('div',{class:'vcols'},
        el('div',{class:'vcol vwas'},el('span',{class:'vhd'},'בגרסה הזו'),lines(x.was,x.now,'vback')),
        el('div',{class:'vcol vnow'},el('span',{class:'vhd'},'עכשיו'),lines(x.now,x.was,'vgone')))));
    }
    const hid=verHid(v.data); if(hid.length){const lab=k=>(VER_F.find(x=>x[0]===k)||[k,'הגדרות נוספות'])[1];
      parts.push(el('p',{class:'rnote vhid'},'🔒 '+[...new Set(hid.map(lab))].join(', ')+': לא נשמר בגרסה הזו, כי נראה כמו סיסמה. אם תחזיר את הגרסה, זה יישאר כמו עכשיו.'))}
    if((cur.files||[]).length) parts.push(el('p',{class:'rnote'},'📎 הקבצים המצורפים לא משתנים.'));
    if(dirty&&dirty()) parts.push(el('p',{class:'wwarn'},'יש שינויים בחלון העריכה שעוד לא שמרת. אם תחזיר את הגרסה, הם לא יישמרו.'));
    parts.push(el('div',{class:'restacts'},
      d.length?el('button',{class:'btn primary vergo',type:'button',onclick:async()=>{close(); await restoreVersion(t,v)}},'↺ החזר לגרסה הזו'):null,
      el('button',{class:'btn ghost verback',type:'button',onclick:list},'→ לכל הגרסאות')));
    body.replaceChildren(...parts.filter(Boolean));
  };
  list();
}
