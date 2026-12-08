#!/usr/bin/env python3
"""Draws the wide flow map from record/record_wide_map.tsv and record/counts_wide_map.json.

Six columns, left to right: 1 the source (Anthropic's Series A page; and the one group Anthropic itself announced money for,
drawn below the bodies), 2 the investors the page names, 3 their funders and funds, 4 the bodies with money on record,
5 what the searched bodies put out (counts from the census reader's table; act labels from the machine map's record),
6 where it meets (the letter and its fifteen signers). Every name, number, date and quotation comes from a row of record.tsv
(written by make_record.py from the three records); the words that join them are composed here, and every text element is
listed with its record ids in out/wide/elements.tsv. Money lines are drawn the same width (awards, payments, ledger lines,
recommendations and an announcement are not one measure); each carries its amount and verb.
Text widths are measured in the browser before wrapping; after rendering, every text line is read back and the build stops
on any text outside the canvas or over another text.
Run (from the repository root): python3 -I -B build/wide_map.py --out <folder> [--browser chrome|chromium]
(Ported from the builder's script for version 1: paths, arguments and the browser choice only; see build/ORIGINS.tsv.)
"""
import datetime as dt
import html
import json
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
import argparse
_ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
_ap.add_argument("--out", required=True, help="folder to write into (created; never inside record/ or figures/)")
_ap.add_argument("--browser", choices=("chrome", "chromium"), default="chrome",
                 help="chrome: the installed Google Chrome (what made the posted bytes); chromium: Playwright's own Chromium")
ARGS = _ap.parse_args()
PACK = HERE.parent
OUT = Path(ARGS.out).resolve() / "wide-map"
OUT.mkdir(parents=True, exist_ok=True)
_lines = (PACK / "record" / "record_wide_map.tsv").read_text(encoding="utf-8").splitlines()
_cols = _lines[0].split("\t")
ROWS = [dict(zip(_cols, l.split("\t"))) for l in _lines[1:] if l]
R = {r["id"]: r for r in ROWS}
CJ = json.loads((PACK / "record" / "counts_wide_map.json").read_text(encoding="utf-8"))
CNT, TILE, OTHER, ORDER, SG, ACTS, PFA = CJ["counts"], CJ["tiles"], CJ["other"], CJ["order"], CJ["signer_group"], CJ["acts"], CJ["pfa"]
SEARCHED = set(CJ["searched"])
SC = CJ["schmidt_cais"]


def X(rid):
    return json.loads(R[rid]["extra"] or "{}")


PIPES = {r["id"]: dict(X(r["id"]), id=r["id"]) for r in ROWS if r["kind"] == "pipe"}

# ------------------------------------------------------------------ look (paper, ink, funder-family colors validated with the dataviz validator)
W, PX_OUT = 2800, 4400
SCALE = PX_OUT / W
M = 34
PAPER, INK, MUTED, PANEL, DARK, LIGHT = "#f6f3ec", "#1c1d1b", "#55584f", "#e8e4d9", "#1b1c1b", "#d4d5cd"
ROUTE = {"moskovitz": "#e0601c", "tallinn": "#1f6fd1", "schmidt": "#008f72", "outside": "#9a968c", "anthropic": "#1b1c1b"}
TINT = {"moskovitz": "#f7e2d6", "tallinn": "#dde7f6", "schmidt": "#d6efe8", "outside": "#ece9e1"}
TILEBG = "#efece4"
RECENT = "#b3122e"           # dates Oct. 29, 2026 or later
ON_DARK, ON_DARK2 = "#f7f4ee", "#d4d5cd"
FONT = "Inter, 'Inter Display', 'Liberation Sans', Arial, sans-serif"
VROUTE = {"cg": "moskovitz", "gv": "moskovitz", "ledger": "tallinn", "sff": "tallinn", "schmidt": "schmidt", "fli": "outside"}


def lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


for fg, bg in ((INK, PAPER), (MUTED, PAPER), (INK, PANEL), (MUTED, PANEL), (ON_DARK, DARK), (ON_DARK2, DARK), (RECENT, PAPER),
               (RECENT, TILEBG), (MUTED, TILEBG), (INK, TINT["moskovitz"]), (INK, TINT["tallinn"]), (INK, TINT["schmidt"]),
               (MUTED, TINT["moskovitz"]), (MUTED, TINT["tallinn"]), (MUTED, TINT["schmidt"]), (MUTED, TINT["outside"])):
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


NUMW = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven",
        12: "twelve", 13: "thirteen", 14: "fourteen"}

# ------------------------------------------------------------------ elements: every text drawn is registered with its record ids
STR = {}


def S(eid, kind, text, src):
    if eid in STR:
        sys.exit(f"duplicate element {eid}")
    if "“" in text or "”" in text or "’" in text or "‘" in text:
        sys.exit(f"curly mark in {eid}")
    STR[eid] = (kind, text, src)


SIGNERS = sorted(SG, key=int)
NAME = {n: R[f"signer.{n}.name"]["value"] for n in SIGNERS}
TITLE = {n: R[f"signer.{n}.title"]["value"] for n in SIGNERS}
BODYN = {n: R[f"signer.{n}.body"]["value"] for n in SIGNERS}
N_SEARCHED = len(SEARCHED)
since_d = R["acts.since_date"]["value"]

S("kicker", "kicker", f"ANTHROPIC'S SERIES A PAGE · ITS INVESTORS' FUNDERS · {len(ORDER)} BODIES AND THEIR MONEY ON RECORD · WHAT THEY PUT OUT · "
  f"THE {R['letter.date']['value'].upper()} LETTER TO THE JUSTICE DEPARTMENT", "anth.page; count.bodies_drawn; letter.date")
S("title", "title", f"{CNT['core']} of the {CNT['total']} signers of the letter asking the Justice Department to investigate Nvidia are tied by "
  f"record to Anthropic or {NUMW[len(CNT['investors'])]} of its Series A investors, {CNT['with_commission']} counting Hudson's "
  f"biodefense-commission money; the {N_SEARCHED} bodies on Coefficient Giving's list that were searched have at least {ACTS['total']} "
  "dated acts against China getting Nvidia's chips",
  "count.signers.core; count.signers.with_commission; letter.signers; inv.*; pipe.gv.hudson; acts.total; count.bodies")
S("subtitle", "subtitle", "Left to right: Anthropic's own page on its May 2021 Series A, and below, the one group Anthropic itself announced "
  "money for; the investors the page names whose foundations or funds reach a body here; those funders, each tied to its investor by a "
  f"record; {len(ORDER)} bodies and every pipe's amount and record (awarded, paid, disbursed, recommended or announced); what each searched "
  f"body put out; the letter and its {CNT['total']} signers as it prints them.", "anth.published; anth.pfa; veh.*; pipe.*; letter.signers")
# the count strip: 6 + 3 + 1 (role) + 1 (Hudson, dashed) + 4 = 15, then the acts
n_t, n_s = len(CNT["tallinn_groups"]), len(CNT["schmidt_groups"])
S("n1.big", "number", str(CNT["list_only"]), "count.signers.list_only")
S("n1.cap", "number_caption", f"sign for {NUMW[CNT['list_groups']]} groups with awards on Coefficient Giving's list (formerly Open Philanthropy)",
  "count.signers.list_only; count.signers.list_groups; veh.cg.former")
S("n2.big", "number", f"+{CNT['other_core']}", "count.signers.other_core")
S("n2.cap", "number_caption", f"for groups with money from Jaan Tallinn's ledger or fund ({n_t}) or Eric Schmidt's fund ({n_s})",
  "pipe.ledger.caisaf; pipe.sff.encode; pipe.schmidt.fdd")
S("n3.big", "number", f"+{CNT['role_only']}", "count.signers.role_only")
S("n3.cap", "number_caption", f"{NAME[CNT['signers_role_only'][0]]}: co-founder of Public First Action, which Anthropic itself announced "
  f"${PFA['amount'] // 1_000_000} million for", "pfa.founders; anth.pfa")
S("n4.big", "number", f"+{CNT['with_commission'] - CNT['core']}", "count.signers.with_commission - count.signers.core")
S("n4.cap", "number_caption", "Hudson: Good Ventures' payments for the biodefense commission it housed as fiscal sponsor",
  "pipe.gv.hudson; hudson.fiscal")
