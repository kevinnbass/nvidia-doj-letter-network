#!/usr/bin/env python3
"""Employer bars: for each of 21 employers, how often a gift from one of its employees to a member of Congress is dated
the same day as a gift from ANOTHER of its employees to the same member, divided by the average of 1,000 shuffles of
the days inside each calendar month.

    python3 -I build.py --lines <folder holding part-*.tsv> --fonts <folder holding Inter-*.otf> --out <folder>

Input: the matched count's line tables, data/controls/employee_lines/part-*.tsv of
github.com/kevinnbass/congress-nvidia-posts-anthropic-gifts (columns used: company, member_key, date, dollars, gift,
giver_id). Lines with gift = 1 only. A giver who also appears under Anthropic is left out of every other employer.
Writes record.tsv (every gift), record_1000.tsv (gifts of $1,000 or more; for LIMITS, not drawn), left_out.tsv,
figure.png (3000 by 3000). Seeded: the same input gives the same tables.
"""
import argparse, csv, glob, sys
from pathlib import Path
import numpy as np

SEED = 20261209
RUNS = 1000
LABEL = {"anthropic": "Anthropic", "openai": "OpenAI", "google": "Google", "att": "AT&T", "amd": "AMD",
         "jpmorgan_chase": "JPMorgan Chase", "goldman_sachs": "Goldman Sachs", "lockheed_martin": "Lockheed Martin",
         "meta": "Meta", "microsoft": "Microsoft", "amazon": "Amazon", "apple": "Apple", "nvidia": "Nvidia",
         "walmart": "Walmart", "boeing": "Boeing", "intel": "Intel", "comcast": "Comcast", "pfizer": "Pfizer",
         "broadcom": "Broadcom", "qualcomm": "Qualcomm", "micron": "Micron"}
RED = {"anthropic", "openai"}


def load(folder):
    rows = []
    for p in sorted(glob.glob(str(Path(folder) / "part-*.tsv"))):
        with open(p, newline="", encoding="utf-8") as f:
            rows += [r for r in csv.DictReader(f, delimiter="\t") if r["gift"] == "1"]
    own = {r["giver_id"] for r in rows if r["company"] == "anthropic"}
    kept, left = [], []
    for r in rows:
        (left if (r["company"] != "anthropic" and r["giver_id"] in own) else kept).append(r)
    return kept, left


