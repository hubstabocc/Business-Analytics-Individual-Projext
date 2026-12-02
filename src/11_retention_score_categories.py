# 11_retention_score_categories.py
#
# Reads:  data/derived/retention_sample_week.csv
#         data/derived/retention_album_summary.csv
# Writes: results/retention_category_coefficients.csv
#         results/retention_category_contrasts.csv
#         results/retention_category_joint_tests.csv
#         results/retention_category_fit.csv
#         results/retention_category_pattern.csv
#         results/retention_category_diagnostics.csv
#
# Stage 2: categorical score-group x week interactions (H2 nonlinearity).
#
# Same 338-album sample, week structure and controls as Stage 1
# (src/10_baseline_retention_regression.py), with the continuous
# Score x week block replaced by Low x week and High x week, so that
# **medium is the reference score group**:
#
#   ln(S_it) = alpha_i
#            + sum_k d_k 1[week=k]
#            + sum_k bL_k (Low_i  x 1[week=k])
#            + sum_k bH_k (High_i x 1[week=k])
#            + sum_k g_k  (Era_i  x 1[week=k])
#            + sum_k h_k  (ln S_i1 x 1[week=k]) + e_it,   k = 2,3,4
#
# Week 1 is the time reference, so every week term is a change relative to
# week 1. Album fixed effects absorb the score-group, era and ln(S_i1) main
# effects; only their week interactions are identified.
#
# Score categories are the existing fixed matched-review cutoffs
# (low <= 5.7, medium 5.7-7.7, high > 7.7) taken from analysis_panel.csv via
# script 08. They are NOT recomputed here; counts are asserted.
#
# Contrasts at week k (k = 2,3,4):
#   low - medium  = bL_k
#   high - medium = bH_k
#   high - low    = bH_k - bL_k  (covariance-aware linear combination)
#   low + high    = bL_k + bH_k  (quadratic contrast: curvature)
# The curvature contrast separates a monotonic score ordering (curvature 0)
# from a U-shape (positive) or inverted U (negative).
#
# Inference: album-clustered CR1 SEs, t(G-1) = t(306), as in Stage 1.
#
# No robustness sample, no survival analysis, no nonlinear continuous
# specification, no causal claim. No raw data edited. No stochastic step.

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

WEEK = "data/derived/retention_sample_week.csv"
ALBUM = "data/derived/retention_album_summary.csv"

OUT_COEF = "results/retention_category_coefficients.csv"
OUT_CONTRAST = "results/retention_category_contrasts.csv"
OUT_JOINT = "results/retention_category_joint_tests.csv"
OUT_FIT = "results/retention_category_fit.csv"
OUT_PATTERN = "results/retention_category_pattern.csv"
OUT_DIAG = "results/retention_category_diagnostics.csv"

SEED = 20261127

WEEKS = [2, 3, 4]
CATS = ["low", "medium", "high"]

TERM_LABEL = {
    "w2": "week-2 change vs week 1 (medium group, top-40, mean ln S1)",
    "w3": "week-3 change vs week 1 (medium group, top-40, mean ln S1)",
    "w4": "week-4 change vs week 1 (medium group, top-40, mean ln S1)",
    "low_w2": "low vs medium: extra week-2 change",
    "low_w3": "low vs medium: extra week-3 change",
    "low_w4": "low vs medium: extra week-4 change",
    "high_w2": "high vs medium: extra week-2 change",
    "high_w3": "high vs medium: extra week-3 change",
    "high_w4": "high vs medium: extra week-4 change",
    "top10_w2": "extra week-2 change, top-10 vs top-40 era",
    "top10_w3": "extra week-3 change, top-10 vs top-40 era",
    "top10_w4": "extra week-4 change, top-10 vs top-40 era",
    "lns1_w2": "extra week-2 change per 1 log point of initial consumption",
    "lns1_w3": "extra week-3 change per 1 log point of initial consumption",
    "lns1_w4": "extra week-4 change per 1 log point of initial consumption",
}


