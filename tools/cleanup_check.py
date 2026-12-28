#!/usr/bin/env python3
"""Cleanup marking only. No deletion. Yellow >3d, red >10d, dedupe report."""
import argparse, json, re, sys
from datetime import datetime, timezone

import pathlib

PROTECTED = {"tests/protected.json", "src/js/01-store.js"}
BOARDS = {1, 11, 14, 21}
DEFAULTS = {"yellow_days":3,"red_days":10,"protected":sorted(PROTECTED),"report_issue":14,"delete_enabled":False,"dry_run":True,"boards_excluded":sorted(BOARDS),"branches_excluded":["main"]}
CONFIG_PATH = pathlib.Path(__file__).resolve().parent / "cleanup_config.json"
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
# A protected marker is "/* מוגן: ..." anywhere, or a file header comment "/* ---------- ... מוגן ... ----------".
# A passing mention inside another comment (e.g. "create (מוגן א.) לא השתנה") is not a marker.
MARK = re.compile(r"/\*\s*מוגן|^/\* -{3,}.*מוגן")
def marked_protected(root=REPO_ROOT):
    """PR159 review 8164496133: every file under src/ with a "/* ... מוגן" marker is protected.
    Derived at run time, so the list cannot go stale. index.html is built from src/ and is not scanned."""
    out = set()
    src = pathlib.Path(root) / "src"
    if not src.is_dir():
        return out
    for f in sorted(src.rglob("*")):
        if f.is_file():
            try:
                text = f.read_text(encoding="utf-8")
            except Exception:
                continue
            if any(MARK.search(line) for line in text.splitlines()):
                out.add(f.relative_to(root).as_posix())
    return out
def load_config(path=CONFIG_PATH):
    # PR159 fix 1: the thresholds and the lists come from the config file at run time, next to this script
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(pathlib.Path(path).read_text()))
    except Exception:
        pass
    return cfg

def age_days(updated_at, now):
    dt = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
    return (now - dt).total_seconds() / 86400

def touched_files(item):
    out = []
    for f in item.get("files") or []:
        out.append(f.get("filename", "") if isinstance(f, dict) else str(f))
    return out

def classify(item, now, yellow=3, red=10, cfg=None):
    cfg = cfg or DEFAULTS
    protected = set(cfg.get("protected", PROTECTED)) | PROTECTED | marked_protected()
    boards = set(cfg.get("boards_excluded", BOARDS)) | BOARDS
    path = item.get("path", "")
    # PR159 fix 2: a PR that touches a protected file is never marked
    if path in protected or item.get("protected") or item.get("number") in boards:
        return None
    if any(f in protected for f in touched_files(item)):
        return None
    if item.get("kind") == "branch" and item.get("name") in set(cfg.get("branches_excluded", ["main"])):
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

def report(items, now, repo="CRM-tool-2", existing_keys=(), cfg=None):
    cfg = cfg or DEFAULTS
    key = dedupe_key(repo, now.date().isoformat())
    if key in existing_keys:
        return {"dedupe_key": key, "duplicate": True, "marked": []}
    marked = []
    for it in items:
        level = classify(it, now, cfg["yellow_days"], cfg["red_days"], cfg)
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

def has_marker(key, comments):
    # PR159 fix 4: only a comment that opens with the exact marker counts as an earlier report.
    # A comment that quotes the key somewhere else (a person citing it) does not suppress the report.
    m = f"<!-- {key} -->"
    return any(isinstance(c, str) and c.lstrip().startswith(m) for c in comments)

def markdown_report(items, now, repo="CRM-tool-2", existing_comments=(), cfg=None):
    r=report(items,now,repo,cfg=cfg)
    if has_marker(r["dedupe_key"], existing_comments):
        return f"<!-- {r['dedupe_key']} -->\nDUPLICATE: skip posting\n"
    lines=[f"<!-- {r['dedupe_key']} -->",f"## Cleanup marking {repo} {now.date()}",f"dedupe: {r['dedupe_key']}"]
    for m in r["marked"]:
        lines.append(f"- {m['level']}: {m.get('kind','item')} {m.get('number',m.get('id',m.get('name','')))} {m.get('title','')} updated {m.get('updated_at')}")
    if not r["marked"]:
        lines.append("- none")
    return "\n".join(lines)+"\n"

def weekly_report(items, now, repo="CRM-tool-2", existing_comments=(), cfg=None):
    # one concentrated weekly report, dedupe by ISO week
    key=f"cleanup-weekly:{repo}:{now.isocalendar().year}-W{now.isocalendar().week:02d}"
    if has_marker(key, existing_comments):
        return f"<!-- {key} -->\nDUPLICATE: skip posting\n"
    r=report(items,now,repo,cfg=cfg)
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
    assert classify({"number":11,"updated_at":"2026-12-01T00:00:00Z"},now) is None
    assert classify({"number":140,"updated_at":"2026-12-01T00:00:00Z","files":["src/js/01-store.js"]},now) is None
    assert classify({"number":141,"updated_at":"2026-12-01T00:00:00Z","files":[{"filename":"README.md"}]},now) == "red"
    assert classify({"kind":"branch","name":"main","updated_at":"2026-12-01T00:00:00Z"},now) is None
    assert classify({"id":"cfg","updated_at":"2026-12-20T00:00:00Z"},now,100,200) is None
    # one negative test per protected file: an old PR touching only that file is never marked
    prot = sorted(PROTECTED | marked_protected())
    if (REPO_ROOT / "src").is_dir():
        expected = {"src/js/01-store.js","src/js/02-data.js","src/js/03-stages.js","src/js/11-mail.js","src/js/11-versions.js","src/template.html","tests/protected.json"}
        assert expected <= set(prot), sorted(expected - set(prot))
    for i, f in enumerate(prot):
        assert classify({"number":900+i,"updated_at":"2026-12-10T00:00:00Z","files":[f]},now) is None, f"protected file marked: {f}"
    assert classify({"number":899,"updated_at":"2026-12-10T00:00:00Z","files":["README.md"]},now) == "red"
    quoted=markdown_report(normalize(payload),now,existing_comments=["ציטוט: "+dedupe_key("CRM-tool-2",now.date().isoformat())])
    assert "DUPLICATE" not in quoted, "a quoted key must not suppress the report"
    assert "DUPLICATE: skip posting" in weekly_report(normalize(payload),now,existing_comments=[weekly_report(normalize(payload),now)])
    print(f"cleanup self-test ok: 4d yellow, 1d none, 11d red, dedupe, delete blocked, {len(prot)} protected files excluded")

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
        print(markdown_report(normalize(payload), datetime.now(timezone.utc), existing_comments=existing, cfg=load_config()), end="")
