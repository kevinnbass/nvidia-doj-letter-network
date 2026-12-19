"""Writes README.md, LIMITS.md, REPRODUCE.md, claims.tsv and crops/CROPS_WANTED.tsv from record/ and tables/ (every figure from record/numbers.json).
usage: python3 -B -I build/docs.py <entry_dir> [<facts_tsv_out>]
With <facts_tsv_out>, also writes the facts table for the texts (one sentence a row, in order of time) there, outside the entry."""
import csv, json, os, sys
E = os.path.abspath(sys.argv[1])
N = json.load(open(os.path.join(E, 'record', 'numbers.json')))
Q = {r['id']: r for r in csv.DictReader(open(os.path.join(E, 'record', 'quotes.tsv'), encoding='utf-8'), delimiter='\t')}
ST = list(csv.DictReader(open(os.path.join(E, 'tables', 'steps.tsv'), encoding='utf-8'), delimiter='\t'))
AU = next(csv.DictReader(open(os.path.join(E, 'tables', 'block_sentence.tsv'), encoding='utf-8'), delimiter='\t'))['sentence_word_for_word']
DEC = 'Anthropic, "Expanding our safeguards on AI research", Dec. 18, 2026'
q = lambda k: Q[k]['quote']
W = lambda name, text: open(os.path.join(E, name), 'w', encoding='utf-8').write(text)
rel = [r for r in ST if r['models'] == 'released']
absent = ', '.join(f'"{a}"' for a in N['absent_terms'])

W('README.md', f"""# SG5: the model held back for every customer, in Anthropic's own words

**In {N['months_word']} months Anthropic took {N['steps_word'].lower()} steps to hold back what the model it sells can do in AI research. Its own research models have no such limits.**

This entry is about the product, not about conduct: what Anthropic did to the released model, for every user, whatever the user does.
It is not about the Usage Policy's rules for customers or about accounts banned under them.

## The cards (cards/, 3000 pixels wide; views at 390 and 430 in views/)
1. `card_1_the_line_of_time.png`: the line of time. {'; '.join(f"{r['month_as_anthropic_prints_it']}: {r['label'][0].lower() + r['label'][1:]}" for r in rel)}; each with its marked crop from {DEC}; then, set apart, the tier that is exempt: "{q('T1')}".
2. `card_2_what_you_buy_and_what_it_keeps.png`: the model you can buy (the three limits; "{q('C1')}"; "{q('S2b')}"; "{q('S3c')}") beside the models Anthropic keeps ("{q('T1')}"; "{q('T2')}").
3. `card_3_who_it_covers.png`: "{q('S3b')}" beside Anthropic's own count of its customers in its prospectus dated Nov. 18, 2026, p. 148: approximately {N['customers']} customers each under $100,000 of revenue, and more than {N['customers_100k']} at $100,000 or more. One calm band: the Usage Policy itself separates a block from a violation ("{AU}", version {N['block_sentence_first']}; its marked crop U1 from that saved version); of {N['versions_not_live']} versions of the Usage Policy and the Terms, {N['versions_with_services_change']} (the Consumer Terms) reserve a right to "modify, suspend, or discontinue the Services"; none mentions {absent}.

## How the counts are made
- STEPS (tables/steps.tsv): a step is a row that names an action Anthropic took or announced on its RELEASED models, carries a month Anthropic itself prints, and rests on quotations found again in the saved page. Its own research models are a row of their own, marked internal, and are not a step. Steps: {N['steps']}.
- MONTHS: from the month of the first step to the month of the last ({N['step_months'][0]} to {N['step_months'][-1]}): {N['months']}.
- The day of step 2 ({N['launch_date']}) is read from Anthropic's launch page of Claude Fable 5.2; the June step has no day printed for its launch; Anthropic's @ClaudeDevs post of {N['x_date']} says the visible fallback was "{q('S1x')}" "this week".
- RESERVED RIGHTS (tables/reserved_rights.tsv): every sentence of every saved version of the Usage Policy, the Commercial Terms (with the console Terms before them) and the Consumer Terms in which "we", "Anthropic" or "our products" may or will modify, change, suspend, discontinue, limit, throttle, block, remove, stop offering, decrease, degrade, deprecate or restrict something; each classed by what it acts on. {N['reserved_rights_sentences']} sentences in {N['versions_searched']} saved texts.
- ABSENT TERMS (tables/terms_in_every_version.tsv): a term is called absent only when no saved text holds it AND the same search finds it in the Dec. 18 page.

## Files
tables/ (steps, reserved_rights, terms_in_every_version, block_sentence, counts), record/ (numbers.json, quotes.tsv with every quotation and its place, third_party_pages.tsv), crops/ (marked crops of the saved pages, each with the .json that records the words marked), pages/ (SEC EDGAR text of prospectus pp. 148-151 only), build/ (derive.py, cards.py, docs.py, ladder.py, manifest.py, fonts), LIMITS.md, REPRODUCE.md, claims.tsv, MANIFEST.sha256.
Company pages are not in this repository: record/third_party_pages.tsv gives each one's address, saved time, sha256 and the sentence used.
""")

