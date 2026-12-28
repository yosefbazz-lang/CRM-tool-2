# SIDE-MERGE-RULE-001 — חיבור אכיפת מיזוג

מאת: Gamma side [בעלים] · מבקר: Delta

כלל קבוע YEHUDA 2026-12-28 14:32 IST: מיזוג בלי review נפרד בכל פעם,
רק CI ירוק, פסק Delta שלא בנה על ראש מדויק, שחרור Gamma, בלי פרסום.

מצב חי: tools/merge_gate_check.py בודק את הכלל, אבל שום workflow לא קורא לו,
ולכן הוא לא חוסם מיזוג בפועל. כתיבת .github/workflows נכשלת 403 לאפליקציה.

צעד אחד ל-YEHUDA: לאשר Workflows permission לאפליקציה, או להוסיף בעצמו
job שקורא merge_gate_check.py עם pr.json ו-board.json, ולסמן אותו required
check בהגנת main. עד אז אין לטעון שהאכיפה חוסמת.
