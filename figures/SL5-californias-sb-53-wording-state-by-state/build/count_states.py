#!/usr/bin/env python3
"""count_states.py: the count of this entry. Massachusetts S. 2630, Louisiana SB 474 (engrossed) and Utah H.B. 286 (first
substitute) against California's SB 53, by OVERLAP_RULE.md (unchanged) and DENOMINATOR_RULE.md (the frontier part).
  python3 -I -B build/count_states.py --out <folder>
The measure, sentence cut, marker stripping, normalisation, short-item rule, best twin and classes are the first program's own
functions, loaded from build/overlap.py (the published entry's script; its final line `main()` is not executed).
The reading of each print's lines into paragraphs (layout_lines, paragraphs_generic) is the first program's further-States reader,
copied unchanged. What this file adds, each following the second count's reading (DENOMINATOR_RULE.md, section 3):
  S1 the rule is counted AS WRITTEN: rule 3.5 names its swaps and makes no other, so no name or office of these four States is
     swapped (the co-supervisor's ruling, Dec. 19); `--swaps analogous` gives the sensitivity run, each State's name and office
     swapped as New York's are (the second count's table), for LIMITS.md only;
  S2 the enacting sentence of the section that inserts the chapter is counted in the frontier part (as S8828's section 2 sentence was);
  S3 Utah's section numbers 13-72b-NNN are deleted like SB 53's 22757.NN (rule 3.4);
  S4 Louisiana's subsection letters "A." to "G." and Massachusetts' "Section 9," are stripped as markers (rule 2.3).
Tennessee SB 2171 (as introduced) is read with the Tennessee record's reader (parse_tn, copied unchanged with its page-furniture
test); its frontier part is the bill's new chapter 68-107 (SECTION 1), as both Tennessee counts cut it.
Massachusetts S.3228 (round 2: the Senate's text of July 24, 2026, 337 pages) is read with the Massachusetts reader of S. 2630 above,
only over the lines of its SECTION 164 (printed lines 3208 to 3664; its line numbers run to four digits, so the line pattern takes
four for this print alone); the frontier part is SECTION 164's enacting sentence (S2) and its CHAPTER 93M (lines 3210-3650); its
CHAPTER 93N (chatbots) stands as OTHER. Round 2 adds, for this print only, under S4: the marker "(c 1/2)" and the section marker
"Section 3A." are stripped as markers, and a line all in capitals (the chapter's title) is a heading, as Louisiana's are.
The same run counts S.3228's chapter 93M against S. 2630's frontier part with the same measure (overlap_MA_S3228_against_MA_S2630.tsv)."""
import argparse, os, re, shutil, statistics, subprocess, sys, random

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.dirname(HERE)
P = os.path.join(PACK, 'pages', 'bills')
PRINTS = {
    'MA_S2630': os.path.join(P, 'MA-S2630-194.pdf'),
    'LA_SB474': os.path.join(P, 'LA-SB474-engrossed.pdf'),
    'UT_HB286S01': os.path.join(P, 'UT-HB0286S01-first-substitute.pdf'),
    'TN_SB2171': os.path.join(PACK, 'pages', 'tennessee', 'TN-SB2171-as-introduced.pdf'),
    'MA_S3228': os.path.join(P, 'MA-S3228-senate-text-2026-07-24.pdf'),
}
S3228_LINES = (3208, 3664)  # SECTION 164 of S.3228, as printed (SECTION 165 starts at line 3665)
SWAPS_BY_BILL = {  # S1, sensitivity only (--swaps analogous): the second count's table (CHANGES.md B-1), that State's bill only
    'LA_SB474': [("the state of louisiana", 'STATE'), ("louisiana", 'STATE'), ("louisianans", 'STATEPEOPLE'),
                 ("the louisiana department of justice, office of the attorney general", 'office'), ("department", 'office')],
    'MA_S2630': [("the commonwealth of massachusetts", 'STATE'), ("massachusetts", 'STATE'), ("the commonwealth", 'STATE'),
                 ("commonwealth", 'STATE'), ("the attorney general", 'the office'), ("attorney general", 'office')],
    'UT_HB286S01': [("the state of utah", 'STATE'), ("utah", 'STATE'), ("utahns", 'STATEPEOPLE'),
                    ("the office of artificial intelligence policy", 'the office'), ("office of artificial intelligence policy", 'office')],
    'TN_SB2171': [("the state of tennessee", 'STATE'), ("tennessee", 'STATE')],
    'MA_S3228': [("the commonwealth of massachusetts", 'STATE'), ("massachusetts", 'STATE'), ("the commonwealth", 'STATE'),
                 ("commonwealth", 'STATE'), ("the attorney general", 'the office'), ("attorney general", 'office')],  # the Tennessee record's sensitivity row: moves nothing
}


