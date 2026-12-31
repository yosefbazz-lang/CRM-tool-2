# DATA-MAP-001 — מפת אחסון ונתונים של הכלי (שלב 1 של DATA-INDEPEND-001)

מאת: OpenHands (trial). מסמך בלבד — לא שונה שום קוד, לא שונו הגדרות, לא נגעתי בכלי החי ולא בנתונים אמיתיים.

**נקודת עצירה:** מי עובד — OpenHands (trial) · מה נעשה — מיפוי מלא של מקומות האחסון מהקוד, של נתיבי הגיבוי והשחזור, ושל התלות בסביבת ה־Artifact, במסמך הזה · מה הצעד הבא — ביקורת של מי שלא בנה, ואז שלב 2 של DATA-INDEPEND-001 (החלפת מקום הנתונים מאחורי שכבת השמירה).

מקור: `main` commit `90549d5` (ענף `openhands/data-map-001` יוצא ממנו), `APP_VERSION` 292 (`0.30.1`).
נקראו: כל 19 הקבצים ב־`src/js/`, `src/template.html`, `src/schema.md`, `index.html` (רק כדי לאמת שהוא מכיל את אותו קוד בדיוק), ו־`tests/stub.js` (כדי לאמת את חוזה ה־API שהבדיקות מדמות).

---

## 1. השורה התחתונה

לכלי יש שני מקומות שמירה בלבד, ושניהם בדפדפן של ה־Artifact:

1. **מאגר מסמכים** שמגיע מ־`window.claude.use('db')` — ארבעה אוספים: `tasks`, `contacts`, `versions`, `meta`. כל קוד הכלי מגיע אליו דרך `src/js/01-store.js` בלבד.
2. **`localStorage` של הדפדפן** — שני מפתחות של מצב תצוגה בלבד (`brief-open`, `tab`), בלי נתוני משימות ואנשי קשר.

בנוסף, שני דברים שאינם "הנתונים" אבל בלי החלפה שלהם הכלי לא שלם:

- **קבצי מצורפים** באחסון נפרד (`assets` + קריאה מ־`/_blob/<id>`). במשימה נשמר רק המזהה והמטא־דאטה.
- **יציאה החוצה**: הורדות (`downloads`), דרייב ובדיקת המייל (`mcp`), ו"שאל את Claude" (`sample`).

מסקנה מעשית אחת שכבר נראית מהמיפוי: **הקוד לא נשען על מיזוג שדות פנימיים בתוך מסמך.** כל כתיבה עם `set` כותבת מסמך שלם, וכל עדכון חלקי עובר ב־`update`. לכן חוזה אחסון מינימלי (מרחב מפתחות + `set` שלם + `update` חלקי + `delete` + האזנה לשינויים) מספיק, ואין צורך במנוע מסמכים עם סמנטיקות מיזוג.

---

## 2. שכבת השמירה: `src/js/01-store.js`

קובץ זה הוא המקום היחיד שפונה ל־`db` (מוגן א.+ב., IMP-326). שש פונקציות:

| פונקציה | מה היא עושה מול המאגר | משמעות |
| :-- | :-- | :-- |
| `Store.doc(coll,id)` | `db.collection(coll).doc(id)`; בלי `id` — מסמך חדש עם מזהה שהמאגר מקצה (`ref.id`) | מחזיר **הפניה** בלבד, לא קורא |
| `Store.update(coll,id,patch)` | `...doc(id).update(patch)` | עדכון חלקי של השדות ב־`patch` |
| `Store.set(coll,id,data)` | `...doc(id).set(data)` | כתיבת מסמך שלם (יוצר אם אין) |
| `Store.del(coll,id)` | `...doc(id).delete()` | מחיקת מסמך |
| `Store.data(g)` | עטיפה ל־`g.data()`, או `null` אם אין רשומה | קריאה חד־פעמית מהתמונה שחזרה מ־`get()` |
| `Store.watch(coll,onSnap,onErr,h)` | `(h||db).collection(coll).onSnapshot(...)` | האזנה לכל האוסף; מחזיר פונקציית ניתוק |

