"""בדיקה: אין נתונים אמיתיים של היזם במאגר (AGENTS.md, "בלי נתונים אמיתיים").
רצה ראשונה ב-tests.yml, על כל PR וכל שינוי ב-main. נכשלת על:
 1. כתובת מייל שאינה ברשימת הדמה (noreply, t.test, example).
 2. מספר טלפון שאינו ברשימת הדמה (tests/demo_phones.txt).
 3. שם או מייל מתוך רשימת השמות האמיתיים. הרשימה עצמה לא במאגר: כאן רק גיבוב (sha256) עם מלח סודי,
    שנמצא ב-GitHub כסוד REAL_DATA_SALT (כשהוגדר), ואצל הצוות מחוץ למאגר. בלי המלח – הבדיקה נכשלת (RMG-79.3ב).
 4. (ב-PR) commit שנחתם במייל שאינו noreply.
שימוש: python tests/no_real_data.py [BASE_SHA HEAD_SHA]
"""
import hashlib, os, re, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(R)
OK_MAIL = re.compile(r'(?i)^(noreply@anthropic\.com|noreply@openai\.com|noreply@github\.com|\d*\+?[a-z0-9-]*@users\.noreply\.github\.com|[^@]*@(t\.)?test|[^@]*@example\.(com|org))$')
MAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
PHONE = re.compile(r'(?<![\d.#\-a-fA-F])0(?:5\d|[2-489]|7\d)-?\d{3}-?\d{4}(?![\d])')
WORD = re.compile(r'[A-Za-z0-9._%+@-]+|[א-ת]+')
HEB_PREFIX = 'ובלמשכהד'
files = [f for f in subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.split('\n')
         if f and not f.endswith(('.png', '.jpg', '.gif', '.ico', '.woff', '.woff2'))]
demo = set(l.strip() for l in open('tests/demo_phones.txt', encoding='utf-8') if l.strip() and not l.startswith('#'))
salt = os.environ.get('REAL_DATA_SALT', '').strip()
hashes = set(l.split()[0] for l in open('tests/real_data.sha256') if l.strip() and not l.startswith('#'))
H = lambda s: hashlib.sha256((salt + s).encode('utf-8')).hexdigest()
bad = []
for f in files:
    try: s = open(f, encoding='utf-8').read()
    except Exception: continue
    for i, line in enumerate(s.split('\n'), 1):
        for m in MAIL.finditer(line):
            if not OK_MAIL.match(m.group(0)): bad.append(f'{f}:{i}: מייל שאינו דמה')
        for m in PHONE.finditer(line):
            if m.group(0) not in demo: bad.append(f'{f}:{i}: טלפון שאינו ברשימת הדמה (tests/demo_phones.txt)')
        if salt and hashes:
            w = WORD.findall(line)
            cand = set()
            for j, x in enumerate(w):
                xs = [x] + ([x[1:]] if len(x) > 2 and x[0] in HEB_PREFIX else [])
                cand.update(xs)
                if j + 1 < len(w): cand.update(y + ' ' + w[j + 1] for y in xs)
            if any(H(c) in hashes for c in cand): bad.append(f'{f}:{i}: שם או מייל מרשימת הנתונים האמיתיים')
# בדיקת הפתיחה 16/12: מיזוג נחתם בידי GitHub בכתובת החשבון שמיזג, והבדיקה בדקה רק את הקומיטים של ה-PR.
# עכשיו: המחבר והמבצע של כל קומיט בכל הענפים, כולל מיזוגים. בלי HEAD: ב-PR הוא קומיט הניסיון של GitHub (refs/pull/N/merge), שנחתם כמו מיזוג – נמנע רק בהגדרת החשבון. מאותה סיבה בלי refs/remotes/pull/*, שם actions/checkout שומר אותו. קומיט שכבר חשוף ודווח – רק לפי המזהה המלא שלו.
KNOWN = {l.split()[0] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'known_exposed_commits.txt'), encoding='utf-8') if l.strip() and not l.startswith('#')}
_log = subprocess.run(['git', 'log', '--branches', '--exclude=pull/*', '--remotes', '--tags', '--format=%H %ae %ce'], capture_output=True, text=True)
if _log.returncode != 0:
    bad.append('לא הצלחתי לקרוא את היסטוריית הקומיטים (git log --branches --remotes --tags, בלי pull/*)')
for l in _log.stdout.split('\n'):
    if l.strip():
        h, *ms = l.split()
        if h in KNOWN: continue
        for m in ms:
            if not OK_MAIL.match(m): bad.append(f'commit {h[:7]}: נחתם במייל שאינו noreply (כולל מיזוג)')
if len(sys.argv) == 3:
    for l in subprocess.run(['git', 'log', '--format=%h %ae %ce', f'{sys.argv[1]}..{sys.argv[2]}'], capture_output=True, text=True).stdout.split('\n'):
        if l.strip():
            h, *ms = l.split()
            for m in ms:
                if not OK_MAIL.match(m): bad.append(f'commit {h}: נחתם במייל שאינו noreply')
if not salt:
    # RMG-79.3ב, RMG-76.2ג: בדיקה שלא רצה אינה "עברה". בלי המלח – אדום, כדי ששום דבר לא ייראה ירוק בלי בדיקת השמות.
    print('::error::אין REAL_DATA_SALT – בדיקת השמות האמיתיים לא רצה, ולכן הבדיקה נכשלת (מיילים וטלפונים נבדקו). הסוד מוגדר בהגדרות המאגר ב-GitHub.')
    MISSING_SALT = True
else:
    MISSING_SALT = False
for b in bad: print('::error::' + b + ' – אסור נתונים אמיתיים במאגר (AGENTS.md). לא מצטטים כאן את הערך.')
print(f'נבדקו {len(files)} קבצים: ' + ('נמצאו %d בעיות' % len(bad) if bad else ('אין מיילים וטלפונים אמיתיים; השמות לא נבדקו ✗' if MISSING_SALT else 'אין נתונים אמיתיים ✓')))
sys.exit(1 if bad or MISSING_SALT else 0)
