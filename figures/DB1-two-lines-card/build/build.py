"""Draws the card from elements.tsv: writes figure.html (the page the picture is rendered from; the fonts written into it). With
--measure it opens that page in a Chrome browser through Playwright for Python and tests the layout without writing a picture; with
--render it makes the same tests and then renders figure.png (3000 by 3000 pixels: a 1500 by 1500 page at scale 2).

How it draws. A quotation's lines stand 1.2 times its size apart (Q_LINE_HEIGHT), so that a superscript keeps 6 or more clear
pixel rows under the line above it (at 1.14 the "26" of row 3 kept 5). "10^25" in a text is drawn as 10 with 25 as a superscript (0.6 of the text's size, raised). A bill number, a dollar
amount, a date and a power of ten are each set in a span that may not break across lines. Only the large mark (the framework's
power of ten and "ten times lower") is red.

The layout tests (each a fault, exit 1): a text drawn under 8.5 pixels at the 560-pixel scale (the superscripts and the foot lines
included); a text wider than its column; two texts' boxes overlapping; anything outside the page or inside its bottom margin; a span
that may not break drawn on two lines; more than 3 lines in the headline or more than 4 lines under the strip; a text that holds a
bill number, a dollar amount, a date or a power of ten that is not inside such a span.

Usage: python3 -I -B build/build.py --outdir <dir> [--measure | --render] [--chrome <path to the browser>]
       [--elements <another elements.tsv>] [--css <one more style line>]   (these two draw a changed copy: the controls of the tests
       that check this script use them, to show that a small text, a broken bill number or a flat superscript is refused)
Writes only new files in --outdir (it refuses a file that exists) and removes nothing; with --measure or --render it also makes a folder
browser_home in --outdir (the browser's own settings). Exit codes: 0 done; 1 a layout test failed; 3 no browser.
"""
import argparse
import os
import re
import struct
import sys
from base64 import b64encode
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent
INK, MUTED, RULE, RED, TINT, PAPER, BAND = '#1b211e', '#4f5753', '#d8d2c4', '#c8321f', '#f8e1d8', '#f7f4ee', '#ebe6da'
NO_BROWSER = 'no browser: Playwright for Python, or the Chrome named with --chrome, was not found'
MIN_AT_560 = 8.5
MAX_LINES = {'h1': 3, 'foot': 4}
PAD_BOTTOM = 24
Q_LINE_HEIGHT = 1.2  # a quotation's line height (see the top of this file)
# Spans that may not break: a bill number, a dollar amount (with "million" or "billion"), a date, a section, a power of ten.
NOBREAK = re.compile(r'H\.R\. \d+|\$\d[\d,]*(?: (?:million|billion))?|'
                     r'(?:Jan\.|Feb\.|March|April|May|June|July|Aug\.|Sept\.|Oct\.|Nov\.|Dec\.) \d{1,2}, \d{4}|Sec\. \d+\(\d+\)|10\^\d+')


def tsv(p):
    lines = Path(p).read_text().rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:]]


def fonts():
    out = []
    for w, n in ((400, 'Inter-Regular.otf'), (700, 'Inter-Bold.otf'), (800, 'Inter-ExtraBold.otf')):
        b = b64encode((HERE / 'fonts' / n).read_bytes()).decode()
        out.append(f'@font-face{{font-family:"Card Inter";font-weight:{w};src:url(data:font/otf;base64,{b}) format("opentype");font-display:block}}')
    return '\n'.join(out)


def marked(text):
    """The text as HTML: no-break spans, and "10^25" as 10 with a superscript."""
    out, last = [], 0
    for m in NOBREAK.finditer(text):
        out.append(escape(text[last:m.start()]))
        tok = escape(m.group(0))
        tok = re.sub(r'10\^(\d+)', r'<span class="base">10</span><sup>\1</sup>', tok)
        out.append(f'<span class="nb">{tok}</span>')
        last = m.end()
    out.append(escape(text[last:]))
    return ''.join(out)


