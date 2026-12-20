#!/usr/bin/env python3
"""make_tables.py : builds tables/ and counts.tsv from data/input/. Run from the entry's folder: python3 -I -B build/make_tables.py .
Same inputs, same bytes.

COUNTING RULE (corrected to separate the speech contribution):
2023 AND 2024: candidate policy positions in five documents, coded independently by two readers
(data/input/reader_1_asks.tsv, data/input/reader_2_asks.tsv).
- The unit is one sentence as reader 2 rowed it (reader 2 has the coarser rows: 56 against 60). Rows of reader 2 that hold the same
  sentence of the same document are one unit.
- A row of reader 1 matches a unit when it is in the same document and its sentence, with spacing, curly marks and case made plain and a
  closing ellipsis dropped, is the same as the unit's sentence or one holds the other (the shorter at least 25 characters).
- A unit is COUNTED when every row of reader 2 in it has the same direction, that direction is ADD or CUT, at least one row of reader 1
  matches it, and every matching row of reader 1 has that same direction.
- Every other unit or row where either reader gave ADD or CUT is NOT counted and goes to tables/asks_2023_2024_readers_differ_or_one_only.tsv
  with both classes: "classed differently" or "one reader alone".
- Rows both readers left without a direction are counted apart as "no direction printed".
- The ledger's own rows dated 2023 or 2024 are left out: these years are counted from the two readers only.
2025 AND 2026: the selected ledger rows (data/input/ledger_rows.tsv) whose a_date opens on 2025 or 2026 and whose drawn class
(c_drawn: the class both of its readers gave) is ASKED TO ADD or ENDORSED (side "add") or ASKED TO CUT or OPPOSED (side "cut").
PAID FOR SPEECH, internal or customer rules, and rows without an assigned direction are separate."""
import csv, os, re, sys, unicodedata
E = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
def P(*a): return os.path.join(E, *a)
def tsv(p):
    with open(p, encoding='utf-8', newline='') as f: return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
def write(p, head, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(head) + '\n'); [f.write('\t'.join(str(x) for x in r) + '\n') for r in rows]
SIDE = {'ASKED TO ADD': 'add', 'ENDORSED': 'add', 'ASKED TO CUT': 'cut', 'OPPOSED': 'cut'}
DIR = {'ADD': 'add', 'CUT': 'cut'}
OWN = ('ADOPTED FOR ITSELF', 'CONDUCT RULE ON ITS CUSTOMERS (A)', 'PRODUCT LIMIT FOR EVERY CUSTOMER (B)')
YEARS = ['2023', '2024', '2025', '2026']
DOCYEAR = {'charting_20230613': '2023', 'testimony_20230725': '2023', 'sia_letter_20240723': '2024', 'letter_newsom_20240821': '2024', 'targeted_regulation_20241031': '2024'}
def year(a): m = re.match(r'(\d{4})', a); return m.group(1) if m else 'no ISO date'
def words25(q):
    w = q.split(); return q if len(w) <= 25 else ' '.join(w[:25]) + ' (cut)'
def plain(s):
    s = unicodedata.normalize('NFKC', s).translate({0x2018: "'", 0x2019: "'", 0x201c: '"', 0x201d: '"', 0x2013: '-', 0x2014: '-', 0x00a0: ' '})
    s = re.sub(r'\s+', ' ', s).strip().lower()
    return re.sub(r'(\.\.\.|\u2026)$', '', s).strip()
def same(a, b):
    a, b = plain(a), plain(b)
    if a == b: return True
    s, l = (a, b) if len(a) <= len(b) else (b, a)
    return len(s) >= 25 and s in l
def letter_part(sec):
    s = sec.lower()
    if 'minor' in s: return 'minor changes'
    if 'detailed list' in s: return 'detailed list of changes'
    return 'the letter as a whole'
def group_2026_add(r):
    if r['b2_kind'].startswith('STATE POWER BEFORE RELEASE'): return 'a government power to block training runs or releases, or a waiting period'
    if r['b2_kind'].startswith('LIABILITY'): return 'that liability under existing law stay'
    if r['b2_kind'].startswith('CHIPS'): return 'chips'
    if r['c_drawn'] == 'ENDORSED': return 'State bills and laws it endorsed'
    return 'other'
