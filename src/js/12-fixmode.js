/* ---------- מצב תיקון: מזהה קבוע לכל סוג רכיב (RMG, לוח המחקרים הודעה 28) ---------- */

/* S-107: כשהשדה יוצא מהמסך בגלילה – הוא צף בראש המסך. מקום שמור (cmd-spot) מונע קפיצה של הדף.
   S-109: השדה הצף נשאר ברוחב ובמיקום של העמודה שלו – כדי שלא יכסה את BOX-9 "מה מחכה לך היום" שלידו. */
(function(){const cmd=document.getElementById('cmd'),spot=document.getElementById('cmd-spot');if(!cmd||!spot)return;
 /* ג5 (T135, היזם 20/12: "בגלילה השדה נעשה צר באמצע והכרטיסים נחתכים מתחתיו"): הפס הצף נשאר לכל רוחב המסך (IMP-354), אבל השדה שבתוכו
    נשאר באותו רוחב ובאותו מקום כמו לפני הגלילה – הריווח בצדדים נקבע לפי המקום של השדה לפני שצף (measure), ולא 760 באמצע. והגובה השמור (--cmdh)
    מתעדכן בכל מעבר לצף ובכניסה ויציאה מהשדה, כי הפס הצף נמוך יותר ובטלפון הכפתורים מופיעים רק בכניסה (IMP-335) */
 let pad=null, ir=null; /* [שמאל, ימין]: המרחק מקצה המסך לתוכן של השדה, כפי שהיה לפני שצף */
 const setH=()=>document.documentElement.style.setProperty('--cmdh',cmd.offsetHeight+'px');
 const measure=()=>{const fl=cmd.classList.contains('floating'); if(fl) cmd.classList.remove('floating');
  const st=cmd.style, keep=[st.left,st.width,st.paddingLeft,st.paddingRight]; st.left=st.width=st.paddingLeft=st.paddingRight='';
  const cr=cmd.getBoundingClientRect(), cs=getComputedStyle(cmd), vw=document.documentElement.clientWidth;
  pad=[cr.left+parseFloat(cs.paddingLeft)+parseFloat(cs.borderLeftWidth), vw-cr.right+parseFloat(cs.paddingRight)+parseFloat(cs.borderRightWidth)];
  const ci=document.getElementById('capture'); ir=ci?ci.getBoundingClientRect():null;
  [st.left,st.width,st.paddingLeft,st.paddingRight]=keep; if(fl) cmd.classList.add('floating')};
 function chk(){const r=spot.getBoundingClientRect();const fl=cmd.classList.contains('floating');
  if(!fl&&r.top<0){measure(); spot.style.minHeight=cmd.offsetHeight+'px';cmd.classList.add('floating')}
  else if(fl&&r.top>=0){cmd.classList.remove('floating');spot.style.minHeight='';cmd.style.left=cmd.style.width=cmd.style.paddingLeft=cmd.style.paddingRight=''}
  if(cmd.classList.contains('floating')&&pad){cmd.style.left=r.left+'px';cmd.style.width=r.width+'px';cmd.style.paddingLeft=Math.max(0,pad[0])+'px';cmd.style.paddingRight=Math.max(0,pad[1])+'px'}
  /* תיקון קטן אחרי שהפס צף: הקצוות של שדה ההקלדה בדיוק במקום שהיו (הבדל של פס גלילה או גבול). הבדל גדול – זה שינוי מכוון, כמו הכפתורים שמוסתרים בטלפון */
  if(!fl&&cmd.classList.contains('floating')&&pad&&ir){const ci=document.getElementById('capture'), i2=ci&&ci.getBoundingClientRect();
   if(i2){const dl=ir.left-i2.left, dr=i2.right-ir.right; if(Math.abs(dl)<=40) pad[0]+=dl; if(Math.abs(dr)<=40) pad[1]+=dr;
    cmd.style.paddingLeft=Math.max(0,pad[0])+'px';cmd.style.paddingRight=Math.max(0,pad[1])+'px'}}
  if(fl!==cmd.classList.contains('floating')) setH()}
 /* S-140: גובה השדה הצף – כדי שקפיצה למשימה בעריכה תעצור מתחתיו ולא תסתיר את תיבת הכפתורים */
 for(const ev of ['focusin','focusout']) cmd.addEventListener(ev,()=>setTimeout(setH,0));
 window.addEventListener('scroll',chk,{passive:true});window.addEventListener('resize',()=>{if(cmd.classList.contains('floating')) measure(); chk();setH()});chk();setH()})();