S("n5.big", "number", str(CNT["not_tied"]), "count.signers.not_tied")
S("n5.cap", "number_caption", f"with no such tie on record: {CNT['none_signers']} at groups, {CNT['former_untied']} sign with a former title "
  "and no group", "count.signers.none_signers; count.signers.former_untied")
S("n6.atleast", "number_small", "at least", "acts.total")
S("n6.big", "number", str(ACTS["total"]), "acts.total")
S("n6.cap", "number_caption", f"dated acts against China getting Nvidia's chips by the {N_SEARCHED} bodies searched, {apd(ACTS['first'])} to "
  f"{apd(ACTS['last'])}; {ACTS['since']} dated {since_d} or later", "acts.total; acts.first; acts.last; acts.since; acts.since_date")
S("n.nos", "number_caption", f"Without Eric Schmidt's fund: {CNT['nos_core']}, and {CNT['nos_with']} counting Hudson.",
  "count.signers.nos_core; count.signers.nos_with")
for i, t in enumerate(("1 · THE SOURCE", "2 · ITS INVESTORS", "3 · THEIR FUNDERS AND FUNDS", "4 · BODIES · MONEY ON RECORD",
                       "5 · WHAT THEY PUT OUT · DATED ACTS AGAINST CHINA GETTING NVIDIA'S CHIPS", "6 · WHERE IT MEETS"), 1):
    S(f"col.{i}", "column_head", t, "anth.page; inv.*; veh.*; body.*; acts.*; letter.*")

# column 1: Anthropic
S("anth.name", "node_dark", "Anthropic", "anth.page")
S("anth.round", "node_dark_sub", f"{R['anth.round']['value']}, its own page, {R['anth.published']['value']}", "anth.round; anth.published")
S("anth.also", "node_dark_small", f"The page also names {R['inv.mcclave']['value']} and {R['inv.cerr']['value']}: in no funding record "
  "of these groups read here.", "inv.mcclave; inv.cerr")
S("anth.arrow", "node_dark_small", "Gray arrows: money invested in Anthropic in 2021, not money from it. The one dark line out of Anthropic "
  "is its own announced money.", "inv.*; anth.published; anth.pfa")
INV = ["moskovitz", "tallinn", "schmidt"]
for k in INV:
    S(f"inv.{k}.name", "node_name", R[f"inv.{k}"]["value"], f"inv.{k}")
    S(f"inv.{k}.role", "node_sub", R[f"inv.{k}"]["extra"], f"inv.{k}")
    S(f"inv.{k}.arrow", "arrow_label", "invested in", f"inv.{k}")
# column 3: funders
VEH = ["cg", "gv", "ledger", "sff", "fli", "schmidt"]
S("veh.cg.name", "node_name", R["veh.cg"]["value"], "veh.cg")
S("veh.cg.former", "node_sub", R["veh.cg.former"]["value"], "veh.cg.former")
S("veh.cg.tie", "node_tie", f"serves Good Ventures \"{R['veh.cg']['extra']}\" (its about page)", "veh.cg")
S("veh.cg.others", "node_tie", f"also directs \"{R['veh.cg.others']['value']}\" (its release): its list does not say whose money each award is",
  "veh.cg.others")
S("veh.cg.list", "node_tie", f"{int(R['funder.listsize']['value']):,} grants on its list as saved {R['index.saved']['value']}; "
  f"{usd(R['total.main']['value'])} of them to the {N_SEARCHED} bodies searched, all years and purposes", "funder.listsize; index.saved; total.main")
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
fdir = "DIRECTOR" if "JAAN TALLINN, DIRECTOR" in R["veh.fli.director"]["source_words"] else None
S("veh.fli.tie", "node_tie", f"Its 2024 tax return names Jaan Tallinn a \"{fdir}\"; his ledger lists gifts to it, {fl['extra']}: {usd(fl['value'])}, "
  "none after. Drawn outside: no record read makes its grants his money.", "veh.fli.director; veh.fli.sum; veh.fli.last; veh.fli")

# column 4: the bodies and their money lines (strings equal to the signers map's where it draws the same pipe)
for b in ORDER:
    S(f"body.{b}.name", "group_name", R[f"body.{b}"]["value"], f"body.{b}")
MONEY = {}            # body -> [(pipe id, e1, e2)]
for b in ORDER:
    p = PIPES.get(f"pipe.cg.{b}")
    if p:
        S(f"m.{b}.1", "money", f"{usd(p['amounts'][0])} awarded", p["id"])
        extra = f", for a \"{p['purpose']}\"" if p["purpose"] else ""
        S(f"m.{b}.2", "money_sub", f"{p['grants']} grant{'s' if p['grants'] != 1 else ''}, {p['years']}{extra}, on Coefficient Giving's list", p["id"])
        MONEY[b] = [(p["id"], f"m.{b}.1", f"m.{b}.2")]
p = PIPES["pipe.ledger.govai"]
S("m.govai.3", "money", f"{usd(p['amounts'][0])} disbursed", p["id"])
S("m.govai.4", "money_sub", f"for GovAI by Jaan Tallinn, {p['lines']} lines, {p['years']}, on his own ledger; 2 of them paid to the Centre for "
  "Effective Altruism and Effective Ventures, marked for GovAI", p["id"])
MONEY["govai"].append((p["id"], "m.govai.3", "m.govai.4"))
p = PIPES["pipe.ledger.fai"]
S("m.fai.3", "money", f"{usd(p['amounts'][0])} disbursed", p["id"])
S("m.fai.4", "money_sub", f"by Jaan Tallinn, {p['lines']} lines, {p['years']}, on his own ledger (one of them, {usd(p['third_amount'])}, to "
  f"{p['third_payee']}, the name the fund's table gives FAI's grantee)", f"{p['id']}; ledger.fai_spec; pipe.sff.fai.2024")
MONEY["fai"].append((p["id"], "m.fai.3", "m.fai.4"))
p = PIPES["pipe.gv.hudson"]
S("m.hudson.1", "money", f"{usd(p['amounts'][0])} paid", p["id"])
S("m.hudson.2", "money_sub_w", f"by Good Ventures, {p['years']}, every payment marked \"{p['purpose']}\", the commission Hudson housed "
  f"as fiscal sponsor (its words in 2020 and 2022: \"{R['hudson.fiscal']['value']}\")", "pipe.gv.hudson; hudson.fiscal")
MONEY["hudson"] = [(p["id"], "m.hudson.1", "m.hudson.2")]
p = PIPES["pipe.ledger.caisaf"]
S("m.caisaf.1", "money", f"{usd(p['amounts'][0])} disbursed", p["id"])
S("m.caisaf.2", "money_sub", f"by Jaan Tallinn, {p['lines']} lines, {p['years']}, on his own ledger; none on Coefficient Giving's list", p["id"])
MONEY["caisaf"] = [(p["id"], "m.caisaf.1", "m.caisaf.2")]
p = PIPES["pipe.sff.encode"]
S("m.encode.1", "money", f"{usd(p['amounts'][0])} ({p['amount_years'][0]}), {usd(p['amounts'][1])} ({p['amount_years'][1]}) recommended", p["id"])
S("m.encode.2", "money_sub", "by the Survival and Flourishing Fund, in its tables for the funder Jaan Tallinn", p["id"])
pf = PIPES["pipe.fli.encode"]
S("m.encode.3", "money_out", f"{usd(pf['amounts'][0])} recommended, {pf['years']}", pf["id"])
S("m.encode.4", "money_sub", "by the Future of Life Institute: outside the rule (its return names Jaan Tallinn a director)", f"{pf['id']}; veh.fli.director")
MONEY["encode"] = [(p["id"], "m.encode.1", "m.encode.2"), (pf["id"], "m.encode.3", "m.encode.4")]
p = PIPES["pipe.schmidt.fdd"]
S("m.fdd.1", "money", f"{usd(p['amounts'][0])} paid", p["id"])
S("m.fdd.2", "money_sub_w", f"by Eric Schmidt's fund, $100,000 a year, {p['years']}, every payment for the \"{p['purpose']}\", a project "
  f"\"{p['housed']}\" (its own site)", "pipe.schmidt.fdd; csc2.housed")
