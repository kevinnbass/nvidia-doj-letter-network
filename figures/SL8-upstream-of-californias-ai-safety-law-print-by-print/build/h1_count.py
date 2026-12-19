#!/usr/bin/env python3
"""h1_count.py: SB 53 print by print against the documents dated before it, by OVERLAP_RULE.md (unchanged).
Usage: python3 -I -B build/h1_count.py --out <folder> --scratch <folder>
It uses the functions of the record's overlap.py (the copy in this folder, byte-identical; its last line `main()` is not
run) and adds only: (1) a reader for each print of SB 53 that is parse_sb53 with the file path as an argument and with
the XML processing instructions removed first (they hold the DELETED matter of an amended print and the editor's
insertion marks; they are not text of the print); (2) readers for the framework's points, the report's sentences and
SB 1047 enrolled; (3) the tables of task H1."""
import argparse, csv, hashlib, html, os, random, re, statistics, subprocess, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
# pack edit: the record's folder lines replaced by the pack's own files (env H1_PACK, H1_SOURCES, H1_S5856_FLAT)
_K = os.environ['H1_PACK']
PRINTS_DIR = _K + '/pages/california/sb53'
FRAMEWORK_PDF = os.environ['H1_SOURCES'] + '/pages/anthropic_framework_20250707/body.pdf'  # a company document, kept outside the entry
REPORT_PDF = _K + '/pages/california/california_report_on_frontier_ai_policy_20250617.pdf'
SB1047 = _K + '/pages/california/CA-SB1047-2024-ENR.xml'
CHP = PRINTS_DIR + '/PRINT__2025-09-29__Chaptered__version_90.xml'
S5856 = os.environ['H1_S5856_FLAT']  # build/flatten_bill.py of pages/federal/BILLS-119s5856is.xml
PACK_UNITS = _K + '/tables/units_sb53_of_the_posted_entry.tsv'
FRAMEWORK_DATE, REPORT_DATE, SB1047_DATE = '2025-07-07', '2025-06-17', '2024-09-03'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def load_overlap(root, tmpout):
    src = open(os.path.join(HERE, 'overlap.py'), encoding='utf-8').read()
    assert src.rstrip().endswith('\nmain()'), 'overlap.py copy does not end with main()'
    os.environ['OVERLAP_ROOT'] = root
    argv = sys.argv
    sys.argv = ['overlap.py', tmpout]
    g = {'__name__': 'overlap_functions'}
    exec(compile(src.rstrip()[:-len('main()')], 'overlap.py', 'exec'), g)
    sys.argv = argv
    return g


def klass(s):  # the rule's thresholds (section 5); "New York's own" read as "its own"
    return 'the same words' if s >= 0.9 else 'mostly' if s >= 0.5 else 'partly' if s >= 0.2 else 'its own'


CLASSES = ['the same words', 'mostly', 'partly', 'its own']


def parse_print(g, path, name):
    """parse_sb53 of the record, with the file path as argument and processing instructions removed first."""
    s = open(path, encoding='utf-8').read()
    s = s[s.find('<caml:Bill '):]
    n_pi = len(re.findall(r'<\?xm-', s))
    s = re.sub(r'<\?xm-.*?\?>', '', s, flags=re.S)
    assert '<?' not in s, 'a processing instruction survived in ' + path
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
    return g['make_units'](pars, name), n_pi


