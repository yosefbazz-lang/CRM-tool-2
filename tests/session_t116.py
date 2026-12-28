import asyncio,os,sys,json,tempfile
from playwright.async_api import async_playwright
from helpers import html,page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    async def has(pg,sel): return await pg.locator(sel).count()>0
    # T116 (היזם 16/12/2026: "יש טקסט מתחת הרשימה הנפתחת"): כל רשימה נפתחת – למעלה מכל מה שמתחתיה, על כל השטח שלה, עם רקע אטום.
    # הבדיקה דוגמת 49 נקודות בתוך הרשימה ובודקת שהרכיב העליון בכל נקודה שייך לרשימה. שמות שדות (תוויות) לא מקבלים לחיצות (pointer-events:none),
    # ולכן לפני הדגימה כל הרכיבים מקבלים לחיצות – אחרת תווית שמצוירת מעל הרשימה לא הייתה נתפסת. בחלון העריכה ובכרטיס איש קשר, במחשב ובטלפון.
    # חלון העריכה נפתח כמו אצל המשתמש: "כל הפתוחות" ← "פתח" באריח הראשון. כשרשימה מכוסה – צילום מסך שלה.
    TOP=r"""(sel)=>{const p=document.querySelector(sel); if(!p) return 'הרשימה לא נפתחה';
      const bg=getComputedStyle(p).backgroundColor, m=bg.match(/rgba?\(([^)]+)\)/), a=m?(m[1].split(',').length<4?1:parseFloat(m[1].split(',')[3])):0;
      if(a<1) return 'רקע לא אטום: '+bg;
      const rad=parseFloat(getComputedStyle(p).borderTopLeftRadius)||0, ins=3+Math.ceil(rad*0.3); /* הפינות המעוגלות: נקודה 3px מהפינה של עיגול ברדיוס 10 נופלת על קו העיגול עצמו, ו-Chrome מחזיר את מה שמתחת. מרחיקים מהפינה לפי הרדיוס */
      const r=p.getBoundingClientRect(), x0=Math.max(r.left,0)+ins, x1=Math.min(r.right,innerWidth)-ins, y0=Math.max(r.top,0)+ins, y1=Math.min(r.bottom,innerHeight)-ins;
      if(x1<=x0||y1<=y0) return 'הרשימה מחוץ למסך';
      const st=document.createElement('style'); st.textContent='*{pointer-events:auto!important}'; document.head.append(st);
      const bad=[]; for(let i=0;i<=6;i++) for(let j=0;j<=6;j++){const e=document.elementFromPoint(x0+(x1-x0)*i/6,y0+(y1-y0)*j/6); if(!e||!p.contains(e)) bad.push(e?(e.tagName+'.'+String(e.className||'')+' '+String(e.textContent||'').trim().slice(0,20)):'כלום')}
      const chain=n=>{const o=[];for(let x=n;x&&x!==document.documentElement;x=x.parentElement){const c=getComputedStyle(x);if(c.zIndex!=='auto'||c.position==='fixed'||c.position==='sticky'||c.transform!=='none'||c.contain!=='none'||c.isolation==='isolate')o.push(x.tagName+'.'+String(x.className||'').trim().split(/\s+/).slice(0,2).join('.')+'['+c.position+' z'+c.zIndex+']')}return o.slice(0,5).join('<')};
      let why=''; if(bad.length){for(let i=0;i<=6&&!why;i++)for(let j=0;j<=6&&!why;j++){const x=x0+(x1-x0)*i/6,y=y0+(y1-y0)*j/6,e=document.elementFromPoint(x,y);if(e&&!p.contains(e))why=' @'+Math.round(x)+','+Math.round(y)+' רשימה '+Math.round(r.left)+','+Math.round(r.top)+','+Math.round(r.width)+'x'+Math.round(r.height)+' מסך '+innerWidth+'x'+innerHeight+' | מעל: '+chain(e)+' | הרשימה: '+chain(p)}}
      st.remove(); return bad.length?'מכוסה ב-'+bad.length+' נקודות: '+[...new Set(bad)].slice(0,3).join(' | ')+why:''}"""
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(); r={}
            for w in (1400,390):
                pg,eq=await page(b,H,w=w)
                async def chk(nm,sel):
                    v=await pg.evaluate(TOP,sel); r[f'{w}: {nm}{(" – "+v) if v else ""}']=not v
                    if v and v!='הרשימה לא נפתחה': await failshot(pg,f'T116_{w}_{len(r)}')
                await tab(pg,'כל הפתוחות')
                await edit(pg,'#view section.group li.item.cardrow.tile'); await pg.wait_for_timeout(600)
                r[f'{w}: חלון העריכה נפתח']=await has(pg,'.twin .vsrow')
                for nm,btn,pop in (('חלון העריכה, "מול מי"','.twin .vsrow .fdd-btn','.twin .vsrow .fdd-pop'),('חלון העריכה, "עבור מי"','.twin .forpick .fdd-btn','.twin .forpick .fdd-pop')):
                    if await has(pg,btn): await pg.click(btn); await pg.wait_for_timeout(250)
                    await chk(nm,pop)
                    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(150)
                if await has(pg,'.twin .efold .foldbtn.fc'): await pg.click('.twin .efold .foldbtn.fc'); await pg.wait_for_timeout(250)
                if await has(pg,'.twin .ctside.ed .ct-add'): await pg.click('.twin .ctside.ed .ct-add'); await pg.wait_for_timeout(200)
                await chk('חלון העריכה, "＋ הוסף" באנשי קשר','.twin .ctside.ed .addpop')
                if await has(pg,'.twin .ctside.ed .addpop button:has-text("שייך איש קשר קיים")'):
                    await pg.click('.twin .ctside.ed .addpop button:has-text("שייך איש קשר קיים")'); await pg.wait_for_timeout(250)
                await chk('חלון העריכה, רשימת אנשי הקשר לשיוך','.twin .ctside.ed .addpop')
                await pg.keyboard.press('Escape'); await pg.wait_for_timeout(150)
                await pg.evaluate("()=>{const x=document.querySelector('#view .twin .tw-x');if(x)x.click()}"); await pg.wait_for_timeout(250)
                await pg.evaluate("()=>{const x=document.querySelector('.xask .xa-drop');if(x)x.click()}"); await pg.wait_for_timeout(200)
                await tab(pg,'אנשי קשר'); await csel(pg,'c2')
                if not await has(pg,'#view #ccard-c2 .ct-tadd'):
                    await pg.click('#view #ccard-c2 .foldbtn.ft'); await pg.wait_for_timeout(250)
                await pg.click('#view #ccard-c2 .ct-tadd'); await pg.wait_for_timeout(200)
                await chk('כרטיס איש קשר, "＋ הוסף"','#view #ccard-c2 .addpop')
                r[f'{w}: בלי שגיאות']=not eq; await pg.close()
            bad=[k for k,v in r.items() if not v]
            if bad: print('T116 נכשל:',bad)
            res['T116 כל רשימה נפתחת מעל מה שמתחתיה, עם רקע אטום (בלי טקסט שחודר)']= not bad
            await b.close()
    except Exception as e:
        print('T116 קרס:',str(e)[:400]); res['T116 כל רשימה נפתחת מעל מה שמתחתיה, עם רקע אטום (בלי טקסט שחודר)']=False
