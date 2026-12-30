"""צילום תפריט "עוד" (PR209): python tools/shots/more_menu.py <index.html> <prefix>. בלי רשת."""
import asyncio, os, sys
from playwright.async_api import async_playwright

async def main(path, prefix):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (390, 1280):
            pg = await b.new_page(viewport={'width': w, 'height': 800})
            await pg.goto('file://' + os.path.abspath(path))
            await pg.wait_for_timeout(1500)
            await pg.click('#more-btn')
            await pg.wait_for_selector('#more-pop:not([hidden])')
            ver = await pg.text_content('#more-ver')
            print(prefix, w, 'more-ver =', ver)
            box = await pg.evaluate("""() => { const a=document.querySelector('header')||document.body;
              const r1=document.getElementById('more-pop').getBoundingClientRect(), r0=a.getBoundingClientRect();
              const x=0, y=Math.max(0,Math.min(r0.top,r1.top)-8); return {x, y, width: window.innerWidth, height: Math.min(800-y, Math.max(r1.bottom, r0.bottom)-y+16)}; }""")
            await pg.screenshot(path=f'{prefix}-{w}.png', clip=box)
        await b.close()

asyncio.run(main(sys.argv[1], sys.argv[2]))
