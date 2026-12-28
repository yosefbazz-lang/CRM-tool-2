import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T50 (IMP-275, HDR-57): "💾 גיבוי נתונים" ב"⚙️ עוד" שומר קובץ JSON עם כל המשימות ואנשי הקשר, ולא כותב לנתונים
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for w in [1800,400]:
            pf,ef=await page(b,H,w=w)
            await pf.evaluate("()=>{window.__w=[];window.__dlOn=true}")
            await pf.click('#more-btn'); await pf.wait_for_timeout(200)
            r[f'הכפתור גלוי {w}']=await pf.is_visible('#backup-btn')
            if r[f'הכפתור גלוי {w}']:
                await pf.click('#backup-btn'); await pf.wait_for_timeout(500)
            v=await pf.evaluate("""()=>{const d=(window.__dl||[]).at(-1);if(!d)return null;let j=null;try{j=JSON.parse(d.data)}catch(_){};const nt=document.querySelectorAll('#view li.item').length;return {fn:d.filename,ok:!!j,t:j&&j.tasks.length,c:j&&j.contacts.length,num:j&&j.meta&&('last_num' in j.meta),w:(window.__w||[]).filter(x=>!(x[1]==='meta'&&x[2]==='backup')).length}}""")
            r[f'נשמר קובץ {w}']=bool(v)
            if v:
                r[f'שם הקובץ {w}']=v['fn'].startswith('CRM גיבוי נתונים (') and v['fn'].endswith(').json')
                r[f'JSON תקין עם משימות ואנשי קשר {w}']=v['ok'] and v['t']>0 and v['c']>0 and v['num']
                r[f'לא נכתב כלום למשימות ולאנשי הקשר {w} (חוץ מתאריך הגיבוי, IMP-279)']=v['w']==0
            r[f'בלי שגיאות {w}']=not ef; await pf.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T50 נכשל:',bad)
        res['T50 גיבוי נתונים: קובץ JSON עם כל המשימות ואנשי הקשר, בלי כתיבה לנתונים (IMP-275)']= not bad
        await b.close()
