#!/usr/bin/env python3
"""Render the SB 53 quotations and the marked paragraph from the saved Assembly analysis."""
import argparse
import csv
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CARD = "card_anthropic_sb53.png"
EDGE, LEFT, RIGHT = 3000, 135, 2865
DOC = "SB53_analysis_393377_2025-09-11.docx"
DOC_SHA = "351115ee0b1dd5e2155fc13642d00cdfebf9b242d7c10d9b0e708608fc40de58"
MARKED = "paragraph53_marked.png"
CROP_SHA = "f99d3fe4b5621424f377c3068de10edb3ac3544646ec3cedc873e5e745dd4553"

# These variables control the entire palette and type system.
COLOR = dict(paper="#faf9f5", ink="#141413", secondary="#4a4843", muted="#77736a",
             rule="#e1dcd0", mat="#eeebe2", accent="#c96442", emphasis="#9a3e20")
# family, pixel size, weight, optical size
TYPE = {
    "kicker": ("inter", 74, 620, 20),
    "title": ("newsreader", 217, 650, 48),
    "label": ("inter", 75, 630, 20),
    "quote": ("inter", 106, 485, 20),
    "strong": ("inter", 106, 670, 20),
    "source": ("inter", 76, 600, 20),
    "note": ("inter", 76, 460, 20),
}

# Full sentences only. The source is checked after joining the design line breaks.
CLOSING = (
    '"But with SB 53, developers can compete',
    'while ensuring they remain transparent about',
    'AI capabilities that pose risks to public safety,',
    'creating a level playing field."',
)
OPENING = (
    '"These requirements would formalize',
    'practices that Anthropic and many other',
    'frontier AI companies already follow."',
)


def verify(evidence):
    doc = evidence / DOC
    if sha256(doc.read_bytes()).hexdigest() != DOC_SHA:
        raise ValueError("Assembly analysis differs from the saved record")
    with (evidence / "provenance.tsv").open(encoding="utf-8") as source:
        entries = [row for row in csv.DictReader(source, delimiter="\t")
                   if Path(row["file"]).name == DOC and row["sha256"] == DOC_SHA
                   and "Assembly Floor Analysis" in row["document"]
                   and "SB 53 dated 2025-09-11" in row["document"]]
    if len(entries) != 1:
        raise ValueError("Check the source, date and bill against the original index")
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with ZipFile(doc) as docx:
        root = ET.fromstring(docx.read("word/document.xml"))
    paragraphs = ["".join(t.text or "" for t in p.iter(w + "t")).strip()
                  for p in root.iter(w + "p")]
    if paragraphs[43:45] != ["Arguments in Support", "Anthropic, writes in support:"]:
        raise ValueError("Section or attribution differs")
    paragraph = paragraphs[53]  # zero-based WordprocessingML paragraph index
    if " ".join(OPENING) != '"' + paragraph.partition(". ")[0] + '."':
        raise ValueError("Opening sentence differs")
    if " ".join(CLOSING) != '"' + paragraph.rpartition(". ")[2] + '"':
        raise ValueError("Closing sentence differs")
    path = evidence / MARKED
    if sha256(path.read_bytes()).hexdigest() != CROP_SHA:
        raise ValueError("Marked crop differs from the supplied rendering")
    with Image.open(path) as crop:
        if crop.size != (3059, 1596):
            raise ValueError(f"Unexpected crop dimensions {crop.size}")
        return crop.convert("RGB")


@lru_cache(maxsize=None)
def font(style):
    family, size, weight, optical = TYPE[style]
    if size < 70:
        raise ValueError("Type too small for the phone proof")
    f = ImageFont.truetype(str(HERE / "fonts" / (family + ".woff2")), size)
    f.set_variation_by_axes([optical, weight] if family == "inter" else [weight, optical])
    return f


