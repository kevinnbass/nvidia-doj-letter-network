"""Steps A2-A4 counts, from the entry's tables/ and pages/ only (no state bulk file needed).
usage: python3 -B -I build/derive.py <entry_dir>
Reads tables/gifts.tsv, tables/committees.tsv, tables/possible_duplicates.tsv, tables/other_companies.tsv,
pages/ilga_sb315_status.html, pages/il_sb315_slips_export_*.dat, tables/slip_groups_rule.tsv, tables/field_rule.tsv
Writes tables/: by_month.tsv, headline.tsv, receivers.tsv, status_lines.tsv, act_dates.tsv, roles.tsv, slips.tsv, slips_by_group.tsv
and record/numbers.json (every number the cards print)."""
import csv, sys, os, re, html, json, glob, collections
csv.field_size_limit(10**9)
E = sys.argv[1]
T = lambda n: os.path.join(E, 'tables', n)


def R(n):
    f = open(T(n), encoding='utf-8'); first = f.readline()
    if not first.startswith('#'): f.seek(0)
    return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def W(n, head, rows, rule):
    with open(T(n), 'w', encoding='utf-8') as g:
        g.write('# ' + rule + '\n' + '\t'.join(head) + '\n')
        for x in rows: g.write('\t'.join(str(x.get(h, '')) for h in head) + '\n')


money = lambda a: f'${a:,.0f}'
both = [r for r in R('gifts.tsv') if r['counted'] == 'yes']
gifts = [r for r in both if r['on_cards'] == 'yes']
cm = {r['committee_id']: r for r in R('committees.tsv')}
poss = R('possible_duplicates.tsv')
SIGNED, FILED = '2026-07-06', '2026-05-11'
N = {}
amt = lambda rs: sum(float(r['Amount']) for r in rs)
N['total'] = amt(gifts); N['gifts'] = len(gifts); N['committees'] = len({r['CommitteeID'] for r in gifts})
co = [r for r in gifts if r['match_in'] == 'name']; pe = [r for r in gifts if r['match_in'] in ('employer', 'occupation')]
N['company_gifts'], N['company_dollars'] = len(co), amt(co)
N['people_gifts'], N['people_dollars'] = len(pe), amt(pe)
N['people'] = len({r['person_key'] for r in pe})  # one person per person_key (LastOnlyName | Address1 | employer)
N['people_names_as_printed'] = len({(r['LastOnlyName'].strip(), r['FirstName'].strip()) for r in pe})
N['people_gifts_not_IL'] = sum(1 for r in pe if r['State'].strip() != 'IL')
after = [r for r in gifts if r['RcvDate'][:10] > SIGNED]; before = [r for r in gifts if r['RcvDate'][:10] < FILED]
mid = [r for r in gifts if FILED <= r['RcvDate'][:10] <= SIGNED]
N['after_gifts'], N['after_dollars'] = len(after), amt(after)
N['before_gifts'], N['before_dollars'] = len(before), amt(before)
N['between_gifts'], N['between_dollars'] = len(mid), amt(mid)
N['first_date'] = min(r['RcvDate'][:10] for r in gifts); N['last_date'] = max(r['RcvDate'][:10] for r in gifts)
N['company_first_date'] = min(r['RcvDate'][:10] for r in co)
# both ways for the unproven pair(s): one gift counted once instead of twice
grp = collections.defaultdict(list)
for p in poss: grp[p['group']].append(p)
N['possible_extra_rows'] = sum(len(v) - 1 for v in grp.values()); N['possible_extra_dollars'] = sum((len(v) - 1) * float(v[0]['amount']) for v in grp.values())
N['total_both'] = amt(both); N['gifts_both'] = len(both)
N['after_dollars_both'] = amt([r for r in both if r['RcvDate'][:10] > SIGNED]); N['after_gifts_both'] = sum(1 for r in both if r['RcvDate'][:10] > SIGNED)
N['company_dollars_both'] = amt([r for r in both if r['match_in'] == 'name']); N['company_gifts_both'] = sum(1 for r in both if r['match_in'] == 'name')
# months
mrows = []
for m in range(1, 13):
    k = f'2026-{m:02d}'; a = [r for r in co if r['RcvDate'][:7] == k]; b = [r for r in pe if r['RcvDate'][:7] == k]
    mrows.append(dict(month=k, company_gifts=len(a), company_dollars=f'{amt(a):.2f}', people_gifts=len(b), people_dollars=f'{amt(b):.2f}', gifts=len(a) + len(b), dollars=f'{amt(a) + amt(b):.2f}'))
