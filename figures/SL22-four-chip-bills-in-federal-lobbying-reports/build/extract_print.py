"""Read saved LDA.gov HTML print forms. Use Python 3.10 or newer.

    python3 extract_print.py FORM.html [MORE.html ...] > forms.jsonl

Each output line describes one input. The parser keeps printed order, folds spaces
and line breaks and decodes HTML character references. A blank activity sheet
is retained in line16 with an empty text value. line16_count counts populated
descriptions. An LD-1 registration has Line 12 instead of report Line 16.
A change to the form layout requires a fresh check of the field boundaries.
This script does not make network requests.
"""
import argparse
from datetime import datetime
import hashlib
from html import unescape
import json
from pathlib import Path
import re


def clean(value):
    """Preserve punctuation and case. The print template uses zero-width padding."""
    value = re.sub(r'<br\s*/?>', ' ', value, flags=re.I)
    if re.search(r'<[^>]+>', value):
        raise ValueError("Unexpected markup in a field")
    return ' '.join(unescape(value).replace('\u200b', '').split())


def one(pattern, markup):
    matches = list(re.finditer(pattern, markup, re.S))
    if len(matches) != 1:
        raise ValueError(f"Expected one field for {pattern!r}, found {len(matches)}")
    return matches[0]


def field(pattern, markup):
    return clean(one(pattern, markup).group(1))


BOX = r'<input type="checkbox" disabled( checked)?>'
ACTIVITY = re.compile(
    r'<p>\s*15\. General issue area code\s*([A-Z]{3}|)</p>\s*'
    r'<p>16\. Specific lobbying issues</p>\s*'
    r'<p class="lightbox">([^<]*(?:<br\s*/?>[^<]*)*)</p>\s*'
    r'(?=<p>\s*17\. House\(s\) of Congress and Federal agencies)'
)


def parse_print(data):
    """Return a dictionary from the UTF-8 response body (bytes or text)."""
    if isinstance(data, str):
        data = data.encode('utf-8')
    page = data.decode('utf-8-sig')
    form = field(r'<title>(LD-[12]) Disclosure Form</title>', page)
    stamp = field(
        r'Digitally Signed By:[^<]*</div>\s*</td>\s*<td[^>]*>Date</td>\s*'
        r'<td><div[^>]*>([^<]*)</div>', page)
    record = {
        'document': form,
        'sha256': hashlib.sha256(data).hexdigest(),
        'signed_local': datetime.strptime(stamp, '%m/%d/%Y %I:%M:%S %p').isoformat(),
        'line16': [],
        'line16_count': 0,
    }
    if form == 'LD-1':
        if 'LOBBYING REGISTRATION' not in page or '16. Specific lobbying issues' in page:
            raise ValueError('Inconsistent registration header')
        options = one(r'Check One:</span>' + BOX + r'\s*New Registrant\s*' + BOX
                      + r'\s*New Client for Existing Registrant\s*' + BOX
                      + r'\s*Amendment</div>', page).groups()
        if sum(map(bool, options)) != 1:
            raise ValueError('Ambiguous registration type')
        issue = one(r'<p>12\. Specific lobbying issues \(current and anticipated\)</p>\s*'
                    r'<p>(.*?)</p>', page)
        record.update(
            form='RA' if options[2] else 'RR',
            amendment=bool(options[2]), termination=None, no_activity=None,
            registration_type=('new registrant', 'new client', 'amendment')[list(map(bool, options)).index(True)],
            registrant_id=field(r'Senate Identification</td>\s*<td><div[^>]*>([^<]+)</div>', page),
            client=field(r'7\. Client name</td>\s*<td><div[^>]*>([^<]+)</div>', page),
            registrant=field(r'3\. Registrant</td>\s*<td>Organization</td>\s*'
                             r'<td[^>]*><div[^>]*>([^<]+)</div>', page),
            effective=field(r'1\. Effective Date of Registration</td>\s*<td><div[^>]*>([^<]+)</div>', page),
            line12=clean(issue.group(1)), line12_html_line=page.count('\n', 0, issue.start(1)) + 1,
            line11_codes=re.findall(r'\b[A-Z]{3}\b', one(
                r'11\. General lobbying issue areas \(Select all applicable codes\)\.</p>(.*?)'
                r'<p>12\. Specific lobbying issues', page).group(1)))
        return record
    if 'LOBBYING REPORT' not in page:
        raise ValueError('Missing report header')
    quarter_flags = [bool(one(fr'<td>Q{n} \([^<]*\) ' + BOX, page).group(1))
                     for n in range(1, 5)]
    if sum(quarter_flags) != 1:
        raise ValueError('Ambiguous reporting quarter')
    quarter = str(quarter_flags.index(True) + 1)
    amended, ended, inactive = [
        bool(one(label + r'\s*' + BOX, page).group(1)) for label in (
            r'9\. Check if this filing amends a previously filed version of this report',
            r'10\. Check if this is a Termination Report',
            r'11\. No Lobbying Issue Activity',
        )]
    if amended and ended:
        raise ValueError('Review a report marked as both amendment and termination')
    code = quarter + 'A' if amended else quarter + 'T' if ended else 'Q' + quarter
    senate_id = field(r'5\. Senate ID#<div[^>]*>([^<]+)</div>', page)
    reg, client_local = senate_id.split('-', 1)
    issues = [
        {'code': item.group(1), 'text': clean(item.group(2)),
         'html_line': page.count('\n', 0, item.start(2)) + 1}
        for item in ACTIVITY.finditer(page)
    ]
    if not issues or len(issues) != page.count('16. Specific lobbying issues') or (
            len(issues) != page.count('15. General issue area code')):
        raise ValueError('Could not match every Line 16 to Lines 15 and 17')
    record.update(
        form=code + ('Y' if inactive else ''), amendment=amended, termination=ended,
        termination_date=field(r'Termination Date</td>\s*<td[^>]*><div[^>]*>([^<]*)</div>', page),
        no_activity=inactive,
        year=int(field(r'8\. Year</td>\s*<td[^>]*><div[^>]*>([^<]+)</div>', page)),
        quarter='Q' + quarter, registrant_id=reg, local_client_id=client_local,
        registrant=field(r'1\. Registrant Name</span>.*?Self Employed Individual'
                         r'<div[^>]*>([^<]+)</div>', page),
        client=field(r'7\. Client Name</td>.*?<tr><td colspan="3"><div[^>]*>([^<]+)</div>', page),
        line16=issues, line16_count=sum(bool(each['text']) for each in issues))
    return record


def main():
    parser = argparse.ArgumentParser(description='Extract fields from saved LDA.gov HTML forms')
    parser.add_argument('forms', nargs='+', type=Path)
    args = parser.parse_args()
    for path in args.forms:
        try:
            item = parse_print(path.read_bytes())
        except ValueError as exc:
            raise ValueError(f'{path.name} cannot be read as an LDA print form. {exc}') from exc
        print(json.dumps({'file': path.name, **item}, ensure_ascii=False))


if __name__ == '__main__':
    main()
