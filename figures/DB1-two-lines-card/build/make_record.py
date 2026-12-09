"""Builds record.tsv (every value the card and its notes use, one row each), elements.tsv (every text drawn on the card) and
quotes.tsv (every quotation of this folder, whole, with whose words it is and where it is printed) from the tables of record/ and
build/card.tsv.

record/words.tsv holds the four parties' words and the bill's and the framework's sentences as their sources print them
(as_printed) and as this folder writes them (as_written_here), with the changes between the two named (straight quotation marks; an
exponent the source's text prints flat, read as a superscript; a footnote mark left off; a cut, marked "..."). record/definitions.tsv
holds the two lines the card compares, with how each exponent was read; record/posts.tsv the three posts' addresses and time stamps.
The few values that are typed here (the bill's number, the day it was introduced, the framework's month, Semafor's day) stand in
TYPED below with their sources.

In elements.tsv a superscript is written "10^25": build/build.py draws the digits after "^" as a superscript.

Usage: python3 -I -B build/make_record.py [--folder <the folder to write in; default: this one>]
Writes record.tsv, elements.tsv and quotes.tsv (it refuses files that exist); removes nothing.
"""
import argparse
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
MONTHS = ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.']
NUMBER_WORDS = {10: 'ten', 100: 'a hundred'}

# id, value, what, source (the source's own words in the last column)
TYPED = [
    ('B.num', 'H.R. 9925', "the bill's number", 'D2', 'H. R. 9925'),
    ('B.short', 'FRONTIER Act', "the bill's short title", 'D2', "the ``FRONTIER Act''"),
    ('B.introduced', 'July 23, 2026', 'the day the bill was introduced', 'D3', '<introducedDate>2026-07-23'),
    ('FW.date', 'June 2026', 'the month the framework prints on its cover and its pages', 'D1', "Anthropic's Advanced AI Framework — June 2026"),
    ('A.role', 'Anthropic CEO', "Dario Amodei's own profile line on X, as saved with his post of Dec. 7, 2026", 'X2', 'Anthropic CEO. http://darioamodei.com'),
    ('SEM.day', 'Oct. 20, 2026', "the day of Semafor's article (its address holds 10/20/2026)", 'N1', 'semafor.com/article/10/20/2026/'),
]


def tsv(p):
    lines = Path(p).read_text().rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:]]


def day(d):
    return f'{MONTHS[d.month - 1]} {d.day}, {d.year}'


def eastern(d):
    """US Eastern time of a UTC moment in 2026 (daylight time from March 8 to Nov. 1, 2026, at 2 AM local)."""
    start = datetime(2026, 3, 8, 7, tzinfo=timezone.utc)
    end = datetime(2026, 11, 1, 6, tzinfo=timezone.utc)
    return d + timedelta(hours=-4 if start <= d < end else -5)


def money_words(n):
    if n % 1_000_000_000 == 0:
        return f'${n // 1_000_000_000} billion'
    if n % 1_000_000 == 0:
        return f'${n // 1_000_000} million'
    raise ValueError(n)


