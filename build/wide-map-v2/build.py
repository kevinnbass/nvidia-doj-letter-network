#!/usr/bin/env python3
"""Draws the WIDE FLOW MAP, VERSION 2 from record.tsv, counts.json and headline.json.

Designed at the size it is read: the canvas is 1600 css px wide (rendered at 3.5x, 5600 px), so a font size here IS its size when the
image is shown 1600 wide, and no text is set below 13 px (the reader's floor; checked after rendering). Built on version 1's
build.py: its measuring, wrapping and layout checks are reused; the layout is new. Left to right: 1 the source
(Anthropic's own Series A and B pages); 2 the investors those pages name, each as a box holding the foundations, funds and lists a
record ties to them, and the three outside the rule (gray); 3 the bodies in five bands with every record line; 4 what they put out;
5 Public First Action (the one group Anthropic itself announced money for), the signers and the letter. Every name, number, date
and quotation comes from a row of record.tsv or counts.json; every text element is listed with its record ids in elements.tsv.
Run (from the entry's root): python3 -I -B build/build.py --rec <folder> --out <folder> [--mode main|de|whole] [--browser chrome|chromium]
  --rec: the folder holding record.tsv, counts.json and headline.json
  main (default): bands A-C with the letter -> <out>/figure.png (and figure_1600.png, the image as placed) ; de: bands D and E ->
  <out>/figure_de.png ; whole: bands A-E in one image -> <out>/figure_whole.png (too tall for X's 4096-pixel limit at the 13 px floor;
  not placed)
"""
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

import argparse  # noqa: E402
_ap = argparse.ArgumentParser()
_ap.add_argument("--rec", required=True)
_ap.add_argument("--out", required=True)
_ap.add_argument("--mode", default="main", choices=("whole", "main", "de"))
_ap.add_argument("--browser", default="chrome", choices=("chrome", "chromium"))
_a = _ap.parse_args()
HERE, MODE = Path(_a.rec), _a.mode
BANDS = {"whole": "ABCDE", "main": "ABC", "de": "DE"}[MODE]
OUT = Path(_a.out)
OUT.mkdir(parents=True, exist_ok=True)
STEM = {"whole": "figure_whole", "main": "figure", "de": "figure_de"}[MODE]
_lines = (HERE / "record.tsv").read_text(encoding="utf-8").splitlines()
_cols = _lines[0].split("\t")
ROWS = [dict(zip(_cols, l.split("\t"))) for l in _lines[1:] if l]
R = {r["id"]: r for r in ROWS}
CJ = json.loads((HERE / "counts.json").read_text(encoding="utf-8"))
CNT, TILE, OTHER, SG, ACTS, PFA = CJ["counts"], CJ["tiles"], CJ["other"], CJ["signer_group"], CJ["acts"], CJ["pfa"]
WH, LINES, BAND, NAMES, PIECES, SISTER, ADDED = CJ["whole"], CJ["lines"], CJ["bands"], CJ["names"], CJ["pieces"], CJ["sister"], CJ["added"]
ALL_LINES = {l_["id"]: l_ for l_ in CJ["all_lines"]}
SEARCHED = set(CJ["searched"])
SC = CJ["schmidt_cais"]
LINE = {l_["id"]: l_ for l_ in LINES}
HL = json.loads((HERE / "headline.json").read_text(encoding="utf-8")) if (HERE / "headline.json").exists() else None


def X(rid):
    return json.loads(R[rid]["extra"] or "{}")


# ------------------------------------------------------------------ look
W = 1600
PX_OUT = 5600
SCALE = PX_OUT / W
M = 16
FLOOR = 13.0
PAPER, INK, MUTED, PANEL, DARK, LIGHT = "#f6f3ec", "#1c1d1b", "#4f524a", "#e8e4d9", "#1b1c1b", "#d4d5cd"
ROUTE = {"moskovitz": "#e0601c", "tallinn": "#1f6fd1", "schmidt": "#008f72", "outside": "#8f8b80", "anthropic": "#1b1c1b"}
TINT = {"moskovitz": "#f7e2d6", "tallinn": "#dde7f6", "schmidt": "#d6efe8", "outside": "#ece9e1"}
TILEBG = "#efece4"
RECENT = "#b3122e"
OTHERWAY = "#6b4a1f"
ON_DARK, ON_DARK2 = "#f7f4ee", "#d4d5cd"
FONT = "Inter, 'Inter Display', 'Liberation Sans', Arial, sans-serif"
VFAM = {"cg": "moskovitz", "gv": "moskovitz", "opaf": "moskovitz", "ftx": "outside", "ledger": "tallinn", "sff": "tallinn", "schmidt": "schmidt",
        "fli": "outside", "fp": "outside"}


def lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


for fg, bg in ((INK, PAPER), (MUTED, PAPER), (INK, PANEL), (MUTED, PANEL), (ON_DARK, DARK), (ON_DARK2, DARK), (RECENT, PAPER),
               (RECENT, TILEBG), (MUTED, TILEBG), (OTHERWAY, TILEBG), (INK, TINT["moskovitz"]), (INK, TINT["tallinn"]), (INK, TINT["schmidt"]),
               (MUTED, TINT["moskovitz"]), (MUTED, TINT["tallinn"]), (MUTED, TINT["schmidt"]), (MUTED, TINT["outside"]), (MUTED, PAPER)):
    if contrast(fg, bg) < 4.5:
        sys.exit(f"contrast {fg} on {bg} is {contrast(fg, bg):.2f}, under 4.5")

AP = {1: "Jan.", 2: "Feb.", 3: "March", 4: "April", 5: "May", 6: "June", 7: "July", 8: "Aug.", 9: "Sept.", 10: "Oct.", 11: "Nov.", 12: "Dec."}
MON = {1: "January", 2: "February", 3: "March", 4: "April", 5: "May", 6: "June", 7: "July", 8: "August", 9: "September", 10: "October",
       11: "November", 12: "December"}


def apd(iso):
    d = dt.date.fromisoformat(iso)
    return f"{AP[d.month]} {d.day}, {d.year}"


def usd(n):
    return f"${int(n):,}"


def esc(s):
    return html.escape(s, quote=False)


def plural(n, w):
    return f"{n} {w}{'' if n == 1 else 's'}"


def years(a, b):
    return a[:4] if a[:4] == b[:4] else f"{a[:4]}-{b[:4]}"


ORD = {2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 6: "6th", 7: "7th"}
NUMW = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}

# ------------------------------------------------------------------ elements: every text drawn is registered with its record ids
STR = {}


def S(eid, kind, text, src):
    if eid in STR:
        sys.exit(f"duplicate element {eid}")
    if any(ch in text for ch in "“”’‘"):
        sys.exit(f"curly mark in {eid}")
    STR[eid] = (kind, text, src)


SIGNERS = sorted(SG, key=int)
NAME = {n: R[f"signer.{n}.name"]["value"] for n in SIGNERS}
TITLE = {n: R[f"signer.{n}.title"]["value"] for n in SIGNERS}
BODYN = {n: R[f"signer.{n}.body"]["value"] for n in SIGNERS}
N_SEARCHED = len(SEARCHED)
since_d = R["acts.since_date"]["value"]
DRAW_BODIES = [b for k in BANDS for b in BAND[k]]
SIGN_SIDE = any(k in BANDS for k in "AB")
VEH_ORDER = ["cg", "gv", "opaf", "fp", "ftx", "ledger", "sff", "fli", "schmidt"]
D_LINES = [l_ for l_ in LINES if l_["body"] in DRAW_BODIES]
VEHS = [v for v in VEH_ORDER if any(l_["veh"] == v for l_ in D_LINES)]
FAM_V = {"moskovitz": ["cg", "gv", "opaf"], "tallinn": ["ledger", "sff"], "schmidt": ["schmidt"]}
FAMS = [f for f in ("moskovitz", "tallinn", "schmidt") if any(v in VEHS for v in FAM_V[f])]
OUTS = [v for v in ("fp", "ftx", "fli") if v in VEHS]
GROUPS = []                      # the column of boxes, top to bottom: a family box or an outside node
for g in ("moskovitz", "fp", "ftx", "tallinn", "fli", "schmidt"):
    if g in FAMS or g in OUTS:
        GROUPS.append(g)
INV_KEY = {"moskovitz": "Dustin Moskovitz", "tallinn": "Jaan Tallinn", "schmidt": "Eric Schmidt"}
named_a, named_b = R["src.a.named"]["value"].split("; "), R["src.b.named"]["value"].split("; ")

# ---- header (the title and strip come from headline.py's headline.json once it exists)
S("kicker", "kicker", ("SECOND IMAGE · BANDS D AND E · " if MODE == "de" else "") + f"ANTHROPIC'S OWN FUNDING PAGES · {WH['n_inv_drawn']} INVESTORS' FOUNDATIONS AND FUNDS · {WH['n_bodies_drawn']} BODIES AND THEIR "
  f"RECORD LINES · WHAT THEY PUT OUT · THE {R['letter.date']['value'].upper()} LETTER", "src.*; count.whole.*; letter.date")
S("title", "title", (HL["title_de"] if MODE == "de" else HL["title"]) if HL else "TITLE TO BE SET BY headline.py", "headline.json")
S("subtitle", "subtitle", ("Left to right: Anthropic's own Series A and Series B pages; the investors they name, each with the foundations, funds "
  "and lists a record ties to them; the bodies of bands D and E, each with its largest record line or every record line; what they put out. The "
  "eight searched bodies, the signers' groups, RAND, CSET and the letter are on the first image.") if MODE == "de" else
  "Left to right: Anthropic's own Series A and Series B pages; the investors they name, each with the foundations, funds "
  f"and lists a record ties to them; {WH['n_bodies_drawn']} bodies in five bands, each with every record line from those funders (awarded, paid, "
  "disbursed, recommended: different kinds of record, never added); what the bodies put out; the group Anthropic itself announced money for, "
  f"and the letter with its {CNT['total']} signers as it prints them.", "src.*; veh.*; line.*; anth.pfa; letter.signers")
STRIP = (HL["strip_de"] if MODE == "de" else HL["strip"]) if HL else [["N", "", "C"] for _ in range(6)]
NSTRIP = len(STRIP)
if HL and MODE == "main":
    S("split.note", "split_note", HL["split_note"], "headline.json")
for i, (big, pre, cap) in enumerate(STRIP, 1):
    S(f"n{i}.big", "number", big, "headline.json")
    S(f"n{i}.cap", "number_caption", cap, "headline.json")
    if pre:
        S(f"n{i}.pre", "number_small", pre, "headline.json")
if HL and HL.get("nos") and MODE != "de":
    S("n.nos", "number_caption", HL["nos"], "headline.json")
HEADS = {1: "1 · THE SOURCE", 2: "2 · ITS INVESTORS AND THEIR FUNDS", 3: "3 · THE BODIES · EVERY RECORD LINE",
         4: "4 · WHAT THEY PUT OUT", 5: "5 · WHERE IT MEETS"}
for i, t in HEADS.items():
    if i == 5 and not SIGN_SIDE:
        continue
    S(f"col.{i}", "column_head", t, "src.*; veh.*; body.*; acts.*; letter.*")
S("col.4.note", "column_note", "Money totals are for all years and purposes and are tied to no act.", "foot.money (the readers' ruling C3)")

# ---- the source: Anthropic
S("anth.name", "node_dark", "Anthropic", "anth.page; src.a.sentence; src.b.sentence")
S("anth.own", "node_dark_head", "ITS OWN FUNDING PAGES", "anth.page; src.b.sentence")
S("anth.a.date", "node_dark_date", f"{R['anth.round']['value']}, published {R['anth.published']['value']}:", "anth.round; anth.published")
S("anth.a.q", "node_dark_q", f"\"{R['src.a.sentence']['value']}\"", "src.a.sentence")
S("anth.b.date", "node_dark_date", f"{R['src.b.round']['value']}, published {apd(R['src.b.published']['value'])}:", "src.b.round; src.b.published")
S("anth.b.q", "node_dark_q", f"\"{R['src.b.sentence']['value']}\"", "src.b.sentence")
S("anth.note", "node_dark_small", "Gray arrows: money invested in Anthropic, not money from it. The one dark line out of Anthropic is its own "
  "announced money.", "src.*; anth.pfa")

