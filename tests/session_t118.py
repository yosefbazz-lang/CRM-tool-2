import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
    # T118 (HDR-4, היזם 16/12/2026: "הקלדתי ... זה כותב לי נמצא איש קשר, למרות שזה מקושר למשימה"): חיפוש לפי שם של איש קשר בשדה היצירה / החיפוש
    # מציג גם את המשימות שמקושרות אליו – ברשימת אנשי הקשר של המשימה או ב"מול מי" – ו"N משימות" פותח רשימה של אותן משימות בדיוק.
    # כמו בשאר החיפוש: גם משימה שהסתיימה מופיעה, בסוף ועם "בוצעה". הנתונים: איש קשר עם שם שלא מופיע באף משימה, ושתי משימות מקושרות אליו.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                ids=await pg.evaluate("""()=>{const T=window.__all('tasks').filter(t=>t.status!=='done'&&t.status!=='inbox');
                  for(const t of window.__all('tasks')) window.__remote('tasks',t.id,{contact_ids:(t.contact_ids||[]).filter(i=>i!=='c2'),vs_id:t.vs_id==='c2'?null:(t.vs_id||null)});
                  window.__remote('contacts','c2',{name:'נטע חיפושית'});
                  window.__remote('tasks',T[0].id,{contact_ids:['c2']}); window.__remote('tasks',T[1].id,{contact_ids:['c1'],vs_id:'c2'});
                  return [T[0].id,T[1].id]}""")
                await pg.wait_for_timeout(400)
                await pg.fill('#capture','נטע חיפושית'); await pg.wait_for_timeout(600)
                v=await pg.evaluate("""(ids)=>{const T=ids.map(i=>window.__get('tasks',i)); const box=document.getElementById('cmd-res');
                  const it=box&&!box.hidden?[...box.querySelectorAll('.ritem')].map(e=>e.textContent.trim()):[]; const hd=box&&box.querySelector('.rhead')?box.querySelector('.rhead').textContent:'';
                  return {hd,miss:T.filter(t=>!it.some(s=>s.startsWith('#'+t.num+' '))).map(t=>'#'+t.num), c:it.some(s=>s.includes('נטע חיפושית'))}}""",ids)
                r[f'{w}: בתוצאות שתי המשימות של איש הקשר (חסרות: {v["miss"] or "אין"}; כותרת: {v["hd"]})']=not v['miss'] and '2 משימות' in v['hd']
                r[f'{w}: וגם איש הקשר עצמו']=v['c']
                if v['miss']: await failshot(pg,f'T118_{w}')
                if await has(pg,'#cmd-res .rhead .tlink:has-text("משימות")'):
                    await pg.click('#cmd-res .rhead .tlink:has-text("משימות")'); await pg.wait_for_timeout(600)
                    L=await pg.evaluate("()=>[...document.querySelectorAll('#view section.group li.item')].map(e=>e.id)")
                    r[f'{w}: "2 משימות" פותח רשימה של אותן שתיים ({len(L)} ברשימה)']=sorted(L)==sorted('task-'+i for i in ids)
                else: r[f'{w}: "2 משימות" פותח רשימה של אותן שתיים (אין קישור)']=False
                # דוח המבקר על 285: חיפוש של ספרות הביא את המשימות של כל איש קשר שהטלפון שלו מכיל אותן. ההרחבה רק לפי שם איש הקשר.
                await pg.evaluate("()=>{const c=document.getElementById('capture'); if(c){c.value='';c.dispatchEvent(new Event('input',{bubbles:true}))}}"); await pg.wait_for_timeout(300)
                q=await pg.evaluate("""(ids)=>{const T=ids.map(i=>window.__get('tasks',i)); const own=T.map(t=>String(t.num)+' '+String(t.text||'')+' '+String(t.notes||'')).join(' ');
                  const X=window.__all('tasks').find(t=>!ids.includes(t.id)&&t.num&&!own.includes(String(t.num)));
                  const d=[...'0123456789'].find(ch=>!own.includes(ch));
                  window.__remote('contacts','c2',{phone:'05'+(X?X.num:'')+(d||'')+'7'});
                  return {n:X?String(X.num):'',d:d||''}}""",ids)
                await pg.wait_for_timeout(300)
                for nm,val in (('מספר משימה',q['n']),('ספרה אחת',q['d'])):
                    if not val: r[f'{w}: חיפוש {nm} – אין ערך מתאים בנתונים']=False; continue
                    await pg.fill('#capture',val); await pg.wait_for_timeout(600)
                    bad_=await pg.evaluate("""(ids)=>{const T=ids.map(i=>window.__get('tasks',i)); const box=document.getElementById('cmd-res');
                      const it=box&&!box.hidden?[...box.querySelectorAll('.ritem')].map(e=>e.textContent.trim()):[];
                      return T.filter(t=>it.some(s=>s.startsWith('#'+t.num+' '))).map(t=>'#'+t.num)}""",ids)
                    r[f'{w}: חיפוש {nm} ("{val}") לא מביא משימות של איש קשר רק בגלל הטלפון שלו (הופיעו: {bad_ or "אין"})']=not bad_
                    if bad_: await failshot(pg,f'T118_{w}_{nm}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T118 נכשל:',bad)
            res['T118 חיפוש לפי שם איש קשר בשדה היצירה מציג גם את המשימות שלו (HDR-4)']= not bad
            await b.close()
    except Exception as e:
        print('T118 קרס:',str(e)[:400]); res['T118 חיפוש לפי שם איש קשר בשדה היצירה מציג גם את המשימות שלו (HDR-4)']=False
