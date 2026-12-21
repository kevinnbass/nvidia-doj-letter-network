"""Draw the ITI list comparison and the requests to Congress from the saved excerpts and member records."""
import argparse
import csv
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from io import BytesIO, StringIO
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
RECORD = HERE.parent / "record"
WIDTH, HEIGHT = 3000, 3600
LEFT, RIGHT = 135, WIDTH - 135
CHECK_WIDTHS = (1200, 560, 430, 390)
# All colors and font settings, in pixels at full size.
INK, BODY, MUTED, PAPER = "#141413", "#4a4843", "#77736a", "#faf9f5"
ACCENT, EMPHASIS, RULE, MAT = "#c96442", "#9a3e20", "#e1dcd0", "#eeebe2"
FACES = {
    "title": ("newsreader", 650, 38, 129),
    "ratio": ("newsreader", 670, 38, 254),
    "heading": ("newsreader", 650, 38, 116),
    "body": ("inter", 450, 14, 106),
    "kicker": ("inter", 600, 14, 71),
    "deck": ("inter", 600, 14, 106),
    "head": ("inter", 600, 14, 88),
    "client": ("inter", 600, 14, 97),
    "count": ("inter", 600, 14, 100),
    "top": ("inter", 700, 14, 108),
    "byline": ("inter", 700, 14, 93),
    "caution": ("inter", 600, 14, 92),
    "source": ("inter", 400, 14, 73),
}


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

    def centered(self, key, x, y, s, source, style, color=INK):
        start = x - font(style).getlength(s, features=["tnum"]) / 2
        self.text(key, start, y, s, source, style, color)

    def clip(self, key, top, meta):
        with Image.open(HERE / (key + "_marked.png")) as im:
            crop = im.convert("RGB")
        require(list(crop.size) == meta["crop_px"][2:], key + " crop changed")
        w = RIGHT - LEFT
        h = round(w * crop.height / crop.width)
        self.pen.rectangle((LEFT-9, top-9, RIGHT+8, top+h+8), fill=MAT)
        self.image.paste(crop.resize((w,h),Image.Resampling.LANCZOS), (LEFT, top))
        self.add(key + ".crop", "crop", meta["excerpt"], key + ".json#marks",
                 (LEFT,top,RIGHT,top+h), MAT)

    def headline(self, scope, old, names, both, fresh, dates, letter):
        self.text("subject", LEFT, 83, letter["signers"][0].upper(), "letter.json#signers", "kicker", MUTED, tracking=1.5)
        self.text("year", 2620, 83, str(dates[0].year), "iti_pages.tsv#date", "kicker", MUTED, right=True, tracking=1)
        pictures = scope["pictures"]
        marker = f'{pictures.index(scope["picture"])+1} / {len(pictures)}'
        self.text("order", RIGHT, 83, marker, "scope.json#pictures", "kicker", BODY, right=True, tracking=1)
        self.rule(166)
        self.pen.rectangle((LEFT,211,LEFT+18,548), fill=ACCENT)
        source = "iti_tiles.tsv#name,ordinal,date"
        self.text("fraction", LEFT+59, 373, f"{len(old)-len(both)} of {len(old)}", source, "ratio")
        early, late = map(month_day, dates)
        self.text("title.1", 1100, 300, f"names on ITI’s {early} member list", source, "heading")
        self.line("title.2", 1100, 446, [("heading",f"was missing {late}. ",INK),
                                        ("heading",scope["missing"]+".",EMPHASIS)], source)
        # One mark per May name, in ITI order. Color and height both identify the missing name.
        gap = 9
        step = (RIGHT - LEFT + gap) / len(old)
        for i, r in enumerate(old):
            visible = r["name"] in both
            x = LEFT+round(i*step)
            x1 = LEFT+round((i+1)*step)-gap
            top, end, color = (616,684,MUTED) if visible else (590,710,ACCENT)
            require(x1 > x, "Name count exceeds available width")
            self.pen.rectangle((x, top, x1-1, end-1), fill=color)
            self.add("marker."+r["ordinal"], "member", r["name"],
                     "iti_tiles.tsv#date="+r["date"]+",ordinal="+r["ordinal"]+" | "+("both" if visible else "May only"),
                     (x,top,x1,end),color)
        self.line("dates", LEFT, 796, [
            ("deck",f"{len(both)} on both lists",INK), ("deck","  +  ",MUTED),
            ("deck",f"{len(fresh)} new names",INK), ("deck","  =  ",MUTED),
            ("deck",f"{len(names)} in October",INK)],source)
        self.rule(891)

    def positions(self, scope, letter, report):
        here = "iti_statement.json#claim,author,published_utc,speaker"
        when = month_day(datetime.fromisoformat(report["published_utc"]))
        self.text("statement.source", LEFT, 990, "ITI spokesperson in Axios’s "+when+" article", here, "byline", BODY)
        self.text("statement.1", LEFT, 1125, "Anthropic told ITI it was leaving because the group", here, "body")
        self.text("statement.2", LEFT, 1255, "opposed adding these measures to the defense bill.", here, "body")
        joined = "letter.json#amendments,excerpt | essay.json#house_links,excerpt"
        self.rule(1364)
        self.text("comparison", LEFT, 1500, "What each side asked Congress to do", joined, "title")
        self.text("proposal.label",LEFT,1667, "Chip export bill",joined,"head",BODY)
        mid, last = 1735, 2510
        self.centered("letter.label",mid,1667, f'ITI + {len(letter["signers"])-1} groups', "letter.json#signers", "head", BODY)
        self.centered("essay.label",last,1667, "Anthropic’s CEO", "essay_date.json#author_role", "head", BODY)
        self.rule(1740)
        for i, title in enumerate(scope["proposals"]):
            y = 1814 + i*148
            self.text(title+".label",LEFT,y,title+" Act",joined,"client")
            self.centered(title+".letter",mid,y,"Keep out", "letter.json#amendments,excerpt", "count", BODY)
            self.centered(title+".essay",last,y,"Include", "essay.json#house_links,excerpt", "top", EMPHASIS)
            self.rule(y+74)

    def primary(self, scope, letter, essay, shared):
        when = month_day(datetime.fromisoformat(letter["date"]))
        self.text("letter.source", LEFT, 2269, f'ITI and four other groups  ·  {when} letter, p. {letter["page"]}',
                  "letter.json#page,signers,date", "byline", BODY)
        verb = "urge you to reject inclusion"
        require(verb in letter["excerpt"], "Missing request in letter")
        self.text("letter.words", LEFT, 2395, "“"+verb+"”", "letter.json#excerpt", "title")
        self.clip("letter",2512,letter)
        self.rule(2738)
        when = month_day(datetime.fromisoformat(shared["date"]))
        self.text("essay.source", LEFT, 2816, f'Anthropic CEO {essay["author"]}  ·  Essay shared {when}, p. {essay["page"]}',
                  "essay.json#page,author | essay_date.json#author_role,date", "byline", BODY)
        verb = "I urge Congress to pass"
        require(essay["excerpt"].startswith(verb), "Missing request in essay")
        self.text("essay.words", LEFT, 2947, "“"+verb+"”", "essay.json#excerpt", "title", EMPHASIS)
        self.clip("essay",3071,essay)
        self.rule(3334)
        self.text("signer.scope",LEFT,3409,scope["qualification"],"letter.json#signers", "caution", BODY)
        self.text("versions",LEFT,3510,scope["versions"],"letter.json#amendments | essay.json#house_links", "source", BODY)

    def render(self, record):
        scope = read("scope")
        dates = [datetime.fromisoformat(s) for s in scope["period"]]
        require(dates[0] < dates[1] and dates[0].year==dates[1].year, "Membership dates")
        for name, expected in scope["expected_assets"].items():
            require(digest((HERE/name).read_bytes())==expected, "Changed asset "+name)
        logo_rows, new_names, both, fresh = compare(record, scope)
        letter, essay, shared, report = (read(k) for k in ("letter","essay","essay_date","iti_statement"))
        require(set(letter["amendments"])==set(essay["house_links"])==set(scope["proposals"]), "Measures")
        require(essay["author"]==shared["author"] and shared["link_in_post"]==essay["address"], "Essay announcement")
        require(essay["date"]==datetime.fromisoformat(shared["date"]).strftime("%B %Y"), "Essay month")
        require(letter["date"][:4]==report["published_utc"][:4]==shared["date"][:4]==scope["period"][0][:4], "Year")
        require(len(letter["signers"])==len(set(letter["signers"]))==5 and letter["signers"][0].endswith("(ITI)"), "Letter signers")
        require(len(scope["proposals"])==len(set(scope["proposals"]))==3, "Proposal count")
        require(all(t in letter["excerpt"] and t in report["claim"] and t in essay["excerpt"] for t in scope["proposals"]), "Names")
        require("NDAA" in report["claim"] and "NDAA" in letter["excerpt"] and
                "National Defense Authorization Act" in essay["excerpt"], "Vehicle")
        self.headline(scope, logo_rows, new_names, both, fresh, dates, letter)
        self.positions(scope,letter,report)
        self.primary(scope,letter,essay,shared)
        keys = [("added", " | ".join(sorted(fresh)), "iti_tiles.tsv#name,date"),
                ("unchanged",str(len(both)),"iti_tiles.tsv#name,date"),
                ("missing",scope["missing"],"iti_tiles.tsv#name,date")]
        keys.extend((k, *rec) for k,rec in self.records.items())
        elems = []
        for key,kind,*geometry in self.elements:
            meta = {"letter.crop":letter,"essay.crop":essay}.get(key)
            marks = json.dumps(meta["marks"], separators=(",",":")) if meta else ""
            elems.append([key,kind,self.records[key][0],key,*geometry,meta["page"] if meta else "", marks])
        return {
            "figure.png": encode(self.image),
            "record.tsv": tsv(("id","value","source"),keys),
            "elements.tsv": tsv(("id","kind","text","record_id","left","top","right","bottom",
                                 "color","size_px","print_page","underlines_px"),elems),
        }


