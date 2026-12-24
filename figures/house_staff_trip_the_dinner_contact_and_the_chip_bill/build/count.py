"""Holds this page against its tables.  python3 -IB build/count.py --check      With copies of the sources: python3 -IB build/count.py --papers FOLDER  (needs pdftotext)"""
import hashlib,html,json,re,subprocess,sys,zipfile
from datetime import date
from pathlib import Path
O=Path(__file__).resolve().parent.parent; F=[]; bad=F.append
def rows(n):
    L=[l.split('\t') for l in (O/n).read_text(encoding='utf-8').rstrip('\n').split('\n')]
    if any(len(r)!=len(L[0]) for r in L): bad(n+': a line with too few or too many cells'); return []
    return [dict(zip(L[0],r)) for r in L[1:]]
G,P3,C,T12,Q,S=(*(rows('tables/'+n+'.tsv') for n in ('the_program','the_reports','what_came_after','the_filings','quotations')),rows('sources.tsv')); R,L=((O/n).read_text(encoding='utf-8') for n in ('README.md','LIMITS.md')); K={s['source_id']:s for s in S}; X=R+L; A=lambda i:K[i]['address'] if i in K else bad('no source '+i) or ''
flat=lambda x:x.replace('\u2019',"'").replace('\u2018',"'").replace('\u201c','"').replace('\u201d','"').replace('\u2011','-').replace('\u200b',''); cents=lambda x:round(float(x)*100); usd=lambda c:f'${c//100:,}.{c%100:02d}'
def need(w,t=R,k=1):
    if t.count(w)!=k: bad(f'{t.count(w)} times and not {k}: {w[:90]}')
def table(start,want):
    n=len(want); Z=R.split('\n'); i=next((k for k,l in enumerate(Z) if l.startswith(start)),None)
    if i is None or Z[i+2:i+2+n]!=want or (i+2+n<len(Z) and Z[i+2+n].startswith('|')): bad('the table '+start)
table('| When |',[f"| {g['when']} | {g['what']} |" for g in G]); table('| Who filed',[f"| [{r['who_filed_it']}]({A(r['source_id'])}) | {r['who_that_is']} | ${r['spent_on_lobbying']} | \"{r['export_controls_on_the_report']}\" |" for r in P3])
table('| Day |',[f"| [{c['day']}]({A(c['source_id'])}) | {c['what']} |" for c in C]); table('| Filing |',[f"| [{f['filing']}]({A(f['source_id'])}) | {f['office']} | ${float(f['transport']):,.2f} | {f['first_plan_page']} | {f['later_plan_page']} | {f['final_program_page']} | {f['travelers_answer_page']} |" for f in T12])
tot=sum(cents(f[k]) for f in T12 for k in ('transport','hotel','meals','booking_fee')); need(f'paid for it, {usd(tot)} by its own forms')
if len(T12)!=12 or len({f['filing'] for f in T12})!=12 or sum(f['later_plan_page']!='-' for f in T12)!=4 or any('-' in (f['first_plan_page'],f['final_program_page']) for f in T12): bad('the twelve filings or the four with the later plan')
if {(f['hotel'],f['meals'],f['booking_fee']) for f in T12}!={('915.66','351.65','100.00')}: bad('hotel, meals and fee')
if any(f['filing'] not in A(f['source_id']) for f in T12): bad('a filing with the address of another one')
if sum(f['transport']=='930.23' for f in T12)!=7: bad('seven with the same transport')
if [f['travelers_answer_page'] for f in T12]!='4 4 4 3 22 10 10 4 3 3 4 10'.split(): bad('the pages of the answers')
if [f['source_id'] for f in T12 if f['filing'] in('500031323','500031369','500031350')]!=['S26','S30','S33']: bad('the three filings under the table')
if (date(2025,6,16)-date(2025,5,15)).days!=32 or (date(2025,6,25)-date(2025,6,17)).days!=8: bad('the days')
if [(p['who_filed_it'],p['source_id'],p['spent_on_lobbying']) for p in P3]!=[('Center for AI Safety Action Fund','S4','30,000'),('Anthropic','S6','920,000'),('Americans for Responsible Innovation','S7','330,000')]: bad('the three reports')
if [(c['day'],c['source_id']) for c in C]!=[('June 25, 2025','S10'),('March 2, 2026','S11'),('July 14, 2026','S12'),('November 2026','S13'),('December 21, 2026','S14')]: bad('the days after')
if [g['when'] for g in G if '**' in g['what']]!=['June 16, 6:30 PM','June 17, 3:30 PM'] or len(G)!=8: bad('the two marked stops of the program')
if [(q['id'],q['source_id']) for q in Q]!=[(f'Q{i+1}',x) for i,x in enumerate('S2 S2 S2 S2 S4 S6 S7 S8 S3 S10 S11 S12 S13 S2 S16 S19 S25 S25 S15 S19 S2 S2 S2'.split())] or [s['source_id'] for s in S]!=[f'S{i}' for i in range(1,39)]: bad('ids of the quotations or sources')
for q in Q:
    if '"'+q['words']+'"' not in X: bad(q['id']+' does not stand on the page')
