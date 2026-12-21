/* ---------- mail sync ---------- */
/* מוגן: ג. "עדכן מהמייל עכשיו" (HDR-3) והחיבור לבדיקת המייל – לא לשנות בלי אישור מפורש של היזם (I-040A.8) */
/* IMP-285 (הפרדת התלות בסביבה – שלב 2, "מאשר" 07/12): כל הקשר לבדיקת המייל במקום אחד. MailSync.init() – החיבור (mcp);
   MailSync.run() – מפעיל את המשימה המתוזמנת; MailSync.status() – קורא את meta/mailsync. התנהגות, כפתור והודעות – בלי שינוי.
   כדי לעבור סביבה – מחליפים רק את שלוש הפונקציות האלה */
const MAIL_TRIGGER_ID='trig_01Cr1NiXsa6Jz6kHrHdkyKt2';
const MailSync={mcp:null,
  async init(){try{this.mcp=await window.claude?.use?.('mcp')}catch(_){this.mcp=null} return !!this.mcp},
  run(){return this.mcp.callTool('Claude Code Remote','fire_trigger',{trigger_id:MAIL_TRIGGER_ID,text:'MANUAL RUN: the user pressed the button in the page. In the meta record write mode "manual".'},{cache:false})},
  async status(){const r=await Store.doc('meta','mailsync').get(); return r&&(typeof r.data==='function'?r.data():r)}};
function gotSync(nv){
  syncMeta=nv;
  if(syncBusy&&nv&&nv.last_run&&nv.last_run!==syncPrev&&new Date(nv.last_run)>=new Date(syncStart.getTime()-60000)){
    syncBusy=false; clearInterval(syncTimer);
    const b=document.getElementById('mail-sync'), msg=document.getElementById('mail-sync-msg');
    if(b) b.disabled=false;
    if(msg){msg.hidden=false; msg.textContent=nv.ok===false?'הבדיקה הסתיימה עם שגיאה. נסה שוב, או כתוב לי.':'הבדיקה הסתיימה'+(nv.commands||nv.contact_emails?': '+(nv.commands||0)+' הודעות פקודה, '+(nv.contact_emails||0)+' מיילים מאנשי קשר.':'. לא נמצא משהו חדש.'); setTimeout(()=>{msg.hidden=true},60000)}
  }
  renderBrief();
}
async function pollSync(){
  if(!syncBusy){clearInterval(syncTimer);return}
  if(Date.now()-syncStart.getTime()>12*60000){
    syncBusy=false; clearInterval(syncTimer);
    const b=document.getElementById('mail-sync'), msg=document.getElementById('mail-sync-msg');
    if(b) b.disabled=false; if(msg){msg.hidden=false; msg.textContent='הבדיקה לא דיווחה שסיימה בתוך 12 דקות. אפשר ללחוץ שוב על "עדכן מהמייל עכשיו" בעוד כמה דקות.'}
    renderBrief(); return;
  }
  try{const d=await MailSync.status(); if(d) gotSync(d)}catch(_){}
}
(async()=>{
  if(!await MailSync.init()) return;
  const b=document.getElementById('mail-sync'), msg=document.getElementById('mail-sync-msg');
  b.hidden=false;
  b.addEventListener('click',async()=>{
    b.disabled=true; msg.hidden=false; msg.textContent='מפעיל את הבדיקה…';
    try{
      syncPrev=syncMeta&&syncMeta.last_run||null; syncStart=new Date(); syncBusy=true; renderBrief();
      await MailSync.run();
      msg.textContent='הבדיקה התחילה. היא לוקחת כמה דקות; כשתסתיים השורה "נבדק לאחרונה" תתעדכן כאן לבד.';
      clearInterval(syncTimer); syncTimer=setInterval(pollSync,20000);
    }catch(e){
      const c=e&&e.code; b.disabled=false; syncBusy=false; clearInterval(syncTimer); renderBrief();
      if(c==='not_in_manifest'||c==='blocked_by_policy'){msg.textContent='לא ניתן אישור להפעיל את הבדיקה מהדף. אפשר לאשר שוב בהגדרות ההרשאות של הדף.'}
      else if(c==='server_not_connected'||c==='needs_reauth'){msg.textContent='החיבור של Claude לשירות המשימות המתוזמנות לא פעיל כרגע, ולכן הבדיקה לא הופעלה. נסה שוב מאוחר יותר.'}
      else if(c==='approval_required'){msg.textContent='נדרש אישור. לחץ שוב ואשר.'}
      else msg.textContent='(קוד: '+(c||'לא ידוע')+') הבדיקה לא הופעלה. נסה שוב בעוד רגע. (הבדיקה במייל רצה רק בלחיצה על הכפתור.)';
      if(c&&!/קוד:/.test(msg.textContent)) msg.textContent+=' (קוד: '+c+')';
    }
  });
})();
/* שלב 2, משימה א (Issue #5, D-009): חלון עריכה או טופס איש קשר עם שינוי שלא נשמר – לא מציירים מחדש, גם כשהסמן כבר לא בשדה.
   העדכון שהגיע ברקע לא אובד: "שמור" כותב רק את השדות ששינית (IMP-345), ושדה שהשתנה גם ברקע מקבל הודעה */
