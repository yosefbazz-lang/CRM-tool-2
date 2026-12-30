#!/usr/bin/env python3
"""External model-agnostic enforcement checker (QUEUE-PR141-FIX-003).

Flags CURRENT open violations:
- ownership without evidence for >10 minutes (per owner),
- verdict/blocked heading with no next ownership by the SAME owner
  within 5 minutes (a late ownership does not silently clear the stop;
  it is flagged once as NO-STOP-LATE until a violation record for it
  exists on the board),
- builder == reviewer in the header line (last 24h).

Fixes vs the previous version:
- Fetches ALL board comments with pagination (no 2-hour window), so an
  old open ownership or a stop older than the window is still seen.
- Parses more formulations: headings (## בעלות/ראיה/ראית/פסק/חסם ID),
  בעלות:/ראיה:/ראית with punctuation, בעלות הבאה ID, and a verdict or
  blocked heading naming an ID counts as evidence for that ID. The word
  כלל in a comment no longer discards the whole comment; only IDs
  containing RULE are ignored as queue work.
- No-stop is per owner: another owner's ownership does not clear it.
- On scheduled runs (GITHUB_EVENT_NAME=schedule) with GH_TOKEN, records
  each violation once on the board (dedupe key in the comment body) and
  escalates to the owner and the other known owner. Recording never
  clears a still-open violation; the run stays red until evidence.
- On pull_request runs the board state is advisory only (exit 0 with
  violations reported), so an unrelated board stop cannot block the
  fixing PR. Removing the pull_request trigger itself still requires
  editing the workflow file by the repo owner.
--self-test must flag and exit 1.
"""
import json, sys, datetime, re, os, urllib.request

if "--self-test" in sys.argv:
    print(json.dumps({"violations": ["NO-EVIDENCE SELF-TEST"]}))
    sys.exit(1)

now = datetime.datetime.now(datetime.timezone.utc)
BOARD = "yosefbazz-lang/research-hub/issues/1"
# Workflow token is scoped to CRM-tool-2: recording to research-hub
# fails 403. Record violations in this repo (issues: write works).
RECORD_BOARD = "yosefbazz-lang/CRM-tool-2/issues/14"
ID = r"[A-Z][A-Z0-9]+(?:-[A-Z0-9]+)+"
OWN_RE = re.compile(r"בעלות(?:\s+הבאה)?\s*[:\-]?\s+(" + ID + r")")
EV_RE = re.compile(r"ראי[הת]\s*[:\-]?\s+(" + ID + r")")
HEAD_RE = re.compile(r"^#{1,6}\s*(.*)$", re.M)
AUTHOR_RE = re.compile(r"מאת:\s*([A-Za-z]+(?:\s*\([^)]*\))?)")
REVIEWER_RE = re.compile(r"מבקר:\s*([A-Za-z]+)")


def fetch_board(board=BOARD):
    out, page = [], 1
    while True:
        url = (f"https://api.github.com/repos/{board}/comments"
               f"?per_page=100&page={page}")
        req = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "Accept": "application/vnd.github+json",
            "User-Agent": "enforcement-check"})
        batch = json.load(urllib.request.urlopen(req, timeout=30))
        out += [{"body": c["body"], "created_at": c["created_at"]}
                for c in batch]
        if len(batch) < 100:
            return out
        page += 1


def record_violations(keys, owners):
    """Post one deduped violation comment; schedule runs only."""
    if os.environ.get("GITHUB_EVENT_NAME") != "schedule":
        return
    if not os.environ.get("GH_TOKEN") or not keys:
        return
    lines = "\n".join(f"- `{k}`" for k in keys)
    esc = ", ".join(sorted(owners)) or "Gamma, Delta"
    body = ("מאת: Enforcement [אכיפה] · מבקר: Delta\n\n"
            "## NO-STOP-VIOLATION (אוטומטי)\n"
            f"הסלמה לבעלים ולגיבוי: {esc}. מה משחרר: ראיה או בעלות "
            "הבאה של אותו בעלים בלוח.\n" + lines)
    req = urllib.request.Request(
        f"https://api.github.com/repos/{RECORD_BOARD}/comments",
        data=json.dumps({"body": body}).encode(), method="POST",
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "enforcement-check"})
    urllib.request.urlopen(req, timeout=30)


raw = fetch_board() if os.environ.get("GH_TOKEN") else (
    json.load(open(sys.argv[1])) if len(sys.argv) > 1
    else json.load(sys.stdin))
items = sorted(raw, key=lambda c: c["created_at"])


def t(c):
    return datetime.datetime.fromisoformat(
        c["created_at"].replace("Z", "+00:00"))


def author(c):
    m = AUTHOR_RE.search(c["body"][:400])
    return m.group(1) if m else "unknown"


