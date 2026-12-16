/* הרצת בדיקות הפעולה (tests/test.py) בתוך כרום, בלי Playwright ובלי דקות GitHub.
   כל "דף" של Playwright הוא iframe בגודל המסך שהבדיקה מבקשת. הצד של Python (pw_shim.py, רץ ב-Pyodide) קורא לפונקציות כאן.
   כל הקלט והפלט עוברים כ-JSON. */
const PW=window.PW={pages:{},n:0,hold:null,py:null,handles:{},hn:0};
PW.sleep=ms=>new Promise(r=>setTimeout(r,ms));
PW.box=()=>{if(!PW.hold){PW.hold=document.createElement('div');PW.hold.style.cssText='position:absolute;left:-30000px;top:0;width:0;height:0;overflow:visible';document.body.append(PW.hold)}return PW.hold};
PW.newPage=(w,h)=>{const id='p'+(++PW.n);const f=document.createElement('iframe');f.setAttribute('sandbox','allow-scripts allow-same-origin allow-forms');
 f.style.cssText='border:0;display:block;width:'+w+'px;height:'+h+'px';f.width=w;f.height=h;PW.box().append(f);
 PW.pages[id]={f,w,h,init:[],dl:[],pops:[],mx:0,my:0,btn:0};return id};
PW.resize=(id,w,h)=>{const p=PW.pages[id];p.w=w;p.h=h;p.f.style.width=w+'px';p.f.style.height=h+'px';p.f.width=w;p.f.height=h};
PW.close=id=>{const p=PW.pages[id];if(p){p.f.remove();delete PW.pages[id]}};
PW.addInit=(id,s)=>{PW.pages[id].init.push(s)};
PW.win=id=>PW.pages[id].f.contentWindow;PW.doc=id=>PW.pages[id].f.contentDocument;
/* קוד שנכנס לפני כל סקריפט של הכלי: אחסון בזיכרון לכל דף, שגיאות, הורדות, חלונות חדשים ובקשות רשת */
PW.hook=id=>`<script>(function(){const P=parent.PW,id=${JSON.stringify(id)};
 const mk=()=>{const m=new Map();return {getItem:k=>m.has(String(k))?m.get(String(k)):null,setItem:(k,v)=>m.set(String(k),String(v)),removeItem:k=>m.delete(String(k)),clear:()=>m.clear(),key:i=>[...m.keys()][i]??null,get length(){return m.size}}};
 const ls=P.pages[id].ls||(P.pages[id].ls=mk()),ss=mk();
 try{Object.defineProperty(window,'localStorage',{value:ls,configurable:true});Object.defineProperty(window,'sessionStorage',{value:ss,configurable:true})}catch(e){}
 addEventListener('error',e=>P.emit(id,'pageerror',String(e.error&&e.error.message||e.message)));
 addEventListener('unhandledrejection',e=>P.emit(id,'pageerror',String(e.reason&&e.reason.message||e.reason)));
 const ce=console.error;console.error=function(...a){P.emit(id,'console',JSON.stringify({type:'error',text:a.map(x=>String(x&&x.message||x)).join(' ')}));return ce.apply(console,a)};
 window.open=function(u){P.pages[id].pops.push(String(u||''));P.emit(id,'popup',String(u||''));return null};
 const dl=a=>{P.pages[id].dl.push({name:a.download||'',url:a.href});P.emit(id,'download','')};
 const oc=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){if(this.hasAttribute('download')){dl(this);return}return oc.call(this)};
 addEventListener('click',e=>{const a=e.target&&e.target.closest&&e.target.closest('a[href]');if(!a||e.defaultPrevented)return;
   if(a.hasAttribute('download')){e.preventDefault();dl(a);return}
   const h=a.getAttribute('href')||'';if(h.startsWith('#')||h.startsWith('javascript:'))return;
   e.preventDefault();if(a.target==='_blank'||e.ctrlKey||e.metaKey){P.pages[id].pops.push(a.href);P.emit(id,'popup',a.href)}else{P.emit(id,'nav',a.href)}},false);
 const of=window.fetch;window.fetch=async function(u,o){const url=String(u&&u.url||u);if(url.startsWith('blob:')||url.startsWith('data:'))return of.call(window,u,o);
   const r=JSON.parse(await P.net(id,url));if(r.abort)throw new TypeError('Failed to fetch');
   const b=r.b64!=null?Uint8Array.from(atob(r.b64),c=>c.charCodeAt(0)):r.body;return new Response(b,{status:r.status||200,headers:{'content-type':r.ct||'text/plain'}})};
})();<\/script>`;
PW.net=async(id,url)=>PW.py.net(id,url);
PW.emit=(id,kind,data)=>{try{PW.py.emit(id,kind,data)}catch(e){}};
PW.load=(id,html)=>new Promise(res=>{const p=PW.pages[id];const pre=PW.hook(id)+p.init.map(s=>'<script>'+s.replace(/<\/script/gi,'<\\/script')+'<\/script>').join('');
 const h=/<head[^>]*>/i.test(html)?html.replace(/<head[^>]*>/i,m=>m+pre):pre+html;
 p.f.onload=()=>res('ok');p.f.srcdoc=h});
