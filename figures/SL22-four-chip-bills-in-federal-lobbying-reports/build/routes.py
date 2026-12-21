"""Reconcile the saved LDA name and client-ID searches offline.

Each filing UUID identifies one version, including registrations, amendments
and terminations. A zero counts returned records for a directory ID and
quarter. It makes no claim about whether lobbying occurred.
"""
import csv
import hashlib
import io
import json
import re
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit
from uuid import UUID


TERMS = {
    'AI Policy Network', 'Alliance for Secure AI', 'American Security Fund',
    'Anthropic', 'Center for AI Safety', 'Demand Progress', 'FDD Action',
    'Secure AI Project',
}
PERIODS = {2025: 4, 2026: 3}
QUARTERS = ('first_quarter', 'second_quarter', 'third_quarter', 'fourth_quarter')
SEARCH = {
    'clients': ('clients', 'client_name'),
    'lda': ('filings', 'client_name'),
    'by_id': ('filings', 'client_id'),
}
PAGE_SIZE = 25


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(record):
    """UTF-8 JSON with sorted object keys, original array order and no padding."""
    return json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(',', ':')).encode('utf-8')


def tsv(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode('utf-8')


def query(kind, url, *, allow_first=False):
    """Identify a query independently of parameter order and URL encoding."""
    endpoint, field = SEARCH[kind]
    u = urlsplit(url)
    check((u.scheme, u.netloc, u.path, u.fragment) ==
          ('https', 'lda.gov', f'/api/v1/{endpoint}/', ''), 'Search endpoint ' + url)
    pairs = parse_qsl(u.query, keep_blank_values=True, strict_parsing=True)
    params = dict(pairs)
    check(len(params) == len(pairs), 'Repeated parameter ' + url)
    if allow_first:
        # The API omits page=1 from the previous link on page two.
        params.setdefault('page', '1')
    keys = {field, 'page', 'page_size'}
    if endpoint == 'filings':
        keys.add('filing_year')
    check(set(params) == keys and params['page_size'] == str(PAGE_SIZE), 'Search filters ' + url)
    page = int(params['page'])
    check(page > 0 and str(page) == params['page'], 'Page number ' + url)
    return (kind, params[field], params.get('filing_year', '')), page


def responses(root):
    """Check every search response, including empty pages, before using results."""
    manifest = (root / 'record/sources.tsv').read_bytes().decode('utf-8')
    groups = defaultdict(dict)
    files = set()
    for source in csv.DictReader(io.StringIO(manifest), delimiter='\t'):
        path, kind = source['file'], source['kind']
        if kind not in SEARCH or path == 'pages/lda/filingtypes.json':
            continue
        check(path not in files and Path(path).parent == Path('pages') / kind, 'Source path ' + path)
        files.add(path)
        check(source['host'] == 'lda.gov' and source['http'] == '200', 'Source status ' + path)
        retrieved = datetime.fromisoformat(source['retrieved_utc'].replace('Z', '+00:00'))
        check(retrieved.utcoffset() == timedelta(0), 'UTC retrieval time ' + path)
        data = (root / path).read_bytes()
        check(len(data) == int(source['bytes']) and hashlib.sha256(data).hexdigest() == source['sha256'],
              'Response bytes ' + path)
        key, page = query(kind, source['url'])
        check(page not in groups[key], 'Repeated page ' + path)
        groups[key][page] = source, json.loads(data)
    found = {p.relative_to(root).as_posix() for kind in SEARCH
             for p in (root / 'pages' / kind).iterdir() if p.is_file()}
    fixed = {'pages/lda/filingtypes.json', 'pages/lda/tos.html'}
    check(found == files | fixed and not files & fixed, 'Search page inventory')

    searches = []
    for key, pages in sorted(groups.items()):
        kind, value, year = key
        check(1 in pages, 'Missing first page ' + str(key))
        total = pages[1][1]['count']
        check(type(total) is int and total >= 0, 'Result count ' + str(key))
        last = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        check(len(pages) == last and max(pages) == last, 'Page gap ' + str(key))
        for page, (source, body) in sorted(pages.items()):
            path = source['file']
            size = min(PAGE_SIZE, total - (page - 1) * PAGE_SIZE)
            check(type(body['count']) is int and body['count'] == total
                  and isinstance(body['results'], list) and len(body['results']) == size,
                  'Incomplete page ' + path)
            for label, target in [('previous', page - 1), ('next', page + 1)]:
                link = body[label]
                expected = (key, target) if 1 <= target <= last else None
                actual = query(kind, link, allow_first=target == 1) if link is not None else None
                check(actual == expected, 'Wrong ' + label + ' link ' + path)
            endpoint, field = SEARCH[kind]
            searches.append(dict(kind=kind, endpoint=endpoint, field=field, value=value,
                                 filing_year=year, page=page, pages=last, page_size=PAGE_SIZE,
                                 page_results=size, total_results=total, previous=body['previous'],
                                 next=body['next'], file=path, host=source['host'], url=source['url'],
                                 retrieved_utc=source['retrieved_utc'], http=source['http'],
                                 bytes=source['bytes'], sha256=source['sha256']))
    return groups, searches


def results(pages):
    for _, (source, body) in sorted(pages.items()):
        for index, record in enumerate(body['results']):
            yield record, source['file'], index


def reproduce(root: Path) -> dict[str, bytes]:
    groups, searches = responses(root)
    clients = {}
    expected = {('clients', term, '') for term in TERMS}
    check({k for k in groups if k[0] == 'clients'} == expected, 'Directory search set')
    for key in sorted(expected):
        for client, path, index in results(groups[key]):
            # client.id is the directory key. Several clients share a local client_id.
            cid = client['id']
            check(type(cid) is int and cid > 0 and cid not in clients, 'Directory ID ' + str(cid))
            registrant = client['registrant']
            check(client['url'] == f'https://lda.gov/api/v1/clients/{cid}/'
                  and registrant['url'] == f"https://lda.gov/api/v1/registrants/{registrant['id']}/",
                  'Directory links ' + str(cid))
            clients[cid] = client, path, index, key[1]
    expected.update(('lda', term, str(y)) for term in TERMS for y in PERIODS)
    expected.update(('by_id', str(cid), str(y)) for cid in clients for y in PERIODS)
    check(set(groups) == expected, 'Filing search coverage by name, ID and year')

    copies = {'lda': {}, 'by_id': {}}
    for (kind, value, year), pages in sorted(groups.items()):
        if kind == 'clients':
            continue
        for record, path, index in results(pages):
            uid = record['filing_uuid']
            check(str(UUID(uid)) == uid and uid not in copies[kind], 'Invalid or repeated UUID ' + uid)
            cid = record['client']['id']
            check(cid in clients and record['filing_year'] == int(year), 'Client or year ' + uid)
            check(value == (str(cid) if kind == 'by_id' else clients[cid][3]), 'Search result ' + uid)
            copies[kind][uid] = record, path, index
    named, by_id = copies['lda'], copies['by_id']
    check(named and named.keys() == by_id.keys(), 'Different filing UUID sets')

    routes = []
    cells = defaultdict(list)
    for uid, (record, path, index) in sorted(named.items()):
        second, other_path, other_index = by_id[uid]
        data = canonical(record)
        check(data == canonical(second), 'Filing fields differ ' + uid)
        check(record['url'] == f'https://lda.gov/api/v1/filings/{uid}/'
              and record['filing_document_url'] == f'https://lda.gov/filings/public/filing/{uid}/print/',
              'Filing links ' + uid)
        cid = record['client']['id']
        combined = dict(**record['client'], registrant=record['registrant'])
        check(canonical(combined) == canonical(clients[cid][0]), 'Directory fields differ ' + uid)
        year, code = record['filing_year'], record['filing_type']
        quarter = QUARTERS.index(record['filing_period']) + 1
        check(quarter <= PERIODS[year], 'Quarter outside selection ' + uid)
        form = 'LD-1' if code in ('RR', 'RA') else 'LD-2'
        check(form == 'LD-1' or re.fullmatch(f'(Q{quarter}|{quarter}[AT@])Y?', code),
              'Unexpected filing type ' + uid)
        row = dict(filing_uuid=uid, client_id=cid, registrant_id=record['registrant']['id'],
                   filing_year=year, quarter=quarter, form=form, filing_type=code,
                   dt_posted=record['dt_posted'], name_page=path, name_index_zero_based=index,
                   id_page=other_path, id_index_zero_based=other_index,
                   canonical_sha256=hashlib.sha256(data).hexdigest(), filing_api=record['url'],
                   filing_document_url=record['filing_document_url'])
        routes.append(row)
        cells[cid, year, quarter].append(row)

    directory = []
    for cid, (client, path, index, term) in sorted(clients.items()):
        registrant = client['registrant']
        for year, end in PERIODS.items():
            pages = groups['by_id', str(cid), str(year)]
            paths = '|'.join(pages[p][0]['file'] for p in sorted(pages))
            for quarter in range(1, end + 1):
                rows = sorted(cells[cid, year, quarter], key=lambda r: (r['dt_posted'], r['filing_uuid']))
                ld1 = sum(r['form'] == 'LD-1' for r in rows)
                directory.append(dict(client_id=cid, client_as_listed=client['name'],
                                      local_client_id=client['client_id'], effective_date=client['effective_date'],
                                      registrant_id=registrant['id'], registrant_as_listed=registrant['name'],
                                      query_name=term, directory_page=path, directory_index_zero_based=index,
                                      year=year, quarter=quarter, filings=len(rows), ld1_entries=ld1,
                                      ld2_versions=len(rows) - ld1, uuids='|'.join(r['filing_uuid'] for r in rows),
                                      id_pages=paths))
    check(sum(r['filings'] for r in directory) == len(routes), 'Quarter totals')
    return {'routes.tsv': tsv(routes), 'directory.tsv': tsv(directory), 'searches.tsv': tsv(searches)}
