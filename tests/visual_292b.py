"""בדיקות המראה של 292ב (T163-T166): מספר הגרסה, תגית סוג המשימה, גופן וכותרות, ואייקוני הלשוניות.

הועברו מ-tests/test.py בלי שינוי בדיקה או בשם. test.py נשאר נקודת הכניסה היחידה.
"""

from playwright.async_api import async_playwright
from helpers import page, tab, peek


async def run(H, res):
    # T166 (D-047, היזם 23/12: מספור MAJOR.MINOR.PATCH; המספר הישן נשאר כשם נוסף): בתפריט "⚙️ עוד" כתוב "גרסה X.Y.Z (N)",
    # כש-X.Y.Z הוא APP_SEMVER ו-N הוא APP_VERSION שבקוד. כך רואים את המספר החדש, והמספר הישן עוד מוצג ליד
    try:
        import re
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            mv=re.search(r"const APP_VERSION=(\d+);",H); ms=re.search(r"const APP_SEMVER='(\d+\.\d+\.\d+)';",H)
            r['יש APP_VERSION בקוד']=bool(mv)
            r['יש APP_SEMVER בקוד, בצורה X.Y.Z']=bool(ms)
            for w in (1280,390):
                pg,eq=await page(b,H,w=w)
                await pg.click('#more-btn'); await pg.wait_for_timeout(250)
                v=await pg.evaluate("()=>{const e=document.getElementById('more-ver');return e?{t:e.textContent.trim(),vis:!!(e.offsetWidth||e.offsetHeight)}:null}")
                exp=f'גרסה {ms.group(1)} ({mv.group(1)})' if (mv and ms) else '?'
                r[f'{w}: בתפריט "{(v or {}).get("t")}" (צפוי "{exp}")']=bool(v) and v['t']==exp
                r[f'{w}: המספר גלוי בתפריט']=bool(v) and v['vis']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T166 נכשל:',bad[:12])
            res['T166 מספר הגרסה בתפריט "עוד" בשיטה החדשה: "גרסה X.Y.Z (N)" (D-047)']= not bad
            await b.close()
    except Exception as e:
        print('T166 קרס:',str(e)[:400]); res['T166 מספר הגרסה בתפריט "עוד" בשיטה החדשה: "גרסה X.Y.Z (N)" (D-047)']=False
    # T164 (גרסה 292ב, עיצוב "כיוון ב" שהיזם בחר: "צבע לכל סוג משימה"): באריחים ברשימה ובכרטיסים במסך הראשון, שם הסוג בתגית
    # מעוגלת בצבע שלו. הכרעת המעצב (מרכז ההודעות 7992877994): אדום, כתום וירוק שמורים לדחיפות, ולכן התגית ברקע בהיר עם אות כהה
    # וקריאה (ניגוד 4.5 לפחות): משימה כחול, מעקב סגול, תזכורת חוזרת טורקיז. השורה עצמה לא משתנה (הסוג, הרשימה והמספר, באותו סדר)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            EXP={'task':('משימה','rgb(219, 234, 254)'),'follow':('מעקב','rgb(237, 233, 254)'),'rem':('תזכורת חוזרת','rgb(204, 251, 241)')}
            # כל כרטיס נבדק בנפרד, לפי המזהה שלו: בלי זה כרטיס מאוחר מאותו סוג דרס תוצאה של קודם (CodeRabbit r5059087638).
            # והשורה כולה מושווית למלל המצופה מהנתונים – הסוג, הרשימה והמספר, באותו סדר (CodeRabbit r5059087641)
            Q="""(sel)=>{const L=c=>{const m=(c.match(/[\\d.]+/g)||[0,0,0]).slice(0,3).map(Number).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*m[0]+.7152*m[1]+.0722*m[2]};
              const cr=(a,b)=>{const x=L(a),y=L(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
              const one=(c)=>{const box=c.closest('[id]'),id=box?box.id.replace(/^(task|bcard)-/,''):'';
                const t=window.__all('tasks').find(x=>x.id===id); if(!t) return {id,missing:true};
                const dk=['task','follow','rem'].find(x=>box.classList.contains('k-'+x)), KN={task:'משימה',follow:'מעקב',rem:'תזכורת חוזרת'};
                const exp=[KN[dk],t.list,t.num?'#'+t.num:''].filter(Boolean).join(' · ');
                const k=c.querySelector('.kpill'),s=k?getComputedStyle(k):null;
                return {id,num:t.num,dk,exp,has:!!k,one:c.querySelectorAll('.kpill').length,k:k?['task','follow','rem'].find(x=>k.classList.contains('k-'+x)):'',
                  txt:k?k.textContent:'',bg:s?s.backgroundColor:'',c:s?cr(s.color,s.backgroundColor):0,
                  first:k?c.firstChild===k:false,line:c.textContent.replace(/\\s+/g,' ').trim(),rad:s?parseFloat(s.borderTopLeftRadius):0}};
              return [...document.querySelectorAll(sel)].map(one)}"""
            for w in (1280,390):
                for th in ('light','dark'):
                    pg,eq=await page(b,H,w=w)
                    await pg.evaluate("(t)=>document.documentElement.setAttribute('data-theme',t)",th); await pg.wait_for_timeout(200)
                    tag=f'{w} {th}'
                    hb=await pg.evaluate(Q,'#brief .bcard .bcat')
                    await tab(pg,'כל הפתוחות')
                    hl=await pg.evaluate(Q,'#view li.item.cardrow.tile .ccat')
                    for nm,v in (('מסך ראשון',hb),('רשימה',hl)):
                        r[f'{tag} {nm}: יש כרטיסים']=len(v)>0
                        r[f'{tag} {nm}: לכל כרטיס יש משימה מתאימה']=all(not x.get('missing') for x in v)
                        kinds=set()
                        for x in v:
                            if x.get('missing'): continue
                            e=EXP.get(x['dk'],('',''))
                            kinds.add(x['dk'])
                            cid=f'{nm} #{x["num"]} ({x["dk"]})'
                            r[f'{tag} {cid}: תגית סוג אחת']=x['has'] and x['one']==1
                            r[f'{tag} {cid}: התגית לפי הסוג של הנתונים']=x['k']==x['dk']
                            r[f'{tag} {cid}: השם בתגית ({x["txt"]})']=x['txt']==e[0]
                            r[f'{tag} {cid}: הצבע ({x["bg"]})']=x['bg']==e[1]
                            r[f'{tag} {cid}: קריא ({x["c"]:.1f})']=x['c']>=4.5
                            r[f'{tag} {cid}: מעוגלת']=x['rad']>=6
                            r[f'{tag} {cid}: התגית ראשונה בשורה']=x['first']
                            r[f'{tag} {cid}: השורה במלואה כמו קודם ({x["line"]})']=x['line']==x['exp']
                        if nm=='רשימה': r[f'{tag} {nm}: שלושת הסוגים מופיעים ({sorted(kinds)})']=kinds=={'task','follow','rem'}
                    r[f'{tag}: בלי גלילה הצידה']=await pg.evaluate("()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth")
                    r[f'{tag}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T164 נכשל:',bad[:12])
            res['T164 סוג המשימה בתגית צבעונית בהירה: משימה כחול, מעקב סגול, תזכורת חוזרת טורקיז (292ב חלק 4)']= not bad
            await b.close()
    except Exception as e:
        print('T164 קרס:',str(e)[:400]); res['T164 סוג המשימה בתגית צבעונית בהירה: משימה כחול, מעקב סגול, תזכורת חוזרת טורקיז (292ב חלק 4)']=False
    # T165 (292ב חלק חמישי, "כיוון ב"): גופן הטקסט Rubik (400, 500, 600, 700). הכותרות נשארות Secular One, ואחריו Rubik.
    # בלי רשת הכלי נטען ועובד עם הגופנים החלופיים (הבדיקות חוסמות בקשות חיצוניות, ולכן זה המצב שנבדק כאן).
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
                async def rt(q):
                    u=q.request.url
                    if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                    else: await q.abort()
                await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(1200)
                g=await pg.evaluate("""()=>{const bf=getComputedStyle(document.body).fontFamily;
                  const h=document.querySelector('h1'); const hf=h?getComputedStyle(h).fontFamily:'';
                  const lk=[...document.querySelectorAll('link[rel=stylesheet]')].map(l=>l.getAttribute('href')||'').join(' ');
                  return {bf,hf,lk,items:document.querySelectorAll('#brief .btile').length}}""")
                r[f'{w}: גוף הטקסט Rubik']= 'rubik' in g['bf'].lower()
                r[f'{w}: גופן חלופי לגוף (עובד בלי רשת)']= ('segoe ui' in g['bf'].lower()) or ('arial' in g['bf'].lower())
                r[f'{w}: הכותרות Secular One, ואחריו Rubik']= g['hf'].lower().replace('"','').startswith('secular one') and 'rubik' in g['hf'].lower()
                r[f'{w}: הקישור לגופנים מבקש Rubik']= 'rubik' in g['lk'].lower()
                # 292ב חלק 5, הידוק: הסדר בכל מחסנית, ארבעת המשקלים שהעיצוב מבקש, וכל משקל שנרנדר בפועל טעון בקישור
                bf=[x.strip().strip('"\'') for x in g['bf'].split(',')]; hf=[x.strip().strip('"\'') for x in g['hf'].split(',')]
                r[f'{w}: במחסנית הגוף Rubik ראשון, והחלופי אחריו']= bf[0].lower()=='rubik' and any(x.lower() in ('segoe ui','arial') for x in bf[1:])
                r[f'{w}: במחסנית הכותרות Secular One ראשון ו-Rubik שני']= hf[0].lower()=='secular one' and hf[1].lower()=='rubik'
                req=set()
                for part in g['lk'].lower().replace('+',' ').split('family=')[1:]:
                    fam=part.split('&')[0]
                    if fam.startswith('rubik'):
                        if ':' in fam: req={int(x) for x in fam.split('@')[1].split(';') if x.strip().isdigit()}
                r[f'{w}: הקישור מבקש את ארבעת משקלי Rubik שהעיצוב מבקש (400;500;600;700)']= {400,500,600,700} <= req
                rd=await pg.evaluate("""()=>{const out=new Set(),bad=[];
                  for(const e of document.querySelectorAll('#view *, #brief *')){const s=getComputedStyle(e); if(!s.fontFamily.toLowerCase().includes('rubik')) continue;
                    if(!e.getClientRects().length||!e.textContent.trim()) continue; const w=parseInt(s.fontWeight)||400; out.add(w); }
                  return {w:[...out]}}""")
                r[f'{w}: כל משקל שנרנדר ב-Rubik טעון בקישור ({sorted(rd["w"])})']= all(x in req for x in rd['w'])
                r[f'{w}: לפחות שלושה משקלים בשימוש']= len(rd['w'])>=3
                r[f'{w}: בלי רשת הכלי נטען (שלושת ריבועי הסיכום קיימים)']= g['items']==3
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T165 נכשל:',bad)
            res['T165 גופן הטקסט Rubik, כותרות Secular One ואחריו Rubik, ועבודה בלי רשת (292ב חלק 5)']= not bad
            await b.close()
    except Exception as e:
        print('T165 קרס:',str(e)[:400]); res['T165 גופן הטקסט Rubik, כותרות Secular One ואחריו Rubik, ועבודה בלי רשת (292ב חלק 5)']=False
    # T163 (292ב חלק 3, עיצוב "כיוון ב" 7960083689: "אייקון לבן בתוך ריבוע מעוגל, בצבע של הלשונית"): בשש הלשוניות של חלון המשימה
    # הסמל (📌 ⚡ 👤 🔗 ↔ 📎) הוחלף באייקון לבן בריבוע מעוגל בצבע הלשונית: הצעד הבא ירוק, פעולות כתום, אנשי קשר כחול,
    # קישורים סגול, משימות קשורות טורקיז, קבצים כחול. שם הלשונית והתיאור לקורא מסך נשארו. 1280 ו-390, בהיר וכהה
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            EXP={'fn':'rgb(31, 122, 85)','fa':'rgb(180, 80, 10)','fc':'rgb(29, 78, 216)','fl':'rgb(107, 70, 193)','fr':'rgb(15, 118, 110)','ff':'rgb(29, 78, 216)'}
            for w in (1280,390):
                for th in ('light','dark'):
                    pg,eq=await page(b,H,w=w)
                    await pg.evaluate("(t)=>document.documentElement.setAttribute('data-theme',t)",th)
                    await tab(pg,'כל הפתוחות'); await peek(pg)
                    v=await pg.evaluate("""()=>{const L=c=>{const m=(c.match(/[\\d.]+/g)||[0,0,0]).slice(0,3).map(Number).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*m[0]+.7152*m[1]+.0722*m[2]};
                      const cr=(a,b)=>{const x=L(a),y=L(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
                      const li=document.querySelector('#view .twin li.item.cardrow'); if(!li) return null;
                      return [...li.querySelectorAll('.tstrip .ttab')].map(t=>{const k=['fn','fa','fc','fl','fr','ff'].find(c=>t.classList.contains(c)),i=t.querySelector('.tico'),g=i&&i.querySelector('svg path');
                        const bg=i?getComputedStyle(i).backgroundColor:'',st=g?getComputedStyle(g).stroke:'',ir=i?i.getBoundingClientRect():{width:0,height:0};
                        return {k,bg,st,c:(bg&&st)?cr(st,bg):0,w:ir.width,h:ir.height,
                          emo:/[📌⚡👤🔗↔📎]/u.test([...t.querySelectorAll('.ti')].map(x=>x.textContent).join('')),
                          lab:t.getAttribute('aria-label')||''}})}""")
                    tag=f'{w} {th}'
                    r[f'{tag}: יש חלון עם שש לשוניות']=bool(v) and len(v)==6
                    for x in (v or []):
                        k=x['k']
                        r[f'{tag} {k}: צבע הריבוע ({x["bg"]})']=x['bg']==EXP.get(k)
                        r[f'{tag} {k}: אייקון לבן ({x["st"]})']=x['st']=='rgb(255, 255, 255)'
                        r[f'{tag} {k}: האייקון נראה על הריבוע ({x["c"]:.1f})']=x['c']>=3
                        r[f'{tag} {k}: ריבוע בגודל סביר ({x["w"]:.0f}x{x["h"]:.0f})']=16<=x['w']<=30 and abs(x['w']-x['h'])<1
                        r[f'{tag} {k}: בלי הסמל הישן']=not x['emo']
                        r[f'{tag} {k}: שם לקורא מסך ({x["lab"][:20]})']=len(x['lab'])>=4
                    r[f'{tag}: בלי גלילה הצידה']=await pg.evaluate("()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth")
                    r[f'{tag}: בלי שגיאות']=not eq; await pg.close()
            # 292ב חלק 3 (CodeRabbit r5058240492): נתיב הכתיבה של התווית — קישור והסרת איש קשר, וכשל שמירה עם חזרה —
            # לא מחזיר את הסמל הישן ולא מוחק את הריבוע. הבדיקה נכשלת על הקוד שלפני התיקון.
            for fail in (False,True):
                pg,eq=await page(b,H,w=1280)
                tid=await pg.evaluate("()=>{const t=window.__all('tasks').find(t=>t.status!=='done'&&t.status!=='inbox');window.__remote('tasks',t.id,{contact_ids:null,vs_id:null});return t.id}")
                await pg.wait_for_timeout(300); await tab(pg,'כל הפתוחות'); await peek(pg,tid); await pg.wait_for_timeout(300)
                await pg.evaluate("()=>{const f=document.querySelector('#view .twin li.item.cardrow .foldbtn.fc');if(f)f.click()}"); await pg.wait_for_timeout(300)
                if fail: await pg.evaluate("()=>{window.__failUpd=(n,id,d)=>n==='tasks'&&d&&'contact_ids' in d}")
                B='#view .twin .ctside:not(.ed)'; F='#view .twin .foldbtn.fc'
                probe="""(s)=>{const b=document.querySelector(s),i=b&&b.querySelector('.tico');
                  return {ico:!!i,bg:i?getComputedStyle(i).backgroundColor:'',w:i?i.getBoundingClientRect().width:0,
                    emo:/[📌⚡👤🔗↔📎]/u.test(b?b.innerText:''),txt:(b?b.innerText:'').replace(/ +/g,' ').trim(),
                    num:(b?(b.innerText.match(/·\\s*(\\d+)/)||[,''])[1]:'')}}"""
                tag='כשל שמירה' if fail else 'הצלחה'
                await pg.click(B+' .ct-add'); await pg.wait_for_timeout(200)
                await pg.click(B+' .addpop button:has-text("שייך איש קשר קיים")'); await pg.wait_for_timeout(250)
                await pg.keyboard.type('משה'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(900)
                v=await pg.evaluate(probe,F)
                r[f'{tag} בקישור: האייקון נשאר ריבוע ({v["bg"]}, {v["w"]:.0f})']=v['ico'] and v['bg']=='rgb(29, 78, 216)' and 16<=v['w']<=30
                r[f'{tag} בקישור: בלי הסמל הישן ({v["txt"][:26]})']=not v['emo']
                # הידוק (Alpha, 26/12): המספר בתווית נבדק גם הוא – אחרי קישור מוצלח, ואחרי החזרה מכשל שמירה
                ids=await pg.evaluate("(id)=>JSON.stringify((window.__all('tasks').find(x=>x.id===id)||{}).contact_ids||null)",tid)
                if fail:
                    r[f'כשל: המספר בתווית לא עלה ({v["num"]})']=v['num']=='0'
                    r[f'כשל: הנתונים חזרו למה שנשמר ({ids})']=ids=='null'
                    r['כשל: מופיעה הודעה שהשינוי לא נשמר']=await pg.evaluate("()=>document.body.innerText.includes('לא נשמר')")
                else:
                    r[f'הצלחה: המספר בתווית עלה ל-1 ({v["num"]})']=v['num']=='1'
                    r[f'הצלחה: הנתונים נשמרו ({ids})']=ids is not None and ids!='null'
                    await pg.evaluate("(s)=>{const x=document.querySelector(s+' .ctlinked .lx:not(.led)');if(x)x.click()}",B); await pg.wait_for_timeout(800)
                    v2=await pg.evaluate(probe,F)
                    r[f'הסרה: האייקון נשאר ריבוע ({v2["bg"]})']=v2['ico'] and v2['bg']=='rgb(29, 78, 216)'
                    r[f'הסרה: בלי הסמל הישן ({v2["txt"][:26]})']=not v2['emo']
                    r[f'הסרה: המספר בתווית מתעדכן ({v2["txt"][:26]})']='· 0' in v2['txt']
                    r[f'הסרה: המספר בתווית חזר ל-0 ({v2["num"]})']=v2['num']=='0'
                r[f'{tag} בקישור: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T163 נכשל:',bad[:12])
            res['T163 לשוניות חלון המשימה: אייקון לבן בריבוע מעוגל בצבע הלשונית, במקום הסמל (292ב חלק 3)']= not bad
            await b.close()
    except Exception as e:
        print('T163 קרס:',str(e)[:400]); res['T163 לשוניות חלון המשימה: אייקון לבן בריבוע מעוגל בצבע הלשונית, במקום הסמל (292ב חלק 3)']=False