def fmt_p(p: float) -> float:
    """Keep small p-values readable instead of rounding them to 0.0."""
    return float(f"{p:.3g}") if p < 1e-6 else round(p, 6)


def build_design(df: pd.DataFrame, lns1_c: np.ndarray, ref: str):
    """Album dummies + week dummies + category, era and ln S1 interactions."""
    albums = sorted(df["album_id"].unique())
    dummies = pd.get_dummies(df["album_id"], dtype=float)
    dummies = dummies.reindex(columns=albums, fill_value=0.0)

    blocks = [dummies.to_numpy()]
    names = [f"alb_{a}" for a in albums]

    for k in WEEKS:
        blocks.append((df["week"] == k).to_numpy(dtype=float)[:, None])
        names.append(f"w{k}")

    others = [c for c in CATS if c != ref]
    for cat in others:
        for k in WEEKS:
            d = (df["week"] == k).to_numpy(dtype=float)
            blocks.append(((df["score_category"] == cat).to_numpy(dtype=float) * d)[:, None])
            names.append(f"{cat}_w{k}")

    for k in WEEKS:
        d = (df["week"] == k).to_numpy(dtype=float)
        blocks.append(((df["era"] == "top10").to_numpy(dtype=float) * d)[:, None])
        names.append(f"top10_w{k}")

    for k in WEEKS:
        d = (df["week"] == k).to_numpy(dtype=float)
        blocks.append((lns1_c * d)[:, None])
        names.append(f"lns1_w{k}")

    return np.column_stack(blocks), names


def within_transform(M: np.ndarray, groups: np.ndarray) -> np.ndarray:
    out = np.empty_like(M, dtype=float)
    for g in np.unique(groups):
        m = groups == g
        out[m] = M[m] - M[m].mean(axis=0)
    return out


def vif_table(M: np.ndarray, names: list[str]) -> pd.DataFrame:
    rows = []
    for j, name in enumerate(names):
        others = np.delete(M, j, axis=1)
        beta, *_ = np.linalg.lstsq(others, M[:, j], rcond=None)
        resid = M[:, j] - others @ beta
        ss_res = float(resid @ resid)
        ss_tot = float(((M[:, j] - M[:, j].mean()) ** 2).sum())
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan
        rows.append(
            {
                "term": name,
                "vif": round(1.0 / (1.0 - r2), 4) if r2 < 1 else np.inf,
                "r2_on_other_terms": round(r2, 6),
            }
        )
    return pd.DataFrame(rows)


def lincomb(res, names: list[str], weights: dict[str, float]) -> tuple[float, float]:
    """Estimate and clustered SE of a linear combination of coefficients."""
    idx = [names.index(t) for t in weights]
    w = np.array(list(weights.values()), dtype=float)
    est = float(w @ res.params[idx])
    V = res.cov_params()[np.ix_(idx, idx)]
    se = float(np.sqrt(w @ V @ w))
    return est, se


