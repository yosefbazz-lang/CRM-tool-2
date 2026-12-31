"""הוכחת מוטציות קבועה (OPENHANDS-QUEUE-007 פרוסה 9).

שותל תקלה מכוונת בעותק של index.html, מריץ את הבדיקה שאמורה לתפוס אותה, ובודק שהיא נופלת.
הרצה ידנית או שבועית – לא בכל PR (כל שורה מריצה בדיקת דפדפן שלמה).

  python3 tools/build.py && python3 tools/mutation_proof.py
  python3 tools/mutation_proof.py --only=dates      # שורה אחת
  python3 tools/mutation_proof.py --list

קוד יציאה 1 אם מוטציה לא נתפסה – כלומר הבדיקה שלה לא בודקת את מה שהיא מצהירה.
בדיקה שקובץ שלה עוד לא קיים בעץ הזה (PR שעוד לא מוזג) מדווחת כדילוג, לא ככישלון.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (מזהה, מה שותלים, קובץ המקור שבו מחפשים, מה מחפשים, במה מחליפים, הבדיקה שאמורה ליפול)
PLANTS = (
    ('xss-card',
     'ציור כותרת הכרטיס עובר ל-innerHTML',
     'index.html',
     'if(bd) bd.textContent=titleOf(t)',
     'if(bd) bd.innerHTML=titleOf(t)',
     'tests/injection.py'),
    ('dates',
     'דחיפת תאריך במקום גזירה לסוף החודש',
     'index.html',
     'const last=new Date(y,m+1,0).getDate(); d=new Date(y,m,Math.min(day,last));',
     'd=new Date(y,m,day);',
     'tests/edge_cases.py'),
    # מקרי קצה (EDGE-001, תנאים פתוחים מסקירת CodeRabbit על #191): ארבעה מעברים כוזבים שנמצאו בבדיקה
    # ותוקנו. כל שורה מוודאת שהבדיקה המתוקנת נופלת על המצב השבור שהיא באה לתפוס.
    ('edge-all-tab',
     '"כל הפתוחות" בלי המשימה הארוכה – חריגה נמדדת על מסך בלי הבדיקה (case_long_word)',
     'index.html',
     "if(t.status==='inbox') patch.status='open';",
     '/* mutant */',
     'tests/edge_cases.py'),
    ('edge-single-char',
     'תו בודד מציג "undefined" לרגע – בדיקת הטקסט השבור רצה רק אחרי התו האחרון (case_search_specials)',
     'index.html',
     'if(!(q.length>=2||/^\\d+$/.test(n))){box.hidden=true;hint.hidden=false;return}',
     "if(!(q.length>=2||/^\\d+$/.test(n))){box.hidden=true;hint.hidden=false;"
     "if(q==='%'){box.hidden=false;box.replaceChildren(el('div',{class:'rhead'},'undefined'))}return}",
     'tests/edge_cases.py'),
    ('edge-dup-contact',
     'מחיקת איש קשר מוחקת את הכפול האחר במקום את זה שלחצו עליו (case_duplicate_contacts)',
     'index.html',
     'async function remove(coll,id,msg){\n  const arr=store(coll); const t=arr.find(x=>x.id===id); if(!t) return;',
     'async function remove(coll,id,msg){\n  const arr=store(coll); const t=arr.find(x=>x.id===id); if(!t) return;\n'
     "  if(coll==='contacts'){const o=arr.find(c=>c.id!==id&&c.name===(arr.find(y=>y.id===id)||{}).name); if(o) id=o.id;}",
     'tests/edge_cases.py'),
    ('edge-contact-rows',
     'תוצאות החיפוש מציגות אנשי קשר לא קשורים – הספירה ספרה רק משימות (case_search_specials)',
     'index.html',
     "  hint.hidden=true; box.hidden=false;\n  const cs=contacts.filter(c=>contactMatch(c,q));",
     "  hint.hidden=true; box.hidden=false;\n  const cs=contacts.slice(0,3);",
     'tests/edge_cases.py'),
    ('esc-card',
     'Esc מפסיק לסגור את כרטיס המשימה',
     'index.html',
     "escBubble(5,e=>{if(e.defaultPrevented||document.querySelector('.xask'))return;",
     'escBubble(5,e=>{return;',
     'tests/keyboard.py'),
    ('no-delete',
     'המחיקה לא מוחקת (בדיקת גיבוי ושחזור הייתה עוברת בלי לבדוק כלום)',
     'index.html',
     'async function remove(coll,id,msg){',
     'async function remove(coll,id,msg){ return;',
     'tests/backup_roundtrip.py'),
    ('focus-ring',
     'הסרת טבעת הפוקוס מהכפתורים',
     'index.html',
     'outline:2px solid var(--accent)',
     'outline:none',
     'tests/keyboard.py'),
)


def run_test(path, html, timeout):
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    try:
        p = subprocess.run([sys.executable, path, html], cwd=ROOT, capture_output=True,
                           text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return None, f'עבר זמן ({timeout}s)'
    out = (p.stdout or '') + (p.stderr or '')
    tail = [l for l in out.strip().splitlines() if l.strip()]
    return p.returncode, (tail[-1] if tail else '')


def main(argv):
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('--only', default='')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--timeout', type=int, default=900)
    ap.add_argument('--keep', action='store_true', help='להשאיר את העותקים השבורים לבדיקה')
    a = ap.parse_args(argv)
    if a.list:
        for pid, what, _f, _o, _n, test in PLANTS:
            print(f'{pid:12} {test:28} {what}')
        return 0
    src_path = os.path.join(ROOT, 'index.html')
    if not os.path.exists(src_path):
        print('✗ אין index.html – קודם python3 tools/build.py')
        return 1
    src = open(src_path, encoding='utf-8').read()
    tmp = tempfile.mkdtemp(prefix='mutproof-')
    caught, missed, skipped = [], [], []
    try:
        for pid, what, _f, old, new, test in PLANTS:
            if a.only and pid != a.only:
                continue
            tpath = os.path.join(ROOT, test)
            if not os.path.exists(tpath):
                print(f'— {pid}: דילוג, {test} עוד לא בעץ')
                skipped.append(pid)
                continue
            if old not in src:
                print(f'✗ {pid}: נקודת המוטציה לא נמצאה ב-index.html ({what})')
                missed.append(pid)
                continue
            broken = os.path.join(tmp, pid + '.html')
            with open(broken, 'w', encoding='utf-8') as fh:
                fh.write(src.replace(old, new))
            code, last = run_test(tpath, broken, a.timeout)
            if code == 0:
                print(f'✗ {pid}: {test} עברה על כלי שבור — {what}')
                missed.append(pid)
            elif code is None:
                print(f'— {pid}: דילוג, {last}')
                skipped.append(pid)
            else:
                print(f'✓ {pid}: {test} נפלה כמו שצריך — {what} ({last})')
                caught.append(pid)
    finally:
        if a.keep:
            print(f'העותקים השבורים: {tmp}')
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f'\nסה"כ: {len(caught)} נתפסו, {len(missed)} לא נתפסו, {len(skipped)} דולגו')
    if missed:
        print('מוטציות שלא נתפסו: ' + ', '.join(missed))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
