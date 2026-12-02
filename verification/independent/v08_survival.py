"""Step 8: chart-survival logistic regressions at weeks 2, 3, 4.

Continuous: logit P(Y_ih=1) = a + b Score + c Era
Categorical: logit P(Y_ih=1) = a + bL Low + bH High + c Era
ML estimates, normal-approximation Wald CIs, no cluster correction.

Also reports convergence, separation diagnostics, McFadden R2, joint Wald tests,
and the three approved sensitivity checks for the continuous specification.

Writes outputs/08_survival.txt and outputs/08_survival.csv
"""

import os
import sys
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import OUT, ensure_out

ensure_out()
lines = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


d = pd.read_csv(os.path.join(OUT, "survival_cohort.csv"))
d["era_top10"] = (d["era"] == "top10").astype(int)
d["low"] = (d["cat"] == "low").astype(int)
d["high"] = (d["cat"] == "high").astype(int)
pages = pd.read_csv(os.path.join(OUT, "02_page_table.csv"))
depth_by_seq = pages.set_index("page_seq")["depth"].to_dict()
year_by_seq = pages.set_index("page_seq")["year"].to_dict()
last_seq = int(pages["page_seq"].max())

p("=" * 78)
p("CHART-SURVIVAL LOGISTIC MODELS")
p("=" * 78)
p(f"regression sample rows: {len(d)}  (top40 + top10; top20 excluded by specification)")
p("top20 excluded:", 3, "(descriptive outcomes reported in 04_samples.txt)")
p("no initial-consumption or entry-rank controls (deliberate restriction)")

rows = []


def fit_logit(df, rhs, label):
    X = sm.add_constant(df[rhs].astype(float), has_constant="add")
    y = df["y"].astype(float)
    try:
        mod = sm.Logit(y, X).fit(disp=0, method="newton", maxiter=200)
        conv = bool(mod.mle_retvals.get("converged", True))
    except Exception as e:
        p(f"  !! {label}: estimation failed: {e}")
        return None
    return mod, conv


def separation_report(df, mod, rhs, label):
    """Report convergence and separation diagnostics for one fitted model."""
    pv = mod.predict()
    p(f"    convergence: {mod.mle_retvals.get('converged')} "
      f"(iterations {mod.mle_retvals.get('iterations')})")
    p(f"    log-likelihood: {mod.llf:.4f}")
    p(f"    fitted probability range: [{pv.min():.4f}, {pv.max():.4f}]")
    p(f"    max |gradient|: {np.abs(mod.model.score(mod.params)).max():.3e}")
    try:
        H = mod.model.hessian(mod.params)
        p(f"    Hessian condition number: {np.linalg.cond(H):.3e}")
    except Exception:
        p("    Hessian condition number: not available")

    if rhs == ["low", "high", "era_top10"]:
        cells = df.groupby(["low", "high", "era_top10"])["y"].agg(["size", "sum"])
        cells["non_events"] = cells["size"] - cells["sum"]
        p("    outcome by the six score x era cells:")
        p("    " + cells.to_string().replace("\n", "\n    "))
        zero_cells = cells[(cells["sum"] == 0) | (cells["non_events"] == 0)]
        p(f"    cells with zero events or zero non-events: {len(zero_cells)}")
        if len(zero_cells):
            p("    WARNING: possible (quasi-)separation in the cells above")
    else:
        # coarse score bins; rating has 84 distinct values, so one cell per value
        # is sparse by construction and is not evidence of separation
        df2 = df.copy()
        df2["score_bin"] = pd.cut(df2["rating"], [-0.01, 4.0, 5.7, 6.5, 7.7, 8.5, 10.01],
                                  labels=["<=4.0", "4.1-5.7", "5.8-6.5", "6.6-7.7", "7.8-8.5", ">8.5"])
        cells = df2.groupby(["score_bin", "era_top10"], observed=True)["y"].agg(["size", "sum"])
        cells["non_events"] = cells["size"] - cells["sum"]
        p("    outcome by coarse score bin x era:")
        p("    " + cells.to_string().replace("\n", "\n    "))
        zero_cells = cells[(cells["sum"] == 0) | (cells["non_events"] == 0)]
        p(f"    coarse cells with zero events or zero non-events: {len(zero_cells)}")

    sep = (pv.min() < 1e-6) or (pv.max() > 1 - 1e-6)
    p(f"    separation flag (fitted probability within 1e-6 of 0 or 1): {sep}")
    return pv


