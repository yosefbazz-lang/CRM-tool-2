import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
    # T124 (HDR-4, דוח הבודק הנוסף על 285, 17/12/2026): גם החיפוש הראשי – המסך שנפתח בלחיצה על איש קשר בתוצאות של שדה היצירה –
    # מציג את המשימות שמקושרות לאיש הקשר לפי השם שלו (ברשימת אנשי הקשר של המשימה או ב"מול מי"). קודם הוצג שם רק איש הקשר ("תוצאות חיפוש: 1").
    # וכמו בשדה היצירה: התאמה לטלפון של איש קשר לא מביאה את המשימות שלו.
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
                ok=await has(pg,'#cmd-res .ritem:has-text("👤 נטע חיפושית")')
                r[f'{w}: איש הקשר בתוצאות של שדה היצירה']=ok
                if ok:
                    await pg.click('#cmd-res .ritem:has-text("👤 נטע חיפושית")'); await pg.wait_for_timeout(600)
                    v=await pg.evaluate("""(ids)=>{const L=[...document.querySelectorAll('#view section.group li.item')].map(e=>e.id);
                      const hd=(document.querySelector('#view .results-head')||{}).textContent||'';
                      return {miss:ids.filter(i=>!L.includes('task-'+i)).map(i=>'#'+window.__get('tasks',i).num),hd,c:!!document.querySelector('#view .sgroup #ccard-c2')}}""",ids)
                    r[f'{w}: בחיפוש הראשי שתי המשימות של איש הקשר (חסרות: {v["miss"] or "אין"}; {v["hd"].strip()[:30]})']=not v['miss']
                    r[f'{w}: וגם כרטיס איש הקשר']=v['c']
                    if v['miss']: await failshot(pg,f'T124_{w}')
                    # טלפון: ספרה שלא מופיעה בשתי המשימות נכנסת לטלפון של איש הקשר, והחיפוש שלה בחיפוש הראשי לא מביא אותן
                    d=await pg.evaluate("""(ids)=>{const own=ids.map(i=>{const t=window.__get('tasks',i);return String(t.num)+' '+String(t.text||'')+' '+String(t.notes||'')}).join(' ');
                      const d=[...'0123456789'].find(ch=>!own.includes(ch)); if(d) window.__remote('contacts','c2',{phone:'05'+d+'7'}); return d||''}""",ids)
                    if d:
                        await pg.evaluate("(q)=>{const s=document.getElementById('search');s.value=q;s.dispatchEvent(new Event('input',{bubbles:true}))}",d); await pg.wait_for_timeout(500)
                        bad_=await pg.evaluate("(ids)=>{const L=[...document.querySelectorAll('#view section.group li.item')].map(e=>e.id);return ids.filter(i=>L.includes('task-'+i)).map(i=>'#'+window.__get('tasks',i).num)}",ids)
                        r[f'{w}: חיפוש ספרה ("{d}") בחיפוש הראשי לא מביא משימות של איש קשר רק בגלל הטלפון (הופיעו: {bad_ or "אין"})']=not bad_
                    else: r[f'{w}: אין ספרה מתאימה בנתונים']=False
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T124 נכשל:',bad)
            res['T124 החיפוש הראשי לפי שם איש קשר מציג גם את המשימות שלו (HDR-4)']= not bad
            await b.close()
    except Exception as e:
        print('T124 קרס:',str(e)[:400]); res['T124 החיפוש הראשי לפי שם איש קשר מציג גם את המשימות שלו (HDR-4)']=False