def load_program(root):
    os.environ['OVERLAP_ROOT'] = root
    src = open(os.path.join(HERE, 'overlap.py'), encoding='utf-8').read()
    assert src.rstrip().endswith('\nmain()')
    src = src.rstrip()[:-len('main()')]
    g = {'__name__': 'overlap_lib', '__file__': os.path.join(HERE, 'overlap.py')}
    argv = sys.argv; sys.argv = ['overlap.py', os.path.join(root, 'unused')]
    exec(compile(src, 'overlap.py', 'exec'), g)
    sys.argv = argv
    return g


def layout_lines(pdf, digits=3):
    """pdftotext -layout; returns [(pdf_page, printed_line_no, col_of_body, body_raw)] for lines that carry a line number."""
    txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, check=True).stdout
    out = []
    for pi, page in enumerate(txt.split('\x0c'), 1):
        for L in page.split('\n'):
            m = re.match(r'^( {0,4})(\d{1,%d})( +)(\S.*)$' % digits, L)
            if not m:
                continue
            col = len(m.group(1)) + len(m.group(2)) + len(m.group(3))
            out.append((pi, int(m.group(2)), col, m.group(4).rstrip()))
    return out


ENUM = re.compile(r'^\((?:[a-zA-Z]{1,4}|\d{1,3})\)')