# ---- the investors and their foundations, funds and lists
ROLE = {}
for fam, nm in INV_KEY.items():
    parts = []
    for page, lst in (("A", named_a), ("B", named_b)):
        if lst and lst[0] == nm:
            parts.append(f"led the Series {page}")
        elif nm in lst:
            parts.append(f"took part in the Series {page}")
    ROLE[fam] = "; ".join(parts)
for fam in FAMS:
    S(f"inv.{fam}.name", "inv_name", INV_KEY[fam] + (" and Cari Tuna" if fam == "moskovitz" else ""), "src.a.named; veh.gv; veh.opaf.officers")
    S(f"inv.{fam}.role", "node_sub", (f"{INV_KEY[fam].split()[-1]} " if fam == "moskovitz" else "") + ROLE[fam], "src.a.sentence; src.b.sentence")
oth = []
for n in dict.fromkeys([n for n in named_a + named_b if n not in INV_KEY.values()]):
    pages = [p for p, lst in (("A", named_a), ("B", named_b)) if n in lst]
    led = n in (named_a[:1] + named_b[:1])
    tag = ("led the Series " if led else "Series ") + " and ".join(pages)
    oth.append(f"{n}{', CEO of FTX' if n == 'Sam Bankman-Fried' else ''} ({tag})")
S("inv.named.head", "node_name", "Also named on the two pages", "src.a.named; src.b.named")
S("inv.named.list", "node_sub", "; ".join(oth), "src.a.named; src.b.named; src.b.sentence")
S("inv.named.none", "node_tie", "No foundation or fund of theirs with money to a body here was found on the records read. "
  f"Tied to an investor, with no money to any body here: {R['veh.nomoney.whose']['value']}.", "veh.nomoney.whose; UPSTREAM rows")
VNAME = {"cg": R["veh.cg"]["value"], "gv": R["veh.gv"]["value"], "opaf": R["veh.opaf.name"]["value"], "ftx": R["veh.ftx.name"]["value"],
         "ledger": R["veh.ledger"]["value"], "sff": R["veh.sff"]["value"], "schmidt": R["veh.schmidt"]["value"], "fp": R["veh.fp.name"]["value"],
         "fli": R["veh.fli"]["value"]}
VPARTS = {}
for v in VEHS:
    S(f"veh.{v}.name", "veh_name", VNAME[v], f"veh.{v}" if v not in ("opaf", "ftx", "fp") else f"veh.{v}.name")
    parts = [f"veh.{v}.name"]
    if v == "cg":
        S("veh.cg.tie", "node_tie", f"{R['veh.cg.former']['value']}; serves Good Ventures \"{R['veh.cg']['extra']}\" (its about page); also directs "
          f"\"{R['veh.cg.others']['value']}\": its list does not say whose money each award is", "veh.cg.former; veh.cg; veh.cg.others")
        parts += ["veh.cg.tie"]
    elif v == "gv":
        S("veh.gv.tie", "node_tie", f"\"{R['veh.gv']['extra']}\" (Coefficient Giving's release)", "veh.gv")
        parts += ["veh.gv.tie"]
    elif v == "opaf":
        offs = R["veh.opaf.officers"]["value"]
        S("veh.opaf.tie", "node_tie", f"a {R['veh.opaf.kind']['value']}; its 2024 return names {offs.replace('; ', ' and ')}",
          "veh.opaf.officers; veh.opaf.kind")
        parts += ["veh.opaf.tie"]
    elif v == "ledger":
        S("veh.ledger.tie", "node_tie", f"{R['veh.ledger']['extra']}; last line {apd(R['veh.ledger.last']['value'])}", "veh.ledger; veh.ledger.last")
        parts += ["veh.ledger.tie"]
    elif v == "sff":
        S("veh.sff.tie", "node_tie", f"\"{R['veh.sff']['extra']}\"; its tables: \"{R['sff.warning']['value']}\"", "veh.sff; sff.warning")
        parts += ["veh.sff.tie"]
    elif v == "schmidt":
        S("veh.schmidt.tie", "node_tie", f"{R['veh.schmidt']['extra']} (its returns, 2022-2024)", "veh.schmidt")
        parts += ["veh.schmidt.tie"]
    elif v == "fli":
        S("veh.fli.out", "node_out", "OUTSIDE THE RULE", "veh.fli")
        S("veh.fli.tie", "node_tie", f"its own page: Jaan Tallinn \"{R['veh.fli.fivedir']['value']}\"; \"{R['veh.fli.buterin']['value']}\"",
          "veh.fli.fivedir; veh.fli.buterin")
        parts += ["veh.fli.out", "veh.fli.tie"]
    elif v == "fp":
        S("veh.fp.out", "node_out", "OUTSIDE THE RULE", "veh.fp.name")
        S("veh.fp.tie", "node_tie", "its payments that equal Tallinn's ledger lines are his (\"" + R["ledger.fp_legend"]["value"] + "\") and are counted "
          "once, on the ledger; these two name no donor", "ledger.fp_legend; UPSTREAM_checked Founders Pledge row")
        parts += ["veh.fp.out", "veh.fp.tie"]
    elif v == "ftx":
        S("veh.ftx.out", "node_out", "OUTSIDE THE RULE", "veh.ftx.reader")
        S("veh.ftx.tie", "node_tie", f"\"{R['veh.ftx.tie']['value']}\" (its own page, archived {apd(R['veh.ftx.captured']['value'])}); it "
          f"recommended grants in 2022, list last updated {R['veh.ftx.updated']['value']}; no payment shown; the fund collapsed; its page names no person",
          "veh.ftx.tie; veh.ftx.captured; veh.ftx.updated; veh.ftx.reader")
        parts += ["veh.ftx.out", "veh.ftx.tie"]
    VPARTS[v] = parts

# ---- the bodies and every record line
GENERAL = {"GENERAL SUPPORT", "General Support", "General support"}
SHORT = {b: (re.search(r"\(([A-Z]{3,5})\)$", NAMES[b]).group(1) if re.search(r"\(([A-Z]{3,5})\)$", NAMES[b]) else NAMES[b]) for b in NAMES}
SHORT["tarbell"] = "the Tarbell Fellowship"
PAYER = {"gv": "Good Ventures", "opaf": "the Action Fund", "schmidt": "Eric Schmidt's fund", "fp": "Founders Pledge"}


def line_texts(l_):
    """(e1, e2): e1 the amount and the record's own verb (and payer), e2 how many, when, purpose, payee, notes"""
    v, n, rows, nt_ = l_["veh"], l_["n"], l_["rows_detail"], l_["notes"]
    if v == "sff":
        yrs = sorted({r["date"][:4] for r in rows})
        e1 = ", ".join(f"{usd(sum(r['amount'] for r in rows if r['date'][:4] == y))} ({y})" for y in yrs) + " recommended"
    elif l_["other_cur"]:
        e1 = f"{usd(l_['drawn'])} and " + " and ".join(f"{'£' if k == 'GBP' else k + ' '}{v_:,}" for k, v_ in l_["other_cur"].items()) + f" {l_['verb']}"
    else:
        e1 = f"{usd(l_['drawn'])} {l_['verb']}" + (f" by {PAYER[v]}" if v in PAYER else "")
    if l_["id"] == "line.gv.hudson":
        e2 = (f"{plural(n, 'payment')}, July {l_['first'][:4]}-June {l_['last'][:4]}, every one \"{rows[0]['purpose']}\", the commission Hudson "
              f"housed (\"{R['hudson.fiscal']['value']}\", 2020 and 2022); in the year to June 2025 Good Ventures also paid New Venture Fund "
              f"{usd(R['hudson.nvf2025']['value'])} for it")
        return e1, e2
    if l_["id"] == "line.schmidt.fdd":
        pf_ = json.loads(R["pipe.schmidt.fdd"]["extra"])
        return e1, (f"{plural(n, 'payment')}, {years(l_['first'], l_['last'])}, every one for the \"{pf_['purpose']}\", a project "
                    f"\"{pf_['housed']}\" (its own site)")
    if l_["id"] == "line.fli.encode":
        return f"{e1}, {l_['first']}", "by the Future of Life Institute: outside the rule"
    if v == "ftx":
        frag = re.search(r"high skilled immigration, biosecurity, and pandemic prevention", rows[0]["purpose"])
        y, mth = l_["first"].split("-")
        return e1, f"by the FTX Future Fund, {MON[int(mth)]} {y}: \"{frag.group(0) if frag else ''}\"; outside the rule"
    s = ""
    nd = n - (1 if "draw" in nt_ else 0)
    cnt = (lambda w: "" if nd == 1 else f"{plural(nd, w)}, ")
    if v == "cg":
        s = f"{cnt('grant')}{years(l_['first'], l_['last'])}"
    elif v == "gv":
        s = f"{cnt('payment')}July {l_['first'][:4]}-June {l_['last'][:4]}"
    elif v in ("opaf", "fp", "schmidt"):
        s = f"{cnt('payment')}{years(l_['first'], l_['last'])}"
    elif v == "ledger":
        s = f"{plural(n, 'line')}, {years(l_['first'], l_['last'])}"
    elif v == "sff":
        s = "the fund's tables"
    pur = [p for p in l_["by_purpose"] if p not in GENERAL]
    if v == "cg" and n == 1 and pur:
        s += f": \"{pur[0]}\""
    elif v == "gv" and "walsh" in nt_:
        s += (f", to GEORGETOWN UNIVERSITY: {usd(nt_['walsh']['cset_named'])} marked for CSET and {usd(nt_['walsh']['amount'])} marked "
              f"\"{nt_['walsh']['purpose']}\"")
    elif v in ("gv", "opaf") and pur and len(l_["by_purpose"]) == 1 and not l_["restricted"]:
        s += f", every one \"{pur[0]}\""
    elif v == "opaf" and l_["sister"] and pur:
        s += ": " + ", ".join(f"\"{p}\"" for p in l_["by_purpose"])
    if l_["id"] == "line.cg.cais":
        pc = json.loads(R["pipe.cg.cais"]["extra"])
        s += f"; the last, {apd(pc['last_date'])}, {'an' if pc['last_title'][:1] in 'AEIOU' else 'a'} \"{pc['last_title']}\""
    if l_["id"] == "line.cg.fai":
        s += f"; the largest \"{R['fact.fai_largest']['value']}\""
    if "duplicate" in nt_:
        s += f"; a 7th record of the same date and amount ({usd(nt_['duplicate']['amount'])}) not added"
    if l_["via"] and "walsh" not in nt_ and l_["id"] != "line.ledger.fai":
        k = min(sum(l_["via"].values()), nd)
        who = next(iter(l_["via"])) if len(l_["via"]) == 1 else "other bodies"
        s += ("; to " if k == nd else f"; {k} to ") + who + (f", marked for {SHORT[l_['body']]}" if l_["via_marked"] else "")
    if "draw" in nt_:
        rr = [r for r in rows if r["restricted"]]
        s += f"; a {ORD[n]}, {usd(rr[0]['amount'])}, marked \"{rr[0]['purpose']}\": not counted"
    if "mixed" in nt_:
        s += f"; {usd(nt_['mixed'])} of it also for Training for Good"
    if l_["id"] == "line.ledger.fai" and "Lincoln Network" in [r["payee"] for r in rows]:
        s += f"; one, {usd(rows[[r['payee'] for r in rows].index('Lincoln Network')]['amount'])}, to Lincoln Network, the name the fund's 2024 table gives FAI's grantee"
    if l_["sister"]:
        s += f"; to its sister, {SISTER[l_['sister']][1]}"
    if "matching" in nt_:
        s += "; " + "; ".join(f"{usd(a)} of {y} a matching pledge" for y, a in nt_["matching"].items())
    if "same_money" in nt_:
        s += "; suspected the same money as the list's award of Nov. 27, 2024: not added"
    if l_["id"] == "line.opaf.ari":
        s += "; may be the same money as a list award: not added"
    if v == "fp":
        s += "; no donor named: outside the rule"
    return e1, s.lstrip("; ")


