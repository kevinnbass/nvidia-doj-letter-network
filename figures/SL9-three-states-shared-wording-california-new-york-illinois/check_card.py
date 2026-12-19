#!/usr/bin/env python3
"""check_card.py: every number drawn on the three cards (layout.tsv) equals counts.tsv, and counts.tsv equals a fresh count of
tables/illinois_three_way.tsv and tables/section_18_against_section_1428.tsv.
  python3 -I -B check_card.py            the check (exit 0 when all hold)
  python3 -I -B check_card.py --planted  each planted fault must be caught (exit 0 when all are caught)"""
import csv, os, sys
H = os.path.dirname(os.path.abspath(__file__))


def rd(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def check(counts, layout, three, s18):
    c = {r['key']: r['value'] for r in counts}
    bad = []
    t = {}
    for r in three:
        t[r['three_way_at_THE_SAME_WORDS_90']] = t.get(r['three_way_at_THE_SAME_WORDS_90'], 0) + 1
    want = {'il_both_90': t.get('in both', 0), 'il_ca_only_90': t.get("in California's words only", 0),
            'il_ny_only_90': t.get("in New York's words only", 0), 'il_neither_90': t.get('in neither', 0), 'il_total': len(three),
            's18_total': len(s18), 's18_ny_only_90': sum(r['in_new_yorks_words_only_at_90'] == 'yes' for r in s18),
            's18_in_ca_any': sum(float(r['california_share_pct']) >= 20 for r in s18)}
    for k, v in want.items():
        if str(v) != c.get(k):
            bad.append(f'counts.tsv {k}={c.get(k)} but the table gives {v}')
    if int(c['il_in_some_90']) != want['il_both_90'] + want['il_ca_only_90'] + want['il_ny_only_90']:
        bad.append('il_in_some_90 is not the sum')
    texts = [r['text'] for r in layout if r['kind'] == 'text']
    joined = ' '.join(texts)
    need = [f"{c['il_in_some_90']} of the {c['il_total']} sentences", f"{c['ny2026_same']} of its {c['ny2026_total']} in California's words",
            f"{c['il_both_90']} of Illinois' {c['il_total']} in the same words in both", f"{c['s18_ny_only_90']} of its {c['s18_total']} sentences",
            f"{c['s18_ny_only_90']} of {c['s18_total']}", f"{c['s18_in_ca_any']} of {c['s18_total']}"]
    for s in need:
        if s not in joined:
            bad.append('not drawn: ' + s)
    for k in ('il_both_90', 'il_ca_only_90', 'il_ny_only_90', 'il_neither_90'):
        if c[k] not in texts:
            bad.append(f'legend number {k}={c[k]} not drawn on card 1')
    # round 2: the changed lines (header, headlines, labels), the barred name, the label sizes
    by = {}
    for r in layout:
        if r['kind'] == 'text':
            by.setdefault(r['card'], []).append(r['text'])
    j = {k: ' '.join(v) for k, v in by.items()}
    for cd in ('card1', 'card2', 'card3'):
        if not by.get(cd) or by[cd][0] != 'THREE STATES, SHARED WORDING':
            bad.append(cd + ': header is not THREE STATES, SHARED WORDING')
    want_lines = {'card1': [f"{c['il_in_some_90']} of the {c['il_total']} sentences and numbered items in Illinois' AI safety law stand in "
                            "the same words in California's law, New York's, or both."],
                  'card2': ["Illinois' Senate sponsor on the floor: joining New York and California would create",
                            "New York's Assembly sponsor (A9449, \"SAME AS S08828\")", "after listing the bill's three main duties"],
                  'card3': ["New York's new text added a section that California's law does not have",
                            f"Illinois' law has one too, Section 18: {c['s18_ny_only_90']} of its {c['s18_total']} sentences",
                            "PDF page 19 (the print has no page or line numbers)", f"One of the {c['s18_ny_only_90']}, the public list."]}
    for cd, ls in want_lines.items():
        for w in ls:
            if w not in j.get(cd, ''):
                bad.append(f'{cd}: not drawn: {w[:60]}')
    alltext = ' '.join(j.values())
    for w in ('one wording', 'of its own', 'on its own', 'again in illinois', 'it is section 18', '"same as"'):
        if w in alltext.lower():
            bad.append('barred on a card: ' + w)
    # round 3: Anthropic is named on card 1's band only (its header, the crop's label, the foot); never on cards 2 and 3;
    # no other company on any card
    for cd in ('card2', 'card3'):
        if 'anthropic' in j.get(cd, '').lower():
            bad.append(cd + ': names Anthropic')
    band = "The same three laws, in Anthropic's own words:"
    if band not in j.get('card1', ''):
        bad.append('card1: the band line is not drawn')
    if "Anthropic, 2026 Public Benefit Report, pages 8 to 9" not in j.get('card1', '') or '"In 2025 and 2026, we"' not in j.get('card1', ''):
        bad.append("card1: the crop's label lacks the report, its pages or the sentence's opening words")
    if not any(r['kind'] == 'crop' and r['card'] == 'card1' and r['text'].startswith('c1_anthropic_report_p9|') for r in layout):
        bad.append("card1: the report's crop is not drawn")
    for r in by.get('card1', []):
        if 'anthropic' in r.lower() and not any(k in r for k in ('Anthropic\'s own words', 'Anthropic, 2026 Public Benefit Report', "Anthropic's sentence", 'Anthropic\'s')):
            bad.append('card1: Anthropic outside the band: ' + r[:50])
    for w in ('openai', 'google', 'meta ', 'microsoft', 'xai', 'a16z', 'andreessen', 'nvidia', 'deepmind', 'amazon'):
        if w in alltext.lower():
            bad.append('another company on a card: ' + w)
    for r in layout:
        if r['kind'] == 'text' and int(r['size']) < 70:
            bad.append(f"text under 70 px of 3000 (9.1 px at 390 wide): {r['card']} {r['text'][:40]}")
    for r in layout:
        if r['kind'] == 'bar' and r['card'] in ('card1', 'card2'):
            key, rest = r['text'].split('=', 1)
            v = rest.split(':')[0]
            m = {'both': 'il_both_90', 'ca_only': 'il_ca_only_90', 'ny_only': 'il_ny_only_90', 'neither': 'il_neither_90'}[key]
            if v != c[m]:
                bad.append(f'bar {r["card"]} {key}={v} but counts.tsv {c[m]}')
    return bad


def main():
    counts, layout = rd('counts.tsv'), rd('layout.tsv')
    three, s18 = rd('tables/illinois_three_way.tsv'), rd('tables/section_18_against_section_1428.tsv')
    if '--planted' in sys.argv:
        plants = []
        c1 = [dict(r) for r in counts]
        next(r for r in c1 if r['key'] == 'il_ny_only_90')['value'] = '16'
        plants.append(('counts.tsv il_ny_only_90 changed to 16', c1, layout, three, s18))
        l1 = [dict(r) for r in layout]
        next(r for r in l1 if r['kind'] == 'bar' and r['text'].startswith('both='))['text'] = 'both=55:total=163'
        plants.append(('a bar drawn at 55', counts, l1, three, s18))
        t1 = [dict(r) for r in three]
        t1[1]['three_way_at_THE_SAME_WORDS_90'] = 'in neither'
        plants.append(('one table row moved to "in neither"', counts, layout, t1, s18))
        l2 = [dict(r) for r in layout]
        for r in l2:
            r['text'] = r['text'].replace('4 of 14', '5 of 14')
        plants.append(('card 3 drawn as 5 of 14', counts, l2, three, s18))
        def lay(f):
            l3 = [dict(r) for r in layout]
            f(l3)
            return l3
        def kick(l):
            next(r for r in l if r['card'] == 'card2' and r['kind'] == 'text')['text'] = 'THREE STATES, ONE WORDING'
        def small(l):
            next(r for r in l if r['card'] == 'card3' and r['kind'] == 'text' and r['size'] == '70')['size'] = '60'
        def sub(old, new):
            def f(l):
                for r in l:
                    r['text'] = r['text'].replace(old, new)
            return f
        plants += [('the old header on card 2', counts, lay(kick), three, s18),
                   ('a card 3 label at 60 px', counts, lay(small), three, s18),
                   ('label (a) "same as" in place of the page\'s words', counts, lay(sub('"SAME AS S08828"', '"same as" S8828')), three, s18),
                   ('label (c) without the three duties', counts, lay(sub("after listing the bill's three main duties", '')), three, s18),
                   ('Illinois label "page 19 (no line numbers printed)"', counts, lay(sub('PDF page 19 (the print has no page or line numbers)', 'page 19 (no line numbers printed)')), three, s18),
                   ('card 1 headline back to "Three States, one wording."', counts, lay(sub('91 of the 163 sentences and', 'Three States, one wording. 91 of the 163 sentences and')), three, s18),
                   ('Anthropic named on card 3', counts, lay(sub("One of the 4, the public list.", "One of the 4, the public list, as Anthropic says.")), three, s18),
                   ('the band line missing on card 1', counts, lay(sub("The same three laws, in Anthropic's own words:", "The same three laws:")), three, s18),
                   ('another company on card 1', counts, lay(sub("The same three laws, in Anthropic's own words:", "The same three laws, in Anthropic's own words: OpenAI")), three, s18),
                   ('card 3 headline "of its own"', counts, lay(sub("New York's new text added a section that", "New York added a section of its own that")), three, s18)]
        missed = [n for n, *a in plants if not check(*a)]
        print('planted faults caught:', len(plants) - len(missed), 'of', len(plants), 'missed:', missed)
        sys.exit(1 if missed else 0)
    bad = check(counts, layout, three, s18)
    print('check_card:', 'ok' if not bad else 'FAILED', *bad, sep='\n  ')
    sys.exit(1 if bad else 0)


main()
