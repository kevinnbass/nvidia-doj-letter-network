"""Overlap of New York units with California SB 53 units, by OVERLAP_RULE.md. Usage: python3 -I -B overlap.py OUTDIR"""
import re, sys, os, random, statistics, html, hashlib, csv

LANE = os.environ['OVERLAP_ROOT']  # pack edit: the record's folder path, given by build/count.py
HERE = LANE  # pack edit: the record's folder path, given by build/count.py
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

ABBR = {'S.', 'A.', 'Sec.', 'U.S.C.', 'U.S.', 'No.', 'Inc.', 'e.g.', 'i.e.'}
MARK = re.compile(r'^\s*(?:(?:Section|SECTION|SEC\.|Sec\.|§)\s*[\d.]*\d\.\s+|\((?:[a-zA-Z]{1,4}|\d{1,3})\)\s*|\d{1,3}\.\s+(?=\S))+')
SECNUM = re.compile(r'^\s*(?:Section|SECTION|SEC\.|§)\s*([\d.]+?)\.?\s')

def split_sentences(par):
    out, start = [], 0
    for m in re.finditer(r'\.\s+(?=[A-Z"“]|\d{1,3}\.\s|\((?:[a-zA-Z]{1,4}|\d{1,3})\)\s)', par):
        tok = par[:m.start() + 1].split()[-1] if par[:m.start() + 1].split() else ''
        if tok in ABBR or re.fullmatch(r'[A-Z]\.', tok) or re.fullmatch(r'\d{1,3}\.', tok):
            continue
        out.append((start, par[start:m.start() + 1])); start = m.end()
    if par[start:].strip():
        out.append((start, par[start:]))
    return out

SWAPS = [
    ("the illinois emergency management agency and office of homeland security", "office"),
    ("office of emergency services", "office"),
    ("the state of new york", "STATE"), ("the state of california", "STATE"), ("the state of illinois", "STATE"),
    ("new york state", "STATE"), ("residents of illinois", "STATEPEOPLE"),
    ("new yorkers", "STATEPEOPLE"), ("californians", "STATEPEOPLE"), ("illinoisans", "STATEPEOPLE"),
    ("new york", "STATE"), ("california", "STATE"), ("illinois", "STATE"),
    ("this article", "thispart"), ("this chapter", "thispart"), ("this act", "thispart"),
]
SWAPS.sort(key=lambda x: -len(x[0]))

def norm(text, illinois=False):
    t = text.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
    t = re.sub(r'(?<=[A-Za-z])-\s*\n\s*(?=[A-Za-z])', '', t)
    t = re.sub(r'(?<=[A-Za-z])-(?=[A-Za-z])', '', t)
    if illinois:
        t = re.sub(r'(?i)\bthe illinois emergency management agency and office of homeland security\b', 'office', t)  # C2: longest first
        t = re.sub(r'\bAgency\b', 'office', t)
    t = t.lower()
    for a, b in SWAPS:
        t = re.sub(r'\b' + re.escape(a) + r'\b', b, t)
    t = re.sub(r'\((?:[a-z]{1,4}|\d{1,3})\)', ' ', t)
    t = t.replace('§', ' ')
    t = re.sub(r'\b\d+\.\d+\b', ' ', t)
    t = re.sub(r'\b14[2-9]\d\b', ' ', t)
    t = re.sub(r"[^a-z0-9' ]+", ' ', t)
    return [w for w in t.split() if w.strip("'")]

def caption_split(par):
    """returns (caption or '', rest) when a paragraph opens with a section number and a caption (A1)."""
    m = re.match(r'^\s*((?:Section|SECTION|SEC\.|§)\s*[\d.]+\.)\s+([A-Z][^.]{0,90}\.)\s*(.*)$', par, re.S)
    if m and not re.search(r'\b(shall|means|is|are|may)\b', m.group(2)):
        return m.group(2), m.group(3)
    return '', par

