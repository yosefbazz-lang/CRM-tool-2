/* ---------- שכבת השמירה (שלב 6, IMP-326; מוגן א.+ב., "מאשר" 13/12) ----------
   המקום היחיד בקוד שפונה למאגר (db). כל שאר הקוד קורא רק ל-Store.
   כדי להחליף את מקום הנתונים (למשל מאגר אחר) – מחליפים רק את הקובץ הזה.
   ההתנהגות לא השתנתה: כל פונקציה כאן עושה בדיוק את מה שהקוד עשה קודם במקומו. */
/* ALT-SLICE-005: מתאם אחסון יחיד. ברירת מחדל Claude db, בלי שינוי התנהגות. */
const StoreBackend=()=>db;
const Store={
  /* רשומה במאגר. בלי id – רשומה חדשה עם מזהה חדש (ref.id) */
  doc:(coll,id)=>id?StoreBackend().collection(coll).doc(id):StoreBackend().collection(coll).doc(),
  update:(coll,id,patch)=>StoreBackend().collection(coll).doc(id).update(patch),
  set:(coll,id,data)=>StoreBackend().collection(coll).doc(id).set(data),
  del:(coll,id)=>StoreBackend().collection(coll).doc(id).delete(),
  /* קריאה חד-פעמית: התוכן, או null אם אין רשומה */
  data:g=>g&&g.exists&&typeof g.data==='function'?g.data():null,
  /* האזנה לשינויים באוסף (טעינה + עדכונים). h – חיבור אחר למאגר, אם יש (תזכורת הגיבוי) */
  watch:(coll,onSnap,onErr,h)=>(h||StoreBackend()).collection(coll).onSnapshot(onSnap,onErr)
};