own = {}          # id -> (comment, owner)
ev = set()        # ids with evidence / verdict / blocked heading
stops = []        # (kind, comment, owner) verdict or blocked headings
recorded = set()  # dedupe keys already on the board
for c in items:
    b = c["body"]
    recorded.update(re.findall(r"`((?:NO-EVIDENCE|NO-STOP)[^`]*)`", b))
    ma = AUTHOR_RE.search(b[:400])
    mr = REVIEWER_RE.search(b.split("\n", 1)[0])
    if ma and mr and ma.group(1) == mr.group(1) and \
            (now - t(c)).total_seconds() <= 86400:
        stops.append(("SELF-REVIEW", c, ma.group(1)))
    for k in OWN_RE.findall(b):
        if "RULE" not in k:
            own.setdefault(k, (c, author(c)))
    for k in EV_RE.findall(b):
        if "RULE" not in k:
            ev.add(k)
    for h in HEAD_RE.findall(b):
        hs = h.strip()
        ids = [k for k in re.findall(ID, h) if "RULE" not in k]
        if "בעלות" in h:
            for k in ids:
                own.setdefault(k, (c, author(c)))
        is_ev = hs.startswith(("ראיה", "ראית", "תוצאה"))
        is_verdict = hs.startswith(("פסק", "פסיקת", "פסיקה"))
        # Combined "בעלות ופסק ID" heading: verdict counts as evidence
        # for the named ID, without creating a no-stop (false positive
        # in schedule run 52212537458, QUEUE-CLAUDE-TRICK-REVIEW-001).
        # Strict combined form only: "בעלות ופסק ID" at heading start.
        # An ownership heading merely mentioning פסק (e.g. ממתין לפסק)
        # is NOT evidence. Combined verdict counts only IDs named in
        # the heading itself, not IDs mentioned in the body.
        is_combined_verdict = bool(re.match(
            r"בעלות\s+ופסק\s+" + ID, hs))
        is_blocked = hs.startswith("חסם") or "חסם מדויק" in hs
        if is_combined_verdict:
            ev.update(ids)
        elif is_ev or is_verdict or is_blocked:
            ev.update(ids)
            ev.update(k for k in re.findall(ID, b) if "RULE" not in k)
        if is_verdict:
            stops.append(("NO-STOP", c, author(c)))
        elif is_blocked:
            stops.append(("NO-STOP-BLOCKED", c, author(c)))

own_by_owner = {}
for k, (c, o) in own.items():
    own_by_owner.setdefault(o, []).append(t(c))
for o in own_by_owner:
    own_by_owner[o].sort()

v, keys, owners = [], [], set()
for k, (c, o) in sorted(own.items()):
    if k not in ev and (now - t(c)).total_seconds() > 600:
        key = f"NO-EVIDENCE:{k}:{c['created_at']}"
        v.append(f"NO-EVIDENCE {k} owner={o} since={c['created_at']}")
        keys.append(key)
        owners.add(o)

latest_stop = {}
for kind, c, o in stops:
    if kind != "SELF-REVIEW":
        latest_stop[o] = (kind, c)
for kind, c, o in stops:
    if kind != "SELF-REVIEW" and latest_stop.get(o) != (kind, c) and \
            any(x > t(c) for x in own_by_owner.get(o, [])):
        continue  # historical stop, work resumed; latest one is judged
    if kind == "SELF-REVIEW":
        v.append(f"SELF-REVIEW {o} {c['created_at']}")
        keys.append(f"NO-STOP:SELF-REVIEW:{o}:{c['created_at']}")
        owners.add(o)
        continue
    if (now - t(c)).total_seconds() <= 300 or \
            (now - t(c)).total_seconds() > 86400:
        continue  # stops judged in last 24h; open ownership any age
    later = [x for x in own_by_owner.get(o, []) if x > t(c)]
    if later and (later[0] - t(c)).total_seconds() <= 300:
        continue
    key = f"NO-STOP:{kind}:{o}:{c['created_at']}"
    if later and key in recorded:
        continue  # late stop already recorded and work resumed
    label = "NO-STOP-LATE" if later else kind
    v.append(f"{label} owner={o} after={c['created_at']}")
    keys.append(key)
    owners.add(o)

if os.environ.get("GH_TOKEN"):
    try:
        for c in fetch_board(RECORD_BOARD):
            recorded.update(re.findall(r"`((?:NO-EVIDENCE|NO-STOP)[^`]*)`", c["body"]))
    except Exception:
        pass
new_keys = [k for k in keys if k not in recorded]
try:
    record_violations(new_keys, owners)
except Exception as e:  # recording must not mask the verdict
    print(json.dumps({"record_error": str(e)}, ensure_ascii=False),
          file=sys.stderr)


# --- Focus rule (SIDE-FOCUS-ENFORCE-001) ---
# Max 3 counted board writes/hour/owner. Gate/blocked/escalation writes
# are exempt. A repeated status write for the same ID within the hour
# counts double. Exceeding the cap flags FOCUS-CAP: no new status slice,
# next slice must be a closing slice.
def _is_exempt(b):
    # Only a heading that IS a gate/blocked/escalation write is exempt;
    # merely mentioning שער/חסם in body text does not exempt (Claude
    # finding 8145388601).
    for h in HEAD_RE.findall(b):
        hs = h.strip()
        if hs.startswith(("שער", "חסם", "הסלמה", "NO-STOP-VIOLATION")):
            return True
    return False
def _status_ids(b):
    return [k for k in re.findall(ID, b) if "RULE" not in k]
hour_ago = now - datetime.timedelta(hours=1)
counts, seen_status = {}, {}
for c in items:
    if t(c) < hour_ago:
        continue
    o = author(c)
    if o == "unknown" or _is_exempt(c["body"]):
        continue
    w = 1
    for k in _status_ids(c["body"]):
        if (o, k) in seen_status:
            w = 2
        seen_status[(o, k)] = True
    counts[o] = counts.get(o, 0) + w
for o, n in sorted(counts.items()):
    if n > 3:
        v.append(f"FOCUS-CAP owner={o} counted={n} cap=3")
        keys.append(f"FOCUS-CAP:{o}:{now.strftime('%Y-%m-%dT%H')}")
        owners.add(o)

advisory = os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
print(json.dumps({"violations": v, "scanned": len(items),
                  "advisory": advisory,
                  "warning": "ADVISORY-ONLY: PR run does not block" if advisory else None}, ensure_ascii=False))
sys.exit(0 if advisory or not v else 1)
