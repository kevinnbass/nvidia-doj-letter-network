#!/usr/bin/env python3
"""count_all.py: every count of this entry, from the official prints in pages/, by OVERLAP_RULE.md (unchanged).
  python3 -I -B build/count_all.py --out <folder>
1. build/count.py (the published entry SL4's count): New York's law (S8828, Article 44-B) and Illinois' law (Public Act 104-0538),
   with the controls (SB 53 against itself and shuffled; the federal S. 5856).            -> <out>/ny_il/
2. build/count_states.py (the entry SL5's count): Massachusetts S. 2630, Utah H.B. 286 (first substitute), Tennessee SB 2171.
                                                                                           -> <out>/states/
3. build/count_listed.py (the record B3 first count): New Jersey A5864, Nebraska LB 1083, Michigan HB 4668, Colorado HB25-1212,
   New York A3283-C, Massachusetts S.3228 (Section 164), California AB 1864.               -> <out>/listed/
Needs poppler-utils (pdftotext)."""
import argparse, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); a = ap.parse_args()
out = os.path.abspath(a.out)
py = lambda *x: subprocess.run([sys.executable, '-I', '-B', *x], check=True, stdout=subprocess.DEVNULL)
py(os.path.join(HERE, 'count.py'), '--out', os.path.join(out, 'ny_il'))
py(os.path.join(HERE, 'count_states.py'), '--out', os.path.join(out, 'states'))
py(os.path.join(HERE, 'count_listed.py'), '--out', os.path.join(out, 'listed'), '--s2630-units', os.path.join(out, 'states', 'units_MA_S2630.tsv'))
print('counts written:', out)
