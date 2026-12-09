#!/usr/bin/env python3
"""Writes the repository's documents from build/templates/ and the tables; nothing in them is typed that a table holds.

Placeholders: {{title:<map>}} (the figure's own title element), {{posted:<map>:<column>}} (figures/posted.tsv),
{{usd:<rec>:<id>}} / {{val:<rec>:<id>}} (a record row's value; rec = signers, wide or checked), {{sig:<key>}} (the signers
map's counts by build/rulecount.py), {{wide:<id>}} (a wide-map count row), {{tol:<mode>:<key>}} (build/pixeldiff.py),
{{n:<key>}}, {{environment}}, {{inputs}}, {{expected}}, {{fetch_list}}, and the per-map and per-reader blocks below.
Run (from the repository root): python3 -I build/make_docs.py [--check]
  --check: write nothing; fail if any document differs from what would be written, or if any dollar figure in a
           document is found in none of the records, inputs, audit files or source tables held here.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
T = PACK / "build" / "templates"
sys.path.insert(0, str(PACK / "build"))
import rulecount  # noqa: E402
from make_claims import rows_of  # noqa: E402

csv.field_size_limit(10 ** 9)
MAPNAME = {"signers-map": "The signers network map", "wide-map": "The wide flow map (version 1)"}
RECF = {"signers": "record/record_signers_map.tsv", "wide": "record/record_wide_map.tsv",
        "checked": "record/inputs/signers_record_checked.tsv"}


def sha(p):
    return hashlib.sha256((PACK / p).read_bytes()).hexdigest()


def usd(v):
    return "${:,}".format(int(v))


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]
    return "\n".join(out)


def tol():
    src = (PACK / "build" / "pixeldiff.py").read_text(encoding="utf-8")
    m = re.search(r"^TOL = (\{.*\})$", src, re.M)
    return eval(m.group(1), {"dict": dict})  # the literal dict of pixeldiff.py


def section(text, start, stop):
    i = text.index(start) + len(start)
    j = text.index(stop, i) if stop else len(text)
    return text[i:j].strip()


def build():
    rec = {k: {r["id"]: r for r in rows_of(PACK / f)} for k, f in RECF.items()}
    els = {m: {e["element"]: e for e in rows_of(PACK / "figures" / m / "elements.tsv")} for m in MAPNAME}
    claims = {m: rows_of(PACK / "figures" / m / "claims.tsv") for m in MAPNAME}
    posted = {r["map"]: r for r in rows_of(PACK / "figures" / "posted.tsv")}
    sig = rulecount.counts(list(rec["signers"].values()))
    sig_nos = rulecount.counts(list(rec["signers"].values()), ("schmidt",))
    files = rows_of(PACK / "sources" / "SOURCE_FILES.tsv")
    exp = rows_of(PACK / "build" / "EXPECTED.tsv")
    TOL = tol()
    allq = [c for m in MAPNAME for c in claims[m] if c["claim_kind"] == "quotation"]
    declared = rows_of(PACK / "build" / "QUOTES_NOT_FROM_A_SAVED_PAGE.tsv")
    chk = (PACK / "build" / "check.py").read_text(encoding="utf-8")
    N = {"plants": len(set(re.findall(r'\("(P\d+) ', chk))),
         "quotations": len(allq), "declared": len(declared),
         "third_party": sum(1 for f in files if f["kind"].startswith("third-party")), "expected": len(exp)}
    third = [f for f in files if f["kind"].startswith("third-party")]
    fetch = table(["source_id", "address", "saved", "sha256 of the copy read"],
                  [(f["source_id"], f["address"], f["saved_utc"], f"`{f['sha256_of_copy_read'][:16]}...`") for f in third])
    env = table(["what", "version", "where it comes from", "licence or note"],
                [(r["what"], r["version"], r["where it comes from"], r["licence or note"]) for r in rows_of(PACK / "build" / "ENVIRONMENT.tsv")])
    inputs = table(["file", "rows or bytes", "sha256"],
                   [(f"`{p}`", (f"{len(rows_of(PACK / p))} rows" if p.endswith(".tsv") else f"{(PACK / p).stat().st_size} bytes"), f"`{sha(p)}`")
                    for p in ("record/record_signers_map.tsv", "record/record_wide_map.tsv", "record/counts_wide_map.json",
                              "record/acts_census.tsv", "record/inputs/signers_record_checked.tsv",
                              "record/inputs/machine_map_record.tsv", "record/inputs/signers_roster.tsv",
                              "record/inputs/acts_other_side.tsv")])
    expected = table(["output (under --out)", "rule", "sha256 on the author's machine"],
                     [(f"`{e['file']}`", e["rule"], f"`{e['sha256']}`") for e in exp])
    au = {k: (PACK / p).read_text(encoding="utf-8") for k, p in (("signers", "audit/signers-map/AUDIT.md"), ("wide", "audit/wide-map/AUDIT.md"),
                                                                  ("census", "record/ACTS_CENSUS_AUDIT.md"))}
    verdict = {k: section(t, "## Verdict\n", "\n").strip() for k, t in au.items()}
    missing = section(au["wide"], "## What the figure does not draw (the reader's MISSING list, as facts about the record)\n", "\n## ")

    def fill(t, extra=None):
        extra = extra or {}

        def rep(m):
            k = m.group(1)
            p = k.split(":")
            if k in extra:
                return str(extra[k])
            if p[0] == "title":
                return els[p[1]]["title"]["text"]
            if p[0] == "posted":
                return posted[p[1]][p[2]]
            if p[0] in ("usd", "val"):
                v = rec[p[1]][p[2]]["value"]
                return usd(v) if p[0] == "usd" else v
            if p[0] == "sig":
                return str(sig[p[1]])
            if p[0] == "wide":
                return rec["wide"][p[1]]["value"]
            if p[0] == "tol":
                v = TOL[p[1]][p[2]]
                return f"{v:.0%}" if p[2] == "changed" else str(v)
            if p[0] == "n":
                return str(N[p[1]])
            if p[0] == "verdict":
                return verdict[p[1]]
            if k == "environment":
                return env
            if k == "inputs":
                return inputs
            if k == "expected":
                return expected
            if k == "fetch_list":
                return fetch
            if k == "missing":
                return missing
            if k == "posted_table":
                return table(["map", "post", "posted (Central)", "posted (UTC)", "PNG posted (sha256)", "as X serves it (sha256)"],
                             [(r["map"], r["post"], r["posted_central"], r["posted_utc"], f"`{r['posted_png']}` `{r['posted_png_sha256']}` ({r['posted_png_size']})",
                               f"{r['image_as_x_serves_it']} `{r['x_image_sha256']}` ({r['x_image_size']})") for r in posted.values()])
            raise KeyError(f"unknown placeholder {k!r}")
        return re.sub(r"\{\{([^{}]+)\}\}", rep, t)

    docs = {}
    for name in ("README.md", "AGENTS.md", "REPRODUCE.md", "POSTED.md", "READERS.md", "llms.txt", "NOTICE"):
        docs[name] = fill((T / name).read_text(encoding="utf-8"))
    docs["record/counts_signers_map.json"] = json.dumps(
        {"by_the_rule": sig, "without_the_schmidt_fund": sig_nos,
         "note": "build/rulecount.py on record/record_signers_map.tsv; (i) list_only, (ii) rule_wo, (iii) rule_w"},
        indent=1, sort_keys=True) + "\n"
    docs["record/NETWORK_RULE.md"] = fill((T / "NETWORK_RULE.md").read_text(encoding="utf-8"))
    page = (T / "MAP_PAGE.md").read_text(encoding="utf-8")
    for m in MAPNAME:
        r = posted[m]
        kinds = {}
        for c in claims[m]:
            kinds[c["claim_kind"]] = kinds.get(c["claim_kind"], 0) + 1
        ve = "foot.kinds" if m == "signers-map" else "foot.money"
        if m == "signers-map":
            counts = table(["count (build/rulecount.py on the record)", "by the rule", "without the Schmidt fund"],
                           [("signers of the letter", sig["total"], sig_nos["total"]),
                            ("(i) at groups on Coefficient Giving's list", sig["list_only"], sig_nos["list_only"]),
                            ("(ii) every funder inside the rule, without Hudson's commission money", sig["rule_wo"], sig_nos["rule_wo"]),
                            ("(iii) the same, with it", sig["rule_w"], sig_nos["rule_w"]),
                            ("with a former title and no group", sig["former"], sig_nos["former"]),
                            ("at groups with no such money on record", sig["none_signers"], sig_nos["none_signers"])])
            not_drawn = ("The independent reader's additions, all made on the wide map instead (`audit/signers-map/AUDIT.md`): the Public First "
                         "Action node and the two co-founder lines; Tallinn's ledger routes to the Foundation for American "
                         "Innovation and to GovAI; the words that place the Schmidt fund's cyber project inside FDD; the Future of "
                         "Life Institute's 2024 return naming Jaan Tallinn a director. The record holds rows the figure names but "
                         "does not draw (kinds `investor_not_drawn`, `lead_not_drawn`, `negative`, `none`).")
        else:
            counts = table(["record row", "value", "what"],
                           [(f"`{i}`", x["value"], x["what"]) for i, x in rec["wide"].items()
                            if x["kind"] == "count" and (i.startswith("count.") or i.startswith("acts.") or i == "letter.signers")])
            not_drawn = "The reader's MISSING list (`audit/wide-map/AUDIT.md`):\n\n" + missing
        ex = {"mapname": MAPNAME[m], "title": els[m]["title"]["text"], "verb_element": ve, "verb_text": els[m][ve]["text"],
              "counts": counts, "n_elements": len(els[m]), "n_claims": len(claims[m]),
              "claim_kinds": ", ".join(f"{v} {k}" for k, v in sorted(kinds.items())),
              "record": "../../" + RECF["signers" if m == "signers-map" else "wide"],
              "n_rows": len(rec["signers" if m == "signers-map" else "wide"]),
              "rule": "../../record/" + ("NETWORK_RULE_signers_map_as_posted.md" if m == "signers-map" else "NETWORK_RULE_wide_map.md"),
              "not_drawn": not_drawn}
        ex.update({k: v for k, v in r.items()})
        docs[f"figures/{m}/README.md"] = fill(page, ex)
    return docs


def dollar_guard(docs):
    pool = ""
    for p in list((PACK / "record").rglob("*")) + list((PACK / "audit").rglob("*")) + list((PACK / "sources").glob("*.tsv")) \
            + list((PACK / "sources" / "rows").glob("*.tsv")) + [PACK / "figures/signers-map/elements.tsv", PACK / "figures/wide-map/elements.tsv"] \
            + sorted((PACK / "figures").glob("*/record/**/*")):  # the records of the self-contained figure folders
        if p.is_file():
            pool += p.read_text(encoding="utf-8", errors="replace") + "\n"
    digits = set(re.sub(r"[,$]", "", x) for x in re.findall(r"\$[\d,]+(?:\.\d+)?", pool)) | set(re.findall(r"\d+", pool))
    bad = []
    for name, t in docs.items():
        for x in re.findall(r"\$[\d,]+(?:\.\d+)?(?: million)?", t):
            n = re.sub(r"[,$]| million", "", x)
            if n not in digits and x not in pool:
                bad.append(f"{name}: {x} is in no record, input, audit file or source table held here")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    docs = build()
    bad = dollar_guard(docs)
    stale = [n for n, t in docs.items() if not (PACK / n).exists() or (PACK / n).read_text(encoding="utf-8") != t]
    if a.check:
        for b in bad:
            print("  ", b)
        for n in stale:
            print(f"   {n}: not current (run python3 -I build/make_docs.py)")
        ok = not bad and not stale
        print(f"make_docs --check: {'PASS' if ok else 'FAIL'} ({len(docs)} documents; {len(stale)} not current; {len(bad)} dollar figures not found)")
        sys.exit(0 if ok else 1)
    if bad:
        for b in bad:
            print("  ", b)
        sys.exit("make_docs: dollar figures not found in the tables; nothing written")
    for n, t in docs.items():
        (PACK / n).parent.mkdir(parents=True, exist_ok=True)
        (PACK / n).write_text(t, encoding="utf-8")
    print(f"make_docs: wrote {len(docs)} documents")


if __name__ == "__main__":
    main()
