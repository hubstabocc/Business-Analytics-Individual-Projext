"""Step 4: reconstruct retention samples, survival cohort, and data-quality flags.

Everything is rebuilt from analysis_panel.csv and the page table in
outputs/02_page_table.csv (built from mediatraffic_clean.csv). Precomputed
date-based columns in the panel are never used.

Writes:
  outputs/04_samples.txt
  outputs/retention4_week.csv
  outputs/retention2_week.csv
  outputs/survival_cohort.csv
  outputs/entity_master.csv
"""

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import PANEL, OUT, ensure_out, read_csv_safe, era_from_depth, score_category

ensure_out()
lines = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


# ---------------------------------------------------------------- load
panel = read_csv_safe(PANEL)
pages = pd.read_csv(os.path.join(OUT, "02_page_table.csv"))
pages["date_true"] = pd.to_datetime(pages["date_true"])

panel["year"] = pd.to_numeric(panel["year"], errors="coerce").astype(int)
panel["week"] = pd.to_numeric(panel["week"], errors="coerce").astype(int)
panel["rank"] = pd.to_numeric(panel["rank"], errors="coerce")
panel["wu"] = pd.to_numeric(panel["weekly_units"], errors="coerce")
panel["woc"] = pd.to_numeric(panel["weeks_on_chart"], errors="coerce")
panel["rating"] = pd.to_numeric(panel["rating"], errors="coerce")
panel["reviewed"] = pd.to_datetime(panel["reviewed"].astype("string"), errors="coerce")

pg = pages[["year", "week", "page_seq", "depth", "date_true", "date", "date_reconstructed"]]
panel = panel.merge(pg, on=["year", "week"], how="left", validate="many_to_one")
assert panel["page_seq"].notna().all()

panel = panel.sort_values(["mt_artist", "mt_album", "page_seq"], kind="mergesort").reset_index(drop=True)
panel["t_in_entity"] = panel.groupby(["mt_artist", "mt_album"]).cumcount() + 1

p("=" * 78)
p("SAMPLE CONSTRUCTION")
p("=" * 78)
p("\npanel rows:", len(panel))
p("unique entities:", panel.groupby(['mt_artist', 'mt_album']).ngroups)
p("page table rows:", len(pages), "| last page_seq:", pages['page_seq'].max())

# ---------------------------------------------------------------- entity master
g = panel.groupby(["mt_artist", "mt_album"], sort=False)
ent = g.agg(
    n_rows=("page_seq", "size"),
    first_page_seq=("page_seq", "min"),
    rating=("rating", "first"),
    reviewed=("reviewed", "first"),
).reset_index()

# entry row = row with the smallest page_seq
entry = panel.loc[panel.groupby(["mt_artist", "mt_album"])["page_seq"].idxmin()].copy()
entry = entry.rename(columns={"page_seq": "entry_page_seq", "depth": "entry_depth",
                              "date_true": "entry_date_true", "date": "entry_date_recorded",
                              "wu": "entry_units", "woc": "entry_woc",
                              "rank": "entry_rank"})
entry = entry[["mt_artist", "mt_album", "entry_page_seq", "entry_depth", "entry_date_true",
               "entry_date_recorded", "entry_units", "entry_woc", "entry_rank"]]
ent = ent.merge(entry, on=["mt_artist", "mt_album"], how="left", validate="one_to_one")

ent["era"] = ent["entry_depth"].map(era_from_depth)
ent["cat"] = score_category(ent["rating"])
ent["days_review_to_entry"] = (ent["entry_date_true"] - ent["reviewed"]).dt.days
ent["pre_entry"] = ent["reviewed"] < ent["entry_date_true"]
ent["partial_baseline"] = ent["entry_woc"] > 1

# diagnostic: would the recorded (corrupted) entry date change the decision?
ent["pre_entry_recorded_date"] = ent["reviewed"] < ent["entry_date_recorded"]
flip = ent[ent["pre_entry"] != ent["pre_entry_recorded_date"]]
p("\nentities whose pre-entry decision changes if the recorded (not reconstructed) entry date is used:",
  len(flip))
if len(flip):
    p(flip[["mt_artist", "mt_album", "reviewed", "entry_date_recorded", "entry_date_true"]].to_string(index=False))

