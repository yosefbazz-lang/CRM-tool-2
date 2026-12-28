import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T119–T121 (היזם 16/12/2026, צילומים ברוחב של מחשב צר: "מרוח בלי הגיון ... הX של הסגירה לא נמצא בתוך הכרטיס"). בכל ששת הרוחבים.
    W6=(390,600,768,1024,1280,1800)
    # T119: שורת הלשוניות – בלי גלילה הצידה, וכל לשונית שלמה בתוך השורה ובתוך המסך (קודם: גלילה ו"ה מחכה לך" חתוך). בדף הבית ובאנשי קשר.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            NAV="""()=>{const n=document.getElementById('tabs'), q=n.getBoundingClientRect(), out=[];
              if(n.scrollWidth>n.clientWidth+1) out.push('גלילה הצידה ('+(n.scrollWidth-n.clientWidth)+')');
              for(const t of n.querySelectorAll('button')){const r=t.getBoundingClientRect(); const nm=t.textContent.trim().slice(0,14);
                if(r.left<q.left-1||r.right>q.right+1||r.left<-1||r.right>innerWidth+1) out.push(nm+': מחוץ לשורה');
                else if(t.scrollWidth>t.clientWidth+1) out.push(nm+': טקסט חתוך')}
              return out.join(' | ')}"""
            for w in W6:
                pg,eq=await page(b,H,w=w)
                for nm in ('מה מחכה לך','אנשי קשר'):
                    await tab(pg,nm); v=await pg.evaluate(NAV); r[f'{w} {nm}: שורת הלשוניות שלמה{(" – "+v) if v else ""}']=not v
                    if v: await failshot(pg,f'T119_{w}')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T119 נכשל:',bad)
            res['T119 שורת הלשוניות בלי גלילה הצידה ובלי לשונית חתוכה, בכל ששת הרוחבים']= not bad
            await b.close()
    except Exception as e:
        print('T119 קרס:',str(e)[:400]); res['T119 שורת הלשוניות בלי גלילה הצידה ובלי לשונית חתוכה, בכל ששת הרוחבים']=False
