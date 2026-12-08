#!/usr/bin/env python3
"""Draws the signers' network map from record/record_signers_map.tsv.

Left to right: Anthropic's own Series A page; the three investors it names whose foundations or funds reach a signer's group;
those funders (each tied to its investor by its own record, NETWORK_RULE.md); the eleven groups the letter prints; the
fifteen signers; the letter. Every name, title, number, date and quotation comes from a row of record.tsv (written by
make_record.py from the sources) and the counts from rulecount.py; the words that join them are composed here, and every
text element is listed with its record ids in out/network/elements.tsv. Money lines are drawn the same width (their amounts
mix awards, payments, ledger lines and recommendations, which are not one measure); each carries its amount and verb.
Text widths are measured in the browser before wrapping; after rendering, every text line is read back and the build stops
on any text outside the canvas or over another text.
Run (from the repository root): python3 -I -B build/signers_map.py --out <folder> [--browser chrome|chromium]
(Ported from the builder's script as it stood for the posted figure: paths, arguments and the browser choice only; see build/ORIGINS.tsv.)
"""
import datetime as dt
import html
import json
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rulecount  # noqa: E402

import argparse
_ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
_ap.add_argument("--out", required=True, help="folder to write into (created; never inside record/ or figures/)")
_ap.add_argument("--browser", choices=("chrome", "chromium"), default="chrome",
                 help="chrome: the installed Google Chrome (what made the posted bytes); chromium: Playwright's own Chromium")
ARGS = _ap.parse_args()
PACK = HERE.parent
OUT = Path(ARGS.out).resolve() / "signers-map"
OUT.mkdir(parents=True, exist_ok=True)
ROWS, R = rulecount.read_record(PACK / "record" / "record_signers_map.tsv")
C = rulecount.counts(ROWS)
C_NOS = rulecount.counts(ROWS, ("schmidt",))
PIPES = {p["id"]: p for p in rulecount.pipes(ROWS)}

# ------------------------------------------------------------------ look (paper, ink, three route colors validated with the dataviz validator)
W, PX_OUT = 2400, 3000
SCALE = PX_OUT / W
M = 50
PAPER, INK, MUTED, PANEL, DARK, LIGHT, RULE = "#f6f3ec", "#1c1d1b", "#55584f", "#e8e4d9", "#1b1c1b", "#d4d5cd", "#c9c5b8"
ROUTE = {"moskovitz": "#e0601c", "tallinn": "#1f6fd1", "schmidt": "#00a383", "outside": "#9a968c"}
TINT = {"moskovitz": "#f7e2d6", "tallinn": "#dde7f6", "schmidt": "#d6efe8", "outside": "#ece9e1"}
ON_DARK, ON_DARK2 = "#f7f4ee", "#d4d5cd"
FONT = "Inter, 'Inter Display', 'Liberation Sans', Arial, sans-serif"


def lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


for fg, bg in ((INK, PAPER), (MUTED, PAPER), (INK, PANEL), (MUTED, PANEL), (ON_DARK, DARK), (ON_DARK2, DARK),
               (INK, TINT["moskovitz"]), (INK, TINT["tallinn"]), (INK, TINT["schmidt"]), (MUTED, TINT["moskovitz"]),
               (MUTED, TINT["tallinn"]), (MUTED, TINT["schmidt"]), (MUTED, TINT["outside"])):
    if contrast(fg, bg) < 4.5:
        sys.exit(f"contrast {fg} on {bg} is {contrast(fg, bg):.2f}, under 4.5")

AP = {1: "Jan.", 2: "Feb.", 3: "March", 4: "April", 5: "May", 6: "June", 7: "July", 8: "Aug.", 9: "Sept.", 10: "Oct.", 11: "Nov.", 12: "Dec."}


def apd(iso):
    d = dt.date.fromisoformat(iso)
    return f"{AP[d.month]} {d.day}, {d.year}"


def usd(n):
    return f"${int(n):,}"


def esc(s):
    return html.escape(s, quote=False)


# ------------------------------------------------------------------ elements: every text drawn is registered with its record ids
STR = {}


def S(eid, kind, text, src):
    if eid in STR:
        sys.exit(f"duplicate element {eid}")
    STR[eid] = (kind, text, src)


N = {r["id"].split(".")[1]: r for r in ROWS if r["kind"] == "signer_name"}
TITLE = {r["id"].split(".")[1]: r["value"] for r in ROWS if r["kind"] == "signer_title"}
BODY = {r["id"].split(".")[1]: r["value"] for r in ROWS if r["kind"] == "signer_body"}
SG = rulecount.signer_groups(ROWS)
GROUP_BODY = {v: k for k, v in rulecount.BODY_KEY.items()}
P = PIPES

NUMW = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
S("kicker", "kicker", f"THE LETTER OF {apd('2026-11-18').upper()} ASKING THE JUSTICE DEPARTMENT TO INVESTIGATE NVIDIA · "
  "WHO FUNDS THE SIGNERS' GROUPS · MONEY ON RECORD", "letter.date; letter.ask")
S("title", "title", f"{C['rule_wo']} of the {C['total']} signers sign for groups with money on record from funders tied to "
  f"{NUMW[C['investors']]} of Anthropic's Series A investors; {C['rule_w']} counting Hudson's biodefense-commission money",
  "rulecount (ii) and (iii); letter.signers; inv.tallinn; inv.moskovitz; inv.schmidt; pipe.gv.hudson")
S("subtitle", "subtitle", "Left to right: Anthropic's own page on its May 2021 Series A; the investors it names whose foundations or funds "
  "reach a signer's group; those funders, each tied to its investor by its own record; the eleven groups the letter prints; the "
  f"{C['total']} signers; the letter. Every money line carries its record: awarded, paid, disbursed or recommended.",
  "anth.published; veh.*; letter.signers; pipe.*")