W('by_month.tsv', list(mrows[0].keys()), mrows, 'rows of gifts.tsv with on_cards = yes (the floor) by month of RcvDate (the date the committee reports it received the gift), 2026')
N['months'] = mrows
# receivers
rc = collections.defaultdict(list)
for r in gifts: rc[r['CommitteeID']].append(r)
rcb = collections.defaultdict(list)
for r in both: rcb[r['CommitteeID']].append(r)
order = sorted(rc, key=lambda c: (-amt(rc[c]), c))
cut = amt(rc[order[4]])
top = [c for c in order if amt(rc[c]) >= cut]
rrows = []
for i, c in enumerate(order, 1):
    d = cm.get(c, {})
    rrows.append(dict(rank=i, committee_id=c, committee_name=d.get('committee_name', ''), party_affiliation=d.get('party_affiliation', ''), candidates=d.get('candidates', ''),
                      gifts=len(rc[c]), dollars=f'{amt(rc[c]):.2f}', company_dollars=f"{amt([r for r in rc[c] if r['match_in'] == 'name']):.2f}",
                      people_dollars=f"{amt([r for r in rc[c] if r['match_in'] == 'employer']):.2f}", in_top=('yes' if c in top else 'no'),
                      possible_duplicate_rows=sum(1 for p in poss if p['committee_id'] == c), dollars_both_prints=f'{amt(rcb[c]):.2f}', gifts_both_prints=len(rcb[c]),
                      first_date=min(r['RcvDate'][:10] for r in rc[c]), last_date=max(r['RcvDate'][:10] for r in rc[c])))
W('receivers.tsv', list(rrows[0].keys()), rrows, 'rows of gifts.tsv with on_cards = yes (the floor) by committee, largest first (dollars_both_prints counts the unproven second print too); in_top = the five largest and every committee tied with the fifth; party as Committees.txt prints it')
N['top'] = [dict(r) for r in rrows if r['in_top'] == 'yes']
rest = [r for r in rrows if r['in_top'] == 'no']
N['top_dollars'] = sum(float(r['dollars']) for r in N['top']); N['top_count'] = len(N['top'])
N['rest_committees'], N['rest_dollars'], N['rest_gifts'] = len(rest), sum(float(r['dollars']) for r in rest), sum(int(r['gifts']) for r in rest)
N['party'] = dict(collections.Counter(r['party_affiliation'] or '(blank)' for r in rrows))
pt = collections.defaultdict(lambda: [0, 0, 0.0])
for r in rrows: k = r['party_affiliation'] or '(blank)'; pt[k][0] += 1; pt[k][1] += int(r['gifts']); pt[k][2] += float(r['dollars'])
W('by_party.tsv', ['party_affiliation', 'committees', 'gifts', 'dollars'], [dict(party_affiliation=k, committees=v[0], gifts=v[1], dollars=f'{v[2]:.2f}') for k, v in sorted(pt.items(), key=lambda x: -x[1][2])],
  'receivers.tsv by the party affiliation Committees.txt prints for each committee')
N['by_party'] = {k: v for k, v in pt.items()}
pre = [r for r in gifts if '2026-10-01' <= r['RcvDate'][:10] <= '2026-11-03']
N['oct1_to_nov3_gifts'], N['oct1_to_nov3_dollars'] = len(pre), amt(pre)
sen = [r for r in gifts if r['CommitteeID'] in ('34639', '40822')]
N['senator_dollars'] = amt(sen); N['senator_gifts'] = len(sen)
# status page lines
t = open(os.path.join(E, 'pages', 'ilga_sb315_status.html'), encoding='utf-8', errors='replace').read()
t = re.sub(r'<script.*?</script>|<style.*?</style>', '', t, flags=re.S)
L = [l.strip() for l in html.unescape(re.sub(r'<[^>]+>', '\n', t)).split('\n') if l.strip()]
W('status_lines.tsv', ['line', 'text'], [dict(line=i + 1, text=l) for i, l in enumerate(L)], 'the visible text of pages/ilga_sb315_status.html, one line per text node, numbered from 1 (build/derive.py makes it)')
a0 = L.index('Actions')
DATE = re.compile(r'^\d{1,2}/\d{2}/\d{4}$')
acts = []; i = a0 + 4
while i < len(L):
    if DATE.match(L[i]):
        j = i + 3
        while j < len(L) and not DATE.match(L[j]) and L[j] != 'Footer': j += 1
        acts.append(dict(line=i + 1, date=L[i], chamber=L[i + 1], action=' '.join(L[i + 2:j])))
        i = j
    else:
        if L[i] == 'Footer': break
        i += 1
WANT = [('filed', r'^Filed with Secretary by'), ('amendment_1_filed', r'^Senate Floor Amendment No\. 1 Filed with Secretary by'),
        ('senate_passed', r'^Third Reading - Passed;'), ('house_passed', r'^Third Reading - Short Debate - Passed'),
        ('sent_to_governor', r'^Sent to the Governor'), ('governor_approved', r'^Governor Approved'), ('effective', r'^Effective Date'), ('public_act', r'^Public Act')]
