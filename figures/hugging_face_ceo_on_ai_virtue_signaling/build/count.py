"""Holds this page against its tables.  python3 -IB build/count.py --check      With copies of the sources: python3 -IB build/count.py --papers FOLDER"""
import hashlib,html,re,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1]; F=[]; bad=F.append
def rows(n):
    L=[l.split('\t') for l in (O/n).read_text(encoding='utf-8').splitlines() if l]
    if any(len(r)!=len(L[0]) for r in L): bad(n+': a line with too few or too many cells'); return []
    return [dict(zip(L[0],r)) for r in L[1:]]
Q,T,S=(rows(n) for n in ('tables/quotations.tsv','tables/the_show.tsv','sources.tsv')); R,X=((O/n).read_text(encoding='utf-8') for n in ('README.md','LIMITS.md')); A=R+X; adr={s['source_id']:s['address'] for s in S}; H={s['source_id']:s['sha256_of_the_saved_file'] for s in S}
if [s['source_id'] for s in S]!='S1 S8 S2 S3 S4 S5 S6 S7 S9'.split() or [q['id'] for q in Q]!=[f'Q{i}' for i in range(1,23)]: bad('ids of the sources or quotations')
if [q['source_id'] for q in Q]!='S1 S1 S1 S1 S1 S1 S1 S3 S2 S3 S4 S5 S5 S6 S6 S7 S3 S3 S9 S9 S9 S9'.split(): bad('a quotation with another source')
def need(w,t=R,k=1):
    if t.count(w)!=k: bad(f'{t.count(w)} times and not {k}: {w[:90]}')
for r in T: need(f"| {r['minute']} | {r['who']} | {r['what']} | \"{r['words']}\" |")
if [(q['place'],q['words']) for q in Q[:7]]!=[(r['minute'],r['words']) for r in T] or len(T)!=7: bad('the show and the quotations differ')
for q in Q[7:]: need(q['words'])
sec=[int(m)*60+int(s) for m,s in (r['minute'].split(':') for r in T)]
if sec!=sorted(sec): bad('the minutes are not in order')
for w in ('**Nvidia is buying his company.** So he has a stake in open models.','the companies with the guardrails mean well','read by Claude, which is made by Anthropic, and this page is about Anthropic\'s rules','It names no company there.','before it knew that the attacker was OpenAI\'s AI','**It also wrote there:**','In the show Delangue doesn\'t name Claude when he tells the story of the break-in.','That was in a test','it wants to slow down how fast AI makes AI better','The show can only be checked by listening.','came out on December 23, 2026','heard three times','# The CEO of Hugging Face calls Anthropic\'s guardrails "AI virtue signaling". In July an AI broke into his company, and the guardrails of the big AI companies\' models got in the way','(tables/the_show.tsv)','(tables/quotations.tsv)','(sources.tsv)','(LIMITS.md)','That model is out now.','two days before the show came out'): need(w)
for w in ('**One man\'s opinion.**','**He grants good intentions.**','**In July his company was milder.**','no argument against safety measures on hosted models','The question named Claude and Anthropic','he speaks of the frontier APIs and names nobody','so others had blocked it, too','"A large part" are Hugging Face\'s words.','were turned down by OpenAI for a test','isn\'t known here','The level for incident response came in October.','came out on December 21, 2026, with the block','the block is visible','is the post\'s plain word','A small word may be off.'): need(w,X)
for s in S:
    if '('+s['address']+')' not in A: bad('source without a link: '+s['source_id'])
    if not re.fullmatch('[0-9a-f]{64}',s['sha256_of_the_saved_file']): bad('hash of '+s['source_id'])
for u in re.findall(r'\]\(([^)]+)\)',A):
    if u.startswith('http'):
        if u not in adr.values(): bad('address '+u)
    elif u not in ('CARD.png','../which_ai_helped_hugging_face_after_the_break_in/','../SF6-anthropics-next-model-blocks-ai-research-for-all-users/') and not (O/u).exists(): bad('no file '+u)
if '--papers' in sys.argv:
    P=Path(sys.argv[sys.argv.index('--papers')+1]); file={hashlib.sha256(p.read_bytes()).hexdigest():p for p in P.rglob('*') if p.is_file()}; file[H.get('S1')]=P/'ALL_WORDS.txt'; norm=lambda t:re.sub(r'[\s"\u201c\u201d\u2018\u2019\'\u200b\u00ad\u2060,]+','',t).lower()
    for q in Q:
        p=file.get(H[q['source_id']])
        if not p: bad(q['id']+' no copy of its paper'); continue
        t=norm(html.unescape(re.sub(r'<[^>]+>','',re.sub(r'(?s)<(script|style)\b.*?</\1>','',p.read_text(encoding='utf-8',errors='replace')))))
        print(q['id'],'found in',p.name) if norm(q['words']) in t else bad(f"{q['id']} is not in {p.name}")
print(f'{len(T)} places in the show, {len(Q)} quotations, {len(S)} sources'); [print(x) for x in F]; print('count:','FAIL' if F else 'PASS'); sys.exit(1 if F else 0)
