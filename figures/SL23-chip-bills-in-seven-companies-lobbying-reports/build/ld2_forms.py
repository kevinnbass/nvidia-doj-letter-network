"""Read the saved LDA.gov LD-2 report forms and compare them with the API.

Python 3.10+ with the standard library. Inputs are ROOT/pages/clients/*.json
and ROOT/pages/prints/<filing_uuid>.html. No requests are made.

    python3 -IB ld2_forms.py ROOT
    python3 -IB ld2_forms.py ROOT --write NEW_DIRECTORY
    python3 -IB ld2_forms.py ROOT --check DIRECTORY

read_forms(root) returns lists of string-valued rows keyed by table filename.
table_bytes(name, rows) renders a UTF-8 TSV, including its header.
Scope is the saved quarterly reports for 2025 Q1 through 2026 Q3. The caller
documents search coverage and any decisions on clients or legislation.

Senate Office of Public Records cannot vouch for the data or analyses derived
from these data after the data have been retrieved from LDA.gov.
"""
import argparse
from collections import defaultdict, deque
import csv
from datetime import datetime
import hashlib
from html import unescape
import io
import json
from pathlib import Path
import re
from uuid import UUID


COLUMNS = {
    'forms.tsv': (
        'filing_uuid status current_uuid previous_uuid registrant_id local_client_id '
        'client_id registrant client_field print_registrant print_client year quarter form '
        'amendment termination termination_date no_activity posted signed_local '
        'api_activities populated_line16 comparison source_page result_index '
        'response_sha256 print_url print_path print_sha256'
    ).split(),
    'line16.tsv': 'filing_uuid print_index status issue text html_line api_index mapped'.split(),
    'form_dispositions.tsv': (
        'filing_uuid status version_event comparison_to_previous verdict finding decision'
    ).split(),
}
PERIODS = ('first_quarter', 'second_quarter', 'third_quarter', 'fourth_quarter')
ORDINALS = ('1st', '2nd', '3rd', '4th')
# API labels can change after a filing was signed. Keep both labels in the
# output. Each exception is specific to an identifier and the two names.
REGISTRANT_NAMES = {
    ('2194', 'AMERICAN DEFENSE INTERNATIONAL, INC.', 'AMERICAN DEFENSE INTERNATIONAL'),
    ('18422', 'HOGAN LOVELLS US LLP',
     'HOGAN LOVELLS CADWALADER US LLP (FKA HOGAN LOVELLS US LLP)'),
    ('401104982', 'AQUIA GROUP, LLC', 'AQUIA GROUP INC.'),
    ('401105870', 'FORZA DC, LLC (FKA FORZA DC STRATEGIES, LLC)', 'FORZA DC, LLC'),
    ('401105870', 'FORZA DC STRATEGIES, LLC', 'FORZA DC, LLC'),
    ('401106911', 'MS. KATHERINE OH', 'KATHERINE OH'),
    ('401109102', 'MR. JAMES JOCHUM', 'JAMES JOCHUM'),
}
CLIENT_NAMES = {
    ('63122', 'GOOGLE CLOUD', 'GOOGLE CLIENT SERVICES FKA GOOGLE CLOUD'),
    ('184332', 'META PLATFORMS, INC. (FORMERLY FACEBOOK, INC. AND VARIOUS SUBSIDIARIES',
     'META PLATFORMS INC (FORMERLY FACEBOOK INC AND VARIOUS SUBSIDIARIES'),
    ('195365', 'META PLATFORMS INC. (FORMERLY FACEBOOK, INC. & VARIOUS SUBSIDIARIES)',
     'META PLATFORMS INC (FORMERLY FACEBOOK INC & VARIOUS SUBSIDIARIES)'),
    ('198599', 'META PLATFORMS, INC. (FORMERLY FACEBOOK, INC. AND VARIOUS SUBSIDIARIES)',
     'META PLATFORMS INC (FORMERLY FACEBOOK INC AND VARIOUS SUBSIDIARIES)'),
    ('201059', 'META PLATFORMS, INC. (FKA FACEBOOK)', 'META PLATFORMS INC (FKA FACEBOOK)'),
    ('205111', 'GOOGLE CLOUD', 'GOOGLE PUBLIC SECTOR (FKA GOOGLE CLOUD)'),
    ('205111', 'GOOGLE PUBLIC SECTOR (AKA GOOGLE CLOUD)', 'GOOGLE PUBLIC SECTOR (FKA GOOGLE CLOUD)'),
}

