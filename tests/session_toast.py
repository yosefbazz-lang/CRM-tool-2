"""session_toast: חלק מבדיקות tests/test.py ששיחקו סשן דפדפן אחד.

הועבר מ-tests/test.py בלי שינוי בדיקה, שם בדיקה או סדר. test.py נשאר נקודת הכניסה היחידה.
"""

from helpers import page, tab, peek, edit, ftile, csel, cnew, C, R


async def run(b, H, res):
    r31={}
    GEO="""(s)=>{const t=document.getElementById('toast');if(t.hidden)return null;const a=t.firstElementChild.getBoundingClientRect();return {near:t.classList.contains('near'),l:a.left,r:a.right,t:a.top,b:a.bottom,ih:innerHeight}}"""
    def nearok(g,bt):
        if not g or not g['near']: return False
        inter= not (g['r']<bt[0] or g['l']>bt[2] or g['b']<bt[1] or g['t']>bt[3])
        gap= g['t']-bt[3] if g['t']>=bt[1] else bt[1]-g['b']
        cx=(bt[0]+bt[2])/2
        return (not inter) and 0<=gap<=24 and g['l']-1<=cx<=g['r']+1 and g['t']>=0 and g['b']<=g['ih']
    for w in (400,1400):
        pq,eq=await page(b,H,w=w); await tab(pq,'כל הפתוחות')
        idx=await ftile(pq,'fl'); await peek(pq,nth=idx)
        await pq.locator(C+' .foldbtn.fl').click(); await pq.wait_for_timeout(200)
        d=pq.locator(C+' .lkdel').first
        await d.scroll_into_view_if_needed(); bt=await d.evaluate("e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}")
        await d.click(); await pq.wait_for_timeout(300); g=await pq.evaluate(GEO)
        r31[f'trash_{w}']=nearok(g,bt)
        if not r31[f'trash_{w}']: print('T31',w,bt,g)
        idx=await ftile(pq,'fc'); await peek(pq,nth=idx)
        await pq.locator(C+' .foldbtn.fc').click(); await pq.wait_for_timeout(200)
        x=pq.locator(C+' .cpanel .lx[aria-label^="הסר את"]').first
        await x.scroll_into_view_if_needed(); bt=await x.evaluate("e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}")
        await x.click(); await pq.wait_for_timeout(300); g=await pq.evaluate(GEO)
        r31[f'contact_{w}']=nearok(g,bt) and 'הוסר' in await pq.inner_text('#toast-msg')
        if not r31[f'contact_{w}']: print('T31c',w,bt,g)
        await pq.wait_for_timeout(7300)
        g=await pq.evaluate("()=>{const t=document.getElementById('toast');return t.hidden&&!t.classList.contains('near')&&!t.getAttribute('style')}")
        r31[f'reset_{w}']= g is True
        idx=await ftile(pq,'fl'); await peek(pq,nth=idx)
        if not await pq.locator(C+' .lkdel').count():
            await pq.locator(C+' .foldbtn.fl').click(); await pq.wait_for_timeout(200)
        d=pq.locator(C+' .lkdel').first
        yb=await d.evaluate("e=>e.getBoundingClientRect().bottom"); hv=max(400,int(yb)+24); await pq.set_viewport_size({'width':w,'height':hv}); await pq.wait_for_timeout(150)
        # IMP-340: הכרטיס בחלון – מזיזים את החלון כך שהכפתור 24 פיקסלים מתחתית המסך (במקום גלילת הדף)
        await d.evaluate("(e,hv)=>{const r=e.getBoundingClientRect(),dl=hv-24-r.bottom;if(dl>0){const x=e.closest('.twin-box');x.style.top=(x.getBoundingClientRect().top+dl)+'px'}}",hv); await pq.wait_for_timeout(150)
        bt=await d.evaluate("e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}")
        await d.click(); await pq.wait_for_timeout(300); g=await pq.evaluate(GEO)
        r31[f'up_{w}']=nearok(g,bt) and g['b']<=bt[1] and await pq.evaluate("()=>document.getElementById('toast').classList.contains('up')")
        if not r31[f'up_{w}']: print('T31u',w,bt,g)
        r31[f'err_{w}']=not eq
    bad=[k for k,v in r31.items() if not v]
    if bad: print('T31 נכשל:',bad)
    res['T31 ההודעה מופיעה ליד הכפתור שנלחץ (פח, ניתוק איש קשר), לא מכסה אותו; מעליו כשאין מקום למטה; נעלמת ומתאפסת (טלפון ומחשב)']= not bad
    # T32 (Issue #1): משימה פתוחה – בחלון מעל הרשימה; הדף לא זז, הכרטיס נשאר במקומו; X / Escape / "שמור" סוגרים; הודעה מעל החלון
    r32={}
    TOP="(s)=>{const e=document.querySelector(s);if(!e)return false;const r=e.getBoundingClientRect();const p=document.elementFromPoint(r.left+r.width/2,r.top+Math.min(r.height/2,20));return !!p&&(p===e||e.contains(p))}"
    for w in (400,1400):
        pw,ew=await page(b,H,w=w); await tab(pw,'כל הפתוחות')
        await pw.evaluate("scrollTo(0,500)"); await pw.wait_for_timeout(200)
        n0=await pw.evaluate("document.querySelectorAll('#view section.group li.item.cardrow').length")
        op=pw.locator('#view section.group li.item.cardrow .ccat').nth(2); await op.scroll_into_view_if_needed(); await pw.wait_for_timeout(200)
        y0=await pw.evaluate('scrollY'); b0=await op.bounding_box()
        await op.evaluate('e=>e.click()'); await pw.wait_for_timeout(300); await pw.evaluate("()=>document.querySelector('#view .twin .bopen').click()"); await pw.wait_for_timeout(400)  # 291: האריח פותח חלון, ושם "פתיחה ←" (לחיצה כמו של משתמש, בלי הגלילה האוטומטית של Playwright)
        g=await pw.evaluate("()=>({win:!!document.querySelector('#view .twin .twin-box li.item.editing'),y:scrollY,n:document.querySelectorAll('#view section.group li.item.cardrow').length,ph:document.querySelectorAll('#view section.group li.twin-ph').length,ids:document.querySelectorAll('[id^=task-]').length===new Set([...document.querySelectorAll('[id^=task-]')].map(e=>e.id)).size})")
        r32[f'open_{w}']=g['win'] and g['y']==y0 and g['n']==n0 and g['ph']==1 and g['ids'] and await pw.evaluate(TOP,'.twin-box')
        if not r32[f'open_{w}']: print('T32o',w,y0,g)
        b1=await op.bounding_box(); r32[f'still_{w}']=abs(b1['y']-b0['y'])<1
        x=pw.locator('.twin li.editing .nt-del').first; await x.scroll_into_view_if_needed(); await x.click(); await pw.wait_for_timeout(300)
        r32[f'toast_{w}']=await pw.evaluate(TOP,'#toast:not([hidden])') and await pw.evaluate('scrollY')==y0
        await pw.keyboard.press('Escape'); await pw.wait_for_timeout(300)
        if await pw.locator('.xask .xa-drop').count(): await pw.locator('.xask .xa-drop').first.click(); await pw.wait_for_timeout(300)
        g=await pw.evaluate("()=>({win:!!document.querySelector('#view .twin'),y:scrollY,lock:document.documentElement.classList.contains('twin-on')})")
        r32[f'esc_{w}']=(not g['win']) and (not g['lock']) and g['y']==y0
        await op.evaluate('e=>e.click()'); await pw.wait_for_timeout(300); await pw.evaluate("()=>document.querySelector('#view .twin .bopen').click()"); await pw.wait_for_timeout(400)  # 291: האריח פותח חלון, ושם "פתיחה ←" (לחיצה כמו של משתמש, בלי הגלילה האוטומטית של Playwright)
        await pw.fill('.twin #edit-text','בדיקה T32'); await pw.locator('.twin .ebar .btn.primary').click(); await pw.wait_for_timeout(400)
        g=await pw.evaluate("()=>({win:!!document.querySelector('#view .twin'),y:scrollY,w:JSON.stringify(window.__w||[])})")
        r32[f'save_{w}']=(not g['win']) and abs(g['y']-y0)<=30 and 'בדיקה T32' in g['w']  # הכרטיס שנשמר יכול להתקצר (שם קצר יותר) – הדפדפן מיישר עד כמה נקודות
        if not r32[f'save_{w}']: print('T32s',w,y0,g['win'],g['y'],'בדיקה T32' in g['w'])
        r32[f'err_{w}']=not ew
    bad=[k for k,v in r32.items() if not v]
    if bad: print('T32 נכשל:',bad)
    res['T32 משימה פתוחה נפתחת בחלון מעל הרשימה: הדף לא זז, הכרטיס נשאר במקומו, Escape ו"שמור" סוגרים וחוזרים לאותו מקום, הודעה נראית מעל החלון (טלפון ומחשב)']= not bad
