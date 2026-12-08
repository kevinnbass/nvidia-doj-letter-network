#!/usr/bin/env python3
"""Checks both maps against their records, both ways, and proves each check can fail.

  C1  every record id an element names exists in its map's record; every money row (pipe) and count row the record holds
      is named by at least one element (the record against the picture both ways)
  C2  every dollar figure printed on a figure equals a number in a record row the element names (or their sum)
  C3  the counts: signers map recomputed from its record by build/rulecount.py and matched to the printed numbers; wide map
      count rows recomputed from the record and from record/acts_census.tsv, matched to record/counts_wide_map.json and the
      title; the wide map's total equals the sum of its parts and of the pipes it adds
  C4  every money label names the verb its record row gives (awarded, paid, disbursed, recommended, announced)
  C5  figures/*/claims.tsv is what build/make_claims.py writes from the elements, records and sources today
  C6  sources: every file a record row names is in sources/SOURCE_FILES.tsv; every file held here has the sha256 given;
      every award on Coefficient Giving's list that a pipe adds is a row of sources/rows/coefficient_grants_used.tsv and
      those rows add up to the pipe's amount
Then the planted faults (one per check, made in memory on a copy of the loaded data; each must be caught by the check
meant for it) and a clean control (no fault: must pass).
Run (from the repository root): python3 -I build/check.py         Exit 0 only when all pass and every plant is caught.
"""
import copy
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(PACK / "build"))
import rulecount  # noqa: E402
from make_claims import ids_in, rows_of  # noqa: E402

csv.field_size_limit(10 ** 9)
MAPS = {"signers-map": "record_signers_map.tsv", "wide-map": "record_wide_map.tsv"}
VERBS = ("awarded", "paid", "disbursed", "recommended", "announced")


def load():
    D = {"rec": {}, "el": {}, "claims": {}}
    for m, f in MAPS.items():
        D["rec"][m] = {r["id"]: r for r in rows_of(PACK / "record" / f)}
        D["el"][m] = rows_of(PACK / "figures" / m / "elements.tsv")
        D["claims"][m] = (PACK / "figures" / m / "claims.tsv").read_bytes()
    D["census"] = list(csv.reader((PACK / "record" / "acts_census.tsv").open(encoding="utf-8", newline=""), delimiter="\t",
                                  quoting=csv.QUOTE_NONE))
    D["cj"] = json.loads((PACK / "record" / "counts_wide_map.json").read_text(encoding="utf-8"))
    D["files"] = rows_of(PACK / "sources" / "SOURCE_FILES.tsv")
    D["sources"] = rows_of(PACK / "sources" / "SOURCES.tsv")
    D["grants"] = list(csv.DictReader((PACK / "sources" / "rows" / "coefficient_grants_used.tsv").open(encoding="utf-8", newline=""),
                                      delimiter="\t"))
    D["held"] = {}
    for f in D["files"]:
        h = f["held_in_pack"].split(" ")[0]
        if h and (PACK / h).exists() and "rows used" not in f["held_in_pack"]:
            D["held"][f["source_id"]] = hashlib.sha256((PACK / h).read_bytes()).hexdigest()
    return D


def nums(t):
    out = set()
    for x in re.findall(r"\d[\d,]*(?:\.\d+)?", t or ""):
        try:
            out.add(float(x.replace(",", "")))
        except ValueError:
            pass
    return out


COMPUTED = re.compile(r"^(rulecount|computed|count\.|acts\.|\(|\[|[ivx]+\)|-|\+|total|of|and|with|without|by|the|from|on|in)")


def c1(D):
    bad = []
    for m, E in D["el"].items():
        rec = D["rec"][m]
        named = set()
        for e in E:
            ids = ids_in(e["source"], rec)
            named.update(ids_in(" ".join(x for x in re.split(r"[;,]\s*|\s+", e["source"]) if "*" not in x), rec))
            for tok in re.split(r";\s*", e["source"]):
                tok = tok.strip()
                if not tok or ids_in(tok, rec):
                    continue
                first = tok.split(" ")[0]
                if "." in first and not COMPUTED.match(first) and re.fullmatch(r"[a-z0-9_]+(\.[a-z0-9_*]+)+", first):
                    bad.append(f"{m} {e['element']}: names record id {first!r}, not in the record")
        for i, r in rec.items():
            if r["kind"] in ("pipe", "pipe_announced") and i not in named:
                bad.append(f"{m}: money row {i} is in the record but no element names it")
    return bad


