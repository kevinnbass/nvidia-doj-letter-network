"""Recount matched reports, check the essay evidence and build the drawing table."""
import csv
import hashlib
import io
import json
import re
from datetime import datetime
from pathlib import Path
from uuid import UUID

HERE = Path(__file__).resolve().parent
BILLS = {
    "chip": "Chip Security",
    "overwatch": "AI OVERWATCH",
    "match": "MATCH",
    "remote": "Remote Access Security",
}
CLIENTS = {"anthropic": "Anthropic", "groups": "7 selected groups"}
QUALIFICATION = "Reports can name several bills. A mention alone gives no position."
QUOTE = ("I urge Congress to pass the bipartisan MATCH, AI OVERWATCH, and Chip Security acts "
         "as part of the National Defense Authorization Act")
END = ", which would strengthen chip and semiconductor equipment controls."
FORBIDDEN = re.compile(
    r"\b(?:lobbied (?:for|against)|backed|support(?:s|ing|ed)?|oppos(?:e[ds]?|ing)|"
    r"rank(?:ed|s|ing)?|donat(?:ed|ion[s]?)|spending|paid|votes?|voted)\b|\$", re.I)
FONT_SHA = {
    "inter.woff2": "98b7ea567461651c00ba2b7f69a4e5d81f1dc64256b26e87cd2d8900eded670e",
    "newsreader.woff2": "6e99f8355a8f455c267fef573ffa999f7179ec95f37a7ec0e0d640a025aa0078",
}


def require(condition, issue):
    if not condition:
        raise ValueError(issue)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def table(rows, columns):
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def identifiers(values, label):
    require(type(values) is list, "Expected a list of report IDs for " + label)
    for item in values:
        require(type(item) is str and str(UUID(item)) == item.lower(), "Report UUID " + label)
    ids = {item.lower() for item in values}
    require(len(ids) == len(values), "Duplicate report " + label)
    return ids


def recount(data):
    for key in ("headline", "source", "period", "qualification"):
        require(type(data[key]) is str and data[key].strip(), "Missing " + key)
        require(not FORBIDDEN.search(data[key]), "Outside filing scope in " + key)
    require(data["qualification"] == QUALIFICATION, "Qualification changed")
    require(set(data["rows"]) == set(BILLS), "Bill list changed")
    require(set(data["report_ids"]) == set(BILLS) | {"total"}, "Missing report lists")
    seen = {key: set() for key in CLIENTS}
    cells = {}
    for bill in [*BILLS, "total"]:
        counts = data["total"] if bill == "total" else data["rows"][bill]
        reports = data["report_ids"][bill]
        require(set(counts) == set(reports) == set(CLIENTS), "Missing client column")
        for side in CLIENTS:
            key = f"{bill}.{side}"
            ids = identifiers(reports[side], key)
            n = counts[side]
            require(type(n) is int and n == len(ids), "Wrong count " + key)
            if bill == "total":
                require(ids == seen[side], "Wrong report union " + side)
            else:
                seen[side].update(ids)
            cells[key] = ids
    require(seen["anthropic"].isdisjoint(seen["groups"]), "Report in both client columns")
    cells["total.all"] = set.union(*seen.values())
    require(cells["total.all"], "No matching reports")
    return cells