MONEY["fdd"] = [(p["id"], "m.fdd.1", "m.fdd.2")]
for g, rid in (("dp", "none.dp"), ("tip", "none.tip")):
    S(f"m.{g}.1", "money_none", "No money on record from the funders searched", rid)
dpn = R["none.dp"]["extra"]
dp_names = [x.split(" $")[0].strip() for x in dpn.replace("Its own disclosures:", "").split(";")]
S("m.dp.2", "money_sub", f"its own 2022 disclosure names {', '.join(dp_names)}", "none.dp")
S("m.tip.2", "money_sub", "its donors are not public: its returns list them as \"RESTRICTED\"", "none.tip")
MONEY["dp"] = [(None, "m.dp.1", "m.dp.2")]
MONEY["tip"] = [(None, "m.tip.1", "m.tip.2")]
pc = PIPES["pipe.cg.cais"]
S("sister.name", "group_name_small", R["body.cais_sister"]["value"], "body.cais_sister")
S("sister.tag", "money_sub", "the Action Fund's sister charity; no signer's group", "pipe.cg.cais")
S("sister.tag2", "tag", "not searched for acts", "body.cais_sister")
S("m.sister.1", "money_small", f"{usd(pc['amounts'][0])} awarded", pc["id"])
S("m.sister.2", "money_sub", f"{pc['grants']} grants, {pc['years']}, on Coefficient Giving's list; the last, {apd(pc['last_date'])}, an \"Exit Grant\"; "
  f"also {usd(SC['amount'])} paid by Eric Schmidt's fund, {SC['years']}, \"{SC['purpose']}\"", "pipe.cg.cais; pipe.schmidt.cais")
for b in ORDER:
    if b not in SEARCHED:
        S(f"tag.{b}", "tag", "not searched for acts; its staff signed the letter", f"body.{b}")
# Public First Action (switch b)
if PFA:
    S("pfa.head", "column_head", "NOT ON THE LETTER · THE GROUP ANTHROPIC ITSELF ANNOUNCED MONEY FOR", "anth.pfa; letter.no_funder")
    S("pfa.name", "group_name", PFA["body"], "pfa.node; anth.pfa")
    S("pfa.money", "money", f"{usd(PFA['amount'])} announced", "pipe.anth.pfa")
    S("pfa.sub", "money_sub_w", f"by Anthropic, ${PFA['parts'][0] // 1_000_000} million on Feb. 12 and ${PFA['parts'][1] // 1_000_000} million on "
      f"July 21, 2026, its words: \"{PFA['limit']}\". No filing read shows it received.", "pipe.anth.pfa; anth.pfa; kevin.readme.pfa")
    S("pfa.role", "money_sub_w", f"its own releases: \"{PFA['founded']}\"", "pfa.founders")
    S("pfa.line", "line_label", f"{usd(PFA['amount'])} announced, {PFA['dates']}", "pipe.anth.pfa")
    for n in PFA["roles"]:
        S(f"role.{n}", "role_label", "co-founder", f"pfa.founders; signer.{n}.name")

# column 5: the act tiles
for b in ORDER:
    if b not in SEARCHED:
        continue
    n, m = int(R[f"acts.n.{b}"]["value"]), int(R[f"acts.m.{b}"]["value"])
    S(f"tile.{b}.atleast", "tile_small", "at least", f"acts.n.{b}")
    S(f"tile.{b}.n", "tile_n", str(n), f"acts.n.{b}")
    S(f"tile.{b}.desc", "tile_head", f"dated act{'s' if n != 1 else ''} against China getting Nvidia's chips;", f"acts.n.{b}")
    S(f"tile.{b}.since", "tile_head", f"{m} since {since_d}", f"acts.m.{b}; acts.since_date")
    for i, rid in enumerate(TILE[b]):
        x = X(f"tile.{rid}")
        S(f"tile.{b}.{i}.date", "act_date", apd(x["date"]), f"tile.{rid}")
        S(f"tile.{b}.{i}.label", "act_label", R[f"tile.{rid}"]["value"], f"tile.{rid}")
    if b in OTHER:
        S(f"tile.{b}.other", "tile_other_head", "THE OTHER WAY, ON ITS OWN SITE", "; ".join(f"other.{o}" for o in OTHER[b]))
        for j, o in enumerate(OTHER[b]):
            S(f"tile.{b}.o{j}.date", "act_date", apd(X(f"other.{o}")["date"]), f"other.{o}")
            S(f"tile.{b}.o{j}.label", "act_label", R[f"other.{o}"]["value"], f"other.{o}")

# column 6: signers and the letter
for n in SIGNERS:
    S(f"s.{n}.name", "signer_name", NAME[n], f"signer.{n}.name")
    S(f"s.{n}.title", "signer_title", TITLE[n] if SG[n] else f"{TITLE[n]}, {BODYN[n]}", f"signer.{n}.title" + ("" if SG[n] else f"; signer.{n}.body"))
S("former.head", "column_head", "SIGN WITH A FORMER TITLE · NO GROUP", "count.signers.former")
S("hub.kicker", "hub_kicker", "THE LETTER", "letter.date")
S("hub.date", "hub_date", R["letter.date"]["value"], "letter.date")
S("hub.ask", "hub", f"Asks the Justice Department \"{R['letter.ask']['value']}\"", "letter.ask")
S("hub.n", "hub_n", str(CNT["total"]), "letter.signers")
S("hub.n.cap", "hub", "signers", "letter.signers")
S("hub.host", "hub", f"Posted on {R['letter.host']['value']}. It names no funder.", "letter.host; letter.no_funder")
S("hub.caveat", "hub", f"Its own words: the department's investigations into the smuggling cases \"{R['letter.caveat']['value']}\"", "letter.caveat")

# key and foot
S("key.m", "key", "Good Ventures and Coefficient Giving (Dustin Moskovitz)", "veh.gv; veh.cg")
S("key.t", "key", "Tallinn's ledger and the Survival and Flourishing Fund", "veh.ledger; veh.sff")
S("key.s", "key", "Eric Schmidt's fund", "veh.schmidt")
S("key.h", "key", "money for a commission the group housed as fiscal sponsor (Hudson): counted both ways", "pipe.gv.hudson")
S("key.o", "key", "outside the rule", "veh.fli")
S("key.a", "key", "dark line: Anthropic's own announced money · dotted dark: co-founder of the group it went to", "pipe.anth.pfa; pfa.founders")
S("key.dot", "key", "tied by record", "count.signers.core")
S("key.ring", "key", "no such tie on record, or no group", "count.signers.not_tied")
S("key.red", "key", f"dated {since_d} or later", "acts.since_date")
S("key.w", "key", "Every money line is drawn the same width; its amount is printed.", "pipe.*")
S("foot.req", "foot_bold", "An award to a body is not money to a person. The letter names no funder, and no record shows a funder asked for it.",
  "letter.no_funder")
S("foot.rule", "foot", "The rule. The investors are those Anthropic's own Series A page names: \"The Series A round was led by Jaan Tallinn\", "
  "and Dustin Moskovitz and Eric Schmidt are named among those taking part. A funder is inside when a record ties it to one of them (the tie is "
  "printed in its box); the Future of Life Institute is drawn outside. A signer is tied when the group the letter prints beside the name has money "
  "on record from a funder inside the rule, or the signer co-founded the group Anthropic itself announced money for. An investment in Anthropic "
  f"is not Anthropic's money. The one line from Anthropic itself is the {usd(PFA['amount'])} it announced for Public First Action; Carson's and "
  "Stewart's dotted lines are their role as its co-founders, not money to them.", "inv.tallinn; inv.moskovitz; inv.schmidt; veh.*; anth.pfa; pfa.founders")
