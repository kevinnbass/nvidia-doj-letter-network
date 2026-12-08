#!/usr/bin/env python3
"""The checker for the wide flow map, version 2. Reads only; writes check_out.txt and the planted copies under <out>/plants/.
Run (from the entry's root): python3 -I -B build/check.py --rec <record folder> --fig <folder the build wrote> --out <folder>
(exit 0 only if every rule holds on both images and every planted fault is rejected for its own reason). The third-party pages
must be saved under sources/fetched/ first (REPRODUCE.md, step 2): R10 reads them.

Rules, on each image (figure.* and figure_de.* in --fig), from the rendered SVG, elements.tsv, the layout read back from the browser,
record.tsv and counts.json:
 R1  every element in the SVG is in elements.tsv with the same text, and the reverse
 R2  every money line: amount, verb and payer equal its line in counts.json (fund lines: each year's amount)
 R3  every pipe: a money pipe starts at its funder's box and lands at its body; colour by family; Hudson alone dashed among the inside
     lines; outside lines (Future of Life Institute, Founders Pledge, FTX Future Fund) gray and dashed; no money, announced or role line
     ends in the letter; the only line out of Anthropic ends in Public First Action
 R4  act counts: only band A bodies carry "at least N dated act(s)"; N and M equal the census; every count begins "at least"; RAND's
     tile says it is never counted among acts against
 R5  signers: names and titles as the letter prints them; each signer's link starts in the row of the group the letter prints; dots
     by tie (filled, dashed for Hudson, hollow)
 R6  the three rulings' counts on the strip
 R7  every dollar amount on the figure is one a record carries (no sum of two records of one family, no grand total)
 R8  required lines present; forbidden words absent; straight quotation marks only
 R9  no two text boxes overlap; no text under 13 px at 1600 wide; none outside the canvas (from the layout read back)
 R10 every quotation on the figure is found in its record row or the primary file the row names
 R11 dates of acts equal the record's
 R12 no private person's name (fellows, staff, journalists); none of the officials listed in ADDRESSEE_BAN as an addressee
 R13 no money to an outlet except Tarbell's own grants to NPR's Power and Influence team and Machine Gods
"""
import copy
import csv
import datetime as dt
import html
import json
import re
import shutil
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import EP, Path, resolve, known  # noqa: E402

import argparse  # noqa: E402
_ap = argparse.ArgumentParser()
_ap.add_argument("--rec", required=True)
_ap.add_argument("--fig", required=True)
_ap.add_argument("--out", required=True)
_a = _ap.parse_args()
HERE, OUTW = Path(_a.rec), Path(_a.out)
OUTW.mkdir(parents=True, exist_ok=True)
csv.field_size_limit(10 ** 9)
OUTD = Path(_a.fig)
L_ = (HERE / "record.tsv").read_text(encoding="utf-8").splitlines()
COLS = L_[0].split("\t")
REC = {r["id"]: r for r in (dict(zip(COLS, x.split("\t"))) for x in L_[1:] if x)}
CJ = json.loads((HERE / "counts.json").read_text(encoding="utf-8"))
LINES = {l_["id"]: l_ for l_ in CJ["lines"]}
ALL_LINES = {l_["id"]: l_ for l_ in CJ["all_lines"]}
WH, CNT, BAND, PFA = CJ["whole"], CJ["counts"], CJ["bands"], CJ["pfa"]
FAMCOL = {"moskovitz": "#e0601c", "tallinn": "#1f6fd1", "schmidt": "#008f72", "outside": "#8f8b80"}
VFAM = {"cg": "moskovitz", "gv": "moskovitz", "opaf": "moskovitz", "ftx": "outside", "ledger": "tallinn", "sff": "tallinn", "schmidt": "schmidt",
        "fli": "outside", "fp": "outside"}
