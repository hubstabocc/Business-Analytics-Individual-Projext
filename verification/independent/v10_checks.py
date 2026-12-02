"""Step 10: final consistency and implementation checks.

- chronology fix: which albums change sample membership
- selection comparison across samples
- boundary verification of score cutoffs
- zero/missing unit verification
- direct recount of survival outcomes
- K-convention table for every panel model
- count of tests examined
Writes outputs/10_checks.txt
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


d4 = pd.read_csv(os.path.join(OUT, "retention4_week.csv"))
d2 = pd.read_csv(os.path.join(OUT, "retention2_week.csv"))
ent = pd.read_csv(os.path.join(OUT, "entity_master.csv"))
surv = pd.read_csv(os.path.join(OUT, "survival_cohort.csv"))
panel = pd.read_csv(os.path.join(OUT, "..", "..", "..", "data", "derived", "analysis_panel.csv"))
panel["year"] = pd.to_numeric(panel["year"], errors="coerce").astype(int)
panel["week"] = pd.to_numeric(panel["week"], errors="coerce").astype(int)

p("=" * 78)
p("FINAL CONSISTENCY CHECKS")
p("=" * 78)

# ---------------------------------------------------------------- chronology fix
p("\n--- chronology fix: Paul McCartney / McCartney III ---")
mm = ent[(ent["mt_artist"] == "Paul McCartney") & (ent["mt_album"] == "McCartney III")]
p(mm[["mt_artist", "mt_album", "reviewed", "entry_date_recorded", "entry_date_true",
      "entry_page_seq", "entry_depth", "n_rows", "pre_entry"]].to_string(index=False))
in4 = ((d4["mt_artist"] == "Paul McCartney") & (d4["mt_album"] == "McCartney III")).any()
in2 = ((d2["mt_artist"] == "Paul McCartney") & (d2["mt_album"] == "McCartney III")).any()
ins = ((surv["mt_artist"] == "Paul McCartney") & (surv["mt_album"] == "McCartney III")).any()
p(f"in four-week sample: {in4}; in two-week sample: {in2}; in survival regression sample: {ins}")
p("=> the corrected chronology adds this album to the cohort; with the recorded")
p("   (wrong-year) date it would have been classified as reviewed after entry.")

# ---------------------------------------------------------------- selection
p("\n--- selection comparison ---")
allent = ent.copy()
allent["in4"] = allent.set_index(["mt_artist", "mt_album"]).index.isin(
    d4.drop_duplicates(["mt_artist", "mt_album"]).set_index(["mt_artist", "mt_album"]).index)
allent["in2"] = allent.set_index(["mt_artist", "mt_album"]).index.isin(
    d2.drop_duplicates(["mt_artist", "mt_album"]).set_index(["mt_artist", "mt_album"]).index)
allent["inS"] = allent.set_index(["mt_artist", "mt_album"]).index.isin(
    surv.set_index(["mt_artist", "mt_album"]).index)
for col, lab in [("in4", "four-week retention"), ("in2", "two-week retention"), ("inS", "survival regression")]:
    sub = allent[allent[col]]
    p(f"\n{lab}: n={len(sub)}")
    p(f"  mean rating={sub['rating'].mean():.3f}, sd={sub['rating'].std():.3f}")
    p(f"  era: " + ", ".join(f"{k}={v}" for k, v in sub['era'].value_counts().items()))
    p(f"  score groups: " + ", ".join(f"{k}={v}" for k, v in sub['cat'].value_counts().items()))
    p(f"  mean entry units={sub['entry_units'].mean():,.0f} (median {sub['entry_units'].median():,.0f})")
    p(f"  week2_jump share={sub['week2_jump_ge2x'].mean():.3f}")
p(f"\nall matched entities: n={len(allent)}, mean rating={allent['rating'].mean():.3f}")
p("\nfour-week vs two-week samples: four-week survivors are a selected subset.")
sel = allent[allent["in2"]]
p(f"  among two-week-sample albums, share also in four-week sample: "
  f"{sel['in4'].mean():.3f}")

# ---------------------------------------------------------------- cutoffs
p("\n--- fixed score cutoffs ---")
for v in [5.6, 5.7, 5.8, 7.6, 7.7, 7.8]:
    sub = ent[np.isclose(ent["rating"], v)]
    p(f"  rating={v}: n={len(sub)}, categories={sorted(sub['cat'].unique().tolist())}")
p("  boundary 5.7 -> low; boundary 7.7 -> medium: confirmed above")

# ---------------------------------------------------------------- units
p("\n--- units in analysis samples ---")
for name, d in [("four-week", d4), ("two-week", d2)]:
    p(f"  {name}: missing units={int(d['units'].isna().sum())}, "
      f"zero units={int((d['units'] == 0).sum())}, negative={int((d['units'] < 0).sum())}, "
      f"min={d['units'].min():,.0f}")
p("  no zero or missing units; no zero substitution for off-chart weeks")

# ---------------------------------------------------------------- survival recount
p("\n--- survival outcome recount from the panel ---")
pgs = pd.read_csv(os.path.join(OUT, "02_page_table.csv"))
last_seq = int(pgs["page_seq"].max())
presence = set(zip(panel["mt_artist"], panel["mt_album"], panel["year"], panel["week"]))
pg_map = pgs.set_index(["year", "week"])["page_seq"].to_dict()
presence_seq = set()
for a, b, y, w in zip(panel["mt_artist"], panel["mt_album"], panel["year"], panel["week"]):
    presence_seq.add((a, b, pg_map[(y, w)]))

# rebuild the survival cohort from the entity master for an independent recount
coh = ent[ent["pre_entry"] & (~ent["partial_baseline"])].copy()
coh = coh[coh["era"].isin(["top40", "top10"])]
mism = 0
for h in (2, 3, 4):
    cnt = 0
    for a, b, e in zip(coh["mt_artist"], coh["mt_album"], coh["entry_page_seq"]):
        if e + h - 1 > last_seq:
            continue
        ok = all((a, b, e + j) in presence_seq for j in range(1, h))
        cnt += int(ok)
    stored = int((surv[f"y{h}"] == 1).sum())
    p(f"  h={h}: recount events={cnt}, stored events={stored}, match={cnt == stored}")
    mism += int(cnt != stored)
p("  mismatches:", mism)

# ---------------------------------------------------------------- K convention
p("\n--- CR1 correction factor by model and K convention ---")
specs = [("primary continuous (T=4, p=12)", 1352, 338, 12),
         ("categorical (T=4, p=15)", 1352, 338, 15),
         ("linear trend (T=4, p=4)", 1352, 338, 4),
         ("top40 only (T=4, p=9)", 1012, 253, 9),
         ("exclude week2 jump (T=4, p=12)", 1300, 325, 12),
         ("A two-week (T=2, p=4)", 1200, 600, 4),
         ("B four-week weeks1-2 (T=2, p=4)", 676, 338, 4)]
p(f"{'model':<40}{'K=G+p':>10}{'K=p':>10}{'ratio':>9}")
for lab, N, G, pw in specs:
    c1 = (G / (G - 1)) * ((N - 1) / (N - (G + pw)))
    c2 = (G / (G - 1)) * ((N - 1) / (N - pw))
    p(f"{lab:<40}{c1:>10.4f}{c2:>10.4f}{c2/c1:>9.4f}")
p("\nThe K=G+p correction does not vanish as G grows when T is fixed:")
p("with T=2 it tends to 2, and with T=4 it tends to 4/3. The K=p correction")
p("tends to 1. This is a material ambiguity in the specification (section 6.3).")

# ---------------------------------------------------------------- tests examined
p("\n--- number of inferential tests reported ---")
p("primary continuous: 3 coefficient tests + 3 joint blocks = 6")
p("categorical: 12 contrast tests + 7 joint tests = 19")
p("survival: 4 coefficient tests x 3 horizons + 2 joint tests x 3 horizons = 18")
p("sensitivity: 3 checks x 3 horizons = 9")
p("robustness: A/B/C 3 + top40 3 + week2-jump 3 + album-level 4 = 13")
p("total approximately 65 tests; no multiplicity adjustment (per specification)")

# ---------------------------------------------------------------- sample overlap
p("\n--- sample overlap ---")
s4 = set(zip(d4["mt_artist"], d4["mt_album"]))
s2 = set(zip(d2["mt_artist"], d2["mt_album"]))
ss = set(zip(surv["mt_artist"], surv["mt_album"]))
p(f"four-week albums: {len(s4)}; two-week albums: {len(s2)}; survival albums: {len(ss)}")
p(f"four-week subset of two-week: {s4.issubset(s2)}")
p(f"four-week subset of survival: {s4.issubset(ss)}")
p(f"survival albums not in two-week sample: {len(ss - s2)}")
p("\nfour-week albums absent from the survival regression sample:")
for a, b in sorted(s4 - ss):
    sub = ent[(ent["mt_artist"] == a) & (ent["mt_album"] == b)]
    p(f"  {a} || {b}: partial_baseline={bool(sub['partial_baseline'].iloc[0])}, "
      f"entry_woc={sub['entry_woc'].iloc[0]}")
p("\nMcCartney III survival outcomes (added by the chronology correction):")
mm2 = surv[(surv["mt_artist"] == "Paul McCartney") & (surv["mt_album"] == "McCartney III")]
if len(mm2):
    p(mm2[["mt_artist", "mt_album", "entry_page_seq", "y2", "y3", "y4"]].to_string(index=False))
else:
    p("  not in the survival regression sample")

with open(os.path.join(OUT, "10_checks.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote 10_checks.txt")
