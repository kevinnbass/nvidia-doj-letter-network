#!/usr/bin/env python3
"""Writes record.tsv and counts.json for the WIDE FLOW MAP, VERSION 2, and computes every count the figure prints. Nothing is
typed: every name, number, date, verb, purpose and quotation is copied by script from a record, and record.tsv names the file
and row of each (SRC:<source_id> for a saved page or filing, listed in sources.tsv; record/inputs/<table> for a working table).

PART 1: the join of three records that independent readers have read:
  S  the signers map's record as corrected by its reader (record/inputs/signers_record_checked.tsv)
  M  the machine map's record (record/inputs/machine_map_record.tsv)
  C  the census reader's table (record/inputs/acts_census.tsv)
PART 2: the upstream research, read through ONE loader from the reader's checked tables (record/inputs/upstream_*_checked.tsv).
Every money line drawn from the money table (record/inputs/upstream_money.tsv) is re-found row by row by this script in the
primary file the row names (amount and words); a line that is not re-found is not drawn. Records of one family are never added.

THE THREE RULINGS: (1) FDD's $300,000 from the Schmidt fund is its own program's money: solid, counted, purpose printed; Hudson
alone is commission money: dashed, counted both ways. (2) Anthropic's announced $40,000,000 for Public First Action is ON, with
Carson's and Stewart's co-founder role lines. (3) Signers: 10 of 15 tied (9 by money + Stewart by role), 11 counting Hudson, 4 not
tied; without the Schmidt fund 9 and 10. The script stops if it does not reproduce these.

Where the readers' count files are read (as controls), the entry holds only the lines read (record/inputs/*_lines.txt).
Run (from the entry's root): python3 -I -B build/make_record.py --out <folder>
Writes record.tsv, counts.json, amounts_equal.txt, refind_out.txt into <folder>. The third-party pages it reads must first be
saved under sources/fetched/<source_id> (REPRODUCE.md, step 2).
"""
import csv
import json
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import EP, Path, resolve, known  # noqa: E402

SWITCH_A_COMMISSION_BOTH_WAYS = False      # ruling (1): FDD solid; Hudson alone dashed
SWITCH_B_ANTHROPIC_ANNOUNCED = True        # ruling (2)
ACTS_PER_TILE = 2          # "one or two acts in their own words each", newest first
SINCE = "2026-10-29"

S_PATH = EP("record/inputs/signers_record_checked.tsv")
S_LANE = EP("record/inputs/signers_record_as_built.tsv")
M_PATH = EP("record/inputs/machine_map_record.tsv")
C_PATH = EP("record/inputs/acts_census.tsv")
OS_PATH = EP("record/inputs/acts_other_side.tsv")
RC_PATH = EP("record/inputs/acts_census_counts_lines.txt")
RD_PATH = EP("record/inputs/acts_census_search_lines.txt")
LEDGER = EP("SRC:jaan-donations__text.txt")
SIGN_COUNTS = EP("record/inputs/signers_counts_lines.txt")
UP_COUNTS = EP("record/inputs/upstream_counts_lines.txt")
CENSUS_NOTE = "the census as checked for version 1 is used (its second round had no check)"
import argparse  # noqa: E402
_ap = argparse.ArgumentParser()
_ap.add_argument("--out", required=True)
OUTDIR = Path(_ap.parse_args().out)
OUTDIR.mkdir(parents=True, exist_ok=True)

def census_src(saved_text):
    """the source id of a census row's saved page (its saved_text names it by the census's own folder)"""
    parts = saved_text.split("/")
    for sid in (parts[-2] + "__" + parts[-1], parts[-3] + "__" + parts[-2] + "__" + parts[-1]):
        if known("SRC:" + sid):
            return "SRC:" + sid
    return saved_text


csv.field_size_limit(10 ** 9)


def read_tab(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    cols = lines[0].split("\t")
    rows = [dict(zip(cols, l.split("\t"))) for l in lines[1:] if l]
    if any(len(l.split("\t")) != len(cols) for l in lines[1:] if l):
        sys.exit(f"{path}: a row has the wrong number of cells")
    return {r["id"]: r for r in rows}


def read_m():
    with M_PATH.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"))
    return {r["id"]: r for r in rows}


def read_c():
    with C_PATH.open(encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)
        head = next(rd)
        rows = list(rd)
    dup = {}
    for i, c in enumerate(head):
        dup.setdefault(c, []).append(i)
    for r in rows:              # the reader's table carries reader_verdict, reader_class and reader_why twice: both must agree
        for c, ix in dup.items():
            if len(ix) > 1 and len({r[i] for i in ix}) > 1:
                sys.exit(f"census row {r[0]}: the two {c} columns differ")
    return [dict(zip(head, r)) for r in rows]


S, M, C = read_tab(S_PATH), read_m(), read_c()
SL = read_tab(S_LANE)
with OS_PATH.open(encoding="utf-8", newline="") as fh:
    OS = list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))
REL = {"S": str(S_PATH), "M": str(M_PATH), "C": str(C_PATH), "OS": str(OS_PATH), "RC": str(RC_PATH), "RD": str(RD_PATH)}
OUT, FAIL, EQ = [], [], []

# the reader's three corrected cells, and how each is applied here (its corrections B7, B8, B9)
APPLIED = {"veh.fli": "the box's words are the reader's correction B7's, from veh.fli.director and veh.fli.sum (build.py: veh.fli.tie)",
           "lead.tallinn_fai": "drawn as the reader's added row pipe.ledger.fai (B8)",
           "lead.tallinn_govai": "drawn as the reader's added row pipe.ledger.govai (B9)"}
# every builder's row the reader kept must equal the builder's record (the reader changed no cell it marked STANDS)
for rid, r in S.items():
    if rid in SL and r["reader_verdict"] == "STANDS":
        if any(r[c] != SL[rid][c] for c in ("kind", "value", "source_words", "extra")):
            FAIL.append(f"{rid}: the reader's STANDS row differs from the builder's record")
    if r["reader_corrected"] and rid not in APPLIED:
        FAIL.append(f"{rid}: the reader corrected a cell ({r['reader_corrected'][:60]}): apply it here")


def primary_of(src):
    for tok in re.split(r"[;|]", src or ""):
        p = tok.strip().split(" (")[0].split(" ")[0]
        if known(p):
            return p
    return ""


def put(rid, kind, value, what, rec, row, words="", primary="", extra=""):
    if any(r["id"] == rid for r in OUT):
        sys.exit(f"duplicate record id {rid}")
    OUT.append(dict(id=rid, kind=kind, value=str(value), what=what, source_file=REL.get(rec, rec), source_row=row,
                    source_words=words, primary=primary, extra=extra if isinstance(extra, str) else json.dumps(extra, ensure_ascii=True)))


def fromS(rid, kind=None, new_id=None, what=None, extra=None):
    r = S[rid]
    put(new_id or rid, kind or r["kind"], r["value"], what or r["what"], "S", rid, r["source_words"], primary_of(r["source"]),
        r["extra"] if extra is None else extra)
    return r


def fromM(rid, kind=None, new_id=None, what=None, extra=None):
    r = M[rid]
    put(new_id or rid, kind or r["kind"], r["value"], what or r["what"], "M", rid, r["source_words"], primary_of(r["source"]),
        r["extra"] if extra is None else extra)
    return r


def sx(rid):
    return json.loads(S[rid]["extra"] or "{}")


# ------------------------------------------------------------------ column 6: the letter and its fifteen signers (S; checked against M)
for k in ("letter.date", "letter.host", "letter.ask", "letter.caveat", "letter.no_funder", "letter.address"):
    fromS(k)
if S["letter.date"]["value"] != M["letter.date"]["value"]:
    FAIL.append("letter date differs between the records")
if S["letter.caveat"]["value"] != M["letter.caveat"]["value"]:
    FAIL.append("letter caveat differs between the records")
if not S["letter.ask"]["value"].startswith(M["letter.ask"]["value"]):
    FAIL.append("letter ask: the machine map's words are not the start of the signers map's")
SIGNERS = sorted({k.split(".")[1] for k in S if k.startswith("signer.")}, key=int)
for n in SIGNERS:
    for f in ("name", "title", "body"):
        fromS(f"signer.{n}.{f}")
m_names = [x.strip() for x in M["letter.signers"]["source_words"].split("|") if x.strip()]
s_names = [S[f"signer.{n}.name"]["value"] for n in SIGNERS]
EQ.append(f"signers: the two records' names, in the letter's order, {'EQUAL' if m_names == s_names else 'DIFFERENT'} ({len(s_names)} names)")
if m_names != s_names:
    FAIL.append("signer names differ between the records")
put("letter.signers", "count", len(SIGNERS), "signers of the letter", "S", "signer.*.name", "; ".join(s_names))
BODY_KEY = {"GovAI": "govai", "Institute for Progress": "ifp", "Foundation for American Innovation": "fai",
            "Americans for Responsible Innovation": "ari", "Council on Foreign Relations": "cfr", "Hudson Institute": "hudson",
            "Center for AI Safety Action Fund": "caisaf", "Encode": "encode", "Foundation for Defense of Democracies": "fdd",
            "Demand Progress": "dp", "Tech Integrity Project": "tip"}
SG = {n: BODY_KEY.get(S[f"signer.{n}.body"]["value"]) for n in SIGNERS}

# ------------------------------------------------------------------ columns 1 to 3: the source, the investors, the funders (S)
for k in ("anth.page", "anth.published", "anth.round", "inv.tallinn", "inv.moskovitz", "inv.schmidt", "inv.mcclave", "inv.cerr",
          "veh.gv", "veh.gv.own", "veh.cg", "veh.cg.former", "veh.cg.others", "veh.ledger", "veh.ledger.last", "veh.sff", "veh.schmidt",
          "veh.fli", "veh.fli.sum", "veh.fli.last", "veh.fli.director", "veh.opaf", "hudson.fiscal", "hudson.support", "hudson.nvf",
          "fdd.center", "csc2.housed", "csc2.launched", "fdd.ccti_program", "fdd.marcus", "fdd.contrib", "caisaf.contrib",
          "none.dp", "none.tip", "none.schmidt_search", "encode.ledger_inside", "caisaf.sff_same", "sff.warning", "ledger.fai_spec",
          "pipe.sff.fai.2024", "pipe.sff.fai.2025", "pipe.sff.govai.2025", "sff.matching", "pipe.opaf.ari", "pipe.opaf.govai",
          "schmidt.ai_safety", "pipe.schmidt.cais", "kevin.plan.t1", "kevin.plan.t3", "kevin.plan.t4", "kevin.plan.large",
          "kevin.readme.pfa", "fai.largest", "ifp.program"):
    fromS(k)
for k in ("funder.listsize", "index.saved", "total.main", "fact.cnas_ack", "fact.cnas_views", "fact.cfr_views",
          "fact.fai_largest", "fact.ifp_program", "fact.cfr_grant", "fact.rand_amount", "fact.rand_rent"):
    fromM(k)
# the ledger's own legend for FP-US / FP-UK (the reader's "through his donor-advised funds at Founders Pledge")
leg = re.sub(r"\s+", " ", LEDGER.read_text(encoding="utf-8"))
m_leg = re.search(r"FP-UK/FP-US : founders pledge , they manage 2 of my DAF-s;", leg)
if not m_leg:
    FAIL.append("the ledger's FP legend is not where expected")
put("ledger.fp_legend", "context", "founders pledge, they manage 2 of my DAF-s", "the ledger's legend for its FP-US and FP-UK lines",
    str(LEDGER), "legend", m_leg.group(0) if m_leg else "", str(LEDGER))

# ------------------------------------------------------------------ column 4: the bodies, in the order the pipes leave the funders
M_BODIES = ["k80", "govai", "iaps", "ifp", "cnas", "fai", "ari", "cfr"]       # the machine map's own order (its list's amounts)
ORDER = M_BODIES + ["hudson", "caisaf", "encode", "fdd", "dp", "tip"]
SEARCHED = set(M_BODIES)
for b in ORDER:
    sn = [n for n in SIGNERS if SG[n] == b]
    if sn:
        r = S[f"signer.{sn[0]}.body"]
        put(f"body.{b}", "body", r["value"], "the body as the letter prints it beside a signer", "S", f"signer.{sn[0]}.body",
            r["source_words"], primary_of(r["source"]), {"searched": b in SEARCHED, "signers": sn})
    else:
        r = M[f"body.{b}"]
        put(f"body.{b}", "body", r["value"], "the body as the machine map's record names it", "M", f"body.{b}", r["source_words"],
            primary_of(r["source"]), {"searched": True, "signers": []})
