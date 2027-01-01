#!/usr/bin/env python3
"""שלושת מספרי הבסיס לתוכנית הארגונית (OH-TASK-BASELINE-001). קריאה בלבד מול GitHub.

מדפיס שלושה מספרים, ולא כותב כלום לשום מקום:
  1. חציון זמן מפתיחת בקשת מיזוג עד המיזוג (שעות).
  2. אחוז בקשות המיזוג שנסגרו בלי פסק ביקורת.
  3. מספר ההמתנות הפתוחות מעל 30 דקות בלוח ההודעות (#14), לפי הסימון "⏳ מחכה ל:".

הגדרות (מודפסות גם בפלט, כדי שכל מספר יהיה ניתן לבדיקה על נתוני GitHub):
  נתונים: בקשות מיזוג שנפתחו (GraphQL, כולל הביקורות), ותגובות הלוח (REST).
  (1) רק בקשות שמוזגו. טיוטות מוחרגות: טיוטה אינה בקשה שנמסרה לבדיקה. החציון על כל ההיסטוריה, או
      רק על מה שנפתח מ---since והלאה (תאריך, או תאריך עם שעה ואזור זמן).
  (2) בקשות מיזוג שנסגרו, מוזגו או לא, בלי טיוטות. פסק ביקורת = Approve של חשבון הבודק על ה-head
      המדויק של הבקשה, כפי שהוא ב-GitHub היום (D-063, "Approve מחשבון המבקר על אותו SHA").
      Approve על commit ישן, או מחשבון אחר, אינו פסק. פסק שכתוב רק בטקסט בלוח אינו נספר כאן (ראו
      "מה לא נמדד" בפלט).
  (3) שורת המתנה נחשבת פתוחה אם השורה החדשה ביותר של הכותב שלה אינה נענתה: הנמען שכתוב בשורה לא כתב
      בלוח אחריה, הפריט שרשום ב"נשאל ב" לא נסגר או מוזג, והכותב לא דיווח "בוצע" אחריה. שורה ישנה של
      אותו כותב מוחלפת בשורה חדשה שלו, ולכן אינה נספרת. הגיל נמדד מ"מאז", ואם השעה חסרה או בלי אזור
      זמן – משעת התגובה. שורה במבנה חסר נספרת אף היא, ומסומנת בדוח.

קריאה בלבד: GET, ו-POST יחיד ל-/graphql עם query. אין mutation, אין כתיבה ללוח, אין שינוי קובץ,
אין שינוי הגדרות. רק ספריות של פייתון עצמו.

שימוש:
  GITHUB_TOKEN=... python3 tools/baseline_metrics.py
  python3 tools/baseline_metrics.py --repo yosefbazz-lang/CRM-tool-2 --board 14 --since 2026-12-25
  python3 tools/baseline_metrics.py --json
  python3 tools/baseline_metrics.py --selftest        # בלי רשת: מקרי דמה לכל כלל
"""
import json
import os
import re
import statistics
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

DEFAULT_REPO = 'yosefbazz-lang/CRM-tool-2'
DEFAULT_BOARD = 14
DEFAULT_REVIEWER = 'yosefbazz-crm-reviewer'
DEFAULT_THRESHOLD_MIN = 30
DONE_WORD = 'בוצע'

MARK = re.compile(r'^[ \t]*⏳\s*מחכה ל:[ \t]*(?P<rest>[^\n]*)$', re.M)
AUTHOR = re.compile(r'מאת:[ \t]*(?P<name>[^\n·|]+)')
IDENT_END = re.compile(r'[·|,;]|\.\s|\s[—–]\s')
PARTY_SPLIT = re.compile(r',| ואחריו | ואחר כך | ואז ')
REF_LINK = re.compile(r'github\.com/(?P<repo>[^/\s]+/[^/\s]+)/(?P<kind>pull|issues)/(?P<num>\d+)')

