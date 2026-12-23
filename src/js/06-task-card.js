/* IMP-232 (BOX-3): משימה ברשימה בעיצוב הכרטיס של המסך הראשון, לפי הדוגמה של היזם (בחירת היזם 24/11: "א – כרטיס כמו בדוגמה") */
/* IMP-259, EDT-81 (Issue #14): "מול מי" – הגורם שמולו מטפלים (חברה, משרד או אדם). איש קשר אחד, נשמר בשדה נפרד vs_id.
   הקישור הקיים בין משימות לאנשי קשר (contact_ids, רכיב מוגן ד.) לא משתנה.
   היזם, 01/12/2026: "יש את הנושא יש את עבור מי ויש את מול מי מטפלים... צריך להיות נושא המשימה ואחר כך מול/עבור, עם שדות מתאימים"; בחירה: "א", "רק אחד". */
function whoOf(t){
  const v=t.vs_id&&contacts.find(c=>c.id===t.vs_id);
  const fr=(t.contact_ids||[]).map(id=>contacts.find(c=>c.id===id)).filter(c=>c&&c.kind==='client').map(c=>c.name);
  return [v&&v.name?'מול '+v.name:'',fr.length?'עבור '+fr.join(', '):''].filter(Boolean).join(' · ');
}
/* IMP-268 (TSK-2, BOX-51, WIN-11): הכותרת נבנית מהשדות – נושא · מול מי · עבור מי (היזם 02/12: "שם המשימה צריך לשלב את הנושא+מול מי+עבור מי"; בחירה: "א – הכל בכותרת") */
function titleOf(t){ return [String(t.text||'').trim(), whoOf(t)].filter(Boolean).join(' · ') }
/* 292ב (עיצוב "כיוון ב" שהיזם בחר): שם הסוג בתחילת השורה – בתגית מעוגלת בצבע הסוג (משימה ירוק, מעקב כתום, תזכורת חוזרת סגול). הטקסט של השורה לא משתנה */
function catEl(cls,who,rest,k){const e=el('div',{class:cls}); if(who) e.append(el('span',{class:'cwho'},who),rest?' · ':'');
  const kn=k&&RULES.KIND_NAMES[k]; if(rest&&kn&&!who&&rest.startsWith(kn)){e.append(el('span',{class:'kpill k-'+k},kn),rest.slice(kn.length)); return e}
  if(rest) e.append(rest); return e}
function vsPicker(t){
  let cur=t.vs_id&&contacts.some(c=>c.id===t.vs_id)?t.vs_id:null, open=false, q='';
  const box=el('div',{class:'vspick fdd'});
  box._close=()=>{open=false;q='';draw()};
  box.getId=()=>cur;
  const pick=id=>{cur=id;open=false;q='';draw();const b=box.querySelector('.fdd-btn');b&&b.focus({preventScroll:true})};
  const draw=()=>{
    const hadF=open&&document.activeElement&&document.activeElement.classList.contains('fdd-q')&&box.contains(document.activeElement);
    const c0=cur&&contacts.find(c=>c.id===cur), nm=c0?c0.name:'לא נבחר';
    box.classList.toggle('open',open);
    const btn=el('button',{type:'button',class:'fdd-btn','aria-haspopup':'listbox','aria-expanded':String(open),'aria-label':'מול מי: '+nm,
      onclick:()=>{open=!open;q='';draw();if(open)setTimeout(()=>{const i=box.querySelector('.fdd-q');i&&i.focus({preventScroll:true})},0)}},
      el('span',{class:'fdd-v'+(c0?'':' none')},nm),el('span',{class:'fdd-c','aria-hidden':'true'},open?'▴':'▾'));
    const clr=c0?el('button',{type:'button',class:'fdd-x','aria-label':'נקה "מול מי"',title:'נקה',onclick:e=>{e.stopPropagation();pick(null)}},'✕'):null;
    if(!open){box.replaceChildren(btn,...(clr?[clr]:[]));return}
    const inp=el('input',{class:'fdd-q',type:'search',placeholder:'🔍 הקלד שם...',value:q,'aria-label':'חיפוש שם'});
    inp.addEventListener('input',()=>{q=inp.value.trim();const p=inp.selectionStart;draw();const n=box.querySelector('.fdd-q');if(n){n.focus({preventScroll:true});try{n.setSelectionRange(p,p)}catch(_){}}});
    const L=contacts.filter(c=>c.name&&(!q||c.name.includes(q))).sort((a,b)=>(a.name||'').localeCompare(b.name||'','he'));
    const opt=(on,txt,fn)=>el('button',{type:'button',class:'fdd-o'+(on?' on':''),role:'option','aria-selected':String(on),onclick:fn},el('span',{class:'fdd-k','aria-hidden':'true'},on?'✓':''),txt);
    const list=el('div',{class:'fdd-list',role:'listbox'},
      (!q||'לא נבחר'.includes(q))?opt(!cur,'לא נבחר',()=>pick(null)):null,
      ...L.map(c=>opt(c.id===cur,c.name,()=>pick(c.id))),
      (q&&!L.length)?el('div',{class:'fdd-e'},'לא נמצא. איש קשר חדש – דרך "👤 אנשי קשר" במשימה.'):null);
    const pop=el('div',{class:'fdd-pop'},inp,list); box.replaceChildren(btn,...(clr?[clr]:[]),pop); if(box.isConnected) floatPop(pop,btn,{match:true}); /* IMP-358 */
    if(hadF) inp.focus({preventScroll:true});
  };
  box.addEventListener('keydown',e=>{if(e.key==='Escape'&&open){e.preventDefault();e.stopPropagation();box._close();const b=box.querySelector('.fdd-btn');b&&b.focus()}});
  draw();
  const row=el('div',{class:'forrow vsrow'},el('span',{class:'forlab'},'מול מי'),box,
    el('span',{class:'small-hint xh',style:'margin:0'},'עם מי מתנהלים: חברה, משרד או אדם. בחירה אחת מאנשי הקשר.'));
  row._vs=box; return row;
}
function cardInfo(t){
  const k=RULES.kindOf(t), KN=RULES.KIND_NAMES, nx=RULES.nextStep(t), ls=RULES.lastNote(t); /* IMP-322: הכללים ב-01-rules.js */
  const t0=today(), tm=addDays(1), wk=addDays(7), WD=['ראשון','שני','שלישי','רביעי','חמישי','שישי','שבת'];
  let tag;
  if(t.deadline&&t.deadline<=wk) tag=['t-late','מועד אחרון '+shortD(t.deadline)];
  else if(t.nag) tag=['t-now','מנדנד כל יום'];
  else if(!t.due) tag=['','בלי תאריך'];
  else if(t.due<t0) tag=['t-late','באיחור מ-'+shortD(t.due)];
  else if(t.due===t0) tag=['t-now',k==='follow'?'לבדוק היום':'היום'];
  else if(t.due===tm) tag=['','מחר '+shortD(t.due)];
  else if(t.due<=wk) tag=['',WD[parse(t.due).getDay()]+' '+shortD(t.due)];
  else tag=['',shortD(t.due)];
  return {k,who:whoOf(t),cat:[KN[k],t.list,t.num?'#'+t.num:''].filter(Boolean).join(' · '),tag,nx,ls};
}
/* IMP-248 (BOX-50): במשימה פתוחה – חמשת הכפתורים כמו בכרטיס (TSK-40, TSK-41, TSK-44, TSK-45, TSK-48). פתיחה וסגירה ב-DOM בלבד, בלי render,
   כדי לא לאבד שינויים בטופס. אנשי קשר, קישורים ומשימות קשורות – רכיבי הטופס עצמם (נשמרים ב"שמור"); קבצים – נשמרים מיד (cardFilesBox) */
