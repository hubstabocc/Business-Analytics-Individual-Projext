"""Phase B: reproduce the original categorical and robustness specifications by
dropping the albums the original's date-based consecutiveness filter excluded.

For each model we report (i) the full spec sample and (ii) the reduced sample
that matches the original's album set, and compare (ii) with the saved original
results.
"""
import os
import sys
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import cluster_ols

KEYS = ["mt_artist", "mt_album"]
OUT = "verification/independent/outputs/12_phaseB_models.txt"
lines = []
def log(s=""):
    print(s)
    lines.append(str(s))

# ---------------------------------------------------------------- sample ids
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

    # spec
    p = panel.sort_values(KEYS + ["page_seq"]).reset_index(drop=True)
    p["appearance"] = p.groupby(KEYS, sort=False).cumcount() + 1
    f = p[p["appearance"] == 1].set_index(KEYS)
    f["n"] = p.groupby(KEYS).size().reindex(f.index).to_numpy()
    ids = f.index[f["weekly_units"].notna()]
    ids = ids[f.loc[ids, "n"] >= k]
    ids = ids[cons(p, "page_seq").reindex(ids).fillna(False).astype(bool).to_numpy()]
    spec = set(ids[(f.loc[ids, "reviewed"] < f.loc[ids, "entry_true_date"]).to_numpy()])

    # original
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
log(f"Four-week: spec={len(spec4)}, original={len(orig4)}, extra={len(spec4-orig4)}")
log(f"Two-week:  spec={len(spec2)}, original={len(orig2)}, extra={len(spec2-orig2)}")
log(f"Original four-week is subset of spec four-week: {orig4 <= spec4}")
log(f"Original two-week is subset of spec two-week: {orig2 <= spec2}")

# ---------------------------------------------------------------- load tables
d4 = pd.read_csv("verification/independent/outputs/retention4_week.csv")
d4["entity"] = d4["mt_artist"].astype(str) + " || " + d4["mt_album"].astype(str)
d4 = d4.sort_values(["entity", "t"]).reset_index(drop=True)
d2 = pd.read_csv("verification/independent/outputs/retention2_week.csv")
d2["entity"] = d2["mt_artist"].astype(str) + " || " + d2["mt_album"].astype(str)
d2 = d2.sort_values(["entity", "t"]).reset_index(drop=True)

def keyset(df):
    return set(map(tuple, df[KEYS].drop_duplicates().to_numpy()))

def restrict(df, ids):
    return df[df.set_index(KEYS).index.isin(ids)].copy()

# ---------------------------------------------------------------- estimators
def demean(arr, g):
    s = pd.DataFrame(arr); s["__g"] = g
    return (s - s.groupby("__g").transform("mean")).drop(columns="__g").to_numpy(float)

def design(df, categorical=False, include_era=True, tmax=None):
    t = df["t"].to_numpy()
    if tmax is None:
        tmax = int(df["t"].max())
    cols, names = [], []
    for k in range(2, tmax + 1):
        cols.append((t == k).astype(float)); names.append(f"week{k}")
    for k in range(2, tmax + 1):
        if categorical:
            cols.append(df["low"].to_numpy(float) * (t == k)); names.append(f"low_x_week{k}")
            cols.append(df["high"].to_numpy(float) * (t == k)); names.append(f"high_x_week{k}")
        else:
            cols.append(df["rating"].to_numpy(float) * (t == k)); names.append(f"score_x_week{k}")
    if include_era:
        for k in range(2, tmax + 1):
            cols.append(df["era_top10"].to_numpy(float) * (t == k)); names.append(f"era_x_week{k}")
    for k in range(2, tmax + 1):
        cols.append(df["ln_s1"].to_numpy(float) * (t == k)); names.append(f"init_x_week{k}")
    return np.column_stack(cols), names

def fit(df, categorical=False, include_era=True, tmax=None):
    X, names = design(df, categorical, include_era, tmax)
    y = df["ln_units"].to_numpy(float)
    g = df["entity"].to_numpy()
    yw = demean(y.reshape(-1, 1), g).ravel()
    Xw = demean(X, g)
    G = df["entity"].nunique()
    K = G + Xw.shape[1]
    r = cluster_ols(yw, Xw, g, df_t=G - 1, k_params=K)
    r["names"] = names
    return r

def wald(r, idx):
    R = np.zeros((len(idx), len(r["beta"])))
    for i, j in enumerate(idx):
        R[i, j] = 1.0
    Rb = R @ r["beta"]
    st = float(Rb.T @ np.linalg.pinv(R @ r["cov"] @ R.T) @ Rb)
    return st, float(stats.chi2.sf(st, len(idx)))

def get(r, name):
    return r["beta"][r["names"].index(name)], r["se"][r["names"].index(name)], r["p"][r["names"].index(name)]

# ---------------------------------------------------------------- primary
log("\n=== PRIMARY CONTINUOUS (week-4) ===")
for lab, ids in [("spec 338", spec4), ("reduced 307", orig4)]:
    r = fit(restrict(d4, ids))
    b, s, p = get(r, "score_x_week4")
    j = wald(r, [r["names"].index(f"score_x_week{k}") for k in (2, 3, 4)])
    log(f"{lab}: N={r['N']} G={r['G']} beta4={b:.5f} se={s:.5f} p={p:.4f} joint p={j[1]:.4f}")