def make_units(pars, name, illinois=False):
    """pars: list of dict(text, section, page, line, part, lines=[(offset,page,line)])"""
    units = []
    for p in pars:
        if p.get('heading'):
            units.append(dict(p, uid='', kind='HEADING', text=p['text'], words=norm(p['text'], illinois)))
            continue
        cap, rest = caption_split(p['text'])
        off0 = len(p['text']) - len(rest)
        if cap:
            units.append(dict(p, kind='HEADING', text=cap, words=norm(cap, illinois)))
        for off, s in split_sentences(rest):
            stripped = MARK.sub('', s)
            w = norm(stripped, illinois)
            pg, ln = p['page'], p['line']
            for o, pg2, ln2 in p.get('lines', []):
                if o <= off0 + off: pg, ln = pg2, ln2
            kind = 'HEADING' if len(w) < 4 else 'UNIT'
            units.append(dict(p, kind=kind, text=stripped.strip(), words=w, page=pg, line=ln))
    n = 0
    for u in units:
        if u['kind'] == 'UNIT':
            n += 1; u['uid'] = '%s-%04d' % (name, n)
        else:
            u['uid'] = ''
    return units

def display_join(lines_text, fulltext_words):
    return lines_text

# ---------- New York prints ----------
def parse_ny(path, name):
    raw = open(path, encoding='utf-8').read().split('\n')
    page, pars, cur, bill_sec, art_sec, in_toc = 1, [], None, '', '', False
    allwords = set(re.findall(r'[A-Za-z]+', open(path, encoding='utf-8').read()))
    for L in raw:
        mh = re.match(r'^\s+S\. \d+(?:--B)?\s+(\d+)\s*$', L)
        if mh:
            page = int(mh.group(1)); continue
        m = re.match(r'^\s?(\d{1,2}) (.*)$', L)
        if not m:
            continue
        ln, rest = int(m.group(1)), m.group(2)
        ind = len(rest) - len(rest.lstrip(' '))
        body = re.sub(r'\s+', ' ', rest.strip())
        if not body:
            continue
        if re.fullmatch(r'[A-Z0-9 ()\-]+', body) and len(body) > 5:
            pars.append(dict(text=body, page=page, line=ln, heading=True, section=bill_sec, artsec=art_sec, lines=[]))
            if body.startswith('ARTICLE'):
                in_toc = True
            cur = None; continue
        if body.startswith('§ 1420.'):
            in_toc = False
        if in_toc:
            pars.append(dict(text=body, page=page, line=ln, heading=True, section=bill_sec, artsec='TOC', lines=[])); cur = None; continue
        if ind >= 4 or cur is None:
            ms = SECNUM.match(body)
            if ms:
                num = ms.group(1)
                if '.' not in num and int(num) < 100:
                    bill_sec = num; art_sec = ''
                else:
                    art_sec = num
            cur = dict(text=body, page=page, line=ln, section=bill_sec, artsec=art_sec, lines=[(0, page, ln)])
            pars.append(cur)
        else:
            t = cur['text']
            if t.endswith('-') and re.match(r'[A-Za-z]', body):
                head = re.findall(r'([A-Za-z]+)-$', t)[0]; tail = re.match(r'([A-Za-z]+)', body).group(1)
                if (head + tail) in allwords:
                    t = t[:-1]
                cur['lines'].append((len(t), page, ln)); cur['text'] = t + body
            else:
                cur['lines'].append((len(t) + 1, page, ln)); cur['text'] = t + ' ' + body
    for p in pars:
        sec = p['section']
        p['part'] = ('FINDINGS' if sec == '1' and name == 'S8828' else
                     'ARTICLE' if sec == '2' else 'OTHER')
        if name == 'S6953B':
            p['part'] = 'ARTICLE' if sec == '2' else 'OTHER'
        p['sec_label'] = ('§ %s' % p['artsec']) if p['artsec'] and p['artsec'] != 'TOC' else ('bill § %s' % sec)
    return make_units(pars, name)

