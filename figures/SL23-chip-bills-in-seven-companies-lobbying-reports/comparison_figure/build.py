"""Render the federal lobbying comparison from the table and the marked essay excerpt."""
import argparse
import csv
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
TABLE = HERE.parent / "tables" / "comparison.tsv"
LABOR = TABLE.with_name("labor_context.tsv")
REPORTS = TABLE.with_name("reports.tsv")
WIDTH, HEIGHT = 3000, 3600
LEFT, RIGHT = 135, WIDTH - 135
CHECK_WIDTHS = (1200, 560, 430, 390)
# All colors and font settings, in pixels at full size.
INK, BODY, MUTED, PAPER = "#141413", "#4a4843", "#77736a", "#faf9f5"
ACCENT, EMPHASIS, RULE, MAT = "#c96442", "#9a3e20", "#e1dcd0", "#eeebe2"
FACES = {
    "title": ("newsreader", 650, 38, 116),
    "ratio": ("newsreader", 670, 38, 310),
    "kicker": ("inter", 600, 14, 71),
    "deck": ("inter", 600, 14, 97),
    "head": ("inter", 600, 14, 88),
    "client": ("inter", 600, 14, 97),
    "total": ("inter", 400, 14, 95),
    "count": ("inter", 600, 14, 100),
    "top": ("inter", 700, 14, 108),
    "note": ("inter", 400, 14, 85),
    "labor": ("inter", 400, 14, 97),
    "labor_result": ("inter", 600, 14, 97),
    "byline": ("inter", 700, 14, 93),
    "quote": ("inter", 400, 14, 98),
    "credit": ("inter", 400, 14, 78),
    "caution": ("inter", 600, 14, 92),
    "source": ("inter", 400, 14, 73),
}
TRACK = 516
COLUMNS = {"any": (1280, 2000), "all": (2145, RIGHT)}
ROW_HEIGHT = 148


def require(test, why):
    if not test:
        raise ValueError(why)


def digest(blob):
    return sha256(blob).hexdigest()


def tsv(header, data):
    file = StringIO()
    writer = csv.writer(file, delimiter="\t", lineterminator="\n")
    writer.writerow(header)
    writer.writerows(data)
    return file.getvalue().encode()


def encode(image):
    file = BytesIO()
    image.save(file, format="PNG", compress_level=6)
    return file.getvalue()


def load_essay(scope):
    for name, expected in scope["expected_assets"].items():
        require(digest((HERE / name).read_bytes()) == expected, f"Asset changed: {name}")
    essay = json.loads((HERE / "essay.json").read_text())
    require(set(scope["proposals"].values()) == set(essay["house_links"]), "Essay proposal names")
    require(essay["sentence"].startswith(essay["excerpt"]), "Quotation changed")
    require(essay["sentence"] in " ".join(essay["lines"]), "Crop text")
    require(all(name in essay["excerpt"] for name in essay["house_links"]), "Incomplete excerpt")
    require(essay["crop_sha256"] == scope["expected_assets"]["essay.png"], "Original crop")
    with Image.open(HERE / "essay_marked.png") as source:
        crop = source.convert("RGB")
    require(list(crop.size) == essay["crop_px"][2:], "Source crop dimensions")
    return essay, crop


def counts(table, scope):
    """One full-period row per client. A single report can enter both columns once."""
    labels = scope["proposals"]
    require(all(scope[mode] == mode + str(len(labels)) for mode in COLUMNS), "Proposal set")
    reader = csv.DictReader(StringIO(table.decode("utf-8-sig")), delimiter="\t")
    columns = ("reports", scope["any"], scope["all"], *labels)
    header = reader.fieldnames or []
    require(len(header) == len(set(header)), "Duplicate headings")
    require(set(("company", "period", *columns)) <= set(header), "Missing comparison field")
    by_client = {}
    for row in reader:
        if row["period"] != "all":
            continue
        client = row["company"]
        require(client not in by_client, f"Repeated client: {client}")
        require(all(row[k] and row[k].isdecimal() for k in columns), f"Invalid count: {client}")
        n = {k: int(row[k]) for k in columns}
        total, any_n, all_n = (n[k] for k in columns[:3])
        require(all(all_n <= n[k] <= any_n <= total for k in labels), f"Bounds: {client}")
        # An all-proposal report contributes every proposal. The rest contribute
        # at least one and strictly fewer than all proposals.
        rest = sum(n[k] - all_n for k in labels)
        require(any_n - all_n <= rest <= (len(labels)-1) * (any_n - all_n), f"Overlap: {client}")
        by_client[client] = dict(reports=total, any=any_n, all=all_n, **{k:n[k] for k in labels})
    require(list(by_client) == scope["clients"], "Client list or order changed")
    leaders = {}
    for key in COLUMNS:
        maximum = max(n[key] for n in by_client.values())
        top = [client for client, n in by_client.items() if n[key] == maximum]
        require(maximum > 0 and len(top) == 1, f"Review the headline for a tie or empty column: {key}")
        leaders[key] = top[0]
    return by_client, leaders