מה שחשוב לדעת על הגבולות של השכבה הזאת:

- **שתי כתיבות עוקפות את `save()`:** `src/js/04-contact-form.js` (שמירת איש קשר מתוך חלון העריכה של משימה, כשמועבר `opts.onDone`) ו־`src/js/03-stages.js` (`contactsEditor.persist`, עדכון `contact_ids` בשורה החיה). שתיהן קוראות `Store.update` ישירות, ולכן **אין בהן לא גרסה קודמת ולא "בטל"** — יש בהן רק החזרת הערכים למסך כשהשמירה נכשלת.
- **נעילה אופטימית לא עוברת ב־Store:** `allocNum` (מספרי משימות) ו־`fileBackup` (גיבוי קבצים) קוראים ל־`ref.acquire({holder,ttlMs})` על הפניה שהגיעה מ־`Store.doc`. זו הרחבה של המאגר ולא אחת משש הפונקציות. הקוד בודק `if(typeof ref.acquire==='function')`, כלומר **יש נפילה חיננית** כשאין `acquire`.
- אתחול החיבור עצמו (שתי נקודות בלבד): `src/js/11-mail.js` — `db=await window.claude?.use?.('db')` ואז שלושת ה־watchers; ו־`src/js/12-log.js` — `use('db')` נוסף כדי להאזין ל־`meta` (תזכורת הגיבוי), עם `Store.watch('meta',...,d)`.

---

## 3. מיפוי אוספים ומסמכים

| אוסף / מסמך | תוכן (לפי `src/schema.md`) | כותב | קורא | אופן הכתיבה |
| :-- | :-- | :-- | :-- | :-- |
| `tasks` (מסמך לכל משימה) | כל שדות המשימה, כולל `stages`, `branches`, `links`, `files`, `contact_ids` | `create` (חדש), `save` (עדכון), `remove` (מחיקה), `undo`, `restoreRun`/`restoreTask`, `Store.update` ישיר מ־`persist` | `Store.watch('tasks')` בטעינה; `allocNum`/`restoreRun` קוראים דרך המערך שבזיכרון | `set` שלם ליצירה, `update` חלקי לשינוי, `delete` למחיקה |
| `contacts` (מסמך לכל איש קשר) | שם, טלפונים, מיילים, תפקיד, חברה, מחלקה, אתר, `kind` | `create`, `save`, `remove`, `undo`, `restoreRun`, `Store.doc('contacts')+ref.set` מ־`03-stages.js` (יצירה מתוך המשימה), `Store.update` ישיר מ־`04-contact-form.js` ו־`03-stages.js` | `Store.watch('contacts')` בטעינה | כמו `tasks` |
| `versions/<taskId>` | `{list:[{at,data}]}`, עד 20 גרסאות למשימה | `keepVersion` (לפני כל `save` של משימה, מדולג בין שינויים ברצף של 5 דקות), `dropVersions` (מחיקה) | `verLoad` | `set` של המסמך כולו (`{list}`), `delete` |
| `meta/numbers` | `{last_num}` | `allocNum` (עם `acquire`), `restoreRun` | `allocNum`, `restoreRun`, `Store.watch('meta')` בטעינה | `set` שלם; `saveLastNum` קיים אך למעשה לא נכתב דרכו (ראו 3.4) |
| `meta/mailsync` | `{last_run, ok, commands, contact_emails}` | **לא מהדף** — הבדיקה המתוזמנת של המייל (מחוץ לקוד הזה) | `MailSync.status()`, `Store.watch('meta')` | קריאה בלבד מהדף |
| `meta/backup` | `{last, via, drive}` | `markBackup` (הורדה ידנית / גיבוי לדרייב) | `Store.watch('meta')` ב־`12-log.js` | `set` שלם |
| `meta/filebackup` | `{files:{<fileId>:{st,num,name,size,at,drive,err,shrunk,orig}}, last}` | `fileBackup`, `shrinkToDrive` (שניהם תחת `acquire`) | `fileBackup`, `shrinkToDrive`, `Store.watch('meta')` | `set` שלם של המסמך בכל קובץ שמסתיים |