drows = []
for k, p in WANT:
    for a in acts:
        if re.search(p, a['action']): drows.append(dict(event=k, **a)); break
W('act_dates.tsv', ['event', 'date', 'chamber', 'action', 'line'], drows, 'SB 315 actions as pages/ilga_sb315_status.html prints them (line = tables/status_lines.tsv); the first action matching each event')
N['act'] = {d['event']: d for d in drows}
# roles of the top receivers' people, and the senator who filed the AI text
PEOPLE = {}
for r in N['top']:
    nm = r['candidates'].split(',')[0].strip(); PEOPLE[r['committee_id']] = nm
PEOPLE['34639'] = 'Mary Edly-Allen'
rl = []
for c, nm in PEOPLE.items():
    last = nm.split()[-1]
    hits = [a for a in acts if re.search(r'\b' + re.escape(last) + r'\b', a['action']) and not a['action'].startswith(('Senate Floor Amendment No. 2', 'Senate Floor Amendment No. 3', 'Senate Floor Amendment No. 4'))]
    sp = [i + 1 for i, l in enumerate(L[:a0]) if re.search(r'\b' + re.escape(last) + r'\b', l)]
    if not hits:
        rl.append(dict(committee_id=c, person=nm, role_as_printed='no role printed', date='', line='', in_sponsor_list_lines=' '.join(map(str, sp)) or 'none'))
    for a in hits:
        rl.append(dict(committee_id=c, person=nm, role_as_printed=a['action'], date=a['date'], line=a['line'], in_sponsor_list_lines=' '.join(map(str, sp)) or 'none'))
W('roles.tsv', ['committee_id', 'person', 'role_as_printed', 'date', 'line', 'in_sponsor_list_lines'], rl,
  'every SB 315 action on the status page whose text names the person (by last name; amendments 2-4 adopted lines left out), and the lines of the sponsor lists naming them; person from tables/committees.tsv (Candidates.txt)')
N['roles'] = rl
# slips
srows = []
for f in sorted(glob.glob(os.path.join(E, 'pages', 'il_sb315_slips_export_*.dat'))):
    for n, line in enumerate(open(f, encoding='utf-8', errors='replace').read().splitlines()[1:], 2):
        p = line.split('|')
        if len(p) < 7: continue
        srows.append(dict(export=os.path.basename(f), line=n, legislation=p[0], name=p[1], firm=p[2], representation=p[3], position=p[4], committee=p[5], scheduled=p[6]))
rule = R('slip_groups_rule.tsv'); field = {r['body'] for r in R('field_rule.tsv') if r['met'] == 'yes'}


def group(s):
    org = s['representation'] or s['firm']
    for r in rule:
        if r['how'] == 'field_rule':
            if org in field or s['firm'] in field: return r['group'], org
        elif re.search(r['pattern'], org, re.I) or re.search(r['pattern'], s['firm'], re.I):
            return r['group'], org
    return 'others', org


ix = open(os.path.join(E, 'pages', 'ilga_sb315_witness_slips_index.html'), encoding='utf-8', errors='replace').read()
DOCS = {m.group(1): m.group(2) for m in re.finditer(r'LegDocId=(\d+)[^"]*">(SB0315|Senate Amendment \d{3})</a>', ix)}
for s in srows:
    s['group'], s['organisation'] = group(s)
    s['document'] = DOCS.get(re.search(r'(\d+)\.dat$', s['export']).group(1), '')
W('slips.tsv', ['export', 'document', 'line', 'legislation', 'name', 'firm', 'representation', 'position', 'committee', 'scheduled', 'organisation', 'group'], srows,
  'every row of the five witness-slip exports as printed (export file and line; document = the label the witness-slip index page prints beside the export\'s LegDocId), with the organisation (Representation, else Firm) and its group by tables/slip_groups_rule.tsv')
gb = collections.Counter((s['scheduled'][:10], s['position'], s['group']) for s in srows)
N['slip_documents'] = DOCS
W('slips_by_group.tsv', ['hearing_date', 'position', 'group', 'slips', 'organisations'],
  [dict(hearing_date=k[0], position=k[1], group=k[2], slips=v, organisations='; '.join(sorted({s['organisation'] for s in srows if (s['scheduled'][:10], s['position'], s['group']) == k})))
   for k, v in sorted(gb.items())], 'slips.tsv counted by hearing date, position and group')
N['slips'] = srows
N['other_companies'] = R('other_companies.tsv')
json.dump(N, open(os.path.join(E, 'record', 'numbers.json'), 'w'), indent=1, default=str)
print('total', money(N['total']), 'gifts', N['gifts'], 'committees', N['committees'], 'after', money(N['after_dollars']), N['after_gifts'], 'before', money(N['before_dollars']),
      'top', [(r['committee_name'], r['dollars']) for r in N['top']], 'slips', len(srows))
