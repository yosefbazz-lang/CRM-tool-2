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
const APP_VERSION=286;
/* S-172: יומן השיפורים מתוך הקוד, מהחדש לישן; "העתק קוד" (I-040D.6, I-040A.9) */
(function(){
 const src=document.getElementById('implog-src'), win=document.getElementById('logwin'), list=document.getElementById('loglist'), q=document.getElementById('logq'), cnt=document.getElementById('logcount');
 let rows=null;
 function parse(){
  const out=[]; let sec='';
  for(const ln of (src?src.textContent:'').split('\n')){
   if(/^## א\./.test(ln)) sec='כלי'; else if(/^## ב\./.test(ln)) sec='תהליך'; else if(/^## /.test(ln)) sec='';
   const m=sec&&ln.match(/^\| *(IMP-(\d+))[^|]*\|/); if(!m) continue;
   const c=ln.split('|').slice(1,-1).map(x=>x.trim());
   out.push({id:m[1],n:+m[2],kind:sec,date:c[1]||'',what:c[2]||'',why:c[3]||'',where:c[4]||'',st:sec==='כלי'?(c[6]||''):(c[6]||''),comp:sec==='כלי'?(c[7]||''):''});
  }
  return out.sort((a,b)=>b.n-a.n);
 }
 function draw(){
  rows=rows||parse(); const t=(q.value||'').trim().toLowerCase();
  const f=t?rows.filter(r=>(r.id+' '+r.what+' '+r.why+' '+r.where+' '+r.comp).toLowerCase().includes(t)):rows;
  cnt.textContent=(t?'נמצאו '+f.length+' מתוך ':'')+rows.length+' שיפורים, מהחדש לישן';
  list.replaceChildren(...f.slice(0,t?400:60).map(r=>el('div',{class:'logitem'},
   el('div',{class:'lh'},el('span',{class:'lid'},r.id),el('span',{},r.date),el('span',{class:'lkind'},r.kind),r.st?el('span',{class:'lst'},r.st):''),
   el('div',{class:'lw'},r.what),
   el('details',{},el('summary',{},'למה ואיפה'),el('div',{},r.why),el('div',{},'איפה: '+r.where)),
   r.comp?el('div',{class:'lc'},r.comp):'')));
  if(!t&&rows.length>60) list.append(el('div',{class:'small-hint'},'מוצגים 60 האחרונים. לשיפור ישן יותר – חיפוש.'));
 }

 /* S-172: בעותק שמועתק בלבד – שמות של אנשים מרשימת אנשי הקשר מוחלפים ב-[שם] בתוך היומן. היומן בכלי לא משתנה */
 function anonLog(code){
  const he=/[\u0590-\u05FF]/, STOP=new Set(['עו"ד','עו״ד','עוד','שירות','לקוחות','כרטיסי','אשראי','לישראל','ביטחון','בירורי','חו"ל']);
  /* IMP-213: גם שמות באנגלית (3 אותיות ומעלה), בלי הבדל בין אותיות גדולות לקטנות */
  const en=/^[A-Za-z][A-Za-z'.]*$/, STOP_EN=new Set(['the','and','for','ltd','inc','service','support','customer','bank','office','info','mail','www','com']);
  const words=n=>(n||'').split(/[\s\-–,()\/]+/).map(w=>w.replace(/^["'׳״]+|["'׳״.]+$/g,'')).filter(w=>(w.length>=2&&he.test(w)&&!STOP.has(w))||(w.length>=3&&en.test(w)&&!STOP_EN.has(w.toLowerCase())));
  const person=c=>c.kind==='client'||!!c.role||(!!c.company&&!(c.name||'').includes(c.company));
  const org=new Set(); (contacts||[]).filter(c=>!person(c)).forEach(c=>words(c.name).forEach(w=>org.add(w)));
  const toks=new Set(); (contacts||[]).filter(person).forEach(c=>words(c.name).forEach(w=>{if(!org.has(w)) toks.add(w)}));
  const a=code.indexOf('id="implog-src">'), b=code.indexOf('</'+'script>',a); if(a<0||b<0||!toks.size) return {code,n:0};
  let mid=code.slice(a,b), n=0;
  for(const t of [...toks].sort((x,y)=>y.length-x.length)){
   const esc=t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
   const re=he.test(t)?new RegExp('(^|[^\u0590-\u05FF])([ובלכמשה]{0,2})'+esc+'(?![\u0590-\u05FF])','g'):new RegExp('(^|[^A-Za-z])()'+esc+'(?![A-Za-z])','gi'); /* IMP-213 */
   mid=mid.replace(re,(m,p1,p2)=>{n++;return p1+p2+'[שם]'});
  }
  return {code:code.slice(0,a)+mid+code.slice(b),n};
 }
 function open(){win.hidden=false;draw();q.focus()}
 function close(){win.hidden=true;document.getElementById('more-btn').focus()}
 /* S-187: תפריט "⚙️ עוד" – נפתח בלחיצה, נסגר בלחיצה נוספת, בלחיצה מחוץ לו, ב-Esc או אחרי בחירה */
 const mb=document.getElementById('more-btn'), mp=document.getElementById('more-pop');
 const setMore=on=>{mp.hidden=!on; mb.setAttribute('aria-expanded',String(on)); mb.querySelector('.fcaret').textContent=on?'▴':'▾'};
 mb.addEventListener('click',e=>{if(document.body.classList.contains('fixmode')) return; e.stopPropagation(); setMore(mp.hidden)});
 mp.addEventListener('click',e=>{if(document.body.classList.contains('fixmode')) return; if(e.target.closest('button')) setMore(false)});
 document.addEventListener('click',e=>{if(!mp.hidden&&!e.target.closest('.moremenu')) setMore(false)});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!mp.hidden){setMore(false);mb.focus()}});
 document.getElementById('log-btn').addEventListener('click',open);
 document.getElementById('logwin-x').addEventListener('click',close);
 win.addEventListener('click',e=>{if(e.target===win)close()});
 q.addEventListener('input',draw);
 const cw=document.getElementById('codewin'), cb=document.getElementById('codebox');
 document.getElementById('codewin-x').addEventListener('click',()=>{cw.hidden=true});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(!win.hidden)close(); if(!cw.hidden)cw.hidden=true}});
 /* S-186: אותו קוד בדיוק משמש להעתקה ולהורדה – בלי משימות, והשמות ביומן מוחלפים */
 /* IMP-213 (HDR-45, HDR-49): לא מעתיקים ולא מורידים לפני שאנשי הקשר נטענו – אחרת השמות לא מוסתרים (ביקורת GPT 2.3) */
 const NOT_READY='אנשי הקשר עוד נטענים, ולכן עוד אי אפשר להסתיר את השמות בקוד. נסה שוב בעוד רגע.';
 const notReady=()=>!!db&&!loaded;
 async function getCode(){
  let code=null;
  try{const r=await fetch(location.href,{cache:'no-store'}); if(r.ok){const t=await r.text(); if(t.includes('implog-src')) code=t}}catch(_){}
  if(!code){let tail='';for(const e of document.querySelectorAll('#src0-s ~ script')) tail+=e.outerHTML+'\n'; code=SRC0.replace(/<\/body><\/html>\s*$/,tail+'\n</body></html>')}
  return anonLog(code);
 }
 document.getElementById('copy-code').addEventListener('click',async()=>{
  if(notReady()){toast(NOT_READY);return} /* IMP-213 */
  const an=await getCode(); const code=an.code;
  try{await navigator.clipboard.writeText(code); toast('הקוד הועתק ('+Math.round(code.length/1000)+' אלף תווים)'+(an.n?', בלי שמות אנשי הקשר ('+an.n+' הוחלפו ב-[שם]).':(db?'.':'. שים לב: בתצוגה הזו אין רשימת אנשי קשר, ולכן שמות לא הוסתרו.')))} /* IMP-213 */
  catch(_){cb.value=code; cw.hidden=false; cb.focus(); cb.select()}
 });
 /* S-186: "⬇️ הורד קוד" (HDR-49) – שומר קובץ "CRM+004 קוד הכלי (vN, תאריך).html". אם אין יכולת הורדה בתצוגה הזו – הכפתור מוסתר */
 const dlb=document.getElementById('dl-code');
 (async()=>{let d=null; try{d=await window.claude?.use?.('downloads')}catch(_){}
  if(!d) return; dlb.hidden=false;
  dlb.addEventListener('click',async()=>{
   if(dlb.disabled) return; if(notReady()){toast(NOT_READY);return} /* IMP-213 */ dlb.disabled=true;
   try{
    const an=await getCode(), t=new Date(), p=x=>String(x).padStart(2,'0');
    const filename='CRM+004 קוד הכלי (v'+APP_VERSION+', '+p(t.getDate())+'-'+p(t.getMonth()+1)+'-'+t.getFullYear()+').html';
    await d.save({filename,data:an.code});
    toast('הקובץ נשמר: '+filename+(an.n?' (בלי שמות אנשי הקשר, '+an.n+' הוחלפו ב-[שם]).':''));
   }catch(e){const c=e&&e.code;
    if(c==='declined') toast('ההורדה בוטלה.');
    else if(c==='rate_limited') toast('חלון שמירה כבר פתוח. נסה שוב בעוד רגע.');
    else if(c==='unavailable'||c==='not_granted'||c==='capability_disabled'||c==='capability_removed'){dlb.hidden=true; toast('הורדה לא זמינה כאן. אפשר להשתמש ב"📋 העתק קוד".')}
    else toast('ההורדה לא הצליחה. אפשר להשתמש ב"📋 העתק קוד".');}
   finally{dlb.disabled=false}
  });
 })();
 /* IMP-279 (BOX-55): תאריך הגיבוי האחרון – נקרא מ-meta/backup ונכתב אחרי גיבוי שהצליח */
 /* IMP-342 (ביקורת GPT-004, ממצא 3): הורדה ידנית נרשמת כ-via:'download' ולא נחשבת גיבוי לדרייב. בשדה drive נשמר הגיבוי האחרון לדרייב
    (של הכלי או של הגיבוי הלילי), כך שהורדה ידנית לא עוצרת את הגיבוי האוטומטי של אותו יום */
 function markBackup(via){ const now=new Date().toISOString(); lastBackup=now; bkKnown=true; if(via==='drive'){lastDrive=now; bkAutoErr=null}
  if(db) Store.set('meta','backup',{last:now,via:via||'download',drive:lastDrive||null}).catch(()=>{}); if(!busy()) render() }
 /* IMP-299 (HDR-64): גיבוי יומי אוטומטי לדרייב – בפתיחה הראשונה בכל יום, אם עוד לא נשמר גיבוי היום. הכלי שולח את הקובץ ישר
    לתיקייה "CRM גיבויים" בדרייב של היזם (create_file, בלי משימה מתוזמנת ובלי Claude). קורא בלבד מהנתונים. כשל – רק הודעה בפס */
 const BK_FOLDER='1UpXhL4i94JdqynzxEN5D38GhAvtezXEx';
 /* IMP-342: נבדק כל 10 דקות כל עוד הלשונית פתוחה – כך הגיבוי רץ גם אחרי חצות; אחרי כשל, ניסיון חוזר אחרי שעה */
 let bkAutoAt=0;
 async function autoBackup(){
  if(lastDrive&&ymd(new Date(lastDrive))===today()) return;
  if(Date.now()-bkAutoAt<36e5) return; bkAutoAt=Date.now();
  let m=null; try{m=await window.claude?.use?.('mcp')}catch(_){} if(!m) return;
  const bk=backupData();
  try{await m.callTool('Google Drive','create_file',{title:bk.filename.replace(/\.json$/,' אוטומטי.json'),textContent:bk.data,contentMimeType:'application/json',disableConversionToGoogleType:true,parentId:BK_FOLDER},{cache:false}); markBackup('drive')}
  catch(e){bkAutoErr=(e&&e.code)||'error'; if(!busy()) render(); return}
  fileBackup(m);
 }
 /* IMP-327 ("מאשר" 13/12, המלצה 2 בבדיקת הנהלים): גיבוי תוכן הקבצים המצורפים – אחרי הגיבוי היומי, כל קובץ שמצורף למשימה
    ועוד לא הועתק נשמר בדרייב בתיקייה "CRM גיבויים / קבצים מצורפים", בשם "#מספר המשימה – שם הקובץ". קורא בלבד: לא משנה משימות ולא קבצים.
    IMP-329 (ביקורת GPT-003, ממצאים 4–5): ב-meta/filebackup נשמר לכל קובץ מצב – ok (הועתק, עם מזהה העותק בדרייב), fail (נכשל, עם הסיבה),
    missing (הקובץ לא נמצא באחסון) – וגם הגודל, המשימה והתאריך. הרשומה נכתבת אחרי כל קובץ, כך שקובץ שהועתק לא יועתק שוב גם אם משהו נכשל אחריו.
    נעילה קצרה (כמו מספרי המשימות) – שתי לשוניות לא מעתיקות במקביל. fail / missing – ינוסו שוב בגיבוי הבא. */
 const FILES_FOLDER='1XUxcdVAuQi2jxStgcZ6Mx231ArOkVKKC';
 const FB_MAX=3*1024*1024; /* IMP-341: 3 מגה (בבסיס 64 – כ-4 מגה) */
 const FB_HOLDER='fb-'+Math.random().toString(36).slice(2,10);
 const driveIdOf=r=>{try{if(r&&r.id) return r.id; const s=r&&r.structuredContent; if(s&&s.id) return s.id;
   const tx=r&&r.content&&r.content[0]&&r.content[0].text; if(tx){const j=JSON.parse(tx); if(j&&j.id) return j.id}}catch(_){} return null};
 async function fileBackup(m){
  const ref=Store.doc('meta','filebackup');
  if(typeof ref.acquire==='function'){try{const r=await ref.acquire({holder:FB_HOLDER,ttlMs:120000}); if(!(r&&r.acquired)) return}catch(_){return}}
  let rec={}; try{const d=Store.data(await ref.get()); rec=(d&&d.files)||{}; for(const k in (d&&d.done)||{}) if(!rec[k]) rec[k]={st:'ok'}}catch(_){return}
  const todo=[], seen=new Set();
  for(const t of tasks) for(const f of (t.files||[])) if(f&&f.id&&!seen.has(f.id)&&!(rec[f.id]&&rec[f.id].st==='ok')){seen.add(f.id); todo.push({f,num:t.num})}
  for(const {f,num} of todo){
   const base={num:num||null,name:f.name||null,size:f.size||null,at:new Date().toISOString()};
   /* IMP-341: קובץ מעל FB_MAX – לא מנסים להעלות (החיבור לדרייב דחה קבצים של 4–6 מגה, 14/12); נרשם big, ובשורת הגיבוי כתוב כמה כאלה */
   if(f.size>FB_MAX){rec[f.id]={...base,st:'big'}; try{await Store.set('meta','filebackup',{files:rec,last:new Date().toISOString()})}catch(_){} continue}
   let b=null; try{b=await blobOf(f)}catch(e){rec[f.id]={...base,st:'missing',err:String((e&&e.message)||e).slice(0,120)}}
   if(b&&b.size>FB_MAX){rec[f.id]={...base,size:b.size,st:'big'}; b=null}
   if(b) try{const b64=await new Promise((ok,no)=>{const r=new FileReader(); r.onload=()=>ok(String(r.result).split(',')[1]||''); r.onerror=no; r.readAsDataURL(b)});
    const res=await m.callTool('Google Drive','create_file',{title:'#'+(num||'')+' – '+(f.name||f.id),base64Content:b64,contentMimeType:f.type||b.type||'application/octet-stream',disableConversionToGoogleType:true,parentId:FILES_FOLDER},{cache:false});
    rec[f.id]={...base,size:b.size,st:'ok',drive:driveIdOf(res)}}
   catch(e){rec[f.id]={...base,size:b.size,st:'fail',err:String((e&&(e.code||e.message))||e).slice(0,120)}}
   try{await Store.set('meta','filebackup',{files:rec,last:new Date().toISOString()})}catch(_){}
  }
  fbRec=rec; if(!busy()) render();
 }
 (function bkTick(){ if(db&&loaded&&bkKnown){autoBackup(); setTimeout(bkTick,6e5)} else setTimeout(bkTick,1000) })();
 (async()=>{ let d=null; try{d=await window.claude?.use?.('db')}catch(_){} if(!d) return;
  Store.watch('meta',snap=>{const x=snap.docs.find(v=>v.id==='backup'), v=(x&&x.data())||{}; lastBackup=v.last||lastBackup||null;
   lastDrive=[v.drive,(v.via==='drive'||v.via==='routine')?v.last:null,lastDrive].filter(Boolean).sort().pop()||null; /* IMP-342 */
   bkKnown=true; const fb=snap.docs.find(v=>v.id==='filebackup'); if(fb) fbRec=((fb.data()||{}).files)||fbRec; /* IMP-341 */ if(!busy()) render()},()=>{},d) })();
 /* IMP-275 (HDR-57): "💾 גיבוי נתונים" – מוריד קובץ עם כל המשימות ואנשי הקשר (backupData, קורא בלבד) */
 const bkb=document.getElementById('backup-btn');
 bkb.addEventListener('click',async()=>{
  if(bkb.disabled) return; if(db&&!loaded){toast('הנתונים עוד נטענים. נסה שוב בעוד רגע.');return}
  bkb.disabled=true;
  try{
   const bk=backupData(), msg='הגיבוי נשמר: '+bk.filename+' ('+bk.n.tasks+' משימות, '+bk.n.contacts+' אנשי קשר).';
   let d=null; try{d=await window.claude?.use?.('downloads')}catch(_){}
   if(d){await d.save({filename:bk.filename,data:bk.data}); toast(msg)}
   else {const u=URL.createObjectURL(new Blob([bk.data],{type:'application/json'})), a=el('a',{href:u,download:bk.filename}); document.body.append(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(u),60000); toast(msg)}
   markBackup(); /* IMP-279 */
  }catch(e){const c=e&&e.code;
   if(c==='declined') toast('הגיבוי בוטל.');
   else if(c==='rate_limited') toast('חלון שמירה כבר פתוח. נסה שוב בעוד רגע.');
   else toast('הגיבוי לא נשמר. נסה שוב.');}
  finally{bkb.disabled=false}
 });
 /* IMP-298 (HDR-60, WIN-14): "♻️ שחזור מגיבוי" – בוחרים קובץ גיבוי, רואים מה חסר, ומוסיפים רק את החסרים (restorePlan, restoreRun)
    IMP-346 (שלב 5): ליד כל מה שיתווסף – סימון (מסומן מראש); ליד משימה שקיימת ושונה מהגיבוי – סימון "להחזיר למצב שבגיבוי" (לא מסומן);
    רשומות לא תקינות – ברשימה נפרדת; קובץ חלקי – אזהרה. הכפתור סופר רק את מה שמסומן */
 const rb=document.getElementById('restore-btn'), ri=document.getElementById('restore-in'), rw=document.getElementById('restwin'), rbody=document.getElementById('restbody'), rgo=document.getElementById('rest-go'), rno=document.getElementById('rest-no');
 let rplan=null;
 const rclose=()=>{rw.hidden=true; rplan=null; ri.value=''};
 const fmtD=v=>{const d=new Date(v); return isNaN(d)?'':d.getDate()+'.'+(d.getMonth()+1)+'.'+d.getFullYear()};
 const tname=t=>'#'+(t.num||'?')+' '+(t.text||''), cname=c=>c.name||[c.first_name,c.last_name].filter(Boolean).join(' ')||'(בלי שם)';
 const rlist=(title,arr,f,open,pre)=>{const d=el('details',{},el('summary',{},title),pre||null,el('ul',{},...arr.slice(0,200).map(x=>el('li',{},f(x))))); if(arr.length>200) d.append(el('p',{class:'rnote'},'מוצגים 200 הראשונים.')); if(open) d.open=true; return d};
 const rbtn=()=>{const P=rplan; if(!P) return; const k=P.pick.size, rep=[...P.pick].some(x=>P.diff.some(d=>'tasks:'+d.item.id===x));
  rgo.textContent=(rep?'♻️ שחזר את מה שסימנת (':'➕ הוסף את החסרים (')+k+')'; rgo.disabled=!k};
 const rpick=(key,on,cls,label,extra)=>{const i=el('input',{type:'checkbox'}); i.checked=on;
  i.addEventListener('change',()=>{if(!rplan) return; if(i.checked) rplan.pick.add(key); else rplan.pick.delete(key); rbtn()});
  return el('label',{class:'rpick '+cls},i,el('span',{},label),extra?el('span',{class:'rnote'},extra):null)};
 const bname=x=>{const it=x.item; const n=it&&typeof it==='object'?(x.coll==='tasks'?(typeof it.text==='string'?tname(it):''):(typeof it.name==='string'?it.name:'')):''; return (n||(x.coll==='tasks'?'משימה':'איש קשר')).slice(0,80)+' – '+x.why};
 function rshow(P){
  rplan=P.err?null:P; rw.hidden=false; rgo.disabled=false;
  if(P.err){rbody.replaceChildren(el('p',{},P.err)); rgo.hidden=true; rno.textContent='סגור'; return}
  const nA=P.add.tasks.length+P.add.contacts.length, dT=P.diff.filter(x=>x.coll==='tasks');
  const parts=[el('p',{},'קובץ גיבוי'+(fmtD(P.made)?' מ-'+fmtD(P.made):'')+': '+P.total.tasks+' משימות, '+P.total.contacts+' אנשי קשר.')];
  if(P.partial) parts.push(el('p',{class:'rwarn'},'⚠️ בקובץ כתוב שיש בו '+P.partial.tasks+' משימות ו-'+P.partial.contacts+' אנשי קשר, אבל נמצאו בו '+P.total.tasks+' ו-'+P.total.contacts+'. ייתכן שהקובץ לא נשמר עד הסוף. אפשר להמשיך, ויתווסף רק מה שנמצא.'));
  parts.push(el('p',{class:'rsafe'},'🔒 השחזור לא מוחק כלום. הוא מוסיף את מה שחסר, ומשנה משימה קיימת רק אם סימנת אותה. לפני שינוי כזה נשמרת גרסה קודמת של המשימה.'));
  if(nA){ if(P.add.tasks.length) parts.push(rlist('יתווספו '+P.add.tasks.length+' משימות שחסרות עכשיו',P.add.tasks,t=>rpick('tasks:'+t.id,P.pick.has('tasks:'+t.id),'rpick-add',tname(t)),true));
   if(P.add.contacts.length) parts.push(rlist('יתווספו '+P.add.contacts.length+' אנשי קשר שחסרים עכשיו',P.add.contacts,c=>rpick('contacts:'+c.id,P.pick.has('contacts:'+c.id),'rpick-add',cname(c)),true));
   parts.push(el('p',{class:'rnote'},'מה שלא צריך – אפשר להוריד ממנו את הסימון.')) }
  else parts.push(el('p',{},'✅ אין מה להוסיף: כל מה שבגיבוי כבר נמצא בכלי.'));
  if(P.diff.length) parts.push(rlist(P.diff.length+' שונים מהגיבוי, ונשארים כמו שהם עכשיו',P.diff,x=>{
    if(x.coll!=='tasks') return cname(x.item);
    const cur=tasks.find(t=>t.id===x.item.id); let labs=[]; try{labs=cur?verDiff(x.item,cur).map(d=>d.lab):[]}catch(_){}
    return rpick('tasks:'+x.item.id,P.pick.has('tasks:'+x.item.id),'rpick-rep',tname(x.item),labs.length?'שונה: '+labs.join(', '):'')},
   dT.length>0,dT.length?el('p',{class:'rnote'},'כדי להחזיר משימה למצב שבגיבוי – סמן אותה. אנשי קשר נשארים כמו שהם.'):null));
  if(P.clash.length) parts.push(rlist(P.clash.length+' משימות לא יתווספו: המספר שלהן כבר שייך למשימה אחרת',P.clash,tname));
  if(P.bad.length) parts.push(rlist(P.bad.length+' רשומות בקובץ לא תקינות ולא יתווספו',P.bad,bname,true));
  if(P.same) parts.push(el('p',{class:'rnote'},P.same+' זהים לגיבוי.'));
  if(P.files) parts.push(el('p',{class:'rnote'},'📎 קבצים מצורפים לא נשמרים בגיבוי. ב-'+P.files+' מהמשימות שיתווספו יופיע שם הקובץ, אבל ייתכן שהקובץ עצמו כבר לא קיים.'));
  rbody.replaceChildren(...parts);
  const act=nA||dT.length; rgo.hidden=!act; rbtn(); rno.textContent=act?'ביטול':'סגור'; (act&&!rgo.disabled?rgo:rno).focus()
 }
 rb.addEventListener('click',()=>{ if(db&&!loaded){toast('הנתונים עוד נטענים. נסה שוב בעוד רגע.');return} ri.value=''; ri.click() });
 ri.addEventListener('change',async()=>{const f=ri.files&&ri.files[0]; if(!f) return; let t=''; try{t=await f.text()}catch(_){} rshow(restorePlan(t))});
 rgo.addEventListener('click',async()=>{ if(!rplan||rgo.disabled||!rplan.pick.size) return; rgo.disabled=true; const P=rplan;
  try{const r=await restoreRun(P); rclose();
   const fail=r.bad+r.repBad, m=[];
   if(r.n||r.bad) m.push('נוספו '+r.n+'.');
   if(r.rep) m.push(r.rep===1?'משימה אחת הוחזרה למצב שבגיבוי.':r.rep+' משימות הוחזרו למצב שבגיבוי.');
   if(fail) m.push('חלק לא נשמרו ('+fail+'). נסה שוב.');
   if(r.numFail) m.push('המספר הגבוה של המשימות לא נשמר. נסה את השחזור שוב.');
   if(r.kept) m.push('שדות שנראים כמו סיסמה נשארו כמו עכשיו.');
   if(r.undo) undoData={coll:'tasks',item:r.undo};
   toast(!fail&&!r.numFail&&!r.rep&&r.n?'נוספו '+r.n+' מהגיבוי. שום דבר קיים לא השתנה.':(m.join(' ')||'לא נוסף ולא השתנה כלום.'))}
  finally{rgo.disabled=false} });
 rno.addEventListener('click',rclose);
 document.getElementById('restwin-x').addEventListener('click',rclose);
 rw.addEventListener('click',e=>{if(e.target===rw) rclose()});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!rw.hidden) rclose()});
})();

