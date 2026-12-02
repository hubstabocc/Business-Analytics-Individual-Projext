"""Phase B: corrected joint tests and two-week sample differences."""
import os
import sys
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import cluster_ols

KEYS = ["mt_artist", "mt_album"]
OUT = "verification/independent/outputs/12_phaseB_checks.txt"
lines = []
def log(s=""):
    print(s)
    lines.append(str(s))

# ---- rebuild spec/original samples (same as v14) ----
def build_samples(k):
    panel = pd.read_csv("data/derived/analysis_panel.csv",
                        parse_dates=["chart_date", "reviewed"], low_memory=False)
    mt = pd.read_csv("data/derived/mediatraffic_clean.csv",
                     parse_dates=["chart_date"], low_memory=False)
    pages = (mt[["year", "week", "chart_date"]].drop_duplicates(["year", "week"])
             .sort_values(["year", "week"]).reset_index(drop=True))
    pages["page_seq"] = np.arange(1, len(pages) + 1)
    pm = pages.set_index(["year", "week"])["page_seq"]
    anchor = pages.loc[pages.page_seq == 2, "chart_date"].iloc[0]
    pages["true_date"] = anchor + pd.to_timedelta((pages.page_seq - 2) * 7, unit="D")
    pages["date_used"] = pd.to_datetime(np.where(pages["chart_date"] == pages["true_date"],
                                                 pages["chart_date"], pages["true_date"]))
    tdm = pages.set_index("page_seq")["date_used"]
    panel["page_seq"] = [pm.loc[(y, w)] for y, w in zip(panel["year"], panel["week"])]
    panel["entry_true_date"] = panel["page_seq"].map(tdm)
    def cons(df, col):
        sub = df[df["appearance"] <= k]
        return sub.groupby(KEYS)[col].agg(
            lambda s: len(s) == k and bool(np.all(np.diff(np.sort(s.to_numpy())) == 1)))
    p = panel.sort_values(KEYS + ["page_seq"]).reset_index(drop=True)
    p["appearance"] = p.groupby(KEYS, sort=False).cumcount() + 1
    f = p[p["appearance"] == 1].set_index(KEYS)
    f["n"] = p.groupby(KEYS).size().reindex(f.index).to_numpy()
    ids = f.index[f["weekly_units"].notna()]
    ids = ids[f.loc[ids, "n"] >= k]
    ids = ids[cons(p, "page_seq").reindex(ids).fillna(False).astype(bool).to_numpy()]
    spec = set(ids[(f.loc[ids, "reviewed"] < f.loc[ids, "entry_true_date"]).to_numpy()])
    po = panel.sort_values(KEYS + ["chart_date"]).reset_index(drop=True)
    po["appearance"] = po.groupby(KEYS, sort=False).cumcount() + 1
    fo = po[po["appearance"] == 1].set_index(KEYS)
    fo["n"] = po.groupby(KEYS).size().reindex(fo.index).to_numpy()
    oid = fo.index[fo["weekly_units"].notna()]
    oid = oid[fo.loc[oid, "n"] >= k]
    oid = oid[cons(po, "chart_week_index").reindex(oid).fillna(False).astype(bool).to_numpy()]
    orig = set(oid[(fo.loc[oid, "reviewed"] < fo.loc[oid, "chart_date"]).to_numpy()])
    return spec, orig

spec4, orig4 = build_samples(4)
spec2, orig2 = build_samples(2)
log("=== TWO-WEEK SAMPLE DIFFERENCE ===")
log(f"spec={len(spec2)}, original={len(orig2)}")
log(f"spec-only (in spec, not original): {len(spec2-orig2)}")
log(f"original-only (in original, not spec): {len(orig2-spec2)}")
log("original-only albums:")
for key in sorted(orig2 - spec2):
    log(f"  {key}")
log("spec-only albums:")
for key in sorted(spec2 - orig2):
    log(f"  {key}")

# Djo top20 presence
for lab, ids in [("spec2", spec2), ("orig2", orig2)]:
    log(f"Djo Decide in {lab}: {('Djo','Decide') in ids}")

# ---- corrected joint tests ----
d4 = pd.read_csv("verification/independent/outputs/retention4_week.csv")
d4["entity"] = d4["mt_artist"].astype(str) + " || " + d4["mt_album"].astype(str)
d4 = d4.sort_values(["entity", "t"]).reset_index(drop=True)

def demean(arr, g):
    s = pd.DataFrame(arr); s["__g"] = g
    return (s - s.groupby("__g").transform("mean")).drop(columns="__g").to_numpy(float)

def fit(df, include_era=True, tmax=4):
    t = df["t"].to_numpy()
    cols, names = [], []
    for k in range(2, tmax + 1):
        cols.append((t == k).astype(float)); names.append(f"week{k}")
    for k in range(2, tmax + 1):
        cols.append(df["rating"].to_numpy(float) * (t == k)); names.append(f"score_x_week{k}")
    if include_era:
        for k in range(2, tmax + 1):
            cols.append(df["era_top10"].to_numpy(float) * (t == k)); names.append(f"era_x_week{k}")
    for k in range(2, tmax + 1):
        cols.append(df["ln_s1"].to_numpy(float) * (t == k)); names.append(f"init_x_week{k}")
    X = np.column_stack(cols); y = df["ln_units"].to_numpy(float); g = df["entity"].to_numpy()
    yw = demean(y.reshape(-1, 1), g).ravel(); Xw = demean(X, g)
    G = df["entity"].nunique()
    r = cluster_ols(yw, Xw, g, df_t=G - 1, k_params=G + Xw.shape[1])
    r["names"] = names
    return r

def joint(r):
    idx = [i for i, n in enumerate(r["names"]) if n.startswith("score_x_week")]
    R = np.zeros((len(idx), len(r["beta"])))
    for a, b in enumerate(idx):
        R[a, b] = 1.0
    Rb = R @ r["beta"]
    st = float(Rb.T @ np.linalg.pinv(R @ r["cov"] @ R.T) @ Rb)
    return st, len(idx), float(stats.chi2.sf(st, len(idx)))

def restrict(df, ids):
    return df[df.set_index(KEYS).index.isin(ids)].copy()

log("\n=== CORRECTED JOINT TESTS (3-df) ===")
for lab, ids in [("top40 spec 253", spec4), ("top40 reduced 230", orig4)]:
    sub = restrict(d4, ids); sub = sub[sub["era_top10"] == 0]
    r = fit(sub, include_era=False)
    st, df, p = joint(r)
    log(f"{lab}: chi2({df})={st:.4f}, p={p:.4f}")
for lab, ids in [("jump-excl spec 338", spec4), ("jump-excl reduced 307", orig4)]:
    sub = restrict(d4, ids); sub = sub[sub["week2_jump_ge2x"] == 0]
    r = fit(sub)
    st, df, p = joint(r)
    log(f"{lab}: chi2({df})={st:.4f}, p={p:.4f}")

# ---- AIC definition check ----
log("\n=== AIC / LL DEFINITION CHECK ===")
log("Original fit file: n=1228, K=319, log_likelihood=-25.702, aic=689.404")
log("Original AIC = -2*LL + 2K = %.3f" % (-2 * (-25.702) + 2 * 319))
log("My Phase A AIC uses N*ln(SSR/N)+2K (no 2*pi, no +N constant).")
log("These are different definitions; not comparable. Not material.")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"\nSaved {OUT}")
