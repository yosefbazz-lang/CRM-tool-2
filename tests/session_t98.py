import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T98 (IMP-331): כרטיס איש קשר – שורת האתר היא הקישור (CNT-64), נפתחת בלשונית חדשה; אין כפתור "פתח אתר"; "העתק" נשאר. 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        H2=H.replace("{id:'c3',name:'גזברות העירייה',phone:'02-0000003'}","{id:'c3',name:'גזברות העירייה',phone:'02-0000003',site:'https://t.test/site',site_title:'מעקב'}",1)
        r['נתוני הבדיקה עם אתר']=H2!=H
        for w in (1800,390):
            pg,eq=await page(b,H2,w=w); await tab(pg,'אנשי קשר'); await csel(pg,'c3')
            v=await pg.evaluate("""()=>{const k=document.getElementById('ccard-c3');if(!k)return null;const a=k.querySelector('.cfield a.csite');const row=a&&a.closest('.cfield');
              return {a:!!a,href:a?a.getAttribute('href'):'',tgt:a?a.target:'',cid:a?a.dataset.cid||'':'',vis:!!a&&a.getBoundingClientRect().width>0,
                open:[...document.querySelectorAll('#view a,#view button')].some(x=>x.textContent.trim()==='פתח אתר'),copy:!!row&&[...row.querySelectorAll('button')].some(x=>x.textContent.includes('העתק'))}}""")
            r[f'{w}: שורת האתר היא קישור']=bool(v) and v['a'] and v['vis'] and v['href']=='https://t.test/site'
            r[f'{w}: נפתח בלשונית חדשה']=bool(v) and v['tgt']=='_blank'
            r[f'{w}: מזהה CNT-64']=bool(v) and v['cid']=='CNT-64'
            r[f'{w}: אין כפתור "פתח אתר"']=bool(v) and not v['open']
            r[f'{w}: "העתק" נשאר']=bool(v) and v['copy']
            r[f'{w}: בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T98 נכשל:',bad)
        res['T98 שורת האתר בכרטיס איש קשר היא הקישור, בלי "פתח אתר" (IMP-331)']= not bad
        await b.close()
