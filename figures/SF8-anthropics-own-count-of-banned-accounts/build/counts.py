#!/usr/bin/env python3
"""Recompute every derived number of the cards and texts from tables/series.tsv (the figures as Anthropic prints them)
and write tables/counts.tsv: measure, value, shown (as the cards or texts say it), formula.
Every input is a figure Anthropic rounded; every derived number is therefore said with "about".
  python3 -I -B build/counts.py"""
import csv, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def series(root=ROOT):
    rs = list(csv.DictReader(open(os.path.join(root, 'tables', 'series.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
    return {r['half']: {k: (int(v) if k in ('banned', 'appeals', 'overturns', 'order') else v) for k, v in r.items()} for r in rs}


def compute(S):
    out = []
    def add(m, v, shown, formula):
        out.append(dict(measure=m, value=v, shown=shown, formula=formula))
    a, b = S['2026H1'], S['2025H2']
    r = a['banned'] / b['banned']
    add('banned 2026H1 / banned 2025H2', f'{r:.3f}', f'about {r:.1f} times; nearly eight times' if 7.5 <= r < 8 else f'about {r:.1f} times',
        f"{a['banned']} / {b['banned']}")
    r = a['overturns'] / b['overturns']
    add('overturns 2026H1 / overturns 2025H2', f'{r:.3f}', f'about {round(r)} times', f"{a['overturns']} / {b['overturns']}")
    r = a['appeals'] / b['appeals']
    add('appeals 2026H1 / appeals 2025H2', f'{r:.3f}', f'about {r:.1f} times', f"{a['appeals']} / {b['appeals']}")
    for h in ('2024H2', '2025H1', '2025H2', '2026H1'):
        s = S[h]
        p = 100 * s['overturns'] / s['appeals']
        add(f'overturns as a share of appeals, {h}', f'{p:.2f}', f'about {p:.1f} percent', f"100 * {s['overturns']} / {s['appeals']}")
    for h in ('2024H2', '2025H1', '2025H2', '2026H1'):
        s = S[h]
        p = 100 * s['appeals'] / s['banned']
        add(f'appeals as a share of banned accounts, {h}', f'{p:.2f}', f'about {p:.1f} percent', f"100 * {s['appeals']} / {s['banned']}")
    p = 100 * a['overturns'] / a['banned']
    add('overturns as a share of banned accounts, 2026H1 (same six months, not the same accounts)', f'{p:.2f}', f'about {p:.1f} percent',
        f"100 * {a['overturns']} / {a['banned']}")
    t = sum(S[h]['banned'] for h in S)
    add('banned accounts, four half-years together', str(t), f'about {t / 1e6:.1f} million', ' + '.join(str(S[h]['banned']) for h in sorted(S)))
    t = sum(S[h]['appeals'] for h in S)
    add('appeals, four half-years together', str(t), f'about {round(t / 1e3)},000', ' + '.join(str(S[h]['appeals']) for h in sorted(S)))
    t = sum(S[h]['overturns'] for h in S)
    add('overturns, four half-years together', str(t), f'about {t:,}', ' + '.join(str(S[h]['overturns']) for h in sorted(S)))
    r = S['2025H1']['banned'] / S['2024H2']['banned']
    add('banned 2025H1 / banned 2024H2', f'{r:.3f}', f'about {r:.2f} times (a fall)', f"{S['2025H1']['banned']} / {S['2024H2']['banned']}")
    e3 = sum(S[h]['banned'] for h in S if h != '2026H1')
    add('banned 2026H1 / the three earlier half-years together', f'{a["banned"] / e3:.3f}', f'about {a["banned"] / e3:.1f} times; about three and a half times',
        f"{a['banned']} / ({' + '.join(str(S[h]['banned']) for h in sorted(S) if h != '2026H1')})")
    r = a['banned'] / sum(S[h]['banned'] for h in S)
    add('banned 2026H1 as a share of the four half-years', f'{100 * r:.2f}', f'about {100 * r:.0f} percent', f"100 * {a['banned']} / sum of the four")
    return out


def main():
    rows = compute(series())
    with open(os.path.join(ROOT, 'tables', 'counts.tsv'), 'w', encoding='utf-8') as f:
        f.write('measure\tvalue\tshown\tformula\n')
        for r in rows:
            f.write(f"{r['measure']}\t{r['value']}\t{r['shown']}\t{r['formula']}\n")
    print(len(rows), 'measures')


if __name__ == '__main__':
    main()