def parse_framework(g, txt):
    """The framework's lettered and numbered points. A point's caption (the words up to its first period, where more
    follows in the point: II.A, II.B, II.C) is a HEADING, as rule A1 does for section captions; roman-numeral titles are
    HEADINGS. Each sentence of a point is a unit (rule 2.2); units of under four words are HEADINGS (rule 2.4)."""
    pts, cur, ids, page = [], None, ['', '', ''], 1
    for L in txt.replace('\u200b', '').split('\n'):
        if '\x0c' in L:
            page += L.count('\x0c'); L = L.replace('\x0c', '')
        if not L.strip() or re.fullmatch(r'\s*\d+\s*', L) or 'Proposed Frontier Model Transparency Framework' in L:
            continue
        mr = re.match(r'^\s*(IV|I{1,3})\.\s+(.*)$', L)
        ml = re.match(r'^\s*([A-D])\.\s+(.*)$', L)
        mn = re.match(r'^\s*(\d)\.\s+(.*)$', L)
        if mr:
            ids = [mr.group(1), '', '']; cur = dict(pid=ids[0], text=mr.group(2).strip(), roman=True, page=page); pts.append(cur)
        elif ml:
            ids = [ids[0], ml.group(1), '']; cur = dict(pid='.'.join(ids[:2]), text=ml.group(2).strip(), roman=False, page=page); pts.append(cur)
        elif mn:
            ids[2] = mn.group(1); cur = dict(pid='.'.join(ids), text=mn.group(2).strip(), roman=False, page=page); pts.append(cur)
        else:
            t = cur['text']
            cur['text'] = (t[:-1] if t.endswith('-') else t + ' ') + L.strip()
    units = []
    for p in pts:
        t = re.sub(r'\s+', ' ', p['text']).strip()
        if p['roman']:
            units.append(dict(pid=p['pid'], kind='HEADING', text=t, words=g['norm'](t), page=p['page'])); continue
        sents = [x for _, x in g['split_sentences'](t)]
        cap = sents[0]
        capw = cap.split()
        is_caption = len(capw) <= 8 and all(x[0].isupper() for x in capw if len(x) >= 4)
        if is_caption:  # round 1 fix: only a short Title-Case phrase is a caption (II.A, II.B, II.C)
            units.append(dict(pid=p['pid'], kind='HEADING', text=cap.strip(), words=g['norm'](cap), page=p['page']))
            sents = sents[1:]
        for x in sents:
            w = g['norm'](x)
            units.append(dict(pid=p['pid'], kind='UNIT' if len(w) >= 4 else 'HEADING', text=x.strip(), words=w, page=p['page']))
    n = 0
    for u in units:
        if u['kind'] == 'UNIT':
            n += 1; u['uid'] = 'FW-%02d' % n
        else:
            u['uid'] = ''
        u['sec_label'] = u['pid']
    return units, pts


RUNNING = {'The California Report on Frontier AI Policy', 'Joint California Policy Working Group on AI Frontier Models'}


def parse_report(g, txt, keep_citations=False):
    """The report's sentences. Page furniture removed: the running heads (the two lines in RUNNING standing alone on a
    line) and the bare page numbers. Bracketed reference numbers ("[27]", "[e.g., 79]") are removed unless
    keep_citations. The text is read as one stream (pdftotext without -layout); sentences by rule 2.2."""
    stream, marks = [], []
    pos = 0
    for pi, page in enumerate(txt.split('\x0c'), 1):
        for L in page.split('\n'):
            s = L.strip()
            if not s or s in RUNNING or re.fullmatch(r'\d{1,3}', s):
                continue
            marks.append((pos, pi))
            if stream and stream[-1].endswith('-') and re.match(r'[a-z]', s):
                stream[-1] = stream[-1][:-1]; seg = s
            else:
                seg = ' ' + s if stream else s
            stream.append(seg); pos += len(seg)
    full = ''.join(stream)
    if not keep_citations:
        # keep offsets: replace by spaces of the same length
        full = re.sub(r'\[[^\]\n]{1,60}\]', lambda m: ' ' * len(m.group(0)), full)
    units, n = [], 0
    import bisect
    starts = [m[0] for m in marks]
    for off, sent in g['split_sentences'](full):
        stripped = g['MARK'].sub('', sent)
        w = g['norm'](stripped)
        k = bisect.bisect_right(starts, off) - 1
        page = marks[max(k, 0)][1]
        kind = 'UNIT' if len(w) >= 4 else 'HEADING'
        u = dict(kind=kind, text=re.sub(r'\s+', ' ', stripped).strip(), words=w, page=page, sec_label='pdf p. %d' % page)
        if kind == 'UNIT':
            n += 1; u['uid'] = 'RPT-%04d' % n
        else:
            u['uid'] = ''
        units.append(u)
    return units


