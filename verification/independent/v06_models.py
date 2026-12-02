"""Step 6: primary continuous-score four-week retention model.

ln S_it = a_i + sum_k d_k 1[t=k] + sum_k b_k (Score_i x 1[t=k])
                + sum_k g_k (Era_i x 1[t=k]) + sum_k th_k (ln S_i1 x 1[t=k]) + e_it

OLS with album fixed effects (within transformation), album-clustered CR1
covariance, t(G-1) inference. Also the linear-trend comparison model.

Writes outputs/06_primary.txt, outputs/06_primary_coefs.csv,
outputs/06_linear_trend_coefs.csv, outputs/06_influence.csv
"""

import os
import sys
import json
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


d = pd.read_csv(os.path.join(OUT, "retention4_week.csv"))
d["entity"] = d["mt_artist"].astype(str) + " || " + d["mt_album"].astype(str)
d = d.sort_values(["entity", "t"]).reset_index(drop=True)
G = d["entity"].nunique()
N = len(d)
p("=" * 78)
p("PRIMARY CONTINUOUS-SCORE MODEL")
p("=" * 78)
p(f"observations N={N}, albums G={G}, weeks per album={N/G:.0f}")

# ------------------------------------------------------------------ design
def make_cols(df, tmax=4, categorical=False):
    t = df["t"].to_numpy()
    cols = []
    names = []
    for k in range(2, tmax + 1):
        cols.append((t == k).astype(float)); names.append(f"week{k}")
    if categorical:
        for k in range(2, tmax + 1):
            cols.append(df["low"].to_numpy(float) * (t == k)); names.append(f"low_x_week{k}")
            cols.append(df["high"].to_numpy(float) * (t == k)); names.append(f"high_x_week{k}")
    else:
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


def fit(df, categorical=False, tmax=4, include_era=True, center=False):
    df = df.copy()
    if center:
        df["rating"] = df["rating"] - df["rating"].mean()
        df["ln_s1"] = df["ln_s1"] - df["ln_s1"].mean()
    X, names = make_cols(df, tmax=tmax, categorical=categorical)
    if not include_era:
        keep = [i for i, n in enumerate(names) if not n.startswith("era_")]
        X = X[:, keep]
        names = [names[i] for i in keep]
    y = df["ln_units"].to_numpy(float)
    g = df["entity"].to_numpy()
    yw = demean_by_entity(y.reshape(-1, 1), g).ravel()
    Xw = demean_by_entity(X, g)
    g_local = df["entity"].nunique()
    K = g_local + Xw.shape[1]
    res = cluster_ols(yw, Xw, g, df_t=g_local - 1, k_params=K)
    res["names"] = names
    res["Xw"] = Xw
    res["yw"] = yw
    res["data"] = df
    res["p_within"] = Xw.shape[1]
    return res


def show(res, title, terms=None):
    p("\n" + "-" * 78)
    p(title)
    p("-" * 78)
    names = res["names"]
    idx = [i for i, n in enumerate(names) if (terms is None or n in terms)]
    p(f"N={res['N']}  albums={res['G']}  within params={res['p_within']}  K(CR1)={res['K']}  "
      f"resid df={res['N']-res['K']}  CR1 factor={res['correction']:.6f}  t df={res['df_t']}")
    p(f"{'term':<18}{'estimate':>12}{'se':>11}{'t':>9}{'p':>11}{'95% CI':>26}")
    for i in idx:
        ci = f"[{res['ci_lo'][i]: .5f}, {res['ci_hi'][i]: .5f}]"
        p(f"{names[i]:<18}{res['beta'][i]:>12.5f}{res['se'][i]:>11.5f}"
          f"{res['t'][i]:>9.3f}{res['p'][i]:>11.4g}{ci:>26}")
    return idx


# ------------------------------------------------------------------ primary
res = fit(d, categorical=False)
show(res, "Primary continuous model: week-by-score / era / initial-consumption interactions")

