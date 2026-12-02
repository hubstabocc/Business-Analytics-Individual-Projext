"""Phase B diagnostic: why does the original four-week sample (307) differ from
the spec-reconstructed sample (338)?

Page sequence is built from the full cleaned chart (mediatraffic_clean.csv,
1,194 pages), as the specification requires.
"""
import numpy as np
import pandas as pd

PANEL = "data/derived/analysis_panel.csv"
MT = "data/derived/mediatraffic_clean.csv"
KEYS = ["mt_artist", "mt_album"]
OUT = "verification/independent/outputs/12_phaseB_sample_diff.txt"

lines = []
def log(s=""):
    print(s)
    lines.append(str(s))

panel = pd.read_csv(PANEL, parse_dates=["chart_date", "reviewed"], low_memory=False)
mt = pd.read_csv(MT, parse_dates=["chart_date"], low_memory=False)
log(f"Panel rows: {len(panel)}; entities: {panel.groupby(KEYS).ngroups}")
log(f"Chart rows: {len(mt)}; pages: {mt.groupby(['year','week']).ngroups}")

# --- page table from full chart, ordered by (year, week) ---
pages = (mt[["year", "week", "chart_date"]]
         .drop_duplicates(["year", "week"])
         .sort_values(["year", "week"])
         .reset_index(drop=True))
pages["page_seq"] = np.arange(1, len(pages) + 1)
page_map = pages.set_index(["year", "week"])["page_seq"]
log(f"Pages: {len(pages)}; page_seq {pages.page_seq.min()}..{pages.page_seq.max()}")

# --- recorded-date grid audit ---
d = pages["chart_date"].to_numpy()
gaps = np.diff(d).astype("timedelta64[D]").astype(int)
bad = np.where(gaps != 7)[0]
log(f"\nPages where recorded-date gap != 7 days: {len(bad)}")
for i in bad:
    log(f"  page_seq {i+1}->{i+2}: {pages.chart_date.iloc[i].date()} -> "
        f"{pages.chart_date.iloc[i+1].date()} (gap {gaps[i]})")

# --- map panel pages to page_seq and compare with chart_week_index ---
panel["page_seq"] = [page_map.loc[(y, w)] for y, w in zip(panel["year"], panel["week"])]
pg = (panel[["year", "week", "chart_week_index", "page_seq"]]
      .drop_duplicates(["year", "week"]))
mism = pg[pg["chart_week_index"] != pg["page_seq"]]
log(f"\nPanel pages where chart_week_index != full-chart page_seq: {len(mism)}")
log(mism.sort_values("page_seq").head(30).to_string())
log("...")
log(mism.sort_values("page_seq").tail(10).to_string())

# ---------------------------------------------------------------- original 08
def first_k_consecutive(df, k, col):
    sub = df[df["appearance"] <= k]
    return sub.groupby(KEYS)[col].agg(
        lambda s: len(s) == k and bool(np.all(np.diff(np.sort(s.to_numpy())) == 1))
    )

def first_k_units(df, k):
    sub = df[df["appearance"] <= k]
    return sub.groupby(KEYS)["weekly_units"].agg(["count", "min"])

def build(sort_col, cons_col):
    p = panel.sort_values(KEYS + [sort_col]).reset_index(drop=True)
    p["appearance"] = p.groupby(KEYS, sort=False).cumcount() + 1
    first = p[p["appearance"] == 1].copy()
    first = first.rename(columns={"chart_date": "entry_chart_date",
                                  "weekly_units": "entry_units"})
    first["n_chart_rows"] = p.groupby(KEYS).size().reindex(first.set_index(KEYS).index).to_numpy()
    first = first.set_index(KEYS)
    ids = first.index[first["entry_units"].notna()]
    ids = ids[first.loc[ids, "n_chart_rows"] >= 4]
    cons = first_k_consecutive(p, 4, cons_col).reindex(ids).fillna(False).astype(bool)
    ids = ids[cons.to_numpy()]
    units = first_k_units(p, 4).reindex(ids)
    ok = (units["count"] == 4) & (units["min"] > 0)
    ids = ids[ok.to_numpy()]
    ids = ids[(first.loc[ids, "reviewed"] < first.loc[ids, "entry_chart_date"]).to_numpy()]
    return ids, first, p

orig_ids, orig_first, orig_p = build("chart_date", "chart_week_index")
log(f"\nORIGINAL-style four-week sample (sort chart_date, cons chart_week_index): {len(orig_ids)}")

spec_ids, spec_first, spec_p = build("page_seq", "page_seq")
log(f"SPEC-style four-week sample (sort page_seq, cons page_seq): {len(spec_ids)}")

extra = spec_ids.difference(orig_ids)
missing = orig_ids.difference(spec_ids)
log(f"\nIn spec but not original: {len(extra)}")
log(f"In original but not spec: {len(missing)}")

log("\n--- EXTRA albums (in spec sample, excluded by original) ---")
for key in sorted(extra):
    rows = orig_p[orig_p.set_index(KEYS).index == key].sort_values("chart_date")
    seqs = [page_map.loc[(y, w)] for y, w in zip(rows["year"], rows["week"])]
    log(f"{key}: rating={rows['rating'].iloc[0]:.1f} entry_year={rows['year'].iloc[0]} "
        f"n={len(rows)} cwi={list(rows['chart_week_index'].to_numpy())} "
        f"page_seq={seqs}")

log("\n--- MISSING albums (in original, not spec) ---")
for key in sorted(missing):
    rows = spec_p[spec_p.set_index(KEYS).index == key].sort_values("page_seq")
    log(f"{key}: rating={rows['rating'].iloc[0]:.1f} entry_year={rows['year'].iloc[0]} "
        f"n={len(rows)} page_seq={list(rows['page_seq'].to_numpy())}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"\nSaved {OUT}")
