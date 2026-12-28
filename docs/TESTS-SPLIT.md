# פיצול עבודת "בדיקות קבועות" – מלאי, מימוש והוכחת כיסוי (OPENHANDS-TESTS-SPLIT-001)

מסמך זה הוא החבילה OPENHANDS-PACK-001: המלאי (OPENHANDS-TESTS-INVENTORY-001), המימוש
(OPENHANDS-TESTS-SPLIT-001) וההוכחה (OPENHANDS-TESTS-PROOF-001). כל המספרים כאן נמדדו מהריצה
האמיתית על `main`, לא הוערכו.

**בסיס המדידה:** `main` ב-`a76e165` (מיזוג #141), ריצה 52186146610 של "בדיקות קבועות",
27/12/2026, הסתיימה בירוק. שעון הריצה: 23:10:47 → 23:35:30 (24:42 דקות).

---

## 1. מלאי: מה רץ היום, שלב מול שלב (לפני הפיצול)

לעבודת `tests` ב-`.github/workflows/tests.yml` יש 19 שלבים. "זמן" הוא הזמן שנמדד בלוג של
הריצה שלמעלה; "תנאי" הוא מה שמדלג על השלב.

| # | שלב | פקודה / קובץ | זמן | תנאי |
| :-- | :-- | :-- | --: | :-- |
| 1 | checkout | `actions/checkout@v4`, `fetch-depth: 0` | 5s | – |
| 2 | setup-python | `actions/setup-python@v5`, 3.12 | <1s | – |
| 3 | מסלול (route) | `tests/fast_path.py` (עותק מהגרסה הקודמת) `BASE HEAD` → output `fast` | 0.1s | – |
| 4 | בדיקה עצמית של כלל המסלול | `tests/fast_path.py --selftest` | 0.08s | – |
| 5 | נאמנות הכללים המחולצים | `tests/rules_fidelity.py` && `tests/rules_fidelity_selftest.py` | 0.2s | – |
| 6 | מחסום נגד טלאים חדשים | `tests/structure_guard.py` && `--selftest` | 0.9s | – |
| 7 | בדיקת אופי Esc | `tests/esc_characterization.py` && `--selftest` | 0.13s | – |
| 8 | אין נתונים אמיתיים | `tests/no_real_data.py [BASE HEAD]` | 1.2s | – (דורש `REAL_DATA_SALT`) |
| 9 | שם קבוע ברישום | shell על `git log` (אזהרה בלבד) | 0.1s | PR בלבד |
| 10 | שער בנייה | `tools/build_sync.py` | 0.1s | PR בלבד |
| 11 | בדיקה עצמית של שער הבנייה | `tools/build_sync.py --selftest` | 0.2s | – |
| 12 | בונים `index.html` | `tools/build.py` | <1s | PR בלבד |
| 13 | התקנת דפדפן | `pip install playwright pillow` + `playwright install --with-deps chromium` | 22s | מסלול מלא |
| 14 | צילומי בסיס ל-T80 | `tests/shots.py /tmp/prev.html /tmp/t80/before` | 86s | מסלול מלא |
| 15 | שינוי בצילומי הבסיס | shell: `git diff` מול התווית `מראה-מאושר` | <1s | PR בלבד |
| 16 | אישור מראה בדחיפה ל-main | `gh api .../commits/$SHA/pulls` | 0.6s | push בלבד |
| 17 | כל הבדיקות הקבועות במקביל | `tests/test.py`, `tests/flow.py`, `tests/esc_behavior.py` (`--selftest` בכל אחת) | 1363s | מסלול מלא |
| 18 | עותק הדגמה | `tools/make_demo.py` | 0.06s | מסלול מלא |
| 19 | העלאת קבצים | `actions/upload-artifact@v4` (`demo/demo.html`, `tests/*.png`, `/tmp/t80`) | 3s | תמיד (במסלול מלא) |

### 1א. השכבה שמתחת לשלב 17 (בתוך `tests/test.py` ושתי הבדיקות שלידו)

זו השכבה שאסור להחסיר: שלב אחד במפה, אבל עשרות בדיקות בפנים.

| מה | איך הוא נקרא | תוצאות (מפתחות) בריצה |
| :-- | :-- | --: |
| `tests/test.py` – הבדיקות T1–T167 | `python test.py ../index.html` | 166 מפתחות, 165 מזהי T שונים |
| `tests/session_layout.py` | `import` + `run(b,H,res)` | 18 |
| `tests/session_links.py` | `import` + `run(b,H,res)` | 8 |
| `tests/session_editor.py` | `import` + `run(b,H,res)` | 6 |
| `tests/session_toast.py` | `import` + `run(b,H,res)` | 2 |
| `tests/dom_tabs_top.py` | `import` + `run(H,res)` | 2 |
| `tests/visual_late.py` | `import` + `run(H,res)` | 6 |
| `tests/dom_drag.py` | `import` + `run(H,res)` | 2 |
| `tests/visual_292b.py` | `import` + `run(H,res)` | 8 |
| `tests/protected.py` + `tests/protected.json` (T79) | `importlib` בזמן ריצה | חלק מ-166 |
| `tests/shots.py` (T80, השוואת פיקסלים מול `T80_BASE`) | `importlib` בזמן ריצה | חלק מ-166 |
| `tests/popups.py` (T92) | `importlib` בזמן ריצה | חלק מ-166 |
| `tests/rules_test.js` (T91) | `subprocess node` | חלק מ-166 |
| סריקת `src/js/*.js` (T95) + `docs/implog-archive-*.md` (T93) | קריאת קבצים | חלק מ-166 |
| `tests/helpers.py` + `tests/stub.js` | נתוני הדמה לכל הבדיקות | – |
| `tests/flow.py` + `tests/flow.js` | `python flow.py ../index.html /tmp/flow-summary.md` | 310 צעדים (4 ריצות: 390/1280 × בהיר/כהה + מקלדת הטלפון) |
| `tests/esc_behavior.py` | `python esc_behavior.py ../index.html` + `--selftest` | 12 |

**סה"כ בדיקות (assertions) בשלב 17 (מהדוח עצמו):** 166 + 310 + 12 = **488**. אפס כשלים בריצה.

### 1ב. מה בכלל לא רץ בעבודת "בדיקות קבועות" (כדי שלא ייחשב בטעות לכיסוי)

אלה בדיקות שקיימות במאגר ומחויבות על ידי עבודות אחרות, לא על ידי `tests.yml`:
`tests/layout.py`, `tests/layout_compare.py`, `tests/layout_compare_selftest.py` (workflow `layout`),
`tests/watchdog_selftest.py` (workflow `watchdog`), `tools/build.py --check` (workflow `main-guard`).

---

## 2. המימוש: שתי עבודות מקבילות ושער סופי

`tests.yml` עכשיו שלוש עבודות, ואותן 19 פקודות בדיוק:

| עבודה | מה עבר אליה | שלבים | זמן צפוי |
| :-- | :-- | --: | --: |
| `static` | שלבים 1–11 (בלי שלב 12: הבנייה עברה לעבודת הדפדפן) | 11 | ~12s |
| `browser` | שלב 12–19 (כולל checkout ו-setup משלו) | 10 (2 כפולים: checkout/setup) | ~1474s |
| `tests` | שער סופי בלבד | 1 | ~5s |

- `browser` תלוי ב-`static` (`needs: static`) ומקבל ממנו את תוצאת המסלול (`outputs.fast`), ולכן
  אין יותר `if` בכל שלב בנפרד – תנאי אחד ברמת העבודה. **זה כל ההבדל ההתנהגותי בקובץ.**
- **השער `tests`** (השם נשאר `tests` בכוונה, כי זה שם בדיקת החובה בהגנת `main`):
  - `static` חייב `success`. אחרת – אדום.
  - במסלול מהיר (`fast=true`): `browser` חייב להיות `skipped` או `success`. אחרת – אדום.
  - במסלול מלא: `browser` חייב `success`. אחרת – אדום.
  - `if: always()` — השער רץ גם כשעבודה נפלה, כדי לדווח במקום להיעלם.
- מסלול מהיר לא מכשיר דילוג של עבודה שנכשלה: `fast=true` נכתב רק אחרי שהמסלול עצמו עבר,
  וגם אז `static` חייב `success`.

---

## 3. הוכחה: לפני מול אחרי

### 3א. רשימת הפקודות – לפני מול אחרי

| פקודה | לפני (שלב) | אחרי (עבודה/שלב) | נשמרה? |
| :-- | :-- | :-- | :-- |
| `tests/fast_path.py BASE HEAD` | 3 | `static`/route | ✓ |
| `tests/fast_path.py --selftest` | 4 | `static` | ✓ |
| `tests/rules_fidelity.py` + `_selftest` | 5 | `static`, בלי `if` (דרישת ALWAYS_RUN) | ✓ |
| `tests/structure_guard.py` + `--selftest` | 6 | `static` | ✓ |
| `tests/esc_characterization.py` + `--selftest` | 7 | `static` | ✓ |
| `tests/no_real_data.py [BASE HEAD]` | 8 | `static` | ✓ |
| `git log` (שם חתימה) | 9 | `static`, PR בלבד | ✓ |
| `tools/build_sync.py` | 10 | `static`, PR בלבד | ✓ |
| `tools/build_sync.py --selftest` | 11 | `static` | ✓ |
| `tools/build.py` | 12 | `browser`, PR בלבד | ✓ |
| `pip install playwright pillow` + `install chromium` | 13 | `browser` | ✓ |
| `tests/shots.py` (צילומי בסיס ל-T80) | 14 | `browser` | ✓ |
| דלת צילומי הבסיס (`מראה-מאושר`) | 15 | `browser`, PR בלבד | ✓ |
| `gh api` לאישור מראה בדחיפה | 16 | `browser`, push בלבד | ✓ |
| `tests/test.py` | 17 | `browser`, אותה שורה | ✓ |
| `tests/flow.py` | 17 | `browser`, אותה שורה | ✓ |
| `tests/esc_behavior.py` + `--selftest` | 17 | `browser`, אותה שורה | ✓ |
| `tools/make_demo.py` | 18 | `browser` | ✓ |
| `actions/upload-artifact@v4` | 19 | `browser`, `if: always()` | ✓ |
| – | – | **חדש:** שער `tests` | חדש, לא בדיקה |

**ספירה:** 19 פקודות לפני, 19 אחרי, 0 הוסרו, 0 שונו (חוץ מהזזת תנאי המסלול לרמת העבודה),
0 בדיקות חדשות. נוסף שלב אחד שהוא שער, לא בדיקה.

**בדיקה מכנית, לא ידנית** (`yaml.safe_load` על `git show main:.github/workflows/tests.yml`
מול הקובץ החדש, השוואת גוף כל שלב ב-`run:`/`uses:`):

```
old steps 19 new steps 22
new step bodies not present in old: 1
  NEW: שער – שתי העבודות עברו (או מסלול מהיר תקין ומדווח) | job tests
old step bodies missing from new: 0
```

‏22 = 19 הישנים + 2 כפולים (`checkout`/`setup` בעבודה השנייה) + 1 שער. אפס גופים שאבדו.

**מספרי ה-assertions לא משתנים:** 488 (166 + 310 + 12) — הם תוצאה של אותם קבצים, שלא נגעתי בהם.

### 3ב. סיכון כיסוי חסר – ומה מונע אותו

| סיכון | מה קורה היום אם הוא מתממש | ההגנה |
| :-- | :-- | :-- |
| עבודה שנפלה לא מורידה את `tests` | מיזוג על בדיקה אדומה | השער בודק `needs.*.result` במפורש; `skipped` מותר רק כשהמסלול המהיר התיר, ורק ל-`browser` |
| שער שמדלג על עצמו | "בדיקה שלא רצה" נחשבת עבר | `if: always()`; הערכים מודפסים בלוג (`static=… browser=… fast=…`) |
| שכפול/החסרת שלב בהעברה | בדיקה נעלמת בשקט | טבלת 3א + הבדיקה העצמית של `tests/fast_path.py`, שקוראת את `tests.yml` ונכשלת אם בדיקה מ-`ALWAYS_RUN` לא נמצאת בשלב בלי תנאי |
| שינוי שם בדיקת החובה | הגנת `main` דורשת בדיקה שלא קיימת, וכל המיזוגים נחסמים | שם העבודה נשאר `tests`; ראו 4א |
| `fast` שלא מגיע ל-`browser` | מסלול מלא ירוץ על PR של מסמכים (או להיפך: מסלול מהיר על קוד) | `outputs.fast: ${{ steps.route.outputs.fast }}`; אם התוצאה חסרה, `browser` רץ (מסלול מלא, בטוח) |

### 3ג. מה CI צריך להראות על ה-head המדויק (בשביל פסק Delta)

על ה-head של ה-PR (לא על `main`), בריצת "בדיקות קבועות":

1. שלוש עבודות מסומנות בדוח הריצה: `static`, `browser`, `tests`.
2. `static` ירוק, ובלוג שלו: `✓ הגדרות הבדיקות → מלא` (route), `הבדיקה העצמית: עברה` (fast_path),
   `כללים מחולצים: … תואמים`, `✓ כל הבדיקות העצמיות עברו` (structure_guard, esc_characterization),
   `נבדקו N קבצים: אין נתונים אמיתיים ✓`, `הבדיקה העצמית: עברה` (build_sync).
3. `browser` ירוק, ובלוג שלו: `test.py rc=0`, `flow.py rc=0`, `esc_behavior.py rc=0`, שלושת
   `seconds=` , וספירות זהות ל-3א: 166 ✓ ב-`test.py`, `310 צעדים, 0 נכשלו` ב-`flow.py`, 12 ✓
   ב-`esc_behavior.py`. אותו `T80` בלי "מסכים שהשתנו".
4. `tests` ירוק, ובלוג שלו: `static=success browser=success fast=false` ואז
   `✓ עבודת הדפדפן עברה – כל הבדיקות רצו` ו-`✓ שני החלקים עברו – 'בדיקות קבועות' ירוק`.
5. שם בדיקת החובה בדוח ה-PR נשאר `tests` (לא `static` ולא `browser`).

### 3ד. מה לא נבדק, ולמה

- **לא נמדד זמן על ריצה ירוקה של המבנה החדש לפני הפתיחה** – GitHub מריץ את הגרסה החדשה
  בריצה של ה-PR עצמו, וזה מה ש-3ג דורש. לפני הריצה הזו אין הוכחה שהשער מדווח.
- **מקרה "עבודה שנפלה" לא הוכח בכוונה ב-GitHub** (מוטציה שמייצרת כשל): אין הרשאה להריץ
  ענף בדיקה מזוהם, וזה גם בזבוז דקות. ההוכחה היא קריאת ה-YAML והלוגיקה ב-`run` (שער עם
  `if: always()` ובלוקים מפורשים), ובדיקת מצב "מסלול מהיר" תתקבל מהריצה של 3ג (fast=false).
- **הגדרות הגנת `main` לא נקראו מהמקור:** ה-API מחזיר 403 לטוקן הזה
  (`Resource not accessible by integration`). שמות בדיקות החובה (`tests`, `layout`,
  `צילומי לפני ואחרי`) נלקחו מ-check-runs אמיתיים על PR #142. לכן השער שומר על השם `tests`.

---

## 4. מה זה נותן ומה זה לא נותן (מדוד, לא הערכה)

- **רווח אמיתי:** כשל בשלב סטטי מדווח אחרי ~12 שניות ובשם `static`, ולא אחרי 25 דקות; אפשר
  להריץ מחדש רק את העבודה שנכשלה; הלוגים מופרדים (סטטי / דפדפן / שער).
- **לא נותן רווח זמן על ריצה ירוקה:** 1363 מתוך 1474 השניות של עבודת הדפדפן הן `tests/test.py`,
  ו-`flow.py` (355s) ו-`esc_behavior.py` (64s) כבר רצים במקביל אליו. המסלול הקריטי נשאר
  `tests/test.py`, ולכן הזמן הכולל נשאר ~25 דקות, בתוספת ~5 שניות של השער.
- **הצעד הבא שיתן רווח זמן – פרוסה נפרדת, לא כאן:** פיצול `tests/test.py` לשתי פרוסות
  (למשל T1–T99 / T100–T167). דרישה מחייבת לאותה פרוסה: איחוד מפתחות התוצאה של שתי הפרוסות
  שווה בדיוק ל-166 המפתחות של היום, מוכח בשתי רשימות ממוינות, ושתי הפרוסות רצות זו לצד זו.
  זה שינוי בקובץ של 3,600 שורות, ולכן הוא טיוטה נפרדת עם הוכחת שוויון, ולא הרחבה של ה-PR הזה.

## 5. חסמים מדויקים

1. **קריאת הגדרות הגנת `main`** – 403 לטוקן. לא חוסם את המימוש (השם `tests` נשמר), אבל מונע
   אימות ישיר שהרשימה ב-GitHub זהה. מי שצריך: בעל הרשאות admin במאגר.
2. **הוכחת "עבודה שנפלה ⇒ tests אדום"** – דורשת ריצה עם כשל מכוון. לא בוצע (3ד).