# the count strip: 6 + 3 + 1 + 5 = 15
n_other = C["rule_wo"] - C["list_only"]
tallinn_groups = sorted({p["group"] for p in P.values() if p["vehicle"] in ("ledger", "sff")})
schmidt_groups = sorted({p["group"] for p in P.values() if p["vehicle"] == "schmidt"})
S("n1.big", "number", str(C["list_only"]), "rulecount (i)")
S("n1.cap", "number_caption", f"sign for {NUMW[C['list_groups']]} groups with awards on Coefficient Giving's list (formerly Open Philanthropy)",
  "rulecount (i); veh.cg.former")
S("n2.big", "number", f"+{n_other}", "rulecount (ii) - (i)")
S("n2.cap", "number_caption", f"for groups with money from Jaan Tallinn's ledger or fund ({len(tallinn_groups)}) or Eric Schmidt's fund "
  f"({len(schmidt_groups)})", "pipe.ledger.caisaf; pipe.sff.encode.*; pipe.schmidt.fdd")
S("n3.big", "number", f"+{C['rule_w'] - C['rule_wo']}", "rulecount (iii) - (ii)")
S("n3.cap", "number_caption", "Hudson: Good Ventures' payments for the biodefense commission it housed as fiscal sponsor",
  "pipe.gv.hudson; hudson.fiscal")
S("n4.big", "number", str(C["total"] - C["rule_w"]), "rulecount: total - (iii)")
S("n4.cap", "number_caption", f"with no such money on record: {C['none_signers']} at groups, {C['former']} sign with a former title and no group",
  "rulecount none_signers; former")
S("n.nos", "number_caption", f"Without Eric Schmidt's fund: {C_NOS['rule_wo']}, and {C_NOS['rule_w']} counting Hudson.", "rulecount without schmidt")
S("col.left", "column_head", "ANTHROPIC'S PAGE · ITS INVESTORS · THEIR FUNDERS", "anth.page")
S("col.groups", "column_head", "THE GROUPS THE LETTER PRINTS · MONEY ON RECORD", "signer.*.body; pipe.*")
S("col.signers", "column_head", "THE SIGNERS, AS THE LETTER PRINTS THEM", "signer.*")

# Anthropic
S("anth.name", "node_dark", "Anthropic", "anth.page")
S("anth.round", "node_dark_sub", f"{R['anth.round']['value']}, its own page, {R['anth.published']['value']}", "anth.round; anth.published")
S("anth.also", "node_dark_small", f"The page also names {R['inv.mcclave']['value']} and {R['inv.cerr']['value']}: in no funding record "
  "of these groups read here.", "inv.mcclave; inv.cerr")
S("anth.arrow", "node_dark_small", "Gray arrows: money invested in Anthropic, not money from it.", "inv.*")
INV = {"moskovitz": "inv.moskovitz", "tallinn": "inv.tallinn", "schmidt": "inv.schmidt"}
for k, rid in INV.items():
    S(f"inv.{k}.name", "node_name", R[rid]["value"], rid)
    S(f"inv.{k}.role", "node_sub", R[rid]["extra"], rid)
# funders
VEH = ["cg", "gv", "ledger", "sff", "fli", "schmidt"]
VROUTE = {"cg": "moskovitz", "gv": "moskovitz", "ledger": "tallinn", "sff": "tallinn", "schmidt": "schmidt", "fli": "outside"}
S("veh.cg.name", "node_name", R["veh.cg"]["value"], "veh.cg")
S("veh.cg.former", "node_sub", R["veh.cg.former"]["value"], "veh.cg.former")
S("veh.cg.tie", "node_tie", f"serves Good Ventures \"{R['veh.cg']['extra']}\" (its about page)", "veh.cg")
S("veh.gv.name", "node_name", R["veh.gv"]["value"], "veh.gv")
S("veh.gv.tie", "node_tie", f"\"{R['veh.gv']['extra']}\" (Coefficient Giving's release)", "veh.gv")
S("veh.ledger.name", "node_name", R["veh.ledger"]["value"], "veh.ledger")
S("veh.ledger.tie", "node_tie", f"{R['veh.ledger']['extra']}; last line {apd(R['veh.ledger.last']['value'])}", "veh.ledger; veh.ledger.last")
S("veh.sff.name", "node_name", R["veh.sff"]["value"], "veh.sff")
S("veh.sff.tie", "node_tie", f"\"{R['veh.sff']['extra']}\" (its own pages)", "veh.sff")
S("veh.schmidt.name", "node_name", R["veh.schmidt"]["value"], "veh.schmidt")
S("veh.schmidt.tie", "node_tie", f"{R['veh.schmidt']['extra']} (its tax returns, 2022-2024)", "veh.schmidt")
S("veh.fli.name", "node_name", R["veh.fli"]["value"], "veh.fli")
S("veh.fli.out", "node_out", "OUTSIDE THE RULE", "veh.fli")
fl = R["veh.fli.sum"]
S("veh.fli.tie", "node_tie", f"Tallinn's ledger lists gifts to it, {fl['extra']}: {usd(fl['value'])}; none after. No record read makes its grants his.",
  "veh.fli.sum; veh.fli.last; veh.fli")

# groups and their money rows
GROUPS = ["govai", "ifp", "fai", "ari", "cfr", "hudson", "caisaf", "encode", "fdd", "dp", "tip"]
for g in GROUPS:
    S(f"group.{g}.name", "group_name", GROUP_BODY[g], ";".join(f"signer.{n}.body" for n, gg in SG.items() if gg == g))
MONEY = {}   # group -> list of (pipe id, line1 element, line2 element)
CGL = "Coefficient Giving's list as saved Nov. 25, 2026"
for g in ("govai", "ifp", "fai", "ari", "cfr"):
    p = P[f"pipe.cg.{g}"]
    S(f"m.{g}.1", "money", f"{usd(p['amount'])} awarded", p["id"])
    extra = f", for a \"{p['purpose']}\"" if p["purpose"] else ""
    S(f"m.{g}.2", "money_sub", f"{p['grants']} grant{'s' if p['grants'] != 1 else ''}, {p['years']}{extra}, on Coefficient Giving's list", p["id"])
    MONEY[g] = [(p["id"], f"m.{g}.1", f"m.{g}.2")]