S("foot.money", "foot", "Money totals are each body's whole on the list or filing named, for all years and purposes, and are tied to no act. "
  f"Awarded: Coefficient Giving's list as saved {R['index.saved']['value']}. Paid: a tax filing's schedule of grants paid. Disbursed: Tallinn's "
  f"own ledger, whose last line is dated {apd(R['veh.ledger.last']['value'])}. Recommended: the fund's or the Institute's own table. Announced: "
  f"Anthropic's own pages of Feb. 12 and July 21, 2026. Purposes the list prints: the Council on Foreign Relations' one award, "
  f"\"{R['fact.cfr_grant']['value']}\"; the Foundation for American Innovation's largest, \"{R['fact.fai_largest']['value']}\"; every Institute "
  f"for Progress award under \"{R['fact.ifp_program']['value']}\".", "index.saved; veh.ledger.last; anth.pfa; fact.cfr_grant; fact.fai_largest; fact.ifp_program")
S("foot.same", "foot", "Tallinn's ledger and the Survival and Flourishing Fund's figures are partly the same money and are never added: the "
  "Action Fund's line is the ledger's; Encode's are the fund's, and the ledger's $10,000 and $234,000 to Encode are inside them. The ledger's "
  f"$493,000 to the Foundation for American Innovation is inside the fund's 2024 figure for it ({usd(R['pipe.sff.fai.2024']['value'])}): the "
  "line drawn is the ledger's.", "encode.ledger_inside; caisaf.sff_same; pipe.ledger.fai; pipe.sff.fai.2024")
S("foot.search1", "foot", f"The acts: a written search of each of the {N_SEARCHED} bodies' own websites, Oct. 1, 2023 to Dec. 5, 2026 (CFR and "
  "CNAS: analysis sections only); every page naming Nvidia or its chips was read and an independent reader checked every act; "
  f"{ACTS['reposts']} reposts are included and the Nov. 18 letter is counted once for each body whose staff signed it. The other "
  f"{len(ORDER) - N_SEARCHED} bodies were not searched.", "search.window; search.sections; acts.reposts")
S("foot.search2", "foot", "The search read ARI's file list and site search and not the other seven bodies'; it did not open the PDFs on CNAS's, "
  "FAI's and GovAI's file hosts, or podcasts, video, social posts or staff writing elsewhere. Each number is a floor from an uneven search, not a "
  f"ranking. Not counted: {ACTS['weaker']} weaker items and {ACTS['gain']} \"U.S. buyers first\" items.",
  "search.ari_only; search.hosts; search.govai_host; search.kinds; search.not_ranking; acts.weaker; acts.gain")
S("foot.ack", "foot", f"Two act pages name the funder, both CNAS's: its Oct. 24, 2023 report, \"{R['fact.cnas_ack']['value']}\", and its "
  f"{apd(X('fact.cnas_ack2')['date'])} report, \"{R['fact.cnas_ack2']['value']}\". CNAS and CFR print that "
  "their pieces are their authors' views. RAND, on Coefficient Giving's list, is not drawn: its one piece on the record asks to rent chips to "
  "China instead of selling them.", "fact.cnas_ack; fact.cnas_ack2; fact.cnas_views; fact.cfr_views; fact.rand_rent")
S("foot.src", "foot", "Sources: Anthropic's Series A page and its pages of Feb. 12 and July 21, 2026; Coefficient Giving's release, about page and "
  "grant list as saved Nov. 25, 2026; Good Ventures' and the Schmidt fund's Forms 990-PF; Jaan Tallinn's published ledger; the Survival and "
  "Flourishing Fund's 2024 and 2025 tables; the Future of Life Institute's 2024 grants page and 2024 Form 990; the Bipartisan Commission on "
  "Biodefense's releases of 2020 and 2022 and its support page; the CSC 2.0 project's own site; Public First Action's releases of Feb. 12, "
  "June 30, July 17 and Nov. 4, 2026; the bodies' own pages (the census of acts); the letter as posted on ari.us. Built Dec. 7, 2026, from "
  "two maps' checked records joined.", "anth.page; anth.pfa; veh.*; pipe.*; hudson.*; csc2.housed; pfa.founders; letter.address")

SIZES = {"kicker": (15, 700), "title": (36, 800), "subtitle": (17.5, 400), "number": (46, 800), "number_small": (16, 700),
         "number_caption": (15.5, 400), "column_head": (14.5, 700), "node_dark": (30, 800), "node_dark_sub": (16, 400),
         "node_dark_small": (15, 400), "node_name": (18, 700), "node_sub": (15.5, 400), "node_tie": (15, 400), "node_out": (13.5, 700),
         "arrow_label": (14.5, 700), "group_name": (19, 700), "group_name_small": (16.5, 700), "money": (17.5, 800), "money_out": (16.5, 700),
         "money_small": (15.5, 700), "money_none": (16, 700), "money_sub": (15, 400), "money_sub_w": (15.5, 400), "tag": (15, 700),
         "tile_small": (15, 700), "tile_n": (30, 800), "tile_head": (16.5, 700), "act_date": (15, 700), "act_label": (15.5, 400),
         "tile_other_head": (13.5, 700), "signer_name": (18, 700), "signer_title": (15, 400), "hub_kicker": (14, 700), "hub_date": (28, 800),
         "hub": (16, 400), "hub_n": (48, 800), "key": (15, 400), "foot": (15, 400), "foot_bold": (17.5, 700), "line_label": (15.5, 700),
         "role_label": (14.5, 700)}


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


def wid(eid):
    return width(STR[eid][1], *size_of(eid))


def lines_of(eid, maxw):
    return wrap(STR[eid][1], *size_of(eid), maxw)


def lh_of(eid):
    return round(size_of(eid)[0] * 1.28, 1)


def hgt(eid, maxw):
    return len(lines_of(eid, maxw)) * lh_of(eid)


# ------------------------------------------------------------------ drawing
SV, BACK, MID, E = [], [], [], []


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


def curve(x0, y0, x1, y1, w_, col, op=1.0, dash="", layer=None, marker="", cls="", lin=""):
    mx = (x0 + x1) / 2
    d = f' stroke-dasharray="{dash}"' if dash else ""
    mk = f' marker-end="url(#{marker})"' if marker else ""
    c = f' data-line="{cls}"' if cls else ""
    li = f' data-pipe="{lin}"' if lin else ""
    s = (f'<path d="M{x0:.1f},{y0:.1f} C{mx:.1f},{y0:.1f} {mx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}" fill="none" stroke="{col}" '
         f'stroke-width="{w_:.1f}" stroke-opacity="{op}"{d}{mk}{c}{li}/>')
    (layer if layer is not None else BACK).append(s)


def path(d, w_, col, dash="", layer=None, cls="", lin=""):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    c = f' data-line="{cls}"' if cls else ""
    li = f' data-pipe="{lin}"' if lin else ""
    (layer if layer is not None else MID).append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w_}"{ds}{c}{li} stroke-linecap="round"/>')


def rect(x, y, w_, h_, fill, rx=8, stroke=None, dash=None, sw=1.5, node=""):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    nd = f' data-node="{node}"' if node else ""
    SV.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w_:.1f}" height="{h_:.1f}" rx="{rx}" fill="{fill}"{st}{ds}{nd}/>')


# columns (css px)
XA0, XA1 = M, M + 204
XB0, XB1 = M + 294, M + 434
XC0, XC1 = M + 462, M + 742
XD0, XD1 = M + 842, M + 1322
XE0, XE1 = M + 1332, M + 2152
XROUTE = XE1 + 26
XF0, XF1 = M + 2202, M + 2472
XG0, XG1 = M + 2506, W - M
PAD = 14