put("body.cais_sister", "body_sister", "Center for AI Safety", "the Action Fund's sister charity (no signer's group; not searched)",
    "S", "pipe.cg.cais", S["pipe.cg.cais"]["source_words"], primary_of(S["pipe.cg.cais"]["source"]), {"searched": False, "signers": []})

# ------------------------------------------------------------------ the pipes (money on record), each from its record; amounts on both records must agree
PIPES = []


def pipe(**p):
    PIPES.append(p)


for b in M_BODIES:
    amt, grants, years = int(M[f"amount.{b}"]["value"]), int(M[f"grants.{b}"]["value"]), M[f"years.{b}"]["value"]
    rec, row = "M", f"amount.{b}"
    if f"pipe.cg.{b}" in S:
        x = sx(f"pipe.cg.{b}")
        s_amt = int(S[f"pipe.cg.{b}"]["value"])
        same = (s_amt == amt and x["grants"] == grants and x["years"] == years)
        EQ.append(f"{b}: signers map pipe.cg.{b} {s_amt} awarded, {x['grants']} grants, {x['years']} | machine map amount.{b} {amt}, "
                  f"grants.{b} {grants}, years.{b} {years} | {'EQUAL' if same else 'DIFFERENT'}")
        if not same:
            FAIL.append(f"amounts differ for {b}")
        rec, row = "S", f"pipe.cg.{b}"
    purpose = ""
    if b == "cfr":
        purpose = M["fact.cfr_grant"]["value"]
        ok = sx("pipe.cg.cfr")["purpose"] == purpose
        EQ.append(f"cfr purpose: signers map \"{sx('pipe.cg.cfr')['purpose']}\" | machine map fact.cfr_grant \"{purpose}\" | {'EQUAL' if ok else 'DIFFERENT'}")
        if not ok:
            FAIL.append("CFR's purpose differs between the records")
    src = (S if rec == "S" else M)[row]
    pipe(id=f"pipe.cg.{b}", vehicle="cg", group=b, amounts=[amt], verb="awarded", grants=grants, years=years, purpose=purpose,
         commission=False, outside=False, rec=rec, row=row, words=src["source_words"], primary=primary_of(src["source"]))
xc = sx("pipe.cg.cais")
s_c, m_c = int(S["pipe.cg.cais"]["value"]), int(M["fact.cais"]["value"])
same = s_c == m_c and xc["grants"] == int(M["fact.cais"]["extra"].split(" grants")[0])
EQ.append(f"cais_sister: signers map pipe.cg.cais {s_c} awarded, {xc['grants']} grants | machine map fact.cais {m_c}, "
          f"\"{M['fact.cais']['extra']}\" | {'EQUAL' if same else 'DIFFERENT'}")
if not same:
    FAIL.append("the Center for AI Safety's amount differs between the records")
pipe(id="pipe.cg.cais", vehicle="cg", group="cais_sister", amounts=[s_c], verb="awarded", grants=xc["grants"], years=xc["years"],
     purpose="", last_title=xc["last_title"], last_date=xc["last_date"], commission=False, outside=False, rec="S", row="pipe.cg.cais",
     words=S["pipe.cg.cais"]["source_words"], primary=primary_of(S["pipe.cg.cais"]["source"]))
xh = sx("pipe.gv.hudson")
pipe(id="pipe.gv.hudson", vehicle="gv", group="hudson", amounts=[int(S["pipe.gv.hudson"]["value"])], verb=xh["verb"], years=xh["years"],
     purpose=xh["purpose"], commission=True, outside=False, rec="S", row="pipe.gv.hudson", words=S["pipe.gv.hudson"]["source_words"],
     primary=primary_of(S["pipe.gv.hudson"]["source"]))
for g, rid in (("caisaf", "pipe.ledger.caisaf"), ("govai", "pipe.ledger.govai"), ("fai", "pipe.ledger.fai")):
    x = sx(rid)
    pipe(id=rid, vehicle="ledger", group=g, amounts=[int(S[rid]["value"])], verb=x["verb"], lines=x.get("lines") or x.get("n"),
         years=x["years"], purpose="", commission=False, outside=False, rec="S", row=rid, words=S[rid]["source_words"],
         primary=primary_of(S[rid]["source"]), second_route=g in ("govai", "fai"))
x24, x25 = sx("pipe.sff.encode.2024"), sx("pipe.sff.encode.2025")
pipe(id="pipe.sff.encode", vehicle="sff", group="encode", amounts=[int(S["pipe.sff.encode.2024"]["value"]), int(S["pipe.sff.encode.2025"]["value"])],
     amount_years=[x24["years"], x25["years"]], verb=x24["verb"], years=f"{x24['years']}-{x25['years']}", purpose="", commission=False,
     outside=False, rec="S", row="pipe.sff.encode.2024; pipe.sff.encode.2025",
     words=S["pipe.sff.encode.2024"]["source_words"] + " || " + S["pipe.sff.encode.2025"]["source_words"],
     primary=primary_of(S["pipe.sff.encode.2024"]["source"]))
xf = sx("pipe.fli.encode")
pipe(id="pipe.fli.encode", vehicle="fli", group="encode", amounts=[int(S["pipe.fli.encode"]["value"])], verb=xf["verb"], years=xf["years"],
     purpose="", commission=False, outside=True, rec="S", row="pipe.fli.encode", words=S["pipe.fli.encode"]["source_words"],
     primary=primary_of(S["pipe.fli.encode"]["source"]))
xs = sx("pipe.schmidt.fdd")
housed = re.search(r"housed at the Center on Cyber and Technology Innovation \(CCTI\) at the Foundation for Defense of Democracies",
                   S["csc2.housed"]["source_words"])
if not housed:
    FAIL.append("csc2.housed: the housing words are not in the reader's row")
pipe(id="pipe.schmidt.fdd", vehicle="schmidt", group="fdd", amounts=[int(S["pipe.schmidt.fdd"]["value"])], verb=xs["verb"], years=xs["years"],
     purpose=xs["purpose"].upper(), housed=housed.group(0) if housed else "", per_year=100000 if "$100,000 a year" in xs["roster_words"] else None,
     commission=bool(SWITCH_A_COMMISSION_BOTH_WAYS), outside=False, rec="S", row="pipe.schmidt.fdd",
     words=S["pipe.schmidt.fdd"]["source_words"], primary=primary_of(S["pipe.schmidt.fdd"]["source"]))
if not all(" 100000 " in seg for seg in S["pipe.schmidt.fdd"]["source_words"].split(";")):
    FAIL.append("not every Schmidt payment to FDD is $100,000")
xsc = sx("pipe.schmidt.cais")
SCHMIDT_CAIS = dict(amount=int(S["pipe.schmidt.cais"]["value"]), verb=xsc["verb"], years=xsc["years"],
                    purpose=S["pipe.schmidt.cais"]["source_words"].split(" 298000 ")[1] if " 298000 " in S["pipe.schmidt.cais"]["source_words"] else "")
if not SCHMIDT_CAIS["purpose"]:
    FAIL.append("pipe.schmidt.cais: purpose not found in its words")

# ------------------------------------------------------------------ switch (b): Anthropic's own announced money and the role tie
PFA = None
if SWITCH_B_ANTHROPIC_ANNOUNCED:
    fromS("anth.pfa")
    fromS("anth.pfa.founders_unnamed")
    fromS("pfa.launch")
    fromS("pfa.founders")
    fromS("id.carson")
    xa = sx("anth.pfa")
    words = S["anth.pfa"]["source_words"]
    parts = [int(a) * 1_000_000 for a in re.findall(r"contributing (?:an additional )?\$(\d+) million to Public First Action", words)]
    total = re.search(r"bringing our total support to \$(\d+) million", words)
    limit = re.search(r"cannot be used to influence the election of any candidate for federal, state, or local office", words)
    if not (len(parts) == 2 and sum(parts) == int(S["anth.pfa"]["value"]) and total and int(total.group(1)) * 1_000_000 == sum(parts) and limit):
        FAIL.append(f"anth.pfa: the two announcements {parts} do not make {S['anth.pfa']['value']}, or the limit sentence is missing")
    xr = sx("pfa.founders")
    people = xr["people"]
    roles = {n: xr["role"] for n in SIGNERS if S[f"signer.{n}.name"]["value"] in people}
    if len(roles) != len(people):
        FAIL.append("pfa.founders: a founder is not among the signers by name")
    founded = re.search(r"Public First Action was founded by former Rep\. Brad Carson \(D-OK\) and former Rep\. Chris Stewart \(R-UT\)",
                        S["pfa.founders"]["source_words"])
    cof = re.findall(r"said (Brad Carson|Chris Stewart), co-founder of Public First Action", S["pfa.founders"]["source_words"])
    if not founded or sorted(cof) != sorted(people):
        FAIL.append("pfa.founders: the founders sentence or the two co-founder lines are missing")
    PFA = dict(body="Public First Action", amount=int(S["anth.pfa"]["value"]), parts=parts, verb=xa["verb"], dates=xa["years"],
               limit=limit.group(0) if limit else "", founded=founded.group(0) if founded else "", roles=roles)
    if PFA["body"] not in words:
        FAIL.append("the body's name is not in Anthropic's words")
    put("pfa.node", "body_pfa", PFA["body"], "the group Anthropic itself announced money for (not on the letter)", "S", "anth.pfa",
        words, primary_of(S["anth.pfa"]["source"]), {"roles": roles})
    put("pipe.anth.pfa", "pipe_announced", PFA["amount"], "announced by Anthropic, its own pages", "S", "anth.pfa", words,
        primary_of(S["anth.pfa"]["source"]), {"vehicle": "anthropic", "group": "pfa", "verb": PFA["verb"], "dates": PFA["dates"],
                                              "parts": parts, "limit": PFA["limit"], "received": "no filing read shows it received"})
    if "not shown paid" not in S["kevin.readme.pfa"]["source_words"] or "name no Anthropic PBC receipt" not in S["anth.pfa"]["reader_note"]:
        FAIL.append("the 'not shown received' words are not in the reader's rows")
for p in PIPES:
    put(p["id"], "pipe", "+".join(str(a) for a in p["amounts"]), f"{p['verb']}: {p['vehicle']} -> {p['group']}", p["rec"], p["row"],
        p["words"], p["primary"], {k: v for k, v in p.items() if k not in ("rec", "row", "words", "primary", "id")})

# ------------------------------------------------------------------ the count by the rule (Hudson both ways; the role tie)
INSIDE = {"cg": "moskovitz", "gv": "moskovitz", "ledger": "tallinn", "sff": "tallinn", "schmidt": "schmidt"}
GROUPS = set(BODY_KEY.values())


def money_groups(test):
    return {p["group"] for p in PIPES if p["vehicle"] in INSIDE and not p["outside"] and p["group"] in GROUPS and test(p)}


def count(without=()):
    P_ = lambda t: money_groups(lambda p: p["vehicle"] not in without and t(p))  # noqa: E731
    lst = [n for n in SIGNERS if SG[n] in P_(lambda p: p["vehicle"] == "cg")]
    money_core = [n for n in SIGNERS if SG[n] in P_(lambda p: not p["commission"])]
    money_all = [n for n in SIGNERS if SG[n] in P_(lambda p: True)]
    role = sorted(PFA["roles"], key=int) if PFA else []
    core = sorted(set(money_core) | set(role), key=int)
    allm = sorted(set(money_all) | set(role), key=int)
    return dict(list_only=lst, money_core=money_core, money_all=money_all, role=role, core=core, all=allm,
                role_only=[n for n in role if n not in money_all])


c, c_nos = count(), count(("schmidt",))
core_g = sorted({SG[n] for n in c["money_core"]})
all_g = sorted({SG[n] for n in c["money_all"]})
former = [n for n in SIGNERS if SG[n] is None]
none_g = sorted(GROUPS - set(all_g))
none_s = [n for n in SIGNERS if SG[n] in none_g]
not_tied = [n for n in SIGNERS if n not in c["all"]]
CNT = dict(total=len(SIGNERS), list_only=len(c["list_only"]), list_groups=len({SG[n] for n in c["list_only"]}),
           money_core=len(c["money_core"]), money_core_groups=len(core_g), role_only=len(c["role_only"]),
           core=len(c["core"]), with_commission=len(c["all"]), commission_groups=sorted(set(all_g) - set(core_g)),
           other_core=len(c["money_core"]) - len(c["list_only"]),
           tallinn_groups=sorted({p["group"] for p in PIPES if p["vehicle"] in ("ledger", "sff") and p["group"] in core_g}
                                 - {SG[n] for n in c["list_only"]}),
           schmidt_groups=sorted({p["group"] for p in PIPES if p["vehicle"] == "schmidt" and p["group"] in core_g}),
           former=len(former), former_untied=len([n for n in former if n in not_tied]), none_groups=none_g, none_signers=len(none_s),
           not_tied=len(not_tied), nos_core=len(c_nos["core"]), nos_with=len(c_nos["all"]),
           signers_list=c["list_only"], signers_core=c["core"], signers_with=c["all"], signers_role=c["role"],
           signers_role_only=c["role_only"], signers_former=former, signers_none=none_s, signers_not_tied=not_tied,
           switch_a=SWITCH_A_COMMISSION_BOTH_WAYS, switch_b=SWITCH_B_ANTHROPIC_ANNOUNCED,
           bodies_with_money=sorted({p["group"] for p in PIPES if p["vehicle"] in INSIDE and p["group"] in ORDER}),
           investors=sorted({INSIDE[p["vehicle"]] for p in PIPES if p["vehicle"] in INSIDE and p["group"] in all_g}))
