import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T114 (פער 1 בסקירה): תרגיל שחזור מלא – גיבוי מכלי עם נתונים בכמות אמיתית, שחזור לכלי ריק, והשוואה של כל ערך בכל רשומה.
    # עובר: כל המשימות ואנשי הקשר נכנסו, אין אף שדה שונה או חסר (חוץ מרשימה כתובה של שדות שלא נשמרים בגיבוי), והמונה לא ירד.
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            HH=H.replace('<script>'+STUB,'<script>window.__heavy=1</script><script>'+STUB,1)
            pa,ea=await page(b,HH,w=1400); await pa.evaluate("()=>{window.__dlOn=true}")
            await pa.evaluate("()=>{const m=document.getElementById('more-btn');m&&m.click()}"); await pa.wait_for_timeout(200)
            await pa.evaluate("()=>document.getElementById('backup-btn').click()"); await pa.wait_for_timeout(600)
            raw=await pa.evaluate("()=>{const d=(window.__dl||[]).at(-1);return d?d.data:null}")
            j=json.loads(raw) if raw else None
            r['הגיבוי נוצר']=bool(j) and len(j.get('tasks',[]))>30 and len(j.get('contacts',[]))>20
            HE=H.replace('<script>'+STUB,'<script>window.__emptyDB=1</script><script>'+STUB,1)
            pb,eb=await page(b,HE,w=1400)
            r['הכלי הריק ריק']=await pb.evaluate("()=>document.querySelectorAll('#view li.item').length")==0
            if j:
                await pb.set_input_files('#restore-in',files=[{'name':'b.json','mimeType':'application/json','buffer':raw.encode()}]); await pb.wait_for_timeout(400)
                await pb.click('#rest-go'); await pb.wait_for_timeout(1500)
                SKIP={'files'}  # תוכן קבצים מצורפים לא נשמר בקובץ הגיבוי (נשמר בנפרד בדרייב, IMP-327); מטא-דאטה של הקבצים כן נבדקת למטה
                diffs=[]
                for coll in ('tasks','contacts'):
                    for rec in j[coll]:
                        got=await pb.evaluate("([c,i])=>window.__get(c,i)",[coll,rec['id']])
                        if got is None: diffs.append(coll+':'+rec['id']+' חסר'); continue
                        for k in set(rec)|set(got):
                            if k in SKIP: continue
                            if json.dumps(rec.get(k),sort_keys=True,ensure_ascii=False)!=json.dumps(got.get(k),sort_keys=True,ensure_ascii=False): diffs.append(coll+':'+rec['id']+'.'+k)
                        if 'files' in rec:
                            meta=lambda L:[{x:f.get(x) for x in ('name','size','type')} for f in (L or [])]
                            if meta(rec['files'])!=meta(got.get('files')): diffs.append(coll+':'+rec['id']+'.files(שם/גודל)')
                r['אין הבדל באף ערך ('+str(len(diffs))+')']=not diffs
                if diffs: print('T114 הבדלים:',diffs[:15])
                nn=await pb.evaluate("async()=>{const r=await claude.use('db'); const d=await r.collection('meta').doc('numbers').get(); return d.exists?d.data().last_num:null}")
                r['המונה לא ירד']=isinstance(nn,int) and nn>=int((j.get('meta') or {}).get('last_num') or 0)
            r['אין שגיאות בדף']=not ea and not eb
            bad=[k for k,v in r.items() if not v]
            if bad: print('T114 נכשל:',bad)
            res['T114 תרגיל שחזור: גיבוי מלא לכלי ריק, כל ערך זהה (פער 1)']= not bad
            await b.close()
    except Exception as e:
        print('T114 קרס:',str(e)[:300]); res['T114 תרגיל שחזור: גיבוי מלא לכלי ריק, כל ערך זהה (פער 1)']=False
    # צילום מסך כשבדיקה נכשלת: נשמר בתיקיית tests ועולה עם תוצאות הריצה (demo-and-screenshots), כדי לראות את הכשל ולא רק לקרוא עליו
    async def failshot(pg,name):
        try: await pg.screenshot(path=f'fail_{name}.png')
        except Exception: pass
    async def has(pg,sel): return await pg.locator(sel).count()>0
