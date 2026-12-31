function contactForm(c,opts){ /* S-161: opts.onDone – עריכה בתוך חלון העריכה של משימה: שמירה בלי לצייר מחדש את המסך */
  const f=k=>c?c[k]||'':'';
  /* IMP-302 (CNT-58, CNT-59): שם פרטי + שם משפחה. איש קשר חדש – שני שדות. איש קשר קיים בלי פיצול – שדה "שם" אחד וכפתור "✂️ פצל",
     שמציע פיצול; הפיצול נשמר רק ב"שמור" (אישור לכל איש קשר בנפרד). name נשאר השם המלא (פרטי + משפחה), כך שכל השאר לא משתנה */
  let split=!c||c.first_name!=null;
  /* IMP-318: חברה בלי איש קשר (org) – שדה השם ריק, והשם נבנה בשמירה מהחברה והמחלקה */
  const name=el('input',{id:'c-name',value:c&&c.org?'':split?(c?c.first_name||'':''):f('name'),placeholder:c&&c.org?'שם איש קשר (לא חובה)':'למשל: מורן'});
  const last=el('input',{id:'c-last',value:f('last_name'),placeholder:'למשל: כהן'});
  const phone=telField(f('phone'),{id:'c-phone'}); phone.querySelector('.tpfx').id='c-phone-pfx'; /* IMP-300 */
  /* ה4 (T141, היזם 20/12: "טלפון וקידומת לא אחידים"): לקידומת תווית משלה בתוך התיבה, כמו בשאר השדות */
  {const pf=phone.querySelector('.tpfx'), pw=el('span',{class:'pfxw'}); pf.replaceWith(pw); pw.append(el('label',{for:'c-phone-pfx'},'קידומת'),pf); if(pf.options&&pf.options[0]&&pf.options[0].value==='') pf.options[0].textContent='–'} /* בלי "קידומת קידומת": התווית כבר אומרת מה השדה */
  const email=growField({id:'c-email',dir:'ltr',inputmode:'email',autocomplete:'email'},f('email'),{nospace:true}); /* IMP-357: כתובת ארוכה גלויה כולה */
  /* S-146: שורות נוספות (CNT-29 שדה, CNT-30 תווית, CNT-31 ✕, CNT-32/33 "+ נוסף") */
  const xRows=(kind,init)=>{const box=el('div',{class:'xrows'});const rows=[];
    const add=(x={v:'',label:''},focus)=>{const tf=kind==='phone'?telField(x.v,{class:'xval xphone',placeholder:'טלפון נוסף'}):null; /* IMP-300 */
      const inp=tf?tf.inp:growField({class:'xval x'+kind,dir:'ltr',inputmode:'email',placeholder:'דוא"ל נוסף'},x.v,{nospace:true});
      const sel=el('select',{class:'xlab','aria-label':'תווית'},...CLABELS.map(l=>el('option',{value:l},l)));sel.value=CLABELS.includes(x.label)?x.label:'כללי';
      const row=el('div',{class:'xrow'},tf||inp,sel);const r={inp,sel,row,get:()=>tf?tf.get():inp.value};
      row.append(el('button',{class:'xdel',type:'button',title:'הסר','aria-label':'הסר',onclick:()=>{row.remove();rows.splice(rows.indexOf(r),1)}},'🗑️'));
      rows.push(r);box.insertBefore(row,addBtn);if(focus)inp.focus()};
    const addBtn=el('button',{class:'xadd x'+kind+'-add',type:'button',onclick:()=>add(undefined,true)},kind==='phone'?'+ טלפון נוסף':'+ דוא"ל נוסף');
    box.append(addBtn);xList(init).forEach(x=>add(x));
    box.values=()=>rows.map(r=>({v:r.get().trim(),label:r.sel.value})).filter(x=>x.v);
    box.shift=()=>{const r=rows.shift(); if(!r) return null; r.row.remove(); return r.get()}; /* IMP-288 */
    return box};
  const xPhones=xRows('phone',c&&c.phones), xEmails=xRows('email',c&&c.emails);
  /* IMP-288 (CNT-52): 🗑️ גם לטלפון ולדוא"ל הראשונים – מנקה את השדה; אם יש נוסף, הנוסף הראשון עולה למקומו */
  const mainRow=(inp,extra,what)=>el('div',{class:'xrow xmain'},inp,el('button',{class:'xdel xdel-main',type:'button',title:'הסר '+what,'aria-label':'הסר '+what,onclick:()=>{const nx=extra.shift(); if(inp.set){inp.set(nx==null?'':nx); inp.inp.focus()} else {inp.value=nx==null?'':nx; inp.focus()}}},'🗑️')); /* IMP-300: בטלפון – קידומת + מספר */
  const site=growField({id:'c-site',dir:'ltr',inputmode:'url',placeholder:'למשל: www.amazon.com/contact-us'},f('site'),{nospace:true}); /* IMP-357 */
  const siteTitle=el('input',{id:'c-site-title',value:f('site_title'),placeholder:'למשל: צור קשר עם אמזון'}); /* S-177 */
  /* IMP-308 (CNT-21 הוסר): שדה "הערה" הוסר. 2 ההערות שהיו הועברו (באישור היזם): איש קשר אחד – למחלקה ולטלפון נוסף; אמזון – לשם הקישור לאתר. הטופס לא כותב note */
  const company=el('input',{id:'c-company',value:f('company'),list:'c-companies',placeholder:'למשל: מגדל ביטוח'});
  const cdl=el('datalist',{id:'c-companies'},...[...new Set(contacts.map(x=>x.company).filter(Boolean))].sort().map(x=>el('option',{value:x})));
  const dept=el('input',{id:'c-dept',value:f('department'),placeholder:'למשל: שירות לקוחות'}); /* IMP-289 (CNT-53) */
  const role=el('input',{id:'c-role',value:f('role'),placeholder:'למשל: סוכנת ביטוח, גזברית'});
  const kind=el('select',{id:'c-kind'},el('option',{value:''},'גורם (מטפל, חברה, נותן שירות)'),el('option',{value:'client'},'עבורו אני מטפל (בן משפחה, לקוח)'));kind.value=f('kind')||'';
  /* IMP-301 (CNT-25 הוסר): השדה "מילת זיהוי" והתצוגה שלו (BOX-17) הוסרו מהטופס. מילים שכבר נשמרו (keys) נשארות בנתונים ולא נמחקות:
     בדיקת המייל ממשיכה להשתמש בהן, ובלעדיהן – במילה הראשונה בשם, כמו קודם. הטופס לא כותב את השדה keys בכלל */
  let softOk=null;
  /* ב1 (T128, דוח הקבלה של 286): collect בונה את הנתונים מהטופס. init – אותו דבר ברגע הפתיחה; "שמור" באיש קשר קיים כותב רק מה שהשתנה מאז, כמו בחלון המשימה (IMP-345) */
  const collect=()=>{
    const data={name:split?[name.value.trim(),last.value.trim()].filter(Boolean).join(' '):name.value.trim(),phone:phone.get().trim(),email:email.value.trim(),phones:xPhones.values(),emails:xEmails.values(),site:site.value.trim()||null,site_title:siteTitle.value.trim()||null,company:company.value.trim()||null,department:dept.value.trim()||null,role:role.value.trim()||null,kind:kind.value||null};
    if(!data.phone&&data.phones.length) data.phone=data.phones.shift().v; if(!data.email&&data.emails.length) data.email=data.emails.shift().v;
    if(split){data.first_name=name.value.trim(); data.last_name=last.value.trim()||null} /* IMP-302 */
    /* IMP-318 (BOX-41): אין שם אבל יש חברה – נשמר כחברה: השם = החברה · המחלקה */
    /* IMP-323: בורר "🏢 חברה / מחלקה" – השם תמיד מהחברה והמחלקה */
    data.org=null; if(isOrg||(!data.name&&data.company)){data.name=[data.company,data.department].filter(Boolean).join(' · '); data.org=true; data.first_name=null; data.last_name=null}
    return data};
  let init=null, raw0=null;
  const commit=()=>{
    const data=collect();
    if(isOrg&&!data.company){company.focus({preventScroll:true});cfErr('חסר שם החברה. כתוב אותו ולחץ שוב "שמור".');return}
    if(!data.name){name.focus({preventScroll:true});cfErr('חסר שם. כתוב שם של איש קשר, או שם של חברה בשדה "חברה / גוף", ולחץ שוב "שמור".');return}
    /* IMP-212 (CNT-23, CNT-29): דוא"ל לא תקין – לא שומרים, ואומרים איזה */
    const badE=[data.email,...(data.emails||[]).map(x=>x.v)].find(x=>x&&!EMAIL_RE.test(x));
    if(badE){cfErr('כתובת הדוא"ל "'+badE+'" לא תקינה, ולכן איש הקשר לא נשמר. תקן אותה ולחץ שוב "שמור".');email.focus({preventScroll:true});return}
    const dup=findDupContact(data,c&&c.id,true); const cd=x=>[x.company,x.department].filter(Boolean).join(' · ');
    if(dup){cfErr('"'+dup.name+'"'+(cd(dup)?' ('+cd(dup)+')':'')+' כבר קיים, ולכן לא נשמר שוב. אם זו מחלקה אחרת, כתוב אותה בשדה "מחלקה" ולחץ שוב "שמור".');dept.focus({preventScroll:true});return}
    /* IMP-316: אותו טלפון או דוא"ל – אזהרה; לחיצה שנייה על "שמור" שומרת (למשל מחלקה עם מספר משותף) */
    const soft=findSoftDup(data,c&&c.id);
    if(soft&&softOk!==soft.id){softOk=soft.id;cfErr('ל"'+soft.name+'"'+(cd(soft)?' ('+cd(soft)+')':'')+' יש אותו טלפון או דוא"ל. אם זה בסדר, לחץ שוב "שמור".');return}
    /* ב1: שדה שהמשתמש לא שינה בטופס, והשתנה בינתיים מבחוץ (למשל מהמייל) – לא נכתב, כדי לא לדרוס את הערך החדש. כל שאר השדות נכתבים כמו קודם */
    if(c&&init&&raw0){const J=v=>JSON.stringify(v===undefined?null:v), cur=contacts.find(x=>x.id===c.id)||c;
      for(const k of Object.keys(data)) if(J(data[k])===J(init[k])&&J(cur[k])!==J(raw0[k])) delete data[k]}
    if(opts&&opts.onDone&&c){const cc=contacts.find(x=>x.id===c.id); const prev={}; if(cc){for(const k in data) prev[k]=Object.prototype.hasOwnProperty.call(cc,k)?cc[k]:undefined; Object.assign(cc,data)}
      /* IMP-209 (CNT-26): כשל בשמירת איש קשר מתוך חלון העריכה של משימה – הערכים הקודמים חוזרים (רק בשדות שלא השתנו מאז ממקור אחר), כמו save (IMP-207) */
      if(db) Store.update('contacts',c.id,data).catch(()=>{const cur=contacts.find(x=>x.id===c.id);
        if(cur){for(const k in prev){if(cur[k]!==data[k]) continue; if(prev[k]===undefined) delete cur[k]; else cur[k]=prev[k]}}
        if(!busy()) render(); showBanner('איש הקשר לא נשמר, והפרטים הקודמים חזרו. נסה שוב.')});
      opts.onDone(true); return}
    if(c){editContact=null;save('contacts',c.id,data)} else {editContact=null;create('contacts',data)}
  };
  /* IMP-312 (CNT-60): כשהשמירה נעצרת – ההודעה מופיעה בתוך הטופס, מתחת ל"שמור", ולא בראש הדף (שם לא ראו אותה: "לוחץ שמור ולא ניתן לשמור", היזם 10/12/2026) */
  const errBox=el('div',{class:'cf-err',role:'alert',hidden:true});
  const saveBtn=el('button',{class:'btn primary cf-save',type:'button',onclick:()=>commit()},el('span',{'aria-hidden':'true'},'💾'),' שמור');
  function cfErr(m){errBox.textContent='⚠️ '+m; errBox.hidden=false; const a=saveBtn.parentElement; if(a&&a.previousElementSibling!==errBox) a.before(errBox); /* IMP-349: מעל שורת הכפתורים שבתחתית הטופס */ /* ליד "שמור" – גם כשהכפתורים עברו לתיבת "פעולות" (היזם 10/12: "זה צריך להופיע ליד כפתור [CNT-26]") */ errBox.scrollIntoView({block:'center'})}
  const cancel=()=>{if(opts&&opts.onDone){opts.onDone(false);return} editContact=null;if(c)cActsOpen.delete(c.id);render()}; /* S-184: ביטול סוגר גם את "⚡ פעולות" */
  const nameRow=el('div',{class:'two'});
  /* IMP-323 (שלב 5, ההדמיה מ-10/12; היזם 11/12: "בורר בשלב 5"): בראש הטופס – "🏢 חברה / מחלקה" או "👤 אדם".
     חברה: שם החברה, מחלקה וסוג בשורה הראשונה, בלי שם פרטי, שם משפחה ותפקיד. אדם: כמו קודם */
  let isOrg=!!(c&&c.org);
  const entTog=el('div',{class:'etog',role:'group','aria-label':'איש הקשר הוא'});
  const orgRow=el('div',{class:'two three'});
  const fld=(id,lab,...x)=>el('div',{},el('label',{for:id},lab),...x);
  const drawName=()=>{
    entTog.replaceChildren(el('span',{class:'etl'},'זה:'),...[[true,'🏢 חברה / מחלקה'],[false,'👤 אדם']].map(([v,l])=>
      el('button',{type:'button',class:v===isOrg?'on':'','aria-pressed':String(v===isOrg),onclick:()=>{if(isOrg!==v){isOrg=v;drawName()}}},l)));
    if(isOrg){nameRow.className='two three'; orgRow.hidden=true;
      nameRow.replaceChildren(fld('c-company','שם החברה / הגוף',company,cdl),fld('c-dept','מחלקה',dept),fld('c-kind','סוג',kind)); return}
    orgRow.hidden=false; orgRow.replaceChildren(fld('c-company','חברה / גוף',company,cdl),fld('c-dept','מחלקה',dept),fld('c-role','תפקיד',role)); /* IMP-289 (CNT-53) */
    nameRow.className=split?'two three':'two';
    nameRow.replaceChildren(...[
      el('div',{},el('label',{for:'c-name'},split?'שם פרטי':'שם'),name,
        split?null:el('button',{class:'c-split',type:'button',title:'מציע פיצול לפי המילה הראשונה. אפשר לתקן, ונשמר רק ב"שמור"',onclick:()=>{
          const w=name.value.trim().split(/\s+/).filter(Boolean); name.value=w[0]||''; last.value=w.slice(1).join(' '); split=true; drawName(); last.focus()}},'✂️ פצל לשם פרטי ושם משפחה')),
      split?el('div',{},el('label',{for:'c-last'},'שם משפחה'),last):null,
      el('div',{},el('label',{for:'c-kind'},'סוג'),kind)].filter(Boolean))};
  drawName();
  if(c){try{init=collect(); raw0=JSON.parse(JSON.stringify(contacts.find(x=>x.id===c.id)||c))}catch(_){init=null}} /* ב1: אם לא הצלחנו לקרוא – כותבים הכל, כמו קודם */
  /* IMP-349 (בדיקת התצוגה 14/12, במקום S-150 ו-S-182): הטופס והפעולות יחידה אחת – "שמור", "ביטול" ו"מחק" בשורה בתחתית הטופס,
     שנשארת גלויה בגלילה (sticky). כך זה בכל מקום: איש קשר חדש, עריכה במסך אנשי קשר ועריכה מתוך משימה */
  const del=(c&&!(opts&&opts.onDone))?el('button',{class:'btn ghost trash cf-del',type:'button','aria-label':'מחק את '+c.name,onclick:()=>removeContact(c)},el('span',{'aria-hidden':'true'},'🗑️'),' מחק'):null;
  const acts=el('div',{class:'cf-acts'},
        saveBtn,
        el('button',{class:'btn ghost cf-cancel',type:'button',onclick:cancel},el('span',{'aria-hidden':'true'},'✕'),' ביטול'),del);
  const box=el('div',{class:'panel cform flab'}, /* IMP-297: שם השדה בתוך השדה (תווית צפה), טופס ברוחב 780 */
    el('div',{class:'cf-head'},el('h3',{},c?(c.name||'איש קשר בלי שם'):'איש קשר חדש')), /* ח2 (T139, היזם 16/12): הכותרת אומרת על מי הטופס */
    entTog,nameRow,orgRow, /* IMP-323 */
    el('div',{class:'two'},
      el('div',{},el('label',{for:'c-phone'},'טלפון'),mainRow(phone,xPhones,'את הטלפון'),xPhones),
      el('div',{},el('label',{for:'c-email'},'דוא"ל'),mainRow(email,xEmails,'את הדוא"ל'),xEmails)),
    el('div',{class:'half'},el('label',{for:'c-site'},'אתר (דף יצירת קשר או צ\'אט)'),site),
    el('div',{class:'half'},el('label',{for:'c-site-title'},'שם לקישור לאתר'),siteTitle),
    acts);
  box.addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.matches('input,textarea.grow')&&!e.target.closest('.newrel,.addpop,.xask')){e.preventDefault();e.stopPropagation();commit()}});
  /* PR219-NEG4 זמני: escLocal(box,()=>cancel()) מנוטרל */
  /* IMP-240 (CNT-48): X אדום; אם שונה משהו – "לשמור?" */
  {let s0=null; setTimeout(()=>{s0=formSig(box)},30);
   box.append(xBtn('סגור את חלון איש הקשר',()=>{if(s0!==null&&formSig(box)!==s0) xAsk(box,{save:commit,discard:cancel}); else cancel()}))}
  return box;
}
