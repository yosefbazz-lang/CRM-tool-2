# IMP-317 (בדיקת רוחב ב2, היזם 11/12: "א+ב"): כל כפתור שפותח משהו (רשימה, תפריט, קיפול, לשונית) – נלחץ, ומה שנפתח:
# גלוי (הפינות והמרכז לא מכוסים ולא נחתכים), ויש בו תוכן (כיתוב או שדה). נולדה מ-EDT-73 (IMP-315): "＋ הוסף" נפתח כריבוע ריק.
# python3 tests/popups.py <index.html>   – מדפיס כשלים
import asyncio,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import shots
from playwright.async_api import async_playwright
TOGGLES="button[aria-expanded]:not(.txt),button[aria-haspopup],.foldbtn,.ttab"
HIDE2='#fix-float-btn,#fix-float{visibility:hidden!important}'  # כפתור מצב התיקון הצף – לא חלק מהבדיקה
LIST_JS="""(sel)=>{const vis=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'};
 const seen=new Set(),out=[];
 document.querySelectorAll(sel).forEach((e,i)=>{if(!vis(e)||e.closest('#fix-tab,.fixtab,#chg-banner,[hidden]'))return;
   if(e.getAttribute('aria-expanded')==='true'||e.getAttribute('aria-selected')==='true')return;
   const k=e.tagName+'.'+[...e.classList].sort().join('.'); if(seen.has(k))return; seen.add(k); out.push([i,k])});
 return out}"""
CHECK_JS="""async ([sel,i])=>{const all=[...document.querySelectorAll('*')];
 const vis=e=>{const r=e.getBoundingClientRect();if(!(r.width>0&&r.height>0))return false;const s=getComputedStyle(e);return s.visibility!=='hidden'&&s.display!=='none'&&+s.opacity>0};
 all.forEach(e=>{if(vis(e))e.dataset.v0='1'});
 const b=document.querySelectorAll(sel)[i]; b.click(); await new Promise(r=>setTimeout(r,350));
 const roots=[...document.querySelectorAll('body *')].filter(e=>!e.dataset.v0&&vis(e)&&(!e.parentElement||e.parentElement.dataset.v0||e.parentElement===document.body)&&!e.closest('#toast'));
 const bad=[];
 for(const r of roots){let q=r.getBoundingClientRect(); if(q.width*q.height<400) continue;
   const pos=getComputedStyle(r).position, floating=pos==='fixed'||pos==='absolute';
   const name=(r.className&&String(r.className).split(' ')[0])||r.tagName;
   const content=(r.innerText||'').trim()||r.querySelector('input,select,textarea,button,img,svg,canvas');
   if(!content){bad.push(name+': ריק');continue}
   if(!floating) continue; /* קיפול בתוך הדף – מספיק שיש תוכן; רשימה/תפריט צף – גם גלוי כולו */
   if(floating&&(q.left<-1||q.top<-1||q.right>innerWidth+1||q.bottom>innerHeight+1)){bad.push(name+': יוצא מהמסך');continue}
   const top=Math.max(q.top,0),bot=Math.min(q.bottom,innerHeight),lf=Math.max(q.left,0),rt=Math.min(q.right,innerWidth);
   for(const [x,y] of [[lf+4,top+4],[rt-4,top+4],[lf+4,bot-4],[rt-4,bot-4],[(lf+rt)/2,(top+bot)/2]]){
     const e=document.elementFromPoint(x,y); if(!e||!(r.contains(e)||e.contains(r))){bad.push(name+': מכוסה או נחתך ב-'+Math.round(x)+','+Math.round(y)+' ('+(e?(e.className||e.tagName)+' «'+(e.textContent||'').trim().slice(0,30)+'» בתוך '+[1,2,3].map(k=>{let p=e;for(let i=0;i<k&&p;i++)p=p.parentElement;return p?(p.id||String(p.className).split(' ')[0]||p.tagName):''}).join('<'):'כלום')+')');break}}}
 return bad}"""
async def _open(b,H,w,setup):
    pg=await b.new_page(viewport={'width':w,'height':900})
    await pg.clock.set_fixed_time('2026-12-08T10:00:00+02:00'); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/*', lambda r: r.fulfill(body=H,content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
    await pg.goto('https://t.test/app'); await pg.wait_for_timeout(600)
    await pg.add_style_tag(content=shots.HIDE+HIDE2)
    if setup: await setup(pg)
    return pg,errs
async def _first_card(pg): await shots.tab(pg,'כל הפתוחות')
SETUPS=[('ראשי',None),('כל הפתוחות',_first_card),('אנשי קשר',lambda pg:shots.tab(pg,'אנשי קשר')),('חלון משימה',shots.open_task),
  ('איש קשר – פעולות',shots.contact_acts)]+[('כרטיס – לשונית %d'%i,shots.ttab(i)) for i in range(6)]+[('חלון משימה – '+c,shots.efold(c)) for c in ('fa','fc','fl','fr','ff')]
# גם כפתורים שמופיעים רק אחרי שנפתחה לשונית או קיפול (כמו "＋ הוסף" של EDT-73). כפתור שכבר נבדק – לא שוב
async def run(H,ws=(1800,390),launch_kw=None):
    fails=[]; n=0
    async with async_playwright() as p:
        b=await p.chromium.launch(**(launch_kw or {}))
        for w in ws:
            done=set()
            for sname,setup in SETUPS:
                pg,errs=await _open(b,H,w,setup)
                for x in errs: fails.append(f'{w} {sname}: {x}')
                sel=TOGGLES if not sname.startswith('חלון משימה') else '.twin :is('+TOGGLES+')'
                lst=[(i,k) for i,k in await pg.evaluate(LIST_JS,sel) if k not in done]; await pg.close()
                for i,k in lst:
                    done.add(k)
                    pg,errs=await _open(b,H,w,setup); n+=1
                    try: bad=await pg.evaluate(CHECK_JS,[sel,i])
                    except Exception as e: bad=['שגיאה: '+str(e)[:120]]
                    for x in bad+errs: fails.append(f'{w} {sname} {k}: {x}')
                    await pg.close()
        await b.close()
    return n,fails
if __name__=='__main__':
    kw={'executable_path':'/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') else {}
    n,f=asyncio.run(run(shots.html(sys.argv[1]),launch_kw=kw)); print('נבדקו',n); print('\n'.join(f) or 'הכל תקין')
