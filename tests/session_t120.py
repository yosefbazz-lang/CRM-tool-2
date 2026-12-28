import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
    async def failshot(*a,**k): pass
    W6=(390,600,768,1024,1280,1800)
    # T120: כל כפתור סגירה (✕) שמוצג – בתוך גבולות החלון שלו ובתוך המסך. החלון: לכרטיס איש קשר – הכרטיס; לחלון משימה – החלון; אחרת – הרכיב שמכיל את ה-✕.
    # בכרטיס איש קשר, בחלון כרטיס משימה, בחלון העריכה, בעריכת איש קשר ובאיש קשר חדש.
    XIN="""()=>{const vis=e=>{const s=getComputedStyle(e);const q=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&q.width>0&&q.height>0};
      const out=[]; for(const x of document.querySelectorAll('.xclose,.tw-x')){ if(!vis(x)) continue;
        const p=x.parentElement; const win=x.classList.contains('tw-x')?x.closest('.twin-box'):(p.classList.contains('cpane')?p.querySelector(':scope>.ccard'):p);
        if(!win) continue; const a=x.getBoundingClientRect(), q=win.getBoundingClientRect();
        if(a.left<q.left-1||a.right>q.right+1||a.top<q.top-1||a.bottom>q.bottom+1) out.push((x.getAttribute('aria-label')||'✕')+' מחוץ ל-'+(win.className||win.tagName).toString().split(' ')[0]);
        else if(a.left<-1||a.right>innerWidth+1||a.top<-1) out.push((x.getAttribute('aria-label')||'✕')+' מחוץ למסך')}
      return out.join(' | ')}"""
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in W6:
                pg,eq=await page(b,H,w=w)
                async def ck(nm):
                    v=await pg.evaluate(XIN); r[f'{w} {nm}{(" – "+v) if v else ""}']=not v
                    if v: await failshot(pg,f'T120_{w}_{len(r)}')
                await tab(pg,'אנשי קשר'); await csel(pg,'c2'); await ck('כרטיס איש קשר')
                if await has(pg,'#view #ccard-c2 .edbtn'):
                    await pg.evaluate("()=>{const b=document.querySelector('#view #ccard-c2 .edbtn');if(b)b.click()}"); await pg.wait_for_timeout(400); await ck('עריכת איש קשר')
                await tab(pg,'אנשי קשר'); await cnew(pg); await pg.wait_for_timeout(400); await ck('איש קשר חדש')
                await tab(pg,'כל הפתוחות'); await peek(pg); await ck('חלון כרטיס משימה')
                await tab(pg,'כל הפתוחות')
                await edit(pg,'#view section.group li.item.cardrow.tile'); await pg.wait_for_timeout(600); await ck('חלון העריכה')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T120 נכשל:',bad)
            res['T120 כל כפתור סגירה (✕) בתוך גבולות החלון שלו, בכל ששת הרוחבים']= not bad
            await b.close()
    except Exception as e:
        print('T120 קרס:',str(e)[:400]); res['T120 כל כפתור סגירה (✕) בתוך גבולות החלון שלו, בכל ששת הרוחבים']=False