def records(F):
    rows = []  # id, kind, value, what, source, source_words

    def add(*r):
        rows.append(r)
    W = {r['id']: r for r in tsv(F / 'record' / 'words.tsv')}
    D = {r['id']: r for r in tsv(F / 'record' / 'definitions.tsv')}
    X = {r['source_id']: r for r in tsv(F / 'record' / 'posts.tsv')}
    for i, r in W.items():
        add(i, 'quotation', r['as_written_here'], f"{r['whose_words']}: {r['place_in_the_source']}", r['source_id'], r['as_printed'])
    for i, v, what, src, sw in TYPED:
        add(i, 'text', v, what, src, sw)
    for k, r in D.items():
        tag = 'FW' if k == 'DEF.fw' else 'B'
        assert W[r['words_id']]['as_written_here'].count(r['the_number_read']) == 1, k
        add(f'{tag}.exp', 'counted', r['exponent'], f"the exponent of the line in {r['document']}, {r['section_or_item']}: {r['how_the_exponent_was_read']}",
            'D1' if tag == 'FW' else 'D2; D4; D5', r['the_number_read'])
    fe, be = int(D['DEF.fw']['exponent']), int(D['DEF.bill']['exponent'])
    ratio = 10 ** (be - fe)
    add('RATIO', 'counted', str(ratio), "how many times the bill's line is the framework's: 10 to the power of the bill's exponent less the framework's", 'FW.exp; B.exp', '')
    add('RATIO.words', 'counted', NUMBER_WORDS[ratio], 'RATIO in words', 'RATIO', '')
    for sid, r in X.items():
        d = datetime.strptime(r['stamped_utc'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        e = eastern(d)
        ct = e - timedelta(hours=1)
        add(f'{sid}.stamp', 'text', r['stamped_utc'], f"the time stamp of {r['author']}'s post, UTC", sid, r['address'])
        add(f'{sid}.day_utc', 'counted', day(d), 'its day in UTC', f'{sid}.stamp', '')
        add(f'{sid}.day_et', 'counted', day(e), 'its day in US Eastern time', f'{sid}.stamp', '')
        add(f'{sid}.ct', 'counted', f"{ct.strftime('%I:%M %p').lstrip('0')} on {day(ct)}", 'its time in US Central time', f'{sid}.stamp', '')
        if day(d) == day(e):
            add(f'{sid}.day', 'counted', day(d), 'its day, the same in UTC and in US Eastern time', f'{sid}.stamp', '')
    b15 = W['B.def15']['as_printed']
    rev = int(re.search(r'gross revenues in excess of \$([\d,]+);', b15).group(1).replace(',', ''))
    spend = int(re.search(r'not less than \$([\d,]+) in AI-related development expenditures', b15).group(1).replace(',', ''))
    months = re.search(r'preceding (\d+)-month period', b15).group(1)
    add('B.rev', 'counted', money_words(rev), "Sec. 2(15)(A): \"in excess of\" this, in gross revenues", 'B.def15', f'${rev:,}')
    add('B.spend', 'counted', money_words(spend), 'Sec. 2(15)(B): "not less than" this, in AI-related development expenditures', 'B.def15', f'${spend:,}')
    add('B.months', 'counted', months, 'Sec. 2(15): the period counted, in months', 'B.def15', f'{months}-month')
    add('B.def11.money', 'counted', 'no', 'whether Sec. 2(11), "frontier developer", names an amount of money', 'B.def11', str('$' in W['B.def11']['as_printed']))
    return rows, W


def fill(frame, R):
    def one(m):
        k = m.group(1)
        if k not in R:
            sys.exit(f'make_record: [[{k}]] has no row in record.tsv')
        return R[k]
    return re.sub(r'\[\[([^\]]+)\]\]', one, frame)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--folder', default=str(HERE.parent))
    F = Path(ap.parse_args().folder)
    for n in ('record.tsv', 'elements.tsv', 'quotes.tsv'):
        if (F / n).exists():
            sys.exit(f'refused: {n} exists')
    rows, W = records(F)
    R = {r[0]: r[2] for r in rows}
    assert len(R) == len(rows), 'an id twice'
    with open(F / 'record.tsv', 'x') as f:
        f.write('id\tkind\tvalue\twhat\tsource\tsource_words\n')
        for r in rows:
            f.write('\t'.join(r) + '\n')
    card = tsv(HERE / 'card.tsv')
    els = []
    for c in card:
        keys = re.findall(r'\[\[([^\]]+)\]\]', c['text'])
        els.append([c['element_id'], c['row'], c['kind'], c['size_px_on_1500'], fill(c['text'], R), '; '.join(keys)])
    with open(F / 'elements.tsv', 'x') as f:
        f.write('element_id\trow\tkind\tsize_px_on_1500\ttext\trests_on\n')
        for e in els:
            f.write('\t'.join(e) + '\n')
    S = {r['source_id']: r for r in tsv(F / 'sources.tsv')}
    texts = {}
    for n in ('elements.tsv', 'LIMITS.md', 'claims.tsv', 'record.tsv'):
        if (F / n).exists():
            texts[n] = (F / n).read_text()
    with open(F / 'quotes.tsv', 'x') as f:
        f.write('id\tquotation_as_written_here\twhole_sentence_as_the_source_prints_it\tchanges\twhose_words\tsource_id\tsource_address\tplace_in_the_source\tprinted_in\n')
        for i, r in W.items():
            q = r['as_written_here']
            core = q.replace('... ', '').replace(' ...', '')
            printed = [n for n, t in texts.items() if core in t]
            if any(core in e[4] for e in els):
                printed.append('figure.png; figure.html')
            f.write('\t'.join([i, q, r['as_printed'], r['changes'] or 'none', r['whose_words'], r['source_id'], S[r['source_id']]['public_address'],
                               r['place_in_the_source'], '; '.join(printed)]) + '\n')
    print(f'make_record: record.tsv {len(rows)} rows; elements.tsv {len(els)} texts; quotes.tsv {len(W)} quotations')


if __name__ == '__main__':
    main()
