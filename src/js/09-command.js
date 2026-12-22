/* IMP-206 (HDR-5, BOX-15): עד שהמשימות נטענו מהמאגר, "צור משימה" לא יוצר משימה – משימה שנוצרה לפני הטעינה נמחקה בטעינה (ביקורת GPT 1.3). הטקסט נשאר בשדה. */
let capWasLoaded=null;
function capBtn(){const b=document.getElementById('cap-submit'); if(!b) return; const w=!loaded&&!askMode;
  b.classList.toggle('loading',w); b.textContent=askMode?'💬 שלח ל-Claude \u200f(Enter)\u200f':w?'⏳ הכלי נטען…':'➕ צור משימה (Enter)';
  if(capWasLoaded!==loaded){const was=capWasLoaded; capWasLoaded=loaded; if(was===false) updateCmd()}}
function setAskMode(on,num){
  askMode=!!on&&!!sampleFn; const c=document.querySelector('.cmd');
  c.classList.toggle('asking',askMode);
  document.getElementById('ask-bar').hidden=!askMode;
  document.getElementById('ask-bar-txt').textContent=num?'💬 שאלה ל-Claude על #'+num:'💬 שאלה ל-Claude';
  capBtn(); /* IMP-206 */
  document.getElementById('ask-btn').hidden=askMode||!sampleFn;
  updateCmd();
}
function askClaude(){
  const inp=document.getElementById('capture'); const v=inp.value.trim(); if(!v){inp.focus();return}
  if(askOpenId) closeAsk();
  const a=document.getElementById('ai-input'); a.value=v; aiSec.hidden=false;
  document.getElementById('ai-form').requestSubmit(); inp.value=''; setAskMode(false);
}
document.getElementById('ask-cancel').addEventListener('click',()=>{const i=document.getElementById('capture');i.value='';setAskMode(false);i.focus()});
let capBusy=false; /* IMP-208: Enter כפול בזמן קבלת המספר לא יוצר שתי משימות */
document.getElementById('capture-form').addEventListener('submit',async e=>{
  e.preventDefault(); if(askMode){askClaude();return}
  if(!loaded){updateCmd();return} /* IMP-206: עוד לא נטען – לא יוצרים */
  const i=document.getElementById('capture'); const v=i.value.trim();
  if(!v){toast('כתוב קודם בשדה מה המשימה, ואז "צור משימה".');i.focus();return} /* IMP-227 (HDR-5): שדה ריק – הסבר, במקום לא כלום */
  if(capBusy) return; capBusy=true; let num; try{num=await allocNum()}finally{capBusy=false} if(num==null) return; /* IMP-208: בכשל הטקסט נשאר בשדה */
  if(i.value.trim()===v) i.value='';
  updateCmd(); create('tasks',{num,text:v,status:'inbox',due:null,list:null,created:new Date().toISOString()},id=>openNewTask(id,'נוצרה #'+num+'. אפשר לערוך עכשיו.'));
});
/* S-89: אחרי Enter ב-HDR-4 – מעבר ישיר לחלון העריכה (כמו S-86). כפתורי התאריך המהיר נמצאים בחלון (EDT-17). */
function openNewTask(id,msg){const t=tasks.find(x=>x.id===id); if(!t) return; document.getElementById('new-res').hidden=true;
  goTask(t); openId=id; render(); setTimeout(()=>{const e=document.getElementById('task-'+id);if(e)e.scrollIntoView({block:'start'});const f=document.getElementById('edit-text');if(f)f.focus({preventScroll:true})},80); toast(msg)}