### 3.1 `tasks`

כתיבה אחת לכל שינוי. `save` שומר קודם גרסה קודמת (`keepVersion`, `src/js/11-versions.js`), ואז `Store.update` עם **רק השדות שהשתנו**. כשל: השדות שלא השתנו ממקור אחר מוחזרים למסך, והודעה בפס. `create` מקצה מזהה מהמאגר (`Store.doc(coll).id`), דוחף את הפריט למסך מיד, ואז `ref.set(data)`; כשל — הפריט יורד מהמסך וההודעה "נוצרה" נסגרת. `remove` מוחק קודם מהמסך ואז `Store.del`; כשל — הפריט חוזר.

### 3.2 `contacts`

כמו `tasks`, ובנוסף: מחיקת איש קשר מנתקת אותו משלושה מקומות במשימות (`contact_ids`, `vs_id`, `branches[].for_id`) דרך `save` על כל משימה — כלומר מחיקה אחת = כתיבה אחת על `contacts` ועוד כתיבה לכל משימה מקושרת.

### 3.3 `versions`

מסמך אחד לכל משימה, שהמזהה שלו הוא מזהה המשימה. נכתב במלואו (`set`) בכל שינוי שנשמר, ונקרא מהמאגר לפני כל כתיבה (כדי לא לדרוס גרסאות ממחשב אחר). בלי מאגר — נשמר רק בזיכרון (`verCache`). הגרסאות **לא** נכנסות לקובץ הגיבוי.

### 3.4 `meta/numbers`

המספר הבא מוקצה רק תחת נעילה: `acquire` (עד 25 ניסיונות, TTL שנייה), אחר כך `get`, `set`. בלי מאגר — `nextNum`. נקודה שכדאי לתקן בה תיעוד עתידי: `saveLastNum` מוגדרת ככותבת `meta/numbers`, אבל היא נקראת רק מתוך `nextNum`, ו־`nextNum` רץ רק כשאין מאגר — ואז `saveLastNum` יוצאת מוקדם (`if(!db) return`). בפועל, כשהמאגר קיים, `meta/numbers` נכתב ב־`allocNum` וב־`restoreRun` בלבד.

### 3.5 `meta/mailsync`

הדף רק קורא. הכותב הוא הבדיקה המתוזמנת של המייל (`fire_trigger`), שרצה בסביבת Claude וכותבת גם למשימות. כלומר **יש כותב שלישי לנתונים שלא נמצא בקוד הזה** — נקודה שחייבת להיכלל בחשבון בשלב 2, אחרת "החלפת מקום הנתונים" תשאיר את עדכון המייל כותב למקום הישן.

### 3.6 `meta/backup`

נכתב אחרי גיבוי שהצליח, בהורדה ידנית (`via:'download'`) ובגיבוי לדרייב (`via:'drive'`). הקריאה מחשבת שני דברים: `last` (הגיבוי האחרון מכל סוג) ו־`drive` (הגיבוי האחרון לדרייב בלבד) — כך הורדה ידנית לא עוצרת את הגיבוי האוטומטי של אותו יום. הקוד קורא גם `via==='routine'` (הגיבוי הלילי, לפי `src/schema.md`), אבל **אין בקוד הזה כותב עם `routine`** — גם זו כתיבה מבחוץ.

### 3.7 `meta/filebackup`

רישום לכל קובץ מצורף: `ok` (הועתק, עם מזהה העותק בדרייב), `fail`, `missing`, `big` (מעל 3MB), ולאחר הקטנה — `ok` עם `shrunk` ו־`orig`. נכתב אחרי **כל** קובץ, כדי שקובץ שהועתק לא יישלח שוב אם משהו נכשל אחריו. `fail`/`missing`/`big` ינוסו שוב בגיבוי הבא.

---

## 4. מיפוי לפי קובץ (19 קבצים)

