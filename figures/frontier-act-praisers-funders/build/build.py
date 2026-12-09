"""Draws the map of who funds the groups that praised the FRONTIER Act, from <rec>/record.json and <rec>/elements.tsv (made by
build/make_record.py). Writes figure.html (the page the picture is rendered from; the fonts are written into it). With --measure it opens
that page in Chrome through Playwright for Python and tests the layout without writing a picture; with --render it makes the same tests,
then writes figure.png (3000 by 3000 pixels: a 1500 by 1500 page at scale 2). Both write layout.tsv (one line per text) and geometry.tsv
(every drawn line: its id, its sum, its width, its two end points and the boxes it joins, read back from the page).
Layout tests: every text at least 8.5 px when the picture is shown 560 wide; no text wider than its box; no two texts' boxes overlapping;
nothing outside the page's margin; the title at most 3 lines, the sub-head at most 3, the foot at most 4; no break inside a dollar amount,
a date or a count such as "4 of the 9" (each is one unbreakable span; a span that breaks is a fault); no drawn line passing over a text.
Usage: python3 -I -B build/build.py --rec <folder> --out <folder> [--measure | --render] [--chrome <path>] [--style-off <name>]
--style-off takes one named style rule out (a control: the tests must then fail). Refuses a file that exists; removes nothing.
Exit codes: 0 done; 1 a test failed; 3 no browser."""
import argparse
import json
import os
import re
import struct
import sys
from base64 import b64encode
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = 1500
MARGIN = 22
MIN_AT_560 = 8.5
PAPER, INK, MUTED, RULE, DARK = '#f6f3ec', '#1c1d1b', '#4f524a', '#d4cfc2', '#1b1c1b'
COLOR = {'cg': '#e0601c', 'tl': '#1f6fd1', 'sff': '#79a6e6', 'fli': '#8f8b80'}
TINT = {'cg': '#f7e2d6', 'tl': '#dde7f6', 'fli': '#ece9e1'}
TIE = '#6b6a63'
# the quotation tiles in the release's order, then the critic; widths in page pixels (the widest word of each tile fits)
TILES = [('lawai', 140, ['q1']), ('fathom', 122, ['q2']), ('abf', 122, ['q3']), ('secureai', 122, ['q4']), ('averi', 161, ['q5', 'q6']),
         ('encode', 136, ['q7']), ('carnegie', 146, ['q8']), ('fai', 140, ['q9']), ('canary', 145, ['q10'])]
ARI_W = 160
GAP = 6
LINE_ORDER = ('cg', 'tl', 'sff', 'fli')
# the money lines' width: by dollars (an area-like scale), the same function check.py holds
W_MIN, W_SPAN, W_TOP = 3.0, 15.0, 12312054


def width_of(usd):
    return round(W_MIN + W_SPAN * (usd / W_TOP) ** 0.5, 1)


# style rules that mend faults the crops found; --style-off takes one out (the ladder's controls)
STYLE = {
    'text_line_height': '.t{line-height:1.3} .t.title{line-height:1.12} .t.fname{line-height:1.15}',
    'nobreak': '.nb{white-space:nowrap}',
    'title_foot': '.title{padding-bottom:8px}',
    'tie_dots': '.ties{--tie-dots:1}',
}


def tsv(p):
    lines = Path(p).read_text(encoding='utf-8').rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:] if ln.strip()]


def fonts():
    out = []
    for w, n in ((400, 'Inter-Regular.otf'), (700, 'Inter-Bold.otf'), (800, 'Inter-ExtraBold.otf')):
        b = b64encode((HERE / 'fonts' / n).read_bytes()).decode()
        out.append(f'@font-face{{font-family:"Map Inter";font-weight:{w};src:url(data:font/otf;base64,{b}) format("opentype");font-display:block}}')
    return '\n'.join(out)


NOBREAK = re.compile(r'\$[0-9][0-9,.]*(?: million|M)?|(?:Jan|Feb|Mar|Apr|May|June|July|Aug|Sept|Oct|Nov|Dec)\.? [0-9]{1,2}, [0-9]{4}'
                     r'|[0-9]+ of (?:the )?[0-9]+|[0-9]{4}-[0-9]{4}|[0-9]+ grants|github\.com/[^\s,]+|figures/[a-z-]+')


