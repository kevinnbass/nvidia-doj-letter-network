#!/usr/bin/env python3
"""Cut the marked crops of the original pages for cards SG2 and SG3.

  python crops.py pdf  <pdf> <out.png> --mark "<words>" [--context "<words>"] [--dpi 300]
      Finds the marked words in the PDF's own text layer (pdftotext -bbox; no OCR), renders that page with
      pdftoppm, draws a translucent highlight and an underline under each marked word, and cuts the whole lines of
      the context sentence (or of the marked words) with a margin. Writes <out.png> and <out.json>.
  python crops.py html <html> <out.png> --mark "<words>" [--context "<words>"] [--viewport 700] [--css serif]
      Renders the saved page with every script removed and every network request refused (needs Playwright),
      marks the words, cuts the paragraph lines around them. --css serif sets the page's text in the card's serif
      (used for a saved page whose own stylesheets are not saved); without it the page's own inline styles are used.
Refuses if the marked words are not found exactly once; --nth N (html only) takes the Nth occurrence of both instead
(added by the supervisor, Dec. 19: a filing page prints one bill under three issue codes)."""
import json, os, re, subprocess, sys, tempfile, hashlib
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')


def norm(s):
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    s = s.replace('\u00a0', ' ').replace('\u200b', '')
    return re.sub(r'\s+', ' ', s).strip()


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def pdf_words(pdf):
    x = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True, check=True).stdout
    pages = []
    for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', x, re.S):
        ws = []
        for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', pm.group(3)):
            t = m.group(5).replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&#39;', "'")
            ws.append((float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), t))
        pages.append((float(pm.group(1)), float(pm.group(2)), ws))
    return pages


def find_seq(ws, target):
    """Join the words (a word ending in '-' at a line end is joined to the next without the hyphen), find target;
    return the word indexes covered."""
    def margin_no(i):
        w = ws[i]
        if not re.fullmatch(r'\d{1,2}', w[4]):
            return False
        same = [v for v in ws if abs(v[1] - w[1]) < 2.5 and v is not w]
        return bool(same) and all(v[0] > w[2] for v in same)
    keep = [i for i in range(len(ws)) if not margin_no(i)]
    joined, owner = '', []
    for j, i in enumerate(keep):
        w = ws[i]
        t = norm(w[4])
        nxt = ws[keep[j + 1]] if j + 1 < len(keep) else None
        hy = t.endswith('-') and nxt is not None and nxt[1] > w[1] + 3   # next word on a lower line
        piece = t[:-1] if hy else t + ' '
        joined += piece
        owner += [i] * len(piece)
    tg = norm(target)
    hits = [m.start() for m in re.finditer(re.escape(tg), joined)]
    if len(hits) != 1:
        return None, len(hits)
    a = hits[0]
    return sorted(set(owner[a:a + len(tg)])), 1


