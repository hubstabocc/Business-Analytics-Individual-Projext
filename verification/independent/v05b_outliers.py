"""Step 5b: inspect extreme retention observations in the four-week sample.

Descriptive only. Nothing is dropped. Reports the largest week-2 and week-4
retention indices, the week2_jump_ge2x albums, and the log-scale distribution.
"""

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import OUT, ensure_out

ensure_out()
lines = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


d = pd.read_csv(os.path.join(OUT, "retention4_week.csv"))
p("=" * 78)
p("EXTREME RETENTION OBSERVATIONS (descriptive, nothing dropped)")
p("=" * 78)

for t in (2, 3, 4):
    sub = d[d["t"] == t].copy()
    p(f"\n--- t={t}: retention index quantiles ---")
    qs = [0, 0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 1.0]
    p(sub["retention_index"].quantile(qs).round(2).to_string())
    p(f"max={sub['retention_index'].max():.1f}  n_ge_200={int((sub['retention_index']>=200).sum())}")

p("\n--- top 15 week-2 retention indices ---")
w2 = d[d["t"] == 2].nlargest(15, "retention_index")
p(w2[["mt_artist", "mt_album", "rating", "cat", "era", "units", "entry_units",
      "retention_index", "week2_jump_ge2x"]].to_string(index=False))

p("\n--- top 15 week-4 retention indices ---")
w4 = d[d["t"] == 4].nlargest(15, "retention_index")
p(w4[["mt_artist", "mt_album", "rating", "cat", "era", "units", "entry_units",
      "retention_index"]].to_string(index=False))

p("\n--- all week2_jump_ge2x albums in the four-week sample ---")
p(d[(d["t"] == 2) & (d["week2_jump_ge2x"])][
    ["mt_artist", "mt_album", "rating", "cat", "era", "units", "entry_units", "retention_index"]
].sort_values("retention_index", ascending=False).to_string(index=False))

p("\n--- log relative change quantiles ---")
for t in (2, 3, 4):
    sub = d[d["t"] == t]
    p(f"t={t}: " + ", ".join(f"q{int(q*100)}={sub['ln_rel'].quantile(q):.3f}"
                             for q in [0, 0.01, 0.05, 0.5, 0.95, 0.99, 1.0]))

p("\n--- albums with any rebound_gt50 ---")
reb = d[(d["t"] == 4) & (d["rebound_gt50"])]
p(reb[["mt_artist", "mt_album", "rating", "cat", "era"]].to_string(index=False))

p("\n--- entry units distribution (four-week sample) ---")
e = d[d["t"] == 1]["entry_units"]
p(e.describe().round(1).to_string())
p("min entry units:", e.min(), "| albums under 10,000:", int((e < 10000).sum()))

with open(os.path.join(OUT, "05b_outliers.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote", os.path.join(OUT, "05b_outliers.txt"))