/* IMP-263 (BOX-49, BOX-50, BOX-38): מה שנפתח מכפתור – ריבוע צף מתחת לכל הכפתורים, שום דבר לא זז (היזם 01/12: "זה נפתח ודוחף את השורות למטה וכל המסך קופץ"; בחירה: "ב2 – מתחת לכל הכפתורים").
   לחיצה מחוץ לריבוע הצף סוגרת אותו (כמו רשימה נפתחת); לחיצה בתוך הכפתורים או הריבוע של אותה משימה – לא */
let fbDown=null; document.addEventListener('pointerdown',e=>{const f=e.target&&e.target.closest&&e.target.closest('.fold,.efold'); fbDown=f?((f.closest('li.item')||{}).id||null):''},true);
document.addEventListener('click',e=>{if(!e.isTrusted) return; /* לחיצה מהקוד (למשל הורדת קובץ) – לא סוגרת */ const t=e.target&&e.target.closest?e.target:null; if(t&&t.closest('.addpop,.toast,.xask,.twin-bar,.fdd-pop')) return;
  const f0=t&&t.closest('.fold,.efold'), keep=f0?((f0.closest('li.item')||{}).id||null):fbDown; fbDown=null; /* הלחיצה ציירה מחדש חלק מהריבוע – לפי איפה שהעכבר נלחץ */ /* גם אם הלחיצה ציירה מחדש – הרכיב שנלחץ עדיין יודע לאיזו משימה הוא שייך */
  for(const f of [...document.querySelectorAll('#view li.item.cardrow .cfoot .fold, #view li.item.editing .efold')]){if(!f.isConnected||!f.querySelector(':scope>.cbox')) continue; const id=(f.closest('li.item')||{}).id; if(id&&id===keep) continue; const x=f.querySelector(':scope>.ftab>.xclose'); if(x) x.click()}});