| קובץ | כותב ל־ | קורא מ־ | הערות |
| :-- | :-- | :-- | :-- |
| `00-start.js` | — | — | משתנים גלובליים בלבד (`tasks`, `contacts`, `db`, `lastNum`) |
| `01-rules.js` | — | — | כללי תאריכים, בלי אחסון |
| `01-store.js` | הכול (דרך `db`) | הכול | השכבה היחידה שפונה ל־`db` |
| `01-text.js` | — | — | נירמול טקסט לחיפוש |
| `02-data.js` | `tasks`, `contacts`, `versions` (דרך `save`), `meta/numbers`, ו־`meta` בקריאת שחזור | — | `save`, `create`, `remove`, `undo`, `allocNum`, `saveLastNum`, `backupData`, `restorePlan`, `restoreRun`, `restoreTask` |
| `03-stages.js` | `tasks` (`save`), `contacts` (`Store.doc`+`set`, `Store.update`) | — | שלבים, ענפים, ורשימת אנשי הקשר החיה |
| `04-contact-form.js` | `contacts` (`save`/`create`, ו־`Store.update` ישיר כשהטופס בתוך משימה) | — | |
| `04-contacts.js` | `tasks` (`save` — קישור, "מול מי", שורת שיחה), `create` | — | |
| `05-task-boxes.js` | `tasks` (`save` — קישורים, קבצים, משימות קשורות) + `assetsApi.upload` | `/_blob/<id>` | קובץ מצורף: רק מטא־דאטה במשימה |
| `06-task-card.js` | — | — | תצוגה בלבד |
| `07-task-editor.js` | `tasks` (`create`, `save`), `contacts` (`save` — `kind:'client'`) | — | |
| `08-screens.js` | `localStorage` (`brief-open`, `tab`) | `localStorage` (`brief-open`) | `tab` נכתב ולא נקרא בשום מקום (כתיבה מתה) |
| `09-command.js` | `tasks` (`create`) | — | שורת "משימה חדשה או חיפוש" |
| `10-claude.js` | `tasks` (`create`, `save` מפעולות מוצעות) | `window.claude.use('sample')` | "שאל את Claude" |
| `11-mail.js` | — | `db` (אתחול), `assets`, `mcp`, `meta/mailsync`, `tasks`/`contacts`/`meta` (watchers) | גם נקודת האתחול של כל האחסון |
| `11-versions.js` | `versions` (`set`, `delete`) | `versions` | גרסאות קודמות של משימה |
| `12-cids.js` | — | — | טבלאות מזהים |
| `12-fixmode.js` | — | — | מצב תיקון, `APP_VERSION` |
| `12-log.js` | `meta/backup`, `meta/filebackup`; דרייב דרך `mcp`; הורדות דרך `downloads` | `meta` (watcher), `meta/filebackup`, קבצים דרך `/_blob/` | גיבוי ידני, גיבוי יומי, גיבוי קבצים, הקטנה, הורדת קוד, שחזור מגיבוי |

`index.html` הוא קובץ **בנוי** (`python3 tools/build.py`). אין בו שום קריאת אחסון שאינה מגיעה מ־`src/`; כל 12 נקודות הפנייה ל־`window.claude` מופיעות בו כמו במקור (נבדק בהשוואה: 12 ב־`src/js/`, 12 ב־`index.html`).

---

## 5. אחסון בדפדפן

| מפתח | נכתב ב־ | נקרא ב־ | מה נשמר |
| :-- | :-- | :-- | :-- |
| `brief-open` | `08-screens.js` (`toggle`) | `08-screens.js` (אתחול `briefOpen`) | איזו שורה במסך "מה מחכה לך" פתוחה |
| `tab` | `08-screens.js` (מעבר לשוניות) | **אין** | כתיבה מתה — הלשונית נפתחת תמיד ב־`home` (IMP-231) |

אין `sessionStorage`, אין cookies, אין IndexedDB, ואין Service Worker. לכן ניקוי אחסון דפדפן או גלישה פרטית מאבדים **רק** את מצב התצוגה — לא נתונים.

---

## 6. קבצים מצורפים (אחסון נפרד מהמאגר)

