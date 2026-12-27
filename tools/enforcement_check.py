#!/usr/bin/env python3
"""External enforcement: flag ownership older than 10m without evidence. Input: JSON list {id,body,created_at}. No model involved."""
import json,sys,datetime,re
now=datetime.datetime.now(datetime.timezone.utc)
items=json.load(sys.stdin)
own={};ev=set()
for c in items:
 m=re.search(r"בעלות ([A-Z][A-Z0-9-]+)",c["body"])
 if m: own[m.group(1)]=c
 m=re.search(r"ראיה ([A-Z][A-Z0-9-]+)",c["body"])
 if m: ev.add(m.group(1))
bad=[]
for k,c in own.items():
 t=datetime.datetime.fromisoformat(c["created_at"].replace("Z","+00:00"))
 if k not in ev and (now-t).total_seconds()>600: bad.append(k)
print(json.dumps({"violations":bad}))
sys.exit(1 if bad else 0)
