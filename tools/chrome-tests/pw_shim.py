# מחליף את playwright.async_api כשהבדיקות רצות בכרום (Pyodide). כל פעולה עוברת ל-shim.js.
import asyncio, json, base64, sys, types
from js import PW
from pyodide.ffi import create_proxy

DEF_TIMEOUT = 5000  # ב-Playwright 30 שניות; כאן מספיק, וכישלון מהיר
PAGES = {}

class TimeoutError(Exception): pass
class Error(Exception): pass

async def _js(p):
    try: return await p
    except Exception as e:
        m = str(e)
        if 'Timeout' in m: raise TimeoutError(m)
        raise Error(m)

def _b64(b):
    if isinstance(b, str): b = b.encode('utf-8')
    return base64.b64encode(bytes(b)).decode()

class _Req:
    def __init__(s, url): s.url = url; s.method = 'GET'; s.resource_type = 'fetch'
class Route:
    def __init__(s, url): s.request = _Req(url); s.res = None
    async def fulfill(s, body=None, content_type=None, status=200, headers=None, path=None, **k):
        s.res = {'status': status, 'ct': content_type or (headers or {}).get('content-type', 'text/plain')}
        if isinstance(body, (bytes, bytearray)): s.res['b64'] = _b64(body)
        else: s.res['body'] = '' if body is None else str(body)
    async def abort(s, *a, **k): s.res = {'abort': True}
    async def continue_(s, *a, **k): s.res = {'abort': True}
    async def fallback(s, *a, **k): s.res = None

async def _route(handlers, url):
    for h in handlers:
        r = Route(url); x = h(r)
        if asyncio.iscoroutine(x) or hasattr(x, '__await__'): await x
        if r.res is not None: return r.res
    return {'abort': True}

class _Msg:
    def __init__(s, d): s.type = d.get('type', 'log'); s.text = d.get('text', '')
class _Pop:
    def __init__(s, url): s.url = url
    async def close(s): pass
    async def wait_for_load_state(s, *a, **k): pass

def _emit(pid, kind, data):
    pg = PAGES.get(pid)
    if not pg: return
    if kind == 'pageerror':
        for f in pg._ls.get('pageerror', []): f(Error(str(data)))
    elif kind == 'console':
        m = _Msg(json.loads(data))
        for f in pg._ls.get('console', []): f(m)
    elif kind == 'popup':
        pop = _Pop(str(data)); pg.ctx.pages.append(pop)
        for f in pg._ls.get('popup', []) + pg.ctx._ls.get('page', []): f(pop)
    elif kind == 'download':
        pg._dlev.set()

async def _net(pid, url):
    pg = PAGES.get(pid)
    if not pg: return json.dumps({'abort': True})
    return json.dumps(await _route(pg._routes + pg.ctx._routes, str(url)))

class _Py:
    pass
_py = _Py()
_py.emit = _emit
_py.net = _net
PW.py = create_proxy(_py)

class Download:
    def __init__(s, d): s.suggested_filename = d.get('name', ''); s.url = d.get('url', '')
    async def path(s): return None
    async def save_as(s, p): pass
    async def failure(s): return None

class _Val:
    def __init__(s): s._f = asyncio.get_event_loop().create_future()
    @property
    def value(s): return s._f
    def is_done(s): return s._f.done()

class _ExpectDL:
    def __init__(s, pg, timeout): s.pg = pg; s.t = (timeout or DEF_TIMEOUT) / 1000; s.v = _Val()
    async def __aenter__(s): s.n0 = len(json.loads(PW.dl(s.pg.id))); return s.v
    async def __aexit__(s, et, e, tb):
        if et: return False
        t = 0
        while t < s.t:
            L = json.loads(PW.dl(s.pg.id))
            if len(L) > s.n0: s.v._f.set_result(Download(L[s.n0])); return False
            await asyncio.sleep(0.1); t += 0.1
        raise TimeoutError('Timeout waiting for download')

