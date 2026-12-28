#!/usr/bin/env python3
"""SIDE-MERGE-GATE-001: block merge without reviewer verdict on exact head.

Usage: merge_gate_check.py pr.json board.json
pr.json: {number, head_sha, draft, ci_green, builder,
          delta_verdict_id, gamma_release_id}
board.json comments must carry id; free-text author alone is spoofable,
so verdict/release comment IDs must match the allowlisted IDs in pr.json.
board.json: [{body, created_at}] team board comments.
Standing rule approved by YEHUDA 2026-12-28 14:32 IST: merge without a
separate YEHUDA review each time. Pass only if: not draft, CI green, a
Delta verdict heading (פסק) naming the exact head, and a Gamma release
heading (שחרור) naming the exact head. Builder cannot verdict own work.
"""
import json, sys, re
pr = json.load(open(sys.argv[1])); board = json.load(open(sys.argv[2]))
reasons = []
if pr.get("draft"): reasons.append("draft")
if not pr.get("ci_green"): reasons.append("ci-not-green")
head = pr.get("head_sha", "")
verdict = False
release = False
for c in board:
    b = c.get("body", "")
    m = re.search(r"מאת:\s*([A-Za-z]+)", b[:400])
    author = m.group(1) if m else "unknown"
    # Verdict must be a פסק heading naming the PR and exact head;
    # the word פסק in body text is not approval (8145388601).
    heads = re.findall(r"^#{1,6}\s*(.*)$", b, re.M)
    is_verdict_head = any(h.strip().startswith(("פסק", "פסיקת")) for h in heads)
    negative = any(k in b for k in ("לא עבר", "אין פסק", "לא מוכן", "נכשל"))
    named = head and (head in b or head[:8] in b) and \
        (f"PR{pr.get('number')}" in b or f"#{pr.get('number')}" in b)
    if author == "Delta" and pr.get("builder") != "Delta" and is_verdict_head and not negative and "עבר" in b and named and pr.get("delta_verdict_id") and c.get("id") == pr.get("delta_verdict_id"):
        verdict = True
    is_release_head = any(h.strip().startswith("שחרור") for h in heads)
    if author == "Gamma" and is_release_head and not negative and named and pr.get("gamma_release_id") and c.get("id") == pr.get("gamma_release_id"):
        release = True
if not verdict: reasons.append("no-delta-verdict-on-exact-head")
if not release: reasons.append("no-gamma-release-on-exact-head")
print(json.dumps({"pr": pr.get("number"), "head": head[:8],
                  "merge_allowed": not reasons, "reasons": reasons},
                 ensure_ascii=False))
sys.exit(0 if not reasons else 1)
