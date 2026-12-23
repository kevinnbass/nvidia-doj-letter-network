"""Holds this page against its tables.  python3 -IB build/count.py --check   (--web also asks the two official records, OpenAI, Anthropic and the news sites)"""
import html,re,sys,urllib.request
from datetime import date
from pathlib import Path
O=Path(__file__).resolve().parent.parent; F=[]; bad=F.append
def rows(n):
    L=[l.split('\t') for l in (O/n).read_text().rstrip('\n').split('\n')]
    if any(len(r)!=len(L[0]) for r in L): bad(n+': a line with too few or too many cells'); return []
    return [dict(zip(L[0],r)) for r in L[1:]]
Q=rows('tables/quotations.tsv'); S=rows('sources.tsv'); T=rows('tables/three_answers.tsv')
RAW=(O/'README.md').read_text(); PIC='\n'.join(re.findall(r'^!\[.*$',RAW,re.M)); R=re.sub(r'^!\[.*$','',RAW,flags=re.M); X=(O/'LIMITS.md').read_text(); A=R+X
def need(w,t=R,n=1):
    if t.count(w)!=n: bad(f'{t.count(w)} times and not {n}: {w[:90]}')
if sorted((s['source_id'] for s in S),key=lambda x:int(x[1:]))!=[f'S{i}' for i in range(1,11)] or sorted((q['id'] for q in Q),key=lambda x:int(x[1:]))!=[f'Q{i}' for i in range(1,35)]: bad('ids of the sources or passages')
if [q['source_id'] for q in Q]!='S1 S1 S1 S1 S1 S2 S2 S2 S2 S2 S3 S3 S3 S3 S6 S4 S4 S4 S5 S5 S5 S7 S7 S8 S4 S1 S1 S1 S1 S1 S1 S2 S2 S5'.split(): bad('a passage with another source')
P={q['id']:q for q in Q}
if [P[k]['place'].split(',')[0] for k in ('Q1','Q2','Q3','Q4','Q5','Q6','Q7','Q8','Q9','Q10','Q26','Q27','Q28','Q29','Q30','Q31','Q33','Q34')]!=['page 32','page 33','page 33','page 27','page 27','page 39','page 39','page 40','page 40','page 39','page 26','page 26','page 34','page 34','page 31','page 46','page 26','page 26']: bad('the page of a passage')
for q in Q: need('"'+q['words'],R)
for s in S:
    if '('+s['address']+')' not in A: bad('source without a link: '+s['source_id'])
    if not re.fullmatch('[0-9a-f]{64}',s['sha256_of_the_saved_file']): bad('hash of '+s['source_id'])
if [(t['day'],t['answer'],t['passage']) for t in T]!=[('2023-05-16','yes','Q1'),('2025-05-08','no','Q7'),('2026-12-23','yes','Q11')]: bad('the three answers')
for t in T:
    d=date.fromisoformat(t['day']); need(f"| {d.strftime('%B')} {d.day}, {d.year} | ["); line=[x for x in R.split('\n') if x.startswith(f"| {d.strftime('%B')} {d.day}, {d.year} | [")]
    if len(line)!=1 or '"'+P[t['passage']]['words']+'"' not in line[0] or not line[0].split(' | ')[-1].startswith(t['answer']+', '): bad('the row of '+t['day'])
ad={s['source_id']:s['address'] for s in S}; need('[page 32]('+ad.get('S9','')+')'); need('[page 39]('+ad.get('S10','')+')')
words=[q['words'] for q in Q]+['disastrous']
for x in re.findall(r'"([^"\n]+)"',A+'\n'+PIC):
    if not any(x.rstrip('.') in w for w in words): bad('a passage that is in no table: '+x[:80])
L1=PIC.split('\n')
if len(L1)!=1 or not L1[0].endswith('](CARD.png)') or RAW.split('\n')[2]!=L1[0]: bad('the picture line')
for w in ('One question, three answers of Sam Altman, each with a switch.','2023, on: AI should be licensed.','2025, off: heavy-handed prior approval by the government would be disastrous.','2026, on: limits, and a safety case for going beyond them.',"Below, OpenAI and Anthropic, who tested each other's models once."): need(w,PIC)
for w in ('Sam Altman said yes in 2023, no in 2025, and yes in 2026','a senator asked Altman about a heavy-handed process of prior approval, and Altman said that it would be disastrous.','The record notes laughter.','OpenAI took it to Washington on December 15, 2026','on August 27, 2025 both published what they had found','They tested the models through the access for programmers, not ChatGPT or the Claude app.','A second round that both published was looked for on December 23, 2026 and not found.','The Information reported in September 2026',"Models that aren't released yet were left out of it.",'an AI model made by Anthropic. Anthropic is OpenAI\'s rival','no, not with a heavy-handed process','wanted one light rule for the whole country',"This page looks at one thing only, whether a company has to ask the government first."): need(w)
for w in ('**Why the answer changed.**','**The three questions were not the same.**','**Altman was not against all rules in 2025.**','**What others have written.**','**What the tests of 2025 say about today.**','**Whether there was a second round.**','**What the states have to do with it.**'): need(w,X)
if '--web' in sys.argv:
    n=lambda t:re.sub(r'\s+([.,;:])',r'\1',re.sub(r'\s+',' ',t.replace('\u2019',"'").replace('\u2018',"'").replace('\u201c','"').replace('\u201d','"').replace('\u2011','-').replace('\u2060','').replace('\xa0',' ')))
    for s in S:
        if s['source_id'] in ('S3','S9','S10'): continue
        t=urllib.request.urlopen(urllib.request.Request(s['address'],headers={'User-Agent':'Mozilla/5.0'}),timeout=50).read().decode('utf8','replace')
        if s['source_id']=='S1': t=re.sub(r'(\w)-\n(\w)',r'\1\2',t)
        t=n(html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',t,flags=re.S))))
        for q in Q:
            if q['source_id']==s['source_id'] and n(q['words']) not in t: bad('not on the page today: '+q['id'])
    print('asked the two records, OpenAI, Anthropic and three news sites')
print('\n'.join('WRONG '+f for f in F) if F else f'{len(Q)} passages, {len(S)} sources, {len(T)} answers'); print('count: FAIL' if F else 'count: PASS'); sys.exit(bool(F))
