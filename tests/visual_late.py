"""T161, T160, T159: בדיקות מראה בסוף 292 (ריבועי סיכום, חץ הורדה, לחיצה על אריח).

הועברו מ-tests/test.py בלי שינוי בדיקה או בשם. test.py נשאר נקודת הכניסה היחידה.
"""

from playwright.async_api import async_playwright
from helpers import page, tab, peek


async def run(H, res):
    # T161 (292ב חלק ראשון, "כיוון ב" שהתקבל 7960083689): ריבועי הסיכום במסך הראשון צבועים – אדום לדורש טיפול (#C62828),
    # כתום לממתין למיון (#B4500A), סגול לבלי תאריך (#6B46C1), טקסט לבן בניגוד 4.5 לפחות, מספר 32 (24 בטלפון),
    # והאייקון בעיגול לבן. ריבוע שהמספר בו 0 חוזר לרקע הרגיל של כרטיס, בלי צבע.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            exp={'red':'rgb(198, 40, 40)','org':'rgb(180, 80, 10)','gry':'rgb(107, 70, 193)'}
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
                async def rt(q):
                    u=q.request.url
                    if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                    else: await q.abort()
                await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(800)
                g=await pg.evaluate("""()=>{
                  const L=c=>{const m=c&&c.match(/[0-9.]+/g);if(!m)return null;const v=m.slice(0,3).map(Number).map(x=>{x/=255;return x<=0.04045?x/12.92:Math.pow((x+0.055)/1.055,2.4)});return 0.2126*v[0]+0.7152*v[1]+0.0722*v[2]};
                  const cr=(a,b)=>{const x=L(a),y=L(b);if(x==null||y==null)return 0;return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)};
                  const one=(sel)=>{const t=document.querySelector('#brief '+sel);if(!t)return null;const n=t.querySelector('.tn'),i=t.querySelector('.ti');
                    return {n:n?n.textContent:'',bg:getComputedStyle(t).backgroundColor,fg:n?getComputedStyle(n).color:'',size:n?parseFloat(getComputedStyle(n).fontSize):0,ti:i?getComputedStyle(i).backgroundColor:'',cls:t.className}};
                  const o={red:one('.btile.red'),org:one('.btile.org'),gry:one('.btile.gry')};o.ratio={};
                  for(const k of ['red','org','gry'])if(o[k])o.ratio[k]=cr(o[k].bg,o[k].fg);
                  return o}""")
                for k,v in exp.items():
                    r[f'{w}: {k} – רקע {v}']=bool(g.get(k)) and g[k]['bg']==v
                    r[f'{w}: {k} – טקסט לבן']=bool(g.get(k)) and g[k]['fg']=='rgb(255, 255, 255)'
                    r[f'{w}: {k} – ניגוד 4.5 לפחות']=g.get('ratio',{}).get(k,0)>=4.5
                    r[f'{w}: {k} – האייקון בעיגול לבן']=bool(g.get(k)) and g[k]['ti']=='rgb(255, 255, 255)'
                    want=32 if w>=1400 else 24
                    r[f'{w}: {k} – מספר {want}']=bool(g.get(k)) and abs(g[k]['size']-want)<0.6
                await pg.evaluate("()=>{for(const t of window.__all('tasks')) if(t.status==='inbox') window.__remote('tasks',t.id,{status:'open'})}")
                await pg.wait_for_timeout(400)
                z=await pg.evaluate("()=>{const t=document.querySelector('#brief .btile.org');if(!t)return null;const n=t.querySelector('.tn');return {n:n?n.textContent:'',bg:getComputedStyle(t).backgroundColor,fg:n?getComputedStyle(n).color:'',cls:t.className}}")
                r[f'{w}: ריבוע עם 0 – המספר 0 ומסומן zero']=bool(z) and z['n']=='0' and 'zero' in z['cls']
                r[f'{w}: ריבוע עם 0 – בלי צבע, רקע כרטיס']=bool(z) and z['bg'] not in exp.values()
                r[f'{w}: ריבוע עם 0 – הטקסט אינו לבן']=bool(z) and z['fg']!='rgb(255, 255, 255)'
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T161 נכשל:',bad)
            res['T161 ריבועי הסיכום במסך הראשון צבועים, טקסט לבן, מספר גדול ואייקון בעיגול לבן; ריבוע עם 0 בלי צבע (292ב חלק 1)']= not bad
            await b.close()
    except Exception as e:
        print('T161 קרס:',str(e)[:400]); res['T161 ריבועי הסיכום במסך הראשון צבועים, טקסט לבן, מספר גדול ואייקון בעיגול לבן; ריבוע עם 0 בלי צבע (292ב חלק 1)']=False
    # T160 (גרסה 292, עיצוב "כיוון ב" ובקשה 19: "ההורדה היא תמיד אותו חץ אל קו"): כל כפתור הורדה בכלי מראה את אותו סמל, חץ אל קו (svg.i-down),
    # ולא את ⬇️: בשורת הקובץ, בחלון הצגת הקובץ, וב"הורד קוד" שבתפריט "עוד". השמות לקוראי מסך נשארים
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            import zlib as _z, struct as _st
            def _png(w,h):
                raw=b''.join(b'\x00'+b'\x80'*(w*3) for _ in range(h))
                ch=lambda t,d:_st.pack('>I',len(d))+t+d+_st.pack('>I',_z.crc32(t+d)&0xffffffff)
                return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',_st.pack('>IIBBBBB',w,h,8,2,0,0,0))+ch(b'IDAT',_z.compress(raw,1))+ch(b'IEND',b'')
            PNG=_png(40,30)
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
                async def rt(q):
                    u=q.request.url
                    if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                    elif '/_blob/' in u: await q.fulfill(body=PNG,content_type='image/png')
                    else: await q.abort()
                await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(800)
                # קובץ תמונה במשימה t3 (בנתוני הבדיקה יש שם PDF, ו-PDF יורד בלי חלון)
                await pg.evaluate("()=>window.__remote('tasks','t3',{files:[{id:'asfile000000000000000000000001',name:'תמונה.png',type:'image/png',size:1200}]})"); await pg.wait_for_timeout(300)
                dl=await pg.evaluate("()=>{const e=document.getElementById('dl-code');return e?{svg:!!e.querySelector('svg.i-down'),emo:e.textContent.includes('⬇')}:null}")
                r[f'{w}: "הורד קוד" – חץ אל קו, בלי ⬇️']=bool(dl) and dl['svg'] and not dl['emo']
                await tab(pg,'כל הפתוחות'); await peek(pg,'t3'); await pg.locator('#task-t3 .foldbtn.ff').click(); await pg.wait_for_timeout(250)
                fd=await pg.evaluate("()=>{const e=document.querySelector('#task-t3 .fibox .lrow .fdown');return e?{svg:!!e.querySelector('svg.i-down'),emo:e.textContent.includes('⬇'),al:e.getAttribute('aria-label')||''}:null}")
                r[f'{w}: בשורת הקובץ – חץ אל קו, בלי ⬇️']=bool(fd) and fd['svg'] and not fd['emo']
                r[f'{w}: בשורת הקובץ – השם לקורא מסך נשאר']=bool(fd) and 'הורד' in fd['al']
                await pg.evaluate("()=>{const a=document.querySelector('#view .twin #task-t3 .fibox .lrow .lnk');if(a)a.click()}"); await pg.wait_for_timeout(1500)
                fv=await pg.evaluate("()=>{const e=[...document.querySelectorAll('.fvhead button')].find(x=>/הורד/.test(x.textContent));return e?{svg:!!e.querySelector('svg.i-down'),emo:e.textContent.includes('⬇')}:null}")
                r[f'{w}: בחלון הצגת הקובץ – "הורד" עם חץ אל קו, בלי ⬇️']=bool(fv) and fv['svg'] and not fv['emo']
                if not (fv and fv['svg']): print('T160v',w,fv,(await pg.evaluate("()=>{const v=document.querySelector('.fview');return v?v.outerHTML.slice(0,400):'אין חלון'}")),await pg.evaluate("()=>document.getElementById('toast').textContent"))
                sz=await pg.evaluate("()=>[...document.querySelectorAll('svg.i-down')].filter(s=>s.getBoundingClientRect().width).map(s=>Math.round(s.getBoundingClientRect().width))")
                r[f'{w}: הסמל בגודל סביר ({sz})']=bool(sz) and all(10<=x<=28 for x in sz)
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T160 נכשל:',bad)
            res['T160 כל כפתור הורדה מראה אותו סמל, חץ אל קו (גרסה 292, בקשה 19)']= not bad
            await b.close()
    except Exception as e:
        print('T160 קרס:',str(e)[:400]); res['T160 כל כפתור הורדה מראה אותו סמל, חץ אל קו (גרסה 292, בקשה 19)']=False
    # T159 (גרסה 291, כיוון ב שהיזם אישר, ו-ה7 "באריח צריך לחיצה נוספת על 'פתיחה ←'"): לחיצה אחת על האריח פותחת את חלון המשימה,
    # ולכן באריח אין "פתיחה ←". באריח רק הצעד הבא, בלי שורת העדכון האחרון החתוכה. בחלון: הלשוניות, העדכון האחרון ו"פתיחה ←" לעריכה
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await pg.evaluate("()=>window.__remote('tasks','t1',{notes:'20.12.2026 – עדכון אחרון לבדיקה T159'})"); await pg.wait_for_timeout(300)
                await tab(pg,'כל הפתוחות')
                v=await pg.evaluate("""()=>{const li=document.querySelector('#view section.group #task-t1'); if(!li) return null;
                  return {tile:li.classList.contains('tile'),open:li.querySelectorAll('.bopen').length,txt:li.textContent.includes('פתיחה ←'),ls:li.querySelectorAll('.blastl').length,nx:!!li.querySelector('.bnext'),
                    done:!!li.querySelector('.cfoot .bends button')}}""")
                if not v: r[f'{w}: האריח של משימה t1']=False; await pg.close(); continue
                r[f'{w}: באריח אין "פתיחה ←" ({v["open"]})']=v['tile'] and v['open']==0 and not v['txt']
                r[f'{w}: באריח אין שורת עדכון אחרון ({v["ls"]})']=v['ls']==0
                r[f'{w}: באריח יש "הצעד הבא"']=v['nx']
                r[f'{w}: באריח נשאר כפתור הסיום']=v['done']
                # בודק השימושיות (7964967192): overflow חותך בגבול הריפוד, ולכן ריפוד תחתון בתיבה חתוכה מראה פס של שורה שלישית
                cut=await pg.evaluate("()=>[...document.querySelectorAll('#view section.group li.item.cardrow.tile .bnext')].filter(e=>e.scrollHeight>e.clientHeight+1&&parseFloat(getComputedStyle(e).paddingBottom)>0).map(e=>e.closest('li').id)")
                r[f'{w}: "הצעד הבא" ארוך באריח – בלי פס של שורה שלישית ({cut[:3]})']=not cut
                await pg.locator('#view section.group #task-t1 .txt').click(); await pg.wait_for_timeout(400)
                g=await pg.evaluate("""()=>{const c=document.querySelector('#view .twin #task-t1'); return {win:!!c,tabs:c?c.querySelectorAll('.tstrip>.ttab').length:0,
                  ls:c?c.textContent.includes('עדכון אחרון לבדיקה T159'):false,edit:!!(c&&c.querySelector('.bopen'))}}""")
                r[f'{w}: לחיצה אחת על האריח פותחת את חלון המשימה עם הלשוניות ({g["tabs"]})']=g['win'] and g['tabs']>=6
                r[f'{w}: בחלון רואים את העדכון האחרון']=g['ls']
                r[f'{w}: בחלון יש "פתיחה ←" לעריכה']=g['edit']
                if g['edit']:
                    await pg.locator('#view .twin #task-t1 .bopen').first.click(); await pg.wait_for_timeout(400)
                    r[f'{w}: "פתיחה ←" בחלון פותח עריכה']=await pg.evaluate("()=>!!document.querySelector('#view .twin li.item.editing')")
                r[f'{w}: בלי גלילה הצידה']=await pg.evaluate("()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth")
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T159 נכשל:',bad)
            res['T159 לחיצה אחת על האריח פותחת את המשימה; באריח אין "פתיחה ←" ואין עדכון אחרון חתוך (גרסה 291)']= not bad
            await b.close()
    except Exception as e:
        print('T159 קרס:',str(e)[:400]); res['T159 לחיצה אחת על האריח פותחת את המשימה; באריח אין "פתיחה ←" ואין עדכון אחרון חתוך (גרסה 291)']=False
