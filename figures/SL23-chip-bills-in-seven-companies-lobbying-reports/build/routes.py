"""Reconcile the saved LDA filing searches without network access.

The query parameter client_id identifies client.id. A filing's local number,
client.client_id, belongs to one registrant. A quarterly report is identified
by that registrant, local number, reporting year and quarter. A filing UUID
identifies one submitted version. Only the last posting in a group is current.

The client labels and ID assignments below describe this snapshot. Keep the
two intermediaries and the unrelated name matches visible in all tables.
Activity counts describe API fields only. Bill counts use the printed forms.
"""
import csv
import hashlib
import io
import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit
from uuid import UUID


API = "https://lda.gov/api/v1/"
SOURCE_FIELDS = "file kind host url retrieved_utc http bytes sha256".split()
PAGE_SIZE = 25
YEARS = (2025, 2026)
LAST_QUARTER = (2026, 3)
PERIODS = {
    "first_quarter": (1, "1st Quarter (Jan 1 - Mar 31)"),
    "second_quarter": (2, "2nd Quarter (Apr 1 - June 30)"),
    "third_quarter": (3, "3rd Quarter (July 1 - Sep 30)"),
    "fourth_quarter": (4, "4th Quarter (Oct 1 - Dec 31)"),
}
# Announced totals for the complete annual searches, including registrations,
# prior versions, overlapping names and any fourth-quarter 2026 submissions.
NAME_COUNTS = {
    "Alphabet": (0, 0), "Amazon": (104, 80), "Anthropic": (23, 33),
    "Google": (90, 61), "Meta Platforms": (93, 72), "Microsoft": (88, 60),
    "OpenAI": (18, 13), "Scale AI": (16, 12), "AMZN": (0, 0),
    "AWS": (4, 3), "Facebook": (25, 19), "Open-AI": (0, 0),
    "Open A.I.": (0, 0), "Open AI": (5, 4), "SCALEAI": (0, 0),
}
# This ID was identified separately. Its two saved pages are in pages/clients.
# There is no second, independent search by name for the label SCALE.
ID_ONLY = 57254