for k in ("total", "list_only", "list_groups", "money_core", "role_only", "core", "with_commission", "former", "former_untied",
          "none_signers", "not_tied", "nos_core", "nos_with", "other_core"):
    put(f"count.signers.{k}", "count", CNT[k], f"signers count: {k}", "computed", "make_record.py from signer.*, pipe.* and pfa.founders rows",
        "", "", {"switch_a": SWITCH_A_COMMISSION_BOTH_WAYS, "switch_b": SWITCH_B_ANTHROPIC_ANNOUNCED})
put("count.bodies_with_money", "count", len(CNT["bodies_with_money"]), "bodies in column 4 with money on record from a funder inside the rule",
    "computed", "pipe.* rows", ", ".join(CNT["bodies_with_money"]))
put("count.bodies_drawn", "count", len(ORDER), "bodies drawn in column 4 (the letter's eleven groups and the machine map's other three)",
    "computed", "body.* rows", ", ".join(ORDER))
# the reader's counts file, as a control: its "R reader ... Public First role tie IN" line must give the same numbers
cc = SIGN_COUNTS.read_text(encoding="utf-8")
mr = re.search(r"R reader .*?Public First role tie (IN|OUT): (\d+) of 15 without commission money, (\d+) with it; not tied: (\d+)" if False else
               r"R reader \(FDD solid[^\n]*Public First role tie " + ("IN" if SWITCH_B_ANTHROPIC_ANNOUNCED else "OUT") +
               r": (\d+) of 15 without commission money, (\d+) with it; not tied: (\d+)", cc)
mn = re.search(r"without the Schmidt fund at all; Public First role tie " + ("IN" if SWITCH_B_ANTHROPIC_ANNOUNCED else "OUT") +
               r": (\d+) of 15 without commission money, (\d+) with it", cc)
if SWITCH_A_COMMISSION_BOTH_WAYS:
    EQ.append("signers count: switch (a) is True, the reader's file has no line for it under the role tie as set; no control")
elif not (mr and mn):
    FAIL.append("counts_checked.txt: the reader's line for these settings is missing")
else:
    ok = (int(mr.group(1)), int(mr.group(2)), int(mr.group(3)), int(mn.group(1)), int(mn.group(2))) == \
         (CNT["core"], CNT["with_commission"], CNT["not_tied"], CNT["nos_core"], CNT["nos_with"])
    EQ.append(f"signers count: mine {CNT['core']} / {CNT['with_commission']} / not tied {CNT['not_tied']} / without Schmidt "
              f"{CNT['nos_core']} and {CNT['nos_with']} | the reader's counts_checked.txt {mr.group(1)} / {mr.group(2)} / not tied "
              f"{mr.group(3)} / without Schmidt {mn.group(1)} and {mn.group(2)} | {'EQUAL' if ok else 'DIFFERENT'}")
    if not ok:
        FAIL.append("my signer counts differ from the reader's")

# ------------------------------------------------------------------ column 5: the census (strong rows), per searched body
strong = [r for r in C if r["reader_class"] == "strong"]
for b in M_BODIES:
    rows = [r for r in strong if r["body"] == b]
    since = [r for r in rows if r["reader_date_iso"] >= SINCE]
    put(f"acts.n.{b}", "count", len(rows), f"strong acts of {b} in the census reader's table", "C",
        f"rows with body={b} and reader_class=strong", ", ".join(r["row_id"] for r in rows))
    put(f"acts.m.{b}", "count", len(since), f"of them dated {SINCE} or later (reader_date_iso)", "C",
        f"same rows, reader_date_iso >= {SINCE}", ", ".join(r["row_id"] for r in since))
tot = len([r for r in strong if r["body"] in SEARCHED])
tot_since = len([r for r in strong if r["body"] in SEARCHED and r["reader_date_iso"] >= SINCE])
reposts = len([r for r in strong if r["body"] in SEARCHED and r["in_type"] == "repost"])
weaker = len([r for r in C if r["reader_class"] == "weak"]) + len([r for r in C if r["reader_class"] == "borderline" and "asks nothing" in r["reader_why"]])
gain = len([r for r in C if r["reader_class"] == "gain"]) + len([r for r in C if r["reader_class"] == "borderline" and "U.S. buyers first" in r["reader_why"]])
first = min(r["reader_date_iso"] for r in strong if r["body"] in SEARCHED)
last = max(r["reader_date_iso"] for r in strong if r["body"] in SEARCHED)
put("acts.total", "count", tot, "strong acts of the eight searched bodies", "C", "reader_class=strong", "")
put("acts.since", "count", tot_since, f"of them dated {SINCE} or later", "C", f"reader_class=strong, reader_date_iso >= {SINCE}", "")
put("acts.reposts", "count", reposts, "reposts among them", "C", "reader_class=strong, in_type=repost", "")
put("acts.weaker", "count", weaker, "weaker items not counted", "C", "reader_class=weak, and borderline 'asks nothing'", "")
put("acts.gain", "count", gain, "\"U.S. buyers first\" items not counted", "C", "reader_class=gain, and borderline 'U.S. buyers first'", "")
put("acts.first", "date", first, "the first strong act's date", "C", "min reader_date_iso of strong rows", "")
put("acts.last", "date", last, "the last strong act's date", "C", "max reader_date_iso of strong rows", "")
put("acts.since_date", "date", "Oct. 29, 2026", "the cut date", "M", "since.date", M["since.date"]["source_words"], "", SINCE)
rc = RC_PATH.read_text(encoding="utf-8")
mh = re.search(r"READER headline_strong\s+total\s+(\d+) since Oct 29\s+(\d+) reposts (\d+).*?by body (\{[^}]*\})", rc)
mw = re.search(r"READER weaker_incl_iaps1\s+total\s+(\d+)", rc)
mg = re.search(r"READER gain_us_first_incl_ari4\s+total\s+(\d+)", rc)
if not (mh and mw and mg):
    FAIL.append("reader_counts.txt: a headline, weaker or gain line is missing")
else:
    rb = json.loads(mh.group(4).replace("'", '"'))
    mine = {b: int(next(r["value"] for r in OUT if r["id"] == f"acts.n.{b}")) for b in M_BODIES}
    ctl = [int(mh.group(1)) == tot, int(mh.group(2)) == tot_since, int(mh.group(3)) == reposts, rb == mine,
           int(mw.group(1)) == weaker, int(mg.group(1)) == gain]
    EQ.append(f"census: mine total {tot}, since {tot_since}, reposts {reposts}, weaker {weaker}, gain {gain}, by body {mine} | the reader's "
              f"reader_counts.txt: {mh.group(1)}, {mh.group(2)}, {mh.group(3)}, {mw.group(1)}, {mg.group(1)}, {rb} | {'EQUAL' if all(ctl) else 'DIFFERENT'}")
    if not all(ctl):
        FAIL.append("my census counts differ from the reader's reader_counts.txt")
# the search, in the census reader's own words (its foot lines and its finding on ARI's file list)
rd = RD_PATH.read_text(encoding="utf-8")
for rid, pat in (("search.window", r"Acts found by a written search of each body's own website, Oct\. 1, 2023 to Dec\. 5, 2026"),
                 ("search.sections", r"\(CFR and CNAS: analysis\s+sections only\)"),
                 ("search.ari_only", r"A3's file list and site search were applied to ARI alone"),
                 ("search.hosts", r"The search cannot see PDFs on file hosts it did not open \(CNAS, FAI\)"),
                 ("search.govai_host", r"GovAI's on govai\.b-cdn\.net \(12 pages,\s+12 PDFs, none opened\)"),
                 ("search.kinds", r"podcasts, video, social posts or staff writing elsewhere, so 71 is a floor"),
                 ("search.not_ranking", r"do not present the per-body\s+split as who did most"),
                 ("search.more", r"At least 3 more acts sit in CNAS and FAI PDFs the search never opened"),
                 ("search.gain", r"6\s+\"U\.S\. buyers first\" items")):
    mm = re.search(pat, rd)
    if not mm:
        FAIL.append(f"{rid}: not in the census reader's READING.md")
    put(rid, "search", re.sub(r"\s+", " ", mm.group(0)) if mm else "", "the census search, in its reader's words", "RD", rid,
        re.sub(r"\s+", " ", mm.group(0)) if mm else "", str(RD_PATH))

# the acts drawn on each tile: the machine map's act rows (a second reader passed their labels) that the census reader counts
# as strong, newest first; ties broken by the record's order
on_map = {r["on_map"]: r for r in C if r["on_map"]}
TILE = {}
order = {rid: i for i, rid in enumerate(M)}
for b in M_BODIES:
    keep = [(rid, r) for rid, r in M.items() if r["kind"] == "act" and r["body"] == b and on_map.get(rid, {}).get("reader_class") == "strong"]
    keep.sort(key=lambda t: (t[1]["date"], -order[t[0]]), reverse=True)
    TILE[b] = [rid for rid, _ in keep[:ACTS_PER_TILE]]
    for rid, r in keep[:ACTS_PER_TILE]:
        cr = on_map[rid]
        if cr["reader_date_iso"] != r["date"]:
            FAIL.append(f"{rid}: the map's date {r['date']} is not the census reader's {cr['reader_date_iso']}")
        put(f"tile.{rid}", "act", r["value"], f"an act of {b}, drawn on its tile", "M", rid, r["source_words"], primary_of(r["source"]),
            {"date": r["date"], "census_row": cr["row_id"], "reader_class": cr["reader_class"], "body": b})

# the other side: the census builder's other-side rows and the census reader's cut that "argues the other way" (c1234), each on its
# body's tile with a short quotation copied from the row; FRAG names the fragment and the words before it (from the row's own kind)
FRAG = {
    "c0833": ("Report: commitments could include", 'relaxing the "presumption of denial" licensing policy for chip exports to lower-risk customers in China', "quoted_sentence"),
    "c0976": ("Repost from RAND:", "the United States should instead rent them to China", "quoted_sentence"),
    "c1234": ("Paper:", "a blanket ban on this access would likely lead to adverse outcomes", "reader_why"),
    "c1236": ("Public comment:", "fully restricting compute access via IaaS would result in adverse outcomes", "quoted_sentence"),
    "c1370": ("Podcast page, a guest's view:", "policy focus has mistakenly shifted to controlling the chips themselves", "quoted_sentence"),
}
other = [dict(r, _src="OS") for r in OS] + [dict(r, _src="C") for r in C if r["reader_class"] == "out" and r["reader_why"].startswith("argues the other way")]
OTHER = {}
for r in other:
    rid = r["row_id"]
    if rid not in FRAG:
        FAIL.append(f"other-side row {rid} has no fragment chosen: add it to FRAG")
        continue
    pre, frag, col = FRAG[rid]
    if frag not in r[col]:
        FAIL.append(f"other-side {rid}: fragment not in its row's {col}")
    date = r.get("date_iso") if r["_src"] == "OS" else r["reader_date_iso"]
    OTHER.setdefault(r["body"], []).append((date, rid))
    put(f"other.{rid}", "other_side", f"{pre} \"{frag.replace(chr(34), chr(39))}\"", f"a piece of {r['body']} on the other side, on its own site",
        r["_src"], rid, r[col], census_src(r["saved_text"]) if r.get("saved_text") else "",
        {"date": date, "body": r["body"], "address": r["address"], "why": r.get("reason_out") or "argues the other way"})
OTHER = {b: [rid for _, rid in sorted(v, reverse=True)] for b, v in OTHER.items()}



# ==================================================================================================================================
# PART 2: the upstream layer (version 2), read from the upstream reader's CHECKED tables (its DONE stands); the builder's money table
# supplies the rows behind each pair, and every row drawn is also found again here in its primary file.
# The rulings on the reader's findings (2026-12-08) are applied where marked RULING-S<n>.
# ==================================================================================================================================
import html as _html
import collections

