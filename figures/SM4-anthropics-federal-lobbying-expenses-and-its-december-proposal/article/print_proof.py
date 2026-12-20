"""Extract a single unmarked paragraph rectangle from the saved browser print.

The parent process supplies the HTML quotes on stdin. All positions use a
top-left origin. No OCR, annotations, scaling after rendering or retypesetting.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET


def checked(condition, reason):
    if not condition:
        raise ValueError(reason)


def page_words(pdf, page_number):
    xml = subprocess.run(
        ["pdftotext", "-f", str(page_number), "-l", str(page_number), "-bbox", str(pdf), "-"],
        check=True, capture_output=True,
    ).stdout
    page = ET.fromstring(xml).find(".//{*}page")
    size = [float(page.get(k)) for k in ("width", "height")]
    words = [(n.text, tuple(float(n.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")))
             for n in page.findall(".//{*}word")]
    return size, words


def evidence(pdf, quotes):
    page = 4
    size, words = page_words(pdf, page)
    checked(size == [612, 792], "Check print size")
    tokens = [v for v, _ in words]
    matches = {}
    for key in ("proposal", "defense"):
        target = quotes[key].split()
        starts = [i for i in range(len(tokens)) if tokens[i:i+len(target)] == target]
        checked(len(starts) == 1, f"Expected exactly one {key} on the print page")
        i = starts[0]
        indexes = [i, i + len(target)]
        lines = {}
        for token, rect in words[slice(*indexes)]:
            lines.setdefault(rect[1], []).append((token, rect))
        line_boxes = []
        for row in lines.values():
            x0, y0, x1, y1 = zip(*(rect for text, rect in row))
            line_boxes.append([min(x0), min(y0), max(x1), max(y1)])
        matches[key] = dict(word_indexes=indexes, line_boxes_points=line_boxes,
                            text_match_after_whitespace_normalization=True)

    # Preserve white space on all sides and check every intersecting word.
    left, top, width, height = (29, 716, 539, 50)
    right, bottom = left + width, top + height
    inside = []
    for i, (_, (x0, y0, x1, y1)) in enumerate(words):
        if x0 < right and x1 > left and y0 < bottom and y1 > top:
            checked(left < x0 and y0 > top and x1 < right and y1 < bottom, "Cut word")
            inside.append(i)
    checked(inside == list(range(*matches["proposal"]["word_indexes"])),
            "The crop must contain only the entire proposal")
    dpi = 432
    points = [left, top, width, height]
    pixels = [n * dpi // 72 for n in points]
    flags = [s for k, v in zip(("-x","-y","-W","-H"), pixels) for s in (k, str(v))]
    args = ["pdftoppm", "-f", str(page), "-l", str(page), "-singlefile",
            "-r", str(dpi), *flags, "-png", str(pdf)]
    png = subprocess.run(args, check=True, capture_output=True).stdout
    checked(png.startswith(b"\x89PNG\r\n\x1a\n"), "No PNG from Poppler")
    checked([int.from_bytes(png[i:i+4],"big") for i in (16,20)] == pixels[2:], "Wrong clip size")
    version = subprocess.run(["pdftoppm", "-v"], check=True, capture_output=True,
                             text=True).stderr.splitlines()[0]
    record = dict(page=page, size_points=size, dpi=dpi, crop_xywh_points=points,
                  crop_xywh_pixels=pixels, matches=matches, renderer=version,
                  image="proposal-print-p4.png", sha256=hashlib.sha256(png).hexdigest())
    return {"info":record, "png":base64.b64encode(png).decode("ascii")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    print(json.dumps(evidence(args.pdf, json.load(sys.stdin))))
