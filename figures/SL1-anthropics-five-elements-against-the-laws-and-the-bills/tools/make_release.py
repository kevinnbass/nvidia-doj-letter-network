#!/usr/bin/env python3
"""make_release.py: the entry as a dataset to ask. Writes ASK_THIS_TABLE.tsv (one row per law or bill, made from
data/input/ and claims.tsv, never typed), ANTHROPICS_FIVE_ELEMENTS.tsv, texts_of_the_bills/ (the government texts whole,
a plain-text copy made by script, INDEX.tsv with sha256 and address) and COUNTS_FOR_THE_README.tsv.
Run after make_inputs.py and make_claims.py: python3 -I -B tools/make_release.py"""
import csv, hashlib, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'tools'))
import make_inputs as mi

P = lambda *a: os.path.join(HERE, *a)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def tsv(p):
    with open(P(p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def wtsv(path, hdr, rows):
    """Plain tab-separated text: no quoting, no escapes (a field never holds a tab or a line break)."""
    with open(path, 'w', encoding='utf-8', newline='') as f:
        for r in [hdr] + rows:
            f.write('\t'.join(str(x).replace('\t', ' ').replace('\n', ' ').replace('\\"', '"') for x in r) + '\n')


ADDR = {}
for r in tsv('pages/INDEX.tsv'):
    ADDR[r['saved_as']] = r['address']
NUMBER = {'CA_SB53': 'SB 53 (2025-2026 session), chapter 138 of 2025', 'NY_RAISE': 'S8828 (New York, 2025-2026 session), chapter 96 of 2026',
          'IL_SB315': 'SB 315, Public Act 104-0538', 'CA_SB1047': 'SB 1047 (2023-2024 session)', 'NY_S6953B': 'S6953-B (New York, 2025-2026 session), chapter 699 of 2025'}
KIND = {'state': 'state law', 'earlier': 'state bill, vetoed', 'federal': 'federal bill'}
# a sentence a reader must see beside an empty cell (the second independent check, item B)
NOTE = {('NY_RAISE', 'E2'): ('not counted, a filing gate: S8828 holds no bar tied to risk; its sec. 1428(1) bars developing, deploying or '
                             'operating a frontier model without a current disclosure statement on file. sec. 1428(1): "Except as otherwise '
                             'provided in this section, no large frontier developer may develop, deploy, or operate a frontier model, in whole '
                             'or in part in New York state, without having a current disclosure statement filed with the office and paying the '
                             'required share."')}
HOLDS = {'full': 'yes', 'half': 'part', 'empty': 'no', 'pending': 'text not read yet'}
OWN_ADDR = {
    'own': 'https://darioamodei.com/post/policy-on-the-ai-exponential (June 2026); https://assets.claude.com/a9ceec76a54d28d27affffcdab6faf7c142cd587.pdf (2026 Public Benefit Report)',
    'own2': 'https://s3.documentcloud.org/documents/25003075/sia-sb-1047-anthropic.pdf (July 23, 2024; a third party\'s copy); https://cdn.sanity.io/files/4zrzovbb/website/6a3b14a98a781a6b69b9a3c5b65da26a44ecddc6.pdf (Aug. 21, 2024)',
    'lda': 'https://lda.gov/filings/public/filing/d0b9f104-2212-4fcc-8304-5c978c366768/print/ (posted Oct. 20, 2026)',
    'none': '', 'blank': ''}


def main():
    el = tsv('data/input/elements.tsv')
    rows = tsv('data/input/rows.tsv')
    cells = tsv('data/input/cells.tsv')
    out = []
    for r in rows:
        cs = {c['element']: c for c in cells if c['row'] == r['row']}
        rid = r['row']
        num = NUMBER.get(rid) or r['label']
        if rid == 'CA_SB53':
            right = r['anthropic_by_document'] + ' (Anthropic, Sept. 8, 2025: https://www.anthropic.com/news/anthropic-is-endorsing-sb-53)'
        else:
            right = r['anthropic_by_document'] or 'no Anthropic page read names this print'
        kind = KIND[r['group']] + (' (New York: one law, shown in its 2025 and 2026 texts)' if rid.startswith('NY_') else '')
        line = [r['label'], r['title'], num, kind, r['sponsor'], r['introduced'], r['status_as_printed']]
        for e in el:
            c = cs[e['element']]
            sent = (c['section'] + ': ' + c['sentence']) if c['sentence'] else ''
            if (rid, e['element']) in NOTE:
                sent = NOTE[(rid, e['element'])]
            line += [HOLDS[c['mark']], sent]
        line += [right, OWN_ADDR[r['anthropic_kind']], 'texts_of_the_bills/' + os.path.basename(r['text_page']), r['how_read']]
        out.append(line)
    hdr = ['name', 'title', 'number', 'state_or_federal', 'sponsor_as_printed', 'introduced', 'status_with_date_and_page']
    for e in el:
        k = e['element'] + '_' + e['short_head'].lower().replace(' ', '_').replace(',', '')
        hdr += [k + '__holds', k + '__operative_sentence_with_section']
    hdr += ['what_anthropic_has_said_in_the_documents_own_verb', 'anthropic_document_addresses', 'whole_text_in_this_entry', 'how_read']
    wtsv(P('ASK_THIS_TABLE.tsv'), hdr, out)
    wtsv(P('ANTHROPICS_FIVE_ELEMENTS.tsv'), ['element', 'head', 'sentence', 'sentence_before_it', 'test_used_here', 'essay', 'author', 'address', 'printed_date', 'saved_copy_sha256'],
         [[e['element'], e['head'], e['sentence'], e['sentence_before'], e['test'], 'We Must Pace the Frontier, Part 2', 'Dario Amodei, Anthropic\'s chief executive',
           'https://darioamodei.com/post/we-must-pace-the-frontier-part-2', 'November 2026', e['sha256']] for e in el])
    # the government texts whole
    T = P('texts_of_the_bills')
    os.makedirs(T, exist_ok=True)
    idx = []
    for r in rows:
        src = r['text_page']
        name = os.path.basename(src)
        shutil.copyfile(P(src), os.path.join(T, name))
        rid = r['row']
        if rid in mi.BILLS:
            txt = mi.xml_text(P(src))
        elif src.endswith('.xml'):
            txt = mi.ca_text(P(src))
        elif rid == 'IL_SB315':
            txt = '\n\n'.join(mi.il_pages(P(src)))
        else:
            txt = mi.ny_text(P(src))
        tname = name.rsplit('.', 1)[0] + '.txt'
        with open(os.path.join(T, tname), 'w', encoding='utf-8') as f:
            f.write(txt + '\n')
        addr = ADDR.get(src, '')
        idx.append([r['label'], name, sha(os.path.join(T, name)), tname, sha(os.path.join(T, tname)), addr,
                    'plain text made by script from the government file (tools/make_release.py); the government file is the text'])
    wtsv(os.path.join(T, 'INDEX.tsv'), ['law_or_bill', 'government_file', 'sha256', 'plain_text_copy', 'plain_text_sha256', 'source_address', 'note'], idx)
    n_fed = sum(r['group'] == 'federal' for r in rows)
    n_state = sum(r['group'] == 'state' for r in rows)
    n_earlier = sum(r['group'] == 'earlier' for r in rows)
    n_pending = sum(any(c['mark'] == 'pending' for c in cells if c['row'] == r['row']) for r in rows)
    n_sent = sum(1 for c in cells if c['sentence'])
    wtsv(P('COUNTS_FOR_THE_README.tsv'), ['what', 'count'],
         [['federal bills read whole, as introduced (selected bills found so far)', n_fed], ['state law texts read whole (three laws; New York in two texts)', n_state],
          ['vetoed state bills read whole', n_earlier], ['laws or bills still pending', n_pending],
          ['operative sentences quoted word for word', n_sent], ['government texts held whole in texts_of_the_bills/', len(idx)]])

    cnt = tsv('COUNTS_FOR_THE_README.tsv')
    tpl = open(P('tools', 'README_TEMPLATE.md'), encoding='utf-8').read()
    lines = '\n'.join(f"- {c['what']}: {c['count']}" for c in cnt)
    with open(P('README.md'), 'w', encoding='utf-8') as f:
        f.write(tpl.replace('{COUNTS}', lines).replace('{N_FED}', str(n_fed)))


if __name__ == '__main__':
    main()