L = [
 ('Base rate', f'The Dec. 18 page is one page by one officer of the company ({N["author"]}); the steps are as that page and Anthropic\'s own launch page and post print them. Nothing here measures what the limits do to a customer\'s work.', 'record/quotes.tsv'),
 ('The blocks are visible and there is a fallback', q('L1'), 'S3 / L1'),
 ('The June safeguard was changed', q('S1c') + ' (and the @ClaudeDevs post of ' + N['x_date'] + ': "' + q('S1x') + '")', 'S1c, S1x'),
 ('The page counts a cost to itself', q('L2'), 'L2'),
 ('Not all AI research', q('L3') + ' ' + q('L8'), 'L3, L8'),
 ('Its reason for the two tiers', q('L4') + ' ' + q('L5'), 'L4, L5'),
 ('Its reason for all users', q('L7'), 'L7'),
 ('It asks for the same rules for everyone, itself included', q('L6'), 'L6'),
 ('The launch page of Nov. 9, 2026 says how the training change was made', q('S2L') + ' ' + q('S2L2') + ' ' + q('S2L3'), 'S2L, S2L2, S2L3'),
 ('The Terms reserve a general right to change the Services', f'{N["versions_with_services_change"]} of {N["versions_not_live"]} versions (the Consumer Terms) reserve a right to "modify, suspend, or discontinue the Services"; the cards do not say the rules are silent on change. What no version mentions: {absent}.', 'tables/reserved_rights.tsv; tables/terms_in_every_version.tsv'),
 ('Step 3 is announced, not yet in force', q('S3a') + ' The blocks start with a model not yet released on ' + N['dec_date'] + '.', 'S3a'),
 ('A ceiling, not a cut', 'The ceiling sentence speaks of advancing "beyond" Opus 5.5 in this area; it does not say the training change made a released model worse than an earlier one at it.', 'C1'),
]
W('LIMITS.md', '# Limits: base rate first, then what cuts against the cards, each in the page\'s own words\n\n| # | what | in the page\'s own words (or the table) | where |\n|---|---|---|---|\n' +
  ''.join(f'| {i} | {a} | {b} | {c} |\n' for i, (a, b, c) in enumerate(L, 1)) +
  '\nWhat this entry does not do: it counts no accounts closed under the rules, does not treat a product limit as a rule of conduct, and does not say why the company acted beyond what its page says of itself.\n')

W('REPRODUCE.md', """# Reproduce

1. Fetch each company page listed in `record/third_party_pages.tsv` from its address and check its sha256. Keep them in one folder laid out as the `saved_as` column says (Anthropic's legal archive pages: `text.txt` is the page's visible text).
2. `python3 -B -I build/derive.py . <that folder>` writes tables/ and record/ (it stops if any quotation is not found in its saved page).
3. `python3 -B -I build/cards.py .` draws cards/ and views/ from record/, tables/ and crops/.
4. `python3 -B -I build/docs.py .` writes README.md, LIMITS.md, REPRODUCE.md, claims.tsv and crops/CROPS_WANTED.tsv.
5. `python3 -B -I build/manifest.py .` then `python3 -B -I build/ladder.py . <that folder>`: every level must PASS, each with its control failing as it should.
Fonts: build/fonts (Newsreader and Inter, with their licences).
""")