class _Keyboard:
    def __init__(s, pg): s.pg = pg
    async def press(s, key, **k): PW.press(s.pg.id, key); await asyncio.sleep(0.03)
    async def type(s, text, **k): PW.type(s.pg.id, text); await asyncio.sleep(0.03)
    async def insert_text(s, text): PW.type(s.pg.id, text)
    async def down(s, key): pass
    async def up(s, key): pass

class _Mouse:
    def __init__(s, pg): s.pg = pg
    async def move(s, x, y, steps=1): PW.mouse(s.pg.id, 'move', x, y, steps); await asyncio.sleep(0.02)
    async def down(s, **k): PW.mouse(s.pg.id, 'down', 0, 0, 0); await asyncio.sleep(0.02)
    async def up(s, **k): PW.mouse(s.pg.id, 'up', 0, 0, 0); await asyncio.sleep(0.02)
    async def click(s, x, y, **k): PW.mouse(s.pg.id, 'click', x, y, 0); await asyncio.sleep(0.03)
    async def wheel(s, dx, dy): pass

class ElementHandle:
    def __init__(s, pg, h): s.pg = pg; s.h = h
    async def evaluate(s, expr, arg=None):
        return json.loads(await _js(PW.eval(s.pg.id, expr, None if arg is None else json.dumps(arg), s.h)))
    async def click(s, **k):
        await s.evaluate("e=>e.click()")
    async def bounding_box(s):
        return await s.evaluate("e=>{const r=e.getBoundingClientRect();return r.width||r.height?{x:r.left,y:r.top,width:r.width,height:r.height}:null}")
    async def inner_text(s): return await s.evaluate("e=>e.innerText")
    async def text_content(s): return await s.evaluate("e=>e.textContent")
    async def get_attribute(s, n): return await s.evaluate("(e,n)=>e.getAttribute(n)", n)
    async def scroll_into_view_if_needed(s, **k):
        await s.evaluate("e=>{const W=e.ownerDocument.defaultView,q=e.getBoundingClientRect();if(q.top<0||q.left<0||q.bottom>W.innerHeight||q.right>W.innerWidth)e.scrollIntoView({block:'center',inline:'center'})}")
    async def is_visible(s): return await s.evaluate("e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'}")
    async def focus(s): await s.evaluate("e=>e.focus()")