def check_essay(essay, crop):
    require(essay["author"] == "Dario Amodei", "Author changed")
    require(essay["title"] == "We Must Pace the Frontier, Part 2", "Title changed")
    require(essay["date"] == "November 2026", "Essay date changed")
    require(essay["page"] == 4, "Essay page changed")
    require(essay["excerpt"] == QUOTE and essay["sentence"] == QUOTE + END,
            "Quotation changed")
    require(" ".join(essay["lines"]).endswith(QUOTE + END), "Crop transcript changed")
    require(essay["html_sha256"] == "e287f9492b6815a088513da5e9543d299f4e59321d626fe38c2c9117cd569222"
            and essay["pdf_sha256"] == "63163bc3fe8c28e7749a647647437a08a641e49422b19f8261cd66bd5c1d53a3",
            "Essay copy changed")
    require(essay["read_utc"] == "2026-12-05T18:00:00Z", "Essay access date changed")
    require(essay["crop_sha256"] == digest(crop), "Crop changed")
    require(essay["crop_px"] == [248, 3622, 4152, 354] and essay["dpi"] == 576,
            "Crop geometry changed")
    require(essay["marks"] == [[3906, 4130, 107], [22, 4118, 215], [22, 3744, 323]],
            "Marked lines changed")


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def source_counts(root, data, essay, cells):
    """Trace each current filing to its government response and recompute all marks."""
    folder = root / "tables"
    sources = root / "record"
    labels = json.loads((sources / "labels.json").read_text(encoding="utf-8"))
    require(all(data[k] == labels[k] for k in ("period", "headline", "source", "qualification")),
            "Figure wording differs from labels")
    essay_row, = [r for r in read(sources / "third_party_pages.tsv")
                  if r["url"] == essay["address"]]
    for field, key in (("author", "author"), ("title", "title"), ("published", "date"),
                       ("retrieved_utc", "read_utc"), ("sentence", "sentence"),
                       ("print_page", "page"), ("sha256", "html_sha256"),
                       ("print_sha256", "pdf_sha256")):
        require(essay_row[field] == str(essay[key]), "Essay record differs " + field)
    clients = {r["client_id"]: r for r in read(sources / "client_fields.tsv")}
    proposals = read(folder / "bill_numbers.tsv")
    numbers = {(r["chamber"], r["number"]): r["key"] for r in proposals}
    require(len(proposals) == len(numbers) == 2*len(BILLS), "Bill number set")
    for row in proposals:
        require(BILLS[row["key"]] + " Act" == row["proposal"], "Proposal name")
    for name, number in essay["house_links"].items():
        require(BILLS[numbers["HR", number]] == name, "Essay bill number")
    reports = read(folder / "reports.tsv")
    matching = read(folder / "matching_reports.tsv")
    require(matching == [r for r in reports if r["matched"] == "1"], "Matching reports differ")
    by_id = {r["filing_uuid"]: r for r in reports}
    require(len(by_id) == len(reports), "Repeated current report")
    names = {r["client"] for r in reports}
    require(len(names) == 8 and "Anthropic" in names and "" not in names, "Client selection")
    require({r["quarter"] for r in reports} == {f"{year} Q{quarter}"
            for year in (2025, 2026) for quarter in range(1, 5) if (year, quarter) <= (2026, 3)},
            "Reporting period")
    periods = ("first_quarter", "second_quarter", "third_quarter", "fourth_quarter")
    pages = {}
    for row in reports:
        source = row["source_page"]
        if source not in pages:
            payload = (root/source).read_bytes()
            pages[source] = digest(payload), json.loads(payload)["results"]
        sha, page = pages[source]
        require(row["response_sha256"] == sha, "Government response changed")
        require(row["retrieved_utc"].startswith("2026-12-20T"), "Filing access date")
        filing = page[int(row["result_index"])]
        client = clients[row["client_id"]]
        uid = row["filing_uuid"]
        require(row["status"] == "current" and uid == row["current_uuid"] == filing["filing_uuid"],
                "Report identity")
        require(row["client"] == client["selection"]
                and str(filing["client"]["id"]) == row["client_id"]
                and filing["client"]["name"] == row["client_field"] == client["client_as_listed"]
                and str(filing["registrant"]["id"]) == row["registrant_id"] == client["registrant_id"],
                "Named client or reporting firm")
        quarter = periods.index(filing["filing_period"]) + 1
        require(row["quarter"] == f'{filing["filing_year"]} Q{quarter}', "Report quarter")
        require(row["form"] == filing["filing_type"] and row["posted"] == filing["dt_posted"],
                "Report version")
    # Read every current description, including the ones with no entry in the references table.
    text = {}
    hits = set()
    matches = {uid: set() for uid in by_id}
    for uid, row in by_id.items():
        filing = pages[row["source_page"]][1][int(row["result_index"])]
        for index, item in enumerate(filing["lobbying_activities"]):
            comment = item["description"] or ""
            text[uid, index] = (comment, item["general_issue_code"])
            for (body, number), bill in numbers.items():
                prefix = r"H\.?\s*R\.?" if body == "HR" else r"S\.?"
                pattern = rf"(?<![a-z]){prefix}\s*{number}(?![0-9])"
                for match in re.finditer(pattern, comment, re.I):
                    hits.add((uid, index, match.start(), match[0], bill, body, number))
                    matches[uid].add(bill)
        require(matches[uid] == set(row["bills"].split()) and
                bool(matches[uid]) == bool(int(row["matched"])), "Report classification " + uid)
    activity = {}
    for row in read(folder / "activity_text.tsv"):
        if row["status"] == "current":
            key = row["filing_uuid"], int(row["activity_index"])
            require(text[key] == (row["description"], row["issue"]), "Activity text differs")
            activity[key] = set(row["number_match"].split())
    claimed = [(r["filing_uuid"], int(r["activity_index"]), int(r["start"]), r["printed"],
                r["bill"], r["chamber"], r["number"]) for r in read(folder / "references.tsv")
               if r["status"] == "current"]
    require(len(claimed) == len(hits) and set(claimed) == hits, "Filed references differ")
    require(all(bill in activity[uid, index] for uid, index, _, _, bill, _, _ in hits),
            "Activity reference missing")
    totals = {r["group"]: r for r in read(folder / "totals.tsv")}
    for side, group in (("anthropic", "Anthropic"), ("groups", "Seven selected groups"),
                        ("all", "Selection")):
        selected = {uid for uid, r in by_id.items()
                    if side == "all" or (r["client"] == "Anthropic") == (side == "anthropic")}
        require(len(selected) == int(totals[group]["screened"]), "Screened denominator " + group)
        for bill in (*BILLS, "total"):
            col = "matches" if bill == "total" else bill
            found = {uid for uid in selected if (matches[uid] if bill == "total" else bill in matches[uid])}
            require(len(found) == int(totals[group][col]), "Total differs " + group + " " + col)
            if side != "all" or bill == "total":
                require(found == cells[bill+"."+side], "Report IDs differ " + bill + " " + side)
    return sorted(by_id), sorted(names), numbers


