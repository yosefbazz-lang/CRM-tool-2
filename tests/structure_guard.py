"""שלב 1 בסקירת המבנה (#14 7993505575, תנאי Muse ב-7993985995): מחסום נגד טלאים חדשים.
סופר מדדי מבנה בלי דפדפן, תוך שניות, ומשווה לקו הבסיס ב-tests/structure_baseline.json.
נכשל רק כשמדד עולה. ירידה מודפסת, ומעדכנים את קו הבסיס באותו PR (python tests/structure_guard.py --write).
עלייה מכוונת: מנמקים ב-#14, ומעדכנים את קו הבסיס באותו PR."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'tests', 'structure_baseline.json')
SRC = os.path.join(ROOT, 'src')

INFO = {'css_dup_any_context'}  # למעקב בלבד: כולל הגדרה מחדש בתוך @media, שהיא לרוב עיצוב לטלפון ולא טלאי

NAMES = {
    'css_dup_selectors': 'בוררים ב-CSS שמוגדרים ביותר מכלל אחד באותו הקשר (אותו קובץ ואותו @media)',
    'css_dup_selectors_3plus': 'מתוכם: בוררים שמוגדרים ב-3 כללים ויותר',
    'css_dup_any_context': 'בוררים ב-CSS שמופיעים ביותר מכלל אחד, כולל בתוך @media (כמו בסקירה; למעקב, לא חוסם)',
    'css_important': 'הגדרות !important ב-CSS',
    'js_escape_places': 'מקומות בקוד שבודקים את המקש Escape',
    'js_keydown_listeners': 'מאזינים ל-keydown',
    'fixmode_bytes': 'גודל הקוד ב-src/js/12-fixmode.js בבתים, בלי הערות, בלי השורות של מספר הגרסה ובלי טבלת מזהי הרכיבים (משתנות בכל גרסה בכוונה)',
    'builtin_prototype_patches': 'שינויים בפונקציות מובנות של הדפדפן (X.prototype.y=)',
}


def split_top(head):
    """מפצל רשימת בוררים לפי פסיק ברמה העליונה בלבד – לא פסיק בתוך סוגריים, כמו :is(a,b) או :not(a,b) (ביקורת GPT, #14 8002562597)"""
    out, depth, cur = [], 0, ''
    for ch in head:
        if ch in '([':
            depth += 1
        elif ch in ')]' and depth:
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    out.append(cur)
    return out


def css_rules(text):
    """מחזיר רשימה של (הקשר, בורר) לכל בורר בכל כלל. הקשר: '' ברמה העליונה, או תנאי ה-@media / @supports."""
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    out = []
    i, n = 0, len(text)
    stack = []  # הקשרים פתוחים
    buf = ''
    while i < n:
        c = text[i]
        if c == '{':
            head = buf.strip(); buf = ''
            if head.startswith('@'):
                stack.append(('at', re.sub(r'\s+', ' ', head)))
            else:
                ctx = ' | '.join(h for k, h in stack if k == 'at')
                if not any(k == 'keyframes' for k, _ in stack):
                    for sel in split_top(head):
                        s = re.sub(r'\s+', ' ', sel.strip())
                        if s:
                            out.append((ctx, s))
                stack.append(('rule', head))
            if head.startswith('@keyframes') or head.startswith('@-webkit-keyframes'):
                stack[-1] = ('keyframes', head)
        elif c == '}':
            if stack:
                stack.pop()
            buf = ''
        elif c == ';' and (not stack or stack[-1][0] != 'rule'):
            buf = ''  # @import וכדומה
        else:
            buf += c
        i += 1
    return out


def measure():
    m = {}
    dup = dup3 = imp = anyc = 0
    for fn in sorted(os.listdir(SRC)):
        if not fn.endswith('.css'):
            continue
        t = open(os.path.join(SRC, fn), encoding='utf-8').read()
        cnt = {}
        for key in css_rules(t):
            cnt[key] = cnt.get(key, 0) + 1
        dup += sum(1 for v in cnt.values() if v >= 2)
        dup3 += sum(1 for v in cnt.values() if v >= 3)
        by = {}
        for (ctx, sel), v in cnt.items():
            by[sel] = by.get(sel, 0) + v
        anyc += sum(1 for v in by.values() if v >= 2)
        imp += len(re.findall(r'!\s*important', re.sub(r'/\*.*?\*/', '', t, flags=re.S)))
    m['css_dup_selectors'] = dup
    m['css_dup_selectors_3plus'] = dup3
    m['css_dup_any_context'] = anyc
    m['css_important'] = imp
    js = ''
    jsdir = os.path.join(SRC, 'js')
    for fn in sorted(os.listdir(jsdir)):
        if fn.endswith('.js'):
            js += open(os.path.join(jsdir, fn), encoding='utf-8').read() + '\n'
    code = re.sub(r'/\*.*?\*/', '', js, flags=re.S)
    m['js_escape_places'] = len(re.findall(r"""['"]Escape['"]|['"]Esc['"]|keyCode\s*={2,3}\s*27""", code))
    m['js_keydown_listeners'] = len(re.findall(r"""addEventListener\(\s*['"]keydown['"]|onkeydown\s*[=:]""", code))
    fx = re.sub(r'/\*.*?\*/', '', open(os.path.join(jsdir, '12-fixmode.js'), encoding='utf-8').read(), flags=re.S)  # הערות לא נספרות
    fx = re.sub(r"\['(?:[^'\\]|\\.)*','[A-Z]{2,4}-\d+','(?:[^'\\]|\\.)*'\],?", '', fx)  # טבלת מזהי הרכיבים
    fx = '\n'.join(l for l in fx.split('\n') if not re.match(r'\s*const (CHANGED|CHANGED_S)\s*=', l) and not re.search(r'\bAPP_(VERSION|SEMVER)\b', l))  # רישום הגרסה ושורות קצרות שמציגות אותה
    m['fixmode_bytes'] = len(fx.encode('utf-8'))
    m['builtin_prototype_patches'] = len(re.findall(r'\b[A-Z]\w*\.prototype\.\w+\s*=(?!=)|\bP\.\w+\s*=\s*function', code))
    return m


def main():
    m = measure()
    if '--write' in sys.argv:
        json.dump({'note': 'קו בסיס לשלב 1 בסקירת המבנה. מעדכנים רק באותו PR שבו מדד ירד, או בעלייה מנומקת ב-#14.', 'metrics': m},
                  open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('נכתב קו בסיס:', m); return 0
    base = json.load(open(BASE, encoding='utf-8'))['metrics']
    up = []
    for k, v in m.items():
        b = base.get(k)
        mark = '✓'
        if b is None:
            mark = '✗'; up.append(k)
        elif v > b and k in INFO:
            mark = 'ℹ'
        elif v > b:
            mark = '✗'; up.append(k)
        elif v < b:
            mark = '↓'
        print(f'{mark} {NAMES.get(k, k)}: {v} (קו הבסיס: {b})')
    if up:
        print('✗ מדד עלה. אם העלייה מכוונת: לנמק ב-#14 ולעדכן את קו הבסיס באותו PR (python tests/structure_guard.py --write).')
        return 1
    if any(m[k] < base[k] for k in m):
        print('↓ מדד ירד. מעדכנים את קו הבסיס באותו PR: python tests/structure_guard.py --write')
    return 0


if __name__ == '__main__':
    sys.exit(main())
