import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
    # T127 (בטיחות ד, חוות דעת 7910793509; עדיפות היזם 22/12): מחיקת איש קשר מנתקת אותו מכל המקומות שמשימה מפנה אליו –
    # contact_ids, "מול מי" (vs_id), ו"עבור מי" בענף (branches[].for_id), לפי src/schema.md. קודם נוקה רק contact_ids, ונשארו מזהים שבורים.
    # ו"בטל" מחזיר את שלושתם. (מוגן ד. removeContact ומוגן א. undo – השינוי ברכיבים רק באישור היזם.)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                ids=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.status!=='inbox');
                  for(const t of window.__all('tasks')) window.__remote('tasks',t.id,{contact_ids:(t.contact_ids||[]).filter(i=>i!=='c2'),vs_id:t.vs_id==='c2'?null:(t.vs_id||null),
                    branches:(t.branches||[]).map(x=>x&&x.for_id==='c2'?{...x,for_id:null}:x)});
                  window.__remote('contacts','c2',{name:'נטע מחיקה'});
                  window.__remote('tasks',T[0].id,{contact_ids:['c2']});
                  window.__remote('tasks',T[1].id,{vs_id:'c2'});
                  window.__remote('tasks',T[2].id,{branches:[{id:'bt127',title:'ענף בדיקה',for:'נטע מחיקה',for_id:'c2'}]});
                  return [T[0].id,T[1].id,T[2].id]}""")
                await pg.wait_for_timeout(400)
                refs="""(ids)=>{const g=i=>window.__get('tasks',i)||{};return {ci:(g(ids[0]).contact_ids||[]).includes('c2'),vs:g(ids[1]).vs_id==='c2',
                  br:(g(ids[2]).branches||[]).some(x=>x&&x.for_id==='c2'),any:window.__all('tasks').filter(t=>(t.contact_ids||[]).includes('c2')||t.vs_id==='c2'||(t.branches||[]).some(x=>x&&x.for_id==='c2')).map(t=>'#'+t.num),
                  c:!!window.__get('contacts','c2'),brTitle:(g(ids[2]).branches||[]).some(x=>x&&x.title==='ענף בדיקה')}}"""
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'): await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                d=pg.locator('#view #ccard-c2 .trash')
                r[f'{w}: כפתור "מחק" של איש הקשר']=await d.count()>0
                if await d.count():
                    await d.first.click(); await pg.wait_for_timeout(900)
                    v=await pg.evaluate(refs,ids)
                    r[f'{w}: איש הקשר נמחק']=not v['c']
                    r[f'{w}: אחרי המחיקה – אין משימה שמפנה אליו (נשארו: {v["any"] or "אין"})']=not v['any']
                    r[f'{w}: הענף עצמו נשאר במשימה']=v['brTitle']
                    if v['any']: await failshot(pg,f'T127_del_{w}')
                    u=pg.locator('#toast-undo')
                    r[f'{w}: "בטל" מופיע']=await u.count()>0 and await u.is_visible()
                    if await u.count(): await u.click(); await pg.wait_for_timeout(1200)
                    v=await pg.evaluate(refs,ids)
                    r[f'{w}: אחרי "בטל" – איש הקשר חזר']=v['c']
                    r[f'{w}: אחרי "בטל" – חזר לאנשי הקשר של המשימה']=v['ci']
                    r[f'{w}: אחרי "בטל" – חזר ל"מול מי"']=v['vs']
                    r[f'{w}: אחרי "בטל" – חזר ל"עבור מי" בענף']=v['br']
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T127 נכשל:',bad)
            res['T127 מחיקת איש קשר מנתקת אותו מכל ההפניות (אנשי קשר, מול מי, עבור מי בענף), ו"בטל" מחזיר את כולן (בטיחות ד)']= not bad
            await b.close()
    except Exception as e:
        print('T127 קרס:',str(e)[:400]); res['T127 מחיקת איש קשר מנתקת אותו מכל ההפניות (אנשי קשר, מול מי, עבור מי בענף), ו"בטל" מחזיר את כולן (בטיחות ד)']=False
