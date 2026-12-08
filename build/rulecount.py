"""The rule and the counts, from record.tsv and the reader's corrected roster (imported by the builds, check.py and make_docs.py).

A signer is tied when the group the letter prints beside the signer's name has money on record (a pipe row of record.tsv)
from a funder inside the rule (NETWORK_RULE.md). Three counts, plus the count without the Schmidt Fund
(a narrower reading of the rule would hold only Moskovitz's and Tallinn's funders):
  list_only    Coefficient Giving's list only
  rule_wo      every funder inside the rule, without money marked for a commission the group housed as fiscal sponsor (Hudson)
  rule_w       the same with it
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROSTER_PATH = HERE.parent / "record" / "inputs" / "signers_roster.tsv"

# which investor each funder is tied to (NETWORK_RULE.md, each by its own record); fli is outside the rule
VEHICLE_INVESTOR = {"cg": "moskovitz", "gv": "moskovitz", "ledger": "tallinn", "sff": "tallinn", "schmidt": "schmidt"}
OUTSIDE = {"fli"}
# group keys by the body the letter prints (the eleven groups); a former-title signer has none
BODY_KEY = {"GovAI": "govai", "Institute for Progress": "ifp", "Foundation for American Innovation": "fai",
            "Americans for Responsible Innovation": "ari", "Council on Foreign Relations": "cfr", "Hudson Institute": "hudson",
            "Center for AI Safety Action Fund": "caisaf", "Encode": "encode", "Foundation for Defense of Democracies": "fdd",
            "Demand Progress": "dp", "Tech Integrity Project": "tip"}


def read_record(path=None):
    path = Path(path or HERE.parent / "record" / "record_signers_map.tsv")
    lines = path.read_text(encoding="utf-8").splitlines()
    cols = lines[0].split("\t")
    rows = [dict(zip(cols, l.split("\t"))) for l in lines[1:] if l]
    return rows, {r["id"]: r for r in rows}


def read_roster(path=None):
    with Path(path or ROSTER_PATH).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def pipes(rows):
    out = []
    for r in rows:
        if r["kind"] == "pipe":
            x = json.loads(r["extra"])
            x.update(id=r["id"], amount=int(r["value"]))
            out.append(x)
    return out


def signer_groups(rows):
    """n -> group key (None for a former title), from the record's signer rows."""
    out = {}
    for r in rows:
        if r["kind"] == "signer_body":
            n = r["id"].split(".")[1]
            out[n] = BODY_KEY.get(r["value"])
    return out


def counts(rows, without=()):
    P = [p for p in pipes(rows) if p["vehicle"] not in without]
    sg = signer_groups(rows)

    def tied(test):
        groups = {p["group"] for p in P if test(p) and p["group"] in BODY_KEY.values()}   # the sister charity is no signer's group
        return sorted((n for n, g in sg.items() if g in groups), key=int), sorted(groups)

    lst, lst_g = tied(lambda p: p["vehicle"] == "cg" and p["group"] in BODY_KEY.values())
    wo, wo_g = tied(lambda p: p["vehicle"] in VEHICLE_INVESTOR and not p.get("commission") and not p.get("outside"))
    w, w_g = tied(lambda p: p["vehicle"] in VEHICLE_INVESTOR and not p.get("outside"))
    former = sorted((n for n, g in sg.items() if g is None), key=int)
    none_groups = sorted(set(BODY_KEY.values()) - set(w_g))
    none_signers = sorted((n for n, g in sg.items() if g in none_groups), key=int)
    investors = sorted({VEHICLE_INVESTOR[p["vehicle"]] for p in P if p["vehicle"] in VEHICLE_INVESTOR and p["group"] in w_g})
    return dict(list_only=len(lst), list_groups=len(lst_g), rule_wo=len(wo), rule_wo_groups=len(wo_g), rule_w=len(w),
                rule_w_groups=len(w_g), former=len(former), none_groups=len(none_groups), none_signers=len(none_signers),
                total=len(sg), investors=len(investors), signers_list=lst, signers_wo=wo, signers_w=w, former_n=former,
                none_n=none_signers, none_group_keys=none_groups, investor_keys=investors)


if __name__ == "__main__":
    rows, _ = read_record()
    for label, wo in (("by the rule", ()), ("without the Schmidt Fund", ("schmidt",)), ("without the Future of Life Institute's line", ("fli",))):
        c = counts(rows, wo)
        print(f"{label}: (i) list only {c['list_only']} at {c['list_groups']} groups; (ii) rule without Hudson {c['rule_wo']} at "
              f"{c['rule_wo_groups']} groups; (iii) rule with Hudson {c['rule_w']} at {c['rule_w_groups']} groups; no such money "
              f"{c['none_signers']} at {c['none_groups']} groups; former title {c['former']}; of {c['total']}; investors {c['investors']}")
