#!/usr/bin/env python3
"""count_listed.py --out <folder> --s2630-units <units_MA_S2630.tsv from build/count_states.py>  (copied from the first count of record B3, b3_count.py;
ENTRY EDITS, each marked "ENTRY EDIT": the prints read from pages/listed/; the record's functions loaded from build/overlap.py without its main();
only the prints of the card counted (AB 1, SB 27, the preamended Colorado print and the earlier New York prints left out);
S. 2630's units read from this entry's own count (build/count_states.py) by column name.)
The first count's own words follow:
Record B3: the bills of the Secure AI Project's list, each against California's SB 53, by OVERLAP_RULE.md (unchanged) and
DENOMINATOR_RULE.md. Runs build/count.py (copy of the pack's count; its controls: SB 53 against itself and shuffled, S. 5856)
into <out>, then loads the record's functions (make_units, best, klass, counts, norm) from build/overlap.py (copy, unchanged)
and cuts each print below. NO name or office swap beyond the rule's own list (section 3.5)."""
import argparse, os, re, runpy, subprocess, sys, statistics, html, hashlib

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the pack
PL = 'pages/listed/'  # ENTRY EDIT
FRONTIER = re.compile(r'frontier|catastrophic|critical safety incident|model weight|foundation model|critical risk', re.I)

# key: (source, kind, start regex, stop regex or None, furniture strings that must not survive, label, heading_caps)
LAYOUT = {
    'NJ_A5864_I1': (PL + 'nj_a5864_print_I1/body.pdf', r'BE IT ENACTED', r'^\s*STATEMENT\s*$', ['A5864', 'TULLY, PARK'], 'NJ A5864 as introduced (I1, Dec. 3, 2026)', True),
    'NE_LB1083_INTRO': (PL + 'ne_lb1083_introduced/body.pdf', r'Be it enacted', None, ['LB1083', '-1-', '2026 Sec', '2026 2026'], 'NE LB 1083 as introduced (Jan. 15, 2026)', True),
    'MI_HB4668_INTRO': (PL + 'mi_hb4668_introduced/body.pdf', r'ENACT:', None, ['VMP', "H02286'25", 'tnde5y'], 'MI HB 4668 as introduced (June 24, 2025)', True),
    'CO_HB25_1212_INTRO': (PL + 'co_hb25_1212_introduced/body.pdf', r'Be it enacted by the General Assembly', None, ['HB25-1212', '-2-'], 'CO HB25-1212 as introduced (Feb. 11, 2025)', False),
    'NY_A3283C': (PL + 'ny_a3283c_print/body.pdf', r'do enact as follows', None, ['A. 3283--C', 'LBD'], 'NY A3283-C (latest print; passed both houses; vetoed Dec. 14, 2026)', True),
    'MA_S3228': (PL + 'ma_s3228_pdf/body.pdf', None, None, [' of 337'], 'MA S.3228 (Senate text of July 24, 2026)', True),
}
XML = {
    'CA_AB1864_CHP': (PL + 'ca_ab1864_from_bulk_2025/PRINT__2026-09-30__Chaptered__version_95.xml', 'CA AB 1864 (2025-26) chaptered (Ch. 852, Stats. 2026)'),
}
MARKSTART = re.compile(r'^(?:\((?:[a-zA-Z]{1,4}|\d{1,3})\)|(?:SECTION|Section|Sec\.|SEC\.)\s*\d+[A-Z]*\.|§\s*\d|\d{1,3}\.\s|\d+-\d+(?:\.\d+)?-\d+\.|[“"])')
LINENO = re.compile(r'^\s{0,6}(\d{1,4})(?:\s+(.*))?$')
BILLSEC = re.compile(r'^(?:SECTION|Section|Sec\.|SEC\.|§)\s*(\d+[A-Z]*)\.')
SKIPLINE = {'NE_LB1083_INTRO': r'2026(?: 2026)?'}
NJSEC = re.compile(r'^(\d{1,3})\.\s')