BODY_LINES = {}
for b in DRAW_BODIES:
    S(f"body.{b}.name", "group_name", NAMES[b] + (f" ({R[f'body.{b}.note']['value']})" if f"body.{b}.note" in R else ""),
      f"body.{b}" + (f"; body.{b}.note" if f"body.{b}.note" in R else ""))
    ls = sorted([l_ for l_ in D_LINES if l_["body"] == b], key=lambda l_: (VEH_ORDER.index(l_["veh"]), l_["sister"] or ""))
    BODY_LINES[b] = []
    for l_ in ls:
        e1, e2 = line_texts(l_)
        k = l_["id"].replace("line.", "")
        S(f"m.{k}.1", "money_out" if l_["outside"] else "money", e1, l_["id"])
        S(f"m.{k}.2", "money_sub", e2, l_["id"] + {"line.gv.hudson": "; hudson.fiscal; hudson.nvf2025", "line.schmidt.fdd": "; pipe.schmidt.fdd; csc2.housed",
                                                    "line.cg.cais": "; pipe.cg.cais", "line.cg.fai": "; fact.fai_largest"}.get(l_["id"], ""))
        BODY_LINES[b].append((l_["id"], f"m.{k}.1", f"m.{k}.2"))
for g, rid in (("dp", "none.dp"), ("tip", "none.tip")):
    if g in DRAW_BODIES:
        S(f"m.{g}.1", "money_none", "No money on record from the funders searched", rid)
if "dp" in DRAW_BODIES:
    dp_names = [x.split(" $")[0].strip() for x in R["none.dp"]["extra"].replace("Its own disclosures:", "").split(";")]
    S("m.dp.2", "money_sub", f"its own 2022 disclosure names {', '.join(dp_names)}", "none.dp")
    S("m.tip.2", "money_sub", "its donors are not public: its returns list them as \"RESTRICTED\"", "none.tip")
NOTE = {}
if "caisaf" in DRAW_BODIES:
    NOTE["caisaf"] = "the fund's 2024 figure is the ledger's three 2024 lines; none on Coefficient Giving's list"
    S("note.caisaf", "money_sub", NOTE["caisaf"], "caisaf.sff_same")
if "encode" in DRAW_BODIES:
    NOTE["encode"] = "the ledger's two lines are inside the fund's figures: never added"
    S("note.encode", "money_sub", NOTE["encode"], "encode.ledger_inside")
if "cnas" in DRAW_BODIES and WH["fontaine_on"]:
    NOTE["cnas"] = (f"A role, not money: Anthropic's own trust page (as of {X('role.fontaine')['as_of']}) names "
                    f"\"{R['role.fontaine']['value']}\" a trustee")
    S("note.cnas", "role_note", NOTE["cnas"], "role.fontaine; UPSTREAM_checked Fontaine row")
if "cset" in DRAW_BODIES:
    NOTE["cset"] = f"Georgetown's release, {X('cset.release')['date']}: \"{R['cset.release']['value']}\""
    S("note.cset", "money_sub", NOTE["cset"], "cset.release")
if "tarbell" in DRAW_BODIES:
    xt = X("tb.tfg")
    NOTE["tarbell"] = (f"also on the list: {usd(R['tb.tfg']['value'])} awarded to Training for Good, \"{xt['title']}\", {apd(xt['date'])}; "
                       "suspected the same money as Good Ventures' payments: not added")
    S("note.tarbell", "money_sub", NOTE["tarbell"], "tb.tfg")
for b in BAND["D"]:
    if b not in DRAW_BODIES:
        continue
    oth_l = [l_ for l_ in ALL_LINES.values() if l_["body"] == b and not l_.get("drawn_line") and not l_["outside"]]
    oth_t = [f"{usd(l_['drawn'])} {l_['verb']}" + (f" by {PAYER[l_['veh']]}" if l_["veh"] in PAYER else
                                                   {"ledger": " (ledger)", "sff": " (the fund)", "cg": ""}.get(l_["veh"], "")) for l_ in
             sorted(oth_l, key=lambda q: -q["drawn"])]
    for k_, a_ in ADDED.items():
        if a_["body"] == b and a_["record"] in ("GV_990PF", "SCHMIDT_990PF"):
            oth_t.append(f"{usd(a_['total'])} paid by {PAYER['gv' if a_['record'] == 'GV_990PF' else 'schmidt']}")
    if oth_t:
        NOTE[b] = "also: " + "; ".join(oth_t) + ". Each from its own record, never added."
        S(f"note.{b}", "money_sub", NOTE[b], f"line.*.{b} (not drawn); added.*.{b}")
for b in BAND["B"]:
    if b in DRAW_BODIES:
        S(f"tag.{b}", "tag", "not searched for acts; its staff signed the letter", f"body.{b}")
BAND_HEAD = {"A": f"A · THE {N_SEARCHED} BODIES SEARCHED FOR ACTS",
             "B": "B · THE OTHER GROUPS THE LETTER'S SIGNERS SIGN FOR",
             "C": "C · MONEY ON RECORD AND PIECES READ ON ONE RECORD EACH · NOT SEARCHED FOR ACTS",
             "D": "D · MONEY ON RECORD, NO ACT ON THE RECORDS READ · THE LARGEST RECORD LINE EACH",
             "E": "E · THE JOURNALISM ROUTE"}
for k in BANDS:
    S(f"band.{k}", "band_head", BAND_HEAD[k], "counts.json bands")

# ---- what they put out
ACT1 = {}
for b in BAND["A"]:
    if b not in DRAW_BODIES:
        continue
    pick = next((rid for rid in TILE[b] if "signed the letter" not in R[f"tile.{rid}"]["value"]), TILE[b][0])
    ACT1[b] = pick
    n, m = int(R[f"acts.n.{b}"]["value"]), int(R[f"acts.m.{b}"]["value"])
    S(f"tile.{b}.n", "tile_n", f"at least {n}", f"acts.n.{b}")
    S(f"tile.{b}.desc", "tile_head", f"dated act{'s' if n != 1 else ''} against China getting Nvidia's chips;", f"acts.n.{b}")
    S(f"tile.{b}.since", "tile_since", f"{m} since {since_d}", f"acts.m.{b}; acts.since_date")
    S(f"tile.{b}.0.date", "act_date", apd(X(f"tile.{pick}")["date"]), f"tile.{pick}")
    S(f"tile.{b}.0.label", "act_label", R[f"tile.{pick}"]["value"], f"tile.{pick}")
    if b in OTHER:
        S(f"tile.{b}.other", "tile_other_head", "THE OTHER WAY, ON ITS OWN SITE", "; ".join(f"other.{o}" for o in OTHER[b]))
        for j, o in enumerate(OTHER[b]):
            S(f"tile.{b}.o{j}.date", "act_date", apd(X(f"other.{o}")["date"]), f"other.{o}")
            S(f"tile.{b}.o{j}.label", "act_label", R[f"other.{o}"]["value"], f"other.{o}")
if "cset" in DRAW_BODIES:
    xa = X("act.cset")
    S("tile.cset.head", "tile_head2", "one act on one record read; CSET's site not searched", "act.cset")
    S("tile.cset.0.date", "act_date", xa["date"].replace("February", "Feb."), "act.cset")
    S("tile.cset.0.label", "act_label", f"Issue brief \"{xa['title']}\": \"relaxing export controls on advanced, U.S.-origin AI chips will make it "
      "easier for the PLA\"", "act.cset")
if "rand" in DRAW_BODIES:
    S("tile.rand.head", "tile_head2", "rand.org carries commentary both ways; not searched for acts and never counted among acts against",
      "act.rand.*; BODIES_checked rand")
    WAYW = {"vital": "FOR TIGHTER CONTROLS", "rent": "RENT, NOT SELL", "reversal": "FOR THE H20 REVERSAL"}
    for j, k_ in enumerate(WH["rand_order"]):
        xr = X(f"act.rand.{k_}")
        by = {"vital": "by RAND authors, first in The Wire China", "rent": "by a CNAS fellow and a RAND researcher",
              "reversal": "first in Foreign Policy"}[k_]
        S(f"tile.rand.{j}.date", "act_date", apd(xr["date"]), f"act.rand.{k_}")
        S(f"tile.rand.{j}.way", "way_tag", WAYW[k_], f"act.rand.{k_}")
        S(f"tile.rand.{j}.label", "act_label", f"\"{R[f'act.rand.{k_}']['value']}\" ({by})", f"act.rand.{k_}; rand.first_run")
for b in BAND["D"]:
    if b not in DRAW_BODIES:
        continue
    S(f"tile.{b}.head", "tag2", WH["d_word"][b], f"dword.{b}")
    if b in ("horizon", "epoch"):
        S(f"tile.{b}.words", "act_label", f"\"{R[f'words.{b}']['value']}\"", f"words.{b}")
if "cais" in DRAW_BODIES:
    xb = X("cais.bis")
    S("tile.cais.words", "act_label", f"the Action Fund's sister charity, no signer's group. Tallinn's ledger, {apd(xb['date'])}: "
      f"{usd(R['cais.bis']['value'])} \"{R['cais.bis']['source_words']}\"", "body.cais_sister; cais.bis")
if "tarbell" in DRAW_BODIES:
    xn, xm = X("tb.out.npr"), X("tb.out.mg")
    S("tb.head", "tile_head2", f"TARBELL'S OWN GRANTS, ANNOUNCED {apd(xn['date']).upper()}", "tb.out.npr; tb.out.mg")
    S("tb.npr.name", "group_name_small", xn["to"], "tb.out.npr")
    S("tb.npr.amt", "money", f"{usd(R['tb.out.npr']['value'])} announced", "tb.out.npr")
    S("tb.npr.q", "money_sub", f"\"{R['tb.out.npr']['source_words']}\"", "tb.out.npr")
    S("tb.mg.name", "group_name_small", f"{xm['to']}, a show \"{xm['with']}\"", "tb.out.mg")
    S("tb.mg.amt", "money", f"{usd(R['tb.out.mg']['value'])} announced", "tb.out.mg")
    S("tb.mg.q", "money_sub", f"\"{R['tb.out.mg']['source_words']}\"", "tb.out.mg")
    S("pc.n", "tile_n", f"at least {PIECES['n_saved']}", "pieces.n")
    S("pc.desc", "tile_head", f"pieces on the Huang story by current or recent past Tarbell fellows, {apd(PIECES['first'])} to "
      f"{apd(PIECES['last'])}, read at a saved page, at {PIECES['outlets_saved']} outlets:", "pieces.n; pieces.outlets")
    S("pc.outlets", "act_label", " · ".join(f"{o} {n}" for o, n in PIECES["by_outlet_saved"]), "pieces.n source_words")
    pub = PIECES["publication"][0]
    S("pc.more", "money_sub", f"{PIECES['n_head_only']} more rest on a headline only (not added). Tarbell's own publication, {pub[0]}, printed "
      f"\"{pub[1]}\" ({apd(pub[2])}).", "pieces.head_only; pieces.n")
    S("pc.not", "tag2", "A printed piece is not money to the outlet.", "JOURNALISM_checked note")