def check_reports(forms, rows, scope, essay):
    """Count each registration and quarter once, using numbers from either chamber."""
    numbers = scope["numbers"]
    require(set(numbers)==set(scope["proposals"]), "Proposal number map")
    for key, (house, senate) in numbers.items():
        require(house=="HR"+essay["house_links"][scope["proposals"][key]] and
                senate.startswith("S") and senate[1:].isdigit(), "Bill number for "+key)
    require(len({n for pair in numbers.values() for n in pair})==sum(map(len,numbers.values())),
            "Shared bill number")
    coverage = set()
    versions = set()
    totals = {name:dict.fromkeys(counts_,0) for name,counts_ in rows.items()}
    for i, form in forms.items():
        name = form["company"]
        require(name in rows and form["included"]=="1" and form["status"]=="current" and
                form["current_uuid"]==i and form["workforce"] in {"0","1"}, "Incomplete report scope")
        key = (form["registrant_id"],form["local_client_id"],form["period"])
        require(all(key) and key not in versions, "Repeated or missing registration and quarter")
        versions.add(key)
        year, quarter = form["period"].split()
        require(year.isdecimal() and quarter in {"Q1","Q2","Q3","Q4"}, "Quarter label")
        month = int(quarter[-1])*3
        start,end = f"{year}-{month-2:02d}", f"{year}-{month:02d}"
        require(scope["period"]["from"]<=start<=end<=scope["period"]["through"], "Report outside period")
        coverage.update((start,end))
        address = urlsplit(form["print_url"])
        require(address.hostname=="lda.gov" and address.path==f"/filings/public/filing/{i}/print/",
                "LDA print link")
        tags = set(form["numbers"].split())
        flags = {k:bool(tags.intersection(pair)) for k,pair in numbers.items()}
        masks = {"any":any(flags.values()), "all":all(flags.values())}
        require(all(form[k]==str(int(v)) for k,v in flags.items()) and
                all(form[scope[k]]==str(int(v)) for k,v in masks.items()), "Report bill-number flags")
        totals[name]["reports"] += 1
        for field, present in (flags | masks).items():
            totals[name][field] += int(present)
    require(set(scope["period"].values())<=coverage, "Report endpoints")
    require(totals==rows, "Counts do not agree with report numbers")


def labor_rows(labor, reports, rows, essay, scope):
    """Link the printed labor descriptions to the included reports by filing ID."""
    def read(blob, fields):
        reader = csv.DictReader(StringIO(blob.decode("utf-8-sig")), delimiter="\t")
        keys = reader.fieldnames or []
        require(len(keys)==len(set(keys)) and set(fields.split())<=set(keys), "Workforce columns")
        result = {}
        for entry in reader:
            ident = entry["filing_uuid"]
            require(ident and ident not in result, "Missing or repeated filing")
            result[ident] = entry
        return result

    notes = read(labor, "filing_uuid issue filed number_as_printed timing")
    fields = "filing_uuid company posted print_url current_uuid included status period " \
             "registrant_id local_client_id numbers workforce"
    forms = read(reports, " ".join((fields,scope["any"],scope["all"],*scope["proposals"])))
    check_reports(forms,rows,scope,essay)
    require(notes.keys()<=forms.keys() and len(notes)==2, "Review the two-report wording")
    clients = {forms[i]["company"] for i in notes}
    require(len(clients)==1 and clients<=rows.keys(), "Review the workforce client")
    client, = clients
    bill = essay["house_links"]["MATCH"]
    for i, note in notes.items():
        form = forms[i]
        require(form["posted"]==note["timing"], "Filing date disagreement")
        token = note["number_as_printed"]
        require(note["issue"]=="LBR" and token.replace(" ","")=="H.R."+bill
                and "HR"+bill in form["numbers"].split()
                and token+", MATCH Act, Entirety" in note["filed"]
                and "Workforce Innovation and Opportunity Act (WIOA)" in note["filed"],
                "Review the printed workforce issue")
    before = rows[client]["any"]
    after = before - len(notes)
    require(after==rows[client]["all"]==rows[client]["chip"]==rows[client]["overwatch"]==0
            and rows[client]["match"]==before, "Review the proposed exclusion")
    require({i for i,r in forms.items() if r["workforce"]=="1"}==notes.keys(), "Workforce flags")
    return dict(client=client, bill=bill, before=before, after=after, ids=sorted(notes))