const APP_VERSION=292;
const APP_SEMVER='0.30.1'; /* D-047 (היזם 23/12): המספר החדש MAJOR.MINOR.PATCH. בכל שחרור משנים אותו יחד עם APP_VERSION: MINOR ביכולת חדשה, PATCH בתיקון */
let fixMode=false; const fixTip=document.createElement('div'); fixTip.className='fixtip'; fixTip.hidden=true; document.body.append(fixTip);
/* S-97: כפתור מצב תיקון צף בפינה (HDR-40), ותגית שמעתיקה את המזהה שלו (HDR-41) */
const fixFloat=el('div',{id:'fix-float'},
  el('button',{id:'fix-float-btn',type:'button',class:'btn small','aria-pressed':'false',onclick:e=>{e.stopPropagation();setFix(!fixMode)}},'🛠️ מצב תיקון: כבוי'),
  el('button',{id:'fix-float-copy',type:'button',class:'btn small ghost',hidden:true,
    onclick:e=>{e.stopPropagation();const txt='[HDR-40] כפתור "מצב תיקון" (הצף, בפינה)';copyText(txt).then(ok=>toast(ok?'הועתק להדבקה בשיחה: '+txt:'ההעתקה לא הצליחה. סמן את הטקסט כאן והעתק: '+txt))}},'📋 HDR-40'));
document.body.append(fixFloat);
/* S-152: רווח בתחתית הדף בגובה הידית או הפס (נמדד בפועל) */
const fixPad=()=>{document.documentElement.style.setProperty('--fixpad','0px')}; /* S-185: הלשונית בצד, ואין צורך ברווח בתחתית */
try{new ResizeObserver(fixPad).observe(fixFloat)}catch(_){} addEventListener('resize',fixPad); fixPad();
/* IMP-237 (TSK-12): במצב תיקון קישור לא נפתח – הכתובת יוצאת מהקישור עד שמצב התיקון נסגר (גם בקישורים שנוצרים בזמן מצב התיקון) */
function fixHrefs(){if(fixMode){document.querySelectorAll('a[href]:not(#fix-float a)').forEach(a=>{a.dataset.fixhref=a.getAttribute('href');a.removeAttribute('href')})}
  else document.querySelectorAll('a[data-fixhref]').forEach(a=>{a.setAttribute('href',a.dataset.fixhref);delete a.dataset.fixhref})}
const fixHrefObs=new MutationObserver(()=>{if(fixMode&&document.querySelector('a[href]:not(#fix-float a)')) fixHrefs()});
function setFix(on){fixMode=on;document.body.classList.toggle('fixmode',on); fixHrefs(); if(on) fixHrefObs.observe(document.body,{childList:true,subtree:true}); else fixHrefObs.disconnect();
  const fb=document.getElementById('fix-float-btn');fb.setAttribute('aria-pressed',String(on));fb.textContent=on?'🛠️ מצב תיקון: פועל ✕':'🛠️ מצב תיקון: כבוי';document.getElementById('fix-float-copy').hidden=!on;
  document.getElementById('fix-banner').hidden=!on; fixPad(); if(!on){fixTip.hidden=true;document.querySelectorAll('.cid-hover').forEach(x=>x.classList.remove('cid-hover'))}}
/* S-176: יציאה ממצב תיקון במקש Esc (היזם, 17/11/2026). קודם למקשי Esc האחרים, כדי שלא ייסגר גם חלון */
escWinCapture(10,e=>{if(fixMode){e.preventDefault();e.stopImmediatePropagation();setFix(false)}});
/* IMP-218 (WIN-1): Esc סוגר את חלון העריכה של משימה גם כשהמיקוד לא בתוך החלון (למשל אחרי לחיצה על רקע הדף) – כמו Esc בתוך החלון.
   לא כשפתוח חלון אחר (יומן, קוד, תפריט "עוד", שאלה ל-Claude), ולא כשהמיקוד בשדה אחר מחוץ לחלון */