# ---------------------------------------------------------------- flags
# week-2 jump: second appearance units >= 2x first appearance units
panel["wu_lag1"] = panel.groupby(["mt_artist", "mt_album"])["wu"].shift(1)
panel["seq_lag1"] = panel.groupby(["mt_artist", "mt_album"])["page_seq"].shift(1)
panel["wu_t1"] = panel.groupby(["mt_artist", "mt_album"])["wu"].transform("first")
panel["seq_t1"] = panel.groupby(["mt_artist", "mt_album"])["page_seq"].transform("first")

w2 = panel[panel["t_in_entity"] == 2][["mt_artist", "mt_album", "wu", "wu_t1", "seq_lag1", "seq_t1"]].copy()
w2["week2_jump_ge2x"] = w2["wu"] >= 2.0 * w2["wu_t1"]
ent = ent.merge(w2[["mt_artist", "mt_album", "week2_jump_ge2x"]],
                on=["mt_artist", "mt_album"], how="left")

# rebound > 50 index points, on consecutive page pairs only
panel["R"] = 100.0 * panel["wu"] / panel["wu_t1"]
panel["R_lag1"] = panel.groupby(["mt_artist", "mt_album"])["R"].shift(1)
panel["consec"] = (panel["page_seq"] - panel["seq_lag1"]) == 1
panel["dR_consec"] = np.where(panel["consec"], panel["R"] - panel["R_lag1"], np.nan)
reb = panel.groupby(["mt_artist", "mt_album"])["dR_consec"].max().rename("max_dR")
ent = ent.merge(reb, on=["mt_artist", "mt_album"], how="left")
ent["rebound_gt50"] = ent["max_dR"] > 50

for c in ["week2_jump_ge2x", "rebound_gt50"]:
    ent[c] = ent[c].fillna(False).astype(bool)
ent["flag_any"] = ent[["week2_jump_ge2x", "partial_baseline", "rebound_gt50"]].any(axis=1)

p("\ndata-quality flags (entities, N=%d):" % len(ent))
p("  week2_jump_ge2x:", int(ent["week2_jump_ge2x"].sum()))
p("  partial_baseline:", int(ent["partial_baseline"].sum()))
p("  rebound_gt50:", int(ent["rebound_gt50"].sum()))
p("  flag_any:", int(ent["flag_any"].sum()))
p("  entities with <2 appearances (flag undefined, treated False):",
  int((ent["n_rows"] < 2).sum()))

