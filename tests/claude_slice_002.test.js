// CLAUDE-SLICE-002: בדיקה קטנה שמחרוזת הגרסה (APP_VERSION) קיימת, בלי דפדפן. הרצה: node tests/claude_slice_002.test.js
const fs=require('fs'),path=require('path');
const src=fs.readFileSync(path.join(__dirname,'..','src','js','12-fixmode.js'),'utf8');
const m=src.match(/^const APP_VERSION=(\d+);/m);
const cases=[
 ['APP_VERSION מוגדר ב-src/js/12-fixmode.js',!!m,true],
 ['APP_VERSION הוא מספר חיובי',!!m&&Number(m[1])>0,true],
];
let bad=0;
for(const [name,got,want] of cases){
  const ok=got===want;
  if(!ok) bad++;
  console.log((ok?'✓ ':'✗ ')+name+(ok?'':' (קיבלנו '+got+', ציפינו '+want+')'));
}
if(m) console.log('גרסה: '+m[1]);
process.exit(bad?1:0);
