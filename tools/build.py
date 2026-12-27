"""בונה את index.html מקובצי המקור שב-src/:  python3 tools/build.py
אל תערוך את index.html ישירות – ערוך את src/ והרץ את זה. --check: בודק ש-index.html תואם (ל-CI)."""
import os,sys,json
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S=os.path.join(R,'src')
T=open(os.path.join(S,'template.html'),encoding='utf-8').read()
# הקוד: src/js/ – קובץ לכל נושא, מחוברים בסדר הקבוע הזה (RMG-65). קובץ חדש – להוסיף כאן, במקומו.
JS=['00-start.js','01-text.js','01-rules.js','01-store.js','02-data.js','03-stages.js','04-contacts.js','04-contact-form.js','05-task-boxes.js','06-task-card.js',
    '07-task-editor.js','08-screens.js','09-command.js','10-claude.js','11-mail.js','11-versions.js','12-cids.js','12-log.js','12-fixmode.js']
have=sorted(f for f in os.listdir(os.path.join(S,'js')) if f.endswith('.js'))
assert have==sorted(JS),'src/js/ לא תואם לרשימה ב-build.py: '+str(sorted(set(have)^set(JS)))
APP=''.join(open(os.path.join(S,'js',n),encoding='utf-8').read() for n in JS)
for name in ['style-base.css','style-main.css','implog.md','app.js']:
    mark='{{%s}}'%name; assert T.count(mark)==1,mark
    T=T.replace(mark,APP if name=='app.js' else open(os.path.join(S,name),encoding='utf-8').read())
# SRC0: עותק של ההערה שבראש הקובץ (כרטיס העבודה), נבנה תמיד מחדש
head=T[:T.index('-->')+3]
enc=json.dumps(head,ensure_ascii=False).replace('<','\\u003c')
i=T.index('const SRC0=')+len('const SRC0='); j=T.index('+document.documentElement.outerHTML',i)
T=T[:i]+enc+T[j:]
out=os.path.join(R,'index.html')
if '--check' in sys.argv:
    cur=open(out,encoding='utf-8').read()
    if cur!=T: print('index.html לא תואם ל-src/. הרץ: python3 tools/build.py'); sys.exit(1)
    print('index.html תואם ל-src/ ✓'); sys.exit(0)
open(out,'w',encoding='utf-8').write(T); print('index.html נבנה')