# joint tests
names = res["names"]
def R_for(prefix):
    rows = []
    for n in names:
        rows.append([1.0 if m == n else 0.0 for m in names])
    return np.array([r for r, n in zip(rows, names) if n.startswith(prefix)])

for prefix, label in [("score_x_week", "score x week (b2=b3=b4=0)"),
                      ("era_x_week", "era x week"),
                      ("init_x_week", "ln S1 x week")]:
    R = R_for(prefix)
    w = wald_test(res["beta"], res["cov"], R, res["df_t"])
    p(f"\njoint Wald, {label}: chi2({w['df']})={w['chi2']:.4f}, p={w['p_chi2']:.4g}; "
      f"F({w['df']},{res['df_t']})={w['F']:.4f}, p={w['p_F']:.4g}")

# ------------------------------------------------------------------ fit statistics
def fit_stats(res):
    df = res["data"]
    y = df["ln_units"].to_numpy(float)
    yw = res["yw"]
    Xw = res["Xw"]
    beta = res["beta"]
    resid_w = yw - Xw @ beta
    SSR = float(resid_w @ resid_w)
    g = df["entity"].to_numpy()
    SST_w = float(((yw - pd.Series(yw).groupby(g).transform("mean").to_numpy()) ** 2).sum())
    # spec definition: regress ln(S/S1) on week + interaction terms, no album dummies
    yrel = df["ln_rel"].to_numpy(float)
    Xrel, _ = make_cols(df, tmax=int(df["t"].max()),
                        categorical=("low_x_week2" in res["names"]))
    Xrel = Xrel[:, [i for i, n in enumerate(res["names"])]]
    br = np.linalg.lstsq(Xrel, yrel, rcond=None)[0]
    er = yrel - Xrel @ br
    SSR_rel = float(er @ er)
    SST_rel = float(((yrel - yrel.mean()) ** 2).sum())
    R2_rel = 1 - SSR_rel / SST_rel
    RMSE_rel = np.sqrt(SSR_rel / len(yrel))
    # within fitted values evaluated on the relative scale
    # NOTE: the within model's fitted ln_rel is d_k + x'beta; the album intercept
    # cancels. The spec's relative-units regression re-estimates the week terms
    # without album dummies, so its coefficients can differ from the within beta.
    R2_within = 1 - SSR / SST_w
    K = res["K"]
    aic = len(y) * np.log(SSR / len(y)) + 2 * K
    return dict(N=len(y), G=res["G"], K=K, SSR=SSR, SST_within=SST_w,
                R2_within=R2_within, R2_rel_spec=R2_rel, RMSE_rel_spec=RMSE_rel,
                AIC=aic, beta_spec_rel=br, Xrel=Xrel,
                sigma2=SSR / (len(y) - K), sigma=float(np.sqrt(SSR / (len(y) - K))),
                mean_yrel=float(yrel.mean()), sd_yrel=float(yrel.std(ddof=1)))

fs = fit_stats(res)
p("\n--- fit statistics (definitions stated) ---")
p(f"  relative-units R2 (spec: OLS of ln(S_it/S_i1) on week+interaction terms, no album dummies): {fs['R2_rel_spec']:.6f}")
p(f"  relative-units RMSE (spec fit, sqrt(SSR/N)): {fs['RMSE_rel_spec']:.6f}")
p(f"  demeaned within R2 (separate, not the spec label): {fs['R2_within']:.6f}")
p(f"  AIC = N ln(SSR/N) + 2K, K={fs['K']}: {fs['AIC']:.4f}")
p(f"  residual sigma (SSR/(N-K))^0.5: {fs['sigma']:.6f}")
p(f"  mean(ln_rel)={fs['mean_yrel']:.4f}, sd(ln_rel)={fs['sd_yrel']:.4f}")
p(f"  max |beta_spec_relative_regression - beta_within| = {np.abs(fs['beta_spec_rel'] - res['beta']).max():.3e}")
p("  (the two regressions are different objects; the spec's R2 is not the within model's R2)")

