#!/usr/bin/env python3
"""make_memo_crops.py: the crops of the sponsor's memo (New York State Assembly page of A6453-B).
  python3 -I -B tools/make_memo_crops.py [--shared <folder of the co-supervisor's shared crops>]
1. With --shared: copies the co-supervisor's shared crops of this page (crops/*.png, CROPS.json, SHA256SUMS.txt) into
   crops/memo_shared/ unchanged, after checking every sha256 against their SHA256SUMS.txt. Card 2 shows crops 1 (head),
   2 (the Anthropic paragraph) and 7 (footnotes 8 and 9) AS PRINTED: the page's own fixed lines, never re-broken.
2. crops/memo_marked/: shared crop 2 (the UNMARKED file) with its second sentence ("Given New York's legislative calendar" to
   "session.") under the card's one translucent shade (build/card.py mark_shared; the crop is not cut again).
3. crops/memo_rewrapped/: card 1's crop of the memo's first two sentences, RE-WRAPPED to read on a phone: the two sentences
   as the saved page prints them (re-found word for word in its text; control: a planted line is not found), their line breaks
   replaced by spaces, set in a scratch page in a <pre> in the browser's default fixed-width face (the face of the shared
   rendering, whose stylesheet was also blocked) with ONE style rule changed: pre {white-space: pre-wrap; width: 50ch}, so the
   browser wraps the lines at about 50 characters; printed by headless Chrome (network blocked), rendered by pdftoppm at 600
   dpi, cut once as one rectangle (build/card.py rect_crop); "by April 2026 at the latest" and "urgent action in our 2025
   session" under the shade. Writes CROPS.json beside each."""
import argparse, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'build'))
import card  # noqa: E402
PDF = os.path.join(H, 'pages', 'rendering', 'ny_assembly_a6453.pdf')
SRC = os.path.join(H, 'pages', 'new_york', 'assembly_A06453_summary_actions_memo.html')
ADDR = 'https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=A06453&term=2025&Summary=Y&Actions=Y&Memo=Y'
PARA = ('Another leading lab, Anthropic, warned that "the window for proactive risk prevention is closing fast" and that governments '
        'must put in place regulation of frontier models by April 2026 at the latest (8). Given New York\'s legislative calendar, that '
        'requires urgent action in our 2025 session. Anthropic also said that while they would prefer action at the federal level, they '
        'admitted that "the federal legislative process will not be fast enough to address risks on the timescale about which we\'re '
        'concerned" and "urgency may demand it is instead developed by individual states (9)."')
