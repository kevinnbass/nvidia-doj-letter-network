#!/usr/bin/env python3
"""Reproduce and check the marked paragraph and its separate attribution from the two PDFs."""
import argparse
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent
DOCX = "SB53_analysis_393377_2025-09-11.docx"
PIN = "351115ee0b1dd5e2155fc13642d00cdfebf9b242d7c10d9b0e708608fc40de58"
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SCALE = 7                         # 504 dpi, in pixels per PDF point
PARAGRAPH = (104, 377, 541, 605)  # page 4, extended
ATTRIBUTION = (68, 179, 215, 209) # page 4, standard
COLOR, OPACITY = "#c96442", 0.36


def require(condition, message):
    if not condition:
        raise ValueError(message)


def paragraphs():
    source = ROOT / DOCX
    with (ROOT / "provenance.tsv").open(encoding="utf-8") as f:
        row, = csv.DictReader(f, delimiter="\t")
    require(Path(row["file"]).name == DOCX and int(row["bytes"]) == source.stat().st_size
            and sha256(source.read_bytes()).hexdigest() == row["sha256"] == PIN, "Original DOCX mismatch")
    with zipfile.ZipFile(source) as archive:
        document = ET.fromstring(archive.read("word/document.xml"))
    ps = ["".join(t.text or "" for t in p.iter(WORD + "t")) for p in document.iter(WORD + "p")]
    require(ps[43:45] == ["Arguments in Support", "Anthropic, writes in support:"]
            and ps[55] == "Arguments in Opposition", "Speaker or section boundary mismatch")
    return ps