# ------------------------------------------------------------------ K convention
p("\n--- CR1 degrees-of-freedom convention: sensitivity of inference ---")
p("The specification says K is the number of estimated parameters. The model")
p("contains G album intercepts, so the literal reading gives K=G+12. The")
p("within-only reading gives K=12. The two differ materially in precision.")
K_alt = res["p_within"]
corr_alt = (G / (G - 1.0)) * ((N - 1.0) / (N - K_alt))
ratio = corr_alt / res["correction"]
p(f"  CR1 factor: K=G+p -> {res['correction']:.6f}; K=p -> {corr_alt:.6f}; variance ratio={ratio:.4f}")
p(f"  {'term':<16}{'est':>10}{'se(K=G+p)':>12}{'p(K=G+p)':>11}{'se(K=p)':>11}{'p(K=p)':>10}")
for n in ["score_x_week2", "score_x_week3", "score_x_week4"]:
    i = names.index(n)
    se_alt = res["se"][i] * np.sqrt(ratio)
    t_alt = res["beta"][i] / se_alt
    p_alt = 2 * stats.t.sf(abs(t_alt), G - 1)
    p(f"  {n:<16}{res['beta'][i]:>10.5f}{res['se'][i]:>12.5f}{res['p'][i]:>11.4g}{se_alt:>11.5f}{p_alt:>10.4g}")
cov_alt = res["cov"] * ratio
R = R_for("score_x_week")
w_alt = wald_test(res["beta"], cov_alt, R, G - 1)
p(f"  joint score x week Wald: K=G+p p={wald_test(res['beta'], res['cov'], R, G-1)['p_chi2']:.4g}; "
  f"K=p p={w_alt['p_chi2']:.4g}")

# ------------------------------------------------------------------ diagnostics
Xw = res["Xw"]
p("\n--- design diagnostics ---")
p("within design shape:", Xw.shape, "| rank:", int(np.linalg.matrix_rank(Xw)), "| expected:", Xw.shape[1])
sv = np.linalg.svd(Xw, compute_uv=False)
p("condition number (raw within design): %.4g" % (sv[0] / sv[-1]))
Xn = Xw / np.linalg.norm(Xw, axis=0)
svn = np.linalg.svd(Xn, compute_uv=False)
p("condition number (column-normalized within design): %.4g" % (svn[0] / svn[-1]))
C = np.corrcoef(Xw, rowvar=False)
off = C - np.eye(C.shape[0])
mx = np.unravel_index(np.abs(off).argmax(), off.shape)
p("max |within-regressor correlation|: %.4f between %s and %s"
  % (np.abs(off[mx]), names[mx[0]], names[mx[1]]))
vifs = []
for j in range(Xw.shape[1]):
    others = np.delete(Xw, j, axis=1)
    b = np.linalg.lstsq(others, Xw[:, j], rcond=None)[0]
    r = Xw[:, j] - others @ b
    r2 = 1 - (r @ r) / ((Xw[:, j] - Xw[:, j].mean()) @ (Xw[:, j] - Xw[:, j].mean()))
    vifs.append(1 / (1 - r2) if r2 < 1 else np.inf)
p("max VIF: %.4f (%s)" % (max(vifs), names[int(np.argmax(vifs))]))
p("VIFs:", {n: round(float(v), 3) for n, v in zip(names, vifs)})

# VIFs in the centered parameterization (natural for interpreting week terms)
d_c = d.copy()
d_c["rating"] = d_c["rating"] - d_c["rating"].mean()
d_c["ln_s1"] = d_c["ln_s1"] - d_c["ln_s1"].mean()
Xc_raw, _ = make_cols(d_c)
Xcw = demean_by_entity(Xc_raw, d_c["entity"].to_numpy())
vifs_c = []
for j in range(Xcw.shape[1]):
    others = np.delete(Xcw, j, axis=1)
    b = np.linalg.lstsq(others, Xcw[:, j], rcond=None)[0]
    r = Xcw[:, j] - others @ b
    denom = (Xcw[:, j] - Xcw[:, j].mean()) @ (Xcw[:, j] - Xcw[:, j].mean())
    r2 = 1 - (r @ r) / denom
    vifs_c.append(1 / (1 - r2) if r2 < 1 else np.inf)
