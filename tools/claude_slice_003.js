// CLAUDE-SLICE-003: חיתוך מחרוזת בטוח. לא נטען בכלי; כלי עזר עם בדיקה (tests/claude_slice_003.test.js).
// safeTruncate(s, max, suffix):
// - null או undefined → ''; ערך שאינו מחרוזת הופך למחרוזת.
// - max שלילי, לא מספרי או לא סופי → 0; מספר עשרוני מעוגל כלפי מטה.
// - סופרים "תווים כפי שרואים אותם" (אשכולות גרפמות, עם Intl.Segmenter), כך שאימוג'י,
//   אימוג'י מורכב (ZWJ) או אות עם ניקוד לא נחתכים באמצע. בלי Intl.Segmenter – לפי נקודות קוד.
// - suffix (ברירת מחדל ריקה) נוסף רק כשבאמת חתכנו, ונכנס בתוך max.
'use strict';
function units(s){
  if(typeof Intl!=='undefined'&&typeof Intl.Segmenter==='function'){
    return Array.from(new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(s),x=>x.segment);
  }
  return Array.from(s);
}
function safeTruncate(s,max,suffix){
  if(s===null||s===undefined) return '';
  const str=String(s);
  let n=Number(max);
  n=Number.isFinite(n)&&n>0?Math.floor(n):0;
  const u=units(str);
  if(u.length<=n) return str;
  const suf=suffix==null?'':String(suffix);
  const su=units(suf);
  if(su.length>=n) return u.slice(0,n).join('');
  return u.slice(0,n-su.length).join('')+suf;
}
if(typeof module!=='undefined') module.exports={safeTruncate};
