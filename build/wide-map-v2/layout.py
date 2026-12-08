"""Where the entry's files are, in either of its two places, and how a name in a record cell finds its file.

The entry can stand alone (this file in build/; the figures, record/, sources/ and sources.tsv beside build/) or sit inside the
repository nvidia-doj-letter-network (this file in build/wide-map-v2/; the same files under figures/wide-map-v2/,
record/wide-map-v2/ and sources/wide-map-v2/). A record cell names a file in one of two ways:
  SRC:<source_id>     a saved page or filing, listed in sources.tsv (held here, or fetched by the reader to sources/fetched/<source_id>)
  record/inputs/...   a working table held in this entry
resolve(name) gives the file's place on disk; known(name) says whether the name is a listed source or a held file."""
import csv
import os
from pathlib import Path as _P

HERE = _P(__file__).resolve().parent
if HERE.name == "wide-map-v2":
    REPO = HERE.parent.parent
    FIG, REC, SRCDIR = REPO / "figures" / "wide-map-v2", REPO / "record" / "wide-map-v2", REPO / "sources" / "wide-map-v2"
    SOURCES_TSV = SRCDIR / "sources.tsv"
else:
    ROOT = HERE.parent
    FIG, REC, SRCDIR = ROOT, ROOT / "record", ROOT / "sources"
    SOURCES_TSV = ROOT / "sources.tsv"
with SOURCES_TSV.open(encoding="utf-8", newline="") as _fh:
    SRC = {r["source_id"]: r for r in csv.DictReader(_fh, delimiter="\t", quoting=csv.QUOTE_NONE)}


def resolve(name):
    name = os.fspath(name) if not isinstance(name, str) else name
    if name.startswith("SRC:"):
        sid = name[4:]
        held = SRC.get(sid, {}).get("held_at", "")
        return SRCDIR / held[len("sources/"):] if held else SRCDIR / "fetched" / sid
    if name.startswith("record/"):
        return REC / name[len("record/"):]
    return _P(name)


def known(name):
    if name.startswith("SRC:"):
        return name[4:] in SRC
    if name.startswith("record/"):
        return resolve(name).is_file()
    return False


class EP(os.PathLike):
    """A file named as a record cell names it: str() gives that name, opening it opens the file it stands for."""

    def __init__(self, name):
        self.name_ = name
        self.real = resolve(name)

    def __str__(self):
        return self.name_

    def __fspath__(self):
        return str(self.real)

    def read_text(self, *a, **k):
        return self.real.read_text(*a, **k)

    def open(self, *a, **k):
        return self.real.open(*a, **k)

    def exists(self):
        return self.real.exists()

    def is_file(self):
        return self.real.is_file()


def Path(*a):
    """pathlib.Path, except that a record cell's name (SRC:... or record/...) becomes the file it stands for."""
    if len(a) == 1 and isinstance(a[0], str) and (a[0].startswith("SRC:") or a[0].startswith("record/")):
        return resolve(a[0])
    if len(a) == 1 and isinstance(a[0], EP):
        return a[0].real
    return _P(*a)
