import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
    # T117 (CNT-2, היזם 16/12/2026: "זה רק כותב את מס' המשימות ללא הנושא שלהם... זה צריך להיות כמו [HDR-4]"): בכרטיס איש קשר, מתחת ל"N משימות" –
    # שורה לכל משימה פתוחה, עם המספר והנושא שלה (כמו רשימת התוצאות של שדה היצירה / החיפוש), ומספר השורות שווה ל-N. לחיצה על שורה מציגה את המשימה.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if not await has(pg,'#view #ccard-c2 .ctasks'):
                    await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                v=await pg.evaluate("""()=>{const k=document.querySelector('#view #ccard-c2 .ctasks'); const n=k?(k.textContent==='משימה אחת'?1:parseInt(k.textContent)):0;
                  const it=[...document.querySelectorAll('#view #ccard-c2 .ctlist .ritem')].map(e=>e.textContent.trim());
                  const T=window.__all('tasks'); const ok=it.length>0&&it.every(s=>T.some(t=>s==='#'+t.num+' '+t.text&&((t.contact_ids||[]).includes('c2')||t.vs_id==='c2')));
                  return {n,c:it.length,ok,vis:it.length?getComputedStyle(document.querySelector('#view #ccard-c2 .ctlist')).display!=='none':false}}""")
                r[f'{w}: שורה לכל משימה ({v["c"]} שורות, ובכרטיס כתוב {v["n"]})']=v['n']>=2 and v['c']==v['n'] and v['vis']
                r[f'{w}: בכל שורה המספר והנושא של משימה של איש הקשר']=v['ok']
                if not v['c']: await failshot(pg,f'T117_{w}')
                if await has(pg,'#view #ccard-c2 .ctlist .ritem'):
                    tid=await pg.evaluate("()=>{const e=document.querySelector('#view #ccard-c2 .ctlist .ritem');const m=e&&e.textContent.match(/^#(\\d+)/);const t=m&&window.__all('tasks').find(t=>String(t.num)===m[1]);return t?t.id:null}")
                    await pg.click('#view #ccard-c2 .ctlist .ritem >> nth=0'); await pg.wait_for_timeout(700)
                    r[f'{w}: לחיצה על שורה מציגה את המשימה']=bool(tid) and await pg.evaluate("(i)=>{const e=document.getElementById('task-'+i);if(!e)return false;const q=e.getBoundingClientRect();return q.height>0&&q.bottom>0&&q.top<innerHeight}",tid)
                else: r[f'{w}: לחיצה על שורה מציגה את המשימה (אין שורות)']=False
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T117 נכשל:',bad)
            res['T117 בכרטיס איש קשר – רשימת המשימות עם המספר והנושא, כמו HDR-4 (CNT-2)']= not bad
            await b.close()
    except Exception as e:
        print('T117 קרס:',str(e)[:400]); res['T117 בכרטיס איש קשר – רשימת המשימות עם המספר והנושא, כמו HDR-4 (CNT-2)']=False