# Exact LDA labels and directory IDs. The two indirect clients are the clients
# of Tower 19 and JGB respectively. The name matches below them concern other
# organizations. Overlapping Meta and Facebook searches identify the same IDs.
CLIENTS = (
    ("Amazon", "direct", "AMAZON", (64159, 197195)),
    ("Amazon", "direct", "AMAZON CORPORATE", (202601,)),
    ("Amazon", "direct", "AMAZON CORPORATE LLC", (202412,)),
    ("Amazon", "direct", "AMAZON CORPORATE, LLC", (53262, 172568)),
    ("Amazon", "direct", "AMAZON WEB SERVICES", (52885, 203895, 206247)),
    ("Amazon", "direct", "AMAZON WEB SERVICES, INC.", (50864, 59582, 71816)),
    ("Amazon", "direct", "AMAZON.COM", (57998, 163092, 201188)),
    ("Amazon", "direct", "AMAZON.COM (FRA PILLPACK AN AMAZON COMPANY)", (64566, 172284)),
    ("Amazon", "direct", "AMAZON.COM SERVICES LLC", (50892, 54243, 58803, 158902, 210537, 211551)),
    ("Amazon", "direct", "AMAZON.COM SERVICES, INC.", (184204, 210237)),
    ("Amazon", "direct", "AMAZON.COM, INC.", (182923,)),
    ("Amazon", "direct", "AWS PUBLIC POLICY, AMERICAS", (63312,)),
    ("Anthropic", "direct", "ANTHROPIC", (59201, 69992)),
    ("Anthropic", "direct", "ANTHROPIC PBC", (70706, 72032)),
    ("Anthropic", "direct", "ANTHROPIC, PBC", (54558, 66450, 70642, 70749, 72378)),
    ("Google", "direct", "GOOGLE CLIENT SERVICES", (168140, 175069)),
    ("Google", "direct", "GOOGLE CLIENT SERVICES FKA GOOGLE CLOUD", (63122,)),
    ("Google", "direct", "GOOGLE CLIENT SERVICES L.L.C.", (201627,)),
    ("Google", "direct", "GOOGLE CLIENT SERVICES LLC",
     (52683, 52687, 57175, 63549, 64974, 186593, 192145, 198265, 198587, 201868, 203320, 211745)),
    ("Google", "direct", "GOOGLE CLIENT SERVICES, LLC", (54828, 70262, 190852, 195168)),
    ("Google", "direct", "GOOGLE PUBLIC SECTOR (FKA GOOGLE CLOUD)", (205111,)),
    ("Google", "direct", "GOOGLE, INC.", (68381,)),
    ("Meta", "direct", "META PLATFORMS INC (FKA FACEBOOK)", (201059,)),
    ("Meta", "direct", "META PLATFORMS INC (FKA FACEBOOK, INC.)", (209818,)),
    ("Meta", "direct", "META PLATFORMS INC (FORMERLY FACEBOOK INC & VARIOUS SUBSIDIARIES)", (195365,)),
    ("Meta", "direct", "META PLATFORMS INC (FORMERLY FACEBOOK INC AND VARIOUS SUBSIDIARIES", (184332,)),
    ("Meta", "direct", "META PLATFORMS INC (FORMERLY FACEBOOK INC AND VARIOUS SUBSIDIARIES)", (198599,)),
    ("Meta", "direct", "META PLATFORMS INC.", (72305, 203784, 212217)),
    ("Meta", "direct", "META PLATFORMS, INC.",
     (50383, 53484, 65908, 67744, 68758, 69942, 76136, 163139, 173217, 184147, 191142,
      199303, 200230, 203306, 203661)),
    ("Meta", "direct", "META PLATFORMS, INC. (FORMERLY FACEBOOK, INC. AND VARIOUS SUBSIDIARIES)", (210221,)),
    ("Meta", "direct", "META PLATFORMS, INC. AND VARIOUS SUBSIDIARIES", (56220, 191116)),
    ("Microsoft", "direct", "MICROSOFT", (64660, 74598, 184316, 190567)),
    ("Microsoft", "direct", "MICROSOFT CORP.", (67240,)),
    ("Microsoft", "direct", "MICROSOFT CORPORATION",
     (57782, 64261, 65564, 66050, 73263, 127063, 132779, 151829, 160081, 166431,
      169747, 181251, 194148, 194410, 195371, 198974, 203663, 207581, 208344, 213022)),
    ("OpenAI", "direct", "OPEN AI", (67472,)),
    ("OpenAI", "direct", "OPENAI", (63285,)),
    ("OpenAI", "direct", "OPENAI OPCO, LLC", (57805, 57807, 58080, 59054)),
    ("Scale AI", "direct", "SCALE", (ID_ONLY,)),
    ("Scale AI", "direct", "SCALE AI", (74742,)),
    ("Scale AI", "direct", "SCALE AI, INC.", (57332, 68403, 68436, 210441)),
    ("Anthropic", "indirect", "AQUIA GROUP ON BEHALF OF ANTHROPIC, PBC", (54583,)),
    ("Google", "indirect", "CORNERSTONE GOVERNMENT AFFAIRS OBO GOOGLE CLIENT SERVICES LLC", (59919,)),
    ("", "unrelated", "O.N.E. AMAZON", (69193,)),
    ("", "unrelated", "EVERSHEDS SUTHERLAND ON BEHALF OF AMAZONAS HOLDINGS LLC", (74726,)),
)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def same_set(actual, expected, label):
    missing, extra = set(expected) - set(actual), set(actual) - set(expected)
    if missing or extra:
        raise ValueError(f"{label}, missing {sorted(missing)}, extra {sorted(extra)}")


def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    check(dt.utcoffset() is not None, f"Missing time zone {value}")
    return dt


def query(url, *, previous_first=False):
    """Normalize parameter order and the API's omitted page=1 in previous links."""
    endpoint = urlsplit(url)
    check(url.startswith(API + "filings/?") and not endpoint.fragment, f"Search endpoint {url}")
    pairs = parse_qsl(endpoint.query, keep_blank_values=True, strict_parsing=True)
    args = dict(pairs)
    check(len(args) == len(pairs), f"Repeated parameter {url}")
    if previous_first:
        args.setdefault("page", "1")
    field = "client_id" if "client_id" in args else "client_name"
    check(set(args) == {field, "filing_year", "page_size", "page"}
          and args["page_size"] == str(PAGE_SIZE), f"Search filters {url}")
    value = args[field]
    year, page = int(args["filing_year"]), int(args["page"])
    check(str(page) == args["page"] and page > 0 and year in YEARS
          and str(year) == args["filing_year"], f"Page or year {url}")
    if field == "client_id":
        check(value.isascii() and value.isdecimal() and int(value) > 0 and str(int(value)) == value,
              f"Search ID {url}")
    else:
        check(value in NAME_COUNTS, f"Search value {url}")
    return (field, value, year), page


