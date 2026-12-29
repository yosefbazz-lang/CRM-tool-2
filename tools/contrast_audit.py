"""סקר ניגודיות צבעים (A11Y-CONTRAST-001): מריץ axe-core על מסכי הכלי ומדפיס את כל חריגות הניגודיות.

הרצה: python tools/contrast_audit.py index.html <axe-core.min.js> [--json=out.json]

הסקר **לא מתקן דבר**. הוא אוסף את מה ש-axe מסמן כ-color-contrast: אלמנט, טקסט לדוגמה,
צבע הטקסט, צבע הרקע, היחס שנמדד, והיחס הנדרש (4.5 רגיל, 3 לטקסט גדול) — כדי שאפשר יהיה
להחליט על תיקון בנפרד, או לתעד חריגה מוצהרת.

המסכים: הבית, להיום, למיון, כל הפתוחות, הסתיימו, אנשי קשר — ובנוסף כרטיס משימה פתוח,
כרטיס איש קשר פתוח, רוחב טלפון (390px), ומצב כהה אם קיים.
"""
import asyncio, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests'))
from helpers import html, page  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SCREENS = (
    ('הבית', 'tab-home', 1400, None),
    ('להיום', 'tab-today', 1400, None),
    ('למיון', 'tab-inbox', 1400, None),
    ('כל הפתוחות', 'tab-all', 1400, None),
    ('הסתיימו', 'tab-done', 1400, None),
    ('אנשי קשר', 'tab-contacts', 1400, None),
    ('כרטיס משימה', 'tab-all', 1400, 'card'),
    ('כרטיס איש קשר', 'tab-contacts', 1400, 'contact'),
    ('טלפון – כל הפתוחות', 'tab-all', 390, None),
    ('טלפון – אנשי קשר', 'tab-contacts', 390, None),
)

RUN = """async()=>{
  const r = await axe.run(document, {runOnly:{type:'rule', values:['color-contrast']}});
  return r.violations.flatMap(v=>v.nodes.map(n=>({
    impact: v.impact, target: n.target.join(' '), html: (n.html||'').slice(0,120),
    summary: n.failureSummary||'', any: (n.any||[]).map(a=>a.message).join(' | ')
  })));
}"""


async def scan(b, H, axe_src, tab_id, width, extra):
    pg, errs = await page(b, H, w=width)
    await pg.add_script_tag(content=axe_src)
    await pg.evaluate("(id)=>{const t=document.getElementById(id); if(t) t.click()}", tab_id)
    await pg.wait_for_timeout(400)
    if extra == 'card':
        await pg.evaluate("()=>{const li=document.getElementById('task-t1'); const c=li&&li.querySelector('.ccat'); if(c) c.click()}")
        await pg.wait_for_timeout(500)
    elif extra == 'contact':
        await pg.evaluate("()=>{const r=document.getElementById('crow-c1'); if(r) r.click()}")
        await pg.wait_for_timeout(500)
    rows = await pg.evaluate(RUN)
    await pg.close()
    return rows, errs


def parse(msg):
    """מ-axe: "Element has insufficient color contrast of 2.31 (foreground color: #8a8a8a, background color: #f7f5ef, font size: 12.0pt (16px), font weight: normal). Expected contrast ratio of 4.5:1" """
    import re
    fg = re.search(r'foreground color: (#[0-9a-fA-F]{3,8})', msg)
    bg = re.search(r'background color: (#[0-9a-fA-F]{3,8})', msg)
    ratio = re.search(r'contrast of ([\d.]+)', msg)
    need = re.search(r'Expected contrast ratio of ([\d.]+)', msg)
    size = re.search(r'font size: ([\d.]+pt \([\d.]+px\))', msg)
    weight = re.search(r'font weight: (\w+)', msg)
    return {'fg': fg.group(1) if fg else '?', 'bg': bg.group(1) if bg else '?',
            'ratio': float(ratio.group(1)) if ratio else None, 'need': float(need.group(1)) if need else None,
            'size': size.group(1) if size else '?', 'weight': weight.group(1) if weight else '?'}


async def main(index, axe_path):
    axe_src = open(axe_path, encoding='utf-8').read()
    H = html(index)
    out = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, tab_id, width, extra in SCREENS:
            rows, errs = await scan(b, H, axe_src, tab_id, width, extra)
            for r in rows:
                out.append({'screen': name, **r, **parse(r['any'] or r['summary'])})
            print(f'{name}: {len(rows)} חריגות' + (f' | שגיאות דף: {errs}' if errs else ''))
        await b.close()
    print(f'סה"כ {len(out)} חריגות ניגודיות')
    return out


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    res = asyncio.run(main(sys.argv[1], sys.argv[2]))
    for a in sys.argv[3:]:
        if a.startswith('--json='):
            with open(a.split('=', 1)[1], 'w', encoding='utf-8') as f:
                json.dump(res, f, ensure_ascii=False, indent=1)