# ---------------------------------------------------------------- retention builder
def build_retention(horizon: int, label: str):
    p("\n" + "-" * 78)
    p(f"RETENTION SAMPLE: {label} (horizon={horizon})")
    p("-" * 78)
    n0 = len(ent)
    p(f"step 0  matched entities: {n0} at risk")

    # step 1: entry-week units present
    keep = ent["entry_units"].notna()
    p(f"step 1  entry-week units present: {int(keep.sum())} remain, "
      f"{int((~keep).sum())} excluded (entry row has no published units)")
    s = ent[keep].copy()

    # step 2: at least `horizon` appearances
    keep = s["n_rows"] >= horizon
    p(f"step 2  >= {horizon} chart appearances: {int(keep.sum())} remain, "
      f"{int((~keep).sum())} excluded (fewer than {horizon} appearances)")
    s = s[keep].copy()

    # step 3: first `horizon` appearances consecutive
    # build first-horizon page sequence per entity
    firsth = (panel[panel["t_in_entity"] <= horizon]
              .groupby(["mt_artist", "mt_album"])["page_seq"]
              .agg(lambda x: tuple(sorted(x))))
    s = s.merge(firsth.rename("firsth_seq"), left_on=["mt_artist", "mt_album"], right_index=True, how="left")
    s["consecutive"] = s["firsth_seq"].map(
        lambda t: len(t) == horizon and all(t[i + 1] - t[i] == 1 for i in range(len(t) - 1)))
    keep = s["consecutive"]
    p(f"step 3  first {horizon} appearances consecutive: {int(keep.sum())} remain, "
      f"{int((~keep).sum())} excluded (a gap in the first {horizon} appearances)")
    s = s[keep].copy()

    # step 4: positive units in all `horizon` weeks
    firstw = (panel[panel["t_in_entity"] <= horizon]
              .pivot_table(index=["mt_artist", "mt_album"], columns="t_in_entity",
                           values="wu", aggfunc="first"))
    firstw.columns = [f"wu_t{int(c)}" for c in firstw.columns]
    s = s.merge(firstw, left_on=["mt_artist", "mt_album"], right_index=True, how="left")
    ucols = [f"wu_t{k}" for k in range(1, horizon + 1)]
    pos = s[ucols].notna().all(axis=1) & (s[ucols] > 0).all(axis=1)
    p(f"step 4  positive units in all {horizon} weeks: {int(pos.sum())} remain, "
      f"{int((~pos).sum())} excluded (missing or non-positive units)")
    s = s[pos].copy()

    # step 5: review strictly before true entry date
    keep = s["pre_entry"]
    p(f"step 5  review strictly before true entry date: {int(keep.sum())} remain, "
      f"{int((~keep).sum())} excluded (review on/after entry)")
    s = s[keep].copy()

    p(f"FINAL {label}: {len(s)} albums")
    p("  era distribution:")
    p("  " + s["era"].value_counts().to_string().replace("\n", "\n  "))
    p("  score category distribution:")
    p("  " + s["cat"].value_counts().to_string().replace("\n", "\n  "))
    p("  flagged albums retained: week2_jump=%d partial_baseline=%d rebound=%d any=%d"
      % (int(s["week2_jump_ge2x"].sum()), int(s["partial_baseline"].sum()),
         int(s["rebound_gt50"].sum()), int(s["flag_any"].sum())))
    return s


r4 = build_retention(4, "four-week")
r2 = build_retention(2, "two-week")

# top20 in retention?
p("\ntop20 entries in the four-week sample:", int((r4["era"] == "top20").sum()))
p(r4.loc[r4["era"] == "top20", ["mt_artist", "mt_album", "rating", "entry_depth"]].to_string(index=False))
p("top20 entries in the two-week sample:", int((r2["era"] == "top20").sum()))

# ---------------------------------------------------------------- long files
def make_long(sample: pd.DataFrame, horizon: int) -> pd.DataFrame:
    keys = sample[["mt_artist", "mt_album", "rating", "cat", "era", "entry_depth",
                   "entry_page_seq", "entry_date_true", "reviewed", "entry_units",
                   "week2_jump_ge2x", "partial_baseline", "rebound_gt50", "flag_any",
                   "days_review_to_entry", "n_rows"]].copy()
    rows = []
    for k in range(1, horizon + 1):
        cols = [f"wu_t{j}" for j in range(1, horizon + 1)]
        d = sample[["mt_artist", "mt_album"] + cols].copy()
        d["t"] = k
        d["units"] = d[f"wu_t{k}"]
        rows.append(d[["mt_artist", "mt_album", "t", "units"]])
    long = pd.concat(rows, ignore_index=True)
    long = long.merge(keys, on=["mt_artist", "mt_album"], how="left", validate="many_to_one")
    long["ln_units"] = np.log(long["units"])
    long["ln_s1"] = np.log(long["entry_units"])
    long["ln_rel"] = long["ln_units"] - long["ln_s1"]
    long["retention_index"] = 100.0 * long["units"] / long["entry_units"]
    long["era_top10"] = (long["era"] == "top10").astype(int)
    long["low"] = (long["cat"] == "low").astype(int)
    long["high"] = (long["cat"] == "high").astype(int)
    long = long.sort_values(["mt_artist", "mt_album", "t"]).reset_index(drop=True)
    return long


long4 = make_long(r4, 4)
long2 = make_long(r2, 2)
long4.to_csv(os.path.join(OUT, "retention4_week.csv"), index=False)
long2.to_csv(os.path.join(OUT, "retention2_week.csv"), index=False)
p("\nwrote retention4_week.csv rows=%d entities=%d" % (len(long4), long4.groupby(['mt_artist','mt_album']).ngroups))
p("wrote retention2_week.csv rows=%d entities=%d" % (len(long2), long2.groupby(['mt_artist','mt_album']).ngroups))

