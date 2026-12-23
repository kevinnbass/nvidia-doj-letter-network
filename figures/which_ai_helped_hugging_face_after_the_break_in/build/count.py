"""Holds this page against its tables.  python3 -IB build/count.py --check   (--web also asks Hugging Face, Nvidia and Anthropic's help page)"""
import html,re,sys,urllib.request
from pathlib import Path
O=Path(__file__).resolve().parent.parent; F=[]; bad=F.append
def rows(n):
    L=[l.split('\t') for l in (O/n).read_text().rstrip('\n').split('\n')]
    if any(len(r)!=len(L[0]) for r in L): bad(n+': a line with too few or too many cells'); return []
    return [dict(zip(L[0],r)) for r in L[1:]]
Q=rows('tables/quotations.tsv'); S=rows('sources.tsv'); W=rows('tables/words_in_the_letter.tsv')
RAW=(O/'README.md').read_text(); PIC='\n'.join(re.findall(r'^!\[.*$',RAW,re.M)); R=re.sub(r'^!\[.*$','',RAW,flags=re.M); X=(O/'LIMITS.md').read_text(); A=R+X
def need(w,t=R,n=1):
    if t.count(w)!=n: bad(f'{t.count(w)} times and not {n}: {w[:90]}')
if [s['source_id'] for s in S]!=[f'S{i}' for i in range(1,11)] or [q['id'] for q in Q]!=[f'Q{i}' for i in range(1,28)]: bad('ids of the sources or passages')
if [q['source_id'] for q in Q]!='S1 S1 S3 S3 S1 S1 S10 S2 S2 S1 S2 S2 S2 S6 S6 S6 S7 S5 S5 S5 S4 S4 S4 S8 S8 S9 S9'.split(): bad('a passage with another source')
P={q['id']:q['place'] for q in Q}
if [P.get(k) for k in ('Q21','Q22','Q23')]!=['page 5','page 6','page 6']: bad('the page of a passage of the letter')
for q in Q: need('"'+q['words'],A)
for s in S:
    if '('+s['address']+')' not in A: bad('source without a link: '+s['source_id'])
    if not re.fullmatch('[0-9a-f]{64}',s['sha256_of_the_saved_file']): bad('hash of '+s['source_id'])
for w in W: need(f"| {w['word']} | {w['times_in_the_letter']} | {w['note']} |")
D={w['word']:w['times_in_the_letter'] for w in W}
if [w['word'] for w in W]!=['Hugging Face','OpenAI','open-weight','Anthropic','Claude','GLM','guardrail','refused'] or [D[k] for k in ('Anthropic','Claude','GLM','guardrail','refused')]!=['1','0','0','0','0']: bad('the words in the letter')
words=[q['words'] for q in Q]
for x in re.findall(r'"([^"\n]+)"',A+'\n'+PIC):
    if not any(x.rstrip('.') in w for w in words): bad('a passage that is in no table: '+x[:80])
for w in ('In July 2026 AI models of OpenAI broke into Hugging Face','[July 27, 2026]','[July 16, 2026]','[OpenAI wrote on July 21, 2026]','GLM-5.2 is an open model of the Chinese company Z.ai.','On September 3, 2026 [Nvidia','On December 20, 2026 Senators Chuck Schumer, Elizabeth Warren, Maria Cantwell and Adam Schiff wrote','seven pages','Page 5: "','Page 6: "','Since October 6, 2026','an AI model made by Anthropic. This page is about Claude'): need(w)
for w in ('**Claude was not the only one.**','names only Claude','**It is no argument against safety measures.**','**The program was there in July.**','Whether Hugging Face had applied is not known.','**In June the government had a hand in the rules of one of the two models.**','On June 12, 2026','on June 30','Opus was not under that order','**It says nothing on whether the Chinese model is safe.**','**The senators do not speak of any of this.**','**Nvidia did not run the investigation.**','**It was reported.**'): need(w,X)
L1=PIC.split('\n')
if len(L1)!=1 or not L1[0].endswith('](CARD.png)') or RAW.split('\n')[2]!=L1[0]: bad('the picture line')
z=re.search(r'(\d+) squares for about ([\d,]+) moves',' '.join(L1))
if not z or int(z[1])*100!=int(z[2].replace(',','')) or '~'+z[2]+' attacker actions' not in ' '.join(words): bad('the squares under the picture')
for w in ('Three road barriers.','The AI that broke in finds one up, with reduced refusals',"The victim's house stands behind the second, which is down, with Claude's error message below it.",'The third is up: an open model did the work in hours.'): need(w,' '.join(L1))
if '--web' in sys.argv:
    n=lambda t:re.sub(r'\s+([.,);:])',r'\1',re.sub(r'\(\s+','(',re.sub(r'\s+',' ',t.replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"').replace('\u2011','-').replace('\xa0',' '))))
    ad={s['source_id']:s['address'] for s in S}
    for k in ('S1','S2','S5','S7'):
        t=n(html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',urllib.request.urlopen(urllib.request.Request(ad[k],headers={'User-Agent':'Mozilla/5.0'}),timeout=40).read().decode('utf8','replace'),flags=re.S))))
        for q in Q:
            if q['source_id']==k and n(q['words']) not in t: bad('not on the page today: '+q['id'])
    print("asked Hugging Face twice, Nvidia and Anthropic's help page")
print('\n'.join('WRONG '+f for f in F) if F else f'{len(Q)} passages, {len(S)} sources, {len(W)} words in the letter'); print('count: FAIL' if F else 'count: PASS'); sys.exit(bool(F))