def parse_layout(key, txt):
    src, start_re, stop_re, furn, lab, caps = LAYOUT[key]
    raw = open(txt, encoding='utf-8').read().split('\n')
    page, pars, cur, started = 1, [], None, start_re is None
    skip_to_colon = False
    sec, chap, chsec = '', '', ''
    prev = ''
    for i, L in enumerate(raw, 1):
        if '\x0c' in L:
            page += L.count('\x0c'); L = L.replace('\x0c', '')
        if not started:
            if re.search(start_re, L):
                started = True
                skip_to_colon = not L.rstrip().endswith((':', ','))
            continue
        m = LINENO.match(L)
        if not m or not (m.group(2) or '').strip():
            continue  # unnumbered lines are page furniture (headers, footers, page numbers, cover)
        body = re.sub(r'\s+', ' ', m.group(2).strip())
        if key in SKIPLINE and re.fullmatch(SKIPLINE[key], body):
            continue  # numbered-looking furniture (DENOMINATOR_RULE.md)
        if skip_to_colon:
            skip_to_colon = not body.endswith(':')
            continue
        if stop_re and re.search(stop_re, body):
            break
        ms = BILLSEC.match(body)
        if key == 'MA_S3228':
            if re.match(r'^SECTION (\d+[A-Z]*)\.', body):
                sec = re.match(r'^SECTION (\d+[A-Z]*)\.', body).group(1); chap = ''; chsec = ''
            elif sec == '164' and re.match(r'^CHAPTER (93[MN])', body):
                chap = re.match(r'^CHAPTER (93[MN])', body).group(1)
            elif sec == '164' and re.match(r'^Section (\d+)\.', body):
                chsec = re.match(r'^Section (\d+)\.', body).group(1)
        elif key.startswith('NJ'):
            mj = NJSEC.match(body)
            if mj and (prev.endswith(('.', ':', ';', '.”', '."')) or not prev):
                sec = mj.group(1)
        elif ms and not key.startswith('CO') and not (key.startswith('NY') and int(re.match(r'\d+', ms.group(1)).group(0)) >= 100):
            sec = ms.group(1)
        elif key.startswith('CO') and re.match(r'^SECTION (\d+)\.', body):
            sec = re.match(r'^SECTION (\d+)\.', body).group(1)
        is_head = caps and re.fullmatch(r'[A-Z0-9 ().,\-–]+', body) is not None and len(body) > 5 and not body.startswith('(')
        prev_ends = prev.endswith(('.', ';', ':', '-:', ':-', '.”', '."', ';”', ':”')) or re.search(r'\b(and|or)$', prev) is not None or not prev
        start = is_head or cur is None or (MARKSTART.match(body) and prev_ends)
        lab2 = 'bill SECTION %s' % sec
        if key == 'MA_S3228' and sec == '164':
            lab2 = 'SECTION 164, ch. %s § %s' % (chap or '-', chsec or '-')
        info = dict(page=page, line=int(m.group(1)), textlayer_line=i, section=sec, chap=chap, artsec=chsec, sec_label=lab2)
        if is_head:
            pars.append(dict(info, text=body, heading=True, lines=[])); cur = None
        elif start:
            cur = dict(info, text=body, lines=[(0, page, int(m.group(1)))]); pars.append(cur)
        else:
            t = cur['text']
            if t.endswith('-') and re.match(r'[A-Za-z]', body):
                cur['lines'].append((len(t), page, int(m.group(1)))); cur['text'] = t + body
            else:
                cur['lines'].append((len(t) + 1, page, int(m.group(1)))); cur['text'] = t + ' ' + body
        prev = body
    return pars


def parse_ca_xml(path):
    """the record's parse_sb53 logic, with the file as an argument"""
    s = open(path, encoding='utf-8').read()
    s = s[s.find('<caml:Bill '):]
    pars, billsec, lawsec = [], '', ''
    for m in re.finditer(r'<caml:Num>(.*?)</caml:Num>|<p>(.*?)</p>', s, re.S):
        if m.group(1):
            n = m.group(1).strip()
            if n.startswith('SEC'):
                billsec, lawsec = n, ''
            elif re.match(r'^\d+(?:\.\d+)*\.$', n):
                lawsec = n.rstrip('.')
            continue
        t = re.sub(r'<span class="EnSpace"/>', ' ', m.group(2))
        t = html.unescape(re.sub(r'<[^>]+>', '', t)); t = re.sub(r'\s+', ' ', t).strip()
        lab = (billsec + (' ' + lawsec if lawsec else '')).strip()
        pars.append(dict(text=t, page='', line='', section=billsec.replace('SECTION', 'SEC.').replace('SEC. ', '').rstrip('.'), chap='', artsec=lawsec, sec_label=lab, lines=[]))
    return pars


