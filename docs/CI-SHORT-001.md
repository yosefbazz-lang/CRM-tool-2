# SIDE-CI-SHORT-001 — קיצור CI בלי להוריד כיסוי

מאת: Gamma side [בעלים] · מבקר: Delta

מדידה: PR142-145 CI ירוק מלא, PR146/148/149/150 tests+layout היו
in_progress דקות ארוכות בעוד enforcement וצילומים סיימו מהר.
PR145 כבר פיצל tests ל-static/browser.

קיצור נוסף בלי הורדת כיסוי:
1. concurrency cancel-in-progress לכל workflow (ריצה ישנה לא חוסמת חדשה).
2. אין paths-ignore: בדיקות חובה חייבות לרוץ ולדווח תמיד, מסלול מהיר במקום דילוג. תוקן לפי Claude 8145473706.
3. cache לתלויות דפדפן ב-layout/צילומים.
4. timeout-minutes לכל job כדי שריצה תקועה לא תתפוס שעה.
מדידת לפני/אחרי: זמן tests+layout על PR זהה לפני ואחרי, Delta מודד.
בלי שינוי workflow בפועל כאן כי הרשאת workflows חסרה לאפליקציה (403).
