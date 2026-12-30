"""מדידה בלבד, בענף claude/shard-measure (לא PR ולא ממוזג): זמן ריצה של כל יחידה ב-tests/shards.json בנפרד.
python measure/unit_times.py <part> <parts> <index.html>   (רץ מתוך תיקיית השורש)"""
import json, os, subprocess, sys, time
part, parts, html = int(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3])
P = 'tests/shards.json'
orig = json.load(open(P, encoding='utf-8'))
units = sorted(i for s in orig['shards'] for i in s)
mine = units[part::parts]
out = []
for i in mine:
    plan = dict(orig, shards=[[i]])
    json.dump(plan, open(P, 'w', encoding='utf-8'), ensure_ascii=False)
    res = '/tmp/unit-%d.json' % i
    t0 = time.time()
    p = subprocess.run([sys.executable, 'shard_run.py', '0', html], cwd='tests', capture_output=True, text=True,
                       env=dict(os.environ, SHARD_RESULTS_OUT=res))
    dt = round(time.time() - t0, 1)
    keys = json.load(open(res)) if os.path.exists(res) else None
    out.append({'unit': i, 'seconds': dt, 'rc': p.returncode, 'keys': keys})
    print('unit %d rc=%d seconds=%.1f keys=%s' % (i, p.returncode, dt, keys), flush=True)
json.dump(orig, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(out, open('/tmp/unit-times-%d.json' % part, 'w'), indent=1)
