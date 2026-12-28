// CLAUDE-SLICE-003: בדיקות ל-safeTruncate (tools/claude_slice_003.js), בלי דפדפן. הרצה: node tests/claude_slice_003.test.js
const path=require('path');
const {safeTruncate}=require(path.join(__dirname,'..','tools','claude_slice_003.js'));
const cases=[
 ['null → ריק',safeTruncate(null,5),''],
 ['undefined → ריק',safeTruncate(undefined,5),''],
 ['קצרה מהגבול – לא משתנה',safeTruncate('שלום',10),'שלום'],
 ['בדיוק בגבול – לא משתנה',safeTruncate('abc',3),'abc'],
 ['חיתוך רגיל',safeTruncate('abcdef',3),'abc'],
 ['אורך שלילי → ריק',safeTruncate('abc',-2),''],
 ['אורך לא מספרי → ריק',safeTruncate('abc','x'),''],
 ['אורך NaN → ריק',safeTruncate('abc',NaN),''],
 ['אורך Infinity → ריק',safeTruncate('abc',Infinity),''],
 ['אורך עשרוני מעוגל למטה',safeTruncate('abcdef',2.9),'ab'],
 ['אורך כמחרוזת מספרית',safeTruncate('abcdef','4'),'abcd'],
 ['מספר הופך למחרוזת',safeTruncate(12345,3),'123'],
 ['אימוג\'י לא נחתך באמצע',safeTruncate('a😀b',2),'a😀'],
 ['אימוג\'י מורכב (ZWJ) נשאר שלם',safeTruncate('👨‍👩‍👧x',1),'👨‍👩‍👧'],
 ['אות עם ניקוד נשארת שלמה',safeTruncate('שָׁלוֹם',1),'שָׁ'],
 ['סיומת בתוך הגבול',safeTruncate('abcdef',4,'…'),'abc…'],
 ['סיומת רק כשחותכים',safeTruncate('abc',4,'…'),'abc'],
 ['סיומת ארוכה מהגבול – בלי סיומת',safeTruncate('abcdef',1,'...'),'a'],
 ['אין תו בודד חצוי בתוצאה',/[\uD800-\uDBFF](?![\uDC00-\uDFFF])/.test(safeTruncate('😀😀😀',2)),false],
];
let bad=0;
for(const [name,got,want] of cases){
  const ok=got===want;
  if(!ok) bad++;
  console.log((ok?'✓ ':'✗ ')+name+(ok?'':' (קיבלנו '+JSON.stringify(got)+', ציפינו '+JSON.stringify(want)+')'));
}
console.log(bad?bad+' נכשלו':'כל '+cases.length+' הבדיקות עברו');
process.exit(bad?1:0);
