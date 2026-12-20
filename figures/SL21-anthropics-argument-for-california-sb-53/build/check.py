#!/usr/bin/env python3
"""Check the source, both readings, the evidence tables and the displayed paragraph."""
import argparse
import csv
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
DOC = "SB53_analysis_393377_2025-09-11.docx"
CARD = "card_anthropic_sb53.png"
ANALYSIS = "record/BILL_ANALYSIS_TBL.dat"
DOC_HASH = "351115ee0b1dd5e2155fc13642d00cdfebf9b242d7c10d9b0e708608fc40de58"
INDEX_HASH = "9f20505509b3f5fe8543fbe3cc81028512a29d00427b7298b0bc4688475fc091"
SOURCE = "https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip"
ZIP_HASH = "304e9725c914388236ca04dc5ca3428789720996cef5f798a7029240bd096c7a"
CAPTION = "Full paragraph  ·  Extended render, p. 4  ·  Marked"


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def table(header, data):
    cells = [header, *data]
    require(all(len(r) == len(header) for r in cells), "Table width")
    require(all(not any(c in str(x) for c in "\n\t\r") for r in cells for x in r), "Table text")
    return "".join("\t".join(map(str, row)) + "\n" for row in cells).encode("utf-8")


def source():
    doc = EVIDENCE / DOC
    require(digest(doc) == DOC_HASH, "Original DOCX")
    require(digest(ROOT / ANALYSIS) == INDEX_HASH, "Index row")
    fields = [s.strip(chr(96)) for s in (ROOT / ANALYSIS).read_text().rstrip("\n").split("\t")]
    require(fields[:3] == ["393377", "202520260SB53", "A"], "Assembly bill and analysis")
    require(fields[5] == "ASSEMBLY FLOOR ANALYSIS" and fields[7][:10] == "2025-09-11"
            and fields[8][:10] == "2025-09-05", "Analysis and amendment dates")
    item, = rows(EVIDENCE / "provenance.tsv")
    require(fields[10] == item["from"].split()[-1] and DOC_HASH == item["sha256"] and
            int(item["bytes"]) == doc.stat().st_size and Path(item["file"]).name == DOC, "Member")
    with ZipFile(doc) as z:
        xml = ElementTree.fromstring(z.read("word/document.xml"))
    tag = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    p = ["".join(x.text or "" for x in el.iter(tag + "t")).strip() for el in xml.iter(tag + "p")]
    require(p[43:45] == ["Arguments in Support", "Anthropic, writes in support:"]
            and p[55] == "Arguments in Opposition", "Speaker")
    require(p[47].startswith("SB 53 would require large companies") and
            p[54].endswith("to pass SB 53."), "Adjacent paragraphs")
    return p, fields


def layout_check(render, p, coordinates, layout):
    require(len(layout) == 21 and len({r["role"] for r in layout}) == 21, "All 21 elements")
    by_role = {r["role"]: r for r in layout}
    def text(role):
        return by_role[role]["text"]
    require(text("source") == "CALIFORNIA ASSEMBLY FLOOR ANALYSIS"
            and text("date") == "SEPT. 11, 2025" and text("headline") == "Anthropic's case for SB 53"
            and text("section") == '"' + p[43] + '"' and text("caption") == CAPTION, "Attribution")
    sentences = p[53].split(". ")
    first, last = sentences[0] + ".", sentences[-1]
    require(len(sentences) == 10 and coordinates["highlighted_sentences"] == [first, last], "Marks")
    require(coordinates["paragraph_index"] == 53 and coordinates["source_sha256"] == DOC_HASH,
            "Paragraph and saved document")
    normal, extended = coordinates["printed_lines_standard"], coordinates["crop"]["lines"]
    require([x["page"] for x in normal] == [4]*8 + [5]*8 and
            [x["page"] for x in extended] == [4]*16, "Page break")
    require([x["text"] for x in normal] == [x["text"] for x in extended] and
            " ".join(x["text"] for x in extended) == p[53], "Unbroken passage")
    for a, b in zip(normal, extended, strict=True):
        require([(w, pt[::2]) for w, pt in a["words"]] == [(w, pt[::2]) for w, pt in b["words"]],
                "Horizontal word positions")
    marks = coordinates["marking"]["crop_relative"]
    require([x["line"] for x in marks] == [1, 2, 14, 15, 16] and
            sum(len(x["words"].split()) for x in marks) == 41, "Mark positions")
    require(len(p[53].split()) == coordinates["paragraph_words"] == 198, "Paragraph length")
    require(" ".join(s["words"] for s in marks) == first + " " + last, "Marked words")
    for name, label, n, words in [("closing", "Last", 4, last), ("opening", "First", 3, first)]:
        require(text(name+"_label") == label and text(name+"_unit") == "sentence", "Sentence label")
        actual = " ".join(text(name+"_"+str(i)) for i in range(1, n+1))
        require(actual == '"' + words + '"', name+" quotation")
    require(int(by_role["closing_4"]["y"]) < int(by_role["opening_1"]["y"]), "Defense first")
    boxes = []
    with Image.open(render / CARD) as im:
        require(im.size == (3000, 3000) and im.mode == "RGB", "Canvas")
        for row in layout:
            x,y,w,h = (int(row[k]) for k in ("x","y","w","h"))
            require(row["card"] == CARD and 135 <= x < x+w <= 2865 and 0 <= y < y+h <= 3000, "Bounds")
            if row["kind"] == "text":
                require(int(row["size_or_width"]) >= 70, "Text size")
            if row["kind"] == "crop":
                require(row["text"] == "evidence/paragraph53_marked.png", "Crop path")
                with Image.open(ROOT/row["text"]) as crop:
                    require(h == round(w*crop.height/crop.width), "Crop aspect")
                    scaled = crop.resize((w,h), Image.Resampling.LANCZOS)
                    require(not ImageChops.difference(im.crop((x,y,x+w,y+h)), scaled).getbbox(),
                            "Embedded pixels")
            boxes.append((x,y,x+w,y+h))
    for (x,y,r,b),(u,v,s,t) in combinations(boxes,2):
        require(max(x,u) >= min(r,s) or max(y,v) >= min(b,t), "Collision")
    return first,last


