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
const APP_VERSION=291;
const APP_SEMVER='0.30.0'; /* D-047 (היזם 23/12): המספר החדש MAJOR.MINOR.PATCH. בכל שחרור משנים אותו יחד עם APP_VERSION: MINOR ביכולת חדשה, PATCH בתיקון */
/* S-172: יומן השיפורים מתוך הקוד, מהחדש לישן; "העתק קוד" (I-040D.6, I-040A.9) */
(function(){
 /* ו2 (בקשת היזם 22/12): מסך "יומן שיפורים" הוסר מהכלי. היומן נשאר בקוד (implog-src, src/implog.md) ובמאגר.
    המזהים HDR-44, HDR-46, HDR-48, BOX-39, BOX-40 ו-WIN-7 הוסרו ולא יינתנו שוב (I-040B.1) */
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
 /* S-187: תפריט "⚙️ עוד" – נפתח בלחיצה, נסגר בלחיצה נוספת, בלחיצה מחוץ לו, ב-Esc או אחרי בחירה */
 const mb=document.getElementById('more-btn'), mp=document.getElementById('more-pop');
 const setMore=on=>{mp.hidden=!on; mb.setAttribute('aria-expanded',String(on)); mb.querySelector('.fcaret').textContent=on?'▴':'▾'};
 mb.addEventListener('click',e=>{if(document.body.classList.contains('fixmode')) return; e.stopPropagation(); setMore(mp.hidden)});
 mp.addEventListener('click',e=>{if(document.body.classList.contains('fixmode')) return; if(e.target.closest('button')) setMore(false)});
 document.addEventListener('click',e=>{if(!mp.hidden&&!e.target.closest('.moremenu')) setMore(false)});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!mp.hidden){setMore(false);mb.focus()}});
 const cw=document.getElementById('codewin'), cb=document.getElementById('codebox');
 document.getElementById('codewin-x').addEventListener('click',()=>{cw.hidden=true});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!cw.hidden)cw.hidden=true});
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
 /* ח5 (PR 42 במאגר הקודם; בקשת היזם 15/12 "לבנות עכשיו"): "🗜 הקטן ושלח לדרייב" – לתמונה מצורפת שהגיבוי סימן big.
    התמונה מוקטנת בדפדפן לעותק JPEG עד FB_MAX ונשלחת לתיקיית הקבצים. הקובץ שבמשימה לא משתנה; ב-meta/filebackup נרשם ok, shrunk והגודל המקורי */
 window.shrinkToDrive=async function(f,num){
  const raw=f.name||'קובץ', nm='\u2068'+raw+'\u2069'; /* בדיקת השימושיות: בהודעות השם בבידוד כיוון, כדי שהסיומת והגודל לא יתחלפו במקום. בשם הקובץ בדרייב – השם בלי תווים נסתרים (סבב 2) */
  let m=null; try{m=await window.claude?.use?.('mcp')}catch(_){} if(!m){toast('החיבור לדרייב לא זמין כאן. אפשר להעלות את "'+nm+'" לדרייב ידנית.');return false}
  toast('מקטין את "'+nm+'"…');
  let img=null; try{img=await createImageBitmap(await blobOf(f))}catch(_){toast('לא הצלחתי לפתוח את "'+nm+'" כתמונה. אפשר להעלות אותו לדרייב ידנית.');return false}
  const side=Math.max(img.width,img.height)||1; let lim=Math.min(side,3000), q=0.85, out=null;
  for(let i=0;i<10;i++){
   const k=lim/side, c=document.createElement('canvas'); c.width=Math.max(1,Math.round(img.width*k)); c.height=Math.max(1,Math.round(img.height*k));
   const x=c.getContext('2d'); x.fillStyle='#fff'; x.fillRect(0,0,c.width,c.height); x.drawImage(img,0,0,c.width,c.height);
   out=await new Promise(ok=>c.toBlob(ok,'image/jpeg',q));
   if(out&&out.size<=FB_MAX) break;
   if(q>0.6) q=Math.round((q-0.1)*100)/100; else lim=Math.round(lim*0.8);
  }
  if(img.close) img.close();
  if(!out||out.size>FB_MAX){toast('לא הצלחתי להקטין את "'+nm+'" מתחת ל-3 מגה. אפשר להעלות אותו לדרייב ידנית.');return false}
  const b64=await new Promise((ok,no)=>{const r=new FileReader(); r.onload=()=>ok(String(r.result).split(',')[1]||''); r.onerror=no; r.readAsDataURL(out)});
  /* בדיקת שמירת הנתונים (#14 7959951571): אותה נעילה כמו הגיבוי האוטומטי (fileBackup), לפני השליחה לדרייב ולפני הקריאה והכתיבה של meta/filebackup.
     כך גיבוי שרץ באותו זמן לא כותב מעל הרישום של העותק המוקטן, ולא נוצר עותק כפול בדרייב */
  const ref=Store.doc('meta','filebackup');
  if(typeof ref.acquire==='function'){let got=false;
   for(let i=0;i<3&&!got;i++){try{const r=await ref.acquire({holder:FB_HOLDER,ttlMs:120000}); got=!!(r&&r.acquired)}catch(_){} if(!got) await new Promise(ok=>setTimeout(ok,2000))}
   if(!got){toast('הגיבוי האוטומטי של הקבצים רץ עכשיו. נסה שוב בעוד שתי דקות.');return false}}
  const title='#'+(num||'')+' – '+raw.replace(/\.[^.]+$/,'')+' (מוקטן).jpg';
  let res; try{res=await m.callTool('Google Drive','create_file',{title,base64Content:b64,contentMimeType:'image/jpeg',disableConversionToGoogleType:true,parentId:FILES_FOLDER},{cache:false})}
  catch(e){toast('השליחה לדרייב לא הצליחה ('+String((e&&(e.code||e.message))||e).slice(0,60)+'). נסה שוב מאוחר יותר.');return false}
  let rec={};
  try{const d=Store.data(await ref.get()); rec=(d&&d.files)||{}}catch(_){rec={...fbRec}}
  rec[f.id]={...(rec[f.id]||{}),num:num||null,name:f.name||null,orig:f.size||null,size:out.size,st:'ok',shrunk:true,drive:driveIdOf(res),at:new Date().toISOString()};
  /* ביקורת GPT (#14 7960289622): כשל בשמירת הרישום לא מדווח כהצלחה. העותק כבר בדרייב, ולכן בזיכרון הקובץ מסומן כמגובה (כדי שלא יישלח שוב עכשיו), וההודעה אומרת מה לא נשמר */
  let saved=true; try{await Store.set('meta','filebackup',{files:rec,last:new Date().toISOString()})}catch(_){saved=false}
  fbRec=rec; if(!busy()) render();
  /* שורת הגיבוי במסך הראשון מתעדכנת מיד, גם כשחלון המשימה פתוח */
  {const lb=document.getElementById('last-backup'); if(lb) lb.textContent=bkLabel()+(bkLabel()?bigNote():'');}
  if(!saved){toast('עותק מוקטן של "'+nm+'" נשלח לדרייב, אבל הרישום שלו בכלי לא נשמר. אין צורך לשלוח שוב. אם אחרי רענון כתוב שוב "לא בגיבוי", העותק כבר בתיקיית הקבצים בדרייב.'); return true}
  toast('עותק מוקטן ('+'\u2068'+fileSz(out.size)+'\u2069'+') של "'+nm+'" נשמר בדרייב. הקובץ במשימה לא השתנה.'); return true;
 };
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
  for(const id of ['codewin','more-pop']){const w=document.getElementById(id); if(w&&!w.hidden) return}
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
/* ו1 (T130; היזם 22/12 01:17: "אני לא צריך גם את התיבה מה השתנה, אני לא עוקב אחרי זה, ממילא הכל נמצא במאגר"):
   סימון השינויים הוסר – התיבה "בגרסה N השתנו", "כבה סימון", המסגרות והתגיות. CHANGED ו-CHANGED_S נשארים כרישום (T67), ולא מוצגים.
   מספר הגרסה מוצג בצניעות בתפריט "⚙️ עוד" (HDR-73), כדי שאפשר יהיה לדעת איזו גרסה רצה */
{const v=document.getElementById('more-ver'); if(v) v.textContent='גרסה '+APP_SEMVER+' ('+APP_VERSION+')';} /* D-047: המספר הישן נשאר כשם נוסף */
tagCids();

})();