C = [
 ('C01', f"In {N['months_word']} months Anthropic took {N['steps_word'].lower()} steps to hold back what the model it sells can do in AI research.", 'tables/steps.tsv; record/numbers.json steps, months', 'computed by build/derive.py (written rule)'),
 ('C02', f"{rel[0]['month_as_anthropic_prints_it']}: " + q('S1a'), 'record/quotes.tsv S1a; crop K5', 'found by script'),
 ('C03', q('S1b'), 'record/quotes.tsv S1b; crop N7', 'found by script'),
 ('C04', f"{rel[1]['month_as_anthropic_prints_it']} (launch page dated {N['launch_date']}): " + q('S2a'), 'record/quotes.tsv S2a, S2c, S2L; crops N1, N5', 'found by script'),
 ('C05', q('S2b'), 'record/quotes.tsv S2b; crop N4', 'found by script'),
 ('C06', f"{N['dec_date']}: " + q('S3a'), 'record/quotes.tsv S3a; crop K3', 'found by script'),
 ('C07', q('S3b'), 'record/quotes.tsv S3b; crop K4', 'found by script'),
 ('C08', q('S3c'), 'record/quotes.tsv S3c; crop N8', 'found by script'),
 ('C09', q('C1'), 'record/quotes.tsv C1; crop N2', 'found by script'),
 ('C10', q('T1'), 'record/quotes.tsv T1; crop N3', 'found by script'),
 ('C11', q('T2'), 'record/quotes.tsv T2; crop N6', 'found by script'),
 ('C12', f"Anthropic's prospectus dated Nov. 18, 2026 (p. 148) counts approximately {N['customers']} customers each with less than $100,000 of revenue, and more than {N['customers_100k']} at $100,000 or more, as of Sept. 30, 2026.", 'pages/sec_424b4_anthropic_pp148-151.txt; record/quotes.tsv P1, P2; crop P1', 'found by script'),
 ('C13', f"The Usage Policy, version {N['block_sentence_first']}: \"{AU}\"", 'tables/block_sentence.tsv', 'found by script'),
 ('C14', f"Of {N['versions_not_live']} versions of the Usage Policy and the Terms, {N['versions_with_services_change']} (the Consumer Terms) reserve a right to \"modify, suspend, or discontinue the Services\".", 'tables/reserved_rights.tsv', 'computed'),
 ('C15', f"No saved version of the Usage Policy or the Terms mentions {absent}.", 'tables/terms_in_every_version.tsv (control: each found in the Dec. 18 page)', 'computed, with control'),
]
W('claims.tsv', 'claim_id\tsentence\trests_on\thow\n' + ''.join('\t'.join(c) + '\n' for c in C))

CW = [('K3_dec18_block', q('S3a')), ('K4_dec18_all_users', q('S3b')), ('K5_dec18_june', q('S1a')), ('N1_dec18_training_change', q('S2a')), ('N2_dec18_ceiling', q('C1')),
      ('N3_dec18_internal_models', q('T1')), ('N4_dec18_part_of_the_model', q('S2b')), ('N5_dec18_november', q('S2c')), ('N6_dec18_keeping_a_capability', q('T2')),
      ('N7_dec18_wrong_choice', q('S1b')), ('N8_dec18_more_blocks', q('S3c'))]
W('crops/CROPS_WANTED.tsv', 'crop\tfile\twords_to_mark\tlabel\tstatus\n' + ''.join(f'{c}\tdec18/body.html\t{w}\t{DEC}\tcut from the saved page (crops/{c}.png; marks in crops/{c}.json)\n' for c, w in CW) +
  f'P1_prospectus_customers\tSEC EDGAR 424B4\t{q("P1")}\tAnthropic PBC, prospectus (Form 424B4), dated Nov. 18, 2026, p. 148\tcut from the filing (crops/P1_prospectus_customers.png)\n' +
  f'U1_usage_policy_block_sentence\taup_v20261112_archive/body.html\tencountering a block does not by itself indicate a violation of the Usage Policy\tAnthropic, Usage Policy, effective Nov. 12, 2026\tcut from the saved version effective Nov. 12, 2026 (crops/U1_usage_policy_block_sentence.png; marks in crops/U1_usage_policy_block_sentence.json)\n')