if "chinatalk" in DRAW_BODIES:
    S("tile.chinatalk.head", "tag2", "not searched for acts", "body.chinatalk")

# ---- Public First Action, the signers and the letter
if PFA and SIGN_SIDE:
    S("pfa.head", "column_head", "THE GROUP ANTHROPIC ITSELF ANNOUNCED MONEY FOR · NOT ON THE LETTER", "anth.pfa; letter.no_funder")
    S("pfa.name", "group_name", PFA["body"], "pfa.node; anth.pfa")
    S("pfa.money", "money", f"{usd(PFA['amount'])} announced", "pipe.anth.pfa")
    S("pfa.sub", "money_sub", f"by Anthropic, ${PFA['parts'][0] // 1_000_000} million on Feb. 12 and ${PFA['parts'][1] // 1_000_000} million on "
      f"July 21, 2026; its words: \"{PFA['limit']}\". No filing read shows it received.", "pipe.anth.pfa; anth.pfa; kevin.readme.pfa")
    S("pfa.role", "money_sub", f"its own releases: \"{PFA['founded']}\"", "pfa.founders")
    S("pfa.line", "line_label", f"{usd(PFA['amount'])} announced by Anthropic, {PFA['dates']}", "pipe.anth.pfa")
    for n in PFA["roles"]:
        S(f"role.{n}", "role_label", "co-founder", f"pfa.founders; signer.{n}.name")
    for n in SIGNERS:
        S(f"s.{n}.name", "signer_name", NAME[n], f"signer.{n}.name")
        S(f"s.{n}.title", "signer_title", TITLE[n] if SG[n] else f"{TITLE[n]}, {BODYN[n]}",
          f"signer.{n}.title" + ("" if SG[n] else f"; signer.{n}.body"))
    S("former.head", "column_head", "SIGN WITH A FORMER TITLE · NO GROUP", "count.signers.former")
    S("hub.kicker", "hub_kicker", "THE LETTER", "letter.date")
    S("hub.date", "hub_date", R["letter.date"]["value"], "letter.date")
    S("hub.ask", "hub", f"Asks the Justice Department \"{R['letter.ask']['value']}\"", "letter.ask")
    S("hub.n", "hub_n", str(CNT["total"]), "letter.signers")
    S("hub.n.cap", "hub", "signers", "letter.signers")
    S("hub.host", "hub", f"Posted on {R['letter.host']['value']}. It names no funder.", "letter.host; letter.no_funder")
    S("hub.caveat", "hub", f"Its own words: the department's investigations into the smuggling cases \"{R['letter.caveat']['value']}\"", "letter.caveat")

# ---- key and foot
KEYS = []
for fam, words, src in (("moskovitz", "Moskovitz and Tuna: Coefficient Giving, Good Ventures, the Open Philanthropy Action Fund", "veh.cg; veh.gv; veh.opaf.name"),
                        ("tallinn", "Tallinn: his ledger and the Survival and Flourishing Fund", "veh.ledger; veh.sff"),
                        ("schmidt", "Eric Schmidt's fund", "veh.schmidt")):
    if fam in FAMS:
        S(f"key.{fam}", "key", words, src)
        KEYS.append((f"key.{fam}", fam))
if "hudson" in DRAW_BODIES:
    S("key.h", "key", "money marked for a commission Hudson housed: counted both ways", "line.gv.hudson")
    KEYS.append(("key.h", "hud"))
S("key.o", "key", "outside the rule", "veh.fli; veh.fp.name; veh.ftx.name")
KEYS.append(("key.o", "out"))
S("key.inv", "key", "invested in Anthropic (money into it, not from it)", "src.a.sentence; src.b.sentence")
KEYS.append(("key.inv", "inv"))
if SIGN_SIDE:
    S("key.a", "key", "Anthropic's own announced money · co-founder (a role)", "pipe.anth.pfa; pfa.founders")
    S("key.dot", "key", "tied by record", "count.signers.core")
    S("key.ring", "key", "no such tie on the records searched, or no group", "count.signers.not_tied")
    KEYS += [("key.a", "anth"), ("key.dot", "dot"), ("key.ring", "ring")]
if "A" in BANDS:
    S("key.red", "key", f"dated {since_d} or later", "acts.since_date")
    KEYS.append(("key.red", "red"))
S("key.verbs", "key", "Verbs are the record's: awarded = Coefficient Giving's list; paid = a tax return (the payer named); disbursed = Tallinn's ledger; "
  "recommended = the Survival and Flourishing Fund's tables unless another fund is named. Every money line is drawn the same width.", "line.*")
KEYS.append(("key.verbs", "none"))
S("foot.req", "foot_bold", "An award to a body is not money to a person. The letter names no funder, and no record shows a funder asked for it. "
  "No money line is tied to an act.", "letter.no_funder")
S("foot.rule", "foot", "The rule. The investors are those Anthropic's own Series A and Series B pages name. A foundation, fund or list is drawn "
  "inside its investor's box when its own record ties it to that investor (the words are in its box); the Future of Life Institute, Founders "
  "Pledge and the FTX Future Fund are drawn outside, gray. An investment in Anthropic is not Anthropic's money. The one line from Anthropic itself "
  f"is the {usd(PFA['amount'])} it announced for Public First Action; Carson's and Stewart's dotted lines are their role as its co-founders, not "
  "money to them. A signer is tied when the group the letter prints beside the name has money on record from a funder inside the rule, or the "
  "signer co-founded the group Anthropic itself announced money for." + ("" if SIGN_SIDE else " Both are on the first image."),
  "src.*; veh.*; anth.pfa; pfa.founders")
S("foot.money", "foot", "Each amount is the body's whole on the one record named, for all years and purposes. Awarded: Coefficient Giving's list as "
  f"saved {R['index.saved']['value']}. Paid: a tax return's schedule of grants paid (Good Ventures' year runs July to June). Disbursed: Tallinn's own "
  f"ledger, last line {apd(R['veh.ledger.last']['value'])}. Recommended: the Survival and Flourishing Fund's 2024 and 2025 tables, the FTX Future "
  f"Fund's list (last updated {R['veh.ftx.updated']['value']}), the Future of Life Institute's grants page. Lines of one family are never added: "
  "the list's awards and Good Ventures' payments are partly the same money, and so are the ledger and the fund's tables. A payee named is the "
  "payee the record prints, marked for the body. Purposes: every Institute for Progress award is under "
  f"\"{R['fact.ifp_program']['value']}\".", "index.saved; veh.ledger.last; veh.ftx.updated; fact.ifp_program; line.*")
if MODE == "de":
    S("foot.search", "foot", "Bands D and E were not searched for acts. Band D's wording is the upstream reader's for each body: \"says so in its own "
      "words\" where the body's own page says it takes no policy positions or does no lobbying; \"not searched for acts\" elsewhere. The acts of the "
      "eight searched bodies, and the search behind them, are on the first image.", "dword.*; BODIES_checked")
else:
  S("foot.search", "foot", f"The acts: a written search of each band A body's own website, Oct. 1, 2023 to Dec. 5, 2026 (CFR and CNAS: analysis "
  f"sections only); every page naming Nvidia or its chips was read and an independent reader checked every act; {ACTS['reposts']} reposts are "
  "included, and the Nov. 18 letter is counted once for each body whose staff signed it. The search read ARI's file list and not the other seven "
  "bodies'; it did not open the PDFs on CNAS's, FAI's and GovAI's file hosts, or podcasts, video or social posts. Each number is a floor from an "
  f"uneven search, not a ranking; not counted: {ACTS['weaker']} weaker items and {ACTS['gain']} \"U.S. buyers first\" items. Bands B to E were not "
  "searched. Two act pages name the funder, both CNAS's: "
  f"\"{R['fact.cnas_ack']['value']}\" (Oct. 24, 2023) and \"{R['fact.cnas_ack2']['value']}\" ({apd(X('fact.cnas_ack2')['date'])}).",
  "search.*; acts.reposts; acts.weaker; acts.gain; fact.cnas_ack; fact.cnas_ack2")
if "tarbell" in DRAW_BODIES:
  S("foot.pieces", "foot", "The pieces: distinct pieces in the Tarbell overlap table marked as on the Huang story, by a current or recent past "
  "fellow, whose row names a saved page; a translation, a copy and a second writer's row of one piece are counted once. An outlet that printed a "
  "piece is not thereby funded; the only money to an outlet drawn is Tarbell's own grant to NPR's team and to Machine Gods.",
  "pieces.n; tb.out.npr; tb.out.mg")
S("foot.src", "foot", "Sources: Anthropic's Series A and Series B pages and its pages of Feb. 12 and July 21, 2026; Coefficient Giving's release, "
  "about page and grant list as saved Nov. 25, 2026; the tax returns of Good Ventures, the Schmidt fund, the Open Philanthropy Action Fund and "
  "Founders Pledge; Jaan Tallinn's published ledger; the Survival and Flourishing Fund's tables; the FTX Future Fund's page as archived; the Future "
  "of Life Institute's pages; Georgetown's CSET release; rand.org; the bodies' own pages; Tarbell's launch post of Oct. 5, 2026 and the Tarbell "
  "overlap table; Public First Action's releases; the letter as posted on ari.us. Built Dec. 8, 2026, from three checked records and the "
  "upstream research as its independent reader corrected it.", "src.*; veh.*; line.*; letter.address")

SIZES = {"kicker": (13, 700), "title": (27, 800), "subtitle": (14.5, 400), "number": (30, 800), "number_small": (13, 700),
         "number_caption": (13, 400), "column_head": (13, 700), "column_note": (13, 700), "band_head": (13, 700), "node_dark": (22, 800),
         "node_dark_head": (13, 700), "node_dark_date": (13, 700), "node_dark_q": (13, 400), "node_dark_small": (13, 400), "inv_name": (16, 800),
         "node_name": (14, 700), "veh_name": (14, 700), "node_sub": (13, 400), "node_tie": (13, 400), "node_out": (13, 700), "arrow_label": (13, 700),
         "group_name": (14.5, 700), "group_name_small": (13.5, 700), "money": (13.5, 800), "money_out": (13.5, 700), "money_none": (13.5, 700),
         "money_sub": (13, 400), "role_note": (13, 400), "tag": (13, 700), "tag2": (13, 700), "tile_n": (16, 800), "tile_head": (13, 700),
         "tile_since": (13, 700), "tile_head2": (13, 700), "act_date": (13, 700), "act_label": (13, 400), "tile_other_head": (13, 700),
         "way_tag": (13, 700), "signer_name": (14, 700), "signer_title": (13, 400), "hub_kicker": (13, 700), "hub_date": (20, 800),
         "hub": (13.5, 400), "hub_n": (34, 800), "key": (13, 400), "foot": (13, 400), "foot_bold": (15, 700), "line_label": (13, 700),
         "role_label": (13, 700), "split_note": (14, 700)}
for k_, (s_, _) in SIZES.items():
    if s_ < FLOOR:
        sys.exit(f"size {k_} {s_} is under the floor {FLOOR}")


def size_of(eid):
    return SIZES[STR[eid][0]]


# ------------------------------------------------------------------ measuring (in the browser, the faces used)
MEAS = {}


def need_all():
    for eid, (kind, text, _) in STR.items():
        s, w_ = size_of(eid)
        for t in text.split(" "):
            MEAS.setdefault((t, s, w_), None)
        MEAS.setdefault(("x x", s, w_), None)
        MEAS.setdefault(("xx", s, w_), None)
        MEAS.setdefault((text, s, w_), None)


