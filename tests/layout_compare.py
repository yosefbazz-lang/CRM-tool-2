# IMP-347: משווה שני דוחות של tests/layout.py (לפני ואחרי השינוי) ומחזיר כישלון רק על שגיאות פריסה חדשות.
# כך הבדיקה עוצרת מיזוג של שינוי שמוסיף שגיאה, בלי להיכשל על שגיאות ישנות שעוד לא תוקנו.
# python3 tests/layout_compare.py <report.json לפני> <report.json אחרי> [<קובץ סיכום>]
import json, re, sys


def key(width, screen, issue):
    lv, msg, el = issue
    el = re.sub(r'\s*«[^»]*»', '', el)                 # בלי הטקסט שבתוך הרכיב (משתנה מנתון לנתון)
    el = re.sub(r'(#[a-z]+-)[a-z0-9]{5,}', r'\1*', el)  # מזהה אקראי של משימה חדשה
    el = re.sub(r'\(\d[^)]*\)|\d+', '#', el)           # בלי מספרים (רוחב בנקודות, מספר משימה)
    return f'{width}|{screen}|{msg}|{el}'


def errors(path):
    # פער 11 בסקירה: סופרים מופעים לכל מפתח, לא רק סוגים – מופע נוסף של שגיאה ישנה הוא שגיאה חדשה
    out = {}
    for r in json.load(open(path, encoding='utf-8')):
        for i in r['issues']:
            if i[0] == 'error':
                out.setdefault(key(r['width'], r['screen'], i), []).append((r, i))
    return out


if __name__ == '__main__':
    before, after = errors(sys.argv[1]), errors(sys.argv[2])
    new = [x for k in after for x in after[k][len(before.get(k, [])):]]
    fixed = sum(max(0, len(before[k]) - len(after.get(k, []))) for k in before)
    left = sum(len(v) for v in after.values())
    lines = [f'# בדיקת פריסה מול הגרסה הקודמת: {len(new)} שגיאות חדשות, {fixed} תוקנו, {left} נשארו', '']
    for r, i in new:
        lines.append(f"- ❌ {r['title']} – {r['device']} ({r['width']}): {i[1]}: {i[2]}")
    txt = '\n'.join(lines)
    print(txt)
    if len(sys.argv) > 3:
        open(sys.argv[3], 'a', encoding='utf-8').write(txt + '\n')
    sys.exit(1 if new else 0)