# ------------------------------------------------------------------ main models
for h in (2, 3, 4):
    p("\n" + "=" * 78)
    p(f"HORIZON {h}: continuous score and categorical score")
    p("=" * 78)
    df = d[d[f"y{h}"].notna()].copy()
    df["y"] = df[f"y{h}"].astype(float)
    n = len(df)
    ev = int(df["y"].sum())
    p(f"N={n}  events={ev}  non-events={n-ev}  censored={int(d[f'censored_h{h}'].sum())}")

    for spec, rhs, terms in [
        ("continuous", ["rating", "era_top10"], ["rating", "era_top10"]),
        ("categorical", ["low", "high", "era_top10"], ["low", "high", "era_top10"]),
    ]:
        p(f"\n--- {spec} specification ---")
        out = fit_logit(df, rhs, f"{spec} h{h}")
        if out is None:
            continue
        mod, conv = out
        pv = separation_report(df, mod, rhs, f"{spec} h{h}")
        # McFadden
        y = df["y"].to_numpy(float)
        ll1 = mod.llf
        p0 = y.mean()
        ll0 = float(np.sum(y * np.log(p0) + (1 - y) * np.log(1 - p0)))
        mcf = 1 - ll1 / ll0
        p(f"    McFadden pseudo-R2: {mcf:.4f}")
        p(f"    {'term':<14}{'coef':>10}{'se':>10}{'z':>8}{'p':>10}{'OR':>10}{'95% CI for OR':>26}")
        for t in terms:
            b = mod.params[t]
            s = mod.bse[t]
            z = b / s
            pv2 = 2 * stats.norm.sf(abs(z))
            lo, hi = np.exp(b - 1.96 * s), np.exp(b + 1.96 * s)
            p(f"    {t:<14}{b:>10.4f}{s:>10.4f}{z:>8.3f}{pv2:>10.4g}{np.exp(b):>10.4f}"
              f"{'[' + f'{lo:.4f}, {hi:.4f}' + ']':>26}")
            rows.append(dict(horizon=h, spec=spec, term=t, coef=b, se=s, z=z, p=pv2,
                             odds_ratio=np.exp(b), or_lo=lo, or_hi=hi,
                             n=n, events=ev, mcfadden=mcf, converged=conv))
        # joint Wald tests
        if spec == "categorical":
            R = np.zeros((2, len(mod.params)))
            idx = list(mod.params.index)
            R[0, idx.index("low")] = 1
            R[1, idx.index("high")] = 1
            w = mod.wald_test(R, scalar=True)
            p(f"    joint Wald, score categories (2 df): chi2={float(w.statistic):.4f}, p={float(w.pvalue):.4g}")
            R2 = np.zeros((1, len(mod.params)))
            R2[0, idx.index("era_top10")] = 1
            w2 = mod.wald_test(R2, scalar=True)
            p(f"    joint Wald, era (1 df): chi2={float(w2.statistic):.4f}, p={float(w2.pvalue):.4g}")
        else:
            R = np.zeros((1, len(mod.params)))
            idx = list(mod.params.index)
            R[0, idx.index("rating")] = 1
            w = mod.wald_test(R, scalar=True)
            p(f"    joint Wald, score (1 df): chi2={float(w.statistic):.4f}, p={float(w.pvalue):.4g}")
            R2 = np.zeros((1, len(mod.params)))
            R2[0, idx.index("era_top10")] = 1
            w2 = mod.wald_test(R2, scalar=True)
            p(f"    joint Wald, era (1 df): chi2={float(w2.statistic):.4f}, p={float(w2.pvalue):.4g}")

