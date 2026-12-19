"""A1: set tables/gifts.tsv against the scoping round's table (isbe_anthropic_gifts_unique.tsv, 102 rows) row by row.
usage: python3 -B -I build/compare_scoping.py <entry_dir> <scoping_table>   writes tables/against_the_scoping_table.tsv"""
import csv, sys, os
E, S = sys.argv[1:3]
rd = lambda p: list(csv.DictReader([l for l in open(p, encoding='utf-8') if not l.startswith('#')], delimiter='\t', quoting=csv.QUOTE_NONE))
g = rd(os.path.join(E, 'tables', 'gifts.tsv')); s = rd(S)
byid = {r['ID']: r for r in g}
dup_of = {}
for r in g:
    if r['counted'].startswith('no: printed again, row '): dup_of[r['ID']] = r['counted'].split()[-1]
out = []; seen = set()
for r in s:
    i = r['isbe_row_id']; mine = byid.get(i)
    if not mine: out.append(dict(scoping_row_id=i, my_row_id='', difference='row id not in my table', amount=r['amount'])); continue
    if mine['counted'] == 'yes': seen.add(i); same = abs(float(mine['Amount']) - float(r['amount'])) < .005 and mine['RcvDate'][:10] == r['rcv_date'] and mine['CommitteeID'] == r['committee_id']
    else: seen.add(dup_of.get(i, '')); same = True
    out.append(dict(scoping_row_id=i, my_row_id=i if mine['counted'] == 'yes' else dup_of.get(i, ''), difference='none' if same and mine['counted'] == 'yes' else ('same gift; I count the quarterly row ' + dup_of.get(i, '') + ' of the proven pair' if same else 'amount, date or committee differ'), amount=r['amount']))
for r in g:
    if r['counted'] == 'yes' and r['ID'] not in seen:
        out.append(dict(scoping_row_id='', my_row_id=r['ID'], difference='in my table, not in the scoping table (' + r['committee_name'] + ', ' + r['RcvDate'][:10] + ', ' + r['LastOnlyName'] + ' ' + r['FirstName'] + '; match_in ' + r['match_in'] + '; on_cards ' + r['on_cards'][:3].strip(':') + ')', amount=r['Amount']))
with open(os.path.join(E, 'tables', 'against_the_scoping_table.tsv'), 'w') as f:
    f.write('# tables/gifts.tsv (counted rows) against the scoping round\'s isbe_anthropic_gifts_unique.tsv, row by row\nscoping_row_id\tmy_row_id\tdifference\tamount\n')
    for o in out: f.write('\t'.join(o[k] for k in ('scoping_row_id', 'my_row_id', 'difference', 'amount')) + '\n')
import collections; print(collections.Counter(o['difference'][:40] for o in out))