def paragraphs_generic(bill, lines):
    """LA, MA, UT: list of paragraph dicts for the program's make_units (DENOMINATOR_RULE.md sections 2 and 4)."""
    base = {}
    for pg, ln, col, body in lines:
        if bill == 'LA_SB474' and pg == 1 and ln <= 12:
            continue  # D3: the chapter's text is set five columns right of the bill's own lines (title, Section 1's directive)
        base[pg] = min(base.get(pg, 999), col)
    first = {'LA_SB474': 'Section 1. ', 'MA_S2630': 'SECTION 1. ', 'UT_HB286S01': 'Section 1. ', 'MA_S3228': 'SECTION 164. '}[bill]
    pars, cur, billsec, lawsec, in_chapter, after_caption, started = [], None, '', '', False, False, False
    chap = ''
    prev_b = ''
    for pg, ln, col, body in lines:
        b = re.sub(r'\s+', ' ', body.strip())
        rel = col - base[pg]
        prev_b, b_prev_saved = b, prev_b
        if not started:
            if not b.startswith(first):
                continue
            started = True
        heading = directive = start = False
        cap_open = False
        msec = re.match(r'^(?:Section|SECTION) (\d+)\. ', b)
        if bill == 'LA_SB474':
            if msec:  # 'Section 2.' stands at the body column on PDF page 15
                billsec = msec.group(1); in_chapter = False; start = True; directive = billsec == '1'
            elif re.match(r'^§\s?3111\.\d+\.', b):
                lawsec = 'R.S. 51:' + re.match(r'^§\s?(3111\.\d+)', b).group(1); heading = start = True; in_chapter = True
            elif re.fullmatch(r'[A-Z0-9 .,()\-]+', b) and len(b) > 5:
                heading = start = True; in_chapter = True
            elif rel >= 4:
                start = True
        elif bill == 'MA_S3228':  # round 2: the reader of S. 2630, with the chapter's number kept (93M frontier, 93N other)
            if re.match(r'^SECTION \d+\. ', b):
                billsec = re.match(r'^SECTION (\d+)\.', b).group(1); lawsec = ''; in_chapter = False; start = directive = True
            elif re.match(r'^CHAPTER 93[MN]\b', b):
                chap = re.match(r'^CHAPTER (93[MN])', b).group(1); heading = start = True; in_chapter = True; lawsec = ''
            elif re.fullmatch(r'[A-Z0-9 .,()\-]+', b) and len(b) > 5:
                heading = start = True
            elif re.match(r'^Section (\d+[A-Z]?)[.,]', b) and rel >= 4:
                lawsec = 'c. %s § ' % chap + re.match(r'^Section (\d+[A-Z]?)', b).group(1); start = True
            elif rel >= 4:
                start = True
        elif bill == 'MA_S2630':
            if re.match(r'^SECTION \d+\. ', b):
                billsec = re.match(r'^SECTION (\d+)\.', b).group(1); lawsec = ''; in_chapter = False; start = directive = True
            elif re.match(r'^Section 2GGGGGG\.', b):
                heading = start = True; lawsec = 'c. 29 § 2GGGGGG'
            elif re.match(r'^CHAPTER 93M\.', b):
                heading = start = True; in_chapter = True
            elif re.match(r'^Section (\d+)[.,]', b) and rel >= 4:
                lawsec = 'c. 93M § ' + re.match(r'^Section (\d+)', b).group(1); start = True
            elif rel >= 4:
                start = True
        else:  # Utah
            if msec and ('is enacted to read' in b or 'Effective Date' in b):
                billsec = msec.group(1); in_chapter = False; start = True
                if 'Effective Date' in b:
                    heading = True
                else:
                    directive = True
            elif re.match(r'^13-72b-\d+ \.', b):
                lawsec = re.match(r'^(13-72b-\d+)', b).group(1); heading = start = True; in_chapter = True
                cap_open = not b.endswith('.')
            elif re.match(r'^(CHAPTER 72b\.|Part \d\. )', b):
                heading = start = True; in_chapter = True
            elif (ENUM.match(b) and not re.search(r'\b(?:Subsection|Section)$', b_prev_saved)) or after_caption:  # D1
                start = True
            elif cur is not None and cur.get('cap_open'):
                start = False
        if start or cur is None:
            if directive:
                part = 'DIRECTIVE'
            elif bill == 'MA_S2630':
                part = 'FRONTIER' if billsec == '2' else 'OTHER'
            elif bill == 'MA_S3228':
                part = 'FRONTIER' if (billsec == '164' and chap == '93M') else 'OTHER'
            elif bill == 'LA_SB474':
                part = 'FRONTIER' if (billsec == '1' and in_chapter) else 'OTHER'
            else:
                part = 'FRONTIER' if (billsec != '14' and in_chapter) else 'OTHER'
            cur = dict(text=b, page=pg, line=ln, section=billsec, artsec=lawsec, part=part,
                       sec_label=(lawsec if part == 'FRONTIER' or lawsec.startswith('c. 29') else 'bill Section %s' % billsec),
                       lines=[(0, pg, ln)], cap_open=cap_open)
            if heading:
                cur['heading'] = True
            pars.append(cur)
            after_caption = heading and not cap_open
        else:
            t = cur['text']
            if t.endswith('-') and re.match(r'[A-Za-z]', b):
                cur['lines'].append((len(t), pg, ln)); cur['text'] = t + b
            else:
                cur['lines'].append((len(t) + 1, pg, ln)); cur['text'] = t + ' ' + b
            if cur.get('cap_open'):
                cur['cap_open'] = not b.endswith('.')
                after_caption = not cur['cap_open']
            else:
                after_caption = False
    for p in pars:
        p.pop('cap_open', None)
    return pars




# ---------- Tennessee SB 2171 as introduced: the Tennessee record's reader (record B2, tools/tn_units.py), copied unchanged ----------
TEXTS = {'sb2171': ('pages/tn_sb2171_print/body.pdf', 'SB2171|HB1898', '010822', 'TN', 'BE IT ENACTED', 'TN SB 2171 as introduced')}
KEY = 'sb2171'
def furn(): 
    _, b, d, _, _, _ = TEXTS[KEY]
    return re.compile(r'^\s*(?:%s|%s|-\s*\d+\s*-)(?:\s+(?:%s|-\s*\d+\s*-))?\s*$' % (b, d, d))