def measure(page):
    keys = [k for k, v in MEAS.items() if v is None]
    js = """(items) => { const s = document.createElementNS('http://www.w3.org/2000/svg','svg'); document.body.appendChild(s);
      const out = []; for (const [t, sz, wt] of items) { const e = document.createElementNS('http://www.w3.org/2000/svg','text');
      e.setAttribute('font-size', sz); e.setAttribute('font-weight', wt); e.setAttribute('font-family', %s);
      e.setAttribute('xml:space','preserve'); e.textContent = t; s.appendChild(e); out.push(e.getComputedTextLength()); e.remove(); } return out; }""" % json.dumps(FONT)
    vals = page.evaluate(js, [[t, s, w] for t, s, w in keys])
    for k, v in zip(keys, vals):
        MEAS[k] = v


def width(text, size, weight=400):
    if MEAS.get((text, size, weight)) is not None:
        return MEAS[(text, size, weight)]
    space = MEAS[("x x", size, weight)] - MEAS[("xx", size, weight)]
    ws = text.split(" ")
    return sum(MEAS[(w_, size, weight)] for w_ in ws) + space * (len(ws) - 1)


def wrap(text, size, weight, maxw, first_w=None):
    out, cur = [], ""
    lim = first_w if first_w is not None else maxw
    for w_ in text.split(" "):
        t = (cur + " " + w_).strip()
        if not cur and not out and first_w is not None and width(w_, size, weight) * 1.01 > first_w:
            out.append("")
            lim = maxw
            cur = w_
            continue
        if not cur or width(t, size, weight) * 1.01 <= lim:
            cur = t
        else:
            out.append(cur)
            cur = w_
            lim = maxw
    if cur:
        out.append(cur)
    return out


def wid(eid):
    return width(STR[eid][1], *size_of(eid))


def lines_of(eid, maxw, first_w=None):
    return wrap(STR[eid][1], *size_of(eid), maxw, first_w)


def lh_of(eid):
    return round(size_of(eid)[0] * 1.3, 1)


def hgt(eid, maxw):
    return len(lines_of(eid, maxw)) * lh_of(eid)


# ------------------------------------------------------------------ drawing primitives
SV, BACK, MID, E = [], [], [], []


def text(eid, x, y, maxw=None, fill=INK, anchor="start", spacing=None, lh=None, first_w=None, x_rest=None):
    kind, s_, src = STR[eid]
    size, weight = size_of(eid)
    lines = wrap(s_, size, weight, maxw, first_w) if maxw else [s_]
    lh = lh or lh_of(eid)
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    xr = x if x_rest is None else x_rest
    sp, dy = [], 0
    for i, l_ in enumerate(lines):
        if i == 0 and l_ == "":
            dy = lh
            continue
        sp.append(f'<tspan x="{(x if i == 0 else xr):.1f}" dy="{dy if (sp or i) else 0}">{esc(l_)}</tspan>')
        dy = lh
    SV.append(f'<text data-el="{eid}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
              f'text-anchor="{anchor}"{ls}>{"".join(sp)}</text>')
    E.append(dict(id=eid, kind=kind, text=s_, source=src))
    return y + (len(lines) - 1) * lh, lines


def curve(x0, y0, x1, y1, w_, col, op=1.0, dash="", layer=None, marker="", cls="", lin=""):
    mx = (x0 + x1) / 2
    d = f' stroke-dasharray="{dash}"' if dash else ""
    mk = f' marker-end="url(#{marker})"' if marker else ""
    c = f' data-line="{cls}"' if cls else ""
    li = f' data-pipe="{lin}"' if lin else ""
    (layer if layer is not None else BACK).append(
        f'<path d="M{x0:.1f},{y0:.1f} C{mx:.1f},{y0:.1f} {mx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}" fill="none" stroke="{col}" '
        f'stroke-width="{w_:.1f}" stroke-opacity="{op}"{d}{mk}{c}{li}/>')


def path(d, w_, col, dash="", layer=None, cls="", lin=""):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    c = f' data-line="{cls}"' if cls else ""
    li = f' data-pipe="{lin}"' if lin else ""
    (layer if layer is not None else MID).append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w_}"{ds}{c}{li} stroke-linecap="round"/>')


def rect(x, y, w_, h_, fill, rx=6, stroke=None, dash=None, sw=1.2, node=""):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    nd = f' data-node="{node}"' if node else ""
    SV.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w_:.1f}" height="{h_:.1f}" rx="{rx}" fill="{fill}"{st}{ds}{nd}/>')


# columns (css px = display px at 1600 wide)
XA0, XA1 = M, M + 164
XC0, XC1 = M + 200, M + 430
XD0, XD1 = M + 500, M + 944
XE0, XE1 = M + 952, (M + 1214) if SIGN_SIDE else (W - M)
XF0, XF1 = M + 1238, M + 1392
XG0, XG1 = M + 1404, W - M
PAD = 9
MIND = 12
GAPL = 6
PGAP = 40


def flow_lines(e1, e2, maxw):
    w1 = wid(e1)
    return lines_of(e2, maxw - MIND, first_w=maxw - w1 - GAPL)


def flow_h(e1, e2, maxw):
    ls = flow_lines(e1, e2, maxw)
    return max(lh_of(e1), lh_of(e2)) + (len(ls) - 1) * lh_of(e2)


def draw_flow(e1, e2, x, y, maxw, fill1=INK, fill2=MUTED):
    text(e1, x, y, fill=fill1)
    w1 = wid(e1)
    y2, _ = text(e2, x + w1 + GAPL, y, maxw=maxw - MIND, first_w=maxw - w1 - GAPL, fill=fill2, x_rest=x + MIND)
    return y2


def tile_heights(b, k, EWr, wide_tile):
    """height of the column-4 tile of body b for a tile text width EWr"""
    if k == "A":
        th = PAD + flow_h(f"tile.{b}.n", f"tile.{b}.desc", EWr) + lh_of(f"tile.{b}.since") + 4 + flow_h(f"tile.{b}.0.date", f"tile.{b}.0.label", EWr)
        if b in OTHER:
            th += 5 + hgt(f"tile.{b}.other", EWr) + sum(flow_h(f"tile.{b}.o{j}.date", f"tile.{b}.o{j}.label", EWr) + 2 for j in range(len(OTHER[b])))
        return th + PAD, None
    if b == "cset":
        return PAD + hgt("tile.cset.head", EWr) + 4 + flow_h("tile.cset.0.date", "tile.cset.0.label", EWr) + PAD, None
    if b == "rand":
        return PAD + hgt("tile.rand.head", EWr) + sum(4 + 17 + flow_h(f"tile.rand.{j}.date", f"tile.rand.{j}.label", EWr) for j in range(3)) + PAD, None
    if k == "D":
        return PAD + hgt(f"tile.{b}.head", EWr) + (4 + hgt(f"tile.{b}.words", EWr) if f"tile.{b}.words" in STR else 0) + PAD, None
    if b == "tarbell":
        GBW = 250 if wide_tile else EWr + 2 * PAD - PGAP
        gbs = []
        for nm_, q_ in (("tb.npr.name", "tb.npr.q"), ("tb.mg.name", "tb.mg.q")):
            gbs.append(PAD + hgt(nm_, GBW - 2 * PAD) + 4 + 17 + hgt(q_, GBW - 2 * PAD) + PAD)
        PCW = (EWr + 2 * PAD - PGAP - GBW - 16 - 2 * PAD) if wide_tile else EWr
        pc = PAD + flow_h("pc.n", "pc.desc", PCW) + 4 + hgt("pc.outlets", PCW) + 4 + hgt("pc.more", PCW) + 2 + hgt("pc.not", PCW) + PAD
        gtot = hgt("tb.head", GBW) + 8 + sum(gbs) + 8 * (len(gbs) - 1)
        th = max(gtot, pc) if wide_tile else gtot + 12 + pc
        return th, dict(gb=gbs, pc=pc, GBW=GBW, PCW=PCW, gtot=gtot)
    return PAD + 14 + PAD, None