def copy_lines(scope, essay, rows, leaders, labor):
    dates = [datetime.strptime(scope["period"][k], "%Y-%m") for k in ("from", "through")]
    require(dates[0] <= dates[1] < datetime.strptime(essay["date"], "%B %Y"), "Report period")
    labels = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight"]
    all_label = "all " + labels[len(scope["proposals"])]
    any_name, all_name = leaders["any"], leaders["all"]
    fraction = f'{rows[all_name]["all"]} of {sum(n["all"] for n in rows.values())}'
    excerpt = essay["excerpt"]
    # Preserve the words of the request, including its proposed legislative vehicle.
    first = excerpt.index("AI OVERWATCH")
    second = excerpt.index("of the National")
    quote = [excerpt[:first].strip(), excerpt[first:second].strip(), excerpt[second:].strip()]
    require(" ".join(quote) == excerpt, "Quote line breaks")
    saved = datetime.fromisoformat(essay["read_utc"])
    client, bill = labor["client"], labor["bill"]
    series = scope["pictures"]
    require(len(set(series))==len(series) and scope["picture"] in series, "Picture order")
    return {
        "kicker": f"Federal lobbying · {len(rows)} selected clients".upper(),
        "dates": " – ".join(d.strftime("%b. %Y").upper().replace("SEP.", "SEPT.") for d in dates),
        "number": f'{series.index(scope["picture"])+1} / {len(series)}',
        "fraction": fraction,
        "lead": "reports listing " + all_label,
        "measure": "chip proposals by bill number",
        "subject": "were for ",
        "name": all_name + ".",
        "second": f'{any_name} led the {labels[len(rows)]} with {rows[any_name]["any"]} reports listing at least one.',
        "client": "Client", "reports": "Total reports", "any": "At least one", "all": all_label.capitalize(),
        "note": f'"At least one" includes reports listing {all_label}.',
        "report_source": "LDA.gov",
        "labor": [
            f"Both {client} reports citing H.R. {bill} (MATCH)",
            "list it among workforce issues. Without those entries,",
            f"""{client}'s "At least one" count falls from {labor['before']} to {labor['after']}.""",
        ],
        "byline": f'{essay["author"]} · {essay["date"]}',
        "credit": (f'{essay["title"]} · print p. {essay["page"]} · '
                   f'saved {saved:%b}. {saved.day}, {saved.year}'),
        "quote": ['"' + quote[0], quote[1], quote[2] + ' …"'],
        "caution": scope["qualification"],
        "source": scope["source"] + " " + scope["method"],
    }


@lru_cache(maxsize=64)
def font(style):
    family, weight, optical, size = FACES[style]
    require(size >= 70, "Type too small")
    f = ImageFont.truetype(str(HERE / "fonts" / (family + ".woff2")), size)
    axes = [a["name"].decode().lower() for a in f.get_variation_axes()]
    require(set(axes) == {"weight", "optical size"}, "Font axes")
    f.set_variation_by_axes([{"weight": weight, "optical size": optical}[axis] for axis in axes])
    return f