if len(sys.argv) > 2:
    F = [
     ('In June 2026 Anthropic launched a safeguard that weakened Claude\'s responses without telling users.', q('S1a'), 'Dec. 18 page, record/quotes.tsv S1a', 'yes'),
     ('Anthropic\'s own page calls that the wrong choice.', q('S1b'), 'Dec. 18 page, S1b', 'yes'),
     (f'Anthropic\'s post of {N["x_date"]} said flagged requests would now visibly fall back to an earlier model.', q('S1x'), 'X post 2064949876463645026, S1x', 'yes'),
     (f'On {N["launch_date"]} Anthropic launched Fable 5.2 and said it had limited the model\'s advance in research that could accelerate AI development, during training.', q('S2L'), 'launch page, S2L', 'yes'),
     ('In those areas the launch page puts Fable 5.2 at about the level of Opus 5.5.', q('S2L2'), 'launch page, S2L2', 'yes'),
     ('Since Fable 5.2, Anthropic trains its publicly released models to improve more slowly at LLM research and development.', q('S2a'), 'Dec. 18 page, S2a', 'yes'),
     ('That limit is built into the model.', q('S2b'), 'Dec. 18 page, S2b', 'yes'),
     ('The Dec. 18 page says the November disclosure did not go into detail on the training changes.', q('S2d'), 'Dec. 18 page, S2d', 'yes'),
     (f'On {N["dec_date"]} Anthropic said its next Opus model will block work on pretraining data, tokenizers, architectures, optimizers and scaling.', q('S3a'), 'Dec. 18 page, S3a', 'yes'),
     ('The blocks apply to all users by default.', q('S3b'), 'Dec. 18 page, S3b', 'yes'),
     ('More blocks may come, possibly on RL work.', q('S3c'), 'Dec. 18 page, S3c', 'yes'),
     ('Both measures aim to keep released models from advancing much beyond Opus 5.5 in this area.', q('C1'), 'Dec. 18 page, C1', 'yes'),
     ('Anthropic\'s internal research models do not have these limits.', q('T1'), 'Dec. 18 page, T1', 'yes'),
     ('The page itself says people might object that Anthropic keeps a capability for itself.', q('T2'), 'Dec. 18 page, T2', 'yes'),
     (f'Anthropic\'s prospectus counts approximately {N["customers"]} customers under $100,000 of revenue, and more than {N["customers_100k"]} above it.', q('P1') + ' | ' + q('P2'), 'prospectus p. 148, P1 P2', 'yes'),
     ('The Usage Policy says a block is not by itself a violation.', AU, f'Usage Policy {N["block_sentence_first"]}, tables/block_sentence.tsv', 'yes'),
     (f'No version of the Usage Policy or the Terms mentions AI research or pretraining.', 'terms searched: ' + absent, 'tables/terms_in_every_version.tsv (control: found in the Dec. 18 page)', 'yes (count, with control)'),
     ('AGAINST: the blocks are visible and blocked work can continue on an earlier model.', q('L1'), 'Dec. 18 page, L1', 'yes'),
     ('AGAINST: the page says the limits cost Anthropic business.', q('L2'), 'Dec. 18 page, L2', 'yes'),
     ('AGAINST: the page asks for laws that would bind every frontier developer, Anthropic included.', q('L6'), 'Dec. 18 page, L6', 'yes'),
    ]
    # the label each row stands under on cards 1 and 2 (from tables/steps.tsv), and the headline of card 1
    LAB = {int(r['step']): f"Step {r['step']}: {r['label']}" for r in rel}
    STEP_OF = [1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, '', '', '', '', '', '', 1, '', 3]
    head1 = (f"In {N['months_word']} months Anthropic took {N['steps_word'].lower()} steps to hold back what the model it sells can do in AI research.",
             'tables/steps.tsv (steps counted by a written rule; months from the first step to the last)', 'record/numbers.json steps, months', 'computed')
    with open(sys.argv[2], 'w', encoding='utf-8') as f:
        f.write('plain_statement\tquotation_it_rests_on\tfile_and_locator\tfound_by_script\tlabel_on_the_cards\n')
        f.write('\t'.join(head1) + '\tcard 1 headline\n')
        for r, st in zip(F, STEP_OF): f.write('\t'.join(x.replace('\u2019', "'") for x in r) + '\t' + (LAB[st] if st else '') + '\n')
print('docs written')
