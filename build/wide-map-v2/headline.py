#!/usr/bin/env python3
"""Decides the title and the count strip LAST, by script, from what the figure draws (counts.json, record.tsv), and writes
headline.json for build.py. Every number below is read from counts.json; the words are composed here.
Run (from the entry's root): python3 -I -B build/headline.py --rec <folder with record.tsv and counts.json> --out <folder>"""
import datetime as dt
import json
import sys
from pathlib import Path

import argparse  # noqa: E402
_ap = argparse.ArgumentParser()
_ap.add_argument("--rec", required=True)
_ap.add_argument("--out", required=True)
_a = _ap.parse_args()
HERE, OUTDIR = Path(_a.rec), Path(_a.out)
OUTDIR.mkdir(parents=True, exist_ok=True)
C = json.loads((HERE / "counts.json").read_text(encoding="utf-8"))
L = (HERE / "record.tsv").read_text(encoding="utf-8").splitlines()
COLS = L[0].split("\t")
R = {r["id"]: r for r in (dict(zip(COLS, x.split("\t"))) for x in L[1:] if x)}
W, A, P, CNT, PFA = C["whole"], C["acts"], C["pieces"], C["counts"], C["pfa"]
AP = {1: "Jan.", 2: "Feb.", 3: "March", 4: "April", 5: "May", 6: "June", 7: "July", 8: "Aug.", 9: "Sept.", 10: "Oct.", 11: "Nov.", 12: "Dec."}


def apd(iso):
    d = dt.date.fromisoformat(iso)
    return f"{AP[d.month]} {d.day}, {d.year}"


NUMW = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
S = W["signers"]
n_search = len(C["searched"])
title = (f"Money on record from foundations and funds tied to {NUMW[W['n_inv_drawn']]} of Anthropic's Series A investors reaches "
         f"{W['n_bodies_money_nocomm']} bodies. The {n_search} searched put out at least {A['total']} dated acts against China getting Nvidia's "
         f"chips, and {S['core']} of the {CNT['total']} signers of the letter asking the Justice Department to investigate Nvidia sign for one of "
         f"those groups or co-founded the group Anthropic announced ${PFA['amount'] // 1_000_000} million for")
strip = [
    [str(W["n_inv_drawn"]), "", f"of the investors named on Anthropic's own Series A and B pages have foundations or funds with money on record here: "
                                f"{', '.join(n.split()[-1] for n in W['inv_drawn'])}"],
    [str(W["n_vehicles"]), "", "foundations, funds and lists tied to them by their own records; three more outside the rule, gray"],
    [str(W["n_bodies_money_nocomm"]), "", f"bodies with that money on record, {W['n_bodies_money']} counting Hudson's commission money; "
                                          f"{len(W['bodies_no_money'])} signers' groups have none on the records searched"],
    [f"{S['core']} of {CNT['total']}", "", f"signers sign for a group with that money ({S['money']}) or co-founded Public First Action (1); "
                                           f"{S['with_hudson']} counting Hudson; {S['not_tied']} have no such tie on the records searched"],
    [str(A["total"]), "at least", f"dated acts against China getting Nvidia's chips by the {n_search} bodies searched, {apd(A['first'])} to "
                                  f"{apd(A['last'])}; {A['since']} since Oct. 29, 2026"],
    [str(P["n_saved"]), "at least", f"pieces on the Huang story by current or recent past Tarbell fellows, read at a saved page, at "
                                    f"{P['outlets_saved']} outlets; {P['n_head_only']} more on a headline only"],
]
nos = (f"Without Eric Schmidt's fund: {S['nos_core']} signers tied, and {S['nos_with']} counting Hudson. RAND, whose commentary on rand.org "
       f"runs both ways, is among the {W['n_bodies_money_nocomm']} bodies.")
strip[5][2] += " (on the second image)"
n_de = len([b for b in C["bands"]["D"] + C["bands"]["E"] if b in W["bodies_money"]])
strip[2][2] = strip[2][2].replace("bodies with that money on record,", f"bodies with that money on record ({n_de} of them on the second image),")
assert f"({n_de} of them" in strip[2][2]
nD = len([b for b in C["bands"]["D"] if b in W["bodies_money"]])
nE = len([b for b in C["bands"]["E"] if b in W["bodies_money"]])
spoke = len([b for b in C["bands"]["D"] if W["d_word"][b].startswith("says so")])
title_de = (f"The same funders' money on record also reaches {nD} bodies with no act on the records read, and {NUMW[nE]} journalism bodies, "
            f"Tarbell and ChinaTalk. Tarbell itself announced grants to NPR's Power and Influence team and to Machine Gods, and current or recent "
            f"past Tarbell fellows wrote at least {P['n_saved']} pieces on the Huang story at {P['outlets_saved']} outlets")
strip_de = [
    [str(nD), "", f"bodies with that money on record and no act on the records read; none searched for acts, {spoke} say so in their own words"],
    [str(nE), "", "journalism bodies with that money: the Tarbell Center for AI Journalism and ChinaTalk"],
    [str(P["n_saved"]), "at least", f"pieces on the Huang story by current or recent past Tarbell fellows, read at a saved page, at "
                                    f"{P['outlets_saved']} outlets; {P['n_head_only']} more on a headline only"],
]
split_note = ("Bands D (bodies with money on record and no act on the records read) and E (the journalism route) are on the second image.")
(OUTDIR / "headline.json").write_text(json.dumps(dict(title=title, strip=strip, nos=nos, title_de=title_de, strip_de=strip_de, split_note=split_note),
                                               indent=1) + "\n", encoding="utf-8")
print(title_de)
for s in strip_de:
    print(" | ".join(s))
print(title)
for s in strip:
    print(" | ".join(s))
print(nos)