p = P["pipe.gv.hudson"]
S("m.hudson.1", "money", f"{usd(p['amount'])} paid", p["id"])
S("m.hudson.2", "money_sub", f"by Good Ventures, {p['years']}, every payment marked \"{p['purpose']}\", the commission Hudson housed "
  f"as fiscal sponsor (its words in 2020 and 2022: \"{R['hudson.fiscal']['value']}\")", "pipe.gv.hudson; hudson.fiscal")
MONEY["hudson"] = [(p["id"], "m.hudson.1", "m.hudson.2")]
p = P["pipe.ledger.caisaf"]
S("m.caisaf.1", "money", f"{usd(p['amount'])} disbursed", p["id"])
S("m.caisaf.2", "money_sub", f"by Jaan Tallinn, {p['lines']} lines, {p['years']}, on his own ledger; none on Coefficient Giving's list", p["id"])
MONEY["caisaf"] = [(p["id"], "m.caisaf.1", "m.caisaf.2")]
p24, p25 = P["pipe.sff.encode.2024"], P["pipe.sff.encode.2025"]
S("m.encode.1", "money", f"{usd(p24['amount'])} (2024), {usd(p25['amount'])} (2025) recommended", "pipe.sff.encode.2024; pipe.sff.encode.2025")
S("m.encode.2", "money_sub", "by the Survival and Flourishing Fund, in its tables for the funder Jaan Tallinn", "pipe.sff.encode.2024; pipe.sff.encode.2025")
pf = P["pipe.fli.encode"]
S("m.encode.3", "money_out", f"{usd(pf['amount'])} recommended, {pf['years']}", pf["id"])
S("m.encode.4", "money_sub", "by the Future of Life Institute: outside the rule", pf["id"])
MONEY["encode"] = [("pipe.sff.encode", "m.encode.1", "m.encode.2"), (pf["id"], "m.encode.3", "m.encode.4")]
p = P["pipe.schmidt.fdd"]
S("m.fdd.1", "money", f"{usd(p['amount'])} paid", p["id"])
S("m.fdd.2", "money_sub", f"by Eric Schmidt's fund, $100,000 a year, {p['years']}, every payment for the \"{p['purpose'].upper()}\"", p["id"])
MONEY["fdd"] = [(p["id"], "m.fdd.1", "m.fdd.2")]
for g, rid in (("dp", "none.dp"), ("tip", "none.tip")):
    S(f"m.{g}.1", "money_none", "No money on record from the funders searched", rid)
MONEY["dp"] = [(None, "m.dp.1", "m.dp.2")]
MONEY["tip"] = [(None, "m.tip.1", "m.tip.2")]
S("m.dp.2", "money_sub", "its own 2022 disclosure names Omidyar Network, Democracy Fund Voice, Open Society Policy Center", "none.dp")
S("m.tip.2", "money_sub", "its donors are not public: its returns list them as \"RESTRICTED\"", "none.tip")
pc = P["pipe.cg.cais"]
S("sister.name", "sister_name", "Center for AI Safety", "pipe.cg.cais")
S("sister.tag", "money_sub", "the Action Fund's sister charity; no signer's group", "pipe.cg.cais")
S("m.sister.1", "money_small", f"{usd(pc['amount'])} awarded", pc["id"])
S("m.sister.2", "money_sub", f"{pc['grants']} grants, {pc['years']}, on Coefficient Giving's list; the last, {apd(pc['last_date'])}, an \"Exit Grant\"", pc["id"])

# signers
for n in N:
    S(f"s.{n}.name", "signer_name", N[n]["value"], f"signer.{n}.name")
    S(f"s.{n}.title", "signer_title", TITLE[n] if SG[n] else f"{TITLE[n]}, {BODY[n]}", f"signer.{n}.title" + ("" if SG[n] else f"; signer.{n}.body"))
S("former.head", "column_head", "SIGN WITH A FORMER TITLE · NO GROUP", "rulecount former")
# the letter
S("hub.kicker", "hub_kicker", "THE LETTER", "letter.date")
S("hub.date", "hub_date", R["letter.date"]["value"], "letter.date")
S("hub.ask", "hub", f"Asks the Justice Department \"{R['letter.ask']['value']}\"", "letter.ask")
S("hub.n", "hub_n", str(C["total"]), "letter.signers")
S("hub.n.cap", "hub", "signers", "letter.signers")
S("hub.host", "hub", f"Posted on {R['letter.host']['value']}. It names no funder.", "letter.host; letter.no_funder")
S("hub.caveat", "hub", f"Its own words: the department's investigations into the smuggling cases \"{R['letter.caveat']['value']}\"", "letter.caveat")

# key and foot
S("key.m", "key", "Good Ventures and Coefficient Giving (Dustin Moskovitz)", "veh.gv; veh.cg")
S("key.t", "key", "Tallinn's ledger and the Survival and Flourishing Fund", "veh.ledger; veh.sff")
S("key.s", "key", "Eric Schmidt's fund", "veh.schmidt")
S("key.h", "key", "money for a commission the group housed as fiscal sponsor", "pipe.gv.hudson")
S("key.o", "key", "outside the rule", "veh.fli")
S("key.dot", "key", "tied by the rule", "rulecount")
S("key.ring", "key", "no such money on record, or no group", "rulecount")
S("key.w", "key", "Every money line is drawn the same width; its amount is printed.", "pipe.*")
S("foot.req", "foot_bold", "An award to a body is not money to a person. The letter names no funder, and no record shows a funder asked for it.",
  "letter.no_funder")