const editOpen=new Map();
function editFold(t,a,ed){
  const K={fa:'accard',fc:'ctcard',fl:'lkcard',fr:'rlcard',ff:'ficard'};
  const P={fa:a||el('div',{}),fc:el('div',{class:'ctside ed'},ed._ctEd),fl:ed._lnBox,fr:ed._rlBox,ff:el('div',{class:'fih','data-fih':t.id},cardFilesBox(t))};
  const L={fa:'⚡ פעולות',fc:'👤 אנשי קשר · '+((ed._ctEd&&ed._ctEd.getIds&&ed._ctEd.getIds())||t.contact_ids||[]).length,fl:'🔗 קישורים · '+(t.links||[]).length,fr:'↔ משימות קשורות · '+relatedOf(t).length,ff:'📎 קבצים · '+(t.files||[]).length};
  const fold=el('div',{class:'fold efold'}), B={}; let cur=null;
  const close=()=>{if(!cur) return; const c=cur, tw=fold.querySelector(':scope>.ftab'), bx=fold.querySelector(':scope>.cbox'); if(tw) tw.replaceWith(B[c]); if(bx){bx.querySelector('.cpanel').replaceChildren(); bx.remove()} B[c].setAttribute('aria-expanded','false'); B[c].lastChild.textContent='▾'; cur=null; editOpen.delete(t.id)};
  const open=c=>{close(); cur=c; editOpen.set(t.id,c); const tw=el('div',{class:'ftab'}); B[c].replaceWith(tw);
    tw.append(B[c]); /* IMP-348: בלי X – לחיצה נוספת על הכפתור סוגרת */ B[c].setAttribute('aria-expanded','true'); B[c].lastChild.textContent='▴';
    tw.after(el('div',{class:'cbox '+K[c]},el('div',{class:'foldpanel cpanel epanel ep-'+c},P[c])))};
  /* IMP-352: סמל, שם ומספר בנפרד – בחלון צר הסמל ומתחתיו השם, כמו בלשוניות של חלון הכרטיס */
  const lab=s=>{const m=s.match(/^(\S+)\s+(.*?)(?:\s*·\s*(\d+))?$/); return m?[el('i',{class:'ti','aria-hidden':'true'},m[1]),' ',el('span',{class:'tn'},m[2]),el('span',{class:'tc'},m[3]!=null?' · '+m[3]:'')]:[s]};
  for(const c of ['fa','fc','fl','fr','ff']){B[c]=el('button',{class:'foldbtn '+c,type:'button','aria-expanded':'false',title:L[c],onclick:()=>{if(cur===c) close(); else open(c); B[c].focus()}},el('span',{},...lab(L[c])),el('span',{class:'fcaret','aria-hidden':'true'},'▾')); fold.append(B[c])}
  if(editOpen.has(t.id)) open(editOpen.get(t.id));
  return fold;
}
/* IMP-248: קובץ שנוסף או הוצא במשימה פתוחה – מעדכנים רק את ריבוע הקבצים, בלי לבנות מחדש את הטופס */
function refreshEditFiles(){document.querySelectorAll('.efold .fih').forEach(h=>{const t=tasks.find(x=>x.id===h.dataset.fih); if(!t) return; const had=h.contains(document.activeElement); h.replaceChildren(cardFilesBox(t));
  const fb=h.closest('.efold')&&h.closest('.efold').querySelector('.foldbtn.ff'), n=(t.files||[]).length; if(fb){const tc=fb.querySelector('.tc'); if(tc) tc.textContent=' · '+n; else if(fb.firstChild) fb.firstChild.textContent='📎 קבצים · '+n; fb.title='📎 קבצים · '+n}
  if(had){const b=h.querySelector('.addmenu-btn'); b&&b.focus()}})}
