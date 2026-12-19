#!/usr/bin/env python3
"""make_tables.py: makes the tables of this entry from the official bill XML under pages/, the two readers' tables under
record/, and the saved company copies kept outside the entry.
  python3 -I -B tools/make_tables.py --sources <folder holding pages/essays/... and pages/anthropic/...>
Each count is made twice (count A: a regular expression; count B: the letters alone) and each run of the whole table is made
twice and compared; every search has a control that hits and a planted term that does not. The tool stops on any miss."""
import argparse, csv, datetime, glob, hashlib, json, os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'tools'))
import textlib as T  # noqa: E402

csv.field_size_limit(10 ** 9)
AB1 = 'pages/ca_202720280AB1_from_bulk_2027/PRINT__2026-12-07__Introduced__version_99.xml'
SB27 = 'pages/ca_202720280SB27_from_bulk_2027/PRINT__2026-12-07__Introduced__version_99.xml'
SB53 = 'pages/CA-SB53-2025-CHP.xml'
PLANTED_TERM = re.compile(r'embedded\s+inspectorates?\b', re.I)
CONTROL_TERM = re.compile(r'\bfrontier\b', re.I)


KIND_RULES = (  # XPCO-RC-023: how an ask is met, judged from the source's own verb, by script
    (r'^(Remov|Eliminat|Strik|Delet|Drop)', 'a thing left out'),
    (r'^(Increas|Decreas|Reduc|Narrow|Extend|Chang)|\bis limited to\b', 'a thing changed'),
    (r'\bshould be required\b|\bshould have\b|\bimpose\b|\bdirect a\b|^(Introduc|Add|Requir|Creat)', 'a thing put in'),
)


def kind_of(sentence):
    for pat, k in KIND_RULES:
        if re.search(pat, sentence.strip()):
            return k
    return 'not classed by these verb rules'