S("foot.rule", "foot", "The rule. The investors are those Anthropic's own Series A page names: \"The Series A round was led by Jaan Tallinn\", "
  "and Dustin Moskovitz and Eric Schmidt are named among those taking part. A funder is inside when its own record ties it to one of them "
  "(the tie is printed in its box). An investment in Anthropic is not Anthropic's money; nothing here is money from Anthropic.",
  "inv.tallinn; inv.moskovitz; inv.schmidt; veh.*")
S("foot.same", "foot", "Tallinn's ledger and the Survival and Flourishing Fund's figures are partly the same money and are never added: the "
  "Action Fund's line is the ledger's; Encode's are the fund's, and the ledger's $10,000 and $234,000 to Encode are inside them.",
  "encode.ledger_inside; caisaf.sff_same")
S("foot.kinds", "foot", f"Awarded: {CGL}, whole group, all years and purposes. Paid: a tax filing's schedule of grants paid. Disbursed: "
  f"Tallinn's own ledger, whose last line is dated {apd(R['veh.ledger.last']['value'])}. Recommended: the fund's or the Institute's own table. "
  f"The biodefense commission's support page, as saved {apd(R['hudson.support']['extra'])}, names New Venture Fund as its fiscal sponsor.",
  "pipe.*; veh.ledger.last; hudson.support")
S("foot.none", "foot", "No such money on record (Demand Progress, Tech Integrity Project): none found in Coefficient Giving's list, Good "
  "Ventures' and the Open Philanthropy funds' filings, Tallinn's ledger, the Survival and Flourishing Fund, the Future of Life Institute, "
  "Founders Pledge, Longview, Effective Ventures, the Centre for Effective Altruism and Manifund, or the Schmidt fund's filings for 2020 to 2024.",
  "none.dp; none.tip; none.schmidt_search")
S("foot.src", "foot", "Sources: Anthropic's Series A page; Coefficient Giving's release and about page and its grant list as saved Nov. 25, 2026; "
  "Good Ventures' and the Schmidt fund's Forms 990-PF; Jaan Tallinn's published ledger; the Survival and Flourishing Fund's 2024 and 2025 tables; "
  "the Future of Life Institute's 2024 grants page; the Bipartisan Commission on Biodefense's releases of 2020 and 2022 and its support page; "
  "the letter as posted on ari.us. Built Dec. 7, 2026.", "anth.page; veh.*; pipe.*; hudson.*; letter.address")

SIZES = {"kicker": (14.5, 700), "title": (40, 800), "subtitle": (19, 400), "number": (54, 800), "number_caption": (16, 400),
         "column_head": (13, 700), "node_dark": (30, 800), "node_dark_sub": (15, 400), "node_dark_small": (13, 400),
         "node_name": (17, 700), "node_sub": (14, 400), "node_tie": (13.5, 400), "node_out": (12, 700),
         "group_name": (18.5, 700), "money": (17.5, 800), "money_out": (16, 700), "money_small": (15, 700), "money_none": (15, 700),
         "money_sub": (13, 400), "sister_name": (15, 700), "signer_name": (17.5, 700), "signer_title": (13, 400),
         "hub_kicker": (13, 700), "hub_date": (26, 800), "hub": (14.5, 400), "hub_n": (46, 800), "key": (14, 400),
         "foot": (14, 400), "foot_bold": (16, 700)}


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


def wrap(text, size, weight, maxw):
    out, cur = [], ""
    for w_ in text.split(" "):
        t = (cur + " " + w_).strip()
        if not cur or width(t, size, weight) * 1.01 <= maxw:
            cur = t
        else:
            out.append(cur)
            cur = w_
    if cur:
        out.append(cur)
    return out


def lines_of(eid, maxw):
    return wrap(STR[eid][1], *size_of(eid), maxw)


def lh_of(eid):
    return round(size_of(eid)[0] * 1.3, 1)


# ------------------------------------------------------------------ drawing
SV, BACK, E = [], [], []


def text(eid, x, y, maxw=None, fill=INK, anchor="start", spacing=None, lh=None):
    kind, s_, src = STR[eid]
    size, weight = size_of(eid)
    lines = wrap(s_, size, weight, maxw) if maxw else [s_]
    lh = lh or lh_of(eid)
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    sp = "".join(f'<tspan x="{x:.1f}" dy="{0 if i == 0 else lh}">{esc(l)}</tspan>' for i, l in enumerate(lines))
    SV.append(f'<text data-el="{eid}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
              f'text-anchor="{anchor}"{ls}>{sp}</text>')
    E.append(dict(id=eid, kind=kind, text=s_, source=src))
    return y + (len(lines) - 1) * lh, lines


def curve(x0, y0, x1, y1, w_, col, op=1.0, dash="", back=True, marker=""):
    mx = (x0 + x1) / 2
    d = f' stroke-dasharray="{dash}"' if dash else ""
    mk = f' marker-end="url(#{marker})"' if marker else ""
    s = (f'<path d="M{x0:.1f},{y0:.1f} C{mx:.1f},{y0:.1f} {mx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}" fill="none" stroke="{col}" '
         f'stroke-width="{w_:.1f}" stroke-opacity="{op}"{d}{mk}/>')
    (BACK if back else SV).append(s)


def rect(x, y, w_, h_, fill, rx=8, stroke=None, dash=None, sw=1.5):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    SV.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w_:.1f}" height="{h_:.1f}" rx="{rx}" fill="{fill}"{st}{ds}/>')