def best1(g, u, tg):
    bs, bt = -1, None
    for t, gr, j in tg:
        s = g['share'](u['words'], gr, j)
        if s > bs:
            bs, bt = s, t
    return bs, bt


def prep(g, targets):
    return [(t, g['grams'](t['words']), ' ' + ' '.join(t['words']) + ' ') for t in targets]


def write_tsv(path, header, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_MINIMAL)
        w.writerow(header)
        for r in rows:
            w.writerow(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--scratch', required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True); os.makedirs(out + '/units', exist_ok=True)
    root = os.path.join(os.path.abspath(a.scratch), 'overlap_root')
    for d in ('pages/ca_official_bulk_prints', 'record_A0_map/helper_1/flat', 'texts', 'tmpout'):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    shutil.copyfile(CHP, root + '/pages/ca_official_bulk_prints/CA-SB53-2025-CHP.xml')
    shutil.copyfile(S5856, root + '/record_A0_map/helper_1/flat/BILLS-119s5856is.txt')
    g = load_overlap(root, root + '/tmpout')
    log = []

    # ---- the prints, from SOURCE.tsv
    prints = []
    for r in csv.DictReader(open(PRINTS_DIR + '/SOURCE.tsv', encoding='utf-8'), delimiter='\t'):
        if r['file'].startswith('PRINT__'):
            p = PRINTS_DIR + '/' + r['file']
            assert sha(p) == r['sha256'], 'sha256 differs: ' + p
            kind = r['what'].replace('print: ', '')
            prints.append(dict(file=r['file'], date=r['date'], kind=kind, sha=r['sha256'], path=p,
                               vnum=re.search(r'version_(\d+)', r['file']).group(1), member=r['member']))
    prints.sort(key=lambda x: (x['date'], -int(x['vnum'])))
    for i, p in enumerate(prints, 1):
        p['label'] = 'P%02d' % i
        units, npi = parse_print(g, p['path'], p['label'])
        p['all'] = units; p['units'] = [u for u in units if u['kind'] == 'UNIT']; p['n_pi'] = npi
        s = open(p['path'], encoding='utf-8').read()
        title = re.search(r'<caml:Title>(.*?)</caml:Title>', s, re.S)
        p['title'] = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', title.group(1)))).strip() if title else ''
        subj = re.search(r'<caml:Subject>(.*?)</caml:Subject>', s, re.S)
        p['subject'] = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', subj.group(1)))).strip() if subj else ''
        body = re.sub(r'<\?xm-.*?\?>', '', s[s.find('<caml:Bill '):], flags=re.S)
        p['nums'] = [x.strip() for x in re.findall(r'<caml:Num>(.*?)</caml:Num>', body, re.S)]
        heads = re.findall(r'<caml:LawHeadingText>(.*?)</caml:LawHeadingText>', body, re.S)
        p['heads'] = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', h))).strip() for h in heads]
        p['words'] = sum(len(u['words']) for u in p['units'])
    chp = prints[-1]
    assert chp['kind'] == 'Chaptered'

    # ---- control 0: my reader of the chaptered print equals the record's parse_sb53 and the pack's units_sb53.tsv
    rec = [u for u in g['parse_sb53']() if u['kind'] == 'UNIT']
    pack = [r for r in csv.DictReader(open(PACK_UNITS, encoding='utf-8'), delimiter='\t')]
    c0a = [u['text'] for u in rec] == [u['text'] for u in chp['units']]
    c0b = [r['text'] for r in pack] == [u['text'] for u in chp['units']]
    log.append('C0 chaptered units: %d; same texts as the record parse_sb53: %s; same as the pack units_sb53.tsv (%d rows): %s'
               % (len(chp['units']), c0a, len(pack), c0b))
    # control 0b: the processing-instruction removal matters (a print read without it would keep deleted matter)
    log.append('C0b processing instructions removed per print: ' + ', '.join('%s %d' % (p['label'], p['n_pi']) for p in prints))
    # relabel chaptered uids to the pack's (SB53-nnnn) for readers
    for u, r in zip(chp['units'], pack):
        u['law_uid'] = r['uid']

    # ---- documents
    fw_txt_path = out + '/texts_framework_layout.txt'
    subprocess.run(['pdftotext', '-layout', FRAMEWORK_PDF, fw_txt_path], check=True)
    fw_all, fw_points = parse_framework(g, open(fw_txt_path, encoding='utf-8').read())
    fw = [u for u in fw_all if u['kind'] == 'UNIT']
    rp_txt_path = os.path.join(root, 'texts', 'report_raw.txt')
    subprocess.run(['pdftotext', REPORT_PDF, rp_txt_path], check=True)
    rp_txt = open(rp_txt_path, encoding='utf-8').read()
    rp_all = parse_report(g, rp_txt)
    rp = [u for u in rp_all if u['kind'] == 'UNIT']
    rp_all_c = parse_report(g, rp_txt, keep_citations=True)
    rp_c = [u for u in rp_all_c if u['kind'] == 'UNIT']
    sb1047_all, _ = parse_print(g, SB1047, 'SB1047')
    sb1047 = [u for u in sb1047_all if u['kind'] == 'UNIT']
    fed = [u for u in g['parse_s5856']() if u['kind'] == 'UNIT']
    docs = [('framework', 'Anthropic, Proposed Frontier Model Transparency Framework (page dated Jul 7, 2025)', FRAMEWORK_DATE, fw),
            ('report', 'The California Report on Frontier AI Policy (Jun 17, 2025)', REPORT_DATE, rp),
            ('sb1047', 'SB 1047 as enrolled (Sep 3, 2024)', SB1047_DATE, sb1047),
            ('control_s5856', 'CONTROL: S. 5856 (introduced later than SB 53)', 'later', fed)]

    # units files
    def dump_units(path, units, extra=()):
        write_tsv(path, ['uid', 'kind', 'section_or_point', 'page', 'n_words', 'text'],
                  [(u['uid'], u['kind'], u.get('sec_label', ''), u.get('page', ''), len(u['words']), u['text']) for u in units])
    for p in prints:
        dump_units(out + '/units/units_%s_%s_%s.tsv' % (p['label'], p['date'], p['kind'].replace(' ', '_')), p['all'])
    dump_units(out + '/units/units_framework.tsv', fw_all)
    dump_units(out + '/units/units_report.tsv', rp_all)
    dump_units(out + '/units/units_sb1047_enrolled.tsv', sb1047_all)
    dump_units(out + '/units/units_control_s5856.tsv', [u for u in g['parse_s5856']()])

    # ---- 1. PRINTS.tsv
    rows = []
    for p in prints:
        rows.append((p['label'], p['date'], p['kind'], 'version ' + p['vnum'], p['file'], p['sha'], len(p['units']),
                     p['words'], len([u for u in p['units'] if u['part'] == 'FINDINGS']), p['subject'],
                     ' | '.join(n for n in p['nums'] if n.startswith('SEC')), ' | '.join(p['heads']), p['title']))
    write_tsv(out + '/PRINTS.tsv', ['print', 'date', 'kind_as_the_legislature_names_it', 'version', 'file', 'sha256',
                                    'units', 'words_in_units', 'units_in_SECTION_1', 'subject_line', 'bill_sections',
                                    'law_headings', 'title'], rows)

    # ---- 2. FIRST_PRINT.tsv
    tg_prints = [prep(g, p['units']) for p in prints]
    tg_docs = {k: prep(g, us) for k, _, _, us in docs}
    first_rows, firsts = [], []
    for u in chp['units']:
        shares = [best1(g, u, tg)[0] for tg in tg_prints]
        fs = next(i for i, s in enumerate(shares) if s >= 0.9)
        fm = next(i for i, s in enumerate(shares) if s >= 0.5)
        dsh = {}
        for k, _, _, _ in docs:
            s, t = best1(g, u, tg_docs[k]); dsh[k] = (s, t)
        firsts.append((u, fs, fm, shares, dsh))
        first_rows.append((u['law_uid'], u['part'], u['sec_label'], len(u['words']), u['text'],
                           prints[fs]['label'], prints[fs]['date'], prints[fs]['kind'],
                           prints[fm]['label'], prints[fm]['date'], prints[fm]['kind'],
                           ' '.join('%s:%.0f' % (prints[i]['label'], s * 100) for i, s in enumerate(shares)),
                           '%.1f' % (dsh['sb1047'][0] * 100), dsh['sb1047'][1]['uid'],
                           '%.1f' % (dsh['report'][0] * 100), dsh['report'][1]['uid'],
                           '%.1f' % (dsh['framework'][0] * 100), dsh['framework'][1]['uid'],
                           '%.1f' % (dsh['control_s5856'][0] * 100)))
    write_tsv(out + '/FIRST_PRINT.tsv',
              ['law_unit', 'part', 'section', 'n_words', 'text', 'first_print_the_same_words', 'its_date', 'its_kind',
               'first_print_mostly_or_better', 'its_date', 'its_kind', 'share_pct_in_each_print',
               'best_share_pct_in_sb1047_enrolled', 'sb1047_unit', 'best_share_pct_in_report', 'report_unit',
               'best_share_pct_in_framework', 'framework_unit', 'best_share_pct_in_control_s5856'], first_rows)

    # ---- FIRST_PRINT_COUNTS.tsv
    crow = []
    tot_u = len(firsts); tot_w = sum(len(u['words']) for u, *_ in firsts)
    for i, p in enumerate(prints):
        su = [x for x in firsts if x[1] == i]; mu = [x for x in firsts if x[2] == i]
        crow.append(('by print', p['label'], p['date'], p['kind'], len(su), sum(len(x[0]['words']) for x in su),
                     len(mu), sum(len(x[0]['words']) for x in mu)))
    cuts = [('before 2025-06-17 (the report)', lambda d: d < REPORT_DATE),
            ('on or after 2025-06-17 and before 2025-07-07', lambda d: REPORT_DATE <= d < FRAMEWORK_DATE),
            ('on or after 2025-07-07 (the framework page)', lambda d: d >= FRAMEWORK_DATE)]
    for name, f in cuts:
        idx = [i for i, p in enumerate(prints) if f(p['date'])]
        su = [x for x in firsts if x[1] in idx]; mu = [x for x in firsts if x[2] in idx]
        crow.append(('date cut', name, ' '.join(prints[i]['label'] for i in idx) or 'no print dated in this window', '',
                     len(su), sum(len(x[0]['words']) for x in su), len(mu), sum(len(x[0]['words']) for x in mu)))
    crow.append(('total', 'all units of the chaptered law', '', '', tot_u, tot_w, tot_u, tot_w))
    # by part
    for part in ('FINDINGS', 'OPERATIVE'):
        for name, f in cuts:
            idx = [i for i, p in enumerate(prints) if f(p['date'])]
            su = [x for x in firsts if x[1] in idx and x[0]['part'] == part]
            crow.append(('date cut, %s only' % ('SECTION 1 findings' if part == 'FINDINGS' else 'operative sections'), name, '', '',
                         len(su), sum(len(x[0]['words']) for x in su), '', ''))
        crow.append(('total, %s' % part, '', '', '', len([x for x in firsts if x[0]['part'] == part]), '', '', ''))
    # stood the same words in a print before Jun 17 AND are still the same words in every later print?
    write_tsv(out + '/FIRST_PRINT_COUNTS.tsv', ['row', 'print_or_cut', 'date_or_prints', 'kind',
                                                 'units_first_the_same_words', 'their_words', 'units_first_mostly_or_better', 'their_words'], crow)

    # ---- 3. SHARES_BY_PRINT.tsv
    srow, pairs = [], []
    for p in prints:
        for k, desc, ddate, dus in docs:
            res = []
            for u in p['units']:
                s, t = best1(g, u, tg_docs[k]); res.append((u, t, s))
                if s >= 0.5 and k in ('framework', 'report'):
                    pairs.append((k, p['label'], p['date'], u, t, s))
            c = {kk: 0 for kk in CLASSES}
            for _, _, s in res:
                c[klass(s)] += 1
            before = 'yes' if ddate != 'later' and ddate < p['date'] else ('same day' if ddate == p['date'] else 'no')
            srow.append((p['label'], p['date'], p['kind'], k, ddate, before, len(res), c['the same words'], c['mostly'],
                         c['partly'], c['its own'], sum(1 for _, _, s in res if s >= 0.8),
                         '%.1f' % (statistics.median([s for _, _, s in res]) * 100) if res else ''))
    # controls on the chaptered print
    rself = [best1(g, u, tg_prints[-1])[0] for u in chp['units']]
    rnd = random.Random(20261219)
    shuf = []
    for u in chp['units']:
        w = list(u['words']); rnd.shuffle(w); shuf.append(dict(u, words=w))
    rsh = [best1(g, u, tg_prints[-1])[0] for u in shuf]
    for name, xs in (('CONTROL chaptered vs itself', rself), ('CONTROL chaptered shuffled vs chaptered', rsh)):
        c = {kk: 0 for kk in CLASSES}
        for s in xs:
            c[klass(s)] += 1
        srow.append((chp['label'], chp['date'], chp['kind'], name, '', '', len(xs), c['the same words'], c['mostly'],
                     c['partly'], c['its own'], sum(1 for s in xs if s >= 0.8), '%.1f' % (statistics.median(xs) * 100)))
    # sensitivity: report with bracketed citations kept
    tg_rc = prep(g, rp_c)
    for p in (prints[0], prints[3], prints[4], chp):
        xs = [best1(g, u, tg_rc)[0] for u in p['units']]
        c = {kk: 0 for kk in CLASSES}
        for s in xs:
            c[klass(s)] += 1
        srow.append((p['label'], p['date'], p['kind'], 'SENSITIVITY report with bracketed citations kept', REPORT_DATE, '',
                     len(xs), c['the same words'], c['mostly'], c['partly'], c['its own'], sum(1 for s in xs if s >= 0.8),
                     '%.1f' % (statistics.median(xs) * 100)))
    # reverse: the framework's units against the chaptered law
    tg_chp = tg_prints[-1]
    rev_rows, revc = [], {kk: 0 for kk in CLASSES}
    for u in fw:
        s, t = best1(g, u, tg_chp)
        revc[klass(s)] += 1
        rev_rows.append((u['uid'], u['pid'], u['page'], len(u['words']), u['text'], t['law_uid'], t['sec_label'], t['text'],
                         '%.1f' % (s * 100), klass(s)))
    srow.append(('REVERSE', '', '', 'framework units against the chaptered law', '', '', len(fw), revc['the same words'],
                 revc['mostly'], revc['partly'], revc['its own'], '', ''))
    # reverse per print for the framework too
    for i, p in enumerate(prints):
        c = {kk: 0 for kk in CLASSES}
        for u in fw:
            c[klass(best1(g, u, tg_prints[i])[0])] += 1
        srow.append(('REVERSE', p['date'], p['kind'], 'framework units against %s' % p['label'], '', '', len(fw),
                     c['the same words'], c['mostly'], c['partly'], c['its own'], '', ''))
    write_tsv(out + '/SHARES_BY_PRINT.tsv', ['print', 'date', 'kind', 'against', 'document_date', 'document_dated_before_the_print',
                                             'print_units', 'the_same_words_ge90', 'mostly_50_90', 'partly_20_50', 'its_own_lt20',
                                             'share_ge80', 'median_share_pct'], srow)
    write_tsv(out + '/FRAMEWORK_POINTS_AGAINST_THE_LAW.tsv', ['framework_unit', 'point', 'pdf_page', 'n_words', 'framework_text',
                                                               'best_law_unit', 'law_section', 'law_text', 'share_pct', 'class'], rev_rows)
    # distinct pairs with the framework and report (share >= 50%) across prints
    seen, prow = {}, []
    for k, pl, pd, u, t, s in pairs:
        key = (k, ' '.join(u['words']), t['uid'])
        if key in seen:
            seen[key][1].append(pl); continue
        seen[key] = (len(prow), [pl])
        prow.append([k, pl, pd, u['sec_label'], u['text'], t['uid'], t.get('sec_label', ''), t.get('page', ''), t['text'],
                     '%.1f' % (s * 100), klass(s)])
    for key, (i, pls) in seen.items():
        prow[i].append(' '.join(pls))
    write_tsv(out + '/PAIRS_WITH_FRAMEWORK_AND_REPORT.tsv', ['document', 'first_print_with_pair', 'its_date', 'print_section',
                                                              'print_text', 'doc_unit', 'doc_point_or_page', 'doc_page', 'doc_text',
                                                              'share_pct', 'class', 'prints_holding_this_pair'], prow)

    # ---- 4. SECOND_MEASURE.tsv: share of each print's five-word sequences (within units, counted with repeats)
    #      found anywhere in each document (its units' words read as one stream, headings included)
    def stream5(units):
        w = []
        for u in units:
            w.extend(u['words'])
        return {tuple(w[i:i + 5]) for i in range(len(w) - 4)}
    d5 = {'framework': stream5(fw_all), 'report': stream5(rp_all), 'sb1047': stream5(sb1047_all),
          'control_s5856': stream5(g['parse_s5856']())}
    mrow = []
    for p in prints:
        seqs = [tuple(u['words'][i:i + 5]) for u in p['units'] for i in range(len(u['words']) - 4)]
        for k in ('framework', 'report', 'sb1047', 'control_s5856'):
            hit = sum(1 for x in seqs if x in d5[k])
            mrow.append((p['label'], p['date'], p['kind'], k, p['words'], len(seqs), hit, '%.1f' % (100 * hit / len(seqs)) if seqs else ''))
    # control: chaptered against itself, and a planted control (each unit's words reversed)
    seqs = [tuple(u['words'][i:i + 5]) for u in chp['units'] for i in range(len(u['words']) - 4)]
    me = stream5(chp['all'])
    mrow.append((chp['label'], chp['date'], chp['kind'], 'CONTROL itself', chp['words'], len(seqs), sum(1 for x in seqs if x in me), ''))
    rseqs = [tuple(list(reversed(u['words']))[i:i + 5]) for u in chp['units'] for i in range(len(u['words']) - 4)]
    mrow.append((chp['label'], chp['date'], chp['kind'], 'CONTROL reversed words vs itself', chp['words'], len(rseqs),
                 sum(1 for x in rseqs if x in me), ''))
    for r in mrow[-2:]:
        pass
    write_tsv(out + '/SECOND_MEASURE.tsv', ['print', 'date', 'kind', 'against', 'words', 'five_word_sequences',
                                            'found_in_document', 'share_pct'], mrow)

    # ---- controls verdict
    selfmin = min(rself)
    log.append('C1 chaptered vs itself: minimum share %.3f (must be 1.000): %s' % (selfmin, 'PASS' if selfmin == 1.0 else 'FAIL'))
    log.append('C2 chaptered shuffled: units >=90%% = %d (must be 0), median %.3f (must be 0): %s' % (
        sum(1 for s in rsh if s >= 0.9), statistics.median(rsh), 'PASS' if sum(1 for s in rsh if s >= 0.9) == 0 and statistics.median(rsh) == 0 else 'FAIL'))
    fedmed = statistics.median([best1(g, u, tg_chp)[0] for u in fed])
    log.append('C3 S. 5856 against the chaptered print: median %.3f (must be under 0.10): %s' % (fedmed, 'PASS' if fedmed < 0.10 else 'FAIL'))
    log.append('C4 every chaptered unit has a first print (the chaptered print itself at most): %s' % (len(firsts) == len(chp['units'])))
    log.append('units: framework %d (points %d), report %d (with citations kept %d), SB 1047 enrolled %d, S. 5856 %d' % (
        len(fw), len(fw_points), len(rp), len(rp_c), len(sb1047), len(fed)))
    log.append('inputs sha256: framework %s report %s sb1047 %s s5856 %s chaptered %s' % (
        sha(FRAMEWORK_PDF), sha(REPORT_PDF), sha(SB1047), sha(S5856), sha(CHP)))
    log.append('copies sha256: overlap.py %s' % sha(os.path.join(HERE, 'overlap.py')))
    open(out + '/CONTROLS_AND_LOG.txt', 'w').write('\n'.join(log) + '\n')
    print('\n'.join(log))


main()
