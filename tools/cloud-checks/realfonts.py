"""Serve the site's Google Fonts from local Fontsource copies, so headless checks render with the
real Archivo, Atkinson Hyperlegible and Martian Mono (the sandbox can't reach Google Fonts)."""
from pathlib import Path

F = Path('/home/claude/fonts')
FILES = {
    'archivo.woff2': F / 'fontsource-variable-archivo-5.3.1/package/files/archivo-latin-standard-normal.woff2',
    'atkinson-400.woff2': F / 'fontsource-atkinson-hyperlegible-5.3.1/package/files/atkinson-hyperlegible-latin-400-normal.woff2',
    'atkinson-700.woff2': F / 'fontsource-atkinson-hyperlegible-5.3.1/package/files/atkinson-hyperlegible-latin-700-normal.woff2',
    'atkinson-400i.woff2': F / 'fontsource-atkinson-hyperlegible-5.3.1/package/files/atkinson-hyperlegible-latin-400-italic.woff2',
    'martian-400.woff2': F / 'fontsource-martian-mono-5.3.1/package/files/martian-mono-latin-400-normal.woff2',
}
CSS = """
@font-face { font-family: 'Archivo'; font-style: normal; font-weight: 100 900; font-stretch: 62% 125%; font-display: block; src: url(https://fonts.gstatic.com/local/archivo.woff2) format('woff2'); }
@font-face { font-family: 'Atkinson Hyperlegible'; font-style: normal; font-weight: 400; font-display: block; src: url(https://fonts.gstatic.com/local/atkinson-400.woff2) format('woff2'); }
@font-face { font-family: 'Atkinson Hyperlegible'; font-style: normal; font-weight: 700; font-display: block; src: url(https://fonts.gstatic.com/local/atkinson-700.woff2) format('woff2'); }
@font-face { font-family: 'Atkinson Hyperlegible'; font-style: italic; font-weight: 400; font-display: block; src: url(https://fonts.gstatic.com/local/atkinson-400i.woff2) format('woff2'); }
@font-face { font-family: 'Martian Mono'; font-style: normal; font-weight: 400; font-display: block; src: url(https://fonts.gstatic.com/local/martian-400.woff2) format('woff2'); }
"""


def install(ctx):
    ctx.route('https://fonts.googleapis.com/**', lambda r: r.fulfill(status=200, content_type='text/css', body=CSS, headers={'Access-Control-Allow-Origin': '*'}))
    ctx.route('https://fonts.gstatic.com/**', lambda r: r.fulfill(status=200, content_type='font/woff2', body=FILES[r.request.url.rsplit('/', 1)[-1]].read_bytes(), headers={'Access-Control-Allow-Origin': '*'}))
