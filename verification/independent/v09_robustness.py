"""Step 9: approved robustness specifications (spec section 9).

9.1 two-week A/B/C comparisons
9.2 top40-only specification
9.3 excluding week2_jump_ge2x
9.4 album-level four-week retention (HC1, t(n-4))
9.5 influence is in 06_primary (album-level refits)

Writes outputs/09_robustness.txt and outputs/09_robustness.csv
"""

import os
import sys
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import OUT, ensure_out, cluster_ols, wald_test

ensure_out()
lines = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


rows = []


def load(name):
    d = pd.read_csv(os.path.join(OUT, name))
    d["entity"] = d["mt_artist"].astype(str) + " || " + d["mt_album"].astype(str)
    return d.sort_values(["entity", "t"]).reset_index(drop=True)


def make_cols(df, tmax, include_era=True):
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
    return np.column_stack(cols), names


def demean(arr, g):
    s = pd.DataFrame(arr)
    s["__g"] = g
    return (s - s.groupby("__g").transform("mean")).drop(columns="__g").to_numpy(float)


def fit(df, tmax, include_era=True):
    X, names = make_cols(df, tmax, include_era)
    y = df["ln_units"].to_numpy(float)
    g = df["entity"].to_numpy()
    yw = demean(y.reshape(-1, 1), g).ravel()
    Xw = demean(X, g)
    Gl = df["entity"].nunique()
    res = cluster_ols(yw, Xw, g, df_t=Gl - 1, k_params=Gl + Xw.shape[1])
    res["names"] = names
    res["Xw"] = Xw
    res["yw"] = yw
    res["data"] = df
    res["p_within"] = Xw.shape[1]
    resid = yw - Xw @ res["beta"]
    SSR = float(resid @ resid)
    SST = float(((yw - pd.Series(yw).groupby(g).transform("mean").to_numpy()) ** 2).sum())
    res["R2_within"] = 1 - SSR / SST
    res["SSR"] = SSR
    return res


def line(res, term, label):
    i = res["names"].index(term)
    return dict(spec=label, term=term, estimate=res["beta"][i], se=res["se"][i],
                p=res["p"][i], ci_lo=res["ci_lo"][i], ci_hi=res["ci_hi"][i],
                N=res["N"], G=res["G"], K=res["K"])


d4 = load("retention4_week.csv")
d2 = load("retention2_week.csv")

p("=" * 78)
p("ROBUSTNESS SPECIFICATIONS")
p("=" * 78)
p(f"four-week sample: {d4['entity'].nunique()} albums, {len(d4)} rows")
p(f"two-week sample:  {d2['entity'].nunique()} albums, {len(d2)} rows")
p("\ntwo-week sample era distribution:")
p(d2.groupby("entity")["era"].first().value_counts().to_string())
top20_2w = d2[d2["era"] == "top20"][["mt_artist", "mt_album", "rating", "entry_depth"]].drop_duplicates()
p("\ntop20 album in the two-week sample (flagged, not silently collapsed):")
p(top20_2w.to_string(index=False))

# ------------------------------------------------------------------ 9.1 A/B/C
p("\n" + "=" * 78)
p("9.1  TWO-WEEK A/B/C")
p("=" * 78)
p("A = two-week sample, weeks 1-2")
p("B = four-week sample restricted to weeks 1-2")
p("C = four-week sample, weeks 1-4 (week-2 coefficient)")
p("\nNote: the two-week sample contains one top20 album. The binary era control")
p("cannot represent it, so A is estimated on the 600 top40+top10 albums and the")
p("album is excluded, with an alternative-coding sensitivity reported below.")

d2_reg = d2[d2["era"].isin(["top40", "top10"])].copy()
p(f"\nA sample: {d2_reg['entity'].nunique()} albums, {len(d2_reg)} rows")

A = fit(d2_reg, tmax=2)
B = fit(d4[d4["t"] <= 2], tmax=2)
C = fit(d4, tmax=4)