class Locator:
    def __init__(s, pg, sel, nth=None): s.pg = pg; s.sel = sel; s.n = nth
    @property
    def first(s): return Locator(s.pg, s.sel, 0)
    @property
    def last(s): return Locator(s.pg, s.sel, -1)
    def nth(s, i): return Locator(s.pg, s.sel, i)
    def locator(s, sub): return Locator(s.pg, s.sel + (' >> nth=%d' % s.n if s.n is not None else '') + ' >> ' + sub)
    async def count(s): return PW.count(s.pg.id, s.sel, s.n)
    async def click(s, timeout=None, force=False, **k):
        await _js(PW.click(s.pg.id, s.sel, s.n, timeout or DEF_TIMEOUT, force, False)); await asyncio.sleep(0.03)
    async def dblclick(s, timeout=None, force=False, **k):
        await _js(PW.click(s.pg.id, s.sel, s.n, timeout or DEF_TIMEOUT, force, True)); await asyncio.sleep(0.03)
    async def fill(s, v, timeout=None, **k): await _js(PW.fill(s.pg.id, s.sel, s.n, v, timeout or DEF_TIMEOUT))
    async def type(s, text, **k): await s.focus(); PW.type(s.pg.id, text)
    async def press(s, key, timeout=None, **k): await s.focus(timeout=timeout); PW.press(s.pg.id, key); await asyncio.sleep(0.03)
    async def focus(s, timeout=None, **k): await _js(PW.focus(s.pg.id, s.sel, s.n, timeout or DEF_TIMEOUT))
    async def check(s, timeout=None, **k): await _js(PW.check(s.pg.id, s.sel, s.n, True, timeout or DEF_TIMEOUT))
    async def uncheck(s, timeout=None, **k): await _js(PW.check(s.pg.id, s.sel, s.n, False, timeout or DEF_TIMEOUT))
    async def select_option(s, v, timeout=None, **k):
        await _js(PW.select(s.pg.id, s.sel, s.n, json.dumps(v if isinstance(v, list) else [v]), timeout or DEF_TIMEOUT))
    async def set_input_files(s, files, timeout=None, **k):
        F = [{'name': f['name'], 'mimeType': f.get('mimeType', ''), 'b64': _b64(f['buffer'])} for f in (files if isinstance(files, list) else [files])]
        await _js(PW.files(s.pg.id, s.sel, s.n, json.dumps(F), timeout or DEF_TIMEOUT))
    async def _info(s, what, timeout=None): return json.loads(await _js(PW.info(s.pg.id, s.sel, s.n, what, timeout or DEF_TIMEOUT)))
    async def is_visible(s, **k): return await s._info('visible')
    async def is_hidden(s, **k): return not await s._info('visible')
    async def bounding_box(s, timeout=None): return await s._info('box', timeout)
    async def inner_text(s, timeout=None): return await s._info('innerText', timeout)
    async def text_content(s, timeout=None): return await s._info('textContent', timeout)
    async def input_value(s, timeout=None): return await s._info('value', timeout)
    async def scroll_into_view_if_needed(s, timeout=None): await s._info('scroll', timeout)
    async def all_inner_texts(s): return [await Locator(s.pg, s.sel, i).inner_text() for i in range(await s.count())]
    async def evaluate(s, expr, arg=None):
        H = json.loads(PW.handlesOf(s.pg.id, s.sel)); i = 0 if s.n is None else s.n
        return await ElementHandle(s.pg, H[i]).evaluate(expr, arg)
    async def get_attribute(s, n): return await s.evaluate("(e,n)=>e.getAttribute(n)", n)
    async def wait_for(s, state='visible', timeout=None):
        t = 0; T = (timeout or DEF_TIMEOUT) / 1000
        while t < T:
            v = await s.is_visible(); c = await s.count()
            if (state == 'visible' and v) or (state == 'hidden' and not v) or (state == 'attached' and c) or (state == 'detached' and not c): return
            await asyncio.sleep(0.1); t += 0.1
        raise TimeoutError('wait_for ' + s.sel)

