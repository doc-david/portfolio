"""Checks the CMZoo page of the portfolio in headless Chrome.

Usage: python3 check_site.py <site dir> <out dir>
Serves the site folder, then at several viewport sizes checks: console errors, sideways overflow,
broken image references, alt text, text contrast, the menu bar fit, and that each CMZoo deck pages
forward and opens and closes its full-screen view. Writes screenshots of the page to <out dir>.
"""
import functools
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright
import realfonts

SITE, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
PORT = 0

handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(SITE))
handler.log_message = lambda *a: None
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), handler)
PORT = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()

VIEWPORTS = [(1920, 1080), (1440, 900), (1366, 768), (1280, 800), (375, 812)]
results = {}

CONTRAST_JS = r"""
() => {
  const lum = (c) => { const m = c.match(/[\d.]+/g).map(Number); const [r, g, b] = m.slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };
  const page = document.querySelector('.page.is-current');
  const bgOf = (el) => { for (let e = el; e; e = e.parentElement) { if (e.classList.contains('hmw')) return getComputedStyle(document.documentElement).getPropertyValue('--plate').trim().replace(/^#(..)(..)(..)$/, (_, r, g, b) => `rgb(${parseInt(r,16)}, ${parseInt(g,16)}, ${parseInt(b,16)})`); const c = getComputedStyle(e).backgroundColor; if (c && !c.endsWith(', 0)') && c !== 'transparent') return c; } return 'rgb(13, 14, 20)'; };
  const out = [];
  page.querySelectorAll('p, li, h1, h2, h3, a, blockquote, figcaption').forEach((el) => {
    if (!el.textContent.trim() || el.closest('.sr-only') || el.closest('.strong')) return;
    const cs = getComputedStyle(el);
    const r = ratio(cs.color, bgOf(el));
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight) >= 700;
    const need = (size >= 24 || (size >= 18.66 && bold)) ? 3 : 4.5;
    if (r < need) out.push(`${el.tagName} "${el.textContent.trim().slice(0, 30)}" ${r.toFixed(2)} < ${need}`);
  });
  return out;
}
"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for (w, h) in VIEWPORTS:
        key = f'{w}x{h}'
        ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1)
        realfonts.install(ctx)
        page = ctx.new_page()
        errors = []
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'fonts.g' not in m.text else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        failed = []
        page.on('requestfailed', lambda r: failed.append(r.url) if 'fonts.g' not in r.url else None)
        page.on('response', lambda r: failed.append(f'{r.status} {r.url}') if r.status >= 400 else None)
        page.goto(f'http://127.0.0.1:{PORT}/?v=1#cmzoo', wait_until='load')
        page.wait_for_timeout(400)
        page.evaluate("document.getAnimations().forEach(a => a.finish())")
        r = {}
        r['current'] = page.evaluate("document.querySelector('.page.is-current')?.dataset.page")
        r['overflowX'] = page.evaluate("(() => { const p = document.querySelector('.page.is-current'); return p.scrollWidth - p.clientWidth; })()")
        r['bodyOverflowX'] = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        # every image in the page and the CMZoo dialogs: make lazy ones eager, then wait for them
        page.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i => i.loading = 'eager')")
        page.wait_for_timeout(1200)
        r['brokenImgs'] = page.evaluate("""[...document.querySelectorAll('[data-page=cmzoo] img, [id^=lb-cmzoo] img, [data-page=home] img')]
            .filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src'))""")
        r['missingAlt'] = page.evaluate("[...document.querySelectorAll('img')].filter(i => !i.hasAttribute('alt')).map(i => i.getAttribute('src'))")
        # every numbered slide the decks will ask for
        r['slideRefs'] = page.evaluate("""(async () => { const bad = []; for (const d of document.querySelectorAll('.deck[data-deck^=cmzoo]')) {
            for (let n = 1; n <= 6; n++) { const u = d.dataset.src.replace('{n}', String(n).padStart(2, '0')); const res = await fetch(u); if (!res.ok) bad.push(u); } } return bad; })()""")
        r['contrast'] = page.evaluate(CONTRAST_JS)
        # widest menu bar against the sidebar's slanted edge (desktop only)
        if w > 760:
            r['menuFit'] = page.evaluate("""(() => { const side = document.querySelector('.side').getBoundingClientRect();
              return [...document.querySelectorAll('.nav-bar')].map(b => { const br = b.getBoundingClientRect(); const edge = side.left + side.width * (0.89 + 0.11 * (br.top - side.top) / side.height);
              return [b.textContent.trim(), Math.round(edge - (br.right + br.width * .08))]; }); })()""")
        # decks: next, then open full screen, then Escape
        deck_report = []
        for name in ('cmzoo-lofi', 'cmzoo-midfi', 'cmzoo-hifi'):
            sel = f'.deck[data-deck="{name}"]'
            page.locator(sel).scroll_into_view_if_needed()
            page.locator(f'{sel} .deck-btn.next').click()
            page.wait_for_timeout(450)
            page.evaluate("document.getAnimations().forEach(a => a.finish())")
            count = page.locator(f'{sel} .deck-count b').inner_text()
            src = page.evaluate(f"document.querySelector('{sel} .deck-open img:not(.incoming)').getAttribute('src')")
            box = page.locator(f'{sel} .deck-open').bounding_box()
            page.screenshot(path=str(OUT / f'{key}-{name}.png'), clip={'x': 0, 'y': max(0, box['y'] - 260), 'width': w, 'height': min(h, box['height'] + 420)}) if w in (1440, 375) else None
            page.locator(f'{sel} .deck-open').click()
            page.wait_for_timeout(700)
            page.evaluate("document.getAnimations().forEach(a => a.finish())")
            lb = f'#lb-{name}'
            opened = page.evaluate(f"document.querySelector('{lb}').open")
            lbimg = page.evaluate(f"(() => {{ const i = document.querySelector('{lb} .lb-shot img'); return [i.getAttribute('src'), i.alt.slice(0, 40), i.complete && i.naturalWidth > 0]; }})()")
            fit = page.evaluate(f"""(() => {{ const f = document.querySelector('{lb} .lb-frame').getBoundingClientRect(); return [Math.round(f.width), Math.round(f.height), f.right <= innerWidth + .5, f.bottom <= innerHeight + .5]; }})()""")
            if w in (1440, 375) and name == 'cmzoo-hifi':
                page.screenshot(path=str(OUT / f'{key}-{name}-fullscreen.png'))
            page.keyboard.press('Escape')
            page.wait_for_timeout(500)
            page.evaluate("document.getAnimations().forEach(a => a.finish())")
            closed = not page.evaluate(f"document.querySelector('{lb}').open")
            deck_report.append({'deck': name, 'count': count, 'src': src.split('/')[-1], 'lbOpened': opened, 'lbImg': lbimg, 'lbFrameFits': fit, 'closed': closed})
        r['decks'] = deck_report
        # a full-length picture of the page: let the page grow to its content for the shot
        page.evaluate("""(() => { document.body.style.overflow = 'visible'; document.documentElement.style.height = 'auto'; document.body.style.height = 'auto';
            const s = document.querySelector('.site'); s.style.height = 'auto'; const m = document.querySelector('.main'); m.style.overflow = 'visible';
            const pg = document.querySelector('.page.is-current'); pg.style.position = 'relative'; pg.style.overflow = 'visible'; pg.style.inset = 'auto'; })()""")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / f'{key}-full.png'), full_page=True)
        r['errors'] = errors
        r['failed'] = failed
        results[key] = r
        ctx.close()
    # home page with the new card, 1440 only
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
    realfonts.install(ctx)
    page = ctx.new_page()
    page.goto(f'http://127.0.0.1:{PORT}/?v=2#home', wait_until='load')
    page.wait_for_timeout(500)
    page.evaluate("document.getAnimations().forEach(a => a.finish())")
    page.locator('#t-cmzoo').scroll_into_view_if_needed()
    page.screenshot(path=str(OUT / 'home-1440-card.png'))
    ctx.close()
    browser.close()
httpd.shutdown()
print(json.dumps(results, indent=1))
