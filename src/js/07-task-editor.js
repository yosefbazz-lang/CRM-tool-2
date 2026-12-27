/* S-127: "➕ משימה קשורה חדשה" בחלון העריכה – שומר את המשימה הנוכחית, יוצר משימה חדשה מקושרת, ופותח את חלון העריכה שלה (עם "שמור וחזור") */
let returnTo={};
function newRelBox(t,f){
  const wrap=el('div',{class:'newrel'});
  const draw=(open)=>{
    if(!open){wrap.replaceChildren();return}
    const name=el('input',{id:'newrel-text',placeholder:'שם המשימה החדשה'});
    const cb=(id,label,on)=>{const c=el('input',{type:'checkbox',id,checked:on});return [c,el('label',{for:id,class:'nrcb'},c,' '+label)]};
    const [cL,lL]=cb('newrel-list','הרשימה',true),[cC,lC]=cb('newrel-ctx','איך מבצעים',true),[cP,lP]=cb('newrel-people','אנשי הקשר',true),[cD,lD]=cb('newrel-details','הפרטים הקבועים',false);
    const go=()=>{
      const v=name.value.trim(); if(!v){name.focus();return}
      const copy={list:cL.checked?(f.lst.value.trim()||null):null,ctx:cC.checked?(f.ctx.value||null):null,
        contact_ids:cP.checked?(f.ctEd.getIds()||null):null,details:cD.checked?(f.det.value.trim()||null):null};
      f.commit(async()=>{
        const num=await allocNum(); if(num==null) return; /* IMP-208 */ const a=tasks.find(x=>x.id===t.id)||t;
        let lid=null;
        const rid=await create('tasks',{num,text:v,status:'open',due:null,nag:false,...copy,...(cP.checked&&a.vs_id?{vs_id:a.vs_id}:{}),related:[t.id],notes:logLine('','נוצרה כמשימה קשורה ל-#'+a.num+' '+a.text),created:new Date().toISOString()},id=>{
          lid=id; const cur=tasks.find(x=>x.id===t.id)||a;
          save('tasks',t.id,{related:[...new Set([...(cur.related||[]),id])],notes:logLine(cur.notes||'','נוצרה משימה קשורה #'+num+' '+v)});
          returnTo[id]=t.id; openNewTask(id,'נוצרה #'+num+', מקושרת ל-#'+a.num+'. אפשר לערוך עכשיו.');
        });
        /* IMP-281 (ביקורת GPT 1.4): המשימה החדשה לא נשמרה – מסירים את הקישור אליה מהמשימה המקורית, ורושמים בעדכונים. create (מוגן א.) לא השתנה */
        if(!rid&&lid){ delete returnTo[lid]; const cur=tasks.find(x=>x.id===t.id);
          if(cur&&(cur.related||[]).includes(lid)) save('tasks',t.id,{related:(cur.related||[]).filter(x=>x!==lid),notes:logLine(cur.notes||'','המשימה הקשורה #'+num+' '+v+' לא נשמרה – הקישור הוסר')}) }
      });
    };
    name.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();e.stopPropagation();go()}});
    wrap.replaceChildren(el('div',{class:'nrbox'},
      el('label',{for:'newrel-text'},'משימה קשורה חדשה'),name,
      el('div',{class:'small-hint'},'להעתיק מהמשימה הזו:'),el('div',{class:'quick nrcbs'},lL,lC,lP,lD),
      el('div',{class:'quick'},el('button',{class:'btn primary small',type:'button',id:'newrel-go',onclick:go},'צור ופתח'),el('button',{class:'btn ghost small',type:'button',onclick:()=>draw(false)},'ביטול')),
      el('div',{class:'small-hint'},'השינויים במשימה הזו נשמרים קודם.')));
    setTimeout(()=>name.focus(),0);
  };
  draw(false); wrap.open=()=>draw(true); return wrap;
}
/* S-134: "פרטים קבועים" ו"עדכונים" בשני ריבועים זה ליד זה, ושורת "עדכון חדש" עם תאריך אוטומטי */
/* S-135: בשדה "עדכונים" בחלון העריכה – העדכון האחרון למעלה. בנתונים נשמר מהישן לחדש (כך קוראות בדיקת המייל ותזכורת הבוקר) */
/* S-137: מיון לפי התאריך עצמו (גם 30/10/26 וגם 01.11.2026), ולא לפי סדר הכתיבה; באותו יום – מה שנכתב אחרון ראשון */
function noteKey(e){const m=String(e).match(/^\s*(\d{1,2})[./](\d{1,2})[./](\d{2,4})/);if(!m)return 0;let y=+m[3];if(y<100)y+=2000;return y*10000+(+m[2])*100+(+m[1])}
function sortEntsDesc(ents){return ents.map((e,i)=>[e,i]).sort((a,b)=>noteKey(b[0])-noteKey(a[0])||b[1]-a[1]).map(x=>x[0])}
function notesToView(n){const {base,ents}=splitNotes(n);return [...sortEntsDesc(ents),...base].join('\n')}
function notesFromView(v){
  const blocks=[],top=[];
  for(const l of String(v||'').split('\n')){if(!l.trim())continue; if(NOTE_DATE.test(l))blocks.push([l]); else if(blocks.length)blocks[blocks.length-1].push(l); else top.push(l)}
  if(top.length){const d=new Date();blocks.unshift([pad(d.getDate())+'.'+pad(d.getMonth()+1)+'.'+d.getFullYear()+' – '+top[0],...top.slice(1)])}
  return blocks.map((b,i)=>[b,i]).sort((a,c)=>noteKey(a[0][0])-noteKey(c[0][0])||c[1]-a[1]).map(x=>x[0].join('\n')).join('\n');
}
function notesBoxes(det,notes){
  det.rows=5; notes.rows=8;
  /* S-136: העדכונים בטבלה – תאריך | סוג | עדכון, מהחדש לישן; ✏️ עריכה במקום, ✕ הסרה; "ערוך כטקסט" מציג את השדה המלא */
  const cnt=el('span',{}); const tbl=el('div',{class:'ntable'}); let asText=false; let editing=-1; let desc=true;
  const parse=()=>{const bl=[];for(const l of notes.value.split('\n')){if(!l.trim())continue; if(NOTE_DATE.test(l)||!bl.length) bl.push({raw:[l]}); else bl[bl.length-1].raw.push(l)} 
    return bl.map(x=>{const r=x.raw.join('\n');const m=r.match(/^\s*(\d{1,2}[./]\d{1,2}[./]\d{2,4})\s*[–-]?\s*([\s\S]*)$/);return m?{raw:r,date:m[1],text:m[2]}:{raw:r,date:'',text:r}})};
  const write=bl=>{notes.value=bl.map(x=>x.raw).join('\n'); notes.dispatchEvent(new Event('input',{bubbles:true}))};
  const kind=t=>t.includes('📧')?['📧','מייל שהגיע']:t.startsWith('✓')?['✓','שלב שהצליח']:t.startsWith('✗')?['✗','שלב שלא הצליח']:/^נבדק/.test(t)?['🔎','נבדק']:['✏️','עדכון שנכתב'];
  const draw=()=>{
    const bl=parse(); cnt.textContent=' עדכונים · '+bl.length;
    if(asText){tbl.hidden=true; notes.hidden=false; if(typeof asTextBar!=='undefined'){asTextBar.hidden=false; asTextBar.replaceChildren(el('span',{class:'lsub'},'עריכה כטקסט – מהחדש לישן'),toggle)} return}
    tbl.hidden=false; notes.hidden=true; if(typeof asTextBar!=='undefined') asTextBar.hidden=true;
    /* S-138: חץ המיון בעמודת התאריך פעיל – לחיצה הופכת חדש↔ישן (תצוגה בלבד, השמירה לא משתנה) */
    const sortBtn=el('button',{class:'nt-sort',type:'button',title:desc?'לחץ להצגת הישן למעלה':'לחץ להצגת החדש למעלה',onclick:()=>{desc=!desc;editing=-1;draw()}},'תאריך '+(desc?'▼':'▲'));
    /* IMP-249 (EDT-59): הסדר לפי התאריך עצמו (noteKey), ולא לפי סדר הכתיבה – גם אחרי שתאריך שונה; באותו תאריך – מה שכתוב למעלה ראשון */
    const order=bl.map((x,i)=>i).sort((a,b)=>(noteKey(bl[b].raw)-noteKey(bl[a].raw))||(a-b)); if(!desc) order.reverse();
    tbl.replaceChildren(el('div',{class:'nt-headrow'},sortBtn,el('span',{}),el('span',{class:'nt-hlbl'},el('span',{class:'nt-hpre'},'עדכון · '),desc?'מהחדש לישן':'מהישן לחדש'),toggle),...(bl.length?order.map(i=>{const x=bl[i];
      const [ic,icl]=kind(x.text);
      let cell;
      if(editing===i){
        const ta=el('textarea',{class:'nt-ta',rows:3}); ta.value=x.text;
        /* IMP-250 (EDT-78): שדה תאריך בעריכת שורה – ברירת המחדל התאריך של היום, ולידו מה היה (היזם 25/11: "ג – התאריך של היום") */
        const td=new Date(), dIn=el('input',{type:'date',class:'nt-date','aria-label':'תאריך העדכון'}); dIn.value=td.getFullYear()+'-'+pad(td.getMonth()+1)+'-'+pad(td.getDate());
        const dRow=el('div',{class:'nt-drow'},el('label',{},'תאריך:'),dIn,x.date?el('span',{class:'nt-was'},'(היה '+x.date+')'):'');
        const ok=()=>{const v=ta.value.trim(); if(!v){return} const m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(dIn.value); const nd=m?m[3]+'.'+m[2]+'.'+m[1]:x.date; bl[i].raw=(nd?nd+' – ':'')+v; editing=-1; write(bl); draw()};
        const kd=e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();e.stopPropagation();ok()}};
        ta.addEventListener('keydown',kd); dIn.addEventListener('keydown',kd);
        escLocal(ta,()=>{editing=-1;draw()}); escLocal(dIn,()=>{editing=-1;draw()});
        cell=el('div',{class:'nt-tx'},dRow,ta,el('div',{class:'quick',style:'margin:4px 0 0'},el('button',{class:'btn small primary',type:'button',onclick:ok},'שמור שורה'),el('button',{class:'btn small ghost',type:'button',onclick:()=>{editing=-1;draw()}},'ביטול')));
        setTimeout(()=>ta.focus(),0);
      } else {
        const tx=el('div',{class:'nt-tx clamp',title:'לחץ להצגה מלאה'},linkify(x.text)); tx.addEventListener('click',e=>{if(!e.target.closest('a'))tx.classList.toggle('clamp')}); cell=tx;
      }
      return el('div',{class:'nt-row'},el('span',{class:'nt-dt'},x.date||'—'),el('span',{class:'nt-ic',title:icl},ic),cell,
        el('span',{class:'nt-ac'},el('button',{class:'nt-edit',type:'button',title:'ערוך את העדכון',onclick:()=>{editing=i;draw()}},'✏️'),
          el('button',{class:'nt-del',type:'button',title:'הסר את העדכון',onclick:()=>{bl.splice(i,1);editing=-1;write(bl);draw();toast('העדכון הוסר. לחץ "שמור" כדי לשמור, או "ביטול" כדי לבטל.')}},'🗑️')));
    }):[el('div',{class:'lempty'},'אין עדכונים עדיין')]));
  };
  notes.addEventListener('input',()=>{if(asText){const bl=parse();cnt.textContent=' עדכונים · '+bl.length}});
  /* S-139: מתג שני מצבים "▦ טבלה | ☰ טקסט" במקום "ערוך כטקסט" */
  const tgT=el('button',{type:'button',class:'on','aria-pressed':'true',title:'הצג את העדכונים כטבלה',onclick:()=>{if(asText){asText=false;setTg()}}},'▦ טבלה');
  const tgX=el('button',{type:'button','aria-pressed':'false',title:'ערוך את כל העדכונים כטקסט',onclick:()=>{if(!asText){asText=true;setTg()}}},'☰ טקסט');
  const setTg=()=>{editing=-1;tgT.classList.toggle('on',!asText);tgX.classList.toggle('on',asText);tgT.setAttribute('aria-pressed',String(!asText));tgX.setAttribute('aria-pressed',String(asText));draw()};
  const toggle=el('span',{class:'nt-toggle',role:'group','aria-label':'תצוגת העדכונים'},tgT,tgX);
  const add=el('input',{id:'note-add',placeholder:'עדכון חדש – התאריך של היום יתווסף לבד',autocomplete:'off'});
  const doAdd=()=>{const v=add.value.trim(); if(!v){add.focus();return} {const d=new Date();const line=pad(d.getDate())+'.'+pad(d.getMonth()+1)+'.'+d.getFullYear()+' – '+v;notes.value=notes.value.trim()?line+'\n'+notes.value.trim():line} add.value=''; notes.dispatchEvent(new Event('input',{bubbles:true})); draw(); toast('העדכון נוסף למעלה. לחץ "שמור" כדי לשמור את המשימה.'); add.focus()};
  add.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();e.stopPropagation();doAdd()}});
  const asTextBar=el('div',{class:'nt-textbar',hidden:true}); 
  draw();
  /* IMP-334 (EDT-90): אזהרה כשבפרטים או בעדכונים כתוב משהו שנראה כמו סיסמה (RULES.looksSecret). רק אזהרה – השמירה לא נחסמת.
     הסיבה: כל גיבוי יומי מעתיק את הפרטים והעדכונים לדרייב כטקסט גלוי (13/12/2026: נמצאו קודים כאלה בגיבויים). */
  const swarn=el('div',{class:'swarn',role:'status',hidden:true},'⚠️ זה נראה כמו סיסמה. כל גיבוי מעתיק את מה שכתוב כאן לדרייב, ולכן עדיף לשמור סיסמאות במנהל הסיסמאות ולא במשימה.');
  const box=el('div',{class:'ltwo ntwo'},
    el('div',{class:'lbox dbox'},el('div',{class:'lhead'},el('label',{for:'edit-details',class:'lttl'},el('span',{class:'lbig'},'📌'),' פרטים קבועים')),
      el('div',{class:'lbody'},det,el('div',{class:'lsub'},'מספר הזמנה, סכום, כרטיס, מעקב – מה שלא משתנה'))),
    el('div',{class:'lbox nbox'},el('div',{class:'lhead'},el('label',{for:'edit-notes',class:'lttl'},el('span',{class:'lbig'},'📝'),cnt)),
      el('div',{class:'lbody'},el('div',{class:'nadd'},add,el('button',{class:'nadd-btn',type:'button',id:'note-add-btn',onclick:doAdd},'✓ עדכן')),asTextBar,tbl,notes)),swarn);
  const chk=()=>{swarn.hidden=![...box.querySelectorAll('textarea,input')].some(x=>RULES.looksSecret(x.value))};
  box.addEventListener('input',chk); box.addEventListener('change',chk); chk();
  return box;
}
function editor(t){
  const base=JSON.stringify(t);
  const txt=growField({id:'edit-text'},t.text); /* IMP-357 */
  const det=el('textarea',{id:'edit-details',placeholder:'מספר הזמנה, סכום, כרטיס, מספר מעקב – מה שלא משתנה'}); det.value=t.details||'';
  const notes=el('textarea',{id:'edit-notes',placeholder:'עדכונים – האחרון למעלה. כל עדכון בשורה שמתחילה בתאריך'}); const notesView0=notesToView(t.notes||''); notes.value=notesView0;
  const due=el('input',{id:'edit-due',type:'date',value:t.due||''});
  /* IMP-261, EDT-83 (Issue #7): "מועד אחרון" – עד מתי חייבים לסיים (שדה deadline). 7 ימים לפני – "מועד אחרון" במסך הראשון ותגית אדומה (כבר קיים).
     היזם, 01/12/2026: בחירה "א – ליד 'תאריך'". */
  const dlInp=el('input',{id:'edit-deadline',type:'date',value:t.deadline||''});
  const dlX=el('button',{type:'button',class:'dl-x','aria-label':'מחק מועד אחרון',title:'מחק מועד אחרון',hidden:!t.deadline,onclick:()=>{dlInp.value='';dlX.hidden=true;dlInp.focus()}},'✕');
  for(const ev of ['input','change']) dlInp.addEventListener(ev,()=>{dlX.hidden=!dlInp.value});
  const dlBox=el('div',{class:'dlbox'},el('div',{class:'dlrow fl'},el('label',{for:'edit-deadline'},'מועד אחרון'),dlInp,dlX), /* IMP-303: שם השדה בתוך השדה */
    el('p',{class:'small-hint xh',style:'margin:4px 0 0'},'עד מתי חייבים לסיים. 7 ימים לפני – המשימה עוברת ל"מועד אחרון" במסך הראשון ומסומנת באדום.'));
  const lst=el('input',{id:'edit-list',list:'list-names',value:t.list||'',placeholder:'למשל: קניות, עסק, בית'});
  const dl=el('datalist',{id:'list-names'},lists().map(n=>el('option',{value:n})));
  const kindSel=el('select',{id:'edit-kind'},el('option',{value:'once'},'חד־פעמית'),el('option',{value:'done'},'מחזורית, מיום הביצוע'),el('option',{value:'fixed'},'מחזורית, בתאריך קבוע'));
  kindSel.value=!t.repeat?'once':(t.repeat_mode==='done'?'done':'fixed');
  const rep=el('select',{id:'edit-repeat','aria-label':'כל כמה זמן'},...Object.entries(REPEAT).map(([k,v])=>el('option',{value:k},v)));
  rep.value=t.repeat||'yearly';
  const lead=el('select',{id:'edit-lead','aria-label':'להזכיר לפני'},...Object.entries(LEAD).map(([k,v])=>el('option',{value:k},v==='בלי'?'בלי תזכורת מוקדמת':v+' לפני')));
  lead.value=String(t.lead_days||0);
  const kindHint=el('p',{class:'small-hint xh'});
  const repBox=el('div',{class:'quick',style:'margin-top:6px'},rep,lead);
  const syncKind=()=>{const k=kindSel.value;repBox.hidden=k==='once';lead.hidden=k!=='done';
    kindHint.textContent=k==='once'?'מסמנים בוצע, והמשימה נסגרת.':(k==='done'?'הספירה מתחילה מהיום שמסמנים בוצע. למשל: פטור שמתחדש לשנה מיום השיחה.':'חוזרת באותו תאריך כל פעם, לא משנה מתי בוצעה. התאריך הקבוע הוא תאריך המשימה, למשל 1.1.')};
  kindSel.addEventListener('change',syncKind); syncKind();
  const ctx=el('select',{id:'edit-ctx'},el('option',{value:''},'לא צוין'),...Object.entries(CTX).map(([k,v])=>el('option',{value:k},v)));
  ctx.value=t.ctx||'';
  const when=el('select',{id:'edit-when'},el('option',{value:'date'},'בתאריך שנבחר'),el('option',{value:'nag'},'לנדנד כל יום עד שאטפל'),el('option',{value:'free'},'בהזדמנות, כשיהיה זמן'));
  when.value=t.nag?'nag':(t.due?'date':'free');
  due.addEventListener('input',()=>{if(due.value)when.value='date';else if(when.value==='date')when.value='free'});
  when.addEventListener('change',()=>{if(when.value!=='date')due.value=''});
  const setQ=v=>{due.value=v;when.value=v?'date':'free'};
  const stEd=stagesEditor(t);
  const staleMsg=el('div',{class:'banner',hidden:true,role:'alert'});
  const lockHint=el('p',{class:'small-hint xh',hidden:true},'למשימה יש שלבים, ולכן התאריך נקבע אוטומטית לפי השלב הפעיל. לשינוי התאריך, שנה את תאריך השלב.');
  const dateCtl=[when,due];
  const quickBox=el('div',{class:'quick'},
          el('button',{class:'btn',type:'button',onclick:()=>setQ(today())},'היום'),
          el('button',{class:'btn',type:'button',onclick:()=>setQ(addDays(1))},'מחר'),
          el('button',{class:'btn',type:'button',onclick:()=>setQ(nextSunday())},'ראשון הבא'),
          el('button',{class:'btn ghost',type:'button',onclick:()=>setQ('')},'בלי תאריך'));
  const lockDates=()=>{
    const st=stEd.getStages(); const locked=st.length>0;
    dateCtl.forEach(x=>x.disabled=locked); quickBox.querySelectorAll('button').forEach(b=>b.disabled=locked);
    lockHint.hidden=!locked;
    if(locked){const a=st.find(s=>!s.done_at); due.value=(a&&a.due)||t.due||''; when.value=due.value?'date':'free'}
  };
  /* S-82, EDT-18: שורה חיה "מה יקרה" – מה הכלי יעשה עם ההגדרות, לפני "שמור" */
  const what=el('div',{class:'what',role:'status','aria-live':'polite'});
  const PER={weekly:'שבוע',monthly:'חודש',yearly:'שנה'};
  const drawWhat=()=>{
    const k=kindSel.value, r=rep.value||'yearly', ld=parseInt(lead.value)||0;
    const st=stEd.getStages(); const act=st.find(x=>!x.done_at);
    let d=st.length?((act&&act.due)||null):(when.value==='date'?(due.value||null):null);
    const parts=[el('span',{},'📅 '),el('b',{},'מה יקרה: ')];
    const add=(...x)=>parts.push(...x.map(v=>typeof v==='string'?document.createTextNode(v):v));
    const B=t=>el('b',{},t);
    if(!st.length&&when.value==='nag'&&k==='once'){add('המשימה תופיע ב"להיום" ',B('כל יום'),', עד שתלחץ ',flagIco(),' סיים משימה.');}
    else if(!d&&k==='once'){add('בלי תאריך: המשימה לא תופיע ב"להיום". היא תופיע ברשימות, ובמייל הבוקר תחת "בהזדמנות".'+(st.length?' (לשלב הפעיל אין תאריך.)':''));}
    else {
      if(!d){d=today();add('אין תאריך, ולכן בשמירה ייקבע ',B('היום'),'. ')}
      else add('המשימה תופיע ב-',B(fullD(d)),st.length?' (לפי השלב הפעיל)':'','. ');
      if(d<today()) add(el('span',{class:'wwarn'},'התאריך כבר עבר, ולכן היא תופיע כבאיחור. '));
      if(k==='once'){add(st.length?'כשכל השלבים יבוצעו, המשימה תיסגר.':'כשתסמן ✓ בוצע, היא תיסגר.')}
      else if(k==='fixed'){const n=shiftDate(d,r);add(st.length?'כשכל השלבים יבוצעו, הם יתחילו מחדש, והמשימה תחזור ב-':'כשתסמן ✓ בוצע, היא תחזור ב-',B(fullD(n)),', לא משנה באיזה יום ביצעת.')}
      else {const end=RULES.addInterval(d,r), nx=RULES.plusDays(end,-ld); /* IMP-321 */
        if(t.period_end&&t.repeat_mode==='done') add('כרגע בתוקף עד ',B(fullD(t.period_end)),'. ');
        add(st.length?'כשכל השלבים יבוצעו, ':'כשתסמן ✓ בוצע, ','הכלי יחשב: בתוקף עד ',B('יום הביצוע + '+PER[r]),', ותזכורת ',B(ld?LEAD[ld]+' לפני':'ביום שהתוקף נגמר'),'. למשל: בוצע ב-'+fullD(d)+' ← בתוקף עד ',B(fullD(end)),', תזכורת ב-',B(fullD(nx)),'.')}
    }
    what.replaceChildren(...parts);
  };
  stEd.onChange=()=>{lockDates();drawWhat()};
  [kindSel,rep,lead,due,when].forEach(x=>{x.addEventListener('change',drawWhat);x.addEventListener('input',drawWhat)});
  quickBox.addEventListener('click',()=>setTimeout(drawWhat,0));
  setTimeout(drawWhat,0);
  const lnEd=linksEditor(t);
  /* S-131: לחיצה על משימה קשורה – שומר ועובר לחלון העריכה שלה, עם "שמור וחזור" */
  let nrb=null;
  const rlEd=relatedEditor(t,(xid)=>commit(()=>{const x=tasks.find(y=>y.id===xid); if(!x) return; returnTo[xid]=t.id; goTask(x); openId=xid; render(); setTimeout(()=>{const e=document.getElementById('task-'+xid); e&&e.scrollIntoView({block:'start'})},60)}),()=>nrb&&nrb.open());
  const ctEd=contactsEditor(t);
  const vsRow=vsPicker(t);
  const brEd=branchesEditor(t);
  const buildPatch=()=>{ /* IMP-345: מה שהחלון ישמור לפי מצב השדות כרגע */
    const r=kindSel.value==='once'?null:(rep.value||'yearly'); let d=when.value==='date'?(due.value||null):null; let nag=when.value==='nag';
    const stages=stEd.getStages(); const act=stages.find(s=>!s.done_at);
    if(stages.length){d=(act&&act.due)||t.due||null;nag=false}
    if(r&&!d){d=today();nag=false}
    const patch={text:txt.value.trim()||t.text,notes:(notes.value===notesView0?(t.notes||null):(notesFromView(notes.value)||null)),details:det.value.trim()||null,due:d,list:lst.value.trim()||null,ctx:ctx.value||null,nag,repeat:r,repeat_mode:r?kindSel.value:null,lead_days:r&&kindSel.value==='done'?(parseInt(lead.value)||0):null,repeat_day:r&&d?parse(d).getDate():null,stages:stages.length?stages:null,links:lnEd.getLinks(),contact_ids:ctEd.getIds(),related:rlEd.getIds(),branches:brEd.getBranches(),vs_id:vsRow._vs.getId(),deadline:dlInp.value||null};
    /* S-157: בלי שלבים – תאריך המשימה הוא תאריך הבדיקה הקרוב של ענף פתוח */
    {const bd=(patch.branches||[]).filter(b=>!b.done_at&&b.due).map(b=>b.due).sort()[0]; if(bd&&!stages.length&&!r){patch.due=bd;patch.nag=false}}
    return patch };
  let patch0=null; setTimeout(()=>{try{patch0=JSON.parse(JSON.stringify(buildPatch()))}catch(_){}},0); /* IMP-345: מה שהחלון הציג כשנפתח, כדי לדעת מה שינית */
  const commit=(after)=>{
    const cur=tasks.find(x=>x.id===t.id);
    const patch=buildPatch();
    if(t.status==='inbox') patch.status='open';
    /* IMP-345 (שלב 4; ביקורת Lovable, ממצא 1): נשמרים רק השדות ששינית בחלון. אם המשימה עודכנה בינתיים ממקור אחר (מייל, Claude, חלון אחר),
       השינוי שלך נשמר והעדכון האחר נשאר – אלא אם שניכם שיניתם אותו שדה; אז לא נשמר כלום, כמו קודם (IMP-248: קבצים נשמרים מיד ולא נחשבים) */
    const b0=JSON.parse(base), emp=v=>{if(Array.isArray(v)){const a=v.map(emp);return a.length?a:null} if(v&&typeof v==='object'){const o={};for(const k of Object.keys(v).sort()){if(k==='id')continue;const x=emp(v[k]);if(x!=null)o[k]=x} return Object.keys(o).length?o:null} return (v==null||v===false||v==='')?null:v}, same=(a,b)=>JSON.stringify(emp(a))===JSON.stringify(emp(b)); /* השוואה בלי שדות ריקים ובלי מזהים פנימיים של שלבים/ענפים, כדי ששלב שלא שונה לא ייחשב שינוי */
    const ref=patch0||b0; /* שדה נחשב "ששינית" אם הוא שונה ממה שהחלון הציג כשנפתח */
    const mine=Object.keys(patch).filter(k=>k!=='files'&&(k==='status'?patch.status!==b0.status:!same(patch[k],ref[k]))&&!(cur&&same(patch[k],cur[k])));
    if(cur&&mine.some(k=>!same(cur[k],b0[k]))){
      staleMsg.hidden=false;
      staleMsg.textContent='המשימה עודכנה בזמן שערכת אותה (מהמייל, מ־Claude או מחלון אחר), באותו שדה ששינית. כדי לא למחוק את העדכון, השינויים שלך לא נשמרו. לחץ "ביטול", פתח את המשימה מחדש ועדכן שוב.';
      staleMsg.scrollIntoView({block:'center'}); /* ב2 (T129, דוח הקבלה של 286): ההודעה בתחתית החלון – גוללים אליה, כדי שלא ייראה ש"שמור" לא עשה כלום */
      return;
    }
    openId=null; if(mine.length) save('tasks',t.id,Object.fromEntries(mine.map(k=>[k,patch[k]]))); else render(); /* בלי שינוי – לא נכתב כלום, והחלון נסגר */
    for(const cid of (ctEd._mk||[])) if((patch.contact_ids||[]).includes(cid)){const c=contacts.find(x=>x.id===cid); if(c&&!c.kind) save('contacts',cid,{kind:'client'})} /* IMP-257: "עבור מי" מאנשי הקשר האחרים */
    for(const cid of (brEd._mk||[])) if((patch.branches||[]).some(x=>x.for_id===cid)){const c=contacts.find(x=>x.id===cid); if(c&&!c.kind) save('contacts',cid,{kind:'client'})} /* IMP-260: גם מענף */
    if(typeof after==='function') after();
  };
  /* IMP-303: שם השדה בתוך השדה (תווית צפה), כמו בטופס איש קשר (IMP-297) */
  const fl=(id,lab,f,...more)=>el('div',{class:'fl'},el('label',{for:id},lab),f,...more);
  const box=el('div',{class:'editor flab'},
    fl('edit-text','נושא המשימה',txt),
    vsRow,
    forPicker(ctEd),
    notesBoxes(det,notes),
    el('div',{class:'two'},
      el('div',{class:'flcol'},fl('edit-when','מתי לטפל',when),fl('edit-due','תאריך',due),
        quickBox,lockHint,dlBox),
      el('div',{style:'display:flex;flex-direction:column;gap:10px'},
        fl('edit-list','רשימה',lst,dl),
        fl('edit-ctx','איך מבצעים',ctx),
        el('div',{},fl('edit-kind','חד־פעמית / מחזורית',kindSel),repBox,kindHint))),
    what,
    el('div',{},el('label',{},'שלבים (לא חובה)'),
      el('p',{class:'small-hint xh',style:'margin:0 0 6px'},'כל שלב עם תאריך משלו. התאריך של המשימה עובר אוטומטית לשלב הפעיל. "בדיקה" מוסיפה כפתורי הצליח / לא הצליח, ו"מונה" סופר מימושים.'),
      stEd),
    el('div',{},el('label',{},'ענפים (לא חובה)'),el('p',{class:'small-hint xh',style:'margin:0 0 6px'},'ענף לכל נושא בתוך המשימה (למשל לכל אדם שעבורו מטפלים). לכל ענף: על מי הוא ממתין, מה חסר, ומתי לבדוק. ענף שהסתיים מתקפל.'),brEd),
    staleMsg);
  box._ctEd=ctEd;
  /* IMP-248: קישורים ומשימות קשורות – בכפתורים שמתחת לשם המשימה (BOX-50); נשמרים ב"שמור" כמו הטופס */
  box._lnBox=lnEd; box._rlBox=el('div',{class:'linkblock'},rlEd,(nrb=newRelBox(t,{lst,ctx,det,ctEd,commit})));
  lnEd.addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.matches('input,textarea.grow')){e.preventDefault();commit()}});
  /* S-140: שמור / סגור עוברים לתיבת הכפתורים בשורת הכותרת (ליד בוצע); השורה התחתונה ו"מחק" שבה הוסרו */
  box._acts=[el('button',{class:'esave',type:'button',id:'edit-save',onclick:()=>commit()},el('span',{'aria-hidden':'true'},'💾'),'שמור'),
    returnTo[t.id]&&tasks.find(x=>x.id===returnTo[t.id])?el('button',{class:'esave eback',type:'button',id:'save-back',onclick:()=>{const aid=returnTo[t.id];commit(()=>{delete returnTo[t.id];const a=tasks.find(x=>x.id===aid);if(!a)return;goTask(a);openId=aid;render();setTimeout(()=>{const e=document.getElementById('task-'+aid);e&&e.scrollIntoView({block:'start'})},60)})}},el('span',{'aria-hidden':'true'},'💾'),'שמור וחזור ל-#'+(tasks.find(x=>x.id===returnTo[t.id])||{}).num):null,
    el('button',{class:'eclose',type:'button',id:'edit-close',onclick:()=>{openId=null;actsOpen.delete(t.id);render()}},el('span',{'aria-hidden':'true'},'✕'),'ביטול')].filter(Boolean);
  /* IMP-226 (EDT-77): שורת "שמור / ביטול" צמודה לתחתית המסך כל עוד חלון העריכה פתוח (בחירת היזם 24/11: "א – צמוד לתחתית") */
  box.append(el('div',{class:'ebar'},
    el('button',{class:'btn primary',type:'button',onclick:()=>commit()},el('span',{'aria-hidden':'true'},'💾'),' שמור'),
    returnTo[t.id]&&tasks.find(x=>x.id===returnTo[t.id])?el('button',{class:'btn',type:'button',onclick:()=>{const b=document.getElementById('save-back');b&&b.click()}},'שמור וחזור'):null,
    el('button',{class:'btn ghost',type:'button',onclick:()=>{openId=null;actsOpen.delete(t.id);render()}},el('span',{'aria-hidden':'true'},'✕'),' ביטול'),
    el('button',{class:'btn ghost verbtn',type:'button','aria-label':'גרסאות קודמות של המשימה',title:'גרסאות קודמות של המשימה',onclick:()=>versionsWin(t,()=>box._dirty&&box._dirty())},el('span',{'aria-hidden':'true'},'🕘'),el('span',{class:'vt'},' גרסאות קודמות')))); /* IMP-344: 11-versions.js */
  box.addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.matches('input,textarea.grow')){e.preventDefault();commit()}});
  escLocal(box,()=>{openId=null;actsOpen.delete(t.id);render()},{stop:false});
  setTimeout(lockDates,0);
  /* IMP-240 (TSK-50): לזיהוי שינויים שלא נשמרו – מצב החלון בפתיחה */
  {const sig=()=>JSON.stringify([formSig(box),lnEd.getLinks(),ctEd.getIds(),rlEd.getIds(),(brEd.getBranches()||[]).map(({id,...x})=>x),(stEd.getStages()||[]).map(({id,...x})=>x)]); /* בלי מזהים שנוצרים מחדש בכל קריאה */ let s0=null; setTimeout(()=>{try{s0=sig()}catch(_){}},40);
   box._dirty=()=>{try{return s0!==null&&sig()!==s0}catch(_){return false}}; box._commit=()=>commit()}
  return box;
}