def build():
    SV.clear(), BACK.clear(), E.clear()
    IW = W - 2 * M
    y = M + 16
    text("kicker", M, y, fill=MUTED, spacing="2.2")
    yt, _ = text("title", M, y + 52, maxw=IW, lh=48)
    ys, _ = text("subtitle", M, yt + 36, maxw=IW - 40, lh=25, fill=MUTED)
    # ---- count strip: 6 + 3 + 1 + 5 = 15
    y = ys + 80
    x = M
    sw = {1: [ROUTE["moskovitz"]], 2: [ROUTE["tallinn"], ROUTE["schmidt"]], 3: ["hud"], 4: ["ring"]}
    capw = {1: 330, 2: 350, 3: 370, 4: 370}
    for i in (1, 2, 3, 4):
        bx = x
        for j, col in enumerate(sw[i]):
            if col == "hud":
                SV.append(f'<line x1="{bx}" y1="{y - 50}" x2="{bx + 30}" y2="{y - 50}" stroke="{ROUTE["moskovitz"]}" stroke-width="6" stroke-dasharray="7 5"/>')
            elif col == "ring":
                SV.append(f'<circle cx="{bx + 8}" cy="{y - 50}" r="7" fill="{PAPER}" stroke="{MUTED}" stroke-width="2"/>')
            else:
                SV.append(f'<line x1="{bx + j * 36}" y1="{y - 50}" x2="{bx + j * 36 + 30}" y2="{y - 50}" stroke="{col}" stroke-width="6"/>')
        big = f"n{i}.big"
        text(big, x, y + 6, fill=INK)
        bw = width(STR[big][1], *size_of(big))
        text(f"n{i}.cap", x + bw + 14, y - 22, maxw=capw[i], lh=20, fill=MUTED)
        x += bw + 14 + capw[i] + 44
    text("n.nos", x, y - 2, maxw=W - M - x, lh=20, fill=MUTED)
    top = y + 62
    # ---- columns
    XA0, XA1 = M, M + 210
    XB0, XB1 = M + 262, M + 462
    XC0, XC1 = M + 514, M + 834
    XD0, XD1 = M + 970, M + 1560
    XE0, XE1 = M + 1630, M + 2000
    XF0, XF1 = W - M - 236, W - M
    text("col.left", XA0, top, fill=MUTED, spacing="1.4")
    text("col.groups", XD0, top, fill=MUTED, spacing="1.4")
    text("col.signers", XE0, top, fill=MUTED, spacing="1.4")
    y0 = top + 24
    GW = XD1 - XD0
    INNER = GW - 36
    SROW, SROW_F = 44, 56
    G = {}
    y = y0
    for g in GROUPS:
        if g == "caisaf":                     # the sister charity's small node sits just above the Action Fund
            sx0 = XD0 + 40
            l2 = lines_of("m.sister.2", XD1 - sx0 - 28)
            h = 12 + 18 + 22 + 6 + len(l2) * lh_of("m.sister.2") + 8
            G["sister"] = dict(y0=y, y1=y + h, x0=sx0)
            y += h + 8
        nw = width(STR[f"group.{g}.name"][1], *size_of(f"group.{g}.name"))
        rows = []
        h = 12
        for i, (pid, e1, e2) in enumerate(MONEY[g]):
            w1 = width(STR[e1][1], *size_of(e1))
            same = i == 0 and nw + w1 + 24 <= INNER          # the amount on the name's line, right-aligned, where it fits
            if i == 0 and not same:
                h += 24                                       # the name's own line
            ly = y + h + 18
            n2 = len(lines_of(e2, INNER))
            rows.append(dict(pid=pid, e1=e1, e2=e2, y=ly, same=same, n2=n2))
            h += 24 + n2 * lh_of(e2) + 4
        h += 8
        ns = sum(1 for n in SG if SG[n] == g)
        h = max(h, ns * SROW + 8)
        G[g] = dict(y0=y, y1=y + h, rows=rows)
        y += h + 10
    groups_bottom = y - 10
    # ---- signers, centered on their group; the former titles after the last group
    SPOS = {}
    prev = y0 - 8
    for g in GROUPS:
        ss = [n for n in sorted(SG, key=int) if SG[n] == g]
        cy = (G[g]["y0"] + G[g]["y1"]) / 2
        start = max(prev, cy - len(ss) * SROW / 2)
        for i, n in enumerate(ss):
            SPOS[n] = start + i * SROW + SROW / 2
        if ss:
            prev = start + len(ss) * SROW
    former_head_y = prev + 26
    for i, n in enumerate([n for n in sorted(SG, key=int) if SG[n] is None]):
        SPOS[n] = former_head_y + 14 + i * SROW_F + SROW_F / 2
    signers_bottom = max(SPOS.values()) + SROW_F / 2
    # ---- funders: centered on their pipes' landing rows
    land = {}
    for g in GROUPS:
        for r in G[g]["rows"]:
            if r["pid"]:
                land[r["pid"]] = r["y"] - 6
    land["pipe.cg.cais"] = G["sister"]["y0"] + 12 + 18 + 32
    VTARGET = {"cg": [land[f"pipe.cg.{g}"] for g in ("govai", "ifp", "fai", "ari", "cfr")], "gv": [land["pipe.gv.hudson"]],
               "ledger": [land["pipe.ledger.caisaf"]], "sff": [land["pipe.sff.encode"]], "fli": [land["pipe.fli.encode"]],
               "schmidt": [land["pipe.schmidt.fdd"]]}
    VW = XC1 - XC0 - 26
    V = {}
    prevb = y0
    for v in VEH:
        parts = [f"veh.{v}.name"] + ([f"veh.{v}.former"] if v == "cg" else []) + ([f"veh.{v}.out"] if v == "fli" else []) + [f"veh.{v}.tie"]
        h = 12 + sum(len(lines_of(p_, VW)) * lh_of(p_) + 4 for p_ in parts) + 12
        cy = sum(VTARGET[v]) / len(VTARGET[v])
        vy0 = max(prevb + 12, cy - h / 2)
        V[v] = dict(y0=vy0, y1=vy0 + h, parts=parts)
        prevb = vy0 + h
    # ---- investors: centered on their funders
    IVT = {"moskovitz": ["gv"], "tallinn": ["ledger", "sff"], "schmidt": ["schmidt"]}
    I = {}
    prevb = y0
    IWD = XB1 - XB0 - 24
    for k in ("moskovitz", "tallinn", "schmidt"):
        h = 12 + len(lines_of(f"inv.{k}.name", IWD)) * lh_of(f"inv.{k}.name") + 4 + len(lines_of(f"inv.{k}.role", IWD)) * lh_of(f"inv.{k}.role") + 12
        cy = sum((V[v]["y0"] + V[v]["y1"]) / 2 for v in IVT[k]) / len(IVT[k])
        iy0 = max(prevb + 16, cy - h / 2)
        I[k] = dict(y0=iy0, y1=iy0 + h)
        prevb = iy0 + h
    # ---- Anthropic, centered on the investors
    AW = XA1 - XA0 - 26
    ah = 20 + 34 + len(lines_of("anth.round", AW)) * lh_of("anth.round") + 14 + len(lines_of("anth.also", AW)) * lh_of("anth.also") + 10 \
        + len(lines_of("anth.arrow", AW)) * lh_of("anth.arrow") + 16
    acy = (I["moskovitz"]["y0"] + I["schmidt"]["y1"]) / 2
    ay0 = max(y0, acy - ah / 2)
    # ---- the letter, centered on the signers
    HW = XF1 - XF0 - 36
    hh = 30 + 34 + len(lines_of("hub.ask", HW)) * lh_of("hub.ask") + 22 + 56 + 14 + len(lines_of("hub.host", HW)) * lh_of("hub.host") + 14 \
        + len(lines_of("hub.caveat", HW)) * lh_of("hub.caveat") + 26
    hcy = (min(SPOS.values()) + max(SPOS.values())) / 2
    hy0 = max(y0, hcy - hh / 2)
    map_bottom = max(groups_bottom, signers_bottom, V["schmidt"]["y1"], I["schmidt"]["y1"], ay0 + ah, hy0 + hh)

    # ======== draw: Anthropic
    rect(XA0, ay0, XA1 - XA0, ah, DARK, rx=10)
    ya, _ = text("anth.name", XA0 + 13, ay0 + 38, fill=ON_DARK)
    ya, _ = text("anth.round", XA0 + 13, ya + 28, maxw=AW, fill=ON_DARK2)
    ya, _ = text("anth.also", XA0 + 13, ya + 28, maxw=AW, fill=ON_DARK2)
    text("anth.arrow", XA0 + 13, ya + 26, maxw=AW, fill=ON_DARK2)
    SV.insert(0, '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                 f'<path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker></defs>')
    # investors, with gray arrows INTO Anthropic
    for i, k in enumerate(("moskovitz", "tallinn", "schmidt")):
        iy0, iy1 = I[k]["y0"], I[k]["y1"]
        rect(XB0, iy0, XB1 - XB0, iy1 - iy0, PANEL, rx=8)
        rect(XB0, iy0, 6, iy1 - iy0, ROUTE[k], rx=3)
        yi, _ = text(f"inv.{k}.name", XB0 + 16, iy0 + 28, maxw=IWD)
        text(f"inv.{k}.role", XB0 + 16, yi + 20, maxw=IWD, fill=MUTED)
        ty = ay0 + ah * (0.3 + 0.2 * i)
        curve(XB0 - 2, (iy0 + iy1) / 2, XA1 + 10, ty, 2.2, MUTED, 0.9, marker="arr")
    # funders
    for v in VEH:
        vy0, vy1 = V[v]["y0"], V[v]["y1"]
        out = v == "fli"
        rect(XC0, vy0, XC1 - XC0, vy1 - vy0, PAPER if out else TINT[VROUTE[v]], rx=8, stroke=ROUTE["outside"] if out else None,
             dash="6 4" if out else None)
        if not out:
            rect(XC0, vy0, 6, vy1 - vy0, ROUTE[VROUTE[v]], rx=3)
        yv = vy0 + 28
        for part in V[v]["parts"]:
            yv, _ = text(part, XC0 + 16, yv, maxw=VW, fill=INK if part.endswith(".name") else MUTED)
            yv += lh_of(part) + 4
    for k, vs in IVT.items():
        for v in vs:
            curve(XB1, (I[k]["y0"] + I[k]["y1"]) / 2, XC0, (V[v]["y0"] + V[v]["y1"]) / 2, 3, ROUTE[k], 0.95)
    # Good Ventures -> Coefficient Giving (its staff): a link between the two boxes
    SV.append(f'<line x1="{XC0 + 40}" y1="{V["gv"]["y0"]:.1f}" x2="{XC0 + 40}" y2="{V["cg"]["y1"]:.1f}" stroke="{ROUTE["moskovitz"]}" stroke-width="3"/>')
    # Tallinn -> the Future of Life Institute (gifts TO it, on his ledger): dotted gray, from his own node
    curve(XB1, (I["tallinn"]["y0"] + I["tallinn"]["y1"]) / 2 + 14, XC0, (V["fli"]["y0"] + V["fli"]["y1"]) / 2, 2.2, ROUTE["outside"], 1, dash="2 4")
    # ---- groups
    for g in GROUPS:
        gy0, gy1 = G[g]["y0"], G[g]["y1"]
        none = g in ("dp", "tip")
        rect(XD0, gy0, GW, gy1 - gy0, PAPER if none else PANEL, rx=8, stroke=MUTED if none else None, dash="6 4" if none else None)
        text(f"group.{g}.name", XD0 + 18, gy0 + 30)
        for r in G[g]["rows"]:
            fill = MUTED if (none or r["e1"] == "m.encode.3") else INK
            if r["same"]:
                text(r["e1"], XD1 - 18, r["y"], fill=fill, anchor="end")
            else:
                text(r["e1"], XD0 + 18, r["y"], fill=fill)
            text(r["e2"], XD0 + 18, r["y"] + 20, maxw=INNER, fill=MUTED)
    sg_ = G["sister"]
    rect(sg_["x0"], sg_["y0"], XD1 - sg_["x0"], sg_["y1"] - sg_["y0"], PAPER, rx=6, stroke=ROUTE["moskovitz"], dash="3 3", sw=1.2)
    text("sister.name", sg_["x0"] + 14, sg_["y0"] + 22)
    text("sister.tag", sg_["x0"] + 14 + width(STR["sister.name"][1], *size_of("sister.name")) + 10, sg_["y0"] + 22, fill=MUTED)
    text("m.sister.1", sg_["x0"] + 14, sg_["y0"] + 22 + 22)
    text("m.sister.2", sg_["x0"] + 14, sg_["y0"] + 22 + 22 + 20, maxw=XD1 - sg_["x0"] - 28, fill=MUTED)
    # ---- money pipes: funder right edge -> the row in the group box
    outs = {}
    for pid in land:
        v = {"pipe.sff.encode": "sff"}.get(pid) or P[pid]["vehicle"]
        outs.setdefault(v, []).append(pid)
    for v, pids in outs.items():
        pids.sort(key=lambda q: land[q])
        vy0, vy1 = V[v]["y0"], V[v]["y1"]
        for i, pid in enumerate(pids):
            sy = vy0 + (vy1 - vy0) * (i + 1) / (len(pids) + 1)
            tx = XD0 if pid != "pipe.cg.cais" else sg_["x0"]
            if pid == "pipe.gv.hudson":
                curve(XC1, sy, tx, land[pid], 5, ROUTE["moskovitz"], 0.95, dash="10 6")
            elif pid == "pipe.cg.cais":
                curve(XC1, sy, tx, land[pid], 2.2, ROUTE["moskovitz"], 0.9, dash="4 4")
            elif pid == "pipe.fli.encode":
                curve(XC1, sy, tx, land[pid], 3, ROUTE["outside"], 1, dash="6 5")
            else:
                curve(XC1, sy, tx, land[pid], 5, ROUTE[VROUTE[v]], 0.9)
            SV.append(f'<circle cx="{tx:.1f}" cy="{land[pid]:.1f}" r="4.5" fill="{ROUTE["outside"] if pid == "pipe.fli.encode" else ROUTE[VROUTE[v]]}"/>')
    # ---- signers
    tied_wo, tied_w = set(C["signers_wo"]), set(C["signers_w"])
    route_of = {}
    for p_ in P.values():
        if p_["vehicle"] in rulecount.VEHICLE_INVESTOR and not p_.get("outside"):
            route_of.setdefault(p_["group"], rulecount.VEHICLE_INVESTOR[p_["vehicle"]])
    text("former.head", XE0, former_head_y, fill=MUTED, spacing="1.2")
    TW = XE1 - XE0 - 26
    ymin, ymax = min(SPOS.values()), max(SPOS.values())
    for n, cy in SPOS.items():
        g = SG[n]
        mx = XE0 + 8
        if n in tied_wo:
            SV.append(f'<circle cx="{mx}" cy="{cy - 6:.1f}" r="7.5" fill="{ROUTE[route_of[g]]}"/>')
        elif n in tied_w:
            SV.append(f'<circle cx="{mx}" cy="{cy - 6:.1f}" r="6.5" fill="{PAPER}" stroke="{ROUTE["moskovitz"]}" stroke-width="3.2" stroke-dasharray="3.5 2.5"/>')
        else:
            SV.append(f'<circle cx="{mx}" cy="{cy - 6:.1f}" r="6.5" fill="{PAPER}" stroke="{MUTED}" stroke-width="2"/>')
        yn, _ = text(f"s.{n}.name", XE0 + 24, cy, fill=INK if (n in tied_w) else MUTED)
        text(f"s.{n}.title", XE0 + 24, yn + 17, maxw=TW, fill=MUTED)
        if g:
            gy = (G[g]["y0"] + G[g]["y1"]) / 2
            curve(XD1, gy, XE0 - 2, cy - 6, 1.8, MUTED, 0.85)
        curve(XE1 + 4, cy - 6, XF0, hy0 + 90 + (cy - ymin) / max(1, ymax - ymin) * (hh - 180), 1.4, "#8c8678", 0.7)
    # ---- the letter
    rect(XF0, hy0, XF1 - XF0, hh, DARK, rx=12)
    hx = XF0 + 18
    yh, _ = text("hub.kicker", hx, hy0 + 30, fill=ON_DARK2, spacing="2")
    yh, _ = text("hub.date", hx, yh + 34, fill=ON_DARK)
    yh, _ = text("hub.ask", hx, yh + 26, maxw=HW, fill=ON_DARK2)
    yh, _ = text("hub.n", hx, yh + 62, fill=ON_DARK)
    text("hub.n.cap", hx + width(STR["hub.n"][1], *size_of("hub.n")) + 10, yh, fill=ON_DARK2)
    yh, _ = text("hub.host", hx, yh + 34, maxw=HW, fill=ON_DARK2)
    text("hub.caveat", hx, yh + 30, maxw=HW, fill=ON_DARK2)
    # ---- key (wraps to a second row when it must)
    y = map_bottom + 42
    SV.append(f'<line x1="{M}" y1="{y - 24:.1f}" x2="{W - M}" y2="{y - 24:.1f}" stroke="{LIGHT}" stroke-width="1.5"/>')
    x = M
    for eid, kind_ in (("key.m", ROUTE["moskovitz"]), ("key.t", ROUTE["tallinn"]), ("key.s", ROUTE["schmidt"]), ("key.h", "hud"),
                       ("key.o", "out"), ("key.dot", "dot"), ("key.ring", "ring"), ("key.w", "none")):
        sym = {"dot": 60, "ring": 22, "none": 0}.get(kind_, 42)
        tw = width(STR[eid][1], *size_of(eid))
        if x + sym + tw > W - M:
            x, y = M, y + 28
        if kind_ == "hud":
            SV.append(f'<line x1="{x}" y1="{y - 5}" x2="{x + 34}" y2="{y - 5}" stroke="{ROUTE["moskovitz"]}" stroke-width="5" stroke-dasharray="10 6"/>')
        elif kind_ == "out":
            SV.append(f'<line x1="{x}" y1="{y - 5}" x2="{x + 34}" y2="{y - 5}" stroke="{ROUTE["outside"]}" stroke-width="3" stroke-dasharray="6 5"/>')
        elif kind_ == "dot":
            for j, col in enumerate((ROUTE["moskovitz"], ROUTE["tallinn"], ROUTE["schmidt"])):
                SV.append(f'<circle cx="{x + 7 + j * 18}" cy="{y - 5}" r="6.5" fill="{col}"/>')
        elif kind_ == "ring":
            SV.append(f'<circle cx="{x + 7}" cy="{y - 5}" r="6" fill="{PAPER}" stroke="{MUTED}" stroke-width="2"/>')
        elif kind_ != "none":
            SV.append(f'<line x1="{x}" y1="{y - 5}" x2="{x + 34}" y2="{y - 5}" stroke="{kind_}" stroke-width="5"/>')
        x += sym
        text(eid, x, y, fill=INK if kind_ != "none" else MUTED)
        x += tw + 28
    # ---- foot: the required line across, then two columns
    y += 46
    yf, _ = text("foot.req", M, y, maxw=IW, fill=INK)
    y = yf + 30
    CW = (IW - 50) / 2
    yl = y
    for f in ("foot.rule", "foot.same", "foot.none"):
        yf, _ = text(f, M, yl, maxw=CW, fill=MUTED, lh=19)
        yl = yf + 25
    yr = y
    for f in ("foot.kinds", "foot.src"):
        yf, _ = text(f, M + CW + 50, yr, maxw=CW, fill=MUTED, lh=19)
        yr = yf + 25
    H = int(max(yl, yr) + M - 22)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{html.escape(FONT)}">'
           f'<rect width="{W}" height="{H}" fill="{PAPER}"/>' + "".join(BACK) + "".join(SV) + "</svg>")
    doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>signers network map</title><style>html,body{{margin:0;padding:0;'
           f'background:{PAPER}}}svg{{display:block}}</style></head><body>{svg}</body></html>')
    lay = dict(G={k: {kk: vv for kk, vv in v.items() if kk in ("y0", "y1")} for k, v in G.items()}, V=V, I=I, SPOS=SPOS,
               land=land, letter=dict(y0=hy0, h=hh), anth=dict(y0=ay0, h=ah))
    return doc, H, lay


need_all()
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome") if ARGS.browser == "chrome" else p.chromium.launch()
    pg = br.new_page(viewport={"width": W, "height": 1200}, device_scale_factor=SCALE)
    pg.set_content(f'<html><body style="margin:0;font-family:{FONT}"></body></html>')
    pg.wait_for_timeout(200)
    measure(pg)
    doc, H, lay = build()
    (OUT / "figure.html").write_text(doc, encoding="utf-8")
    pg.set_viewport_size({"width": W, "height": H})
    pg.set_content(doc)
    pg.wait_for_timeout(500)
    boxes = pg.evaluate("""() => Array.from(document.querySelectorAll('text[data-el] tspan')).map(t => {
        const b = t.getBoundingClientRect(); return [t.parentNode.getAttribute('data-el'), b.x, b.y, b.width, b.height]; })""")
    fonts = pg.evaluate("() => document.fonts.check('16px Inter')")
    pg.screenshot(path=str(OUT / "figure.png"), full_page=True)
    br.close()

probs = []
for eid, x, y, w_, h_ in boxes:
    if x < M - 2 or x + w_ > W - M + 2 or y < 0 or y + h_ > H:
        probs.append(f"{eid} outside the canvas ({x:.0f},{y:.0f},{w_:.0f},{h_:.0f})")
for i in range(len(boxes)):
    for j in range(i + 1, len(boxes)):
        a, b = boxes[i], boxes[j]
        if a[0] == b[0]:
            continue
        ox = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
        oy = min(a[2] + a[4], b[2] + b[4]) - max(a[2], b[2])
        if ox > 1 and oy > 3:
            probs.append(f"{a[0]} overlaps {b[0]} ({ox:.0f} x {oy:.0f})")
if not fonts:
    probs.append("Inter not available to the browser")
# boxes must not overlap their neighbours in a column
for col, d in (("groups", {k: v for k, v in lay["G"].items()}), ("funders", lay["V"]), ("investors", lay["I"])):
    ks = sorted(d, key=lambda k: d[k]["y0"])
    for a, b in zip(ks, ks[1:]):
        if d[a]["y1"] > d[b]["y0"] + 0.5:
            probs.append(f"{col}: {a} overlaps {b}")
im = Image.open(OUT / "figure.png")
for wpx in (1200, 560):
    im.resize((wpx, round(im.height * wpx / im.width)), Image.LANCZOS).save(OUT / f"figure_{wpx}.png", optimize=True)
with (OUT / "elements.tsv").open("w", encoding="utf-8", newline="") as fh:
    fh.write("element\tkind\ttext\tsource\n")
    for e in E:
        fh.write("\t".join(x.replace("\t", " ") for x in (e["id"], e["kind"], e["text"], e["source"])) + "\n")
(OUT / "figure_strings.json").write_text(json.dumps({e["id"]: e["text"] for e in E}, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
(OUT / "layout.json").write_text(json.dumps(dict(width_css=W, height_css=H, scale=SCALE, boxes=boxes, problems=probs, layout=lay),
                                            indent=0, default=str) + "\n", encoding="utf-8")
missing = sorted(set(STR) - {e["id"] for e in E})
if missing:
    probs.append(f"registered but not drawn: {missing}")
print(f"figure.png {im.width} x {im.height}; elements {len(E)}; layout problems {len(probs)}")
for pr in probs:
    print("  LAYOUT:", pr)
sys.exit(1 if probs else 0)
