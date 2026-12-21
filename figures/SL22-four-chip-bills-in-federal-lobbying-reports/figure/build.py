"""Draw the comparison from the report lists and the original essay crop."""
import argparse
import csv
import io
import os
import sys
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import BILLS, CLIENTS, digest, load, record, require, table


# Color and type settings for the entire figure, measured at a 3000-pixel width.
PAPER, INK, BODY, MUTED = "#faf9f5", "#141413", "#4a4843", "#77736a"
RULE, MAT, ACCENT, EMPHASIS = "#e1dcd0", "#eeebe2", "#c96442", "#9a3e20"
FACES = {
    "head": ("newsreader", 650, 40),
    "big": ("newsreader", 650, 36),
    "plain": ("inter", 400, 14),
    "label": ("inter", 600, 14),
    "strong": ("inter", 700, 14),
}
WIDTH, LEFT, RIGHT, MIN_TYPE = 3000, 135, 2865, 70
SPAN = RIGHT - LEFT
PROOFS = (1200, 560, 430, 390)
COLUMNS = {"anthropic": (1300, 1965), "groups": (2180, 2845)}
BAR_WIDTH, BAR_HEIGHT, ROW_HEIGHT = 462, 34, 175
FEATURES = ["tnum"]


@lru_cache(maxsize=96)
def face(style, size):
    require(size >= MIN_TYPE, "Type below minimum")
    family, weight, optical = FACES[style]
    font = ImageFont.truetype(str(HERE / "fonts" / (family + ".woff2")), size)
    axes = [axis["name"].decode().lower() for axis in font.get_variation_axes()]
    require(set(axes) == {"weight", "optical size"}, "Unexpected font axes")
    font.set_variation_by_axes([{"weight": weight, "optical size": optical}[a] for a in axes])
    return font


def length(style, size, text):
    return face(style, size).getlength(text, features=FEATURES)


def wrap(value, style, start, minimum, width, max_lines):
    """Use natural word boundaries. Prefer balanced lines and keep full words intact."""
    if "\n" in value:
        lines = value.splitlines()
        require(0 < len(lines) <= max_lines, "Too many fixed lines")
        for size in range(start, minimum - 1, -2):
            if max(length(style, size, t) for t in lines) <= width:
                return size, lines
    else:
        words = value.split()
        require(0 < len(words) <= 60, "Unexpected copy length")
        for size in range(start, minimum - 1, -2):
            @lru_cache(maxsize=None)
            def span(a, b):
                return length(style, size, " ".join(words[a:b]))
            if span(0, len(words)) > max_lines * width + 3 * size:
                continue
            for count in range(1, max_lines + 1):
                best = None
                for cuts in combinations(range(1, len(words)), count-1):
                    edges = (0,) + cuts + (len(words),)
                    parts = tuple(zip(edges, edges[1:]))
                    lengths = [span(a, b) for a, b in parts]
                    if max(lengths) > width:
                        continue
                    penalty = sum((width - n) ** 2 for n in lengths)
                    penalty += sum(0.15 * width ** 2 for _, b in parts[:-1]
                                   if words[b-1].lower() in ("of", "the", "to", "a", "for"))
                    # Keep numbers with what they count and prepositions with their phrases.
                    penalty += sum(width ** 2 for _, b in parts[:-1]
                                   if words[b-1].isdecimal() or words[b-1].lower() == "as")
                    if best is None or penalty < best[0]:
                        best = (penalty, [" ".join(words[a:b]) for a, b in parts])
                if best is not None:
                    return size, best[1]
    raise ValueError("Copy exceeds available space " + value)


def mark_crop(png, essay):
    """Underline the request, keeping the original source pixels and line breaks."""
    image = Image.open(io.BytesIO(png)).convert("RGB")
    require(list(image.size) == essay["crop_px"][2:], "Crop dimensions")
    line_mask = Image.new("L", image.size, 0)
    pen = ImageDraw.Draw(line_mask)
    for left, right, y in essay["marks"]:
        pen.rectangle((left, y - 7, right, y + 1), fill=255)
    # Keep ink, including descenders, clear of all three marks.
    paper = ImageOps.grayscale(image).point(lambda p: 255 if p == 255 else 0)
    marks = Image.composite(line_mask, Image.new("L", image.size, 0), paper)
    image.paste(ACCENT, (0, 0, *image.size), marks)
    return image