def do_pdf():
    pdf, out = sys.argv[2], sys.argv[3]
    mark, ctx = arg('--mark'), arg('--context') or arg('--mark')
    dpi = int(arg('--dpi', '300'))
    pages = pdf_words(pdf)
    found = []
    for pi, (pw, ph, ws) in enumerate(pages):
        mi, n = find_seq(ws, mark)
        if mi:
            ci, _ = find_seq(ws, ctx)
            found.append((pi, mi, ci))
    if len(found) != 1 or not found[0][2]:
        raise SystemExit(f'REFUSED: marked words found on {len(found)} pages (context found: {bool(found and found[0][2])})')
    pi, mi, ci = found[0]
    pw, ph, ws = pages[pi]
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(pi + 1), '-l', str(pi + 1), '-png', pdf, os.path.join(td, 'p')], check=True)
        png = [f for f in os.listdir(td) if f.endswith('.png')][0]
        im = Image.open(os.path.join(td, png)).convert('RGB')
    k = dpi / 72.0
    # the lines of the context: every word whose vertical middle lies within a context word's line
    lines = sorted({round(ws[i][1], 0) for i in ci})
    above = int(arg('--lines-above', '0'))
    if above:
        allys = sorted({round(w[1], 0) for w in ws})
        allys = [y for k_, y in enumerate(allys) if k_ == 0 or y - allys[k_ - 1] > 2]
        first = min(range(len(allys)), key=lambda k_: abs(allys[k_] - lines[0]))
        lines = allys[max(0, first - above):first] + lines
    in_lines = [i for i, w in enumerate(ws) if any(abs(w[1] - y) < 2 for y in lines)]
    x0 = min(ws[i][0] for i in in_lines); x1 = max(ws[i][2] for i in in_lines)
    y0 = min(ws[i][1] for i in in_lines); y1 = max(ws[i][3] for i in in_lines)
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    bylines = {}
    for i in mi:
        bylines.setdefault(round(ws[i][1]), []).append(ws[i])
    for y, row in bylines.items():
        a, b = min(w[0] for w in row) * k, max(w[2] for w in row) * k
        t, bt = min(w[1] for w in row) * k, max(w[3] for w in row) * k
        d.rectangle([a - 2, t - 2, b + 2, bt + 2], fill=(201, 100, 66, 52))
        d.rectangle([a - 2, bt + 3, b + 2, bt + 3 + max(3, round(k * 0.9))], fill=(201, 100, 66, 255))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    pad = 9
    vp = 4
    box = [max(0, round((x0 - pad) * k)), max(0, round((y0 - vp) * k)), min(im.width, round((x1 + pad) * k)), min(im.height, round((y1 + vp) * k))]
    crop = im.crop(box)
    ImageDraw.Draw(crop).rectangle([0, 0, crop.width - 1, crop.height - 1], outline=(225, 220, 208), width=3)
    crop.save(out)
    marked = ' '.join(ws[i][4] for i in mi)
    json.dump(dict(source=os.path.basename(pdf), source_sha256=hashlib.sha256(open(pdf, 'rb').read()).hexdigest(),
                   page=pi + 1, dpi=dpi, mark=mark, context=ctx, marked_words_in_text_layer=marked,
                   box_px=box, crop_size=[crop.width, crop.height]),
              open(out[:-4] + '.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('crop', out, 'page', pi + 1, crop.size)


def do_html():
    from playwright.sync_api import sync_playwright
    src, out = sys.argv[2], sys.argv[3]
    mark, ctx = arg('--mark'), arg('--context') or arg('--mark')
    vw = int(arg('--viewport', '700'))
    serif = arg('--css') == 'serif'
    above = float(arg('--lines-above', '0')); below = float(arg('--lines-below', '0'))
    raw = open(src, encoding='utf-8').read()
    work = re.sub(r'(?is)<script\b[^>]*>.*?</script>', '', raw)
    work = re.sub(r'(?is)<script\b[^>]*/>', '', work)
    work = re.sub(r'(?is)<link\b[^>]*>', '', work)
    if serif:
        work = re.sub(r'(?is)<style\b[^>]*>.*?</style>', '', work)
        css = ("<style>@font-face{font-family:NR;src:url(https://fonts.invalid/newsreader.woff2) format('woff2');font-weight:200 800}"
               "body{font-family:NR,serif;font-size:19px;line-height:1.5;color:#141413;background:#fff;margin:0 28px;max-width:%dpx}"
               "img,svg,video,picture,nav,header,footer{display:none!important}</style>" % (vw - 56))
        work = work.replace('</head>', css + '</head>', 1) if '</head>' in work else css + work
    DOC = 'https://page.invalid/doc'
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        ctxp = b.new_context(viewport={'width': vw, 'height': 900}, device_scale_factor=3, java_script_enabled=True)
        pg = ctxp.new_page()

        def route(r):
            u = r.request.url
            if u == DOC:
                return r.fulfill(status=200, body=work, headers={'content-type': 'text/html; charset=utf-8'})
            if u.endswith('newsreader.woff2'):
                return r.fulfill(status=200, body=open(os.path.join(FONTS, 'newsreader.woff2'), 'rb').read(),
                                 headers={'content-type': 'font/woff2', 'access-control-allow-origin': '*'})
            return r.abort()
        pg.route('**/*', route)
        pg.goto(DOC, wait_until='load')
        pg.wait_for_timeout(500)
        res = pg.evaluate("""([mark, ctx, above, below, nth]) => {
          const N = s => s.replace(/[\\u2018\\u2019]/g, "'").replace(/[\\u201c\\u201d]/g,'"').replace(/[\\u00a0]/g,' ').replace(/\\u200b/g,'');
          // one flat string over all text nodes, whitespace runs collapsed, with a map back to nodes
          const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          let flat = '', map = [], prevSpace = true;
          while (w.nextNode()) { const n = w.currentNode; const t = N(n.textContent);
            for (let i = 0; i < t.length; i++) { const c = /\\s/.test(t[i]) ? ' ' : t[i];
              if (c === ' ' && prevSpace) continue; flat += c; map.push([n, i]); prevSpace = (c === ' '); } }
          const find = s => { const t = N(s).replace(/\\s+/g,' ').trim();
            if (nth > 0) { let a = -1; for (let k = 0; k < nth; k++) { a = flat.indexOf(t, a + 1); if (a < 0) return null; } return [a, a + t.length]; }
            const a = flat.indexOf(t);
            if (a < 0 || flat.indexOf(t, a + 1) >= 0) return null; return [a, a + t.length]; };
          const mk = find(mark), cx = find(ctx);
          if (!mk || !cx) return {ok:false, why:'mark or context not found exactly once', mk:!!mk, cx:!!cx};
          const rng = ([a, b]) => { const r = document.createRange(); r.setStart(map[a][0], map[a][1]); const e = map[b-1]; r.setEnd(e[0], e[1] + 1); return r; };
          const rm = rng(mk), rc = rng(cx);
          for (const q of rm.getClientRects()) { if (q.width < 1) continue;
            const d = document.createElement('div'); d.style.cssText = `position:absolute;left:${q.left+scrollX-1}px;top:${q.top+scrollY-1}px;width:${q.width+2}px;height:${q.height+2}px;background:rgba(201,100,66,0.20);z-index:9999`;
            const u = document.createElement('div'); u.style.cssText = `position:absolute;left:${q.left+scrollX-1}px;top:${q.top+scrollY+q.height+1}px;width:${q.width+2}px;height:2px;background:#c96442;z-index:9999`;
            document.body.appendChild(d); document.body.appendChild(u); }
          const cr = [...rc.getClientRects()].filter(q => q.width > 1);
          const lh = cr[0].height;
          const block = rc.startContainer.parentElement.closest('p,li,div') || rc.startContainer.parentElement;
          const bb = block.getBoundingClientRect();
          const top = Math.min(...cr.map(q => q.top)) - above * lh, bot = Math.max(...cr.map(q => q.bottom)) + below * lh;
          return {ok:true, marked: rm.toString().replace(/\\s+/g,' '), box:{x: bb.left + scrollX - 10, y: top + scrollY - 10, w: bb.width + 20, h: (bot - top) + 20}};
        }""", [mark, ctx, above, below, int(arg('--nth', 0))])
        if not res.get('ok'):
            raise SystemExit('REFUSED: ' + json.dumps(res))
        bx = res['box']
        pg.screenshot(path=out, clip={'x': bx['x'], 'y': bx['y'], 'width': bx['w'], 'height': bx['h']}, full_page=True)
        b.close()
    im = Image.open(out).convert('RGB')
    ImageDraw.Draw(im).rectangle([0, 0, im.width - 1, im.height - 1], outline=(225, 220, 208), width=3)
    im.save(out)
    json.dump(dict(source=os.path.basename(src), source_sha256=hashlib.sha256(open(src, 'rb').read()).hexdigest(),
                   viewport_css_px=vw, scale=3, serif_css=serif, mark=mark, context=ctx, marked=res['marked'], clip_css_px=bx,
                   crop_size=[im.width, im.height], scripts_removed=True, network='refused'),
              open(out[:-4] + '.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('crop', out, im.size)


if __name__ == '__main__':
    {'pdf': do_pdf, 'html': do_html}[sys.argv[1]]()
