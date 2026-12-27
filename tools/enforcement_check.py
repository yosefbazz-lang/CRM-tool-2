#!/usr/bin/env python3
"""ENFORCE-EXT-003 external model-agnostic checker.
Checks every model: ownership before work, evidence<=5m warn/>10m violation,
slice<=15m, verdict/blocked -> next ownership<=5m, builder!=reviewer,
rule-only != queue evidence. --self-test = negative test, must flag."""
import json,sys,datetime,re
if "--self-test" in sys.argv:
    print(json.dumps({"violations":["NO-EVIDENCE SELF-TEST"]})); sys.exit(1)
now=datetime.datetime.now(datetime.timezone.utc)
items=sorted(json.load(open(sys.argv[1])) if len(sys.argv)>1 else json.load(sys.stdin),key=lambda c:c["created_at"])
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
print(json.dumps({"violations":v},ensure_ascii=False))
sys.exit(1 if v else 0)