def units_2023_2024(r1, r2):
    """returns (counted, apart, none_both): the matcher of THE RULE"""
    groups = []
    for r in r2:
        for g in groups:
            if g['doc'] == r['doc'] and plain(g['rows'][0]['sentence']) == plain(r['sentence']): g['rows'].append(r); break
        else: groups.append({'doc': r['doc'], 'rows': [r]})
    used1 = set(); counted, apart, none_both = [], [], []
    for g in groups:
        m1 = [x for x in r1 if x['doc'] == g['doc'] and same(x['sentence'], g['rows'][0]['sentence'])]
        used1.update(x['row_id'] for x in m1)
        d2 = {x['direction'] for x in g['rows']}; d1 = {x['direction'] for x in m1}
        g['m1'] = m1
        if len(d2) == 1 and d2 <= set(DIR) and m1 and d1 == d2: counted.append(g)
        elif (d2 | d1) & set(DIR): apart.append((g, 'classed differently' if m1 else 'one reader alone (reader 2)'))
        else: none_both.append(g)
    for x in r1:
        if x['row_id'] not in used1 and x['direction'] in DIR: apart.append(({'doc': x['doc'], 'rows': [], 'm1': [x]}, 'one reader alone (reader 1)'))
        elif x['row_id'] not in used1: none_both.append({'doc': x['doc'], 'rows': [], 'm1': [x]})
    return counted, apart, none_both
def apart_class(r):
    if r['c_drawn'] == 'PAID FOR SPEECH':
        return 'contribution'
    if r['c_drawn'] in OWN:
        return 'its own act'
    return 'no direction printed'

def date_basis(a):
    if year(a) != 'no ISO date':
        return 'dated'
    if re.match(r'(CA|NY) period from ', a):
        return 'reporting period'
    assert a == 'no date printed', a
    return 'undated'

