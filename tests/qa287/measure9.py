# מדידה בלבד (בודק המודלים, 23/12): גובה, גופן וריפוד של "✓ השלב בוצע" באריח ובחלון, ב-390 וב-1280. נתוני הדגמה בלבד.
import asyncio, sys, json
from playwright.async_api import async_playwright
STUB = open(sys.argv[1], encoding='utf-8').read()
M = "(s)=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).slice(0,3).map(e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return [Math.round(r.height),c.fontSize,c.paddingTop]})"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for a in sys.argv[2:]:
            name, path = a.split('=', 1); H = open(path, encoding='utf-8').read().replace('<script id="src0-s">', '<script>' + STUB + '</script><script id="src0-s">', 1)
            for w in (390, 1280):
                pg = await b.new_page(viewport={'width': w, 'height': 844 if w < 500 else 900})
                await pg.route('**/*', lambda r: r.fulfill(body=H, content_type='text/html') if r.request.url.startswith('https://t.test/app') else r.abort())
                await pg.goto('https://t.test/app'); await pg.wait_for_timeout(800)
                await pg.click('#tabs button:has-text("כל הפתוחות")'); await pg.wait_for_timeout(400)
                tile = await pg.evaluate(M, '#view li.item.cardrow.tile .bdone')
                await pg.screenshot(path=f'/tmp/m9/{name}-{w}-tiles.png')
                await pg.evaluate("()=>{const li=document.getElementById('task-t0');li&&li.querySelector('.ccat').click()}"); await pg.wait_for_timeout(500)
                win = await pg.evaluate(M, '#view .twin .bdone')
                print(name, w, 'אריח', tile, '| חלון', win)
                await pg.close()
        await b.close()
asyncio.run(main())
