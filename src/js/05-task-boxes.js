/* ---------- tasks UI ---------- */
function relatedOf(t){
  const ids=new Set(t.related||[]);
  tasks.forEach(x=>{if(x.id!==t.id&&(x.related||[]).includes(t.id))ids.add(x.id)});
  return tasks.filter(x=>ids.has(x.id)&&x.id!==t.id);
}
/* IMP-221 (HDR-52, HDR-34): מהמסך הראשון – עוברים למשימה ופותחים את חלון העריכה שלה, והמשימה בראש המסך (כמו משימה קשורה, IMP-181) */
function openTask(x){
  goTask(x); if(x.status==='done') return;
  openId=x.id; render();
  setTimeout(()=>{const e=document.getElementById('task-'+x.id); if(e) e.scrollIntoView({behavior:'smooth',block:'start'})},60);
}
/* IMP-223 (TSK-39, TSK-40, TSK-41, CNT-9, CNT-16, CNT-45, CNT-46): מה שנפתח נגלל לתוך המסך רק כמה שצריך, והכפתור שנלחץ נשאר במסך */
function reveal(sel,keepSel,maxH){
  requestAnimationFrame(()=>{const e=document.querySelector(sel); if(!e) return; const r=e.getBoundingClientRect();
    const k=keepSel&&document.querySelector(keepSel); const kt=k?k.getBoundingClientRect().top:r.top;
    const bottom=Math.min(r.bottom,r.top+(maxH||r.height)); const over=bottom-(innerHeight-16);
    if(over>0) window.scrollBy({top:Math.min(over,Math.max(0,kt-16)),behavior:'smooth'});
    else if(r.top<0) window.scrollBy({top:r.top-16,behavior:'smooth'})});
}
/* ג1 (בקשת היזם 45): open – גם פותח את חלון המשימה (כמו לחיצה על האריח), ולא רק עובר ללשונית וגולל */
function goTask(x,{open=false}={}){
  searchFilter=null;query='';document.getElementById('search').value='';openId=null;
  tab=x.status==='done'?'done':(x.status==='inbox'?'inbox':'all');showLater=true;peekId=open?x.id:null;render();
  setTimeout(()=>{const e=document.getElementById('task-'+x.id);if(e){e.scrollIntoView({behavior:'smooth',block:e.classList.contains('editing')?'start':'center'});e.classList.add('flash');setTimeout(()=>e.classList.remove('flash'),1600)}},50);
}
/* IMP-358 (היזם 16/12/2026: "יש טקסט מתחת הרשימה הנפתחת"): רשימה נפתחת שנמצאת בתוך תיבה עם שכבה משלה (למשל ריבוע אנשי הקשר בחלון העריכה,
   z-index 1) לא יכלה לעלות מעל השדות שאחריה, ושמות השדות וסימני ⓘ נראו דרכה. עכשיו כל רשימה נפתחת צפה מעל כל החלון (position:fixed),
   צמודה לכפתור שלה, וזזה איתו בגלילה. בכרטיס ברשימה (.tarea) – כמו קודם (IMP-315) */