/* טופס איש קשר, הוספת קישור בכרטיס ו"מה קרה?" בשלב שנכשל: מסומנים כשמקלידים בהם או משנים בחירה. הסימון לא מתנקה גם אם מחזירים את הטקסט למקור:
   כל עוד הטופס פתוח, עדכון ברקע לא מצייר מחדש (הכיוון הבטוח). טופס חדש שנבנה בציור מחדש מתחיל לא מסומן.
   כשל בבדיקה נחשב "יש שינוי שלא נשמר": עדיף לא לצייר מחדש מאשר למחוק טקסט בשקט */
/* מוגן: ה. השער שמונע ציור מחדש כשיש שינוי שלא נשמר (UNSAVED_FORMS, unsaved, busy) – לא לשנות בלי אישור מפורש של היזם (D-009, טביעה ב-tests/protected.json) */
const UNSAVED_FORMS='.cform,.lkadd,.sfail,.efold'; /* .efold: הריבועים שמתחת לחלון העריכה (אנשי קשר, קישורים, משימות קשורות) – נשמרים רק ב"שמור", ולכן גם הם שינוי שלא נשמר */
['input','change'].forEach(ev=>document.addEventListener(ev,e=>{const f=e.target&&e.target.closest&&e.target.closest(UNSAVED_FORMS);if(f)f._touched=true},true));
const unsaved=()=>[...document.querySelectorAll('.editor,'+UNSAVED_FORMS)].some(b=>{try{return !!(b._touched||(b._dirty&&b._dirty()))}catch(_){return true}});
const busy=()=>{const a=document.activeElement;return !!(a&&a.closest&&a.closest('.editor,.ctside.ed,.ctside .lnrow,.ctside .addpop,.cpanel .lkadd,.cpanel .addpop,.xask,.cform,.sfail,.ai,.cprep,.cnew,.efold .ep-fl,.efold .ep-fr'))||unsaved()}; /* IMP-248 */
render();
(async()=>{
  try{db=await window.claude?.use?.('db')}catch(e){}
  window.claude?.use?.('assets').then(a=>{assetsApi=a||null},()=>{}); /* IMP-239: קבצים מצורפים */
  if(!db){loaded=true;showBanner('השמירה אינה זמינה בתצוגה הזו. מה שתכתוב כאן יימחק בסגירת הדף.');render();return}
  let gotT=false,gotC=false;
  const onErr=()=>{loaded=true;showBanner('החיבור לשמירה נותק. רענן את הדף.');render()};
  NARROW.addEventListener&&NARROW.addEventListener('change',()=>{if(!busy())render()}); /* S-163 */
  /* מוגן: א. טעינת הנתונים מהמאגר – לא לשנות בלי אישור מפורש של היזם (I-040A.8) */
  Store.watch('tasks',snap=>{const o0=openId&&tasks.find(x=>x.id===openId); tasks=snap.docs.map(d=>({id:d.id,...d.data()}));gotT=true;loaded=gotT&&gotC;
    /* IMP-248: במשימה פתוחה, אם השתנו רק הקבצים שלה – בלי render (render מוחק שינויים שלא נשמרו) */
    const o1=openId&&tasks.find(x=>x.id===openId), nf=x=>JSON.stringify({...x,files:0}); if(o0&&o1&&document.querySelector('.efold .fih')&&nf(o0)===nf(o1)&&JSON.stringify(o0.files||null)!==JSON.stringify(o1.files||null)){refreshEditFiles();return}
    if(!busy())render()},onErr);
  Store.watch('meta',snap=>{const d=snap.docs.find(x=>x.id==='mailsync'); const nn=snap.docs.find(x=>x.id==='numbers'); if(nn){const v=Number(nn.data().last_num)||0; if(v>lastNum) lastNum=v} gotSync(d?d.data():null)},()=>{});
  Store.watch('contacts',snap=>{contacts=snap.docs.map(d=>({id:d.id,...d.data()}));gotC=true;loaded=gotT&&gotC;if(!busy())render()},onErr);
})();