function cardify(li,t){
  const fc=li.querySelector(':scope>.row>div:first-child'), th=fc&&fc.querySelector(':scope>.thead'); if(!th) return;
  const I=cardInfo(t); li.classList.add('cardrow','k-'+I.k);
  th.before(catEl('ccat','',I.cat,I.k)); /* IMP-268: "מול/עבור" עברו לכותרת */
  {const bd=th.querySelector('.txt>bdi'); if(bd) bd.textContent=titleOf(t)}
  th.append(el('span',{class:'btag '+I.tag[0]},I.tag[1]));
  (fc.querySelector(':scope>.meta')||th).after(el('div',{class:'bnext'+(I.nx?'':' none')},el('b',{},'הצעד הבא: '),I.nx||'עוד לא נקבע'));
  const fold=fc.querySelector(':scope>.fold'), panel=el('div',{class:'foldpanel cpanel'});
  /* IMP-244 (BOX-49): מה שנפתח מכפתור בכרטיס – צמוד מתחתיו, כמו בכרטיס איש קשר (היזם 25/11: "א – כמו איש קשר")
     IMP-246: הכפתור נשאר במקומו ובגודלו; הריבוע ברוחב הכרטיס, מתחת לשורת הכפתור (grid dense) */
  let cbox=null;
  if(fold){for(const box of [...fold.querySelectorAll(':scope>.accard,:scope>.ctcard,:scope>.lkcard,:scope>.rlcard,:scope>.ficard')]){const b=box.querySelector(':scope>.foldbtn'); const rest=[...box.childNodes].filter(n=>n!==b); panel.append(...rest); box.replaceChildren(panel); box.before(b); box.classList.add('cbox'); cbox=box}}
  const fp=fc.querySelector(':scope>.foldpanel:not(.cpanel)'); if(fp){panel.append(...fp.childNodes); fp.remove();
    const ob=fold&&fold.querySelector(':scope>.foldbtn[aria-expanded="true"]');
    if(ob&&!cbox){const K={fa:'accard',fc:'ctcard',fl:'lkcard',fr:'rlcard',ff:'ficard'}, k=Object.keys(K).find(c=>ob.classList.contains(c)); cbox=el('div',{class:'cbox '+(K[k]||'')}); ob.after(cbox); cbox.append(panel)}}
  const op=el('button',{class:'bopen',type:'button','aria-label':'פתיחת משימה #'+(t.num||'')+' '+t.text,onclick:()=>keepY(()=>keepRow(t.id,()=>{peekId=null;openId=t.id;render()}))},'פתיחה ←');
  /* IMP-286 (BOX-56): "✓ בוצע" / "✓ השלב בוצע" ליד "פתיחה ←" */
  fc.append(el('div',{class:'cfoot'},el('span',{class:'blastl',title:I.ls},I.ls),fold||'',el('span',{class:'bends'},t.status==='done'?null:doneBtn(t),op)));
  if(panel.childNodes.length){ /* IMP-240 (TSK-51): X אדום בריבוע שנפתח בכרטיס; IMP-244: ה-X בכותרת הריבוע, כמו באיש קשר */
    const x=xBtn('סגור',()=>{closeCardTabs(t.id); render()});
    /* IMP-246 (TSK-51): ה-X על הכפתור הפתוח, במקום המשולש (היזם 25/11) */
    const ob2=cbox&&fold.querySelector(':scope>.foldbtn[aria-expanded="true"]');
    if(ob2){const tw=el('div',{class:'ftab'}); ob2.replaceWith(tw); tw.append(ob2,x)} else if(cbox) cbox.append(x); else {panel.append(x); fc.append(panel)}}
  /* IMP-265 (TSK-57, TSK-58, BOX-52): לשוניות כמו בדפדפן – חמשת הכפתורים ו"📌 הצעד הבא" בשורת לשוניות מתחת לכותרת; הלשונית הפתוחה מחוברת לאזור התוכן,
     והתוכן מתחלף בתוך אזור בגובה קבוע (גלילה בפנים). שום דבר לא צף ושום דבר לא זז (היזם 01/12: "צריך להיות כמו כרטיסיות דפדפן... רק שיהיה תקין ולא לקפוץ את כל הדף"; בחירה: "א – לשוניות למעלה") */
  if(fc.querySelector(':scope>.cfoot>.fold')){const fd=fc.querySelector(':scope>.cfoot>.fold');
   const tw=fd.querySelector(':scope>.ftab'), ob=tw&&tw.querySelector('.foldbtn'); if(tw) tw.replaceWith(ob);
   const cb=fd.querySelector(':scope>.cbox'), pn=cb&&cb.querySelector('.cpanel'); if(cb) cb.remove();
   const closeAll=()=>{closeCardTabs(t.id); render(); focusSoon('#task-'+CSS.escape(t.id)+' .ttab.fn')};
   const strip=el('div',{class:'tstrip',role:'tablist'});
   /* IMP-348: סמל ושם בנפרד – בטלפון לשונית סגורה מציגה רק את הסמל, כדי שכל הלשוניות ייכנסו בשורה אחת בלי גלילה */
   const tl=t=>{const m=t.match(/^(\S+)\s+(.*)$/); return m?[el('i',{class:'ti','aria-hidden':'true'},m[1]),' ',el('span',{class:'tn'},m[2])]:[t]};
   const nb=el('button',{class:'ttab fn',type:'button',role:'tab','aria-selected':String(!ob),'aria-label':'📌 הצעד הבא',title:'📌 הצעד הבא',onclick:()=>{if(ob) closeAll()}},el('span',{},...tl('📌 הצעד הבא')));
   strip.append(nb); fitTabsSoon();
   for(const b of [...fd.querySelectorAll(':scope>.foldbtn')]){const sp=b.querySelector('span'), full=sp?sp.textContent.trim():'', on=b===ob;
     const n=(full.match(/· (\d+)/)||[])[1]; b.querySelectorAll('.fcaret').forEach(x=>x.remove()); b.classList.add('ttab'); b.setAttribute('role','tab'); b.setAttribute('aria-selected',String(on));
     if(sp) sp.replaceChildren(...tl(full.replace(/\s*·\s*\d+\s*$/,''))); /* IMP-266: סמל + שם, בלי מספר */ b.title=full; b.setAttribute('aria-label',full)
     strip.append(b)} /* IMP-348: בלי X אדום על הלשונית הנבחרת (נראה כמו סגירה) */
   fd.remove();
   const k=ob?['fa','fc','fl','fr','ff'].find(c=>ob.classList.contains(c)):'fn';
   const area=el('div',{class:'tarea ta-'+k,role:'tabpanel'});
   const body=[...fc.children].filter(e=>e!==th&&!e.classList.contains('ccat')&&!e.classList.contains('cfoot')), ls=fc.querySelector(':scope>.cfoot>.blastl');
   if(pn){area.append(pn); body.forEach(e=>e.remove()); if(ls) ls.remove()} else area.append(...body,...(ls?[ls]:[]));
   th.after(strip,area)}
  if(peekId!==t.id) tileify(li,t,fc,th,I);
}
/* IMP-340 (BOX-63, TSK-61): משימה ברשימה – אריח קטן: סוג ומספר, הנושא, המועד, הצעד הבא והעדכון האחרון. לחיצה על האריח פותחת חלון
   עם הכרטיס המלא (הלשוניות, הפעולות), והאריח עצמו לא גדל. "פתיחה ←" – ישר לעריכה.
   היזם, 13/12/2026: "הכרטיס עצמו צריך להיות יותר צר צורת ריבוע, לחיצה עליו פותחת חלון ולא מגדילה את הכרטיס עצמו"; בחירה: "את 1 עבור משימות" */