CG_INDEX = EP("SRC:coefficient_grants_index_20261125.tsv")
SERIES_A = EP("SRC:pages__series-a.html")
SERIES_B = EP("SRC:ea-ag-labs-19__text.txt")
FTX_TXT = EP("SRC:ea-aw-011-wayback__text.txt")
FTX_HTML = EP("SRC:ea-aw-011-wayback__body.html")
LTBT = EP("SRC:anthropic-ltbt__text.txt")
CSET_ACT = EP("SRC:adj-smugglec-110__text.txt")
CSET_REL = EP("SRC:pages__cset-georgetown.html")
HZ_PAGE = EP("SRC:ea-ln-r7o39b-38__text.txt")
EPOCH_PAGE = EP("SRC:tb-ln-funders-125__body.html")
TB_LAUNCH = EP("SRC:tb-ln-grantees-2__text.txt")
FELLOW = EP("record/inputs/fellow_pieces.tsv")
GV_FY24 = EP("SRC:irs-goodventures-990pf-fy2024__202641359349102829_public.xml")
OPAF24 = EP("SRC:irs-opaf-990-2024__202513209349301211_public.xml")
SFF24 = EP("SRC:sff-2024-recommendations__text.txt")
RAND_P = {"vital": EP("SRC:fed-p-heim-030__text.txt"), "rent": EP("SRC:tb-r4c-r6g04-71__text.txt"), "reversal": EP("SRC:fed-p-chan-034__text.txt")}
UP_TABLE = {"PAIRS": "record/inputs/upstream_pairs_checked.tsv", "UPSTREAM": "record/inputs/upstream_ties_checked.tsv", "BODIES": "record/inputs/upstream_bodies_checked.tsv", "JOURNALISM": "record/inputs/upstream_journalism_checked.tsv", "MONEY": "record/inputs/upstream_money.tsv"}
REFIND = []          # one line per MONEY row re-found (or not)
LOADED = {}          # table -> (status, path, verdict column)


def norm(s):
    s = _html.unescape(s or "")
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-"), ("\xa0", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def page_text(path):
    t = Path(path).read_text(encoding="utf-8", errors="replace")
    if str(path).endswith((".html", ".htm")):
        t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S)
        t = re.sub(r"<[^>]+>", " ", t)
    return norm(t)


def read_tsv(path):
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def load(name):
    """ONE loader: the reader's checked table. The reader's verdict column is 'verdict_reader' where the builder's table
    already had a 'verdict' column, else 'verdict'."""
    chk = EP(UP_TABLE[name])
    if chk.exists():
        rows = read_tsv(chk)
        vcol = "verdict_reader" if "verdict_reader" in rows[0] else ("verdict" if "verdict" in rows[0] else None)
        if vcol is None:
            sys.exit(f"STOP: {chk} exists but has no verdict column: read its format and map it here")
        LOADED[name] = ("checked", str(chk), vcol)
        return rows
    sys.exit(f"{chk}: the checked table is missing")


PAIRS_T, UPSTREAM_T, BODIES_T, JOURN_T = load("PAIRS"), load("UPSTREAM"), load("BODIES"), load("JOURNALISM")
MONEY_T = read_tsv(EP(UP_TABLE["MONEY"]))
REL.update({"PAIRS": LOADED["PAIRS"][1], "UPSTREAM": LOADED["UPSTREAM"][1], "BODIES": LOADED["BODIES"][1],
            "JOURNALISM": LOADED["JOURNALISM"][1], "MONEY": UP_TABLE["MONEY"]})
PV = LOADED["PAIRS"][2]

# ---------------------------------------------------------------- the source: Anthropic's two funding pages, word for word
ta, tb = page_text(SERIES_A), page_text(SERIES_B)
SA = re.search(r"The Series A round was led by Jaan Tallinn, technology investor and co-founder of Skype\. The round included "
               r"participation from James McClave, Dustin Moskovitz, the Center for Emerging Risk Research, Eric Schmidt, and others\.", ta)
SB = re.search(r"The Series B round was led by Sam Bankman-Fried, CEO of FTX\. The round also included participation from Caroline "
               r"Ellison, Jim McClave, Nishad Singh, Jaan Tallinn, and the Center for Emerging Risk Research \(CERR\)\.", tb)
SB_PUB = re.search(r"PUBLISHED: (\d{4}-\d{2}-\d{2})T", SERIES_B.read_text(encoding="utf-8"))
SB_AMT = re.search(r"has raised \$(\d+) million in a Series B", tb)
if not (SA and SB and SB_PUB and SB_AMT):
    FAIL.append("a Series A or B sentence, the B page's date or its amount is not where expected")
put("src.a.sentence", "quote", SA.group(0) if SA else "", "Series A page: who led and who took part, word for word", str(SERIES_A), "page text",
    SA.group(0) if SA else "", str(SERIES_A))
put("src.b.sentence", "quote", SB.group(0) if SB else "", "Series B page: who led and who took part, word for word", str(SERIES_B), "page text",
    SB.group(0) if SB else "", str(SERIES_B))
put("src.b.published", "date", SB_PUB.group(1) if SB_PUB else "", "the Series B page's PUBLISHED line", str(SERIES_B), "PUBLISHED line",
    SB_PUB.group(0) if SB_PUB else "", str(SERIES_B))
put("src.b.round", "fact", f"${SB_AMT.group(1)} million Series B" if SB_AMT else "", "the Series B page's amount", str(SERIES_B), "page text",
    SB_AMT.group(0) if SB_AMT else "", str(SERIES_B))
named_a = ["Jaan Tallinn"] + [n.strip() for n in re.sub(r",? and others\.$", "", SA.group(0).split("participation from ")[1]).split(",")] if SA else []
named_b = ["Sam Bankman-Fried"] + [re.sub(r"^and ", "", n.strip()).rstrip(".") for n in SB.group(0).split("participation from ")[1].split(",")] if SB else []
named_a = [n for n in named_a if n]
named_b = [re.sub(r" \(CERR\)$", "", n) for n in named_b if n]
put("src.a.named", "list", "; ".join(named_a), "investors the Series A sentence names (parsed)", str(SERIES_A), "src.a.sentence", SA.group(0) if SA else "")
put("src.b.named", "list", "; ".join(named_b), "investors the Series B sentence names (parsed)", str(SERIES_B), "src.b.sentence", SB.group(0) if SB else "")


# ---------------------------------------------------------------- ties (UPSTREAM, checked): each tie's words re-found in its record
def ups(pred):
    rows = [r for r in UPSTREAM_T if pred(r)]
    if len(rows) != 1:
        FAIL.append(f"UPSTREAM: expected one row, found {len(rows)}")
        return {}
    return rows[0]


def tie_ok(r):
    p = r.get("tie_record", "")
    if not p or not known(p):
        return False
    if p.endswith(".xml"):          # a return prints names in capitals
        return norm(r["tie_words"]).upper() in page_text(p).upper()
    return norm(r["tie_words"]) in page_text(p)


U_OPAF = ups(lambda r: r["funder_or_vehicle"].startswith("Open Philanthropy Action Fund"))
U_FTX = ups(lambda r: r["funder_or_vehicle"] == "FTX Future Fund")
U_FLI = ups(lambda r: r["funder_or_vehicle"] == "Future of Life Institute")
U_FP = ups(lambda r: r["funder_or_vehicle"] == "Founders Pledge (US)")
U_LTBT = ups(lambda r: r["person_or_body"] == "Richard Fontaine")
U_NOMONEY = [r for r in UPSTREAM_T if r["verdict"].startswith("TIE ON RECORD, NO MONEY TO BODIES")]
for key, r in (("opaf", U_OPAF), ("ftx", U_FTX), ("fli", U_FLI), ("fp", U_FP), ("ltbt", U_LTBT)):
    ok = tie_ok(r)
    REFIND.append(f"tie {key}: words {r.get('tie_words', '')[:70]!r} in {r.get('tie_record', '')}: {'FOUND' if ok else 'NOT FOUND'}; "
                  f"reader: {r.get(LOADED['UPSTREAM'][2], '')[:80]!r}")
    if not ok:
        FAIL.append(f"tie {key}: its words are not found in its record")
for r in U_NOMONEY:
    ok = tie_ok(r)
    REFIND.append(f"tie (no money) {r['funder_or_vehicle'][:50]}: {'FOUND' if ok else 'NOT FOUND'}")
    if not ok:
        FAIL.append(f"tie (no money) {r['funder_or_vehicle']}: words not found")


def clean_name(s):
    s = re.sub(r"\s*\(501\(c\)\(\d\)[^)]*\)", "", s)
    return re.sub(r"\s*\(EIN [^)]*\)", "", s).strip()


for key, r in (("opaf", U_OPAF), ("ftx", U_FTX), ("fp", U_FP)):
    nm = re.sub(r" \(US\)$", "", clean_name(r["funder_or_vehicle"]))
    put(f"veh.{key}.name", "vehicle", nm, "the vehicle's name as the checked UPSTREAM table prints it (EIN and kind stripped)", "UPSTREAM",
        r["person_or_body"] + " | " + r["funder_or_vehicle"], r["funder_or_vehicle"])
NOMONEY = [clean_name(r["funder_or_vehicle"]).replace("; ", " and ") for r in U_NOMONEY]
WHOSE = []
for r in U_NOMONEY:
    who = r["person_or_body"]
    if "Cari Tuna" in who:
        WHOSE.append(f"{clean_name(r['funder_or_vehicle'])} (officers include Cari Tuna)")
    elif "McClave" in who:
        WHOSE.append(f"James McClave's {clean_name(r['funder_or_vehicle']).replace('; ', ' and ')}")
    elif "Schmidt" in who:
        WHOSE.append(f"{clean_name(r['funder_or_vehicle'])} (Eric and Wendy Schmidt)")
    else:
        WHOSE.append(clean_name(r["funder_or_vehicle"]))
put("veh.nomoney.whose", "list", "; ".join(WHOSE), "the same vehicles with whose they are, from the person column of the checked UPSTREAM rows",
    "UPSTREAM", "person_or_body of the TIE ON RECORD, NO MONEY TO BODIES rows", " | ".join(r["person_or_body"] for r in U_NOMONEY))
put("veh.nomoney", "list", "; ".join(NOMONEY), "vehicles tied to an investor on the records read, with no money to any body here", "UPSTREAM",
    "verdict TIE ON RECORD, NO MONEY TO BODIES", " | ".join(r["funder_or_vehicle"] for r in U_NOMONEY))
ox = OPAF24.read_text(encoding="utf-8")
opaf_off = {norm(re.search(r"<PersonNm>(.*?)</PersonNm>", g).group(1)): norm(re.search(r"<TitleTxt>(.*?)</TitleTxt>", g).group(1))
            for g in re.findall(r"<Form990PartVIISectionAGrp>(.*?)</Form990PartVIISectionAGrp>", ox, re.S)}
opaf_c = re.search(r'<Organization501cInd organization501cTypeTxt="(\d+)">X<', ox)
put("veh.opaf.officers", "officers", f"Cari Tuna, {opaf_off.get('CARI TUNA', '?')}; Dustin Moskovitz, {opaf_off.get('DUSTIN MOSKOVITZ', '?')}",
    "the Open Philanthropy Action Fund's 2024 Form 990, Part VII", str(OPAF24), "Form990PartVIISectionAGrp",
    f"CARI TUNA {opaf_off.get('CARI TUNA')}; DUSTIN MOSKOVITZ {opaf_off.get('DUSTIN MOSKOVITZ')}", str(OPAF24))
put("veh.opaf.kind", "fact", f"501(c)({opaf_c.group(1)})" if opaf_c else "", "the kind of body its own return states", str(OPAF24),
    "Organization501cInd", opaf_c.group(0) if opaf_c else "", str(OPAF24))
if not (opaf_c and opaf_off.get("CARI TUNA") == "PRESIDENT/DIRECTOR" and opaf_off.get("DUSTIN MOSKOVITZ") == "DIRECTOR"):
    FAIL.append("the Action Fund's officers or kind are not on its return as the reader quotes them")
# the FTX Future Fund: OUTSIDE the rule (RULING-S1), with the record's own limits
ft = page_text(FTX_TXT)
FT_PROJ = re.search(r"The Future Fund is a project of the FTX Foundation, a philanthropic collective", ft)
FT_UPD = re.search(r"Last updated: (September 1, 2022)", ft)
FT_CAP = re.search(r"web\.archive\.org/web/(\d{4})(\d{2})(\d{2})\d+id_/https://ftxfuturefund\.org/our-grants/", FTX_TXT.read_text(encoding="utf-8"))
FT_NOPERSON = "Bankman" not in ft
if not (FT_PROJ and FT_UPD and FT_CAP and FT_NOPERSON):
    FAIL.append("the FTX Future Fund page's words, update date, capture or 'names no person' do not hold")