# ---------- SB 53 ----------
def parse_sb53():
    s = open(LANE + '/pages/ca_official_bulk_prints/CA-SB53-2025-CHP.xml', encoding='utf-8').read()
    s = s[s.find('<caml:Bill '):]
    pars, billsec, lawsec = [], '', ''
    for m in re.finditer(r'<caml:Num>(.*?)</caml:Num>|<p>(.*?)</p>', s, re.S):
        if m.group(1):
            n = m.group(1).strip()
            if n.startswith('SEC'):
                billsec, lawsec = n, ''
            elif re.match(r'^\d+\.\d+\.$', n):
                lawsec = n.rstrip('.')
            continue
        t = re.sub(r'<span class="EnSpace"/>', ' ', m.group(2))
        t = html.unescape(re.sub(r'<[^>]+>', '', t)); t = re.sub(r'\s+', ' ', t).strip()
        part = 'FINDINGS' if billsec == 'SECTION 1.' else 'OPERATIVE'
        lab = (billsec + (' ' + lawsec if lawsec else '')).strip()
        pars.append(dict(text=t, page='', line='', section=billsec, artsec=lawsec, part=part, sec_label=lab, lines=[]))
    return make_units(pars, 'SB53')

# ---------- Illinois ----------
def parse_il():
    raw = open(HERE + '/texts/il_pa104_0538_layout.txt', encoding='utf-8').read().split('\n')
    pars, cur, sec, keep, prev_end = [], None, '', True, '.'
    for i, L in enumerate(raw, 1):
        L = L.replace('\x0c', '')  # C2: the page header follows a form feed
        if not L.strip() or L.startswith('Public Act 104-0538') or L.startswith('SB0315 Enrolled'):
            continue
        ind = len(L) - len(L.lstrip(' '))
        body = re.sub(r'\s+', ' ', L.strip())
        ms = re.match(r'^Section (\d+)\. ', body)
        if ms and ind >= 4:
            sec = ms.group(1); keep = int(sec) <= 35 or int(sec) in (95, 97, 99)  # C3: Sections 30 and 35 added
        if not keep or not sec:
            continue
        start = (re.match(r'^(\((?:[a-zA-Z]{1,4}|\d{1,3})\)|Section \d+\.|"|“)', body) is not None) or (ind >= 4 and prev_end in '.;:')
        if start or cur is None:
            cur = dict(text=body, page='', line=i, section=sec, artsec='', part='ACT', sec_label='Section %s' % sec, lines=[])
            pars.append(cur)
        else:
            cur['text'] = cur['text'][:-1] + body if cur['text'].endswith('-') and re.match(r'[a-z]', body) else cur['text'] + ' ' + body
        prev_end = body[-1]
    return make_units(pars, 'IL', illinois=True)

# ---------- S. 5856 ----------
def parse_s5856():
    pars = []
    for row in open(LANE + '/record_A0_map/helper_1/flat/BILLS-119s5856is.txt', encoding='utf-8'):
        f = row.rstrip('\n').split('\t')
        if len(f) < 3: continue
        pars.append(dict(text=f[2], page='', line=f[1], section=f[0], artsec='', part='BILL', sec_label=f[0], lines=[]))
    return make_units(pars, 'S5856')

# ---------- measure ----------
def grams(w):
    return {tuple(w[i:i + 6]) for i in range(len(w) - 5)}

def share(u, vg, vjoin):
    n = len(u)
    if n < 6:
        return 1.0 if (' ' + ' '.join(u) + ' ') in vjoin else 0.0
    cov = [False] * n
    for i in range(n - 5):
        if tuple(u[i:i + 6]) in vg:
            for k in range(i, i + 6): cov[k] = True
    return sum(cov) / n

def best(units, targets):
    tg = [(t, grams(t['words']), ' ' + ' '.join(t['words']) + ' ') for t in targets]
    res = []
    for u in units:
        bs, bt = -1, None
        for t, g, j in tg:
            s = share(u['words'], g, j)
            if s > bs: bs, bt = s, t
        res.append((u, bt, bs))
    return res