def responses(root):
    """Validate recorded sources, page inventory, totals and both pagination links."""
    groups = defaultdict(dict)
    files = set()
    with (root / "record/sources.tsv").open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream, delimiter="\t", strict=True)
        check(rows.fieldnames == SOURCE_FIELDS, "Unexpected sources.tsv columns")
        for source in rows:
            path, kind = source["file"], source["kind"]
            if kind not in {"clients", "by_id"}:
                continue
            check(None not in source and None not in source.values(), f"Malformed source {path}")
            check(path not in files and Path(path).parent == Path("pages") / kind
                  and Path(path).suffix == ".json", f"Source file {path}")
            files.add(path)
            check(source["host"] == "lda.gov" and source["http"] == "200"
                  and timestamp(source["retrieved_utc"]).utcoffset() == timedelta(0),
                  f"Source host, HTTP status or retrieval time {path}")
            data = (root / path).read_bytes()
            check(str(len(data)) == source["bytes"] and hashlib.sha256(data).hexdigest() == source["sha256"],
                  f"Source bytes {path}")
            key, page = query(source["url"])
            field, value, year = key
            initial = field == "client_name" or value == str(ID_ONLY)
            check(initial == (kind == "clients"), f"Search in wrong collection {path}")
            if initial:
                prefixes = ("client_", "client_name_") if field == "client_name" else ("client_id_",)
                suffix = f"{value.replace(' ', '_')}__{year}__p{page}.json"
                check(Path(path).name in {prefix + suffix for prefix in prefixes},
                      f"Initial file and search disagree {path}")
            check(page not in groups[key], f"Repeated page {path}")
            body = json.loads(data)
            check(isinstance(body, dict) and set(body) == {"count", "next", "previous", "results"},
                  f"Incomplete response {path}")
            groups[key][page] = source, body
    found = {p.relative_to(root).as_posix() for kind in ("clients", "by_id")
             for p in (root / "pages" / kind).glob("*.json")}
    same_set(found, files, "Page inventory")
    searches = []
    for key, pages in sorted(groups.items()):
        field, value, year = key
        check(1 in pages, f"Missing first page {key}")
        count = pages[1][1]["count"]
        check(type(count) is int and count >= 0, f"Invalid count {key}")
        if field == "client_name" or value == str(ID_ONLY):
            expected = NAME_COUNTS[value] if field == "client_name" else (4, 3)
            check(count == expected[YEARS.index(year)], f"Initial count changed {key}")
        last = max(1, (count + PAGE_SIZE - 1) // PAGE_SIZE)
        check(len(pages) == last and max(pages) == last, f"Page gap {key}")
        for page, (source, body) in sorted(pages.items()):
            path = source["file"]
            size = min(PAGE_SIZE, count - PAGE_SIZE * (page - 1))
            check(type(body["count"]) is int and body["count"] == count
                  and isinstance(body["results"], list) and len(body["results"]) == size,
                  f"Incomplete page or changed count {path}")
            for label, target in (("previous", page - 1), ("next", page + 1)):
                link = body[label]
                actual = query(link, previous_first=target == 1) if link is not None else None
                expected = (key, target) if 1 <= target <= last else None
                check(actual == expected, f"Wrong {label} link {path}")
            searches.append(dict(**source, field=field, value=value, filing_year=year,
                                 page=page, pages=last, page_size=PAGE_SIZE, page_results=size,
                                 total_results=count, previous=body["previous"], next=body["next"]))
    return groups, searches


def filing_fields(record):
    """Check the API labels against the codes and reporting period."""
    uid = record["filing_uuid"]
    check(str(UUID(uid)) == uid and record["url"] == f"{API}filings/{uid}/"
          and record["filing_document_url"] == f"https://lda.gov/filings/public/filing/{uid}/print/",
          f"Filing UUID or URLs {uid}")
    period, code = record["filing_period"], record["filing_type"]
    check(period in PERIODS, f"Reporting period {uid}")
    quarter, label = PERIODS[period]
    check(record["filing_period_display"] == label, f"Quarter label {uid}")
    types = {f"Q{quarter}": "Report", f"{quarter}A": "Amendment",
             f"{quarter}T": "Termination", f"{quarter}@": "Termination Amendment"}
    if code in {"RR", "RA"}:
        form = "LD-1"
        display = "Registration" if code == "RR" else "Registration - Amendment"
    else:
        form = "LD-2"
        base = code.removesuffix("Y")
        check(base in types, f"Quarter and filing code disagree {uid}")
        display = label.split(" (")[0] + " - " + types[base]
        if code.endswith("Y"):
            display += " (No Activity)"
    check(record["filing_type_display"] == display, f"Filing type label {uid}")
    stamp = record["dt_posted"]
    timestamp(stamp)
    activities = record["lobbying_activities"]
    check(isinstance(activities, list), f"Activity array {uid}")
    return dict(filing_year=record["filing_year"], quarter=quarter, filing_period=period,
                form=form, filing_type=code, filing_type_display=display, dt_posted=stamp,
                termination_date=record["termination_date"], no_activity_designation=int(code.endswith("Y")),
                api_activities=len(activities),
                api_nonblank_descriptions=sum(bool((a["description"] or "").strip()) for a in activities),
                in_period=int((record["filing_year"], quarter) <= LAST_QUARTER))


def identity(record, roster):
    client, registrant = record["client"], record["registrant"]
    cid, local, rid = client["id"], client["client_id"], registrant["id"]
    check(all(type(i) is int and i > 0 for i in (cid, local, rid)) and cid in roster,
          f"Unrecognized ID {cid}, {local}, {rid}")
    company, category, label = roster[cid]
    check(client["name"] == label and registrant["name"].strip(), f"Client or registrant label {cid}")
    check(client["url"] == f"{API}clients/{cid}/" and registrant["url"] == f"{API}registrants/{rid}/",
          f"Client or registrant URL {cid}")
    return dict(company=company, category=category, client_id=cid, local_client_id=local,
                search_basis="id_only" if cid == ID_ONLY else "name_and_id",
                client_as_listed=label, registrant_id=rid, registrant_as_listed=registrant["name"])


def reconcile(groups):
    """Use the full response objects, including all nested fields, for equality."""
    roster = {}
    for company, category, label, ids in CLIENTS:
        for cid in ids:
            check(cid not in roster, f"Repeated client ID in selection {cid}")
            roster[cid] = company, category, label
    expected = {("client_name", name, year) for name in NAME_COUNTS for year in YEARS}
    expected.update(("client_id", str(cid), year) for cid in roster for year in YEARS)
    same_set(groups, expected, "Annual searches")
    records, identities, local_pairs, registrants = {}, {}, {}, {}
    copies = defaultdict(dict)
    for (field, value, year), pages in sorted(groups.items()):
        key = field, value, year
        for source, body in (pages[n] for n in sorted(pages)):
            for index, record in enumerate(body["results"]):
                uid = record["filing_uuid"]
                check(type(record["filing_year"]) is int and record["filing_year"] == year,
                      f"Wrong year {uid}")
                directory = identity(record, roster)
                cid = directory["client_id"]
                pair = directory["registrant_id"], directory["local_client_id"]
                name = directory["registrant_as_listed"]
                check(identities.setdefault(cid, directory) == directory
                      and local_pairs.setdefault(pair, cid) == cid
                      and registrants.setdefault(pair[0], name) == name, f"Inconsistent ID or label {cid}")
                if field == "client_id":
                    check(str(cid) == value, f"Wrong client ID in {source['file']} for {uid}")
                else:
                    check(value.casefold() in directory["client_as_listed"].casefold(),
                          f"Wrong client name in {source['file']} for {uid}")
                data = json.dumps(record, ensure_ascii=False, sort_keys=True, allow_nan=False,
                                  separators=(",", ":")).encode("utf-8")
                if uid in records:
                    check(records[uid][0] == data, f"Different fields for {uid} at {source['file']}[{index}]")
                else:
                    records[uid] = data, dict(**directory, **filing_fields(record))
                check(key not in copies[uid], f"Repeated UUID within {key} for {uid}")
                copies[uid][key] = source["file"], index
    same_set(identities, roster, "Returned client IDs")
    # Require every filing to appear under every applicable alias and its ID.
    # This tests both directions and prevents one search hiding another's gap.
    versions = []
    differences = []
    for uid, (data, row) in sorted(records.items()):
        cid, year = row["client_id"], row["filing_year"]
        key = "client_id", str(cid), year
        names = sorted(("client_name", name, year) for name in NAME_COUNTS
                       if name.casefold() in row["client_as_listed"].casefold())
        check(bool(names) == (cid != ID_ONLY), f"Name coverage {cid}")
        missing = {key, *names} - set(copies[uid])
        if missing:
            differences.append(f"{uid} missing from {sorted(missing)}")
            continue
        id_page, id_index = copies[uid][key]
        versions.append(dict(filing_uuid=uid, **row,
                             name_queries="|".join(k[1] for k in names),
                             name_pages="|".join(copies[uid][k][0] for k in names),
                             name_indices_zero_based="|".join(str(copies[uid][k][1]) for k in names),
                             id_page=id_page, id_index_zero_based=id_index,
                             canonical_sha256=hashlib.sha256(data).hexdigest(),
                             filing_api=f"{API}filings/{uid}/",
                             filing_document_url=f"https://lda.gov/filings/public/filing/{uid}/print/"))
    if differences:
        raise ValueError("Filing search differences\n" + "\n".join(differences))
    return versions, identities


def assign_versions(versions):
    """Order all LD-2 submissions, including replacement reports and terminations."""
    groups = defaultdict(list)
    for row in versions:
        if row["form"] == "LD-1":
            row.update(status="registration", version="", versions="", current_uuid="", count_direct=0)
            continue
        group = row["registrant_id"], row["local_client_id"], row["filing_year"], row["quarter"]
        groups[group].append(row)
    for group, rows in groups.items():
        rows.sort(key=lambda r: timestamp(r["dt_posted"]))
        check(len({timestamp(r["dt_posted"]) for r in rows}) == len(rows), f"Tied posting times {group}")
        for number, row in enumerate(rows, 1):
            latest = rows[-1]
            status = "current" if row is latest else "superseded"
            if not row["in_period"]:
                status = "outside_period"
            row.update(status=status, version=number, versions=len(rows),
                       current_uuid=latest["filing_uuid"] if row["in_period"] else "",
                       count_direct=int(status == "current" and row["category"] == "direct"))


def client_periods(groups, identities, versions):
    """One cell for every directory ID and quarter, including empty returns."""
    cells = defaultdict(list)
    for row in versions:
        cells[row["client_id"], row["filing_year"], row["quarter"]].append(row)
    for cid, directory in sorted(identities.items()):
        for year in YEARS:
            pages = groups["client_id", str(cid), year]
            paths = "|".join(pages[n][0]["file"] for n in sorted(pages))
            for q in range(1, 5):
                rows = sorted(cells[cid, year, q], key=lambda r: timestamp(r["dt_posted"]))
                current = [r["filing_uuid"] for r in rows if r["status"] == "current"]
                check(len(current) <= 1, f"Multiple current reports {cid}, {year}, Q{q}")
                yield dict(**directory, filing_year=year, quarter=q,
                           in_period=int((year, q) <= LAST_QUARTER), id_pages=paths,
                           filings=len(rows), registrations=sum(r["form"] == "LD-1" for r in rows),
                           ld2_versions=sum(r["form"] == "LD-2" for r in rows),
                           current_uuid="".join(current), count_direct=sum(r["count_direct"] for r in rows),
                           filing_uuids="|".join(r["filing_uuid"] for r in rows))


def tsv(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def reproduce(root: Path) -> dict[str, bytes]:
    """Validate a complete archive and return three tables. Never write to it."""
    groups, searches = responses(Path(root))
    versions, identities = reconcile(groups)
    assign_versions(versions)
    clients = list(client_periods(groups, identities, versions))
    check(sum(r["filings"] for r in clients) == len(versions), "Quarter totals")
    return {"tables/queries.tsv": tsv(searches), "tables/versions.tsv": tsv(versions),
            "tables/client_ids.tsv": tsv(clients)}