- **העלאה:** `assetsApi.upload(file,{type})` → `{id, contentType, sizeBytes}` (`src/js/05-task-boxes.js`, `addFiles`). מגבלות בקוד: סוג מתוך רשימה סגורה (`FILE_TYPES`: pdf, png, jpg/jpeg, gif, webp, mp4, webm, txt, csv, md, json) ועד 20MB לקובץ.
- **במשימה נשמר רק** `files:[{id,name,type,size,at}]`.
- **קריאה:** `blobOf(f)` עושה `fetch('/_blob/'+f.id)` — נתיב HTTP שה־host של ה־Artifact מגיש, ולא המאגר. גם `href` של הקישור בכרטיס הוא `/_blob/<id>`.
- **מחיקה:** אין בקוד אף קריאה למחיקת קובץ מהאחסון. הסרת קובץ מהמשימה מוציאה רק את הרשומה מ־`files`; הבייטים נשארים באחסון (מכוון — ייתכן שהקובץ משויך למשימה נוספת). כלומר **אין ניקוי אשפה** ואין דרך מהכלי לדעת מה יתום.
- **הורדה:** `window.claude.use('downloads').save({filename,data:Blob})`, ועם נפילה לאחור ל־`<a download>` + `Blob` בדפדפן.

---

## 7. נתיבי גיבוי, ייצוא ושחזור

### 7.1 "💾 גיבוי נתונים" (ידני)

`backupData()` (`src/js/02-data.js`) — **קורא בלבד**, לא כותב לנתונים. בונה קובץ JSON אחד:

| נכלל | לא נכלל |
| :-- | :-- |
| `tasks` — כל המשימות, כולל שלבים, ענפים, קישורים, הערות, `contact_ids`, `vs_id` | תוכן הקבצים המצורפים (רק הרשומה `{id,name,type,size}`) |
| `contacts` — כל אנשי הקשר, כולל `keys` ו־`note` הישנים | `versions` (היסטוריית גרסאות) |
| `meta.last_num` | `meta/backup`, `meta/filebackup`, `meta/mailsync` |
| `kind:"CRM backup"`, `schema_version:1`, `version` (`APP_VERSION`), `made`, `counts` | מצב תצוגה ו־`localStorage` |

היעד: `downloads.save` אם זמין, אחרת `<a download>`. אחרי הצלחה — `markBackup()` כותב `meta/backup` עם `via:'download'`.

### 7.2 גיבוי יומי אוטומטי לדרייב

`autoBackup()` (`src/js/12-log.js`). רץ בטיקר של 10 דקות כל עוד הלשונית פתוחה, ורק כשיש `db`, `loaded` ו־`bkKnown`. מדלג אם כבר יש גיבוי לדרייב היום (`lastDrive`). שולח `Google Drive / create_file` עם אותו תוכן בדיוק כמו 7.1, בשם `"<שם הגיבוי> אוטומטי.json"`, לתיקיית `BK_FOLDER`. אחרי הצלחה — `markBackup('drive')`, ואז `fileBackup`. אחרי כשל — ניסיון חוזר אחרי שעה, והודעה בפס.

### 7.3 "הורד קוד"

`getCode()`: קורא את דף הכלי עצמו (`fetch(location.href)`), ואם אין — מרכיב מהעותק המוטבע `SRC0`. שם אנשי הקשר מוחלפים ב־`[שם]` (`anonLog`). זה **לא גיבוי נתונים** — הקובץ הוא הכלי בלי המשימות. נשמר ב־`downloads.save`; הכפתור מוסתר כשאין `downloads`.

### 7.4 גיבוי הקבצים המצורפים לדרייב

`fileBackup(m)` (`src/js/12-log.js`), רץ אחרי 7.2, תחת `acquire` על `meta/filebackup`:

- לכל קובץ משויך (`tasks[].files[]`) שעוד לא `ok`: קורא את הבייטים ב־`blobOf`, ואם עד 3MB (`FB_MAX`) שולח `Google Drive / create_file` עם `base64Content` לתיקיית `FILES_FOLDER`, בשם `"#<num> – <name>"`.
- מה שנרשם לכל קובץ ב־`meta/filebackup`: `num`, `name`, `size`, `at`, `st`, `drive` (מזהה העותק), או `err`/`size` לכישלון.
- מעל 3MB — מסומן `big` ולא נשלח (החיבור לדרייב דחה בעבר קבצים של 4–6MB).
- קובץ שנמחק מהאחסון — `missing`.
- שתי לשוניות לא מעתיקות במקביל (אותה נעילה).

