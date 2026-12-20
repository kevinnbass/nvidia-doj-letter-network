#!/usr/bin/env python3
"""Build or compare the public record for the three 2026 LD-2s and two statements."""
import argparse
import csv
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ISSUE = 'Matters related to Artificial Intelligence Legislation, Regulations and Standards'
PERIODS = ('1/1 - 3/31', '4/1 - 6/30', '7/1 - 9/30')
QUARTERS = ('Q1', 'Q2', 'Q3')
DOCUMENTS = (
    '90cc74f3-1bd5-40c1-bba0-8d6e00fbb200',
    '812e5787-90df-48ef-a801-500468d63047',
    'd0b9f104-2212-4fcc-8304-5c978c366768',
)
ARTICLES = {
    'essay': ('November 2026', '2026-12-05T18:00:00Z',
              'https://darioamodei.com/post/we-must-pace-the-frontier-part-2#proposed-principles-for-ai-legislation',
              'e287f9492b6815a088513da5e9543d299f4e59321d626fe38c2c9117cd569222'),
    'article': ('Dec 18, 2026', '2026-12-19T05:32:21Z',
                'https://www.anthropic.com/news/expanding-safeguards-ai-research#what-about-our-own-work',
                '5b305a6c1b8b9bd4e36080be3a810126594ccbc5fd652d19e4c3d766db2fac94'),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_rows(file):
    with file.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def table(header, entries):
    f = io.StringIO()
    writer = csv.writer(f, delimiter='\t', lineterminator='\n')
    writer.writerow(header.split())
    for row in entries:
        require(len(row) == len(header.split()), 'Wrong field count')
        writer.writerow(row)
    return f.getvalue().encode()


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def ledger(rows, total, folder):
    require(tuple(row['quarter'] for row in rows) == QUARTERS, 'Quarter coverage')
    record, sources, claims = [], [], []
    for index, row in enumerate(rows):
        q = row['quarter']
        require(row['filing_uuid'] == DOCUMENTS[index], 'Wrong filing')
        require(row['period'] == PERIODS[index] and row['year'] == '2026', 'Reporting period')
        require(row['senate_id'] == '401108320-59201' and row['self_checked'] == 'True'
                and row['amendment_checked'] == 'False' and row['client'] == row['registrant'] == 'Anthropic',
                'Registrant, client or report type')
        require((row['expense_line'], row['expense_method'], row['expense_scope']) ==
                ('13', 'A', 'All issues'), 'Expense basis')
        for stem in ('source', 'pdf', 'crop'):
            require(digest(folder / row[stem + '_file']) == row[stem + '_sha256'], 'Filing file mismatch')
        url = 'https://lda.gov/filings/public/filing/' + row['filing_uuid'] + '/print/'
        require(url == row['print_url'], 'Filing address')
        date = datetime.strptime(row['signed_as_printed'].split()[0], '%m/%d/%Y').date().isoformat()
        require(date == ('2026-04-20', '2026-07-20', '2026-10-20')[index], 'Signature date')
        amount = Decimal(row['expenses_usd'])
        require(amount == (1560000, 1970000, 2110000)[index], 'Quarterly amount')
        issues = row['def_description'].split(' | ')
        require('DEF' in row['issue_codes'].split(',') and ISSUE in issues and len(issues) > 1
                and all(k in row['def_description'].lower() for k in ('export control', 'procurement')),
                'Defense subjects')
        require({'U.S. SENATE', 'U.S. HOUSE OF REPRESENTATIVES'} <= set(row['def_entities'].split(', ')),
                'Defense offices')
        doc = 'filings/' + row['pdf_file']
        sources.append([q, date, 'Anthropic LD-2', url, row['saved_utc'], row['source_sha256'],
                        'filings/' + row['source_file']])
        record.append([q, '2026', row['period'], date, row['registrant'], row['client'], 13, 'A',
                       format(amount, '.2f'), 'All issues', row['filing_uuid'], doc, row['def_pdf_page']])
        claims.append([q, f'Anthropic reported ${amount:,.0f} in federal lobbying expenses for {q} 2026.',
                       doc, 'Page 1, lines 1, 7, 8, 13 and 14'])
        claims.append([q + '_DEF', ISSUE, doc,
                       'Defense activity, lines 15 to 17, page ' + row['def_pdf_page']])
    value = sum(Decimal(r[8]) for r in record)
    require(value == Decimal(total['total_usd']) == 5640000, 'Nine-month expense')
    require(total['quarters'] == list(QUARTERS) and total['period'] == '2026-01-01/2026-09-30'
            and total['issue_specific_amounts_disclosed'] is False, 'Total scope')
    claims.extend([
        ['TOTAL', f'Anthropic reported ${value:,.0f} across all issues from January through September 2026.',
         'record.tsv', 'Sum of the three expenses_usd values'],
        ['BASIS', 'The returns give one expense per quarter and no amount for the later proposal.',
         'filings/filings.tsv', 'Lines 13 and 15 to 17 of all three filings'],
        ['CHAMBERS', 'The defense sections name the House and the Senate. The entries cover multiple topics.',
         'filings/def_activity.json', 'Each line_16 and line_17'],
    ])
    return record, sources, claims


def statements(rec, folder):
    sources = []
    for name, (date, read, url, digest_html) in ARTICLES.items():
        item = rec['sources'][name]
        require((item['date'], item['url'], item['sha256']) == (date, url, digest_html), 'Article source')
        require(item['read_utc'] == read and item['http_status'] == 200, 'Article retrieval')
        sources.append([name, date, item['title'], url, read, digest_html, 'article/record.json'])
    require('Sam McCandlish' in rec['sources']['article']['byline'], 'Article byline')
    require(rec['link'] == {'label': 'support laws', 'url': ARTICLES['essay'][2]}, 'Link to principles')
    require(rec['print']['page'] == 4 and digest(folder / rec['print']['image']) == rec['print']['sha256'],
            'Print comparison')
    quotes = rec['quotes']
    for name in ('defense', 'proposal'):
        v = rec['views'][name]
        require(' '.join(v['lines']) == quotes[name] and v['underline'] in quotes[name],
                'Visible quotation')
        require(digest(folder / v['image']) == v['sha256'], 'Excerpt image')
    require(quotes['defense'] == 'We also use AI to build AI, and the same risks apply to our own work.',
            'Company explanation')
    require(quotes['proposal'] == 'These steps are voluntary. We would prefer them not to be: we support laws '
            'that would apply to every frontier developer, including us, with waiting periods of perhaps '
            '60–90 days and government power to block training runs or model releases.', 'Proposal text')
    require(all(term in quotes['risk_process'] for term in ('internal frontier training/deployments',
            'an unacceptable risk to the public', 'well-defined administrative process')), 'Scope and process')
    require(all(term in quotes['advocacy'] for term in ('I intend', 'advocate for passing as much of items 1-5',
            'ideally at the federal level', 'states largely free')), 'Advocacy intention')
    proofs = 'article/record.json'
    claims = [
        ['NOV', 'Dario Amodei set out principles for legislation in November 2026.', proofs, 'sources.essay'],
        ['TEST', quotes['risk_process'], proofs, 'quotes.risk_process, second principle'],
        ['INTENT', quotes['advocacy'], proofs, 'quotes.advocacy, final paragraph of Proposed Principles'],
        ['DEC', 'Sam McCandlish wrote the statement published by Anthropic on December 18, 2026.',
         proofs, 'sources.article'],
        ['REASON', quotes['defense'], proofs, 'quotes.defense, first paragraph under What about our own work?'],
        ['PROPOSAL', quotes['proposal'], proofs, 'quotes.proposal, fourth paragraph of the same section'],
        ['LINK', 'The words “support laws” link to the November principles.', proofs, 'link'],
    ]
    return sources, claims


def tables():
    forms = ROOT / 'filings'
    article = ROOT / 'article'
    records, sources, claims = ledger(read_rows(forms / 'filings.tsv'),
                                     json.loads((forms / 'total.json').read_bytes()), forms)
    others, article_claims = statements(json.loads((article / 'record.json').read_bytes()), article)
    return {
        'sources.tsv': table('id signed_or_published document url retrieved_utc sha256 local_record', sources + others),
        'record.tsv': table('quarter year period signed registrant client line method expenses_usd scope '
                            'filing_uuid pdf defense_page', records),
        'claims.tsv': table('id statement source location', claims + article_claims),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='save regenerated tables in a new directory')
    args = parser.parse_args()
    generated = tables()
    if args.output:
        require(not args.output.exists(), 'Choose a new output directory')
        args.output.mkdir(parents=True)
    for name, value in generated.items():
        if args.output:
            with (args.output / name).open('xb') as f:
                f.write(value)
        else:
            require(value == (ROOT / name).read_bytes(), 'Table mismatch in ' + name)
    print('Three quarterly reports. Federal lobbying expenses across all issues, January to September 2026: $5,640,000.')
    print('The filings give no amount for the December proposal.')


if __name__ == '__main__':
    main()
