#!/usr/bin/env python3
"""Cleanup marking only. No deletion. Yellow >3d, red >10d, dedupe report.

CLEANUP-SETUP-001 (research-hub, rules 0.1, pilot 14 days, DRY_RUN): the config must keep the pilot's safety
values (check_config), items with the exempt label are never marked, a draft PR without activity for 21 days
is marked for its owner, and a merged branch without an open PR past mark+quarantine goes into a simulated
deletion log (simulate_deletions). Nothing is ever deleted or closed here."""
import argparse, json, re, shlex, sys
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
# CLEANUP-SETUP-001: the pilot's safety values. A config that loosens any of them stops the run (exit 1).
PILOT_RULES = {
    "rules_version": "0.1", "dry_run": True, "delete_enabled": False,
    "unmerged_branch_auto_delete": False, "draft_pr_auto_close": False,
    "bot_board_writes": False, "cross_repo_token": False, "owner_reply_resets_counter": True,
    "exempt_label": "לשמור", "merged_branch_mark_days": 7, "merged_branch_quarantine_days": 7,
    "draft_pr_mark_days": 21, "pilot_days": 14,
}
MIN_LOG_RETENTION = 90


def check_config(cfg):
    """Returns the list of problems. Empty = the config keeps every pilot rule."""
    bad = []
    for k, v in PILOT_RULES.items():
        if k not in cfg:
            bad.append(f"{k}: missing (rules 0.1 require {v!r})")
        elif cfg[k] != v or type(cfg[k]) is not type(v):
            bad.append(f"{k}: {cfg[k]!r}, rules 0.1 require {v!r}")
    r = cfg.get("deletion_log_retention_days")
    if not isinstance(r, int) or isinstance(r, bool) or r < MIN_LOG_RETENTION:
        bad.append(f"deletion_log_retention_days: {r!r}, must be at least {MIN_LOG_RETENTION}")
    return bad


def exempt(item, cfg):
    label = cfg.get("exempt_label", "לשמור")
    names = [x.get("name") if isinstance(x, dict) else x for x in (item.get("labels") or [])]
    return label in names


def raw_missing(path=CONFIG_PATH):
    """CodeRabbit 5097872545: a pilot key missing from the file itself is a failure, before any default fills it."""
    try:
        raw = json.loads(pathlib.Path(path).read_text())
    except Exception as e:
        return [f"config unreadable: {e.__class__.__name__}"]
    if not isinstance(raw, dict):
        return ["config is not a JSON object"]
    return [f"{k}: missing from the file (rules 0.1 require {v!r})" for k, v in PILOT_RULES.items() if k not in raw]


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
    if exempt(item, cfg):  # CLEANUP-SETUP-001: the exempt label skips every step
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

def draft_marks(items, now, cfg):
    """Rules 0.1: a draft PR without activity for draft_pr_mark_days is marked for its owner. Never closed."""
    days = cfg.get("draft_pr_mark_days", 21)
    return [it for it in items if it.get("kind") == "pull_request" and it.get("draft")
            and it.get("updated_at") and not exempt(it, cfg) and classify(it, now, 0, 0, cfg) is not None
            and age_days(it["updated_at"], now) > days]


def simulate_deletions(items, now, cfg, run_id="local"):
    """Rules 0.1, DRY_RUN: a merged branch with no open PR, idle past mark+quarantine days, would be deleted.
    An unmerged branch never is. Each entry carries what the real log needs: item, SHA, rule, time, run, restore."""
    limit = cfg.get("merged_branch_mark_days", 7) + cfg.get("merged_branch_quarantine_days", 7)
    out = []
    for it in items:
        if it.get("kind") != "branch" or it.get("merged") is not True or it.get("open_pr"):
            continue
        if it.get("protected"):  # CodeRabbit 5097872531: a protected branch is never a deletion candidate
            continue
        if it.get("name") in set(cfg.get("branches_excluded", ["main"])) or exempt(it, cfg):
            continue
        if not it.get("updated_at") or not it.get("sha") or age_days(it["updated_at"], now) <= limit:
            continue
        out.append({"item": f"branch {it['name']}", "sha": it["sha"], "rule": f"merged_branch_{limit}d",
                    "at": now.isoformat(timespec="seconds"), "run_id": str(run_id), "dry_run": True,
                    "restore": "git push origin " + shlex.quote(f"{it['sha']}:refs/heads/{it['name']}")})
    return out