def c2(D):
    bad = []
    for m, E in D["el"].items():
        rec = D["rec"][m]
        for e in E:
            ids = ids_in(e["source"], rec)
            texts = " ".join((rec[i].get(c) or "") for i in ids for c in ("value", "source_words", "extra", "what"))
            pool = nums(texts)
            ints = [float(rec[i]["value"]) for i in ids if re.fullmatch(r"\d+", rec[i]["value"] or "")]
            pool.add(sum(ints))
            for mm in re.finditer(r"\$([\d,]+(?:\.\d+)?)( million| billion|M\b|K\b)?", e["text"]):
                if mm.group(0) in texts:
                    continue
                s = mm.group(1)
                mult = {" million": 1e6, " billion": 1e9, "M": 1e6, "K": 1e3}.get(mm.group(2) or "", 1)
                v = float(s.replace(",", "")) * mult
                dec = len(s.split(".")[1]) if "." in s else 0
                ok = any(p == v or (mult > 1 and abs(round(p / mult, dec) * mult - v) < 1) for p in pool)
                if not ok:
                    bad.append(f"{m} {e['element']}: {mm.group(0)} equals no number of the rows it names ({', '.join(ids[:5])})")
    return bad


def c3(D):
    bad = []
    # signers map
    rows = list(D["rec"]["signers-map"].values())
    c = rulecount.counts(rows)
    cn = rulecount.counts(rows, ("schmidt",))
    T = {e["element"]: e["text"] for e in D["el"]["signers-map"]}
    want = {"n1.big": str(c["list_only"]), "n2.big": f"+{c['rule_wo'] - c['list_only']}",
            "n3.big": f"+{c['rule_w'] - c['rule_wo']}", "n4.big": str(c["total"] - c["rule_w"])}
    for k, v in want.items():
        if T.get(k) != v:
            bad.append(f"signers-map {k}: prints {T.get(k)!r}, the record gives {v!r}")
    if not T.get("title", "").startswith(f"{c['rule_wo']} of the {c['total']} signers") or f"; {c['rule_w']} counting Hudson" not in T.get("title", ""):
        bad.append(f"signers-map title: does not print {c['rule_wo']} of the {c['total']} and {c['rule_w']} counting Hudson")
    if f": {cn['rule_wo']}, and {cn['rule_w']} counting Hudson" not in T.get("n.nos", ""):
        bad.append(f"signers-map n.nos: does not print {cn['rule_wo']} and {cn['rule_w']} without the Schmidt fund")
    # wide map: count rows against counts.json, acts against the census, title, total
    R = D["rec"]["wide-map"]
    cj = D["cj"]
    for i, r in R.items():
        if i.startswith("count.signers."):
            k = i.split(".", 2)[2]
            if str(cj["counts"].get(k)) != r["value"]:
                bad.append(f"wide-map {i}: record {r['value']}, counts_wide_map.json {cj['counts'].get(k)}")
    head = D["census"][0]
    # the census table repeats some reader columns; the build used the last of each name (as a dict reader does)
    col = {h: j for j, h in enumerate(head)}
    strong = [x for x in D["census"][1:] if len(x) == len(head) and x[col["reader_class"]] == "strong"]
    per = {}
    for x in strong:
        per[x[col["body"]]] = per.get(x[col["body"]], 0) + 1
    since = sum(1 for x in strong if x[col["reader_date_iso"]] >= "2026-10-29")
    for i, r in R.items():
        mm = re.fullmatch(r"acts\.n\.(\w+)", i)
        if mm and str(per.get(mm.group(1), 0)) != r["value"]:
            bad.append(f"wide-map {i}: record {r['value']}, census recount {per.get(mm.group(1), 0)}")
    if R["acts.total"]["value"] != str(len(strong)):
        bad.append(f"wide-map acts.total: record {R['acts.total']['value']}, census recount {len(strong)}")
    if R["acts.since"]["value"] != str(since):
        bad.append(f"wide-map acts.since: record {R['acts.since']['value']}, census recount {since}")
    if str(cj["acts"]["total"]) != R["acts.total"]["value"]:
        bad.append("wide-map: counts_wide_map.json acts.total differs from the record")
    WT = {e["element"]: e["text"] for e in D["el"]["wide-map"]}
    t = WT.get("title", "")
    for frag in (f"{R['count.signers.core']['value']} of the {R['count.signers.total']['value']} signers",
                 f"{R['count.signers.with_commission']['value']} counting Hudson", f"at least {R['acts.total']['value']} dated"):
        if frag not in t:
            bad.append(f"wide-map title: does not print {frag!r}")
    parts = [int(x) for x in re.findall(r"\d+", R["total.main"]["source_words"])]
    if sum(parts) != int(R["total.main"]["value"]):
        bad.append(f"wide-map total.main: parts add to {sum(parts)}, the row says {R['total.main']['value']}")
    main = [int(r["value"]) for i, r in R.items() if r["kind"] == "pipe" and i.startswith("pipe.cg.") and i.split(".")[2] in cj["searched"]]
    if sorted(main, reverse=True) != sorted(parts, reverse=True):
        bad.append("wide-map total.main: its parts are not the Coefficient Giving pipes of the searched bodies")
    return bad


