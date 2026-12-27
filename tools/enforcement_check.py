#!/usr/bin/env python3
"""ENFORCE-EXT-002: external, model-agnostic. Input JSON comments [{body,created_at}].
Checks: ownership>10m no evidence; evidence>15m after ownership (slice too long);
verdict with no later ownership within 5m (no-stop/continue); blocked with no later ownership (no-stop);
rule-only evidence does not count as queue progress."""
import json,sys,datetime,re
now=datetime.datetime.now(datetime.timezone.utc)
items=sorted(json.load(sys.stdin),key=lambda c:c["created_at"])
def t(c): return datetime.datetime.fromisoformat(c["created_at"].replace("Z","+00:00"))
own={};ev={};verdicts=[];blocked=[]
for c in items:
 for kind,store in [("בעלות",own),("ראיה",ev)]:
  m=re.search(kind+r" ([A-Z][A-Z0-9-]+)",c["body"])
  if m and "כלל" not in c["body"]: store[m.group(1)]=c
 if "פסק" in c["body"]: verdicts.append(c)
 if "חסם" in c["body"]: blocked.append(c)
v=[]
for k,c in own.items():
 if k not in ev and (now-t(c)).total_seconds()>600: v.append(f"NO-EVIDENCE {k}")
 if k in ev and (t(ev[k])-t(c)).total_seconds()>900: v.append(f"SLICE-TOO-LONG {k}")
own_times=sorted(t(c) for c in own.values())
for c in verdicts+blocked:
 if (now-t(c)).total_seconds()>300 and not any(x>t(c) for x in own_times): v.append("NO-STOP after "+c["created_at"])
print(json.dumps({"violations":v},ensure_ascii=False))
sys.exit(1 if v else 0)