escCapture(20,e=>{
  if(e.defaultPrevented||e.cancelBubble||!openId) return;
  const a=document.activeElement;
  if(a&&a.closest&&a.closest('.editor,input,textarea,select,[contenteditable="true"],.ccard,.cmd,#ai,.logwin,.toast')) return;
  for(const id of ['codewin','more-pop']){const w=document.getElementById(id); if(w&&!w.hidden) return}
  if(typeof askOpenId!=='undefined'&&askOpenId) return;
  if(!document.querySelector('.editor')) return;
  const id=openId; openId=null; actsOpen.delete(id); render();
}); /* בשלב הלכידה – לפני שחלון אחר נסגר באותו Esc */
const inFix=e=>fixMode&&!e.target.closest('#fix-float');
/* S-112: רכיב מושבת (למשל EDT-4 כשיש שלבים) לא מקבל לחיצות. במצב תיקון הלחיצה עוברת דרכו, ומזהים אותו לפי המקום */
const hitDisabled=(x,y)=>[...document.querySelectorAll('[data-cid]:disabled')].find(d=>{const r=d.getBoundingClientRect();return r.width&&x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom});
const fixCid=e=>(e.clientX!=null&&hitDisabled(e.clientX,e.clientY))||e.target.closest('[data-cid]');
for(const ev of ['mousedown','pointerdown','focusin','keydown']) document.addEventListener(ev,e=>{if(inFix(e)&&e.target.closest('[data-cid]')&&ev!=='keydown'){e.preventDefault();}},true);
document.addEventListener('click',e=>{
  if(!inFix(e)) return; const c=fixCid(e); e.preventDefault(); e.stopPropagation(); if(!c){toast('לרכיב הזה אין מזהה. לחץ על הרכיב עצמו, או כתוב לי במילים איפה הוא.');return}
  const txt=cidText(c); copyText(txt).then(ok=>toast(ok?'הועתק להדבקה בשיחה: '+txt:'ההעתקה לא הצליחה. סמן את הטקסט כאן והעתק: '+txt));
  /* IMP-219 (HDR-50): במצב תיקון "⚙️ עוד" גם נפתח (ונסגר בלחיצה נוספת), כדי שאפשר יהיה להעתיק את המזהים של מה שבתוכו */
  if(c.id==='more-btn'){const mp=document.getElementById('more-pop'); mp.hidden=!mp.hidden; c.setAttribute('aria-expanded',String(!mp.hidden)); const fc=c.querySelector('.fcaret'); if(fc) fc.textContent=mp.hidden?'▾':'▴'}
},true);
const fixHover=e=>{if(!fixMode)return;const c=e.target.closest&&e.target.closest('#fix-float')?null:fixCid(e); /* S-144: בלי בועה על כפתורי מצב התיקון ועל התגיות */if(!c){fixTip.hidden=true;document.querySelectorAll('.cid-hover').forEach(x=>x.classList.remove('cid-hover'));return}
  document.querySelectorAll('.cid-hover').forEach(x=>x.classList.remove('cid-hover')); c.classList.add('cid-hover');
  fixTip.textContent=cidText(c)+' · לחץ להעתקה'; fixTip.hidden=false;};
document.addEventListener('mouseover',fixHover);
let fixLastDis=null; document.addEventListener('mousemove',e=>{if(!fixMode)return;const d=hitDisabled(e.clientX,e.clientY)||null;if(d!==fixLastDis){fixLastDis=d;fixHover(e)}});
document.addEventListener('mousemove',e=>{if(!fixMode||fixTip.hidden)return;fixTip.style.top=Math.min(innerHeight-40,e.clientY+18)+'px';fixTip.style.left=Math.max(8,Math.min(innerWidth-fixTip.offsetWidth-8,e.clientX-fixTip.offsetWidth/2))+'px'});
/* ו1 (T130; היזם 22/12 01:17: "אני לא צריך גם את התיבה מה השתנה, אני לא עוקב אחרי זה, ממילא הכל נמצא במאגר"):
   סימון השינויים הוסר – התיבה "בגרסה N השתנו", "כבה סימון", המסגרות והתגיות. CHANGED ו-CHANGED_S נשארים כרישום (T67), ולא מוצגים.
   מספר הגרסה מוצג בצניעות בתפריט "⚙️ עוד" (HDR-73), כדי שאפשר יהיה לדעת איזו גרסה רצה */
{const v=document.getElementById('more-ver'); if(v) v.textContent='גרסה '+APP_SEMVER+' ('+APP_VERSION+')';} /* D-047: המספר הישן נשאר כשם נוסף */
tagCids();

})();
/* PR219-NEG2 זמני: שדות חלון/טופס מחוץ לסדר Tab, הפוקוס נשאר בעמוד שמאחור */
(()=>{const neg2=()=>document.querySelectorAll('.editor input,.editor textarea,.editor select,.editor button,.editor a[href],.ebar button,.cform input,.cform textarea,.cform select,.cform button,.cform a[href]').forEach(e=>{e.tabIndex=-1});new MutationObserver(neg2).observe(document.body,{childList:true,subtree:true});neg2();})();
