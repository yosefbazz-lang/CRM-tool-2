"""בדיקת למידות: כל טקסט שהמשתמש רואה הוא בעברית, ואין הודעת שגיאה בלי הסבר בעברית.

הכלי כולו בעברית (RTL). טקסט באנגלית, קוד שגיאה גולמי או סמל בודד שמגיע למסך
בלי מילה בעברית — נכשל. המופעים הקיימים (סמלים: ✕, ▾, " · ", תחילית "http ")
רשומים ב-hebrew_labels_baseline.txt; מופע חדש נכשל.

    python3 tools/checks/check_labels_hebrew.py
    python3 tools/checks/check_labels_hebrew.py --selftest
"""
import glob
import os
from collections import Counter
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASELINE = os.path.join(HERE, 'hebrew_labels_baseline.txt')
HEB = re.compile(r'[\u0590-\u05FF]')
TEXT_TAGS = re.compile(r'<(button|label|option|th)\b[^>]*>(.*?)</\1>', re.S)
ATTRS = re.compile(r'(placeholder|title|aria-label)\s*=\s*"([^"]*)"')
JS_LITERAL = re.compile(r"\.(textContent|placeholder|title)\s*=\s*(['\"])((?:(?!\2).)*)\2")
JS_ERROR = re.compile(r"(?:alert|Error)\(\s*(['\"])((?:(?!\1).)*)\1")


def squash(text):
    return re.sub(r'\s+', ' ', text).strip()


def scan_template(path):
    out = []
    with open(path, encoding='utf-8') as fh:
        html = fh.read()
    for tag, inner in TEXT_TAGS.findall(html):
        text = squash(re.sub(r'<[^>]+>', '', inner))
        if text and not HEB.search(text):
            out.append((f'template|<{tag}>|{text}', 'טקסט בלי עברית'))
    for attr, value in ATTRS.findall(html):
        value = squash(value)
        if value and not HEB.search(value):
            out.append((f'template|{attr}|{value}', 'מאפיין בלי עברית'))
    return out


def scan_js(folder):
    out = []
    for path in sorted(glob.glob(os.path.join(folder, '*.js'))):
        name = os.path.basename(path)
        with open(path, encoding='utf-8') as fh:
            src = fh.read()
        for prop, _q, value in JS_LITERAL.findall(src):
            value = squash(value)
            if value and not HEB.search(value):
                out.append((f'js|{name}|{prop}|{value}', 'טקסט שנכתב למסך בלי עברית'))
        for _q, value in JS_ERROR.findall(src):
            value = squash(value)
            if value and not HEB.search(value):
                out.append((f'js|{name}|error|{value}', 'הודעת שגיאה בלי הסבר בעברית'))
    return out


def load_baseline(path=BASELINE):
    try:
        with open(path, encoding='utf-8') as fh:
            return [squash(l) for l in fh if l.strip() and not l.startswith('#')]
    except OSError:
        return []


def compare(found, baseline):
    """השוואה לפי מספר מופעים: שלושה כפתורי ✕ בתבנית הם שלושה מופעים, לא אחד."""
    have = Counter(k for k, _ in found)
    base = Counter(baseline)
    why = {k: w for k, w in found}
    new = [(k, why[k], have[k] - base.get(k, 0))
           for k in have if have[k] > base.get(k, 0)]
    stale = [k for k in base if base[k] > have.get(k, 0)]
    return new, stale


def run(root=ROOT, baseline_path=BASELINE):
    found = scan_template(os.path.join(root, 'src', 'template.html'))
    found += scan_js(os.path.join(root, 'src', 'js'))
    new, stale = compare(found, load_baseline(baseline_path))
    lines = [f'מופעים שנבדקו: {len(found)} | ברשימת הבסיס: {len(load_baseline(baseline_path))}']
    for key, why, extra in new:
        lines.append(f'✗ {why} ({extra} מופעים חדשים): {key[:120]}')
    for key in stale:
        lines.append(f'! רשומת בסיס שאינה קיימת יותר (אפשר להסיר): {key[:120]}')
    if new:
        lines.append('כלל: כל טקסט למשתמש בעברית, והודעת שגיאה מסבירה מה קרה — לא קוד שגיאה גולמי.')
        return 1, lines
    lines.append('✓ כל הטקסט שהמשתמש רואה הוא בעברית (או סמל רשום בבסיס)')
    return 0, lines


def selftest():
    bad = []
    tmpl_ok = '<button>שמור</button><input placeholder="חפש">'
    tmpl_bad = '<button>Save</button><input placeholder="Search code LE-7">'
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, 'src', 'js'))
        tpl = os.path.join(d, 'src', 'template.html')
        base = os.path.join(d, 'base.txt')
        with open(tpl, 'w', encoding='utf-8') as fh:
            fh.write(tmpl_ok)
        open(base, 'w', encoding='utf-8').write('')
        rc, _ = run(d, base)
        if rc != 0:
            bad.append('תבנית תקינה לא עברה')
        with open(tpl, 'w', encoding='utf-8') as fh:
            fh.write(tmpl_bad)
        rc, lines = run(d, base)
        if rc != 1:
            bad.append('טקסט באנגלית בתבנית לא הפיל את הבדיקה')
        if not any('template|<button>|Save' in l for l in lines):
            bad.append('הדוח לא סימן את הכפתור באנגלית')
        with open(base, 'w', encoding='utf-8') as fh:
            fh.write('template|<button>|Save\ntemplate|placeholder|Search code LE-7\n')
        rc, _ = run(d, base)
        if rc != 0:
            bad.append('מופעים רשומים בבסיס לא עברו')
        js = os.path.join(d, 'src', 'js', 'x.js')
        with open(js, 'w', encoding='utf-8') as fh:
            fh.write("el.textContent='Save';\nalert('LE-7');\n")
        rc, lines = run(d, base)
        if rc != 1:
            bad.append('טקסט או שגיאה בלי עברית ב-js לא הפילו')
        if not any('js|x.js|error|LE-7' in l for l in lines):
            bad.append('הודעת שגיאה בלי הסבר לא סומנה')
        with open(js, 'w', encoding='utf-8') as fh:
            fh.write("el.textContent='שמור';\nalert('לא הצלחתי לשמור, נסה שוב');\n")
        rc, _ = run(d, base)
        if rc != 0:
            bad.append('טקסט עברי תקין ב-js לא עבר')
    if bad:
        print('הבדיקה נכשלה בבדיקה העצמית:')
        for b in bad:
            print(' -', b)
        return 1
    print('✓ בדיקת עברית: אנגלית בתבנית ובהודעה נופלת, עברית עוברת, ובסיס מחריג סמלים')
    return 0


def main(argv):
    if '--selftest' in argv:
        return selftest()
    rc, lines = run()
    print('\n'.join(lines))
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
