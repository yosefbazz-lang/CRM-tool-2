# הוכחה ש-א-1 (tests/rules_fidelity.py) נכשלת על שינוי מכוון ועוברת על המקור (I-032.18, I-040K.7).
# יוצר עותקים זמניים: המקור כמו שהוא חייב לעבור; שינוי של תו אחד בטקסט, שורה שנוספה, שורה שנמחקה,
# ו-sha256 שני בראש הקובץ – כל אחד חייב להיכשל.
import os, shutil, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
chk = os.path.join(here, 'rules_fidelity.py')
src = os.path.join(here, '..', 'docs', 'rules', 'I-032.md')
MARK = '<!-- תחילת הטקסט מהמקור -->\n'
def run(text):
    d = tempfile.mkdtemp()
    p = os.path.join(d, 'x.md')
    open(p, 'w', encoding='utf-8').write(text)
    r = subprocess.run([sys.executable, chk, p], capture_output=True).returncode
    shutil.rmtree(d)
    return r
orig = open(src, encoding='utf-8').read()
head, body = orig.split(MARK, 1)
cases = {
    'המקור כמו שהוא': (orig, 0),
    'תו אחד שונה בטקסט': (head + MARK + body.replace('הצוות', 'הצות', 1), 1),
    'שורה שנוספה בסוף': (orig + '\nשורה חדשה\n', 1),
    'שורה שנמחקה': (head + MARK + body.split('\n', 1)[1], 1),
    'sha256 שני בראש': (head.replace('-->', '0' * 64 + '\n-->', 1) + MARK + body, 1),
}
ok = True
for name, (text, want) in cases.items():
    got = run(text)
    print(('✓ ' if got == want else '✗ ') + f'{name}: צפוי {want}, התקבל {got}')
    ok &= got == want
print('בדיקת הנאמנות נכשלת על שינוי מכוון ועוברת על המקור ✓' if ok else '::error::בדיקת הנאמנות לא תופסת שינוי מכוון')
sys.exit(0 if ok else 1)