/* ---- הערכת קוד בדף ---- */
PW.ser=v=>{const seen=new WeakSet();return JSON.stringify(v===undefined?null:v,(k,x)=>{if(x===undefined)return null;if(typeof x==='number'&&!isFinite(x))return null;if(x&&typeof x==='object'){if(x.nodeType)return {};if(seen.has(x))return null;seen.add(x)}return x})};
PW.eval=async(id,expr,argJson,hid)=>{const W=PW.win(id);const arg=argJson==null?undefined:JSON.parse(argJson);
 const s=String(expr).trim();let v;
 const isFn=/^(async\s*)?(\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>/.test(s)||/^(async\s+)?function\b/.test(s);
 if(hid!=null){const el=PW.handles[hid];v=await W.eval('('+s+')')(el,arg)}
 else if(isFn)v=await W.eval('('+s+')')(arg);else v=await W.eval(s);
 return PW.ser(v)};
/* כשהלשונית ברקע הדף לא מקבל אירועי focus/blur אמיתיים – משלימים אותם, כמו ש-Playwright מקבל בדפדפן שמתמקד */
PW.setFocus=(d,el)=>{const W=d.defaultView;const prev=d.activeElement&&d.activeElement!==d.body?d.activeElement:null;if(prev===el)return;let got=false;const on=()=>{got=true};
 if(el)el.addEventListener('focus',on,{once:true});let lost=false;const off=()=>{lost=true};if(prev)prev.addEventListener('blur',off,{once:true});
 if(el)el.focus();else if(prev)prev.blur();
 if(prev){prev.removeEventListener('blur',off);if(!lost&&(!el||d.activeElement!==prev)){prev.dispatchEvent(new W.FocusEvent('blur',{relatedTarget:el||null}));prev.dispatchEvent(new W.FocusEvent('focusout',{bubbles:true,relatedTarget:el||null}))}}
 if(el){el.removeEventListener('focus',on);if(!got&&d.activeElement===el){el.dispatchEvent(new W.FocusEvent('focus',{relatedTarget:prev}));el.dispatchEvent(new W.FocusEvent('focusin',{bubbles:true,relatedTarget:prev}))}}};
/* ---- בוחרים (CSS + :has-text + text= + >> + nth=) ---- */
PW.textOf=e=>(e.innerText||e.textContent||'').replace(/\s+/g,' ').trim();
PW.vis=e=>{if(!e||!e.getBoundingClientRect)return false;const r=e.getBoundingClientRect();const c=e.ownerDocument.defaultView.getComputedStyle(e);return r.width>0&&r.height>0&&c.visibility!=='hidden'};
PW.part=(roots,part)=>{part=part.trim();let m;
 if((m=part.match(/^nth=(-?\d+)$/))){const i=+m[1];const x=i<0?roots[roots.length+i]:roots[i];return x?[x]:[]}
 if(part.startsWith('text=')){let t=part.slice(5).trim();let exact=false;if(/^".*"$/.test(t)){t=t.slice(1,-1);exact=true}
   const out=[];for(const r of roots)for(const e of r.querySelectorAll('*')){if(['SCRIPT','STYLE'].includes(e.tagName))continue;const tx=PW.textOf(e);if(exact?tx===t:tx.toLowerCase().includes(t.toLowerCase())){if(![...e.children].some(c=>{const ct=PW.textOf(c);return exact?ct===t:ct.toLowerCase().includes(t.toLowerCase())}))out.push(e)}}return out}
 /* :has-text חל על החלק שהוא צמוד אליו (גם בתוך :has), כמו ב-Playwright: מסמנים זמנית את מי שהטקסט שלו מכיל, ומחפשים לפי הסימון */
 const ht=[];let vis=false;let css=part.replace(/:has-text\((["'])(.*?)\1\)/g,(_,q,t)=>{ht.push(t.toLowerCase());return '[data-pwht'+(ht.length-1)+']'}).replace(/:visible\b/g,()=>{vis=true;return ''});
 if(!css||/^[>+~]/.test(css))css='*'+css;
 const docs=[...new Set(roots.map(r=>r.ownerDocument||r))];const marked=[];
 if(ht.length)for(const d of docs)for(const e of d.querySelectorAll('*')){if(['SCRIPT','STYLE','HEAD','TITLE'].includes(e.tagName))continue;const tx=(e.textContent||'').replace(/\s+/g,' ').toLowerCase();ht.forEach((t,k)=>{if(tx.includes(t)){e.setAttribute('data-pwht'+k,'');marked.push([e,'data-pwht'+k])}})}
 let out=[];try{for(const r of roots){for(const e of r.querySelectorAll(css))if(!out.includes(e))out.push(e)}}finally{for(const [e,a] of marked)e.removeAttribute(a)}
 if(vis)out=out.filter(PW.vis);return out};
PW.all=(id,sel)=>{let roots=[PW.doc(id)];for(const p of String(sel).split(/\s*>>\s*/)){roots=PW.part(roots,p)}return roots};
PW.pick=(id,sel,nth)=>{const L=PW.all(id,sel);if(nth==null)return L;const i=nth<0?L.length+nth:nth;return L[i]?[L[i]]:[]};
PW.count=(id,sel,nth)=>PW.pick(id,sel,nth).length;
PW.wait=async(id,sel,nth,timeout,need)=>{const t0=Date.now();let last='';for(;;){const L=PW.pick(id,sel,nth);const e=L[0];
  if(e){if(!need)return e;const r=need(e);if(r===true)return e;last=r}else last='לא נמצא';
  if(Date.now()-t0>timeout)throw new Error('Timeout '+timeout+'ms: '+sel+' – '+last);await PW.sleep(100)}};
/* כמו Playwright: גוללים רק אם האלמנט לא כולו בתוך המסך (גלילה סוגרת רשימות צפות בכלי) */
PW.center=e=>{const W=e.ownerDocument.defaultView,q=e.getBoundingClientRect();if(q.top<0||q.left<0||q.bottom>W.innerHeight||q.right>W.innerWidth)e.scrollIntoView({block:'center',inline:'center'});const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]};
PW.mev=(W,el,type,x,y,o={})=>{const C=/^pointer/.test(type)?W.PointerEvent:W.MouseEvent;el.dispatchEvent(new C(type,{bubbles:true,cancelable:true,composed:true,clientX:x,clientY:y,view:W,button:o.button||0,buttons:o.buttons||0,detail:o.detail||0,pointerId:1,pointerType:'mouse',isPrimary:true,ctrlKey:!!o.ctrl,shiftKey:!!o.shift}))};
PW.clickAt=(id,x,y,o={})=>{const W=PW.win(id),d=PW.doc(id);const t=d.elementFromPoint(x,y)||d.body;
 PW.mev(W,t,'pointerover',x,y);PW.mev(W,t,'mouseover',x,y);PW.mev(W,t,'pointermove',x,y);PW.mev(W,t,'mousemove',x,y);
 PW.mev(W,t,'pointerdown',x,y,{buttons:1});PW.mev(W,t,'mousedown',x,y,{buttons:1,detail:1});
 const f=t.closest&&t.closest('input,textarea,select,button,a[href],[tabindex],[contenteditable]');if(f&&f.focus)PW.setFocus(d,f);else if(d.activeElement&&d.activeElement!==d.body)PW.setFocus(d,null);
 PW.mev(W,t,'pointerup',x,y);PW.mev(W,t,'mouseup',x,y,{detail:1});PW.mev(W,t,'click',x,y,{detail:1});
 if(o.dbl){PW.mev(W,t,'mousedown',x,y,{buttons:1,detail:2});PW.mev(W,t,'mouseup',x,y,{detail:2});PW.mev(W,t,'click',x,y,{detail:2});PW.mev(W,t,'dblclick',x,y,{detail:2})}
 const p=PW.pages[id];p.mx=x;p.my=y;return t};
PW.click=async(id,sel,nth,timeout,force,dbl)=>{let pt;
 const e=await PW.wait(id,sel,nth,timeout,force?null:(el=>{if(!PW.vis(el))return 'לא גלוי';if(el.disabled)return 'מושבת';pt=PW.center(el);const h=PW.doc(id).elementFromPoint(pt[0],pt[1]);if(!h)return 'מחוץ למסך';if(h!==el&&!el.contains(h))return 'מוסתר מתחת ל-'+h.tagName.toLowerCase()+'.'+String(h.className||'').split(' ')[0];return true}));
 if(force||!pt)pt=PW.center(e);if(force){e.click();return 'ok'}
 PW.clickAt(id,pt[0],pt[1],{dbl});return 'ok'};
/* ---- מקלדת ושדות ---- */
PW.kev=(W,t,type,key,mods={})=>t.dispatchEvent(new W.KeyboardEvent(type,{key,code:key.length===1?'Key'+key.toUpperCase():key,bubbles:true,cancelable:true,composed:true,ctrlKey:!!mods.Control,shiftKey:!!mods.Shift,altKey:!!mods.Alt,metaKey:!!mods.Meta}));
PW.isEd=e=>e&&(e.isContentEditable||(e.tagName==='TEXTAREA')||(e.tagName==='INPUT'&&!/^(checkbox|radio|button|submit|file|range|color)$/i.test(e.type)));
PW.tabbables=d=>[...d.querySelectorAll('a[href],button,input,select,textarea,[tabindex]')].filter(e=>!e.disabled&&e.tabIndex>=0&&PW.vis(e));
PW.press=(id,combo)=>{const W=PW.win(id),d=PW.doc(id);const parts=combo.split('+');const key=parts.pop();const mods={};for(const m of parts)mods[m==='ControlOrMeta'?'Control':m]=true;
 const t=d.activeElement||d.body;const ok=PW.kev(W,t,'keydown',key,mods);
 if(ok){if(key.length===1&&!mods.Control&&!mods.Meta&&PW.isEd(t)){PW.kev(W,t,'keypress',key,mods);d.execCommand('insertText',false,key)}
  else if(key==='Backspace'&&PW.isEd(t))d.execCommand('delete');
  else if(key==='Delete'&&PW.isEd(t))d.execCommand('forwardDelete');
  else if((mods.Control||mods.Meta)&&key.toLowerCase()==='a'&&PW.isEd(t)){t.select?t.select():d.execCommand('selectAll')}
  else if(key==='Enter'){PW.kev(W,t,'keypress',key,mods);if(t.tagName==='INPUT'&&t.form){const s=t.form.querySelector('[type=submit],button:not([type])');if(s)s.click();else t.form.requestSubmit&&t.form.requestSubmit()}else if(t.tagName==='BUTTON'||t.tagName==='A')t.click()}
  else if(key===' '&&(t.tagName==='BUTTON'))t.click()
  else if(key==='Tab'){const L=PW.tabbables(d);const i=L.indexOf(t);const n=L[(i+(mods.Shift?-1:1)+L.length)%L.length];if(n)PW.setFocus(d,n)}}
 PW.kev(W,d.activeElement||d.body,'keyup',key,mods);return 'ok'};
PW.type=(id,text)=>{for(const ch of String(text))PW.press(id,ch);return 'ok'};
PW.fill=async(id,sel,nth,value,timeout)=>{const e=await PW.wait(id,sel,nth,timeout,el=>PW.vis(el)?(el.disabled?'מושבת':true):'לא גלוי');const W=PW.win(id),d=PW.doc(id);
 PW.setFocus(e.ownerDocument,e);if(e.isContentEditable){e.textContent=value;e.dispatchEvent(new W.InputEvent('input',{bubbles:true}));return 'ok'}
 e.select&&e.select();if(value===''){d.execCommand('delete')||(e.value='')}else d.execCommand('insertText',false,value);
 if(e.value!==value){const pr=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(e),'value');pr&&pr.set?pr.set.call(e,value):(e.value=value);e.dispatchEvent(new W.Event('input',{bubbles:true}))}
 e.dispatchEvent(new W.Event('change',{bubbles:true}));return 'ok'};
PW.focus=async(id,sel,nth,timeout)=>{const e=await PW.wait(id,sel,nth,timeout);PW.setFocus(e.ownerDocument,e);return 'ok'};
PW.check=async(id,sel,nth,want,timeout)=>{const e=await PW.wait(id,sel,nth,timeout,el=>PW.vis(el)||'לא גלוי');if(e.checked!==want)await PW.click(id,sel,nth,timeout,false);return 'ok'};
PW.select=async(id,sel,nth,vals,timeout)=>{const e=await PW.wait(id,sel,nth,timeout);const W=PW.win(id);const V=JSON.parse(vals);for(const o of e.options)o.selected=V.includes(o.value)||V.includes(o.label);e.dispatchEvent(new W.Event('input',{bubbles:true}));e.dispatchEvent(new W.Event('change',{bubbles:true}));return 'ok'};
PW.files=async(id,sel,nth,filesJson,timeout)=>{const e=await PW.wait(id,sel,nth,timeout);const W=PW.win(id);const dt=new W.DataTransfer();
 for(const f of JSON.parse(filesJson))dt.items.add(new W.File([Uint8Array.from(atob(f.b64),c=>c.charCodeAt(0))],f.name,{type:f.mimeType||''}));
 e.files=dt.files;e.dispatchEvent(new W.Event('input',{bubbles:true}));e.dispatchEvent(new W.Event('change',{bubbles:true}));return 'ok'};
PW.info=async(id,sel,nth,what,timeout)=>{const L=PW.pick(id,sel,nth);
 if(what==='visible')return JSON.stringify(!!L[0]&&PW.vis(L[0]));
 const e=await PW.wait(id,sel,nth,timeout);
 if(what==='box'){if(!PW.vis(e))return 'null';const r=e.getBoundingClientRect();return JSON.stringify({x:r.left,y:r.top,width:r.width,height:r.height})}
 if(what==='innerText')return JSON.stringify(e.innerText);if(what==='textContent')return JSON.stringify(e.textContent);
 if(what==='value')return JSON.stringify(e.value);if(what==='scroll'){const W=e.ownerDocument.defaultView,q=e.getBoundingClientRect();if(q.top<0||q.bottom>W.innerHeight)e.scrollIntoView({block:'center'});return 'null'}
 return 'null'};
PW.handlesOf=(id,sel)=>JSON.stringify(PW.all(id,sel).map(e=>{const h='h'+(++PW.hn);PW.handles[h]=e;return h}));
/* ---- עכבר ---- */
PW.mouse=(id,op,x,y,steps)=>{const p=PW.pages[id],W=PW.win(id),d=PW.doc(id);
 const at=(X,Y)=>d.elementFromPoint(X,Y)||d.body;
 if(op==='move'){const n=Math.max(1,steps||1);const x0=p.mx,y0=p.my;for(let i=1;i<=n;i++){const X=x0+(x-x0)*i/n,Y=y0+(y-y0)*i/n;const t=at(X,Y);PW.mev(W,t,'pointermove',X,Y,{buttons:p.btn});PW.mev(W,t,'mousemove',X,Y,{buttons:p.btn})}p.mx=x;p.my=y}
 else if(op==='down'){p.btn=1;const t=at(p.mx,p.my);PW.mev(W,t,'pointerdown',p.mx,p.my,{buttons:1});PW.mev(W,t,'mousedown',p.mx,p.my,{buttons:1,detail:1})}
 else if(op==='up'){p.btn=0;const t=at(p.mx,p.my);PW.mev(W,t,'pointerup',p.mx,p.my);PW.mev(W,t,'mouseup',p.mx,p.my,{detail:1});PW.mev(W,t,'click',p.mx,p.my,{detail:1})}
 else if(op==='click'){PW.clickAt(id,x,y)}
 return 'ok'};
PW.dl=id=>JSON.stringify(PW.pages[id].dl);