### 7.5 "🗜 הקטן ושלח לדרייב"

`window.shrinkToDrive(f,num)` — לקובץ תמונה שסומן `big`. מקטין בדפדפן לעותק JPEG מתחת ל־3MB (עד 10 ניסיונות איכות/גודל), שולח לדרייב כקובץ `(מוקטן).jpg`, ורושם `ok` עם `shrunk:true` ו־`orig` (הגודל המקורי) **באותה נעילה** של 7.4. הקובץ שבמשימה לא משתנה. כשל בשמירת הרישום — מדווח בנפרד, והעותק כבר בדרייב.

### 7.6 "♻️ שחזור מגיבוי"

שלושה שלבים בקוד:

| שלב | מה עושה | כתיבה |
| :-- | :-- | :-- |
| `restorePlan(txt)` | מפרסר את הקובץ, דוחה `kind` שגוי או `schema_version>1`, בודק כל רשומה (`restoreBad`), ממיין ל־`add` / `diff` / `same` / `clash` (מספר תפוס) / `bad` (לא תקין), ומסמן אזהרה כשמספר הרשומות לא תואם ל־`counts` | אין |
| `restoreRun(P)` | מוסיף רק את המסומנים, עם המזהה המקורי; מעלה את `meta/numbers` רק כלפי מעלה | `set` לכל רשומה חדשה, `set` ל־`meta/numbers` |
| `restoreTask(it)` | מחזיר משימה קיימת למצב שבגיבוי (חוץ מ־`id`,`num`,`created`,`files`), ושומר גרסה קודמת | `save(...,{ver:'force'})` |

עקרון קבוע בקוד: **השחזור לא מוחק כלום**. פריט שקיים ולא סומן לא נדרס. שדה שנראה כמו סיסמה נשאר כמו שהוא עכשיו.

### 7.7 מה אין באף נתיב גיבוי

| חסר בכל הנתיבים | ההשלכה |
| :-- | :-- |
| תוכן הקבצים המצורפים | בגיבוי יש רק שם/גודל/מזהה. שחזור מלא למקום אחר לא יחזיר את הקבצים — צריך את תיקיית "קבצים מצורפים" בדרייב בנפרד |
| `versions` | היסטוריית השינויים של משימה לא ניתנת לשחזור ממקום אחר |
| `meta/filebackup`, `meta/mailsync` | מצב העזר הולך לאיבוד (מתחדש לבד, לא קריטי) |
| יומן השיפורים שבתוך הדף | לא נתונים; נמצא בקוד |

---

## 8. כותבים מבחוץ לדף

| כותב | מה כותב | ראיה |
| :-- | :-- | :-- |
| הבדיקה המתוזמנת של המייל (`fire_trigger` על `MAIL_TRIGGER_ID`) | `meta/mailsync`, ומשימות/אנשי קשר לפי תשובות במייל | `MailSync.run` שולח את ההפעלה; הקוד קורא `meta/mailsync` בלבד. הכותב עצמו מחוץ לקוד הזה |
| "הגיבוי הלילי לדרייב" | `meta/backup` עם `via:'routine'` | הקוד קורא `routine` (`12-log.js`) ואף פעם לא כותב אותו. לפי `src/schema.md` זה גיבוי מתוזמן |

שני הכותבים האלה רצים בסביבת Claude, לא בדפדפן של המשתמש. הם הסיבה ש"החלפת מקום האחסון" אינה שינוי בקובץ אחד: כל עוד הם קיימים, הנתונים ימשיכו להיכתב גם למקום הישן.

---

## 9. תלות בממשק האחסון של ה־Artifact