put("veh.ftx.tie", "quote", FT_PROJ.group(0) if FT_PROJ else "", "its own grants page as archived", str(FTX_TXT), "footnote 2",
    FT_PROJ.group(0) if FT_PROJ else "", str(FTX_TXT), {"names_no_person": FT_NOPERSON})
put("veh.ftx.updated", "date", FT_UPD.group(1) if FT_UPD else "", "its list's own 'Last updated' line", str(FTX_TXT), "head",
    FT_UPD.group(0) if FT_UPD else "", str(FTX_TXT))
put("veh.ftx.captured", "date", "-".join(FT_CAP.groups()) if FT_CAP else "", "the Internet Archive capture read", str(FTX_TXT), "CAPTURE line",
    FT_CAP.group(0) if FT_CAP else "", str(FTX_TXT))
put("veh.ftx.reader", "ruling", U_FTX.get(LOADED["UPSTREAM"][2], ""), "the upstream reader's words for the fund", "UPSTREAM", "FTX row",
    U_FTX.get("corrected", ""))
fl = page_text(resolve(U_FLI["tie_record"]))
FLI_BUT = re.search(r"Vitalik Buterin, our largest donor by far, has no formal or informal role in our decision-making\.", fl)
FLI_DIR = re.search(r"He takes part in decisions as one of five directors", fl)
if not (FLI_BUT and FLI_DIR):
    FAIL.append("the Future of Life Institute's two sentences are not on its page")
put("veh.fli.buterin", "quote", FLI_BUT.group(0) if FLI_BUT else "", "its own finances page", U_FLI["tie_record"], "page text",
    FLI_BUT.group(0) if FLI_BUT else "", U_FLI["tie_record"])
put("veh.fli.fivedir", "quote", FLI_DIR.group(0) if FLI_DIR else "", "its own finances page, of Jaan Tallinn", U_FLI["tie_record"], "page text",
    FLI_DIR.group(0) if FLI_DIR else "", U_FLI["tie_record"])
# the trustee line (a role, not money): drawn when the upstream reader's table confirms the page's words
lt = page_text(LTBT)
LT_W = re.search(r"Richard Fontaine, CEO of the Center for a New American Security", lt)
LT_ASOF = re.search(r"As of (October 2026), the current Trustees are", lt)
put("role.fontaine", "role", LT_W.group(0) if LT_W else "", "Anthropic's own Long-Term Benefit Trust page", str(LTBT), "page text",
    LT_W.group(0) if LT_W else "", str(LTBT), {"as_of": LT_ASOF.group(1) if LT_ASOF else ""})
FONTAINE_ON = bool(U_LTBT) and bool(LT_W) and bool(LT_ASOF) and LOADED["UPSTREAM"][0] == "checked" and \
    "Richard Fontaine, CEO of the Center for a New American Security" in U_LTBT.get("record_words", "") and \
    not U_LTBT.get(LOADED["UPSTREAM"][2], "").upper().startswith("FALSE")

# ---------------------------------------------------------------- money lines: re-found row by row in the primary files
CG_ROWS = {}
with CG_INDEX.open(encoding="utf-8", newline="") as fh:
    for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
        CG_ROWS[r["record_id"]] = r
XML_BLOCKS = {}


def xml_blocks(path):
    if path not in XML_BLOCKS:
        t = Path(path).read_text(encoding="utf-8")
        out = []
        for tag, amt_t, pur_t in (("GrantOrContributionPdDurYrGrp", "Amt", "GrantOrContributionPurposeTxt"),
                                  ("RecipientTable", "CashGrantAmt", "PurposeOfGrantTxt")):
            for b in re.findall(rf"<{tag}>(.*?)</{tag}>", t, re.S):
                a = re.search(rf"<{amt_t}>(\d+)</{amt_t}>", b)
                p_ = re.search(rf"<{pur_t}>(.*?)</{pur_t}>", b, re.S)
                n_ = " ".join(re.findall(r"<BusinessNameLine\dTxt>(.*?)</BusinessNameLine\dTxt>", b))
                out.append((int(a.group(1)) if a else None, norm(p_.group(1)) if p_ else "", norm(n_)))
        XML_BLOCKS[path] = out
    return XML_BLOCKS[path]


LEDGER_LINES = LEDGER.read_text(encoding="utf-8").splitlines()
SFF_LINES = {}
FTX_CELLS = None
USED_XML = collections.Counter()


def ftx_cells():
    global FTX_CELLS
    if FTX_CELLS is None:
        t = FTX_HTML.read_text(encoding="utf-8", errors="replace")
        t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S)
        t = re.sub(r"<[^>]+>", "\n", t)
        FTX_CELLS = [norm(c) for c in t.split("\n") if norm(c)]
    return FTX_CELLS


def refind(m):
    """True when the MONEY row's amount and words are found in the primary file it names."""
    rec, amt = m["record"], int(round(float(m["amount"])))
    src = str(resolve(m["source_file"]))
    loc = m["locator"]
    if rec == "CG_LIST":
        g = CG_ROWS.get(loc.split()[0])
        return bool(g) and int(g["amount_usd"]) == amt and norm(g["grantee"]) == norm(m["recipient_as_printed"]) and g["award_date_utc"] == m["date"]
    if rec in ("GV_990PF", "OPAF_990", "SCHMIDT_990PF", "FP_990", "FLI_990"):
        key = (src, amt, norm(m["purpose"]), norm(m["recipient_as_printed"])[:12])
        have = sum(1 for a, p_, n_ in xml_blocks(src) if a == amt and p_ == norm(m["purpose"]) and n_[:12] == key[3])
        USED_XML[key] += 1
        return have >= USED_XML[key]
    if rec == "LEDGER":
        n = int(re.search(r"text line (\d+)", loc).group(1)) - 1
        L_ = LEDGER_LINES[n:n + 7]
        return (len(L_) == 7 and L_[0].strip() == m["date"] and L_[2].strip() == m["currency"] and
                int(L_[3].replace(",", "").strip()) == amt and norm(L_[5]) == norm(m["recipient_as_printed"]) and norm(L_[6]) == norm(m["purpose"]))
    if rec in ("SFF_2024", "SFF_2025"):
        lines = SFF_LINES.setdefault(src, Path(src).read_text(encoding="utf-8").splitlines())
        n = int(re.search(r"text line (\d+)", loc).group(1)) - 1
        cell = f"${amt:,}"
        name_ = norm(re.sub(r" \(receiving charity:.*\)$", "", m["recipient_as_printed"]))
        return norm(lines[n]) == name_ and any(l_.strip().startswith(cell) for l_ in lines[n + 1:n + 12])
    if rec == "FTX_FF":
        c = ftx_cells()
        for i in range(len(c) - 3):
            if c[i] == norm(m["recipient_as_printed"]) and norm(m["purpose"])[:60] in " ".join(c[i + 1:i + 4]):
                if any(x == f"${amt:,}" for x in c[i + 1:i + 6]):
                    return True
        return False
    return False


FAMILY = {"CG_LIST": "moskovitz", "GV_990PF": "moskovitz", "OPAF_990": "moskovitz", "LEDGER": "tallinn", "SFF_2024": "tallinn",
          "SFF_2025": "tallinn", "SCHMIDT_990PF": "schmidt", "FTX_FF": "outside", "FLI_990": "outside", "FP_990": "outside"}   # RULING-S1: FTX outside
VEH_OF = {"CG_LIST": "cg", "GV_990PF": "gv", "OPAF_990": "opaf", "LEDGER": "ledger", "SFF_2024": "sff", "SFF_2025": "sff",
          "SCHMIDT_990PF": "schmidt", "FTX_FF": "ftx", "FLI_990": "fli", "FP_990": "fp"}
VERB_OF = {"cg": "awarded", "gv": "paid", "opaf": "paid", "ledger": "disbursed", "sff": "recommended", "schmidt": "paid", "ftx": "recommended",
           "fp": "paid", "fli": "recommended"}
SISTER_OF = {"ari_cri": ("ari", "Center for Responsible Innovation", "ARI's sister charity"),
             "ifp_action": ("ifp", "IFP Action", "IFP's sister group")}
BAND = {"A": ["ari", "k80", "govai", "iaps", "ifp", "cnas", "fai", "cfr"],       # ARI first: its signers sit at the top, next to the co-founder line
        "B": ["hudson", "caisaf", "encode", "fdd", "dp", "tip"],
        "C": ["cset", "rand"],
        "D": ["cais", "horizon", "lawai", "caip", "epoch", "carnegie"],
        "E": ["tarbell", "chinatalk"]}
ALL_BODIES = [b for k in "ABCDE" for b in BAND[k]]
BAND_OF = {b: k for k in BAND for b in BAND[k]}
pairs_by = collections.defaultdict(list)
for r in PAIRS_T:
    pairs_by[(r["record"], r["body"])].append(r)
NAMES_RE = {"k80": r"80,?000 hours", "govai": r"governance of ai|govai", "iaps": r"institute for ai policy", "ifp": r"institute for progress",
            "ifp_action": r"ifp action", "cnas": r"new american security", "fai": r"american innovation|lincoln network",
            "ari": r"americans for responsible innovation", "ari_cri": r"center for responsible innovation", "cfr": r"council on foreign relations",
            "hudson": r"hudson institute", "caisaf": r"ai safety action fund|cais af", "encode": r"encode", "fdd": r"defense of democracies",
            "dp": r"demand progress", "tip": r"tech integrity", "cset": r"security and emerging technology|cset|walsh school of foreign service",
            "rand": r"\brand\b", "cais": r"center for (ai|artificial intelligence) safety", "horizon": r"horizon", "lawai": r"legal priorities|law (&|and) ai|lawai",
            "caip": r"center for ai policy", "epoch": r"\bepoch\b", "carnegie": r"carnegie", "tarbell": r"tarbell", "chinatalk": r"chinatalk"}
# FAI's ledger line to Lincoln Network: the fund's 2024 table names FAI's grantee "Lincoln Network, Inc." (the v1 reader's cut 2)
sff24_lines = SFF24.read_text(encoding="utf-8").splitlines()
LN_OK = any(l_.strip() == "Lincoln Network, Inc." for l_ in sff24_lines) and any("Foundation for American Innovation" in l_ for l_ in sff24_lines)
if not LN_OK:
    FAIL.append("the fund's 2024 table does not print FAI's grantee as Lincoln Network, Inc.")
LINES, LEFT_OFF, refind_cache, PAIR_USED = [], [], {}, []


def pair_row(rec, body):
    ps = pairs_by.get((rec, body), [])
    return ps[0] if len(ps) == 1 else ({} if not ps else ps)