def main() -> None:
    np.random.seed(SEED)

    week = pd.read_csv(
        WEEK,
        parse_dates=["chart_date", "reviewed", "entry_chart_date"],
    )
    album = pd.read_csv(
        ALBUM, parse_dates=["reviewed", "entry_chart_date"]
    )

    print(f"Album-weeks read: {len(week)}")
    print(f"Albums read:      {len(album)}")

    assert len(week) == 1352, f"expected 1,352 album-weeks, got {len(week)}"
    assert len(album) == 338, f"expected 338 albums, got {len(album)}"
    assert week.groupby("album_id").size().eq(4).all()
    assert not week.duplicated(["album_id", "week"]).any()
    assert week["week"].isin([1, 2, 3, 4]).all()
    assert week["weekly_units"].gt(0).all()
    assert week["initial_units"].gt(0).all()
    assert week["rating"].notna().all()
    assert week["era"].isin(["top40", "top10"]).all()
    assert set(week["score_category"].unique()) == set(CATS)

    counts = (
        week.drop_duplicates("album_id")["score_category"]
        .value_counts()
        .to_dict()
    )
    assert counts == {"medium": 169, "low": 82, "high": 87}, counts
    print(f"Score groups: {counts}")

    n_before = len(week)
    used = week.dropna(
        subset=["log_relative_units", "score_category", "initial_units", "era"]
    )
    print(
        f"Rows dropped for missing analysis variables: {n_before - len(used)} "
        "(none expected; all four weeks of every album are complete)"
    )
    assert len(used) == n_before
    week = used.sort_values(["album_id", "week"]).reset_index(drop=True)

    lns1_mean = float(np.log(week["initial_units"]).mean())
    week["lns1_c"] = np.log(week["initial_units"]) - lns1_mean

    lns1_c = week["lns1_c"].to_numpy(dtype=float)
    groups = week["album_id"].to_numpy()
    y = np.log(week["weekly_units"].to_numpy(dtype=float))
    y_rel = week["log_relative_units"].to_numpy(dtype=float)

    # ------------------------------------------------- primary (medium ref)
    X, names = build_design(week, lns1_c, ref="medium")
    res = sm.OLS(y, X).fit(
        cov_type="cluster", cov_kwds={"groups": groups}
    )
    n_obs, k_params = X.shape
    n_clusters = int(pd.Series(groups).nunique())
    t_df = n_clusters - 1
    print(
        f"\nCategorical model: N={n_obs}, albums={n_clusters}, "
        f"parameters={k_params}, residual df={n_obs - k_params}"
    )

    within_terms = [f"w{k}" for k in WEEKS] + [
        f"{c}_w{k}" for c in ["low", "high"] for k in WEEKS
    ] + [f"top10_w{k}" for k in WEEKS] + [f"lns1_w{k}" for k in WEEKS]
    w_idx = [names.index(t) for t in within_terms]

    # ---- identification and implementation checks ----
    rank = int(np.linalg.matrix_rank(X))
    Xw = within_transform(X[:, w_idx], groups)
    within_rank = int(np.linalg.matrix_rank(Xw))
    assert rank == k_params, f"design not full rank: {rank} < {k_params}"
    assert within_rank == len(within_terms)

    XtX_inv = np.linalg.inv(X.T @ X)
    u = res.resid
    meat = np.zeros((k_params, k_params))
    for g in np.unique(groups):
        m = groups == g
        s = X[m].T @ u[m]
        meat += np.outer(s, s)
    V_raw = XtX_inv @ meat @ XtX_inv
    ratio = res.cov_params() / V_raw
    emp_corr = float(np.median(ratio[np.abs(V_raw) > 1e-12]))
    max_cov_diff = float(np.max(np.abs(V_raw * emp_corr - res.cov_params())))
    assert max_cov_diff < 1e-9, f"cluster covariance mismatch: {max_cov_diff}"
    corr = (n_clusters / (n_clusters - 1.0)) * (
        (n_obs - 1.0) / (n_obs - k_params)
    )
    assert abs(emp_corr - corr) < 1e-6, f"unexpected factor: {emp_corr} vs {corr}"

    res_rel = sm.OLS(y_rel, X[:, w_idx]).fit(
        cov_type="cluster", cov_kwds={"groups": groups}
    )
    coef_diff = float(np.max(np.abs(res_rel.params - res.params[w_idx])))
    assert coef_diff < 1e-8, f"relative-units coefficients differ: {coef_diff}"

    vif = vif_table(Xw, within_terms)
    norms = np.linalg.norm(Xw, axis=0)
    cond_norm = float(np.linalg.cond(Xw / norms))

    # ---- fit ----
    ssr = float(res.ssr)
    sst_levels = float(((y - y.mean()) ** 2).sum())
    ssr_rel = float(res_rel.ssr)
    sst_rel = float(((y_rel - y_rel.mean()) ** 2).sum())
    r2_levels = 1.0 - ssr / sst_levels
    r2_within = 1.0 - ssr_rel / sst_rel
    r2_within_adj = 1.0 - (1.0 - r2_within) * (n_obs - 1) / (
        n_obs - len(within_terms) - 1
    )
    rmse_rel = float(np.sqrt(ssr_rel / (n_obs - len(within_terms))))
    sigma_levels = float(np.sqrt(ssr / (n_obs - k_params)))

    # ---- coefficient table ----
    crit = float(stats.t.ppf(0.975, t_df))
    coef_rows = []
    for term in within_terms:
        j = names.index(term)
        est = float(res.params[j])
        se = float(res.bse[j])
        tstat = est / se
        coef_rows.append(
            {
                "term": term,
                "description": TERM_LABEL[term],
                "estimate": round(est, 6),
                "std_error": round(se, 6),
                "ci95_low": round(est - crit * se, 6),
                "ci95_high": round(est + crit * se, 6),
                "t_stat": round(tstat, 4),
                "p_value": fmt_p(float(2.0 * stats.t.sf(abs(tstat), t_df))),
            }
        )
    coef = pd.DataFrame(coef_rows)
    coef.to_csv(OUT_COEF, index=False)

    # ---- contrasts ----
    contrast_defs = {
        "low_minus_medium": (
            {"low": 1.0},
            "low vs medium: extra log consumption change vs week 1",
        ),
        "high_minus_medium": (
            {"high": 1.0},
            "high vs medium: extra log consumption change vs week 1",
        ),
        "high_minus_low": (
            {"high": 1.0, "low": -1.0},
            "high vs low: extra log consumption change vs week 1",
        ),
        "curvature_low_plus_high": (
            {"low": 1.0, "high": 1.0},
            "quadratic contrast (low + high): positive = both extremes above "
            "medium (U-shape), negative = both below (inverted U), zero = "
            "linear in the score ordering",
        ),
    }
    mean_log_by_week = week.groupby("week")["log_relative_units"].mean()
    contrast_rows = []
    contrast_full: dict[tuple[int, str], tuple[float, float]] = {}
    for k in WEEKS:
        for label, (weights, desc) in contrast_defs.items():
            w = {f"{t}_w{k}": v for t, v in weights.items()}
            est, se = lincomb(res, names, w)
            contrast_full[(k, label)] = (est, se)
            lo = est - crit * se
            hi = est + crit * se
            tstat = est / se
            mean_log = float(mean_log_by_week.loc[k])
            contrast_rows.append(
                {
                    "week": k,
                    "contrast": label,
                    "estimate": round(est, 6),
                    "std_error": round(se, 6),
                    "ci95_low": round(lo, 6),
                    "ci95_high": round(hi, 6),
                    "p_value": fmt_p(float(2.0 * stats.t.sf(abs(tstat), t_df))),
                    "pct_change": round(100.0 * (np.exp(est) - 1.0), 4),
                    "pct_ci_low": round(100.0 * (np.exp(lo) - 1.0), 4),
                    "pct_ci_high": round(100.0 * (np.exp(hi) - 1.0), 4),
                    "mean_log_retention_week": round(mean_log, 6),
                    "share_of_mean_decline": round(abs(est) / abs(mean_log), 4),
                    "description": desc,
                }
            )
    contrasts = pd.DataFrame(contrast_rows)
    contrasts.to_csv(OUT_CONTRAST, index=False)

    # Implementation check: reparameterise with low as reference; the high
    # coefficient is then exactly high - low.
    Xl, names_l = build_design(week, lns1_c, ref="low")
    res_l = sm.OLS(y, Xl).fit(cov_type="cluster", cov_kwds={"groups": groups})
    check_rows = []
    for k in WEEKS:
        j = names_l.index(f"high_w{k}")
        est_ref, se_ref = contrast_full[(k, "high_minus_low")]
        check_rows.append(
            {
                "week": k,
                "coef_diff": abs(float(res_l.params[j]) - est_ref),
                "se_diff": abs(float(res_l.bse[j]) - se_ref),
            }
        )
    check = pd.DataFrame(check_rows)
    assert check["coef_diff"].max() < 1e-9
    assert check["se_diff"].max() < 1e-9

    # ---- joint tests ----
    def wald(rows: list[dict[str, float]]):
        R = np.zeros((len(rows), k_params))
        for r, weights in enumerate(rows):
            for term, wt in weights.items():
                R[r, names.index(term)] = wt
        w = res.wald_test(R, scalar=True)
        return float(w.statistic), len(rows), float(w.pvalue)

    joint_defs = [
        (
            "score_category_x_week_all",
            [{f"{c}_w{k}": 1.0} for c in ["low", "high"] for k in WEEKS],
        ),
        (
            "linear_component_all_weeks",
            [{f"high_w{k}": 1.0, f"low_w{k}": -1.0} for k in WEEKS],
        ),
        (
            "curvature_all_weeks",
            [{f"high_w{k}": 1.0, f"low_w{k}": 1.0} for k in WEEKS],
        ),
        (
            "score_category_x_week2",
            [{f"{c}_w2": 1.0} for c in ["low", "high"]],
        ),
        (
            "score_category_x_week3",
            [{f"{c}_w3": 1.0} for c in ["low", "high"]],
        ),
        (
            "score_category_x_week4",
            [{f"{c}_w4": 1.0} for c in ["low", "high"]],
        ),
        ("low_x_week_all", [{f"low_w{k}": 1.0} for k in WEEKS]),
        ("high_x_week_all", [{f"high_w{k}": 1.0} for k in WEEKS]),
        ("era_x_week", [{f"top10_w{k}": 1.0} for k in WEEKS]),
        ("lns1_x_week", [{f"lns1_w{k}": 1.0} for k in WEEKS]),
        ("week_main", [{f"w{k}": 1.0} for k in WEEKS]),
    ]
    joint_rows = []
    for label, rows in joint_defs:
        stat, df, p = wald(rows)
        joint_rows.append(
            {
                "block": label,
                "terms": "; ".join(
                    " + ".join(f"{wt:g}*{t}" for t, wt in r.items())
                    for r in rows
                ),
                "df": df,
                "wald_chi2": round(stat, 4),
                "p_value": fmt_p(p),
            }
        )
    pd.DataFrame(joint_rows).to_csv(OUT_JOINT, index=False)

    # ---- fit table ----
    fit_row = {
        "model": "categorical_score_medium_ref",
        "n_obs": n_obs,
        "n_albums": n_clusters,
        "n_low": counts["low"],
        "n_medium": counts["medium"],
        "n_high": counts["high"],
        "n_parameters": k_params,
        "residual_df": n_obs - k_params,
        "r2_levels": round(r2_levels, 6),
        "r2_within": round(r2_within, 6),
        "r2_within_adj": round(r2_within_adj, 6),
        "rmse_within_log": round(rmse_rel, 6),
        "sigma_levels": round(sigma_levels, 6),
        "log_likelihood": round(float(res.llf), 3),
        "aic": round(float(res.aic), 3),
        "bic": round(float(res.bic), 3),
        "cov_type": "album-cluster CR1",
        "small_sample_correction": round(corr, 6),
        "inference_df": t_df,
    }
    pd.DataFrame([fit_row]).to_csv(OUT_FIT, index=False)

    # ---- pattern by week (point estimates) ----
    pattern_rows = []
    for k in WEEKS:
        bL = float(res.params[names.index(f"low_w{k}")])
        bH = float(res.params[names.index(f"high_w{k}")])
        if bL < 0 and bH > 0:
            label = "monotonic_increasing"
        elif bL > 0 and bH < 0:
            label = "monotonic_decreasing"
        elif bL > 0 and bH > 0:
            label = "u_shaped"
        elif bL < 0 and bH < 0:
            label = "inverted_u"
        else:
            label = "neither"
        pattern_rows.append(
            {
                "week": k,
                "low_minus_medium": round(bL, 6),
                "high_minus_medium": round(bH, 6),
                "high_minus_low": round(bH - bL, 6),
                "curvature_low_plus_high": round(bL + bH, 6),
                "pattern_by_point_estimate": label,
                "note": (
                    "classification uses point estimates only; see contrast "
                    "CIs and joint tests for whether the pattern is "
                    "distinguishable from no association"
                ),
            }
        )
    pd.DataFrame(pattern_rows).to_csv(OUT_PATTERN, index=False)

    # ---- diagnostics ----
    max_vif_row = vif.loc[vif["vif"].idxmax()]
    diag_rows = [
        ("n_obs", n_obs, "album-weeks used"),
        ("n_albums", n_clusters, "album clusters"),
        ("n_low", counts["low"], "albums"),
        ("n_medium", counts["medium"], "reference group"),
        ("n_high", counts["high"], "albums"),
        ("n_parameters", k_params, "album dummies + 15 week/interaction terms"),
        ("design_rank", rank, "must equal n_parameters"),
        ("within_design_rank", within_rank, "rank of the 15 demeaned regressors"),
        ("residual_df", n_obs - k_params, "N - K"),
        ("obs_per_album_min", int(week.groupby("album_id").size().min()), ""),
        ("obs_per_album_max", int(week.groupby("album_id").size().max()), ""),
        ("condition_number_normalized", round(cond_norm, 4),
         "within-transformed regressors, columns scaled to unit norm"),
        ("max_vif", float(max_vif_row["vif"]), f"term: {max_vif_row['term']}"),
        ("cluster_cov_max_abs_diff", max_cov_diff,
         "manual vs statsmodels clustered covariance"),
        ("relative_model_max_abs_coef_diff", coef_diff,
         "levels-with-FE vs log-relative-units coefficients"),
        ("contrast_coef_check_max_abs_diff", float(check["coef_diff"].max()),
         "high-minus-low vs low-reference reparameterisation"),
        ("contrast_se_check_max_abs_diff", float(check["se_diff"].max()),
         "high-minus-low SE vs low-reference reparameterisation"),
        ("small_sample_correction", round(corr, 6), "G/(G-1) * (N-1)/(N-K)"),
        ("lns1_centering_value", round(lns1_mean, 6),
         "sample mean of ln(initial units)"),
    ]
    pd.DataFrame(diag_rows, columns=["metric", "value", "note"]).to_csv(
        OUT_DIAG, index=False
    )

    # ------------------------------------------------------------- print
    print("\nCoefficients (medium group and week 1 are references):")
    print(
        coef[["term", "estimate", "std_error", "ci95_low", "ci95_high", "p_value"]]
        .to_string(index=False)
    )

    print("\nContrasts:")
    print(
        contrasts[
            ["week", "contrast", "estimate", "std_error", "ci95_low",
             "ci95_high", "p_value", "pct_change"]
        ].to_string(index=False)
    )

    print("\nJoint tests:")
    print(
        pd.DataFrame(joint_rows)[["block", "df", "wald_chi2", "p_value"]]
        .to_string(index=False)
    )

    print("\nPattern by week (point estimates):")
    print(pd.DataFrame(pattern_rows).drop(columns=["note"]).to_string(index=False))

    print("\nFit:")
    print(
        pd.DataFrame([fit_row])[
            ["model", "n_obs", "n_albums", "n_parameters", "r2_within",
             "rmse_within_log", "aic", "bic"]
        ].to_string(index=False)
    )
    print(f"Condition number (normalized): {cond_norm:.3f}")
    print(f"Max VIF: {max_vif_row['vif']:.4f} ({max_vif_row['term']})")

    print("\nSaved:")
    for path in [OUT_COEF, OUT_CONTRAST, OUT_JOINT, OUT_FIT, OUT_PATTERN, OUT_DIAG]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
