"""Fills the entry's README.md and LIMITS.md from build/templates/ with numbers from record/numbers.json and tables/ (no number typed).
usage: python3 -B -I build/docs.py <entry_dir>"""
import json, os, sys, csv
E = sys.argv[1]; N = json.load(open(os.path.join(E, 'record', 'numbers.json')))
m = lambda a: f'${float(a):,.0f}'
oc = {(r['company'], r['giver'][:5]): r for r in N['other_companies']}
CO = ('Meta', 'Google', 'Amazon', 'Anthropic', 'Microsoft', 'OpenAI', 'Nvidia', 'xAI')
dup = sum(1 for l in open(os.path.join(E, 'tables', 'duplicates.tsv')) if l[:1].isdigit())
ctl = list(csv.DictReader(open(os.path.join(E, 'tables', 'senator_committees_control.tsv')).readlines()[1:], delimiter='\t'))
rc = {r['committee_id']: r for r in csv.DictReader(open(os.path.join(E, 'tables', 'receivers.tsv')).readlines()[1:], delimiter='\t')}
F = dict(total=m(N['total']), gifts=N['gifts'], committees=N['committees'], after_dollars=m(N['after_dollars']), possible_extra_dollars=m(N['possible_extra_dollars']),
         total_both=m(N['total_both']), gifts_both=N['gifts_both'], after_dollars_both=m(N['after_dollars_both']), after_gifts=N['after_gifts'], after_gifts_both=N['after_gifts_both'], people=N['people'], people_gifts=N['people_gifts'], people_dollars=m(N['people_dollars']), company_gifts=N['company_gifts'], company_dollars=m(N['company_dollars']), not_il=N['people_gifts_not_IL'], before_gifts=N['before_gifts'], rest_committees=N['rest_committees'],
         senator_dollars=m(N['senator_dollars']), before_dollars=m(N['before_dollars']), between_dollars=m(N['between_dollars']), company_first_date=N['company_first_date'],
         pre_gifts=N['oct1_to_nov3_gifts'], pre_dollars=m(N['oct1_to_nov3_dollars']), proven_pairs=dup, senator_rows=ctl[1]['rows'],
         raoul=m(rc['18261']['dollars']), raoul_both=m(rc['18261']['dollars_both_prints']), company_both=m(N['company_dollars_both']), company_gifts_both=N['company_gifts_both'],
         party_line='; '.join(f"{k}: {v[0]} committees, {v[1]} gifts, {m(v[2])}" for k, v in sorted(N['by_party'].items(), key=lambda x: -x[1][2])),
         base_notco='; '.join(f"{k} {m(oc[(k, 'name ')]['dollars_statewide'])} in {oc[(k, 'name ')]['rows_statewide']} rows" for k in CO if (k, 'name ') in oc and int(oc[(k, 'name ')]['rows_statewide'])),
         base_company='; '.join(f"{k} {m(oc[(k, 'the c')]['dollars_statewide'])} in {oc[(k, 'the c')]['rows_statewide']} rows" for k in CO),
         base_people='; '.join(f"{k} {m(oc[(k, 'peopl')]['dollars_statewide'])} in {oc[(k, 'peopl')]['rows_statewide']} rows" for k in CO),
         base_top5='; '.join(f"{k} {m(float(oc[(k, 'the c')]['dollars_to_top5']) + float(oc[(k, 'peopl')]['dollars_to_top5']))}" for k in CO))
st = list(csv.DictReader(open(os.path.join(E, 'tables', 'secure_ai_project_totals.tsv')).readlines()[1:], delimiter='\t'))
F['sai'] = '; '.join(f"committee {r['committee_id']}: {r['rows']} rows, {m(r['dollars'])}, or {r['rows_if_equal_rows_were_one']} rows, {m(r['dollars_if_equal_rows_were_one'])} if equal rows were one item, {r['first_date']} to {r['last_date']}" for r in st)
F['anthropic_people_raw'] = m(oc[('Anthropic', 'peopl')]['dollars_statewide'])
F['raoul_first'], F['raoul_last'] = rc['18261']['first_date'], rc['18261']['last_date']
for n in ('README.md', 'LIMITS.md'):
    open(os.path.join(E, n), 'w').write(open(os.path.join(E, 'build', 'templates', n)).read().format(**F))
print('docs written')
