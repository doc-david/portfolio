# Cloud checks

Headless-Chrome checks for `site/index.html`, written for Claude's cloud workspace (Linux with Python, Playwright and Google Chrome). This PC has no Python, so they don't run here.

- `check_site.py <site dir> <out dir>`: at 1920, 1440, 1366, 1280 and 375 wide, checks console errors, sideways scroll, broken images and slides, alt text, text contrast and the menu-bar fit, and pages each CMZoo deck forward and opens and closes its full-screen view. Saves screenshots.
- `stress.py`: the break-ui pass: 320 wide, a landscape phone, a short laptop window, 200% zoom, a doubled root font size and 2560 wide. Reports clipped text, sideways scroll, deck and full-screen sizes and the smallest text.
- `realfonts.py`: the workspace can't reach Google Fonts, so the scripts route those requests to Fontsource copies of Archivo, Atkinson Hyperlegible and Martian Mono. Get them with `npm pack @fontsource-variable/archivo @fontsource/atkinson-hyperlegible @fontsource/martian-mono` in `/home/claude/fonts`, then untar each package into a folder named after its .tgz.

Full-length screenshots of the scrolling `.page` can leave lazy-loaded pictures blank; that's the capture, not the page. Check pictures in place instead.