MARKSTART = re.compile(r'^(?:\((?:[a-zA-Z]{1,4}|\d{1,3})\)|SECTION \d+\.|68-107-\d{3}\.)')
LONECODE = re.compile(r'^68-107-(\d{3})\.$')
LONEMARK = re.compile(r'^\((?:[a-zA-Z]{1,4}|\d{1,3})\)$')


def parse_tn(txt):
    raw = open(txt, encoding='utf-8').read().split('\n')
    page, pars, cur, sec, codesec, started = 1, [], None, '', '', False
    prev_body, prev_ind = '', 0
    for i, L in enumerate(raw, 1):
        if '\x0c' in L:
            page += L.count('\x0c'); L = L.replace('\x0c', '')
        if not L.strip() or furn().match(L):
            continue
        if not started:
            if TEXTS[KEY][4] in L:
                started = True
            continue
        ind = len(L) - len(L.lstrip(' '))
        body = re.sub(r'\s+', ' ', L.strip())
        ms = re.match(r'^SECTION (\d+)\.', body)
        if ms:
            sec = ms.group(1); codesec = ''
        mc = LONECODE.match(body)
        prev_ends = prev_body.endswith(('.', ';', ':')) or re.search(r'\b(and|or)$', prev_body) is not None \
            or LONEMARK.match(prev_body) is not None or LONECODE.match(prev_body) is not None
        start = (MARKSTART.match(body) and prev_ends) or (ind > prev_ind and prev_body.endswith(('.', ';', ':'))) or cur is None
        if mc:
            codesec = '68-107-' + mc.group(1)
        lab = ('§ ' + codesec) if (sec == '1' and codesec) else ('bill SECTION %s' % sec)
        part = 'CHAPTER' if sec == '1' else 'OTHER'
        if mc:
            pars.append(dict(text=body, page=page, line=i, heading=True, section=sec, artsec=codesec, part=part, sec_label=lab, lines=[]))
            cur = None
        elif start:
            cur = dict(text=body, page=page, line=i, section=sec, artsec=codesec, part=part, sec_label=lab, lines=[(0, page, i)])
            pars.append(cur)
        else:
            cur['lines'].append((len(cur['text']) + 1, page, i)); cur['text'] = cur['text'] + ' ' + body
        prev_body, prev_ind = body, ind
    # the page of a paragraph is the page its first line stands on (page = form feeds seen + 1)
    return pars



def attach_pars(pars):
    for i, p in enumerate(pars):
        p['ptext'] = p['text']; p['pidx'] = i
    return pars


CL = ['the same words', 'mostly the same words', 'partly', 'its own']
ENACTING = {'LA_SB474': '1', 'MA_S2630': '2', 'MA_S3228': '164'}  # S2: the bill section whose first sentence inserts the chapter (Utah's thirteen
# "Section 13-72b-NNN is enacted to read:" lines place one code section each and stay outside the part, as in both counts)
SWAP_MODE = 'as_written'
UT_SECNUM = re.compile(r'\b13-72b-\d+\b')  # S3
LA_LETTER = re.compile(r'^(?:[A-G]\.\s*)+(?=\S)')  # S4
MA_SEC9 = re.compile(r'^Section \d+, ')  # S4
S3228_PRE = re.compile(r'^(?:Section \d+A\.\s+|\(c 1/2\)\s*)+')  # S4, round 2, S.3228 only


def klass(s):
    return G['klass'](s).replace("New York's own", 'its own')