class Picture:
    def __init__(self):
        self.image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
        self.pen = ImageDraw.Draw(self.image)
        self.elements = []
        self.records = {}

    def add(self, key, kind, text, source, rect, color, size=0):
        left, top, right, bottom = rect
        require(key not in self.records, "Duplicate element " + key)
        require(LEFT-10 <= left <= right <= RIGHT+10 and 0 <= top < bottom <= HEIGHT,
                f"Outside margins {key} {rect}")
        for row in self.elements:
            other, _, x0, y0, x1, y1 = row[:6]
            require(min(right,x1) <= max(left,x0) or min(bottom,y1) <= max(top,y0),
                    f"Overlap {key} {rect} / {other} {row[2:6]}")
        self.records[key] = (str(text), source)
        self.elements.append([key, kind, *rect, color, size])

    def line(self, key, x, mid, words, source, right=False, tracking=0):
        # Draw runs of different weights or colors on the same baseline.
        parts = []
        for style, text, color in words:
            f = font(style)
            for label in (list(text) if tracking else [text]):
                parts.append((style, label, color, f.getlength(label, features=["tnum"])))
        width = sum(w for _, _, _, w in parts) + (len(parts)-1)*tracking
        pos = x - width if right else x
        base = round(mid - font(words[0][0]).getbbox("H", anchor="ls")[1] / 2)
        boxes = []
        for style, label, color, w in parts:
            settings = dict(font=font(style), anchor="ls", features=["tnum"])
            pt = (round(pos), base)
            boxes.append(self.pen.textbbox(pt, label, **settings))
            self.pen.text(pt, label, fill=color, **settings)
            pos += w + tracking
        rect = [op(b[i] for b in boxes) for i,op in enumerate((min,min,max,max))]
        self.add(key, "text", "".join(w[1] for w in words), source, rect,
                 "/".join(w[2] for w in words), "/".join(str(FACES[w[0]][-1]) for w in words))

    def text(self, key, x, mid, label, source, style, color=INK, **kw):
        self.line(key, x, mid, [(style, label, color)], source, **kw)

    def rule(self, y):
        self.pen.rectangle((LEFT, y-2, RIGHT-1, y+1), fill=RULE)

    def masthead(self, v):
        self.text("kicker", LEFT, 83, v["kicker"], "scope.json#clients", "kicker", MUTED, tracking=1.5)
        self.text("dates", 2620, 83, v["dates"], "scope.json#period", "kicker", MUTED,
                  right=True, tracking=1)
        self.text("number", RIGHT, 83, v["number"], "scope.json#pictures,picture", "kicker", BODY,
                  right=True, tracking=1)
        self.rule(166)
        self.pen.rectangle((LEFT, 211, LEFT+18, 548), fill=ACCENT)
        self.text("ratio", LEFT+59, 372, v["fraction"], "max(all) of sum(all) across clients", "ratio")
        self.text("title.1", 1100, 241, v["lead"], "scope.json#proposals", "title")
        self.text("title.2", 1100, 367, v["measure"], "reports#numbers | scope.json#method", "title")
        self.line("title.3", 1100, 493, [("title",v["subject"],INK), ("title",v["name"],EMPHASIS)],
                  "unique client with max(all) | scope.json#proposals")
        self.text("second", LEFT, 649, v["second"], "scope.json#clients | client with max(any) | max(any)", "deck", BODY)

    def comparison(self, v, data, leaders, scope, labor):
        self.text("header.company", LEFT, 790, v["client"], "company", "head", BODY)
        self.text("header.total", 1110, 790, v["reports"], "reports", "head", BODY, right=True)
        for key, (x, end) in COLUMNS.items():
            self.text("header."+key, x, 790, v[key], key, "head", BODY)
        maximum = max(n[k] for n in data.values() for k in COLUMNS)
        y = 868
        labor_ref = "labor#filing_uuid,issue,filed,number_as_printed | reports#company,posted | " + " ".join(labor["ids"])
        self.rule(y)
        for client, n in data.items():
            mid = y + ROW_HEIGHT//2 - 3
            row = f"company={client},period=all"
            self.text(client+".company", LEFT, mid, client, row+"#company", "client")
            if client==labor["client"]:
                x = self.elements[-1][4] + 14
                self.text("flag", x, mid-13, "†", labor_ref, "head", BODY)
            self.text(client+".reports", 1110, mid, str(n["reports"]), row+"#reports",
                      "total", BODY, right=True)
            for key,(x,end) in COLUMNS.items():
                value = n[key]
                ref = row + "#" + scope[key]
                name = client + "." + key
                high = leaders[key] == client
                color = ACCENT if high else INK
                w = round(TRACK * value / maximum)
                self.pen.rectangle((x, mid-3, x+TRACK-1, mid+2), fill=RULE)
                if w:
                    self.pen.rectangle((x, mid-21, x+w-1, mid+20), fill=color)
                self.add(name+".bar", "bar", value, ref, (x, mid-21, x+w, mid+21), color)
                self.text(name, end, mid, str(value), ref, "top" if high else "count",
                          EMPHASIS if high else (INK if value else MUTED), right=True)
            y += ROW_HEIGHT
            self.rule(y)
        self.text("note", LEFT, y+75, v["note"], "scope.json#any | scope.json#all", "note", BODY)
        self.text("report.source", RIGHT, y+75, v["report_source"], "reports#print_url", "head", BODY, right=True)
        self.text("workforce.marker", LEFT, y+204, "†", labor_ref, "head", BODY)
        for j, text in enumerate(v["labor"]):
            self.text(f"workforce.{j+1}", LEFT+64, y+208+j*116, text,
                      labor_ref+f" | company={labor['client']},period=all#{scope['any']}",
                      "labor_result" if j==2 else "labor")
        self.rule(y+534)

    def evidence(self, v, crop):
        self.text("byline", LEFT, 2526, v["byline"], "essay.json#author,date", "byline")
        for i, text in enumerate(v["quote"]):
            self.text(f"quote.{i+1}", LEFT, 2645+i*113, text, "essay.json#excerpt", "quote")
        w = RIGHT - LEFT
        h = round(w * crop.height / crop.width)
        y = 2950
        self.pen.rectangle((LEFT-9, y-9, RIGHT+8, y+h+8), fill=MAT)
        self.image.paste(crop.resize((w,h),Image.Resampling.LANCZOS), (LEFT,y))
        self.add("source.crop", "crop", "Underlined passage", "essay_marked.png | essay.json#marks",
                 (LEFT,y,RIGHT,y+h), MAT)
        self.text("credit", LEFT, 3256, v["credit"], "essay.json#title,page,read_utc", "credit", BODY)
        self.rule(3334)
        self.text("qualification", LEFT, 3409, v["caution"], "scope.json#qualification", "caution", BODY)
        self.text("method", LEFT, 3510, v["source"], "scope.json#source,method", "source", BODY)

    def render(self, scope, inputs):
        essay, crop = load_essay(scope)
        rows, leaders = counts(inputs["data"][0], scope)
        labor = labor_rows(inputs["labor"][0], inputs["reports"][0], rows, essay, scope)
        v = copy_lines(scope, essay, rows, leaders, labor)
        self.masthead(v)
        self.comparison(v, rows, leaders, scope, labor)
        self.evidence(v, crop)
        references = [(key,digest(blob),name) for key,(blob,name) in inputs.items()]
        references += [("numbers",json.dumps(scope["numbers"],separators=(",",":")),scope["number_source"])]
        references += [("any", scope["any"], "scope.json#any"), ("all", scope["all"], "scope.json#all")]
        references += [(key,*record) for key,record in self.records.items()]
        marks = json.dumps(essay["marks"], separators=(",",":"))
        elements = [(key,kind,self.records[key][0],key,*geometry,
                     essay["page"] if kind == "crop" else "", marks if kind == "crop" else "")
                    for key,kind,*geometry in self.elements]
        return {
            "figure.png": encode(self.image),
            "record.tsv": tsv(("id", "value", "source"), references),
            "elements.tsv": tsv(("id","kind","text","record_id","left","top","right","bottom",
                                  "color","size_px","print_page","underlines_px"), elements),
        }