def generate(render):
    p, f = source()
    coordinates = json.loads((EVIDENCE/"coordinates.json").read_text())
    layout = rows(render/"layout.tsv")
    first,last = layout_check(render, p, coordinates, layout)
    source_table = table(["file","member","sha256","source_archive","archive_sha256","retrieved_utc"],
                         [["evidence/"+DOC,f[10],DOC_HASH,SOURCE,ZIP_HASH,"2026-12-19T19:30:29Z"],
                          [ANALYSIS,"BILL_ANALYSIS_TBL.dat, row 393377",INDEX_HASH,SOURCE,ZIP_HASH,
                           "2026-12-19T19:30:29Z"]])
    selection = [3,9,17,23,32,*range(43,57),59,60,61]
    record = table(["w_p_index","text"],[(i,p[i]) for i in selection])
    claims = [
        ("heading","California Assembly floor analysis of SB 53",ANALYSIS,"393377, fields 1 to 6"),
        ("date","September 11, 2025",ANALYSIS,"field 8, analysis date"),
        ("version","September 5, 2025",ANALYSIS,"field 9, amendment date"),
        ("speaker",p[44],"record.tsv","43 to 44"),
        ("scope",p[47],"record.tsv","47 to 52"),
        ("closing",last,"record.tsv","53, last sentence"),
        ("opening",first,"record.tsv","53, first sentence"),
        ("context","Company statement continues through the call for passage","record.tsv","54 to 55"),
        ("exemptions","Company defends exemptions for smaller firms","record.tsv","53, sentence 6"),
        ("pressure","Company describes incentives to reduce safety and disclosure","record.tsv","53, sentence 9"),
        ("opposition","Three associations oppose unless amended and question the size test",
         "record.tsv","55 to 56 and 59 to 61"),
        ("differences","Different reporting requirements by developer","record.tsv","9, 23 and 32"),
        ("paragraph","Full paragraph with its original line breaks","evidence/coordinates.json","crop.lines"),
        ("marks","First and last sentences highlighted","evidence/coordinates.json","marking.crop_relative")
    ]
    def locator(r):
        name = r["role"]
        if r["kind"] in ("bar","rule"):
            return "decoration"
        if name.startswith(("closing_","opening_")):
            return name.split("_")[0]
        return dict(source="heading", date="date", headline="heading speaker", section="speaker",
                    caption="paragraph marks", paragraph="paragraph marks")[name]
    return {
        "sources.tsv":source_table,
        "record.tsv":record,
        "claims.tsv":table(["id","statement","source","location"],claims),
        "elements.tsv":table(["element","kind","content","claim_ids"],
                             [(r["role"],r["kind"],r["text"],locator(r)) for r in layout])
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--render", type=Path, default=ROOT, help="Figure and layout folder to compare")
    ap.add_argument("--tables", type=Path, help="Write the evidence tables in a new directory")
    args = ap.parse_args()
    data = generate(args.render)
    if args.tables:
        args.tables.mkdir(parents=True, exist_ok=False)
        for label,body in data.items():
            (args.tables/label).write_bytes(body)
    else:
        for label,body in data.items():
            require(body == (ROOT/label).read_bytes(), label)
        for name in (CARD, "layout.tsv"):
            require((args.render/name).read_bytes() == (ROOT/name).read_bytes(), name)
    print("Both quotations, the full paragraph, five highlighted spans and all 21 layout elements match.")
    print("Evidence tables", len(data))


if __name__ == "__main__":
    main()