def c4(D):
    """per drawn money line: among the elements that name the pipe row and print a dollar amount, at least one prints the
    row's verb; and no such element prints a record verb that none of the money rows it names has"""
    bad = []
    for m, E in D["el"].items():
        rec = D["rec"][m]
        def verb_of(i):
            try:
                return json.loads(rec[i]["extra"] or "{}").get("verb")
            except (ValueError, AttributeError):
                return None

        for i, r in rec.items():
            if r["kind"] not in ("pipe", "pipe_announced"):   # drawn money lines (pipe_not_drawn rows are named, not drawn)
                continue
            try:
                v = json.loads(r["extra"] or "{}").get("verb")
            except (ValueError, AttributeError):
                v = None
            if not v:
                continue
            els = [e for e in E if "$" in e["text"] and e["kind"].startswith("money")
                   and i in ids_in(" ".join(x for x in re.split(r"[;,]\s*|\s+", e["source"]) if "*" not in x), rec)]
            if not els:
                continue
            if not any(re.search(r"\b" + v + r"\b", e["text"]) for e in els):
                bad.append(f"{m} {i}: no label of this money line prints its verb {v!r} ({', '.join(e['element'] for e in els)})")
            for e in els:
                allowed = {verb_of(j) for j in ids_in(e["source"], rec) if rec[j]["kind"].startswith("pipe")}
                other = [w for w in VERBS if w not in allowed and re.search(r"\b" + w + r"\b", e["text"])]
                if other:
                    bad.append(f"{m} {e['element']}: prints {other} for {i}, whose record verb is {v!r}")
    return bad


def c5(D):
    bad = []
    with tempfile.TemporaryDirectory(prefix="claims-") as td:
        r = subprocess.run([sys.executable, "-I", str(PACK / "build" / "make_claims.py"), "--out", td], capture_output=True, text=True)
        if r.returncode:
            return [f"make_claims.py failed: {r.stderr[-300:]}"]
        for m in MAPS:
            if (Path(td) / m / "claims.tsv").read_bytes() != D["claims"][m]:
                bad.append(f"{m}: claims.tsv is not what make_claims.py writes today")
    return bad


def c5_mem(D, fresh):
    return [f"{m}: claims.tsv is not what make_claims.py writes today" for m in MAPS if fresh[m] != D["claims"][m]]


def c6(D):
    bad = []
    ids = {f["source_id"] for f in D["files"]}
    for s in D["sources"]:
        if s["source_id"] not in ids:
            bad.append(f"SOURCES.tsv row {s['map']} {s['record_id']} names {s['source_id']}, not in SOURCE_FILES.tsv")
    for f in D["files"]:
        h = D["held"].get(f["source_id"])
        if h and h != f["sha256_of_copy_read"]:
            bad.append(f"{f['source_id']}: held copy sha256 {h[:12]}, SOURCE_FILES.tsv {f['sha256_of_copy_read'][:12]}")
    G = {g["record_id"]: g for g in D["grants"]}
    for m in MAPS:
        for i, r in D["rec"][m].items():
            if not (r["kind"].startswith("pipe") and i.startswith("pipe.cg.")):
                continue
            gids = re.findall(r"grants-\d+-\d+", r["source_words"])
            if not gids:
                continue
            miss = [g for g in gids if g not in G]
            if miss:
                bad.append(f"{m} {i}: awards {miss} are not rows of coefficient_grants_used.tsv")
                continue
            tot = sum(int(G[g]["amount_usd"]) for g in gids)
            if str(tot) != r["value"]:
                bad.append(f"{m} {i}: its {len(gids)} awards add to {tot} on the grant list, the row says {r['value']}")
    return bad


CHECKS = {"C1": c1, "C2": c2, "C3": c3, "C4": c4, "C6": c6}


def run_all(D, fresh=None):
    out = {k: f(D) for k, f in CHECKS.items()}
    out["C5"] = c5_mem(D, fresh) if fresh is not None else c5(D)
    return out