/* S-85: מזהים ישנים של מכלים – שם נוסף בלבד (I-029.17), לא מוצגים בדף */
const CID_ALIAS={"CNT-14": "BOX-18", "EDT-10": "BOX-19", "EDT-11": "BOX-20", "EDT-12": "BOX-21", "EDT-13": "BOX-22", "TSK-17": "BOX-23", "TAB-6": "BOX-24", "HDR-20": "BOX-25", "HDR-8": "WIN-4", "TSK-15": "WIN-5", "CNT-11": "WIN-6", "HDR-1": "BOX-9", "HDR-16": "BOX-10", "TSK-7": "BOX-11", "TSK-16": "BOX-12", "CNT-13": "BOX-13", "HDR-22": "BOX-14", "HDR-7": "BOX-15", "EDT-18": "BOX-16", "CNT-15": "BOX-17"};
/* S-80 (RMG+I-004.6 v5): לכל רכיב שהשתנה – מסגרת מקווקוות ותג עם מזהה השיפור. מגרסה 44, CHANGED[גרסה] הוא מפה: מזהה רכיב → מזהה שיפור */
// מזהי רכיבים בשלוש אותיות מגרסה 39 (RMG+I-004 v3, .4; S-71). הצורות הישנות נשארות שם נוסף (I-029.17); מגרסה 40 לא מוצגות בדף (S-73):
const CID_OLD={HDR:['R','ר'],TAB:['L','ל'],TSK:['M','מ'],EDT:['E','ע'],CNT:['K','ק']};
const CHANGED={286:{'WIN-1':'S-359','WIN-6':'S-359'}};
const CHANGED_S={286:'S-359'};  // מזהה השיפור לכל גרסה (RMG+I-004.6)  // רכיבים שהשתנו בגרסה הזו – מסומנים פעם אחת
const CIDS=[
 ['#view li.item.cardrow.tile','BOX-63','אריח משימה ברשימה (לחיצה פותחת חלון עם הכרטיס המלא)'],['#view li.item.cardrow.tile .tdue','TSK-61','המועד באריח המשימה'],['#view .twin.tpeek .twin-box','WIN-15','חלון הכרטיס המלא של אריח (לשוניות ופעולות, בלי עריכה)'],
 ['.bdone','BOX-56','כפתור "✓ בוצע" / "✓ השלב בוצע" על הכרטיס'],
 ['.cfield a.csite','CNT-64','קישור האתר בכרטיס איש קשר (פותח את האתר בלשונית חדשה)'],['.cform .cf-err','CNT-60','הודעה בתוך טופס איש קשר כשהשמירה נעצרת'],['.cform .etog','CNT-61','בורר "חברה / מחלקה | אדם" בראש טופס איש קשר'],['.cform .etog button:nth-of-type(1)','CNT-62','כפתור "🏢 חברה / מחלקה" (טופס איש קשר)'],['.cform .etog button:nth-of-type(2)','CNT-63','כפתור "👤 אדם" (טופס איש קשר)'],['.ccard .acts .cf-save','CNT-26','כפתור "שמור" (איש קשר)'],['.ccard .acts .cf-cancel','CNT-27','כפתור "ביטול" (איש קשר)'],
 ['.ltwo.ntwo>.swarn','EDT-90','אזהרה "זה נראה כמו סיסמה" בחלון העריכה (מתחת לפרטים ולעדכונים)'],['.csplit','BOX-61','אנשי קשר: רשימה מימין ופרטים משמאל (בטלפון – רשימה, והפרטים במגירה)'],['.crow','CNT-65','שורת איש קשר ברשימה (שם, סוג, חברה, מספר משימות) – לחיצה מציגה את הפרטים'],['.cpane','BOX-62','חלונית הפרטים של איש הקשר שנבחר (בטלפון – מגירה על כל המסך עם X)'],['.ccard .accard','BOX-41','כרטיס "⚡ פעולות" פתוח (איש קשר)'],['.ccard .acts','BOX-42','תיבת הכפתורים (איש קשר)'],['.ccard .tkcard','BOX-43','כרטיס "📋 משימות" פתוח (איש קשר)'],
 ['.ccard .foldbtn.fa','CNT-45','כפתור "⚡ פעולות" (איש קשר)'],['.ccard .foldbtn.ft','CNT-46','כפתור "📋 משימות" (איש קשר)'],
 ['.ccard .acts .edbtn','CNT-9','כפתור "✏️ ערוך" (איש קשר)'],['.ccard .acts .trash','CNT-10','כפתור "🗑️ מחק" (איש קשר)'],
 ['#c-site-title','CNT-44','שדה "שם הקישור לאתר" (איש קשר)'],
 ['#brief .bcard .bfootc','BOX-53','שורת "פתיחה ←" בתחתית כרטיס במסך הראשון, עם קו מעליה'],['li.item.cardrow .cfoot','BOX-54','שורת "פתיחה ←" בתחתית כרטיס המשימה ברשימה, עם קו מעליה'],['.failitem','TSK-59','כרטיס קטן "⚠️ משימה – לא הוצגה בגלל תקלה" במקום משימה שנכשלה בציור'],['#brief .bkbar','BOX-55','פס "💾 עברו N ימים מהגיבוי האחרון" עם "גיבוי עכשיו" במסך הראשון (תזכורת לגיבוי)'],['#last-backup','HDR-64','שורת "💾 גיבוי אחרון" במסך הראשון (אדומה אחרי יומיים)'],['#restore-btn','HDR-60','כפתור "♻️ שחזור מגיבוי" ברשימת "⚙️ עוד" (מוסיף מקובץ גיבוי רק את מה שחסר)'],['#restwin .logbox','WIN-14','חלון "שחזור מגיבוי"'],['#restwin-x','HDR-61','כפתור "✕ סגור" (שחזור מגיבוי)'],['#rest-go','HDR-62','כפתור "➕ הוסף את החסרים" / "♻️ שחזר את מה שסימנת" (שחזור מגיבוי)'],['#rest-no','HDR-63','כפתור "ביטול" (שחזור מגיבוי)'],['#restbody','BOX-59','רשימת מה יתווסף ומה נשאר (שחזור מגיבוי)'],['#backup-btn','HDR-57','כפתור "💾 גיבוי נתונים" ברשימת "⚙️ עוד" (שומר קובץ עם כל המשימות ואנשי הקשר)'],['#more-btn','HDR-50','כפתור "⚙️ עוד" (פותח את יומן שיפורים, גיבוי נתונים, העתק קוד, הורד קוד)'],['#more-pop','BOX-44','רשימת "⚙️ עוד"'],['#log-btn','HDR-44','כפתור "📒 יומן שיפורים"'],['#copy-code','HDR-45','כפתור "📋 העתק קוד"'],['#dl-code','HDR-49','כפתור "⬇️ הורד קוד"'],['#logq','HDR-46','חיפוש ביומן השיפורים'],['#codebox','HDR-47','תיבת הקוד להעתקה ידנית'],['#logprot','BOX-39','רשימת הרכיבים המוגנים (ביומן השיפורים)'],['#loglist','BOX-40','רשימת השיפורים (ביומן)'],['#logwin .logbox','WIN-7','חלון "יומן שיפורים"'],['#codewin .logbox','WIN-13','חלון "קוד הכלי" (העתקה ידנית)'] /* IMP-293: היה WIN-7, כמו יומן השיפורים */,['#logwin-x','HDR-48','כפתור "✕ סגור" (יומן שיפורים)'],['#codewin-x','HDR-59','כפתור "✕ סגור" (קוד הכלי)'] /* IMP-293: היה HDR-48 */,
 ['.fold .accard','BOX-38','כרטיס "⚡ פעולות" פתוח (כפתור ותיבת הכפתורים יחד)'],
 ['.clink input','CNT-39','שדה חיפוש משימה (קשר למשימה, בכרטיס)'],['.ccard .clinkbtn','CNT-40','אפשרות "🔗 קשר למשימה קיימת" (תפריט "הוסף", איש קשר)'],['.clink .clinkitem','CNT-41','משימה ברשימה (קשר למשימה)'],['.clink .tlink','CNT-43','קישור "פתח" (אחרי קשר למשימה)'],['.clink .btn','CNT-42','כפתור "סגור" (קשר למשימה)'],['.ccard .clink','BOX-37','תיבת "קשר למשימה" בכרטיס'],
 ['#fix-float-btn','HDR-40','לשונית "מצב תיקון" (בקצה הימני)'],['#fix-float-copy','HDR-41','תגית "📋 HDR-40" (העתקת מזהה הכפתור הצף)'],
 ['.ccard .cunlink','CNT-28','כפתור "➖ הסר מהמשימה" (כרטיס איש קשר בשורת משימה)'],
 ['.ctside.ed .ctlinked .lnbtn','EDT-72','שם איש קשר משויך – פותח את הכרטיס (בחלון העריכה)'],['.ctside.ed .ced .ccard','BOX-34','כרטיס איש קשר (בחלון העריכה)'],['.ctside.ed .ctlinked .led','EDT-71','כפתור "✏️ ערוך איש קשר" (בחלון העריכה)'],['.ctside.ed .ctlinked','EDT-39','תגית איש קשר משויך (בחלון העריכה)'],['.ctside.ed .ctnone','EDT-40','שורה "אין איש קשר משויך"'],
 // S-87: מזהה לכל כפתור ושדה (RMG+I-004.4 – בודקים את כל הרכיבים מאותו סוג)
 ['.sfail input','TSK-25','שדה "מה קרה?"'],['.cprep input','TSK-28','שדה "מה סוכם בשיחה"'],
 ['.filters .fbtn:not(.pfchip):not(.sfchip)','TAB-10','כפתור סינון לפי סוג'],
 ['#cmd-res .ritem','HDR-23','משימה / איש קשר בתוצאות החיפוש'],['#ask-cancel','HDR-32','כפתור "✕ בטל שאלה"'],['#ai-close','HDR-33','כפתור "✕ סגור" (תשובת Claude)'],
 ['#ai-acts input','HDR-36','בחירת פעולה מוצעת (תשובת Claude)'],['#ai-acts .btn','HDR-37','כפתור ביצוע הפעולות (תשובת Claude)'],
 ['.strow .st-text','EDT-20','שם השלב'],['.strow select','EDT-21','סוג השלב'],['.strow input[type=date]','EDT-22','תאריך השלב'],['.strow input[type=number]','EDT-23','כמות / כל כמה ימים (שלב)'],['.strow .st-undo','EDT-41','כפתור "החזר לפעיל" (שלב שבוצע)'],['.strow .ststate','EDT-42','שורת מצב השלב (פעיל / בוצע)'],['.strow .btn','EDT-24','כפתור "הסר שלב"'],
 ['.lnrow input[id$="-title"]','EDT-26','שם הקישור'],['.lnrow [id$="-url"]','EDT-27','כתובת הקישור'],['.editor .lnrow .btn.danger','EDT-28','כפתור "הסר קישור"'],
 ['#rel-pick','EDT-30','חיפוש משימה לקישור'],['.editor .pchip .btn[aria-label="הסר קשר"]','EDT-31','כפתור "הסר משימה קשורה"'],
 ['#ct-pick','EDT-32','חיפוש איש קשר לשיוך (למשימה)'],['.editor .pchip .btn[aria-label^="הסר את"]','EDT-33','כפתור "הסר איש קשר מהמשימה"'],
 ['#nc-name','EDT-35','שם (איש קשר חדש מתוך משימה)'],['#nc-phone','EDT-36','טלפון (איש קשר חדש מתוך משימה)'],['#nc-email','EDT-37','דוא"ל (איש קשר חדש מתוך משימה)'],
 ['.cnew input','CNT-17','שדה המשימה החדשה (בכרטיס)'],['#toast-undo','HDR-38','כפתור "בטל" (בהודעה בתחתית)'],
 /* IMP-344: גרסאות קודמות של משימה (11-versions.js) */ ['.ebar .verbtn','EDT-91','כפתור "🕘 גרסאות קודמות" (חלון העריכה)'],['#verwin .logbox','WIN-16','חלון "גרסאות קודמות" של משימה'],['#verwin .verrow','BOX-64','גרסה ברשימת הגרסאות (פותחת השוואה)'],['#verwin .vergo','HDR-67','כפתור "↺ החזר לגרסה הזו"'],['#verwin .verback','HDR-68','כפתור "→ לכל הגרסאות"'],['#verwin .verdrop','HDR-69','כפתור "🗑 מחק את הגרסאות הקודמות של המשימה"'],['#verwin .verx','HDR-70','✕ סגירת חלון הגרסאות'],
 /* IMP-346: שחזור מגיבוי – בחירה מה להוסיף ומה להחזיר */ ['#restbody .rpick-add input','HDR-71','סימון "להוסיף" ליד משימה או איש קשר שחסרים (שחזור מגיבוי)'],['#restbody .rpick-rep input','HDR-72','סימון "להחזיר למצב שבגיבוי" ליד משימה קיימת (שחזור מגיבוי)'],['#restbody .rwarn','BOX-65','אזהרה "ייתכן שהקובץ לא נשמר עד הסוף" (שחזור מגיבוי)'],
 /* IMP-290: CNT-50 עד CNT-52 ו-EDT-34 עברו לכאן מ-BYLABEL (שם לא הוצמדו); CNT-52 לפני CNT-31; CNT-54 חדש */ ['#c-search','CNT-51','שדה "חפש איש קשר" (לשונית אנשי קשר)'],['.csearch .csclr','CNT-54','✕ – ניקוי החיפוש (לשונית אנשי קשר)'],['#ct-new','EDT-34','"איש קשר חדש" (בתפריט הוסף במשימה)'],['.cform .xdel-main','CNT-52','כפתור "🗑️" ליד הטלפון / הדוא"ל הראשון (איש קשר)'],['#c-name','CNT-20','שדה "שם" / "שם פרטי" (איש קשר)'],['#c-dept','CNT-53','שדה "מחלקה" (איש קשר)'],['#c-last','CNT-58','שדה "שם משפחה" (איש קשר)'],['.cform .c-split','CNT-59','כפתור "✂️ פצל לשם פרטי ושם משפחה" (איש קשר)'],['#c-phone-pfx','CNT-56','רשימת "קידומת" של הטלפון (איש קשר)'],['.cform .xrow .tpfx','CNT-57','רשימת "קידומת" בטלפון נוסף (איש קשר)'],['#c-phone','CNT-22','שדה "טלפון" (איש קשר)'],['#c-email','CNT-23','שדה "דוא\"ל" (איש קשר)'],['.cform .xval','CNT-29','שדה טלפון / דוא"ל נוסף (איש קשר)'],['.cform .xlab','CNT-30','תווית לטלפון / דוא"ל נוסף'],['.cform .xdel','CNT-31','כפתור "🗑️" (הסרת טלפון / דוא"ל נוסף)'],['.cform .xphone-add','CNT-32','כפתור "+ טלפון נוסף"'],['.cform .xemail-add','CNT-33','כפתור "+ דוא"ל נוסף"'],['#c-site','CNT-24','שדה "אתר" (איש קשר)'],['#c-company','CNT-34','שדה "חברה / גוף" (איש קשר)'],['#c-role','CNT-35','שדה "תפקיד" (איש קשר)'],['#c-kind','CNT-36','שדה "סוג" – גורם / עבורו אני מטפל (איש קשר)'],['.cgh','CNT-37','כותרת קבוצה ברשימת אנשי הקשר (לפי חברה)'],['.ccard .csub','CNT-38','שורת חברה ותפקיד (בכרטיס איש קשר)'],['.ccard .ckind','CNT-55','סימון "עבורו אני מטפל" (בכרטיס)'] /* IMP-293: היה CNT-38 */,
 // מכלים (RMG+I-004.4 v5; S-85): WIN לחלון, BOX לתיבה – סדרה אחת בכל הכלי
 ['.editor','WIN-1','חלון עריכת משימה'],['.sfail','WIN-2','תיבת "מה קרה?" (בדיקה שלא הצליחה)'],['#toast > div','WIN-3','ההודעה בתחתית המסך'],
 ['.cmd','BOX-2','תיבת יצירה / חיפוש'],['li.item.editing','BOX-50','משימה פתוחה (חלון עריכה)'],['#view .twin-box','WIN-10','חלון המשימה הפתוחה (מעל הרשימה)'],['#view .twin-bar','WIN-11','פס הכותרת של חלון המשימה (גרירה להזזה)'],['#view .twin-g','WIN-12','ידיות שינוי גודל של חלון המשימה (קצוות ופינות)'],['#view .twin-bar .tw-x','TSK-50','X אדום – סגירת משימה פתוחה (בפס הכותרת)'],['#view .twin-bar .tw-max','TSK-55','☐ – הגדלת חלון המשימה למסך מלא'],['#view .twin-bar .tw-min','TSK-56','─ – מזעור חלון המשימה'],['li.item','BOX-3','שורת משימה (כולה)'],['#view .sgroup','BOX-27','קבוצת תוצאות חיפוש'],['#view .group','BOX-4','קבוצת משימות לפי רשימה'],['.ccard','BOX-5','כרטיס איש קשר (כולו)'],
 ['#banner','BOX-6','שורת שגיאה'],['#fix-banner','BOX-7','שורת מצב תיקון'],['#mail-sync-msg','BOX-8','שורת "נבדק במייל"'],
 // ראש הדף
 ['#brief','BOX-9','תיבה "מה מחכה לך היום"'],
 ['#brief .brow .blink','HDR-11','משימה בתוך "מה מחכה לך היום"'],
 ['.editor .ebar','EDT-77','שורת "שמור / ביטול" בתחתית חלון העריכה'],['#brief .bcard .bopen','HDR-52','קישור "פתיחה ←" בכרטיס במסך הראשון'],/* IMP-292: רכיבים שלא היה להם מזהה (נמצאו בבדיקה T65) */['li.item .bopen','TSK-60','קישור "פתיחה ←" בכרטיס ברשימה'],['.bkgo','HDR-58','כפתור "גיבוי עכשיו" (פס התזכורת)'],['.addmenu-btn.lnk-add','BOX-57','כפתור "＋ הוסף ▾" (קישורים בכרטיס)'],['.addmenu-btn.fil-add','BOX-58','כפתור "＋ הוסף ▾" (קבצים בכרטיס)'],['button[title="הצג את העדכונים כטבלה"]','EDT-84','מתג "▦ טבלה" (עדכונים)'],['button[title="ערוך את כל העדכונים כטקסט"]','EDT-85','מתג "☰ טקסט" (עדכונים)'],['.ebar .btn.primary','EDT-86','כפתור "💾 שמור" (שורה תחתונה בעריכה)'],['.ebar .btn.ghost','EDT-87','כפתור "✕ ביטול" (שורה תחתונה בעריכה)'],['.twin .hint-i','EDT-89','כפתור ⓘ – הסבר לשדה (חלון המשימה)'],['.ebar .btn:not(.primary):not(.ghost)','EDT-88','כפתור "שמור וחזור" (שורה תחתונה בעריכה)'],['#tabs .tab[aria-selected="true"]','HDR-66','הלשונית הפתוחה למעלה (קו זהב – צבעי Lovable)'],['#brief .btile','HDR-65','ריבועי הסיכום בראש המסך הראשון (דורש טיפול / ממתין למיון / בלי תאריך)'],['#brief .bfoot button','HDR-53','כפתורי "למיון" / "בלי תאריך" / "בהמשך" במסך הראשון'],['#brief .btag','HDR-54','תגית מועד בכרטיס במסך הראשון'],['#brief .bcard','BOX-45','כרטיס משימה במסך הראשון'],['.dlbox #edit-deadline','EDT-83','"מועד אחרון" (עריכת משימה) – שדה תאריך עם ✕'],['.brfor .fdd-btn','EDT-82','"עבור מי מטפלים" בענף (עריכת משימה) – שדה עם רשימה נפתחת, אדם אחד'],['.vspick .fdd-btn','EDT-81','שדה "מול מי" (עריכת משימה) – איש קשר אחד, עם רשימה נפתחת ו-✕'],['li.item.cardrow .ccat .cwho','BOX-51','"מול ... · עבור ..." בשורה הקטנה מעל כותרת הכרטיס'],['#brief .bcat .cwho','HDR-56','"מול ... · עבור ..." בכרטיס במסך הראשון'],['.forpick .fdd-btn','EDT-76','שדה "עבור מי מטפלים" (עריכת משימה)'],['.forpick .fdd-x','EDT-80','✕ בשדה "עבור מי מטפלים" – ניקוי וחזרה ל"בשבילי"'],['.forpick .fdd-pop','EDT-79','הרשימה הנפתחת של "עבור מי מטפלים" (חיפוש, בשבילי, מטפל עבורם)'],
 ['#brief .bgh','HDR-15','כותרת קבוצה בתיבה'],['#brief .bdrop','BOX-10','רשימה נפתחת (בלי תאריך)'],
 ['#last-sync','HDR-17','שורת "נבדק לאחרונה"'],['#brief-title','HDR-18','כותרת "מה מחכה לך היום"'],
 ['#mail-sync','HDR-3','כפתור "עדכן מהמייל עכשיו"'],
 ['#capture-form, #capture','HDR-4','שדה יצירה / חיפוש'],['#ask-bar','BOX-25','שורת "שאלה ל-Claude" (מעל השדה)'],
 ['.cmd-acts .btn.primary','HDR-5','כפתור "צור משימה"'],
 ['#ask-btn','HDR-6','כפתור "שאל את Claude"'],
 ['#new-res','BOX-14','שורת "נוצרה – מתי לטפל?" (אחרי יצירה)'],
 ['#cmd-res .rlink','HDR-19','קישור "X משימות" / "איש קשר" בתוצאות החיפוש'],
 ['#cmd-res','BOX-15','תוצאות החיפוש בשדה'],
 ['#ai','WIN-4','תשובת Claude'],
 
 ['#chg-banner','BOX-1','תיבת "בגרסה N השתנו" (מה חדש בגרסה)'],['#chg-banner .chgoff','HDR-39','כפתור "כבה סימון"'],['#chg-banner .chglink','HDR-51','קישור לרכיב שהשתנה (בתיבת "בגרסה N השתנו")'],
 ['header h1','HDR-12','כותרת הדף'],
 // לשוניות
 ['#tabs','TAB-12','שורת הלשוניות למעלה'],['#tab-home','TAB-11','לשונית "🏠 מה מחכה לך"'],['#tab-today','TAB-1','לשונית "להיום"'],['#tab-inbox','TAB-2','לשונית "למיון"'],['#tab-all','TAB-3','לשונית "כל הפתוחות"'],
 ['#tab-done','TAB-4','לשונית "הסתיימו"'],['#tab-contacts','TAB-5','לשונית "אנשי קשר"'],['.filters','BOX-24','שורת הסינון ("הצג:")'],['.pfchip','TAB-7','סינון לפי איש קשר (תגית עם ✕)'],['.sfchip','TAB-8','סינון לפי חיפוש (תגית עם ✕)'],['.sfdone','TAB-9','"הסתיימו" בתוך סינון החיפוש'],
 // שורת משימה
 ['.item .check','TSK-1','כפתור "סיים משימה" / "החזר"'],['.item .txt','TSK-2','כותרת המשימה'],['.item .tnum','TSK-3','מספר המשימה (תגית ליד הכותרת)'],
 ['.item .meta .chip:not(.num)','TSK-4','תג מצב / תאריך / מחזוריות'],['.ctside:not(.ed) .ctlinked .lnbtn','TSK-5','שם איש קשר (בריבוע אנשי הקשר בשורה)'],['.ctside:not(.ed) .ct-add','EDT-73','כפתור "הוסף" (אנשי קשר, בשורה)'],['.ctside:not(.ed) .led','EDT-74','כפתור "✏️ ערוך איש קשר" (בשורה)'],['.ctside:not(.ed) .ctlinked .lx:not(.led)','EDT-75','כפתור "➖ הסר איש קשר" (בשורה)'],['.ctside:not(.ed) .ced .ccard','BOX-36','כרטיס איש קשר (בשורה)'],['.ctside .ctrow .lnbtn','TSK-5','שם איש קשר (בריבוע אנשי הקשר בשורה)'],['.ctside:not(.ed) .rcbox','BOX-35','ריבוע אנשי הקשר בשורת המשימה (מתחת לתיבת הכפתורים)'],
 ['.item .callbtn','TSK-6','כפתור "📞 תיעוד שיחה"'],['.item .stages.compact','BOX-11','קופסת "עכשיו" (השלב הפעיל)'],
 ['.item .acts .sbtn','TSK-8','כפתור פעולה בשלב (בתיבת הכפתורים)'],['.item .acts .shd','TSK-36','כותרת "עכשיו (שלב N מתוך M)" (בתיבת הכפתורים)'],['.item .sact button','TSK-8','כפתור פעולה בשלב'],['.item .histbtn','TSK-9','"▸ היסטוריה" / "▸ פירוט"'],
 ['.item .notes-all','TSK-35','כפתור "הצג את כל העדכונים"'],['.item .details','TSK-34','פרטים קבועים (בשורת המשימה)'],['.item .notes','TSK-10','הפירוט'],['.item .rel','TSK-11','משימה קשורה'],['.item .fibox .fdown','TSK-54','כפתור "⬇️" (הורד קובץ)'],['.fview .fvbox','WIN-9','חלון קובץ (נפתח בתוך הכלי)'],['.item .lnk','TSK-12','קישור במשימה'],
 ['.item .tstrip','TSK-57','שורת הלשוניות בכרטיס (כמו בדפדפן)'],['.item .ttab.fn','TSK-58','לשונית "📌 הצעד הבא"'],['.item .tarea','BOX-52','אזור התוכן של הלשוניות (גובה קבוע)'],
 ['.item .foldbtn.fa','TSK-40','כפתור "⚡ פעולות" (פותח את תיבת הכפתורים)'],['.item .foldbtn.fc','TSK-41','כפתור "👤 אנשי קשר" (פותח את ריבוע אנשי הקשר)'],['.item .foldbtn.fl','TSK-44','כפתור "🔗 קישורים" (פותח את ריבוע הקישורים)'],['.item .foldbtn.fr','TSK-45','כפתור "↔ משימות קשורות" (פותח את ריבוע המשימות הקשורות)'],['.cpanel .lkbox .lkdel','TSK-46','כפתור "🗑️" מחיקת קישור (בריבוע הקישורים)'],['li.item.editing>.xclose','TSK-50','X אדום – סגירת משימה פתוחה'],['.cfoot .ftab>.xclose','TSK-51','X אדום – סגירת ריבוע פתוח בכרטיס (על הכפתור הפתוח)'],['.cfoot .fold>.cbox','BOX-49','ריבוע שנפתח מכפתור בכרטיס משימה (מתחת לשורת הכפתור)'],['.cpanel>.xclose','TSK-51','X אדום – סגירת ריבוע פתוח בכרטיס'],['.cprep>.xclose','TSK-52','X אדום – סגירת "תיעוד שיחה"'],['.sfail>.xclose','TSK-53','X אדום – סגירת "מה קרה?"'],['.cform>.xclose','CNT-48','X אדום – סגירת חלון איש קשר'],['.ccard .accard>.xclose','CNT-49','X אדום – סגירת ריבוע פתוח (איש קשר)'],['.ccard .tkcard>.xclose','CNT-49','X אדום – סגירת ריבוע פתוח (איש קשר)'],['.xask','WIN-8','חלון "לשמור?" (שינויים שלא נשמרו)'],/* IMP-293: HDR-55 הוסר – אותם רכיבים כמו HDR-48 / HDR-59, ולא הוצמד מעולם */['.item .foldbtn.ff','TSK-48','כפתור "📎 קבצים" (פותח את ריבוע הקבצים)'],['.cpanel .fibox .lkdel','TSK-49','כפתור "🗑️" הוצאת קובץ מהמשימה (בריבוע הקבצים)'],['.cpanel .fibox','BOX-48','ריבוע "קבצים" בכרטיס'],['.cpanel .crbox .lkdel','TSK-47','כפתור "🗑️" ניתוק משימה קשורה (בריבוע המשימות הקשורות)'],['.cpanel .lkbox','BOX-46','ריבוע "קישורים" בכרטיס'],['.cpanel .crbox','BOX-47','ריבוע "משימות קשורות" בכרטיס'],
['.later-toggle.sfdone','TSK-43','כפתור "◂ הסתיימו" בתוצאות החיפוש (פותח את המשימות שהסתיימו)'],
['.later-toggle','TSK-42','כפתור "◂ בהמשך" (פותח משימות של יותר משבועיים)'],['.item .edbtn','TSK-39','כפתור "✏️ ערוך" (פותח את חלון העריכה)'],['.item .ask','TSK-13','כפתור "שאל"'],['.item .trash','TSK-14','כפתור מחיקה (פח)'],['.item .cprep','WIN-5','חלון "תיעוד שיחה"'],
 ['.item .stages:not(.compact)','BOX-12','שלבים שהסתיימו (בהיסטוריה)'],['.item .actions','BOX-23','כפתורי מיון (בלשונית "למיון")'],
 // חלון עריכה
 ['li.item .row .acts','BOX-31','תיבת הכפתורים'],['.brs .brc','BOX-32','כרטיס ענף (בשורת המשימה)'],['.brs .brdone','TSK-37','כפתור "ענפים הסתיימו" (פותח / מסתיר)'],['.brc .bhist','TSK-38','כפתור "היסטוריה" של ענף'],['.bredit .bre','BOX-33','ענף בחלון העריכה'],['.bredit .br-add','EDT-60','כפתור "＋ הוסף ענף"'],['.bredit .br-addup','EDT-61','כפתור "＋ עדכון" (ענף)'],['.bredit .br-done','EDT-62','כפתור "✓ ענף הסתיים" / "↺ פתח ענף"'],['.bredit .br-del','EDT-63','כפתור "🗑️" (מחיקת ענף)'],['.bredit .br-title','EDT-64','שדה "נושא הענף"'],['.bredit .br-for','EDT-65','שדה "עבור מי מטפלים" (ענף)'],['.bredit .br-wait','EDT-66','שדה "ממתין ל" (ענף, כמה שורות)'],['.bredit .br-me','EDT-67','תיבת סימון "ממתין לי" (ענף)'],['.bredit .br-missing','EDT-68','שדה "חסר" (ענף)'],['.bredit .br-due','EDT-69','תאריך בדיקה (ענף)'],['.bredit .br-up','EDT-70','שדה עדכון לענף'],['#edit-text','EDT-1','שדה "נושא המשימה"'],['#edit-notes','EDT-2','שדה "עדכונים" (פירוט)'],['#edit-details','EDT-43','שדה "פרטים קבועים"'],['#newrel-open','EDT-44','"משימה קשורה חדשה" (בתפריט הוסף)'],['#newrel-text','EDT-45','שדה שם המשימה הקשורה'],['.newrel .nrcbs','EDT-46','"להעתיק מהמשימה הזו" (משימה קשורה)'],['#newrel-go','EDT-47','כפתור "צור ופתח" (משימה קשורה)'],['#save-back','EDT-48','כפתור "שמור וחזור"'],['.editor .dbox','BOX-29','פרטים קבועים (ריבוע בחלון העריכה)'],['.editor .nbox','BOX-30','עדכונים (ריבוע בחלון העריכה)'],['.editor .ntable','TBL-1','טבלת העדכונים'],['.editor .nt-date','EDT-78','שדה תאריך בעריכת שורת עדכון'],['.editor .nt-edit','EDT-55','✏️ ערוך עדכון (בטבלה)'],['.editor .nt-del','EDT-56','🗑️ הסר עדכון (בטבלה)'],['.editor .nt-toggle','EDT-57','מתג "טבלה | טקסט" (עדכונים)'],['.editor .nt-row','EDT-58','שורת עדכון (בטבלה)'],['.editor .nt-sort','EDT-59','חץ המיון בעמודת התאריך (בטבלה)'],['#note-add','EDT-53','שדה "עדכון חדש"'],['#note-add-btn','EDT-54','כפתור "הוסף" (עדכון חדש)'],['.editor .rbox','BOX-21','משימות קשורות (בחלון העריכה)'],['.ctside.ed .cbox','BOX-22','אנשי הקשר של המשימה (בחלון העריכה, מתחת לתיבת הכפתורים)'],['.rel-go','EDT-49','משימה קשורה (מעבר אליה)'],['.rel-add','EDT-50','כפתור "הוסף" (משימות קשורות)'],['.ct-add','EDT-51','כפתור "הוסף" (אנשי קשר)'],['.addpop','BOX-28','תפריט "הוסף"'],['.newrel .nrbox','BOX-26','תיבת משימה קשורה חדשה'],['#edit-when','EDT-3','"מתי לטפל"'],['#edit-due','EDT-4','שדה "תאריך"'],
 ['#edit-list','EDT-5','שדה "רשימה"'],['#edit-ctx','EDT-6','"איך מבצעים"'],['#edit-kind','EDT-7','"משימה חד־פעמית / מחזורית"'],
 ['#edit-repeat','EDT-8','"כל כמה זמן"'],['#edit-lead','EDT-9','"להזכיר לפני"'],['.editor .what','BOX-16','שורת "מה יקרה" (בחלון העריכה)'],
 // כרטיס איש קשר
 ['.ccard .cname','CNT-1','שם איש הקשר'],['.ccard .ctasks','CNT-2','קישור "X משימות" (בכרטיס)'],['.ccard .ctlist','BOX-66','רשימת המשימות בכרטיס איש קשר (מספר ונושא של כל משימה)'],['.ccard .ctlist .ritem','CNT-66','משימה ברשימת המשימות בכרטיס איש קשר (לחיצה עוברת אליה)'] /* IMP-358 */,['.ccard .ct-tadd','CNT-47','כפתור "＋ הוסף" (כרטיס "📋 משימות", איש קשר)'],['.ccard .cnewbtn','CNT-12','אפשרות "📋 משימה חדשה" (תפריט "הוסף", איש קשר)'],['.ccard .cside','BOX-13','תיבת המשימות בכרטיס'],['.ccard .cnew','BOX-18','תיבת משימה חדשה בכרטיס'],['.cform','WIN-6','חלון עריכת איש קשר'],
];
const BYLABEL=[ // רכיבים שמזוהים לפי הטקסט שלהם
 // S-87: כפתורים שמזוהים לפי הטקסט
 ['.item .actions .btn','בוצע','TSK-18','כפתור מיון "בוצע"'],['.item .actions .btn','להיום','TSK-19','כפתור מיון "להיום"'],['.item .actions .btn','למחר','TSK-20','כפתור מיון "למחר"'],
 ['.item .actions .btn','תאריך / רשימה','TSK-21','כפתור מיון "תאריך / רשימה…"'],['.item .actions .btn','לנדנד כל יום','TSK-22','כפתור מיון "לנדנד כל יום"'],['.item .actions .btn','בהזדמנות','TSK-23','כפתור מיון "בהזדמנות"'],['.item .actions .btn','מחק','TSK-24','כפתור מיון "מחק"'],
 ['.sfail .btn','שמור וסגור','TSK-26','כפתור "שמור וסגור את המשימה"'],['.sfail .btn','ביטול','TSK-27','כפתור "ביטול" (מה קרה?)'],
 ['.cprep .btn','שמור מה שסוכם','TSK-29','כפתור "שמור מה שסוכם"'],['.cprep .btn','סגור ללא שמירה','TSK-30','כפתור "סגור ללא שמירה"'],
 ['.cprep .btn','כן,','TSK-31','כפתור "כן…" (אחרי שיחה)'],['.cprep .btn','עדיין לא –','TSK-32','כפתור "עדיין לא – בדיקה הבאה" (אחרי שיחה)'],['.cprep .btn','לא קשור, סגור','TSK-33','כפתור סגירה (אחרי שיחה)'],['.cprep .btn','עדיין לא, סגור','TSK-33','כפתור סגירה (אחרי שיחה)'],
 ['#new-res .btn','היום','HDR-24','כפתור "היום" (אחרי יצירה)'],['#new-res .btn','מחר','HDR-25','כפתור "מחר" (אחרי יצירה)'],['#new-res .btn','ראשון הבא','HDR-26','כפתור "ראשון הבא" (אחרי יצירה)'],['#new-res .btn','בהזדמנות','HDR-27','כפתור "בהזדמנות" (אחרי יצירה)'],
 ['#new-res .btn','פתח לעריכה','HDR-28','כפתור "פתח לעריכה" (אחרי יצירה)'],['#new-res .btn','השאר','HDR-29','כפתור "השאר ב\"למיון\"" (אחרי יצירה)'],['#new-res .btn','הצג את המשימה','HDR-30','כפתור "הצג את המשימה" (אחרי יצירה)'],['#new-res .btn','סגור','HDR-31','כפתור "✕ סגור" (אחרי יצירה)'],
 ['#ai .btn','העתק תשובה','HDR-34','כפתור "העתק תשובה"'],['#brief .bmore','לכל המשימות','HDR-35','קישור "לכל המשימות בלשונית"'],
 ['.editor .quick .btn','בלי תאריך','EDT-19','כפתור "בלי תאריך"'],['.editor .btn','הוסף שלב','EDT-25','כפתור "+ הוסף שלב"'],['.editor .btn','הוסף קישור','EDT-29','כפתור "+ הוסף קישור"'],['.editor .btn','צור ושייך','EDT-38','כפתור "צור ושייך"'],
 ['#view .btn','איש קשר חדש','CNT-16','כפתור "+ איש קשר חדש" (לשונית אנשי קשר)'],['.cnew .btn','צור','CNT-18','כפתור "צור" (משימה חדשה בכרטיס)'],['.cnew .btn','סגור','CNT-19','כפתור "סגור" (משימה חדשה בכרטיס)'],
 ['.cform .btn','שמור','CNT-26','כפתור "שמור" (איש קשר)'],['.cform .btn','ביטול','CNT-27','כפתור "ביטול" (איש קשר)'],['.cform .btn','מחק','CNT-10','כפתור "🗑️ מחק" (איש קשר)'],
 ['.editor label','שלבים','BOX-19','עורך השלבים',x=>x.parentElement],['.editor label','קישורים','BOX-20','עורך הקישורים',x=>x.parentElement],
 
 ['#edit-save','שמור','EDT-14','כפתור "שמור" (עריכה)'],['#edit-close','ביטול','EDT-15','כפתור "ביטול" (עריכה)'],
 ['.editor .quick .btn','היום','EDT-17','כפתורי תאריך מהיר'],['.editor .quick .btn','מחר','EDT-17','כפתורי תאריך מהיר'],['.editor .quick .btn','ראשון הבא','EDT-17','כפתורי תאריך מהיר'],
 ['.cfield .clabel','טלפון','CNT-3','שורת הטלפון',x=>x.parentElement],['.cfield .clabel','דוא"ל','CNT-4','שורת הדוא"ל',x=>x.parentElement],['.cfield .clabel','אתר','CNT-5','שורת האתר',x=>x.parentElement],
 ['.cfield .btn','העתק','CNT-6','כפתור "העתק"'],['.cfield .btn','כתוב מייל ב-Gmail','CNT-7','כפתור "כתוב מייל ב-Gmail"'],
 ['.ccard .cacts .btn','ערוך','CNT-9','כפתור "✏️ ערוך" (איש קשר)'],['.ccard .cacts .btn','מחק','CNT-10','כפתור "🗑️ מחק" (איש קשר)'],
];
function tagCids(){
  for(const [sel,id,name] of CIDS) document.querySelectorAll(sel).forEach(e=>{if(!e.dataset.cid){e.dataset.cid=id;e.dataset.cname=name}});
  for(const [sel,txt,id,name,pick] of BYLABEL) document.querySelectorAll(sel).forEach(x=>{if((x.textContent||'').trim().replace(/^[^\p{L}"]+/u,'').startsWith(txt)){const e=pick?pick(x):x;if(e&&!e.dataset.cid){e.dataset.cid=id;e.dataset.cname=name}}});
  markChanged();
}
let tagQueued=false;
new MutationObserver(recs=>{if(recs.every(r=>r.target.id==='chg-layer'||(r.target.closest&&r.target.closest('#chg-layer'))))return;if(tagQueued)return;tagQueued=true;queueMicrotask(()=>{tagQueued=false;tagCids()})}).observe(document.body,{childList:true,subtree:true});
function cidInstance(e){
  const it=e.closest('.item'); if(it){const t=tasks.find(x=>'task-'+x.id===it.id); if(t) return 'בשורה של משימה '+t.num;}
  const cc=e.closest('.ccard'); if(cc){const n=cc.querySelector('.cname'); if(n) return 'בכרטיס של '+n.textContent.trim();}
  const tb=document.querySelector('.tab[aria-selected="true"]'); return (tb&&e.closest('#view'))?'בלשונית "'+tb.textContent.replace(/\d+$/,'').trim()+'"':'';
}
/* S-84: העתקה בשתי שיטות – קודם execCommand בתוך הלחיצה (עובד גם במסגרת), ואחר כך clipboard */
function copyText(txt){
  let ok=false; const a=document.activeElement;
  try{const ta=document.createElement('textarea');ta.value=txt;ta.setAttribute('readonly','');ta.style.cssText='position:fixed;top:0;left:0;opacity:0;pointer-events:none';
    document.body.append(ta);ta.focus();ta.select();ok=document.execCommand('copy');ta.remove()}catch(_){}
  try{a&&a.focus&&a!==document.body&&a.focus({preventScroll:true})}catch(_){}
  if(navigator.clipboard&&navigator.clipboard.writeText) return navigator.clipboard.writeText(txt).then(()=>true,()=>ok).catch(()=>ok);
  return Promise.resolve(ok);
}
function cidText(e){const inst=cidInstance(e);return '['+e.dataset.cid+'] '+e.dataset.cname+(inst&&!/^HDR-|^TAB-/.test(e.dataset.cid)?' – '+inst:'')}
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
window.addEventListener('keydown',e=>{if(e.key==='Escape'&&fixMode){e.preventDefault();e.stopImmediatePropagation();setFix(false)}},true);
/* IMP-218 (WIN-1): Esc סוגר את חלון העריכה של משימה גם כשהמיקוד לא בתוך החלון (למשל אחרי לחיצה על רקע הדף) – כמו Esc בתוך החלון.
   לא כשפתוח חלון אחר (יומן, קוד, תפריט "עוד", שאלה ל-Claude), ולא כשהמיקוד בשדה אחר מחוץ לחלון */
document.addEventListener('keydown',e=>{
  if(e.key!=='Escape'||e.defaultPrevented||e.cancelBubble||!openId) return;
  const a=document.activeElement;
  if(a&&a.closest&&a.closest('.editor,input,textarea,select,[contenteditable="true"],.ccard,.cmd,#ai,.logwin,.toast')) return;
  for(const id of ['logwin','codewin','more-pop']){const w=document.getElementById(id); if(w&&!w.hidden) return}
  if(typeof askOpenId!=='undefined'&&askOpenId) return;
  if(!document.querySelector('.editor')) return;
  const id=openId; openId=null; actsOpen.delete(id); render();
},true); /* בשלב הלכידה – לפני שחלון אחר נסגר באותו Esc */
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
/* סימון רכיבים שהשתנו בגרסה הזו */
function chgOff(){try{return localStorage.getItem('chg-off-'+APP_VERSION)==='1'}catch(_){return false}}
/* S-144: מזהה השיפור מוצג IMP- (I-040D.2); S-N נשאר שם נוסף */
const toImp=x=>String(x||'').replace(/\bS-(\d+)/g,'IMP-$1');
function chgMap(){const c=CHANGED[APP_VERSION]; if(!c) return {}; const m={}; if(Array.isArray(c)){c.forEach(id=>m[id]=toImp(CHANGED_S[APP_VERSION]));return m} for(const k in c) m[k]=toImp(c[k]); return m}
function cidName(id){const x=CIDS.find(c=>c[1]===id); if(x) return x[2]; const y=BYLABEL.find(c=>c[2]===id); return y?y[3]:''}
let chgLayer=null, chgSig='';
function drawChgTags(off){
  if(!chgLayer){chgLayer=document.createElement('div');chgLayer.id='chg-layer';chgLayer.setAttribute('aria-hidden','true');document.body.append(chgLayer)}
  const m=chgMap(); const items=[];
  if(!off) document.querySelectorAll('.cid-chg').forEach(e=>{const r=e.getBoundingClientRect(); if(!r.width&&!r.height) return; const sid=m[e.dataset.cid]; if(!sid) return;
    items.push([sid,Math.round(r.top+scrollY-10),Math.round(r.left+scrollX-4)])});
  const sig=JSON.stringify(items); if(sig===chgSig) return; chgSig=sig;
  chgLayer.replaceChildren(...items.map(([t,top,left])=>{const d=document.createElement('span');d.className='chgtag';d.textContent=t;d.style.top=Math.max(0,top)+'px';d.style.left=Math.max(0,left)+'px';return d}));
  chgLayer.querySelectorAll('.chgtag').forEach(d=>{const o=d.getBoundingClientRect().right-document.documentElement.clientWidth+2;if(o>0)d.style.left=Math.max(0,parseFloat(d.style.left)-o)+'px'}); /* S-185: תג שיוצא מהמסך (למשל על הלשונית בקצה) נכנס פנימה */
}
function goChanged(id){
  const els=[...document.querySelectorAll('[data-cid="'+id+'"]')].filter(e=>{const r=e.getBoundingClientRect();return r.width||r.height});
  if(!els.length){toast(id+' '+cidName(id)+' לא מוצג עכשיו. הוא נמצא בחלון או בלשונית שסגורים כרגע.');return}
  const e=els[0]; e.scrollIntoView({behavior:'smooth',block:'center'}); e.classList.add('chg-flash'); setTimeout(()=>e.classList.remove('chg-flash'),1600);
}
function markChanged(){
  const m=chgMap(); const ids=Object.keys(m); const bar=document.getElementById('chg-banner'); const off=chgOff()||!ids.length;
  document.querySelectorAll('[data-cid]').forEach(e=>e.classList.toggle('cid-chg',!off&&ids.includes(e.dataset.cid)));
  if(bar){bar.hidden=off; if(!off&&!bar.dataset.done){bar.dataset.done='1';
    const parts=[el('span',{},'בגרסה '+APP_VERSION+(CHANGED_S[APP_VERSION]?' ('+toImp(CHANGED_S[APP_VERSION])+')':'')+' השתנו (לחיצה מובילה לרכיב):')];
    ids.forEach((id,i)=>{parts.push(el('button',{class:'chglink',type:'button',title:'הצג את הרכיב',onclick:()=>goChanged(id)},id+' '+cidName(id)+(m[id]?' ('+m[id]+')':'')));});
    parts.push(el('button',{class:'chgoff',type:'button',onclick:()=>{try{localStorage.setItem('chg-off-'+APP_VERSION,'1')}catch(_){};bar.hidden=true;markChanged()}},el('span',{'aria-hidden':'true'},'✕'),'כבה סימון'));
    bar.replaceChildren(...parts)}}
  requestAnimationFrame(()=>drawChgTags(off));
}
addEventListener('resize',()=>{chgSig='';markChanged()});
tagCids();

})();