| ממשק | איפה בקוד | מה יישבר בסביבה שאין בה את הממשק |
| :-- | :-- | :-- |
| `window.claude.use('db')` → `db.collection(name)` | `11-mail.js` (אתחול), `12-log.js` (האזנה ל־`meta`) | אין שמירה בכלל: הודעה "השמירה אינה זמינה בתצוגה הזו. מה שתכתוב כאן יימחק בסגירת הדף", וכל יצירה מקבלת מזהה מקומי `local<time>` שנעלם ברענון |
| `collection().onSnapshot(cb,onErr)` | `Store.watch` — `tasks`, `contacts`, `meta` | אין טעינה ואין עדכון חי; `onErr` מציג "החיבור לשמירה נותק" |
| `doc(id).get()` → `{exists,data()}` | `Store.data` / `verLoad` / `allocNum` / `fileBackup` | אין קריאה חד־פעמית; גרסאות, מספרים וגיבוי קבצים לא עובדים |
| `doc(id).set(obj)` | `create`, `undo`, `restoreRun`, `versions`, `meta/*` | אין יצירה |
| `doc(id).update(patch)` | `save`, `undo`, ו־שתי הכתיבות הישירות | אין עדכון; `save` מציג "השינוי לא נשמר" ומחזיר את המסך |
| `doc(id).delete()` | `remove`, `dropVersions` | אין מחיקה; הפריט חוזר למסך |
| `collection().doc()` בלי id → `ref.id` | `create`, `Store.doc` | אין מזהה חדש לפני הכתיבה — היצירה הייתה נכשלת, והמסך היה מציג "הפריט לא נשמר" |
| `doc(id).acquire({holder,ttlMs})` (הרחבה, לא סטנדרט) | `allocNum` (מספרים), `fileBackup` ו־`shrinkToDrive` (קבצים) | הקוד בודק `typeof ref.acquire==='function'` ועובר לקריאה־שינוי־כתיבה בלי נעילה: שני כרטיסים עלולים לקבל אותו מספר, ושני גיבויי קבצים עלולים לכתוב זה על זה |
| `window.claude.use('assets').upload(blob,{type})` | `05-task-boxes.js` | "שמירת קבצים לא זמינה בתצוגה הזו"; אי אפשר להוסיף קובץ למשימה |
| נתיב `/_blob/<id>` | `blobOf`, `href` של הקובץ בכרטיס | קבצים קיימים לא נפתחים ולא יורדים (`http 404`), והגיבוי לדרייב יסמן אותם `missing` |
| `window.claude.use('downloads').save({filename,data})` + קודי שגיאה (`declined`, `rate_limited`, `rejected_extension`, `unavailable`, `not_granted`, `capability_*`) | גיבוי ידני, הורדת קובץ, הורדת קוד | גיבוי ידני והורדת קובץ נופלים ל־`<a download>` של הדפדפן (עובד); "הורד קוד" נעלם |
| `window.claude.use('mcp')` → `callTool('Google Drive','create_file',...)` | `autoBackup`, `fileBackup`, `shrinkToDrive` | אין גיבוי יומי, אין גיבוי קבצים, אין הקטנה. הודעות "החיבור לדרייב לא זמין כאן" |
| `window.claude.use('mcp')` → `callTool('Claude Code Remote','fire_trigger',...)` | `MailSync.run` | כפתור "עדכן מהמייל עכשיו" לא מוצג כלל (`MailSync.init` נכשל בשקט) |
| `window.claude.use('sample')` | `10-claude.js` | "שאל את Claude" לא מוצג |
| `quota_exceeded` בהודעת שגיאה של המאגר | `create` | בלי המאגר הזה, הודעת "הגעת למגבלת האחסון" לא תופיע |
| `fetch(location.href)` | `getCode` | ב־`file://` או בדף שלא ניתן לקרוא ממנו — נופל לעותק המוטבע `SRC0` (עובד) |

---

## 10. מה נבדק אוטומטית היום (הקשור לאחסון)