def box(element):
    return [float(element.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")]


def read_lines(pdf, last, height):
    data = subprocess.check_output(["pdftotext", "-bbox-layout", "-f", "4", "-l", str(last), pdf, "-"])
    pages = ET.fromstring(data).findall(".//{*}page")
    require(len(pages) == last - 3, "Missing pages")
    result = []
    for number, page in enumerate(pages, 4):
        require((float(page.get("width")), float(page.get("height"))) == (612, height), "Paper mismatch")
        for line in page.findall(".//{*}line"):
            if box(line)[1] < 70:  # The running header contains only the bill number and page number.
                continue
            words = [(w.text, box(w)) for w in line.findall("{*}word")]
            result.append(dict(page=number, pt=box(line), text=" ".join(t for t, _ in words), words=words))
    return sorted(result, key=lambda l: (l["page"], l["pt"][1], l["pt"][0]))


def selected(lines, rect):
    x, y, right, bottom = rect
    picked = []
    for line in lines:
        a, b, c, d = line["pt"]
        if line["page"] == 4 and a < right and c > x and b < bottom and d > y:
            require(x <= a and y <= b and c <= right and d <= bottom, "Crop cuts a printed line")
            picked.append(line)
    return picked


def compare(ps, standard, extended):
    lead, passage = selected(standard, ATTRIBUTION), selected(extended, PARAGRAPH)
    require([line["text"] for line in lead] == ps[43:45], "Attribution text differs")
    # Check the entire quotation between the two section headings. Writer supplies the list numbers.
    begin, = [i for i, line in enumerate(standard) if line["text"] == ps[43]]
    end, = [i for i, line in enumerate(standard) if line["text"] == ps[55]]
    section = [(f"{i - 47}) " if 48 <= i <= 52 else "") + ps[i].strip() for i in range(43, 56)]
    require(" ".join(section) == " ".join(l["text"] for l in standard[begin:end+1]),
            "Standard support section differs from source")
    text = ps[53].strip()
    require(" ".join(l["text"] for l in passage) == text, "Crop does not contain the exact paragraph")
    first, = [i for i, l in enumerate(standard) if l["text"] == passage[0]["text"]]
    original = standard[first:first + len(passage)]
    require([l["page"] for l in original] == [4] * 8 + [5] * 8, "Standard page split differs")
    for old, new in zip(original, passage, strict=True):
        require(old["text"] == new["text"], "Printed line changed")
        for (_, a), (_, b) in zip(old["words"], new["words"], strict=True):
            require(a[::2] == b[::2], "Word moved horizontally")
    return lead, passage, original, section


def render(pdf, rect):
    left, top, right, bottom = [n * SCALE for n in rect]
    data = subprocess.check_output(["pdftoppm", "-f", "4", "-l", "4", "-singlefile",
                                    "-r", str(SCALE * 72), "-x", str(left), "-y", str(top),
                                    "-W", str(right - left), "-H", str(bottom - top), pdf])
    image = Image.open(BytesIO(data)).convert("RGB")
    require(image.size == (right - left, bottom - top), "Unexpected raster size")
    return image


def highlight(image, passage):
    words = [word for line in passage for word, _ in line["words"]]
    ends = [i + 1 for i, word in enumerate(words) if word.endswith(".")]
    require(len(ends) == 10 and ends[-1] == len(words), "Unexpected punctuation")
    intervals = [(0, ends[0]), (ends[-2], ends[-1])]
    marks = []
    mask = Image.new("RGB", image.size, "white")
    tint = Image.blend(Image.new("RGB", (1, 1), "white"), Image.new("RGB", (1, 1), COLOR),
                       OPACITY).getpixel((0, 0))
    start = 0
    for number, line in enumerate(passage, 1):
        stop = start + len(line["words"])
        for lo, hi in intervals:
            i, j = max(start, lo), min(stop, hi)
            if i >= j:
                continue
            x0, y0 = line["words"][i - start][1][:2]
            x1, y1 = line["words"][j - start - 1][1][2:]
            x, y = PARAGRAPH[:2]
            bounds = [round((x0 - x - 1.2) * SCALE), round((y0 - y) * SCALE),
                      round((x1 - x + 1.2) * SCALE), round((y1 - y) * SCALE)]
            mask.paste(tint, bounds)
            marks.append(dict(line=number, words=" ".join(words[i:j]), px=bounds))
        start = stop
    return ImageChops.multiply(image, mask), marks, [" ".join(words[i:j]) for i, j in intervals]


def generate(pages):
    ps = paragraphs()
    standard, extended = pages / "standard.pdf", pages / "extended.pdf"
    lead, passage, original, section = compare(ps, read_lines(standard, 5, 792), read_lines(extended, 4, 864))
    plain = render(extended, PARAGRAPH)
    marked, marks, sentences = highlight(plain, passage)
    data = dict(source=DOCX, source_sha256=PIN, selector="word/document.xml, all w:p in document order, zero-based",
                paragraph_index=53, context={str(i): ps[i] for i in range(43, 56)},
                paragraph_words=len(ps[53].split()), highlighted_sentences=sentences,
                coordinates="From top left. Rectangles are left, top, right, bottom. Right and bottom excluded.",
                dpi=SCALE * 72, attribution=dict(pdf=standard.name, page=4, rect_pt=ATTRIBUTION, lines=lead),
                printed_lines_standard=original, crop=dict(pdf=extended.name, page=4, rect_pt=PARAGRAPH,
                rect_px=[n * SCALE for n in PARAGRAPH], size_px=plain.size, lines=passage),
                marking=dict(accent=COLOR, opacity=OPACITY, method="multiply", crop_relative=marks))
    results = {
        "coordinates.json": (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        "support.txt": ("\n\n".join(section[:-1]) + "\n").encode("utf-8"),
    }
    for filename, im in [("attribution.png", render(standard, ATTRIBUTION)),
                         ("paragraph53.png", plain), ("paragraph53_marked.png", marked)]:
        buf = BytesIO()
        im.save(buf, format="PNG")
        results[filename] = buf.getvalue()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=Path, default=ROOT, help="Directory with standard.pdf and extended.pdf")
    parser.add_argument("--output", type=Path, help="Write a new directory. Default compares to saved files.")
    args = parser.parse_args()
    results = generate(args.pages.resolve())
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
    for name, data in results.items():
        if args.output:
            (args.output / name).write_bytes(data)
        else:
            require(data == (ROOT / name).read_bytes(), "Rebuild differs for " + name)
        print(sha256(data).hexdigest(), name)
    print("Complete paragraph and attribution match the DOCX and both page layouts.")


if __name__ == "__main__":
    main()
