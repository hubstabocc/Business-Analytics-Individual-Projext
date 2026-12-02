"""Phase B: CR1 degrees-of-freedom convention on the spec and original samples.

Point estimates do not depend on K. The CR1 correction is
    G/(G-1) * (N-1)/(N-K).
This script reports each headline coefficient and joint test under the literal
K = G + p convention and the within-only K = p convention, for the spec sample
(338) and the original sample (307), plus the jump-exclusion and two-week checks.
"""
import os
import sys
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import cluster_ols

KEYS = ["mt_artist", "mt_album"]
OUT = "verification/independent/outputs/12_phaseB_kconvention.txt"
lines = []
def log(s=""):
    print(s)
    lines.append(str(s))

# ---------------------------------------------------------------- samples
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

d4 = pd.read_csv("verification/independent/outputs/retention4_week.csv")
d4["entity"] = d4["mt_artist"].astype(str) + " || " + d4["mt_album"].astype(str)
d4 = d4.sort_values(["entity", "t"]).reset_index(drop=True)
d2 = pd.read_csv("verification/independent/outputs/retention2_week.csv")
d2["entity"] = d2["mt_artist"].astype(str) + " || " + d2["mt_album"].astype(str)
d2 = d2.sort_values(["entity", "t"]).reset_index(drop=True)

def restrict(df, ids):
    return df[df.set_index(KEYS).index.isin(ids)].copy()

def demean(arr, g):
    s = pd.DataFrame(arr); s["__g"] = g
    return (s - s.groupby("__g").transform("mean")).drop(columns="__g").to_numpy(float)

def design(df, tmax, categorical=False, include_era=True):
    t = df["t"].to_numpy()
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

def fit(df, tmax, categorical=False, include_era=True):
    X, names = design(df, tmax, categorical, include_era)
    y = df["ln_units"].to_numpy(float)
    g = df["entity"].to_numpy()
    yw = demean(y.reshape(-1, 1), g).ravel()
    Xw = demean(X, g)
    G = df["entity"].nunique()
    r = cluster_ols(yw, Xw, g, df_t=G - 1, k_params=G + Xw.shape[1])
    r["names"] = names
    r["p_within"] = Xw.shape[1]  # within parameters
    return r

def both(r, name):
    i = r["names"].index(name)
    b = r["beta"][i]
    # K = G + p
    se1 = r["se"][i]; t1 = r["t"][i]; p1 = r["p"][i]
    # K = p
    corr1 = r["correction"]
    corr2 = (r["G"] / (r["G"] - 1.0)) * ((r["N"] - 1.0) / (r["N"] - r["p_within"]))
    scale = corr2 / corr1
    se2 = se1 * np.sqrt(scale); t2 = b / se2
    p2 = 2.0 * stats.t.sf(abs(t2), r["df_t"])
    return b, se1, p1, se2, p2

def joint_both(r, names):
    idx = [r["names"].index(n) for n in names]
    R = np.zeros((len(idx), len(r["beta"])))
    for i, j in enumerate(idx):
        R[i, j] = 1.0
    Rb = R @ r["beta"]
    stat = float(Rb.T @ np.linalg.pinv(R @ r["cov"] @ R.T) @ Rb)
    p1 = float(stats.chi2.sf(stat, len(idx)))
    corr1 = r["correction"]
    corr2 = (r["G"] / (r["G"] - 1.0)) * ((r["N"] - 1.0) / (r["N"] - r["p_within"]))
    stat2 = stat * (corr1 / corr2)
    p2 = float(stats.chi2.sf(stat2, len(idx)))
    return stat, p1, stat2, p2

log("CR1 conventions: K=G+p (literal) vs K=p (within-only). Point estimates identical.")
log("")

def report(label, r, score_names, jump=False):
    log(f"=== {label}: N={r['N']} G={r['G']} p={r['p_within']} ===")
    for nm in score_names:
        b, se1, p1, se2, p2 = both(r, nm)
        log(f"  {nm:14s} beta={b: .6f} | K=G+p se={se1:.6f} p={p1:.4f} | "
            f"K=p se={se2:.6f} p={p2:.4f}")
    stat, p1, stat2, p2 = joint_both(r, score_names)
    log(f"  joint score x week: chi2({len(score_names)})={stat:.4f} "
        f"K=G+p p={p1:.4f} | K=p chi2={stat2:.4f} p={p2:.4f}")
    log("")

r338 = fit(restrict(d4, spec4), 4)
report("PRIMARY 338 (spec)", r338, ["score_x_week2", "score_x_week3", "score_x_week4"])

r307 = fit(restrict(d4, orig4), 4)
report("PRIMARY 307 (original)", r307, ["score_x_week2", "score_x_week3", "score_x_week4"])

for lab, ids in [("JUMP-EXCL 338 (spec)", spec4), ("JUMP-EXCL 307 (original)", orig4)]:
    sub = restrict(d4, ids)
    sub = sub[sub["week2_jump_ge2x"] == 0]
    r = fit(sub, 4)
    report(lab, r, ["score_x_week2", "score_x_week3", "score_x_week4"])

r2a = fit(restrict(d2, spec2), 2)
report("TWO-WEEK A 601 (spec)", r2a, ["score_x_week2"])

r2o = fit(restrict(d2, orig2), 2)
report("TWO-WEEK A 573/572 (original set, spec table)", r2o, ["score_x_week2"])

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"\nSaved {OUT}")