def sharing(cell, giver, n_giver):
    """Lines whose (member, day) cell holds two or more different givers."""
    pair = np.unique(cell * n_giver + giver)
    cells, n = np.unique(pair // n_giver, return_counts=True)
    return int(np.isin(cell, cells[n >= 2]).sum())


def measure(rows, rng):
    members = {m: i for i, m in enumerate(sorted({r["member_key"] for r in rows}))}
    givers = {g: i for i, g in enumerate(sorted({r["giver_id"] for r in rows}))}
    days = {d: i for i, d in enumerate(sorted({r["date"] for r in rows}))}
    mem = np.array([members[r["member_key"]] for r in rows], dtype=np.int64)
    giv = np.array([givers[r["giver_id"]] for r in rows], dtype=np.int64)
    day = np.array([days[r["date"]] for r in rows], dtype=np.int64)
    month = np.array([r["date"][:7] for r in rows])
    groups = [np.flatnonzero(month == m) for m in sorted(set(month))]
    n_day, n_giver = len(days), len(givers)
    observed = sharing(mem * n_day + day, giv, n_giver)
    runs = np.empty(RUNS, dtype=np.int64)
    for k in range(RUNS):
        d = day.copy()
        for idx in groups:
            d[idx] = day[idx][rng.permutation(len(idx))]
        runs[k] = sharing(mem * n_day + d, giv, n_giver)
    mean = float(runs.mean())
    return {"gifts": len(rows), "givers": n_giver, "sharing": observed, "shuffle_mean": mean,
            "shuffle_sd": float(runs.std(ddof=1)), "shuffle_min": int(runs.min()), "shuffle_max": int(runs.max()),
            "runs_at_or_above": int((runs >= observed).sum()),
            "ratio": (observed / mean) if mean > 0 else float("nan")}


def table(rows, floor=0.0):
    out = []
    for i, c in enumerate(sorted(LABEL)):
        sub = [r for r in rows if r["company"] == c and float(r["dollars"]) >= floor]
        if not sub:
            continue
        m = measure(sub, np.random.default_rng([SEED, i, int(floor)]))
        m.update(company=c, label=LABEL[c])
        out.append(m)
    return sorted(out, key=lambda m: (-(m["ratio"] if m["ratio"] == m["ratio"] else -1), m["label"]))


COLS = ["company", "label", "gifts", "givers", "sharing", "shuffle_mean", "shuffle_sd", "shuffle_min", "shuffle_max",
        "runs_at_or_above", "ratio"]


def write(path, tab):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(COLS)
        for m in tab:
            w.writerow([m["company"], m["label"], m["gifts"], m["givers"], m["sharing"], f"{m['shuffle_mean']:.1f}",
                        f"{m['shuffle_sd']:.2f}", m["shuffle_min"], m["shuffle_max"], m["runs_at_or_above"],
                        "" if m["ratio"] != m["ratio"] else f"{m['ratio']:.2f}"])


def draw(tab, n_left, n_left_givers, fonts, path, pcol=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    reg = fm.FontProperties(fname=str(Path(fonts) / "Inter-Regular.otf"))
    bold = fm.FontProperties(fname=str(Path(fonts) / "Inter-Bold.otf"))
    xbold = fm.FontProperties(fname=str(Path(fonts) / "Inter-ExtraBold.otf"))
    BG, INK, MUTE, REDC, GREY = "#f7f4ee", "#1d2321", "#5b615d", "#c8321f", "#a9aba5"
    fig = plt.figure(figsize=(10, 10), dpi=300, facecolor=BG)
    by = {m["company"]: m for m in tab}
    a, o = by["anthropic"], by["openai"]
    others = [m for m in tab if m["company"] not in RED]
    top_other = max(m["ratio"] for m in others)
    low_other = min(m["ratio"] for m in others)
    total = sum(m["gifts"] for m in tab)
    L = 0.045
    head = ["Gifts from Anthropic's and OpenAI's employees land",
            "on the same member of Congress on the same day",
            "about twice as often as a shuffle of the days gives.",
            f"The {len(others)} other employers: {low_other:.2f} to {top_other:.2f}."]
    y = 0.962
    for i, line in enumerate(head):
        fig.text(L, y, line, fontproperties=xbold, fontsize=22.5, color=(REDC if i == 3 else INK), va="top")
        y -= 0.0415
    sub = ["Each bar: the employer's gifts dated the same day as a gift from another of its employees to the same",
           "member, divided by the average of 1,000 shuffles of the days inside each month. 1.0 = the same as a shuffle."]
    if pcol:
        sub.append("Test: p is the share of the 1,000 shuffles (and the real count) that reach the real count. One-sided.")
    y -= 0.006
    for line in sub:
        fig.text(L, y, line, fontproperties=bold, fontsize=11.6, color=INK, va="top")
        y -= 0.0225
    fig.text(L, y - 0.004, f"{len(tab)} employers · {total:,} gifts to members of Congress dated Jan. 1, 2025 or later · "
             "the study's matched count, by employer as filed", fontproperties=bold, fontsize=9.6, color=MUTE, va="top")
    top, bottom = y - 0.045, 0.152
    ax = fig.add_axes([0.235, bottom, 0.455, top - bottom], facecolor=BG)
    n = len(tab)
    xmax = 2.25
    for i, m in enumerate(tab):
        yy = n - 1 - i
        red = m["company"] in RED
        ax.barh(yy, m["ratio"], height=0.66, color=(REDC if red else GREY), zorder=2)
        ax.text(-0.04, yy, m["label"], ha="right", va="center", fontproperties=(xbold if red else bold),
                fontsize=(13.5 if red else 11.5), color=(REDC if red else INK))
        ax.text(m["ratio"] + 0.035, yy, f"{m['ratio']:.2f}", ha="left", va="center", fontproperties=xbold,
                fontsize=(17 if red else 11.5), color=(REDC if red else INK))
        mean = f"{m['shuffle_mean']:.1f}" if m["shuffle_mean"] < 100 else f"{m['shuffle_mean']:,.0f}"
        if pcol:
            ax.text(xmax + 0.08, yy, f"{m['sharing']:,} of {m['gifts']:,} · shuffle {mean}",
                    ha="left", va="center", fontproperties=reg, fontsize=7.9, color=MUTE)
            pv = (m["runs_at_or_above"] + 1) / (RUNS + 1)
            ax.text(xmax + 1.31, yy, "p < 0.001" if m["runs_at_or_above"] == 0 else f"p = {pv:.3f}",
                    ha="right", va="center", fontproperties=bold, fontsize=8.6, color=(REDC if red else INK))
        else:
            ax.text(xmax + 0.10, yy, f"{m['sharing']:,} of {m['gifts']:,} gifts · shuffle {mean}",
                    ha="left", va="center", fontproperties=reg, fontsize=8.4, color=MUTE)
    ax.axvline(1.0, color=INK, lw=1.3, ls=(0, (4, 3)), zorder=3)
    ax.text(1.0, n - 0.38, "1.0 = the same as a shuffle", ha="center", va="bottom", fontproperties=bold, fontsize=9.6,
            color=INK)
    ax.set_xlim(0, xmax)
    ax.set_ylim(-0.6, n - 0.15)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["0", "1", "2"], fontproperties=bold, fontsize=10.5, color=MUTE)
    ax.set_yticks([])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK)
    ax.tick_params(axis="x", colors=MUTE, length=4)
    ax.set_xlabel("times the average shuffle", fontproperties=reg, fontsize=9.6, color=MUTE, labelpad=2)
    if pcol:
        ax.text(xmax + 0.08, n - 0.38, "same-day gifts of all · average shuffle", ha="left", va="bottom",
                fontproperties=bold, fontsize=7.6, color=MUTE)
        ax.text(xmax + 1.31, n - 0.38, "test", ha="right", va="bottom", fontproperties=bold, fontsize=7.6, color=MUTE)
    else:
        ax.text(xmax + 0.10, n - 0.38, "same-day gifts of all · the average shuffle", ha="left", va="bottom",
                fontproperties=bold, fontsize=7.9, color=MUTE)
    fig.lines.append(plt.Line2D([L, 1 - L], [0.100, 0.100], color="#cfcabd", lw=0.8, transform=fig.transFigure))
    foot1 = ["A record of gifts shows who gave and who received, not why. An event, a joint fundraiser, a shared appeal or",
             "the day a committee enters its receipts can each put several givers on one day."]
    y = 0.093
    for line in foot1:
        fig.text(L, y, line, fontproperties=bold, fontsize=8.9, color=INK, va="top")
        y -= 0.0165
    foot2 = [f"Each shuffle keeps who gave to whom and in which month, and moves only the day. A giver who is also in Anthropic's count is "
             f"left out of the other",
             f"employers ({n_left} gifts of {n_left_givers} givers). This count holds some gifts reported twice; a recount is under way. "
             "Made by scripts and AI models; not checked by a person.",
             "Federal campaign filings (FEC) · tables and build: github.com/kevinnbass/nvidia-doj-letter-network, "
             "figures/employer-same-day-bars"]
    for line in foot2:
        fig.text(L, y, line, fontproperties=reg, fontsize=7.6, color=MUTE, va="top")
        y -= 0.0145
    fig.savefig(path, dpi=300, facecolor=BG)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", required=True)
    ap.add_argument("--fonts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-draw", action="store_true")
    ap.add_argument("--p-column", action="store_true", help="also draw figure_with_p_values.png: each bar with its shuffle-test p")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows, left = load(a.lines)
    with open(out / "left_out.tsv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["company", "giver_id", "member_key", "date", "dollars"])
        for r in sorted(left, key=lambda r: (r["company"], r["giver_id"], r["date"], r["member_key"])):
            w.writerow([r["company"], r["giver_id"], r["member_key"], r["date"], r["dollars"]])
    tab = table(rows)
    write(out / "record.tsv", tab)
    write(out / "record_1000.tsv", table(rows, 1000.0))
    print(f"lines used {len(rows)}; left out {len(left)} gifts of {len({r['giver_id'] for r in left})} givers")
    for m in tab:
        print(f"{m['label']:16s} {m['sharing']:6d} of {m['gifts']:6d} | shuffle mean {m['shuffle_mean']:8.1f} sd {m['shuffle_sd']:6.2f} "
              f"max {m['shuffle_max']:6d} | runs at or above {m['runs_at_or_above']:4d} | ratio {m['ratio']:.2f}")
    if not a.no_draw:
        draw(tab, len(left), len({r["giver_id"] for r in left}), a.fonts, out / "figure.png")
        print("drawn", out / "figure.png")
        if a.p_column:
            draw(tab, len(left), len({r["giver_id"] for r in left}), a.fonts, out / "figure_with_p_values.png", pcol=True)
            print("drawn", out / "figure_with_p_values.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