def mk_line(records, body_key, sister=None, outside=False):
    """One drawn line = one funder record (the fund's 2024 and 2025 tables as one line, amounts printed apart) to one body."""
    tgt = sister or body_key
    rows = [m for m in MONEY_T if m["record"] in records and m["body"] == tgt and not m["same_money_as"].startswith("SAME MONEY")]
    notes = {}
    # RULING-S5 / reader F2: the Law & AI record posted twice is not added
    for rec in records:
        pr = pair_row(rec, tgt)
        if pr and isinstance(pr, dict) and pr.get(PV, "").startswith("FALSE") and "duplicate_suspected" in pr.get("corrected", ""):
            post = re.search(r"post (\d+)", pr["corrected"]).group(1)
            dup = [m for m in rows if m["locator"].startswith(f"grants-{post}-")]
            rows = [m for m in rows if m not in dup]
            notes["duplicate"] = dict(rows=[m["row_id"] for m in dup], amount=sum(int(float(m["amount"])) for m in dup), post=post)
    # reader M2: Good Ventures' founding payments for CSET (Walsh School), with Georgetown's release as the tie
    if tgt == "cset" and "GV_990PF" in records:
        pr = pair_row("GV_990PF", "cset")
        if pr and pr.get(PV, "").startswith("MISSING") and "105250000" in pr.get("corrected", ""):
            walsh = [m for m in MONEY_T if m["record"] == "GV_990PF" and m["body"] == "georgetown_other" and "WALSH SCHOOL" in m["purpose"]]
            rows += walsh
            notes["walsh"] = dict(rows=[m["row_id"] for m in walsh], amount=sum(int(float(m["amount"])) for m in walsh),
                                  purpose=norm(walsh[0]["purpose"]) if walsh else "",
                                  cset_named=sum(int(float(m["amount"])) for m in rows if m not in walsh))
    pat = NAMES_RE[tgt]
    left = [m for m in rows if not (re.search(pat, m["recipient_as_printed"], re.I) or re.search(pat, m["purpose"], re.I))]
    for m in left:
        EQ.append(f"{m['row_id']} {m['record']} {m['body']} {m['amount']} to {m['recipient_as_printed']!r} for {m['purpose']!r}: left off the line "
                  "(neither the payee nor the purpose names the body on this record)")
    LEFT_OFF.extend(left)
    rows = [m for m in rows if m not in left]
    if not rows:
        return None
    ok_rows, bad = [], []
    for m in rows:
        good = refind(m)
        refind_cache[m["row_id"]] = good
        (ok_rows if good else bad).append(m)
        REFIND.append(f"{m['row_id']} {m['record']} {m['body']} {m['amount']} {m['currency']} {m['date']}: "
                      f"{'RE-FOUND' if good else 'NOT RE-FOUND'} in {m['source_file'].split('/')[-1]}")
    if bad:
        FAIL.append(f"{records} -> {tgt}: {len(bad)} row(s) not re-found: {[m['row_id'] for m in bad]}")
    by_cur = collections.defaultdict(int)
    for m in rows:
        by_cur[m["currency"]] += int(round(float(m["amount"])))
    # each pair total must equal the checked table's (its corrected cell where the reader corrected it)
    for rec in records:
        prs = pairs_by.get((rec, tgt), [])
        for p in prs:
            if p["currency"] != "USD" and p["currency"] not in by_cur:
                continue
            mine = sum(int(round(float(m["amount"]))) for m in rows if m["record"] == rec and m["currency"] == p["currency"])
            off = sum(int(round(float(m["amount"]))) for m in left if m["record"] == rec and m["currency"] == p["currency"])
            want = int(p["total"])
            mt = re.search(r"total (\d+)", p.get("corrected", "")) if p.get(PV, "").startswith(("FALSE", "MISSING")) else None
            if mt and not p.get(PV, "").startswith("FALSE (restricted"):
                want = int(mt.group(1))
            if mine + off != want:
                FAIL.append(f"{rec} -> {tgt} {p['currency']}: rows {mine} (+{off} left off) != checked total {want} ({p.get(PV, '')[:30]})")
            PAIR_USED.append((rec, tgt, p["currency"], p.get(PV, ""), want, mine))
            if p.get(PV, "").startswith("MISSING (qualifier)"):
                mm = re.search(r"Matching: \{\$([\d,]+)\}", p.get("record_words", ""))
                notes.setdefault("matching", {})[rec[-4:]] = int(mm.group(1).replace(",", "")) if mm else None
            if p.get(PV, "").startswith("MISSING (mark)"):
                notes["same_money"] = p.get("corrected", "")
            if p.get(PV, "").startswith("FALSE (restricted"):
                notes["mixed"] = int(re.search(r"total_restricted (\d+)", p["corrected"]).group(1))
            if p.get(PV, "").startswith("WORDING") and "draw " in p.get("corrected", ""):
                notes["draw"] = int(re.search(r"draw (\d+)", p["corrected"]).group(1))
    veh = VEH_OF[records[0]]
    usd = by_cur.get("USD", 0)
    drawn = usd
    if "draw" in notes:           # reader M8: the IAPS pipe is the part marked for IAPS only
        drawn = sum(int(round(float(m["amount"]))) for m in rows if not m["restricted"] and m["currency"] == "USD")
        if drawn != notes["draw"]:
            FAIL.append(f"{veh} -> {tgt}: the part marked for the body {drawn} != the reader's {notes['draw']}")
    ln = dict(id=f"line.{veh}.{tgt}", veh=veh, family=FAMILY[records[0]], body=body_key, sister=sister, records=records, verb=VERB_OF[veh],
              n=len(rows), usd=usd, drawn=drawn, other_cur={k: v for k, v in by_cur.items() if k != "USD"},
              first=min(m["date"][:10] for m in rows), last=max(m["date"][-10:] if " to " in m["date"] else m["date"][:10] for m in rows),
              purposes=[norm(m["purpose"]) for m in rows], restricted=sorted({m["restricted"] for m in rows if m["restricted"]}),
              rows=[m["row_id"] for m in rows], outside=outside or FAMILY[records[0]] == "outside",
              payees=dict(collections.Counter(re.sub(r" \(receiving charity:.*\)$", "", m["recipient_as_printed"]) for m in rows)),
              by_purpose=dict(collections.Counter(norm(m["purpose"]) for m in rows)),
              restricted_usd=sum(int(round(float(m["amount"]))) for m in rows if m["restricted"]),
              via=dict(collections.Counter(re.sub(r" \(receiving charity:.*\)$", "", m["recipient_as_printed"]) for m in rows
                                           if not re.search(NAMES_RE[tgt].replace("|walsh school of foreign service", ""), m["recipient_as_printed"], re.I))),
              via_marked=all(re.search(pat, m["purpose"], re.I) for m in rows if not re.search(pat, m["recipient_as_printed"], re.I)),
              same_date_amount=sum(c_ - 1 for c_ in collections.Counter((m["date"], m["amount"]) for m in rows).values() if c_ > 1),
              rows_detail=[dict(row=m["row_id"], amount=int(round(float(m["amount"]))), currency=m["currency"], date=m["date"],
                                payee=m["recipient_as_printed"], purpose=norm(m["purpose"]), restricted=m["restricted"]) for m in rows],
              by_record={rec: sum(int(round(float(m["amount"]))) for m in rows if m["record"] == rec and m["currency"] == "USD") for rec in records},
              n_by_record={rec: len([m for m in rows if m["record"] == rec]) for rec in records},
              notes=notes, status="checked: " + LOADED["PAIRS"][1] if LOADED["PAIRS"][0] == "checked" else "builder's table; every row re-found")
    return ln


RECS = [["CG_LIST"], ["GV_990PF"], ["OPAF_990"], ["FTX_FF"], ["LEDGER"], ["SFF_2024", "SFF_2025"], ["SCHMIDT_990PF"]]
ALL_LINES = []           # every line, drawn or not (band D draws only its largest)
for b in ALL_BODIES:
    cand = []
    for recs in RECS:
        for dest in [b] + [s for s, v in SISTER_OF.items() if v[0] == b]:
            ln = mk_line(recs, b, sister=dest if dest != b else None)
            if ln:
                cand.append(ln)
    ALL_LINES.extend(cand)
    inside_c = [l_ for l_ in cand if not l_["outside"]]
    if BAND_OF[b] == "D":                            # "each with its largest record line"
        top = sorted(inside_c, key=lambda l_: -l_["usd"])[:1]
        for l_ in cand:
            l_["drawn_line"] = l_ in top
        LINES.extend(top)
    else:
        for l_ in cand:
            l_["drawn_line"] = True
        LINES.extend(cand)
# outside the rule, drawn gray: Founders Pledge only where the checked table leaves it outside, whole and unmixed (RULING-S4)
for b in BAND["A"] + BAND["B"]:
    for dest in [b] + [s for s, v in SISTER_OF.items() if v[0] == b]:
        prs = [p for p in pairs_by.get(("FP_990", dest), []) if int(p["n"] or 0) > 0 and int(p["total_restricted"] or 0) == 0
               and p["inside"] == "outside" and not p.get(PV, "").startswith("FALSE")]
        if prs:
            ln = mk_line(["FP_990"], b, sister=dest if dest != b else None, outside=True)
            if ln and not ln["restricted"]:
                ln["drawn_line"] = True
                LINES.append(ln)
                ALL_LINES.append(ln)
pf = next(p for p in PIPES if p["id"] == "pipe.fli.encode")
fli_line = dict(id="line.fli.encode", veh="fli", family="outside", body="encode", sister=None, records=["FLI grants page"], verb=pf["verb"],
                n=1, usd=pf["amounts"][0], drawn=pf["amounts"][0], other_cur={}, first=str(pf["years"]), last=str(pf["years"]), purposes=[],
                restricted=[], rows=["pipe.fli.encode"], outside=True, by_record={}, n_by_record={}, status="checked: " + REL["S"] + " pipe.fli.encode",
                payees={"Encode": 1}, by_purpose={}, restricted_usd=0, same_date_amount=0, rows_detail=[], via={}, via_marked=True, notes={},
                drawn_line=True)
LINES.append(fli_line)
ALL_LINES.append(fli_line)

# ---------------------------------------------------------------- equal to version 1's checked pipes where both draw the same line
V1EQ = {"line.cg.%s" % b: f"pipe.cg.{b}" for b in M_BODIES}
V1EQ.update({"line.cg.cais": "pipe.cg.cais", "line.gv.hudson": "pipe.gv.hudson", "line.ledger.caisaf": "pipe.ledger.caisaf",
             "line.ledger.govai": "pipe.ledger.govai", "line.ledger.fai": "pipe.ledger.fai", "line.schmidt.fdd": "pipe.schmidt.fdd"})
v1p = {p["id"]: p for p in PIPES}
for ln in ALL_LINES:
    if ln["id"] in V1EQ:
        p = v1p[V1EQ[ln["id"]]]
        v1amt = p["amounts"][0] + (int(S["ledger.fai_spec"]["value"]) if ln["id"] == "line.ledger.fai" else 0)
        same = v1amt == ln["usd"]
        EQ.append(f"{ln['id']} {ln['usd']} ({ln['n']} rows) | version 1 {p['id']} {v1amt}"
                  f"{' (its 2 FP-US lines + ledger.fai_spec, the v1 reader cut 2)' if ln['id'] == 'line.ledger.fai' else ''} | {'EQUAL' if same else 'DIFFERENT'}")
        if not same:
            FAIL.append(f"{ln['id']}: {ln['usd']} differs from version 1's checked {v1amt}")
for sid, lid, part in (("pipe.sff.encode.2024", "line.sff.encode", "SFF_2024"), ("pipe.sff.encode.2025", "line.sff.encode", "SFF_2025"),
                       ("pipe.sff.fai.2024", "line.sff.fai", "SFF_2024"), ("pipe.sff.fai.2025", "line.sff.fai", "SFF_2025"),
                       ("pipe.sff.govai.2025", "line.sff.govai", "SFF_2025"), ("pipe.opaf.ari", "line.opaf.ari", "OPAF_990"),
                       ("pipe.opaf.govai", "line.opaf.govai", "OPAF_990")):
    ln = next((l_ for l_ in ALL_LINES if l_["id"] == lid), None)
    sv = int(S[sid]["value"])
    mine = ln["by_record"].get(part) if ln else None
    EQ.append(f"{lid} {part} {mine} | the signers reader's {sid} {sv} | {'EQUAL' if mine == sv else 'DIFFERENT'}")
    if mine != sv:
        FAIL.append(f"{lid} {part}: {mine} differs from the signers reader's {sid} {sv}")
put("left_off.rows", "list", "; ".join(f"{m['row_id']} {m['record']} {m['amount']} {m['recipient_as_printed']}" for m in LEFT_OFF),
    "money rows of the research left off a line: neither payee nor purpose names the body", "MONEY", ",".join(m["row_id"] for m in LEFT_OFF), "")
# the pairs the reader ADDED (rows not in MONEY.tsv), for band D's notes; drawn as text only, never as a pipe
ADDED = {}
for r in PAIRS_T:
    if r.get(PV, "").startswith("MISSING (add)"):
        ADDED[(r["record"], r["body"])] = dict(record=r["record"], body=r["body"], n=int(r["n"]), total=int(r["total"]), first=r["first"],
                                               last=r["last"], verb=r["verb"], words=r.get("record_words", ""), source=r.get("source_file", ""),
                                               corrected=r.get("corrected", ""))
for k_, v_ in ADDED.items():
    put(f"added.{k_[0]}.{k_[1]}", "pair_added", v_["total"], f"a pair the upstream reader added ({v_['verb']}), drawn as text only", "PAIRS",
        f"{k_[0]} {k_[1]} (reader: MISSING (add))", v_["words"], v_["source"].split(";")[0].strip(), v_)

# ---------------------------------------------------------------- the bodies: names, bands
BROW = {r["body"]: r for r in BODIES_T}
NAME_OF = {}
for b in ALL_BODIES:
    if b not in BROW:
        FAIL.append(f"BODIES_checked: no row for {b}")
        continue
    if any(r["id"] == f"body.{b}" for r in OUT):
        NAME_OF[b] = next(r["value"] for r in OUT if r["id"] == f"body.{b}")
    elif b == "cais":
        NAME_OF[b] = next(r["value"] for r in OUT if r["id"] == "body.cais_sister")
    else:
        NAME_OF[b] = re.sub(r" \((formerly [^)]*|Georgetown University)\)$", "", BROW[b]["name"])
        put(f"body.{b}", "body", NAME_OF[b], f"band {BAND_OF[b]} body, as the checked BODIES table names it", "BODIES", b, BROW[b]["name"], "",
            {"band": BAND_OF[b], "searched": False})
