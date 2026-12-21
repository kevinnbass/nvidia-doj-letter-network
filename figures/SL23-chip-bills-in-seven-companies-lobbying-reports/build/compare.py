"""Read each printed issue, retain all versions and count reports, not mentions."""
import calendar
from collections import Counter, defaultdict
from datetime import date, datetime
import re
import unicodedata

from evidence import DIRECT, ORD, THREE, QUARTERS, read, tsv, require, index, sha

# Do not turn a number by itself into a bill. Some printers concatenate references.
CITATION = re.compile(r"(?<![A-Za-z])(?P<chamber>H\.?\s*R\.?|S\.?)[\s\u00a0-]*(?P<number>\d{1,6})(?!\d)",re.I)
SIGNAL = re.compile(r"(?<!\d)(?:3447|1705|6875|4456|8170|4281|2683|3519|8152|8183|1107|5781)(?!\d)|over[\s-]*watch|verified\s+exports|(?:chip|chips|semiconductor)[\s-]+secur\w*|\bsecur\w*[\s-]+chips?\b|\bmatch\b|multilateral[\s-]+alignment|\bremote[\s-]+(?:access|security)|\bRASA\b|\bCSA\b|\b[CS]\.S\.A\.|\bA\.?I\.?O\.?W\.?\b|export\s+controls?\s+modernization|mechanisms for integrated circuit products",re.I)
TITLE = {
    'chip': re.compile(r'\bchips?[\s-]+security(?:[\s-]+act)?\b|\bsecurity mechanisms for integrated circuit products\b',re.I),
    'overwatch': re.compile(r'\bover[\s-]*watch\b|verified\s+exports',re.I),
    'match': re.compile(r'\bmatch(?:\s+act)?\b|\bmultilateral[\s-]+alignment\b',re.I),
    'remote': re.compile(r'\bremote[\s-]+(?:access|security)[\s-]+(?:security|access)\b|\bRASA\b',re.I),
}
BASE = {'direct','variant'}
START = date(2025,1,1)
ESSAY = date(2026,11,30)
AMBIGUOUS = 'H.R.8170, MATCH Act, Entirety'


def tokens(text, bills):
    """Character intervals are zero-based and end-exclusive in the cleaned print field."""
    for m in CITATION.finditer(text):
        tag = ('HR' if m['chamber'].upper().startswith('H') else 'S') + m['number']
        if tag in bills:
            yield m, tag


def quarter_end(year, quarter):
    y, m = int(year), int(quarter[-1])*3
    return date(y,m,calendar.monthrange(y,m)[1])


def product_order(items):
    return ' '.join(n for n in ORD if n in items)