def klass(s):
    return ('the same words' if s >= 0.9 else 'mostly the same words' if s >= 0.5 else 'partly' if s >= 0.2 else "New York's own")

CLASSES = ['the same words', 'mostly the same words', 'partly', "New York's own"]

def counts(res):
    c = {k: [0, 0] for k in CLASSES}
    for u, t, s in res:
        k = klass(s); c[k][0] += 1; c[k][1] += len(u['words'])
    return c

def deciles(res):
    xs = sorted(s for _, _, s in res)
    if not xs: return []
    return [round(xs[min(len(xs) - 1, int(q / 10 * len(xs)))] * 100, 1) for q in range(0, 11)]

def main():
    sb = [u for u in parse_sb53() if u['kind'] == 'UNIT']
    ny = parse_ny(HERE + '/texts/s8828_layout.txt', 'S8828')
    ny25 = parse_ny(HERE + '/texts/s6953b_layout.txt', 'S6953B')
    il = parse_il(); fed = parse_s5856()
    for nm, us in (('SB53', parse_sb53()), ('S8828', ny), ('S6953B', ny25), ('IL', il), ('S5856', fed)):
        with open(OUT + '/units_%s.tsv' % nm, 'w') as f:
            f.write('uid\tkind\tpart\tsection\tpage\tline\tn_words\ttext\n')
            for u in us:
                f.write('\t'.join(str(x) for x in (u['uid'], u['kind'], u['part'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'])) + '\n')
    nyu = [u for u in ny if u['kind'] == 'UNIT']
    res = best(nyu, sb)
    with open(OUT + '/OVERLAP_S8828_AGAINST_SB53.tsv', 'w') as f:
        f.write('ny_uid\tpart\tny_section\tpdf_page\tpdf_line\tny_words_n\tny_unit\tbest_sb53_uid\tsb53_section\tsb53_unit\tshare_pct\tclass\n')
        for u, t, s in res:
            f.write('\t'.join(str(x) for x in (u['uid'], u['part'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'], t['uid'], t['sec_label'], t['text'], '%.1f' % (s * 100), klass(s))) + '\n')
    rows = []
    def add(label, r):
        c = counts(r)
        for k in CLASSES:
            rows.append((label, k, c[k][0], c[k][1]))
        tot_u = sum(c[k][0] for k in CLASSES); tot_w = sum(c[k][1] for k in CLASSES)
        rows.append((label, 'TOTAL', tot_u, tot_w))
        for th in (0.8, 0.95):
            rows.append((label, 'share >= %d%%' % int(th * 100), sum(1 for _, _, s in r if s >= th), sum(len(u['words']) for u, _, s in r if s >= th)))
        rows.append((label, 'median share %', round(statistics.median([s for _, _, s in r]) * 100, 1) if r else '', ''))
        rows.append((label, 'deciles 0..100 %', ' '.join(str(x) for x in deciles(r)), ''))
    add('S8828 Article 44-B (§ 2) vs SB 53', [x for x in res if x[0]['part'] == 'ARTICLE'])
    add('S8828 findings (§ 1) vs SB 53', [x for x in res if x[0]['part'] == 'FINDINGS'])
    add('S8828 other sections (§§ 3-5) vs SB 53', [x for x in res if x[0]['part'] == 'OTHER'])
    r25 = best([u for u in ny25 if u['kind'] == 'UNIT'], sb)
    add('S6953-B Article 44-B (§ 2) vs SB 53', [x for x in r25 if x[0]['part'] == 'ARTICLE'])
    add('S6953-B other sections vs SB 53', [x for x in r25 if x[0]['part'] == 'OTHER'])
    ril = best([u for u in il if u['kind'] == 'UNIT'], sb)
    add('Illinois PA 104-0538 (Sections 1-35, 95-99) vs SB 53', ril)  # C3: the label follows the sections read
    rfed = best([u for u in fed if u['kind'] == 'UNIT'], sb)
    add('CONTROL S. 5856 vs SB 53', rfed)
    rself = best(sb, sb)
    add('CONTROL SB 53 vs itself', rself)
    rnd = random.Random(20261219); shuf = []
    for u in sb:
        w = list(u['words']); rnd.shuffle(w); shuf.append(dict(u, words=w))
    rsh = best(shuf, sb)
    add('CONTROL SB 53 shuffled vs SB 53', rsh)
    with open(OUT + '/COUNTS.tsv', 'w') as f:
        f.write('comparison\tclass_or_measure\tunits\twords\n')
        for r in rows: f.write('\t'.join(str(x) for x in r) + '\n')
    # controls verdict
    selfmin = min(s for _, _, s in rself)
    shmax_same = sum(1 for _, _, s in rsh if s >= 0.9); shmed = statistics.median([s for _, _, s in rsh])
    fedmed = statistics.median([s for _, _, s in rfed])
    with open(OUT + '/CONTROLS.txt', 'w') as f:
        f.write('SB53 self: minimum share %.3f (must be 1.000): %s\n' % (selfmin, 'PASS' if selfmin == 1.0 else 'FAIL'))
        f.write('SB53 shuffled: units >=90%% = %d (must be 0), median %.3f (must be 0): %s\n' % (shmax_same, shmed, 'PASS' if shmax_same == 0 and shmed == 0 else 'FAIL'))
        f.write('S5856: median share %.3f (must be under 0.10): %s\n' % (fedmed, 'PASS' if fedmed < 0.10 else 'FAIL'))
    # reverse: SB53 units against S8828 units
    rev = best(sb, nyu)
    credited = {t['uid'] for u, t, s in res if s >= 0.2}
    with open(OUT + '/WHAT_SB53_HAS_THAT_NEW_YORK_LACKS.tsv', 'w') as f:
        f.write('sb53_uid\tpart\tsb53_section\tn_words\tsb53_unit\tbest_share_against_any_S8828_unit_pct\tbest_S8828_uid\n')
        for u, t, s in rev:
            if u['uid'] not in credited and s < 0.2:
                f.write('\t'.join(str(x) for x in (u['uid'], u['part'], u['sec_label'], len(u['words']), u['text'], '%.1f' % (s * 100), t['uid'])) + '\n')
    with open(OUT + '/WHAT_NEW_YORK_HAS_THAT_SB53_LACKS.tsv', 'w') as f:
        f.write('ny_uid\tpart\tny_section\tpdf_page\tpdf_line\tn_words\tny_unit\tbest_share_pct\tbest_sb53_uid\tsb53_section\n')
        for u, t, s in res:
            if s < 0.2:
                f.write('\t'.join(str(x) for x in (u['uid'], u['part'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'], '%.1f' % (s * 100), t['uid'], t['sec_label'])) + '\n')
    with open(OUT + '/OVERLAP_S6953B_AGAINST_SB53.tsv', 'w') as f:
        f.write('ny_uid\tpart\tny_section\tpdf_page\tpdf_line\tn_words\tny_unit\tbest_sb53_uid\tsb53_section\tshare_pct\tclass\n')
        for u, t, s in r25:
            f.write('\t'.join(str(x) for x in (u['uid'], u['part'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'], t['uid'], t['sec_label'], '%.1f' % (s * 100), klass(s))) + '\n')
    with open(OUT + '/OVERLAP_IL_AGAINST_SB53.tsv', 'w') as f:
        f.write('il_uid\tsection\tlayout_line\tn_words\til_unit\tbest_sb53_uid\tsb53_section\tshare_pct\tclass\n')
        for u, t, s in ril:
            f.write('\t'.join(str(x) for x in (u['uid'], u['sec_label'], u['line'], len(u['words']), u['text'], t['uid'], t['sec_label'], '%.1f' % (s * 100), klass(s))) + '\n')

main()