p("max VIF after centering score and ln S1: %.4f (%s)"
  % (max(vifs_c), names[int(np.argmax(vifs_c))]))
p("centered VIFs:", {n: round(float(v), 3) for n, v in zip(names, vifs_c)})

# FE absorption: within-transformed time-invariant regressors are zero
for v in ["rating", "era_top10", "ln_s1"]:
    z = demean_by_entity(d[v].to_numpy(float).reshape(-1, 1), d["entity"].to_numpy()).ravel()
    p(f"max |within-transformed {v}|: {np.abs(z).max():.3e}  (main effect absorbed)")

# ------------------------------------------------------------------ full-dummy equivalence
p("\n--- full-dummy equivalence check ---")
ent_ids = pd.Categorical(d["entity"]).codes
D = np.zeros((N, G))
D[np.arange(N), ent_ids] = 1.0
Xfull = np.column_stack([D, Xw * 0 + make_cols(d)[0]])  # raw interaction columns
# rebuild raw (undemeaned) interaction columns explicitly
Xraw, raw_names = make_cols(d)
Xfull = np.column_stack([D, Xraw])
p("full design shape:", Xfull.shape, "| rank:", int(np.linalg.matrix_rank(Xfull)))
y = d["ln_units"].to_numpy(float)
bfull = np.linalg.lstsq(Xfull, y, rcond=None)[0]
p("max |beta_within - beta_full_dummy| (interaction block): %.3e"
  % np.abs(res["beta"] - bfull[G:]).max())
# cluster covariance on the full design
Xf = Xfull
XtX_inv = np.linalg.pinv(Xf.T @ Xf)
rf = y - Xf @ bfull
meat = np.zeros((Xf.shape[1], Xf.shape[1]))
for gid in range(G):
    m = ent_ids == gid
    s = Xf[m].T @ rf[m]
    meat += np.outer(s, s)
Kf = Xf.shape[1]
corr = (G / (G - 1)) * ((N - 1) / (N - Kf))
covf = corr * (XtX_inv @ meat @ XtX_inv)
sef = np.sqrt(np.diag(covf))[G:]
p("max |se_within - se_full_dummy|: %.3e" % np.abs(res["se"] - sef).max())
p("K used in full design (=G+12):", Kf)

# ------------------------------------------------------------------ centering invariance
res_c = fit(d, categorical=False, center=True)
p("\n--- centering check ---")
inter = [n for n in names if not n.startswith("week")]
ii = [names.index(n) for n in inter]
p("max |beta difference| across the 9 interaction coefficients after centering: %.3e"
  % np.abs(res["beta"][ii] - res_c["beta"][ii]).max())
p("centering values: mean(score)=%.6f, mean(ln S1)=%.6f"
  % (d["rating"].mean(), d["ln_s1"].mean()))
p("week main effects move as expected and are interpretable at the means:")
for n in ["week2", "week3", "week4"]:
    i = names.index(n)
    p(f"  {n}: uncentered {res['beta'][i]: .5f} -> centered {res_c['beta'][i]: .5f}")

# ------------------------------------------------------------------ linear trend comparison
p("\n" + "=" * 78)
p("LINEAR-TREND COMPARISON MODEL (not primary)")
p("=" * 78)
d["x"] = d["t"] - 1
lin_cols = [d["x"].to_numpy(float),
            d["rating"].to_numpy(float) * d["x"].to_numpy(float),
            d["era_top10"].to_numpy(float) * d["x"].to_numpy(float),
            d["ln_s1"].to_numpy(float) * d["x"].to_numpy(float)]