def classify(root, data, bills):
    groups = index(read(root/'record/selection.tsv'),'client_id')
    forms = index(data['forms.tsv'],'filing_uuid')
    decisions = index(data['form_dispositions.tsv'],'filing_uuid')
    seen = set()
    versions = defaultdict(list)
    for i,f in forms.items():
        g = groups[f['client_id']]
        require((f['client_field'],f['registrant_id'],f['local_client_id'],f['registrant']) ==
                (g['client_label'],g['registrant_id'],g['local_client_id'],g['registrant']), 'Client map '+i)
        require(g['basis'] in BASE|{'intermediary','other'} and
                ((g['basis']=='other' and not g['company']) or (g['basis']!='other' and g['company'] in DIRECT)), 'Client category '+i)
        k = (f['registrant_id'],f['local_client_id'],f['year'],f['quarter'])
        require(f['year']+' '+f['quarter'] in QUARTERS, 'Out-of-scope quarter '+i)
        versions[k].append(i)
        if f['status']=='current':
            require(k not in seen,'Repeated report '+i)
            seen.add(k)
    require(len(versions)==len(seen), 'A report has no current filing')
    for v in versions.values():
        ordered = sorted(v,key=lambda i:datetime.fromisoformat(forms[i]['posted']))
        require(len({forms[i]['posted'] for i in v})==len(v),'Duplicate filing time '+v[0])
        require(all(forms[i]['current_uuid']==ordered[-1] for i in v), 'Latest version '+v[0])

    numbers, line_titles = defaultdict(set), defaultdict(set)
    printed, issues, workforce, broad = [], [], [], []
    labor, populated = set(), Counter()
    for a in data['line16.tsv']:
        i = a['filing_uuid']
        f = forms[i]
        c = groups[f['client_id']]
        text = a['text']
        normalized = unicodedata.normalize('NFKC',text)
        row = dict(filing_uuid=i,print_index=a['print_index'],html_line=a['html_line'],issue=a['issue'])
        duty = False
        labels = {name for name,pattern in TITLE.items() if pattern.search(normalized)}
        rawhits = list(tokens(text,bills))
        ids = {tag for m,tag in rawhits}
        proposals = {bills[n]['proposal'] for n in ids}
        if text: populated[i] += 1
        for m,tag in rawhits:
            bill = bills[tag]
            intro = date.fromisoformat(bill['introduced'])
            posted = datetime.fromisoformat(f['posted']).date()
            end = quarter_end(f['year'],f['quarter'])
            require(intro <= posted, 'Number predates introduction '+i+' '+tag)
            require(intro <= end, 'Quarter ended before introduction '+i+' '+tag)
            require(posted < ESSAY,'Matched filing on or after the essay date '+i)
            if tag=='HR8170' and a['issue']=='LBR':
                require(c['company']=='Microsoft' and 'PENN HILL GROUP'==f['registrant']
                        and AMBIGUOUS in text and 'Workforce Innovation and Opportunity Act (WIOA)' in text,
                        'Unreviewed labor entry '+i)
                labor.add(i)
                duty=True
                workforce.append(dict(**row, filed=text, number_as_printed=m[0],
                                      timing=f['posted'],title='MATCH Act', competing_number='HR8183',
                                      conclusion='The number and short title identify H.R. 8170. The workforce context leaves the intended measure uncertain.'))
            printed.append(dict(**row,start=m.start(),stop=m.end(),verbatim=m[0],number=tag,
                                proposal=bill['proposal'],period=f['year']+' '+f['quarter'],
                                posted=f['posted'],introduced=bill['introduced'],
                                house_link=bill['house_link'],timing='introduced by quarter end and filed before Nov. 30',
                                company=c['company'],basis=c['basis'],status=f['status']))
        # Review broader matches separately. A hit on the title alone needs a source decision.
        signals = sorted({m[0] for m in SIGNAL.finditer(normalized)})
        require(not (set(labels)-proposals), 'Title requires examination '+i+' '+a['print_index'])
        require(not signals or ids, 'Review broader candidate '+i+' '+a['print_index'])
        require({k for _,k in tokens(normalized,bills)}==ids,'Normalization changed a number '+i)
        numbers[i].update(ids)
        line_titles[i].update(labels)
        if c['company']=='Meta' and f['status']=='current' and a['issue']=='TRD' and f['registrant_id']=='400458207':
            broad.append(dict(**row,period=f['year']+' '+f['quarter'],print_registrant=f['print_registrant'],
                              export_controls=int('export controls' in text.lower()),
                              regulation=int('commerce export regulations' in text.lower()),printed=text))
        issues.append(dict(**row,source_text_sha256=sha(text.encode()),numbers=' '.join(sorted(ids)),
                      titles=product_order(labels),signal=' | '.join(signals),groups=product_order(proposals),
                      case='workforce context' if duty else 'number' if ids else 'empty sheet' if not text else 'no target'))
    require(len(labor)==2 and len(workforce)==2 and all(forms[i]['status']=='current' for i in labor),
            'Labor reference set')
    require(len(broad)==len(QUARTERS) and {r['period'] for r in broad}==set(QUARTERS),
            'Meta trade lines')
    require(all(r['export_controls'] if r['period']!='2026 Q3' else r['regulation'] for r in broad),
            'Meta wording')
    record = []
    for i,f in forms.items():
        require(int(f['populated_line16'])==populated[i], 'Issue sheets '+i)
        g=groups[f['client_id']]
        tags=numbers[i]
        selected = {bills[t]['proposal'] for t in tags}
        house = {bills[t]['proposal'] for t in tags if bills[t]['house_link']}
        names = line_titles[i]
        r = dict(filing_uuid=i,company=g['company'],basis=g['basis'],status=f['status'],
                 current_uuid=f['current_uuid'],period=f['year']+' '+f['quarter'],posted=f['posted'],
                 registrant_id=f['registrant_id'],local_client_id=f['local_client_id'],client_id=f['client_id'],
                 print_client=f['print_client'],print_registrant=f['print_registrant'],type=f['form'],
                 amendment=int(f['amendment']),termination=int(f['termination']),no_activity=int(f['no_activity']),
                 version_event=decisions[i]['version_event'],line16=populated[i],
                 numbers=' '.join(sorted(tags)),names=product_order(names),proposals=product_order(selected),
                 any3=int(bool(selected&THREE)),all3=int(THREE<=selected),
                 house_any3=int(bool(house)),house_all3=int(THREE<=house),
                 any4=int(bool(selected)),all4=int(len(selected)==4),
                 workforce=int(i in labor),alias=int(g['basis']=='variant'),
                 included=int(g['basis'] in BASE and f['status']=='current'),
                 **{k:int(k in selected) for k in ORD},print_url=f['print_url'])
        require(not (r['no_activity'] and (selected or populated[i])), 'Issue found in inactive report '+i)
        require(not (selected and g['basis'] in ('other','intermediary')), 'Separate client also matched '+i)
        require(r['all3']<=r['any3']<=r['any4'] and r['house_all3']<=r['all3'] and r['house_any3']<=r['any3'],
                'Impossible group counts '+i)
        require(r['any3']==int(any(r[k] for k in THREE)), 'Any-three set '+i)
        record.append(r)
    record.sort(key=lambda r:(r['company'],r['period'],r['client_id'],r['posted'],r['filing_uuid']))
    return record, {
        'tables/classifications.tsv':tsv(record),
        'tables/reports.tsv':tsv(r for r in record if r['included']),
        'tables/matches.tsv':tsv(r for r in record if r['included'] and r['any4']),
        'tables/references.tsv':tsv(printed),
        'tables/issue_screen.tsv':tsv(issues),
        'tables/labor_context.tsv':tsv(sorted(workforce,key=lambda x:x['timing'])),
        'tables/meta_trade.tsv':tsv(sorted(broad,key=lambda x:x['period'])),
    }


