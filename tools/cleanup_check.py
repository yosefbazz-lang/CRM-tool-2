#!/usr/bin/env python3
"""Cleanup marking only. No deletion. Yellow >3d, red >10d, dedupe report."""
import argparse, json, sys
from datetime import datetime, timezone

PROTECTED = {"tests/protected.json", "src/js/01-store.js"}
BOARDS = {1, 14, 21}
def load_config(path="tools/cleanup_config.json"):
    import pathlib
    try:
        return json.loads(pathlib.Path(path).read_text())
    except Exception:
        return {"yellow_days":3,"red_days":10,"protected":sorted(PROTECTED),"report_issue":14,"delete_enabled":False,"dry_run":True}

def age_days(updated_at, now):
    dt = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
    return (now - dt).total_seconds() / 86400

def classify(item, now, yellow=3, red=10):
    path = item.get("path", "")
    if path in PROTECTED or item.get("protected") or item.get("number") in BOARDS:
        return None
    if not item.get("updated_at"):
        return None
    age = age_days(item["updated_at"], now)
    if age > red:
        return "red"
    if age > yellow:
        return "yellow"
    return None

def dedupe_key(repo, date):
    return f"cleanup:{repo}:{date}"

def report(items, now, repo="CRM-tool-2", existing_keys=()):
    key = dedupe_key(repo, now.date().isoformat())
    if key in existing_keys:
        return {"dedupe_key": key, "duplicate": True, "marked": []}
    marked = []
    for it in items:
        level = classify(it, now)
        if level:
            marked.append({**it, "level": level})
    return {"dedupe_key": key, "duplicate": False, "marked": marked}

def delete(items, approved=False):
    if not approved:
        raise SystemExit("delete blocked: no approval")
    raise SystemExit("delete not implemented: marking only")

def normalize(payload):
    """Accept {pull_requests:[],issues:[],branches:[]} or list."""
    if isinstance(payload, list):
        return payload
    items=[]
    for kind in ("pull_requests","issues","branches"):
        for it in payload.get(kind,[]):
            x=dict(it); x.setdefault("kind",{"pull_requests":"pull_request","issues":"issue","branches":"branch"}[kind]); x.setdefault("updated_at", x.get("pushed_at") or x.get("created_at") or ((x.get("commit") or {}).get("committer") or {}).get("date") or ((x.get("commit") or {}).get("author") or {}).get("date")); items.append(x)
    return items

def markdown_report(items, now, repo="CRM-tool-2", existing_comments=()):
    r=report(items,now,repo,existing_keys=[c for c in existing_comments if isinstance(c,str)])
    # existing_comments may contain bodies containing dedupe key
    if any(r["dedupe_key"] in str(c) for c in existing_comments):
        return f"<!-- {r['dedupe_key']} -->\nDUPLICATE: skip posting\n"
    lines=[f"<!-- {r['dedupe_key']} -->",f"## Cleanup marking {repo} {now.date()}",f"dedupe: {r['dedupe_key']}"]
    for m in r["marked"]:
        lines.append(f"- {m['level']}: {m.get('kind','item')} {m.get('number',m.get('id',m.get('name','')))} {m.get('title','')} updated {m.get('updated_at')}")
    if not r["marked"]:
        lines.append("- none")
    return "\n".join(lines)+"\n"

def weekly_report(items, now, repo="CRM-tool-2", existing_comments=()):
    # one concentrated weekly report, dedupe by ISO week
    key=f"cleanup-weekly:{repo}:{now.isocalendar().year}-W{now.isocalendar().week:02d}"
    if any(key in str(c) for c in existing_comments):
        return f"<!-- {key} -->\nDUPLICATE: skip posting\n"
    r=report(items,now,repo)
    lines=[f"<!-- {key} -->",f"## Cleanup weekly {repo}",f"dedupe: {key}"]
    lines += [f"- {m['level']}: {m.get('kind','item')} {m.get('number',m.get('id',m.get('name','')))}" for m in r["marked"]] or ["- none"]
    return "\n".join(lines)+"\n"

def self_test():
    now = datetime(2026, 12, 28, tzinfo=timezone.utc)
    items = [
        {"id": "4d", "updated_at": "2026-12-24T00:00:00Z"},
        {"id": "1d", "updated_at": "2026-12-27T00:00:00Z"},
        {"id": "11d", "updated_at": "2026-12-17T00:00:00Z"},
        {"id": "prot", "path": "tests/protected.json", "updated_at": "2026-12-01T00:00:00Z"},
    ]
    r = report(items, now)
    levels = {m["id"]: m["level"] for m in r["marked"]}
    assert levels == {"4d": "yellow", "11d": "red"}, levels
    assert report(items, now, existing_keys=[r["dedupe_key"]])["duplicate"] is True
    try:
        delete(items, approved=False)
        raise AssertionError("delete should block")
    except SystemExit as e:
        assert "blocked" in str(e)
    payload={"pull_requests":[{"number":101,"title":"old","updated_at":"2026-12-24T00:00:00Z"}],"issues":[{"number":2,"title":"older","updated_at":"2026-12-17T00:00:00Z"}],"branches":[{"name":"fresh","commit":{"committer":{"date":"2026-12-27T00:00:00Z"}}},{"name":"oldbranch","commit":{"committer":{"date":"2026-12-17T00:00:00Z"}}}]}
    md=markdown_report(normalize(payload),now)
    assert "yellow: pull_request 101" in md and "red: issue 2" in md and "fresh" not in md and "red: branch oldbranch" in md
    assert "DUPLICATE: skip posting" in markdown_report(normalize(payload),now,existing_comments=[md])
    assert classify({"number":14,"updated_at":"2026-12-01T00:00:00Z"},now) is None
    assert classify({"id":"nodate"},now) is None
    assert load_config()["dry_run"] is True and load_config()["report_issue"]==14
    assert "DUPLICATE: skip posting" in weekly_report(normalize(payload),now,existing_comments=[weekly_report(normalize(payload),now)])
    print("cleanup self-test ok: 4d yellow, 1d none, 11d red, dedupe, delete blocked, protected excluded")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--dry-run", action="store_true", default=True)
    ap.add_argument("--input", help="JSON file with pull_requests/issues/branches")
    ap.add_argument("--existing-comments", help="JSON list of existing comment bodies")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        import pathlib
        payload=json.loads(pathlib.Path(args.input).read_text()) if args.input else []
        existing=json.loads(pathlib.Path(args.existing_comments).read_text()) if args.existing_comments else []
        print(markdown_report(normalize(payload), datetime.now(timezone.utc), existing_comments=existing), end="")