def count_bill(name, sb):
    base_swaps = list(G['SWAPS'])
    base_norm = G['norm']
    if SWAP_MODE == 'analogous':
        G['SWAPS'].extend(SWAPS_BY_BILL[name]); G['SWAPS'].sort(key=lambda x: -len(x[0]))
    if name == 'UT_HB286S01':
        G['norm'] = lambda text, illinois=False: base_norm(UT_SECNUM.sub(' ', text), illinois)
    base_mark = G['MARK']

    class Mark:  # S4: the program's marker stripper, then Louisiana's letters and Massachusetts' "Section 9,"
        def sub(self, r, s):
            if name == 'MA_S3228':
                s = S3228_PRE.sub('', s.lstrip())
            s = base_mark.sub(r, s)
            if name == 'LA_SB474':
                s = LA_LETTER.sub('', s.lstrip())
            if name in ('MA_S2630', 'MA_S3228'):
                s = MA_SEC9.sub('', s.lstrip())
            return s
    G['MARK'] = Mark()
    try:
        if name == 'TN_SB2171':
            txt = os.path.join(TMP, 'tn_sb2171_layout.txt')
            subprocess.run(['pdftotext', '-layout', PRINTS[name], txt], check=True)
            pars = attach_pars(parse_tn(txt))
            for p in pars:
                p['part'] = 'FRONTIER' if p['part'] == 'CHAPTER' else 'OTHER'
        elif name == 'MA_S3228':
            lines = [x for x in layout_lines(PRINTS[name], 4) if S3228_LINES[0] <= x[1] <= S3228_LINES[1]]
            pars = attach_pars(paragraphs_generic(name, lines))
        else:
            pars = attach_pars(paragraphs_generic(name, layout_lines(PRINTS[name])))
        for p in pars:
            if p['part'] == 'DIRECTIVE' and p['section'] == ENACTING.get(name):
                p['part'] = 'FRONTIER'; p['sec_label'] = 'enacting sentence, bill Section %s' % p['section']
        units = G['make_units'](pars, name)
        if name == 'TN_SB2171':  # the record's furniture test: no page footer inside a unit
            bad = [u for u in units if re.search(r'010822|SB2171|HB1898|(?:^|\s)-\s*\d+\s*-(?:\s|$)', u['text'])]
            assert not bad, [u['text'][:80] for u in bad]
        res = G['best']([u for u in units if u['kind'] == 'UNIT'], sb)
        if name == 'MA_S3228':  # the furniture test of this print: no page mark "N of 337" and no line number left in a unit
            bad = [u for u in units if re.search(r'\bof 337\b|\b3[2-6]\d\d\s+3[2-6]\d\d\b', u['text'])]
            assert not bad, [u['text'][:80] for u in bad]
    finally:
        G['SWAPS'][:] = base_swaps; G['norm'] = base_norm; G['MARK'] = base_mark
    return units, res