def generate(table=TABLE, proofs=False, *, labor=LABOR, reports=REPORTS):
    scope = json.loads((HERE / "scope.json").read_text())
    picture = Picture()
    inputs = {key:(path.read_bytes(), "../tables/"+path.name if path.name==default.name else path.name)
              for key,path,default in (("data",table,TABLE),("labor",labor,LABOR),("reports",reports,REPORTS))}
    out = picture.render(scope, inputs)
    if proofs:
        for w in CHECK_WIDTHS:
            out[f"figure_{w}.png"] = encode(picture.image.resize((w,round(w*HEIGHT/WIDTH)), Image.Resampling.LANCZOS))
    return out


def save(files, directory):
    # A rerun may complete an interrupted write but may never replace a different result.
    directory.mkdir(parents=True, exist_ok=True)
    for name, blob in files.items():
        path = directory / name
        if path.exists():
            require(path.read_bytes() == blob, f"Different result at {path}. Choose a new output folder.")
    for name, blob in files.items():
        path = directory / name
        if not path.exists():
            partial = path.with_name(f".{path.name}.{os.getpid()}.part")
            with partial.open("xb") as output:
                output.write(blob)
                output.flush()
                os.fsync(output.fileno())
            partial.replace(path)
        require(path.read_bytes() == blob, "Readback failed for " + name)
        print(digest(blob), name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New or identical output directory")
    parser.add_argument("--table", type=Path, default=TABLE, help="Comparison table")
    parser.add_argument("--labor", type=Path, default=LABOR, help="Labor issue descriptions")
    parser.add_argument("--reports", type=Path, default=REPORTS, help="Included reports")
    parser.add_argument("--proofs", action="store_true", help="Write smaller inspection images")
    args = parser.parse_args()
    save(generate(args.table, args.proofs, labor=args.labor, reports=args.reports), args.out)


if __name__ == "__main__":
    main()