# ---------------------------------------------------------------- survival cohort
p("\n" + "=" * 78)
p("CHART-SURVIVAL COHORT")
p("=" * 78)

last_seq = int(pages["page_seq"].max())
p("last available page_seq:", last_seq)

coh = ent.copy()
n0 = len(coh)
p(f"step 0  all matched entities: {n0}")
keep = coh["pre_entry"]
p(f"step 1  review strictly before true entry date: {int(keep.sum())} remain, "
  f"{int((~keep).sum())} excluded")
coh = coh[keep].copy()

keep = coh["entry_woc"] == 1
p(f"step 2  genuine new entries (weeks_on_chart == 1 at entry): {int(keep.sum())} remain, "
  f"{int((~keep).sum())} excluded (partial baseline or entry weeks not equal to 1)")
p(f"        equivalence check: entries with woc==1 = {int((coh['entry_woc'] == 1).sum())}; "
  f"non-partial-baseline entries = {int((~coh['partial_baseline']).sum())}")
coh = coh[keep].copy()

p("\nentry-depth distribution in the risk set:")
p(coh["era"].value_counts().to_string())

# outcomes
presence = set(zip(panel["mt_artist"], panel["mt_album"], panel["page_seq"]))
for h in (2, 3, 4):
    target = coh["entry_page_seq"] + h - 1
    coh[f"censored_h{h}"] = target > last_seq
    present = [all((a, b, e + j) in presence for j in range(1, h))
               for a, b, e in zip(coh["mt_artist"], coh["mt_album"], coh["entry_page_seq"])]
    coh[f"y{h}"] = np.where(coh[f"censored_h{h}"], np.nan, np.array(present, dtype=float))

p("\noutcomes by horizon (risk set = top40 + top10 + top20, before depth restriction):")
for h in (2, 3, 4):
    c = coh[f"censored_h{h}"]
    y = coh[f"y{h}"]
    p(f"  h={h}: at risk={len(coh)} censored={int(c.sum())} events={int((y == 1).sum())} "
      f"non-events={int((y == 0).sum())}")

reg = coh[coh["era"].isin(["top40", "top10"])].copy()
p("\nstep 3  regression sample (top40/top10 only): %d remain, %d top20 excluded"
  % (len(reg), int((coh["era"] == "top20").sum())))
p("top20 outcomes (descriptive only):")
for h in (2, 3, 4):
    sub = coh[coh["era"] == "top20"]
    p(f"  h={h}: n={len(sub)} events={int((sub[f'y{h}'] == 1).sum())} "
      f"non-events={int((sub[f'y{h}'] == 0).sum())} censored={int(sub[f'censored_h{h}'].sum())}")

p("\nregression sample outcomes by horizon:")
for h in (2, 3, 4):
    y = reg[f"y{h}"]
    p(f"  h={h}: N={int(y.notna().sum())} events={int((y == 1).sum())} "
      f"non-events={int((y == 0).sum())} censored={int(reg[f'censored_h{h}'].sum())}")
    p(f"       era: top40 N={int(((reg['era']=='top40') & y.notna()).sum())} "
      f"top10 N={int(((reg['era']=='top10') & y.notna()).sum())}")

p("\nscore category counts in regression sample:")
p(reg["cat"].value_counts().to_string())
p("\nrating range in regression sample:", reg["rating"].min(), reg["rating"].max())
p("days review-to-entry: min=%s median=%s max=%s"
  % (reg["days_review_to_entry"].min(), reg["days_review_to_entry"].median(),
     reg["days_review_to_entry"].max()))
p("entries with gap > 365 days:", int((reg["days_review_to_entry"] > 365).sum()))
p("entries in 2004:", int((reg["entry_page_seq"] < 54).sum()))

reg.to_csv(os.path.join(OUT, "survival_cohort.csv"), index=False)
ent.to_csv(os.path.join(OUT, "entity_master.csv"), index=False)
p("\nwrote survival_cohort.csv rows=%d" % len(reg))
p("wrote entity_master.csv rows=%d" % len(ent))

with open(os.path.join(OUT, "04_samples.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote", os.path.join(OUT, "04_samples.txt"))
