/* ---------- contacts UI ---------- */
let cSearch=''; /* IMP-287 (CNT-51): מה שהוקלד בחיפוש איש קשר */
let cSel=null, cDrawer=false; /* IMP-339 (CNT-65, BOX-61): איש הקשר שנבחר ברשימה; בטלפון – הפרטים פתוחים במגירה */
function copyBtn(val,valEl){
  return el('button',{class:'btn ghost small',type:'button',onclick:e=>{
    const b=e.currentTarget; const done=()=>{b.textContent='✓ הועתק';setTimeout(()=>b.textContent='📋 העתק',1500)};
    const fallback=()=>{try{const r=document.createRange();r.selectNodeContents(valEl);const s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='מסומן, העתק ב-Ctrl+C'}catch(_){}};
    copyText(val).then(ok=>ok?done():fallback())
  }},'📋 העתק');
}
function field(label,val,extra){
  const v=el('span',{class:'cval',dir:'ltr'},val);
  return el('div',{class:'cfield'},el('span',{class:'clabel'},label),v,copyBtn(val,v),extra||null);
}
function siteField(url,title){ /* S-177: שם לקישור האתר – השם, ולידו הכתובת הקצרה באפור */
  const href=/^https?:\/\//i.test(url)?url:'https://'+url;
  let host=url; try{host=new URL(href).hostname.replace(/^www\./,'')}catch(_){}
  /* IMP-331 (CNT-64): שורת האתר (CNT-5) היא עצמה הקישור; בלי כפתור "פתח אתר" נפרד (CNT-8 הוסר – היזם, 13/12) */
  const v=el('a',{class:'cval csite',href,target:'_blank',rel:'noopener',dir:title?'rtl':'ltr',title:'פתח את האתר בלשונית חדשה'},
    ...(title?[el('bdi',{},title),' ',el('span',{class:'shost',dir:'ltr'},'('+host+')')]:[host]),el('span',{class:'sext','aria-hidden':'true'},' ↗'));
  return el('div',{class:'cfield'},el('span',{class:'clabel'},'🌐 אתר'),v,copyBtn(href,v));
}
const gmail=(to,subject)=>'https://mail.google.com/mail/?view=cm&fs=1&to='+encodeURIComponent(to)+(subject?'&su='+encodeURIComponent(subject):'');
let prepOpen=null, prepAsk=null;
function afterCall(t){
  const cur=tasks.find(x=>x.id===t.id)||t; const i=activeIdx(cur); const s=i>=0?cur.stages[i]:null;
  const close=()=>{prepAsk=null;prepOpen=null;render()};
  if(!s){close();return null}
  const q=s.kind==='follow'?'האם קיבלת את מה שחיכית לו?':(s.kind==='check'?'האם זה הצליח?':(s.kind==='count'?'האם היה מימוש נוסף?':'האם השלב הזה בוצע?'));
  const yes=s.kind==='follow'?'כן, התקבל':(s.kind==='check'?'כן, הצליח':(s.kind==='count'?'כן, +1':'כן, בוצע'));
  const type=s.kind==='follow'||s.kind==='check'?'ok':(s.kind==='count'?'plus':'step');
  return el('div',{class:'cprep'},
    el('div',{class:'title'},'נשמר בפירוט. '+q),
    el('div',{class:'small-hint',style:'margin:0'},'עכשיו: '+stageLabel(s)),
    el('div',{class:'quick'},
      el('button',{class:'btn small primary',type:'button',onclick:()=>{prepAsk=null;prepOpen=null;stageAction(cur,i,type)}},yes),
      s.kind==='follow'?el('button',{class:'btn small',type:'button',onclick:()=>{prepAsk=null;prepOpen=null;stageAction(cur,i,'notyet')}},'עדיין לא – בדיקה הבאה ב־'+shortD(addDays(s.every||1))):null,
      el('button',{class:'btn small ghost',type:'button',onclick:close},s.kind==='follow'?'לא קשור, סגור':'עדיין לא, סגור')),
    xBtn('סגור',close) /* IMP-240 (TSK-52) */);
}
function callPrep(c,related){
  const rows=related.map(t=>{
    const a=activeStage(t);
    const inp=el('input',{id:'cp-'+t.id,placeholder:'מה סוכם בשיחה לגבי #'+t.num+'?'});
    return {t,inp,el:el('div',{class:'cprow'},
      el('div',{},el('strong',{},'#'+t.num+' '),t.text),
      el('div',{class:'small-hint',style:'margin:0'},a?'עכשיו: '+stageLabel(a):(t.nag?'מנדנד':(t.due?'תאריך: '+shortD(t.due):'בהזדמנות'))),
      inp)};
  });
  const go=()=>{let n=0;rows.forEach(r=>{const v=r.inp.value.trim();if(v){save('tasks',r.t.id,{notes:logLine(r.t.notes||'','שיחה עם '+c.name+': '+v)});n++}});
    toast(n?'נשמר בפירוט של '+(n===1?'משימה אחת':n+' משימות'):'לא נכתב דבר');
    if(n){const m=rows[0].t; if(rows[0].inp.value.trim()&&m.status!=='done'&&activeStage(m)){prepAsk=m.id;render()} else prepOpen=null}};
  const more=rows.slice(1);
  const shut=()=>{prepOpen=null;prepAsk=null;render()};
  const cp=el('div',{class:'cprep'},el('div',{class:'title'},'שיחה עם '+c.name+' על המשימה הזו: מה סוכם?'),rows[0].el,
    more.length?el('div',{class:'small-hint',style:'margin:8px 0 0'},'עוד '+(more.length===1?'משימה פתוחה':more.length+' משימות פתוחות')+' מול '+c.name+' (כדאי להזכיר באותה שיחה):'):null,
    ...more.map(r=>r.el),
    el('div',{class:'quick'},el('button',{class:'btn small primary',type:'button',onclick:go},'שמור מה שסוכם'),
      el('button',{class:'btn small ghost',type:'button',onclick:()=>{prepOpen=null;prepAsk=null;render()}},'סגור ללא שמירה')));
  /* IMP-240 (TSK-52): X אדום; אם נכתב משהו – "לשמור?" */
  cp.append(xBtn('סגור את תיעוד השיחה',()=>{if(rows.some(r=>r.inp.value.trim())) xAsk(cp,{save:()=>{go();if(!prepAsk){prepOpen=null;render()}},discard:shut}); else shut()}));
  return cp;
}
let newTaskFor=null, newTaskDone=null; let linkFor=null, linkDone=null; /* S-170: קשר איש קשר למשימה קיימת */ // CNT-12/CNT-14: יצירת משימה מכרטיס איש קשר (S-70)
function openSearchFilter(q){if(!q)return;searchFilter=q;personFilter=null;ctxFilter='';sfDoneOpen=false;showLater=true;query='';document.getElementById('search').value='';openId=null;tab='all';render();document.getElementById('tabs').scrollIntoView({behavior:'smooth',block:'start'})}
function openPeople(c){personOpen=null;personFilter=c.id;searchFilter=null;ctxFilter='';showLater=true;query='';document.getElementById('search').value='';openId=null;tab='all';render();document.getElementById('tabs').scrollIntoView({behavior:'smooth',block:'start'})}
/* IMP-217 (CNT-17): מה שהוקלד בשורה "משימה חדשה" / "קשר למשימה קיימת" בכרטיס איש קשר נשמר כשעוברים למקום אחר (למשל "N משימות") וחוזרים */
const cDraft={};
async function createForContact(c,txt){
  const v=(txt||'').trim(); if(!v) return; delete cDraft['n'+c.id];
  const num=await allocNum(); if(num==null) return; /* IMP-208 */
  /* S-86: אחרי "צור" בכרטיס – עוברים מיד לחלון העריכה. S-90: מיד, בלי לחכות לשמירה ברשת */
  await create('tasks',{num,text:v,status:'inbox',due:null,list:null,contact_ids:[c.id],vs_id:c.id,created:new Date().toISOString()}, /* ב4 (T132): "מול מי" הוא איש הקשר שממנו נוצרה */
    id=>{newTaskFor=null; newTaskDone=null; openNewTask(id,'נוצרה #'+num+', מקושרת ל'+c.name+'. אפשר לערוך עכשיו.')});
}
/* ח3 (T140, היזם 13/12, בחירה א): השורה שמתחת לשם – בלי חברה, מחלקה או תפקיד שכבר כתובים בשם */
const subLine=(c,parts)=>{const nm=c.name||''; return parts.filter(x=>x&&!nm.includes(x)).join(' · ')};
function contactCard(c,{subject,manage=false,task=null,inTask=null,inEditor=null}={}){
  const related=open().filter(t=>taskOfContact(t,c)); /* IMP-358: גם "מול מי" */
  const details=[
    ...allPhones(c).map(x=>field('📞 טלפון',x.v,x.label?el('span',{class:'xlbl'},'('+x.label+')'):null)),
    ...allEmails(c).map(x=>{const f=field('✉️ דוא"ל',x.v,el('a',{class:'btn primary small',href:gmail(x.v,subject),target:'_blank',rel:'noopener'},'כתוב מייל ב-Gmail'));if(x.label){const b=f.lastChild;f.insertBefore(el('span',{class:'xlbl'},'('+x.label+')'),b)}return f}),
    c.site?siteField(c.site,c.site_title):null,
    (!allPhones(c).length&&!allEmails(c).length&&!c.site)?el('div',{class:'small-hint'},'לא נרשמו טלפון, דוא"ל או אתר.'):null];
  /* S-158: חברה, תפקיד, וסוג איש קשר (גורם / עבורו אני מטפל) */
  const sub=subLine(c,[c.role,c.department,c.company]); /* IMP-289 (CNT-53): גם מחלקה; IMP-318 וח3 (T140): מה שכבר כתוב בשם לא חוזר */
  const head=el('div',{class:'chead'},el('div',{},el('span',{class:'cname'},c.name),c.kind==='client'?el('span',{class:'ckind'},'עבורו אני מטפל'):null,sub?el('div',{class:'csub'},'🏢 '+sub):null));
  /* S-200: בכרטיס שנפתח מתוך משימה (בשורה ובחלון העריכה) אין "ערוך" ו"הסר מהמשימה" – הם כבר ✏️ ו-➖ בשורה שמעל (היזם בחר א, 18/11) */
  /* ה3 (T138, היזם 18/12 ו-20/12: "EDT-39: השם מופיע פעמיים בשני הכרטיסים"): בכרטיס שנפתח מתחת לשורה של איש הקשר – בלי השם, כי הוא כבר בשורה */
  if(inEditor||inTask){const hd=(c.kind==='client'||sub)?el('div',{class:'chead'},el('div',{},c.kind==='client'?el('span',{class:'ckind'},'עבורו אני מטפל'):null,sub?el('div',{class:'csub'},'🏢 '+sub):null)):null;
    return el('div',{class:'ccard'},...(hd?[hd]:[]),...details)}
  if(!manage||task) return el('div',{class:'ccard'},head,...details);
  /* S-178: כמו בשורת משימה – בצד שמאל "⚡ פעולות" ו"📋 משימות", מתקפלים; כשפתוח, הכפתור והתוכן כרטיס אחד */
  const main=el('div',{class:'cmain'},head,...details);
  const cfTg=(cls,txt,open,set)=>el('button',{class:'foldbtn '+cls,type:'button','aria-expanded':String(open),
      onclick:()=>{if(open) set.delete(c.id); else {cTasksOpen.delete(c.id); if(editContact!==c.id) cActsOpen.delete(c.id); set.add(c.id)} /* IMP-236: נפתח אחד – השני באותו איש קשר נסגר (חוץ מטופס עריכה פתוח) */ render();focusSoon('#ccard-'+CSS.escape(c.id)+' .foldbtn.'+cls);if(!open)reveal('#ccard-'+CSS.escape(c.id),'#ccard-'+CSS.escape(c.id)+' .foldbtn.'+cls)}},
      el('span',{},txt),el('span',{class:'fcaret','aria-hidden':'true'},open?'▴':'▾'));
  const cActs=el('div',{class:'acts'},
      el('button',{class:'edbtn',type:'button','aria-label':'ערוך את '+c.name,onclick:()=>{editContact=c.id;render();reveal('.cform','#ccard-'+CSS.escape(c.id))}},el('span',{'aria-hidden':'true'},'✏️'),'ערוך'),
      el('button',{class:'trash',type:'button','aria-label':'מחק את '+c.name,onclick:()=>removeContact(c)},el('span',{'aria-hidden':'true'},'🗑️'),'מחק'));
  const n=related.length;
  const side=el('div',{class:'cside'},
    n?el('button',{class:'tlink ctasks',type:'button','aria-label':'הצג את המשימות הפתוחות של '+c.name,onclick:()=>openPeople(c)},n===1?'משימה אחת':n+' משימות'):el('span',{class:'cnone'},'אין משימות'),
    /* IMP-358 (CNT-2, היזם 16/12/2026: "זה רק כותב את מס' המשימות ללא הנושא שלהם... זה צריך להיות כמו [HDR-4]"): מתחת ל"N משימות" – כל משימה
       במספר ובנושא שלה, כמו רשימת התוצאות של שדה היצירה / החיפוש (BOX-15). לחיצה עוברת למשימה. רשימה ארוכה נגללת בתוך התיבה */
    n?el('div',{class:'ctlist',role:'list','aria-label':'המשימות הפתוחות של '+c.name},
      ...related.map(t=>el('button',{class:'ritem',type:'button',role:'listitem',onclick:()=>goTask(t)},(t.num?'#'+t.num+' ':'')+(t.text||'')))):null);
  /* S-199: "＋ הוסף ▾" בכותרת של "📋 משימות", כמו "＋ הוסף" בכרטיס "אנשי קשר" של משימה (IMP-169) */
  const tAdd=addMenu('ct-tadd',[
    {label:'📋 משימה חדשה',cls:'cnewbtn',run:()=>{newTaskFor=c.id;newTaskDone=null;linkFor=null;linkDone=null;render();setTimeout(()=>{const f=document.getElementById('cnew-'+c.id);if(f)f.focus()},30)}},
    {label:'🔗 קשר למשימה קיימת…',cls:'clinkbtn',run:()=>{linkFor=c.id;linkDone=null;newTaskFor=null;newTaskDone=null;render();setTimeout(()=>{const f=document.getElementById('clink-'+c.id);if(f)f.focus()},30)}}]);
  const oa=cActsOpen.has(c.id), ot=cTasksOpen.has(c.id);
  const fa=cfTg('fa','⚡ פעולות',oa,cActsOpen), ft=cfTg('ft','📋 משימות · '+n,ot,cTasksOpen);
  /* IMP-350 (במקום IMP-240, CNT-49): "פעולות" ו"משימות" הן לשוניות – לחיצה נוספת על הלשונית סוגרת, בלי X אדום בתוך החלונית (כמו הלשוניות במשימה, IMP-348) */
  const fold=el('div',{class:'fold cfold'},oa?el('div',{class:'accard'},fa,cActs):fa,ot?el('div',{class:'tkcard'},ft,tAdd,side):ft);
  const card=el('div',{class:'ccard cgrid cfgrid',id:'ccard-'+c.id},main,fold);
  if(linkFor===c.id){ /* S-170: שורה מתחת לכרטיס – חיפוש לפי מילה או מספר, לחיצה משייכת מיד */
    const list=el('div',{class:'clist'});
    const inp=el('input',{id:'clink-'+c.id,value:cDraft['l'+c.id]||'',placeholder:'חפש משימה לפי מילה או מספר',oninput:()=>{cDraft['l'+c.id]=inp.value;fill()},onkeydown:e=>{if(e.key==='Escape'){delete cDraft['l'+c.id];linkFor=null;render()}else if(e.key==='Enter'){e.preventDefault();/* ט5 (T149): מספר מלא – Enter בוחר רק את המשימה עם המספר הזה. אם היא כבר מקושרת – הודעה, ולא מקשרים משימה אחרת */const q=inp.value.trim().replace(/^#/,'');if(/^\d+$/.test(q)){const t=tasks.find(x=>String(x.num)===q);if(t&&(t.contact_ids||[]).includes(c.id)){toast('משימה #'+q+' כבר מקושרת.');return}const m=[...list.querySelectorAll('.clinkitem')].find(x=>x.textContent.startsWith('#'+q+' '));if(m)m.click();else toast('לא נמצאה משימה פתוחה #'+q+'.');return}const b=list.querySelector('.clinkitem');if(b)b.click()}}});
    const fill=()=>{const q=inp.value.trim().replace(/^#/,''), isNum=/^\d+$/.test(q);
      const pool=tasks.filter(t=>t.status!=='done'&&!(t.contact_ids||[]).includes(c.id)).filter(t=>!q||(isNum?String(t.num).startsWith(q):(t.text||'').includes(q)||(t.list||'').includes(q))).sort((a,b)=>(isNum?(String(b.num)===q)-(String(a.num)===q):0)||(b.num||0)-(a.num||0)).slice(0,8); /* ט3 (T145): מספר מלא – המשימה המדויקת ראשונה */
      list.replaceChildren(...(pool.length?pool.map(t=>el('button',{class:'clinkitem',type:'button',onclick:()=>{delete cDraft['l'+c.id];linkFor=null;linkDone={cid:c.id,num:t.num};save('tasks',t.id,{contact_ids:[...new Set([...(t.contact_ids||[]),c.id])]});toast((c.name||'')+' קושר למשימה #'+t.num+'.')}},'#'+t.num+' '+(t.text||''))):[el('div',{class:'small-hint'},'לא נמצאה משימה פתוחה מתאימה.')]))};
    fill();
    card.append(el('div',{class:'cnew clink'},el('div',{class:'clrow'},inp,el('button',{class:'btn ghost small',type:'button',onclick:()=>{delete cDraft['l'+c.id];linkFor=null;render()}},'סגור')),list));
  } else if(linkDone&&linkDone.cid===c.id){
    const t=tasks.find(x=>x.num===linkDone.num);
    card.append(el('div',{class:'cnew done clink'},el('span',{},'✓ '+(c.name||'')+' קושר למשימה #'+linkDone.num+'. '),
      t?el('button',{class:'tlink',type:'button',onclick:()=>{linkDone=null;goTask(t)}},'פתח'):null,
      el('button',{class:'btn ghost small',type:'button',style:'margin-inline-start:auto',onclick:()=>{linkDone=null;render()}},'סגור')));
  } else if(newTaskFor===c.id){
    const inp=el('input',{id:'cnew-'+c.id,value:cDraft['n'+c.id]||'',oninput:()=>{cDraft['n'+c.id]=inp.value},placeholder:'מה המשימה? (מקושרת ל'+c.name+'; אחרי "צור" ייפתח חלון העריכה)',onkeydown:e=>{if(e.key==='Enter'){e.preventDefault();createForContact(c,inp.value)}else if(e.key==='Escape'){delete cDraft['n'+c.id];newTaskFor=null;render()}}}); /* IMP-217 */
    card.append(el('div',{class:'cnew'},inp,
      el('button',{class:'btn primary small',type:'button',onclick:()=>createForContact(c,inp.value)},'צור'),
      el('button',{class:'btn ghost small',type:'button',onclick:()=>{delete cDraft['n'+c.id];newTaskFor=null;render()}},'סגור')));
  } else if(newTaskDone&&newTaskDone.cid===c.id){
    const t=tasks.find(x=>x.num===newTaskDone.num);
    card.append(el('div',{class:'cnew done'},el('span',{},'✓ נוצרה #'+newTaskDone.num+' ב"למיון", מקושרת ל'+c.name+'. '),
      t?el('button',{class:'tlink',type:'button',onclick:()=>{newTaskDone=null;goTask(t)}},'פתח'):null,
      el('button',{class:'btn ghost small',type:'button',style:'margin-inline-start:auto',onclick:()=>{newTaskDone=null;render()}},'סגור')));
  }
  return card;
}
/* IMP-300 (CNT-56, CNT-57): טלפון = קידומת (רשימה) + מספר. נשמר כמו קודם, כמחרוזת אחת ("050-1234567", "*1234", "1-800-123456").
   מספר קיים שלא מתפרק לקידומת מהרשימה (למשל עם מילים, או מחו"ל) – נשאר כמו שהוא בשדה המספר, בלי קידומת */
const PFX=['050','051','052','053','054','055','056','058','02','03','04','08','09','072','073','074','075','076','077','1-800','*'];
function splitPhone(v){v=(v||'').trim(); if(!v) return ['',''];
  if(v[0]==='*'){const r=v.slice(1).replace(/[\s-]/g,''); return /^\d+$/.test(r)?['*',r]:['',v]}
  if(!/^[\d\s\-+().]+$/.test(v)) return ['',v];
  let d=v.replace(/\D/g,''); if(v.startsWith('+')){if(!d.startsWith('972')) return ['',v]; d='0'+d.slice(3)}
  if(d.startsWith('1800')&&d.length>4) return ['1-800',d.slice(4)];
  const p=PFX.find(x=>/^\d+$/.test(x)&&x.length===3&&d.startsWith(x)&&d.length>3)||PFX.find(x=>/^\d+$/.test(x)&&x.length===2&&d.startsWith(x)&&d.length>2);
  if(p) return [p,d.slice(p.length)];
  const m=v.match(/^(\d{2,4})-(\d[\d-]*)$/); return m?[m[1],m[2]]:['',v]} /* IMP-325: קידומת שנוספה ידנית ("079-1234567") */
/* IMP-325 (CNT-56): ברשימה – רק הקידומות שקיימות באנשי הקשר (בלי אנשי קשר – הרשימה המלאה), ובסוף "➕ קידומת אחרת" */
function usedPrefixes(){const s=new Set(); for(const c of contacts) for(const x of allPhones(c)){const p=splitPhone(x.v)[0]; if(p) s.add(p)}
  if(!s.size) return PFX.slice();
  return [...s].sort((a,b)=>(a==='*')-(b==='*')||a.localeCompare(b))}
function joinPhone(p,n){n=(n||'').trim(); if(!n) return ''; if(!p) return n; if(p==='*') return '*'+n.replace(/^\*/,''); return p+'-'+n}
function telField(v,attrs){const [a,b]=splitPhone(v);
  const L=usedPrefixes(); if(a&&!L.includes(a)) L.push(a);
  let sel=el('select',{class:'tpfx','aria-label':'קידומת',title:'קידומת'},el('option',{value:''},'קידומת'),...L.map(x=>el('option',{value:x},x)),el('option',{value:'+'},'➕ קידומת אחרת…')); sel.value=a;
  /* "קידומת אחרת" – השדה הופך לשדה כתיבה קטן (בלי חלון קופץ) */
  sel.addEventListener('change',()=>{if(sel.value!=='+') return; const id=sel.id; const t=el('input',{class:'tpfx tpfx-own','aria-label':'קידומת',placeholder:'קידומת',dir:'ltr',inputmode:'tel',maxlength:'6'}); if(id) t.id=id; sel.replaceWith(t); sel=t; t.focus()});
  const inp=el('input',{...attrs,value:b,dir:'ltr',inputmode:'tel'});
  /* מספר מלא שנכתב בלי קידומת (למשל 0501234567) – הקידומת נבחרת לבד ביציאה מהשדה */
  /* קידומת שאינה ברשימה (למשל מספר מלא שנכתב ידנית) – נוספת לרשימה לפני "קידומת אחרת" */
  const setP=x=>{if(x&&sel.tagName==='SELECT'&&![...sel.options].some(o=>o.value===x)) sel.insertBefore(el('option',{value:x},x),sel.lastChild); sel.value=x};
  inp.addEventListener('blur',()=>{if(sel.value) return; const [x,y]=splitPhone(inp.value); if(x){setP(x); inp.value=y}});
  const w=el('div',{class:'tel',dir:'ltr'},sel,inp); w.get=()=>joinPhone(sel.value,inp.value); w.set=v=>{const [x,y]=splitPhone(v); setP(x); inp.value=y}; w.inp=inp; w.setP=setP; return w}
function contactForm(c,opts){ /* S-161: opts.onDone – עריכה בתוך חלון העריכה של משימה: שמירה בלי לצייר מחדש את המסך */
  const f=k=>c?c[k]||'':'';
  /* IMP-302 (CNT-58, CNT-59): שם פרטי + שם משפחה. איש קשר חדש – שני שדות. איש קשר קיים בלי פיצול – שדה "שם" אחד וכפתור "✂️ פצל",
     שמציע פיצול; הפיצול נשמר רק ב"שמור" (אישור לכל איש קשר בנפרד). name נשאר השם המלא (פרטי + משפחה), כך שכל השאר לא משתנה */
  let split=!c||c.first_name!=null;
  /* IMP-318: חברה בלי איש קשר (org) – שדה השם ריק, והשם נבנה בשמירה מהחברה והמחלקה */
  const name=el('input',{id:'c-name',value:c&&c.org?'':split?(c?c.first_name||'':''):f('name'),placeholder:c&&c.org?'שם איש קשר (לא חובה)':'למשל: מורן'});
  const last=el('input',{id:'c-last',value:f('last_name'),placeholder:'למשל: כהן'});
  const phone=telField(f('phone'),{id:'c-phone'}); phone.querySelector('.tpfx').id='c-phone-pfx'; /* IMP-300 */
  /* ה4 (T141, היזם 20/12: "טלפון וקידומת לא אחידים"): לקידומת תווית משלה בתוך התיבה, כמו בשאר השדות */
  {const pf=phone.querySelector('.tpfx'), pw=el('span',{class:'pfxw'}); pf.replaceWith(pw); pw.append(el('label',{for:'c-phone-pfx'},'קידומת'),pf); if(pf.options&&pf.options[0]&&pf.options[0].value==='') pf.options[0].textContent='–'} /* בלי "קידומת קידומת": התווית כבר אומרת מה השדה */
  const email=growField({id:'c-email',dir:'ltr',inputmode:'email',autocomplete:'email'},f('email'),{nospace:true}); /* IMP-357: כתובת ארוכה גלויה כולה */
  /* S-146: שורות נוספות (CNT-29 שדה, CNT-30 תווית, CNT-31 ✕, CNT-32/33 "+ נוסף") */
  const xRows=(kind,init)=>{const box=el('div',{class:'xrows'});const rows=[];
    const add=(x={v:'',label:''},focus)=>{const tf=kind==='phone'?telField(x.v,{class:'xval xphone',placeholder:'טלפון נוסף'}):null; /* IMP-300 */
      const inp=tf?tf.inp:growField({class:'xval x'+kind,dir:'ltr',inputmode:'email',placeholder:'דוא"ל נוסף'},x.v,{nospace:true});
      const sel=el('select',{class:'xlab','aria-label':'תווית'},...CLABELS.map(l=>el('option',{value:l},l)));sel.value=CLABELS.includes(x.label)?x.label:'כללי';
      const row=el('div',{class:'xrow'},tf||inp,sel);const r={inp,sel,row,get:()=>tf?tf.get():inp.value};
      row.append(el('button',{class:'xdel',type:'button',title:'הסר','aria-label':'הסר',onclick:()=>{row.remove();rows.splice(rows.indexOf(r),1)}},'🗑️'));
      rows.push(r);box.insertBefore(row,addBtn);if(focus)inp.focus()};
    const addBtn=el('button',{class:'xadd x'+kind+'-add',type:'button',onclick:()=>add(undefined,true)},kind==='phone'?'+ טלפון נוסף':'+ דוא"ל נוסף');
    box.append(addBtn);xList(init).forEach(x=>add(x));
    box.values=()=>rows.map(r=>({v:r.get().trim(),label:r.sel.value})).filter(x=>x.v);
    box.shift=()=>{const r=rows.shift(); if(!r) return null; r.row.remove(); return r.get()}; /* IMP-288 */
    return box};
  const xPhones=xRows('phone',c&&c.phones), xEmails=xRows('email',c&&c.emails);
  /* IMP-288 (CNT-52): 🗑️ גם לטלפון ולדוא"ל הראשונים – מנקה את השדה; אם יש נוסף, הנוסף הראשון עולה למקומו */
  const mainRow=(inp,extra,what)=>el('div',{class:'xrow xmain'},inp,el('button',{class:'xdel xdel-main',type:'button',title:'הסר '+what,'aria-label':'הסר '+what,onclick:()=>{const nx=extra.shift(); if(inp.set){inp.set(nx==null?'':nx); inp.inp.focus()} else {inp.value=nx==null?'':nx; inp.focus()}}},'🗑️')); /* IMP-300: בטלפון – קידומת + מספר */
  const site=growField({id:'c-site',dir:'ltr',inputmode:'url',placeholder:'למשל: www.amazon.com/contact-us'},f('site'),{nospace:true}); /* IMP-357 */
  const siteTitle=el('input',{id:'c-site-title',value:f('site_title'),placeholder:'למשל: צור קשר עם אמזון'}); /* S-177 */
  /* IMP-308 (CNT-21 הוסר): שדה "הערה" הוסר. 2 ההערות שהיו הועברו (באישור היזם): איש קשר אחד – למחלקה ולטלפון נוסף; אמזון – לשם הקישור לאתר. הטופס לא כותב note */
  const company=el('input',{id:'c-company',value:f('company'),list:'c-companies',placeholder:'למשל: מגדל ביטוח'});
  const cdl=el('datalist',{id:'c-companies'},...[...new Set(contacts.map(x=>x.company).filter(Boolean))].sort().map(x=>el('option',{value:x})));
  const dept=el('input',{id:'c-dept',value:f('department'),placeholder:'למשל: שירות לקוחות'}); /* IMP-289 (CNT-53) */
  const role=el('input',{id:'c-role',value:f('role'),placeholder:'למשל: סוכנת ביטוח, גזברית'});
  const kind=el('select',{id:'c-kind'},el('option',{value:''},'גורם (מטפל, חברה, נותן שירות)'),el('option',{value:'client'},'עבורו אני מטפל (בן משפחה, לקוח)'));kind.value=f('kind')||'';
  /* IMP-301 (CNT-25 הוסר): השדה "מילת זיהוי" והתצוגה שלו (BOX-17) הוסרו מהטופס. מילים שכבר נשמרו (keys) נשארות בנתונים ולא נמחקות:
     בדיקת המייל ממשיכה להשתמש בהן, ובלעדיהן – במילה הראשונה בשם, כמו קודם. הטופס לא כותב את השדה keys בכלל */
  let softOk=null;
  /* ב1 (T128, דוח הקבלה של 286): collect בונה את הנתונים מהטופס. init – אותו דבר ברגע הפתיחה; "שמור" באיש קשר קיים כותב רק מה שהשתנה מאז, כמו בחלון המשימה (IMP-345) */
  const collect=()=>{
    const data={name:split?[name.value.trim(),last.value.trim()].filter(Boolean).join(' '):name.value.trim(),phone:phone.get().trim(),email:email.value.trim(),phones:xPhones.values(),emails:xEmails.values(),site:site.value.trim()||null,site_title:siteTitle.value.trim()||null,company:company.value.trim()||null,department:dept.value.trim()||null,role:role.value.trim()||null,kind:kind.value||null};
    if(!data.phone&&data.phones.length) data.phone=data.phones.shift().v; if(!data.email&&data.emails.length) data.email=data.emails.shift().v;
    if(split){data.first_name=name.value.trim(); data.last_name=last.value.trim()||null} /* IMP-302 */
    /* IMP-318 (BOX-41): אין שם אבל יש חברה – נשמר כחברה: השם = החברה · המחלקה */
    /* IMP-323: בורר "🏢 חברה / מחלקה" – השם תמיד מהחברה והמחלקה */
    data.org=null; if(isOrg||(!data.name&&data.company)){data.name=[data.company,data.department].filter(Boolean).join(' · '); data.org=true; data.first_name=null; data.last_name=null}
    return data};
  let init=null, raw0=null;
  const commit=()=>{
    const data=collect();
    if(isOrg&&!data.company){company.focus({preventScroll:true});cfErr('חסר שם החברה. כתוב אותו ולחץ שוב "שמור".');return}
    if(!data.name){name.focus({preventScroll:true});cfErr('חסר שם. כתוב שם של איש קשר, או שם של חברה בשדה "חברה / גוף", ולחץ שוב "שמור".');return}
    /* IMP-212 (CNT-23, CNT-29): דוא"ל לא תקין – לא שומרים, ואומרים איזה */
    const badE=[data.email,...(data.emails||[]).map(x=>x.v)].find(x=>x&&!EMAIL_RE.test(x));
    if(badE){cfErr('כתובת הדוא"ל "'+badE+'" לא תקינה, ולכן איש הקשר לא נשמר. תקן אותה ולחץ שוב "שמור".');email.focus({preventScroll:true});return}
    const dup=findDupContact(data,c&&c.id,true); const cd=x=>[x.company,x.department].filter(Boolean).join(' · ');
    if(dup){cfErr('"'+dup.name+'"'+(cd(dup)?' ('+cd(dup)+')':'')+' כבר קיים, ולכן לא נשמר שוב. אם זו מחלקה אחרת, כתוב אותה בשדה "מחלקה" ולחץ שוב "שמור".');dept.focus({preventScroll:true});return}
    /* IMP-316: אותו טלפון או דוא"ל – אזהרה; לחיצה שנייה על "שמור" שומרת (למשל מחלקה עם מספר משותף) */
    const soft=findSoftDup(data,c&&c.id);
    if(soft&&softOk!==soft.id){softOk=soft.id;cfErr('ל"'+soft.name+'"'+(cd(soft)?' ('+cd(soft)+')':'')+' יש אותו טלפון או דוא"ל. אם זה בסדר, לחץ שוב "שמור".');return}
    /* ב1: שדה שהמשתמש לא שינה בטופס, והשתנה בינתיים מבחוץ (למשל מהמייל) – לא נכתב, כדי לא לדרוס את הערך החדש. כל שאר השדות נכתבים כמו קודם */
    if(c&&init&&raw0){const J=v=>JSON.stringify(v===undefined?null:v), cur=contacts.find(x=>x.id===c.id)||c;
      for(const k of Object.keys(data)) if(J(data[k])===J(init[k])&&J(cur[k])!==J(raw0[k])) delete data[k]}
    if(opts&&opts.onDone&&c){const cc=contacts.find(x=>x.id===c.id); const prev={}; if(cc){for(const k in data) prev[k]=Object.prototype.hasOwnProperty.call(cc,k)?cc[k]:undefined; Object.assign(cc,data)}
      /* IMP-209 (CNT-26): כשל בשמירת איש קשר מתוך חלון העריכה של משימה – הערכים הקודמים חוזרים (רק בשדות שלא השתנו מאז ממקור אחר), כמו save (IMP-207) */
      if(db) Store.update('contacts',c.id,data).catch(()=>{const cur=contacts.find(x=>x.id===c.id);
        if(cur){for(const k in prev){if(cur[k]!==data[k]) continue; if(prev[k]===undefined) delete cur[k]; else cur[k]=prev[k]}}
        if(!busy()) render(); showBanner('איש הקשר לא נשמר, והפרטים הקודמים חזרו. נסה שוב.')});
      opts.onDone(true); return}
    if(c){editContact=null;save('contacts',c.id,data)} else {editContact=null;create('contacts',data)}
  };
  /* IMP-312 (CNT-60): כשהשמירה נעצרת – ההודעה מופיעה בתוך הטופס, מתחת ל"שמור", ולא בראש הדף (שם לא ראו אותה: "לוחץ שמור ולא ניתן לשמור", היזם 10/12/2026) */
  const errBox=el('div',{class:'cf-err',role:'alert',hidden:true});
  const saveBtn=el('button',{class:'btn primary cf-save',type:'button',onclick:()=>commit()},el('span',{'aria-hidden':'true'},'💾'),' שמור');
  function cfErr(m){errBox.textContent='⚠️ '+m; errBox.hidden=false; const a=saveBtn.parentElement; if(a&&a.previousElementSibling!==errBox) a.before(errBox); /* IMP-349: מעל שורת הכפתורים שבתחתית הטופס */ /* ליד "שמור" – גם כשהכפתורים עברו לתיבת "פעולות" (היזם 10/12: "זה צריך להופיע ליד כפתור [CNT-26]") */ errBox.scrollIntoView({block:'center'})}
  const cancel=()=>{if(opts&&opts.onDone){opts.onDone(false);return} editContact=null;if(c)cActsOpen.delete(c.id);render()}; /* S-184: ביטול סוגר גם את "⚡ פעולות" */
  const nameRow=el('div',{class:'two'});
  /* IMP-323 (שלב 5, ההדמיה מ-10/12; היזם 11/12: "בורר בשלב 5"): בראש הטופס – "🏢 חברה / מחלקה" או "👤 אדם".
     חברה: שם החברה, מחלקה וסוג בשורה הראשונה, בלי שם פרטי, שם משפחה ותפקיד. אדם: כמו קודם */
  let isOrg=!!(c&&c.org);
  const entTog=el('div',{class:'etog',role:'group','aria-label':'איש הקשר הוא'});
  const orgRow=el('div',{class:'two three'});
  const fld=(id,lab,...x)=>el('div',{},el('label',{for:id},lab),...x);
  const drawName=()=>{
    entTog.replaceChildren(el('span',{class:'etl'},'זה:'),...[[true,'🏢 חברה / מחלקה'],[false,'👤 אדם']].map(([v,l])=>
      el('button',{type:'button',class:v===isOrg?'on':'','aria-pressed':String(v===isOrg),onclick:()=>{if(isOrg!==v){isOrg=v;drawName()}}},l)));
    if(isOrg){nameRow.className='two three'; orgRow.hidden=true;
      nameRow.replaceChildren(fld('c-company','שם החברה / הגוף',company,cdl),fld('c-dept','מחלקה',dept),fld('c-kind','סוג',kind)); return}
    orgRow.hidden=false; orgRow.replaceChildren(fld('c-company','חברה / גוף',company,cdl),fld('c-dept','מחלקה',dept),fld('c-role','תפקיד',role)); /* IMP-289 (CNT-53) */
    nameRow.className=split?'two three':'two';
    nameRow.replaceChildren(...[
      el('div',{},el('label',{for:'c-name'},split?'שם פרטי':'שם'),name,
        split?null:el('button',{class:'c-split',type:'button',title:'מציע פיצול לפי המילה הראשונה. אפשר לתקן, ונשמר רק ב"שמור"',onclick:()=>{
          const w=name.value.trim().split(/\s+/).filter(Boolean); name.value=w[0]||''; last.value=w.slice(1).join(' '); split=true; drawName(); last.focus()}},'✂️ פצל לשם פרטי ושם משפחה')),
      split?el('div',{},el('label',{for:'c-last'},'שם משפחה'),last):null,
      el('div',{},el('label',{for:'c-kind'},'סוג'),kind)].filter(Boolean))};
  drawName();
  if(c){try{init=collect(); raw0=JSON.parse(JSON.stringify(contacts.find(x=>x.id===c.id)||c))}catch(_){init=null}} /* ב1: אם לא הצלחנו לקרוא – כותבים הכל, כמו קודם */
  /* IMP-349 (בדיקת התצוגה 14/12, במקום S-150 ו-S-182): הטופס והפעולות יחידה אחת – "שמור", "ביטול" ו"מחק" בשורה בתחתית הטופס,
     שנשארת גלויה בגלילה (sticky). כך זה בכל מקום: איש קשר חדש, עריכה במסך אנשי קשר ועריכה מתוך משימה */
  const del=(c&&!(opts&&opts.onDone))?el('button',{class:'btn ghost trash cf-del',type:'button','aria-label':'מחק את '+c.name,onclick:()=>removeContact(c)},el('span',{'aria-hidden':'true'},'🗑️'),' מחק'):null;
  const acts=el('div',{class:'cf-acts'},
        saveBtn,
        el('button',{class:'btn ghost cf-cancel',type:'button',onclick:cancel},el('span',{'aria-hidden':'true'},'✕'),' ביטול'),del);
  const box=el('div',{class:'panel cform flab'}, /* IMP-297: שם השדה בתוך השדה (תווית צפה), טופס ברוחב 780 */
    el('div',{class:'cf-head'},el('h3',{},c?(c.name||'איש קשר בלי שם'):'איש קשר חדש')), /* ח2 (T139, היזם 16/12): הכותרת אומרת על מי הטופס */
    entTog,nameRow,orgRow, /* IMP-323 */
    el('div',{class:'two'},
      el('div',{},el('label',{for:'c-phone'},'טלפון'),mainRow(phone,xPhones,'את הטלפון'),xPhones),
      el('div',{},el('label',{for:'c-email'},'דוא"ל'),mainRow(email,xEmails,'את הדוא"ל'),xEmails)),
    el('div',{class:'half'},el('label',{for:'c-site'},'אתר (דף יצירת קשר או צ\'אט)'),site),
    el('div',{class:'half'},el('label',{for:'c-site-title'},'שם לקישור לאתר'),siteTitle),
    acts);
  box.addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.matches('input,textarea.grow')&&!e.target.closest('.newrel,.addpop,.xask')){e.preventDefault();e.stopPropagation();commit()}if(e.key==='Escape'){e.stopPropagation();cancel()}});
  /* IMP-240 (CNT-48): X אדום; אם שונה משהו – "לשמור?" */
  {let s0=null; setTimeout(()=>{s0=formSig(box)},30);
   box.append(xBtn('סגור את חלון איש הקשר',()=>{if(s0!==null&&formSig(box)!==s0) xAsk(box,{save:commit,discard:cancel}); else cancel()}))}
  return box;
}

/* IMP-240: X אדום לסגירה (רכיב אחד), ו"לשמור?" (WIN-8) כשיש שינויים שלא נשמרו */
function xBtn(label,fn){return el('button',{class:'xclose',type:'button','aria-label':label,title:label,onclick:e=>{e.stopPropagation();fn(e)}},'✕')}
function xAsk(host,{save,discard}){const old=host.querySelector(':scope>.xask'); if(old) old.remove();
  const a=el('div',{class:'xask',role:'dialog','aria-label':'לשמור את השינויים?'},el('div',{class:'xq'},'יש שינויים שלא נשמרו. לשמור?'),
    el('div',{class:'xbtns'},el('button',{class:'btn small primary xa-save',type:'button',onclick:()=>{a.remove();save()}},el('span',{'aria-hidden':'true'},'💾'),' שמור וסגור'),
      el('button',{class:'btn small danger xa-drop',type:'button',onclick:()=>{a.remove();discard()}},'סגור בלי לשמור'),
      el('button',{class:'btn small ghost xa-back',type:'button',onclick:()=>a.remove()},'חזרה')));
  a.addEventListener('keydown',e=>{if(e.key==='Escape'){e.stopPropagation();a.remove()}});
  host.append(a); setTimeout(()=>{const b=a.querySelector('button'); b&&b.focus()},0)}
const formSig=box=>JSON.stringify([...box.querySelectorAll('input,textarea,select')].filter(e=>!e.closest('.addpop,.xask')&&e.type!=='file').map(e=>e.type==='checkbox'||e.type==='radio'?e.checked:e.value));

