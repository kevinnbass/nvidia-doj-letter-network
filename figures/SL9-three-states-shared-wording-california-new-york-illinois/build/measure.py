#!/usr/bin/env python3
"""measure.py: this entry's own program for the measure of OVERLAP_RULE.md sections 3 to 5, written from the rule's words
alone (not from build/overlap.py's measure). It reads the units as cut from the official prints by build/count.py (the
rule's section 2, the SL4 entry's cutter) and normalises and measures them again by its own code.
  python3 -I -B build/measure.py <units_dir> <out_dir>
Writes three_way_this_entry.tsv (every Illinois unit: its share and class against California's law and against New York's
text, by this program) and its counts."""
import csv, os, re, sys

csv.field_size_limit(10 ** 7)
TOK = {'STATE': 'qqstateqq', 'STATEPEOPLE': 'qqstatepeopleqq', 'thispart': 'qqthispartqq', 'office': 'office'}
# rule 3.5, as listed (the Illinois "Agency" entry is the capitalised defined term only: handled apart below)
SWAPS = [(p, 'STATE') for p in ('the state of new york', 'new york state', 'new york', 'the state of california', 'california',
                                'the state of illinois', 'illinois')]
SWAPS += [(p, 'STATEPEOPLE') for p in ('new yorkers', 'californians', 'illinoisans', 'residents of illinois')]
SWAPS += [(p, 'office') for p in ('office of emergency services',
                                  'the illinois emergency management agency and office of homeland security')]
SWAPS += [(p, 'thispart') for p in ('this article', 'this chapter', 'this act')]
SWAPS.append(('Agency', 'office'))  # case-sensitive, Illinois' defined term
SWAPS.sort(key=lambda x: -len(x[0]))  # longest phrase first


def norm(text, swaps=True):
    t = text.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    t = re.sub(r'(?<=[A-Za-z])-\s+(?=[a-z])', '', t)       # 3.1 a line-end hyphen joined
    t = re.sub(r'(?<=[A-Za-z])-(?=[A-Za-z])', '', t)       # 3.1 every hyphen between letters deleted
    if swaps:                                              # 3.5 before 3.3 and 3.4
        for p, b in SWAPS:
            flags = 0 if p == 'Agency' else re.I
            # the neutral word keeps a following "'s" as part of it (rule 3.2): "Agency's" = "office's"
            t = re.sub(r'(?<![A-Za-z])' + re.escape(p) + r"(?![A-Za-z])('?)", lambda m, w=TOK[b]: ' ' + w + (m.group(1) or ' '), t, flags=flags)
    t = t.lower()                                          # 3.2
    t = re.sub(r'\((?:[a-z]{1,4}|\d{1,3})\)', ' ', t)      # 3.4 markers inside a sentence
    t = t.replace('\u00a7', ' ')
    t = re.sub(r'(?<![\d.])\d+(?:\.\d+)+(?![\d])', ' ', t)  # 3.4 section numbers with a dot (22757.12)
    t = re.sub(r'(?<!\d)142\d(?!\d)', ' ', t)              # 3.4 the numbers 1420 to 1429
    t = re.sub(r"[^a-z0-9' ]", ' ', t)                     # 3.3 punctuation but the apostrophe
    return t.split()


def share(u, v, vgrams, vjoin):
    n = len(u)
    if n < 6:  # 4 or 5 words: whole, in order, consecutively in V
        return 1.0 if (' ' + ' '.join(u) + ' ') in vjoin else 0.0
    cov = [False] * n
    for i in range(n - 5):
        if tuple(u[i:i + 6]) in vgrams:
            for k in range(i, i + 6):
                cov[k] = True
    return sum(cov) / n


def best(u, targets):
    b, bs = None, -1.0
    for t in targets:
        s = share(u, t['w'], t['g'], t['j'])
        if s > bs:  # ties: the first in the target's order
            b, bs = t, s
    return b, bs


def klass(s):
    return 'the same words' if s >= 0.9 else 'mostly the same words' if s >= 0.5 else 'partly' if s >= 0.2 else 'its own'


def load(path, swaps=True):
    with open(path, encoding='utf-8', newline='') as f:
        rows = [r for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE) if r['kind'] == 'UNIT']
    for r in rows:
        r['w'] = norm(r['text'], swaps)
        r['g'] = {tuple(r['w'][i:i + 6]) for i in range(len(r['w']) - 5)}
        r['j'] = ' ' + ' '.join(r['w']) + ' '
    return rows


def three(ca, ny, line):
    a, b = ca >= line, ny >= line
    return 'in both' if a and b else "in California's words only" if a else "in New York's words only" if b else 'in neither'


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    il, sb, ny = (load(os.path.join(src, f'units_{n}.tsv')) for n in ('IL', 'SB53', 'S8828'))
    rows = []
    for u in il:
        tc, sc = best(u['w'], sb)
        tn, sn = best(u['w'], ny)
        rows.append([u['uid'], u['section'], str(len(u['w'])), tc['uid'], '%.1f' % (100 * sc), klass(sc), tn['uid'], '%.1f' % (100 * sn),
                     klass(sn), three(sc, sn, 0.9), three(sc, sn, 0.5), u['text']])
    with open(os.path.join(out, 'three_way_this_entry.tsv'), 'w', encoding='utf-8') as f:
        f.write('il_uid\til_section\tn_words_this_program\tbest_ca_uid\tca_share_pct\tca_class\tbest_ny_uid\tny_share_pct\tny_class\t'
                'three_way_at_90\tthree_way_at_50\til_unit\n')
        for r in rows:
            f.write('\t'.join(x.replace('\t', ' ') for x in r) + '\n')
    cnt = {}
    for r in rows:
        for k in ('90:' + r[9], '50:' + r[10], 'ca:' + r[5], 'ny:' + r[8]):
            cnt[k] = cnt.get(k, 0) + 1
    with open(os.path.join(out, 'counts_this_entry.tsv'), 'w', encoding='utf-8') as f:
        f.write('key\tvalue\n')
        f.write(f'units\t{len(rows)}\n')
        for k in sorted(cnt):
            f.write(f'{k}\t{cnt[k]}\n')
    # controls: each text against itself (100%); a planted unit of made-up words (0%); Illinois with every unit's words
    # reversed against New York (no unit of six or more words at 90%)
    ctl = []
    ctl.append(('Illinois against itself: minimum share', min(best(u['w'], il)[1] for u in il)))
    fake = norm('The Quantum Lighthouse Board shall certify every zeppelin flight over Lake Michigan before noon daily.')
    ctl.append(('planted unit against New York', best(fake, ny)[1]))
    rev = [list(reversed(u['w'])) for u in il if len(u['w']) >= 6]
    ctl.append(('Illinois reversed against New York: units at 90%', sum(1 for w in rev if best(w, ny)[1] >= 0.9)))
    with open(os.path.join(out, 'controls_this_entry.tsv'), 'w', encoding='utf-8') as f:
        f.write('control\tvalue\n' + ''.join(f'{a}\t{b}\n' for a, b in ctl))
    print(' '.join(f'{k}={cnt[k]}' for k in sorted(cnt) if k.startswith('90:')), '|', ctl)


if __name__ == '__main__':
    main()
