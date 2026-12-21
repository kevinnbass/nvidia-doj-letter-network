"""Produce the reader's guide, methods and sources from the current entry tables."""
import csv,html,json,re
from collections import Counter,defaultdict
from datetime import date,datetime
from pathlib import Path
from count import check,read,tsv

def words(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>', ' ',s)).split())

def showdate(s):
    return date.fromisoformat(s[:10]).strftime('%B %d, %Y').replace(' 0',' ')

def render(rows, columns, headings):
    out=['| '+' | '.join(headings)+' |','| '+' | '.join([':---']+['---:']*(len(columns)-1))+' |']
    for r in rows:
        out.append('| '+' | '.join(str(r[k]) for k in columns)+' |')
    return '\n'.join(out)

def reproduce(root):
    def table(name):return read(root/('tables/'+name+'.tsv'))
    def txt(file):return (root/file).read_text(encoding='utf8')
    search=read(root/'record/search.tsv')
    sources=read(root/'record/sources.tsv')
    pages={s['file']:s for s in sources}
    forms=table('forms')
    direct=[v for v in forms if v['status']=='current']
    formsby={v['filing_uuid']:v for v in forms}
    api=table('versions')
    reports=table('reports')
    highlights=table('essay_comparison')
    allrows=table('line16')
    byid={r['filing_uuid']:r for r in api}
    def example(prefix):
        chosen,=[r for uid,r in formsby.items() if uid.startswith(prefix)]
        return chosen
    def link(r):return '['+r['client_print']+']('+r['form_path']+')'
    def printed(prefix):
        f=example(prefix)
        return 'the [original form]('+f['form_path']+')'
    tos=words(txt('pages/lda/tos.html'))
    notice,=re.findall(r'Senate Office of Public Records cannot vouch for .*?LDA\.gov\.',tos)
    dayset={q['retrieved_utc'][:10] for q in sources if q['kind'] in ('lda','by_id','clients')}
    check(len(dayset)==1,'API dates')
    day=showdate(next(iter(dayset)))
    printdates=[q['retrieved_utc'][:10] for q in sources if q['kind']=='form']
    start,stop=showdate(min(printdates)),showdate(max(printdates))
    first,last=table('quarters')[0],table('quarters')[-1]
    span='January '+first['group'][:4]+' through September '+last['group'][:4]
    check(first['group'].endswith('Q1') and last['group'].endswith('Q3'),'Date range')
    full,company,rest=table('totals')
    overall,via,nevada,both,returns=table('sensitivity')
    clients=table('clients')
    art=json.loads((root/'figure/essay.json').read_bytes())
    versions=len(api)
    reg=sum(r['status']=='registration' for r in api)
    quarterly=versions-reg
    amendments=table('amendments')
    diff=sum(int(a['issue_text_or_code_changed']) for a in amendments)
    check(all(a['bill_set_changed']=='0' for a in amendments),'Updated bill set')
    statements={x['key']:x for x in table('legislative_sources')}
    def legislative(key):return statements[key]['url']
    bill=words(txt(statements['version']['file']))
    identifier,=re.findall(r'\[(S\. \d+) Engrossed in Senate \(ES\)\]',bill)
    when,=re.findall(r'Passed the Senate ([A-z]+ \d+) \(legislative day, [A-z]+ \d+\), \d+\.',bill)
    yr=next(iter(dayset))[:4]
    notice_days,=re.findall(r'Not fewer than (\d+) days prior to approving',bill)
    house=words(txt(statements['house_item']['file']))
    week,=re.findall(r'Text of Bills for the Week of (Dec\. \d+, \d+)',house)
    name,=re.findall(r'This Act may be cited as the .{2}(Export Controls Modernization Act of \d+)',bill)
    nmc=sum(int(r['all_three_proposals']) for r in highlights)
    nhouse=sum(int(r['all_three_house_numbers']) for r in highlights)
    check(all('overwatch' in x['proposals'].split() for x in highlights),'Common citation')
    check(all(x['posted'][:7]<'2026-11' for x in highlights),'Essay order')
    ss=int(full['screened'])
    match=int(full['matches'])
    nclients=len(clients)
    cols=['group','screened','matches']+[p['key'] for p in search]
    labels=['Client','Reports','Any','Chip Security','AI OVERWATCH','MATCH','Remote Access Security']
    table_clients=render(clients+[full],cols,labels)
    allhits=sum(int(full[q['key']]) for q in search)
    intro=sorted(table('timing'),key=lambda r:r['posted'])
    a,b=intro
    check(a['introduced']==b['introduced'] and all('chip' in q['other_proposals'] for q in intro),'Timing check')
    summary=f"""# Which chip proposals appeared in lobbying reports for Anthropic and seven policy groups?

**{match} of {ss} quarterly reports** listed a House or Senate number for at least one of the four proposals. The reports cover {span}. The eight client names were selected for comparison after a preliminary search. The counts describe this selection only.

![Quarterly lobbying reports, by proposal and client group](figure/figure.png)

## Where the reports overlap

{table_clients}

Each proposal column counts a report once, even if the form cites both chambers or repeats the reference under several issues. **Any** counts a report only once across all four columns. [The combinations](tables/overlap.tsv) show that {overall['multiple']} reports appear in more than one column. The {allhits} report–proposal pairs come from {match} distinct reports.

All {company['matches']} matching reports for Anthropic listed AI OVERWATCH. Of those, {nmc} identified each of the three proposals that Dario Amodei later asked Congress to put in the National Defense Authorization Act. Only {nhouse} listed all three specific House numbers in [his {art['date']} essay]({art['address']}). See the [side-by-side references](tables/essay_comparison.tsv) and the [source passage](figure/essay_marked.png).

A bill number places a subject on a report. It cannot establish support, opposition, coordination, what anyone spent on that bill or when a contact took place. Amodei's published request supplies a separate statement of his position.

## The dates matter

{link(example(a['filing_uuid']))} and {link(example(b['filing_uuid']))} appear as clients on reports covering the first quarter of {a['quarter'][:4]}. Both list the House MATCH bill, {a['bill']}. It was introduced on [{showdate(a['introduced'])}](pages/congress/119hr8170.xml), after that quarter ended. The reports were posted on {showdate(a['posted'])} and {showdate(b['posted'])}, respectively. Both also list Chip Security. [See the two entries](tables/timing.tsv).

## A separate Senate bill

On [{when}, {yr}]({legislative('senate_vote')}) the Senate passed the {name}, **{identifier}**, without amendment by unanimous consent. Its [engrossed text]({legislative('version')}) is separate from the four proposals used to search the earlier reports. The [House Clerk]({legislative('house_item')}) listed it for possible consideration under suspension of the rules the week of {week}. That schedule gives no House result.

For a company located in a country of concern, the Senate bill would require Commerce to deny a license for a chip in its restricted category. For a covered chip eligible for approval, the Under Secretary of Commerce for Industry and Security would have to submit the application and proposed license to House Foreign Affairs and Senate Banking at least **{notice_days} days before approval**. [Read the terms and exceptions](LIMITS.md#the-senate-example) and [the Senate print](pages/congress/119s6088es.pdf).

## Read the record

- [Every selected report](tables/reports.tsv), [matching reports](tables/matching_reports.tsv), [populated Line 16 fields](tables/line16.tsv) and [original form links](tables/forms.tsv).
- [The four pairs of bill numbers](tables/bill_numbers.tsv), [other titles and numbers](tables/other_bills.tsv), [annual results](tables/years.tsv) and [quarterly results](tables/quarters.tsv).
- [Selection and qualifications](LIMITS.md), [source guide](claims.tsv), [checks](CHECKS.md) and [offline reproduction](REPRODUCE.md).

The Senate [LDA.gov API](https://lda.gov/api/) responses were retrieved on {day}. The [saved form pages](record/sources.tsv) span {start} through {stop}.

{notice}
"""
    labels_by_number=render(search,['bill','house','senate'],['Proposal','House number','Senate number'])
    published=art['date']
    control=example('65ea7ddf')
    prior=example('1fc93141')
    empty=example('b97359ae')
    inactive=example('dd093e14')
    add=lambda x:int(x['reports'])-ss
    thresholds=render(table('sensitivity'),['group','reports','any_bill','multiple'],['Client selection','Reports','Any','Several proposals'])
    qrecords=table('years')
    group_y=[q for q in qrecords if q['group']=='Anthropic']
    m1,m2=group_y
    alt=[r for r in forms if r['status']=='other client']
    skipped=Counter(byid[r['filing_uuid']]['client_id'] for r in alt)
    check(len(alt)==int(returns['reports'])-ss,'Client distinction')
    tr=next(s for s in search if s['key']=='match')
    chip=next(s for s in search if s['key']=='chip')
    ow=next(s for s in search if s['key']=='overwatch')
    limits=f"""# How to read the counts

## Which reports qualify?

The client labels come from an earlier search for chip legislation. Anthropic and seven named policy groups form a selected comparison. A fresh search by client and year looked at every issue on each returned quarterly report, including returns without a bill name. This design does not support a market ranking or prevalence estimate.

[The exact spellings and client IDs](record/client_fields.tsv) identify the selection. [Searches](tables/searches.tsv) record the request, retrieval time, result count, page and response hash. [The directory](tables/directory.tsv) includes quarters without a filing. Counts combine filed labels for each named client, including ordinary spelling and suffix variants. Names alone cannot prove identity across organizations.

The unit is one client ID, registrant ID, year and reporting quarter. The latest posted LD-2 for that combination replaces the previous version. Separate registrants working for one client file separate reports. The local client number on a form can repeat across registrants. The search uses the API client object's id with the registrant object's id.

There were {versions} submissions, including {reg} registrations and registration amendments. Of {quarterly} LD-2 versions, {len(amendments)} were superseded. Of the {returns['reports']} remaining forms, {len(alt)} fall outside the selected client labels. The {ss} selected reports include {overall['terminations']} terminations, of which {overall['marked_no_activity']} was marked for no activity. The [Alliance termination]({example('9b15d16f')['form_path']}) includes a Chip Security number. A termination can carry a bill.

The counts are exact for these filed labels, selected quarters, versions, fields and numbers as retrieved. They do not measure every possible spelling, issue, registration, client relationship or later correction.

## Client choices

{thresholds}

- {add(via)} reports name Aquia Group on behalf of Anthropic as the client and Tower 19 as the registrant. Including that contract would move the Anthropic base from {company['screened']} to {int(company['screened'])+add(via)}. The main count includes reports whose client field names Anthropic directly, including reports filed by Aquia Group.
- {add(nevada)} reports use a Nevada entry with a Lionheart Ventures former name and a private-company description. The selected AI Policy Network entries list Delaware and describe nonprofit activity. A common name alone is insufficient to join those records.
- The remaining names are Demand Progress Education Fund ({skipped['55065']}) and AI Policy Network Action ({skipped['74608']}). Both stay distinct from the selected clients.

## What constitutes a match?

{labels_by_number}

Use the specific issues on Line 16 of an LD-2. Require a chamber and a number for the same proposal in the 119th Congress. House and Senate versions can differ. A common proposal name does not imply identical text. Punctuation and spacing vary on the forms. The [original fields](tables/line16.tsv) preserve the words, and the [API reference spans](tables/references.tsv) identify every accepted occurrence, even on a superseded report. Use the status column before counting.

- In {printed('65ea7ddf')} for The AI Policy Network, the trade issue lists S. {chip['senate']} and H.R. {chip['house']} without the Chip Security title. They count once. The preceding SAFE Chips reference is separate.
- The [Secure AI Project registration]({example('11156344')['form_path']}) uses the name MATCH without a bill number. It is an LD-1. Other proposals also used that name. [The two quarterly reports](tables/reports.tsv) for this client carry no qualifying number.
- On {printed('2816115c')} the Alliance pairs the OVERWATCH name with an unrelated Senate number. H.R. {ow['house']} independently qualifies. On {printed('77acb206')}, FDD Action lists H.R. {tr['senate']}, a different measure from S. {tr['senate']}. See [other bills](tables/other_bills.tsv) and the [independent reading of the spans](record/reviewed_references.tsv).
- When a title appeared alone under one issue but the correct number appeared on another part of the same report, the number determined the match. No additional quarterly report qualified on title alone.
- [Anthropic's first-quarter report]({prior['form_path']}) already listed the AI Diffusion Rule and export controls in {m1['year']}. Of its {m1['reports']} reports in {m1['year']}, {m1['any_bill']} listed any of the four target proposals by number. Its {m2['reports']} reports in {m2['year']} through the third quarter had {m2['any_bill']} matches. That comparison cannot date the start of work on export controls.

## Source differences

The [Cuneo report for Demand Progress Action]({empty['form_path']}) has an empty API activity array. Its printed Line 11 is unchecked and it has {empty['populated_line16']} populated Line 16 fields, including one on AI safeguards. Read all of them in [the print transcription](tables/line16.tsv). None contains a target number. In contrast, [the no-activity termination]({inactive['form_path']}) has Line 11 checked. The print comparison includes both forms.

Aquia Group's API name ends in Inc. The original prints show LLC. Some forms include an honorific for Katherine Oh. Both names, their identifiers and the posting and signature times are in [forms.tsv](tables/forms.tsv). Match the issue text and code with repetitions intact. The API can present issues in a different order.

## The Senate example

The four search subjects are earlier proposals. The {published} essay asks for three of them as part of the National Defense Authorization Act. Neither the reports nor that request establishes support for {identifier} or for any particular provision of the later Senate text.

The illustration of the Senate bill in the guide uses only its [engrossed print](pages/congress/119s6088es.htm). Section 2 would add section 1758A to the Export Controls Act. The example fixes one location for the recipient. Subsections (a) and (b) also cover reexports, transfers within a country, headquarters and the headquarters of an ultimate parent. The notice interval runs back from approval. That interval sets the time for advance notice. The provision leaves the licensing decision with Commerce. The Under Secretary must consult the agencies on the Operating Committee for Export Policy. The proposed license has certification and supporting-data requirements.

Subsection (d) mandates denial for a restricted chip going to an entity in a country of concern and also reaches certain entities outside such a country. Subsection (e) sets a separate presumption of denial. Subsection (f) addresses access, including remote access, under a separate regulatory timetable. Subsection (g) defines the committees, country category and technical thresholds, with exclusions for products outside the data-center criteria and certain microprocessors. Use the [original lines for each provision](tables/legislative_sources.tsv) to check the precise conditions.
"""
    rnames=[q for q in table('searches') if q['kind']=='lda']
    route=table('routes')
    directory=table('directory')
    nids=len({q['client_id'] for q in directory})
    ngroups=len({q['query_name'] for q in directory})
    nrefs=len(read(root/'record/reviewed_references.tsv'))
    npop=sum(int(r['populated_line16']) for r in direct)
    nact=sum(int(r['api_activities']) for r in direct)
    ld2=[r for r in forms if r['document']=='LD-2']
    check(len(ld2)==quarterly,'All forms included')
    checked=f"""# Source checks

## Coverage

The [directory](tables/directory.tsv) has {nids} client IDs returned by {ngroups} name searches. Each ID was queried separately for each filing year. The [name route and ID route](tables/routes.tsv) agree on {len(route)} unique filing IDs and every field in their JSON objects. These responses include registrations, reports, earlier versions and related names. The [source register](record/sources.tsv) gives the URL, retrieval time, size and SHA-256 for each original.

## Forms and amendments

- All {quarterly} quarterly versions have their original LD-2 print forms here. The [form index](tables/forms.tsv) records the printed and API names, registrant and local client numbers, signatures, periods, amendment and termination markers, activity status and bill sets. The extra registration is the example discussed in [the scope notes](LIMITS.md).
- There are {npop} populated Line 16 descriptions on the {ss} selected forms. The API returned {nact}. The {npop-nact} extra fields are all on [the Cuneo form]({empty['form_path']}). Repeating the count directly on the print forms produced the same {match} matches. The [print fields](tables/line16.tsv) give the original HTML line numbers, issue codes, text, chamber numbers and proposal labels. A break in the HTML is shown as a space.
- [All {len(amendments)} amendment pairs](tables/amendments.tsv) are traceable by both filing IDs. In {diff} pairs the issue code or wording changed. All pairs retained the same set of target proposals. Use the latest report only.

## Independent comparison

An independent reading of the name-search pages covered {len(api)} filing versions, {len(table('all_api_issues'))} API descriptions and {nrefs} numeric spans, including the two misleading references. The saved readings are [filings](record/reviewed_filings.tsv), [issue hashes](record/reviewed_issues.tsv) and [references](record/reviewed_references.tsv). A second extraction of the original forms checked the form fields and bill numbers. Differences in issue sequence and printed name format do not change report identity. See the [specific decisions](LIMITS.md#what-constitutes-a-match).

[The figure records](figure/record.tsv) trace its numbers to the filing IDs. [The drawing table](figure/elements.tsv) locates each label, number and bar. [The marked crop](figure/essay_marked.png) is one passage from Amodei's essay. Its linked bill numbers are compared separately with the [numbers on each report](tables/essay_comparison.tsv).

The [Senate print](pages/congress/119s6088es.htm) used here is the one identified as engrossed. The [legislative source index](tables/legislative_sources.tsv) ties its conditions to the text, the Senate action to the floor record, and the possible House consideration to the dated heading and item. The calendar is a snapshot.
"""
    repro="""# Reproduce the entry

Work from this directory. The table build uses only the Python standard library. Rendering uses the supplied fonts and [the dependencies listed with the figure](figure/FIGURE.md). No network request is needed.

```sh
sha256sum --check --quiet SHA256SUMS.txt
python3 -I -B build/reproduce.py --tables-only
python3 -I -B build/reproduce.py
python3 -I -B build/reproduce.py --out reproduced
```

The first Python command checks originals, tables and guide text. The full command also redraws the figure in memory and checks the four drawing outputs byte for byte. The last command creates a new directory for the recalculated products. Change the destination for subsequent runs. Existing evidence stays untouched.

## Follow one result

1. Pick a row of [the client table](tables/clients.tsv). Filter [the latest reports](tables/reports.tsv) by its client name. Count every row for the denominator and each row marked as matched for the numerator.
2. For any filing ID, [the original forms](tables/forms.tsv) link to Line 16. [The print transcription](tables/line16.tsv) gives the issue, words and location. [The route index](tables/routes.tsv) identifies both saved API pages and the zero-based result index within each page.
3. [The list of bill numbers](tables/bill_numbers.tsv) gives the chamber, introduction date and original government records. [The overlap table](tables/overlap.tsv) groups reports with identical sets of qualifying proposals.
4. Compare [the figure counts](tables/illustration.json) with the [drawing record](figure/record.tsv). Read the [source excerpt](figure/essay_marked.png) and the [original essay reference](record/third_party_pages.tsv) separately from the lobbying reports.

## Source and output files

- `pages/` holds government records. `record/` holds the inclusion decisions, source indexes, independent readings and figure labels. The downloaded government pages are saved as returned. Read HTML as text for the stable line positions cited in the tables.
- `tables/` contains recalculated results. TSV files use UTF-8 with tab separators and standard CSV quoting. Form page line numbers start at one. API result and activity indexes and text offsets start at zero.
- `build/` contains the offline readers and report builder. `figure/` contains the editable renderer, layout data, fonts, original crop and marked crop. The original publication is identified by its web address, save date and hashes. A full outside essay is required only for a fresh comparison to that publication.
- `MANIFEST.tsv` gives path, bytes, SHA-256 and type. `SHA256SUMS.txt` lists the same payload. The two indexes exclude themselves and each other.
"""
    def claim(key,description,source,how):
        return dict(claim=key,statement=description,source=source,read=how)
    statements=[
      claim('scope',f'{ss} selected latest reports across {nclients} client labels','tables/versions.tsv','Use current status. Check record/client_fields.tsv and tables/amendments.tsv.'),
      claim('total',f'{match} distinct matches including {company["matches"]} for Anthropic','tables/matching_reports.tsv','One row per filing. Combine all four proposal columns by union.'),
      claim('multiple',f'{overall["multiple"]} reports identify several proposals','tables/overlap.tsv','Sum reports where distinct_bills exceeds one.'),
      claim('timing',f'{a["bill"]} appears in reports for a quarter ending before introduction','tables/timing.tsv','Read both filing dates and the introduction date.'),
      claim('prior','Anthropic listed the AI Diffusion Rule and export controls in its first quarterly report of the search','tables/line16.tsv',prior['filing_uuid']),
      claim('missing','The Cuneo print has populated issues absent from the API','tables/forms.tsv',empty['filing_uuid']),
      claim('appeal','Amodei asked for three named proposals in the defense authorization bill','record/third_party_pages.tsv','Read the labeled passage in figure/essay_marked.png.'),
      claim('comparison',f'{nmc} reports have all three proposals and {nhouse} have the specific House numbers','tables/essay_comparison.tsv','Sum the proposal and chamber-specific indicators separately.'),
      claim('senate',f'{identifier} passed by unanimous consent','tables/legislative_sources.tsv','version, date, senate_date and senate_vote'),
      claim('conditions','Licensing example and the scope of advance notice','tables/legislative_sources.tsv','license, notice, conditions, denial, committees, country, covered and restricted'),
      claim('house','Only possible consideration in the dated listing','tables/legislative_sources.tsv','house_week, house_heading and house_item')
    ]
    for s in search:
        k=s['key']
        statements.append(claim(k,f"{s['bill']} appears by number in {full[k]} reports, {company[k]} for Anthropic and {rest[k]} for the selected groups",'tables/line16.tsv','Distinct current filing IDs with '+k+' in bills. Join to tables/reports.tsv for client.'))
    return {'README.md':summary.encode(),'CHECKS.md':checked.encode(),'LIMITS.md':limits.encode(),'REPRODUCE.md':repro.encode(),'claims.tsv':tsv(statements)}