def record(data, essay, crop, root=HERE.parent):
    cells = recount(data)
    check_essay(essay, crop)
    screened, clients, numbers = source_counts(root, data, essay, cells)
    rows = []

    def add(key, kind, value, source, evidence):
        rows.append([key, kind, str(value), source, evidence])

    access = datetime.fromisoformat(essay["read_utc"]).strftime("%b. %-d, %Y")
    src = essay["address"]
    line = f'{essay["title"]}  ·  p. {essay["page"]}  ·  Saved {access}'
    add("kicker", "scope", "Federal lobbying", "tables/illustration.json", data["source"])
    for key in ("period", "headline", "qualification", "source"):
        add(key, "label", data[key], "tables/illustration.json", key)
    add("measure", "label", "Bill named", "tables/bill_numbers.tsv", "proposal")
    for side, name in CLIENTS.items():
        scope = [n for n in clients if (n == "Anthropic") == (side == "anthropic")]
        add(side, "client", name, "tables/reports.tsv", " | ".join(scope))
    for bill, name in BILLS.items():
        add(bill, "bill", name, "tables/bill_numbers.tsv",
            " ".join(ch + n for (ch,n), designation in numbers.items() if designation == bill))
    add("total", "label", "Distinct reports", "tables/totals.tsv", "matches")
    for key, ids in cells.items():
        source = "tables/matching_reports.tsv" if key == "total.all" else "tables/illustration.json"
        trace = " ".join(sorted(ids)) or "Empty list in report_ids." + key
        add(key, "reports", len(ids), source, trace)
    add("screened", "reports", len(screened), "tables/reports.tsv", " ".join(screened))
    n = len(cells["total.all"])
    add("fraction", "ratio", f"{n} of {len(screened)}", "total.all screened",
        "Current reports that cite a bill number among reports for the selected clients")
    add("unit", "label",
        f"reports for these {len(clients)} clients cited a bill number for at least one of four proposals.",
        "tables/reports.tsv", " | ".join(clients))
    add("author", "attribution", essay["author"], src, "Page 1")
    add("month", "date", essay["date"], src, "Page 1")
    add("quote", "quotation", '"' + essay["excerpt"] + '"', src, essay["sentence"])
    add("crop", "marked original", " ".join(essay["lines"]), src, essay["render"])
    add("citation", "source", line, src, essay["read_utc"])
    return table(rows, ("id", "kind", "text", "source", "evidence"))


def load(root=HERE.parent, folder=HERE):
    for name, sha in FONT_SHA.items():
        require(digest((folder / "fonts" / name).read_bytes()) == sha, "Font changed " + name)
    data = json.loads((root / "tables/illustration.json").read_text(encoding="utf-8"))
    essay = json.loads((folder / "essay.json").read_text(encoding="utf-8"))
    crop = (folder / "essay.png").read_bytes()
    return data, essay, crop


if __name__ == "__main__":
    import sys
    require(len(sys.argv) == 1, "No arguments expected")
    blob = record(*load())
    print("Record SHA-256", digest(blob))