# ------------------------------------------------------------------ predicted probabilities (week 4)
p("\n" + "=" * 78)
p("PREDICTED WEEK-4 SURVIVAL PROBABILITIES (descriptive; fitted model)")
p("=" * 78)
df4 = d[d["y4"].notna()].copy()
df4["y"] = df4["y4"].astype(float)
mod4, _ = fit_logit(df4, ["rating", "era_top10"], "pred h4")
p("continuous model, grid rating in {4,6,8,10} x era in {top40, top10}:")
for era_val, era_name in [(0, "top40"), (1, "top10")]:
    for r in (4, 6, 8, 10):
        x = pd.DataFrame({"const": [1.0], "rating": [float(r)], "era_top10": [float(era_val)]})
        pr = float(mod4.predict(x)[0])
        p(f"  rating={r:4.1f}  era={era_name:<6}  P(survive week 4)={pr:.4f}")

# ------------------------------------------------------------------ sensitivity
p("\n" + "=" * 78)
p("SENSITIVITY CHECKS FOR THE CONTINUOUS SURVIVAL MODEL")
p("=" * 78)

def sens(df, mask, label, h):
    sub = df[mask].copy()
    n = len(sub)
    ev = int(sub["y"].sum())
    if sub["y"].nunique() < 2:
        p(f"  {label}: N={n} events={ev} -- outcome constant, model not estimable")
        return
    out = fit_logit(sub, ["rating", "era_top10"], label)
    if out is None:
        return
    mod, conv = out
    b = mod.params["rating"]; s = mod.bse["rating"]
    lo, hi = np.exp(b - 1.96 * s), np.exp(b + 1.96 * s)
    p(f"  {label}: N={n} events={ev}  OR={np.exp(b):.4f}  "
      f"95% CI=[{lo:.4f}, {hi:.4f}]  p={2*stats.norm.sf(abs(b/s)):.4g}  converged={conv}")

for h in (2, 3, 4):
    p(f"\n--- horizon {h} ---")
    df = d[d[f"y{h}"].notna()].copy()
    df["y"] = df[f"y{h}"].astype(float)
    # baseline
    out = fit_logit(df, ["rating", "era_top10"], f"baseline h{h}")
    mod, conv = out
    b = mod.params["rating"]; s = mod.bse["rating"]
    p(f"  baseline: N={len(df)} events={int(df['y'].sum())}  OR={np.exp(b):.4f}  "
      f"95% CI=[{np.exp(b-1.96*s):.4f}, {np.exp(b+1.96*s):.4f}]  "
      f"p={2*stats.norm.sf(abs(b/s)):.4g}")

    # 1. windows crossing a chart-depth change
    cross = []
    for e in df["entry_page_seq"].astype(int):
        depths = {depth_by_seq.get(e + j) for j in range(h)}
        cross.append(len(depths) > 1)
    cross = np.array(cross)
    p(f"  windows crossing a depth change: {int(cross.sum())}")
    sens(df, ~cross, "exclude depth-change windows", h)

    # 2. review-to-entry gap > 365 days
    gap = df["days_review_to_entry"] > 365
    p(f"  entries with gap > 365 days: {int(gap.sum())}")
    sens(df, ~gap, "exclude gap > 365 days", h)

    # 3. earliest chart year (2004)
    y2004 = df["entry_page_seq"].map(year_by_seq) == 2004
    p(f"  entries in 2004: {int(y2004.sum())}")
    sens(df, ~y2004, "exclude 2004 entries", h)

# ------------------------------------------------------------------ save
pd.DataFrame(rows).to_csv(os.path.join(OUT, "08_survival.csv"), index=False)
with open(os.path.join(OUT, "08_survival.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote 08_survival.txt / 08_survival.csv")
