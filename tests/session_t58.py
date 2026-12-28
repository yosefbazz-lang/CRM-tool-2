import os,sys,json,tempfile
import asyncio
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T58 (IMP-284, Lovable שלב 1): קובץ הגיבוי – schema_version 1, כל המשימות ואנשי הקשר, וכל שדה שבנתונים מתועד ב-src/schema.md
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        pg,eq=await page(b,H,w=1400); await pg.evaluate("()=>{window.__dlOn=true}")
        await pg.evaluate("()=>{const m=document.getElementById('more-btn');m&&m.click()}"); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>document.getElementById('backup-btn').click()"); await pg.wait_for_timeout(500)
        j=await pg.evaluate("()=>{const d=(window.__dl||[]).at(-1);return d?JSON.parse(d.data):null}")
        import os,re
        sp=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src','schema.md')
        doc=open(sp,encoding='utf-8').read() if os.path.exists(sp) else ''
        known=set(re.findall(r'`([a-z_]+)`',doc))
        r['schema_version 1']=bool(j) and j.get('schema_version')==1
        r['כל המשימות ואנשי הקשר']=bool(j) and len(j['tasks'])==13 and len(j['contacts'])==3
        miss=set()
        if j:
            for t in j['tasks']:
                miss|=set(t)-known
                for s in t.get('stages') or []: miss|=set(s)-known
                for x in t.get('branches') or []: miss|=set(x)-known
            for c in j['contacts']: miss|=set(c)-known
        if miss: print('T58 שדות לא מתועדים:',sorted(miss))
        r['כל השדות מתועדים']=bool(j) and not miss
        r['בלי שגיאות']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T58 נכשל:',bad)
        res['T58 גיבוי: schema_version וכל שדה מתועד ב-src/schema.md (IMP-284)']= not bad
        await b.close()
