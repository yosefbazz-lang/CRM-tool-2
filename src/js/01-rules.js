/* IMP-321 (שלב 3, רעיון מהקוד של Lovable 13/12: כללים בקובץ נפרד מהמסך, עם בדיקות מהירות):
   כללי התאריכים והחזרה – בלי מסך, בלי מאגר ובלי "היום" מבפנים (היום נמסר כ-t0). נבדקים ב-node: tests/rules_test.js (T91) */
const RULES=(()=>{
  const p2=n=>String(n).padStart(2,'0');
  const ymd=d=>d.getFullYear()+'-'+p2(d.getMonth()+1)+'-'+p2(d.getDate());
  const parse=s=>{const [y,m,d]=s.split('-').map(Number);return new Date(y,m-1,d)};
  const plusDays=(s,n)=>{const d=parse(s);d.setDate(d.getDate()+n);return ymd(d)};
  /* חודש/שנה קדימה; יום שאין בחודש (31 בפברואר) – היום האחרון בחודש */
  function addInterval(s,rep){
    const d=parse(s);
    if(rep==='weekly'){d.setDate(d.getDate()+7);return ymd(d)}
    const day=d.getDate(); const n=new Date(d.getFullYear()+(rep==='yearly'?1:0),d.getMonth()+(rep==='monthly'?1:0),1);
    const last=new Date(n.getFullYear(),n.getMonth()+1,0).getDate(); return ymd(new Date(n.getFullYear(),n.getMonth(),Math.min(day,last)));
  }
  /* IMP-328 (ביקורת GPT-003, ממצא 1): סוג חזרה – רק weekly / monthly / yearly. מבנה ישן {every:'month'} מתורגם;
     כל ערך אחר – אין חזרה (null), ולכן אין לולאה שלא נגמרת */
  const REPS=['weekly','monthly','yearly'];
  function normRepeat(r){if(r&&typeof r==='object') r={week:'weekly',month:'monthly',year:'yearly'}[r.every]; return REPS.includes(r)?r:null}
  /* תאריך קבוע: המועד הבא אחרי היום. repeat_day שומר את היום המקורי (31 → 28.2 → 31.3; וגם 29.2 → 28.2 → 29.2 בשנה מעוברת) */
  function nextDue(t,t0){
    const rep=normRepeat(t.repeat); if(!rep) return t.due||t0; /* סוג לא מוכר – המועד לא זז */
    let d=t.due?parse(t.due):parse(t0); const day=t.repeat_day||d.getDate();
    const step=()=>{
      if(rep==='weekly'){d.setDate(d.getDate()+7);return}
      const y=d.getFullYear()+(rep==='yearly'?1:0), m=d.getMonth()+(rep==='monthly'?1:0);
      const last=new Date(y,m+1,0).getDate(); d=new Date(y,m,Math.min(day,last));
    };
    step(); for(let i=0;ymd(d)<=t0&&i<60000;i++) step(); /* תקרה: גם תאריך ישן מאוד לא יתקע את המסך */
    return ymd(d);
  }
  /* "מיום הביצוע": התוקף נגמר תקופה אחרי היום, והתזכורת lead_days לפני; תזכורת שיצאה היום או לפניו – מחר */
  function nextCycle(t,t0){
    if(t.repeat_mode==='done'){
      const end=addInterval(t0,t.repeat); let due=plusDays(end,-(t.lead_days||0));
      if(due<=t0) due=plusDays(t0,1);
      return {due,period_end:end};
    }
    return {due:nextDue(t,t0),period_end:null};
  }
  /* IMP-322 (שלב 4): סוג המשימה, הצעד הבא והעדכון האחרון – היו כתובים פעמיים (כרטיס 06 ומסך ראשון 08) */
  const KIND_NAMES={task:'משימה',follow:'מעקב',rem:'תזכורת חוזרת'};
  const activeStage=t=>(t.stages||[]).find(s=>!s.done_at)||null;
  const isCheck=s=>!!s&&(s.kind==='follow'||s.kind==='check'||/^(לבדוק|בדיקת|בירור|מעקב)/.test(s.text||''));
  function kindOf(t){const a=activeStage(t); if(isCheck(a)) return 'follow'; if(!a&&(t.branches||[]).some(x=>!x.done_at)) return 'follow'; return t.repeat?'rem':'task'}
  function nextStep(t){const a=activeStage(t); if(a) return a.text;
    const br=(t.branches||[]).filter(x=>!x.done_at); const m=br.find(x=>x.me)||br[0];
    return m?(m.title+': '+(m.wait||m.missing||'')):''}
  const lastNote=t=>String(t.notes||'').split('\n').map(s=>s.trim()).filter(Boolean).pop()||'';
  /* IMP-334 (EDT-90): האם הטקסט נראה כמו סיסמה – מילה כמו "סיסמה" / password / "קוד כניסה", או צירוף אחד (6–40 תווים) עם אותיות גדולות, קטנות וספרות,
     או עם אותיות, ספרות וסימן מיוחד. קישורים ומיילים לא נספרים; מספרי הזמנה ומעקב (אותיות גדולות וספרות בלבד) לא מסומנים */
  const SECRET_WORD=/(סיסמ|ססמ|password|passwd|\bpwd\b|קוד\s+(כניסה|סודי|אישי|גישה)|\bpin\b)/i;
  function looksSecret(s){
    s=String(s||'').replace(/https?:\/\/\S+|www\.\S+/gi,' ');
    if(SECRET_WORD.test(s)) return true;
    return s.split(/[\s,;()\[\]"'״]+/).some(w=>{w=w.replace(/^[.:]+|[.:]+$/g,'');
      if(w.length<6||w.length>40||w.includes('@')) return false;
      const lo=/[a-z]/.test(w),up=/[A-Z]/.test(w),dg=/\d/.test(w),sy=/[!#$%^&*+=?~|<>{}]/.test(w);
      return (lo&&up&&dg)||((lo||up)&&dg&&sy)});
  }
  return {addInterval,normRepeat,nextDue,nextCycle,plusDays,KIND_NAMES,kindOf,nextStep,lastNote,looksSecret};
})();
