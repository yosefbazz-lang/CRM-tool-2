#!/usr/bin/env python3
"""SIDE-MERGE-GATE-001: block merge without reviewer verdict on exact head.

Usage: merge_gate_check.py pr.json board.json
pr.json: {number, head_sha, draft, reviews, ci_green, builder}
board.json: [{body, created_at}] team board comments.
Pass only if: not draft, CI green, reviews>=1, and a board comment by a
reviewer != builder contains a verdict heading (פסק) naming the exact
head SHA (full or >=8 chars prefix). Exit 1 with reasons otherwise.
"""
import json, sys, re
pr = json.load(open(sys.argv[1])); board = json.load(open(sys.argv[2]))
reasons = []
if pr.get("draft"): reasons.append("draft")
if not pr.get("ci_green"): reasons.append("ci-not-green")
if pr.get("reviews", 0) < 1: reasons.append("no-review")
head = pr.get("head_sha", "")
verdict = False
for c in board:
    b = c.get("body", "")
    m = re.search(r"מאת:\s*([A-Za-z]+)", b[:400])
    author = m.group(1) if m else "unknown"
    if author == pr.get("builder"): continue
    if "פסק" in b and head and (head in b or head[:8] in b):
        verdict = True
if not verdict: reasons.append("no-reviewer-verdict-on-exact-head")
print(json.dumps({"pr": pr.get("number"), "head": head[:8],
                  "merge_allowed": not reasons, "reasons": reasons},
                 ensure_ascii=False))
sys.exit(0 if not reasons else 1)