lin_names = ["trend", "score_x_trend", "era_x_trend", "init_x_trend"]
Xl = np.column_stack(lin_cols)
yw = res["yw"]
Xlw = demean_by_entity(Xl, d["entity"].to_numpy())
resl = cluster_ols(yw, Xlw, d["entity"].to_numpy(), df_t=G - 1, k_params=G + 4)
resl["names"] = lin_names
resl["Xw"] = Xlw
resl["yw"] = yw
resl["data"] = d
resl["p_within"] = 4
show(resl, "Linear trend model")

fsl = fit_stats(resl)
p("\nlinear model fit: R2_rel(spec)=%.6f  RMSE_rel=%.6f  within R2=%.6f  AIC=%.4f"
  % (fsl["R2_rel_spec"], fsl["RMSE_rel_spec"], fsl["R2_within"], fsl["AIC"]))

# ------------------------------------------------------------------ influence
p("\n" + "=" * 78)
p("ALBUM-LEVEL INFLUENCE ON beta4 (refit with one album excluded)")
p("=" * 78)
i4 = names.index("score_x_week4")
b4 = res["beta"][i4]
infl = []
ents = d["entity"].unique()
for e in ents:
    sub = d[d["entity"] != e]
    r = fit(sub, categorical=False)
    infl.append((e, r["beta"][i4] - b4, r["beta"][i4]))
infl = pd.DataFrame(infl, columns=["entity", "delta_beta4", "beta4_refit"])
infl["pct_of_full"] = 100 * infl["delta_beta4"] / b4
infl = infl.reindex(infl["delta_beta4"].abs().sort_values(ascending=False).index)
p("full-sample beta4: %.6f" % b4)
p("max |delta beta4|: %.6f (%.1f%% of beta4)" % (infl["delta_beta4"].abs().max(),
                                                 abs(infl["pct_of_full"].iloc[0])))
p("albums that flip the sign of beta4:", int(((infl["beta4_refit"] > 0) != (b4 > 0)).sum()))
p("top 10 influential albums:")
p(infl.head(10).round(6).to_string(index=False))
p("share of |delta| from the single largest album: %.1f%%"
  % (100 * infl["delta_beta4"].abs().iloc[0] / infl["delta_beta4"].abs().sum()))

# ------------------------------------------------------------------ save
coef = pd.DataFrame({
    "model": "primary_continuous", "term": names,
    "estimate": res["beta"], "se": res["se"], "t": res["t"], "p": res["p"],
    "ci_lo": res["ci_lo"], "ci_hi": res["ci_hi"],
})
coef.to_csv(os.path.join(OUT, "06_primary_coefs.csv"), index=False)
coefl = pd.DataFrame({
    "model": "linear_trend", "term": lin_names,
    "estimate": resl["beta"], "se": resl["se"], "t": resl["t"], "p": resl["p"],
    "ci_lo": resl["ci_lo"], "ci_hi": resl["ci_hi"],
})
coefl.to_csv(os.path.join(OUT, "06_linear_trend_coefs.csv"), index=False)
infl.to_csv(os.path.join(OUT, "06_influence.csv"), index=False)

summary = dict(N=int(N), G=int(G), K=int(res["K"]), p_within=int(res["p_within"]),
               cr1_factor=float(res["correction"]), df_t=int(res["df_t"]),
               beta2=float(res["beta"][names.index("score_x_week2")]),
               beta3=float(res["beta"][names.index("score_x_week3")]),
               beta4=float(b4),
               se4=float(res["se"][i4]), p4=float(res["p"][i4]),
               fit={k: v for k, v in fs.items() if k not in ("beta_spec_rel", "Xrel")}, fit_linear={k: v for k, v in fsl.items() if k not in ("beta_spec_rel", "Xrel")})
with open(os.path.join(OUT, "06_primary_summary.json"), "w") as f:
    json.dump(summary, f, indent=2)

with open(os.path.join(OUT, "06_primary.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote 06_primary.txt / coefs / influence / summary")