def build():
    SV.clear(), BACK.clear(), MID.clear(), E.clear()
    IW = W - 2 * M
    y = M + 14
    text("kicker", M, y, fill=MUTED, spacing="2")
    yt, _ = text("title", M, y + 48, maxw=IW, lh=44)
    ys, _ = text("subtitle", M, yt + 34, maxw=IW, lh=23, fill=MUTED)
    # ---- count strip, one row
    y = ys + 76
    x = M
    sym = {1: [("line", ROUTE["moskovitz"])], 2: [("line", ROUTE["tallinn"]), ("line", ROUTE["schmidt"])], 3: [("dot", DARK)],
           4: [("dash", ROUTE["moskovitz"])], 5: [("ring", MUTED)], 6: [("none", "")]}
    capw = {1: 286, 2: 286, 3: 318, 4: 300, 5: 266, 6: 430}
    for i in range(1, 7):
        bx = x
        for j, (kind, col) in enumerate(sym[i]):
            if kind == "line":
                SV.append(f'<line x1="{bx + j * 36}" y1="{y - 46}" x2="{bx + j * 36 + 30}" y2="{y - 46}" stroke="{col}" stroke-width="6"/>')
            elif kind == "dash":
                SV.append(f'<line x1="{bx}" y1="{y - 46}" x2="{bx + 32}" y2="{y - 46}" stroke="{col}" stroke-width="6" stroke-dasharray="7 5"/>')
            elif kind == "dot":
                SV.append(f'<circle cx="{bx + 8}" cy="{y - 46}" r="7" fill="{col}"/>')
            elif kind == "ring":
                SV.append(f'<circle cx="{bx + 8}" cy="{y - 46}" r="7" fill="{PAPER}" stroke="{col}" stroke-width="2"/>')
        if i == 6:
            SV.append(f'<line x1="{x - 16}" y1="{y - 50}" x2="{x - 16}" y2="{y + 14}" stroke="{LIGHT}" stroke-width="2"/>')
            text("n6.atleast", x, y - 40, fill=MUTED)
            text("n6.big", x, y + 6, fill=INK)
            bw = wid("n6.big")
        else:
            big = f"n{i}.big"
            text(big, x, y + 6, fill=INK)
            bw = wid(big)
        text(f"n{i}.cap", x + bw + 12, y - 22, maxw=capw[i], lh=19.5, fill=MUTED)
        x += bw + 12 + capw[i] + 30
    text("n.nos", M, y + 38, fill=MUTED)
    top = y + 82
    heads = {1: XA0, 2: XB0, 3: XC0, 4: XD0, 5: XE0, 6: XF0}
    for i, hx in heads.items():
        text(f"col.{i}", hx, top, fill=MUTED, spacing="1.2")
    y0 = top + 20

    # ---- Public First Action, apart: top left, under the first three column heads
    PW_ = XC1 - XA0
    if PFA:
        text("pfa.head", XA0, y0 + 14, fill=MUTED, spacing="1.1")
        py0 = y0 + 26
        PWi = PW_ - 2 * PAD
        ph = PAD + 18 + 6 + 22 + hgt("pfa.sub", PWi) + 6 + hgt("pfa.role", PWi) + PAD - 2
        PFA_BOX = dict(x0=XA0, x1=XC1, y0=py0, y1=py0 + ph)
        left_top = py0 + ph + 24
    else:
        left_top = y0
    # the role channel: the dotted co-founder lines run right above the first row, then down the route between tiles and signers
    CH_Y = y0 + 12
    ry0 = y0 + 30

    # ---- rows: column 4 bodies with column 5 tiles (searched) or a wide box (not searched)
    DW = XD1 - XD0 - 2 * PAD
    WIDE = XE1 - XD0 - 2 * PAD
    EW = XE1 - XE0 - 2 * PAD
    DATEW = 112
    rows_order = []
    for b in ORDER:
        rows_order.append(b)
        if b == "cfr":
            rows_order.append("sister")
    ROW = {}
    y = ry0
    for b in rows_order:
        if b == "sister":
            sx0 = XD0 + 34
            iw = XE1 - sx0 - 2 * PAD
            w1 = wid("m.sister.1")
            h = PAD + 18 + 6 + max(hgt("m.sister.2", iw - w1 - 14), 20) + PAD - 6
            ROW[b] = dict(y0=y, y1=y + h, x0=sx0, iw=iw, land=[("pipe.cg.cais", y + PAD + 18 + 6 + 16 - 6, y + PAD + 18 + 6 + 16, "m.sister.1", "m.sister.2")])
            y += h + 8
            continue
        if b in SEARCHED:
            h = PAD + 4 + hgt(f"body.{b}.name", DW) - 4
            land = []
            for pid, e1, e2 in MONEY[b]:
                h += 4
                ly = y + h + 18
                land.append((pid, ly - 6, ly, e1, e2))
                h += 21 + hgt(e2, DW)
            hbox = h + PAD - 6
            th = PAD + 4 + 28
            for i, rid in enumerate(TILE[b]):
                th += hgt(f"tile.{b}.{i}.label", EW - DATEW)
            if b in OTHER:
                th += 6 + 17
                for j, _ in enumerate(OTHER[b]):
                    th += hgt(f"tile.{b}.o{j}.label", EW - DATEW)
            th += PAD - 8
            hh = max(hbox, th)
            ROW[b] = dict(y0=y, y1=y + hh, land=land, kind="searched")
        else:
            h = PAD + 18
            land = []
            for pid, e1, e2 in MONEY.get(b, []):
                h += 6
                ly = y + h + 16
                w1 = wid(e1)
                n2 = len(lines_of(e2, WIDE - w1 - 16))
                land.append((pid, ly - 6, ly, e1, e2))
                h += max(n2 * lh_of(e2), 21)
            hh = h + PAD - 4
            ROW[b] = dict(y0=y, y1=y + hh, land=land, kind="wide")
        y += ROW[b]["y1"] - ROW[b]["y0"] + 8
    rows_bottom = y - 8
    # ---- signers: the former titles at the top of the column (no group, no line from the left); the rest centered on their row
    SROW, SROW_F = 46, 46
    SPOS = {}
    formers = [n for n in SIGNERS if SG[n] is None]
    former_head_y = ry0 + 10
    TWf = XF1 - XF0 - 26
    yy_ = former_head_y + 18
    for n in formers:
        hf = 22 + hgt(f"s.{n}.title", TWf) + 8
        SPOS[n] = yy_ + 22
        yy_ += hf
    prev = yy_ + 6
    for b in ORDER:
        ss = [n for n in SIGNERS if SG[n] == b]
        if not ss:
            continue
        cy = (ROW[b]["y0"] + ROW[b]["y1"]) / 2
        hs = [22 + hgt(f"s.{n}.title", XF1 - XF0 - 26) + 8 for n in ss]
        start = max(prev, cy - sum(hs) / 2)
        yy_ = start
        for n, h_ in zip(ss, hs):
            SPOS[n] = yy_ + 22
            yy_ += h_
        prev = yy_
    signers_bottom = max(SPOS.values()) + SROW / 2
    # ---- funders: centered on their pipes' landings, in order, without overlap, below Public First Action
    land = {}
    for b in rows_order:
        for t in ROW[b]["land"]:
            if t[0]:
                land[t[0]] = t[1]
    VTARGET = {"cg": [land[f"pipe.cg.{g}"] for g in ORDER if f"pipe.cg.{g}" in land] + [land["pipe.cg.cais"]],
               "gv": [land["pipe.gv.hudson"]], "ledger": [land["pipe.ledger.caisaf"]],
               "sff": [land["pipe.sff.encode"]], "fli": [land["pipe.fli.encode"]], "schmidt": [land["pipe.schmidt.fdd"]]}
    VW = XC1 - XC0 - 2 * PAD
    V = {}
    prevb = left_top - 14
    PARTS = {"cg": ["veh.cg.name", "veh.cg.former", "veh.cg.tie", "veh.cg.others", "veh.cg.list"], "fli": ["veh.fli.name", "veh.fli.out", "veh.fli.tie"]}
    want = {}
    for v in VEH:
        parts = PARTS.get(v, [f"veh.{v}.name", f"veh.{v}.tie"])
        h = PAD + 8 + sum(hgt(p_, VW) + 5 for p_ in parts) + PAD - 10
        tg = VTARGET[v]
        want[v] = (sum(tg) / len(tg), h, parts)
    for v in VEH:                                   # top-down: no overlap, below Public First Action
        cy, h, parts = want[v]
        vy0 = max(prevb + 14, cy - h / 2)
        V[v] = dict(y0=vy0, y1=vy0 + h, parts=parts)
        prevb = vy0 + h
    limit = rows_bottom
    for v in reversed(VEH):                         # bottom-up: pull the stack up so it ends no lower than the rows
        if V[v]["y1"] > limit:
            sh = V[v]["y1"] - limit
            V[v]["y0"] -= sh
            V[v]["y1"] -= sh
        limit = V[v]["y0"] - 14
    if V[VEH[0]]["y0"] < left_top:
        sys.exit("the funders column does not fit between Public First Action and the rows' bottom")
    # ---- investors, centered on their funders (Moskovitz between Coefficient Giving and Good Ventures)
    IVT = {"moskovitz": ["cg", "gv"], "tallinn": ["ledger", "sff"], "schmidt": ["schmidt"]}
    I_ = {}
    prevb = left_top
    IWD = XB1 - XB0 - 2 * PAD + 4
    for k in INV:
        h = PAD + 6 + hgt(f"inv.{k}.name", IWD) + 4 + hgt(f"inv.{k}.role", IWD) + PAD - 6
        if k == "moskovitz":
            cy = (V["cg"]["y1"] + (V["gv"]["y0"] + V["gv"]["y1"]) / 2) / 2
        else:
            cy = sum((V[v]["y0"] + V[v]["y1"]) / 2 for v in IVT[k]) / len(IVT[k])
        iy0 = max(prevb + 30, cy - h / 2)
        I_[k] = dict(y0=iy0, y1=iy0 + h)
        prevb = iy0 + h
    lim = rows_bottom
    for k in reversed(INV):
        if I_[k]["y1"] > lim:
            sh = I_[k]["y1"] - lim
            I_[k]["y0"] -= sh
            I_[k]["y1"] -= sh
        lim = I_[k]["y0"] - 30
    # ---- Anthropic, centered on the investors
    AW = XA1 - XA0 - 2 * PAD + 4
    ah = 22 + 34 + hgt("anth.round", AW) + 16 + hgt("anth.also", AW) + 12 + hgt("anth.arrow", AW) + 18
    acy = (I_["moskovitz"]["y0"] + I_["schmidt"]["y1"]) / 2
    ay0 = min(max(left_top + 120, acy - ah / 2), rows_bottom - ah)
    # ---- the letter, centered on the signers
    HW = XG1 - XG0 - 36
    hh = 30 + 34 + hgt("hub.ask", HW) + 22 + 58 + 14 + hgt("hub.host", HW) + 14 + hgt("hub.caveat", HW) + 26
    hcy = (min(SPOS.values()) + max(SPOS.values())) / 2
    hy0 = max(y0, hcy - hh / 2)
    map_bottom = max(rows_bottom, signers_bottom, V["schmidt"]["y1"], I_["schmidt"]["y1"], ay0 + ah, hy0 + hh)

    # ======== draw: Anthropic
    rect(XA0, ay0, XA1 - XA0, ah, DARK, rx=10, node="anthropic")
    ya, _ = text("anth.name", XA0 + PAD, ay0 + 40, fill=ON_DARK)
    ya, _ = text("anth.round", XA0 + PAD, ya + 30, maxw=AW, fill=ON_DARK2)
    ya, _ = text("anth.also", XA0 + PAD, ya + 30, maxw=AW, fill=ON_DARK2)
    text("anth.arrow", XA0 + PAD, ya + 28, maxw=AW, fill=ON_DARK2)
    SV.insert(0, '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse" '
                 f'markerUnits="strokeWidth"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker></defs>')
    for i, k in enumerate(INV):
        iy0, iy1 = I_[k]["y0"], I_[k]["y1"]
        rect(XB0, iy0, XB1 - XB0, iy1 - iy0, PANEL, rx=8, node=f"inv.{k}")
        rect(XB0, iy0, 6, iy1 - iy0, ROUTE[k], rx=3)
        yi, _ = text(f"inv.{k}.name", XB0 + PAD + 2, iy0 + 30, maxw=IWD)
        text(f"inv.{k}.role", XB0 + PAD + 2, yi + 22, maxw=IWD, fill=MUTED)
        ty = ay0 + ah * (0.30 + 0.22 * i)
        cy = (iy0 + iy1) / 2
        curve(XB0 - 2, cy, XA1 + 14, ty, 3.2, MUTED, 1, marker="arr", cls="invested", layer=MID)
        # the label sits left of the box on the side the arrow leaves free: above it when the arrow falls, below when it rises
        text(f"inv.{k}.arrow", XB0 - 6, cy + 20 if ty < cy - 4 else cy - 9, fill=MUTED, anchor="end")
    for v in VEH:
        vy0, vy1 = V[v]["y0"], V[v]["y1"]
        out = v == "fli"
        rect(XC0, vy0, XC1 - XC0, vy1 - vy0, PAPER if out else TINT[VROUTE[v]], rx=8, stroke=ROUTE["outside"] if out else None,
             dash="6 4" if out else None, node=f"veh.{v}")
        if not out:
            rect(XC0, vy0, 6, vy1 - vy0, ROUTE[VROUTE[v]], rx=3)
        yv = vy0 + 30
        for part in V[v]["parts"]:
            yv, _ = text(part, XC0 + PAD + 2, yv, maxw=VW, fill=INK if part.endswith(".name") else MUTED)
            yv += lh_of(part) + 5
    for k, vs in (("moskovitz", ["gv"]), ("tallinn", ["ledger", "sff"]), ("schmidt", ["schmidt"])):
        for v in vs:
            curve(XB1, (I_[k]["y0"] + I_[k]["y1"]) / 2, XC0, (V[v]["y0"] + V[v]["y1"]) / 2, 3.5, ROUTE[k], 0.95, cls="tie", layer=MID)
    SV.append(f'<line x1="{XC0 + 44}" y1="{V["gv"]["y0"]:.1f}" x2="{XC0 + 44}" y2="{V["cg"]["y1"]:.1f}" stroke="{ROUTE["moskovitz"]}" '
              f'stroke-width="3.5" data-line="tie"/>')
    curve(XB1, (I_["tallinn"]["y0"] + I_["tallinn"]["y1"]) / 2 + 16, XC0, (V["fli"]["y0"] + V["fli"]["y1"]) / 2, 2.4, ROUTE["outside"], 1,
          dash="2 4", cls="outside_tie", layer=MID)
    # ---- bodies, tiles and wide boxes
    for b in rows_order:
        r = ROW[b]
        gy0, gy1 = r["y0"], r["y1"]
        if b == "sister":
            sx0 = r["x0"]
            rect(sx0, gy0, XE1 - sx0, gy1 - gy0, PAPER, rx=6, stroke=MUTED, sw=1.2, node="body.cais_sister")
            text("sister.name", sx0 + PAD, gy0 + PAD + 16)
            text("sister.tag", sx0 + PAD + wid("sister.name") + 12, gy0 + PAD + 16, fill=MUTED)
            text("sister.tag2", XE1 - PAD, gy0 + PAD + 16, fill=MUTED, anchor="end")
            _, _, ly, e1, e2 = r["land"][0]
            text("m.sister.1", sx0 + PAD, ly)
            w1 = wid("m.sister.1")
            text("m.sister.2", sx0 + PAD + w1 + 14, ly, maxw=r["iw"] - w1 - 14, fill=MUTED)
            continue
        none = b in ("dp", "tip")
        if r["kind"] == "searched":
            rect(XD0, gy0, XD1 - XD0, gy1 - gy0, PANEL, rx=8, node=f"body.{b}")
            text(f"body.{b}.name", XD0 + PAD, gy0 + PAD + 16, maxw=DW)
            for pid, ly_land, ly, e1, e2 in r["land"]:
                text(e1, XD0 + PAD, ly, fill=INK)
                text(e2, XD0 + PAD, ly + 20, maxw=DW, fill=MUTED)
            rect(XE0, gy0, XE1 - XE0, gy1 - gy0, TILEBG, rx=8, node=f"tile.{b}")
            tx = XE0 + PAD
            ty = gy0 + PAD + 20
            text(f"tile.{b}.atleast", tx, ty - 2, fill=MUTED)
            nx = tx + wid(f"tile.{b}.atleast") + 8
            text(f"tile.{b}.n", nx, ty + 5, fill=INK)
            dx = nx + wid(f"tile.{b}.n") + 10
            text(f"tile.{b}.desc", dx, ty - 2, fill=INK)
            text(f"tile.{b}.since", dx + wid(f"tile.{b}.desc") + 8, ty - 2, fill=RECENT)
            ay = ty + 25
            for i, rid in enumerate(TILE[b]):
                iso = X(f"tile.{rid}")["date"]
                text(f"tile.{b}.{i}.date", tx, ay, fill=RECENT if iso >= "2026-10-29" else INK)
                ya2, _ = text(f"tile.{b}.{i}.label", tx + DATEW, ay, maxw=EW - DATEW, fill=INK)
                ay = ya2 + lh_of(f"tile.{b}.{i}.label")
            if b in OTHER:
                ay += 4
                text(f"tile.{b}.other", tx, ay, fill=MUTED, spacing="1")
                ay += 18
                for j, o in enumerate(OTHER[b]):
                    text(f"tile.{b}.o{j}.date", tx, ay, fill=MUTED)
                    ya2, _ = text(f"tile.{b}.o{j}.label", tx + DATEW, ay, maxw=EW - DATEW, fill=MUTED)
                    ay = ya2 + lh_of(f"tile.{b}.o{j}.label")
        else:
            rect(XD0, gy0, XE1 - XD0, gy1 - gy0, PAPER if none else PANEL, rx=8, stroke=MUTED if none else None, dash="6 4" if none else None,
                 node=f"body.{b}")
            text(f"body.{b}.name", XD0 + PAD, gy0 + PAD + 16)
            text(f"tag.{b}", XE1 - PAD, gy0 + PAD + 16, fill=MUTED, anchor="end")
            for pid, ly_land, ly, e1, e2 in r["land"]:
                fill = MUTED if (none or e1 == "m.encode.3") else INK
                text(e1, XD0 + PAD, ly, fill=fill)
                w1 = wid(e1)
                text(e2, XD0 + PAD + w1 + 16, ly, maxw=WIDE - w1 - 16, fill=MUTED)
    # ---- money pipes: funder right edge -> the money row in the body box
    outs = {}
    for pid in land:
        outs.setdefault(PIPES[pid]["vehicle"], []).append(pid)
    for v, pids in outs.items():
        pids.sort(key=lambda q: land[q])
        vy0, vy1 = V[v]["y0"], V[v]["y1"]
        for i, pid in enumerate(pids):
            sy = vy0 + 14 + (vy1 - vy0 - 28) * (i + 1) / (len(pids) + 1)
            tx = ROW["sister"]["x0"] if pid == "pipe.cg.cais" else XD0
            p_ = PIPES[pid]
            col = ROUTE["outside"] if p_.get("outside") else ROUTE[VROUTE[v]]
            # the key's meanings only: dashed in the family colour = commission money; gray dashed = outside the rule; every money line 5 wide
            dash = "10 6" if p_.get("commission") else ("6 5" if p_.get("outside") else "")
            wdt = 5
            curve(XC1, sy, tx, land[pid], wdt, col, 0.92, dash=dash, cls="money", lin=pid)
            SV.append(f'<circle cx="{tx:.1f}" cy="{land[pid]:.1f}" r="5" fill="{col}"/>')
    # ---- Anthropic's own announced money: ONE dark line, up from Anthropic to Public First Action
    if PFA:
        b_ = PFA_BOX
        rect(b_["x0"], b_["y0"], b_["x1"] - b_["x0"], b_["y1"] - b_["y0"], PANEL, rx=8, stroke=DARK, sw=1.6, node="pfa")
        PWi = b_["x1"] - b_["x0"] - 2 * PAD
        text("pfa.name", b_["x0"] + PAD, b_["y0"] + PAD + 16)
        ly = b_["y0"] + PAD + 18 + 6 + 16
        text("pfa.money", b_["x0"] + PAD, ly, fill=INK)
        yp, _ = text("pfa.sub", b_["x0"] + PAD, ly + 20, maxw=PWi, fill=MUTED)
        text("pfa.role", b_["x0"] + PAD, yp + lh_of("pfa.sub") + 6, maxw=PWi, fill=MUTED)
        lx = XA0 + 60
        path(f"M{lx:.1f},{ay0:.1f} L{lx:.1f},{b_['y1']:.1f}", 5, DARK, cls="announced", lin="pipe.anth.pfa")
        SV.append(f'<circle cx="{lx:.1f}" cy="{b_["y1"]:.1f}" r="5" fill="{DARK}"/>')
        text("pfa.line", lx + 14, b_["y1"] + 26, maxw=XC1 - lx - 30, fill=INK)
        # the role lines: thin dark dotted, from the box's right edge along the channel above the rows, down the route, to each co-founder
        for k_, n in enumerate(sorted(PFA["roles"], key=int)):
            sy = b_["y0"] + 22 + k_ * 12
            ty = SPOS[n] - 6
            chy = CH_Y - 6 + k_ * 10
            d = (f"M{b_['x1']:.1f},{sy:.1f} L{b_['x1'] + 40 - 10:.1f},{sy:.1f} Q{b_['x1'] + 40:.1f},{sy:.1f} {b_['x1'] + 40:.1f},{sy - 10 if sy > chy else sy + 10:.1f} "
                 f"L{b_['x1'] + 40:.1f},{chy + 10 if sy > chy else chy - 10:.1f} Q{b_['x1'] + 40:.1f},{chy:.1f} {b_['x1'] + 50:.1f},{chy:.1f} "
                 f"L{XROUTE + k_ * 10 - 10:.1f},{chy:.1f} Q{XROUTE + k_ * 10:.1f},{chy:.1f} {XROUTE + k_ * 10:.1f},{chy + 10:.1f} "
                 f"L{XROUTE + k_ * 10:.1f},{ty - 10:.1f} Q{XROUTE + k_ * 10:.1f},{ty:.1f} {XROUTE + k_ * 10 + 10:.1f},{ty:.1f} L{XF0 - 2:.1f},{ty:.1f}")
            path(d, 2.2, DARK, dash="1.5 5", cls="role", lin=f"role.{n}")
    # ---- signers
    tied, tied_w = set(CNT["signers_core"]), set(CNT["signers_with"])
    role_only = set(CNT["signers_role_only"])
    route_of = {}
    for pid in sorted(land, key=lambda q: 0 if PIPES[q]["vehicle"] == "cg" else 1):
        p_ = PIPES[pid]
        if not p_.get("outside") and p_["group"] not in route_of:
            route_of[p_["group"]] = VROUTE[p_["vehicle"]]
    text("former.head", XF0, former_head_y, fill=MUTED, spacing="1.1")
    TW = XF1 - XF0 - 26
    ymin, ymax = min(SPOS.values()), max(SPOS.values())
    for n, cy in SPOS.items():
        g = SG[n]
        mx = XF0 + 8
        if n in role_only:
            SV.append(f'<circle cx="{mx}" cy="{cy - 6:.1f}" r="7.5" fill="{DARK}" data-dot="filled"/>')
        elif n in tied:
            SV.append(f'<circle cx="{mx}" cy="{cy - 6:.1f}" r="7.5" fill="{ROUTE[route_of[g]]}" data-dot="filled"/>')
        elif n in tied_w:
            SV.append(f'<circle cx="{mx}" cy="{cy - 6:.1f}" r="6.5" fill="{PAPER}" stroke="{ROUTE["moskovitz"]}" stroke-width="3.2" '
                      'stroke-dasharray="3.5 2.5" data-dot="dashed"/>')
        else:
            SV.append(f'<circle cx="{mx}" cy="{cy - 6:.1f}" r="6.5" fill="{PAPER}" stroke="{MUTED}" stroke-width="2" data-dot="hollow"/>')
        yn, _ = text(f"s.{n}.name", XF0 + 24, cy, fill=INK if n in tied_w else MUTED)
        if PFA and n in PFA["roles"]:
            text(f"role.{n}", XF0 + 24 + wid(f"s.{n}.name") + 8, cy, fill=INK)
        text(f"s.{n}.title", XF0 + 24, yn + 18, maxw=TW, fill=MUTED)
        if g:
            gy = (ROW[g]["y0"] + ROW[g]["y1"]) / 2
            curve(XE1, gy, XF0 - 2, cy - 6, 1.8, MUTED, 0.85, cls="signer_link", lin=f"s.{n}")
        curve(XF1 + 4, cy - 6, XG0, hy0 + 96 + (cy - ymin) / max(1, ymax - ymin) * (hh - 190), 1.4, "#8c8678", 0.7, cls="to_letter",
              lin=f"s.{n}")
    # ---- the letter
    rect(XG0, hy0, XG1 - XG0, hh, DARK, rx=12, node="letter")
    hx = XG0 + 18
    yh, _ = text("hub.kicker", hx, hy0 + 30, fill=ON_DARK2, spacing="2")
    yh, _ = text("hub.date", hx, yh + 36, fill=ON_DARK)
    yh, _ = text("hub.ask", hx, yh + 28, maxw=HW, fill=ON_DARK2)
    yh, _ = text("hub.n", hx, yh + 64, fill=ON_DARK)
    text("hub.n.cap", hx + wid("hub.n") + 10, yh, fill=ON_DARK2)
    yh, _ = text("hub.host", hx, yh + 36, maxw=HW, fill=ON_DARK2)
    text("hub.caveat", hx, yh + 32, maxw=HW, fill=ON_DARK2)
    # ---- key (wraps to a second row when it must)
    y = map_bottom + 46
    SV.append(f'<line x1="{M}" y1="{y - 26:.1f}" x2="{W - M}" y2="{y - 26:.1f}" stroke="{LIGHT}" stroke-width="1.5"/>')
    x = M
    for eid, kind_ in (("key.m", ROUTE["moskovitz"]), ("key.t", ROUTE["tallinn"]), ("key.s", ROUTE["schmidt"]), ("key.h", "hud"),
                       ("key.o", "out"), ("key.a", "anth"), ("key.dot", "dot"), ("key.ring", "ring"), ("key.red", "red"), ("key.w", "none")):
        sym_ = {"dot": 78, "ring": 22, "none": 0, "red": 0, "anth": 76}.get(kind_, 42)
        tw = wid(eid)
        if x + sym_ + tw > W - M:
            x, y = M, y + 28
        if kind_ == "hud":
            SV.append(f'<line x1="{x}" y1="{y - 5}" x2="{x + 34}" y2="{y - 5}" stroke="{ROUTE["moskovitz"]}" stroke-width="5" stroke-dasharray="10 6"/>')
        elif kind_ == "out":
            SV.append(f'<line x1="{x}" y1="{y - 5}" x2="{x + 34}" y2="{y - 5}" stroke="{ROUTE["outside"]}" stroke-width="3" stroke-dasharray="6 5"/>')
        elif kind_ == "anth":
            SV.append(f'<line x1="{x}" y1="{y - 9}" x2="{x + 30}" y2="{y - 9}" stroke="{DARK}" stroke-width="5"/>')
            SV.append(f'<line x1="{x + 36}" y1="{y - 3}" x2="{x + 66}" y2="{y - 3}" stroke="{DARK}" stroke-width="2.2" stroke-dasharray="1.5 5" stroke-linecap="round"/>')
        elif kind_ == "dot":
            for j, col in enumerate((ROUTE["moskovitz"], ROUTE["tallinn"], ROUTE["schmidt"], DARK)):
                SV.append(f'<circle cx="{x + 7 + j * 18}" cy="{y - 5}" r="6.5" fill="{col}"/>')
        elif kind_ == "ring":
            SV.append(f'<circle cx="{x + 7}" cy="{y - 5}" r="6" fill="{PAPER}" stroke="{MUTED}" stroke-width="2"/>')
        elif kind_ not in ("none", "red"):
            SV.append(f'<line x1="{x}" y1="{y - 5}" x2="{x + 34}" y2="{y - 5}" stroke="{kind_}" stroke-width="5"/>')
        x += sym_
        text(eid, x, y, fill=RECENT if kind_ == "red" else (INK if kind_ != "none" else MUTED))
        x += tw + 30
    # ---- foot: the required line across, then three columns
    y += 44
    yf, _ = text("foot.req", M, y, maxw=IW, fill=INK)
    y = yf + 30
    CW = (IW - 2 * 44) / 3
    cols = [("foot.rule", "foot.same"), ("foot.money", "foot.ack"), ("foot.search1", "foot.search2", "foot.src")]
    ys_ = []
    for ci, fs in enumerate(cols):
        yy = y
        for f in fs:
            yf, _ = text(f, M + ci * (CW + 44), yy, maxw=CW, fill=MUTED, lh=19.5)
            yy = yf + 27
        ys_.append(yy)
    H = int(max(ys_) + M - 26)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{html.escape(FONT)}">'
           f'<rect width="{W}" height="{H}" fill="{PAPER}"/>' + "".join(BACK) + "".join(MID) + "".join(SV) + "</svg>")
    doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>wide flow map</title><style>html,body{{margin:0;padding:0;'
           f'background:{PAPER}}}svg{{display:block}}</style></head><body>{svg}</body></html>')
    lay = dict(ROW={k: {kk: vv for kk, vv in v.items() if kk in ("y0", "y1")} for k, v in ROW.items()}, V=V, I=I_, SPOS=SPOS, land=land,
               letter=dict(y0=hy0, h=hh), anth=dict(y0=ay0, h=ah), pfa=PFA_BOX if PFA else None)
    return doc, H, lay


need_all()
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome") if ARGS.browser == "chrome" else p.chromium.launch()
    pg = br.new_page(viewport={"width": W, "height": 1400}, device_scale_factor=SCALE)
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
    nodes = pg.evaluate("""() => Array.from(document.querySelectorAll('rect[data-node]')).map(t => {
        const b = t.getBoundingClientRect(); return [t.getAttribute('data-node'), b.x, b.y, b.width, b.height]; })""")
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
# every text line sits inside the node box it belongs to, when it starts inside one (no spill out of a box)
for eid, x, y, w_, h_ in boxes:
    for nid, nx, ny, nw, nh in nodes:
        inside_start = nx <= x <= nx + nw and ny <= y + h_ / 2 <= ny + nh
        if inside_start and (x + w_ > nx + nw + 1):
            probs.append(f"{eid} runs out of box {nid} by {x + w_ - nx - nw:.0f}")
for a in range(len(nodes)):
    for b in range(a + 1, len(nodes)):
        A, B = nodes[a], nodes[b]
        ox = min(A[1] + A[3], B[1] + B[3]) - max(A[1], B[1])
        oy = min(A[2] + A[4], B[2] + B[4]) - max(A[2], B[2])
        if ox > 8 and oy > 1 and not ({A[0], B[0]} & {"anthropic"} and False):
            if not (A[0].startswith(("inv.", "veh.")) and A[0] == B[0]):
                probs.append(f"box {A[0]} overlaps box {B[0]} ({ox:.0f} x {oy:.0f})")
# the "invested in" labels sit wholly in the gap: they touch no box
for eid, x, y, w_, h_ in boxes:
    if eid.startswith("inv.") and eid.endswith(".arrow"):
        for nid, nx, ny, nw, nh in nodes:
            if min(x + w_, nx + nw) - max(x, nx) > 0 and min(y + h_, ny + nh) - max(y, ny) > 0:
                probs.append(f"{eid} touches box {nid}")
if not fonts:
    probs.append("Inter not available to the browser")
im = Image.open(OUT / "figure.png")
for wpx in (1600, 1200, 560):
    im.resize((wpx, round(im.height * wpx / im.width)), Image.LANCZOS).save(OUT / f"figure_{wpx}.png", optimize=True)
with (OUT / "elements.tsv").open("w", encoding="utf-8", newline="") as fh:
    fh.write("element\tkind\ttext\tsource\n")
    for e in E:
        fh.write("\t".join(x.replace("\t", " ") for x in (e["id"], e["kind"], e["text"], e["source"])) + "\n")
(OUT / "figure_strings.json").write_text(json.dumps({e["id"]: e["text"] for e in E}, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
(OUT / "layout.json").write_text(json.dumps(dict(width_css=W, height_css=H, scale=SCALE, boxes=boxes, nodes=nodes, problems=probs, layout=lay),
                                            indent=0, default=str) + "\n", encoding="utf-8")
missing = sorted(set(STR) - {e["id"] for e in E})
if missing:
    probs.append(f"registered but not drawn: {missing}")
print(f"figure.png {im.width} x {im.height} (css {W} x {H}, ratio {W / H:.2f}); elements {len(E)}; layout problems {len(probs)}")
for pr in probs:
    print("  LAYOUT:", pr)
sys.exit(1 if probs else 0)