def rd(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def wr(p, rows, cols):
    with open(os.path.join(H, p), 'w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r.get(c, '')).replace('\t', ' ').replace('\n', ' ') for c in cols) + '\n')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def company_text(src):
    if src.endswith('.pdf'):
        return T.flat_pdf(src)
    if src.endswith('.html'):
        return T.flat_html(src)
    return open(src, encoding='utf-8').read()


def term_table(docs, src):
    rows = []
    for part, label, path, date in (('whole print', 'California SB 53 as chaptered (the 2025 law)', SB53, 'approved 2025-09-29'),
                                    ('whole print', 'AB 1 as introduced', AB1, '2026-12-07'),
                                    ('digest only', 'AB 1 as introduced', AB1, '2026-12-07'),
                                    ('bill text only', 'AB 1 as introduced', AB1, '2026-12-07'),
                                    ('whole print', 'SB 27 as introduced', SB27, '2026-12-07'),
                                    ('digest only', 'SB 27 as introduced', SB27, '2026-12-07'),
                                    ('bill text only', 'SB 27 as introduced', SB27, '2026-12-07')):
        t = T.flat_xml(os.path.join(H, path), {'whole print': 'whole', 'digest only': 'digest', 'bill text only': 'bill'}[part])
        rows.append({'document': label, 'part_counted': part, 'date_as_printed': date, 'in_entry': 'yes: ' + path,
                     'sha256': sha(os.path.join(H, path)), 'count_a': T.count_a(t), 'count_b': T.count_b(t),
                     'control_frontier': T.count_a(t, CONTROL_TERM), 'planted_embedded_inspectorate': T.count_a(t, PLANTED_TERM)})
    for d in docs:
        if d['is_anthropic'] != 'yes':
            continue
        p = os.path.join(src, d['kept_outside_the_entry_as'])
        if sha(p) != d['sha256']:
            raise SystemExit('sha256 differs: ' + p)
        t = company_text(p)
        part = {'.pdf': 'text layer (pdftotext)', '.html': 'visible text (script and style left out)'}[os.path.splitext(p)[1]]
        rows.append({'document': d['title'], 'part_counted': part, 'date_as_printed': d['date_as_printed'],
                     'in_entry': 'no (a company document: kept outside the entry; address in record/company_documents.tsv)',
                     'sha256': d['sha256'], 'count_a': T.count_a(t), 'count_b': T.count_b(t),
                     'control_frontier': T.count_a(t, CONTROL_TERM), 'planted_embedded_inspectorate': T.count_a(t, PLANTED_TERM)})
    for r in rows:
        if r['count_a'] != r['count_b']:
            raise SystemExit('count A and count B differ: ' + r['document'])
        if r['control_frontier'] == 0 or r['planted_embedded_inspectorate'] != 0:
            raise SystemExit('control or planted term failed: ' + r['document'])
    return rows


NAME_SEARCHES = [('AB 1', r'\bA\.?\s?B\.?\s?1\b(?![\d,]\d)'), ('Assembly Bill 1', r'\bAssembly\s+Bill\s+(No\.\s*)?1\b(?!\d)'),
                 ('SB 27', r'\bS\.?\s?B\.?\s?27\b'), ('Senate Bill 27', r'\bSenate\s+Bill\s+(No\.\s*)?27\b'),
                 ('ASSURE', r'\bASSURE\b'), ('Bauer-Kahan', r'Bauer[\s\-]+Kahan'), ('Becker', r'\bBecker\b')]
CONTROL_NAME = ('SB 53 (control: a bill Anthropic named)', r'\bS\.?\s?B\.?\s?53\b')
PLANTED_NAME = ('SB 7733 (planted: no such bill)', r'\bS\.?\s?B\.?\s?7733\b')


def search_table(docs, src):
    rows = []
    targets = []
    for d in docs:
        if d['is_anthropic'] == 'yes':
            targets.append((d['title'], company_text(os.path.join(src, d['kept_outside_the_entry_as'])), 'Anthropic or its chief executive'))
            if d['kept_outside_the_entry_as'].endswith('.html'):
                targets.append((d['title'] + ' [every byte of the saved HTML, scripts included]',
                                T.flat_html_all(os.path.join(src, d['kept_outside_the_entry_as'])), 'Anthropic or its chief executive'))
    targets.append(('AB 1 as introduced (control: the search can see the bill names)', T.flat_xml(os.path.join(H, AB1)), 'control'))
    targets.append(('SB 27 as introduced (control: the search can see the bill names)', T.flat_xml(os.path.join(H, SB27)), 'control'))
    for title, t, kind in targets:
        for name, rx in NAME_SEARCHES + [CONTROL_NAME, PLANTED_NAME]:
            n = len(re.findall(rx, t))
            rows.append({'document': title, 'kind': kind, 'search': name, 'regex': rx, 'hits': n})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', required=True)
    a = ap.parse_args()
    src = a.sources
    docs = rd('record/company_documents.tsv')
    # ---- term counts, twice
    t1, t2 = term_table(docs, src), term_table(docs, src)
    if t1 != t2:
        raise SystemExit('the two runs of the term table differ')
    cols = ['document', 'part_counted', 'date_as_printed', 'count_a', 'count_b', 'control_frontier', 'planted_embedded_inspectorate', 'in_entry', 'sha256']
    wr('term_counts_by_document.tsv', t1, cols)
    # ---- searches, twice
    s1, s2 = search_table(docs, src), search_table(docs, src)
    if s1 != s2:
        raise SystemExit('the two runs of the searches differ')
    wr('searches.tsv', s1, ['document', 'kind', 'search', 'regex', 'hits'])
    anth = [r for r in s1 if r['kind'] != 'control']
    bill_hits = sum(r['hits'] for r in anth if r['search'] in dict(NAME_SEARCHES))
    control_hits = sum(r['hits'] for r in anth if r['search'] == CONTROL_NAME[0])
    planted_hits = sum(r['hits'] for r in s1 if r['search'] == PLANTED_NAME[0])
    ctl = [r for r in s1 if r['kind'] == 'control' and r['search'] in ('ASSURE', 'Bauer-Kahan', 'Becker', 'Assembly Bill 1', 'AB 1', 'SB 27', 'Senate Bill 27')]
    # ---- the readers' rows
    side = rd('record/SIDE_BY_SIDE.tsv')
    k1 = rd('record/reader_1_ASKS_AGAINST_BILLS.tsv')
    k2 = rd('record/reader_2_MY_READING.tsv')
    sl7 = {r['ask_id']: r for r in rd('record/SL7_ask_by_ask.tsv')}
    if len(side) != 25 or len(k1) != 25 or len(k2) != 25:
        raise SystemExit('the readers do not hold 25 rows each')
    labels = {'E1': 'Risk assessments, incidents disclosed', 'E2': 'Testing, and a power to block',
              'E3': 'Embedded evaluators with access', 'E4': 'A speed limit', 'E5': 'Pacing the frontier'}
    mark = {'AS ASKED': 'as asked', 'AS ASKED IN PART': 'in part', 'NOT AS ASKED': 'not'}
    essay_t = T.flat_pdf(os.path.join(src, 'pages/essays/pace_part_2.rendered.pdf'))
    essay_html = T.flat_html(os.path.join(src, 'pages/essays/pace_part_2.html'))
    ab1_bill, sb27_bill = T.flat_xml(os.path.join(H, AB1), 'bill'), T.flat_xml(os.path.join(H, SB27), 'bill')
    five = []
    for i, s in enumerate(side):
        if not s['ask_id'].startswith('E'):
            continue
        r1, r2 = k1[i], k2[i]
        assert r1['ask_id'] == s['ask_id'] == r2['ask_id'] and r1['bill'] == s['bill'] == r2['bill']
        if T.found(r1['anthropic_sentence_whole'], essay_t):
            where_found = 'the essay as rendered (text layer)'
        elif T.found(r1['anthropic_sentence_whole'], essay_html):
            where_found = 'the saved essay page (visible text); in the rendering a footnote stands inside it'
        else:
            raise SystemExit('essay sentence not found: ' + s['ask_id'])
        btxt = ab1_bill if s['bill'] == 'AB 1' else sb27_bill
        quotes = [q.replace('""', '"') for q in re.findall(r'\]\s*"(.*?)"(?=\s*(?:\|\||$))', r1['bill_sentences_whole_or_search'])]
        nf = sum(T.found(q, btxt) for q in quotes)
        five.append({'element': s['ask_id'], 'label_on_card': labels[s['ask_id']], 'bill': s['bill'],
                     'essay_sentence_whole': T.straight(r1['anthropic_sentence_whole']), 'essay_sentence_found_in': where_found,
                     'kind_of_ask (from the essay sentence verb, by script)': kind_of(T.straight(r1['anthropic_sentence_whole'])), 'reader_1': s['reader_1'], 'reader_2': s['reader_2'],
                     'stricter_drawn': s['stricter'], 'mark_on_card': mark[s['stricter']], 'readers_agree': s['agree'],
                     'bill_sentences_reader_1': T.straight(r1['bill_sentences_whole_or_search']),
                     'bill_sentences_found_in_the_official_xml': f'{nf} of {len(quotes)}',
                     'bill_sentences_reader_2': T.straight(r2['bill_sentences_as_the_bill_would_enact_them']),
                     'reason_reader_1': T.straight(r1['reason (reader 1; ONE reader, a second reads apart)']), 'reason_reader_2': T.straight(r2['reason'])})
        if quotes and nf != len(quotes):
            raise SystemExit(f'reader 1 bill sentences not all found ({nf} of {len(quotes)}): {s["ask_id"]} {s["bill"]}')
    wr('five_elements_against_the_two_bills.tsv', five, list(five[0].keys()))
    # ---- would undo
    undo = []
    for i, s in enumerate(side):
        b = s['bill']
        if 'AB 1' not in b or s['ask_id'] not in sl7:
            continue
        v7 = sl7[s['ask_id']]['stricter_verdict']
        met = v7 in ('AS ASKED', 'AS ASKED IN PART')
        both_not = s['reader_1'] == 'NOT AS ASKED' and s['reader_2'] == 'NOT AS ASKED'
        undo.append({'ask_id': s['ask_id'], 'label': sl7[s['ask_id']]['card_label'], 'bill': b,
                     'ask_sentence_whole_2024_letter': sl7[s['ask_id']]['ask_sentence_whole (the letter, straight marks)'],
                     'how_the_2025_law_met_it (from the ask sentence verb, by script)': kind_of(sl7[s['ask_id']]['ask_sentence_whole (the letter, straight marks)']),
                     'sb53_2025_stricter_verdict (entry SL7)': v7, 'ab1_reader_1': s['reader_1'], 'ab1_reader_2': s['reader_2'],
                     'would_undo (met in 2025, NOT AS ASKED in AB 1 by both readers)': 'yes' if (met and both_not) else 'no',
                     'reader_1_sure': s['reader_1_sure'], 'reader_2_sure': s['reader_2_sure'],
                     'in_the_floor (both NOT AS ASKED and at least one reader sure)': 'yes' if (met and both_not and 'sure' in (s['reader_1_sure'], s['reader_2_sure'])) else 'no',
                     'ab1_sentences_reader_1': T.straight(k1[i]['bill_sentences_whole_or_search']),
                     'reason_reader_1': T.straight(k1[i]['reason (reader 1; ONE reader, a second reads apart)']), 'reason_reader_2': T.straight(k2[i]['reason'])})
    wr('asks_of_2024_the_bill_would_undo.tsv', undo, list(undo[0].keys()))
    n_both = sum(u['would_undo (met in 2025, NOT AS ASKED in AB 1 by both readers)'] == 'yes' for u in undo)
    both_ids = [u['ask_id'] for u in undo if u['would_undo (met in 2025, NOT AS ASKED in AB 1 by both readers)'] == 'yes']
    n_undo = sum(u['in_the_floor (both NOT AS ASKED and at least one reader sure)'] == 'yes' for u in undo)
    undo_ids = [u['ask_id'] for u in undo if u['in_the_floor (both NOT AS ASKED and at least one reader sure)'] == 'yes']
    undo_kinds = {k: sum(1 for u in undo if u['in_the_floor (both NOT AS ASKED and at least one reader sure)'] == 'yes' and u['how_the_2025_law_met_it (from the ask sentence verb, by script)'] == k) for k in ('a thing left out', 'a thing changed', 'a thing put in')}
    # ---- what each bill adds (the largest changes, chosen by the patterns below, at most 20 a bill)
    adds = rd('record/reader_1_ADDS.tsv')
    pats = {'AB 1': [r'assign one or more embedded evaluators', r'shall provide its assigned embedded evaluator with timely access',
                     r'until an embedded evaluator has completed', r'emergency order to prevent', r'^\(1\) Cease research',
                     r'within 24 hours of the frontier developer learning', r'within one hour', r'10\^25|10\^\s?25|10\s25',
                     r'Preparedness Center\.', r'up to 10 frontier AI safety officers', r'^\(a\) .Covered employee. means',
                     r'or ____ percent of the frontier developer.s global annual revenue', r'registered AI auditor',
                     r'regardless of the quantity of computing power', r'one hundred million dollars|\$100,000,000',
                     r'An embedded evaluator shall evaluate each frontier model', r'risk containment protocol'],
            'SB 27': [r'shall not use more than ____ percent', r'during the first ____ days', r'.Very large frontier developer. means',
                      r'frontier visibility report', r'independent verification organization', r'require embedded evaluators|embedded evaluator',
                      r'injunctive relief', r'every three months thereafter', r'10\^25|10\^\s?25|10\s25', r'Limit the level or rate of advancement']}
    sel = []
    for b in ('AB 1', 'SB 27'):
        btxt = ab1_bill if b == 'AB 1' else sb27_bill
        n = 0
        for r in adds:
            if r['bill'] != b or n >= 20:
                continue
            s = r['the_sentence_as_it_would_read']
            if any(re.search(p, T.straight(s)) for p in pats[b]) and r['kind'] in ('new section', 'amended sentence'):
                if not T.found(s, btxt):
                    raise SystemExit('ADDS sentence not found in the bill text: ' + s[:60])
                sel.append({'bill': b, 'bill_section': r['bill_section'], 'code_section': r['section_of_code'], 'kind': r['kind'],
                            'sentence_as_it_would_read': T.straight(s), 'what_the_2025_law_says_there_now': T.straight(r['sb53_says_there_now (old text rebuilt from the print\'s marks, or nothing)']),
                            'found_in_the_official_xml': 'yes'})
                n += 1
    for r0 in sel:
        r0['why_listed'] = 'one of the largest changes (task K1)'
        r0['duties_it_conditions'] = ''
    # rows of their own (co-supervisor's notes READ_THIS_1 and READ_THIS_2): who may be an embedded evaluator; the compute line,
    # whether it is cumulative, the capability test, the revenue and spending lines and the floor, with the duties each conditions
    extra = {'AB 1': [('who may be an embedded evaluator', r'^\(i\) "Embedded evaluator" means'), ('who may be an embedded evaluator', r'^\(1\) Before December 1, 2027, an entity'),
                      ('who may be an embedded evaluator', r'^\(2\) Beginning December 1, 2027, an AI auditor registered'), ('who may be an embedded evaluator', r'shall not assign an embedded evaluator unless'),
                      ('who may be an embedded evaluator', r'employs personnel with substantial professional expertise'), ('who may be an embedded evaluator', r'has a strong track record of performing'),
                      ('who pays an embedded evaluator', r'shall compensate its assigned embedded evaluators'), ('the compute line', r'greater than 10\^25 integer'),
                      ('whether the compute count is cumulative', r'quantity of computing power used to train the foundation model includes'),
                      ('the capability test', r'regardless of the quantity of computing power'), ('the spending line for a large frontier developer', r'^\(.\) "Large frontier developer" means'),
                      ('the floor under which a developer is exempt', r'does not include a person that together with its affiliates incurred less than ten million')],
             'SB 27': [('the compute line', r'greater than 10\^25 integer'), ('whether the compute count is cumulative', r'shall include computing for the original training run'),
                       ('the revenue line for a large frontier developer', r'"Large frontier developer" means'), ('the spending line for a very large frontier developer', r'"Very large frontier developer" means')]}
    def duties(b, txt_b, s):
        m = re.search(r'"(Large frontier developer|Very large frontier developer|Frontier developer|Frontier model)" (means|does not include)', s)
        if not m:
            if '10^25' in s or 'computing power used to train' in s or 'regardless of the quantity' in s:
                term = 'frontier model'
            elif 'ten million' in s:
                term = 'frontier developer'
            else:
                return ''
        else:
            term = m.group(1).lower()
        if term == 'frontier model':
            return 'the definition of "frontier model": every duty of the chapter on a frontier model or its developer'
        secs = sorted(set(re.findall(r'(\d{5}\.\d+(?:\.\d+)?)\.\s[^.]*?', '')))
        n = len(re.findall(r'\b(?:a|A|the|each|any|its)\s' + re.escape(term) + r'\s(?:shall|that)\b', txt_b))
        return f'the print says "{term} shall" or "{term} that" {n} times (count by script; the duties so worded)'
    for b2, items in extra.items():
        btxt = ab1_bill if b2 == 'AB 1' else sb27_bill
        for why, pat in items:
            hit = [r for r in adds if r['bill'] == b2 and re.search(pat, T.straight(r['the_sentence_as_it_would_read']))]
            if not hit:
                cum = 'The quantity of computing power described in paragraph (1) shall include computing for the original training run and for any subsequent fine-tuning, reinforcement learning, or other material modifications the developer applies to a preceding foundation model.'
                if 'original training run' in pat and T.found(cum, btxt):
                    hit = [{'bill_section': 'SEC. 2.', 'section_of_code': 'Business and Professions Code 22757.11', 'kind': 'unchanged sentence (stands in the print without a mark)',
                            'the_sentence_as_it_would_read': cum, "sb53_says_there_now (old text rebuilt from the print's marks, or nothing)": 'the same sentence'}]
                else:
                    raise SystemExit('row not found for: ' + why + ' ' + pat)
            r = hit[0]
            s2 = T.straight(r['the_sentence_as_it_would_read'])
            if not T.found(s2, btxt):
                raise SystemExit('not found in the bill text: ' + s2[:60])
            sel.append({'bill': b2, 'bill_section': r['bill_section'], 'code_section': r['section_of_code'], 'kind': r['kind'],
                        'sentence_as_it_would_read': s2, 'what_the_2025_law_says_there_now': T.straight(r['sb53_says_there_now (old text rebuilt from the print\'s marks, or nothing)']),
                        'found_in_the_official_xml': 'yes', 'why_listed': why + ' (co-supervisor\'s note)', 'duties_it_conditions': duties(b2, btxt, s2)})
    sb53_t = T.straight(T.flat_xml(os.path.join(H, SB53), 'bill'))
    for why, sent in (('the 2025 law\'s compute line (for comparison)', '"Frontier model" means a foundation model that was trained using a quantity of computing power greater than 10^26 integer or floating-point operations.'),
                      ('the 2025 law\'s revenue line (for comparison)', '"Large frontier developer" means a frontier developer that together with its affiliates collectively had annual gross revenues in excess of five hundred million dollars ($500,000,000) in the preceding calendar year.'),
                      ('the 2025 law\'s count is cumulative (for comparison)', 'The quantity of computing power described in paragraph (1) shall include computing for the original training run and for any subsequent fine-tuning, reinforcement learning, or other material modifications the developer applies to a preceding foundation model.')):
        if not T.found(sent, sb53_t):
            raise SystemExit('SB 53 sentence not found: ' + sent[:50])
        sel.append({'bill': 'SB 53 (2025 law, for comparison)', 'bill_section': '', 'code_section': 'Business and Professions Code 22757.11', 'kind': 'as chaptered',
                    'sentence_as_it_would_read': sent, 'what_the_2025_law_says_there_now': '(this is the 2025 law)', 'found_in_the_official_xml': 'yes',
                    'why_listed': why + ' (co-supervisor\'s note)', 'duties_it_conditions': ''})
    wr('what_each_bill_adds.tsv', sel, list(sel[0].keys()))
    # ---- dates
    d_ab1 = re.search(r'<caml:ActionText>INTRODUCED</caml:ActionText><caml:ActionDate>([\d-]+)', open(os.path.join(H, AB1), encoding='utf-8').read()).group(1)
    d_sb27 = re.search(r'<caml:ActionText>INTRODUCED</caml:ActionText><caml:ActionDate>([\d-]+)', open(os.path.join(H, SB27), encoding='utf-8').read()).group(1)
    d_sb53 = re.search(r'<caml:ActionText>APPROVED</caml:ActionText>\s*<caml:ActionDate>([\d-]+)', open(os.path.join(H, SB53), encoding='utf-8').read()).group(1)
    dec18 = [d for d in docs if d['document'] == 'expanding_safeguards_dec18'][0]
    t18 = T.flat_html(os.path.join(src, dec18['kept_outside_the_entry_as']))
    if 'Published Dec 18, 2026' not in t18:
        raise SystemExit('the Dec. 18 page does not print its date')
    if 'We Must Pace the Frontier, Part 2 November 2026' not in essay_html:
        raise SystemExit('the essay does not print November 2026 under its title')
    days = (datetime.date(2026, 12, 18) - datetime.date.fromisoformat(d_ab1)).days
    dates = [{'document': 'California SB 53 (the 2025 law)', 'date': d_sb53, 'as_printed': 'ActionText APPROVED, ActionDate ' + d_sb53, 'where': SB53},
             {'document': 'Dario Amodei, "We Must Pace the Frontier, Part 2"', 'date': '2026-11 (month only)', 'as_printed': 'November 2026 (under the title)', 'where': 'saved copy kept outside the entry; record/company_documents.tsv'},
             {'document': 'AB 1 as introduced', 'date': d_ab1, 'as_printed': 'ActionText INTRODUCED, ActionDate ' + d_ab1, 'where': AB1},
             {'document': 'SB 27 as introduced', 'date': d_sb27, 'as_printed': 'ActionText INTRODUCED, ActionDate ' + d_sb27, 'where': SB27},
             {'document': 'Anthropic, "Expanding our safeguards on AI research"', 'date': '2026-12-18', 'as_printed': 'Published Dec 18, 2026', 'where': 'saved copy kept outside the entry; record/company_documents.tsv'},
             {'document': 'days from the bills to the page', 'date': str(days), 'as_printed': f'{d_ab1} to 2026-12-18 = {days} days', 'where': 'computed'}]
    if d_ab1 != '2026-12-07' or d_sb27 != '2026-12-07' or d_sb53 != '2025-09-29' or days != 11:
        raise SystemExit('a date differs from the record')
    wr('dates.tsv', dates, ['document', 'date', 'as_printed', 'where'])
    # ---- counts
    tc = {(r['document'], r['part_counted']): r['count_a'] for r in t1}
    def tcount(doc_start, part):
        return [r['count_a'] for r in t1 if r['document'].startswith(doc_start) and r['part_counted'] == part][0]
    AARE = re.compile(r'(?i)\bAI\s+auditors?\b')
    t1405 = T.flat_xml(os.path.join(H, 'pages/ca_20252026_from_bulk_2025/AB1405_PRINT__2026-09-09__Chaptered__version_94.xml'))
    tab1 = T.flat_xml(os.path.join(H, 'pages/ca_202720280AB1_from_bulk_2027/PRINT__2026-12-07__Introduced__version_99.xml'))
    aa_1405, aa_ab1 = T.count_a(t1405, AARE), T.count_a(tab1, AARE)
    if (T.count_b(t1405, 'aiauditor'), T.count_b(tab1, 'aiauditor')) != (aa_1405, aa_ab1):
        raise SystemExit('"AI auditor": the two methods differ')
    ee_1405 = T.count_a(t1405)
    if T.count_b(t1405) != ee_1405:
        raise SystemExit('AB 1405: the two methods differ on embedded evaluator')
    f_ab1 = [x for x in five if x['bill'] == 'AB 1']
    f_sb27 = [x for x in five if x['bill'] == 'SB 27']
    cnt = lambda rows, m: sum(x['mark_on_card'] == m for x in rows)
    agree = sum(s['agree'] == 'same' for s in side)
    counts = [
        ('term_sb53', tcount('California SB 53', 'whole print'), '"embedded evaluator(s)" in SB 53 as chaptered, whole print'),
        ('term_ab1', tcount('AB 1 as introduced', 'whole print'), '"embedded evaluator(s)" in AB 1 as introduced, whole print (digest and bill text)'),
        ('term_ab1_digest', tcount('AB 1 as introduced', 'digest only'), 'in AB 1, its digest'),
        ('term_ab1_bill', tcount('AB 1 as introduced', 'bill text only'), 'in AB 1, the text the bill would enact'),
        ('term_sb27', tcount('SB 27 as introduced', 'whole print'), '"embedded evaluator(s)" in SB 27 as introduced, whole print'),
        ('term_essay', tcount('Rendering of the saved "We Must Pace', 'text layer (pdftotext)'), 'in the essay as rendered (text layer)'),
        ('term_report', tcount('Anthropic, 2026 Public Benefit Report', 'text layer (pdftotext)'), 'in Anthropic\'s 2026 public benefit report (text layer)'),
        ('term_dec18', tcount('Anthropic, "Expanding our safeguards', 'visible text (script and style left out)'), 'in Anthropic\'s page of Dec. 18, 2026'),
        ('name_hits_in_anthropic_documents', bill_hits, 'hits for the bills\' names in every saved Anthropic document (seven searches)'),
        ('name_control_sb53_hits', control_hits, 'control: "SB 53" in the same documents'),
        ('name_planted_hits', planted_hits, 'planted: "SB 7733" everywhere'),
        ('name_control_in_bills', sum(r['hits'] for r in ctl), 'control: the bill-name searches in the bills\' own prints'),
        ('rows_read', len(side), 'rows read by both readers'), ('rows_agree', agree, 'rows where the readers agree'),
        ('rows_differ', len(side) - agree, 'rows where the readers differ'),
        ('elements', 5, 'the essay\'s elements ("at least 5 central elements")'),
        ('ab1_as_asked', cnt(f_ab1, 'as asked'), 'AB 1: elements as asked (stricter of two readers)'),
        ('ab1_in_part', cnt(f_ab1, 'in part'), 'AB 1: elements in part'), ('ab1_not', cnt(f_ab1, 'not'), 'AB 1: elements not'),
        ('sb27_as_asked', cnt(f_sb27, 'as asked'), 'SB 27: elements as asked'), ('sb27_in_part', cnt(f_sb27, 'in part'), 'SB 27: elements in part'),
        ('sb27_not', cnt(f_sb27, 'not'), 'SB 27: elements not'),
        ('would_undo_left_out_in_2025', undo_kinds['a thing left out'], 'of the would-undo asks, those the 2025 law met by leaving a thing out (ask verb, by script)'),
        ('would_undo_changed_in_2025', undo_kinds['a thing changed'], 'of the would-undo asks, those the 2025 law met by changing a thing (ask verb, by script)'),
        ('would_undo_at_least', n_undo, 'the floor: asks of 2024 met in 2025 (SL7 stricter), NOT AS ASKED in AB 1 by both readers, at least one reader sure: ' + ', '.join(undo_ids)),
        ('would_undo_by_both_readers', n_both, 'asks of 2024 met in 2025 (SL7 stricter) and NOT AS ASKED in AB 1 by both readers, sure or not: ' + ', '.join(both_ids)),
        ('term_ai_auditor_ab1405', aa_1405, '"AI auditor(s)" in AB 1405 as chaptered (Ch. 178), whole print'),
        ('term_ai_auditor_ab1', aa_ab1, '"AI auditor(s)" in AB 1 as introduced, whole print'),
        ('term_ee_ab1405', ee_1405, '"embedded evaluator(s)" in AB 1405 as chaptered, whole print'),
        ('days_bills_to_page', days, 'days from Dec. 7 to Dec. 18, 2026'),
        ('report_days_2025_law', 15, 'days to report a critical safety incident in SB 53 (22757.13(c)(1))'),
        ('report_hours_ab1', 24, 'hours to report a critical safety incident in AB 1 as introduced (22757.13(c)(1))'),
    ]
    wr('counts.tsv', [{'count': c, 'value': v, 'what': w} for c, v, w in counts], ['count', 'value', 'what'])
    print(json.dumps({c: v for c, v, w in counts}))


if __name__ == '__main__':
    main()