def page(E, sizes, extra_css=''):
    def t(k, cls, tag='div'):
        return f'<{tag} class="{cls}" style="font-size:{sizes[k]}px" data-el="{k}">{marked(E[k])}</{tag}>'

    def lab(r):
        return f'<div class="labline">{t(r + ".who", "who", "span")} {t(r + ".meta", "meta", "span")}</div>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
{fonts()}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1500px;height:1500px;background:{PAPER};color:{INK};font-family:"Card Inter"}}
.wrap{{width:1500px;height:1500px;padding:32px 56px {PAD_BOTTOM}px;display:flex;flex-direction:column}}
.h1{{font-weight:800;line-height:1.1;letter-spacing:-1px;padding-bottom:12px}}
.row{{flex:1 1 auto;border-top:5px solid {INK};padding:10px 0 8px}}
.labline{{line-height:1.3;margin-bottom:6px}}
.who{{font-weight:800;letter-spacing:2px}} .meta{{font-weight:700;color:{MUTED}}}
.q{{font-weight:800;line-height:{Q_LINE_HEIGHT};letter-spacing:-.5px;border-left:8px solid {INK};padding-left:18px;margin:4px 0}}
.sm{{font-weight:700;color:{MUTED};line-height:1.25;margin-top:6px}}
.mark{{flex:0 0 auto;background:{TINT};border-top:5px solid {INK};padding:6px 24px 12px;display:flex;align-items:center;justify-content:space-between}}
.mark .side{{display:flex;flex-direction:column;align-items:center}}
.num{{font-weight:800;line-height:1.2;letter-spacing:-3px}} .num.red{{color:{RED}}}
.vs{{font-weight:700;color:{MUTED}}} .ratio{{font-weight:800;color:{RED};line-height:1.15}}
.mlab{{font-weight:700;color:{MUTED};line-height:1.2}}
.strip{{flex:0 0 auto;background:{BAND};border-top:5px solid {INK};padding:12px 18px 14px}}
.strip .q{{border-left:none;padding-left:0}}
.foot{{flex:0 0 auto;border-top:2px solid {RULE};padding-top:10px;line-height:1.3}}
.foot .f1{{font-weight:700}} .foot .fx{{color:{MUTED};font-weight:400}}
.nb{{white-space:nowrap}}
sup{{font-size:.6em;line-height:0;vertical-align:baseline;position:relative;top:-.72em;letter-spacing:0}}
{extra_css}
</style></head><body><div class="wrap" data-col="0">
<div data-col="0">{t('h1', 'h1')}</div>
<section class="row" data-col="0">{lab('r1')}{t('r1.quote', 'q')}</section>
<section class="row" data-col="0">{lab('r2')}{t('r2.lead', 'sm')}{t('r2.quote', 'q')}{t('r2.money', 'sm')}{t('r2.sem', 'sm')}</section>
<section class="mark" data-col="0"><div class="side">{t('mk.a', 'num red')}{t('mk.a_lab', 'mlab')}</div>{t('mk.vs', 'vs')}
<div class="side">{t('mk.b', 'num')}{t('mk.b_lab', 'mlab')}</div>{t('mk.ratio', 'ratio')}</section>
<section class="row" data-col="0">{lab('r3')}{t('r3.quote', 'q')}</section>
<section class="row" data-col="0">{lab('r4')}{t('r4.quote', 'q')}{t('r4.small', 'sm')}</section>
<section class="strip" data-col="0">{lab('st')}{t('st.quote', 'q')}</section>
<div class="foot" data-col="0">{t('foot1', 'f1')}{t('foot2', 'fx')}</div>
</div></body></html>
"""


LAYOUT = """([padBottom, maxLines]) => {
  const out = [], bad = [];
  const wrap = document.querySelector('.wrap');
  if (wrap.scrollHeight > wrap.clientHeight + 1 || wrap.scrollWidth > wrap.clientWidth + 1) bad.push('page overflows');
  for (const r of document.querySelectorAll('.row, .foot, .mark, .strip')) {
    if (r.scrollHeight > r.clientHeight + 1) bad.push('overflow down: ' + r.textContent.slice(0, 40));
  }
  const whole = x => Math.floor(x + 0.5);
  const lineCount = e => { const tops = []; const rg = document.createRange();
    const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) { if (n.parentElement.closest('sup')) continue; rg.selectNodeContents(n);
      for (const q of rg.getClientRects()) { const m = (q.top + q.bottom) / 2; if (!tops.some(t => Math.abs(t - m) < q.height / 2)) tops.push(m); } }
    return tops.length; };
  const els = [...document.querySelectorAll('[data-el]')];
  for (const e of els) {
    const r = e.getBoundingClientRect(), col = e.closest('[data-col]').getBoundingClientRect();
    const fs = parseFloat(getComputedStyle(e).fontSize);
    const n = lineCount(e);
    out.push([e.dataset.el, fs, whole(r.left), whole(r.top), whole(r.width), whole(r.height), whole(col.width), e.scrollWidth, e.clientWidth, n]);
    if (e.scrollWidth > e.clientWidth + 1 || r.right > col.right + 1 || r.left < col.left - 1) bad.push('wider than its column: ' + e.dataset.el);
    if (r.right > 1500 || r.bottom > 1500 - padBottom + 1 || r.left < 0 || r.top < 0) bad.push('outside the page or in its bottom margin: ' + e.dataset.el);
    for (const s of e.querySelectorAll('sup')) out.push([e.dataset.el + ' (superscript ' + s.textContent + ')', parseFloat(getComputedStyle(s).fontSize), 0, 0, 0, 0, 0, 0, 0, 1]);
  }
  const h1 = out.find(r => r[0] === 'h1'); if (h1[9] > maxLines.h1) bad.push('headline on ' + h1[9] + ' lines');
  const feet = out.filter(r => r[0].startsWith('foot')).reduce((a, r) => a + r[9], 0); if (feet > maxLines.foot) bad.push('the feet on ' + feet + ' lines');
  for (const s of document.querySelectorAll('.nb')) {
    const rs = [...s.getClientRects()].filter(q => q.width > 0.5);
    const base = s.querySelector('.base') ? s.querySelector('.base').getBoundingClientRect() : rs[0];
    const off = rs.filter(q => Math.abs((q.top + q.bottom) / 2 - (base.top + base.bottom) / 2) > base.height * 0.6);
    if (off.length) bad.push('broken across lines: "' + s.textContent + '" in ' + s.closest('[data-el]').dataset.el);
  }
  for (let a = 0; a < els.length; a++) for (let b = a + 1; b < els.length; b++) {
    const x = els[a].getBoundingClientRect(), y = els[b].getBoundingClientRect();
    if (x.left < y.right - 1 && y.left < x.right - 1 && x.top < y.bottom - 1 && y.top < x.bottom - 1) bad.push('overlap: ' + els[a].dataset.el + ' and ' + els[b].dataset.el);
  }
  return [out, bad];
}"""


def unwrapped(E):
    """Texts holding a token that must not break, counted against the spans the page will draw (a test of marked())."""
    bad = []
    for k, v in E.items():
        html = marked(v)
        if html.count('class="nb"') != len(NOBREAK.findall(v)):
            bad.append(f'a token not in a no-break span: {k}')
        if '^' in re.sub(r'<[^>]+>', '', html):
            bad.append(f'a "^" left in the drawn text: {k}')
    return bad


def png_size(data):
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('not a PNG')
    return struct.unpack('>II', data[16:24])


def browser(chrome):
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        print(NO_BROWSER + ' (Playwright for Python is not installed)')
        sys.exit(3)
    if chrome and not (os.path.isfile(chrome) and os.access(chrome, os.X_OK)):
        print(NO_BROWSER + f' ({chrome} is not there)')
        sys.exit(3)


def open_page(pw, html_text, chrome, home):
    kw = {'args': ['--headless=new', '--disable-crash-reporter'],
          'env': dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / '.config'), XDG_CACHE_HOME=str(home / '.cache'))}
    if chrome:
        kw['executable_path'] = chrome
    try:
        b = pw.chromium.launch(**kw)
    except Exception as x:
        print(NO_BROWSER + f' ({type(x).__name__})')
        sys.exit(3)
    pg = b.new_page(viewport={'width': 1500, 'height': 1500}, device_scale_factor=2, offline=True)
    pg.set_content(html_text)
    ok = pg.evaluate("""async () => { const ws=[400,700,800];
      await Promise.all(ws.map(w=>document.fonts.load(w+' 24px "Card Inter"'))); await document.fonts.ready;
      return ws.every(w=>document.fonts.check(w+' 24px "Card Inter"')); }""")
    if not ok:
        print('build: the fonts of build/fonts/ were not applied')
        sys.exit(1)
    return b, pg


def measure_page(pg):
    rows, bad = pg.evaluate(LAYOUT, [PAD_BOTTOM, MAX_LINES])
    for el, fs, *_ in rows:
        if fs * 560 / 1500 < MIN_AT_560 - 1e-9:
            bad.append(f'too small at 560 pixels: {el} {fs * 560 / 1500:.2f} px')
    return rows, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--outdir', required=True)
    ap.add_argument('--measure', action='store_true')
    ap.add_argument('--render', action='store_true')
    ap.add_argument('--chrome')
    ap.add_argument('--elements')
    ap.add_argument('--css')
    a = ap.parse_args()
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    made = [out / 'figure.html'] + ([out / 'layout.tsv'] if a.measure or a.render else []) + ([out / 'figure.png'] if a.render else [])
    for p in made:
        if p.exists():
            sys.exit(f'refused: {p.name} exists')
    if a.measure or a.render:
        browser(a.chrome)
    els = tsv(a.elements or FOLDER / 'elements.tsv')
    E = {r['element_id']: r['text'] for r in els}
    sizes = {r['element_id']: r['size_px_on_1500'] for r in els}
    doc = page(E, sizes, a.css or '')
    (out / 'figure.html').write_text(doc)
    line = f'build: wrote figure.html ({len(E)} texts)'
    pre = unwrapped(E)
    if not (a.measure or a.render):
        print(line)
        if pre:
            for x in pre:
                print('  LAYOUT', x)
            print('build: FAIL')
            sys.exit(1)
        return
    from playwright.sync_api import sync_playwright
    home = out / 'browser_home'
    home.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        b, pg = open_page(pw, doc, a.chrome, home)
        version = b.version
        rows, bad = measure_page(pg)
        bad = pre + bad
        png = pg.screenshot(animations='disabled') if (a.render and not bad) else None
        b.close()
    with open(out / 'layout.tsv', 'x') as f:
        f.write('element\tfont_px_on_1500\tfont_px_at_560\tleft\ttop\twidth\theight\tcolumn_width\tscroll_width\tclient_width\tlines\n')
        for r in rows:
            f.write('\t'.join(str(x) for x in [r[0], r[1], f'{r[1] * 560 / 1500:.2f}'] + r[2:]) + '\n')
    small = min(r[1] * 560 / 1500 for r in rows)
    h1 = [r for r in rows if r[0] == 'h1'][0][9]
    feet = sum(r[9] for r in rows if r[0].startswith('foot'))
    line += (f'; browser {version}; layout: {len(rows)} texts measured, smallest read at 560 px {small:.2f} px, headline {h1} lines, '
             f'feet {feet} lines, {len(bad)} faults')
    if bad:
        print(line)
        for x in bad:
            print('  LAYOUT', x)
        print('build: FAIL')
        sys.exit(1)
    if png is not None:
        w, h = png_size(png)
        if (w, h) != (3000, 3000):
            print(f'build: picture is {w}x{h}, not 3000x3000')
            sys.exit(1)
        with open(out / 'figure.png', 'xb') as f:
            f.write(png)
        line += f'; picture {w}x{h}'
    print(line)
    print('build: PASS')


if __name__ == '__main__':
    main()
