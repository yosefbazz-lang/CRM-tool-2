# בודק עצמאי (qa-287): מריץ רק את T143 מתוך tests/test.py של PR #62, על קובץ כלי נתון, כדי לבדוק שהבדיקה תופסת תקלה (מוטציה).
# python3 t143_only.py <test.py> <index.html>
import sys, re, asyncio
src = open(sys.argv[1], encoding='utf-8').read()
head = src[:src.index('async def main(path):')]
a = src.index('    # T143 '); z = src.index("\n", src.index("print('T143 קרס:'")) + 1
blk = src[a:z]
code = head.replace("os.path.dirname(os.path.abspath(__file__))", repr(__import__('os').path.dirname(__import__('os').path.abspath(sys.argv[1])))) + \
 "async def main(path):\n    H=html(path); res={}\n    async def failshot(pg,name): pass\n    async def has(pg,sel): return await pg.locator(sel).count()>0\n" + blk + \
 "    for k,v in res.items(): print('✓' if v else '✗',k)\n    return all(res.values())\n"
g = {'__name__': 't143'}; exec(compile(code, 't143', 'exec'), g)
ok = asyncio.run(g['main'](sys.argv[2])); print('T143', 'עבר' if ok else 'נכשל')
