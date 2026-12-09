"""Draws the card of the six groups quoted in the sponsors' release on the SAFE AI Act discussion draft, and what the funders' own lists show
for each, from <rec>/record.json and <rec>/elements.tsv (made by build/make_record.py). Writes figure.html (the page the picture is rendered
from; the fonts are written into it), then opens it in Chrome through Playwright for Python and tests the layout; with --render it also writes
figure.png (3000 by 3000 pixels: a 1500 by 1500 page at scale 2). Writes layout.tsv (every text: size, place, lines) and geometry.tsv (every
amount bar: its tag, its sum from record.json, its drawn width and the width the scale gives).
Layout tests: every text at least 8.5 px when the picture is shown 560 wide; no text outside the page's margin; no two texts overlapping;
the title at most 3 lines, the sub-head at most 3, the foot at most 4 lines in all; no break inside a dollar amount, a span of years, a date
or a count such as "3 of the 6" (each is one unbreakable span; a span drawn on two lines is a fault); the rows of groups (the marks) at least
60% of the page's height; every bar's width equal to the scale's width for its sum (to 0.5 page pixel).
Usage: python3 -I -B build/build.py --rec <folder> --out <folder> [--render] [--chrome <path>] [--style-off <name>]
--style-off takes one named style rule out (a control: a test must then fail). Refuses a file that exists; removes nothing.
Exit codes: 0 done; 1 a test failed; 3 no browser."""
import argparse
import json
import re
import sys
from base64 import b64encode
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = 1500
MARGIN = 22
MIN_AT_560 = 8.5
PAPER, INK, MUTED, RULE = '#f6f3ec', '#1c1d1b', '#4f524a', '#1c1d1b'
COLOR = {'cg': '#e0601c', 'tl': '#1f6fd1', 'sff': '#79a6e6', 'fli': '#8f8b80'}
BAR_MAX, BAR_TOP = 260.0, 3446500  # the scale: BAR_MAX page pixels for the largest sum drawn; width is linear in dollars
BAR_MIN = 4.0

STYLE = {
    'nobreak': '.nb{white-space:nowrap}',
    'rows_fill': '.rows{flex:1 1 auto} .grow{flex:1 1 0}',
    'tag_gap': '.tag + .tag{margin-top:8px}',
}


def bar_width(usd):
    return round(max(BAR_MIN, BAR_MAX * usd / BAR_TOP), 1)


def tsv(p):
    lines = Path(p).read_text(encoding='utf-8').rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:] if ln.strip()]


def fonts():
    out = []
    for w, n in ((400, 'Inter-Regular.otf'), (700, 'Inter-Bold.otf'), (800, 'Inter-ExtraBold.otf')):
        b = b64encode((HERE / 'fonts' / n).read_bytes()).decode()
        out.append(f'@font-face{{font-family:"Card Inter";font-weight:{w};src:url(data:font/otf;base64,{b}) format("opentype");font-display:block}}')
    return '\n'.join(out)


NOBREAK = re.compile(r'\$[0-9][0-9,.]*(?: million)?|(?:Jan|Feb|Mar|Apr|May|June|July|Aug|Sept|Oct|Nov|Dec)\.? [0-9]{1,2}, [0-9]{4}'
                     r'|[0-9]+ of (?:the )?[0-9]+|[0-9]{4}-[0-9]{4}|[0-9]{4} to [0-9]{4}|[0-9]+ (?:grants?|rows?)|github\.com/[^\s,]+|figures/[a-z-]+')


def txt(s):
    """Escapes a string and wraps every dollar amount, date, span of years, count and address in one unbreakable span."""
    out, i = [], 0
    for m in NOBREAK.finditer(s):
        out.append(escape(s[i:m.start()]))
        out.append(f'<span class="nb">{escape(m.group(0))}</span>')
        i = m.end()
    out.append(escape(s[i:]))
    return ''.join(out)


