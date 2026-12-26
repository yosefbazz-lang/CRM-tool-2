/* ---------- Claude ---------- */
/* S-116: "שאל" (TSK-13) פותח את חלון Claude (WIN-4) בתוך שורת המשימה – בימין, מתחת לכפתורים, עם חץ אל "שאל". הדף לא זז. */
let askOpenId=null; const aiHome=document.createComment('ai-home'); const aiSec=document.getElementById('ai');
aiSec.parentNode.insertBefore(aiHome,aiSec);
function attachAsk(){
  if(!askOpenId) return; const sec=aiSec; const li=document.getElementById('task-'+askOpenId);
  if(!li){closeAsk();return}
  if(sec.parentNode!==li) li.append(sec);
  document.querySelectorAll('li.item.asking').forEach(x=>{if(x!==li)x.classList.remove('asking')}); li.classList.add('asking');
  sec.classList.add('inrow'); sec.hidden=false;
  li.querySelectorAll('.ask').forEach(b=>{if(!b.dataset.lbl){b.dataset.lbl='1';b.replaceChildren('✕ סגור');b.title='סגור את השאלה ל-Claude'}});
  const ab=li.querySelector('.row .acts .ask')||li.querySelector('.ask');
  if(ab){const sr=sec.getBoundingClientRect(), r=ab.getBoundingClientRect(); sec.style.setProperty('--ar',Math.max(10,Math.min(sr.width-34,r.left+r.width/2-sr.left-12))+'px')}
}
/* IMP-305 (בדיקה ד): הוסרה הפונקציה openAskInRow – לא היה בה שימוש (נקראה רק מ-askBtn שהוסרה) */
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&askOpenId){e.preventDefault();closeAsk()}}); /* S-119: Esc סוגר */
/* IMP-305 (בדיקה ד): הוסרה הפונקציה askHint – לא היה בה שימוש (נקראה רק מ-openAskInRow שהוסרה) */
function closeAsk(){
  const sec=aiSec; askOpenId=null; aiCtl&&aiCtl.abort&&aiCtl.abort();
  document.querySelectorAll('li.item.asking').forEach(x=>{x.classList.remove('asking');x.querySelectorAll('.ask[data-lbl]').forEach(b=>{delete b.dataset.lbl;b.replaceChildren(el('span',{'aria-hidden':'true'},'💬'),'שאל');b.title='שאל את Claude על המשימה'})});
  sec.classList.remove('inrow'); sec.hidden=true; aiHome.after(sec); sec.querySelector('.ai-head span').textContent='תשובת Claude'; if(aiSec.dataset.ph){aiSec.querySelector('#ai-input').placeholder=aiSec.dataset.ph}
}

let sampleFn=null, aiCtl=null;
function editBtn(t){ /* S-165: פותח את חלון העריכה של המשימה */
  return el('button',{class:'edbtn',type:'button',title:'ערוך את המשימה','aria-label':'ערוך את משימה #'+(t.num||''),
    onclick:()=>{closeAsk&&askOpenId&&closeAsk();keepRow(t.id,()=>{openId=t.id;render()});reveal('#task-'+CSS.escape(t.id)+' .editor','#task-'+CSS.escape(t.id),220)}},el('span',{'aria-hidden':'true'},'✏️'),'ערוך');
}
/* IMP-305 (בדיקה ד): הוסרה הפונקציה askBtn – לא היה בה שימוש */
/* S-159: דגל מצויר (עם מקל) במקום 🏁 – נראה אותו דבר בכל מכשיר, בצבע הכפתור */
const FLAG_SVG='<svg viewBox="0 0 16 18" width="1em" height="1.1em" focusable="false" style="vertical-align:-.2em"><rect x="1.5" y="1" width="1.6" height="16.5" rx=".8" fill="currentColor"/><g transform="translate(3.1,1.5)"><rect x=".5" y=".5" width="10.5" height="7.5" fill="none" stroke="currentColor" stroke-width="1"/><rect x="0" y="0" width="2.75" height="2.67" fill="currentColor"/><rect x="5.5" y="0" width="2.75" height="2.67" fill="currentColor"/><rect x="2.75" y="2.67" width="2.75" height="2.67" fill="currentColor"/><rect x="8.25" y="2.67" width="2.75" height="2.67" fill="currentColor"/><rect x="0" y="5.33" width="2.75" height="2.67" fill="currentColor"/><rect x="5.5" y="5.33" width="2.75" height="2.67" fill="currentColor"/></g></svg>';
function flagIco(){const s=document.createElement('span');s.setAttribute('aria-hidden','true');s.className='ico-flag';s.innerHTML=FLAG_SVG;return s}
/* השדות הישנים של איש קשר (keys, note) מוסתרים מהממשק ומההקשר של המודל. איש קשר נשלח למודל רק בשם, תפקיד וחברה,
   וכך שדה שיתווסף לנתונים בעתיד לא ייכנס למודל בלי החלטה מפורשת */