for b in ("cset", "lawai"):
    put(f"body.{b}.note", "fact", re.search(r"\((formerly [^)]*|Georgetown University)\)$", BROW[b]["name"]).group(1),
        "the parenthesis the checked BODIES table prints", "BODIES", b, BROW[b]["name"])
D_WORD = {}
for b in BAND["D"]:
    v_, c_ = BROW[b].get(LOADED["BODIES"][2], ""), BROW[b].get("corrected", "")
    if b in ("horizon", "epoch"):
        D_WORD[b] = "says so in its own words"
    elif b == "carnegie":
        D_WORD[b] = "one piece read; not searched for acts"
    else:
        D_WORD[b] = "not searched for acts"
    put(f"dword.{b}", "wording", D_WORD[b], "band D wording (the reader's M12)", "BODIES", b, f"{BROW[b]['has_act']} | {v_} | {c_}"[:300])

# ---------------------------------------------------------------- CSET: Georgetown's own release ties the Walsh School payments to CSET
cr = page_text(CSET_REL)
CR_Q = re.search(r"A \$55 million grant is creating the largest center in the United States focused on Artificial Intelligence \(AI\) and policy at Georgetown", cr)
CR_H = re.search(r"to be housed at Georgetown's Walsh School of Foreign Service \(SFS\)", cr)
CR_D = re.search(r"Date Published: (February 28, 2019)", cr)
CR_F = re.search(r"Funded by the Open Philanthropy Project", cr)
if not (CR_Q and CR_H and CR_D and CR_F):
    FAIL.append("Georgetown's CSET release: its words or date are not found")
put("cset.release", "quote", CR_Q.group(0) if CR_Q else "", "Georgetown's own release on CSET", str(CSET_REL), "page text",
    " | ".join(x.group(0) for x in (CR_Q, CR_H, CR_D, CR_F) if x), str(CSET_REL), {"date": CR_D.group(1) if CR_D else "",
                                                                                     "housed": CR_H.group(0) if CR_H else ""})

# ---------------------------------------------------------------- band C: CSET's one act; RAND's commentary both ways (RULING-S3)
cs = page_text(CSET_ACT)
CS_Q = re.search(r"relaxing export controls on advanced, U\.S\.-origin AI chips will make it easier for the PLA to develop and deploy "
                 r"AI-enabled C5ISRT technologies and capabilities", cs)
CS_T = re.search(r"China's Military AI Wish List", cs)
CS_D = re.search(r"\b(February 2026)\b", cs)
CS_URL = re.search(r"URL: (\S+)", CSET_ACT.read_text(encoding="utf-8"))
if not (CS_Q and CS_T and CS_D):
    FAIL.append("CSET's brief: quotation, title or date not found")
put("act.cset", "act", CS_Q.group(0) if CS_Q else "", "CSET's one act on the records read (its site not searched)", str(CSET_ACT), "page text",
    CS_Q.group(0) if CS_Q else "", str(CSET_ACT), {"title": CS_T.group(0) if CS_T else "", "date": CS_D.group(1) if CS_D else "",
                                                     "address": CS_URL.group(1) if CS_URL else ""})
RAND_Q = {"vital": ("restricting exports of chips optimized for deployment workloads, like the Nvidia H20, is vital", "for tighter controls"),
          "rent": ("Rather than selling AI chips, the United States should instead rent them to China", "rent rather than sell"),
          "reversal": ("The reversal of the H20 chip ban by the Trump administration was a step in the right direction", "for the H20 reversal")}
RAND_ORDER = []
for k_, (q_, way) in RAND_Q.items():
    t_ = RAND_P[k_].read_text(encoding="utf-8")
    pub = re.search(r"PUBLISHED: (\d{4}-\d{2}-\d{2})", t_)
    au = re.search(r"AUTHOR: (.*)", t_)
    ok = q_ in norm(t_) and pub
    if not ok:
        FAIL.append(f"RAND piece {k_}: quotation or date not found")
    extra = {"date": pub.group(1) if pub else "", "way": way, "address": re.search(r"URL: (\S+)", t_).group(1)}
    if k_ == "rent":
        extra["date"] = "2025-08-15" if re.search(r"Aug\. 15, 2025", M["fact.rand_rent"]["what"]) else ""
        byl = re.search(r"By Janet Egan and Lennart Heim", t_)
        f1 = re.search(r"senior fellow in the Technology and National Security program at the Center for a New American Security", t_)
        f2 = re.search(r"researcher and the Compute lead at the Technology and Security Policy Center at RAND", t_)
        if not (byl and f1 and f2):
            FAIL.append("RAND rent piece: byline or roles not found")
        extra["by"] = "a CNAS fellow and a RAND researcher"
    else:
        extra["by"] = "RAND authors" if k_ == "vital" else ""
    put(f"act.rand.{k_}", "rand_piece", q_, f"rand.org commentary ({way})", str(RAND_P[k_]), "page text", q_, str(RAND_P[k_]), extra)
    RAND_ORDER.append((extra["date"], k_))
RAND_ORDER = [k_ for _, k_ in sorted(RAND_ORDER)]
rr = BROW["rand"].get("corrected", "")
for frag in ("Feb. 5, 2025", "Aug. 15, 2025", "Aug. 7, 2025", "a CNAS fellow and a RAND researcher", "Wire China", "Foreign Policy"):
    if frag not in rr:
        FAIL.append(f"RAND: the checked BODIES row lacks {frag!r}")
put("rand.first_run", "fact", "the H20 restriction piece first in The Wire China; the reversal piece first in Foreign Policy", "the checked BODIES row",
    "BODIES", "rand corrected", rr[:300])

# ---------------------------------------------------------------- band D: the bodies' own words
hz = page_text(HZ_PAGE)
HZ_Q = re.search(r"Horizon does not take policy positions or engage in lobbying\.", hz)
ep = page_text(EPOCH_PAGE)
EP_Q = re.search(r"Epoch does not advocate for any particular stance on AI policy, and we do not engage in lobbying\.", ep)
if not (HZ_Q and EP_Q):
    FAIL.append("Horizon's or Epoch's own words not found on their saved pages")
put("words.horizon", "quote", HZ_Q.group(0) if HZ_Q else "", "Horizon's own page (host office page)", str(HZ_PAGE), "page text",
    HZ_Q.group(0) if HZ_Q else "", str(HZ_PAGE))
put("words.epoch", "quote", EP_Q.group(0) if EP_Q else "", "Epoch's own transparency page", str(EPOCH_PAGE), "page text",
    EP_Q.group(0) if EP_Q else "", str(EPOCH_PAGE))
# the ledger's line of Dec. 13, 2024 to the Center for AI Safety (the v1 reader's MISSING): its purpose, word for word
cais_ledger = next((l_ for l_ in ALL_LINES if l_["id"] == "line.ledger.cais"), None)
bis = [d for d in (cais_ledger or {}).get("rows_detail", []) if d["purpose"].startswith("To support research and analysis of relevance to the Bureau")]
if len(bis) != 1:
    FAIL.append("the ledger's Bureau of Industry and Security line to the Center for AI Safety is not found once")
put("cais.bis", "ledger_line", bis[0]["amount"] if bis else 0, "Tallinn's ledger line to the Center for AI Safety, its purpose", str(LEDGER),
    bis[0]["row"] if bis else "", bis[0]["purpose"] if bis else "", str(LEDGER), {"date": bis[0]["date"] if bis else ""})
# Hudson: the commission's later payee on the same return (reader's note)
hn = next(r for r in PAIRS_T if r["record"] == "GV_990PF" and r["body"] == "hudson").get("corrected", "")
gvx = xml_blocks(str(GV_FY24))
NVF = [b_ for b_ in gvx if b_[1] == "BIPARTISAN COMMISSION ON BIODEFENSE" and b_[2].startswith("NEW VENTURE FUND")]
if not (NVF and NVF[0][0] == 2000000 and "NEW VENTURE FUND 2,000,000" in hn):
    FAIL.append("Good Ventures' payment to New Venture Fund for the commission is not on its return as the reader notes")
put("hudson.nvf2025", "fact", NVF[0][0] if NVF else 0, "Good Ventures paid New Venture Fund for the same commission, year to June 2025",
    str(GV_FY24), "GrantOrContributionPdDurYrGrp NEW VENTURE FUND", hn[:200], str(GV_FY24))

# ---------------------------------------------------------------- band E: the journalism route (RULING-S2)
tl = page_text(TB_LAUNCH)
TB_PUB = re.search(r"PUBLISHED: (\d{4}-\d{2}-\d{2})", TB_LAUNCH.read_text(encoding="utf-8"))
TB_NPR = re.search(r"Tarbell has awarded the team a grant of \$250,000", tl)
TB_MG = re.search(r"Tarbell is proud to support their coming launch with a grant of \$480,000", tl)
TB_FIRST = re.search(r"NPR and Machine Gods named as first recipients", tl)
jn = {r["to"]: r for r in JOURN_T}
npr_row = jn.get("NPR's Power and Influence team")
mg_row = next((v for k, v in jn.items() if k.startswith("Machine Gods")), None)
if not (TB_PUB and TB_NPR and TB_MG and npr_row and mg_row and int(npr_row["amount"]) == 250000 and int(mg_row["amount"]) == 480000
        and "2026-10-05" in npr_row.get("corrected", "") + npr_row["date"]):
    FAIL.append("Tarbell's two grants: words, date or amounts not re-found on its launch post or in the checked table")
put("tb.out.npr", "pipe_out", 250000, "Tarbell's own launch post: its grant to NPR's Power and Influence team", str(TB_LAUNCH), "page text",
    TB_NPR.group(0) if TB_NPR else "", str(TB_LAUNCH), {"to": "NPR's Power and Influence team", "date": TB_PUB.group(1) if TB_PUB else "",
                                                         "verb": "announced", "reader": npr_row.get(LOADED["JOURNALISM"][2], "") if npr_row else ""})
put("tb.out.mg", "pipe_out", 480000, "Tarbell's own launch post: its grant to Machine Gods", str(TB_LAUNCH), "page text",
    TB_MG.group(0) if TB_MG else "", str(TB_LAUNCH), {"to": "Machine Gods", "date": TB_PUB.group(1) if TB_PUB else "", "verb": "announced",
                                                       "with": "launching in partnership with NPR" if "launching in partnership with NPR" in tl else ""})
tfg = next((r for r in PAIRS_T if r["body"].startswith("tarbell (Training for Good)")), None)
if tfg:
    gi = re.search(r"(grants-\d+-0)", tfg.get("record_words", ""))
    g = CG_ROWS.get(gi.group(1)) if gi else None
    if not (g and int(g["amount_usd"]) == int(tfg["total"]) and g["grantee"] == "Training for Good"):
        FAIL.append("the list's Training for Good award is not re-found in the list")
    put("tb.tfg", "pair_added", int(tfg["total"]), "the list's award to Training for Good (mixed; suspected the same money as Good Ventures')",
        str(CG_INDEX), gi.group(1) if gi else "", f"{g['grantee']} | {g['title']} | {g['amount_usd']} | {g['award_date_utc']}" if g else "",
        str(CG_INDEX), {"title": g["title"] if g else "", "date": g["award_date_utc"] if g else ""})
fp_rows = read_tsv(FELLOW)


def nt(s):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", s.replace("’", "'").lower())).replace(" - aol", "").strip()


hu = [r for r in fp_rows if r["final_huang_story"] == "1"]
fel = [r for r in hu if r["group"] in ("current fellow", "recent past fellow")]
fel_nocopy = [r for r in fel if not r["copy_or_translation"]]
saved = [r for r in fel_nocopy if "saved" in r["basis"] and "not held" not in r["basis"] and not r["basis"].startswith("headline")]
d_saved = {(r["outlet"], nt(r["title"])) for r in saved}
# the reader's two suspected-same Guardian rows (502, 504) count once: they share outlet and headline after nt(); a co-byline is one piece
d_all = {(r["outlet"], nt(r["title"])) for r in fel_nocopy}
head_only = d_all - d_saved
by_out_saved = collections.Counter(o for o, _ in d_saved)
PIECES = dict(n_saved=len(d_saved), outlets_saved=len(by_out_saved), by_outlet_saved=sorted(by_out_saved.items(), key=lambda t: (-t[1], t[0])),
              n_head_only=len(head_only), n_all=len(d_all), outlets_all=len({o for o, _ in d_all}), rows=len(fel),
              by_group=dict(collections.Counter(r["group"] for r in fel)), people=len({r["person"] for r in fel}),
              first=min(r["date"] for r in fel), last=max(r["date"] for r in fel), publication=[(r["outlet"], r["title"], r["date"]) for r in hu
                                                                                             if r["group"] == "publication"])