def encode(image):
    stream = io.BytesIO()
    image.save(stream, format="PNG", compress_level=6)
    return stream.getvalue()


class Card:
    def __init__(self, tsv):
        fields = csv.DictReader(io.StringIO(tsv.decode()), delimiter="\t")
        self.values = {entry["id"]: entry["text"] for entry in fields}
        self.im = Image.new("RGB", (WIDTH, 3750), PAPER)
        self.draw = ImageDraw.Draw(self.im)
        self.elements = []

    def add(self, key, kind, value, ref, rect, color, size=0):
        x0, y0, x1, y1 = rect
        require(0 <= x0 <= x1 <= WIDTH and 0 <= y0 < y1 <= self.im.height,
                f"Clipped mark {key} {rect}")
        require(ref in self.values, "Missing record " + ref)
        for row in self.elements:
            name, _, _, _, l, t, r, b = row[:8]
            require(name != key, "Duplicate element " + key)
            require(min(r, x1) <= max(l, x0) or min(b, y1) <= max(t, y0),
                    f"Collision {name} {key}")
        self.elements.append((key, kind, value, ref, *rect, color, size))

    def text(self, ref, x, y, size, style="label", color=INK, align="left",
             value=None, key=None, tracking=0):
        """Place by visual centerline. Baselines match for all values in a row."""
        text = self.values[ref] if value is None else value
        font = face(style, size)
        parts = list(text) if tracking else [text]
        widths = [font.getlength(word, features=FEATURES) for word in parts]
        extent = sum(widths) + (len(parts) - 1) * tracking
        start = x - {"right": extent, "center": extent/2, "left": 0}[align]
        top = font.getbbox("H", anchor="ls")[1]
        baseline = round(y - top * .5)
        rects = []
        for word, width in zip(parts, widths):
            pos = (round(start), baseline)
            rects.append(self.draw.textbbox(pos, word, font, anchor="ls", features=FEATURES))
            self.draw.text(pos, word, color, font, anchor="ls", features=FEATURES)
            start += width + tracking
        rect = tuple(fn(r[i] for r in rects) for i, fn in enumerate((min, min, max, max)))
        self.add(key or ref, style, text, ref, rect, color, size)
        return rect

    def lines(self, ref, x, top, size, style, lines, line_height, color=INK):
        bottom = top
        for i, line in enumerate(lines):
            bottom = self.text(ref, x, top + i*line_height + round(size*.4), size, style,
                               color, value=line, key=f"{ref}.{i+1}")[3]
        return bottom

    def rule(self, y):
        self.draw.rectangle((LEFT, y, RIGHT - 1, y+3), fill=RULE)

    def masthead(self):
        v = self.values
        self.text("kicker", LEFT, 126, 72, color=MUTED, value=v["kicker"].upper(), tracking=7)
        self.text("period", RIGHT, 126, 72, color=MUTED, value=v["period"].upper(),
                  align="right", tracking=2)
        self.rule(211)
        size, lines = wrap(v["headline"], "head", 204, 144, SPAN-10, 2)
        return self.lines("headline", LEFT, 293, size, "head", lines, round(size*1.04))

    def total(self, top):
        v = self.values
        height = 332
        big = next(n for n in range(312, 218, -2) if length("big", n, v["fraction"]) < 1230)
        self.draw.rectangle((LEFT, top, LEFT+21, top+height), fill=ACCENT)
        fraction = self.text("fraction", LEFT+76, top+height//2, big, "big")
        x = max(fraction[2]+112, 1260)
        size, lines = wrap(v["unit"], "label", 98, 84, RIGHT-x, 3)
        step = round(size*1.18)
        self.lines("unit", x, top+height//2-round(size*.45)-(len(lines)-1)*step//2,
                   size, "label", lines, step, BODY)
        return top + height

    def comparison(self, top):
        v = self.values
        high = max(int(v[f"{bill}.{side}"]) for bill in BILLS for side in CLIENTS)
        require(high > 0, "Empty scale")
        self.text("measure", LEFT, top, 86, color=BODY)
        for side, (x, end) in COLUMNS.items():
            center = min((x+end)//2, RIGHT-round(length("label", 86, v[side])/2))
            self.text(side, center, top, 86, color=BODY, align="center")
        y = top + 82
        self.rule(y)
        for bill in BILLS:
            mid = y + ROW_HEIGHT//2
            self.text(bill, LEFT, mid, 92)
            for side, (x, end) in COLUMNS.items():
                key = bill+"."+side
                value = int(v[key])
                bar = round(BAR_WIDTH * value / high)
                rect = (x, mid-BAR_HEIGHT//2, x+bar, mid+BAR_HEIGHT//2)
                self.draw.rectangle((x, mid-3, x+BAR_WIDTH-1, mid+2), fill=RULE)
                if bar:
                    self.draw.rectangle((x, rect[1], x+bar-1, rect[3]-1), fill=BODY)
                self.add(key+".bar", "bar", str(value), key, rect, BODY)
                self.text(key, end, mid, 105, "strong", align="right")
            y += ROW_HEIGHT
            self.rule(y)
        mid = y + 105
        self.text("total", LEFT, mid, 96, "strong", color=EMPHASIS)
        for side, (_, end) in COLUMNS.items():
            self.text("total."+side, end, mid, 115, "strong", color=EMPHASIS, align="right")
        self.rule(y+210)
        return y+210

    def evidence(self, top, marked):
        v = self.values
        self.text("author", LEFT, top+45, 96, "strong")
        self.text("month", RIGHT, top+45, 83, "label", BODY, align="right")
        size, lines = wrap(v["quote"], "plain", 107, 94, SPAN-8, 3)
        bottom = self.lines("quote", LEFT, top+148, size, "plain", lines, round(size*1.21))
        width = SPAN
        pic = marked.resize((width, round(marked.height*width/marked.width)),
                            Image.Resampling.LANCZOS)
        y = bottom + 64
        self.draw.rectangle((LEFT-12, y-12, RIGHT+11, y+pic.height+11), fill=MAT)
        self.im.paste(pic, (LEFT, y))
        self.add("crop", "source", v["crop"], "crop", (LEFT, y, RIGHT, y+pic.height), ACCENT)
        self.text("citation", LEFT, y+pic.height+84, 74, "plain", BODY)
        return y+pic.height+160

    def foot(self, top):
        self.rule(top)
        self.text("qualification", LEFT, top+92, 80, "label", BODY)
        size, lines = wrap(self.values["source"], "plain", 76, 70, SPAN, 2)
        return self.lines("source", LEFT, top + 165, size, "plain", lines, size+17, MUTED)

    def draw_card(self, marked):
        title = self.masthead()
        big = self.total(title+94)
        chart = self.comparison(big+127)
        source = self.evidence(chart+90, marked)
        bottom = self.foot(source+5)
        height = max(3000, bottom + 102)
        require(height <= WIDTH * 1.25, "Canvas too tall")
        image = self.im.crop((0, 0, WIDTH, height))
        elements = table(self.elements, ("id", "kind", "text", "record_id", "left", "top",
                                         "right", "bottom", "color", "size_px"))
        return image, elements


def generate(proofs=True, root=HERE.parent):
    data, essay, crop = load(root)
    records = record(data, essay, crop, root)
    marked = mark_crop(crop, essay)
    image, elements = Card(records).draw_card(marked)
    output = {"record.tsv": records, "elements.tsv": elements, "essay_marked.png": encode(marked),
              "figure.png": encode(image)}
    if proofs:
        for width in PROOFS:
            height = round(image.height * width / image.width)
            small = image.resize((width, height), Image.Resampling.LANCZOS)
            output[f"figure_{width}.png"] = encode(small)
    return output


def write_files(files, directory):
    """Keep existing results intact. A stopped write can be retried with the same inputs."""
    directory.mkdir(parents=True, exist_ok=True)
    for name, blob in files.items():
        path = directory / name
        if path.exists():
            require(path.read_bytes() == blob, f"Different result at {path}. Choose a new folder.")
        else:
            if path.parent != directory:
                path.parent.mkdir(parents=True, exist_ok=True)
            pending = path.with_name(f".{path.name}.{os.getpid()}.part")
            with pending.open("xb") as fh:
                fh.write(blob)
                fh.flush()
                os.fsync(fh.fileno())
            pending.replace(path)
        require(path.read_bytes() == blob, "Output readback " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "out" / "four_bills")
    parser.add_argument("--proofs", action="store_true", help="Include smaller viewing copies")
    args = parser.parse_args()
    files = generate(args.proofs)
    write_files(files, args.out)
    for name, blob in files.items():
        print(digest(blob), name)


if __name__ == "__main__":
    main()