def month_day(d):
    return d.strftime("%b").replace("Sep","Sept")+("" if d.month==5 else ".")+f" {d.day}"


def read(stem):
    return json.loads((HERE / (stem + ".json")).read_text(encoding="utf-8"))


def compare(record, scope):
    records = {}
    for name, expected in scope["expected_records"].items():
        blob = (record / name).read_bytes()
        require(digest(blob)==expected, "Changed list "+name)
        records[name]=list(csv.DictReader(StringIO(blob.decode()),delimiter="\t"))
    pages=records["iti_pages.tsv"]
    rows=records["iti_tiles.tsv"]
    by_date = []
    for d in scope["period"]:
        page, = [r for r in pages if r["date"]==d]
        dated = [r for r in rows if r["date"]==d]
        require(page["capture_utc"].startswith(d+"T") and len(dated)==int(page["tiles"]), "Missing tiles "+d)
        require([r["ordinal"] for r in dated]==[str(i+1) for i in range(len(dated))], "Tile order")
        require(len({r["name"] for r in dated})==len(dated) and all(r["name"].strip() for r in dated), "Name coverage")
        by_date.append(dated)
    a,b=[{r["name"] for r in day} for day in by_date]
    require(a-b=={scope["missing"]} and b-a==set(scope["expected_new"]), "Membership differences")
    return by_date[0], b, a&b, b-a


def generate(record=RECORD, proofs=False):
    picture = Picture()
    out = picture.render(record)
    if proofs:
        for w in CHECK_WIDTHS:
            size = w,round(w*HEIGHT/WIDTH)
            out[f"figure_{w}.png"] = encode(picture.image.resize(size, Image.Resampling.LANCZOS))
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
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="New or identical output directory")
    p.add_argument("--record", type=Path, default=RECORD, help="Directory with the two list tables")
    p.add_argument("--proofs", action="store_true", help="Write preview copies")
    args=p.parse_args()
    save(generate(args.record, args.proofs), args.out)


if __name__ == "__main__":
    main()