let peekId=null;
/* 291: מהאריח לחלון המשימה, ומשם ב"פתיחה ←" לעריכה – הרשימה שמאחור לא זזה. במעבר מהחלון לעריכה הרשימה נבנית מחדש,
   והדפדפן יכול להחזיר את הדף לראשו (T32, T33 ב-1400); כאן מחזירים את הדף לאותו מקום */
function keepY(fn){const y=scrollY; fn(); if(Math.abs(scrollY-y)>1) scrollTo(scrollX,y)}
function tileify(li,t,fc,th,I){
  li.classList.add('tile');
  for(const e of [...fc.children]) if(e!==th&&!e.classList.contains('ccat')&&!e.classList.contains('cfoot')) e.remove();
  const tg=th.querySelector(':scope>.btag'); if(tg) tg.remove();
  const go=()=>keepY(()=>keepRow(t.id,()=>{peekId=t.id;render()}));
  const tx=th.querySelector('.txt'); if(tx){const n=tx.cloneNode(true); n.setAttribute('aria-expanded','false'); n.setAttribute('aria-haspopup','dialog'); n.addEventListener('click',go); tx.replaceWith(n)}
  /* ה2 (בקשת היזם 44, 21/12): באריח הנושא לבד, ו"מול מי" / "עבור מי" בשורה נפרדת עם 🏢 – כדי שהמחלקה של "מול מי" לא תיראה כמו המשך הנושא.
     בכרטיס המלא (בחלון) הכותרת נשארת "נושא · מול · עבור" (בחירת היזם 02/12) */
  {const bd=th.querySelector('.txt>bdi'); if(bd) bd.textContent=String(t.text||'').trim()}
  const who=whoOf(t);
  th.after(...(who?[el('div',{class:'tvs'},'🏢 '+who)]:[]),el('div',{class:'tdue'},tg||el('span',{class:'btag'},I.tag[1])),
    el('div',{class:'bnext'+(I.nx?'':' none')},el('b',{},'הצעד הבא: '),I.nx||'עוד לא נקבע'));
  /* 291 (עיצוב "כיוון ב" שהיזם אישר, ו-ה7): לחיצה על האריח עצמו פותחת את חלון המשימה, ולכן באריח אין "פתיחה ←".
     באריח רק הצעד הבא, בלי שורת העדכון האחרון החתוכה – היא בחלון. העריכה ב"פתיחה ←" שבתוך החלון */
  fc.querySelectorAll(':scope>.cfoot .bopen, :scope>.cfoot>.blastl').forEach(e=>e.remove());
  li.addEventListener('click',e=>{if(e.target.closest('button,a,input,label,select,textarea,summary'))return; go()});
}
/* IMP-266 (TSK-57, BOX-49): רוחב הכרטיס לפי הלשוניות – כל הלשוניות (סמל + שם) בשורה אחת; כשיש מקום שני כרטיסים בשורה, כשאין – אחד.
   דינמי: לשונית שתתווסף נכנסת בחישוב. כשהמסך צר מהשורה (טלפון) – גוללים את שורת הלשוניות הצידה, והלשונית הפתוחה נראית.
   (היזם 02/12: "אם צריך לשנות את גודל הכרטיס תשנה (זה צריך להיות דינמי ומתאים להוספת לשוניות נוספות)") */
let _fitQ=false;
addEventListener('resize',()=>fitTabsSoon());
function fitTabsSoon(){ if(_fitQ) return; _fitQ=true; queueMicrotask(()=>{_fitQ=false; fitTabs()}) }
function fitTabs(){
  const uls=new Set([...document.querySelectorAll('#view li.item.cardrow .tstrip')].map(s=>s.closest('ul')).filter(Boolean));
  for(const ul of uls){ let need=0;
    for(const st of ul.querySelectorAll(':scope>li.cardrow .tstrip')){ const li=st.closest('li'); const cs=getComputedStyle(st), gap=parseFloat(cs.columnGap)||0;
      const tabs=[...st.children]; const w=tabs.reduce((a,t)=>a+t.getBoundingClientRect().width,0)+gap*Math.max(0,tabs.length-1)+parseFloat(cs.paddingLeft)+parseFloat(cs.paddingRight);
      need=Math.max(need, Math.ceil(w + li.getBoundingClientRect().width - st.clientWidth + 4)) }
    if(need) ul.style.setProperty('--cmin','min('+need+'px, 100%)') }
  for(const st of document.querySelectorAll('#view li.item.cardrow .tstrip')){ if(st.scrollWidth>st.clientWidth+1){ const a=st.querySelector('.ttab[aria-selected="true"]'); if(a){ const sr=st.getBoundingClientRect(), ar=a.getBoundingClientRect(); if(ar.left<sr.left) st.scrollLeft-=sr.left-ar.left+4; else if(ar.right>sr.right) st.scrollLeft+=ar.right-sr.right+4 } } }
}

