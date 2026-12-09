#!/usr/bin/env python3
"""Employer bars, version 2: drawn from the gifts study's recounted table (a gift that a conduit and the committee both
report counted once), with each employer's permutation test in the last column.

    python3 -I build_v2.py --table every_gift.tsv --fonts <folder with Inter-*.otf> --out <folder>
                           [--lines <folder with the recounted part-*.tsv> to count again and compare]

--table: the study's table for every gift (columns employer, lines, givers, members, same_day, pct, runs, seed,
shuffle_mean, shuffle_sd, shuffle_lowest, shuffle_highest, ratio, runs_at_or_above, sd_above_mean). Every number drawn is
a cell of it. --lines: where given, the same count is made again here from the line tables (lines of more than $0, a
giver who is also under Anthropic left out of the other employers, 1,000 shuffles with this script's own seed); lines
and same-day gifts must equal the table exactly, and the two averages of 1,000 shuffles must agree within four standard
errors of their difference (they come from different seeds), or the script stops without drawing.
"""
import argparse, csv, glob, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # the first version's count: sharing(), measure(), LABEL

RED = {"anthropic", "openai"}


def recount(folder):
    rows = []
    for p in sorted(glob.glob(str(Path(folder) / "part-*.tsv"))):
        with open(p, newline="", encoding="utf-8") as f:
            rows += [r for r in csv.DictReader(f, delimiter="\t") if float(r["dollars"]) > 0]
    own = {r["giver_id"] for r in rows if r["company"] == "anthropic"}
    kept = [r for r in rows if r["company"] == "anthropic" or r["giver_id"] not in own]
    left = len(rows) - len(kept)
    out = {}
    for i, c in enumerate(sorted(B.LABEL)):
        sub = [r for r in kept if r["company"] == c]
        out[c] = B.measure(sub, np.random.default_rng([B.SEED, i, 2]))
    return out, left


