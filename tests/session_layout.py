"""session_layout: חלק מבדיקות tests/test.py ששיחקו סשן דפדפן אחד.

הועבר מ-tests/test.py בלי שינוי בדיקה, שם בדיקה או סדר. test.py נשאר נקודת הכניסה היחידה.
"""

from helpers import page, tab, peek, edit, ftile, csel, cnew, C, R


async def run(b, H, res):
    pg,errs=await page(b,H); await tab(pg,'כל הפתוחות')
    info=await pg.evaluate("""()=>{const L=[...document.querySelectorAll('#view li.item.cardrow')].slice(0,2).map(e=>e.getBoundingClientRect());const u=document.querySelector('#view section.group>ul').getBoundingClientRect();return {h0:L[0].height,w0:L[0].width,uw:u.width,top0:L[0].top+scrollY,top1:L[1].top+scrollY,left1:L[1].left}}""")
    t1=await pg.evaluate("()=>{const u=document.querySelector('#view section.group>ul');const L=[...u.querySelectorAll(':scope>li.cardrow')];return {tiles:L.length>0&&L.every(li=>li.classList.contains('tile')),strip:document.querySelectorAll('#view section.group .tstrip,#view section.group .tarea').length,cols:getComputedStyle(u).gridTemplateColumns.split(' ').length,w:Math.max(...L.map(li=>li.getBoundingClientRect().width))}}")
    res['T1 (IMP-340, החליף את IMP-266) ברשימה אריחים קטנים, בלי לשוניות; כמה בשורה']= t1['tiles'] and t1['strip']==0 and t1['cols']>=3 and t1['w']<=420
    await peek(pg); r0=await pg.evaluate(R,'#view section.group li.item.cardrow')
    res['T1b (IMP-340) לחיצה על אריח פותחת חלון עם הכרטיס המלא, והאריח לא גדל']= await pg.locator('#view .twin.tpeek '+C[11:]).count()==1 and bool(r0) and abs((r0[3]-r0[1])-(info['h0']))<1
    card=await pg.evaluate(R,C); btn=await pg.evaluate(R,C+' .foldbtn.fa')
    await pg.locator(C+' .foldbtn.fa').first.click(); await pg.wait_for_timeout(300)
    pan=await pg.evaluate(R,C+' .cpanel'); card2=await pg.evaluate(R,C); btn2=await pg.evaluate(R,C+' .foldbtn.fa')
    n2=await pg.evaluate("()=>{const e=[...document.querySelectorAll('#view li.item.cardrow')][1].getBoundingClientRect();return [e.left,e.top+scrollY]}")
    res['T2 "פעולות" נפתח בתוך הכרטיס, מתחת לכפתור']= bool(pan) and pan[0]>=card2[0]-1 and pan[2]<=card2[2]+1 and pan[1]>=btn2[3]-1
    res['T3 הכפתור והכרטיס שלידו לא זזו']= abs(btn[1]-btn2[1])<1 and abs(n2[1]-info['top1'])<1 and abs(n2[0]-info['left1'])<1
    await pg.locator(C+' .foldbtn.fa').first.click(); await pg.wait_for_timeout(200)
    await pg.locator(C+' .foldbtn.fc').first.click(); await pg.wait_for_timeout(300)
    pan=await pg.evaluate(R,C+' .cpanel'); card2=await pg.evaluate(R,C)
    res['T4 "אנשי קשר" נפתח בתוך הכרטיס']= bool(pan) and pan[0]>=card2[0]-1 and pan[2]<=card2[2]+1
    await pg.locator(C+' .ttab.fn').first.click(); await pg.wait_for_timeout(200)  # IMP-265: חוזרים ללשונית "הצעד הבא"
    await pg.locator(C+' .bopen').first.click(); await pg.wait_for_timeout(400)
    o=await pg.evaluate("()=>{const li=document.querySelector('#view .twin-box li.item.editing');if(!li)return 0;const u=li.closest('.twin-box').getBoundingClientRect();return li.getBoundingClientRect().width/u.width}")
    res['T5 משימה פתוחה ממלאת את החלון (מאז IMP-253: בחלון, לא ברשימה)']= o>0.97
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    ov=await pg.evaluate("()=>[...document.querySelectorAll('#view li.item.cardrow *')].filter(e=>{const r=e.getBoundingClientRect(),c=e.closest('li').getBoundingClientRect();return r.width&&(r.right>c.right+2||r.left<c.left-2)}).length")
    res['T6 שום דבר לא חורג מהכרטיס (1400)']= ov==0
    await pg.screenshot(path='t_wide.png')
    pg2,e2=await page(b,H,w=520); await tab(pg2,'כל הפתוחות')
    ov=await pg2.evaluate("()=>{const L=[...document.querySelectorAll('#view li.item.cardrow')];const bad=L.flatMap(li=>[...li.querySelectorAll('*')].filter(e=>!e.closest('.tstrip')).filter(e=>{const r=e.getBoundingClientRect(),c=li.getBoundingClientRect();return r.width&&(r.right>c.right+2||r.left<c.left-2)}));return [L.length,bad.length,document.documentElement.scrollWidth<=innerWidth+1]}")
    res['T7 מסך צר: אריחים בלי חריגה']= ov[0]>0 and ov[1]==0 and ov[2]
    await pg2.screenshot(path='t_narrow.png')
    await tab(pg,'להיום'); res['T8 גם בלשונית "להיום" – רשת']= await pg.evaluate("()=>{const u=document.querySelector('#view section.group>ul:has(>li.cardrow)');return !!u&&getComputedStyle(u).display==='grid'}")
    await tab(pg,'מה מחכה לך'); res['T9 המסך הראשון בלי שינוי']= await pg.evaluate("()=>document.querySelectorAll('.bcards .bcard').length>0")
    res['T10 בלי שגיאות']= not errs and not e2
    pg3,e3=await page(b,H); await tab(pg3,'כל הפתוחות')
    await peek(pg3); sz=await pg3.evaluate("()=>[...document.querySelectorAll('#view .twin li.item.cardrow')].map(li=>[...li.querySelectorAll('.tstrip>.ttab')].map(x=>Math.round(x.getBoundingClientRect().top)))")
    res['T11 (IMP-265) שש לשוניות בכרטיס שבחלון (הצעד הבא + חמש), באותה שורה']= bool(sz) and all(len(x)==6 and len(set(x))==1 for x in sz)
    res['T12 אין שורת קישורים בכרטיס סגור']= await pg3.evaluate("()=>![...document.querySelectorAll('#view li.item.cardrow .links')].some(d=>d.offsetParent)")
    if await pg3.locator(C+' .foldbtn.fl').count():
        await pg3.locator(C+' .foldbtn.fl').first.click(); await pg3.wait_for_timeout(200)
        await pg3.locator(C+' .lkbox .addmenu-btn').first.click(); await pg3.wait_for_timeout(150)
        await pg3.locator('.addpop-item:has-text("קישור חדש")').first.click(); await pg3.wait_for_timeout(150)
        await pg3.fill('[id^=clk-title-]','בדיקה'); await pg3.fill('[id^=clk-url-]','example.org'); await pg3.press('[id^=clk-url-]','Enter'); await pg3.wait_for_timeout(300)
        res['T13 הוספת קישור חדש מהכרטיס נשמרת']= 'https://example.org/' in await pg3.evaluate("()=>[...document.querySelectorAll('#view .twin li.cardrow .lkbox .lnk')].map(a=>a.href)")
        await pg3.locator('#view .twin .tw-x').click(); await pg3.wait_for_timeout(200); await peek(pg3,nth=1)
        await pg3.locator(C+' .foldbtn.fr').click(); await pg3.wait_for_timeout(200)
        await pg3.locator(C+' .crbox .addmenu-btn').first.click(); await pg3.wait_for_timeout(150)
        await pg3.locator('.addpop-item:has-text("משימה קיימת")').first.click(); await pg3.wait_for_timeout(150)
        await pg3.keyboard.type('ארנונה'); await pg3.keyboard.press('Enter'); await pg3.wait_for_timeout(300)
        res['T14 קישור למשימה קיימת מהכרטיס נשמר']= await pg3.evaluate("()=>[...document.querySelectorAll('#view .twin li.cardrow .crbox .rel-go')].some(b=>b.textContent.includes('ארנונה'))")
    else: res['T13 הוספת קישור חדש מהכרטיס נשמרת']=False; res['T14 קישור למשימה קיימת מהכרטיס נשמר']=False
    res['T15 בלי שגיאות (כפתורים חדשים)']= not e3
    pg4,e4=await page(b,H); await tab(pg4,'כל הפתוחות'); seq=[]; await peek(pg4)
    for c in ['fa','fc','fl','fr','ff']:
        await pg4.locator(C+' .foldbtn.'+c).first.click(); await pg4.wait_for_timeout(200)
        seq.append(await pg4.evaluate("()=>[...document.querySelectorAll('#view .twin li.item.cardrow')][0].querySelectorAll('.foldbtn[aria-expanded=true]').length"))
    res['T16 רק דבר אחד פתוח בכל משימה']= seq==[1,1,1,1,1] and not e4