cc_up = UP_COUNTS.read_text(encoding="utf-8")
mj = re.search(r"distinct \(outlet, headline\): (\d+) at (\d+) outlets", cc_up)
mrows = re.search(r"by current or recent past fellows: (\d+) rows \(current (\d+), recent past (\d+)\) at (\d+) outlets by (\d+) people", cc_up)
if not (mj and mrows and int(mj.group(1)) == PIECES["n_all"] and int(mj.group(2)) == PIECES["outlets_all"] and int(mrows.group(1)) == len(fel)
        and int(mrows.group(5)) == PIECES["people"]):
    FAIL.append(f"journalism: my distinct pieces {PIECES['n_all']} at {PIECES['outlets_all']} / rows {len(fel)} differ from the reader's counts_checked.txt")
EQ.append(f"journalism: distinct pieces by current or recent past fellows {PIECES['n_all']} at {PIECES['outlets_all']} outlets (reader: "
          f"{mj.group(1) if mj else '?'} at {mj.group(2) if mj else '?'}); of them read at a saved page {PIECES['n_saved']} at {PIECES['outlets_saved']} "
          f"outlets; headline only {PIECES['n_head_only']}")
put("pieces.n", "count", PIECES["n_saved"], "distinct pieces on the Huang story by current or recent past Tarbell fellows whose row names a saved page",
    str(FELLOW), "final_huang_story = 1; group current or recent past fellow; no copy or translation; basis a saved page; distinct (outlet, headline)",
    "; ".join(f"{o} {n}" for o, n in PIECES["by_outlet_saved"]), str(FELLOW), {k: v for k, v in PIECES.items() if k != "by_outlet_saved"})
put("pieces.outlets", "count", PIECES["outlets_saved"], "outlets of those pieces", str(FELLOW), "distinct outlet", ", ".join(o for o, _ in PIECES["by_outlet_saved"]))
put("pieces.head_only", "count", PIECES["n_head_only"], "more distinct pieces that rest on a headline only (not added)", str(FELLOW), "basis not a saved page", "")

# ---------------------------------------------------------------- the second act page that names the funder (the v1 reader's cut 1)
c1057 = next(r for r in C if r["row_id"] == "c1057")
pg = EP(census_src(c1057["saved_text"]))
ptxt = re.sub(r"\s+", " ", pg.read_text(encoding="utf-8"))
mack = re.search(r"(This paper was made possible with the generous support of [A-Z][A-Za-z ]+?)\.", ptxt)
RAW1057 = EP("SRC:ea-ln-r7w29-45__body.html")
if not mack:
    FAIL.append("c1057: the funder sentence is not on its page")
else:
    ack2 = mack.group(1)
    raw = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", RAW1057.read_text(encoding="utf-8", errors="replace")))
    n_raw, n_ctl = raw.count(ack2), raw.count(ack2.replace("Coefficient", "Coefficiant"))
    EQ.append(f"c1057 funder sentence: in the raw page {n_raw}; one-letter control {n_ctl}")
    if n_raw < 1 or n_ctl:
        FAIL.append("c1057: the funder sentence is not re-found in the raw page, or the control was found")
    put("fact.cnas_ack2", "fact", ack2, "a second act page that names the funder (CNAS, census row c1057)", "C", "c1057", mack.group(0), str(pg),
        {"date": c1057["reader_date_iso"]})

# ---------------------------------------------------------------- the lines into record.tsv
for ln in ALL_LINES:
    put(ln["id"], ("line_out" if ln["outside"] else "line") if ln.get("drawn_line") else "line_not_drawn", ln["drawn"],
        f"{ln['verb']}: {ln['veh']} -> {ln['sister'] or ln['body']}", "MONEY", ",".join(ln["rows"]), "; ".join(sorted(set(ln["purposes"])))[:400], "",
        {k: v for k, v in ln.items() if k not in ("rows", "purposes", "rows_detail")} | {"purposes_distinct": sorted(set(ln["purposes"]))})

# ---------------------------------------------------------------- counts of the WHOLE (by script), checked against the reader's
INSIDE_VEH = {"cg", "gv", "opaf", "ledger", "sff", "schmidt"}
inside_lines = [l_ for l_ in LINES if l_["veh"] in INSIDE_VEH]
bodies_money = sorted({l_["body"] for l_ in inside_lines}, key=ALL_BODIES.index)
bodies_money_nocomm = [b for b in bodies_money if b != "hudson"]
vehicles_used = sorted({l_["veh"] for l_ in inside_lines})
INV_DRAWN = {"moskovitz": "Dustin Moskovitz", "tallinn": "Jaan Tallinn", "schmidt": "Eric Schmidt"}
for k, nm in INV_DRAWN.items():
    if nm not in named_a + named_b:
        FAIL.append(f"{nm} is not named on either page")
named_only = [n for n in dict.fromkeys(named_a + named_b) if n not in INV_DRAWN.values()]
GROUPS_ = set(BODY_KEY.values())


def signers_tied(lines_, with_comm):
    g = {l_["body"] for l_ in lines_ if l_["veh"] in INSIDE_VEH and l_["body"] in GROUPS_ and (with_comm or l_["body"] != "hudson")}
    money = [n for n in SIGNERS if SG[n] in g]
    role = sorted(PFA["roles"], key=int) if PFA else []
    return sorted(set(money) | set(role), key=int), money


core2, money2 = signers_tied(LINES, False)
with2, _ = signers_tied(LINES, True)
nos_core2, _ = signers_tied([l_ for l_ in LINES if l_["veh"] != "schmidt"], False)
nos_with2, _ = signers_tied([l_ for l_ in LINES if l_["veh"] != "schmidt"], True)
not_tied2 = [n for n in SIGNERS if n not in with2]
RULING = dict(money=9, core=10, with_hudson=11, not_tied=4, nos_core=9, nos_with=10)
MINE = dict(money=len(money2), core=len(core2), with_hudson=len(with2), not_tied=len(not_tied2), nos_core=len(nos_core2), nos_with=len(nos_with2))
EQ.append(f"signers under the three rulings, from the version 2 lines: {MINE} | the rulings {RULING} | {'EQUAL' if MINE == RULING else 'DIFFERENT'}")
if MINE != RULING or (CNT["core"], CNT["with_commission"], CNT["not_tied"], CNT["nos_core"], CNT["nos_with"]) != (10, 11, 4, 9, 10):
    sys.exit(f"STOP: the script does not reproduce the three rulings' signer counts: mine {MINE}, rulings {RULING} (stop and say so)")
# bodies with a dated act (band A census; band B signatures; CSET's one record; RAND both ways) and inside money
act_bodies = set(BAND["A"]) | set(BAND["B"]) | {"cset", "rand"}
ba = sorted(act_bodies & set(bodies_money_nocomm))
ba_h = sorted(act_bodies & set(bodies_money))
ba_nr, ba_h_nr = [b for b in ba if b != "rand"], [b for b in ba_h if b != "rand"]
mr = re.search(r"rule \(all inside funders\), Hudson left out: bodies with an act and inside money (\d+)", cc_up)
mh = re.search(r"rule \(all inside funders\), Hudson counted: bodies with an act and inside money (\d+)", cc_up)
mrr = re.search(r"rule, RAND left out, Hudson left out: bodies with an act and inside money (\d+)", cc_up)
mrh = re.search(r"rule, RAND left out, Hudson counted: bodies with an act and inside money (\d+)", cc_up)
mine_b = (len(ba), len(ba_h), len(ba_nr), len(ba_h_nr))
theirs = tuple(int(x.group(1)) for x in (mr, mh, mrr, mrh) if x)
EQ.append(f"bodies with an act and inside money: mine {mine_b} | the reader's counts_checked.txt {theirs} | {'EQUAL' if mine_b == theirs else 'DIFFERENT'}")
if mine_b != theirs:
    FAIL.append("bodies with an act and inside money differ from the reader's counts")
WHOLE = dict(named_a=named_a, named_b=named_b, named_only=named_only, inv_drawn=list(INV_DRAWN.values()), n_inv_drawn=len(INV_DRAWN),
             vehicles_used=vehicles_used, n_vehicles=len(vehicles_used), bodies_money=bodies_money, n_bodies_money=len(bodies_money),
             n_bodies_money_nocomm=len(bodies_money_nocomm), bands=BAND, n_bodies_drawn=len(ALL_BODIES),
             n_lines_inside=len(inside_lines), n_lines_outside=len(LINES) - len(inside_lines), signers=MINE,
             signers_core=core2, signers_with=with2, signers_not_tied=not_tied2,
             bodies_no_money=[b for b in ALL_BODIES if b not in bodies_money], fontaine_on=FONTAINE_ON, census=CENSUS_NOTE,
             act_money=dict(no_hudson=len(ba), with_hudson=len(ba_h), no_rand=len(ba_nr), no_rand_with_hudson=len(ba_h_nr)),
             loaded={k: v[:2] for k, v in LOADED.items()}, rand_order=RAND_ORDER, d_word=D_WORD)
for k in ("n_inv_drawn", "n_vehicles", "n_bodies_money", "n_bodies_money_nocomm", "n_bodies_drawn", "n_lines_inside", "n_lines_outside"):
    put(f"count.whole.{k}", "count", WHOLE[k], f"the whole: {k}", "computed", "make_record.py PART 2", "")
for k, v in WHOLE["act_money"].items():
    put(f"count.actmoney.{k}", "count", v, f"bodies with an act and inside money: {k}", "computed", "make_record.py PART 2; reader counts_checked.txt", "")

# ------------------------------------------------------------------ write
cols = ["id", "kind", "value", "what", "source_file", "source_row", "source_words", "primary", "extra"]
with (OUTDIR / "record.tsv").open("w", encoding="utf-8", newline="") as fh:
    fh.write("\t".join(cols) + "\n")
    for r in OUT:
        fh.write("\t".join(str(r[c_]).replace("\t", " ").replace("\n", " ") for c_ in cols) + "\n")
(OUTDIR / "counts.json").write_text(json.dumps(dict(counts=CNT, tiles=TILE, other=OTHER, order=ORDER, searched=sorted(SEARCHED),
                                                  signer_group=SG, acts=dict(total=tot, since=tot_since, reposts=reposts, weaker=weaker,
                                                                              gain=gain, first=first, last=last),
                                                  pfa=PFA, schmidt_cais=SCHMIDT_CAIS, whole=WHOLE, lines=LINES, all_lines=ALL_LINES, bands=BAND,
                                                  names=NAME_OF, pieces=PIECES, sister=SISTER_OF, added={f"{k[0]}|{k[1]}": v for k, v in ADDED.items()},
                                                  pairs_used=PAIR_USED), indent=1, default=str) + "\n", encoding="utf-8")
(OUTDIR / "amounts_equal.txt").write_text("\n".join(EQ) + "\n", encoding="utf-8")
(OUTDIR / "refind_out.txt").write_text("\n".join(REFIND) + "\n", encoding="utf-8")
for e in EQ:
    print(e)
print("loaded: " + "; ".join(f"{k} {v[0]}" for k, v in LOADED.items()) + f"; census: {CENSUS_NOTE}")
print(f"re-find: {sum(1 for x in REFIND if ('RE-FOUND' in x and 'NOT' not in x) or (': FOUND' in x))} of {len(REFIND)} found")
print(f"the whole: investors drawn {WHOLE['n_inv_drawn']} (named only: {', '.join(named_only)}); inside vehicles with money drawn "
      f"{WHOLE['n_vehicles']} {vehicles_used}; bodies drawn {WHOLE['n_bodies_drawn']}, with inside money {WHOLE['n_bodies_money']} "
      f"({WHOLE['n_bodies_money_nocomm']} without Hudson's commission money); lines drawn: inside {WHOLE['n_lines_inside']}, outside "
      f"{WHOLE['n_lines_outside']}; no inside money: {WHOLE['bodies_no_money']}")
print(f"bodies with an act and inside money: {WHOLE['act_money']}")
print(f"signers: {MINE}; Fontaine role line drawn: {FONTAINE_ON}")
print(f"acts: at least {tot}, {tot_since} dated {SINCE} or later; pieces read at a saved page {PIECES['n_saved']} at {PIECES['outlets_saved']} "
      f"outlets, {PIECES['n_head_only']} more on a headline only; all distinct {PIECES['n_all']} at {PIECES['outlets_all']}")
print(f"record.tsv: {len(OUT)} rows; failures {len(FAIL)}")
for f in FAIL:
    print("FAIL:", f)
sys.exit(1 if FAIL else 0)
