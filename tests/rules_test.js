// T91 (IMP-321): בדיקות מהירות לכללי התאריכים והחזרה (src/js/01-rules.js), בלי דפדפן. הרצה: node tests/rules_test.js
const fs=require('fs'),path=require('path');
const RULES=new Function(fs.readFileSync(path.join(__dirname,'..','src','js','01-rules.js'),'utf8')+';return RULES')();
const cases=[
 ['חודשי: 31 בינואר → 28 בפברואר (שנה רגילה)',RULES.addInterval('2027-01-31','monthly'),'2027-02-28'],
 ['חודשי: 31 בינואר → 29 בפברואר (שנה מעוברת)',RULES.addInterval('2028-01-31','monthly'),'2028-02-29'],
 ['שנתי: 29 בפברואר → 28 בפברואר',RULES.addInterval('2028-02-29','yearly'),'2029-02-28'],
 ['שבועי: שבוע קדימה, גם מעבר שנה',RULES.addInterval('2026-12-28','weekly'),'2027-01-04'],
 ['תאריך קבוע: יום 31 חוזר ל-31 אחרי פברואר',RULES.nextDue({repeat:'monthly',due:'2027-02-28',repeat_day:31},'2027-02-28'),'2027-03-31'],
 ['תאריך קבוע: משימה באיחור קופצת למועד הבא אחרי היום',RULES.nextDue({repeat:'weekly',due:'2026-11-30'},'2026-12-13'),'2026-12-14'],
 ['תאריך קבוע: בלי due – מהיום',RULES.nextDue({repeat:'monthly'},'2026-12-13'),'2027-01-13'],
 ['מיום הביצוע: תוקף שנה, תזכורת 30 יום לפני',JSON.stringify(RULES.nextCycle({repeat:'yearly',repeat_mode:'done',lead_days:30},'2026-12-13')),JSON.stringify({due:'2027-11-13',period_end:'2027-12-13'})],
 ['מיום הביצוע: תזכורת שיוצאת היום או קודם – מחר',JSON.stringify(RULES.nextCycle({repeat:'weekly',repeat_mode:'done',lead_days:7},'2026-12-13')),JSON.stringify({due:'2026-12-14',period_end:'2026-12-20'})],
 // IMP-328 (GPT-003 ממצאים 1–2): סוג חזרה לא מוכר – בלי לולאה; מבנה ישן מתורגם; 29.2 נשמר בשנתי
 ['חזרה לא מוכרת: המועד לא זז (בלי לולאה)',RULES.nextDue({repeat:'daily',due:'2026-12-01'},'2026-12-13'),'2026-12-01'],
 ['חזרה ריקה במבנה: המועד לא זז',RULES.nextDue({repeat:{every:'x'},due:'2026-12-01'},'2026-12-13'),'2026-12-01'],
 ['מבנה ישן {every:month} = חודשי',RULES.nextDue({repeat:{every:'month'},due:'2026-12-05'},'2026-12-13'),'2027-01-05'],
 ['שנתי עם repeat_day: 29.2 → 28.2 (רגילה)',RULES.nextDue({repeat:'yearly',due:'2028-02-29',repeat_day:29},'2028-02-29'),'2029-02-28'],
 ['שנתי עם repeat_day: 28.2.2031 → 29.2.2032 (מעוברת)',RULES.nextDue({repeat:'yearly',due:'2031-02-28',repeat_day:29},'2031-02-28'),'2032-02-29'],
 ['תאריך ישן מאוד: נגמר',RULES.nextDue({repeat:'weekly',due:'1900-01-01'},'2026-12-13')>'2026-12-13'?'ok':'x','ok'],
 ['ימים: מעבר חודש',RULES.plusDays('2026-12-31',1),'2027-01-01'],
 // IMP-322: סוג, הצעד הבא, עדכון אחרון (כרטיס ומסך ראשון)
 ['סוג: שלב פעיל "לבדוק..." = מעקב',RULES.kindOf({stages:[{text:'שלחתי',done_at:'x'},{text:'לבדוק תשובה'}]}),'follow'],
 ['סוג: ענף פתוח בלי שלבים = מעקב',RULES.kindOf({branches:[{title:'א'}]}),'follow'],
 ['סוג: חוזרת = תזכורת',RULES.kindOf({repeat:'monthly'}),'rem'],
 ['סוג: רגילה',RULES.kindOf({}),'task'],
 ['הצעד הבא: השלב הפעיל',RULES.nextStep({stages:[{text:'א',done_at:'x'},{text:'ב'}]}),'ב'],
 ['הצעד הבא: ענף שמחכה לי קודם',RULES.nextStep({branches:[{title:'בנק',wait:'תשובה'},{title:'ביטוח',me:true,missing:'טופס'}]}),'ביטוח: טופס'],
 ['הצעד הבא: אין',RULES.nextStep({}),''],
 ['עדכון אחרון: השורה האחרונה שאינה ריקה',RULES.lastNote({notes:'1.12 – התקשרתי\n\n5.12 – שלחו טופס  \n'}),'5.12 – שלחו טופס'],
 // IMP-334 (EDT-90): אזהרת סיסמה – מסמן מילה כמו "סיסמה" וצירוף שנראה כמו סיסמה; לא מסמן מספרי הזמנה, מעקב, מיילים וקישורים (ערכים בדויים)
 ['סיסמה: המילה "סיסמה"',RULES.looksSecret('סיסמה לאתר: משהו'),true],
 ['סיסמה: password באנגלית',RULES.looksSecret('Password 1234'),true],
 ['סיסמה: "קוד כניסה"',RULES.looksSecret('קוד כניסה 4455'),true],
 ['סיסמה: אותיות גדולות, קטנות וספרות',RULES.looksSecret('יוסף Test9pass'),true],
 ['סיסמה: אותיות, ספרות וסימן',RULES.looksSecret('הגמ"ח ab12#cd'),true],
 ['לא סיסמה: מספר מעקב (גדולות וספרות)',RULES.looksSecret('מספר מעקב RR123456789IL'),false],
 ['לא סיסמה: מספר הזמנה עם מקפים',RULES.looksSecret('מספר הזמנה 123-4567890-1234567'),false],
 ['לא סיסמה: מייל',RULES.looksSecret('נשלח ל-Test.User9@t.test'),false],
 ['לא סיסמה: קישור',RULES.looksSecret('https://t.test/Login?Ab1=Cd2'),false],
 ['לא סיסמה: עדכון רגיל עם תאריך',RULES.looksSecret('13.12.2026 – התקשרתי, הבטיחו לחזור'),false],
 ['לא סיסמה: מזהה מייל (קטנות וספרות)',RULES.looksSecret('[mail:19ab2c3d4e5f6a7b] – נבדק'),false],
];
let bad=0; for(const [n,got,want] of cases){const ok=got===want; if(!ok) bad++; console.log((ok?'✓ ':'✗ ')+n+(ok?'':' – קיבלתי '+got+', ציפיתי '+want))}
console.log(bad?'נכשלו '+bad:'כל '+cases.length+' עברו'); process.exit(bad?1:0);