def deletion_log(items, now, cfg, run_id="local"):
    return {"rules_version": cfg.get("rules_version"), "setup_instruction": cfg.get("setup_instruction"),
            "dry_run": True, "deleted": [], "would_delete": simulate_deletions(items, now, cfg, run_id)}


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
    cfg = cfg or DEFAULTS
    lines=[f"<!-- {r['dedupe_key']} -->",f"## Cleanup marking {repo} {now.date()}",f"dedupe: {r['dedupe_key']}",
           f"DRY_RUN: nothing deleted or closed. rules {cfg.get('rules_version', '-')}, {cfg.get('setup_instruction', '-')}"]
    for m in r["marked"]:
        lines.append(f"- {m['level']}: {m.get('kind','item')} {m.get('number',m.get('id',m.get('name','')))} {m.get('title','')} updated {m.get('updated_at')}")
    if not r["marked"]:
        lines.append("- none")
    d = draft_marks(items, now, cfg)
    if d:
        lines.append(f"### draft PRs idle over {cfg.get('draft_pr_mark_days', 21)} days (for the owner; closing is by a person only)")
        lines += [f"- draft: pull_request {x.get('number')} {x.get('title','')} updated {x.get('updated_at')}" for x in d]
    w = simulate_deletions(items, now, cfg)
    lines.append(f"### would be deleted under DRY_RUN: {len(w)}")
    lines += [f"- {x['item']} {x['sha'][:12]} ({x['rule']})" for x in w]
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
    # CLEANUP-SETUP-001: the repository config keeps every pilot rule, and each loosening is caught
    cfg = load_config()
    assert check_config(cfg) == [], check_config(cfg)
    loosen = {"dry_run": False, "delete_enabled": True, "unmerged_branch_auto_delete": True, "draft_pr_auto_close": True,
              "bot_board_writes": True, "cross_repo_token": True, "rules_version": "0.2", "pilot_days": 7,
              "deletion_log_retention_days": 3, "exempt_label": "keep", "owner_reply_resets_counter": False,
              "merged_branch_quarantine_days": 0}
    for k, v in loosen.items():
        assert check_config({**cfg, k: v}), f"loosened {k} not caught"
    assert check_config({k: v for k, v in cfg.items() if k != "dry_run"}), "missing dry_run not caught"
    assert check_config({**cfg, "dry_run": 1}), "dry_run 1 (not True) not caught"
    assert check_config({**cfg, "deletion_log_retention_days": 120}) == [], "longer retention must pass"
    # exempt label: never marked, never in the log
    assert classify({"number": 150, "updated_at": "2026-12-01T00:00:00Z", "labels": [{"name": "לשמור"}]}, now, cfg=cfg) is None
    assert classify({"number": 151, "updated_at": "2026-12-01T00:00:00Z", "labels": [{"name": "אחר"}]}, now, cfg=cfg) == "red"
    # draft PR: marked after 21 days, not before; a non-draft is not in this list
    pr = lambda n, d, dr=True, **k: {"kind": "pull_request", "number": n, "draft": dr, "updated_at": d, **k}
    dm = [x["number"] for x in draft_marks([pr(160, "2026-12-01T00:00:00Z"), pr(161, "2026-12-20T00:00:00Z"),
                                            pr(162, "2026-12-01T00:00:00Z", False),
                                            pr(163, "2026-12-01T00:00:00Z", labels=["לשמור"])], now, cfg)]
    assert dm == [160], dm
    # simulated deletion: merged, no open PR, idle over 14 days -> listed with SHA and a restore line; nothing else
    br = lambda name, d, merged=True, open_pr=False, **k: {"kind": "branch", "name": name, "sha": "a" * 40, "updated_at": d,
                                                          "merged": merged, "open_pr": open_pr, **k}
    items = [br("old-merged", "2026-12-01T00:00:00Z"), br("new-merged", "2026-12-20T00:00:00Z"),
             br("old-unmerged", "2026-11-01T00:00:00Z", merged=False), br("old-open", "2026-12-01T00:00:00Z", open_pr=True),
             br("main", "2026-11-01T00:00:00Z"), br("old-keep", "2026-12-01T00:00:00Z", labels=["לשמור"]),
             br("no-merge-info", "2026-12-01T00:00:00Z", merged=None)]
    log = deletion_log(items, now, cfg, run_id=42)
    assert [x["item"] for x in log["would_delete"]] == ["branch old-merged"], log
    e = log["would_delete"][0]
    assert e["sha"] == "a" * 40 and e["run_id"] == "42" and e["dry_run"] is True and e["restore"].endswith(":refs/heads/old-merged")
    assert log["deleted"] == [] and log["dry_run"] is True and log["rules_version"] == "0.1"
    md2 = markdown_report(items + [pr(160, "2026-12-01T00:00:00Z")], now, cfg=cfg)
    assert "DRY_RUN: nothing deleted" in md2 and "would be deleted under DRY_RUN: 1" in md2 and "draft: pull_request 160" in md2
    # CodeRabbit findings on dda5ca97: a key missing from the file, a protected branch, a shell-quoted restore line
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        raw = json.loads(CONFIG_PATH.read_text())
        assert raw_missing(CONFIG_PATH) == [], raw_missing(CONFIG_PATH)
        for k in ("dry_run", "delete_enabled"):
            t = pathlib.Path(td) / f"no-{k}.json"
            t.write_text(json.dumps({x: y for x, y in raw.items() if x != k}))
            assert check_config(load_config(t)) == [], "defaults hide the missing key (the old gap)"
            assert any(k in m for m in raw_missing(t)), f"missing {k} in the file not caught"
    items2 = [br("old-merged", "2026-12-01T00:00:00Z"), br("old-protected", "2026-12-01T00:00:00Z", protected=True)]
    assert [x["item"] for x in deletion_log(items2, now, cfg)["would_delete"]] == ["branch old-merged"], "protected branch listed"
    q = deletion_log([br("example-$HOME", "2026-12-01T00:00:00Z")], now, cfg)["would_delete"][0]["restore"]
    assert shlex.split(q)[-1] == "a" * 40 + ":refs/heads/example-$HOME", q
    print(f"cleanup self-test ok: 4d yellow, 1d none, 11d red, dedupe, delete blocked, {len(prot)} protected files excluded; "
          f"rules 0.1: config kept ({len(loosen) + 2} loosenings caught), exempt label, draft 21 days, simulated deletion log")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--dry-run", action="store_true", default=True)
    ap.add_argument("--input", help="JSON file with pull_requests/issues/branches")
    ap.add_argument("--existing-comments", help="JSON list of existing comment bodies")
    ap.add_argument("--deletion-log", help="write the simulated deletion log (JSON) here")
    ap.add_argument("--run-id", default="local")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        problems = raw_missing() + check_config(load_config())
        if problems:  # CLEANUP-SETUP-001: a loosened config stops the run, nothing is reported as clean
            print("cleanup config breaks the pilot rules 0.1:\n" + "\n".join(" - " + p for p in problems))
            sys.exit(1)
        import pathlib
        payload=json.loads(pathlib.Path(args.input).read_text()) if args.input else []
        existing=json.loads(pathlib.Path(args.existing_comments).read_text()) if args.existing_comments else []
        now = datetime.now(timezone.utc); items = normalize(payload)
        if args.deletion_log:
            pathlib.Path(args.deletion_log).write_text(json.dumps(deletion_log(items, now, load_config(), args.run_id), ensure_ascii=False, indent=1))
        print(markdown_report(items, now, existing_comments=existing, cfg=load_config()), end="")
