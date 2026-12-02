"""Phase B diagnostic: two-week sample non-nesting.

The four-week original sample is a strict subset of the spec sample (307 of 338).
The two-week samples are NOT nested: 29 spec-only albums and 1 original-only
album (Juice WRLD, Fighting Demons). This script isolates the mechanism for the
original-only album and lists the page sequences that drive the 29 spec-only
exclusions, using only the approved panel and cleaned chart.
"""
import numpy as np
import pandas as pd

PANEL = "data/derived/analysis_panel.csv"
MT = "data/derived/mediatraffic_clean.csv"
KEYS = ["mt_artist", "mt_album"]
OUT = "verification/independent/outputs/12_phaseB_twoweek.txt"

lines = []
def log(s=""):
    print(s)
    lines.append(str(s))

panel = pd.read_csv(PANEL, parse_dates=["chart_date", "reviewed"], low_memory=False)
mt = pd.read_csv(MT, parse_dates=["chart_date"], low_memory=False)

pages = (mt[["year", "week", "chart_date"]].drop_duplicates(["year", "week"])
         .sort_values(["year", "week"]).reset_index(drop=True))
pages["page_seq"] = np.arange(1, len(pages) + 1)
pm = pages.set_index(["year", "week"])["page_seq"]
panel["page_seq"] = [pm.loc[(y, w)] for y, w in zip(panel["year"], panel["week"])]

def cons(df, k, col):
    sub = df[df["appearance"] <= k]
    return sub.groupby(KEYS)[col].agg(
        lambda s: len(s) == k and bool(np.all(np.diff(np.sort(s.to_numpy())) == 1)))

def build(k, sort_col, cons_col):
    p = panel.sort_values(KEYS + [sort_col]).reset_index(drop=True)
    p["appearance"] = p.groupby(KEYS, sort=False).cumcount() + 1
    f = p[p["appearance"] == 1].set_index(KEYS)
    f["n"] = p.groupby(KEYS).size().reindex(f.index).to_numpy()
    ids = f.index[f["weekly_units"].notna()]
    ids = ids[f.loc[ids, "n"] >= k]
    ids = ids[cons(p, k, cons_col).reindex(ids).fillna(False).astype(bool).to_numpy()]
    ids = ids[(f.loc[ids, "reviewed"] < f.loc[ids, "chart_date"]).to_numpy()]
    return set(ids), f, p

spec2, specf, specp = build(2, "page_seq", "page_seq")
orig2, origf, origp = build(2, "chart_date", "chart_week_index")
log(f"Two-week spec={len(spec2)} original={len(orig2)}")
extra = spec2 - orig2
missing = orig2 - spec2
log(f"spec-only={len(extra)} original-only={len(missing)}")

def show(key, p):
    rows = p[p.set_index(KEYS).index == key].copy()
    rows["page_seq"] = [pm.loc[(y, w)] for y, w in zip(rows["year"], rows["week"])]
    # order by the construction's own appearance (already in p order)
    log(f"\n{key}: rating={rows['rating'].iloc[0]:.1f} reviewed={rows['reviewed'].iloc[0].date()}")
    log(rows[["year", "week", "page_seq", "chart_date", "chart_week_index",
              "rank", "weekly_units"]].head(8).to_string(index=False))

log("\n=== ORIGINAL-ONLY ALBUM (excluded by spec construction) ===")
for key in sorted(missing):
    show(key, origp)
    # also show the spec-side ordering
    log("-- same album ordered by page_seq --")
    show(key, specp)

log("\n=== SPEC-ONLY ALBUMS (excluded by original construction) ===")
for key in sorted(extra):
    rows = specp[specp.set_index(KEYS).index == key].copy()
    rows["page_seq"] = [pm.loc[(y, w)] for y, w in zip(rows["year"], rows["week"])]
    seq = list(rows["page_seq"].to_numpy()[:6])
    cwi = list(rows["chart_week_index"].to_numpy()[:6])
    log(f"{key}: rating={rows['rating'].iloc[0]:.1f} "
        f"page_seq[:6]={seq} cwi[:6]={cwi}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"\nSaved {OUT}")