def draw(tab, fonts, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    reg = fm.FontProperties(fname=str(Path(fonts) / "Inter-Regular.otf"))
    bold = fm.FontProperties(fname=str(Path(fonts) / "Inter-Bold.otf"))
    xbold = fm.FontProperties(fname=str(Path(fonts) / "Inter-ExtraBold.otf"))
    BG, INK, MUTE, REDC, GREY = "#f7f4ee", "#1d2321", "#5b615d", "#c8321f", "#a9aba5"
    fig = plt.figure(figsize=(10, 10), dpi=300, facecolor=BG)
    others = [m for m in tab if m["employer"] not in RED]
    lo, hi = min(m["r"] for m in others), max(m["r"] for m in others)
    total = sum(m["lines"] for m in tab)
    L = 0.045
    head = ["Gifts from OpenAI's and Anthropic's employees land on",
            "the same member of Congress on the same day about twice",
            "as often as the average shuffle of the days gives.",
            f"The other {len(others)} employers stand between {lo:.1f} and {hi:.1f}."]
    y = 0.962
    for i, line in enumerate(head):
        fig.text(L, y, line, fontproperties=xbold, fontsize=21, color=(REDC if i == 3 else INK), va="top")
        y -= 0.0395
    sub = ["Each bar: an employer's employees' gifts dated the same day as another of its employees' gifts to the",
           "same member, divided by the average of 1,000 shuffles of each month's days. 1.0 = the same as the average",
           "shuffle. The test is a permutation test: the last column counts the shuffles that reached the real count."]
    y -= 0.006
    for line in sub:
        fig.text(L, y, line, fontproperties=bold, fontsize=11.3, color=INK, va="top")
        y -= 0.0222
    fig.text(L, y - 0.004, f"{len(tab)} employers · {total:,} gifts to members of Congress dated 2025 on · "
             "one count of the FEC's lines, by employer as filed", fontproperties=bold, fontsize=9.6, color=MUTE, va="top")
    top, bottom = y - 0.040, 0.152
    ax = fig.add_axes([0.235, bottom, 0.44, top - bottom], facecolor=BG)
    n, xmax = len(tab), 2.25
    for i, m in enumerate(tab):
        yy = n - 1 - i
        red = m["employer"] in RED
        ax.barh(yy, m["r"], height=0.66, color=(REDC if red else GREY), zorder=2)
        ax.text(-0.04, yy, B.LABEL[m["employer"]], ha="right", va="center", fontproperties=(xbold if red else bold),
                fontsize=(13.5 if red else 11.5), color=(REDC if red else INK))
        ax.text(m["r"] + 0.035, yy, m["ratio"], ha="left", va="center", fontproperties=xbold,
                fontsize=(17 if red else 11.5), color=(REDC if red else INK))
        mean = f"{m['mean']:.1f}" if m["mean"] < 100 else f"{m['mean']:,.0f}"
        ax.text(xmax + 0.07, yy, f"{m['same_day']:,} of {m['lines']:,} · average shuffle {mean}",
                ha="left", va="center", fontproperties=reg, fontsize=7.9, color=MUTE)
        ax.text(xmax + 1.43, yy, f"{m['reach']:,}", ha="right", va="center", fontproperties=bold, fontsize=9.2,
                color=(REDC if red else INK))
    ax.axvline(1.0, color=INK, lw=1.3, ls=(0, (4, 3)), zorder=3)
    ax.text(1.0, n - 0.38, "1.0 = the same as the average shuffle", ha="center", va="bottom", fontproperties=bold,
            fontsize=9.3, color=INK)
    ax.text(xmax + 0.07, n - 0.38, "same-day gifts of all · average shuffle", ha="left", va="bottom",
            fontproperties=bold, fontsize=7.2, color=MUTE)
    ax.text(xmax + 1.43, n + 0.22, "shuffles of 1,000 that reached", ha="right", va="bottom", fontproperties=bold,
            fontsize=7.2, color=MUTE)
    ax.text(xmax + 1.43, n - 0.38, "the real count", ha="right", va="bottom", fontproperties=bold, fontsize=7.2,
            color=MUTE)
    ax.set_xlim(0, xmax)
    ax.set_ylim(-0.6, n + 0.45)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["0", "1", "2"], fontproperties=bold, fontsize=10.5, color=MUTE)
    ax.set_yticks([])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK)
    ax.tick_params(axis="x", colors=MUTE, length=4)
    ax.set_xlabel("times the average shuffle", fontproperties=reg, fontsize=9.6, color=MUTE, labelpad=2)
    fig.lines.append(plt.Line2D([L, 1 - L], [0.100, 0.100], color="#cfcabd", lw=0.8, transform=fig.transFigure))
    y = 0.093
    for line in ["A record of gifts shows who gave and who received, not why. An event, a joint fundraiser, a shared appeal or",
                 "the day a committee enters its receipts can each put several givers on one day."]:
        fig.text(L, y, line, fontproperties=bold, fontsize=8.9, color=INK, va="top")
        y -= 0.0165
    for line in ["Each shuffle keeps who gave to whom and in which month, and moves only the day. A date is the day a filing gives for the gift: "
                 "the receiving committee's or a conduit's.",
                 "A gift that a conduit and the committee both report is counted once. A giver who is also in Anthropic's count is left out of "
                 "the other employers (28 gifts of 5 givers).",
                 "Made by scripts and AI models; not checked by a person. Federal campaign filings (FEC) · "
                 "github.com/kevinnbass/nvidia-doj-letter-network, figures/employer-same-day-bars"]:
        fig.text(L, y, line, fontproperties=reg, fontsize=7.6, color=MUTE, va="top")
        y -= 0.0145
    fig.savefig(path, dpi=300, facecolor=BG)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", required=True)
    ap.add_argument("--fonts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lines")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(a.table, newline="", encoding="utf-8"), delimiter="\t"))
    tab = [{"employer": r["employer"], "lines": int(r["lines"]), "givers": int(r["givers"]), "same_day": int(r["same_day"]),
            "mean": float(r["shuffle_mean"]), "sd": float(r["shuffle_sd"]), "low": int(r["shuffle_lowest"]),
            "high": int(r["shuffle_highest"]), "ratio": r["ratio"], "reach": int(r["runs_at_or_above"]),
            "sd_above": r["sd_above_mean"], "r": int(r["same_day"]) / float(r["shuffle_mean"])} for r in rows]
    for m in tab:
        assert f"{m['r']:.2f}" == m["ratio"], (m["employer"], m["r"], m["ratio"])
    tab.sort(key=lambda m: -m["r"])
    check = {}
    if a.lines:
        mine, left = recount(a.lines)
        bad = 0
        for m in tab:
            c = mine[m["employer"]]
            se = ((c["shuffle_sd"] ** 2 + m["sd"] ** 2) / B.RUNS) ** 0.5  # of the difference of two averages of 1,000 shuffles
            ok = c["gifts"] == m["lines"] and c["sharing"] == m["same_day"] and abs(c["shuffle_mean"] - m["mean"]) <= 4 * se
            bad += (not ok)
            check[m["employer"]] = c
            print(f"{B.LABEL[m['employer']]:16s} table {m['same_day']:6d} of {m['lines']:6d} ratio {m['ratio']} reach {m['reach']:4d} | "
                  f"counted again {c['sharing']:6d} of {c['gifts']:6d} ratio {c['ratio']:.2f} reach {c['runs_at_or_above']:4d} | {'equal' if ok else 'DIFFERS'}")
        print(f"left out of other employers: {left} gifts; employers that differ: {bad}")
        if bad:
            return 1
    with open(out / "record.tsv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["employer", "label", "gifts", "givers", "same_day_gifts", "shuffle_mean", "shuffle_sd", "shuffle_lowest",
                    "shuffle_highest", "ratio", "shuffles_of_1000_that_reached_the_real_count", "sd_above_mean",
                    "counted_again_ratio", "counted_again_shuffles_that_reached"])
        for m in tab:
            c = check.get(m["employer"])
            w.writerow([m["employer"], B.LABEL[m["employer"]], m["lines"], m["givers"], m["same_day"], f"{m['mean']:.2f}",
                        f"{m['sd']:.2f}", m["low"], m["high"], m["ratio"], m["reach"], m["sd_above"],
                        f"{c['ratio']:.2f}" if c else "", c["runs_at_or_above"] if c else ""])
    draw(tab, a.fonts, out / "figure.png")
    print("drawn", out / "figure.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
