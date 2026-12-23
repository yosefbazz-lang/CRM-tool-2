/* ---------- stages ---------- */
const EVERY={1:'כל יום',2:'כל יומיים',3:'כל 3 ימים',7:'כל שבוע'};
const SKIND={step:'שלב רגיל',check:'בדיקה: הצליח / לא',count:'מונה',follow:'מעקב: בדיקה חוזרת'};
let failOpen=null;
const clone=o=>JSON.parse(JSON.stringify(o));
const shortD=s=>{const d=parse(s);return d.getDate()+'.'+(d.getMonth()+1)};
function activeIdx(t){return (t.stages||[]).findIndex(s=>!s.done_at)}
function activeStage(t){const i=activeIdx(t);return i>=0?t.stages[i]:null}
function stageLabel(s){return s.kind==='count'?s.text+' '+(s.count||0)+'/'+(s.total||1):(s.kind==='follow'?s.text+' ('+(s.checks||0)+' בדיקות)':s.text)}
function logLine(notes,txt){const d=new Date();const line=pad(d.getDate())+'.'+pad(d.getMonth()+1)+'.'+d.getFullYear()+' – '+txt;return notes?notes+'\n'+line:line}
/* IMP-211 (EDT-22): חזרה שנתית ב-29 בפברואר עוברת ל-28 בפברואר בשנה לא מעוברת, כמו addInterval (ביקורת GPT 2.1; CRM+009 ג.6). קודם: 1 במרץ */
function shiftDate(s,rep){return ['weekly','monthly','yearly'].includes(rep)?RULES.addInterval(s,rep):s} /* IMP-321: הכלל ב-01-rules.js */
function advance(t,st,notes){
  const now=new Date().toISOString(); const ni=st.findIndex(s=>!s.done_at);
  if(ni>=0) return {stages:st,notes,due:st[ni].due||t.due||null,nag:false,status:'open'};
  if(t.repeat){
    let shift=x=>shiftDate(x,t.repeat);
    if(t.repeat_mode==='done'){const nc=nextCycle(t);const first=(st.find(x=>x.due)||{}).due;if(first){const delta=Math.round((parse(nc.due)-parse(first))/864e5);shift=x=>{const d=parse(x);d.setDate(d.getDate()+delta);return ymd(d)}}}
    const ns=st.map(s=>({id:s.id,text:s.text,kind:s.kind,total:s.total||null,due:s.due?shift(s.due):null,count:s.kind==='count'?0:null,every:s.every||null,checks:s.kind==='follow'?0:null,last_check:null,done_at:null,result:null}));
    return {stages:ns,notes:notes+'\n— סבב הושלם, השלבים התחילו מחדש —',due:ns[0].due||nextDue(t),nag:false,status:'open',last_done:now};
  }
  return {stages:st,notes,status:'done',prev_status:t.status,done_at:now};
}
function stageAction(t,i,type,reason){
  undoData={coll:'tasks',item:clone(t)};
  const st=clone(t.stages); const s=st[i]; const now=new Date().toISOString(); let notes=t.notes||'';
  if(type==='step'){s.done_at=now;notes=logLine(notes,'✓ '+s.text)}
  else if(type==='ok'){s.done_at=now;s.result='ok';notes=logLine(notes,'✓ הצליח: '+s.text)}
  else if(type==='plus'){s.count=(s.count||0)+1;notes=logLine(notes,'+1 '+s.text+' ('+s.count+'/'+(s.total||1)+')');if(s.count>=(s.total||1))s.done_at=now}
  else if(type==='notyet'){const ev=s.every||1;s.checks=(s.checks||0)+1;s.last_check=today();s.due=addDays(ev);notes=logLine(notes,'נבדק ('+s.checks+'): עדיין לא – '+s.text+(reason?' – '+reason:''))}
  else if(type==='fail'){s.done_at=now;s.result='fail';notes=logLine(notes,'✗ לא הצליח: '+s.text+(reason?' – '+reason:''));st.forEach(x=>{if(!x.done_at){x.done_at=now;x.result='skip'}})}
  const patch=type==='notyet'?{stages:st,notes,due:s.due,nag:false,status:'open'}:advance(t,st,notes); failOpen=null;
  save('tasks',t.id,patch);
  let msg;
  if(patch.status==='done') msg='משימה #'+t.num+' הושלמה';
  else if(patch.last_done) msg='הסבב הושלם. השלבים יתחילו מחדש'+(patch.due?' ב־'+shortD(patch.due):'');
  else if(type==='notyet') msg='נרשמה בדיקה. הבדיקה הבאה: '+shortD(s.due);
  else {const a=patch.stages[patch.stages.findIndex(x=>!x.done_at)]; msg=(type==='plus'&&a===patch.stages[i])?'נרשם: '+stageLabel(a):'עבר לשלב הבא: '+a.text+(a.due?' · '+shortD(a.due):'')}
  toast(msg);
}
function lastTouch(t){
  const S=t.stages||[]; const ai=activeIdx(t); let best=null;
  const prev=ai>0?S[ai-1]:null;
  if(prev&&prev.done_at) best={date:ymd(new Date(prev.done_at)),call:/שיחה/.test(prev.text)};
  const re=/(\d{1,2})\.(\d{1,2})\.(\d{4}) – שיחה עם/g; let m;
  while((m=re.exec(t.notes||''))){const d=m[3]+'-'+pad(+m[2])+'-'+pad(+m[1]); if(!best||d>=best.date) best={date:d,call:true}}
  if(!best){let last=null;for(const line of (t.notes||'').split('\n')){if(/📧|\[מייל|זה לא התשובה/.test(line))continue;const k=line.match(/^(\d{1,2})\.(\d{1,2})\.(\d{4})/);if(k){const d=k[3]+'-'+pad(+k[2])+'-'+pad(+k[1]);if(!last||d>=last.d)last={d,call:/שיחה|דיברתי|שוחחתי/.test(line)}}}
    if(last) best={date:last.d,call:last.call,upd:true}}
  return best;
}
function daysAgo(d){const n=Math.floor((parse(today())-parse(d))/86400000);if(n<=0)return 'היום';if(n===1)return 'אתמול';if(n<7)return 'לפני '+n+' ימים';const w=Math.floor(n/7);return w===1?'לפני שבוע':'לפני '+w+' שבועות'}
function stagesView(t,{compact=false,history=false,noActs=false}={}){
  const S=t.stages||[]; if(!S.length) return null;
  const ai=activeIdx(t); const live=t.status!=='done';
  if(compact&&ai<0) return null;
  const box=el('div',{class:'stages'+(compact?' compact':'')},el('div',{class:'shead'},history?'שלבים שהסתיימו':compact?'עכשיו (שלב '+(ai+1)+' מתוך '+S.length+')':(ai<0?'כל השלבים הושלמו':'שלב '+(ai+1)+' מתוך '+S.length)));
  S.forEach((s,i)=>{
    if(compact&&i!==ai) return;
    if(history&&!s.done_at) return;
    const lt=compact&&s.kind==='follow'?lastTouch(t):null;
    const state=s.done_at?(s.result==='fail'?'done fail':'done'):(i===ai?'active':'future');
    const mark=s.done_at?(s.result==='fail'?'✗':(s.result==='skip'?'–':'✓')):(i===ai?'●':'○');
    const row=el('div',{class:'stage '+state},
      el('span',{class:'smark','aria-hidden':'true'},mark),
      el('span',{class:'stx'},s.text),
      s.kind==='count'?el('span',{class:'scount'},(s.count||0)+'/'+(s.total||1)):null,
      (s.kind==='follow'&&!compact)?el('span',{class:'sdate'},(s.last_check?'נבדק לאחרונה: '+shortD(s.last_check)+' · ':'')+(s.checks||0)+' בדיקות · '+(EVERY[s.every||1]||('כל '+s.every+' ימים'))):null,
      lt?el('span',{class:'sdate'},(lt.call?'שיחה אחרונה ':(lt.upd?'עדכון אחרון ':'השלב הקודם הסתיים '))+shortD(lt.date)+' ('+daysAgo(lt.date)+')'):null,
      (compact&&s.kind==='follow'&&s.last_check)?el('span',{class:'sdate'},'נבדק לאחרונה '+shortD(s.last_check)):null,
      s.due?el('span',{class:'sdate'},(compact&&s.kind==='follow'?'בדיקה הבאה ':'')+shortD(s.due)):null);
    if(live&&i===ai&&!noActs){
      const act=el('div',{class:'sact'});
      if(s.kind==='check'){
        act.append(el('button',{class:'btn small primary',type:'button',onclick:()=>stageAction(t,i,'ok')},'הצליח'),
                   el('button',{class:'btn small danger',type:'button',onclick:()=>{failOpen=failOpen===t.id?null:t.id;render()}},'לא הצליח'));
      } else if(s.kind==='follow'){
        act.append(el('button',{class:'btn small',type:'button',onclick:()=>stageAction(t,i,'notyet')},'נבדק היום, עדיין לא'),
                   el('button',{class:'btn small primary',type:'button',onclick:()=>stageAction(t,i,'ok')},'התקבל'));
      } else if(s.kind==='count'){
        act.append(el('button',{class:'btn small primary',type:'button',onclick:()=>stageAction(t,i,'plus')},'+1 מימוש'));
      } else {
        act.append(el('button',{class:'btn small primary',type:'button',onclick:()=>stageAction(t,i,'step')},'✓ בוצע'));
      }
      row.append(act);
    }
    box.append(row);
    if(live&&i===ai&&s.kind==='check'&&failOpen===t.id){
      const why=el('input',{id:'fail-'+t.id,placeholder:'מה קרה? (למשל: חויבה עמלה, הנציג אמר ש...)'});
      const go=()=>stageAction(t,i,'fail',why.value.trim());
      why.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();go()}});
      box.append(el('div',{class:'sfail'},why,el('button',{class:'btn small danger',type:'button',onclick:go},'שמור וסגור את המשימה'),
        el('button',{class:'btn small ghost',type:'button',onclick:()=>{failOpen=null;render()}},'ביטול'),
        xBtn('סגור',()=>{failOpen=null;render()}) /* IMP-240 (TSK-53) */));
      setTimeout(()=>why.focus(),0);
    }
  });
  return box;
}
function linksEditor(t){
  const ls=clone(t.links||[]); const wrap=el('div',{class:'stedit'});
  const draw=()=>{
    wrap.replaceChildren(...ls.map((l,i)=>{
      const ti=el('input',{id:'ln-'+i+'-title',value:l.title||'',placeholder:'שם, למשל: כניסה להטבות שלי','aria-label':'שם הקישור'});
      ti.addEventListener('input',()=>{l.title=ti.value});
      /* IMP-355 (היזם 14/12: "כתובות בשדות הקישור חתוכות"): הכתובת כולה גלויה – שדה שנשבר לשורות וגדל לפי האורך, בלי מעבר שורה ב-Enter */
      /* IMP-357: הגובה נקבע גם כשהלשונית נפתחת אחרי הציור (לפני כן – שורה אחת, והכתובת נחתכה בטלפון) */
      const ur=growField({id:'ln-'+i+'-url',placeholder:'https://...',dir:'ltr','aria-label':'כתובת הקישור',class:'lnurl'},l.url,{nospace:true});
      ur.addEventListener('input',()=>{l.url=ur.value});
      const rm=el('button',{class:'btn ghost small danger',type:'button','aria-label':'הסר קישור',onclick:()=>{ls.splice(i,1);draw()}},'🗑️');
      return el('div',{class:'lnrow'},ti,ur,rm);
    }),
    el('div',{},el('button',{class:'btn small',type:'button',onclick:()=>{ls.push({title:'',url:''});draw();setTimeout(()=>{const x=document.getElementById('ln-'+(ls.length-1)+'-title');x&&x.focus()},0)}},'+ הוסף קישור')));
  };
  draw();
  wrap.getLinks=()=>{const out=ls.map(l=>({title:(l.title||'').trim(),url:(l.url||'').trim()})).filter(l=>l.url).map(l=>({title:l.title,url:/^https?:\/\//i.test(l.url)?l.url:'https://'+l.url}));return out.length?out:null};
  return wrap;
}
function contactsEditor(t,opts={}){
  const ids=[...(t.contact_ids||[])]; const wrap=el('div',{class:'lbox cbox'+(opts.live?' rcbox':'')}); let adding=false, editingC=null, viewingC=null;
  /* S-167: בשורה (live) – כל שינוי באנשי הקשר נשמר מיד, בלי "שמור" */
  const L=!!opts.live, SV=L?'':' לחץ "שמור" כדי לשמור.';
  const persist=()=>{ if(!L) return; const v=ids.length?[...new Set(ids)]:null; const cur=tasks.find(x=>x.id===t.id); const prev=cur?(cur.contact_ids||null):null; if(cur) cur.contact_ids=v;
    const fb=wrap.closest('li')&&wrap.closest('li').querySelector('.foldbtn.fc span'); if(fb) fb.textContent='👤 אנשי קשר · '+(v?v.length:0);
    /* מוגן: ד. הקשרים בין משימות לאנשי קשר – לא לשנות בלי אישור מפורש של היזם (I-040A.8) */
    /* ב5 (T142, ביקורת GPT על 284, 3א-2): כשל בשמירה – הכרטיס חוזר למה שנשמר באמת (רק אם לא השתנה מאז), ולא נשאר משויך על המסך בלבד */
    if(db) Store.update('tasks',t.id,{contact_ids:v}).catch(()=>{const c2=tasks.find(x=>x.id===t.id); if(c2&&JSON.stringify(c2.contact_ids||null)===JSON.stringify(v)){c2.contact_ids=prev; ids.splice(0,ids.length,...(prev||[])); if(fb) fb.textContent='👤 אנשי קשר · '+ids.length; if(wrap.isConnected) draw()} showBanner('השינוי באנשי הקשר לא נשמר. נסה שוב.')}) };
  const draw=()=>{
    const linked=ids.map(id=>contacts.find(c=>c.id===id)).filter(Boolean);
    const icons=c=>[allPhones(c).length?'📞':'',allEmails(c).length?'✉️':'',c.site?'🌐':''].filter(Boolean).map(i=>el('span',{class:'lic'},i));
    /* S-133: ריבוע "אנשי קשר" (BOX-22) – גוון ירוק וקו עליון, סמל גדול, שורה לכל איש קשר */
    const head=el('div',{class:'lhead'},el('span',{class:'lttl'},el('span',{class:'lbig'},'👤'),' אנשי קשר · '+linked.length),
      addMenu('ct-add',[
        {label:'👤 שייך איש קשר קיים…',search:{id:'ct-pick',placeholder:'חפש איש קשר',
          list:()=>contacts.slice().sort((a,b)=>(a.name||'').localeCompare(b.name||'','he')).map(c=>{const sb=subLine(c,[c.role,c.department,c.company]); return {id:c.id,label:c.name+(sb?' · '+sb:''),done:ids.includes(c.id)}}) /* ה1 */,
          pick:id=>{ids.push(id);draw();persist();if(L)toast('איש הקשר שויך למשימה.')}}},
        {label:'➕ איש קשר חדש',id:'ct-new',run:()=>{adding=true;draw()}}]));
    const body=el('div',{class:'lbody'},
      ...linked.map(c=>el('div',{class:'lrow ctlinked'},el('span',{class:'lav'},(String(c.name||'?').trim()[0]||'?')),
        el('button',{class:'lname lnbtn',type:'button','aria-expanded':String(viewingC===c.id),title:'הצג את פרטי איש הקשר',onclick:()=>{viewingC=viewingC===c.id?null:c.id;editingC=null;draw();const b=wrap.querySelector('.lnbtn[data-contact="'+c.id+'"]');b&&b.focus()},'data-contact':c.id},c.name,(sb=>sb?el('span',{class:'lsub'},sb):null)(subLine(c,[c.role,c.department,c.company])) /* ה1 (בקשת היזם 43): גם המחלקה, כמו בכרטיס איש הקשר */) /* IMP-308: במקום ההערה */,...icons(c),
        el('button',{class:'lx led',type:'button','data-contact':c.id,'aria-label':'ערוך את '+c.name,'aria-expanded':String(editingC===c.id),title:'ערוך את פרטי איש הקשר',onclick:()=>{editingC=editingC===c.id?null:c.id;viewingC=null;draw();if(editingC)setTimeout(()=>{const f=wrap.querySelector('#c-name');f&&f.focus()},0)}},'✏️'),
        el('button',{class:'lx',type:'button','aria-label':'הסר את '+c.name,title:'נתק מהמשימה (איש הקשר לא נמחק)',onclick:()=>{ids.splice(ids.indexOf(c.id),1);if(editingC===c.id)editingC=null;if(viewingC===c.id)viewingC=null;draw();persist();if(L)toast((c.name||'')+' הוסר מהמשימה.')}},'➖'))).flatMap(r=>{const id=r.querySelector('.led').dataset.contact;
          if(viewingC===id){const c=contacts.find(x=>x.id===id); /* S-162: לחיצה על השם – כרטיס איש הקשר מתחת לשורה */
            return [r,el('div',{class:'ced'},contactCard(c,{subject:t.list||t.text,inEditor:{
              onEdit:()=>{viewingC=null;editingC=id;draw();setTimeout(()=>{const f=wrap.querySelector('#c-name');f&&f.focus()},0)},
              onUnlink:()=>{ids.splice(ids.indexOf(id),1);viewingC=null;draw();persist();const h=wrap.querySelector('.ct-add,button');h&&h.focus();toast((c.name||'')+' הוסר מהמשימה.'+SV)}}}))]}
          if(editingC!==id) return [r];
          const c=contacts.find(x=>x.id===id); /* S-161: חלון עריכת איש הקשר נפתח מתחת לשורה שלו */
          return [r,el('div',{class:'ced'},contactForm(c,{onDone:ok=>{editingC=null;draw();const b=wrap.querySelector('.led[data-contact="'+id+'"]');b&&b.focus();if(ok)toast('איש הקשר "'+(c.name||'')+'" נשמר.')}}))]}),
      linked.length?null:el('div',{class:'lempty ctnone'},'אין איש קשר משויך'));
    const parts=[head,body];
    if(adding){
      const nm=el('input',{id:'nc-name',placeholder:'שם'}),ph=el('input',{id:'nc-phone',placeholder:'טלפון',dir:'ltr',inputmode:'tel'}),em=el('input',{id:'nc-email',placeholder:'דוא"ל',dir:'ltr',type:'email'});
      const go=async()=>{
        const name=nm.value.trim(); if(!name){nm.focus();return}
        const data={name,phone:ph.value.trim(),email:em.value.trim()}; /* IMP-308: בלי note ו-keys */
        const dup=findDupContact(data);
        if(dup){ if(!ids.includes(dup.id)) ids.push(dup.id); adding=false; draw(); persist(); toast('"'+dup.name+'" כבר קיים באנשי הקשר, ולכן לא נוצר שוב. הוא שויך למשימה.'+SV); return }
        /* S-106: קודם במסך (תגית והודעה מיד), השמירה ברשת ברקע – כמו create (S-90) */
        const ref=db?Store.doc('contacts'):null; const id=ref?ref.id:'local'+Date.now();
        if(!contacts.some(c=>c.id===id)) contacts.push({id,...data});
        ids.push(id); adding=false; draw(); toast('איש הקשר נוסף ושויך.'+(L?'':' לחץ "שמור" כדי לשמור את המשימה.'));
        /* IMP-358 (BOX-63, 16/12/2026): הכפתור "צור ושייך" נעלם בציור, והסמן נפל מחוץ לחלון. אז השמירה של איש הקשר החדש (ref.set) ציירה את המסך מחדש,
           וחלון העריכה נבנה מחדש מהמשימה השמורה – איש הקשר החדש ירד מהמשימה לפני "שמור" (וגם שינויים אחרים שלא נשמרו). הסמן עובר לשורה של איש הקשר החדש, בתוך החלון */
        {const b=wrap.querySelector('.lnbtn[data-contact="'+CSS.escape(id)+'"]'); if(b) b.focus({preventScroll:true})}
        if(ref){try{await ref.set(data);persist()}catch(e){const k=contacts.findIndex(c=>c.id===id);if(k>=0)contacts.splice(k,1);const j=ids.indexOf(id);if(j>=0)ids.splice(j,1);draw();showBanner('איש הקשר לא נשמר. נסה שוב.')}}
      };
      body.append(el('div',{class:'lnrow'},nm,ph,em,el('button',{class:'btn small primary',type:'button',onclick:go},'צור ושייך')));
      setTimeout(()=>nm.focus(),0);
    }
    wrap.replaceChildren(...parts.filter(Boolean));
    wrap.onIds&&setTimeout(wrap.onIds,0);
  };
  draw();
  wrap.getIds=()=>ids.length?[...new Set(ids)]:null;
  /* IMP-205 (EDT-76): "עבור מי מטפלים" מוסיף / מסיר איש קשר מאותה רשימה (אישור היזם לרכיב המוגן ד., 23/11/2026: "מאשר") */
  wrap.hasId=id=>ids.includes(id);
  wrap.toggleId=id=>{const k=ids.indexOf(id); if(k>=0) ids.splice(k,1); else ids.push(id); draw(); persist(); wrap.onIds&&wrap.onIds()};
  wrap.setClients=keep=>{for(let k=ids.length-1;k>=0;k--){const c=contacts.find(x=>x.id===ids[k]); if(c&&c.kind==='client'&&!keep.includes(c.id)) ids.splice(k,1)} draw(); persist(); wrap.onIds&&wrap.onIds()};
  return wrap;
}
/* IMP-205 (EDT-76): "עבור מי מטפלים" – בחירה מאנשי הקשר שמסומנים "עבורו אני מטפל" */
/* IMP-255, EDT-76, EDT-79 (Issue #13): "עבור מי מטפלים" – שדה אחד עם רשימה נפתחת במקום שורת כפתורים. רואים רק מה שנבחר; לחיצה פותחת רשימה עם חיפוש בהקלדה.
   היזם, 01/12/2026: "[EDT-76]... לא אמור להופיע כלום זה צריך להיות שדה עם רשימה נפתחת"; בחירה: "א. שדה עם רשימה נפתחת". */
document.addEventListener('pointerdown',e=>{if(fixKeep(e)) return; /* ג2 */ document.querySelectorAll('.fdd.open').forEach(w=>{if(!w.contains(e.target)&&w._close) w._close()})},true);
function forPicker(ctEd){
  const box=el('div',{class:'forpick fdd'}); let open=false, q='';
  /* IMP-257 (Issue #13): "שאר אנשי הקשר" – בחירה מסמנת אותו "עבורו אני מטפל" רק ב"שמור" (ctEd._mk), כדי לא לבנות את החלון מחדש ולמחוק שינויים */
  const pend=ctEd._mk=new Set(), had=new Set(contacts.filter(c=>ctEd.hasId(c.id)).map(c=>c.id));
  const clearAll=()=>{for(const id of [...pend]){pend.delete(id); if(!had.has(id)&&ctEd.hasId(id)) ctEd.toggleId(id)} ctEd.setClients([]); draw()};
  const unpend=id=>{pend.delete(id); if(!had.has(id)&&ctEd.hasId(id)) ctEd.toggleId(id); else draw()};
  box._close=()=>{open=false;q='';draw()};
  const draw=()=>{
    const hadF=open&&document.activeElement&&document.activeElement.classList.contains('fdd-q')&&box.contains(document.activeElement);
    const cl=contacts.filter(c=>c.kind==='client'||pend.has(c.id)).sort((a,b)=>(a.name||'').localeCompare(b.name||'','he'));
    const sel=cl.filter(c=>ctEd.hasId(c.id)), none=!sel.length;
    const oth=contacts.filter(c=>!c.kind&&!pend.has(c.id)&&c.name).sort((a,b)=>(a.name||'').localeCompare(b.name||'','he'));
    box.classList.toggle('open',open);
    const btn=el('button',{type:'button',class:'fdd-btn','aria-haspopup':'listbox','aria-expanded':String(open),'aria-label':'עבור מי מטפלים: '+(none?'בשבילי':sel.map(c=>c.name).join(', ')),
      onclick:()=>{open=!open;q='';draw();if(open)setTimeout(()=>{const i=box.querySelector('.fdd-q');i&&i.focus({preventScroll:true})},0)}},
      el('span',{class:'fdd-v'},none?'בשבילי':sel.map(c=>c.name).join(', ')),el('span',{class:'fdd-c','aria-hidden':'true'},open?'▴':'▾'));
    /* IMP-258, EDT-80: ✕ בתוך השדה – מוחק את מה שנבחר וחוזר ל"בשבילי" (היזם: "לא ניתן למחוק את המידע") */
    const clr=none?null:el('button',{type:'button',class:'fdd-x','aria-label':'נקה – חזרה ל"בשבילי"',title:'נקה – חזרה ל"בשבילי"',onclick:e=>{e.stopPropagation();clearAll()}},'✕');
    if(!open){box.replaceChildren(btn,...(clr?[clr]:[]));return}
    const m=c=>!q||(c.name||'').includes(q);
    const opt=(on,txt,fn)=>el('button',{type:'button',class:'fdd-o'+(on?' on':''),role:'option','aria-selected':String(on),onclick:fn},el('span',{class:'fdd-k','aria-hidden':'true'},on?'✓':''),txt);
    const inp=el('input',{class:'fdd-q',type:'search',placeholder:'🔍 הקלד שם...',value:q,'aria-label':'חיפוש שם'});
    inp.addEventListener('input',()=>{q=inp.value.trim();const p=inp.selectionStart;draw();const n=box.querySelector('.fdd-q');if(n){n.focus({preventScroll:true});try{n.setSelectionRange(p,p)}catch(_){}}});
    const L=cl.filter(m), O=oth.filter(m);
    const list=el('div',{class:'fdd-list',role:'listbox','aria-multiselectable':'true'},
      (!q||'בשבילי'.includes(q))?opt(none,'בשבילי',()=>{clearAll();open=false;draw()}):null,
      L.length?el('div',{class:'fdd-h'},'מטפל עבורם'):null,
      ...L.map(c=>opt(ctEd.hasId(c.id),c.name,()=>{const i0=box.querySelector('.fdd-q');i0&&i0.focus({preventScroll:true});if(pend.has(c.id)) unpend(c.id); else ctEd.toggleId(c.id)})),
      O.length?el('div',{class:'fdd-h'},'שאר אנשי הקשר · בחירה תסמן "עבורו אני מטפל"'):null,
      ...O.map(c=>opt(false,c.name,()=>{const i0=box.querySelector('.fdd-q');i0&&i0.focus({preventScroll:true});pend.add(c.id); if(!ctEd.hasId(c.id)) ctEd.toggleId(c.id); else draw()})),
      (q&&!L.length&&!O.length)?el('div',{class:'fdd-e'},'לא נמצא. איש קשר חדש – דרך "👤 אנשי קשר" במשימה.'):null);
    const pop=el('div',{class:'fdd-pop'},inp,list); box.replaceChildren(btn,...(clr?[clr]:[]),pop); if(box.isConnected) floatPop(pop,btn,{match:true}); /* IMP-358 */
    if(hadF) inp.focus({preventScroll:true});
  };
  box.addEventListener('keydown',e=>{if(e.key==='Escape'&&open){e.preventDefault();e.stopPropagation();box._close();const b=box.querySelector('.fdd-btn');b&&b.focus()}});
  ctEd.onIds=draw; draw();
  return el('div',{class:'forrow'},el('span',{class:'forlab'},'עבור מי מטפלים'),box,
    el('span',{class:'small-hint xh',style:'margin:0'},'אפשר לבחור כמה. בחירה מקשרת את איש הקשר למשימה.'));
}
/* S-157: ענפים – לכל ענף: שם, עבור מי, ממתין ל (ומי – אני או אחר), חסר, תאריך בדיקה, יומן עדכונים, וסיום */
const BL='אבגדהוזחטיכלמנסעפצקרשת';
const brOpenDone=new Set(), brHist=new Set();
function branchCard(t,b,i){
  const late=b.due&&!b.done_at&&b.due<=today();
  const log=b.log||[]; const last=log.length?log[log.length-1]:'';
  const hk=t.id+'|'+b.id;
  return el('div',{class:'brc'+(b.done_at?' done':'')},
    el('div',{class:'bh'},el('span',{class:'bk'},BL[i]||String(i+1)),el('bdi',{},b.title||'ענף'),b.for?el('span',{class:'bf'},'· עבור '+b.for):null,b.done_at?el('span',{class:'bf'},'· ✓ הסתיים '+shortD(String(b.done_at).slice(0,10))):null),
    b.done_at?null:el('div',{class:'bl'},
      (b.wait||b.me)?el('span',{class:'bw'+(b.me?' me':'')},'⏳ '+(b.me?'ממתין לי':'ממתין ל')+': '+(b.wait||'')):null,
      b.missing?el('span',{class:'bm'},'חסר: '+b.missing):null,
      b.due?el('span',{class:'bd'+(late?' late':'')},(late?'באיחור · ':'')+'לבדוק ב־'+shortD(b.due)):null),
    last?el('div',{class:'blast'},'עדכון אחרון: '+last):null,
    log.length>1?el('button',{class:'bhist',type:'button','aria-expanded':String(brHist.has(hk)),onclick:()=>{brHist.has(hk)?brHist.delete(hk):brHist.add(hk);render()}},(brHist.has(hk)?'▾ ':'▸ ')+'היסטוריה ('+log.length+' עדכונים)'):null,
    brHist.has(hk)?el('p',{class:'blog'},log.slice().reverse().join('\n')):null);
}
function branchesView(t){
  const B=t.branches||[]; if(!B.length) return null;
  const openB=B.map((b,i)=>[b,i]).filter(([b])=>!b.done_at), doneB=B.map((b,i)=>[b,i]).filter(([b])=>b.done_at);
  const showDone=brOpenDone.has(t.id);
  return el('div',{class:'brs'},
    ...openB.map(([b,i])=>branchCard(t,b,i)),
    ...(showDone?doneB.map(([b,i])=>branchCard(t,b,i)):[]),
    doneB.length?el('button',{class:'brdone',type:'button','aria-expanded':String(showDone),onclick:()=>{showDone?brOpenDone.delete(t.id):brOpenDone.add(t.id);render()}},(showDone?'▾ הסתר ':'▸ ✓ ')+(doneB.length===1?'ענף אחד הסתיים':doneB.length+' ענפים הסתיימו')):null);
}
/* IMP-260, EDT-82 (Issue #6): "עבור מי מטפלים" בענף – שדה עם רשימה נפתחת, כמו במשימה (EDT-79), אדם אחד לכל ענף.
   נשמר: b.for = השם (כמו קודם, לתצוגה ולחיפוש), b.for_id = מזהה איש הקשר. ענף ישן עם שם בלי איש קשר – השם מוצג כמו שהוא.
   בחירה מ"שאר אנשי הקשר" מסמנת "עבורו אני מטפל" רק ב"שמור" (mk). היזם, 01/12/2026: "כן, כמו בהדמיה"; "מול מי" בענף – "לא צריך – יש 'ממתין ל'". */
function brForPicker(b,mk){
  const box=el('div',{class:'brfor fdd'}); let open=false, q='';
  const curC=()=>(b.for_id&&contacts.find(c=>c.id===b.for_id))||(b.for&&contacts.find(c=>c.name===b.for))||null;
  const pick=c=>{b.for=c?c.name:''; b.for_id=c?c.id:null; if(c&&!c.kind) mk.add(c.id); open=false; q=''; draw(); const x=box.querySelector('.fdd-btn'); x&&x.focus({preventScroll:true})};
  box._close=()=>{open=false;q='';draw()};
  const draw=()=>{
    const hadF=open&&document.activeElement&&document.activeElement.classList.contains('fdd-q')&&box.contains(document.activeElement);
    const c0=curC(), nm=c0?c0.name:((b.for||'').trim()||'בשבילי');
    box.classList.toggle('open',open);
    const btn=el('button',{type:'button',class:'fdd-btn','aria-haspopup':'listbox','aria-expanded':String(open),'aria-label':'עבור מי מטפלים בענף: '+nm,
      onclick:()=>{open=!open;q='';draw();if(open)setTimeout(()=>{const i=box.querySelector('.fdd-q');i&&i.focus({preventScroll:true})},0)}},
      el('span',{class:'fdd-v'},nm),el('span',{class:'fdd-c','aria-hidden':'true'},open?'▴':'▾'));
    const has=!!(c0||(b.for||'').trim());
    const clr=has?el('button',{type:'button',class:'fdd-x','aria-label':'נקה – חזרה ל"בשבילי"',title:'נקה – חזרה ל"בשבילי"',onclick:e=>{e.stopPropagation();pick(null)}},'✕'):null;
    if(!open){box.replaceChildren(btn,...(clr?[clr]:[]));return}
    const m=c=>c.name&&(!q||c.name.includes(q));
    const isOn=c=>!!c0&&c0.id===c.id;
    const cl=contacts.filter(c=>(c.kind==='client'||mk.has(c.id))&&m(c)).sort((x,y)=>x.name.localeCompare(y.name,'he'));
    const ot=contacts.filter(c=>!c.kind&&!mk.has(c.id)&&m(c)).sort((x,y)=>x.name.localeCompare(y.name,'he'));
    const opt=(on,txt,fn)=>el('button',{type:'button',class:'fdd-o'+(on?' on':''),role:'option','aria-selected':String(on),onclick:fn},el('span',{class:'fdd-k','aria-hidden':'true'},on?'✓':''),txt);
    const inp=el('input',{class:'fdd-q',type:'search',placeholder:'🔍 הקלד שם...',value:q,'aria-label':'חיפוש שם'});
    inp.addEventListener('input',()=>{q=inp.value.trim();const p=inp.selectionStart;draw();const n=box.querySelector('.fdd-q');if(n){n.focus({preventScroll:true});try{n.setSelectionRange(p,p)}catch(_){}}});
    const list=el('div',{class:'fdd-list',role:'listbox'},
      (!q||'בשבילי'.includes(q))?opt(!has,'בשבילי',()=>pick(null)):null,
      cl.length?el('div',{class:'fdd-h'},'מטפל עבורם'):null, ...cl.map(c=>opt(isOn(c),c.name,()=>pick(c))),
      ot.length?el('div',{class:'fdd-h'},'שאר אנשי הקשר · בחירה תסמן "עבורו אני מטפל"'):null, ...ot.map(c=>opt(false,c.name,()=>pick(c))),
      (q&&!cl.length&&!ot.length)?el('div',{class:'fdd-e'},'לא נמצא. איש קשר חדש – דרך "👤 אנשי קשר" במשימה.'):null);
    const pop=el('div',{class:'fdd-pop'},inp,list); box.replaceChildren(btn,...(clr?[clr]:[]),pop); if(box.isConnected) floatPop(pop,btn,{match:true}); /* IMP-358 */
    if(hadF) inp.focus({preventScroll:true});
  };
  box.addEventListener('keydown',e=>{if(e.key==='Escape'&&open){e.preventDefault();e.stopPropagation();box._close();const x=box.querySelector('.fdd-btn');x&&x.focus()}});
  draw();
  return el('div',{class:'bfl brforrow'},el('span',{},'עבור מי מטפלים'),box);
}
function branchesEditor(t){
  const B=clone(t.branches||[]);
  const wrap=el('div',{class:'bredit'});
  const mk=wrap._mk=new Set();
  const draw=()=>{
    wrap.replaceChildren(...B.map((b,i)=>{
      const inp=(k,ph,lab,multi)=>{const x=el(multi?'textarea':'input',multi?{class:'br-'+k,rows:'1',placeholder:ph}:{type:'text',class:'br-'+k,value:b[k]||'',placeholder:ph});if(multi) x.value=b[k]||''; const fit=()=>{if(multi){x.style.height='auto';x.style.height=(x.scrollHeight+2)+'px'}};x.addEventListener('input',()=>{b[k]=x.value;fit()}); if(multi) requestAnimationFrame(fit);return el('label',{class:'bfl'},el('span',{},lab),x)};
      const me=el('input',{type:'checkbox',class:'br-me'}); me.checked=!!b.me; me.addEventListener('change',()=>{b.me=me.checked});
      const du=el('input',{type:'date',class:'br-due',value:b.due||'','aria-label':'תאריך בדיקה'}); du.addEventListener('change',()=>{b.due=du.value||null});
      const up=el('input',{type:'text',class:'br-up',placeholder:'מה קרה? (נרשם עם התאריך של היום)','aria-label':'עדכון לענף'});
      const addUp=()=>{const v=up.value.trim(); if(!v) return; (b.log=b.log||[]).push(logLine('',v)); draw()};
      up.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();e.stopPropagation();addUp()}});
      return el('div',{class:'bre'},
        el('div',{class:'full',style:'font-weight:700'},'ענף '+(BL[i]||i+1)+(b.done_at?' · ✓ הסתיים':'')),
        inp('title','למשל: אמא – העברת פנסיה','נושא הענף'),
        brForPicker(b,mk),
        el('div',{class:'full bre-row'},inp('wait','מי, ולמה. למשל: הסוכנת – תשובה למייל','ממתין ל',true),el('label',{style:'display:flex;gap:4px;align-items:center;font-size:13px;white-space:nowrap'},me,'ממתין לי')),
        el('div',{class:'full'},inp('missing','מה עוד לא ידוע או לא הגיע','חסר')),
        el('div',{class:'bre-row'},el('span',{style:'font-size:13px;color:var(--muted)'},'לבדוק ב:'),du),
        el('div',{class:'bre-row',style:'justify-content:flex-end'},
          el('button',{class:'btn small br-done',type:'button',onclick:()=>{b.done_at=b.done_at?null:new Date().toISOString();draw()}},b.done_at?'↺ פתח ענף':'✓ ענף הסתיים'),
          el('button',{class:'btn small danger br-del',type:'button','aria-label':'מחק ענף',onclick:()=>{B.splice(i,1);draw()}},'🗑️')),
        el('div',{class:'full bre-row'},up,el('button',{class:'btn small br-addup',type:'button',onclick:addUp},'＋ עדכון')),
        (b.log&&b.log.length)?el('p',{class:'full small-hint',style:'margin:0;white-space:pre-line'},'עדכון אחרון: '+b.log[b.log.length-1]+(b.log.length>1?' (ועוד '+(b.log.length-1)+')':'')):null);
    }),
    el('button',{class:'btn small br-add',type:'button',onclick:()=>{B.push({id:'b'+Date.now().toString(36),title:'',for:'',wait:'',me:false,missing:'',due:null,log:[],done_at:null});draw();setTimeout(()=>{const x=wrap.querySelectorAll('.br-title');x.length&&x[x.length-1].focus()},0)}},'＋ הוסף ענף'));
  };
  draw();
  wrap.getBranches=()=>{const out=B.filter(b=>(b.title||'').trim()||(b.wait||'').trim()||(b.missing||'').trim()||(b.log||[]).length).map(b=>({...b,title:(b.title||'').trim(),for:(b.for||'').trim()||null,for_id:b.for_id||null,wait:(b.wait||'').trim()||null,missing:(b.missing||'').trim()||null}));return out.length?out:null};
  return wrap;
}
function stagesEditor(t){
  const st=clone(t.stages||[]);
  const wrap=el('div',{class:'stedit'});
  const draw=()=>{
    setTimeout(()=>wrap.onChange&&wrap.onChange(),0);
    wrap.replaceChildren(...st.map((s,i)=>{
      const tx=growField({class:'st-text',id:'st-'+i+'-text',placeholder:'למשל: לבדוק שההטבה נקלטה','aria-label':'שלב '+(i+1)},s.text); /* IMP-357 */
      tx.addEventListener('input',()=>{s.text=tx.value;wrap.onChange&&wrap.onChange()});
      const kd=el('select',{id:'st-'+i+'-kind','aria-label':'סוג השלב'},...Object.entries(SKIND).map(([k,v])=>el('option',{value:k},v)));
      kd.value=s.kind||'step'; kd.addEventListener('change',()=>{s.kind=kd.value;if(s.kind==='count'&&!s.total)s.total=2;if(s.kind==='follow'&&!s.every)s.every=1;draw()});
      const dt=el('input',{id:'st-'+i+'-due',type:'date',value:s.due||'','aria-label':'תאריך השלב'});
      /* S-111: גם 'change' – יש דפדפנים ששולחים רק אותו בשדה תאריך */
      for(const ev of ['input','change']) dt.addEventListener(ev,()=>{s.due=dt.value||null;wrap.onChange&&wrap.onChange()});
      const tot=el('input',{id:'st-'+i+'-total',type:'number',min:'1',value:s.kind==='count'?String(s.total||1):(s.kind==='follow'?String(s.every||1):''),disabled:s.kind!=='count'&&s.kind!=='follow',title:s.kind==='follow'?'כל כמה ימים לבדוק':'כמה פעמים','aria-label':s.kind==='follow'?'כל כמה ימים לבדוק':'כמות במונה',placeholder:s.kind==='follow'?'ימים':''});
      tot.addEventListener('input',()=>{const v=parseInt(tot.value)||1;if(s.kind==='follow')s.every=v;else s.total=v});
      const rm=el('button',{class:'btn ghost small danger',type:'button','aria-label':'הסר שלב',onclick:()=>{st.splice(i,1);draw()}},'🗑️');
      /* S-114: מצב השלב – שלב שבוצע מסומן, אפשר להחזיר אותו לפעיל; השלב הפעיל מסומן */
      const isAct=!s.done_at&&st.findIndex(x=>!x.done_at)===i;
      const state=s.done_at?el('div',{class:'ststate done'},el('span',{},'✓ בוצע '+shortD(String(s.done_at).slice(0,10))+(s.result==='fail'?' (לא הצליח)':'')+' · התאריך של המשימה כבר לא נקבע לפיו'),
          el('button',{class:'btn ghost small st-undo',type:'button',onclick:()=>{s.done_at=null;s.result=null;draw()}},'↺ החזר לפעיל'))
        :(isAct?el('div',{class:'ststate act'},'▶ השלב הפעיל · התאריך של המשימה נקבע לפיו'+(s.due?'':' (אין לו תאריך עדיין)')):null);
      const fl=(lab,x,c)=>el('label',{class:'stfl'+(c?' '+c:'')},el('span',{},lab),x);
      return el('div',{class:'strow'+(s.done_at?' stdone':'')},state,fl('השלב',tx,'w-text'),fl('סוג',kd),fl('תאריך',dt),fl(s.kind==='follow'?'כל כמה ימים':'כמות',tot),rm);
    }),
    el('div',{},el('button',{class:'btn small',type:'button',onclick:()=>{st.push({id:'s'+Date.now().toString(36),text:'',kind:'step',due:null,count:null,total:null,done_at:null,result:null});draw();setTimeout(()=>{const x=document.getElementById('st-'+(st.length-1)+'-text');x&&x.focus()},0)}},'+ הוסף שלב')));
  };
  draw();
  wrap.getStages=()=>st.filter(s=>(s.text||'').trim()).map(s=>({id:s.id||('s'+Math.random().toString(36).slice(2,8)),text:s.text.trim(),kind:s.kind||'step',due:s.due||null,
    total:s.kind==='count'?Math.max(1,parseInt(s.total)||1):null,count:s.kind==='count'?Math.min(s.count||0,Math.max(1,parseInt(s.total)||1)):null,
    every:s.kind==='follow'?Math.max(1,parseInt(s.every)||1):null,checks:s.kind==='follow'?(s.checks||0):null,last_check:s.kind==='follow'?(s.last_check||null):null,
    done_at:s.done_at||null,result:s.result||null}));
  return wrap;
}