def build():
    SV.clear(), BACK.clear(), MID.clear(), E.clear()
    IW = W - 2 * M
    y = M + 16
    text("kicker", M, y, fill=MUTED)
    yt, _ = text("title", M, y + 36, maxw=IW, lh=33)
    ys, _ = text("subtitle", M, yt + 27, maxw=IW, lh=19, fill=MUTED)
    # ---- the count strip: six cells, captions sized to their text
    y = ys + 58
    bws = {i: max(wid(f"n{i}.big"), wid(f"n{i}.pre") if f"n{i}.pre" in STR else 0) for i in range(1, NSTRIP + 1)}
    caplen = {i: len(STR[f"n{i}.cap"][1]) for i in range(1, NSTRIP + 1)}
    avail = IW - sum(bws.values()) - NSTRIP * 8 - (NSTRIP - 1) * 22
    capw = {i: max(120, avail * caplen[i] / sum(caplen.values())) for i in range(1, NSTRIP + 1)}
    x = M
    strip_bottom = y
    for i in range(1, NSTRIP + 1):
        if f"n{i}.pre" in STR:
            text(f"n{i}.pre", x, y - 26, fill=MUTED)
        text(f"n{i}.big", x, y + 4, fill=INK)
        yc, _ = text(f"n{i}.cap", x + bws[i] + 8, y - 13, maxw=capw[i], lh=16.9, fill=MUTED)
        strip_bottom = max(strip_bottom, yc, y + 4)
        if i > 1:
            SV.append(f'<line x1="{x - 11:.1f}" y1="{y - 32}" x2="{x - 11:.1f}" y2="{y + 8}" stroke="{LIGHT}" stroke-width="1.5"/>')
        x += bws[i] + 8 + capw[i] + 22
    if "n.nos" in STR:
        text("n.nos", M, strip_bottom + 22, fill=MUTED)
        strip_bottom += 22
    CH_Y = strip_bottom + 44
    if PFA and SIGN_SIDE:
        text("pfa.line", XD0, CH_Y - 6, fill=INK)
    top = CH_Y + 30
    heads = {1: (XA0, XC0 - XA0 - 8), 2: (XC0, XD0 - XC0 - 8), 3: (XD0, XE0 - XD0 - 8), 4: (XE0, XE1 - XE0), 5: (XF0, XG1 - XF0)}
    hb = top
    for i, (hx, hw) in heads.items():
        if i == 5 and not SIGN_SIDE:
            continue
        yh_, _ = text(f"col.{i}", hx, top, fill=MUTED, maxw=hw)
        hb = max(hb, yh_)
    yn, _ = text("col.4.note", XE0, hb + 19, maxw=XE1 - XE0, fill=INK)
    y0 = max(yn, hb) + 20

    DW = XD1 - XD0 - 2 * PAD
    WIDE = XE1 - XD0 - 2 * PAD
    ROW, BANDY = {}, {}
    SPOS, PFA_BOX = {}, None
    right_bottom = y0
    signers_bottom, hy0, hh, HW, TWs, former_head_y = 0, 0, 0, 0, 0, 0
    y = y0
    for k in BANDS:
        if k in "CDE" and SIGN_SIDE and not SPOS:
            pass
        BANDY[k] = y + 12
        y += 22
        for b in BAND[k]:
            land = []
            wide = k == "B"
            mw = WIDE if wide else DW
            h = PAD + hgt(f"body.{b}.name", mw) + 1
            for lid, e1, e2 in BODY_LINES[b]:
                h += 4
                land.append((lid, h - 14 + 14, e1, e2))
                h += flow_h(e1, e2, mw)
            if b in ("dp", "tip"):
                h += 4
                land.append((None, h, f"m.{b}.1", f"m.{b}.2"))
                h += flow_h(f"m.{b}.1", f"m.{b}.2", mw)
            if f"note.{b}" in STR:
                h += 5 + hgt(f"note.{b}", mw)
            hbox = h + PAD
            tx1 = XE1
            if k in "CDE" and (not SIGN_SIDE or y > right_bottom + 12):
                tx1 = XG1
            th, extra = (0, None) if wide else tile_heights(b, k, tx1 - XE0 - 2 * PAD, tx1 == XG1 and b == "tarbell")
            hh_ = max(hbox, th)
            ROW[b] = dict(y0=y, y1=y + hh_, land=[(lid, y + o, e1, e2) for lid, o, e1, e2 in land], kind=k, hbox=hbox, wide=wide, tx1=tx1,
                          extra=extra)
            y += hh_ + 6
        y += 10
        if k == "C" and "split.note" in STR:
            SPLIT_Y = y + 8
            y += 26
        if k == "B" and SIGN_SIDE:
            # ---- the right column, now that the signers' groups are placed: Public First Action, the signers, the letter
            PWi = XG1 - XF0 - 2 * PAD
            ph = PAD + 16 + 4 + flow_h("pfa.money", "pfa.sub", PWi) + 4 + hgt("pfa.role", PWi) + PAD
            hy_ = y0 + 2
            ph_head = hgt("pfa.head", XG1 - XF0)
            PFA_BOX = dict(x0=XF0, x1=XG1, y0=hy_ + ph_head + 4, y1=hy_ + ph_head + 4 + ph, head_y=hy_ + 8)
            TWs = XF1 - XF0 - 18
            sh = {n: 18 + hgt(f"s.{n}.title", TWs) + (lh_of(f"role.{n}") if PFA and n in PFA["roles"] else 0) + 12 for n in SIGNERS}
            role_only = [n for n in SIGNERS if SG[n] is None and PFA and n in PFA["roles"]]
            others_f = [n for n in SIGNERS if SG[n] is None and n not in role_only]
            prev = PFA_BOX["y1"] + 30
            for n in role_only:
                SPOS[n] = prev + 14
                prev += sh[n]
            for kk in "AB":
                for bb in BAND[kk]:
                    ss = [n for n in SIGNERS if SG[n] == bb]
                    if not ss or bb not in ROW:
                        continue
                    cy = (ROW[bb]["y0"] + ROW[bb]["y1"]) / 2
                    start = max(prev, cy - sum(sh[n] for n in ss) / 2)
                    yy_ = start
                    for n in ss:
                        SPOS[n] = yy_ + 14
                        yy_ += sh[n]
                    prev = yy_
            former_head_y = prev + 16
            prev = former_head_y + hgt("former.head", XF1 - XF0) - 4
            for n in others_f:
                SPOS[n] = prev + 14
                prev += sh[n]
            signers_bottom = prev
            HW = XG1 - XG0 - 24
            hh = 24 + 26 + hgt("hub.ask", HW) + 14 + 40 + 6 + hgt("hub.host", HW) + 8 + hgt("hub.caveat", HW) + 18
            hcy = (min(SPOS.values()) + max(SPOS.values())) / 2
            hy0 = max(PFA_BOX["y1"] + 40, hcy - hh / 2)
            right_bottom = max(signers_bottom, hy0 + hh)
    rows_bottom = y - 16
    split_y = locals().get("SPLIT_Y")

    # ---- the investor boxes and outside nodes: each centered on its pipes' landings, in order, without overlap
    land = {}
    for b in DRAW_BODIES:
        for lid, ly, e1, e2 in ROW[b]["land"]:
            if lid:
                land[lid] = ly + 7
    SW = XC1 - XC0 - 2 * PAD - 12
    G = {}
    for g in GROUPS:
        if g in FAMS:
            vs = [v for v in FAM_V[g] if v in VEHS]
            subs = {}
            hcur = PAD + hgt(f"inv.{g}.name", XC1 - XC0 - 2 * PAD - 4) + hgt(f"inv.{g}.role", XC1 - XC0 - 2 * PAD - 4) + 6
            for v in vs:
                sh_ = 7 + sum(hgt(p_, SW) for p_ in VPARTS[v]) + 6
                subs[v] = (hcur, hcur + sh_)
                hcur += sh_ + 6
            hgrp = hcur - 6 + PAD
        else:
            vs = [g]
            hgrp = PAD + sum(hgt(p_, SW) + 1 for p_ in VPARTS[g]) + PAD
            subs = {g: (0, hgrp)}
        tg = [land[l_["id"]] for l_ in D_LINES if l_["veh"] in vs and l_["id"] in land]
        G[g] = dict(h=hgrp, subs=subs, vs=vs, want=sum(tg) / len(tg))
    prevb = y0 - 14
    for g in GROUPS:                       # stacked from the top of the map, in the order of the families' pipes (the eye starts top left)
        gy0 = prevb + 14
        G[g]["y0"], G[g]["y1"] = gy0, gy0 + G[g]["h"]
        prevb = G[g]["y1"]
    NW = XC1 - XC0 - 2 * PAD
    nh = PAD + hgt("inv.named.head", NW) + hgt("inv.named.list", NW) + 5 + hgt("inv.named.none", NW) + PAD
    named = dict(y0=prevb + 26, y1=prevb + 26 + nh)
    over = named["y1"] - rows_bottom
    if over > 0:                                  # pull the stack up, keeping order and gaps, never above the map's top
        idx = len(GROUPS) - 1
        while over > 0 and idx >= 0:
            g = GROUPS[idx]
            floor_ = (G[GROUPS[idx - 1]]["y1"] + 14) if idx else y0
            mv = min(over, max(0, G[g]["y0"] - floor_))
            for g2 in GROUPS[idx:]:
                G[g2]["y0"] -= mv
                G[g2]["y1"] -= mv
            named["y0"] -= mv
            named["y1"] -= mv
            over -= mv
            idx -= 1
    VPOS = {}
    for g in GROUPS:
        for v, (a, b_) in G[g]["subs"].items():
            VPOS[v] = (G[g]["y0"] + a, G[g]["y0"] + b_)
    AW = XA1 - XA0 - 2 * PAD
    ah = 14 + 26 + hgt("anth.own", AW) + 10 + hgt("anth.a.date", AW) + hgt("anth.a.q", AW) + 12 + hgt("anth.b.date", AW) + hgt("anth.b.q", AW) + \
        12 + hgt("anth.note", AW) + 16
    acy = (G[GROUPS[0]]["y0"] + named["y1"]) / 2
    ay0 = max(y0 + 10, acy - ah / 2)
    map_bottom = max(rows_bottom, signers_bottom, named["y1"], ay0 + ah, hy0 + hh)
    return dict(y0=y0, CH_Y=CH_Y, DW=DW, WIDE=WIDE, ROW=ROW, BANDY=BANDY, rows_bottom=rows_bottom, SPOS=SPOS,
                former_head_y=former_head_y, land=land, G=G, VPOS=VPOS, named=named, ay0=ay0, ah=ah, AW=AW, hy0=hy0, hh=hh, HW=HW, TWs=TWs,
                map_bottom=map_bottom, PFA_BOX=PFA_BOX, SW=SW, NW=NW, split_y=split_y)