PAYER = {"gv": "Good Ventures", "opaf": "the Action Fund", "schmidt": "Eric Schmidt's fund", "fp": "Founders Pledge"}
AP = {1: "Jan.", 2: "Feb.", 3: "March", 4: "April", 5: "May", 6: "June", 7: "July", 8: "Aug.", 9: "Sept.", 10: "Oct.", 11: "Nov.", 12: "Dec."}
FELLOW = EP("record/inputs/fellow_pieces.tsv")
with FELLOW.open(encoding="utf-8", newline="") as fh:
    FELLOWS = sorted({r["person"] for r in csv.DictReader(fh, delimiter="\t") if r["group"] in ("current fellow", "recent past fellow")
                      and len(r["person"].split()) >= 2 and "(" not in r["person"]})
PRIVATE = FELLOWS + ["Casey Newton", "Kevin Roose", "Brett Neely", "Janet Egan", "Lennart Heim", "Ashley Lin", "Kyle Chan", "Ray Wang",
                     "Emelia Probasco", "Sam Bresnick", "Cole McFaul", "Emily Berger", "Alexander Berger", "Holden Karnofsky"]
ADDRESSEE_BAN = ["Lutnick", "Kessler", "Commerce", "Hegseth", "Pentagon", "Sacks", "Jensen Huang", "Bureau of Industry and Security"]
FORBIDDEN = ["funded the letter", "paid for the", "bankrolled", "anthropic-funded", "4th investor", "fourth investor", "bankman-fried's money",
             "bought", "purchased", "because of the money", "in exchange for", "“", "”", "’", "‘"]


def apd(iso):
    d = dt.date.fromisoformat(iso)
    return f"{AP[d.month]} {d.day}, {d.year}"


def norm(s):
    s = html.unescape(s or "")
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("\xa0", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


PAGE_CACHE = {}


def page(path):
    if path not in PAGE_CACHE:
        try:
            t = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            t = ""
        if path.endswith((".html", ".htm")):
            t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S)
            t = re.sub(r"<[^>]+>", " ", t)
        PAGE_CACHE[path] = norm(t)
    return PAGE_CACHE[path]


def load(stem):
    el_name = "elements.tsv" if stem == "figure" else f"elements{stem.replace('figure', '')}.tsv"
    with (OUTD / el_name).open(encoding="utf-8", newline="") as fh:
        els = list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))
    return dict(html=(OUTD / f"{stem}.html").read_text(encoding="utf-8"), els=els,
                layout=json.loads((OUTD / f"{stem}_layout.json").read_text(encoding="utf-8")), stem=stem)


def svg_texts(h):
    out = {}
    for m in re.finditer(r'<text data-el="([^"]+)"[^>]*font-size="([\d.]+)"[^>]*>(.*?)</text>', h, re.S):
        out[m.group(1)] = (" ".join(html.unescape(t) for t in re.findall(r"<tspan[^>]*>(.*?)</tspan>", m.group(3))), float(m.group(2)))
    return out


def svg_paths(h):
    out = []
    for m in re.finditer(r"<path ([^>]*)/>", h):
        a = m.group(1)
        if 'stroke="' not in a:
            continue
        cls = re.search(r'data-line="([^"]+)"', a)
        lin = re.search(r'data-pipe="([^"]+)"', a)
        d = re.search(r'(?:^|\s)d="([^"]+)"', a).group(1)
        nums = [float(x) for x in re.findall(r"-?[\d.]+", d)]
        out.append(dict(cls=cls.group(1) if cls else "", lin=lin.group(1) if lin else "", stroke=re.search(r'stroke="([^"]+)"', a).group(1),
                        dash=bool(re.search(r"stroke-dasharray", a)), x0=nums[0], y0=nums[1], x1=nums[-2], y1=nums[-1]))
    return out