for res, lab in [(A, "A: two-week sample"), (B, "B: four-week sample, weeks 1-2"),
                 (C, "C: four-week sample, weeks 1-4")]:
    i = res["names"].index("score_x_week2")
    p(f"\n{lab}: N={res['N']}, G={res['G']}, K={res['K']}, CR1={res['correction']:.6f}, t df={res['df_t']}")
    p(f"  score x week2 = {res['beta'][i]: .5f}  se={res['se'][i]:.5f}  "
      f"p={res['p'][i]:.4g}  95% CI=[{res['ci_lo'][i]: .5f}, {res['ci_hi'][i]: .5f}]")
    p(f"  within R2={res['R2_within']:.6f}")
    rows.append(line(res, "score_x_week2", lab))

p("\nB vs C identity check (same albums, saturated week specification):")
iB = B["names"].index("score_x_week2")
iC = C["names"].index("score_x_week2")
p(f"  beta2(B) = {B['beta'][iB]:.12f}")
p(f"  beta2(C) = {C['beta'][iC]:.12f}")
p(f"  absolute difference = {abs(B['beta'][iB] - C['beta'][iC]):.3e}")
p("  se ratio B/C = %.6f (precision only differs)" % (B["se"][iB] / C["se"][iC]))
p("  => the week-2 point estimate is algebraically identical; only precision changes.")

p("\nA vs B (different samples, same horizon):")
p(f"  difference = {A['beta'][A['names'].index('score_x_week2')] - B['beta'][iB]: .5f}")

p("\nsensitivity: the single top20 album coded as top10, then as top40 (A only):")
for code, val in [("as top10", 1), ("as top40", 0)]:
    dd = d2.copy()
    dd.loc[dd["era"] == "top20", "era_top10"] = val
    r = fit(dd, tmax=2)
    i = r["names"].index("score_x_week2")
    p(f"  {code}: beta2={r['beta'][i]: .5f}, se={r['se'][i]:.5f}, p={r['p'][i]:.4g}, G={r['G']}")

# ------------------------------------------------------------------ 9.2 top40 only
p("\n" + "=" * 78)
p("9.2  TOP40-ONLY SPECIFICATION")
p("=" * 78)
d40 = d4[d4["era"] == "top40"].copy()
p(f"top40 albums: {d40['entity'].nunique()}, rows: {len(d40)}")
r40 = fit(d40, tmax=4, include_era=False)
p(f"N={r40['N']}, G={r40['G']}, K={r40['K']}, within params={r40['p_within']}, "
  f"CR1={r40['correction']:.6f}, t df={r40['df_t']}")
p(f"{'term':<16}{'estimate':>12}{'se':>10}{'t':>9}{'p':>11}{'95% CI':>26}")
for i, n in enumerate(r40["names"]):
    ci = f"[{r40['ci_lo'][i]: .5f}, {r40['ci_hi'][i]: .5f}]"
    p(f"{n:<16}{r40['beta'][i]:>12.5f}{r40['se'][i]:>10.5f}{r40['t'][i]:>9.3f}{r40['p'][i]:>11.4g}{ci:>26}")
    rows.append(dict(spec="top40_only", term=n, estimate=r40["beta"][i], se=r40["se"][i],
                     p=r40["p"][i], ci_lo=r40["ci_lo"][i], ci_hi=r40["ci_hi"][i],
                     N=r40["N"], G=r40["G"], K=r40["K"]))
R = np.array([[1.0 if n.startswith("score_x_week") else 0.0 for n in r40["names"]] for _ in range(3)])
w = wald_test(r40["beta"], r40["cov"], R, r40["df_t"])
p(f"joint score x week: chi2(3)={w['chi2']:.4f}, p={w['p_chi2']:.4g}")
p(f"within R2={r40['R2_within']:.6f}")

