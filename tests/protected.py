# IMP-306 (בדיקת רוחב ה): טביעת אצבע לרכיבים המוגנים (AGENTS §8, א–ד).
# לכל רכיב מוגן – קטע הקוד שלו מתוך index.html, ו-sha256 שלו (בלי רווחים והערות). שינוי בקטע = טביעה אחרת = הבדיקה T79 נכשלת,
# עד שמעדכנים את protected.json, עם מספר ה-IMP שבו היזם כתב "מאשר". כך שינוי ברכיב מוגן לא עובר בשקט.
import re,hashlib,json,sys
def _end(s,j):
    d=0;q=None;k=j
    while k<len(s):
        c=s[k]
        if q:
            if c=='\\': k+=2; continue
            if c==q: q=None
        elif c in "'\"`": q=c
        elif c=='/' and s[k+1:k+2]=='*': k=s.index('*/',k)+2; continue
        elif c=='{': d+=1
        elif c=='}':
            d-=1
            if d==0: return k+1
        k+=1
    raise ValueError('לא נמצא סוף')
def block(s,start):
    i=s.index(start); return s[i:_end(s,s.index('{',i+len(start)-1))]
def line(s,start):
    i=s.index(start); return s[i:s.index('\n',i)]
UNITS={
 'א. save':lambda s:block(s,'async function save('),
 'א. create':lambda s:block(s,'async function create('),
 'א. remove':lambda s:block(s,'async function remove('),
 'א. undo':lambda s:block(s,'async function undo('),
 'א. טעינת המשימות':lambda s:line(s,"Store.watch('tasks',snap=>"),
 'א. טעינת אנשי הקשר':lambda s:line(s,"Store.watch('contacts',snap=>"),
 'א.+ב. שחזור מגיבוי (restorePlan)':lambda s:block(s,'function restorePlan('),
 'א.+ב. שחזור מגיבוי (restoreRun)':lambda s:block(s,'async function restoreRun('),
 'א.+ב. שחזור מגיבוי (restoreBad)':lambda s:block(s,'function restoreBad('),
 'א.+ב. שחזור מגיבוי (restoreTask)':lambda s:block(s,'async function restoreTask('),
 'ב. nextNum':lambda s:line(s,'const nextNum='),
 'ב. saveLastNum':lambda s:block(s,'async function saveLastNum('),
 'ב. allocNum':lambda s:block(s,'async function allocNum('),
 'ב. טעינת המספר הגבוה':lambda s:line(s,"Store.watch('meta',snap=>{const d=snap.docs.find(x=>x.id==='mailsync')"),
 'ג. MAIL_TRIGGER_ID':lambda s:line(s,'const MAIL_TRIGGER_ID='),
 'ג. MailSync':lambda s:block(s,'const MailSync={'),
 'ד. removeContact':lambda s:block(s,'async function removeContact('),
 'ד. persist (קישור משימה–איש קשר)':lambda s:line(s,'  const persist=()=>{ if(!L) return;')+line(s,"    if(db) Store.update('tasks',t.id,{contact_ids:v})"),
 'א.+ב. Store (שכבת השמירה)':lambda s:block(s,'const Store={'),
 'א. גרסאות קודמות (keepVersion)':lambda s:block(s,'function keepVersion('),
 'א. גרסאות קודמות (restoreVersion)':lambda s:block(s,'async function restoreVersion('),
 'א. גרסאות קודמות (dropVersions)':lambda s:block(s,'async function dropVersions('),
 'א. שער הציור מחדש (unsaved/busy, שלב 2 משימה א)':lambda s:line(s,'const UNSAVED_FORMS=')+line(s,"['input','change'].forEach(ev=>document.addEventListener(ev,e=>{const f=")+line(s,'const unsaved=')+line(s,'const busy='),
}
def norm(x): return re.sub(r'\s+','',re.sub(r'/\*.*?\*/','',x,flags=re.S))
def prints(H): return {k:hashlib.sha256(norm(f(H)).encode()).hexdigest()[:16] for k,f in UNITS.items()}
if __name__=='__main__':
    H=open(sys.argv[1],encoding='utf-8').read(); print(json.dumps(prints(H),ensure_ascii=False,indent=1))