def pct(n,d):
    return format(n*100/d,'.1f') if d else ''


def in_period(row, period):
    return period=='all' or row['period'].startswith(period)


def summarize(rows,company,period):
    part=[r for r in rows if in_period(r,period) and (company=='Total' or r['company']==company)]
    ids={r['filing_uuid'] for r in part}
    require(len(ids)==len(part), 'Duplicate report in group')
    cols=['any3','all3','house_any3','house_all3','alias',*ORD,'any4','all4','workforce','termination','amendment','no_activity']
    sums={k:sum(r[k] for r in part) for k in cols}
    n=len(ids)
    any_ids={r['filing_uuid'] for k in THREE for r in part if r[k]}
    all_ids={r['filing_uuid'] for r in part if all(r[k] for k in THREE)}
    require(len(any_ids)==sums['any3'] and len(all_ids)==sums['all3'],'Report union and intersection')
    require(all_ids<=any_ids<=ids,'Report sets')
    labor_ids={r['filing_uuid'] for r in part if r['workforce']}
    require(not (labor_ids & all_ids) and labor_ids<=any_ids,'Labor sensitivity')
    s=dict(company=company,period=period,reports=n,**sums)
    s.update(any3_pct=pct(s['any3'],n),all3_pct=pct(s['all3'],n),
             house_any3_pct=pct(s['house_any3'],n),house_all3_pct=pct(s['house_all3'],n),
             without_labor_any3=len(any_ids-labor_ids),without_labor_all3=len(all_ids-labor_ids),
             without_labor_any3_pct=pct(len(any_ids-labor_ids),n))
    return s


