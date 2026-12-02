"""Step 11: feasibility counts for the Stage 0 retrospective memo.

Reconstructed only from the approved panel and the reconstructed page dates.
This quantifies why a before/after-review design would have had little usable
pre-review chart data, and how large the revised population is.

Writes outputs/11_feasibility.txt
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


panel = pd.read_csv(os.path.join(OUT, "..", "..", "..", "data", "derived", "analysis_panel.csv"))
pages = pd.read_csv(os.path.join(OUT, "02_page_table.csv"))
pages["date_true"] = pd.to_datetime(pages["date_true"])
panel["year"] = pd.to_numeric(panel["year"], errors="coerce").astype(int)
panel["week"] = pd.to_numeric(panel["week"], errors="coerce").astype(int)
panel["reviewed"] = pd.to_datetime(panel["reviewed"].astype("string"), errors="coerce")
panel = panel.merge(pages[["year", "week", "page_seq", "date_true", "depth"]],
                    on=["year", "week"], how="left", validate="many_to_one")

p("=" * 78)
p("FEASIBILITY COUNTS FOR THE STAGE 0 MEMO")
p("=" * 78)
p("Source: approved analysis_panel.csv + reconstructed page dates.")

g = panel.groupby(["mt_artist", "mt_album"])
ent = g.agg(n_rows=("page_seq", "size"),
            reviewed=("reviewed", "first"),
            first_date=("date_true", "min"),
            last_date=("date_true", "max")).reset_index()

# pre/post review appearances
panel["pre_review"] = panel["date_true"] < panel["reviewed"]
panel["post_review"] = panel["date_true"] >= panel["reviewed"]
pre = panel.groupby(["mt_artist", "mt_album"])["pre_review"].sum().rename("n_pre")
post = panel.groupby(["mt_artist", "mt_album"])["post_review"].sum().rename("n_post")
ent = ent.merge(pre, on=["mt_artist", "mt_album"]).merge(post, on=["mt_artist", "mt_album"])

n = len(ent)
p(f"\nmatched entities: {n}")
p(f"entities with >=1 chart week before the review date: {int((ent['n_pre'] >= 1).sum())} "
  f"({100*(ent['n_pre'] >= 1).mean():.1f}%)")
p(f"entities with >=2 chart weeks before the review date: {int((ent['n_pre'] >= 2).sum())} "
  f"({100*(ent['n_pre'] >= 2).mean():.1f}%)")
p(f"entities with >=4 chart weeks before the review date: {int((ent['n_pre'] >= 4).sum())} "
  f"({100*(ent['n_pre'] >= 4).mean():.1f}%)")
p(f"entities whose review precedes their first chart week: {int((ent['n_pre'] == 0).sum())} "
  f"({100*(ent['n_pre'] == 0).mean():.1f}%)")

p("\nbalanced before/after window (>=x weeks before and >=x weeks after):")
for x in (1, 2, 4):
    m = (ent["n_pre"] >= x) & (ent["n_post"] >= x)
    p(f"  >= {x} before and >= {x} after: {int(m.sum())} entities")

p("\nstricter: >=4 consecutive chart weeks before the review date")
# consecutive pre-review run ending before the review
def max_consecutive_pre(sub):
    sub = sub.sort_values("page_seq")
    seq = sub.loc[sub["pre_review"], "page_seq"].to_numpy()
    if len(seq) == 0:
        return 0
    best = cur = 1
    for i in range(1, len(seq)):
        if seq[i] - seq[i - 1] == 1:
            cur += 1
            best = max(best, cur)
        else:
            cur = 1
    return best

runs = panel.groupby(["mt_artist", "mt_album"]).apply(max_consecutive_pre, include_groups=False).rename("max_pre_run")
ent = ent.merge(runs, on=["mt_artist", "mt_album"])
p(f"  entities with >=4 consecutive pre-review weeks: {int((ent['max_pre_run'] >= 4).sum())}")
p(f"  entities with >=2 consecutive pre-review weeks: {int((ent['max_pre_run'] >= 2).sum())}")

p("\nrevised-design population:")
ent["pre_entry"] = ent["reviewed"] < ent["first_date"]
p(f"  pre-entry reviews: {int(ent['pre_entry'].sum())} ({100*ent['pre_entry'].mean():.1f}%)")
p(f"  entities with >=4 chart appearances: {int((ent['n_rows'] >= 4).sum())}")
p(f"  entities with >=2 chart appearances: {int((ent['n_rows'] >= 2).sum())}")

p("\nInterpretation: for the large majority of matched albums the review precedes")
p("the first chart week, so a before/after design has no pre-review chart window.")
p("A balanced before/after window is available for only a small minority, and")
p("those albums are precisely the ones already charting when reviewed.")

with open(os.path.join(OUT, "11_feasibility.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote 11_feasibility.txt")