SECOND = "Given New York's legislative calendar, that requires urgent action in our 2025 session."
STYLE = 'pre {white-space: pre-wrap; width: 50ch}'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def memo_text():
    raw = open(SRC, encoding='utf-8', errors='replace').read()
    i = raw.find("id='jump_to_Memo'")
    assert i > 0
    t = re.sub(r'(?i)<br\s*/?>', ' ', re.sub(r'<STYLE>.*?</STYLE>', '', raw[i:], flags=re.S))
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', t)).replace('\xa0', ' ')).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shared')
    a = ap.parse_args()
    sh = os.path.join(H, 'crops', 'memo_shared')
    if a.shared:
        os.makedirs(sh, exist_ok=True)
        sums = {}
        for ln in open(os.path.join(a.shared, 'SHA256SUMS.txt')):
            h, f = ln.split()
            sums[os.path.basename(f)] = h
        for f in sorted(os.listdir(a.shared)):
            src = os.path.join(a.shared, f)
            if f.endswith('.png') and sums.get(f) != sha(src):
                raise SystemExit(f'shared crop {f}: sha256 differs from its SHA256SUMS.txt')
            shutil.copyfile(src, os.path.join(sh, f))
    for f, h in ((l.split()[1], l.split()[0]) for l in open(os.path.join(sh, 'SHA256SUMS.txt'))):
        if sha(os.path.join(sh, os.path.basename(f))) != h:
            raise SystemExit('memo_shared: ' + f + ' differs from SHA256SUMS.txt')
    memo = memo_text()
    if 'planted quokka line' in memo or PARA not in memo:
        raise SystemExit('control failed, or the paragraph is not word for word in the saved page')
    words = card.words_of(PDF)
    memo_page = card.find(words, 'MEMORANDUM IN SUPPORT OF LEGISLATION')[0]  # the memo's own pages, not the summary above it
    hit = card.find(words, PARA, memo_page)
    # 2. the shared paragraph crop, its second sentence marked
    mk = os.path.join(H, 'crops', 'memo_marked')
    os.makedirs(mk, exist_ok=True)
    im = Image.open(os.path.join(sh, '2_anthropic_paragraph.png')).convert('RGB')
    f2 = '2_anthropic_paragraph__second_sentence_marked.png'
    card.mark_shared(im, words, hit[3], [SECOND]).save(os.path.join(mk, f2))
    with open(os.path.join(mk, 'CROPS.json'), 'w', encoding='utf-8') as fh:
        json.dump({'from': 'crops/memo_shared/2_anthropic_paragraph.png (the unmarked shared crop, sha256 ' + sha(os.path.join(sh, '2_anthropic_paragraph.png')) + ')',
                   'address': ADDR, 'saved_page_sha256': sha(SRC), 'words_marked': [SECOND],
                   'how_marked': 'a translucent band multiplied over the pixels of the printed rows that hold the sentence (rows of the crop; '
                                 'left and right from the rendering\'s word boxes); the crop is not cut again and no line moves',
                   'crops': [{'name': 'memo paragraph, second sentence marked', 'lines': [{'file': f2, 'sha256': sha(os.path.join(mk, f2))}]}]},
                  fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    # 3. the first two sentences re-wrapped for card 1
    raw = open(SRC, encoding='utf-8', errors='replace').read()
    a0 = raw.index('Another leading lab, Anthropic')
    a1 = raw.index('session.', a0) + len('session.')
    two = html.unescape(raw[a0:a1]).replace('\n', ' ')
    if re.sub(r'\s+', ' ', two) != PARA[:PARA.index('session.') + len('session.')]:
        raise SystemExit('the two sentences differ from the paragraph')
    tmp = tempfile.mkdtemp(dir=os.environ.get('CARD_TMP'))
    page = os.path.join(tmp, 'two.html')
    with open(page, 'w', encoding='utf-8') as fh:
        fh.write('<!doctype html><html><head><meta charset="utf-8"><style>' + STYLE + '</style></head><body><pre>' + html.escape(two)
                 + '</pre></body></html>')
    out_pdf = os.path.join(tmp, 'two.pdf')
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, XDG_CACHE_HOME=tmp)
    subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run',
                    '--disable-crash-reporter', '--disable-breakpad', '--user-data-dir=' + os.path.join(tmp, 'p'),
                    '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost', '--no-pdf-header-footer', '--print-to-pdf=' + out_pdf,
                    'file://' + page], check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    tw = card.words_of(out_pdf)
    th = card.find(tw, two)
    if th is None or th[0] != 0:
        raise SystemExit('re-wrapped rendering: the two sentences are not on its first page')
    lines = {}
    for w in th[3]:
        lines.setdefault(w[5], []).append(w[4])
    widths = [len(' '.join(v)) for v in lines.values()]
    rw = os.path.join(H, 'crops', 'memo_rewrapped')
    os.makedirs(rw, exist_ok=True)
    f1 = 'c1_memo_two_sentences.png'
    im1, rect = card.rect_crop(out_pdf, 0, th[3], ['by April 2026 at the latest', 'urgent action in our 2025 session'], 600, tw)
    im1.save(os.path.join(rw, f1))
    with open(os.path.join(rw, 'CROPS.json'), 'w', encoding='utf-8') as fh:
        json.dump({'saved_page': 'pages/new_york/assembly_A06453_summary_actions_memo.html', 'saved_page_sha256': sha(SRC), 'address': ADDR,
                   'text': two, 'style_rule_changed': STYLE,
                   'how_rendered': 'the two sentences as the saved page prints them, line breaks replaced by spaces, in a scratch page in a <pre> '
                                   '(the browser\'s default fixed-width face, as in the shared rendering) with the one style rule above; headless '
                                   'Chrome print (network blocked); pdftoppm at 600 dpi; one rectangle cut once (build/card.py rect_crop). '
                                   'LINES RE-WRAPPED: the page prints these words in fixed lines of about 72 characters (card 2)',
                   'characters_per_line': widths, 'rectangle_pt': rect,
                   'words_marked': ['by April 2026 at the latest', 'urgent action in our 2025 session'],
                   'crops': [{'name': 'memo, first two sentences, re-wrapped', 'lines': [{'file': f1, 'sha256': sha(os.path.join(rw, f1))}]}]},
                  fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print('memo crops: shared', len([f for f in os.listdir(sh) if f.endswith('.png')]), '; marked 1; re-wrapped 1, characters per line', widths)


if __name__ == '__main__':
    main()