PULLS_QUERY = """query($owner:String!,$name:String!,$after:String){
  repository(owner:$owner,name:$name){
    pullRequests(first:100,after:$after,orderBy:{field:CREATED_AT,direction:ASC}){
      pageInfo{hasNextPage endCursor}
      nodes{number isDraft state createdAt mergedAt closedAt headRefOid
            reviews(last:50){nodes{state submittedAt author{login} commit{oid}}}}
    }
  }
}"""


# ---------- פרשנות: זהות, זמן, שורת המתנה ----------

def parse_time(text):
    """שעה מ-API או מהשורה. שעה בלי אזור זמן אינה מתקבלת – לא מנחשים אזור (כמו בשומר העצירות)."""
    s = (text or '').strip().replace('Z', '+00:00')
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    return t.astimezone(timezone.utc) if t.tzinfo else None


def ident(text):
    """'Claude (build) · אל: ...' -> ('claude', 'build')."""
    s = re.sub(r'[`*]', '', text or '').strip().lower()
    s = IDENT_END.split(s, 1)[0]
    s = re.sub(r'\s+', ' ', s).strip()
    m = re.fullmatch(r'([^(]+?)\s*(?:\(([^)]*)\))?', s)
    if not m:
        return (s, '')
    return (m.group(1).strip(), (m.group(2) or '').strip())


def author_of(body):
    m = AUTHOR.search(body or '')
    return ident(m.group('name')) if m else ('', '')


def parties_of(who):
    return [ident(p) for p in PARTY_SPLIT.split(who or '') if p.strip()]


def party_answered(party, later_authors):
    """הנמען ענה: אותו שם, ובאותו תת-ערוץ או בשם בלי תת-ערוץ."""
    base, sub = party
    if not base:
        return False
    for b, s in later_authors:
        if b == base and (not sub or not s or s == sub):
            return True
    return False


def wait_field(rest, label):
    return next((p.strip()[len(label):].strip() for p in (rest or '').split('|')
                 if p.strip().startswith(label)), '')


def parse_wait(rest, fallback):
    parts = [p.strip() for p in (rest or '').split('|')]
    since = parse_time(wait_field(rest, 'מאז:'))
    link = wait_field(rest, 'נשאל ב:')
    return {'who': parts[0] if parts else '', 'since': since or fallback, 'link': link,
            'complete': since is not None and bool(link)}


def ref_target(link, repo=None):
    m = REF_LINK.search(link or '')
    if not m:
        return None
    if repo and m.group('repo').lower() != repo.lower():
        return None
    return (m.group('kind'), int(m.group('num')))


# ---------- שלושת המדדים (פונקציות טהורות, נבדקות ב---selftest) ----------

def merge_stats(pulls):
    hours = sorted(
        (parse_time(p['merged_at']) - parse_time(p['created_at'])).total_seconds() / 3600
        for p in pulls if p['merged_at'] and not p['draft'])
    return {'count': len(hours), 'median_hours': statistics.median(hours) if hours else None,
            'min_hours': hours[0] if hours else None, 'max_hours': hours[-1] if hours else None}


def has_verdict(pull, reviewer):
    return any((r.get('state') or '').upper() == 'APPROVED'
               and (r.get('author') or '').lower() == (reviewer or '').lower()
               and (r.get('commit') or '') == (pull.get('head') or '')
               for r in pull['reviews'])


def verdict_stats(pulls, reviewer):
    closed = [p for p in pulls if not p['draft'] and p['state'] in ('CLOSED', 'MERGED')]
    without = [p for p in closed if not has_verdict(p, reviewer)]
    return {'closed': len(closed), 'no_verdict': len(without),
            'percent': 100.0 * len(without) / len(closed) if closed else None,
            'merged_no_verdict': sum(1 for p in without if p['merged_at']),
            'unmerged_no_verdict': sum(1 for p in without if not p['merged_at']),
            'drafts_closed': sum(1 for p in pulls if p['draft'] and p['state'] in ('CLOSED', 'MERGED')),
            'examples': [p['number'] for p in without]}