/* S-83, HDR-22 (לא בשימוש מגרסה 50): אחרי יצירה – מיון מהיר מתחת לשדה, בלי לחפש את המשימה */
/* IMP-305 (בדיקה ד): הוסרה הפונקציה showNewRes – לא היה בה שימוש */
/* S-129: "הצג את כל התוצאות" מרחיב את הרשימה שמתחת לשדה (BOX-15), עם גלילה פנימית; הדף לא משתנה */
let cmdShowAll=false, cmdLastQ='';
function updateCmd(){
  const inp=document.getElementById('capture'), box=document.getElementById('cmd-res'), hint=document.getElementById('cmd-hint');
  const raw=inp.value; const q=norm(raw); const n=q.replace(/^#/,'');
  if(q!==cmdLastQ){cmdShowAll=false;cmdLastQ=q} box.classList.toggle('all',cmdShowAll);
  if(askMode){box.hidden=true;hint.hidden=false;hint.textContent='בלחיצה על Enter השאלה תישלח ל-Claude. לא תיווצר משימה.';return}
  hint.textContent='אחרי Enter נפתח חלון העריכה של המשימה החדשה. בזמן הכתיבה יופיעו כאן משימות ואנשי קשר דומים.';
  if(!loaded){if(!raw.trim()){box.hidden=true;hint.hidden=false;return} hint.hidden=true;box.hidden=false;box.replaceChildren(el('div',{class:'rhead'},'⏳ הכלי נטען… עוד רגע אפשר ליצור משימה. מה שכתבת נשאר בשדה.'));return} /* IMP-206 (BOX-15) */
  if(!(q.length>=2||/^\d+$/.test(n))){box.hidden=true;hint.hidden=false;return}
  hint.hidden=true; box.hidden=false;
  const cs=contacts.filter(c=>contactMatch(c,q));
  const ts=tasks.filter(taskHit(q,n)) /* IMP-358: גם משימות של איש קשר שמתאים לחיפוש */
    .sort((a,b)=>((String(b.num)===n)-(String(a.num)===n))||((a.status==='done')-(b.status==='done')));
  const tot=ts.length+cs.length;
  if(!tot){box.replaceChildren(el('div',{class:'rhead'},'לא נמצאו משימות דומות. Enter ייצור משימה חדשה.'));return}
  const tLink=ts.length?el('button',{class:'tlink rlink',type:'button',title:'הצג את המשימות כרשימה, עם סינון',onclick:()=>{inp.value='';updateCmd();openSearchFilter(raw.trim())}},ts.length===1?'משימה אחת':ts.length+' משימות'):null;
  const cLink=cs.length?el('button',{class:'tlink rlink',type:'button',title:'הצג את כרטיס איש הקשר',onclick:()=>{inp.value='';updateCmd();openId=null;const v=cs.length===1?cs[0].name:raw;query=v;document.getElementById('search').value=v;render()}},cs.length===1?'איש קשר אחד':cs.length+' אנשי קשר'):null;
  /* ג3 (בקשת היזם 25, 20/12/2026: "תוצאות החיפוש מוצגות בצורה מאד קטנה ולא ברורה"): כל תוצאה היא שורה ברורה – סוג (משימה / איש קשר) בתגית,
     ומספר המשימה מודגש. התגית מצוירת ב-CSS (rtask, rcont), ולכן הטקסט של השורה נשאר כמו קודם */
  const items=[...ts.map(t=>el('button',{class:'ritem rtask'+(t.status==='done'?' done':''),type:'button',onclick:()=>{inp.value='';updateCmd();goTask(t,{open:true})}},el('b',{class:'rnum'},'#'+t.num),' '+t.text+(t.status==='done'?' · בוצעה':''))),
    ...cs.map(c=>el('button',{class:'ritem rcont',type:'button',onclick:()=>{inp.value='';updateCmd();openId=null;query=c.name;document.getElementById('search').value=c.name;render()}},'👤 '+c.name))];
  box.replaceChildren(...[el('div',{class:'rhead'},'נמצאו ',tLink,(tLink&&cLink)?' ו':'',cLink,':'),...(cmdShowAll?items:items.slice(0,5)),
    (tot>5&&!cmdShowAll)?el('button',{class:'ritem rmore',type:'button',onclick:()=>{cmdShowAll=true;updateCmd();inp.focus({preventScroll:true})}},'הצג את כל '+tot+' התוצאות ↓'):null].filter(Boolean));
}
/* IMP-215 (HDR-4, BOX-15): החיפוש בזמן הכתיבה מחכה לרגע הפסקה (150ms), כדי שהרשימה לא תקפוץ בכל אות (LVB-5, 2) */
let cmdTimer=null;
document.getElementById('capture').addEventListener('input',()=>{if(document.getElementById('capture').value.trim()){const nb=document.getElementById('new-res');nb.hidden=true;nb.replaceChildren()} clearTimeout(cmdTimer); if(askMode&&!document.getElementById('capture').value.trim()) setAskMode(false); else if(!document.getElementById('capture').value.trim()) updateCmd(); else cmdTimer=setTimeout(updateCmd,150)});
document.getElementById('ask-btn').addEventListener('click',askClaude);
/* S-128: תוצאות החיפוש בשדה (BOX-15) נסגרות בלחיצה מחוץ לשדה, ב-Esc, ובבחירה ב"הצג את כל התוצאות". הטקסט נשאר; חזרה לשדה מציגה אותן שוב */
function hideCmdRes(){const b=document.getElementById('cmd-res'); if(b&&!b.hidden){b.hidden=true; const h=document.getElementById('cmd-hint'); if(h) h.hidden=false}}
/* ג2 (בקשת היזם 24, 20/12/2026; HDR-40): לחיצה על הכפתור הצף "מצב תיקון", וכל לחיצה בזמן מצב תיקון (סימון לביקורת, לא פעולה),
   לא סוגרות את תוצאות החיפוש. אותו כלל גם ל"＋ הוסף" (05-task-boxes.js) ולרשימה הנפתחת (03-stages.js) – fixKeep */
const fixKeep=e=>document.body.classList.contains('fixmode')||!!(e.target&&e.target.closest&&e.target.closest('#fix-float'));
document.addEventListener('pointerdown',e=>{if(fixKeep(e)) return; if(!e.target.closest('.cmd')) hideCmdRes()},true);
/* IMP-215 (HDR-4): Esc ראשון סוגר את רשימת התוצאות (כמו קודם); Esc נוסף, כשהרשימה כבר סגורה, מנקה את השדה (LVB-5, 2) */
document.getElementById('capture').addEventListener('keydown',e=>{if(e.key!=='Escape') return; const b=document.getElementById('cmd-res'), i=e.target;
  clearTimeout(cmdTimer); if(b&&!b.hidden){hideCmdRes();return} if(i.value){i.value=''; if(askMode) setAskMode(false); else updateCmd()}});
for(const ev of ['focus','click']) document.getElementById('capture').addEventListener(ev,()=>{if(document.getElementById('capture').value.trim()&&document.getElementById('cmd-res').hidden) updateCmd()});
document.getElementById('ai-close').addEventListener('click',()=>{if(askOpenId) closeAsk(); else aiSec.hidden=true});
document.getElementById('search').addEventListener('input',e=>{query=e.target.value;openId=null;render()});


