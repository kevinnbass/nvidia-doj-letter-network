"""Flatten a govinfo bill XML into one line per structural unit: path, XML source line, own text.
Usage: python3 -I -B flatten_bill.py <in.xml> <out.txt>
Own text = the unit's text excluding nested structural units (they get their own line)."""
import sys, re
from lxml import etree

STRUCT = {"section", "subsection", "paragraph", "subparagraph", "clause", "subclause", "item", "subitem", "title", "subtitle", "quoted-block"}


def own_text(el):
    parts = []
    if el.text:
        parts.append(el.text)
    for ch in el:
        tag = ch.tag if isinstance(ch.tag, str) else ""
        if tag in STRUCT:
            pass
        else:
            parts.append("".join(ch.itertext()))
        if ch.tail:
            parts.append(ch.tail)
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def path_of(el):
    ps = []
    cur = el
    while cur is not None:
        tag = cur.tag if isinstance(cur.tag, str) else ""
        if tag in STRUCT and tag != "quoted-block":
            enum = cur.find("enum")
            e = (enum.text or "").strip() if enum is not None else "?"
            if tag == "section":
                ps.append("sec." + e.rstrip("."))
            elif tag in ("title", "subtitle"):
                ps.append(tag + e)
            else:
                ps.append(e)
        if tag == "quoted-block":
            ps.append("[quoted]")
        cur = cur.getparent()
    return "".join(reversed(ps))


def main():
    src, out = sys.argv[1], sys.argv[2]
    tree = etree.parse(src)
    lines = []
    for el in tree.iter():
        tag = el.tag if isinstance(el.tag, str) else ""
        if tag in STRUCT and tag != "quoted-block":
            t = own_text(el)
            if t:
                lines.append(f"{path_of(el)}\tL{el.sourceline}\t{t}")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")


main()