class Page:
    def __init__(s, ctx, w, h):
        s.ctx = ctx; s.viewport_size = {'width': w, 'height': h}; s.id = PW.newPage(w, h); PAGES[s.id] = s
        s._ls = {}; s._routes = []; s._dlev = asyncio.Event(); s.keyboard = _Keyboard(s); s.mouse = _Mouse(s); s.url = 'about:blank'
    def on(s, ev, f): s._ls.setdefault(ev, []).append(f)
    def remove_listener(s, ev, f):
        if f in s._ls.get(ev, []): s._ls[ev].remove(f)
    async def route(s, pat, h): s._routes.insert(0, h)
    async def add_init_script(s, script=None, path=None): PW.addInit(s.id, script or '')
    async def goto(s, url, **k):
        r = await _route(s._routes + s.ctx._routes, url)
        if r.get('abort'): raise Error('net::ERR_FAILED ' + url)
        body = base64.b64decode(r['b64']).decode('utf-8') if 'b64' in r else r.get('body', '')
        s.url = url; await _js(PW.load(s.id, body))
    async def reload(s, **k): await s.goto(s.url)
    async def wait_for_timeout(s, ms): await asyncio.sleep(ms / 1000)
    async def wait_for_load_state(s, *a, **k): await asyncio.sleep(0.05)
    async def wait_for_selector(s, sel, state='visible', timeout=None): await Locator(s, sel).wait_for(state=state, timeout=timeout); return Locator(s, sel)
    async def evaluate(s, expr, arg=None):
        return json.loads(await _js(PW.eval(s.id, expr, None if arg is None else json.dumps(arg), None)))
    def locator(s, sel): return Locator(s, sel)
    async def click(s, sel, **k): await Locator(s, sel).click(**k)
    async def dblclick(s, sel, **k): await Locator(s, sel).dblclick(**k)
    async def fill(s, sel, v, **k): await Locator(s, sel).fill(v, **k)
    async def type(s, sel, text, **k): await Locator(s, sel).type(text)
    async def press(s, sel, key, **k): await Locator(s, sel).press(key, **k)
    async def focus(s, sel, **k): await Locator(s, sel).focus(**k)
    async def check(s, sel, **k): await Locator(s, sel).check(**k)
    async def uncheck(s, sel, **k): await Locator(s, sel).uncheck(**k)
    async def select_option(s, sel, v, **k): await Locator(s, sel).select_option(v, **k)
    async def set_input_files(s, sel, files, **k): await Locator(s, sel).set_input_files(files, **k)
    async def is_visible(s, sel, **k): return await Locator(s, sel).is_visible()
    async def inner_text(s, sel, **k): return await Locator(s, sel).inner_text(**k)
    async def text_content(s, sel, **k): return await Locator(s, sel).text_content(**k)
    async def input_value(s, sel, **k): return await Locator(s, sel).input_value(**k)
    async def query_selector_all(s, sel): return [ElementHandle(s, h) for h in json.loads(PW.handlesOf(s.id, sel))]
    async def query_selector(s, sel):
        L = await s.query_selector_all(sel); return L[0] if L else None
    async def screenshot(s, **k): return b''
    async def set_viewport_size(s, v): s.viewport_size = dict(v); PW.resize(s.id, v['width'], v['height']); await asyncio.sleep(0.05)
    async def content(s): return await s.evaluate("()=>document.documentElement.outerHTML")
    async def title(s): return await s.evaluate("()=>document.title")
    def expect_download(s, timeout=None, **k): return _ExpectDL(s, timeout)
    async def close(s, **k):
        PW.close(s.id); PAGES.pop(s.id, None)
        if s in s.ctx.pages: s.ctx.pages.remove(s)
    async def bring_to_front(s): pass

class Context:
    def __init__(s, br, vp=None, **k): s.br = br; s.vp = vp or {'width': 1280, 'height': 720}; s.pages = []; s._routes = []; s._ls = {}
    async def new_page(s, viewport=None, **k):
        v = viewport or s.vp; p = Page(s, v['width'], v['height']); s.pages.append(p); return p
    async def route(s, pat, h): s._routes.insert(0, h)
    def on(s, ev, f): s._ls.setdefault(ev, []).append(f)
    async def add_init_script(s, script=None, **k): s._init = script
    async def close(s):
        for p in list(s.pages):
            if isinstance(p, Page): await p.close()
        s.pages = []

class Browser:
    def __init__(s): s.ctxs = []
    async def new_context(s, viewport=None, **k): c = Context(s, viewport); s.ctxs.append(c); return c
    async def new_page(s, viewport=None, **k):
        c = await s.new_context(viewport); return await c.new_page()
    async def close(s):
        for c in s.ctxs: await c.close()
    @property
    def contexts(s): return s.ctxs

class _Chromium:
    async def launch(s, **k): return Browser()
class _PWObj:
    chromium = _Chromium()
class async_playwright:
    async def __aenter__(s): return _PWObj()
    async def __aexit__(s, *a): return False

mod = types.ModuleType('playwright.async_api')
for n in ['async_playwright', 'TimeoutError', 'Error', 'Page', 'Locator', 'Browser']: setattr(mod, n, globals()[n])
pkg = types.ModuleType('playwright'); pkg.async_api = mod
sys.modules['playwright'] = pkg; sys.modules['playwright.async_api'] = mod