function itemView(t,{inboxMode=false}={}){
  const fa=t.status!=='done'?activeStage(t):null;
  const di=(fa&&fa.kind==='follow')?{cls:'wait',text:'ממתין · בדיקה '+(fa.due?(fa.due<=today()?'היום':shortD(fa.due)):'')}:t.nag&&t.status!=='done'?{cls:'nag',text:'מנדנד כל יום'}:(t.due?dueInfo(t.due):(t.status==='open'?{cls:'free',text:'בהזדמנות'}:null)); const late=t.status!=='done'&&di&&di.cls==='late';
  const people=contactsFor(t);
  const hist=openId!==t.id?historyToggle(t):null;
  const li=el('li',{class:'item'+(t.status==='done'?' done':'')+(late?' late':''),id:'task-'+t.id});
  li.append(el('div',{class:'row'},
    el('div',{style:'flex:1;min-width:0'},
      /* S-93: כרטיס לפי האיור של GPT – כותרת גדולה, המספר בתגית צמודה, "פירוט" בשורת התגיות, כפתורים בתחתית */
      el('div',{class:'thead'},
        el('button',{class:'txt',type:'button','aria-expanded':String(openId===t.id),onclick:()=>keepRow(t.id,()=>{openId=openId===t.id?null:t.id;render()})},el('bdi',{dir:'rtl'},t.text)), /* IMP-214 */
        t.num?el('span',{class:'tnum'},'#'+t.num):null),
      (di||t.repeat||hist)?el('div',{class:'meta'},
        di?el('span',{class:'chip '+di.cls},di.text):null,
        t.repeat?el('span',{class:'chip rep'},repeatLabel(t)):null,
        hist):null,
      openId!==t.id?stagesView(t,{compact:true,noActs:true}):null,
      /* IMP-225 (TSK-9, TSK-10): ההיסטוריה והפירוט נפתחים מיד מתחת לכפתור, לפני הענפים (בחירת היזם 24/11: "א – מתחת לכפתור") */
      (openId!==t.id&&histOpen.has(t.id)&&(t.stages||[]).some(x=>x.done_at))?stagesView(t,{history:true}):null,
      ((t.notes||t.details)&&openId!==t.id&&histOpen.has(t.id))?notesView(t):null,
      openId!==t.id?branchesView(t):null,
      (relatedOf(t).length&&openId!==t.id)?el('div',{class:'links'},relatedOf(t).map(x=>{const a=x.status!=='done'?activeStage(x):null;
        return el('button',{class:'rel',type:'button',onclick:()=>{goTask(x);if(x.status!=='done'){openId=x.id;render();setTimeout(()=>{const e=document.getElementById('task-'+x.id);if(e)e.scrollIntoView({behavior:'smooth',block:'start'})},60)}}},/* S-181: לחיצה פותחת את המשימה הקשורה */'↔ #'+x.num+' '+x.text+(x.status==='done'?' · בוצעה':(a?' · עכשיו: '+stageLabel(a):'')))})):null,
      (t.links&&t.links.length&&openId!==t.id)?el('div',{class:'links'},t.links.map(l=>el('a',{class:'lnk',href:safeHref(l.url),target:'_blank',rel:'noopener'},'🔗 '+(l.title||l.url)))):null),
    el('div',{class:'acts'},
      el('button',{class:'check'+(t.status!=='done'?' fin':''),type:'button','aria-label':t.status==='done'?'החזר את משימה #'+(t.num||'')+' לפתוחות':'סיים את משימה #'+(t.num||''),onclick:()=>doneToggle(t)},
        t.status==='done'?el('span',{'aria-hidden':'true'},'↺'):flagIco(),t.status==='done'?'החזר':'סיים משימה'), /* S-156: שם ועיצוב אחד בכל משימה */
      openId!==t.id?editBtn(t):null, /* S-165: "ערוך" במקום "שאל" */
      trashBtn(t))
  ));
  /* S-160: כרטיס איש קשר ותיעוד שיחה נפתחים מיד מתחת לשורת התגיות שבה נלחץ השם (לא בתחתית השורה, אחרי הענפים) */
  const ins=[];
  for(const c of people) if(personOpen===t.id+'|'+c.id) ins.push(el('div',{class:'inset near'},editContact===c.id?contactForm(c):contactCard(c,{subject:t.list||t.text,inTask:t})));
  if(prepOpen===t.id+'|call'&&prepAsk===t.id){const a=afterCall(t); if(a) ins.push(el('div',{class:'inset near'},a))}
  else if(prepOpen===t.id+'|call') for(const c of people) ins.push(el('div',{class:'inset near'},callPrep(c,[t,...open().filter(x=>x.id!==t.id&&taskOfContact(x,c))])));
  if(inboxMode&&openId!==t.id){
    /* S-104: בלי "בוצע" ו"מחק" בשורת המיון – הם כבר בכפתורים הגדולים של הכרטיס (S-93) */
    li.append(el('div',{class:'actions'},
      el('button',{class:'btn',type:'button',onclick:()=>triage(t,{due:today(),nag:false,status:'open'},'להיום')},'להיום'),
      el('button',{class:'btn',type:'button',onclick:()=>triage(t,{due:addDays(1),nag:false,status:'open'},'למחר')},'למחר'),
      el('button',{class:'btn',type:'button',onclick:()=>{openId=t.id;render()}},'תאריך / רשימה…'),
      el('button',{class:'btn',type:'button',onclick:()=>triage(t,{status:'open',nag:true,due:null},'לנדנד כל יום')},'לנדנד כל יום'),
      el('button',{class:'btn',type:'button',onclick:()=>triage(t,{status:'open',nag:false,due:null},'בהזדמנות')},'בהזדמנות')));
  }
  {const rw=li.querySelector(':scope>.row'), ac=rw&&rw.querySelector(':scope>.acts'); if(ac&&rw.firstElementChild!==ac) rw.firstElementChild.prepend(ac)} /* S-141 */
  /* S-149: כשיש שלב פעיל – כל פעולות הסיום בתיבה: שורה עליונה לשלב (TSK-36 כותרת, TSK-8 כפתורי השלב), שורה תחתונה "🏁 סיים משימה" · שאל · מחק */
  {const ac=li.querySelector('.row .acts'), sa=activeIdx(t), S=t.stages||[];
   if(ac&&t.status!=='done'&&sa>=0){const s=S[sa], chk=ac.querySelector('.check');
    const sb=(cls,ic,tx,fn)=>el('button',{class:'sbtn '+cls,type:'button',onclick:fn},el('span',{'aria-hidden':'true'},ic),tx);
    const btns=s.kind==='check'?[sb('ok','✓','הצליח',()=>stageAction(t,sa,'ok')),sb('bad','✗','לא הצליח',()=>{failOpen=failOpen===t.id?null:t.id;render()})]
      :s.kind==='follow'?[sb('ok','✓','התקבל',()=>stageAction(t,sa,'ok')),sb('bad','⏳','עדיין לא',()=>stageAction(t,sa,'notyet'))]
      :s.kind==='count'?[sb('ok','+1','מימוש ('+(s.count||0)+'/'+(s.total||1)+')',()=>stageAction(t,sa,'plus'))]
      :[sb('ok','✅','שלב בוצע',()=>stageAction(t,sa,'step'))];
    if(chk){chk.replaceChildren(flagIco(),'סיים משימה');chk.classList.add('fin');chk.setAttribute('aria-label','סיים את כל משימה #'+(t.num||'')+', גם אם נשארו שלבים')}
    ac.classList.add('has-stage');
    const hd=el('div',{class:'shd'},'עכשיו (שלב '+(sa+1)+' מתוך '+S.length+')'), sep=el('i',{class:'ssep','aria-hidden':'true'});
    if(chk) chk.before(hd,...btns,sep); else ac.append(hd,...btns,sep);
   }}
  if(openId===t.id){const ed=editor(t); li.classList.add('editing'); const a=li.querySelector('.row .acts'); if(a&&ed._acts){a.prepend(...ed._acts); a.remove()}
    /* IMP-248 (BOX-50): חמשת הכפתורים כמו בכרטיס, מתחת לשם המשימה; כולם סגורים בפתיחה (היזם 25/11) */
    {const fc=li.querySelector(':scope>.row>div:first-child'), an=fc&&(fc.querySelector(':scope>.meta')||fc.querySelector(':scope>.thead')); if(an) an.after(editFold(t,a,ed))}
   li.append(ed); li._ctEd=ed._ctEd;
   /* IMP-240 (TSK-50): X אדום בפינה של משימה פתוחה; אם שונה משהו – "לשמור?" (WIN-8) */
   const shut=()=>{openId=null;actsOpen.delete(t.id);render()};
   li.append(xBtn('סגור את המשימה',()=>{if(ed._dirty&&ed._dirty()) xAsk(li,{save:ed._commit,discard:shut}); else shut()}))}
  /* S-163: ריבוע "אנשי קשר" במקום אחד – בצד שמאל מתחת לתיבת הכפתורים (בטלפון: מתחת לכותרת), בשורה ובחלון העריכה. התגיות בשורה הוסרו */
  {const fc=li.querySelector(':scope>.row>div:first-child'), ac=fc&&fc.querySelector(':scope>.acts');
   const editing=openId===t.id, box=editing?null:rowLiveBox(t); /* IMP-248: במשימה פתוחה אנשי הקשר בכפתור (editFold) */
   if(fc&&box){const side=el('div',{class:'ctside'+(editing?' ed':'')},box,...(editing?[]:ins));
     if(NARROW.matches||!ac){const an=fc.querySelector(':scope>.meta')||fc.querySelector(':scope>.thead'); an.after(side)} else ac.after(side)}
   else if(ins.length){const meta=li.querySelector('.row .meta'); if(meta) meta.after(...ins); else li.append(...ins)}}
  /* S-164: תיבת הכפתורים וריבוע אנשי הקשר סגורים – נפתחים בלחיצה על "⚡ פעולות" / "👤 אנשי קשר" (בחלון העריכה נשארים פתוחים: שמור וסגור) */
  if(openId!==t.id){const fc=li.querySelector(':scope>.row>div:first-child'), ac=fc&&fc.querySelector(':scope>.acts'), sd=fc&&fc.querySelector(':scope>.ctside');
   if(fc&&ac){const oa=actsOpen.has(t.id), oc=ctOpen.has(t.id), narrow=NARROW.matches;
    const tg=(cls,txt,open,set)=>el('button',{class:'foldbtn '+cls,type:'button','aria-expanded':String(open),
      onclick:()=>{if(open&&document.querySelector('#task-'+CSS.escape(t.id)+'.cardrow')) return; /* IMP-356: לשונית פתוחה בכרטיס – לחיצה עליה לא סוגרת אותה, כמו בדפדפן (חוזרים ב"📌 הצעד הבא") */ if(open) set.delete(t.id); else set.add(t.id); /* IMP-236: נפתח אחד – האחרים נסגרים (מפה אחת, IMP-320) */ render();focusSoon('#task-'+CSS.escape(t.id)+' .foldbtn.'+cls);if(!open)reveal('#task-'+CSS.escape(t.id)+(document.querySelector('#task-'+CSS.escape(t.id)+'.cardrow')?' .cpanel':' .fold'),'#task-'+CSS.escape(t.id)+' .foldbtn.'+cls)}},
      el('span',{},txt),el('span',{class:'fcaret','aria-hidden':'true'},open?'▴':'▾'));
    const fold=el('div',{class:'fold'}), panel=el('div',{class:'foldpanel'});
    /* S-171: כשפתוח – "⚡ פעולות" ותיבת הכפתורים כרטיס אחד (כמו אנשי הקשר, S-169) */
    {const fa=tg('fa','⚡ פעולות',oa,actsOpen); ac.remove();
     if(!oa) fold.append(fa); else if(narrow){fold.append(fa); panel.append(ac)} else fold.append(el('div',{class:'accard'},fa,ac))}
    /* S-169: כשפתוח – הכפתור והריבוע כרטיס ירוק אחד: "הוסף" מימין, הכותרת באמצע, החץ משמאל. הכותרת לא חוזרת בתוך הריבוע */
    if(sd){sd.remove(); const fb=tg('fc','👤 אנשי קשר · '+people.length,oc,ctOpen);
      if(!oc) fold.append(fb); else if(narrow){fold.append(fb); panel.append(sd)} else fold.append(el('div',{class:'ctcard'},fb,sd))}
    /* IMP-235: בכרטיס ברשימה – "🔗 קישורים" ו"↔ משימות קשורות" תמיד, כמו "👤 אנשי קשר", ולא בשורה בכרטיס (היזם 24/11) */
    if(!inboxMode&&t.status!=='done'){fc.querySelectorAll(':scope>.links').forEach(d=>d.remove());
     for(const [cls,txt,set,wrap,box] of [['fl','🔗 קישורים · '+(t.links||[]).length,lnkOpen,'lkcard',cardLinksBox],['fr','↔ משימות קשורות · '+relatedOf(t).length,relOpen,'rlcard',cardRelBox],['ff','📎 קבצים · '+(t.files||[]).length,filOpen,'ficard',cardFilesBox] /* IMP-239 */]){
      const o=set.has(t.id), b=tg(cls,txt,o,set); fold.append(o?el('div',{class:wrap},b,box(t)):b)}}
    fc.prepend(fold);
    if(panel.childNodes.length){const an=fc.querySelector(':scope>.meta')||fc.querySelector(':scope>.thead'); an.after(panel)}}}
  if(!inboxMode&&openId!==t.id&&t.status!=='done') cardify(li,t); /* IMP-232 */
  return li;
}

/* IMP-286 (BOX-56, מהעיצוב של Lovable; בחירת היזם 08/12 "כן, כמו בהדמיה"): כפתור על הכרטיס, ליד "פתיחה ←".
   במשימה עם שלב פעיל – "✓ השלב בוצע" (כמו כפתור השלב: בדיקה/מעקב – הצליח, מונה – +1, רגיל – בוצע); בלי שלב – "✓ בוצע" מסיים את המשימה. עם "בטל" בהודעה */
function doneBtn(t){const a=activeIdx(t);
  return el('button',{class:'bdone',type:'button',title:a>=0?'השלב הפעיל בוצע':'סיים את המשימה','aria-label':(a>=0?'השלב הפעיל בוצע במשימה #':'סיים את משימה #')+(t.num||'')+' '+(t.text||''),
    onclick:e=>{e.stopPropagation(); if(a>=0){const k=(t.stages||[])[a].kind; stageAction(t,a,(k==='check'||k==='follow')?'ok':(k==='count'?'plus':'step'))} else doneToggle(t)}},a>=0?'✓ השלב בוצע':'✓ בוצע')}
