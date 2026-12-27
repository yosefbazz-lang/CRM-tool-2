"""T162: ריבוע צבעוני עם אייקון לבן לפני כל לשונית למעלה, בלי 🏠 (292ב חלק 2).

הועברה מ-tests/test.py בלי שינוי בדיקה או בשם. test.py נשאר נקודת הכניסה היחידה.
"""

from playwright.async_api import async_playwright


async def run(H, res):
    # T162 (292ב חלק שני, "כיוון ב" 7960083689): לפני כל שם לשונית למעלה ריבוע מעוגל ובו אייקון לבן, בצבע הלשונית:
    # מה מחכה לך ירוק (#1F7A55), להיום צהוב (#F5B700) עם אייקון כהה (#1B2B3A), למיון סגול (#6B46C1),
    # כל הפתוחות כחול (#1D4ED8), הסתיימו אפור (#4B5563), אנשי קשר טורקיז (#0F766E). הסמל 🏠 ירד.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            exp={'home':'rgb(31, 122, 85)','today':'rgb(245, 183, 0)','inbox':'rgb(107, 70, 193)','all':'rgb(29, 78, 216)','done':'rgb(75, 85, 99)','contacts':'rgb(15, 118, 110)'}
            for w in (1400,390):
                pg=await b.new_page(viewport={'width':w,'height':950}); eq=[]; pg.on('pageerror',lambda e:eq.append(str(e)))
                async def rt(q):
                    u=q.request.url
                    if u.startswith('https://t.test/app'): await q.fulfill(body=H,content_type='text/html')
                    else: await q.abort()
                await pg.route('**/*',rt); await pg.goto('https://t.test/app'); await pg.wait_for_timeout(1200)
                g=await pg.evaluate("""()=>{const o={n:document.querySelectorAll('#tabs .tab').length};
                  ['home','today','inbox','all','done','contacts'].forEach(function(id){const t=document.getElementById('tab-'+id);
                    if(!t){o[id]=null;return}
                    const box=t.querySelector('.tico'), sv=box&&box.querySelector('svg'), pa=sv&&sv.querySelector('path');
                    o[id]={bg:box?getComputedStyle(box).backgroundColor:'',wd:box?Math.round(box.getBoundingClientRect().width):0,stroke:pa?pa.getAttribute('stroke'):'',txt:t.textContent,emo:t.textContent.indexOf('🏠')>=0}});
                  return o}""")
                for k,v in exp.items():
                    r[f'{w}: {k} – ריבוע בצבע {v}']=bool(g.get(k)) and g[k]['bg']==v
                    r[f'{w}: {k} – אייקון (svg) קיים']=bool(g.get(k)) and g[k]['stroke'] in ('#fff','#1B2B3A')
                    want=24 if w>=1400 else 20
                    r[f'{w}: {k} – גודל ריבוע {want}']=bool(g.get(k)) and g[k]['wd']==want
                    r[f'{w}: {k} – שם הלשונית נשאר']=bool(g.get(k)) and len(g[k]['txt'].strip())>0
                r[f'{w}: הסמל 🏠 ירד']=all((g.get(k) or {}).get('emo') is False for k in exp)
                r[f'{w}: להיום – אייקון כהה על צהוב']=bool(g.get('today')) and g['today']['stroke']=='#1B2B3A'
                r[f'{w}: שישה ריבועים']=g.get('n')==6
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T162 נכשל:',bad)
            res['T162 ריבוע צבעוני עם אייקון לבן לפני כל לשונית למעלה, בלי 🏠 (292ב חלק 2)']= not bad
            await b.close()
    except Exception as e:
        print('T162 קרס:',str(e)[:400]); res['T162 ריבוע צבעוני עם אייקון לבן לפני כל לשונית למעלה, בלי 🏠 (292ב חלק 2)']=False