def page(E, rec, style_off):
    def t(k, cls, tag='div'):
        return f'<{tag} class="t {cls}" data-el="{k}">{txt(E[k])}</{tag}>'
    legend = ''.join(f'<div class="li"><i class="sw" style="background:{COLOR[f]}"></i>{t("legend." + f, "lg")}</div>' for f in ('cg', 'tl', 'sff', 'fli'))
    rows = []
    for g in rec['groups']:
        k = g['group']
        tags = []
        for f in g['families']:
            s = rec['tags'][f'{k}.{f}']['sum']
            tags.append(f'<div class="tag"><i class="bar" data-bar="{k}.{f}" data-sum="{s}" style="width:{bar_width(s)}px;background:{COLOR[f]}"></i>'
                        f'{t(f"tag.{k}.{f}", "tg")}</div>')
        if not tags:
            tags.append(f'<div class="t none" data-el="none.{k}">{txt(E["none"])}</div>')
        rows.append(f'<div class="grp grow" data-row="{k}"><div class="c1">{t(k + ".org", "org")}{t(k + ".who", "who")}</div>'
                    f'<div class="c2">{t(k + ".words", "qw")}</div><div class="c3">{"".join(tags)}</div></div>')
    style = '\n'.join(v for n, v in STYLE.items() if n != style_off)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
{fonts()}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{PAGE}px;height:{PAGE}px;background:{PAPER};color:{INK};font-family:"Card Inter";overflow:hidden}}
.wrap{{width:{PAGE}px;height:{PAGE}px;padding:{MARGIN}px 26px;display:flex;flex-direction:column}}
.t{{line-height:1.25}}
.kicker{{font-size:23px;font-weight:700;color:{MUTED};letter-spacing:.3px}}
.title{{font-size:45px;font-weight:800;line-height:1.12;letter-spacing:-.8px;margin-top:8px}}
.subhead{{font-size:27px;font-weight:700;margin-top:10px}}
.legend{{display:grid;grid-template-columns:1fr 1fr;column-gap:24px;row-gap:4px;margin-top:16px}}
.li{{display:flex;align-items:baseline;gap:9px}}
.sw{{display:inline-block;width:18px;height:18px;flex:0 0 18px;transform:translateY(2px)}}
.lg{{font-size:23px}}
.note{{font-size:23px;color:{MUTED};font-weight:700;margin-top:4px}}
.rows{{display:flex;flex-direction:column;margin-top:14px}}
.grp{{display:grid;grid-template-columns:340px 520px 1fr;column-gap:22px;border-top:3px solid {RULE};padding:12px 0 10px;align-items:start}}
.org{{font-size:28px;font-weight:800;line-height:1.15}}
.who{{font-size:23px;color:{MUTED};margin-top:4px}}
.qw{{font-size:27px;font-weight:700;letter-spacing:-.3px;border-left:6px solid {INK};padding-left:12px}}
.tag{{display:flex;flex-direction:column;align-items:flex-start;gap:3px}}
.bar{{display:block;height:20px;flex:0 0 auto;order:2}}
.tg{{font-size:23px;font-weight:800;letter-spacing:-.2px}}
.none{{font-size:23px;font-weight:700;color:{MUTED};border:2px dashed #8f8b80;padding:3px 8px;display:inline-block}}
.foot{{border-top:3px solid {RULE};padding-top:8px;margin-top:6px}}
.ft{{font-size:23px;color:{MUTED}}}
.ft.b{{color:{INK};font-weight:700}}
{style}
</style></head><body><div class="wrap">
{t('kicker', 'kicker')}{t('title', 'title')}{t('sub', 'subhead')}
<div class="legend">{legend}</div>{t('legend.note', 'note')}
<div class="rows">{''.join(rows)}</div>
<div class="foot">{t('foot.against', 'ft b')}{t('foot.src', 'ft')}</div>
</div></body></html>"""


MEASURE_JS = r"""() => {
  const out = {texts: [], bars: [], nb: [], rows: null, page: [document.documentElement.scrollWidth, document.documentElement.scrollHeight]};
  for (const el of document.querySelectorAll('[data-el]')) {
    const r = document.createRange(); r.selectNodeContents(el);
    const frs = [...r.getClientRects()].filter(q => q.width > 0.5 && q.height > 0.5);
    const lines = {};
    for (const q of frs) { const k = Math.round(q.top + q.height / 2); let hit = null;
      for (const key of Object.keys(lines)) if (Math.abs(key - k) < q.height * 0.4) hit = key;
      const key = hit === null ? k : hit; const L = lines[key] || {x0: 1e9, x1: -1e9, y0: 1e9, y1: -1e9};
      L.x0 = Math.min(L.x0, q.left); L.x1 = Math.max(L.x1, q.right); L.y0 = Math.min(L.y0, q.top); L.y1 = Math.max(L.y1, q.bottom); lines[key] = L; }
    const b = el.getBoundingClientRect();
    out.texts.push({el: el.dataset.el, fs: parseFloat(getComputedStyle(el).fontSize), x: b.left, y: b.top, w: b.width, h: b.height,
                    lines: Object.values(lines).sort((a, c) => a.y0 - c.y0), text: el.textContent});
  }
  for (const s of document.querySelectorAll('.nb')) {
    const rs = [...s.getClientRects()].filter(q => q.width > 0.5);
    out.nb.push({text: s.textContent, el: s.closest('[data-el]').dataset.el, parts: rs.length});
  }
  for (const b of document.querySelectorAll('[data-bar]')) {
    const q = b.getBoundingClientRect();
    out.bars.push({id: b.dataset.bar, sum: parseInt(b.dataset.sum), w: q.width, x: q.left, y: q.top, h: q.height});
  }
  const rw = document.querySelector('.rows'); if (rw) { const q = rw.getBoundingClientRect(); out.rows = [q.top, q.bottom]; }
  return out;
}"""

WIRE_JS = r"""(color) => {
  const boxes = [];
  for (const el of document.querySelectorAll('[data-el]')) {
    const r = document.createRange(); r.selectNodeContents(el);
    for (const q of r.getClientRects()) if (q.width > 0.5 && q.height > 0.5) boxes.push([q.left, q.top, q.width, q.height]);
  }
  for (const b of document.querySelectorAll('[data-bar]')) { const q = b.getBoundingClientRect(); b.style.background = '#9a9a9a'; }
  document.querySelectorAll('[data-el]').forEach(e => { e.style.color = 'transparent'; e.style.borderLeftColor = '#9a9a9a'; });
  document.querySelectorAll('.sw').forEach(e => e.style.background = '#9a9a9a');
  for (const [x, y, w, h] of boxes) { const d = document.createElement('div');
    d.style.cssText = `position:absolute;left:${x}px;top:${y + h * 0.18}px;width:${w}px;height:${h * 0.64}px;background:${color};z-index:9`;
    document.body.appendChild(d); }
  return boxes.length;
}"""


def faults_of(m, limits):
    """The layout tests. limits: {'title': 3, 'subhead': 3, 'foot_lines': 4, 'foot_prefix': 'foot.', 'marks': 0.6} ."""
    F = []
    floor = MIN_AT_560 * PAGE / 560
    for t in m['texts']:
        if t['fs'] + 1e-6 < floor:
            F.append(f'size {t["el"]} {t["fs"]}px on the {PAGE} page = {t["fs"] * 560 / PAGE:.2f} px at 560')
        for L in t['lines']:
            if L['x0'] < MARGIN - 0.5 or L['x1'] > PAGE - MARGIN + 0.5 or L['y0'] < MARGIN - 6 or L['y1'] > PAGE - MARGIN + 6:
                F.append(f'outside {t["el"]} {L}')
    allL = [(t['el'], L) for t in m['texts'] for L in t['lines']]
    for i in range(len(allL)):
        for j in range(i + 1, len(allL)):
            a, A = allL[i]
            b, B = allL[j]
            if a == b:
                continue
            ox = min(A['x1'], B['x1']) - max(A['x0'], B['x0'])
            oy = min(A['y1'], B['y1']) - max(A['y0'], B['y0'])
            if ox > 1 and oy > 1:
                F.append(f'overlap {a} / {b}')
    for k, n in limits.get('max_lines', {}).items():
        for t in m['texts']:
            if t['el'] == k and len(t['lines']) > n:
                F.append(f'lines {k}: {len(t["lines"])} > {n}')
    fp = limits.get('foot_prefix')
    if fp:
        fl = sum(len(t['lines']) for t in m['texts'] if t['el'].startswith(fp))
        if fl > limits['foot_lines']:
            F.append(f'foot lines {fl} > {limits["foot_lines"]}')
    for s in m['nb']:
        if s['parts'] != 1:
            F.append(f'break inside "{s["text"]}" ({s["el"]})')
    if m.get('rows') and limits.get('marks'):
        share = (m['rows'][1] - m['rows'][0]) / PAGE
        if share < limits['marks']:
            F.append(f'marks {share:.3f} of the height < {limits["marks"]}')
    if m['page'] != [PAGE, PAGE]:
        F.append(f'page scrolls to {m["page"]}')
    return F


def browser(chrome):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('build.py: Playwright for Python is not installed')
        sys.exit(3)
    return sync_playwright, chrome


def open_page(pw, chrome, html_path):
    b = pw.chromium.launch(executable_path=chrome, args=['--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb'])
    p = b.new_page(viewport={'width': PAGE, 'height': PAGE}, device_scale_factor=2)
    p.goto(Path(html_path).resolve().as_uri())
    p.evaluate('document.fonts.ready.then(() => true)')
    return b, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rec', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--render', action='store_true')
    ap.add_argument('--chrome', default='/usr/bin/google-chrome')
    ap.add_argument('--style-off', default='')
    a = ap.parse_args()
    rec = json.loads((Path(a.rec) / 'record.json').read_text())
    E = {e['element']: e['text'] for e in tsv(Path(a.rec) / 'elements.tsv')}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for n in ('figure.html', 'figure.png', 'layout.tsv', 'geometry.tsv'):
        if (out / n).exists():
            sys.exit(f'build.py: {out / n} exists')
    (out / 'figure.html').write_text(page(E, rec, a.style_off), encoding='utf-8')
    spw, chrome = browser(a.chrome)
    with spw() as pw:
        b, p = open_page(pw, chrome, out / 'figure.html')
        m = p.evaluate(MEASURE_JS)
        F = faults_of(m, {'max_lines': {'title': 3, 'sub': 3}, 'foot_prefix': 'foot.', 'foot_lines': 4, 'marks': 0.6})
        for bar in m['bars']:
            want = bar_width(rec['tags'][bar['id']]['sum'])
            if bar['sum'] != rec['tags'][bar['id']]['sum'] or abs(bar['w'] - want) > 0.5:
                F.append(f'bar {bar["id"]}: drawn {bar["w"]:.1f}, scale {want}')
        lay = ['element\tfont_px_on_1500\tpx_at_560\tlines\tx\ty\tw\th\ttext']
        for t in m['texts']:
            lay.append(f'{t["el"]}\t{t["fs"]}\t{t["fs"] * 560 / PAGE:.2f}\t{len(t["lines"])}\t{t["x"]:.1f}\t{t["y"]:.1f}\t{t["w"]:.1f}\t{t["h"]:.1f}\t{t["text"]}')
        (out / 'layout.tsv').write_text('\n'.join(lay) + '\n')
        geo = ['bar\tsum_usd\tdrawn_width\tscale_width\tx\ty\th']
        for bar in m['bars']:
            geo.append(f'{bar["id"]}\t{bar["sum"]}\t{bar["w"]:.1f}\t{bar_width(bar["sum"])}\t{bar["x"]:.1f}\t{bar["y"]:.1f}\t{bar["h"]:.1f}')
        (out / 'geometry.tsv').write_text('\n'.join(geo) + '\n')
        if a.render:
            p.screenshot(path=str(out / 'figure.png'), full_page=False)
        b.close()
    share = (m['rows'][1] - m['rows'][0]) / PAGE
    mn = min(t['fs'] for t in m['texts']) * 560 / PAGE
    for f in F:
        print('FAULT', f)
    if F:
        print(f'build: FAIL ({len(F)} layout faults)')
        sys.exit(1)
    print(f'build: PASS ({len(m["texts"])} texts, {len(m["bars"])} bars, {len(m["nb"])} unbreakable spans; smallest {mn:.2f} px at 560; '
          f'marks {share:.3f} of the height{"; figure.png written" if a.render else ""})')


if __name__ == '__main__':
    main()
