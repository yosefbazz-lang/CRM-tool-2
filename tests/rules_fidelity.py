# א-1 (docs/rules/I-032-proposals.md): כל קובץ כלל מחולץ ב-docs/rules/ עם השורה "תחילת הטקסט מהמקור"
# חייב להתאים ל-sha256 היחיד שכתוב בראש הקובץ. שינוי במילה בטקסט, בלי ייצוא חדש מהדרייב, נכשל.
# הבדיקה הזו לא קוראת את הדרייב: היא מוכיחה רק שהקובץ במאגר לא השתנה. ההשוואה לדרייב היא ביקורת שבועית נפרדת.
# שימוש: python3 tests/rules_fidelity.py [תיקייה או קבצים]. ברירת מחדל: docs/rules
import hashlib, os, re, sys
MARK = '<!-- תחילת הטקסט מהמקור -->\n'.encode()
def check(path):
    data = open(path, 'rb').read()
    if MARK not in data:
        return None
    head, body = data.split(MARK, 1)
    hashes = re.findall(rb'\b[0-9a-f]{64}\b', head)
    if len(hashes) != 1:
        return f'{path}: בראש הקובץ צריך להיות sha256 אחד בדיוק, נמצאו {len(hashes)}'
    if hashlib.sha256(body).hexdigest().encode() != hashes[0]:
        return f'{path}: הטקסט שמתחת לשורה "תחילת הטקסט מהמקור" לא תואם ל-sha256 שבראש הקובץ'
    return ''
def main(args):
    paths = []
    for a in args or [os.path.join(os.path.dirname(__file__), '..', 'docs', 'rules')]:
        paths += sorted(os.path.join(a, f) for f in os.listdir(a) if f.endswith('.md')) if os.path.isdir(a) else [a]
    errors, checked = [], 0
    for p in paths:
        r = check(p)
        if r is None:
            continue
        checked += 1
        if r:
            errors.append(r)
    for e in errors:
        print('::error::' + e)
    if not errors:
        print(f'כללים מחולצים: {checked} קבצים תואמים ל-sha256 שבראשם ✓')
    return 1 if errors else 0
if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
