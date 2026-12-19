#!/usr/bin/env python3
"""Cut the two Safeguards Team e-mails from the screenshots the parties posted (Steinberger, Apr. 10, 2026;
Belo's CEO Patricio Molina, Apr. 17, 2026) and lay a translucent highlight over the sentence
"As a result, we have revoked your access to Claude." The boxes were set by eye on the saved images (the words are
pixels, not text: no script can find them). Each crop keeps the whole paragraph, so the reason given stands beside
the revocation. Writes crops/<name>.png and crops/<name>.json (source sha256, box, highlight boxes).
  python3 -I build/crop_screens.py <steipete.jpg> <patomolina.png> <outdir>"""
import hashlib, json, os, sys
from PIL import Image, ImageDraw

SPECS = {
    'email_steinberger': dict(src_arg=1, post='https://x.com/steipete/status/2042615534567457102',
                              box=(36, 168, 668, 282),
                              marks=[(44, 244, 590, 280)]),
    'email_belo': dict(src_arg=2, post='https://x.com/patomolina/status/2045254152377323970',
                       box=(12, 128, 514, 270),
                       marks=[(262, 212, 502, 242), (16, 240, 212, 268)]),
}
SCALE = 3


def main():
    out = sys.argv[3]
    os.makedirs(out, exist_ok=True)
    for name, s in SPECS.items():
        src = sys.argv[s['src_arg']]
        raw = open(src, 'rb').read()
        im = Image.open(src).convert('RGB')
        x0, y0, x1, y1 = s['box']
        ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for (a, b, c, e) in s['marks']:
            d.rectangle([a, b, c, e], fill=(236, 176, 120, 90))
        im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
        cr = im.crop((x0, y0, x1, y1))
        cr = cr.resize((cr.width * SCALE, cr.height * SCALE), Image.LANCZOS)
        cr.save(os.path.join(out, name + '.png'), optimize=True)
        meta = dict(source_file=os.path.basename(src), source_sha256=hashlib.sha256(raw).hexdigest(), post=s['post'],
                    box_px=s['box'], highlight_px=s['marks'], scale=SCALE,
                    highlighted='As a result, we have revoked your access to Claude.',
                    method='boxes set by eye on the saved image; the e-mail is pixels, not text')
        with open(os.path.join(out, name + '.json'), 'w', encoding='utf-8') as f:
            json.dump(meta, f, indent=1, ensure_ascii=False)
            f.write('\n')
        print(name, cr.size)


if __name__ == '__main__':
    main()