def part_of(key, p):
    """DENOMINATOR_RULE.md: A = the part that would enact duties on frontier/foundation-model developers; B = the whole bill."""
    s = p.get('section', ''); a = p.get('artsec', '')
    if key == 'MA_S3228':
        if s == '164' and p.get('chap') == '93M': return 'A'
        if s == '164': return 'A_93N'
        return 'B_ONLY'
    if key == 'NJ_A5864_I1': return 'A' if s.isdigit() and 1 <= int(s) <= 15 else 'B_ONLY'
    if key == 'NE_LB1083_INTRO': return 'A' if s.isdigit() and 1 <= int(s) <= 9 else 'B_ONLY'
    if key == 'MI_HB4668_INTRO': return 'A' if s.isdigit() else 'B_ONLY'
    if key.startswith('CO_'): return 'A' if s == '1' else 'B_ONLY'
    if key.startswith('NY_'): return 'A' if s == '2' else 'B_ONLY'
    if key in ('CA_AB1_2027_INTRO', 'CA_SB27_2027_INTRO'):
        return 'A' if (a.startswith('22757') or a.startswith('1107')) else 'B_ONLY'
    if key.startswith('CA_AB1864'):
        return 'A' if a.startswith('242') else 'B_ONLY'
    return 'B_ONLY'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); ap.add_argument('--parse-only', action='store_true'); ap.add_argument('--s2630-units', required=True)  # ENTRY EDIT
    a = ap.parse_args()
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True)
    texts = os.path.join(out, 'texts'); os.makedirs(texts, exist_ok=True)
    allpars = {}
    for key, v in LAYOUT.items():
        txt = os.path.join(texts, key + '.txt')
        subprocess.run(['pdftotext', '-layout', os.path.join(H, v[0]), txt], check=True, stderr=subprocess.DEVNULL)
        allpars[key] = parse_layout(key, txt)
    for key, v in XML.items():
        allpars[key] = parse_ca_xml(os.path.join(H, v[0]))
    if a.parse_only:
        with open(os.path.join(out, 'PARSE_HEADINGS.tsv'), 'w') as f:
            f.write('key\tsection\tchap\tartsec\tpage\tline\theading\ttext\n')
            for key, ps in allpars.items():
                seen = set()
                for p in ps:
                    k = (p.get('section'), p.get('chap'), p.get('artsec'))
                    if k in seen and not p.get('heading'): continue
                    seen.add(k)
                    f.write('\t'.join(str(x) for x in (key, p.get('section'), p.get('chap'), p.get('artsec'), p.get('page'), p.get('line'), 'yes' if p.get('heading') else '', p['text'][:140])) + '\n')
        print('parse only', out); return
    # ENTRY EDIT: the record's functions without its main(); SB 53 from this entry's pages
    import shutil
    root = os.path.join(out, 'overlap_root'); os.makedirs(os.path.join(root, 'pages', 'ca_official_bulk_prints'), exist_ok=True)
    shutil.copyfile(os.path.join(H, 'pages', 'california', 'CA-SB53-2025-CHP.xml'), os.path.join(root, 'pages', 'ca_official_bulk_prints', 'CA-SB53-2025-CHP.xml'))
    os.environ['OVERLAP_ROOT'] = root
    src = open(os.path.join(H, 'build', 'overlap.py'), encoding='utf-8').read().rstrip()
    assert src.endswith('\nmain()'); src = src[:-len('main()')]
    g = {'__name__': 'overlap_lib'}; argv = sys.argv; sys.argv = ['overlap.py', os.path.join(root, 'unused')]
    exec(compile(src, 'overlap.py', 'exec'), g); sys.argv = argv
    sb = [u for u in g['parse_sb53']() if u['kind'] == 'UNIT']
    klass = lambda s: g['klass'](s).replace("New York's own", 'its own')
    rows = []; furn_rows = []
    def add(label, r):
        c = g['counts'](r)
        for k in g['CLASSES']:
            rows.append((label, k.replace("New York's own", 'its own'), c[k][0], c[k][1]))
        tu = sum(c[k][0] for k in g['CLASSES'])
        rows.append((label, 'TOTAL', tu, sum(c[k][1] for k in g['CLASSES'])))
        rows.append((label, 'share the same words %', round(100.0 * c['the same words'][0] / tu, 1) if tu else '', ''))
        rows.append((label, 'median share %', round(statistics.median([s for _, _, s in r]) * 100, 1) if r else '', ''))
    def furniture_test(units, furn):
        bad = [u for u in units if any(fs in u['text'] for fs in furn)]
        return bad
    # control of the furniture test: a planted unit holding each furniture string must be caught
    allkeys = list(LAYOUT) + list(XML)
    for key in allkeys:
        units = g['make_units'](allpars[key], key)
        for u in units:
            u['part'] = part_of(key, u)
        furn = LAYOUT[key][3] if key in LAYOUT else []
        bad = furniture_test(units, furn)
        planted = furniture_test([dict(text='planted ' + fs + ' line')for fs in furn], furn)
        lineno_left = [u for u in units if re.search(r'(?:^|\s)\d{1,2}\s+\d{1,2}(?:\s|$)', u['text'])]
        furn_rows.append((key, len(units), len(bad), '%d of %d planted caught' % (len(planted), len(furn)), len(lineno_left), '; '.join(u['text'][:60] for u in bad[:3])))
        with open(os.path.join(out, 'units_%s.tsv' % key), 'w', encoding='utf-8') as f:
            f.write('uid\tkind\tpart\tsection\tpage\tprint_line\tn_words\tfrontier_words\ttext\n')
            for u in units:
                f.write('\t'.join(str(x) for x in (u['uid'], u['kind'], u['part'], u['sec_label'], u['page'], u['line'], len(u['words']), 'yes' if FRONTIER.search(u['text']) else 'no', u['text'])) + '\n')
        uu = [u for u in units if u['kind'] == 'UNIT']
        res = g['best'](uu, sb)
        with open(os.path.join(out, 'overlap_%s_against_sb53.tsv' % key), 'w', encoding='utf-8') as f:
            f.write('uid\tpart\tsection\tpage\tprint_line\tn_words\tunit\tbest_sb53_uid\tsb53_section\tsb53_unit\tshare_pct\tclass\n')
            for u, t, s in res:
                f.write('\t'.join(str(x) for x in (u['uid'], u['part'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'], t['uid'], t['sec_label'], t['text'], '%.1f' % (s * 100), klass(s))) + '\n')
        lab = LAYOUT[key][4] if key in LAYOUT else XML[key][1]
        A = [x for x in res if x[0]['part'] == 'A']
        if key == 'MA_S3228':
            add(lab + ' | A: SECTION 164, chapter 93M vs SB 53', A)
            add(lab + ' | A+: SECTION 164 whole (chapters 93M and 93N) vs SB 53', [x for x in res if x[0]['part'] in ('A', 'A_93N')])
            add(lab + ' | B: whole bill (all sections) vs SB 53', res)
            # Section 164 chapter 93M against S. 2630's chapter 93M (B1's units, the record's norm)
            s2630 = []
            rd = open(a.s2630_units, encoding='utf-8').read().split('\n'); hd = rd[0].split('\t')  # ENTRY EDIT: by column name
            for line in rd[1:]:
                c = dict(zip(hd, line.split('\t')))
                if c.get('kind') == 'UNIT' and c.get('part') == 'FRONTIER':
                    s2630.append(dict(uid=c['uid'], text=c['text'], sec_label=c['section'], words=g['norm'](c['text'])))
            r2 = g['best']([x[0] for x in A], s2630)
            add(lab + ' | A: SECTION 164, chapter 93M vs MA S. 2630 proposed chapter 93M (this entry units, part FRONTIER)', r2)
            with open(os.path.join(out, 'overlap_MA_S3228_s164_ch93M_against_MA_S2630_ch93M.tsv'), 'w', encoding='utf-8') as f:
                f.write('uid\tsection\tpage\tprint_line\tn_words\tunit\tbest_s2630_uid\ts2630_section\ts2630_unit\tshare_pct\tclass\n')
                for u, t, s in r2:
                    f.write('\t'.join(str(x) for x in (u['uid'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'], t['uid'], t['sec_label'], t['text'], '%.1f' % (s * 100), klass(s))) + '\n')
            rows.append(('MA S. 2630 ch. 93M units read from B1', 'TOTAL', len(s2630), ''))
        else:
            add(lab + ' | A: frontier/foundation-model part (DENOMINATOR_RULE.md) vs SB 53', A)
            add(lab + ' | B: whole bill vs SB 53', res)
    with open(os.path.join(out, 'COUNTS.tsv'), 'w', encoding='utf-8') as f:
        f.write('comparison\tclass_or_measure\tunits\twords\n')
        for r in rows: f.write('\t'.join(str(x) for x in r) + '\n')
    with open(os.path.join(out, 'FURNITURE_TEST.tsv'), 'w', encoding='utf-8') as f:
        f.write('key\tunits_and_headings\tunits_holding_furniture\tcontrol_planted\tunits_with_two_small_numbers_in_a_row\tfirst_bad\n')
        for r in furn_rows: f.write('\t'.join(str(x) for x in r) + '\n')
    print('done', out)


main()