def svg_rects(h):
    out = {}
    for m in re.finditer(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"[^>]*data-node="([^"]+)"', h):
        out[m.group(5)] = tuple(float(m.group(i)) for i in range(1, 5))
    return out


def inside(r, x, y, slack=3):
    return r[0] - slack <= x <= r[0] + r[2] + slack and r[1] - slack <= y <= r[1] + r[3] + slack


def allowed_amounts():
    A = set()
    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            A.add(int(o))
        elif isinstance(o, str):
            for x in re.findall(r"\$?([\d][\d,]{2,})", o):
                A.add(int(x.replace(",", "")))
    walk(CJ)
    for r in REC.values():
        walk(r["value"])
        walk(r["source_words"])
        walk(r["extra"])
    for l_ in ALL_LINES.values():           # each year's amount of the fund's tables
        for d in l_.get("rows_detail", []):
            A.add(d["amount"])
    return A


ALLOWED = allowed_amounts()


def run(F):
    """every rule on one image; returns a list of (rule, message)"""
    P = []
    T = svg_texts(F["html"])
    EL = {e["element"]: e for e in F["els"]}
    paths, rects = svg_paths(F["html"]), svg_rects(F["html"])
    # R1
    for eid, (t, _) in T.items():
        if eid not in EL:
            P.append(("R1", f"{eid} drawn but not in elements.tsv"))
        elif norm(EL[eid]["text"]) != norm(t):
            P.append(("R1", f"{eid}: drawn text differs from elements.tsv"))
    for eid in EL:
        if eid not in T:
            P.append(("R1", f"{eid} in elements.tsv but not drawn"))
    txt = {k: norm(v[0]) for k, v in T.items()}
    alltext = " ".join(txt.values())
    # R2 money lines
    for eid, t in txt.items():
        m = re.fullmatch(r"m\.([a-z]+)\.([a-z0-9_]+)\.1", eid)
        if not m or eid in ("m.dp.1", "m.tip.1"):
            continue
        lid = f"line.{m.group(1)}.{m.group(2)}"
        l_ = LINES.get(lid)
        if not l_:
            P.append(("R2", f"{eid}: no such drawn line {lid}"))
            continue
        if l_["veh"] == "sff":
            want = {r["date"][:4]: 0 for r in l_["rows_detail"]}
            for r in l_["rows_detail"]:
                want[r["date"][:4]] += r["amount"]
            got = {y: int(a.replace(",", "")) for a, y in re.findall(r"\$([\d,]+) \((\d{4})\)", t)}
            if got != want or "recommended" not in t:
                P.append(("R2", f"{eid}: fund amounts {got} or verb differ from the record {want}"))
            continue
        amt = re.match(r"\$([\d,]+)", t)
        if not amt or int(amt.group(1).replace(",", "")) != l_["drawn"]:
            P.append(("R2", f"{eid}: amount differs from the line ({l_['drawn']})"))
        verbs = re.findall(r"\b(awarded|paid|disbursed|recommended|announced)\b", t)
        if verbs[:1] != [l_["verb"]]:
            P.append(("R2", f"{eid}: verb {verbs[:1]} is not the record's {l_['verb']}"))
        if l_["veh"] in PAYER and f"by {PAYER[l_['veh']]}" not in t:
            P.append(("R2", f"{eid}: payer is not {PAYER[l_['veh']]}"))
        for v_, nm in PAYER.items():
            if v_ != l_["veh"] and f"by {nm}" in t:
                P.append(("R2", f"{eid}: names the wrong payer {nm}"))
    # R3 pipes
    letter = rects.get("letter")
    pfa = rects.get("pfa")
    vnodes = {k.replace("veh.", ""): v for k, v in rects.items() if k.startswith("veh.")}
    for pth in paths:
        if letter and pth["cls"] in ("money", "announced", "role", "tarbell_out", "tie", "invested") and inside(letter, pth["x1"], pth["y1"]):
            P.append(("R3", f"a {pth['cls']} line ({pth['lin']}) ends in the letter"))
        if pth["cls"] == "money":
            l_ = LINES.get(pth["lin"])
            if not l_:
                P.append(("R3", f"money pipe {pth['lin']} is not a drawn line"))
                continue
            fam = VFAM[l_["veh"]]
            if pth["stroke"] != FAMCOL[fam]:
                P.append(("R3", f"{pth['lin']}: colour {pth['stroke']} is not its family's ({fam})"))
            if fam == "outside" and not pth["dash"]:
                P.append(("R3", f"{pth['lin']}: an outside line drawn solid"))
            if fam != "outside" and (pth["lin"] == "line.gv.hudson") != pth["dash"]:
                P.append(("R3", f"{pth['lin']}: dashed must be Hudson alone among inside lines"))
            vn = vnodes.get(l_["veh"])
            if vn and not inside(vn, pth["x0"], pth["y0"], 4):
                P.append(("R3", f"{pth['lin']}: does not start at its funder's box"))
            bn = rects.get(f"body.{l_['body']}")
            if bn and not inside(bn, pth["x1"], pth["y1"], 4):
                P.append(("R3", f"{pth['lin']}: does not land in {l_['body']}'s box"))
    ann = [p_ for p_ in paths if p_["cls"] == "announced"]
    anth = rects.get("anthropic")
    if pfa:
        if len(ann) != 1 or ann[0]["lin"] != "pipe.anth.pfa" or not inside(pfa, ann[0]["x1"], ann[0]["y1"]):
            P.append(("R3", "the one line out of Anthropic must end in Public First Action"))
    for p_ in paths:
        if anth and p_["cls"] not in ("announced", "invested") and inside(anth, p_["x0"], p_["y0"], 1) and p_["cls"] != "outside_tie":
            P.append(("R3", f"a {p_['cls']} line leaves Anthropic"))
    # R4 acts
    for eid, t in txt.items():
        if re.search(r"dated acts? against China getting Nvidia's chips", t) and not eid.startswith(("tile.", "n5.", "title", "col.", "foot", "subtitle")):
            pass
        m = re.fullmatch(r"tile\.([a-z0-9]+)\.n", eid)
        if m:
            b = m.group(1)
            if b not in BAND["A"]:
                P.append(("R4", f"{eid}: an unsearched body given an act count"))
                continue
            want = f"at least {REC[f'acts.n.{b}']['value']}"
            if t != want:
                P.append(("R4", f"{eid}: '{t}' is not '{want}'"))
        m = re.fullmatch(r"tile\.([a-z0-9]+)\.since", eid)
        if m and t != f"{REC[f'acts.m.{m.group(1)}']['value']} since Oct. 29, 2026":
            P.append(("R4", f"{eid}: since-count differs"))
    if "tile.rand.head" in txt and "never counted among acts against" not in txt["tile.rand.head"]:
        P.append(("R4", "RAND's tile does not say it is never counted"))
    if "n5.big" in txt:
        if txt.get("n5.pre") != "at least" or int(txt["n5.big"]) != CJ["acts"]["total"]:
            P.append(("R4", "the acts count on the strip lacks 'at least' or differs from the census"))
        if CJ["acts"]["total"] != sum(int(REC[f"acts.n.{b}"]["value"]) for b in BAND["A"]):
            P.append(("R4", "the acts total includes a body outside band A"))
    for eid in txt:
        if re.fullmatch(r"tile\.[a-z0-9]+\.n", eid) and not txt[eid].startswith("at least"):
            P.append(("R4", f"{eid}: a count without 'at least'"))
    # R5 signers
    lay = F["layout"]["layout"]
    for n in CJ["signer_group"]:
        if f"s.{n}.name" not in txt:
            continue
        if txt[f"s.{n}.name"] != REC[f"signer.{n}.name"]["value"]:
            P.append(("R5", f"signer {n}: name differs from the letter"))
        g = CJ["signer_group"][n]
        want_t = REC[f"signer.{n}.title"]["value"] if g else f"{REC[f'signer.{n}.title']['value']}, {REC[f'signer.{n}.body']['value']}"
        if txt[f"s.{n}.title"] != want_t:
            P.append(("R5", f"signer {n}: title differs from the letter"))
        links = [p_ for p_ in paths if p_["cls"] == "signer_link" and p_["lin"] == f"s.{n}"]
        if g:
            row = lay["ROW"][g]
            if len(links) != 1 or not (row["y0"] - 1 <= links[0]["y0"] <= row["y1"] + 1):
                P.append(("R5", f"signer {n}: the link does not start in the row of {g}"))
        elif links:
            P.append(("R5", f"signer {n}: a link from a group to a signer with no group"))
    dots = re.findall(r'<circle cx="[\d.]+" cy="[\d.]+" r="[\d.]+" fill="([^"]+)"[^>]*data-dot="(\w+)"', F["html"])
    if dots:
        kinds = [k for _, k in dots]
        if kinds.count("filled") != WH["signers"]["core"] or kinds.count("dashed") != WH["signers"]["with_hudson"] - WH["signers"]["core"] \
                or kinds.count("hollow") != WH["signers"]["not_tied"]:
            P.append(("R5", f"dots {kinds.count('filled')} filled / {kinds.count('dashed')} dashed / {kinds.count('hollow')} hollow differ from the rulings"))
    # R6 rulings on the strip
    if "n4.big" in txt:
        S_ = WH["signers"]
        need = [f"{S_['core']} of {CNT['total']}", f"({S_['money']})", f"{S_['with_hudson']} counting Hudson", f"{S_['not_tied']} have no such tie"]
        got = txt["n4.big"] + " " + txt["n4.cap"]
        for nd in need:
            if nd not in got:
                P.append(("R6", f"the signers cell lacks '{nd}'"))
        if (S_["core"], S_["with_hudson"], S_["not_tied"], S_["nos_core"], S_["nos_with"]) != (10, 11, 4, 9, 10):
            P.append(("R6", "the counts are not the three rulings'"))
        if f"Without Eric Schmidt's fund: {S_['nos_core']} signers tied, and {S_['nos_with']} counting Hudson." not in txt.get("n.nos", ""):
            P.append(("R6", "the without-Schmidt line is missing or differs"))
    # R7 every dollar amount is a record's
    for eid, t in txt.items():
        for a in re.findall(r"\$([\d][\d,]*)(?! million)", t):
            v = int(a.replace(",", ""))
            if v not in ALLOWED:
                P.append(("R7", f"{eid}: ${a} is on no record (a sum, a total or a changed number)"))
    # R8 required lines, forbidden words, straight marks
    req = ["An award to a body is not money to a person. The letter names no funder, and no record shows a funder asked for it.",
           "Money totals are for all years and purposes and are tied to no act."]
    if "tarbell" in " ".join(txt):
        req.append("A printed piece is not money to the outlet.")
    if pfa:
        req.append("No filing read shows it received.")
    for r_ in req:
        if r_ not in alltext:
            P.append(("R8", f"required line missing: {r_[:60]}"))
    low = alltext.lower()
    for f_ in FORBIDDEN:
        if f_.lower() in low:
            P.append(("R8", f"forbidden: {f_!r}"))
    # R9 layout
    boxes = F["layout"]["boxes"]
    for eid, x, y, w_, h_, fs in boxes:
        if fs * 1600 / F["layout"]["width_css"] < 13 - 0.01:
            P.append(("R9", f"{eid}: under 13 px at 1600 wide"))
        if x < 0 or x + w_ > F["layout"]["width_css"] or y + h_ > F["layout"]["height_css"]:
            P.append(("R9", f"{eid}: outside the canvas"))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if a[0] == b[0]:
                continue
            ox = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
            oy = min(a[2] + a[4], b[2] + b[4]) - max(a[2], b[2])
            if ox > 0.5 and oy > 2:
                P.append(("R9", f"{a[0]} overlaps {b[0]}"))
    # R10 quotations found at their source
    for e in F["els"]:
        q = re.findall(r'"([^"]{12,})"', norm(e["text"]))
        if not q:
            continue
        srcs = [s.strip() for s in re.split(r"[;|]", e["source"]) if s.strip()]
        corpus = []
        for s in srcs:
            for rid in [k for k in REC if k == s or (s.endswith("*") and k.startswith(s[:-1]))] or []:
                r = REC[rid]
                corpus += [norm(r["value"]), norm(r["source_words"]), norm(r["extra"])]
                if r["primary"]:
                    corpus.append(page(r["primary"]))
                if known(r["source_file"]) and resolve(r["source_file"]).is_file() and not r["source_file"].endswith(".tsv"):
                    corpus.append(page(r["source_file"]))
            if s.startswith("line."):
                l_ = ALL_LINES.get(s)
                if l_:
                    corpus += [norm(d["purpose"]) for d in l_["rows_detail"]] + [norm(d["payee"]) for d in l_["rows_detail"]]
        big = " ".join(corpus).replace("'", "'")
        for qq in q:
            frag = qq.replace("'", "'")
            if frag not in big and frag.replace("...", "") not in big:
                P.append(("R10", f"{e['element']}: quotation not found at its source: \"{qq[:50]}\""))
    # R11 dates of acts
    for eid, t in txt.items():
        m = re.fullmatch(r"tile\.([a-z0-9]+)\.0\.date", eid)
        if m and m.group(1) in BAND["A"]:
            src = EL[eid]["source"].strip()
            want = apd(json.loads(REC[src]["extra"])["date"])
            if t != want:
                P.append(("R11", f"{eid}: date {t} is not the record's {want}"))
    # R12 private names; a listed official as addressee
    for nm in PRIVATE:
        if nm in alltext:
            P.append(("R12", f"a private person's name on the figure: {nm}"))
    for nm in ADDRESSEE_BAN:
        if re.search(rf"\b{re.escape(nm)}(, (should|must|owes|tell|publish|show|answer|explain)| owes | should have to | must answer |"
                     rf" under oath)", alltext):
            P.append(("R12", f"a listed official as addressee: {nm}"))
    # R13 money to outlets
    outlets = [o for o, _ in CJ["pieces"]["by_outlet_saved"]]
    for eid, t in txt.items():
        if "$" in t and any(o in t for o in outlets) and not eid.startswith(("tb.npr", "tb.mg", "tb.head")):
            P.append(("R13", f"{eid}: money beside an outlet without a record"))
    return P


# ------------------------------------------------------------------ the real images
LOG = []
ok_all = True
REAL = {}
for stem in ("figure", "figure_de"):
    F = load(stem)
    REAL[stem] = F
    P = run(F)
    LOG.append(f"{stem}: {len(F['els'])} elements, {len(svg_paths(F['html']))} lines, {len(F['layout']['boxes'])} text boxes: "
               f"{'PASS' if not P else 'FAIL'} ({len(P)} problems)")
    for r_, m_ in P:
        LOG.append(f"  {r_}: {m_}")
    ok_all &= not P

# ------------------------------------------------------------------ planted faults (each in a copy; each must be rejected by its own rule)
PL = OUTW / "plants"
PL.mkdir(exist_ok=True)


def plant(name, rule, mutate, stem="figure"):
    F = copy.deepcopy(REAL[stem])
    mutate(F)
    (PL / f"{name}.html").write_text(F["html"], encoding="utf-8")
    P = run(F)
    hit = any(r_ == rule for r_, _ in P)
    LOG.append(f"plant {name}: expected {rule}: {'REJECTED' if hit else 'MISSED'} ({'; '.join(f'{r_} {m_[:60]}' for r_, m_ in P[:2])})")
    return hit


def sub_html(F, a, b, count=1):
    assert a in F["html"], a[:80]
    F["html"] = F["html"].replace(a, b, count)


def sub_text(F, eid, new):
    old = next(e for e in F["els"] if e["element"] == eid)["text"]
    m = re.search(rf'(<text data-el="{re.escape(eid)}"[^>]*>)(.*?)(</text>)', F["html"], re.S)
    F["html"] = F["html"].replace(m.group(0), m.group(1) + f'<tspan x="0" dy="0">{html.escape(new, quote=False)}</tspan>' + m.group(3))
    for e in F["els"]:
        if e["element"] == eid:
            e["text"] = new
    return old


def p_letter(F):        # a money pipe into the letter
    r = svg_rects(F["html"])["letter"]
    F["html"] = F["html"].replace("</svg>", f'<path d="M500,500 C600,500 600,{r[1] + 20} {r[0] + 10},{r[1] + 20}" fill="none" stroke="#e0601c" '
                                            f'stroke-width="2.4" data-line="money" data-pipe="line.cg.ari"/></svg>')


def p_anth(F):          # a pipe from Anthropic to a body other than Public First Action
    a, b = svg_rects(F["html"])["anthropic"], svg_rects(F["html"])["body.ari"]
    F["html"] = F["html"].replace("</svg>", f'<path d="M{a[0] + 20},{a[1] + 20} L{b[0]},{b[1] + 20}" fill="none" stroke="#1b1c1b" '
                                            f'stroke-width="3.6" data-line="announced" data-pipe="pipe.anth.ari"/></svg>')


def p_hudson(F):        # Hudson solid
    m = re.search(r'<path [^>]*data-pipe="line.gv.hudson"[^>]*/>', F["html"])
    F["html"] = F["html"].replace(m.group(0), re.sub(r' stroke-dasharray="[^"]*"', "", m.group(0)))


def p_rand(F):          # RAND counted among acts against
    sub_text(F, "tile.rand.head", "rand.org carries commentary both ways")
    F["html"] = F["html"].replace("</svg>", '<text data-el="tile.rand.n" x="1000" y="3000" font-size="16"><tspan x="1000" dy="0">at least 1</tspan></text></svg>')
    F["els"].append(dict(element="tile.rand.n", kind="tile_n", text="at least 1", source="act.rand.vital"))


def p_outlet(F):        # an outlet given money without a record
    F["html"] = F["html"].replace("</svg>", '<text data-el="pc.money" x="1000" y="3000" font-size="13"><tspan x="1000" dy="0">NBC News '
                                            '$250,000 awarded</tspan></text></svg>')
    F["els"].append(dict(element="pc.money", kind="money", text="NBC News $250,000 awarded", source="tb.out.npr"))


def p_outside_in(F):    # an outside funder drawn inside (the FTX line in a family colour, solid)
    m = re.search(r'<path [^>]*data-pipe="line.ftx.ifp"[^>]*/>', F["html"])
    F["html"] = F["html"].replace(m.group(0), re.sub(r' stroke-dasharray="[^"]*"', "", m.group(0).replace('stroke="#8f8b80"', 'stroke="#e0601c"')))


def p_verb(F):          # "paid" for "recommended"
    old = next(e for e in F["els"] if e["element"] == "m.sff.govai.1")["text"]
    sub_text(F, "m.sff.govai.1", old.replace("recommended", "paid"))


def p_samemoney(F):     # two same-money records added (the list's GovAI award and Good Ventures' payments)
    v = LINES["line.cg.govai"]["drawn"] + LINES["line.gv.govai"]["drawn"]
    sub_text(F, "m.cg.govai.1", f"${v:,} awarded")


def p_signer(F):        # a signer moved to another group's row (Jason Baker from Encode to Hudson)
    m = re.search(r'<path [^>]*data-line="signer_link"[^>]*data-pipe="s.1"[^>]*/>', F["html"])
    if not m:
        m = re.search(r'<path ([^>]*)data-pipe="s.1"[^>]*/>', F["html"])
    lay = F["layout"]["layout"]["ROW"]["hudson"]
    seg = re.search(r'M([\d.]+),([\d.]+)', m.group(0))
    F["html"] = F["html"].replace(m.group(0), m.group(0).replace(f"M{seg.group(1)},{seg.group(2)}", f"M{seg.group(1)},{(lay['y0'] + lay['y1']) / 2:.1f}", 1))


def p_unsearched(F):    # an unsearched body given an act count
    F["html"] = F["html"].replace("</svg>", '<text data-el="tile.hudson.n" x="1000" y="3000" font-size="16"><tspan x="1000" dy="0">at least 3</tspan></text></svg>')
    F["els"].append(dict(element="tile.hudson.n", kind="tile_n", text="at least 3", source="body.hudson"))


def p_atleast(F):       # a count without "at least"
    sub_text(F, "tile.cnas.n", REC["acts.n.cnas"]["value"])


def p_total(F):         # a grand total of dollars
    tot = sum(l_["drawn"] for l_ in LINES.values())
    F["html"] = F["html"].replace("</svg>", f'<text data-el="grand.total" x="1000" y="3000" font-size="13"><tspan x="1000" dy="0">${tot:,} in all</tspan></text></svg>')
    F["els"].append(dict(element="grand.total", kind="money", text=f"${tot:,} in all", source="line.*"))


def p_quote(F):         # a quotation with one word changed
    old = next(e for e in F["els"] if e["element"] == "tile.cset.0.label")["text"]
    sub_text(F, "tile.cset.0.label", old.replace("make it easier", "make it harder"))


def p_date(F):          # a date moved
    sub_text(F, "tile.cfr.0.date", "Dec. 6, 2026")


def p_actor(F):         # a wrong actor (the payer)
    old = next(e for e in F["els"] if e["element"] == "m.gv.cnas.1")["text"]
    sub_text(F, "m.gv.cnas.1", old.replace("by Good Ventures", "by the Action Fund"))


def p_forbidden(F):     # a forbidden word
    old = next(e for e in F["els"] if e["element"] == "pfa.sub")["text"]
    sub_text(F, "pfa.sub", old + " Anthropic bankrolled the group.")


def p_missing(F):       # an element missing from the table
    F["els"] = [e for e in F["els"] if e["element"] != "body.ari.name"]


def p_number(F):        # a changed number
    old = next(e for e in F["els"] if e["element"] == "m.cg.k80.1")["text"]
    sub_text(F, "m.cg.k80.1", old.replace("47,055,325", "47,055,352"))


def p_overlap(F):       # two text boxes overlap
    F["layout"] = copy.deepcopy(F["layout"])
    b = F["layout"]["boxes"]
    i = next(k for k, x in enumerate(b) if x[0] == "body.ari.name")
    j = next(k for k, x in enumerate(b) if x[0] == "m.cg.ari.1")
    b[j] = [b[j][0], b[i][1], b[i][2], b[j][3], b[j][4], b[j][5]]


def p_side(F):          # a listed official as addressee
    F["html"] = F["html"].replace("</svg>", '<text data-el="side.x" x="10" y="3000" font-size="13"><tspan x="10" dy="0">Commerce, publish your estimate.</tspan></text></svg>')
    F["els"].append(dict(element="side.x", kind="foot", text="Commerce, publish your estimate.", source="none"))


def p_private(F):       # a private person's name (a fellow)
    old = next(e for e in F["els"] if e["element"] == "foot.req")["text"]
    sub_text(F, "foot.req", old + f" {FELLOWS[0]} wrote one.")


PLANTS = [("p01_pipe_into_letter", "R3", p_letter, "figure"), ("p02_anthropic_to_body", "R3", p_anth, "figure"),
          ("p03_hudson_solid", "R3", p_hudson, "figure"), ("p04_rand_counted", "R4", p_rand, "figure"),
          ("p05_outlet_money", "R13", p_outlet, "figure_de"), ("p06_outside_drawn_inside", "R3", p_outside_in, "figure"),
          ("p07_paid_for_recommended", "R2", p_verb, "figure"), ("p08_same_money_added", "R7", p_samemoney, "figure"),
          ("p09_signer_moved", "R5", p_signer, "figure"), ("p10_unsearched_act_count", "R4", p_unsearched, "figure"),
          ("p11_count_without_at_least", "R4", p_atleast, "figure"), ("p12_grand_total", "R7", p_total, "figure"),
          ("p13_quote_word_changed", "R10", p_quote, "figure"), ("p14_date_moved", "R11", p_date, "figure"),
          ("p15_wrong_payer", "R2", p_actor, "figure"), ("p16_forbidden_word", "R8", p_forbidden, "figure"),
          ("p17_element_missing", "R1", p_missing, "figure"), ("p18_number_changed", "R2", p_number, "figure"),
          ("p19_text_overlap", "R9", p_overlap, "figure"), ("p20_official_addressee", "R12", p_side, "figure"),
          ("p21_private_name", "R12", p_private, "figure")]
caught = 0
for name, rule, fn, stem in PLANTS:
    caught += plant(name, rule, fn, stem)
LOG.append(f"planted faults rejected: {caught} of {len(PLANTS)}")
ok_all &= caught == len(PLANTS)
LOG.append(f"check: {'PASS' if ok_all else 'FAIL'}: both images {'clean' if all('PASS' in l_ for l_ in LOG if l_.startswith(('figure:', 'figure_de:'))) else 'NOT clean'}; "
           f"{caught} of {len(PLANTS)} planted faults rejected")
(OUTW / "check_out.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
print("\n".join(LOG))
sys.exit(0 if ok_all else 1)
