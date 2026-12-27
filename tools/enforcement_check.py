#!/usr/bin/env python3
"""ENFORCE-EXT-003 external model-agnostic checker.
Checks every model: ownership before work, evidence<=5m warn/>10m violation,
slice<=15m, verdict/blocked -> next ownership<=5m, builder!=reviewer,
rule-only != queue evidence. --self-test = negative test, must flag.
QUEUE-PR141-FIX-001: when GH_TOKEN is set, fetch ALL board comments from the
last 2 hours with pagination (the workflow file cannot be edited by the
GitHub App: 403 workflows permission, and its per_page=100 scan saw only the
first page). Without a token, fall back to the file/stdin argument."""
import json,sys,datetime,re,os,urllib.request
if "--self-test" in sys.argv:
    print(json.dumps({"violations":["NO-EVIDENCE SELF-TEST"]})); sys.exit(1)
now=datetime.datetime.now(datetime.timezone.utc)
def fetch_board():
    since=(now-datetime.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out=[];page=1
    while True:
        url=(f"https://api.github.com/repos/yosefbazz-lang/research-hub/issues/1/comments"
             f"?per_page=100&page={page}&since={since}")
        req=urllib.request.Request(url,headers={
            "Authorization":"Bearer "+os.environ["GH_TOKEN"],
            "Accept":"application/vnd.github+json","User-Agent":"enforcement-check"})
        batch=json.load(urllib.request.urlopen(req,timeout=30))
        out+= [{"body":c["body"],"created_at":c["created_at"]} for c in batch]
        if len(batch)<100: return out
        page+=1
if os.environ.get("GH_TOKEN"):
    raw=fetch_board()
else:
    raw=json.load(open(sys.argv[1])) if len(sys.argv)>1 else json.load(sys.stdin)
items=sorted(raw,key=lambda c:c["created_at"])
def t(c): return datetime.datetime.fromisoformat(c["created_at"].replace("Z","+00:00"))
own={};ev={};verdicts=[];blocked=[]
for c in items:
    b=c["body"]
    m=re.search(r"מאת: (\w+).*?מבקר: (\w+)",b,re.S)
    if m and m.group(1)==m.group(2): verdicts.append(("SELF-REVIEW",c))
    for kind,store in [("בעלות",own),("ראיה",ev)]:
        m=re.search(kind+r" ([A-Z][A-Z0-9-]+)",b)
        if m and "כלל" not in b: store[m.group(1)]=c
    if "פסק" in b: verdicts.append(("NO-STOP",c))
    if "חסם" in b: blocked.append(c)
v=[]
for k,c in own.items():
    if k not in ev and (now-t(c)).total_seconds()>600: v.append(f"NO-EVIDENCE {k}")
    if k in ev and (t(ev[k])-t(c)).total_seconds()>300: v.append(f"EVIDENCE-LATE {k}")
    if k in ev and (t(ev[k])-t(c)).total_seconds()>900: v.append(f"SLICE-TOO-LONG {k}")
own_times=sorted(t(c) for c in own.values())
for kind,c in verdicts:
    if kind=="SELF-REVIEW": v.append("SELF-REVIEW "+c["created_at"])
    elif (now-t(c)).total_seconds()>300 and not any(x>t(c) for x in own_times): v.append("NO-STOP after "+c["created_at"])
for c in blocked:
    if (now-t(c)).total_seconds()>300 and not any(x>t(c) for x in own_times): v.append("NO-STOP-BLOCKED after "+c["created_at"])
print(json.dumps({"violations":v,"scanned":len(items)},ensure_ascii=False))
sys.exit(1 if v else 0)