BOX = r'<input type="checkbox" disabled( checked)?>'
ACTIVITY = re.compile(
    r'<p>\s*15\. General issue area code\s*([A-Z]{3}|)</p>\s*'
    r'<p>16\. Specific lobbying issues</p>\s*'
    r'<p class="lightbox">([^<]*(?:<br\s*/?>[^<]*)*)</p>\s*'
    r'(?=<p>\s*17\. House\(s\) of Congress and Federal agencies)'
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def folded(s):
    return ' '.join(s.replace('\u200b', '').split())


def clean(html):
    """Fold layout spaces, keeping the original case, punctuation and Unicode."""
    v = re.sub(r'<br\s*/?>', ' ', html, flags=re.I)
    require('<' not in v, 'Unexpected markup inside a field')
    return folded(unescape(v))


def one(pattern, html):
    matches = list(re.finditer(pattern, html, re.S))
    require(len(matches) == 1, f'Expected one field for {pattern!r}, found {len(matches)}')
    return matches[0]


def report_code(q, amendment, termination, no_activity):
    """A termination amendment has a distinct code in the LDA filing type list."""
    if amendment and termination:
        code, label = f'{q}@', 'Termination Amendment'
    elif amendment:
        code, label = f'{q}A', 'Amendment'
    elif termination:
        code, label = f'{q}T', 'Termination'
    else:
        code, label = f'Q{q}', 'Report'
    if no_activity:
        code += 'Y'
        label += ' (No Activity)'
    return code, f'{ORDINALS[q-1]} Quarter - {label}'


def parse_print(data):
    """Extract one LD-2 from the UTF-8 HTML bytes, retaining every Line 16 sheet."""
    page = data.decode('utf-8-sig')

    def field(pattern):
        return clean(one(pattern, page).group(1))

    def checked(label):
        return bool(one(label + r'\s*' + BOX, page).group(1))

    require(field(r'<title>([^<]+)</title>') == 'LD-2 Disclosure Form'
            and '>LOBBYING REPORT</td>' in page
            and re.search(r'</body>\s*</html>\s*$', page), 'Incomplete or non-LD-2 print')
    stamp = field(
        r'Digitally Signed By:[^<]*</div>\s*</td>\s*<td[^>]*>Date</td>\s*'
        r'<td><div[^>]*>([^<]*)</div>')
    signed = datetime.strptime(stamp, '%m/%d/%Y %I:%M:%S %p').isoformat()
    quarters = [q for q in range(1, 5) if checked(fr'<td>Q{q} \([^<]*\)')]
    require(len(quarters) == 1, 'A quarterly report must have one checked quarter')
    q = quarters[0]
    amended = checked(r'9\. Check if this filing amends a previously filed version of this report')
    ended = checked(r'10\. Check if this is a Termination Report')
    inactive = checked(r'11\. No Lobbying Issue Activity')
    form, label = report_code(q, amended, ended, inactive)
    end = field(r'Termination Date</td>\s*<td[^>]*><div[^>]*>([^<]*)</div>')
    require(ended == bool(end), 'Termination date and Line 10 disagree')
    senate = field(r'5\. Senate ID#<div[^>]*>([^<]+)</div>')
    require(re.fullmatch(r'[0-9]+ ?- ?[0-9]+', senate), 'Missing or malformed Senate ID')
    reg, local = (s.strip() for s in senate.split('-'))
    date_format = '%m/%d/%y' if len(end.split('/')[-1]) == 2 else '%m/%d/%Y'
    issues = [
        dict(code=m[1], text=clean(m[2]), html_line=page.count('\n', 0, m.start(2)) + 1)
        for m in ACTIVITY.finditer(page)
    ]
    require(issues and len(issues) == page.count('16. Specific lobbying issues')
            == page.count('15. General issue area code')
            == page.count('17. House(s) of Congress and Federal agencies'),
            'Each Line 16 needs its own Lines 15 and 17')
    for a in issues:
        require(bool(a['code']) == bool(a['text']) == (not inactive),
                'Issue code or Line 16 conflicts with Line 11')
    return dict(
        document='LD-2', sha256=digest(data), signed_local=signed,
        form=form, label=label, amendment=amended, termination=ended,
        termination_date=datetime.strptime(end, date_format).date().isoformat() if end else '',
        no_activity=inactive,
        year=int(field(r'8\. Year</td>\s*<td[^>]*><div[^>]*>([^<]+)</div>')),
        quarter=f'Q{q}', registrant_id=reg, local_client_id=local,
        registrant=field(r'1\. Registrant Name</span>.*?Self Employed Individual'
                         r'<div[^>]*>([^<]+)</div>'),
        client=field(r'7\. Client Name</td>.*?<tr><td colspan="3"><div[^>]*>([^<]+)</div>'),
        line16=issues, line16_count=sum(bool(a['text']) for a in issues))


def read_api(root):
    """Keep the first source location in filename order for identical overlaps."""
    seen = {}
    reports = {}
    for page in sorted((root / 'pages/clients').glob('*.json')):
        raw = page.read_bytes()
        path, sha = page.relative_to(root).as_posix(), digest(raw)
        api = json.loads(raw)
        require(isinstance(api, dict) and isinstance(api.get('results'), list),
                f'{path} lacks a filings results list')
        for index, d in enumerate(api['results']):
            i = d['filing_uuid']
            require(str(UUID(i)) == i, f'{path} has an invalid UUID {i}')
            if i in seen:
                require(seen[i] == d, f'{i} differs between API pages')
                continue
            seen[i] = d
            if d['filing_type'] in ('RR', 'RA') or d['filing_year'] not in (2025, 2026):
                continue
            require(d['filing_period'] in PERIODS, f'{i} has an unexpected period')
            if d['filing_year'] == 2026 and d['filing_period'] == 'fourth_quarter':
                continue
            require(d['filing_document_url'] == f'https://lda.gov/filings/public/filing/{i}/print/'
                    and d['url'] == f'https://lda.gov/api/v1/filings/{i}/', f'{i} has a conflicting URL')
            reports[i] = (d, path, index, sha)
    require(reports, 'No in-scope LD-2 filings in the saved API pages')
    return reports


def identity(f, d):
    """Check form, date, period, paired Senate IDs and both names."""
    posted = datetime.fromisoformat(d['dt_posted'])
    require(posted.tzinfo is not None and posted.replace(tzinfo=None).isoformat() == f['signed_local'],
            'API posting time and printed signature time differ')
    require(f['form'] == d['filing_type'] and f['label'] == d['filing_type_display'],
            'Filing type or display label differs from the printed checkboxes')
    require(f['year'] == d['filing_year']
            and f['quarter'] == f"Q{PERIODS.index(d['filing_period']) + 1}", 'Reporting period differs')
    require(f['termination_date'] == (d['termination_date'] or ''), 'Termination date differs')
    require(f['registrant_id'] == str(d['registrant']['id'])
            and f['local_client_id'] == str(d['client']['client_id']), 'Senate ID differs')
    changes = []
    for k, key, exceptions in [('registrant', f['registrant_id'], REGISTRANT_NAMES),
                               ('client', str(d['client']['id']), CLIENT_NAMES)]:
        printed, api = folded(f[k]).upper(), folded(d[k]['name']).upper()
        require(printed and api and key.isdigit(), f'Missing {k} name or ID')
        if printed != api:
            require((key, printed, api) in exceptions,
                    f'Review {k} labels {(key, printed, api)!r}')
            changes.append(k)
    return changes


def align(f, d):
    """Link each printed issue to one occurrence of its code and complete text."""
    activities = d['lobbying_activities']
    require(isinstance(activities, list), 'Missing API activity list')
    if not activities:
        return [None] * len(f['line16']), 'blank sheet' if f['no_activity'] else 'print only'
    require(not f['no_activity'], 'API activities against a checked Line 11')
    positions = defaultdict(deque)
    for n, a in enumerate(activities):
        positions[a['general_issue_code'], folded(a['description'] or '')].append(n)
    result = []
    for j, a in enumerate(f['line16']):
        remaining = positions[a['code'], a['text']]
        require(remaining, f'No API match for printed issue {j} ({a["code"]})')
        result.append(remaining.popleft())
    require(not any(positions.values()), 'API issue missing from print')
    return result, 'same order' if result == list(range(len(activities))) else 'different order'


def order_versions(forms, reports):
    """One latest saved report per registrant, local client, year and quarter.

    Retain all UUIDs. A later ordinary report or termination in the same
    period is explicitly identified, even when the amendment box is clear.
    """
    groups = defaultdict(list)
    for i, f in forms.items():
        key = (f['registrant_id'], f['local_client_id'], f['year'], f['quarter'])
        groups[key].append(i)
    result = {}
    for key, ids in groups.items():
        require(len({reports[i][0]['client']['id'] for i in ids}) == 1,
                f'Conflicting API client IDs in {key}')
        time = {i: datetime.fromisoformat(reports[i][0]['dt_posted']) for i in ids}
        require(len(set(time.values())) == len(ids), f'Unresolved posting time tie in {key}')
        order = sorted(ids, key=time.get)
        previous = ''
        for i in order:
            f = forms[i]
            if not previous:
                event = 'amendment without earlier return' if f['amendment'] else 'first saved report'
                change = ''
            else:
                event = ('amendment' if f['amendment'] else
                         'later termination' if f['termination'] else 'later ordinary report')
                before, after = [[(a['code'], a['text']) for a in forms[u]['line16']]
                                 for u in (previous, i)]
                change = ('identical' if before == after else
                          'order only' if sorted(before) == sorted(after) else 'changed')
            result[i] = (order[-1], previous, event, change)
            previous = i
    return result


def disposition(names, comparison, event, status):
    findings, actions = [], []
    if names:
        findings.append(f"The {' and '.join(names)} names differ between the print and the API.")
        actions.append('Keep both labels. The Senate IDs, period and signature time agree.')
    if comparison == 'different order':
        findings.append('The order of the issues differs.')
        actions.append('Match the code and full text once per occurrence. Keep printed order.')
    elif comparison == 'blank sheet':
        findings.append('Line 11 is checked and Line 16 is blank.')
        actions.append('Keep the blank sheet. It contributes no issue text.')
    elif comparison == 'print only':
        findings.append('The API activity list is empty. Line 11 is unchecked and Line 16 has text.')
        actions.append('Use all printed issues. Leave the API indexes empty.')
    if event == 'amendment without earlier return':
        findings.append('The earliest saved version is an amendment.')
        actions.append('Limit the comparison to the versions returned by the searches.')
    elif event in ('later termination', 'later ordinary report'):
        findings.append('A later filing for the same quarter has Line 9 unchecked.')
        actions.append('Retain both filings and distinguish the later filing from an amendment.')
    actions.append('Use as the latest saved report for this period.' if status == 'current'
                   else 'Retain the earlier version for comparison only.')
    return ('qualification' if findings else 'ok',
            ' '.join(findings) or 'Form identity, period, filing type and issues agree.',
            ' '.join(actions))


def read_forms(root):
    """Compare a complete saved set. Raise ValueError on a missing or unresolved match."""
    root = Path(root)
    reports = read_api(root)
    actual = {p.stem for p in (root / 'pages/prints').glob('*.html')}
    require(actual == set(reports),
            f'Print set mismatch. Missing {sorted(reports.keys()-actual)[:5]}, '
            f'unexpected {sorted(actual-reports.keys())[:5]}')
    forms, checks = {}, {}
    for i in sorted(reports):
        d = reports[i][0]
        try:
            f = forms[i] = parse_print((root / 'pages/prints' / (i + '.html')).read_bytes())
            checks[i] = (identity(f, d), *align(f, d))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f'{i} — {exc}') from exc
    versions = order_versions(forms, reports)
    tables = {name: [] for name in COLUMNS}

    def add(name, *values):
        tables[name].append(dict(zip(COLUMNS[name], map(str, values), strict=True)))

    for i, f in forms.items():
        d, source, index, sha = reports[i]
        names, indexes, comparison = checks[i]
        latest, previous, event, change = versions[i]
        status = 'current' if latest == i else 'superseded'
        add('forms.tsv', i, status, latest, previous, f['registrant_id'], f['local_client_id'],
            d['client']['id'], d['registrant']['name'], d['client']['name'], f['registrant'],
            f['client'], f['year'], f['quarter'], f['form'], int(f['amendment']), int(f['termination']),
            f['termination_date'], int(f['no_activity']), d['dt_posted'], f['signed_local'],
            len(d['lobbying_activities']), f['line16_count'], comparison, source, index, sha,
            d['filing_document_url'], f'pages/prints/{i}.html', f['sha256'])
        for j, (a, k) in enumerate(zip(f['line16'], indexes, strict=True)):
            add('line16.tsv', i, j, status, a['code'], a['text'], a['html_line'],
                '' if k is None else k, comparison if k is None else 'same issue code and text')
        add('form_dispositions.tsv', i, status, event, change,
            *disposition(names, comparison, event, status))
    return tables


def table_bytes(name, rows):
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=COLUMNS[name], delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode('utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Reconcile saved LD-2 forms against the filings API')
    parser.add_argument('root', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', type=Path, metavar='NEW_DIRECTORY')
    mode.add_argument('--check', type=Path, metavar='DIRECTORY')
    args = parser.parse_args(argv)
    tables = read_forms(args.root)
    if args.write:
        args.write.mkdir()
    for name, rows in tables.items():
        data = table_bytes(name, rows)
        if args.write:
            with (args.write / name).open('xb') as file:
                file.write(data)
        if args.check or args.write:
            require(((args.check or args.write) / name).read_bytes() == data, f'{name} differs')
        print(name, len(rows), digest(data))


if __name__ == '__main__':
    main()