def resolve_reason(wait, index, comments, states):
    """למה ההמתנה סגורה, או '' אם היא פתוחה."""
    later = [(author_of(c.get('body')), c.get('body') or '') for c in comments[index + 1:]]
    parties = parties_of(wait['who'])
    if parties and all(party_answered(p, [a for a, _ in later]) for p in parties):
        return 'תשובת הנמען'
    target = ref_target(wait['link'])
    if target and states.get(target) == 'closed':
        return 'הפריט נסגר'
    me = author_of(comments[index].get('body'))
    if any(a == me and DONE_WORD in b for a, b in later):
        return 'דיווח בוצע'
    return ''


def wait_stats(comments, states, now, threshold_min=DEFAULT_THRESHOLD_MIN):
    newest, lines, complete = {}, 0, 0
    for i, c in enumerate(comments):
        fallback = parse_time(c.get('created_at'))
        waits = [parse_wait(m.group('rest'), fallback) for m in MARK.finditer(c.get('body') or '')]
        if not waits:
            continue
        lines += len(waits)
        complete += sum(1 for w in waits if w['complete'])
        newest[author_of(c.get('body'))] = (i, waits)
    total_newest = sum(len(w) for _, w in newest.values())
    open_waits, resolved, skipped = [], {'תשובת הנמען': 0, 'הפריט נסגר': 0, 'דיווח בוצע': 0}, 0
    for i, waits in newest.values():
        for w in waits:
            reason = resolve_reason(w, i, comments, states)
            if reason:
                resolved[reason] += 1
                continue
            minutes = int((now - w['since']).total_seconds() // 60) if w['since'] else None
            if minutes is None or minutes <= threshold_min:
                skipped += 1
                continue
            open_waits.append({'who': w['who'], 'minutes': minutes, 'complete': w['complete'],
                               'link': w['link'], 'url': comments[i].get('html_url', '')})
    return {'open_count': len(open_waits), 'open': open_waits, 'lines': lines, 'complete': complete,
            'superseded': lines - total_newest, 'resolved': resolved, 'under_threshold': skipped}


def build_summary(pulls, comments, states, reviewer, now, threshold_min=DEFAULT_THRESHOLD_MIN, repo=None):
    return {'repo': repo, 'generated_at': now.isoformat(timespec='seconds'),
            'reviewer': reviewer, 'threshold_min': threshold_min,
            'merge': merge_stats(pulls), 'verdict': verdict_stats(pulls, reviewer),
            'waits': wait_stats(comments, states, now, threshold_min),
            'pulls': len(pulls), 'open_pulls': sum(1 for p in pulls if p['state'] == 'OPEN')}


# ---------- קריאה בלבד מול GitHub ----------

def api(path, token, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        'https://api.github.com/' + path.lstrip('/'), data=data,
        headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                 'Content-Type': 'application/json', 'X-GitHub-Api-Version': '2022-11-28',
                 'User-Agent': 'crm-baseline-metrics'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b'null')
    except urllib.error.HTTPError as e:
        detail = e.read().decode('utf-8', 'replace')[:300]
        raise SystemExit(f'GitHub החזיר {e.code} על {path.split("?")[0]}: {detail}')


def paged(path, token):
    out, page = [], 1
    while True:
        sep = '&' if '?' in path else '?'
        batch = api(f'{path}{sep}per_page=100&page={page}', token)
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def fetch_pulls(repo, token):
    owner, name = repo.split('/')
    pulls, after = [], None
    while True:
        got = api('graphql', token, {'query': PULLS_QUERY,
                                     'variables': {'owner': owner, 'name': name, 'after': after}})
        if got.get('errors'):
            raise SystemExit('GraphQL החזיר שגיאה: ' + json.dumps(got['errors'], ensure_ascii=False)[:400])
        page = got['data']['repository']['pullRequests']
        for n in page['nodes']:
            pulls.append({'number': n['number'], 'draft': bool(n['isDraft']),
                          'state': n['state'], 'created_at': n['createdAt'],
                          'merged_at': n['mergedAt'], 'closed_at': n['closedAt'],
                          'head': n['headRefOid'],
                          'reviews': [{'state': r['state'], 'author': (r['author'] or {}).get('login'),
                                       'commit': (r['commit'] or {}).get('oid'),
                                       'submitted_at': r['submittedAt']}
                                      for r in n['reviews']['nodes']]})
        if not page['pageInfo']['hasNextPage']:
            return pulls
        after = page['pageInfo']['endCursor']


def fetch_comments(repo, board, token):
    return [{'id': c['id'], 'created_at': c['created_at'], 'body': c.get('body') or '',
             'html_url': c['html_url']}
            for c in paged(f'repos/{repo}/issues/{board}/comments', token)]


def fetch_states(repo, pulls, comments, board, token):
    """מצב כל פריט שאליו מפנה שורת המתנה: בקשה מיזוג מהרשימה, או Issue בקריאה נפרדת."""
    states = {('pull', p['number']): 'closed' if p['state'] in ('CLOSED', 'MERGED') else 'open'
              for p in pulls}
    seen = set()
    for c in comments:
        for m in MARK.finditer(c.get('body') or ''):
            target = ref_target(wait_field(m.group('rest'), 'נשאל ב:'), repo)
            if not target or target in states or target in seen:
                continue
            seen.add(target)
            if target == ('issues', board):
                states[target] = 'open'
                continue
            got = api(f'repos/{repo}/issues/{target[1]}', token)
            states[target] = 'closed' if got.get('state') == 'closed' else 'open'
    return states


# ---------- דוח ----------

def hours_text(h):
    return '—' if h is None else (f'{h:.1f} שעות' if h < 48 else f'{h / 24:.1f} ימים')


def age_text(minutes):
    if minutes < 120:
        return f'{minutes} דקות'
    if minutes < 2880:
        return f'{minutes / 60:.1f} שעות'
    return f'{minutes / 1440:.1f} ימים'


def print_report(s, since=None, board=DEFAULT_BOARD):
    m, v, w = s['merge'], s['verdict'], s['waits']
    pct = '—' if v['percent'] is None else f"{v['percent']:.1f}%"
    out = [f"=== מספרי בסיס · {s['repo']} · {s['generated_at']} ==="]
    if since:
        out.append(f'מסנן: בקשות מיזוג שנפתחו מ-{since} והלאה. המתנות נמדדות תמיד על המצב היום.')
    out += ['',
            f"1. חציון זמן מפתיחת בקשת מיזוג עד מיזוג: {hours_text(m['median_hours'])}"
            f"   ({m['count']} בקשות שמוזגו)",
            f"2. בקשות מיזוג שנסגרו בלי פסק ביקורת: {pct}   ({v['no_verdict']} מתוך {v['closed']})",
            f"3. המתנות פתוחות מעל {s['threshold_min']} דקות בלוח #{board}: {w['open_count']}",
            '',
            f"פירוט 1: הקצר ביותר {hours_text(m['min_hours'])}, הארוך ביותר {hours_text(m['max_hours'])};"
            f" טיוטות מוחרגות.",
            f"פירוט 2: {v['merged_no_verdict']} מהן מוזגו בלי פסק, {v['unmerged_no_verdict']} נסגרו בלי מיזוג;"
            f" טיוטות שנסגרו והוחרגו: {v['drafts_closed']}."]
    if v['examples']:
        shown = ', '.join(f"#{n}" for n in v['examples'][:12])
        more = '' if len(v['examples']) <= 12 else f" ועוד {len(v['examples']) - 12}"
        out.append(f'   בלי פסק: {shown}{more}.')
    out += [f"פירוט 3: {w['lines']} שורות המתנה בלוח, {w['complete']} במבנה מלא;"
            f" {w['superseded']} הוחלפו בשורה חדשה של אותו כותב;"
            f" נסגרו – {w['resolved']['תשובת הנמען']} בתשובת הנמען,"
            f" {w['resolved']['הפריט נסגר']} בסגירת הפריט,"
            f" {w['resolved']['דיווח בוצע']} בדיווח בוצע;"
            f" מתחת לסף: {w['under_threshold']}."]
    if w['open']:
        out += ['', 'ההמתנות הפתוחות:']
        for x in w['open']:
            flag = '' if x['complete'] else ' [שורה במבנה חסר]'
            url = f" {x['url']}" if x['url'] else ''
            out.append(f"  · {x['who'][:60]} – {age_text(x['minutes'])} ({x['minutes']} דקות){flag}{url}")
    out += ['',
            'הגדרות:',
            '  פסק ביקורת = Approve של חשבון הבודק על ה-head המדויק של הבקשה, כפי שהוא ב-GitHub היום.',
            '  המתנה פתוחה = השורה החדשה ביותר של הכותב, שהנמען שלה לא כתב אחריה, הפריט שלה לא נסגר,'
            ' והכותב לא דיווח "בוצע" אחריה.',
            '  מה לא נמדד: פסק שכתוב רק בטקסט בלוח; Approve על commit ישן; בקשות טיוטה;'
            ' המתנה שכותב שלה כתב שורה חדשה (הוחלפה); המתנה שהפריט שלה אינו בקשה במאגר הזה'
            ' או שאין לה קישור GitHub – היא נסגרת רק בתשובת הנמען או בדיווח בוצע.',
            '  קריאה בלבד: לא נכתב כלום ב-GitHub, לא שונה שום קובץ.']
    print('\n'.join(out))


# ---------- בדיקה עצמית ----------

def _t(minutes, base='2026-12-31T00:00:00+00:00'):
    return (datetime.fromisoformat(base) + timedelta(minutes=minutes)).isoformat()


def _pull(number, created, merged=None, state=None, draft=False, head='h', reviews=()):
    return {'number': number, 'created_at': created, 'merged_at': merged, 'closed_at': merged,
            'state': state or ('MERGED' if merged else 'OPEN'), 'draft': draft, 'head': head,
            'reviews': [dict(r) for r in reviews]}


def _comment(body, minutes, url=''):
    return {'created_at': _t(minutes), 'body': body, 'html_url': url}


def selftest():
    now = datetime.fromisoformat('2026-12-31T00:00:00+00:00')
    good = {'state': 'APPROVED', 'author': DEFAULT_REVIEWER, 'commit': 'h1'}
    cases = []

    # (1) חציון: רק מוזגו, טיוטות מוחרגות
    pulls = [_pull(1, _t(-600), merged=_t(-240)), _pull(2, _t(-600), merged=_t(0)),
             _pull(3, _t(-600), merged=_t(-540), draft=True), _pull(4, _t(-60))]
    st = merge_stats(pulls)
    cases.append(('חציון על 6 ו-10 שעות, טיוטה ופתוחה בחוץ',
                  st['count'] == 2 and abs(st['median_hours'] - 8.0) < 1e-9))
    cases.append(('בלי בקשות שמוזגו – אין חציון', merge_stats([])['median_hours'] is None))

    # (2) פסק ביקורת: רק Approve של הבודק על ה-head המדויק
    closed = [
        _pull(11, _t(-600), merged=_t(-60), head='h1', reviews=[good]),
        _pull(12, _t(-600), merged=_t(-60), head='h2',
              reviews=[dict(good, commit='h1')]),                      # Approve על commit ישן
        _pull(13, _t(-600), merged=_t(-60), head='h3',
              reviews=[dict(good, author='coderabbitai', commit='h3')]),  # חשבון אחר
        _pull(14, _t(-600), merged=_t(-60), head='h4',
              reviews=[dict(good, state='COMMENTED', commit='h4')]),   # לא Approve
        _pull(15, _t(-600), state='CLOSED', head='h5'),                # נסגרה בלי פסק
        _pull(16, _t(-600), merged=_t(-60), head='h6', draft=True, reviews=[good]),  # טיוטה
    ]
    v = verdict_stats(closed, DEFAULT_REVIEWER)
    cases.append(('5 בקשות סגורות שלא בטיוטה, 4 בלי פסק – 80%',
                  v['closed'] == 5 and v['no_verdict'] == 4 and abs(v['percent'] - 80.0) < 1e-9))
    cases.append(('פירוט מוזגו/נסגרו בלי פסק',
                  v['merged_no_verdict'] == 3 and v['unmerged_no_verdict'] == 1
                  and v['drafts_closed'] == 1 and v['examples'] == [12, 13, 14, 15]))
    cases.append(('בלי בקשות סגורות – אין אחוז', verdict_stats([], DEFAULT_REVIEWER)['percent'] is None))

    # (3) המתנות
    comments = [
        _comment('מאת: Alpha (מתאם)\n⏳ מחכה ל: Beta | מאז: ' + _t(-120) +
                 ' | נשאל ב: https://github.com/yosefbazz-lang/CRM-tool-2/issues/14', -120, 'c1'),
        _comment('מאת: Beta (בודק)\nעבר, ממשיך', -100),
        _comment('מאת: Gamma\n⏳ מחכה ל: Mu | מאז: ' + _t(-90) +
                 ' | נשאל ב: https://github.com/yosefbazz-lang/CRM-tool-2/pull/5', -90, 'c3'),
        _comment('מאת: Delta\n⏳ מחכה ל: Alpha | מאז: ' + _t(-20) +
                 ' | נשאל ב: https://github.com/yosefbazz-lang/CRM-tool-2/pull/6', -20, 'c4'),
        _comment('מאת: Epsilon\n⏳ מחכה ל: Alpha | מאז: ' + _t(-50) +
                 ' | נשאל ב: https://github.com/yosefbazz-lang/CRM-tool-2/pull/6', -50, 'c5'),
        _comment('מאת: Epsilon\nבוצע, נסגר', -40),
        _comment('מאת: Zeta\n⏳ מחכה ל: Alpha | מאז: ' + _t(-31) +
                 ' | נשאל ב: https://github.com/yosefbazz-lang/CRM-tool-2/issues/14', -31, 'c7'),
        _comment('מאת: Eta\n⏳ מחכה ל: Alpha | מאז: ' + _t(-30) +
                 ' | נשאל ב: https://github.com/yosefbazz-lang/CRM-tool-2/issues/14', -30, 'c8'),
        _comment('מאת: Theta\n⏳ מחכה ל: Alpha | מאז: ' + _t(-200) +
                 ' | נשאל ב: https://github.com/yosefbazz-lang/CRM-tool-2/issues/14', -200, 'c9'),
        _comment('מאת: Theta\n⏳ מחכה ל: Alpha | מאז: ' + _t(-5) +
                 ' | נשאל ב: https://github.com/yosefbazz-lang/CRM-tool-2/issues/14', -5, 'c10'),
        _comment('מאת: Iota\n⏳ מחכה ל: Alpha | מאז: 2026-12-30T20:00:00' +
                 ' | נשאל ב: https://github.com/yosefbazz-lang/CRM-tool-2/issues/14', -70, 'c11'),
        _comment('מאת: Kappa\n⏳ מחכה ל: Alpha | מאז: ' + _t(-70), -70, 'c12'),
    ]
    states = {('pull', 5): 'closed', ('pull', 6): 'open', ('issues', 14): 'open'}
    w = wait_stats(comments, states, now, 30)
    open_urls = sorted(x['url'] for x in w['open'])
    cases.append(('המתנות פתוחות: רק אלו שלא נענו, לא נסגרו ולא דווחו, ומעל 30 דקות',
                  open_urls == ['c11', 'c12', 'c7']))
    cases.append(('המתנה שנענתה, נסגרה או דווחה אינה נספרת',
                  w['resolved'] == {'תשובת הנמען': 1, 'הפריט נסגר': 1, 'דיווח בוצע': 1}))
    cases.append(('בדיוק 30 דקות אינו "מעל 30"', 'c8' not in open_urls))
    cases.append(('שורה חדשה של אותו כותב מחליפה את הישנה',
                  'c9' not in open_urls and w['superseded'] == 1 and w['under_threshold'] == 3))
    cases.append(('שעה בלי אזור זמן נופלת לשעת התגובה',
                  next(x['minutes'] for x in w['open'] if x['url'] == 'c11') == 70))
    cases.append(('שורה במבנה חסר נספרת ומסומנת',
                  next(x for x in w['open'] if x['url'] == 'c12')['complete'] is False
                  and w['complete'] == 8 and w['lines'] == 10))
    cases.append(('מתנה שפריט אחר מפנה אליו לא נספרת',
                  all(x['url'] != 'c1' for x in w['open'])))

    s = build_summary(pulls + closed, comments, states, DEFAULT_REVIEWER, now, 30)
    cases.append(('הסיכום מחזיר את שלושת המדדים',
                  set(s) >= {'merge', 'verdict', 'waits'} and s['waits']['open_count'] == 3
                  and s['verdict']['no_verdict'] == 6 and s['pulls'] == len(pulls) + len(closed)))

    bad = [name for name, ok in cases if not ok]
    for name, ok in cases:
        print(('✓' if ok else '✗'), name)
    print(f'baseline_metrics selftest: {len(cases) - len(bad)} of {len(cases)} as expected')
    return 0 if not bad else 1


# ---------- main ----------

def main(argv):
    args = argv[1:]
    if '--selftest' in args:
        return selftest()
    repo, board, reviewer = DEFAULT_REPO, DEFAULT_BOARD, DEFAULT_REVIEWER
    threshold, since, as_json = DEFAULT_THRESHOLD_MIN, None, False
    i = 0
    while i < len(args):
        a = args[i]
        if a in ('-h', '--help'):
            print(__doc__)
            return 0
        if a == '--json':
            as_json = True
        elif a in ('--repo', '--board', '--reviewer', '--threshold-min', '--since') and i + 1 < len(args):
            i += 1
            val = args[i]
            if a == '--repo':
                repo = val
            elif a == '--board':
                board = int(val)
            elif a == '--reviewer':
                reviewer = val
            elif a == '--threshold-min':
                threshold = int(val)
            else:
                since = parse_time(val) or (re.fullmatch(r'\d{4}-\d{2}-\d{2}', val) and
                                            datetime.fromisoformat(val + 'T00:00:00+00:00'))
                if since is None:
                    return _usage(f'--since "{val}" אינו תאריך, למשל 2026-12-25')
        else:
            return _usage(f'פרמטר לא מוכר: {a}')
        i += 1
    if repo.count('/') != 1:
        return _usage(f'--repo "{repo}" אינו בצורה owner/name')
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not token:
        return _usage('חסר GITHUB_TOKEN (או GH_TOKEN) בקריאה בלבד')

    all_pulls = fetch_pulls(repo, token)
    comments = fetch_comments(repo, board, token)
    # המצב של פריטי ההמתנה נבנה מכל ההיסטוריה, גם כשמודדים תקופה קצרה יותר.
    states = fetch_states(repo, all_pulls, comments, board, token)
    pulls = [p for p in all_pulls if parse_time(p['created_at']) >= since] if since else all_pulls
    summary = build_summary(pulls, comments, states, reviewer, datetime.now(timezone.utc),
                            threshold, repo=repo)
    summary['board'] = board
    summary['since'] = since.isoformat() if since else None
    if as_json:
        print(json.dumps(summary, ensure_ascii=False, indent=1))
    else:
        print_report(summary, since=since.isoformat() if since else None, board=board)
    return 0


def _usage(message):
    print(message)
    print('שימוש: GITHUB_TOKEN=... python3 tools/baseline_metrics.py '
          '[--repo owner/name] [--board 14] [--reviewer חשבון] [--threshold-min 30] '
          '[--since YYYY-MM-DDTHH:MM+02:00] [--json] | --selftest')
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