| בדיקה | מה מכסה |
| :-- | :-- |
| `tests/test.py` T50 | הייצוא נוצר עם כל המשימות ואנשי הקשר, ולא נכתב כלום לנתונים |
| T54 | תזכורת הגיבוי: כתיבת `meta/backup` אחרי "גיבוי עכשיו", ואי־כתיבה בביטול |
| T58 | `schema_version` וכל שדה בנתונים מתועד ב־`src/schema.md` |
| T71 | חוקי השחזור: רק מוסיף, לא דורס, מספר תפוס לא נוסף |
| T72 | הגיבוי היומי: קובץ אחד בתיקייה, `meta/backup` עם `via:'drive'`, כשל — בלי כתיבה |
| T96 | גיבוי הקובץ המצורף אחרי הגיבוי היומי ורישום ב־`meta/filebackup` |
| T59 | `MailSync` (החיבור לבדיקת המייל) |
| `tests/protected.json` (T79) | טביעת אצבע לכל רכיב מוגן: `save`, `create`, `remove`, `undo`, טעינה, `Store`, `restorePlan/Run/Bad/Task` |
| `tests/stub.js` | מדמה בדיוק את החוזה שמופיע בסעיף 9 — כלומר החוזה כבר כתוב בקוד הבדיקות: `use('db'/'downloads'/'sample'/'mcp'/'assets')`, `onSnapshot`, `doc().get/set/update/delete`, `acquire` |

---

## 11. מה שלב 2 יצטרך לספק (מיפוי, לא החלטה)

לפי המיפוי, תחליף לאחסון חייב לכסות שבעה דברים, ולא אחד:

1. מרחב מפתחות עם ארבעה "אוספים" (`tasks`, `contacts`, `versions`, `meta`) ומזהה חדש שניתן להקצות **לפני** הכתיבה (`ref.id`).
2. כתיבת מסמך שלם (`set`) ועדכון חלקי (`update`) ומחיקה (`delete`).
3. האזנה לשינויים ברמת האוסף (טעינה + עדכון חי), כולל דיווח כשל.
4. נעילה קצרה (`acquire`) או תחליף לה — אחרת מספרי המשימות חוזרים על עצמם בשתי לשוניות.
5. אחסון בייטים לקבצים מצורפים + נתיב קריאה (במקום `assets` ו־`/_blob/`), כולל מחיקה או ניקוי יתומים.
6. יציאה למשתמש (במקום `downloads`) — היום יש נפילה לאחור בדפדפן, ולכן זה החלק הקל.
7. כותבים מבחוץ (בדיקת המייל והגיבוי הלילי) — אם ממשיכים איתם, הם חייבים לכתוב למקום החדש; אחרת הנתונים מתפצלים.

שלושת המקומות היחידים בקוד שנגיעה בהם מחייבת זהירות: `src/js/01-store.js` (השכבה), `src/js/11-mail.js` (נקודת האתחול וה־watchers), ו־`src/js/12-log.js` (האזנה ל־`meta`). כל השאר קורא דרך `save/create/remove/undo` או דרך `Store`, ולכן לא אמור להשתנות.

---

## 12. מה לא נבדק, ולמה

| מה | למה |
| :-- | :-- |
| הכלי החי עצמו | המשימה היא מיפוי מהקוד בלבד; לא נגעתי ב־Artifact ולא בנתונים אמיתיים |
| נפח נתונים אמיתי ומגבלות אחסון | אין נתונים אמיתיים במאגר, ובמסמך הזה אין הרצה בכלי |
| הרצת בדיקות על השינוי | השינוי הוא מסמך בלבד (מסלול מהיר לפי `tests/fast_path.py`); כל הבדיקות ירוצו ב־PR ב־GitHub |
| סמנטיקת המיזוג הפנימית של `set` | מהקוד אי אפשר ללמוד אותה, וגם לא צריך: כל `set` בקוד כותב מסמך שלם |
| שני הכותבים שמחוץ לדף (המייל, הגיבוי הלילי) | לא ניתן לראות אותם מהמאגר; מופיעים כאן לפי `src/schema.md` ולפי הקריאה בקוד, ולא אומתו בהרצה |
| התנהגות `acquire` תחת כשל רשת או לשונית שנסגרת באמצע | לא נבדק; הקוד מטפל בכך ב־TTL ובניסיונות חוזרים, אבל לא הוכח בהרצה |