def results(root,data,bills):
    rows,out=classify(root,data,bills)
    current=[r for r in rows if r['status']=='current']
    counted=[r for r in current if r['included']]
    periods=('all','2025','2026')
    cmpcols='company period reports any3 all3 house_any3 house_all3 alias chip overwatch match remote'.split()
    core=[summarize(counted,c,p) for c in DIRECT for p in periods]
    out['tables/comparison.tsv']=tsv({k:v[k] for k in cmpcols} for v in core)
    out['tables/time_series.tsv']=tsv(summarize(counted,c,p) for c in (*DIRECT,'Total') for p in (*periods,*QUARTERS))
    cuts=[
        ('primary',counted),
        ('without_variant_labels',[r for r in counted if not r['alias']]),
        ('intermediaries_only',[r for r in current if r['basis']=='intermediary']),
        ('with_intermediaries',[r for r in current if r['basis']!='other']),
        ('without_no_activity',[r for r in counted if not r['no_activity']]),
        ('without_terminations',[r for r in counted if not r['termination']]),
        ('Meta_OpenAI_Scale',[r for r in counted if r['company'] in ('Meta','OpenAI','Scale AI')]),
    ]
    out['tables/sensitivity.tsv']=tsv(dict(scope=name,**summarize(part,c,p))
            for name,part in cuts for c in (*DIRECT,'Total') for p in periods)
    earliest=[]
    for c in DIRECT:
        for k in ('any3','all3',*ORD,'house_any3','house_all3'):
            records=[r for r in counted if r['company']==c and r[k]]
            a=min(records,key=lambda r:(r['period'],r['posted'])) if records else {}
            b=min(records,key=lambda r:datetime.fromisoformat(r['posted'])) if records else {}
            earliest.append(dict(company=c,measure=k,found=len(records),first_period=a.get('period',''),
                                 period_example=a.get('filing_uuid',''),first_posted=b.get('posted',''),
                                 first_posted_uuid=b.get('filing_uuid','')))
    out['tables/first_mentions.tsv']=tsv(earliest)
    counts=[dict(company=c,**{p:sum(1 for r in current if r['company']==c and r['basis']==p)
                             for p in ('direct','variant','intermediary','other')},
                 older_versions=sum(1 for r in rows if r['company']==c and r['status']!='current'),
                 in_denominator=sum(1 for r in counted if r['company']==c)) for c in (*DIRECT,'')]
    out['tables/scope.tsv']=tsv(counts)
    out['tables/omitted.tsv']=tsv(dict(filing_uuid=r['filing_uuid'],company=r['company'],client=r['print_client'],
              period=r['period'],registrant=r['print_registrant'],reason='earlier version' if r['status']!='current' else r['basis'],
              current_uuid=r['current_uuid']) for r in rows if not r['included'])
    out['tables/changes.tsv']=tsv(dict(earlier=r['filing_uuid'],current=r['current_uuid'],company=r['company'],
              period=r['period'],earlier_form=r['type'],current_form=new['type'],earlier_numbers=r['numbers'],
              current_numbers=new['numbers'],earlier_any3=r['any3'],current_any3=new['any3'],earlier_all3=r['all3'],current_all3=new['all3'])
        for r in rows if r['status']=='superseded' for new in [next(a for a in current if a['filing_uuid']==r['current_uuid'])])
    return out
