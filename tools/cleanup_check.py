#!/usr/bin/env python3
"""Cleanup marking only. No deletion. Yellow >3d, red >10d, dedupe report."""
import argparse, json, sys
from datetime import datetime, timezone

PROTECTED = {"tests/protected.json", "src/js/01-store.js"}

def age_days(updated_at, now):
    dt = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
    return (now - dt).total_seconds() / 86400

def classify(item, now, yellow=3, red=10):
    path = item.get("path", "")
    if path in PROTECTED or item.get("protected"):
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
    print("cleanup self-test ok: 4d yellow, 1d none, 11d red, dedupe, delete blocked, protected excluded")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--dry-run", action="store_true", default=True)
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps({"dry_run": True, "marked": []}))
