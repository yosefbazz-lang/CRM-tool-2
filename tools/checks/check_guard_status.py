"""בדיקה סטטית ל-tools/verify_guard_status.py (RUNCHECK-GUARD-003, REV-207-POSTMERGE ממצא 5). בלי רשת.

על המאגר: (1) מקרי האימות של verify_guard_status עוברים (סטטוס אמיתי מאומת, כל זיוף נדחה);
(2) ב-runcheck-guard.yml יש run-name שנושא את github.event.workflow_run.head_sha, שעליו האימות נשען.
--selftest: הבדיקה נכשלת על runcheck-guard.yml בלי run-name כזה, ועל אימות שמקבל כל סטטוס.
"""
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import verify_guard_status as v  # noqa: E402

RUN_NAME = re.compile(r'^run-name:.*\$\{\{\s*github\.event\.workflow_run\.head_sha\s*\}\}', re.M)


def check(guard_yml_text, check_fn=v.check):
    bad = []
    if not RUN_NAME.search(guard_yml_text):
        bad.append('runcheck-guard.yml: אין run-name עם github.event.workflow_run.head_sha (האימות נשען עליו)')
    repo, sha = 'o/r', 'a' * 40
    s = {'context': v.CTX, 'state': 'success', 'created_at': 't', 'id': 1, 'creator': {'login': 'github-actions[bot]'},
         'target_url': f'https://github.com/{repo}/actions/runs/7'}
    r = {'path': v.WF, 'event': 'workflow_run', 'head_branch': 'main', 'display_title': f'runcheck-guard {sha}', 'conclusion': 'success'}
    if check_fn(repo, sha, [s], {7: r}.get):
        bad.append('verify_guard_status: סטטוס אמיתי מהשומר לא אומת')
    if not check_fn(repo, sha, [s], {7: dict(r, event='pull_request')}.get):
        bad.append('verify_guard_status: סטטוס מריצה של pull_request (זיוף) אומת')
    return bad


def main(argv):
    if argv[1:] == ['--selftest']:
        good = open(os.path.join(ROOT, '.github/workflows/runcheck-guard.yml'), encoding='utf-8').read()
        a = check(RUN_NAME.sub('run-name: runcheck-guard', good))
        b = check(good, check_fn=lambda *x: [])
        ok = bool(a) and bool(b) and not check(good)
        print(('✓' if a else '✗'), 'planted: run-name without the head ->', a[:1])
        print(('✓' if b else '✗'), 'planted: a verifier that accepts everything ->', b[:1])
        print('check_guard_status selftest:', 'ok' if ok else 'FAILED')
        return 0 if ok else 1
    bad = check(open(os.path.join(ROOT, '.github/workflows/runcheck-guard.yml'), encoding='utf-8').read())
    for x in bad:
        print('✗', x)
    print('check_guard_status:', 'ok' if not bad else 'FAILED')
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