for w in ("# House staff got a free trip to San Francisco to learn about AI. The contact for the first dinner was a registered lobbyist, and that lobbyist's group was lobbying the House on an AI chip bill\n",'In June 2025 twelve people who work in the House got a trip to San Francisco, June 16 to 18.','The House also asks every traveler before the trip:','All twelve ticked "No".','names no contact for that dinner.',"Krovi is [the lobbyist of the Center for AI Safety Action Fund](","**No paper shows that Krovi planned or arranged the dinner or the trip.** The agenda doesn't say what a point of contact did, and another stop, the SLAC laboratory, has one, too.",'Claude, which is made by Anthropic, found these papers and wrote this page, and Anthropic is on the program.','Varun Krovi is the "Executive Director" of the Center for AI Safety Action Fund, says [its team page](','names one lobbyist, Venkatasatya Varun Krovi, and one bill:','came into the House on May 15, 2025, 32 days before the dinner.','that Dan Hendrycks wrote with Eric Schmidt and Alexandr Wang. Section 5.1.2 says:','All three told Congress that they were lobbying the House in those months, and export controls are on each list.',"So the form doesn't say which subject went to the House.",') is not the bill of 2025.**','The president had not signed it when this page was made.','of May 2, 2025 the sponsor ticked that it','shows $585,000 in gifts and grants and no other income. The public copy leaves out who gave, as the IRS does with the returns of public charities.','Trips were its largest program, $132,232,','Events were the second, $67,258.','reports [$50,000 to it in the same year](',"**None of these papers names a trip or a day, so they don't show that the form is wrong.**",'says [section 204 of the House','but not for a lobbyist who is registered on the subject of the trip.','so nothing here says that this rule was broken.','has 16 members now.',"Calidas's is of October 17, 2025, Appleton's of July 6, 2026.",'sit on it, too, by the reports for the same three months.','For such a sponsor the rule is strict: it','The first plan has that dinner at another restaurant and without a contact.',"The later plan has Krovi's name, and it's older than the final program: it still has a lecture by Sam Altman,",'that the final one no longer has.','The final program has the name in all twelve filings.','$915.66 for the hotel, $351.65 for meals and a booking fee of $100.','take the flight back from the sponsor, by their own forms after the trip. The first of the two has the same $930.23 for transport as six others.',"gives June 17 as the day of departure, the sponsor's form gives June 16."): need(w)
for w in ('Nothing here says that a rule or a law was broken.','lies in 4 of the 12 filings.',"Whether the committee had it before it approved the trip isn't known here.",'**Nothing here is against the staff.**','and each had answered the House\'s question about lobbyists with "No".','This page leaves them out',"No paper says that chips, export controls or a bill came up at the dinner or at Anthropic.",'Cisco and Andreessen Horowitz were on the program, too.','The $50,000 may have been for another event','No paper names Anthropic or the Center for AI Safety as a giver to the sponsor.',"We read that box for 248 trips of 2025 and 2026. On 169 it's the same tick, and on 49 the sponsor named another giver.",'so twelve is the number for the House alone.','are two bodies.','No paper says that the talk at the dinner followed it.','read by eye by Claude, twice.',"weren't asked for this page."): need(w,L)
if re.search(r'\(\d{3}\)\s*\d{3}-\d{4}|\d{3}-\d{3}-\d{4}',X+''.join((O/p).read_text(encoding='utf-8') for p in ('tables/the_program.tsv','tables/the_filings.tsv','tables/quotations.tsv'))): bad('a phone number')
for s in S:
    if '('+s['address']+')' not in X and s['source_id']!='S5': bad('source without a link: '+s['source_id'])
    if not re.fullmatch('[0-9a-f]{64}',s['sha256_of_the_saved_file']): bad('hash of '+s['source_id'])
for u in re.findall(r'\]\(([^)]+)\)',X):
    if u.startswith('http'):
        if u not in {s['address'] for s in S}: bad('address '+u)
    elif u!='CARD.png' and not (O/u).exists(): bad('no file '+u)