def txt(s):
    """Escapes a string and wraps every dollar amount, date, count and address in one unbreakable span."""
    out, i = [], 0
    for m in NOBREAK.finditer(s):
        out.append(escape(s[i:m.start()]))
        out.append(f'<span class="nb">{escape(m.group(0))}</span>')
        i = m.end()
    out.append(escape(s[i:]))
    return ''.join(out)


def page(E, rec, style_off):
    def t(k, cls, tag='div', extra=''):
        return f'<{tag} class="t {cls}" data-el="{k}"{extra}>{txt(E[k])}</{tag}>'
    L = rec['lines']

    def verb(fam):
        return f'<div class="row"><i class="sw" style="background:{COLOR[fam]}"></i>{t("v." + fam, "rl")}</div>'
    lined = {L[k]['group'] for k in L}
    tiles = []
    for g, w, qs in TILES:
        tags = ''.join(f'<div class="t tag" data-el="tag.{k}" data-tag="{k}" style="border-left-color:{COLOR[L[k]["funder"]]}">{txt(E["tag." + k])}</div>'
                       for k in sorted((k for k in L if L[k]['group'] == g), key=lambda k: LINE_ORDER.index(L[k]['funder'])))
        if g not in lined:
            tags = f'<div class="t none" data-el="none.{g}">{txt(E["none"])}</div>'
        body = []
        for q in qs:
            if f'{q}.org' in E:
                body.append(t(f'{q}.org', 'org'))
            if f'{q}.who' in E:
                body.append(t(f'{q}.who', 'who'))
            body.append(f'<div class="t qw" data-el="{q}.words">"{txt(E[q + ".words"])}"</div>')
        tiles.append(f'<div class="tile" data-tile="{g}" style="width:{w}px"><div class="tags">{tags}</div>{"".join(body)}</div>')
    k = 'cg.ari'
    ari = (f'<div class="tile ari" data-tile="ari" style="width:{ARI_W}px"><div class="tags"><div class="t tag" data-el="tag.{k}" data-tag="{k}" '
           f'style="border-left-color:{COLOR["cg"]}">{txt(E["tag." + k])}</div></div>{t("ari.label", "lab")}{t("ari.org", "org")}'
           f'<div class="t qw" data-el="ari.words">"{txt(E["ari.words"])}"</div>{t("ari.date", "who")}</div>')
    style = '\n'.join(v for n, v in STYLE.items() if n != style_off)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
{fonts()}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{PAGE}px;height:{PAGE}px;background:{PAPER};color:{INK};font-family:"Map Inter";overflow:hidden}}
.wrap{{position:relative;width:{PAGE}px;height:{PAGE}px;padding:{MARGIN}px 24px {MARGIN}px;display:flex;flex-direction:column}}
svg{{position:absolute;left:0;top:0;width:{PAGE}px;height:{PAGE}px;z-index:0;pointer-events:none}}
.wrap>*:not(svg){{position:relative;z-index:1}}
.kicker{{font-size:23px;font-weight:700;color:{MUTED};letter-spacing:.3px}}
.title{{font-size:42px;font-weight:800;line-height:1.12;letter-spacing:-.8px;margin-top:6px}}
.subhead{{font-size:25px;font-weight:700;margin-top:2px}}
.sa{{background:{DARK};color:#f7f4ee;font-size:23px;font-weight:700;padding:7px 14px;margin-top:14px;width:1048px}}
.funders{{display:flex;gap:16px;margin-top:6px;align-items:stretch}}
.box{{padding:10px 14px 12px;border-top:8px solid}}
.fname{{font-weight:800;line-height:1.15}}
.fsub{{font-size:23px;color:{MUTED};font-weight:700}}
.row{{display:flex;align-items:baseline;gap:8px;margin-top:5px}}
.sw{{display:inline-block;width:16px;height:16px;flex:0 0 16px;transform:translateY(2px)}}
.cgn{{font-size:46px}} .tln{{font-size:36px}} .flin{{font-size:28px}}
.rl{{font-size:23px;font-weight:400;flex:1 1 auto;min-width:0}}
.lines{{flex:1 1 auto;min-height:110px}}
.tilerow{{display:flex;gap:{GAP}px;align-items:stretch}}
.tile{{background:#ece8de;padding:0 5px 8px;flex:0 0 auto;display:flex;flex-direction:column}}
.ari{{margin-left:auto;background:#e6e3dc}}
.tags{{min-height:6px}}
.tag{{font-size:23px;font-weight:800;letter-spacing:-.3px;border-left:7px solid;padding-left:5px;margin-top:6px;background:{PAPER}}}
.none{{font-size:23px;font-weight:700;color:{MUTED};border:2px dashed #8f8b80;padding:2px 5px;margin-top:6px}}
.org{{font-size:23px;font-weight:800;margin-top:8px}}
.who{{font-size:23px;color:{MUTED};margin-top:2px}}
.qw{{font-size:23px;font-weight:700;letter-spacing:-.4px;margin-top:4px}}
.lab{{font-size:23px;font-weight:800;color:{MUTED};margin-top:8px}}
.ties{{position:relative;height:100px;flex:0 0 auto}}
.tl1,.tl2{{position:absolute;font-size:23px;color:{MUTED};font-weight:700;white-space:nowrap}}
.foot{{border-top:2px solid {RULE};padding-top:8px}}
.foot .t{{font-size:23px;color:{MUTED}}}
.foot .f1{{color:{INK}}}
{style}
</style></head><body><div class="wrap" data-col="page">
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PAGE} {PAGE}"></svg>
{t('kicker', 'kicker')}
{t('title', 'title')}
{t('subhead', 'subhead')}
{t('seriesa', 'sa')}
<div class="funders">
<div class="box" data-box="cg" style="width:600px;background:{TINT['cg']};border-color:{COLOR['cg']}">{t('f.cg.name', 'fname cgn')}{t('f.cg.sub', 'fsub')}{verb('cg')}</div>
<div class="box" data-box="tl" style="width:500px;background:{TINT['tl']};border-color:{COLOR['tl']}">{t('f.tl.name', 'fname tln')}{verb('tl')}{verb('sff')}{t('f.tl.sub', 'fsub')}</div>
<div class="box" data-box="fli" style="width:320px;background:{TINT['fli']};border-color:{COLOR['fli']}">{t('f.fli.name', 'fname flin')}{verb('fli')}</div>
</div>
<div class="lines"></div>
<div class="tilerow">{''.join(tiles)}{ari}</div>
<div class="ties" data-col="ties">{t('t.fathom_averi', 'tl1')}{t('p.leicht', 'tl2')}</div>
<div class="foot">{t('foot1', 'f1')}{t('foot2', 'f2')}</div>
</div>
<script>window.__map = {json.dumps({k: {'funder': v['funder'], 'group': v['group'], 'sum': v['sum'], 'width': width_of(v['sum'])} for k, v in L.items()})};</script>
</body></html>
"""


DRAW = """() => {
  const M = window.__map, NS = 'http://www.w3.org/2000/svg', svg = document.querySelector('svg');
  const R = e => e.getBoundingClientRect();
  const order = ['cg', 'tl', 'sff', 'fli'];
  const boxOf = f => document.querySelector('[data-box="' + (f === 'sff' ? 'tl' : f) + '"]');
  // the order of each funder box's lines along its foot: by where they end
  const tileX = k => R(document.querySelector('[data-tile="' + M[k].group + '"]')).left + order.indexOf(M[k].funder);
  const starts = {}, ends = {};
  for (const b of ['cg', 'tl', 'fli']) {
    const ks = Object.keys(M).filter(k => (M[k].funder === 'sff' ? 'tl' : M[k].funder) === b).sort((a, c) => tileX(a) - tileX(c));
    const r = R(boxOf(b));
    ks.forEach((k, i) => { starts[k] = [r.left + (i + 1) * r.width / (ks.length + 1), r.bottom]; });
  }
  for (const t of document.querySelectorAll('[data-tile]')) {
    const g = t.dataset.tile, r = R(t);
    const ks = Object.keys(M).filter(k => M[k].group === g).sort((a, c) => order.indexOf(M[a].funder) - order.indexOf(M[c].funder));
    let x = r.left + 6;
    for (const k of ks) { ends[k] = [x + M[k].width / 2, r.top]; x += M[k].width + 5; }
  }
  const keys = Object.keys(M).sort((a, c) => M[c].width - M[a].width);
  for (const k of keys) {
    const [x0, y0] = starts[k], [x1, y1] = ends[k], dy = (y1 - y0) * 0.55;
    const p = document.createElementNS(NS, 'path');
    p.setAttribute('d', `M ${x0.toFixed(2)} ${y0.toFixed(2)} C ${x0.toFixed(2)} ${(y0 + dy).toFixed(2)} ${x1.toFixed(2)} ${(y1 - dy).toFixed(2)} ${x1.toFixed(2)} ${y1.toFixed(2)}`);
    p.setAttribute('stroke', {cg: '#e0601c', tl: '#1f6fd1', sff: '#79a6e6', fli: '#8f8b80'}[M[k].funder]);
    p.setAttribute('stroke-width', M[k].width); p.setAttribute('fill', 'none'); p.dataset.line = k;
    svg.appendChild(p);
  }
  // the two ties under the tiles: a funder on a group's own list (thin, solid, gray) and a person's two roles (thin, dotted)
  const tb = R(document.querySelector('[data-tile="fathom"]')).bottom;
  const T = s => R(document.querySelector('[data-tile="' + s + '"]'));
  const l1 = document.querySelector('.tl1'), l2 = document.querySelector('.tl2');
  // each end stands at least TIE_INSET pixels inside its tile and carries a dot (the first render's crop: an end at a tile's edge read as the next tile's)
  const ties = [['fathom_averi', 'fathom', 'averi', T('fathom').left + 100, T('averi').left + 140, l1, '', 2.5],
                ['leicht', 'fathom', 'carnegie', T('fathom').left + 14, T('carnegie').left + T('carnegie').width / 2, l2, '2 7', 3]];
  ties.forEach(([id, ta, tbn, xa, xb, lab, dash, w], i) => {
    const y = tb + 12 + i * 46;
    lab.style.left = ((xa + xb) / 2 - R(lab).width / 2 - R(lab.parentElement).left) + 'px';
    lab.style.top = (y + 6 - R(lab.parentElement).top) + 'px';
    const p = document.createElementNS(NS, 'path');
    p.setAttribute('d', `M ${xa} ${tb} V ${y} H ${xb} V ${tb}`);
    p.setAttribute('stroke', '#6b6a63'); p.setAttribute('stroke-width', w); p.setAttribute('fill', 'none');
    if (dash) { p.setAttribute('stroke-dasharray', dash); p.setAttribute('stroke-linecap', 'round'); }
    p.dataset.tie = id; p.dataset.from = ta; p.dataset.to = tbn; svg.appendChild(p);
    if (window.__tieDots) for (const x of [xa, xb]) {
      const c = document.createElementNS(NS, 'circle');
      c.setAttribute('cx', x); c.setAttribute('cy', tb + 1); c.setAttribute('r', 6); c.setAttribute('fill', '#6b6a63'); svg.appendChild(c);
    }
  });
  return true;
}"""

MEASURE = """([PAGE, MARGIN]) => {
  const out = [], bad = [], geo = [];
  const R = e => e.getBoundingClientRect();
  const els = [...document.querySelectorAll('[data-el]')];
  for (const e of els) {
    const r = R(e), cs = getComputedStyle(e), fs = parseFloat(cs.fontSize);
    const lh = parseFloat(cs.lineHeight) || fs * 1.2;
    const lines = Math.round(r.height / lh);
    out.push([e.dataset.el, fs, Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height), lines, e.scrollWidth, e.clientWidth]);
    if (e.scrollWidth > e.clientWidth + 1) bad.push('wider than its box: ' + e.dataset.el);
    const par = e.parentElement.closest('.tile,.box,.foot,.ties');
    if (par && !e.classList.contains('tl1') && !e.classList.contains('tl2')) { const p = R(par); if (r.right > p.right + 1 || r.left < p.left - 1 || r.bottom > p.bottom + 1) bad.push('outside its box: ' + e.dataset.el); }
    if (r.left < 24 - 1 || r.right > PAGE - 24 + 1 || r.top < MARGIN - 1 || r.bottom > PAGE - MARGIN + 1) bad.push('in the margin or off the page: ' + e.dataset.el);
    for (const s of e.querySelectorAll('.nb')) if (s.getClientRects().length > 1) bad.push('a break inside "' + s.textContent + '" in ' + e.dataset.el);
  }
  const lim = {title: 3, subhead: 3};
  for (const [k, n] of Object.entries(lim)) { const row = out.find(r => r[0] === k); if (row[6] > n) bad.push(k + ' has ' + row[6] + ' lines, more than ' + n); }
  const footLines = out.filter(r => r[0].startsWith('foot')).reduce((a, r) => a + r[6], 0);
  if (footLines > 4) bad.push('the foot has ' + footLines + ' lines, more than 4');
  for (let a = 0; a < els.length; a++) for (let b = a + 1; b < els.length; b++) {
    if (els[a].contains(els[b]) || els[b].contains(els[a])) continue;
    const x = R(els[a]), y = R(els[b]);
    if (x.left < y.right - 1 && y.left < x.right - 1 && x.top < y.bottom - 1 && y.top < x.bottom - 1) bad.push('overlap: ' + els[a].dataset.el + ' and ' + els[b].dataset.el);
  }
  const wrap = document.querySelector('.wrap');
  if (wrap.scrollHeight > PAGE + 1) bad.push('the page overflows: ' + wrap.scrollHeight);
  // every drawn line, read back from the page; and no line may pass over a text
  for (const p of document.querySelectorAll('path')) {
    const n = p.getTotalLength(), a = p.getPointAtLength(0), b = p.getPointAtLength(n), w = parseFloat(p.getAttribute('stroke-width'));
    const id = p.dataset.line || ('tie.' + p.dataset.tie);
    let hit = '';
    for (let s = 0; s <= n && !hit; s += 2) {
      const q = p.getPointAtLength(s);
      for (const e of els) { const r = R(e); if (q.x > r.left - w / 2 && q.x < r.right + w / 2 && q.y > r.top + 1 && q.y < r.bottom - 1) { hit = e.dataset.el; break; } }
    }
    if (hit) bad.push('the line ' + id + ' passes over the text ' + hit);
    const near = (pt, el) => { const r = R(el); return [Math.round(r.left * 100) / 100, Math.round(r.top * 100) / 100, Math.round(r.right * 100) / 100, Math.round(r.bottom * 100) / 100]; };
    if (p.dataset.tie) {
      const ta = R(document.querySelector('[data-tile="' + p.dataset.from + '"]')), tz = R(document.querySelector('[data-tile="' + p.dataset.to + '"]'));
      const dots = [...document.querySelectorAll('circle')].filter(c => [a, b].some(q => Math.abs(+c.getAttribute('cx') - q.x) < 0.5 && Math.abs(+c.getAttribute('cy') - q.y) < 2)).length;
      if (Math.min(a.x - ta.left, ta.right - a.x, b.x - tz.left, tz.right - b.x) < 12) bad.push('the tie ' + p.dataset.tie + ' ends within 12 px of the edge of its tile');
      if (dots !== 2) bad.push('the tie ' + p.dataset.tie + ' has ' + dots + ' end dots, not 2');
      geo.push(['tie.' + p.dataset.tie, '', w, p.getAttribute('stroke-dasharray') || 'solid', p.getAttribute('stroke'), a.x.toFixed(2), a.y.toFixed(2), b.x.toFixed(2), b.y.toFixed(2),
                p.dataset.from, [ta.left, ta.top, ta.right, ta.bottom].map(v => v.toFixed(2)).join(','), p.dataset.to, [tz.left, tz.top, tz.right, tz.bottom].map(v => v.toFixed(2)).join(',')]);
      continue;
    }
    const box = p.dataset.line ? document.querySelector('[data-box="' + (window.__map[p.dataset.line].funder === 'sff' ? 'tl' : window.__map[p.dataset.line].funder) + '"]') : null;
    const tile = p.dataset.line ? document.querySelector('[data-tile="' + window.__map[p.dataset.line].group + '"]') : null;
    geo.push([id, p.dataset.line ? window.__map[p.dataset.line].sum : '', w, p.getAttribute('stroke-dasharray') || 'solid', p.getAttribute('stroke'),
              a.x.toFixed(2), a.y.toFixed(2), b.x.toFixed(2), b.y.toFixed(2),
              box ? box.dataset.box : '', box ? near(a, box).join(',') : '', tile ? tile.dataset.tile : '', tile ? near(b, tile).join(',') : '']);
  }
  return [out, bad, geo];
}"""


def png_size(data):
    return struct.unpack('>II', data[16:24])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rec', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--measure', action='store_true')
    ap.add_argument('--render', action='store_true')
    ap.add_argument('--chrome', default='/usr/bin/google-chrome')
    ap.add_argument('--style-off')
    a = ap.parse_args()
    if a.style_off and a.style_off not in STYLE:
        sys.exit(f'build: no style rule named {a.style_off}')
    rec = json.loads((Path(a.rec) / 'record.json').read_text(encoding='utf-8'))
    E = {r['element']: r['text'] for r in tsv(Path(a.rec) / 'elements.tsv')}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    made = ['figure.html'] + (['layout.tsv', 'geometry.tsv'] if a.measure or a.render else []) + (['figure.png'] if a.render else [])
    for n in made:
        if (out / n).exists():
            sys.exit(f'refused: {n} exists in {out}')
    doc = page(E, rec, a.style_off)
    (out / 'figure.html').write_text(doc, encoding='utf-8')
    if not (a.measure or a.render):
        print('build: wrote figure.html')
        return
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('build: no browser (Playwright for Python is not installed)')
        sys.exit(3)
    home = out / 'browser_home'
    home.mkdir(exist_ok=True)
    env = dict(os.environ, HOME=str(home.resolve()), XDG_CONFIG_HOME=str((home / '.config').resolve()), XDG_CACHE_HOME=str((home / '.cache').resolve()))
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path=a.chrome, args=['--headless=new', '--disable-crash-reporter'], env=env)
        except Exception as x:
            print(f'build: no browser ({type(x).__name__})')
            sys.exit(3)
        pg = b.new_page(viewport={'width': PAGE, 'height': PAGE}, device_scale_factor=2, offline=True)
        pg.set_content(doc)
        ok = pg.evaluate("""async () => { const ws=[400,700,800];
          await Promise.all(ws.map(w=>document.fonts.load(w+' 24px "Map Inter"'))); await document.fonts.ready;
          return ws.every(w=>document.fonts.check(w+' 24px "Map Inter"')); }""")
        if not ok:
            print('build: the fonts of build/fonts/ were not applied')
            sys.exit(1)
        pg.evaluate("() => { window.__tieDots = getComputedStyle(document.querySelector('.ties')).getPropertyValue('--tie-dots').trim() === '1'; }")
        pg.evaluate(DRAW)
        rows, bad, geo = pg.evaluate(MEASURE, [PAGE, MARGIN])
        for r in rows:
            if r[1] * 560 / PAGE < MIN_AT_560 - 1e-9:
                bad.append(f'too small at 560 pixels: {r[0]} {r[1] * 560 / PAGE:.2f} px')
        version = b.version
        png = pg.screenshot(animations='disabled') if a.render and not bad else None
        drawn = pg.content() if a.render and not bad else None
        b.close()
    with open(out / 'layout.tsv', 'x', encoding='utf-8') as f:
        f.write('element\tfont_px_on_1500\tfont_px_at_560\tleft\ttop\twidth\theight\tlines\tscroll_width\tclient_width\n')
        for r in rows:
            f.write('\t'.join(str(x) for x in [r[0], r[1], f'{r[1] * 560 / PAGE:.2f}'] + r[2:]) + '\n')
    with open(out / 'geometry.tsv', 'x', encoding='utf-8') as f:
        f.write('line\tsum_usd\twidth\tdash\tcolour\tx0\ty0\tx1\ty1\tfrom_box\tfrom_box_ltrb\tto_tile\tto_tile_ltrb\n')
        for g in geo:
            f.write('\t'.join(str(x) for x in g) + '\n')
    small = min(r[1] * 560 / PAGE for r in rows)
    line = f'build: browser {version}; {len(rows)} texts, smallest at 560 px {small:.2f} px; {len(geo)} lines read back; {len(bad)} faults'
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