def main():
    docs = {d['document_key']: d for d in tsv(P('data', 'input', 'documents.tsv'))}
    r1 = tsv(P('data', 'input', 'reader_1_asks.tsv')); r2 = tsv(P('data', 'input', 'reader_2_asks.tsv'))
    assert len(r1) == 60 and len(r2) == 56
    counted, apart, none_both = units_2023_2024(r1, r2)
    T1 = []
    for i, g in enumerate(counted, 1):
        a = g['rows'][0]
        T1.append([f'Y{i:02d}', DOCYEAR[g['doc']], g['doc'], docs[g['doc']]['title'], a['date_as_printed'], a['page_or_section'], words25(a['sentence']), DIR[a['direction']],
                   ' + '.join(x['class_c'] for x in g['m1']), ' + '.join(x['class_c'] for x in g['rows']), ' '.join(x['row_id'] for x in g['m1']),
                   ' '.join(x['row_id'] for x in g['rows']), letter_part(a['page_or_section']) if g['doc'] == 'sia_letter_20240723' else '', ' / '.join(r['rule_plain'] for r in g['rows']), a['binds_state_only'], a['class_c']])
    H1 = ['count_id', 'year', 'document_key', 'document', 'date_as_printed', 'page_or_section', 'words_25_at_most', 'direction', 'reader_1_class', 'reader_2_class',
          'reader_1_rows', 'reader_2_rows', 'letter_lists_it_under', 'rule_in_plain_words_reader_2', 'binds_state_only_reader_2', 'class_counted']
    write(P('tables', 'asks_2023_2024_both_readers.tsv'), H1, T1)
    T2 = []
    for g, why in apart:
        a = (g['rows'] or g['m1'])[0]
        T2.append([DOCYEAR[g['doc']], g['doc'], a['date_as_printed'], a['page_or_section'], words25(a['sentence']), why,
                   ' + '.join(f"{x['row_id']} {x['class_c']}" for x in g['m1']) or 'no row', ' + '.join(f"{x['row_id']} {x['class_c']}" for x in g['rows']) or 'no row'])
    write(P('tables', 'asks_2023_2024_readers_differ_or_one_only.tsv'),
          ['year', 'document_key', 'date_as_printed', 'page_or_section', 'words_25_at_most', 'why_not_counted', 'reader_1_rows_and_classes', 'reader_2_rows_and_classes'], T2)
    rows = tsv(P('data', 'input', 'ledger_rows.tsv')); assert len(rows) == 162
    led = [r for r in rows if year(r['a_date']) in ('2025', '2026') and r['c_drawn'] in SIDE]
    assert all(r['c_drawn'] == r['c_class'] == r['r2_c_class'] and r['agree_c'] == 'yes' for r in led)
    led.sort(key=lambda r: (r['a_date'][:10], int(re.sub(r'\D', '', r['row_id']))))
    write(P('tables', 'asks_2025_2026_from_the_ledger.tsv'), ['row_id', 'year', 'a_date', 'side', 'class_drawn', 'reader_1_class', 'reader_2_class', 'kind_of_rule', 'rule_in_plain_words',
          'quoted_words_25_at_most', 'document_key', 'document', 'document_date_as_held', 'document_address'],
          [[r['row_id'], year(r['a_date']), r['a_date'], SIDE[r['c_drawn']], r['c_drawn'], r['c_class'], r['r2_c_class'], r['b2_kind'], r['b_rule_in_plain_words'],
            words25(r['c_verb_quoted']), r['document_key'], docs[r['document_key']]['title'], docs[r['document_key']]['date_as_held'], docs[r['document_key']]['address']] for r in led])
    ap = [r for r in rows if year(r['a_date']) not in ('2023', '2024') and r['c_drawn'] not in SIDE]
    AP = [[r['row_id'], year(r['a_date']), r['a_date'], r['c_drawn'], apart_class(r), 'the ledger', date_basis(r['a_date'])] for r in ap]
    for g in none_both:
        a = (g['rows'] or g['m1'])[0]
        AP.append([' '.join(x['row_id'] for x in g['m1'] + g['rows']), DOCYEAR[g['doc']], a['date_as_printed'], 'NO DIRECTION (both readers, or one reader alone)', 'no direction printed', 'the two readers', 'dated'])
    write(P('tables', 'rows_counted_apart.tsv'), ['row_ids', 'year', 'date', 'class', 'counted_apart_as', 'from', 'date_basis'], AP)
    # Audit the ledger partition. Early rows are superseded, never combined with the sentence series.
    def disposition(r):
        yr = year(r['a_date'])
        return ('replaced by five documents' if yr in YEARS[:2] else
                'counted' if yr in YEARS[2:] and r['c_drawn'] in SIDE else apart_class(r))
    write(P('tables', 'ledger_disposition.tsv'), ['row_id','a_date','date_basis','class','disposition'],
          [[r['row_id'],r['a_date'],date_basis(r['a_date']),r['c_drawn'],disposition(r)] for r in rows])
    # Count each of the letter's changes in reader 2's order. Only the first row
    # of an agreed sentence contributes one position to the annual series.
    let_groups = [g for g in counted + [g for g, _ in apart] if g['doc'] == 'sia_letter_20240723']
    let_index = {r['row_id']: g for g in let_groups for r in g['rows']}
    let_map = {rid: t[0] for t in T1 for rid in t[11].split()}
    bridge = []
    for r in r2:
        rid = r['row_id']
        if rid not in let_index:
            continue
        g = let_index[rid]
        key = g['rows'][0]['row_id']
        agreed = rid in let_map
        cls = DIR[r['direction']] if agreed else 'disputed'
        bridge.append([rid, r['page_or_section'], r['rule_plain'], ' '.join(x['row_id'] for x in g['m1']),
                       key, cls, let_map.get(rid,''), int(agreed and rid == key)])
    write(P('tables', 'letter_changes_and_sentences.tsv'),
          ['change_reader_2','page_or_section','policy_change','reader_1_rows_for_sentence','sentence_first_row','direction','count_id','annual_weight'],bridge)
    # One row per annual mark, retaining the source and exact classification.
    units = [[t[0], t[1], t[2], t[7], t[-1], 'sentence', 'yes' if t[2]=='sia_letter_20240723' and t[7]=='cut' else 'no'] for t in T1]
    units += [[r['row_id'], year(r['a_date']), r['document_key'], SIDE[r['c_drawn']], r['c_drawn'],
               'legislative analysis' if docs[r['document_key']]['kind']=='government' else 'ledger position', 'no'] for r in led]
    units.sort(key=lambda row:(row[1], row[3] != ('cut' if row[1]=='2024' else 'add')))
    write(P('tables', 'annual_positions.tsv'), ['count_id','year','document_key','side','class','source_unit','outlined'],units)
    classes = list(SIDE)
    by_class = [[y] + [sum(t[1]==y and t[4]==cl for t in units) for cl in classes] for y in YEARS]
    write(P('tables', 'by_class.tsv'), ['year']+classes,by_class)
    def n(y, side):
        if y in ('2023', '2024'): return sum(1 for t in T1 if t[1] == y and t[7] == side)
        return sum(1 for r in led if year(r['a_date']) == y and SIDE[r['c_drawn']] == side)
    by = [[y, n(y, 'add'), n(y, 'cut'), n(y, 'add') + n(y, 'cut'), 'the two readers, counted where both agree' if y < '2025' else "selected ledger positions"] for y in YEARS]
    write(P('tables', 'by_year.tsv'), ['year', 'asked_to_add_or_endorsed', 'asked_to_cut_or_opposed', 'with_a_direction', 'source'], by)
    bd = []
    for k in DOCYEAR:
        bd.append([DOCYEAR[k], k, docs[k]['title'], docs[k]['date_as_held'], sum(t[2] == k and t[7] == 'add' for t in T1), sum(t[2] == k and t[7] == 'cut' for t in T1)])
    write(P('tables', 'by_document_2023_2024.tsv'), ['year', 'document_key', 'document', 'date', 'add', 'cut'], bd)
    nine = [r for r in led if SIDE[r['c_drawn']] == 'cut']
    refs = {r['row_id']:r['source_ref'] for r in tsv(P('data','input','card_labels.tsv')) if r['card']=='2'}
    write(P('tables', 'after_2024_asked_to_cut_or_opposed.tsv'), ['row_id', 'a_date', 'class_drawn', 'kind_of_rule', 'rule_in_plain_words', 'quoted_words_25_at_most', 'document', 'supporting_claim'],
          [[r['row_id'], r['a_date'], r['c_drawn'], r['b2_kind'], r['b_rule_in_plain_words'], words25(r['c_verb_quoted']), docs[r['document_key']]['title'],refs[r['row_id']]] for r in nine])
    add26 = [r for r in led if SIDE[r['c_drawn']] == 'add' and year(r['a_date']) == '2026']
    write(P('tables', 'adds_of_2026_by_group.tsv'), ['row_id', 'a_date', 'group', 'kind_of_rule', 'rule_in_plain_words', 'quoted_words_25_at_most', 'document'],
          [[r['row_id'], r['a_date'], group_2026_add(r), r['b2_kind'], r['b_rule_in_plain_words'], words25(r['c_verb_quoted']), docs[r['document_key']]['title']] for r in add26])
    C = []
    def cnt(name, v, t): C.append([name, v, t])
    for cl in classes:
        cnt('total class ' + cl, sum(t[4] == cl for t in units), 'tables/by_class.tsv')
    cnt('2023 additions or endorsements concerning government alone', sum(t[1]=='2023' and t[7]=='add' and t[-2]=='yes' for t in T1), 'tables/asks_2023_2024_both_readers.tsv')
    cnt('positions from legislative analyses', sum(t[5]=='legislative analysis' for t in units), 'tables/annual_positions.tsv')
    cnt('distinct documents counted', len({t[2] for t in units}), 'tables/annual_positions.tsv')
    bridge_table = 'tables/letter_changes_and_sentences.tsv'
    for unit, records in [('changes',bridge),('sentences',[r for r in bridge if r[0]==r[4]])]:
        cnt('July 23 letter ' + unit, len(records), bridge_table)
        for cls in ('cut','add','disputed'):
            cnt('July 23 letter ' + unit + ' ' + cls, sum(r[5]==cls for r in records), bridge_table)
    for y, a, c, tot, src in by:
        cnt(f'{y} asked to add or endorsed', a, 'tables/by_year.tsv'); cnt(f'{y} asked to cut or opposed', c, 'tables/by_year.tsv')
    for y in ('2025', '2026'):
        for cl in ('ASKED TO CUT', 'OPPOSED'): cnt(f'{y} rows drawn {cl}', sum(1 for r in led if year(r['a_date']) == y and r['c_drawn'] == cl), 'tables/asks_2025_2026_from_the_ledger.tsv')
    cnt('total asked to add or endorsed', sum(b[1] for b in by), 'tables/by_year.tsv'); cnt('total asked to cut or opposed', sum(b[2] for b in by), 'tables/by_year.tsv')
    cnt('total with a direction', sum(b[3] for b in by), 'tables/by_year.tsv')
    for y, k, t, d, a, c in bd: cnt(f'{k} add', a, 'tables/by_document_2023_2024.tsv'); cnt(f'{k} cut', c, 'tables/by_document_2023_2024.tsv')
    let = [t for t in T1 if t[2] == 'sia_letter_20240723']
    cnt('cuts in the letter of July 23, 2024 on which both readers agree', sum(t[7] == 'cut' for t in let), 'tables/asks_2023_2024_both_readers.tsv')
    cnt('changes the letter of July 23, 2024 asked for, as reader 2 rows them', sum(1 for r in r2 if r['doc'] == 'sia_letter_20240723' and r['direction'] in DIR), 'data/input/reader_2_asks.tsv')
    for part in ('detailed list of changes', 'minor changes'):
        cnt('letter cuts listed under: ' + part, sum(1 for t in let if t[7] == 'cut' and t[12] == part), 'tables/asks_2023_2024_both_readers.tsv')
    cnt('2023-2024 units classed differently', sum(1 for g, w in apart if w == 'classed differently'), 'tables/asks_2023_2024_readers_differ_or_one_only.tsv')
    cnt('2023-2024 rows one reader alone holds with a direction', sum(1 for g, w in apart if w.startswith('one reader')), 'tables/asks_2023_2024_readers_differ_or_one_only.tsv')
    cnt('2023-2024 rows with no direction printed (both readers, or one alone)', len(none_both), 'tables/rows_counted_apart.tsv')
    for y in YEARS[:2]:
        for rd_, rr in (('reader 1', r1), ('reader 2', r2)):
            for s in ('ADD', 'CUT'): cnt(f'{y} {rd_} alone {s.lower()}', sum(1 for x in rr if DOCYEAR[x['doc']] == y and x['direction'] == s), f"data/input/{rd_.replace(' ', '_')}_asks.tsv")
    cnt('ledger rows of 2025 and 2026 and with no year: no direction printed', sum(1 for r in ap if apart_class(r)=='no direction printed'), 'tables/rows_counted_apart.tsv')
    for status in ('reporting period','undated'):
        cnt('ledger rows without ISO year: '+status, sum(date_basis(r['a_date'])==status for r in ap), 'tables/rows_counted_apart.tsv')
    cnt('ledger rows kept apart: contribution', sum(apart_class(r)=='contribution' for r in ap), 'tables/rows_counted_apart.tsv')
    cnt('ledger rows replaced by five documents', sum(disposition(r)=='replaced by five documents' for r in rows), 'tables/ledger_disposition.tsv')
    cnt('ledger rows of 2025 and 2026: its own acts', sum(1 for r in ap if r['c_drawn'] in OWN), 'tables/rows_counted_apart.tsv')
    cnt('after 2024: asked to cut or opposed', len(nine), 'tables/after_2024_asked_to_cut_or_opposed.tsv')
    cnt('after 2024: opposed federal preemption of State AI laws', sum(r['b2_kind'].startswith('PREEMPTION') for r in nine), 'tables/after_2024_asked_to_cut_or_opposed.tsv')
    cnt('after 2024: the Illinois liability shield', sum(r['b2_kind'].startswith('LIABILITY') for r in nine), 'tables/after_2024_asked_to_cut_or_opposed.tsv')
    cnt('after 2024: points of the framework of July 7, 2025', sum(r['document_key'] == 'transparency_framework_pdf_20250707' for r in nine), 'tables/after_2024_asked_to_cut_or_opposed.tsv')
    for g in sorted({group_2026_add(r) for r in add26}): cnt('2026 add rows: ' + g, sum(group_2026_add(r) == g for r in add26), 'tables/adds_of_2026_by_group.tsv')
    fw = [r for r in led if r['document_key'] == 'transparency_framework_pdf_20250707']
    cnt('2025 rows that are points of the framework of July 7, 2025', len(fw), 'tables/asks_2025_2026_from_the_ledger.tsv')
    rev = tsv(P('data', 'input', 'revenue_as_printed.tsv'))
    write(P('tables', 'revenue_by_year_as_its_prospectus_prints_it.tsv'), list(rev[0].keys()), [list(r.values()) for r in rev])
    raw = next(r['words_as_searched'] for r in tsv(P('claims.tsv')) if r['id']=='C22')
    amounts = raw.replace('$ ', '').split()[1:]
    assert len(amounts) == 5 and amounts[:3] + amounts[4:] == [r['revenue_in_millions_as_printed'] for r in rev]
    periods = [r['period_as_printed'] for r in rev]
    periods.insert(3, 'Nine Months Ended September 30, 2025')
    write(P('tables', 'revenue_all_columns.tsv'), ['column','period','millions_of_dollars','shown_on_card_1','claim'],
          [[i+1, period, amount, 'no' if i==3 else 'yes','C22 C23'] for i,(period,amount) in enumerate(zip(periods,amounts))])
    for r in rev: cnt(f"revenue in millions as printed, {r['period_as_printed']}", r['revenue_in_millions_as_printed'], 'tables/revenue_by_year_as_its_prospectus_prints_it.tsv')
    assert len(set(t[0] for t in units)) == len(units) == sum(r[3] for r in by)
    assert sum(r[-1] for r in bridge) == len(let)
    assert all(SIDE[t[4]] == t[3] for t in units)
    assert len(rows)==len(led)+len(ap)+sum(disposition(r)=='replaced by five documents' for r in rows)
    assert len(C)==len(set(r[0] for r in C))
    write(P('counts.tsv'), ['count', 'value', 'table'], C)
main()
