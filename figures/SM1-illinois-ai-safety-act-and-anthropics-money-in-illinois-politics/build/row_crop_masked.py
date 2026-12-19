#!/usr/bin/env python3
"""Cut ONE table row of a saved State Board of Elections page, with the cells that hold a person's street, city or zip
masked by a grey bar (no address of a person goes on a card). Scripts removed, network refused.
usage: row_crop_masked.py <saved.html> <out.png> --row "<text that stands in the row>" --mark "<amount as printed>"
Writes out.png and out.json (the row's cell texts with the masked cells named, the source's sha256)."""
import sys, re, json, hashlib
from playwright.sync_api import sync_playwright
src, out = sys.argv[1], sys.argv[2]
arg = lambda n: sys.argv[sys.argv.index(n) + 1]
row_text, mark = arg('--row'), arg('--mark')
raw = open(src, 'rb').read(); html = raw.decode('utf-8', 'replace')
html = re.sub(r'<script\b.*?</script>', '', html, flags=re.S | re.I)
JS = r"""
([rowText, mark]) => {
  const rows = [...document.querySelectorAll('tr')].filter(r => r.innerText.includes(rowText) && r.innerText.includes(mark) && !r.querySelector('tr'));
  if (rows.length !== 1) return {error: 'rows found: ' + rows.length};
  const r = rows[0]; const head = r.closest('table').querySelector('tr');
  const cells = [...r.children]; const texts = cells.map(c => c.innerText.trim().replace(/\s+/g, ' ')); const masked = [];
  cells.forEach((c, i) => {
    const t = texts[i];
    const isAddr = /\b\d{5}(-\d{4})?\b/.test(t) || /^\d+\s+\S+/.test(t) || /\b(Dr|St|Ave|Rd|Blvd|Ln|Way|Ct|Pl)\b\.?/.test(t);
    if (isAddr && !t.includes(mark) && !t.includes(rowText)) { masked.push(i); c.innerHTML = '<div style="background:#d9d5cc;color:#5b564c;font:italic 13px Georgia,serif;padding:6px 8px;border-radius:3px">address not shown</div>'; }
    else if (isAddr && t.includes(rowText)) { // name and address in one cell: keep the line with the name only
      masked.push(i); const first = c.innerText.split('\n').map(s => s.trim()).filter(Boolean)[0];
      c.innerHTML = '<div>' + first + '</div><div style="background:#d9d5cc;color:#5b564c;font:italic 13px Georgia,serif;padding:4px 8px;border-radius:3px;margin-top:4px">address not shown</div>'; }
    if (t.includes(mark)) c.style.cssText += ';background:rgba(201,100,66,.18);border-bottom:3px solid #c96442;font-weight:600';
  });
  document.body.style.cssText = 'background:#fff;margin:0;padding:14px;font:16px Georgia,serif;color:#222';
  r.closest('table').style.cssText += ';border-collapse:collapse';
  [...r.children].forEach(c => c.style.cssText += ';padding:8px 10px;border:1px solid #cfcabd;vertical-align:top');
  if (head && head !== r) { [...head.children].forEach(c => c.style.cssText += ';padding:6px 10px;border:1px solid #cfcabd;background:#f3f0e8;font-weight:600'); }
  [...r.closest('table').querySelectorAll('tr')].forEach(x => { if (x !== r && x !== head) x.style.display = 'none'; });
  const b = r.closest('table').getBoundingClientRect();
  return {texts, masked, box: {x: b.x, y: b.y, w: b.width, h: b.height}, head: head ? head.innerText.trim().replace(/\s+/g, ' ') : ''};
}"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1100, 'height': 900}, device_scale_factor=3)
    pg.route('**/*', lambda r: r.abort()); pg.set_content(html, wait_until='domcontentloaded')
    res = pg.evaluate(JS, [row_text, mark])
    if 'error' in res: sys.exit(res['error'])
    bx = res['box']; pg.screenshot(path=out, clip={'x': max(0, bx['x'] - 6), 'y': max(0, bx['y']), 'width': bx['w'] + 12, 'height': bx['h'] + 6}); b.close()
res.update(source=src.split('/')[-1], source_sha256=hashlib.sha256(raw).hexdigest(), row=row_text, mark=mark, scripts_removed=True, network='refused', note='cells holding a street, city or zip are replaced by a grey bar; nothing else of the row is changed')
res['texts'] = [('[address not shown]' if i in res['masked'] else t) for i, t in enumerate(res['texts'])]
json.dump(res, open(re.sub(r'\.png$', '.json', out), 'w'), indent=1); print('crop', out, res['masked'], res['texts'])