# ------------------------------------------------------------------ 9.3 exclude week2 jumps
p("\n" + "=" * 78)
p("9.3  EXCLUDING week2_jump_ge2x")
p("=" * 78)
jump_ents = d4[d4["week2_jump_ge2x"]]["entity"].unique()
p(f"albums with week2_jump_ge2x in the four-week sample: {len(jump_ents)}")
p(f"rows dropped: {len(d4[d4['entity'].isin(jump_ents)])}")
dno = d4[~d4["entity"].isin(jump_ents)].copy()
p(f"remaining albums: {dno['entity'].nunique()}, rows: {len(dno)}")
rnj = fit(dno, tmax=4)
p(f"N={rnj['N']}, G={rnj['G']}, K={rnj['K']}, CR1={rnj['correction']:.6f}")
p(f"{'term':<16}{'estimate':>12}{'se':>10}{'t':>9}{'p':>11}{'95% CI':>26}")
for i, n in enumerate(rnj["names"]):
    ci = f"[{rnj['ci_lo'][i]: .5f}, {rnj['ci_hi'][i]: .5f}]"
    p(f"{n:<16}{rnj['beta'][i]:>12.5f}{rnj['se'][i]:>10.5f}{rnj['t'][i]:>9.3f}{rnj['p'][i]:>11.4g}{ci:>26}")
    rows.append(dict(spec="exclude_week2_jump", term=n, estimate=rnj["beta"][i], se=rnj["se"][i],
                     p=rnj["p"][i], ci_lo=rnj["ci_lo"][i], ci_hi=rnj["ci_hi"][i],
                     N=rnj["N"], G=rnj["G"], K=rnj["K"]))
R = np.array([[1.0 if n.startswith("score_x_week") else 0.0 for n in rnj["names"]] for _ in range(3)])
w = wald_test(rnj["beta"], rnj["cov"], R, rnj["df_t"])
p(f"joint score x week: chi2(3)={w['chi2']:.4f}, p={w['p_chi2']:.4g}")
p(f"within R2={rnj['R2_within']:.6f}")

# ------------------------------------------------------------------ 9.4 album level
p("\n" + "=" * 78)
p("9.4  ALBUM-LEVEL FOUR-WEEK RETENTION (HC1, t(n-4))")
p("=" * 78)
alb = d4[d4["t"] == 4].copy()
alb["delta"] = alb["ln_rel"]
X = np.column_stack([np.ones(len(alb)), alb["rating"], alb["ln_s1"], alb["era_top10"]])
y = alb["delta"].to_numpy(float)
n, k = X.shape
XtX_inv = np.linalg.inv(X.T @ X)
b = XtX_inv @ (X.T @ y)
e = y - X @ b
meat = (X * (e ** 2)[:, None]).T @ X
hc1 = (n / (n - k)) * (XtX_inv @ meat @ XtX_inv)
se = np.sqrt(np.diag(hc1))
tstat = b / se
pv = 2 * stats.t.sf(np.abs(tstat), n - k)
crit = stats.t.ppf(0.975, n - k)
names4 = ["const", "rating", "ln_s1", "era_top10"]
p(f"n={n}, parameters={k}, residual df={n-k}")
p(f"{'term':<12}{'estimate':>12}{'se(HC1)':>11}{'t':>9}{'p':>11}{'95% CI':>26}")
for i, nm in enumerate(names4):
    p(f"{nm:<12}{b[i]:>12.5f}{se[i]:>11.5f}{tstat[i]:>9.3f}{pv[i]:>11.4g}"
      f"{'[' + f'{b[i]-crit*se[i]: .5f}, {b[i]+crit*se[i]: .5f}' + ']':>26}")
ssr = float(e @ e)
sst = float(((y - y.mean()) ** 2).sum())
p(f"R2={1-ssr/sst:.6f}, residual df={n-k}")
p("\nAlgebraic identity: the album-level score coefficient equals the panel week-4")
p("score coefficient (same equation, different SE convention).")
i4 = C["names"].index("score_x_week4")
p(f"  album-level b(rating) = {b[1]:.12f}")
p(f"  panel beta4           = {C['beta'][i4]:.12f}")
p(f"  absolute difference   = {abs(b[1] - C['beta'][i4]):.3e}")
p(f"  SE: album-level HC1 = {se[1]:.5f}; panel CR1 = {C['se'][i4]:.5f}")
rows.append(dict(spec="album_level", term="rating", estimate=b[1], se=se[1], p=pv[1],
                 ci_lo=b[1] - crit * se[1], ci_hi=b[1] + crit * se[1], N=n, G=n, K=k))

pd.DataFrame(rows).to_csv(os.path.join(OUT, "09_robustness.csv"), index=False)
with open(os.path.join(OUT, "09_robustness.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote 09_robustness.txt / 09_robustness.csv")
