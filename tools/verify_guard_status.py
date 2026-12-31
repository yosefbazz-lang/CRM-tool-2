#!/usr/bin/env python3
"""אימות מקור הסטטוס runcheck-guard על head של PR (REV-207-POSTMERGE ממצא 5, RUNCHECK-GUARD-003).

כל workflow עם statuses: write יכול לכתוב סטטוס בשם runcheck-guard, גם workflow שה-PR עצמו מוסיף.
לכן הסטטוס לבדו לא מוכיח שהשומר עבר. הכלי הזה מאמת את הסטטוס האחרון בשם הזה על ה-head:
  1. נכתב על ידי github-actions[bot];
  2. ה-target_url שלו מפנה לריצה במאגר הזה;
  3. הריצה היא של .github/workflows/runcheck-guard.yml, מ-event workflow_run, על ענף main.
     ריצת workflow_run תמיד לוקחת את הקובץ מ-main, ולכן PR לא יכול לשנות אותה לעצמו;
  4. שם הריצה (run-name) נושא את אותו head;
  5. מצב הסטטוס success, והריצה הסתיימה ב-success.
שימוש:  python3 -I tools/verify_guard_status.py <owner/repo> <head-sha>     (קריאה בלבד, דרך gh api)
        python3 -I tools/verify_guard_status.py --selftest
יציאה 0 רק אם כל החמישה מתקיימים. הבודק מחשבון המבקר מריץ אותו לפני Approve.
"""
import json, re, subprocess, sys

CTX = 'runcheck-guard'
WF = '.github/workflows/runcheck-guard.yml'


def check(repo, sha, statuses, get_run):
    """statuses: רשימת הסטטוסים של ה-commit, החדש ראשון (כמו ש-API מחזיר). get_run(id) -> dict של הריצה."""
    mine = [s for s in statuses if s.get('context') == CTX]
    if not mine:
        return [f'אין סטטוס {CTX} על {sha}']
    s = max(mine, key=lambda x: (x.get('created_at') or '', x.get('id') or 0))
    bad = []
    if (s.get('creator') or {}).get('login') != 'github-actions[bot]':
        bad.append(f'הסטטוס נכתב על ידי {(s.get("creator") or {}).get("login")}, לא github-actions[bot]')
    m = re.fullmatch(r'https://github\.com/' + re.escape(repo) + r'/actions/runs/(\d+)', s.get('target_url') or '')
    if not m:
        return bad + [f'target_url של הסטטוס לא מפנה לריצה במאגר {repo}: {s.get("target_url")!r}']
    run = get_run(int(m.group(1)))
    if not run:
        return bad + [f'הריצה {m.group(1)} לא נמצאה']
    if run.get('path') != WF:
        bad.append(f'הריצה היא של {run.get("path")}, לא {WF}')
    if run.get('event') != 'workflow_run':
        bad.append(f'הריצה הופעלה מ-{run.get("event")}, לא מ-workflow_run (רק workflow_run רץ מהקובץ שב-main)')
    if run.get('head_branch') != 'main':
        bad.append(f'הריצה על הענף {run.get("head_branch")}, לא main')
    if sha not in (run.get('display_title') or ''):
        bad.append(f'שם הריצה "{run.get("display_title")}" לא נושא את ה-head {sha}')
    if s.get('state') != 'success':
        bad.append(f'מצב הסטטוס {s.get("state")}, לא success')
    if run.get('conclusion') != 'success':
        bad.append(f'הריצה הסתיימה ב-{run.get("conclusion") or run.get("status")}, לא success')
    return bad


def gh(path):
    r = subprocess.run(['gh', 'api', path], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None


def selftest():
    repo, sha = 'o/r', 'a' * 40
    good_s = {'context': CTX, 'state': 'success', 'created_at': '2026-12-30T10:00:00Z', 'id': 2,
              'creator': {'login': 'github-actions[bot]'}, 'target_url': f'https://github.com/{repo}/actions/runs/7'}
    good_r = {'path': WF, 'event': 'workflow_run', 'head_branch': 'main', 'display_title': f'runcheck-guard {sha}',
              'conclusion': 'success'}
    runs = lambda d: (lambda i: d.get(i))
    cases = [
        ('V0 genuine status from the guard run', [good_s], {7: good_r}, False),
        ('V1 no status at all', [], {}, True),
        ('V2 spoof: a PR workflow (event pull_request) posts success', [good_s], {7: dict(good_r, event='pull_request')}, True),
        ('V3 spoof: the PR\'s own copy of runcheck-guard.yml on its branch', [good_s], {7: dict(good_r, event='pull_request', head_branch='feature')}, True),
        ('V4 spoof: another workflow\'s run', [good_s], {7: dict(good_r, path='.github/workflows/spoof.yml')}, True),
        ('V5 spoof: target_url points to a genuine guard run of another head', [good_s], {7: dict(good_r, display_title='runcheck-guard ' + 'b' * 40)}, True),
        ('V6 spoof: target_url outside the repository', [dict(good_s, target_url='https://evil.example/actions/runs/7')], {7: good_r}, True),
        ('V7 spoof: status written with a personal token', [dict(good_s, creator={'login': 'someone'})], {7: good_r}, True),
        ('V8 a later spoofed status after a genuine one', [dict(good_s, id=3, created_at='2026-12-30T11:00:00Z', target_url=f'https://github.com/{repo}/actions/runs/8'), good_s],
         {7: good_r, 8: dict(good_r, event='pull_request')}, True),
        ('V9 genuine guard run that failed', [dict(good_s, state='failure')], {7: dict(good_r, conclusion='failure')}, True),
        ('V10 success status but the run did not end in success', [good_s], {7: dict(good_r, conclusion='cancelled')}, True),
        ('V0b genuine: an older pending then the final success', [good_s, dict(good_s, id=1, state='pending', created_at='2026-12-30T09:59:00Z')], {7: good_r}, False),
    ]
    ok_all = True
    for name, st, rs, want_fail in cases:
        bad = check(repo, sha, st, runs(rs))
        ok = bool(bad) == want_fail
        ok_all &= ok
        print(('✓' if ok else '✗'), name, '->', bad[:1] if bad else 'ok')
    print(f'verify_guard_status selftest: {sum(1 for _ in cases)} cases, {"all as expected" if ok_all else "FAILED"}')
    return 0 if ok_all else 1


def main(argv):
    if argv[1:] == ['--selftest']:
        return selftest()
    if len(argv) != 3 or not re.fullmatch(r'[0-9a-f]{40}', argv[2]):
        print(__doc__); return 2
    repo, sha = argv[1], argv[2]
    statuses = gh(f'repos/{repo}/commits/{sha}/statuses?per_page=100')
    if statuses is None:
        print('לא הצלחתי לקרוא את הסטטוסים'); return 1
    bad = check(repo, sha, statuses, lambda i: gh(f'repos/{repo}/actions/runs/{i}'))
    for b in bad:
        print('✗', b)
    print(f'{CTX} על {sha}: ' + ('מאומת' if not bad else 'לא מאומת'))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
