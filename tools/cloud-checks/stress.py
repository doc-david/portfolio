"""break-ui stress pass for the CMZoo page: extreme widths, short heights, landscape phone,
browser zoom and doubled root font size. Reports clipped or overflowing text, sideways scroll,
deck and full-screen sizes, and the smallest text on the page. Screens go to shots/stress-*.png.
"""
import functools, http.server, json, socketserver, threading
from playwright.sync_api import sync_playwright
import realfonts

SITE = '/home/claude/portfolio/site'
h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE); h.log_message = lambda *a: None
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.TCPServer(('127.0.0.1', 0), h); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()

ENVS = [
    ('320x568', dict(width=320, height=568), 1, None),
    ('812x375-landscape', dict(width=812, height=375), 1, None),
    ('1280x600-short', dict(width=1280, height=600), 1, None),
    ('720x450-zoom200', dict(width=720, height=450), 2, None),        # 1440x900 at 200% browser zoom
    ('1440x900-root200', dict(width=1440, height=900), 1, '200%'),     # text-only zoom: root font size doubled
    ('2560x1440', dict(width=2560, height=1440), 1, None),
]

PROBE = r"""
() => {
  const page = document.querySelector('.page.is-current');
  const vw = page.clientWidth;
  const out = { overflowX: page.scrollWidth - page.clientWidth, clippedText: [], tightBoxes: [], smallest: 99, decks: [] };
  page.querySelectorAll('h1, h2, h3, p, li, blockquote, a.btn, .deck-count').forEach((el) => {
    if (el.closest('.sr-only')) return;
    const r = el.getBoundingClientRect();
    if (r.width && (r.right > vw + 1 || r.left < -1)) out.clippedText.push(`${el.tagName}.${el.className} "${el.textContent.trim().slice(0, 28)}" ${Math.round(r.left)}..${Math.round(r.right)} of ${vw}`);
    if (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflow !== 'visible') out.tightBoxes.push(`${el.tagName} "${el.textContent.trim().slice(0, 28)}"`);
    const fs = parseFloat(getComputedStyle(el).fontSize); if (fs < out.smallest) out.smallest = fs;
  });
  page.querySelectorAll('.deck[data-deck^=cmzoo]').forEach((d) => {
    const s = d.querySelector('.deck-open').getBoundingClientRect(), b = d.querySelector('.deck-bar').getBoundingClientRect();
    out.decks.push(`${d.dataset.deck}: slide ${Math.round(s.width)}x${Math.round(s.height)}, bar ${Math.round(b.height)}px tall`);
  });
  const hmw = page.querySelector('.hmw').getBoundingClientRect();
  out.hmw = `${Math.round(hmw.width)}x${Math.round(hmw.height)}`;
  const h1 = page.querySelector('.h1').getBoundingClientRect();
  out.h1 = `${Math.round(h1.left)}..${Math.round(h1.right)} h${Math.round(h1.height)}`;
  return out;
}
"""

report = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for name, vp, dsf, root in ENVS:
        ctx = b.new_context(viewport=vp, device_scale_factor=dsf)
        realfonts.install(ctx)
        pg = ctx.new_page()
        pg.goto(f'http://127.0.0.1:{PORT}/?v=9#cmzoo', wait_until='load')
        if root:
            pg.add_style_tag(content=f'html {{ font-size: {root} !important; }}')
        pg.wait_for_timeout(500)
        pg.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i => i.loading = 'eager'); document.getAnimations().forEach(a => a.finish())")
        pg.wait_for_timeout(500)
        r = pg.evaluate(PROBE)
        # full screen view of the tallest hi-fi screen (confirmation, slide 6)
        sel = '.deck[data-deck="cmzoo-hifi"]'
        pg.locator(sel).scroll_into_view_if_needed()
        pg.locator(f'{sel} .deck-tick').nth(5).click()
        pg.wait_for_timeout(450)
        pg.evaluate("document.getAnimations().forEach(a => a.finish())")
        if name in ('320x568', '812x375-landscape'):
            box = pg.locator(sel).bounding_box()
            pg.screenshot(path=f'/home/claude/portfolio-build/shots/stress-{name}-deck.png')
        pg.locator(f'{sel} .deck-open').click()
        pg.wait_for_timeout(700)
        pg.evaluate("document.getAnimations().forEach(a => a.finish())")
        r['fullscreen'] = pg.evaluate("""(() => { const f = document.querySelector('#lb-cmzoo-hifi .lb-frame').getBoundingClientRect(); const s = document.querySelector('#lb-cmzoo-hifi .lb-shot').getBoundingClientRect();
            const bar = document.querySelector('#lb-cmzoo-hifi .lb-bar').getBoundingClientRect();
            return `frame ${Math.round(f.width)}x${Math.round(f.height)} in ${innerWidth}x${innerHeight}, shot ${Math.round(s.width)}x${Math.round(s.height)}, bar bottom ${Math.round(bar.bottom)}`; })()""")
        if name in ('320x568', '812x375-landscape'):
            pg.screenshot(path=f'/home/claude/portfolio-build/shots/stress-{name}-fullscreen.png')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
        if name == '320x568':
            for sel2, tag in (('[data-page=cmzoo] .hmw', 'hmw'), ('#h-cmzoo', 'top')):
                pg.locator(sel2).scroll_into_view_if_needed(); pg.wait_for_timeout(200)
                pg.screenshot(path=f'/home/claude/portfolio-build/shots/stress-{name}-{tag}.png')
        report[name] = r
        ctx.close()
    # home card with a description twice as long, at the two-column width
    ctx = b.new_context(viewport=dict(width=1440, height=900))
    realfonts.install(ctx)
    pg = ctx.new_page()
    pg.goto(f'http://127.0.0.1:{PORT}/?v=10#home', wait_until='load'); pg.wait_for_timeout(400)
    pg.evaluate("""(() => { const p = document.querySelector('#t-cmzoo').closest('.proj').querySelector('p'); p.textContent = p.textContent + ' ' + p.textContent; document.getAnimations().forEach(a => a.finish()); })()""")
    pg.locator('#t-cmzoo').scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    report['home-long-card'] = pg.evaluate("(() => { const a = document.querySelector('#t-cmzoo').closest('.proj').getBoundingClientRect(); const pg = document.querySelector('.page.is-current'); return `card ${Math.round(a.width)}x${Math.round(a.height)}, overflowX ${pg.scrollWidth - pg.clientWidth}`; })()")
    pg.screenshot(path='/home/claude/portfolio-build/shots/stress-home-long-card.png')
    ctx.close()
    b.close()
srv.shutdown()
print(json.dumps(report, indent=1))