/* IMP-309, EDT-89: חלון עריכה נקי (חלק 2 מהעיצוב של Lovable) – שורות ההסבר (.xh) נעלמות, ובמקומן ⓘ ליד שם השדה; לחיצה פותחת/סוגרת את ההסבר.
   היזם, 10/12/2026: בחר "כן, כך" (כל השדות נשארים, משתנה רק המראה) ואז "א: הסברים מאחורי ⓘ". */
function hintIcons(root){
  root.querySelectorAll('.xh').forEach(h=>{ if(h._hi) return; h._hi=1; h.classList.add('hint-c');
    const i=el('button',{type:'button',class:'hint-i','aria-label':'הסבר','aria-expanded':'false'},'i');
    i.addEventListener('mouseenter',()=>{i.title=h.textContent});
    i.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();const o=h.classList.toggle('open');i.setAttribute('aria-expanded',String(o))});
    let p=h.previousElementSibling,t=null;
    while(p&&!t){ if(p.hidden){p=p.previousElementSibling;continue} if(p.matches('label,.forlab')){t=p;break} const ls=p.querySelectorAll('label,.forlab'); if(ls.length){t=ls[ls.length-1];break} if(p.matches('.quick')){t=p;break} p=p.previousElementSibling }
    (t||h.parentNode).appendChild(i);
    const sync=()=>{i.hidden=h.hidden}; sync(); new MutationObserver(sync).observe(h,{attributes:true,attributeFilter:['hidden']}); /* הסבר שמוסתר (למשל "למשימה יש שלבים") – גם ה-ⓘ שלו */
  });
}