class Page:
    def __init__(self):
        self.image = Image.new("RGB", (EDGE, EDGE), COLOR["paper"])
        self.pen = ImageDraw.Draw(self.image)
        self.rows = []

    def record(self, role, kind, bounds, size, text):
        x, y, right, bottom = bounds
        if not (LEFT <= x < right <= RIGHT and 0 <= y < bottom <= EDGE):
            raise ValueError(f"{role} exceeds the content area {bounds}")
        for row in self.rows:
            _, _, xx, yy, _, _, width, height, name = row
            if x < xx + width and right > xx and y < yy + height and bottom > yy:
                raise ValueError(f"{role} overlaps {name}")
        self.rows.append((CARD, kind, x, y, size, text, right-x, bottom-y, role))

    def rect(self, role, kind, x, y, w, h, color):
        self.record(role, kind, (x, y, x+w, y+h), w, color)
        self.pen.rectangle((x, y, x+w-1, y+h-1), fill=COLOR[color])

    def line(self, role, text, style, x, baseline, color="ink", *, right=False, tracking=0, stress=""):
        if stress and not text.endswith(stress):
            raise ValueError("Emphasis must match the end of the line")
        if tracking:
            pieces = [(char, style, color) for char in text]
        elif stress:
            pieces = [(text[:-len(stress)], style, color), (stress, "strong", "emphasis")]
        else:
            pieces = [(text, style, color)]
        glyphs, boxes = [], []
        pos = 0
        for piece, face, shade in pieces:
            if not piece:
                continue
            f = font(face)
            glyphs.append((round(pos), piece, f, shade))
            boxes.append(f.getbbox(piece, anchor="ls"))
            pos += f.getlength(piece) + tracking
        left = min(g[0]+b[0] for g,b in zip(glyphs, boxes))
        end = max(g[0]+b[2] for g,b in zip(glyphs, boxes))
        x -= end if right else left
        bounds = (x+left, baseline+min(b[1] for b in boxes), x+end, baseline+max(b[3] for b in boxes))
        self.record(role, "text", bounds, TYPE[style][1], text)
        for offset, piece, f, shade in glyphs:
            self.pen.text((x+offset, baseline), piece, font=f, fill=COLOR[shade], anchor="ls")

    def excerpt(self, role, label, lines, base, stress):
        self.line(role+"_label", label, "label", LEFT, base-24, "secondary")
        self.line(role+"_unit", "sentence", "label", LEFT, base+66, "secondary")
        self.rect(role+"_bar", "bar", 499, base-77, 17, (len(lines)-1)*127+98, "accent")
        for i, line in enumerate(lines):
            self.line(f"{role}_{i+1}", line, "quote", 565, base+i*127,
                      stress=stress if i == len(lines)-1 else "")

    def compose(self, crop):
        self.line("source", "CALIFORNIA ASSEMBLY FLOOR ANALYSIS", "kicker",
                  LEFT, 122, "muted", tracking=9)
        self.line("date", "SEPT. 11, 2025", "kicker", RIGHT, 122, "secondary", right=True, tracking=6)
        self.rect("masthead", "rule", LEFT, 170, RIGHT-LEFT, 4, "rule")
        self.line("headline", "Anthropic's case for SB 53", "title", LEFT, 362)
        self.excerpt("closing", "Last", CLOSING, 543, 'creating a level playing field."')
        self.rect("separator", "rule", LEFT, 977, RIGHT-LEFT, 4, "rule")
        self.excerpt("opening", "First", OPENING, 1090, 'already follow."')

        # The crop remains continuous and proportional. Record its exact image bounds,
        # excluding the mat, so that every source pixel can be checked independently.
        width = 2620
        height = round(width * crop.height / crop.width)
        x, y = (EDGE-width)//2, 1430
        self.record("paragraph", "crop", (x, y, x+width, y+height), width, "evidence/"+MARKED)
        self.pen.rectangle((LEFT, y-25, RIGHT-1, y+height+24), fill=COLOR["mat"])
        self.image.paste(crop.resize((width, height), Image.Resampling.LANCZOS), (x, y))
        self.line("section", '"Arguments in Support"', "source", LEFT, 2915, "secondary")
        self.line("caption", "Full paragraph  ·  Extended render, p. 4  ·  Marked", "note",
                  RIGHT, 2915, "muted", right=True)

    def save(self, out):
        out.mkdir(parents=True, exist_ok=True)
        if any(out.iterdir()):
            raise FileExistsError(f"Output directory is not empty: {out}")
        with (out / CARD).open("xb") as png:
            self.image.save(png, "PNG")
        with (out / "layout.tsv").open("x", encoding="utf-8", newline="") as manifest:
            manifest.write("card\tkind\tx\ty\tsize_or_width\ttext\tw\th\trole\n")
            for row in self.rows:
                manifest.write("\t".join(map(str, row))+"\n")
        print(CARD, self.image.size, sha256((out / CARD).read_bytes()).hexdigest())
        print("layout.tsv", len(self.rows), "rows", sha256((out / "layout.tsv").read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=HERE.parent / "evidence")
    parser.add_argument("--out", type=Path, required=True, help="New or empty directory for the figure and layout")
    args = parser.parse_args()
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        parser.error("--out must be a new or empty directory")
    crop = verify(args.evidence)
    page = Page()
    page.compose(crop)
    page.save(args.out)


if __name__ == "__main__":
    main()
