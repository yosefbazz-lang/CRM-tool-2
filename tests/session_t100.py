import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T100 (IMP-333): כרטיס איש קשר – "פעולות" ו"משימות" לשוניות באותה שורה; התוכן נפתח מתחתיהן ברוחב שתיהן; "הוסף" לא מכסה את הלשוניות; בלי X (IMP-350); 1800 ו-390
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        G="""(k)=>{const c=document.getElementById('ccard-c2');if(!c)return null;const R=e=>{if(!e)return null;const x=e.getBoundingClientRect();return [x.left,x.top,x.right,x.bottom]};
          const q=s=>c.querySelector(s);return {fa:R(q('.foldbtn.fa')),ft:R(q('.foldbtn.ft')),fold:R(q('.cfold')),acts:R(q('.cfold .acts')),side:R(q('.cfold .cside')),x:R(q('.cfold .xclose')),add:R(q('.cfold .addmenu')),
            sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}}"""
        for w in (1800,390):
            pg,eq=await page(b,H,w=w); await tab(pg,'אנשי קשר'); await csel(pg,'c2'); v=await pg.evaluate(G)
            ok=bool(v and v['fa'] and v['ft'])
            r[f'{w}: שתי הלשוניות באותה שורה']=ok and abs(v['fa'][1]-v['ft'][1])<2 and (v['fa'][2]<=v['ft'][0]+1 or v['ft'][2]<=v['fa'][0]+1)
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.fa'); await pg.wait_for_timeout(200); v=await pg.evaluate(G)
            r[f'{w}: "פעולות" נפתח מתחת ללשוניות']=bool(v and v['acts']) and v['acts'][1]>=max(v['fa'][3],v['ft'][3])-1
            r[f'{w}: התוכן ברוחב שתי הלשוניות']=bool(v and v['acts']) and (v['acts'][2]-v['acts'][0])>=(v['fold'][2]-v['fold'][0])-2
            r[f'{w}: בלי X בתוך הלשונית (IMP-350)']=bool(v) and not v['x']
            await csel(pg,'c2'); await pg.click('#ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(200); v=await pg.evaluate(G)
            r[f'{w}: "משימות" נפתח מתחת ללשוניות']=bool(v and v['side']) and v['side'][1]>=max(v['fa'][3],v['ft'][3])-1 and not v['acts']
            r[f'{w}: "הוסף" מתחת ללשוניות']=bool(v and v['add']) and v['add'][1]>=max(v['fa'][3],v['ft'][3])-1
            r[f'{w}: בלי גלילה הצידה']=bool(v) and v['sw']<=v['cw']
            r[f'{w}: בלי שגיאות']=not eq
            if not all(r.values()): print('T100',w,v)
            await pg.close()
        bad=[k for k,x in r.items() if not x]
        if bad: print('T100 נכשל:',bad)
        res['T100 כרטיס איש קשר: "פעולות" ו"משימות" כלשוניות (IMP-333)']= not bad
        await b.close()
