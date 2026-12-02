"""Step 7: categorical-score four-week retention model.

Same sample, week structure, era and initial-consumption controls, and album FE
as the primary model. Low (<=5.7) and high (>7.7) indicators; medium (5.8-7.7)
is the reference group.

Reports all contrasts, joint Wald tests, pattern classification, and fit.
Writes outputs/07_categorical.txt, outputs/07_categorical_coefs.csv,
outputs/07_contrasts.csv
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


d = pd.read_csv(os.path.join(OUT, "retention4_week.csv"))
d["entity"] = d["mt_artist"].astype(str) + " || " + d["mt_album"].astype(str)
d = d.sort_values(["entity", "t"]).reset_index(drop=True)
G = d["entity"].nunique()
N = len(d)

p("=" * 78)
p("CATEGORICAL-SCORE MODEL")
p("=" * 78)
p(f"N={N}, albums G={G}")
p("\nscore group counts (albums):")
p(d.groupby("cat")["entity"].nunique().to_string())
p("reference group: medium (5.8-7.7); low <=5.7; high >7.7")

# ------------------------------------------------------------------ design
def make_cols(df):
    t = df["t"].to_numpy()
    cols, names = [], []
    for k in range(2, 5):
        cols.append((t == k).astype(float)); names.append(f"week{k}")
    for k in range(2, 5):
        cols.append(df["low"].to_numpy(float) * (t == k)); names.append(f"low_x_week{k}")
        cols.append(df["high"].to_numpy(float) * (t == k)); names.append(f"high_x_week{k}")
    for k in range(2, 5):
        cols.append(df["era_top10"].to_numpy(float) * (t == k)); names.append(f"era_x_week{k}")
    for k in range(2, 5):
        cols.append(df["ln_s1"].to_numpy(float) * (t == k)); names.append(f"init_x_week{k}")
    return np.column_stack(cols), names


def demean(arr, g):
    s = pd.DataFrame(arr)
    s["__g"] = g
    return (s - s.groupby("__g").transform("mean")).drop(columns="__g").to_numpy(float)


X, names = make_cols(d)
y = d["ln_units"].to_numpy(float)
g = d["entity"].to_numpy()
yw = demean(y.reshape(-1, 1), g).ravel()
Xw = demean(X, g)
p_within = Xw.shape[1]
K = G + p_within
res = cluster_ols(yw, Xw, g, df_t=G - 1, k_params=K)
beta, cov, se = res["beta"], res["cov"], res["se"]

p(f"\nwithin params={p_within}  K(CR1)={K}  resid df={N-K}  CR1 factor={res['correction']:.6f}  t df={G-1}")
p("design rank:", int(np.linalg.matrix_rank(Xw)), "/", p_within)

p("\n--- coefficients ---")
p(f"{'term':<16}{'estimate':>12}{'se':>10}{'t':>9}{'p':>11}{'95% CI':>26}")
for i, n in enumerate(names):
    ci = f"[{res['ci_lo'][i]: .5f}, {res['ci_hi'][i]: .5f}]"
    p(f"{n:<16}{beta[i]:>12.5f}{se[i]:>10.5f}{res['t'][i]:>9.3f}{res['p'][i]:>11.4g}{ci:>26}")

# ------------------------------------------------------------------ contrasts
def lincomb(weights, df_t=G - 1):
    w = np.asarray(weights, float)
    est = float(w @ beta)
    v = float(w @ cov @ w)
    s = np.sqrt(max(v, 0))
    t = est / s
    pv = 2 * stats.t.sf(abs(t), df_t)
    crit = stats.t.ppf(0.975, df_t)
    return dict(est=est, se=s, t=t, p=pv, lo=est - crit * s, hi=est + crit * s)

def wvec(**kw):
    v = np.zeros(len(names))
    for k, val in kw.items():
        v[names.index(k)] = val
    return v

rows = []
p("\n" + "=" * 78)
p("CONTRASTS AT EACH WEEK (cluster-robust, t(G-1))")
p("=" * 78)
for k in (2, 3, 4):
    p(f"\n--- week {k} ---")
    pairs = [
        ("low - medium", wvec(**{f"low_x_week{k}": 1.0})),
        ("high - medium", wvec(**{f"high_x_week{k}": 1.0})),
        ("high - low", wvec(**{f"high_x_week{k}": 1.0, f"low_x_week{k}": -1.0})),
        ("curvature (low + high)", wvec(**{f"low_x_week{k}": 1.0, f"high_x_week{k}": 1.0})),
    ]
    for label, w in pairs:
        r = lincomb(w)
        pc = 100 * (np.exp(r["est"]) - 1)
        pc_lo = 100 * (np.exp(r["lo"]) - 1)
        pc_hi = 100 * (np.exp(r["hi"]) - 1)
        p(f"  {label:<24} est={r['est']: .5f}  se={r['se']:.5f}  p={r['p']:.4g}  "
          f"95% CI=[{r['lo']: .5f}, {r['hi']: .5f}]")
        p(f"  {'':<24} proportional change = {pc: .2f}%  95% CI=[{pc_lo: .2f}%, {pc_hi: .2f}%]")
        rows.append(dict(week=k, contrast=label, est=r["est"], se=r["se"], t=r["t"],
                         p=r["p"], ci_lo=r["lo"], ci_hi=r["hi"],
                         pct_change=pc, pct_lo=pc_lo, pct_hi=pc_hi))

# ------------------------------------------------------------------ pattern classification
p("\n--- point-estimate pattern classification (inference is separate) ---")
for k in (2, 3, 4):
    bl = float(lincomb(wvec(**{f"low_x_week{k}": 1.0}))["est"])
    bh = float(lincomb(wvec(**{f"high_x_week{k}": 1.0}))["est"])
    if bl > 0 and bh > 0:
        pat = "U-shaped (low and high above medium)"
    elif bl < 0 and bh < 0:
        pat = "inverted U (low and high below medium)"
    elif bl < 0 < bh:
        pat = "monotonic increasing with score"
    elif bl > 0 > bh:
        pat = "monotonic decreasing with score"
    else:
        pat = "neither"
    p(f"  week {k}: low-medium={bl: .5f}, high-medium={bh: .5f} -> {pat}")

# ------------------------------------------------------------------ joint tests
p("\n" + "=" * 78)
p("JOINT WALD TESTS (same cluster-robust covariance)")
p("=" * 78)

def Rrows(rowspec):
    return np.array([[1.0 if names[j] == t else 0.0 for j in range(len(names))] for t in rowspec])

all6 = [f"{g}_x_week{k}" for g in ("low", "high") for k in (2, 3, 4)]
R6 = Rrows(all6)
w6 = wald_test(beta, cov, R6, G - 1)
p(f"\nall score-category x week terms (6 df): chi2={w6['chi2']:.4f}, p={w6['p_chi2']:.4g}; "
  f"F(6,{G-1})={w6['F']:.4f}, p={w6['p_F']:.4g}")

lin = [f"high_x_week{k}-low_x_week{k}" for k in (2, 3, 4)]
Rlin = np.array([[1.0 if n == f"high_x_week{k}" else (-1.0 if n == f"low_x_week{k}" else 0.0)
                  for n in names] for k in (2, 3, 4)])
wl = wald_test(beta, cov, Rlin, G - 1)
p(f"linear component (high-low) across weeks (3 df): chi2={wl['chi2']:.4f}, p={wl['p_chi2']:.4g}; "
  f"F={wl['F']:.4f}, p={wl['p_F']:.4g}")

Rcur = np.array([[1.0 if n in (f"high_x_week{k}", f"low_x_week{k}") else 0.0
                  for n in names] for k in (2, 3, 4)])
wc = wald_test(beta, cov, Rcur, G - 1)
p(f"curvature component (low+high) across weeks (3 df): chi2={wc['chi2']:.4f}, p={wc['p_chi2']:.4g}; "
  f"F={wc['F']:.4f}, p={wc['p_F']:.4g}")

for k in (2, 3, 4):
    Rk = Rrows([f"low_x_week{k}", f"high_x_week{k}"])
    wk = wald_test(beta, cov, Rk, G - 1)
    p(f"score categories at week {k} (2 df): chi2={wk['chi2']:.4f}, p={wk['p_chi2']:.4g}; "
      f"F={wk['F']:.4f}, p={wk['p_F']:.4g}")

p("\nnumber of tests examined in this section: 7 joint tests (no multiplicity adjustment)")

# ------------------------------------------------------------------ fit
def fit_stats(Xw, yw, yrel, names_):
    resid = yw - Xw @ beta
    SSR = float(resid @ resid)
    SSTw = float(((yw - pd.Series(yw).groupby(g).transform("mean").to_numpy()) ** 2).sum())
    br = np.linalg.lstsq(X, yrel, rcond=None)[0]
    er = yrel - X @ br
    SSRr = float(er @ er)
    SSTr = float(((yrel - yrel.mean()) ** 2).sum())
    return dict(R2_rel=1 - SSRr / SSTr, RMSE_rel=np.sqrt(SSRr / len(yrel)),
                R2_within=1 - SSR / SSTw, SSR=SSR,
                AIC=len(yrel) * np.log(SSR / len(yrel)) + 2 * K)

fs = fit_stats(Xw, yw, d["ln_rel"].to_numpy(float), names)
p("\n--- fit (same definitions as the continuous model) ---")
p(f"  relative-units R2 (spec): {fs['R2_rel']:.6f}")
p(f"  relative-units RMSE: {fs['RMSE_rel']:.6f}")
p(f"  demeaned within R2: {fs['R2_within']:.6f}")
p(f"  AIC (K={K}): {fs['AIC']:.4f}")

# continuous comparison values are read back from the saved summary
import json
with open(os.path.join(OUT, "06_primary_summary.json")) as f:
    cont = json.load(f)
p("\n--- descriptive comparison with the continuous model (same sample) ---")
p(f"  continuous: R2_rel={cont['fit']['R2_rel_spec']:.6f}, RMSE={cont['fit']['RMSE_rel_spec']:.6f}, AIC={cont['fit']['AIC']:.4f}")
p(f"  categorical: R2_rel={fs['R2_rel']:.6f}, RMSE={fs['RMSE_rel']:.6f}, AIC={fs['AIC']:.4f}")
p("  (the continuous score remains the primary regressor; this model is the nonlinearity check)")

# ------------------------------------------------------------------ save
pd.DataFrame({"term": names, "estimate": beta, "se": se, "t": res["t"], "p": res["p"],
              "ci_lo": res["ci_lo"], "ci_hi": res["ci_hi"]}).to_csv(
    os.path.join(OUT, "07_categorical_coefs.csv"), index=False)
pd.DataFrame(rows).to_csv(os.path.join(OUT, "07_contrasts.csv"), index=False)
with open(os.path.join(OUT, "07_categorical.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote 07_categorical.txt / coefs / contrasts")
