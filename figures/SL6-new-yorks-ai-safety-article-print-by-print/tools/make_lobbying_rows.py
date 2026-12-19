#!/usr/bin/env python3
"""make_lobbying_rows.py (round 2): tables/lobbying_rows_jan_feb_2026.tsv, the State's lobbying rows of January and February 2026
that name the amendment bill (A9449, the same as S8828) for the four clients the post names, every field as the State's service
prints it, taken by script from pages/new_york_state_lobbying/state_t9kf_2026_bills.json (data.ny.gov t9kf-dqbc). A report
prints no position; the rows are a floor, not a count (free-text entries and the semi-annual client reports are not in them).
Each client name is found again in the saved answer's bytes; a planted client name must not be found.
  python3 -I -B tools/make_lobbying_rows.py"""
import json, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(H, 'pages', 'new_york_state_lobbying', 'state_t9kf_2026_bills.json')
CLIENTS = ['Anthropic PBC', 'Google Client Services LLC', 'a16z Capital Management, L.L.C.', 'American Innovators Network']
PLANTED = 'Planted Client Holdings LLC'
F = ['form_submission_id', 'reporting_year', 'reporting_period', 'principal_lobbyist_name', 'contractual_client_name', 'lobbying_focus_type',
     'focus_identifying_number', 'government_body', 'party_name']


def main():
    raw = open(SRC, encoding='utf-8').read()
    rows = json.loads(raw)
    for c in CLIENTS:
        assert json.dumps(c)[1:-1] in raw, c
    assert PLANTED not in raw, 'planted client found: the search is broken'
    keep = [r for r in rows if r.get('reporting_year') == '2026' and r.get('reporting_period') == 'Jan/Feb'
            and r.get('contractual_client_name') in CLIENTS and r.get('focus_identifying_number') in ('A9449', 'S8828')]
    keep.sort(key=lambda r: [r.get(k, '') for k in F])
    assert {r['contractual_client_name'] for r in keep} == set(CLIENTS)
    with open(os.path.join(H, 'tables', 'lobbying_rows_jan_feb_2026.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(F) + '\n')
        for r in keep:
            f.write('\t'.join(r.get(k, '') for k in F) + '\n')
    print('lobbying rows', len(keep))


main()