function floatPop(pop,anchor,{match=false}={}){
  const place=()=>{
    if(!pop.isConnected||!anchor.isConnected){removeEventListener('scroll',place,true);removeEventListener('resize',place);return}
    pop.classList.add('pop-float'); if(pop.classList.contains('addpop')) pop.classList.add('addpop-float');
    const r=anchor.getBoundingClientRect(); if(match) pop.style.width=Math.max(200,r.width)+'px';
    const w=pop.offsetWidth, h=pop.offsetHeight; let xr=innerWidth-8;
    const ff=pop.closest('.twin')&&document.getElementById('fix-float'); if(ff){const f=ff.getBoundingClientRect(); if(f.width) xr=Math.min(xr,f.left-4)} /* כמו IMP-340 */
    let x=r.right-w; x=Math.max(8,Math.min(x,xr-w));
    let y=r.bottom+4; if(y+h>innerHeight-8&&r.top-h-4>8) y=r.top-h-4;
    pop.style.left=x+'px'; pop.style.top=y+'px'};
  place(); addEventListener('scroll',place,true); addEventListener('resize',place);
  if(window.ResizeObserver) new ResizeObserver(()=>{if(pop.isConnected) place()}).observe(pop); /* IMP-358: הרשימה גדלה (למשל "שייך איש קשר קיים") – המיקום מחושב מחדש */
}
/* S-132: שורה קומפקטית לקשורות / אנשי קשר – תגיות צבעוניות וכפתור "＋ הוסף ▾" עם תפריט וחיפוש קטן */
let addPopClose=null;
document.addEventListener('pointerdown',e=>{if(fixKeep(e)) return; /* ג2 */ if(addPopClose&&!e.target.closest('.addmenu'))addPopClose()},true);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&addPopClose){e.stopPropagation();addPopClose()}},true);
function addMenu(btnClass,items){
  const wrap=el('span',{class:'addmenu'}); let pop=null; let abtn=null; /* S-197: aria-expanded לארבעת מצבי הצבע */
  const close=()=>{if(pop){pop.remove();pop=null} if(abtn)abtn.setAttribute('aria-expanded','false'); if(addPopClose===close) addPopClose=null};
  const open=(content)=>{close(); addPopClose&&addPopClose(); pop=el('div',{class:'addpop'},...content); wrap.append(pop); if(abtn)abtn.setAttribute('aria-expanded','true'); addPopClose=close; place()};
  /* IMP-315 (EDT-73 ועוד): בכרטיס ברשימה התוכן של הלשונית באזור בגובה קבוע (.tarea, גלילה) – הרשימה הנפתחת נחתכה ונראתה כריבוע ריק.
     עכשיו היא צפה מעל הכרטיס (position:fixed) מתחת לכפתור, ונסגרת בגלילה. היזם 10/12/2026: "לא מופיע כיתוב נפתח ריבוע חלק" */
  const place=()=>{ if(!pop) return; if(!wrap.closest('.tarea')){floatPop(pop,abtn||wrap);return} /* IMP-358 */ const r=(abtn||wrap).getBoundingClientRect(); pop.classList.add('addpop-float');
    const w=pop.offsetWidth, h=pop.offsetHeight; let x=r.right-w; let xr=innerWidth-8; /* IMP-340: בחלון המשימה (z-index 55) לשונית "מצב תיקון" בקצה הימני (z-index 60) הסתירה את הרשימה – מרחיקים ממנה */ const ff=pop.closest('.twin')&&document.getElementById('fix-float'); if(ff){const f=ff.getBoundingClientRect(); if(f.width) xr=Math.min(xr,f.left-4)} x=Math.max(8,Math.min(x,xr-w)); let y=r.bottom+4; if(y+h>innerHeight-8&&r.top-h-4>8) y=r.top-h-4;
    pop.style.left=x+'px'; pop.style.top=y+'px';
    const onScroll=e=>{if(pop&&!pop.contains(e.target)){close();removeEventListener('scroll',onScroll,true)}}; addEventListener('scroll',onScroll,true)};
  const menu=()=>open(items.map(it=>el('button',{type:'button',class:'addpop-item'+(it.cls?' '+it.cls:''),id:it.id||null,onclick:()=>{if(it.search){search(it.search)}else{close();it.run()}}},it.label)));
  const search=({id,placeholder,list,pick})=>{
    const inp=el('input',{id,placeholder,autocomplete:'off'}); const res=el('div',{class:'addpop-res'});
    /* ט4 (T146): מספר משימה מלא – המשימה עם המספר הזה בדיוק ראשונה, גם אם מספר אחר מזכיר אותו בנושא */
    const draw=()=>{const q=norm(inp.value), n=(q.match(/^#?(\d+)$/)||[])[1], ex=x=>!!n&&String(x.label||'').startsWith('#'+n+' ');
      const L=list().filter(x=>!q||norm(x.label).includes(q)).sort((a,b)=>ex(b)-ex(a)).slice(0,8);
      res.replaceChildren(...(L.length?L.map(x=>el('button',{type:'button',class:'addpop-item',disabled:x.done||null,onclick:()=>{close();pick(x.id)}},x.label,x.done?el('span',{class:'addpop-done'},' ✓ מקושר'):null)):[el('div',{class:'small-hint'},'לא נמצא')]))};
    inp.addEventListener('input',()=>{draw();if(!wrap.closest('.tarea'))place()}); /* IMP-358: הרשימה גדלה או קטנה – נשארת צמודה לכפתור */ inp.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();e.stopPropagation();
      /* ט5 (T149): ברשימת משימות, מספר מלא – Enter בוחר רק את המשימה עם המספר הזה. אם היא כבר מקושרת – הודעה, ולא מקשרים משימה אחרת */
      const n=(norm(inp.value).match(/^#?(\d+)$/)||[])[1], L=list();
      if(n&&L.some(x=>/^#\d+ /.test(String(x.label||'')))){const x=L.find(x=>String(x.label||'').startsWith('#'+n+' '));if(x&&x.done){toast('משימה #'+n+' כבר מקושרת.');return} if(x){close();pick(x.id)} else toast('לא נמצאה משימה #'+n+'.'); return}
      const b=res.querySelector('button:not([disabled])');b&&b.click()}});
    open([inp,res]); draw(); place(); setTimeout(()=>inp.focus({preventScroll:true}),0);
  };
  abtn=el('button',{type:'button',class:'addmenu-btn '+btnClass,'aria-haspopup':'true','aria-expanded':'false',onclick:()=>pop?close():menu()},'＋ הוסף ▾'); wrap.append(abtn);
  return wrap;
}
/* IMP-235 (TSK-44, TSK-45, BOX-46, BOX-47): בכרטיס ברשימה – ריבוע "קישורים" וריבוע "משימות קשורות", כמו ריבוע אנשי הקשר: הרשימה, ו"＋ הוסף ▾" (חדש / קיים). נשמר מיד */
const normUrl=u=>{u=String(u||'').trim(); return !u?'':(/^https?:\/\//i.test(u)?u:'https://'+u)};
function cardLinksBox(t){
  const wrap=el('div',{class:'lbox lkbox'}); const cur=()=>tasks.find(x=>x.id===t.id)||t; let form=false;
  const add=l=>{const ls=[...(cur().links||[])]; if(ls.some(x=>x.url===l.url)){toast('הקישור כבר נמצא במשימה');return} ls.push(l); save('tasks',t.id,{links:ls}); toast('הקישור נוסף למשימה #'+(t.num||''))};
  const draw=()=>{const ls=cur().links||[];
    const fm=form?(()=>{const ti=el('input',{id:'clk-title-'+t.id,placeholder:'שם, למשל: האתר של הבנק','aria-label':'שם הקישור'}), ur=growField({id:'clk-url-'+t.id,placeholder:'https://...',dir:'ltr','aria-label':'כתובת הקישור'},'',{nospace:true}); /* IMP-357 */
      const ok=()=>{const u=normUrl(ur.value); if(!u){ur.focus();return} form=false; add({title:ti.value.trim(),url:u})};
      for(const i of [ti,ur]) i.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();e.stopPropagation();ok()} if(e.key==='Escape'){e.stopPropagation();form=false;draw()}});
      setTimeout(()=>ti.focus(),0);
      return el('div',{class:'lrow lkadd'},ti,ur,el('button',{class:'btn small',type:'button',onclick:ok},'💾 שמור'),el('button',{class:'btn ghost small',type:'button',onclick:()=>{form=false;draw()}},'✕'))})():null;
    wrap.replaceChildren(
      el('div',{class:'lhead'},addMenu('lnk-add',[
        {label:'🔗 קישור חדש…',run:()=>{form=true;draw()}},
        {label:'📎 קישור קיים ממשימה אחרת…',search:{id:'clk-pick-'+t.id,placeholder:'חפש קישור לפי שם או משימה',
          list:()=>{const seen=new Set(), out=[]; for(const x of tasks) if(x.id!==t.id) for(const l of (x.links||[])) if(l.url&&!seen.has(l.url)){seen.add(l.url); out.push({id:l.url,label:(l.title||l.url)+' · #'+x.num,done:(cur().links||[]).some(y=>y.url===l.url),l})} return out},
          pick:url=>{for(const x of tasks) for(const l of (x.links||[])) if(l.url===url){add({title:l.title||'',url});return}}}}])),
      el('div',{class:'lbody'},...ls.map((l,i)=>el('div',{class:'lrow'},el('a',{class:'lnk',href:safeHref(l.url),target:'_blank',rel:'noopener'},'🔗 '+(l.title||l.url)),
          /* IMP-237 (TSK-46): מחיקת קישור – סמל פח בלבד; "בטל" בהודעה מחזיר */
          el('button',{class:'lx lkdel',type:'button','aria-label':'מחק את הקישור '+(l.title||l.url),title:'מחק קישור',onclick:()=>{const c=cur(); undoData={coll:'tasks',item:clone(c)}; const nl=(c.links||[]).filter(x=>x.url!==l.url); save('tasks',t.id,{links:nl.length?nl:null}); toast('הקישור "'+(l.title||l.url)+'" נמחק')}},'🗑️'))),
        fm, ls.length||form?null:el('div',{class:'lempty'},'אין קישורים')));
  };
  draw(); return wrap;
}
/* IMP-239 (TSK-48, BOX-48, TSK-49): קבצים מצורפים – נשמרים באחסון של הכלי (assets); במשימה נשמר רק המזהה (files: [{id,name,type,size,at}]) */
let assetsApi=null;
const FILE_TYPES={pdf:'application/pdf',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',gif:'image/gif',webp:'image/webp',mp4:'video/mp4',webm:'video/webm',txt:'text/plain',csv:'text/csv',md:'text/markdown',json:'application/json'};
const fileIco=ty=>/^image\//.test(ty)?'🖼️':/^video\//.test(ty)?'🎬':ty==='application/pdf'?'📄':'📃';
const fileSz=n=>n>=1048576?(n/1048576).toFixed(1)+'MB':Math.max(1,Math.round((n||0)/1024))+'KB';
/* IMP-245 (WIN-9, TSK-54): קובץ נפתח בחלון בתוך הכלי (הקישור הישיר לא נפתח מחוץ לכלי), ו"⬇️ הורד" שומר אותו אצל המשתמש */
const blobOf=async f=>{const r=await fetch('/_blob/'+f.id); if(!r.ok) throw new Error('http '+r.status); const b=await r.blob(); return b.type?b:new Blob([b],{type:f.type||''})};
async function fileDown(f){
  try{const b=await blobOf(f); const d=window.claude&&window.claude.use?await window.claude.use('downloads'):null;
    if(d){await d.save({filename:f.name,data:b}); toast('הקובץ "'+f.name+'" נשמר')}
    else {const u=URL.createObjectURL(b), a=el('a',{href:u,download:f.name}); document.body.append(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(u),60000)}}
  catch(e){const c=e&&e.code; toast(c==='declined'?'ההורדה בוטלה.':c==='rate_limited'?'חלון שמירה כבר פתוח. נסה שוב בעוד רגע.':c==='rejected_extension'?'סוג הקובץ הזה לא יורד מהכלי.':'ההורדה נכשלה. נסה שוב')}
}
const isPdf=f=>(f.type||'')==='application/pdf'||/\.pdf$/i.test(f.name||'');
async function fileView(f){
  /* IMP-247 (TSK-12): PDF לא מוצג בחלון אצל היזם – לחיצה עליו מורידה אותו (היזם 25/11: "כן, רק הורדה") */
  if(isPdf(f)){fileDown(f);return}
  let b; try{b=await blobOf(f)}catch(e){toast('לא הצלחתי לפתוח את הקובץ. נסה "הורד"');return}
  const u=URL.createObjectURL(b), ty=b.type||f.type||'';
  const body=/^image\//.test(ty)?el('img',{src:u,alt:f.name}):/^video\//.test(ty)?el('video',{src:u,controls:true}):ty==='application/pdf'?el('iframe',{src:u,title:f.name}):el('pre',{},await b.text());
  const close=()=>{ov.remove();URL.revokeObjectURL(u);document.removeEventListener('keydown',esc,true)}, esc=e=>{if(e.key==='Escape'){e.stopPropagation();close()}};
  const ov=el('div',{class:'fview',role:'dialog','aria-label':f.name},el('div',{class:'fvbox'},
    el('div',{class:'fvhead'},el('bdi',{class:'fvname'},fileIco(ty)+' '+f.name),el('button',{class:'btn small',type:'button',onclick:()=>fileDown(f)},icoDown(),' הורד')),
    el('div',{class:'fvbody'},body),
    el('p',{class:'small-hint'},'אם הקובץ לא מוצג כאן – "הורד" שומר אותו אצלך.'),
    xBtn('סגור',close)));
  ov.addEventListener('click',e=>{if(e.target===ov)close()}); document.addEventListener('keydown',esc,true); document.body.append(ov);
}
/* בקשה 26, סבב 2 של בודק השימושיות (#14 7961394303): קובץ שמשוחרר מחוץ לחלק הקבצים לא נפתח בדפדפן במקום הכלי.
   חלק הקבצים מטפל בגרירה שלו קודם (defaultPrevented), וכאן רק מה שנפל במקום אחר */
const dragHasFiles=e=>!!(e.dataTransfer&&[...(e.dataTransfer.types||[])].includes('Files'));
addEventListener('dragover',e=>{if(dragHasFiles(e)&&!e.defaultPrevented){e.preventDefault(); e.dataTransfer.dropEffect='none'}});
addEventListener('drop',e=>{if(dragHasFiles(e)&&!e.defaultPrevented){e.preventDefault(); toast('כדי להוסיף קובץ, שחרר אותו על חלק הקבצים במשימה.')}});
function cardFilesBox(t){
  const wrap=el('div',{class:'lbox fibox'}); const cur=()=>tasks.find(x=>x.id===t.id)||t;
  const addRec=f=>{const fs=[...(cur().files||[])]; if(fs.some(x=>x.id===f.id)){toast('הקובץ כבר נמצא במשימה');return false} fs.push(f); save('tasks',t.id,{files:fs}); return true};
  const inp=el('input',{type:'file',multiple:true,hidden:true,id:'cfi-in-'+t.id,accept:Object.keys(FILE_TYPES).map(e=>'.'+e).join(',')});
  /* 26 (T158, בקשת היזם 20/12): גם גרירה של קבצים על חלק הקבצים מוסיפה אותם – אותה דרך כמו בחירה מהמחשב */
  const addFiles=async L=>{
    if(!assetsApi){toast('שמירת קבצים לא זמינה בתצוגה הזו');return}
    /* ב3 (T133): כמה קבצים בבת אחת – מעלים את כולם, ורושמים במשימה פעם אחת בסוף. כך הכרטיס לא נבנה מחדש בין קובץ לקובץ */
    const got=[], skip=[]; /* skip: קבצים שלא נוספו, עם הסיבה – מופיעים בהודעה האחרונה, כי הודעה על קובץ אחד מוחלפת מיד בהודעה על הבא */
    for(const f of L){const ext=(f.name.split('.').pop()||'').toLowerCase(), ty=FILE_TYPES[ext];
      if(!ty){skip.push('"'+f.name+'" – סוג קובץ שלא נשמר בכלי (Word או Excel – לשמור קודם כ-PDF)');continue}
      if(f.size>20*1048576){skip.push('"'+f.name+'" – גדול מ-20MB');continue}
      toast(L.length>1?'מעלה את "'+f.name+'" ('+(L.indexOf(f)+1)+' מתוך '+L.length+')…':'מעלה את "'+f.name+'"…');
      try{const r=await assetsApi.upload(f,{type:ty}); got.push({id:r.id,name:f.name,type:r.contentType||ty,size:r.sizeBytes||f.size,at:new Date().toISOString()})}
      catch(e){const c=e&&e.code; skip.push('"'+f.name+'" – '+(c==='too_large'?'הקובץ גדול מדי':c==='unsupported_type'?'סוג קובץ שלא נשמר בכלי':c==='quota_or_state'?'אין מקום פנוי לקבצים בכלי':'ההעלאה נכשלה. נסה שוב'))}}
    const why=skip.length?(skip.length===1?' לא נוסף: ':' לא נוספו: ')+skip.join('; ')+'.':'';
    if(!got.length){if(skip.length) toast((L.length>1?'אף קובץ לא נוסף.':'הקובץ לא נוסף.')+why); return}
    const fs=[...(cur().files||[])], add=got.filter(f=>!fs.some(x=>x.id===f.id));
    if(!add.length){toast('הקובץ כבר נמצא במשימה');return}
    save('tasks',t.id,{files:fs.concat(add)});
    toast((add.length===1?'הקובץ "'+add[0].name+'" נוסף למשימה #'+(t.num||''):(skip.length?add.length+' מתוך '+L.length:add.length)+' קבצים נוספו למשימה #'+(t.num||''))+'.'+why)};
  inp.addEventListener('change',()=>{const L=[...inp.files]; inp.value=''; addFiles(L)});
  const hasFiles=e=>!!(e.dataTransfer&&[...(e.dataTransfer.types||[])].includes('Files'));
  wrap.addEventListener('dragover',e=>{if(!hasFiles(e)) return; e.preventDefault(); e.dataTransfer.dropEffect='copy'; wrap.classList.add('fdrop')});
  wrap.addEventListener('dragleave',e=>{if(!wrap.contains(e.relatedTarget)) wrap.classList.remove('fdrop')});
  wrap.addEventListener('drop',e=>{if(!hasFiles(e)) return; e.preventDefault(); wrap.classList.remove('fdrop'); const L=[...e.dataTransfer.files]; if(L.length) addFiles(L)});
  const fs=cur().files||[];
  wrap.append(inp,
    el('div',{class:'lhead'},addMenu('fil-add',[
      {label:'📎 קובץ חדש… (מהמחשב / מהטלפון)',run:()=>{if(!assetsApi){toast('שמירת קבצים לא זמינה בתצוגה הזו');return} inp.click()}},
      {label:'📂 קובץ קיים ממשימה אחרת…',search:{id:'cfi-pick-'+t.id,placeholder:'חפש קובץ לפי שם או משימה',
        list:()=>{const seen=new Set(), out=[]; for(const x of tasks) if(x.id!==t.id) for(const f of (x.files||[])) if(f.id&&!seen.has(f.id)){seen.add(f.id); out.push({id:f.id,label:f.name+' · #'+x.num,done:(cur().files||[]).some(y=>y.id===f.id)})} return out},
        pick:id=>{for(const x of tasks) for(const f of (x.files||[])) if(f.id===id){if(addRec({...f,at:new Date().toISOString()})) toast('הקובץ "'+f.name+'" נוסף למשימה #'+(t.num||'')); return}}}}])),
    el('div',{class:'lbody'},...fs.map(f=>el('div',{class:'lrow'},
        el('a',{class:'lnk',href:'/_blob/'+f.id,target:'_blank',rel:'noopener',title:isPdf(f)?'הורדת הקובץ':'פתיחת הקובץ',onclick:e=>{e.preventDefault();fileView(f)}},fileIco(f.type)+' ',el('bdi',{},f.name),' ',el('span',{class:'fsz'},'· '+fileSz(f.size))),
        /* IMP-245 (TSK-54): הורדת הקובץ */
        el('button',{class:'lx fdown',type:'button','aria-label':'הורד את הקובץ '+f.name,title:'הורד את הקובץ',onclick:()=>fileDown(f)},icoDown()),
        /* ח5: תמונה שגדולה מדי לגיבוי (big) – עותק מוקטן לדרייב */
        (fbRec[f.id]&&fbRec[f.id].st==='big'&&/^image\//.test(f.type||'')&&window.shrinkToDrive)?el('button',{class:'lx fshrink',type:'button','aria-label':'הקטן את '+f.name+' ושלח לדרייב',title:'הקובץ גדול מדי לגיבוי. לחיצה מקטינה עותק ושולחת אותו לדרייב',onclick:e=>{const b=e.currentTarget; b.disabled=true; const back=()=>{if(b.isConnected) b.disabled=false}; Promise.resolve(window.shrinkToDrive(f,cur().num)).then(ok=>{if(!ok) back()},back)}},'🗜 לא בגיבוי – הקטן ושלח'):null, /* בדיקת השימושיות (#14 7960290542): מילים ולא רק סמל, כי בטלפון אין ריחוף; אחרי כישלון הכפתור חוזר */
        /* TSK-49: הוצאת קובץ מהמשימה – סמל פח בלבד; "בטל" מחזיר. הקובץ עצמו נשאר באחסון (אולי הוא מצורף גם למשימה אחרת) */
        el('button',{class:'lx lkdel',type:'button','aria-label':'הוצא את הקובץ '+f.name+' מהמשימה',title:'הוצא את הקובץ מהמשימה',onclick:()=>{const c=cur(); undoData={coll:'tasks',item:clone(c)}; const nf=(c.files||[]).filter(x=>x.id!==f.id); save('tasks',t.id,{files:nf.length?nf:null}); toast('הקובץ "'+f.name+'" הוצא מהמשימה')}},'🗑️'))),
      fs.length?null:el('div',{class:'lempty'},assetsApi?'אין קבצים':'אין קבצים. שמירת קבצים זמינה רק בכלי עצמו')));
  return wrap;
}
function cardRelBox(t){
  const wrap=el('div',{class:'lbox rbox crbox'}); const cur=()=>tasks.find(x=>x.id===t.id)||t;
  const R=relatedOf(cur());
  wrap.append(
    el('div',{class:'lhead'},addMenu('rel-add',[
      {label:'🔗 קשר למשימה קיימת…',search:{id:'crl-pick-'+t.id,placeholder:'חפש משימה לפי שם או מספר',
        list:()=>tasks.filter(x=>x.id!==t.id&&x.status!=='done').sort((a,b)=>(a.num||0)-(b.num||0)).map(x=>({id:x.id,label:'#'+x.num+' '+x.text,done:R.some(y=>y.id===x.id)})),
        pick:id=>{const c=cur(), x=tasks.find(y=>y.id===id); save('tasks',t.id,{related:[...new Set([...(c.related||[]),id])],notes:logLine(c.notes||'','קושרה למשימה #'+(x&&x.num)+' '+(x&&x.text))}); toast('משימה #'+(x&&x.num)+' קושרה')}}},
      {label:'➕ משימה קשורה חדשה',run:()=>{openId=t.id; render(); setTimeout(()=>{const e=document.getElementById('task-'+t.id); const m=e&&e.querySelector('.rel-add'); m&&m.click(); setTimeout(()=>{const n=document.getElementById('newrel-open'); n&&n.click(); const x=document.getElementById('newrel-text'); if(x){x.scrollIntoView({block:'center'}); x.focus({preventScroll:true})}},60)},80)}}])),
    el('div',{class:'lbody'},...R.map(x=>{const a=x.status!=='done'?activeStage(x):null;
      return el('div',{class:'lrow'},el('span',{class:'lnum'},'#'+x.num),el('button',{class:'rel-go',type:'button',title:'מעבר למשימה',onclick:()=>openTask(x)},x.text+(x.status==='done'?' · בוצעה':(a?' · עכשיו: '+a.text:''))),
        /* IMP-238 (TSK-47): ניתוק משימה קשורה – סמל פח בלבד, כמו בקישורים; המשימה עצמה לא נמחקת; "בטל" בהודעה מחזיר (שני הצדדים) */
        el('button',{class:'lx lkdel',type:'button','aria-label':'נתק את המשימה הקשורה #'+x.num,title:'נתק את הקשר (המשימה לא נמחקת)',onclick:()=>{const c=cur(), o=tasks.find(y=>y.id===x.id)||x;
          const fw=(c.related||[]).includes(x.id), bk=(o.related||[]).includes(t.id);
          undoData={coll:'tasks',item:clone(c),extra:bk?[{coll:'tasks',item:clone(o)}]:[]};
          const nr=(c.related||[]).filter(y=>y!==x.id);
          save('tasks',t.id,{related:nr.length?nr:null,notes:logLine(c.notes||'','נותק הקשר למשימה #'+x.num+' '+x.text)});
          if(bk){const ob=(o.related||[]).filter(y=>y!==t.id); save('tasks',x.id,{related:ob.length?ob:null})}
          toast('הקשר למשימה #'+x.num+' נותק')}},'🗑️'))}),
      R.length?null:el('div',{class:'lempty'},'אין משימות קשורות')));
  return wrap;
}
function relatedEditor(t,go,onNew){
  /* S-133: ריבוע "משימות קשורות" (BOX-21) – גוון כחול וקו עליון, סמל גדול, שורה לכל משימה */
  const ids=[...(t.related||[])]; const wrap=el('div',{class:'lbox rbox'});
  const draw=()=>{
    const linked=ids.map(id=>tasks.find(x=>x.id===id)).filter(Boolean);
    const back=tasks.filter(x=>x.id!==t.id&&(x.related||[]).includes(t.id)&&!ids.includes(x.id));
    const row=(x,rm,isBack)=>el('div',{class:'lrow'+(isBack?' back':'')},el('span',{class:'lnum'},'#'+x.num),
      go?el('button',{class:'rel-go',type:'button',title:'שמור ועבור למשימה הזו',onclick:()=>go(x.id)},x.text):el('span',{class:'lname'},x.text),
      isBack?el('span',{class:'lsub'},'↩ מקשרת לכאן'):null,
      rm?el('button',{class:'lx',type:'button','aria-label':'הסר קשר',title:'נתק את הקשר (המשימה לא נמחקת)',onclick:rm},'➖'):null);
    const n=linked.length+back.length;
    wrap.replaceChildren(
      el('div',{class:'lhead'},el('span',{class:'lttl'},el('span',{class:'lbig'},'🔗'),' משימות קשורות · '+n),
        addMenu('rel-add',[
          {label:'🔗 קשר למשימה קיימת…',search:{id:'rel-pick',placeholder:'חפש משימה לפי שם או מספר',
            list:()=>tasks.filter(x=>x.id!==t.id&&x.status!=='done').sort((a,b)=>(a.num||0)-(b.num||0)).map(x=>({id:x.id,label:'#'+x.num+' '+x.text,done:ids.includes(x.id)})),
            pick:id=>{ids.push(id);draw()}}},
          {label:'➕ משימה קשורה חדשה',id:'newrel-open',run:()=>onNew&&onNew()}])),
      el('div',{class:'lbody'},
        ...linked.map(x=>row(x,()=>{ids.splice(ids.indexOf(x.id),1);draw()})),
        ...back.map(x=>row(x,null,true)),
        n?null:el('div',{class:'lempty'},'אין משימות קשורות'),
        n&&go?el('div',{class:'lsub'},'לחיצה על שם – שמירה ומעבר למשימה'):null));
  };
  draw(); wrap.getIds=()=>ids.length?ids:null; return wrap;
}
function trashBtn(t){
  const b=el('button',{class:'trash',type:'button','aria-label':'מחק את משימה #'+(t.num||''),onclick:()=>remove('tasks',t.id,'משימה #'+(t.num||'')+' נמחקה')});
  b.innerHTML='<span aria-hidden="true">🗑️</span>מחק';
  return b;
}
function linkify(s){
  const out=[]; const re=/(https?:\/\/[^\s<>"]+|www\.[^\s<>"]+)/g; let i=0,m;
  while((m=re.exec(s))){
    if(m.index>i) out.push(s.slice(i,m.index));
    let u=m[0].replace(/[.,;:!?)\]]+$/,''); const href=u.startsWith('www.')?'https://'+u:u;
    out.push(el('a',{class:'nlink',href,target:'_blank',rel:'noopener',dir:'ltr'},u));
    i=m.index+u.length; re.lastIndex=i;
  }
  if(i<s.length) out.push(s.slice(i));
  return out;
}
const histOpen=new Set();
/* S-124: פיצול הפירוט – שורות בלי תאריך בראש הפירוט (ישן) + עדכונים לפי תאריך */
const NOTE_DATE=/^\s*\d{1,2}[./]\d{1,2}[./]\d{2,4}\b/;
function splitNotes(notes){const base=[],ents=[];for(const l of String(notes||'').split('\n')){if(!l.trim())continue;if(NOTE_DATE.test(l))ents.push([l]);else if(ents.length)ents[ents.length-1].push(l);else base.push(l)}return {base,ents:ents.map(e=>e.join('\n'))}}
let notesAll=new Set();
function notesView(t){
  const {base,ents}=splitNotes(t.notes); const det=[t.details||'',base.join('\n')].filter(x=>x.trim()).join('\n');
  if(!det&&!ents.length) return null;
  const all=notesAll.has(t.id); const rev=sortEntsDesc(ents);
  /* S-126: לחיצה על התיבה פותחת את חלון העריכה, והסמן בשדה המתאים (לא על קישור או כפתור) */
  const toEdit=fid=>e=>{if(e.target.closest('a,button'))return; openId=t.id; render(); setTimeout(()=>{const f=document.getElementById(fid); if(f){f.focus({preventScroll:true}); f.scrollIntoView({block:'center'})}},60)};
  return el('div',{class:'notesview'},
    det?el('div',{class:'details editable',title:'לחץ לעריכה',onclick:toEdit('edit-details')},el('div',{class:'nvh'},'פרטים קבועים'),el('div',{},linkify(det))):null,
    rev.length?el('div',{class:'notes editable',title:'לחץ לעריכה',onclick:toEdit('edit-notes')},el('div',{class:'nvh'},all?'עדכונים – מהחדש לישן':'העדכון האחרון'),
      ...(all?rev:rev.slice(0,1)).map((x,i)=>el('div',{class:'nent'+(i===0?' nlast':'')},linkify(x)))):null,
    rev.length>1?el('button',{class:'btn ghost small notes-all',type:'button','aria-expanded':String(all),onclick:()=>{all?notesAll.delete(t.id):notesAll.add(t.id);render()}},
      all?'▴ הצג רק את העדכון האחרון':'▸ הצג את כל העדכונים ('+rev.length+')'):null);
}
function historyToggle(t){
  const S=t.stages||[]; const doneN=S.filter(s=>s.done_at).length;
  const lines=(t.notes||'').split('\n').filter(x=>x.trim()).length+(t.details||'').split('\n').filter(x=>x.trim()).length;
  const hasActive=t.status!=='done'&&activeIdx(t)>=0;
  const parts=[]; if(doneN) parts.push(doneN===1?'שלב שהסתיים':doneN+' שלבים שהסתיימו'); if(lines) parts.push(lines===1?'שורת פירוט':lines+' שורות פירוט');
  if(!parts.length&&!(S.length&&!hasActive)) return null;
  const op=histOpen.has(t.id);
  const label=S.length?'היסטוריה':'פירוט';
  return el('button',{class:'histbtn',type:'button','aria-expanded':String(op),onclick:()=>{op?histOpen.delete(t.id):histOpen.add(t.id);render()}},
    (op?'▾ ':'▸ ')+label+(parts.length?' ('+parts.join(' + ')+')':'')); /* IMP-225: אותו טקסט פתוח וסגור – רק החץ משתנה, והכפתור לא מתקצר */
}
const NARROW=matchMedia('(max-width:600px)');
/* IMP-320 (שלב 2): לשונית פתוחה אחת לכל משימה – מפה אחת (מזהה משימה → לשונית), במקום חמש רשימות שנסגרו ידנית (IMP-236). */
const cardTab=new Map();
const closeCardTabs=id=>cardTab.delete(id);
const tabSet=cls=>({has:id=>cardTab.get(id)===cls, add:id=>cardTab.set(id,cls), delete:id=>{if(cardTab.get(id)===cls) cardTab.delete(id)}});
const actsOpen=tabSet('fa'), ctOpen=tabSet('fc'), lnkOpen=tabSet('fl') /* IMP-235 */, relOpen=tabSet('fr'), filOpen=tabSet('ff') /* IMP-239 */;
function rowLiveBox(t){ /* S-167: ריבוע אנשי הקשר בשורה זהה לזה שבחלון העריכה (הוסף, ✏️, ➖), שמירה מיידית; "תיעוד שיחה" מתחת */
  /* S-169: "תיעוד שיחה" הוסר מהריבוע, לבקשת היזם ("אין צורך בתיעוד שיחה") */
  return contactsEditor(t,{live:true});
}
/* IMP-305 (בדיקה ד): הוסרה הפונקציה rowContactsBox – לא היה בה שימוש */
