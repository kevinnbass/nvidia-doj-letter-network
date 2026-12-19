#!/usr/bin/env python3
"""Compute every number card SF7 prints from tables/cases.tsv; writes tables/counts.tsv (measure, value, rows, rule).
  python3 -I build/counts.py [entry folder]   (default: the folder above build/)"""
import csv, os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def cases(root=ROOT):
    with open(os.path.join(root, 'tables', 'cases.tsv'), encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def compute(cs):
    def sel(fn):
        r = [c['case'] for c in cs if fn(c)]
        return len(r), ' '.join(r)
    out = []
    def add(measure, fn, rule):
        n, ids = sel(fn); out.append(dict(measure=measure, value=n, rows=ids, rule=rule))
    add('cases', lambda c: True, 'every row of cases.tsv')
    add('cases the party itself stated', lambda c: c['how_known'] == 'own words', "how_known = own words (the party's own post, or its spokesperson to the press)")
    add('cases counted in the headline', lambda c: c['in_headline'] == 'yes', 'in_headline = yes')
    add('cases known only through a reporter', lambda c: c['how_known'] == 'reporter view', 'how_known = reporter view')
    add('tied to a rival AI company, by the record', lambda c: c['tied_to_rival'] == 'yes' and c['tie_source'] != '',
        'tied_to_rival = yes (tie_source names the quoted sentence that says so)')
    add('no tie to a rival in the record', lambda c: c['tied_to_rival'] == 'no', 'tied_to_rival = no')
    add('headline: no tie to a rival', lambda c: c['in_headline'] == 'yes' and c['tied_to_rival'] == 'no', 'in_headline = yes and tied_to_rival = no')
    add('access back, as the press reported', lambda c: c['back'] == 'yes', 'back = yes (every one by a press report)')
    add('access kept in part, as Anthropic said', lambda c: c['back'] == 'partly', 'back = partly')
    add('access back not stated', lambda c: c['back'] == 'not stated', 'back = not stated')
    return out


def write(root=ROOT):
    rs = compute(cases(root))
    with open(os.path.join(root, 'tables', 'counts.tsv'), 'w', encoding='utf-8') as f:
        f.write('measure\tvalue\trows\trule\n')
        for r in rs:
            f.write(f"{r['measure']}\t{r['value']}\t{r['rows']}\t{r['rule']}\n")
    return rs


if __name__ == '__main__':
    for r in write():
        print(r['measure'], r['value'], r['rows'])