def draw(L):
    ROW, G, VPOS, SPOS, land = L["ROW"], L["G"], L["VPOS"], L["SPOS"], L["land"]
    DW, WIDE, AW, SW, NW = L["DW"], L["WIDE"], L["AW"], L["SW"], L["NW"]
    SV.insert(0, '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse" '
                 f'markerUnits="strokeWidth"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker></defs>')
    # ======== Anthropic
    ay0, ah = L["ay0"], L["ah"]
    rect(XA0, ay0, XA1 - XA0, ah, DARK, rx=8, node="anthropic")
    ya, _ = text("anth.name", XA0 + PAD, ay0 + 30, fill=ON_DARK)
    ya, _ = text("anth.own", XA0 + PAD, ya + 22, maxw=AW, fill=ON_DARK2)
    ya, _ = text("anth.a.date", XA0 + PAD, ya + 24, maxw=AW, fill=ON_DARK)
    ya, _ = text("anth.a.q", XA0 + PAD, ya + 17, maxw=AW, fill=ON_DARK2)
    ya, _ = text("anth.b.date", XA0 + PAD, ya + 29, maxw=AW, fill=ON_DARK)
    ya, _ = text("anth.b.q", XA0 + PAD, ya + 17, maxw=AW, fill=ON_DARK2)
    text("anth.note", XA0 + PAD, ya + 29, maxw=AW, fill=ON_DARK2)
    # ======== the investor boxes (each holding its foundations, funds and lists), the outside nodes, and the named box
    keys = [g for g in GROUPS if g in FAMS] + ["named"]
    for g in GROUPS + ["named"]:
        if g == "named":
            nb = L["named"]
            rect(XC0, nb["y0"], XC1 - XC0, nb["y1"] - nb["y0"], PAPER, stroke=ROUTE["outside"], dash="5 3", node="inv.named")
            yi, _ = text("inv.named.head", XC0 + PAD, nb["y0"] + PAD + 12, maxw=NW)
            yi, _ = text("inv.named.list", XC0 + PAD, yi + 17, maxw=NW, fill=INK)
            text("inv.named.none", XC0 + PAD, yi + 22, maxw=NW, fill=MUTED)
            gy0, gy1 = nb["y0"], nb["y1"]
        elif g in FAMS:
            gy0, gy1 = G[g]["y0"], G[g]["y1"]
            rect(XC0, gy0, XC1 - XC0, gy1 - gy0, PANEL, node=f"inv.{g}")
            rect(XC0, gy0, 5, gy1 - gy0, ROUTE[g], rx=2)
            yi, _ = text(f"inv.{g}.name", XC0 + PAD + 2, gy0 + PAD + 13, maxw=XC1 - XC0 - 2 * PAD - 4)
            text(f"inv.{g}.role", XC0 + PAD + 2, yi + 17, maxw=XC1 - XC0 - 2 * PAD - 4, fill=MUTED)
            for v in G[g]["vs"]:
                vy0, vy1 = VPOS[v]
                rect(XC0 + 12, vy0, XC1 - XC0 - 12, vy1 - vy0, TINT[g], rx=5, node=f"veh.{v}")
                yv, _ = text(f"veh.{v}.name", XC0 + 20, vy0 + 7 + 12, maxw=SW)
                for part in VPARTS[v][1:]:
                    yv, _ = text(part, XC0 + 20, yv + 16.9, maxw=SW, fill=MUTED)
        else:
            gy0, gy1 = G[g]["y0"], G[g]["y1"]
            rect(XC0 + 12, gy0, XC1 - XC0 - 12, gy1 - gy0, PAPER, stroke=ROUTE["outside"], dash="5 3", node=f"veh.{g}")
            yv, _ = text(f"veh.{g}.name", XC0 + 20, gy0 + PAD + 12, maxw=SW)
            for part in VPARTS[g][1:]:
                yv, _ = text(part, XC0 + 20, yv + 17.5, maxw=SW, fill=MUTED if part.endswith(".tie") else INK)
        if g in keys:
            cy = (gy0 + gy1) / 2 if g != "moskovitz" else gy0 + 30
            j = keys.index(g)
            ty = ay0 + ah * (0.25 + 0.5 * j / max(1, len(keys) - 1))
            curve(XC0 - 2, cy, XA1 + 9, ty, 2.6 if g != "named" else 1.8, MUTED, 1, marker="arr", cls="invested", layer=MID)
    if "fli" in G and "tallinn" in G:
        path(f"M{XC0 + 6:.1f},{G['tallinn']['y1']:.1f} L{XC0 + 6:.1f},{(G['fli']['y0'] + G['fli']['y1']) / 2:.1f} "
             f"L{XC0 + 12:.1f},{(G['fli']['y0'] + G['fli']['y1']) / 2:.1f}", 1.8, ROUTE["outside"], dash="2 3", cls="outside_tie")
    if "ftx" in G:
        nb = L["named"]
        path(f"M{XC0 - 6:.1f},{nb['y0'] + 24:.1f} L{XC0 - 6:.1f},{(G['ftx']['y0'] + G['ftx']['y1']) / 2:.1f} L{XC0 + 12:.1f},"
             f"{(G['ftx']['y0'] + G['ftx']['y1']) / 2:.1f}", 1.8, ROUTE["outside"], dash="2 3", cls="outside_tie")
    # ======== band heads and rows
    for k in BANDS:
        text(f"band.{k}", XD0, L["BANDY"][k], fill=MUTED)
        SV.append(f'<line x1="{XD0:.1f}" y1="{L["BANDY"][k] + 5:.1f}" x2="{XE1:.1f}" y2="{L["BANDY"][k] + 5:.1f}" stroke="{LIGHT}" stroke-width="1.2"/>')
    for k in BANDS:
        for b in BAND[k]:
            r = ROW[b]
            gy0, gy1 = r["y0"], r["y1"]
            none = b in ("dp", "tip")
            x1 = XE1 if r["wide"] else XD1
            mw = WIDE if r["wide"] else DW
            rect(XD0, gy0, x1 - XD0, (gy1 - gy0) if r["wide"] else r["hbox"], PAPER if none else PANEL, stroke=MUTED if none else None,
                 dash="5 3" if none else None, node=f"body.{b}")
            yl, _ = text(f"body.{b}.name", XD0 + PAD, gy0 + PAD + 12, maxw=(mw - wid(f"tag.{b}") - 16) if r["wide"] else mw)
            if r["wide"]:
                text(f"tag.{b}", XE1 - PAD, gy0 + PAD + 12, fill=MUTED, anchor="end")
            for lid, ly, e1, e2 in r["land"]:
                out = bool(lid) and LINE[lid]["outside"]
                yl = draw_flow(e1, e2, XD0 + PAD, ly + 12, mw, fill1=MUTED if (none or out) else INK)
            if f"note.{b}" in STR:
                text(f"note.{b}", XD0 + PAD, yl + lh_of(f"note.{b}") + 5, maxw=mw, fill=INK if b == "cnas" else MUTED)
            if r["wide"]:
                continue
            tx, tx1 = XE0 + PAD, r["tx1"]
            EWr = tx1 - XE0 - 2 * PAD
            if k == "A":
                rect(XE0, gy0, tx1 - XE0, gy1 - gy0, TILEBG, node=f"tile.{b}")
                yy = draw_flow(f"tile.{b}.n", f"tile.{b}.desc", tx, gy0 + PAD + 13, EWr, fill1=INK, fill2=INK)
                yy, _ = text(f"tile.{b}.since", tx + MIND, yy + 17, fill=RECENT)
                iso = X(f"tile.{ACT1[b]}")["date"]
                yy = draw_flow(f"tile.{b}.0.date", f"tile.{b}.0.label", tx, yy + 21, EWr, fill1=RECENT if iso >= "2026-10-29" else INK, fill2=INK)
                if b in OTHER:
                    yy, _ = text(f"tile.{b}.other", tx, yy + 22, maxw=EWr, fill=OTHERWAY)
                    for j, _o in enumerate(OTHER[b]):
                        yy = draw_flow(f"tile.{b}.o{j}.date", f"tile.{b}.o{j}.label", tx, yy + 19, EWr, fill1=OTHERWAY, fill2=OTHERWAY)
            elif b == "cset":
                rect(XE0, gy0, tx1 - XE0, gy1 - gy0, TILEBG, node="tile.cset")
                yy, _ = text("tile.cset.head", tx, gy0 + PAD + 12, maxw=EWr, fill=MUTED)
                draw_flow("tile.cset.0.date", "tile.cset.0.label", tx, yy + 21, EWr, fill1=INK, fill2=INK)
            elif b == "rand":
                rect(XE0, gy0, tx1 - XE0, gy1 - gy0, TILEBG, node="tile.rand")
                yy, _ = text("tile.rand.head", tx, gy0 + PAD + 12, maxw=EWr, fill=MUTED)
                for j in range(3):
                    yy, _ = text(f"tile.rand.{j}.way", tx, yy + 21, fill=INK if STR[f"tile.rand.{j}.way"][1].startswith("FOR TIGHTER") else OTHERWAY)
                    yy = draw_flow(f"tile.rand.{j}.date", f"tile.rand.{j}.label", tx, yy + 17, EWr, fill1=OTHERWAY, fill2=INK)
            elif k == "D":
                rect(XE0, gy0, tx1 - XE0, gy1 - gy0, PAPER, stroke=LIGHT, node=f"tile.{b}")
                yy, _ = text(f"tile.{b}.head", tx, gy0 + PAD + 12, maxw=EWr, fill=MUTED)
                if f"tile.{b}.words" in STR:
                    text(f"tile.{b}.words", tx, yy + 21, maxw=EWr, fill=INK)
            elif b == "tarbell":
                ex = r["extra"]
                GBW, PCW = ex["GBW"], ex["PCW"]
                gx0 = XE0 + PGAP
                yy, _ = text("tb.head", gx0, gy0 + 12, maxw=GBW, fill=MUTED)
                gy = yy + 8
                for (nm_, amt_, q_, tid), gh in zip((("tb.npr.name", "tb.npr.amt", "tb.npr.q", "tb.out.npr"),
                                                     ("tb.mg.name", "tb.mg.amt", "tb.mg.q", "tb.out.mg")), ex["gb"]):
                    rect(gx0, gy, GBW, gh, PANEL, node=tid)
                    y_, _ = text(nm_, gx0 + PAD, gy + PAD + 11, maxw=GBW - 2 * PAD)
                    text(amt_, gx0 + PAD, y_ + 18)
                    text(q_, gx0 + PAD, y_ + 18 + 17, maxw=GBW - 2 * PAD, fill=MUTED)
                    ty_ = y_ + 18 - 5
                    curve(XD1, gy0 + 40, gx0, ty_, 2.4, MUTED, 0.9, cls="tarbell_out", lin=tid)
                    SV.append(f'<circle cx="{gx0:.1f}" cy="{ty_:.1f}" r="3.5" fill="{MUTED}"/>')
                    gy += gh + 8
                if tx1 == XG1:
                    px0, py0 = gx0 + GBW + 16, gy0
                else:
                    px0, py0 = XE0, gy + 4
                rect(px0, py0, (tx1 - px0), ex["pc"], TILEBG, node="tile.pieces")
                pxt = px0 + PAD
                yy = draw_flow("pc.n", "pc.desc", pxt, py0 + PAD + 13, PCW, fill1=INK, fill2=INK)
                yy, _ = text("pc.outlets", pxt, yy + 21, maxw=PCW, fill=INK)
                yy, _ = text("pc.more", pxt, yy + 21, maxw=PCW, fill=MUTED)
                text("pc.not", pxt, yy + 19, maxw=PCW, fill=MUTED)
            elif k == "E":
                text(f"tile.{b}.head", tx, gy0 + PAD + 12, fill=MUTED)
    if L.get("split_y"):
        text("split.note", XD0, L["split_y"], maxw=XG1 - XD0, fill=INK)
    # ======== money pipes: the vehicle's right edge -> the money line in the body box
    outs = {}
    for l_ in D_LINES:
        if l_["id"] in land:
            outs.setdefault(l_["veh"], []).append(l_["id"])
    for v, lids in outs.items():
        lids.sort(key=lambda q: land[q])
        vy0, vy1 = VPOS[v]
        for i, lid in enumerate(lids):
            sy = vy0 + 8 + (vy1 - vy0 - 16) * (i + 1) / (len(lids) + 1)
            l_ = LINE[lid]
            col = ROUTE[VFAM[v]]
            dash = "9 5" if lid == "line.gv.hudson" else ("5 4" if l_["outside"] else "")
            curve(XC1, sy, XD0, land[lid], 2.4, col, 0.9, dash=dash, cls="money", lin=lid)
            SV.append(f'<circle cx="{XD0:.1f}" cy="{land[lid]:.1f}" r="3.6" fill="{col}"/>')
    # ======== Public First Action: the one dark line out of Anthropic, along the top, down into its box; the two role lines
    if SIGN_SIDE and PFA:
        b_ = L["PFA_BOX"]
        text("pfa.head", b_["x0"], b_["head_y"], fill=MUTED, maxw=b_["x1"] - b_["x0"])
        rect(b_["x0"], b_["y0"], b_["x1"] - b_["x0"], b_["y1"] - b_["y0"], PANEL, stroke=DARK, sw=1.4, node="pfa")
        PWi = b_["x1"] - b_["x0"] - 2 * PAD
        text("pfa.name", b_["x0"] + PAD, b_["y0"] + PAD + 12)
        yp = draw_flow("pfa.money", "pfa.sub", b_["x0"] + PAD, b_["y0"] + PAD + 12 + 20, PWi)
        text("pfa.role", b_["x0"] + PAD, yp + 21, maxw=PWi, fill=MUTED)
        lx, rx = XA0 + 150, XG1 - 20
        cy_ = L["CH_Y"]
        path(f"M{lx:.1f},{ay0:.1f} L{lx:.1f},{cy_ + 8:.1f} Q{lx:.1f},{cy_:.1f} {lx + 8:.1f},{cy_:.1f} L{rx - 8:.1f},{cy_:.1f} "
             f"Q{rx:.1f},{cy_:.1f} {rx:.1f},{cy_ + 8:.1f} L{rx:.1f},{b_['y0']:.1f}", 3.6, DARK, cls="announced", lin="pipe.anth.pfa")
        SV.append(f'<circle cx="{rx:.1f}" cy="{b_["y0"]:.1f}" r="4" fill="{DARK}"/>')
        roles = sorted(PFA["roles"], key=lambda n: SPOS[n])
        for k_, n in enumerate(roles):
            ty = SPOS[n] - 5
            if k_ == 0:
                d = f"M{XF0 + 6:.1f},{b_['y1']:.1f} L{XF0 + 6:.1f},{ty - 9:.1f}"
            else:
                xr_ = XF0 - 10
                yb = ty - 21
                d = (f"M{xr_:.1f},{b_['y1']:.1f} L{xr_:.1f},{yb - 6:.1f} Q{xr_:.1f},{yb:.1f} {xr_ + 6:.1f},{yb:.1f} L{XF0:.1f},{yb:.1f} "
                     f"Q{XF0 + 6:.1f},{yb:.1f} {XF0 + 6:.1f},{yb + 6:.1f} L{XF0 + 6:.1f},{ty - 9:.1f}")
            path(d, 2.0, DARK, dash="1.5 4.5", cls="role", lin=f"role.{n}")
    # ======== signers and the letter
    if SIGN_SIDE:
        tied, tied_w = set(WH["signers_core"]), set(WH["signers_with"])
        role_only = set(CNT["signers_role_only"])
        route_of = {}
        for l_ in sorted(D_LINES, key=lambda q: VEH_ORDER.index(q["veh"])):
            if not l_["outside"] and l_["body"] not in route_of:
                route_of[l_["body"]] = VFAM[l_["veh"]]
        text("former.head", XF0, L["former_head_y"], fill=MUTED, maxw=XF1 - XF0)
        TWs = L["TWs"]
        ymin, ymax = min(SPOS.values()), max(SPOS.values())
        hy0, hh = L["hy0"], L["hh"]
        for n, cy in SPOS.items():
            g = SG[n]
            mx = XF0 + 6
            if n in role_only:
                SV.append(f'<circle cx="{mx}" cy="{cy - 5:.1f}" r="5.5" fill="{DARK}" data-dot="filled"/>')
            elif n in tied:
                SV.append(f'<circle cx="{mx}" cy="{cy - 5:.1f}" r="5.5" fill="{ROUTE[route_of[g]]}" data-dot="filled"/>')
            elif n in tied_w:
                SV.append(f'<circle cx="{mx}" cy="{cy - 5:.1f}" r="4.8" fill="{PAPER}" stroke="{ROUTE["moskovitz"]}" stroke-width="2.4" '
                          'stroke-dasharray="2.5 2" data-dot="dashed"/>')
            else:
                SV.append(f'<circle cx="{mx}" cy="{cy - 5:.1f}" r="4.8" fill="{PAPER}" stroke="{MUTED}" stroke-width="1.6" data-dot="hollow"/>')
            yn, _ = text(f"s.{n}.name", XF0 + 16, cy, fill=INK if n in tied_w else MUTED, maxw=TWs)
            yt_, _ = text(f"s.{n}.title", XF0 + 16, yn + 17, maxw=TWs, fill=MUTED)
            if PFA and n in PFA["roles"]:
                text(f"role.{n}", XF0 + 16, yt_ + 17, fill=INK)
            if g:
                gy = (ROW[g]["y0"] + ROW[g]["y1"]) / 2
                curve(XE1, gy, XF0 - 1, cy - 5, 1.4, MUTED, 0.85, cls="signer_link", lin=f"s.{n}")
            curve(XF1 + 2, cy - 5, XG0, hy0 + 70 + (cy - ymin) / max(1, ymax - ymin) * (hh - 140), 1.1, "#8c8678", 0.7, cls="to_letter",
                  lin=f"s.{n}")
        rect(XG0, hy0, XG1 - XG0, hh, DARK, rx=9, node="letter")
        hx = XG0 + 12
        HW = L["HW"]
        yh, _ = text("hub.kicker", hx, hy0 + 22, fill=ON_DARK2)
        yh, _ = text("hub.date", hx, yh + 26, fill=ON_DARK)
        yh, _ = text("hub.ask", hx, yh + 21, maxw=HW, fill=ON_DARK2)
        yh, _ = text("hub.n", hx, yh + 44, fill=ON_DARK)
        text("hub.n.cap", hx + wid("hub.n") + 8, yh, fill=ON_DARK2)
        yh, _ = text("hub.host", hx, yh + 24, maxw=HW, fill=ON_DARK2)
        text("hub.caveat", hx, yh + 23, maxw=HW, fill=ON_DARK2)
    # ======== key (wraps when it must)
    IW = W - 2 * M
    y = L["map_bottom"] + 40
    SV.append(f'<line x1="{M}" y1="{y - 22:.1f}" x2="{W - M}" y2="{y - 22:.1f}" stroke="{LIGHT}" stroke-width="1.2"/>')
    x = M
    for eid, kind_ in KEYS:
        sym_ = {"dot": 62, "ring": 18, "none": 0, "red": 0, "anth": 58, "inv": 34}.get(kind_, 32)
        tw = wid(eid)
        if eid == "key.verbs":
            x, y = M, y + 22
            text(eid, x, y, maxw=IW, fill=MUTED)
            y += (len(lines_of(eid, IW)) - 1) * lh_of(eid)
            continue
        if x + sym_ + tw > W - M:
            x, y = M, y + 22
        if kind_ == "hud":
            SV.append(f'<line x1="{x}" y1="{y - 4}" x2="{x + 26}" y2="{y - 4}" stroke="{ROUTE["moskovitz"]}" stroke-width="3" stroke-dasharray="9 5"/>')
        elif kind_ == "out":
            SV.append(f'<line x1="{x}" y1="{y - 4}" x2="{x + 26}" y2="{y - 4}" stroke="{ROUTE["outside"]}" stroke-width="2.4" stroke-dasharray="5 4"/>')
        elif kind_ == "inv":
            SV.append(f'<line x1="{x}" y1="{y - 4}" x2="{x + 24}" y2="{y - 4}" stroke="{MUTED}" stroke-width="2.6" marker-end="url(#arr)"/>')
        elif kind_ == "anth":
            SV.append(f'<line x1="{x}" y1="{y - 7}" x2="{x + 22}" y2="{y - 7}" stroke="{DARK}" stroke-width="3.6"/>')
            SV.append(f'<line x1="{x + 28}" y1="{y - 2}" x2="{x + 52}" y2="{y - 2}" stroke="{DARK}" stroke-width="2" stroke-dasharray="1.5 4.5" '
                      'stroke-linecap="round"/>')
        elif kind_ == "dot":
            for j, fam in enumerate(FAMS + ["anthropic"]):
                SV.append(f'<circle cx="{x + 6 + j * 14}" cy="{y - 4}" r="5.5" fill="{ROUTE[fam]}"/>')
        elif kind_ == "ring":
            SV.append(f'<circle cx="{x + 6}" cy="{y - 4}" r="4.8" fill="{PAPER}" stroke="{MUTED}" stroke-width="1.6"/>')
        elif kind_ in ROUTE:
            SV.append(f'<line x1="{x}" y1="{y - 4}" x2="{x + 26}" y2="{y - 4}" stroke="{ROUTE[kind_]}" stroke-width="3.6"/>')
        x += sym_
        text(eid, x, y, fill=RECENT if kind_ == "red" else INK)
        x += tw + 24
    # ======== foot: the required line across, then three columns
    y += 34
    yf, _ = text("foot.req", M, y, maxw=IW, fill=INK)
    y = yf + 24
    CW = (IW - 2 * 26) / 3
    cols = [("foot.rule", "foot.pieces"), ("foot.money",), ("foot.search", "foot.src")]
    ys_ = []
    for ci, fs in enumerate(cols):
        yy = y
        for f in fs:
            if f not in STR:
                continue
            yf, _ = text(f, M + ci * (CW + 26), yy, maxw=CW, fill=MUTED, lh=16.9)
            yy = yf + 24
        ys_.append(yy)
    H = int(max(ys_) + M - 8)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{html.escape(FONT)}">'
           f'<rect width="{W}" height="{H}" fill="{PAPER}"/>' + "".join(BACK) + "".join(MID) + "".join(SV) + "</svg>")
    doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>wide flow map v2</title><style>html,body{{margin:0;padding:0;'
           f'background:{PAPER}}}svg{{display:block}}</style></head><body>{svg}</body></html>')
    lay = dict(ROW={k: {kk: vv for kk, vv in v.items() if kk in ("y0", "y1", "tx1")} for k, v in ROW.items() if not k.startswith("_")},
               G={k: {kk: vv for kk, vv in v.items() if kk in ("y0", "y1")} for k, v in G.items()}, SPOS=SPOS, land=land,
               letter=dict(y0=L["hy0"], h=L["hh"]), anth=dict(y0=ay0, h=ah), pfa=L["PFA_BOX"])
    return doc, H, lay


need_all()
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome") if _a.browser == "chrome" else p.chromium.launch()
    pg = br.new_page(viewport={"width": W, "height": 1400}, device_scale_factor=SCALE)
    pg.set_content(f'<html><body style="margin:0;font-family:{FONT}"></body></html>')
    pg.wait_for_timeout(200)
    measure(pg)
    L = build()
    doc, H, lay = draw(L)
    (OUT / f"{STEM}.html").write_text(doc, encoding="utf-8")
    pg.set_viewport_size({"width": W, "height": H})
    pg.set_content(doc)
    pg.wait_for_timeout(500)
    boxes = pg.evaluate("""() => Array.from(document.querySelectorAll('text[data-el] tspan')).map(t => {
        const b = t.getBoundingClientRect(); const fs = parseFloat(getComputedStyle(t.parentNode).fontSize);
        return [t.parentNode.getAttribute('data-el'), b.x, b.y, b.width, b.height, fs]; })""")
    nodes = pg.evaluate("""() => Array.from(document.querySelectorAll('rect[data-node]')).map(t => {
        const b = t.getBoundingClientRect(); return [t.getAttribute('data-node'), b.x, b.y, b.width, b.height]; })""")
    fonts = pg.evaluate("() => document.fonts.check('16px Inter')")
    pg.screenshot(path=str(OUT / f"{STEM}.png"), full_page=True)
    br.close()

probs = []
for eid, x, y, w_, h_, fs in boxes:
    if x < M - 2 or x + w_ > W - M + 2 or y < 0 or y + h_ > H:
        probs.append(f"{eid} outside the canvas ({x:.0f},{y:.0f},{w_:.0f},{h_:.0f})")
    if fs * 1600 / W < FLOOR - 0.01:
        probs.append(f"{eid} is {fs * 1600 / W:.1f} px when shown 1600 wide, under {FLOOR}")
for i in range(len(boxes)):
    for j in range(i + 1, len(boxes)):
        a, b = boxes[i], boxes[j]
        if a[0] == b[0]:
            continue
        ox = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
        oy = min(a[2] + a[4], b[2] + b[4]) - max(a[2], b[2])
        if ox > 0.5 and oy > 2:
            probs.append(f"{a[0]} overlaps {b[0]} ({ox:.0f} x {oy:.0f})")
for eid, x, y, w_, h_, fs in boxes:
    for nid, nx, ny, nw, nh in nodes:
        inside_start = nx <= x <= nx + nw and ny <= y + h_ / 2 <= ny + nh
        if inside_start and (x + w_ > nx + nw + 1 or y + h_ > ny + nh + 2):
            probs.append(f"{eid} runs out of box {nid} ({x + w_ - nx - nw:.0f} right, {y + h_ - ny - nh:.0f} down)")
SUBS = {f"veh.{v}" for v in VEH_ORDER}
for a in range(len(nodes)):
    for b in range(a + 1, len(nodes)):
        A, B = nodes[a], nodes[b]
        ox = min(A[1] + A[3], B[1] + B[3]) - max(A[1], B[1])
        oy = min(A[2] + A[4], B[2] + B[4]) - max(A[2], B[2])
        nested = ({A[0], B[0]} & SUBS) and ({A[0].replace("inv.", ""), B[0].replace("inv.", "")} & set(FAMS))
        if ox > 2 and oy > 1 and not nested:
            probs.append(f"box {A[0]} overlaps box {B[0]} ({ox:.0f} x {oy:.0f})")
for eid, x, y, w_, h_, fs in boxes:
    if eid.endswith(".arrow") or eid == "pfa.line":
        for nid, nx, ny, nw, nh in nodes:
            if min(x + w_, nx + nw) - max(x, nx) > 0 and min(y + h_, ny + nh) - max(y, ny) > 0:
                probs.append(f"{eid} touches box {nid}")
if not fonts:
    probs.append("Inter not available to the browser")
im = Image.open(OUT / f"{STEM}.png")
for wpx in (1600, 1200, 560):
    sfx = "" if STEM == "figure" else STEM.replace("figure", "")
    im.resize((wpx, round(im.height * wpx / im.width)), Image.LANCZOS).save(OUT / f"figure{sfx}_{wpx}.png", optimize=True)
el_name = "elements.tsv" if STEM == "figure" else f"elements{STEM.replace('figure', '')}.tsv"
with (OUT / el_name).open("w", encoding="utf-8", newline="") as fh:
    fh.write("element\tkind\ttext\tsource\n")
    for e in E:
        fh.write("\t".join(x.replace("\t", " ") for x in (e["id"], e["kind"], e["text"], e["source"])) + "\n")
(OUT / f"{STEM}_strings.json").write_text(json.dumps({e["id"]: e["text"] for e in E}, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
missing = sorted(set(STR) - {e["id"] for e in E})
if missing:
    probs.append(f"registered but not drawn: {missing}")
(OUT / f"{STEM}_layout.json").write_text(json.dumps(dict(width_css=W, height_css=H, scale=SCALE, boxes=boxes, nodes=nodes, problems=probs,
                                                         layout=lay), indent=0, default=str) + "\n", encoding="utf-8")
print(f"{STEM}.png {im.width} x {im.height} (css {W} x {H}; at 1600 wide: 1600 x {H}); elements {len(E)}; smallest text at 1600: "
      f"{min(b_[5] for b_ in boxes) * 1600 / W:.1f} px; layout problems {len(probs)}")
for pr in probs[:60]:
    print("  LAYOUT:", pr)
sys.exit(1 if probs else 0)
