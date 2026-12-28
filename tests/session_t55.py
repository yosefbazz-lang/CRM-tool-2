import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T55 (IMP-281, ביקורת GPT 1.4): "➕ משימה קשורה חדשה" – אם המשימה החדשה לא נשמרה, הקישור אליה יורד מהמשימה המקורית; אם נשמרה – נשאר
    async with async_playwright() as p:
        b=await p.chromium.launch(); r={}
        for fail in [True,False]:
            pg,eq=await page(b,H,w=1400); await tab(pg,'כל הפתוחות')
            await edit(pg,'#task-t2',0); await pg.wait_for_timeout(500)
            await pg.locator('.twin .efold .foldbtn.fr').click(); await pg.wait_for_timeout(300)
            ad=pg.locator('.twin .efold .cbox .addmenu-btn, .twin .efold .cbox button:has-text("הוסף")').first
            if await ad.count(): await ad.click(); await pg.wait_for_timeout(200)
            await pg.locator('#newrel-open').click(); await pg.wait_for_timeout(300)
            await pg.fill('#newrel-text','בדיקה קשורה')
            if fail: await pg.evaluate("()=>{window.__failSet=(n,id,d)=>n==='tasks'&&d&&d.text==='בדיקה קשורה'}")
            await pg.click('#newrel-go'); await pg.wait_for_timeout(900)
            st=await pg.evaluate("""()=>{const W=window.__w||[];const created=W.filter(x=>x[0]==='set'&&x[1]==='tasks').map(x=>x[2]);const ups=W.filter(x=>x[0]==='update'&&x[2]==='t2'&&x[3].related);const last=ups.at(-1);return {rel:last?last[3].related:null,created,notes:last?String(last[3].notes||'').split('\\n').at(-1):''}}""")
            if fail: r['כשל: הקישור הוסר ונרשם']=st['rel'] is not None and all(x in st['created'] or x.startswith('t') for x in st['rel']) and 'לא נשמרה' in st['notes']
            else: r['הצלחה: הקישור נשאר']=bool(st['rel']) and any(x in st['created'] for x in st['rel'])
            r[f'בלי שגיאות {fail}']=not eq; await pg.close()
        bad=[k for k,v in r.items() if not v]
        if bad: print('T55 נכשל:',bad)
        res['T55 משימה קשורה שלא נשמרה – הקישור אליה יורד מהמשימה המקורית (IMP-281)']= not bad
        await b.close()
