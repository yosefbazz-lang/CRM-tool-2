/* ---------- text matching ---------- */
const norm=s=>(s||'').toLowerCase().replace(/["'״׳`]/g,'').replace(/\s+/g,' ').trim();
const taskMatch=(t,q,n)=>(/^\d+$/.test(n)&&String(t.num)===n)||norm(t.text+' '+(t.list||'')+' '+(t.notes||'')+' '+(t.details||'')+' '+(t.branches||[]).map(b=>[b.title,b.for,b.wait,b.missing,...(b.log||[])].join(' ')).join(' ')).includes(q);
const TITLES=new Set(['עוד','דר','רב','הרב','מר','גב','פרופ','רו״ח','רוח']);
const digits=x=>(x||'').replace(/\D/g,'');
/* S-146: טלפונים ודוא"ל נוספים – phone/email נשארים ראשיים; הנוספים ב-phones/emails: [{v,label}] */
const CLABELS=['כללי','נייד','משרד','אחר'];
const xList=a=>Array.isArray(a)?a.filter(x=>x&&String(x.v||'').trim()):[];
const allPhones=c=>[c.phone?{v:c.phone,label:''}:null,...xList(c.phones)].filter(Boolean);
const allEmails=c=>[c.email?{v:c.email,label:''}:null,...xList(c.emails)].filter(Boolean);
/* IMP-316: strict (טופס איש קשר) – אותו שם חוסם רק כשגם החברה והמחלקה זהות; טלפון/דוא"ל זהה – findSoftDup (אזהרה, לחיצה שנייה שומרת) */
function findDupContact(d,exceptId,strict){
  const n=norm(d.name);
  if(strict){const k=x=>norm(x||''); return n&&contacts.find(c=>c.id!==exceptId&&norm(c.name)===n&&k(c.company)===k(d.company)&&k(c.department)===k(d.department))||null}
  const phs=allPhones(d).map(x=>digits(x.v)).filter(x=>x.length>=4), ems=allEmails(d).map(x=>String(x.v).trim().toLowerCase()).filter(Boolean);
  return contacts.find(c=>c.id!==exceptId&&((n&&norm(c.name)===n)||allPhones(c).some(x=>phs.includes(digits(x.v)))||allEmails(c).some(x=>ems.includes(String(x.v).trim().toLowerCase()))))||null;
}
/* IMP-320: פוקוס לכפתור אחרי ציור מחדש (היה כתוב שלוש פעמים) */
function focusSoon(sel){setTimeout(()=>{const b=document.querySelector(sel);b&&b.focus()},0)}
function findSoftDup(d,exceptId){
  const phs=allPhones(d).map(x=>digits(x.v)).filter(x=>x.length>=4), ems=allEmails(d).map(x=>String(x.v).trim().toLowerCase()).filter(Boolean);
  return contacts.find(c=>c.id!==exceptId&&(allPhones(c).some(x=>phs.includes(digits(x.v)))||allEmails(c).some(x=>ems.includes(String(x.v).trim().toLowerCase()))))||null;
}
function contactsFor(t){
  const hay=norm(t.text+' '+(t.list||''));
  const ids=t.contact_ids||[];
  /* S-94: רק אנשי קשר שהיזם שייך. בלי זיהוי לפי הטקסט (כאל = שתי מחלקות) */
  return contacts.filter(c=>ids.includes(c.id));
}
/* IMP-358 (BOX-63, היזם 16/12/2026: "...יצרתי איש קשר חדש ואז צירפתי, למרות זאת כשאני נכנס לאיש הקשר לא מופיע משימה קשורה"):
   המשימות של איש קשר – גם משימה שבה הוא רק "מול מי" (vs_id), לא רק ברשימת אנשי הקשר שלה (contact_ids). קריאה בלבד: הנתונים והקישורים לא משתנים */
function taskOfContact(t,c){return !!c&&((t.contact_ids||[]).includes(c.id)||t.vs_id===c.id)}
/* IMP-358 (HDR-4, היזם 16/12: "הקלדתי ... זה כותב לי נמצא איש קשר, למרות שזה מקושר למשימה"): חיפוש מוצא גם משימות של איש קשר שמתאים לחיפוש.
   contactMatch – אילו אנשי קשר מופיעים בתוצאות (שם, טלפון, דוא"ל, חברה, תפקיד; השדות הישנים keys ו-note מוסתרים – לא בחיפוש ולא בהקשר המודל, ראו src/schema.md). taskHit – אילו משימות: לפי הטקסט שלהן, או לפי שם של איש קשר מקושר בלבד.
   אותה בדיקה בשדה היצירה, בחיפוש הראשי וברשימה של "N משימות" – כדי שהמספר והרשימה יהיו זהים */
const contactMatch=(c,q)=>norm([c.name,...allPhones(c).map(x=>x.v),...allEmails(c).map(x=>x.v),c.company,c.role].join(' ')).includes(q);
/* IMP-358 (דוח המבקר על 285): ההרחבה למשימות של איש קשר – רק כשהחיפוש מתאים לשם שלו. התאמה לטלפון, לדוא"ל או להערה הביאה משימות לא קשורות ("53" או "5") */
function taskHit(q,n){const ids=new Set(q?contacts.filter(c=>norm(c.name||'').includes(q)).map(c=>c.id):[]);
  return t=>taskMatch(t,q,n)||(ids.size>0&&((t.contact_ids||[]).some(i=>ids.has(i))||ids.has(t.vs_id)))}