def main():
    global G
    global SWAP_MODE
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True)
    ap.add_argument('--swaps', choices=('as_written', 'analogous'), default='as_written'); a = ap.parse_args()
    SWAP_MODE = a.swaps
    out = os.path.abspath(a.out); root = os.path.join(out, 'overlap_root')
    os.makedirs(os.path.join(root, 'pages', 'ca_official_bulk_prints'), exist_ok=True)
    shutil.copyfile(os.path.join(PACK, 'pages', 'california', 'CA-SB53-2025-CHP.xml'),
                    os.path.join(root, 'pages', 'ca_official_bulk_prints', 'CA-SB53-2025-CHP.xml'))
    global TMP
    TMP = os.path.join(out, 'texts'); os.makedirs(TMP, exist_ok=True)
    G = load_program(root)
    sb = [u for u in G['parse_sb53']() if u['kind'] == 'UNIT']
    assert len(sb) == 207, len(sb)
    sb5 = set()
    for u in sb:
        w = u['words']; sb5.update(tuple(w[i:i + 5]) for i in range(len(w) - 4))
    rows, m2rows = [], []
    kept = {}
    for name in PRINTS:
        units, res = count_bill(name, sb)
        kept[name] = units
        with open(os.path.join(out, 'units_%s.tsv' % name), 'w', encoding='utf-8') as f:
            f.write('uid\tkind\tpart\tsection\tpdf_page\tline\tn_words\ttext\n')
            for u in units:
                f.write('\t'.join(str(x) for x in (u['uid'], u['kind'], u['part'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'])) + '\n')
        with open(os.path.join(out, 'overlap_%s_against_sb53.tsv' % name), 'w', encoding='utf-8') as f:
            f.write('uid\tpart\tsection\tpdf_page\tline\tn_words\tunit\tbest_sb53_uid\tsb53_section\tsb53_unit\tshare_pct\tclass\n')
            for u, t, s in res:
                f.write('\t'.join(str(x) for x in (u['uid'], u['part'], u['sec_label'], u['page'], u['line'], len(u['words']),
                                                   u['text'], t['uid'], t['sec_label'], t['text'], '%.1f' % (s * 100), klass(s))) + '\n')
        for part in ('FRONTIER', 'WHOLE BILL'):
            r = [x for x in res if x[0]['part'] == part or (part == 'WHOLE BILL' and x[0]['part'] in ('FRONTIER', 'DIRECTIVE', 'OTHER'))]
            c = {k: 0 for k in CL}; w = {k: 0 for k in CL}
            for u, t, s in r:
                c[klass(s)] += 1; w[klass(s)] += len(u['words'])
            rows.append((name, part, c[CL[0]], c[CL[1]], c[CL[2]], c[CL[3]], len(r), w[CL[0]], w[CL[1]], w[CL[2]], w[CL[3]], sum(w.values())))
            us = [x[0] for x in r]; n = k = wds = 0
            for u in us:
                ww = u['words']; wds += len(ww)
                for i in range(len(ww) - 4):
                    n += 1; k += tuple(ww[i:i + 5]) in sb5
            m2rows.append((name, part, wds, n, k, '%.1f' % (100 * k / n if n else 0)))
        stray = [x for x in res if x[0]['part'] not in ('FRONTIER', 'DIRECTIVE', 'OTHER')]
        assert not stray, name
    # round 2: S.3228's chapter 93M against S. 2630's frontier part, the same measure (MA_S2630's units as targets)
    tgt = [u for u in kept['MA_S2630'] if u['kind'] == 'UNIT' and u['part'] == 'FRONTIER']
    src = [u for u in kept['MA_S3228'] if u['kind'] == 'UNIT' and u['part'] == 'FRONTIER']
    r2 = G['best'](src, tgt)
    with open(os.path.join(out, 'overlap_MA_S3228_against_MA_S2630.tsv'), 'w', encoding='utf-8') as f:
        f.write('uid\tsection\tpdf_page\tline\tn_words\tunit\tbest_S2630_uid\tS2630_section\tS2630_unit\tshare_pct\tclass\n')
        for u, t, s in r2:
            f.write('\t'.join(str(x) for x in (u['uid'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'], t['uid'],
                                               t['sec_label'], t['text'], '%.1f' % (s * 100), klass(s))) + '\n')
    c = {k: 0 for k in CL}; w = {k: 0 for k in CL}
    for u, t, s in r2:
        c[klass(s)] += 1; w[klass(s)] += len(u['words'])
    rows.append(('MA_S3228', 'FRONTIER against MA_S2630 FRONTIER', c[CL[0]], c[CL[1]], c[CL[2]], c[CL[3]], len(r2),
                 w[CL[0]], w[CL[1]], w[CL[2]], w[CL[3]], sum(w.values())))
    with open(os.path.join(out, 'COUNTS_THIS_ENTRY.tsv'), 'w', encoding='utf-8') as f:
        f.write('bill\tpart\tthe_same_words\tmostly\tpartly\tits_own\ttotal_units\twords_same\twords_mostly\twords_partly\twords_own\twords_total\n')
        for r in rows: f.write('\t'.join(str(x) for x in r) + '\n')
    with open(os.path.join(out, 'SECOND_MEASURE_THIS_ENTRY.tsv'), 'w', encoding='utf-8') as f:
        f.write('bill\tpart\twords\t5grams\t5grams_in_SB53\tshare_pct\n')
        for r in m2rows: f.write('\t'.join(str(x) for x in r) + '\n')
    rself = G['best'](sb, sb)
    rnd = random.Random(20261219); shuf = []
    for u in sb:
        ww = list(u['words']); rnd.shuffle(ww); shuf.append(dict(u, words=ww))
    rsh = G['best'](shuf, sb)
    with open(os.path.join(out, 'CONTROLS.txt'), 'w') as f:
        mn = min(s for _, _, s in rself)
        f.write('SB53 self: minimum share %.3f (must be 1.000): %s\n' % (mn, 'PASS' if mn == 1.0 else 'FAIL'))
        n90 = sum(1 for _, _, s in rsh if s >= 0.9); med = statistics.median([s for _, _, s in rsh])
        f.write('SB53 shuffled: units >=90%% = %d (must be 0), median %.3f (must be 0): %s\n' % (n90, med, 'PASS' if n90 == 0 and med == 0 else 'FAIL'))
    print('count written:', out)


G = None; TMP = None
main()
