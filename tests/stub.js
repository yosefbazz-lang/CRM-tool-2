(function(){
const D=n=>{const d=new Date();d.setDate(d.getDate()+n);return d.toISOString().slice(0,10)};
const C=[{id:'c1',name:'דוד לוי',kind:'client',phone:'050-0000001'},{id:'c2',name:'משה כהן',phone:'050-0000002',email:'m@test.t'},{id:'c3',name:'גזברות העירייה',phone:'02-0000003'}];
if(window.__nC)for(let i=4;i<4+window.__nC;i++)C.push({id:'c'+i,name:'איש קשר '+i,phone:'050-00000'+String(i).padStart(2,'0'),company:i%3?'חברה '+(i%4):''}); /* IMP-343: רשימה ארוכה לבדיקה */
const T=[];
const W=['לשלוח טופס לבנק','להזמין תיקון מזגן','לחדש ביטוח רכב','לברר החזר מס','לתאם פגישה עם רואה חשבון','לשלם ארנונה','להחליף ספק אינטרנט','לסדר ניירת לשכירות','לבדוק הצעת מחיר לשיפוץ','לקבל אישור מהגזברות','להחזיר מוצר לחנות','לעדכן כתובת בדואר'];
W.forEach((w,i)=>{const t={num:i+1,text:w,status:'open',created:D(-10),due:i%3===0?D(i-4):(i%3===1?D(i):null),contact_ids:i%2?['c2']:['c1','c3'],
 notes:'נוצרה\nשוחחתי בטלפון, מחכים לתשובה',stages:[{text:'להתקשר ולברר',done_at:D(-3)},{text:i%4===0?'לבדוק אם התקבלה תשובה':'לשלוח את המסמכים',kind:i%4===0?'follow':undefined,due:D(1)}]};
 if(i%2===0) t.links=[{title:'אתר הבנק',url:'https://t.test/a'},{title:'הטופס',url:'https://t.test/b'}];
 if(i===1||i===0) t.related=['t3'];
 if(i===4) {t.branches=[{id:'b1',title:'קרובה א',wait:'מחכה לגזברית',for:'c1',due:D(2)}]; t.stages=[]}
 if(i===5) t.repeat={every:'month'};
 if(i===2) t.deadline=D(3);
 if(i===3) t.files=[{id:'asfile000000000000000000000001',name:'חשבונית.pdf',type:'application/pdf',size:245000}];
 if(i===3&&window.__imgFile) t.files=[{id:'asfile000000000000000000000001',name:'צילום.png',type:'image/png',size:3400000}]; /* ח5: תמונה גדולה לבדיקת "🗜 הקטן ושלח לדרייב" */
 T.push({id:'t'+i,...t})});
T.push({id:'tin',num:20,text:'משימה חדשה למיון',status:'inbox',created:D(0)});
/* בדיקת פריסה (tests/layout.py): window.__heavy – כמות נתונים כמו בכלי האמיתי (כ-30 אנשי קשר וכ-40 משימות), שמות ונושאים ארוכים, חברה, תפקיד ומחלקה. נתונים בדויים בלבד */
if(window.__heavy){
 const FN=['אברהם','יצחק','יעקב','שרה','רבקה','רחל','לאה','מנחם מנדל','חיים','אליעזר','שמואל','דבורה','נחמה','בנימין','יהושע'],LN=['רוזנברג','בן חיים','פרידמן-גולדשטיין','כהן','לוי','אדלר','וייסמן','שטרן','בירנבאום','קליין'];
 const CO=['משרד עורכי דין גולדברג, שפירא ושות׳','חברת הביטוח המאוחדת','עיריית ירושלים – אגף הגבייה','בנק לדוגמה, סניף מרכז העיר','ספק אינטרנט ארצי'],RO=['מנהלת תיקי לקוחות','רכז גבייה','סוכן ביטוח בכיר','פקיד קבלת קהל','מנהל סניף'],DP=['מחלקת תביעות רכב','שירות לקוחות עסקיים','גבייה ואכיפה'];
 for(let i=0;i<28;i++){const org=i%5===4; C.push({id:'h'+i,name:org?CO[i%CO.length]+(i%2?' · '+DP[i%DP.length]:''):FN[i%FN.length]+' '+LN[i%LN.length],kind:i%9===0?'client':undefined,org:org||undefined,
  company:org?CO[i%CO.length]:(i%3?CO[i%CO.length]:''),role:i%2?RO[i%RO.length]:'',department:i%4===1?DP[i%DP.length]:'',phones:['05'+(i%9)+'-000'+String(1000+i).slice(1)].concat(i%3===0?['02-0000'+String(100+i).slice(1)]:[]),
  email:i%2?'person'+i+'@long-domain-example.test':undefined,site:i%4===0?'https://www.example-long-website-name.test/contact':undefined})}
 const LT=['לברר מול חברת הביטוח למה לא התקבל עדיין ההחזר על תיקון הרכב מחודש שעבר ולבקש מספר פנייה','לחדש את המנוי','להגיש ערעור על חיוב הארנונה לשנה הקודמת כולל כל המסמכים והאישורים הנדרשים מהעירייה','לתאם פגישה','לשלוח לרואה החשבון את כל הקבלות של השנה לצורך הדוח השנתי','לבדוק'];
 for(let i=0;i<30;i++){const t={id:'hx'+i,num:100+i,text:LT[i%LT.length]+(i>5?' '+(i+1):''),status:'open',created:D(-20+i%7),due:i%4===0?D(i%9-4):(i%4===1?D(i%11):null),
  contact_ids:['h'+(i%28),'h'+((i*7+3)%28)].concat(i%5===0?['h'+((i+11)%28),'c1']:[]),notes:'נוצרה\nשוחחתי עם הנציג שהבטיח לחזור אליי תוך שלושה ימי עסקים, ועדיין לא חזר. ביקשתי שיתעדו את השיחה במערכת.',
  stages:[{text:'להתקשר למחלקת השירות ולבקש לדבר עם מנהל המשמרת',done_at:D(-2)},{text:i%3?'לשלוח את כל המסמכים במייל ולוודא שהתקבלו':'לבדוק אם התקבלה תשובה בכתב',kind:i%3?undefined:'follow',due:D(1+i%4)}]};
  if(i%3===0) t.links=[{title:'הטופס המקוון באתר הרשמי',url:'https://t.test/form-with-a-very-long-address/step-1'},{title:'אזור אישי',url:'https://t.test/p'}];
  if(i%4===2) t.files=[{id:'asfile0000000000000000000000'+String(10+i).slice(-2),name:'מסמך סרוק עם שם ארוך מאוד '+i+'.pdf',type:'application/pdf',size:1245000}];
  if(i%6===1) t.related=['hx'+((i+1)%30),'t3'];
  if(i%7===3){t.branches=[{id:'hb'+i,title:'בירור מול המחלקה המשפטית',wait:'מחכה לתשובה בכתב',for:'h'+(i%28),due:D(2)}]}
  if(i%10===5) t.repeat={every:'month'};
  if(i%5===2) t.stages.push({text:'לקבל אישור סופי בכתב',due:D(8)}); /* משימה עם יותר משלב פתוח אחד (מעבר הלחיצות: "✓ השלב בוצע") */
  T.push(t)}
}
/* פער 1: מאגר ריק לתרגיל שחזור מלא (T114) */
if(window.__emptyDB){T.length=0;C.length=0}
const LS={};
window.__remote=(name,id,patch)=>{const a=name==='tasks'?T:C; const x=a.find(y=>y.id===id); if(x) Object.assign(x,patch); (LS[name]||[]).forEach(f=>f())};
window.__all=name=>JSON.parse(JSON.stringify(name==='tasks'?T:C)); /* מעבר הלחיצות: בדיקת מה שנשמר */
window.__get=(name,id)=>{const x=(name==='tasks'?T:C).find(y=>y.id===id); return x?JSON.parse(JSON.stringify(x)):null};
const OC={},BKS=new WeakSet();
/* פער 3: מצב משותף – כמה לשוניות (דפים) על אותו מונה מספרים, דרך window.__sdb שהבדיקה חושפת; כולל נעילה קצרה (acquire) כמו באחסון */
function sharedDoc(id){const S=window.__sdb; return {id,
 get:async()=>{const v=await S('get',id,null); return v?{exists:true,id,data:()=>v}:{exists:false,id,data:()=>null}},
 set:async d=>{if(window.__failSet&&window.__failSet('meta',id,d)) throw {code:'test_fail'}; await S('set',id,d)},
 update:async d=>{await S('update',id,d)}, delete:async()=>{await S('delete',id,null)},
 acquire:async o=>await S('acquire',id,o)}}
/* meta: מספרים נשמרים כמו באחסון; מסמך הגיבוי של הבדיקה נבנה מחדש מ-window.__bk בכל פנייה (בדיקות שמשנות אותו באמצע) */
function metaDocs(){const m=OC.meta=OC.meta||[{id:'numbers',last_num:20}]; const k=m.findIndex(x=>BKS.has(x)); if(k>=0) m.splice(k,1);
 if(window.__bk&&!m.some(x=>x.id==='backup')){const o={id:'backup',last:window.__bk,...(window.__bkVia===null?{}:{via:window.__bkVia||'drive'})}; BKS.add(o); m.push(o)} return m}
function coll(name){const data=name==='tasks'?T:name==='contacts'?C:name==='meta'?metaDocs():(OC[name]=OC[name]||[]);
 const snap=()=>({docs:data.map(x=>({id:x.id,data:()=>{const {id,...r}=JSON.parse(JSON.stringify(x));return r}}))});
 /* IMP-345: כתיבה למשימות ולאנשי קשר נשמרת גם בנתוני הבדיקה, ו-window.__remote מדמה עדכון ממקור אחר (מייל / חלון אחר) */
 const mem=true; /* פער 4: כל אוסף שומר את מה שנכתב אליו, כמו האחסון */
 return {onSnapshot(f){(LS[name]=LS[name]||[]).push(()=>f(snap()));setTimeout(()=>f(snap()),0);return()=>{}},doc(id){id=id||('n'+Math.random().toString(36).slice(2,8)); if(name==='meta'&&window.__sdb) return sharedDoc(id); return{id,...(window.__acquire?{acquire:async o=>window.__acquire(name,id,o)}:{}) /* ח5: נעילה תפוסה בבדיקה */,get:async()=>{const x=data.find(y=>y.id===id); return x?{exists:true,id,data:()=>{const {id:_i,...r}=JSON.parse(JSON.stringify(x));return r}}:{exists:false,id,data:()=>null}},set:async(d)=>{if(window.__failSet&&window.__failSet(name,id,d)) throw {code:'test_fail'}; (window.__w=window.__w||[]).push(['set',name,id,d]); if(mem){const k=data.findIndex(x=>x.id===id); const o={id,...JSON.parse(JSON.stringify(d))}; if(k>=0) data[k]=o; else data.push(o)}},update:async(d)=>{if(window.__failUpd&&window.__failUpd(name,id,d)) throw {code:'test_fail'}; (window.__w=window.__w||[]).push(['update',name,id,d]); if(mem){const x=data.find(y=>y.id===id); if(x) Object.assign(x,JSON.parse(JSON.stringify(d)))}},delete:async()=>{if(window.__failDel&&window.__failDel(name,id)) throw {code:'test_fail'}; (window.__w=window.__w||[]).push(['delete',name,id]); if(mem){const k=data.findIndex(x=>x.id===id); if(k>=0) data.splice(k,1)}}}}}} /* פער 4 בסקירה: get מחזיר את מה שנשמר, delete מוחק באמת (כמו האחסון) */
window.claude={use:async k=>k==='db'?{collection:coll}:k==='downloads'?(window.__dlOn?{save:async o=>{(window.__dl=window.__dl||[]).push(o)}}:null):k==='sample'?(window.__sample||null):k==='mcp'?(window.__mcp||null):k==='assets'?{upload:async(b,o)=>({id:'as'+Math.random().toString(36).slice(2,12),url:'/_blob/x',sizeBytes:b.size,contentType:(o&&o.type)||b.type})}:null};
})();
