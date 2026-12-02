"""Phase B: confirm the 31-album difference and its consequences.

Uses the Phase A week table (verification/independent/outputs/retention4_week.csv),
which is spec-consistent for all 338 albums, and refits the primary model:
  (a) on all 338, (b) after dropping the 31 albums the original excluded,
  (c) on the 31 excluded albums alone.
"""
import os
import sys
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import cluster_ols

PANEL = "data/derived/analysis_panel.csv"
MT = "data/derived/mediatraffic_clean.csv"
KEYS = ["mt_artist", "mt_album"]
OUT = "verification/independent/outputs/12_phaseB_consequences.txt"

lines = []
def log(s=""):
    print(s)
    lines.append(str(s))

panel = pd.read_csv(PANEL, parse_dates=["chart_date", "reviewed"], low_memory=False)
mt = pd.read_csv(MT, parse_dates=["chart_date"], low_memory=False)
pages = (mt[["year", "week", "chart_date"]].drop_duplicates(["year", "week"])
         .sort_values(["year", "week"]).reset_index(drop=True))
pages["page_seq"] = np.arange(1, len(pages) + 1)
page_map = pages.set_index(["year", "week"])["page_seq"]
anchor = pages.loc[pages.page_seq == 2, "chart_date"].iloc[0]
pages["true_date"] = anchor + pd.to_timedelta((pages.page_seq - 2) * 7, unit="D")
pages["date_used"] = np.where(pages["chart_date"] == pages["true_date"],
                              pages["chart_date"], pages["true_date"])
pages["date_used"] = pd.to_datetime(pages["date_used"])
panel["page_seq"] = [page_map.loc[(y, w)] for y, w in zip(panel["year"], panel["week"])]
panel["entry_true_date"] = panel["page_seq"].map(pages.set_index("page_seq")["date_used"])
MISDATED = pages.loc[pages["chart_date"] != pages["true_date"], "page_seq"].tolist()
log(f"Misdated pages (page_seq): {MISDATED}")

p = panel.sort_values(KEYS + ["page_seq"]).reset_index(drop=True)
p["appearance"] = p.groupby(KEYS, sort=False).cumcount() + 1
first = p[p["appearance"] == 1].set_index(KEYS)
first["n_chart_rows"] = p.groupby(KEYS).size().reindex(first.index).to_numpy()

def cons_ok(df, k, col):
    sub = df[df["appearance"] <= k]
    return sub.groupby(KEYS)[col].agg(
        lambda s: len(s) == k and bool(np.all(np.diff(np.sort(s.to_numpy())) == 1)))

ids = first.index[first["weekly_units"].notna()]
ids = ids[first.loc[ids, "n_chart_rows"] >= 4]
cons = cons_ok(p, 4, "page_seq").reindex(ids).fillna(False).astype(bool)
ids = ids[cons.to_numpy()]
spec_ids = ids[(first.loc[ids, "reviewed"] < first.loc[ids, "entry_true_date"]).to_numpy()]
log(f"Spec-style sample: {len(spec_ids)}")

# original-style
po = panel.sort_values(KEYS + ["chart_date"]).reset_index(drop=True)
po["appearance"] = po.groupby(KEYS, sort=False).cumcount() + 1
fo = po[po["appearance"] == 1].set_index(KEYS)
fo["n_chart_rows"] = po.groupby(KEYS).size().reindex(fo.index).to_numpy()
oid = fo.index[fo["weekly_units"].notna()]
oid = oid[fo.loc[oid, "n_chart_rows"] >= 4]
conso = cons_ok(po, 4, "chart_week_index").reindex(oid).fillna(False).astype(bool)
oid = oid[conso.to_numpy()]
orig_ids = oid[(fo.loc[oid, "reviewed"] < fo.loc[oid, "chart_date"]).to_numpy()]
log(f"Original-style sample: {len(orig_ids)}")
extra = set(spec_ids) - set(orig_ids)
log(f"Extra albums in spec not original: {len(extra)}")

# ---------------- primary model on the Phase A week table ----------------
d = pd.read_csv("verification/independent/outputs/retention4_week.csv")
d["entity"] = d["mt_artist"].astype(str) + " || " + d["mt_album"].astype(str)
d = d.sort_values(["entity", "t"]).reset_index(drop=True)
log(f"\nPhase A week table: N={len(d)}, albums={d.entity.nunique()}")

def make_cols(df, tmax=4):
    t = df["t"].to_numpy()
    cols, names = [], []
    for k in range(2, tmax + 1):
        cols.append((t == k).astype(float)); names.append(f"week{k}")
    for k in range(2, tmax + 1):
        cols.append(df["rating"].to_numpy(float) * (t == k)); names.append(f"score_x_week{k}")
    for k in range(2, tmax + 1):
        cols.append(df["era_top10"].to_numpy(float) * (t == k)); names.append(f"era_x_week{k}")
    for k in range(2, tmax + 1):
        cols.append(df["ln_s1"].to_numpy(float) * (t == k)); names.append(f"init_x_week{k}")
    return np.column_stack(cols), names

def demean_by_entity(arr, groups):
    s = pd.DataFrame(arr)
    s["__g"] = groups
    return (s - s.groupby("__g").transform("mean")).drop(columns="__g").to_numpy(float)

def fit(df):
    X, names = make_cols(df)
    y = df["ln_units"].to_numpy(float)
    g = df["entity"].to_numpy()
    yw = demean_by_entity(y.reshape(-1, 1), g).ravel()
    Xw = demean_by_entity(X, g)
    G = df["entity"].nunique()
    K = G + Xw.shape[1]
    res = cluster_ols(yw, Xw, g, df_t=G - 1, k_params=K)
    res["names"] = names
    return res

def show(label, res):
    i2 = res["names"].index("score_x_week2")
    i3 = res["names"].index("score_x_week3")
    i4 = res["names"].index("score_x_week4")
    log(f"\n{label}: N={res['N']}, G={res['G']}, K={res['K']}")
    for nm, i in [("score_w2", i2), ("score_w3", i3), ("score_w4", i4)]:
        log(f"  {nm}: beta={res['beta'][i]: .5f}  se={res['se'][i]:.5f}  "
            f"t={res['t'][i]: .3f}  p={res['p'][i]:.4f}")
    # joint
    R = np.zeros((3, len(res["beta"])))
    for r, i in enumerate([i2, i3, i4]):
        R[r, i] = 1.0
    Rb = R @ res["beta"]
    stat = float(Rb.T @ np.linalg.pinv(R @ res["cov"] @ R.T) @ Rb)
    log(f"  joint score x week: chi2(3)={stat:.4f}, p={stats.chi2.sf(stat,3):.4f}")

show("ALL 338 (spec sample)", fit(d))

drop_keys = set(extra)
d307 = d[~d.set_index(KEYS).index.isin(drop_keys)]
show("307 (drop the 31 original excluded)", fit(d307))

d31 = d[d.set_index(KEYS).index.isin(drop_keys)]
show("31 excluded albums only (descriptive)", fit(d31))

# entry page on misdated page for spec sample
log(f"\nSpec-sample albums whose entry page is misdated: "
    f"{int(first.loc[list(spec_ids),'page_seq'].isin(MISDATED).sum())}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"\nSaved {OUT}")