# ---------------------------------------------------------------- categorical
log("\n=== CATEGORICAL (week-4 contrasts) ===")
def cat_contrasts(r):
    out = {}
    for lab, names_ in [
        ("low-medium", ("low_x_week4",)),
        ("high-medium", ("high_x_week4",)),
        ("high-low", ("high_x_week4", "low_x_week4")),
        ("curvature", ("low_x_week4", "high_x_week4")),
    ]:
        idx = [r["names"].index(n) for n in names_]
        if len(idx) == 1:
            est = r["beta"][idx[0]]; se = r["se"][idx[0]]
            p = r["p"][idx[0]]
        else:
            c = np.zeros(len(r["beta"]))
            c[idx[0]] = 1; c[idx[1]] = -1 if lab == "high-low" else 1
            est = float(c @ r["beta"])
            se = float(np.sqrt(c @ r["cov"] @ c))
            p = float(2 * stats.t.sf(abs(est / se), r["df_t"]))
        out[lab] = (est, se, p)
    return out
for lab, ids in [("spec 338", spec4), ("reduced 307", orig4)]:
    r = fit(restrict(d4, ids), categorical=True)
    c = cat_contrasts(r)
    j = wald(r, [r["names"].index(n) for n in r["names"] if "low_x" in n or "high_x" in n])
    log(f"{lab}: N={r['N']} G={r['G']} joint6 p={j[1]:.4f}")
    for k, v in c.items():
        log(f"   {k:12s} est={v[0]: .5f} se={v[1]:.5f} p={v[2]:.4f}")

# ---------------------------------------------------------------- top40 only
log("\n=== TOP40 ONLY ===")
for lab, ids in [("spec 253", spec4), ("reduced 230", orig4)]:
    sub = restrict(d4, ids)
    sub = sub[sub["era_top10"] == 0]
    r = fit(sub, include_era=False)
    b, s, p = get(r, "score_x_week4")
    j = wald(r, [r["names"].index(f"score_x_week{k}") for k in (2, 3, 4)])
    log(f"{lab}: N={r['N']} G={r['G']} beta4={b:.5f} se={s:.5f} p={p:.4f} joint p={j[1]:.4f}")

# ---------------------------------------------------------------- excl jumps
log("\n=== EXCLUDE week2_jump_ge2x ===")
for lab, ids in [("spec 338", spec4), ("reduced 307", orig4)]:
    sub = restrict(d4, ids)
    njump = int(sub.groupby("entity")["week2_jump_ge2x"].first().sum())
    sub = sub[sub["week2_jump_ge2x"] == 0]
    r = fit(sub)
    b, s, p = get(r, "score_x_week4")
    j = wald(r, [r["names"].index(f"score_x_week{k}") for k in (2, 3, 4)])
    log(f"{lab}: jumps dropped={njump} N={r['N']} G={r['G']} beta4={b:.5f} se={s:.5f} p={p:.4f} joint p={j[1]:.4f}")

# ---------------------------------------------------------------- album level
log("\n=== ALBUM LEVEL (HC1) ===")
def album_level(sub):
    a = sub[sub["t"] == 4].copy()
    X = np.column_stack([np.ones(len(a)), a["rating"].to_numpy(float),
                         a["ln_s1"].to_numpy(float), a["era_top10"].to_numpy(float)])
    y = a["ln_rel"].to_numpy(float)
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    res = y - X @ beta
    n, k = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    meat = (X * res[:, None]).T @ (X * res[:, None])
    c = n / (n - k)
    cov = c * XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.diag(cov))
    t = beta / se
    p = 2 * stats.t.sf(abs(t), n - k)
    return beta, se, p, n
for lab, ids in [("spec 338", spec4), ("reduced 307", orig4)]:
    b, s, p, n = album_level(restrict(d4, ids))
    log(f"{lab}: n={n} rating={b[1]:.6f} se={s[1]:.5f} p={p[1]:.4f}")

# ---------------------------------------------------------------- two-week A/B/C
log("\n=== TWO-WEEK A/B/C (week-2 score coefficient) ===")
def week2(r):
    return get(r, "score_x_week2")
for lab, ids, tab, tmax in [
    ("A spec 601", spec2, d2, 2), ("A reduced 573", orig2, d2, 2),
    ("B spec 338", spec4, d4, 2), ("B reduced 307", orig4, d4, 2),
    ("C spec 338", spec4, d4, 4), ("C reduced 307", orig4, d4, 4),
]:
    r = fit(restrict(tab, ids), tmax=tmax)
    b, s, p = week2(r)
    log(f"{lab}: N={r['N']} G={r['G']} beta2={b:.6f} se={s:.5f} p={p:.4f}")

# ---------------------------------------------------------------- overlap with 33
log("\n=== OVERLAP WITH 33 CORRECTED-ONLY ALBUMS ===")
cd = pd.read_csv("results/chart_survival_cohort_difference.csv")
cd_keys = set(zip(cd["mt_artist"], cd["mt_album"]))
log(f"33-list size: {len(cd_keys)}")
for lab, extra in [("four-week", spec4 - orig4), ("two-week", spec2 - orig2)]:
    log(f"{lab} extras: {len(extra)}; overlap with 33-list: {len(extra & cd_keys)}")
    log(f"   extras not on 33-list: {sorted(extra - cd_keys)}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"\nSaved {OUT}")