const aiContactLine=c=>[c.name,c.role,c.company].filter(Boolean).join(' – ')+(c.kind==='client'?' (עבורו אני מטפל)':'');
function taskBrief(t){
  const a=activeStage(t);
  /* S-79: Claude בדף מקבל גם את הגדרות החזרה, הפירוט וכל השלבים */
  return {num:t.num,text:t.text,status:t.status,due:t.due||null,nag:!!t.nag,list:t.list||null,ctx:t.ctx||null,
    repeat:t.repeat?{desc:repeatLabel(t).replace(/^↻ /,''),mode:t.repeat_mode==='done'?'מיום הביצוע':'תאריך קבוע',lead_days:t.lead_days||0,period_end:t.period_end||null}:null,
    details:(t.details||'').slice(0,400)||null,
    notes:(t.notes||'').slice(0,700)||null,
    branches:(t.branches||[]).length?t.branches.map((b,i)=>({letter:BL[i],title:b.title,for:b.for||null,waiting_for:b.wait||null,waiting_on_me:!!b.me,missing:b.missing||null,check_date:b.due||null,done:!!b.done_at,last_update:(b.log||[]).slice(-1)[0]||null})):null,
    stage:a?{kind:a.kind,text:a.text,count:a.count,total:a.total,due:a.due}:null,
    stages:(t.stages||[]).length?(t.stages||[]).map(s=>({text:s.text,kind:s.kind,due:s.due||null,done:!!s.done_at})):null,
    contacts:contactsFor(t).map(aiContactLine),related:relatedOf(t).map(x=>x.num),links:(t.links||[]).map(l=>l.title||l.url)};
}
const OPLABEL={done:'סמן כבוצעה',complete:'סיים את כל המשימה',postpone:'דחה ל',nag:'הפוך למנדנד',free:'הפוך לבהזדמנות',new:'משימה חדשה',note:'הוסף לפירוט',stage_ok:'שלב בדיקה: הצליח',stage_fail:'שלב בדיקה: לא הצליח',stage_plus:'מונה: +1',stage_step:'שלב בוצע',stage_notyet:'מעקב: נבדק, עדיין לא',reopen:'החזר לפתוחות'};
function describeAct(a){
  const t=tasks.find(x=>x.num===Number(a.num));
  const name=t?('#'+t.num+' '+t.text):(a.num?'#'+a.num+' (לא קיימת)':'');
  if(a.op==='new') return 'משימה חדשה: '+(a.text||'');
  if(a.op==='postpone') return name+' · דחה ל־'+(validDate(a.date)?shortD(a.date):'? (תאריך לא תקין, לא יבוצע)'); /* IMP-212 */
  if(a.op==='note'||a.op==='stage_fail') return name+' · '+OPLABEL[a.op]+(a.text?': '+a.text:'');
  /* IMP-282 (ביקורת GPT 1.2): "done" במשימה עם שלב פעיל מסמן רק את השלב – כתוב במפורש באישור; "complete" מסיים את כל המשימה */
  if(a.op==='done'&&t&&activeIdx(t)>=0) return name+' · השלב הפעיל בוצע (המשימה נשארת פתוחה)';
  return name+' · '+(OPLABEL[a.op]||a.op);
}
function applyAct(a){
  if(a.op==='new'){allocNum().then(num=>{if(num!=null) create('tasks',{num,text:String(a.text||'').trim()||'משימה חדשה',status:'inbox',due:null,list:null,created:new Date().toISOString()})});return true} /* IMP-208 */
  const t=tasks.find(x=>x.num===Number(a.num)); if(!t) return false;
  const st=t.stages||[]; const ai=activeIdx(t);
  switch(a.op){
    case 'done':
      if(ai>=0){const k=st[ai].kind;stageAction(t,ai,(k==='check'||k==='follow')?'ok':(k==='count'?'plus':'step'))} else if(t.status!=='done') complete(t);
      return true;
    case 'complete': if(t.status==='done') return false; complete(t); return true; /* IMP-282: כל המשימה, גם אם נשארו שלבים – כמו "🏁 סיים משימה" */
    case 'postpone': if(!validDate(a.date)) return false; /* IMP-212 */ save('tasks',t.id,{due:a.date,nag:false,status:t.status==='inbox'?'open':t.status}); return true;
    case 'nag': save('tasks',t.id,{nag:true,due:null,status:'open'}); return true;
    case 'free': save('tasks',t.id,{nag:false,due:null,status:'open'}); return true;
    case 'note': save('tasks',t.id,{notes:logLine(t.notes||'',String(a.text||''))}); return true;
    case 'stage_ok': if(ai<0||(st[ai].kind!=='check'&&st[ai].kind!=='follow')) return false; stageAction(t,ai,'ok'); return true;
    case 'stage_fail': if(ai<0||st[ai].kind!=='check') return false; stageAction(t,ai,'fail',String(a.text||'')); return true;
    case 'stage_plus': if(ai<0||st[ai].kind!=='count') return false; stageAction(t,ai,'plus'); return true;
    case 'stage_notyet': if(ai<0||st[ai].kind!=='follow') return false; stageAction(t,ai,'notyet',String(a.text||'')); return true;
    case 'stage_step': if(ai<0||st[ai].kind!=='step') return false; stageAction(t,ai,'step'); return true;
    case 'reopen': if(t.status!=='done') return false; complete(t); return true; /* S-145: כמו "↺ החזר" */
  }
  return false;
}
function aiPrompt(q,at){
  /* IMP-283 (ביקורת GPT 1.1, בחירת היזם 07/12 "רק מה שצריך"): שאלה על משימה – רק היא והמשימות הקשורות אליה.
     שאלה כללית – תקציר של המשימות הפתוחות: מספר, שם, תאריך, שלב פעיל. בלי פרטים קבועים, עדכונים, ענפים, קישורים ואנשי קשר */
  const slim=t=>{const a=activeStage(t); return {num:t.num,text:t.text,status:t.status,due:t.due||null,deadline:t.deadline||null,nag:!!t.nag,list:t.list||null,repeat:!!t.repeat,stage:a?{kind:a.kind,text:a.text,due:a.due||null}:null}};
  const relIds=at?new Set(relatedOf(at).map(x=>x.id)):null;
  const list=at?tasks.filter(t=>t.status!=='done'&&relIds.has(t.id)).map(taskBrief):tasks.filter(t=>t.status!=='done').map(slim);
  /* S-145: המשימה שנשאלת – כל הפרטים, גם כשהיא ב"בוצעו" */
  const focus=at?{...taskBrief(at),status:at.status,done_at:at.done_at||null,details:at.details||null,notes:String(at.notes||'').slice(-1500)}:null;
  const done=at?[]:tasks.filter(t=>t.status==='done').slice(-15).map(t=>({num:t.num,text:t.text}));
  return 'אתה עוזר בתוך כלי לניהול משימות אישי בשם "המשימות שלי". המשתמש כותב בעברית, ואתה עונה בעברית בלבד, בשפה מכובדת, פשוטה וקצרה.\n'+
  'היום: '+today()+' (ישראל).\n'+
  'סוגי משימות: nag=true פירושו "מנדנד כל יום"; בלי due ובלי nag = "בהזדמנות"; status inbox = עוד לא מוינה. stage = השלב הפעיל (step רגיל, check הצליח/לא הצליח, count מונה, follow מעקב חוזר: stage_notyet = נבדק ועדיין לא, stage_ok = התקבל). related = משימות קשורות.\n'+
  'איך הכלי עובד (אל תנחש מעבר לזה): משימה מופיעה ב"להיום" רק כשהתאריך שלה (due) הגיע, או כשהיא מנדנדת. אין התראות נפרדות ואין תזכורת לפני התאריך. '+
  'משימה מחזורית בתאריך קבוע: אחרי "סיים משימה" היא חוזרת באותו תאריך בתקופה הבאה (שבוע / חודש / שנה). '+
  'משימה מחזורית "מיום הביצוע": אחרי "סיים משימה" התקופה הבאה נספרת מיום הביצוע, והתאריך הבא הוא סוף התקופה פחות lead_days ימים ("להזכיר לפני"). '+
  'במשימה עם שלבים, התאריך הוא של השלב הפעיל; כשכל השלבים בוצעו במשימה מחזורית, השלבים מתחילים מחדש בתקופה הבאה. '+
  'הכפתורים בכלי (S-145; הפנה אליהם בשמם כשזה עוזר): בשורת כל משימה, בתיבה משמאל: בכל משימה "🏁 סיים משימה" (סוגר את כל המשימה; במשימה שהסתיימה הוא "↺ החזר", שמחזיר אותה לפתוחות ופותח אותה), "💬 שאל" (החלון הזה), "🗑️ מחק". במשימה עם שלב פעיל, באותה תיבה: שורה עליונה "עכשיו (שלב N מתוך M)" עם כפתורי השלב – "✅ שלב בוצע" לשלב רגיל, "✓ הצליח" / "✗ לא הצליח" לשלב בדיקה, "+1 מימוש" למונה, "✓ התקבל" / "⏳ עדיין לא" למעקב (אלה מסיימים רק את השלב); ושורה תחתונה "🏁 סיים משימה" (סוגר את כל המשימה גם אם נשארו שלבים) · שאל · מחק. לחיצה על המשימה פותחת חלון עריכה עם "💾 שמור" ו"✕ סגור", ובו: שלבים, "פרטים קבועים", טבלת "עדכונים" עם "✓ עדכן", קישורים, אנשי קשר ו"משימות קשורות" ("+ משימה קשורה חדשה"). לשוניות: להיום, למיון, כל הפתוחות, הסתיימו, אנשי קשר. משימה שהסתיימה נמצאת בלשונית "הסתיימו", ושם "↺ החזר". '+
  'ענפים (branches): משימה יכולה לכלול כמה ענפים, אחד לכל נושא או אדם שעבורו מטפלים. לכל ענף: על מי הוא ממתין (waiting_for; waiting_on_me=true פירושו שהוא ממתין למשתמש עצמו), מה חסר (missing), ותאריך בדיקה. בשורת המשימה הענפים מוצגים ככרטיסים; ענף שהסתיים מתקפל. עורכים ענפים בחלון העריכה, בקטע "ענפים": "＋ הוסף ענף", "＋ עדכון" (נרשם עם התאריך), "✓ ענף הסתיים". '+
  'אם מה שנשאל לא מופיע בנתונים כאן, אמור שאינך יודע, ואל תמציא הגדרות, שדות או כפתורים.\n'+
  (at?'המשימות הקשורות למשימה שהשאלה עליה (JSON):\n':'המשימות הפתוחות, בתקציר בלבד (JSON; בלי פרטים קבועים, עדכונים ואנשי קשר – אם צריך אותם, אמור למשתמש לשאול מתוך המשימה עצמה):\n')+JSON.stringify(list)+'\n'+
  'הסתיימו לאחרונה: '+JSON.stringify(done)+'\n'+
  (focus?'המשימה שהשאלה עליה, עם כל הפרטים (JSON; status=done פירושו שהיא בלשונית "הסתיימו"):\n'+JSON.stringify(focus)+'\n':'')+'\n'+
  'הבקשה של המשתמש (בין הסימנים «»):\n«'+q+'»\n\n'+
  'החזר רק אובייקט JSON אחד, בצורה הזו:\n'+
  '{"answer":"תשובה קצרה בעברית למשתמש","actions":[{"op":"done|complete|postpone|nag|free|new|note|stage_ok|stage_fail|stage_plus|stage_step|stage_notyet|reopen","num":9,"date":"YYYY-MM-DD","text":"..."}]}\n'+
  'כללים: הוסף פעולות רק כשהמשתמש ביקש במפורש לשנות משהו. בשאלה או בבקשת ניסוח (למשל לנסח הודעה), actions ריק, והתשובה המלאה ב-answer. '+
  'op=done במשימה עם שלב פעיל מסמן רק את השלב הפעיל, והמשימה נשארת פתוחה; כשהמשתמש מבקש לסיים את כל המשימה (גם אם נשארו שלבים) – op=complete. '+
  'op=reopen מחזיר משימה שבוצעה לפתוחות (רק למשימה עם status=done). op=new דורש text ולא num. postpone דורש date. note ו-stage_fail דורשים text. השתמש רק במספרי משימות מהרשימות כאן. '+
  'אל תכלול סיסמאות או פרטי כניסה. אל תפסוק הלכה למעשה; בשאלה כזו הפנה לרב.';
}
async function aiSubmit(e){
  e.preventDefault();
  const inp=document.getElementById('ai-input'), out=document.getElementById('ai-out'), acts=document.getElementById('ai-acts'), send=document.getElementById('ai-send'), stop=document.getElementById('ai-stop');
  const q=inp.value.trim(); if(!q||!sampleFn) return;
  out.hidden=false; out.textContent='חושב…'; acts.hidden=true; acts.replaceChildren(); send.disabled=true; stop.hidden=false;
  aiCtl=new AbortController();
  try{
    const at=askOpenId&&tasks.find(x=>x.id===askOpenId);
    const r=await sampleFn.json(aiPrompt(at?'לגבי משימה #'+at.num+' ('+at.text+'): '+q:q,at||null),{signal:aiCtl.signal,cache:false});
    const answer=r&&typeof r.answer==='string'?r.answer:'';
    const list=Array.isArray(r&&r.actions)?r.actions.filter(a=>a&&OPLABEL[a.op]):[];
    out.textContent=answer||(list.length?'אלה הפעולות שהבנתי מהבקשה:':'לא התקבלה תשובה.');
    if(list.length){
      const boxes=list.map((a,i)=>{const cb=el('input',{type:'checkbox',id:'ai-a-'+i,checked:true});return {a,cb,row:el('label',{for:'ai-a-'+i},cb,el('span',{},describeAct(a)))}});
      const go=el('button',{class:'btn primary small',type:'button',onclick:()=>{
        let ok=0,bad=0; boxes.forEach(({a,cb})=>{if(cb.checked){applyAct(a)?ok++:bad++}});
        acts.replaceChildren(el('div',{class:'small-hint'},'בוצעו '+ok+' פעולות'+(bad?' · '+bad+' לא בוצעו (מספר משימה, שלב או תאריך לא מתאימים)':'')));
        inp.value='';
      }},'בצע את המסומן');
      acts.replaceChildren(el('div',{class:'title'},'פעולות מוצעות, שום דבר לא ישתנה לפני האישור שלך:'),...boxes.map(b=>b.row),
        el('div',{class:'quick'},go,el('button',{class:'btn ghost small',type:'button',onclick:()=>{acts.hidden=true}},'ביטול')));
      acts.hidden=false;
    }
    if(answer&&!list.length) out.append(el('div',{class:'quick'},el('button',{class:'btn ghost small',type:'button',onclick:e2=>{
      const b=e2.currentTarget;copyText(answer).then(ok=>{b.textContent=ok?'הועתק':'ההעתקה לא הצליחה'})}},'העתק תשובה')));
  }catch(err){
    const c=err&&err.code;
    if(c==='cancelled') out.textContent=(err.text||'')||'נעצר.';
    else if(c==='not_granted'||c==='sampling_disabled'||c==='not_declared'||c==='capability_disabled'||c==='capability_removed'){if(askOpenId)closeAsk();aiSec.hidden=true;sampleFn=null;render()}
    else if(c==='rate_limited') out.textContent='יותר מדי בקשות כרגע. נסה שוב בעוד כמה דקות.';
    else if(c==='invalid_json') out.textContent='התשובה לא הגיעה בפורמט הנכון. נסה לנסח את הבקשה קצר יותר.';
    else out.textContent='לא הצלחתי לקבל תשובה. נסה שוב.';
  }finally{send.disabled=false;stop.hidden=true}
}
document.getElementById('ai-form').addEventListener('submit',aiSubmit);
document.getElementById('ai-stop').addEventListener('click',()=>aiCtl&&aiCtl.abort());
document.getElementById('ai-input').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();document.getElementById('ai-form').requestSubmit()}});
(async()=>{try{const sm=await window.claude?.use?.('sample'); if(sm){sampleFn=sm;render()}}catch(_){}})();

