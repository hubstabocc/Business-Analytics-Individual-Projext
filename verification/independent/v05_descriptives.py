"""Step 5: descriptive summaries of the four-week retention sample.

Unadjusted descriptions only. No era or initial-scale adjustment here.
Writes outputs/05_descriptives.txt and outputs/05_trajectories.csv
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
p("DESCRIPTIVE SUMMARIES — four-week retention sample")
p("=" * 78)
p("\nrows:", len(d), "| albums:", d.groupby(['mt_artist', 'mt_album']).ngroups)

p("\n--- retention index by week (all albums) ---")
tab = d.groupby("t")["retention_index"].agg(
    n="size", mean="mean", sd="std", median="median",
    p25=lambda x: x.quantile(0.25), p75=lambda x: x.quantile(0.75))
tab["se"] = tab["sd"] / np.sqrt(tab["n"])
p(tab.round(3).to_string())

p("\n--- retention index by score category and week ---")
tab2 = d.groupby(["cat", "t"])["retention_index"].agg(n="size", mean="mean", sd="std", median="median")
tab2["se"] = tab2["sd"] / np.sqrt(tab2["n"])
p(tab2.round(3).to_string())

p("\n--- retention index by era and week ---")
tab3 = d.groupby(["era", "t"])["retention_index"].agg(n="size", mean="mean", sd="std", median="median")
tab3["se"] = tab3["sd"] / np.sqrt(tab3["n"])
p(tab3.round(3).to_string())

p("\n--- retention index by score category x era x week (mean) ---")
piv = d.pivot_table(index=["era", "cat"], columns="t", values="retention_index", aggfunc="mean")
p(piv.round(2).to_string())
p("\ncell sizes:")
p(d.pivot_table(index=["era", "cat"], columns="t", values="retention_index", aggfunc="size").to_string())

p("\n--- week-4 log change by score category ---")
w4 = d[d["t"] == 4].copy()
p(w4.groupby("cat")["ln_rel"].agg(n="size", mean="mean", sd="std", median="median").round(4).to_string())
p("\n--- week-4 log change by era ---")
p(w4.groupby("era")["ln_rel"].agg(n="size", mean="mean", sd="std", median="median").round(4).to_string())

# unadjusted correlations
p("\n--- unadjusted score vs week-4 log change ---")
p("Pearson r:", round(float(np.corrcoef(w4["rating"], w4["ln_rel"])[0, 1]), 4))
p("Spearman rho:", round(float(w4[["rating", "ln_rel"]].corr(method="spearman").iloc[0, 1]), 4))
p("n:", len(w4))

# LOWESS (deterministic)
from statsmodels.nonparametric.smoothers_lowess import lowess
x = w4["rating"].to_numpy(float)
y = w4["ln_rel"].to_numpy(float)
sm = lowess(y, x, frac=2 / 3, it=3, return_sorted=True)
p("\nLOWESS (frac=2/3, it=3) fitted values on a 0.5-point grid:")
grid = np.arange(np.floor(x.min() * 2) / 2, np.ceil(x.max() * 2) / 2 + 0.25, 0.5)
fit = np.interp(grid, sm[:, 0], sm[:, 1])
for g, f in zip(grid, fit):
    p(f"  rating={g:5.1f}  fitted_ln_rel={f: .4f}")

# entry-year composition
p("\n--- entry year composition of the four-week sample ---")
ent = d.groupby(["mt_artist", "mt_album"]).first()
p(ent.groupby(ent["entry_date_true"].astype(str).str[:4]).size().to_string())

# trajectory table for export
out = d.groupby(["era", "cat", "t"])["retention_index"].agg(
    n="size", mean="mean", sd="std", median="median").reset_index()
out["se"] = out["sd"] / np.sqrt(out["n"])
out.to_csv(os.path.join(OUT, "05_trajectories.csv"), index=False)
p("\nwrote", os.path.join(OUT, "05_trajectories.csv"))

with open(os.path.join(OUT, "05_descriptives.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote", os.path.join(OUT, "05_descriptives.txt"))