if '--papers' in sys.argv:
    D=Path(sys.argv[sys.argv.index('--papers')+1]); by={hashlib.sha256(p.read_bytes()).hexdigest():p for p in D.rglob('*') if p.is_file()}; norm=lambda t:re.sub(r'[\s-]+','',flat(t)); M={}
    def text(i):
        if i in M: return M[i]
        p=by.get(K[i]['sha256_of_the_saved_file'])
        if not p: bad('no copy of '+i); M[i]=''; return ''
        if p.suffix=='.pdf': t=subprocess.run(['pdftotext','-layout',str(p),'-'],capture_output=True).stdout.decode('utf-8','replace')
        elif p.suffix=='.zip': t=zipfile.ZipFile(p).read('2025Travel.txt').decode('utf-8','replace')
        else: t=p.read_text(encoding='utf-8',errors='replace'); t=t if p.suffix in('.json','.xml') else html.unescape(re.sub(r'<[^>]+>','',re.sub(r'(?s)<(script|style)\b.*?</\1>','',t)))
        M[i]=t; return t
    n=0
    for q in Q:
        if q['id'] in('Q14','Q22','Q23'): continue   # the form is a picture, read by eye
        if norm(q['words']) in norm(text(q['source_id'])): n+=1
        else: bad(q['id']+' is not in the copy of '+q['source_id'])
    print(n,'of',len(Q)-3,'quotations found in the papers, three stand on a picture')
    def has(i,*ws):
        t=norm(text(i)).lower()
        for w in ws:
            if norm(w).lower() not in t: bad(f'{i} does not have {w}')
    has('S4','30,000.00','Digitally Signed By: Venkatasatya Varun Krovi','Q2 (4/1 - 6/30)','U.S. HOUSE OF REPRESENTATIVES'); has('S6','920,000','Export Controls','U.S. HOUSE OF REPRESENTATIVES'); has('S5','910,000','Export Controls'); has('S7','330,000','Calidas','U.S. HOUSE OF REPRESENTATIVES'); has('S8','May 15, 2025','before it is exported'); has('S9','Varun Krovi Executive Director'); has('S36','Schuemann'); has('S37','Swartzfager'); has('S38','Maxfield'); has('S10','June 25, 2025','Co-Founder and Head of Policy, Anthropic'); has('S11','Varun Krovi on Mar 2, 2026'); has('S12','July 14, 2026','Chip Security Act'); has('S14','2026-12-21','Presented to President.'); has('S25','SEC. 4. CHIP SECURITY.'); has('S17','Innovative Future Collective','most substantial'); has('S18','Innovative Future Collective'); has('S21','Doug Calidas','Rachel Appleton'); has('S3','5.1.2','Dan Hendrycks','Eric Schmidt','Alexandr Wang')
    if len(re.findall(r'H\.R\. \d+|S\. \d+',text('S4')))!=1 or text('S4').count('Krovi')!=2: bad('one bill and one lobbyist on S4')
    z=[l.split('\t') for l in text('S20').splitlines() if 'Innovative Future' in l]
    if sorted(l[0].strip() for l in z)!=sorted(f['filing'] for f in T12): bad('the list of the House Clerk')
    x=text('S15')
    for k,v in (('CYContributionsGrantsAmt','585000'),('CYTotalRevenueAmt','585000'),('TaxPeriodEndDt','2025-12-31')):
        if f'<{k}>{v}</{k}>' not in x: bad('S15 '+k)
    if re.findall(r'<ExpenseAmt>(\d+)</ExpenseAmt>',x)[:3]!=['132232','67258','8859']: bad('the programs of S15')
    y=text('S16'); i=y.find('INNOVATIVE FUTURE COLLECTIVE')
    if i<0 or '<CashGrantAmt>50000</CashGrantAmt>' not in y[i:i+900]: bad('the $50,000 of S16')
    d={p['slug']:p['date'][:10] for p in json.loads(text('S22'))}
    if (d.get('calidas'),d.get('appleton'))!=('2025-10-17','2026-07-06'): bad('the days of the two pages')
    t=re.sub(r'\s+',' ',flat(text('S21'))).split('Advisory Committee',1)[-1]
    if sum(w in t for w in 'Appleton|Calidas|Calvert|Casey French|Gans|Geduldig|Maxfield|Petrella|David Planning|Roberti|Rolland|Tony Samp|Schuemann|Mike Smith|Swartzfager|Tanielian'.split('|'))!=16: bad('the 16 members')
print(len(G),'stops,',len(P3),'lobbying reports,',len(T12),'filings,',usd(tot)+',',len(Q),'quotations,',len(S),'sources')
for f in F: print('FAULT',f)
print('count: '+('FAIL' if F else 'PASS')); sys.exit(bool(F))
