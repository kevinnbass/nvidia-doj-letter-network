#!/usr/bin/env python3
"""Re-finds every quotation in figures/*/claims.tsv in the saved copy of a page or filing the claim names.

Third-party pages are not in this repository: fetch each address in sources/SOURCE_FILES.tsv into one folder, each file
named by its source_id, and pass that folder with --saved (the sha256 of each file is compared with the copy the record
was built from and reported; a page that has changed since can still hold the words). Files this repository holds (the IRS
returns, the grant-list rows, the project records) are read from here.
Quotations listed in build/QUOTES_NOT_FROM_A_SAVED_PAGE.tsv rest on a record this repository holds, not on a saved page
(each row says why): they pass only when found in that record.
A quotation passes when it is found, after the normalization below, in at least one saved page or filing its claim names.
Normalization: HTML/XML tags, scripts and styles removed; entities decoded (twice); curly quotes and apostrophes made
straight, and single marks compared as double ones; runs of white space made one space; then compared as is, and if not found, without regard to case (reported).
Run (from the repository root): python3 -I build/requote.py --saved <folder> [--saved-map <tsv>] [--plant]
  --plant  also changes one word of every quotation and requires that NONE of the changed quotations is found (the control).
Exit 0 when every quotation is found (and, with --plant, every changed one is not).
"""
import argparse
import csv
import hashlib
import html
import re
import sys
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
csv.field_size_limit(10 ** 9)


def rows_of(p):
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def norm(t):
    t = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(html.unescape(t))
    for a, b in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"), (" ", " "), ("​", "")):
        t = t.replace(a, b)
    t = t.replace("'", '"')   # single and double marks compared alike (a figure nests a page's double marks as single ones)
    return re.sub(r"\s+", " ", t).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saved", required=True, help="folder of saved copies named by source_id")
    ap.add_argument("--saved-map", help="optional TSV source_id<TAB>path overriding --saved for some ids")
    ap.add_argument("--plant", action="store_true")
    a = ap.parse_args()
    files = {r["source_id"]: r for r in rows_of(PACK / "sources" / "SOURCE_FILES.tsv")}
    smap = {}
    if a.saved_map:
        smap = {r["source_id"]: r["local_path"] for r in rows_of(a.saved_map)}
    cache = {}

    def text_of(sid):
        if sid in cache:
            return cache[sid]
        f = files.get(sid)
        p, how = None, ""
        if f is None:
            cache[sid] = (None, "not in SOURCE_FILES.tsv", False)
            return cache[sid]
        held = f["held_in_pack"].split(" ")[0] if f["held_in_pack"] else ""
        if held and (PACK / held).exists():
            p, how = PACK / held, "held in this repository"
        elif sid in smap:
            p, how = Path(smap[sid]), "saved copy (map)"
        elif (Path(a.saved) / sid).exists():
            p, how = Path(a.saved) / sid, "saved copy"
        if p is None:
            cache[sid] = (None, "no saved copy given", False)
            return cache[sid]
        b = p.read_bytes()
        same = hashlib.sha256(b).hexdigest() == f["sha256_of_copy_read"]
        if not same and how != "held in this repository" and "rows used" not in f["held_in_pack"]:
            how += " (sha256 differs from the copy the record was built from)"
        is_page = not f["kind"].startswith("project")
        cache[sid] = (norm(b.decode("utf-8", "replace")), how, is_page)
        return cache[sid]

    declared = {(d["map"], d["element"], d["quoted"]): d for d in rows_of(PACK / "build" / "QUOTES_NOT_FROM_A_SAVED_PAGE.tsv")}
    used_decl = set()
    claims = [r for m in ("signers-map", "wide-map") for r in rows_of(PACK / "figures" / m / "claims.tsv") if r["claim_kind"] == "quotation"]
    fails, notes, planted_found = [], [], []
    for c in claims:
        q = norm(c["quoted"])
        hit, hit_ci, only_record = None, None, None
        d = declared.get((c["map"], c["element"], c["quoted"]))
        if d:
            used_decl.add((c["map"], c["element"], c["quoted"]))
            if q in norm((PACK / d["rests_on"]).read_text(encoding="utf-8")):
                notes.append(f"FOUND (declared: no saved page; rests on {d['rests_on']}) {c['claim_id']}")
            else:
                fails.append(f"NOT FOUND {c['claim_id']} \"{c['quoted']}\" in the record it is declared to rest on, {d['rests_on']}")
            continue
        for sid in [s for s in c["source_ids"].split("; ") if s]:
            t, how, is_page = text_of(sid)
            if t is None:
                continue
            if q in t:
                if is_page:
                    hit = (sid, how)
                    break
                only_record = only_record or sid
            elif q.lower() in t.lower() and is_page and hit_ci is None:
                hit_ci = (sid, how)
        if hit:
            notes.append(f"FOUND {c['claim_id']} in {hit[0]} [{hit[1]}]")
        elif hit_ci:
            notes.append(f"FOUND (case differs) {c['claim_id']} in {hit_ci[0]} [{hit_ci[1]}]")
        else:
            fails.append(f"NOT FOUND {c['claim_id']} \"{c['quoted']}\" in any saved page it names ({c['source_ids']})"
                         + (f"; found only in project record {only_record}" if only_record else ""))
        if a.plant:
            words = q.split(" ")
            i = max(range(len(words)), key=lambda k: len(words[k]))
            words[i] = words[i][::-1] + "x"
            pq = " ".join(words)
            for sid in [s for s in c["source_ids"].split("; ") if s]:
                t, _, _ = text_of(sid)
                if t is not None and pq.lower() in t.lower():
                    planted_found.append(f"PLANT FOUND {c['claim_id']} in {sid}")
    for k in sorted(set(declared) - used_decl):
        fails.append(f"DECLARED BUT NOT ON THE FIGURE: {k}")
    for n in notes:
        print(n)
    for f in fails:
        print(f)
    for p in planted_found:
        print(p)
    ok = not fails and not planted_found
    nd = sum(1 for n in notes if n.startswith("FOUND (declared"))
    print(f"requote: {'PASS' if ok else 'FAIL'} ({len(claims) - len(fails)} of {len(claims)} quotations found: "
          f"{len(claims) - len(fails) - nd} in a saved page or filing, {nd} in the record declared for it"
          + (f"; {len(claims) - len(planted_found)} of {len(claims)} changed quotations not found" if a.plant else "") + ")")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
