import asyncio
from playwright.async_api import async_playwright
from helpers import page, tab, edit, csel, cnew, peek, ftile, STUB, C, R

async def run(H,res):
    # T67 (IMP-294): רישום הגרסה תואם – APP_VERSION, כרטיס העבודה, CHANGED / CHANGED_S, שורת IMP- ביומן, "המזהים הגבוהים" לכל סוג מזהה
    if True:
        import re as _re
        r={}
        v=_re.search(r"const APP_VERSION=(\d+);",H); v=int(v.group(1)) if v else -1
        ch=_re.search(r"const CHANGED=\{(\d+):",H); cs=_re.search(r"const CHANGED_S=\{(\d+):'S-(\d+)'\}",H)
        r['CHANGED של הגרסה הזו']=bool(ch) and int(ch.group(1))==v
        r['CHANGED_S של הגרסה הזו']=bool(cs) and int(cs.group(1))==v
        imp=int(cs.group(2)) if cs else -1
        r['שורת IMP- ביומן עם מספר הגרסה']=bool(_re.search(r"\| IMP-%d \|[^\n]*גרסה %d"%(imp,v),H))
        r['IMP- הגבוה ביומן = של הגרסה']=max(int(x) for x in _re.findall(r"\| IMP-(\d+) \|",H))==imp
        r['הגרסה בכרטיס העבודה']=bool(_re.search(r"הקובץ הזה: גרסה %d \(APP_VERSION\)"%v,H))
        hi=_re.search(r"המזהים הגבוהים שכבר ניתנו: ([^\n]*)\.",H)
        lst=dict((a,int(b)) for a,b in _re.findall(r"([A-Z]+)-(\d+)",hi.group(1))) if hi else {}
        c=_re.search(r"const CIDS=\[(.*?)\n\];",H,_re.S); bl=_re.search(r"const BYLABEL=\[(.*?)\n\];",H,_re.S)
        used={}
        for a,b in _re.findall(r"'([A-Z]{3})-(\d+)'",(c.group(1) if c else '')+(bl.group(1) if bl else '')): used[a]=max(used.get(a,0),int(b))
        bad_hi={k:(used[k],lst.get(k)) for k in used if lst.get(k)!=used[k]}
        if bad_hi: print('T67 המזהים הגבוהים (בפועל, כתוב):',bad_hi)
        r['המזהים הגבוהים']=bool(used) and not bad_hi and lst.get('IMP')==imp
        bad=[k for k,x in r.items() if not x]
        if bad: print('T67 נכשל:',bad)
        res['T67 רישום הגרסה: מספר הגרסה, היומן והמזהים הגבוהים תואמים (IMP-294)']= not bad
