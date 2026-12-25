"""בונה עותק הדגמה של הכלי עם נתוני בדיקה בלבד: python3 tools/make_demo.py  ->  demo/demo.html
פותחים את demo/demo.html בכל דפדפן. שינויים לא נשמרים. בלי שמות אמיתיים."""
import os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB=open(os.path.join(R,'tests','stub.js'),encoding='utf-8').read()
H=open(os.path.join(R,'index.html'),encoding='utf-8').read().replace('<script id="src0-s">','<script>'+STUB+'</script><script id="src0-s">',1)
banner='<div style="background:#fff3c4;color:#5a4500;padding:8px 12px;font:600 14px sans-serif;text-align:center;direction:rtl">עותק הדגמה – נתוני בדיקה בלבד. שינויים לא נשמרים.</div>'
H=H.replace('<body>','<body>'+banner,1)
# פיילוט (#14 שלב 3): מזהה תיקיית הגיבוי האישית לא יוצא לעותק שמשותף. הקריאה ל-Drive עוברת דרך
# כלי החיבור של המארח, ולכן בעותק עצמאי היא ממילא אינה זמינה – כאן רק מסירים את המזהה מהקובץ.
FOLDER=re.compile(r"((?:BK_FOLDER|FILES_FOLDER)\s*=\s*')[A-Za-z0-9_-]{20,}(')")
H=FOLDER.sub(r'\1\2',H)
assert not FOLDER.search(H),'מזהה תיקייה נשאר בעותק ההדגמה'
# 15/12/2026: היומן נוקה משמות אמיתיים, ולכן כאן אין יותר רשימת שמות להחלפה. אם נכנס שם אמיתי ליומן – מוחקים אותו מהיומן.
os.makedirs(os.path.join(R,'demo'),exist_ok=True)
open(os.path.join(R,'demo','demo.html'),'w',encoding='utf-8').write(H)
print('demo/demo.html')