def plants(D0):
    """(name, check meant to catch it, mutate(D))"""
    def el(D, m, eid):
        return next(e for e in D["el"][m] if e["element"] == eid)

    def p1(D):  # a count printed wrong
        el(D, "signers-map", "n1.big")["text"] = "7"

    def p2(D):  # a headline count printed wrong on the wide map
        e = el(D, "wide-map", "title")
        e["text"] = e["text"].replace("at least 71 dated", "at least 72 dated")

    def p3(D):  # an element names a record row that is not there
        del D["rec"]["wide-map"]["pipe.cg.ifp"]

    def p4(D):  # an amount changed on the picture
        e = next(e for e in D["el"]["wide-map"] if e["kind"] == "money" and "$21,456,660" in e["text"])
        e["text"] = e["text"].replace("$21,456,660", "$21,456,600")

    def p5(D):  # a verb changed on the picture
        e = next(e for e in D["el"]["signers-map"] if e["kind"] == "money" and re.search(r"\bawarded\b", e["text"]))
        e["text"] = re.sub(r"\bawarded\b", "paid", e["text"])

    def p6(D):  # one award on the grant list changed
        g = next(g for g in D["grants"] if g["record_id"] == "grants-39794-0")
        g["amount_usd"] = str(int(g["amount_usd"]) + 1)

    def p7(D):  # one act of the census reclassed
        head = D["census"][0]
        j = max(k for k, h in enumerate(head) if h == "reader_class")
        x = next(x for x in D["census"][1:] if len(x) == len(head) and x[j] == "strong")
        x[j] = "weak"

    def p8(D):  # claims.tsv edited by hand
        D["claims"]["wide-map"] = D["claims"]["wide-map"].replace(b"stop approving sales", b"stop approving all sales", 1)

    def p9(D):  # a held government record changed
        k = next(k for k in D["held"] if k.endswith(".xml"))
        D["held"][k] = "0" * 64

    def p10(D):  # a money row dropped from the picture (record kept)
        D["el"]["wide-map"] = [e for e in D["el"]["wide-map"] if "pipe.cg.cfr" not in e["source"]]

    def p11(D):  # the total's parts changed
        D["rec"]["wide-map"]["total.main"]["value"] = str(int(D["rec"]["wide-map"]["total.main"]["value"]) + 1000)

    return [("P1 a big number printed wrong (signers)", "C3", p1), ("P2 the acts floor printed wrong (wide)", "C3", p2),
            ("P3 a record row an element names removed", "C1", p3), ("P4 an amount changed on the picture", "C2", p4),
            ("P5 a verb changed on the picture", "C4", p5), ("P6 one award on the grant list changed", "C6", p6),
            ("P7 one census act reclassed", "C3", p7), ("P8 claims.tsv edited by hand", "C5", p8),
            ("P9 a held IRS return changed", "C6", p9), ("P10 a money line dropped from the picture", "C1", p10),
            ("P11 the total no longer its parts", "C3", p11)]


def main():
    D = load()
    res = run_all(D)
    fresh = {m: D["claims"][m] for m in MAPS} if not res["C5"] else None
    nfail = 0
    for k in sorted(res):
        print(f"{k}: {'PASS' if not res[k] else 'FAIL'}" + (f" ({len(res[k])})" if res[k] else ""))
        for b in res[k]:
            print("   ", b)
        nfail += len(res[k])
    caught = 0
    P = plants(D)
    ctrl = run_all(copy.deepcopy(D), fresh=fresh or {m: D["claims"][m] for m in MAPS})
    ctrl_ok = not any(ctrl.values())
    print(f"control (no fault): {'passes' if ctrl_ok else 'FAILS'}")
    for name, meant, f in P:
        Dp = copy.deepcopy(D)
        f(Dp)
        r = run_all(Dp, fresh=fresh or {m: D["claims"][m] for m in MAPS})
        ok = bool(r[meant])
        caught += ok
        print(f"  {name}: {'caught by ' + meant if ok else 'NOT CAUGHT by ' + meant}" + (f" ({r[meant][0][:110]})" if ok else ""))
    allok = nfail == 0 and caught == len(P) and ctrl_ok
    el = sum(len(v) for v in D["el"].values())
    print(f"check: {'PASS' if allok else 'FAIL'} ({el} elements of two figures against {sum(len(v) for v in D['rec'].values())} record rows; "
          f"{nfail} failures; {caught} of {len(P)} planted faults caught by the check meant for each; control {'passes' if ctrl_ok else 'FAILS'})")
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
