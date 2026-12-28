import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
    async def failshot(*a,**k): pass
    W6=(390,600,768,1024,1280,1800)
    # T121: בלי רוחב מוגזם. שורה ברשימת אנשי הקשר – עד 520 נקודות (קודם: לכל הרוחב, השם בצד אחד והמונה בצד השני);
    # כרטיס איש קשר שנפתח כחלון (עד 899) – עד 760; וכל כפתור עם מסגרת או רקע – לא רחב מ-420 כשהוא יותר מפי 3 מהטקסט שבו
    # (קודם: "ערוך" ו"מחק" נמתחו לכל השורה). בדף הבית, ב"כל הפתוחות", באנשי קשר עם כרטיס פתוח ובחלון העריכה.
    WID=r"""(m)=>{const vis=e=>{const s=getComputedStyle(e);const q=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&q.width>0&&q.height>0&&q.bottom>0&&q.top<innerHeight};
      const out=[]; for(const e of document.querySelectorAll('#view .crow')) if(vis(e)&&e.getBoundingClientRect().width>520) out.push('שורת איש קשר ברוחב '+Math.round(e.getBoundingClientRect().width));
      if(innerWidth<=899) for(const e of document.querySelectorAll('#view .csplit.open .cpane>.ccard')) if(vis(e)&&e.getBoundingClientRect().width>760) out.push('כרטיס איש קשר ברוחב '+Math.round(e.getBoundingClientRect().width));
      const clear=c=>!c||c==='transparent'||/rgba\([^)]*,\s*0\)$/.test(c);
      for(const e of document.querySelectorAll('#view button, #view .btn')){ if(!vis(e)) continue; const s=getComputedStyle(e);
        const framed=(parseFloat(s.borderLeftWidth)>0&&!clear(s.borderLeftColor)&&parseFloat(s.borderRightWidth)>0&&!clear(s.borderRightColor))||!clear(s.backgroundColor);
        if(!framed) continue; const w=e.getBoundingClientRect().width; if(w<=420) continue;
        const rg=document.createRange(); rg.selectNodeContents(e); const tw=rg.getBoundingClientRect().width;
        if(w>3*tw) out.push('כפתור "'+e.textContent.trim().slice(0,16)+'" ברוחב '+Math.round(w)+' לטקסט של '+Math.round(tw))}
      return [...new Set(out)].slice(0,6).join(' | ')}"""
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in W6:
                pg,eq=await page(b,H,w=w)
                async def ck(nm):
                    v=await pg.evaluate(WID,0); r[f'{w} {nm}{(" – "+v) if v else ""}']=not v
                    if v: await failshot(pg,f'T121_{w}_{len(r)}')
                await ck('דף הבית')
                await tab(pg,'כל הפתוחות'); await ck('כל הפתוחות')
                await tab(pg,'אנשי קשר'); await ck('רשימת אנשי הקשר')
                await csel(pg,'c2')
                if await has(pg,'#view #ccard-c2 .foldbtn.fa[aria-expanded="false"]'):
                    await pg.click('#view #ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(250)
                await ck('כרטיס איש קשר, פעולות')
                await tab(pg,'כל הפתוחות')
                await edit(pg,'#view section.group li.item.cardrow.tile'); await pg.wait_for_timeout(600); await ck('חלון העריכה')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T121 נכשל:',bad)
            res['T121 בלי רוחב מוגזם: שורות אנשי קשר, כרטיס איש קשר וכפתורים, בכל ששת הרוחבים']= not bad
            await b.close()
    except Exception as e:
        print('T121 קרס:',str(e)[:400]); res['T121 בלי רוחב מוגזם: שורות אנשי קשר, כרטיס איש קשר וכפתורים, בכל ששת הרוחבים']=False
