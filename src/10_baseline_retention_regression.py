# 10_baseline_retention_regression.py
#
# Reads:  data/derived/retention_sample_week.csv
#         data/derived/retention_album_summary.csv
# Writes: results/retention_baseline_coefficients.csv
#         results/retention_baseline_fit.csv
#         results/retention_baseline_diagnostics.csv
#         results/retention_baseline_joint_tests.csv
#         results/retention_baseline_magnitudes.csv
#         results/retention_baseline_linear_comparison.csv
#         results/retention_baseline_regressor_correlation.csv
#         results/retention_baseline_influence.csv
#         results/retention_baseline_fit_by_week.csv
#
# Stage 1 baseline: the approved primary four-week panel regression.
#
#   ln(S_it) = alpha_i
#            + sum_{k=2..4} d_k * 1[week = k]
#            + sum_{k=2..4} b_k * (Score_i x 1[week = k])
#            + sum_{k=2..4} g_k * (Era_i   x 1[week = k])
#            + sum_{k=2..4} h_k * (ln S_i1 x 1[week = k])
#            + e_it
#
# alpha_i are album fixed effects (one dummy per album, no separate constant;
# each album dummy is that album's week-1 log-consumption intercept). Week 1 is
# the reference period, so every reported week term is a change relative to
# week 1. Score, era and ln(S_i1) main effects are absorbed by the album fixed
# effects and are therefore not separately identified; only their week
# interactions are. This is the identification restriction, not a modelling
# shortcut.
#
# Score and ln(S_i1) are centred at their sample means. Centring changes only
# the interpretation of the week terms (trajectory of a mean-rated, mean-scale,
# top-40 album); it does not change b_k, g_k or h_k because the added terms are
# linear combinations of existing columns.
#
# Inference: album-clustered (CR1-type) standard errors with the finite-sample
# correction G/(G-1) * (N-1)/(N-K), G = 338 album clusters, K = 350 parameters.
# Confidence intervals and p-values use a t distribution with G-1 = 306 degrees
# of freedom (the usual cluster-robust convention); normal-based inference is
# numerically almost identical at this df.
#
# The second, labelled "linear" model is the literal plan.md section 5 formula
# with a single (t-1) term. It is reported as a functional-form comparison, not
# as a robustness stage: the descriptive work showed the decline is strongly
# nonlinear, so the linear form forces equal weekly declines.
#
# No nonlinear model, no robustness sample, no survival analysis, no causal
# claim. No raw data edited. No stochastic step: SEED is set only for form.

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

WEEK = "data/derived/retention_sample_week.csv"
ALBUM = "data/derived/retention_album_summary.csv"

OUT_COEF = "results/retention_baseline_coefficients.csv"
OUT_FIT = "results/retention_baseline_fit.csv"
OUT_DIAG = "results/retention_baseline_diagnostics.csv"
OUT_JOINT = "results/retention_baseline_joint_tests.csv"
OUT_MAG = "results/retention_baseline_magnitudes.csv"
OUT_LIN = "results/retention_baseline_linear_comparison.csv"
OUT_CORR = "results/retention_baseline_regressor_correlation.csv"
OUT_INFL = "results/retention_baseline_influence.csv"
OUT_FITWEEK = "results/retention_baseline_fit_by_week.csv"

SEED = 20261127

WEEKS = [2, 3, 4]
TERM_LABEL = {
    "w2": "week-2 change vs week 1 (mean rating, top-40, mean ln S1)",
    "w3": "week-3 change vs week 1 (mean rating, top-40, mean ln S1)",
    "w4": "week-4 change vs week 1 (mean rating, top-40, mean ln S1)",
    "rating_w2": "extra week-2 change per 1.0 rating point",
    "rating_w3": "extra week-3 change per 1.0 rating point",
    "rating_w4": "extra week-4 change per 1.0 rating point",
    "top10_w2": "extra week-2 change, top-10 vs top-40 era",
    "top10_w3": "extra week-3 change, top-10 vs top-40 era",
    "top10_w4": "extra week-4 change, top-10 vs top-40 era",
    "lns1_w2": "extra week-2 change per 1 log point of initial consumption",
    "lns1_w3": "extra week-3 change per 1 log point of initial consumption",
    "lns1_w4": "extra week-4 change per 1 log point of initial consumption",
    "trend": "(t-1): log change per additional week (mean rating, top-40, mean ln S1)",
    "rating_trend": "(Score x (t-1)): extra log change per week per 1.0 rating point",
    "top10_trend": "(top-10 x (t-1)): extra log change per week vs top-40",
    "lns1_trend": "(ln S1 x (t-1)): extra log change per week per 1 log point",
}


def design_saturated(df: pd.DataFrame, rating_c: np.ndarray, lns1_c: np.ndarray) -> tuple[np.ndarray, list[str]]:
    """Album dummies + week dummies + three interaction blocks."""
    albums = sorted(df["album_id"].unique())
    dummies = pd.get_dummies(df["album_id"], dtype=float)
    dummies = dummies.reindex(columns=albums, fill_value=0.0)

    blocks = [dummies.to_numpy()]
    names = [f"alb_{a}" for a in albums]

    for k in WEEKS:
        blocks.append((df["week"] == k).to_numpy(dtype=float)[:, None])
        names.append(f"w{k}")
    for k in WEEKS:
        d = (df["week"] == k).to_numpy(dtype=float)
        blocks.append((rating_c * d)[:, None])
        names.append(f"rating_w{k}")
    for k in WEEKS:
        d = (df["week"] == k).to_numpy(dtype=float)
        blocks.append(((df["era"] == "top10").to_numpy(dtype=float) * d)[:, None])
        names.append(f"top10_w{k}")
    for k in WEEKS:
        d = (df["week"] == k).to_numpy(dtype=float)
        blocks.append((lns1_c * d)[:, None])
        names.append(f"lns1_w{k}")

    return np.column_stack(blocks), names


def design_linear(df: pd.DataFrame, rating_c: np.ndarray, lns1_c: np.ndarray) -> tuple[np.ndarray, list[str]]:
    """Literal plan.md section 5: album dummies + single (t-1) term."""
    albums = sorted(df["album_id"].unique())
    dummies = pd.get_dummies(df["album_id"], dtype=float)
    dummies = dummies.reindex(columns=albums, fill_value=0.0)

    t = (df["week"] - 1).to_numpy(dtype=float)
    top10 = (df["era"] == "top10").to_numpy(dtype=float)

    blocks = [
        dummies.to_numpy(),
        t[:, None],
        (rating_c * t)[:, None],
        (top10 * t)[:, None],
        (lns1_c * t)[:, None],
    ]
    names = [f"alb_{a}" for a in albums] + [
        "trend", "rating_trend", "top10_trend", "lns1_trend",
    ]
    return np.column_stack(blocks), names


def cluster_fit(X: np.ndarray, y: np.ndarray, groups: np.ndarray, names: list[str]):
    """OLS with album-clustered SEs; returns (results, t-df)."""
    res = sm.OLS(y, X).fit(
        cov_type="cluster", cov_kwds={"groups": groups}
    )
    g_df = int(pd.Series(groups).nunique()) - 1
    return res, g_df


def fmt_p(p: float) -> float:
    """Keep small p-values readable instead of rounding them to 0.0."""
    return float(f"{p:.3g}") if p < 1e-6 else round(p, 6)


def tidy(res, names: list[str], t_df: int, keep: list[str] | None = None) -> pd.DataFrame:
    """Coefficient table with t(G-1) inference."""
    idx = {n: i for i, n in enumerate(names)}
    rows = []
    for term in (keep if keep is not None else names):
        j = idx[term]
        est = float(res.params[j])
        se = float(res.bse[j])
        tstat = est / se
        pval = float(2.0 * stats.t.sf(abs(tstat), t_df))
        crit = float(stats.t.ppf(0.975, t_df))
        rows.append(
            {
                "term": term,
                "description": TERM_LABEL.get(term, ""),
                "estimate": round(est, 6),
                "std_error": round(se, 6),
                "ci95_low": round(est - crit * se, 6),
                "ci95_high": round(est + crit * se, 6),
                "t_stat": round(tstat, 4),
                "p_value": fmt_p(pval),
            }
        )
    return pd.DataFrame(rows)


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

    # ---- integrity checks (no filtering is performed in this script) ----
    assert len(week) == 1352, f"expected 1,352 album-weeks, got {len(week)}"
    assert len(album) == 338, f"expected 338 albums, got {len(album)}"
    assert week.groupby("album_id").size().eq(4).all()
    assert not week.duplicated(["album_id", "week"]).any()
    assert week["week"].isin([1, 2, 3, 4]).all()
    assert week["weekly_units"].gt(0).all()
    assert week["initial_units"].gt(0).all()
    assert week["rating"].notna().all()
    assert week["era"].isin(["top40", "top10"]).all()

    week = week.merge(
        album[["album_id", "flag_any"]],
        on="album_id",
        how="left",
        validate="many_to_one",
    )
    assert week["flag_any"].notna().all()

    n_before = len(week)
    used = week.dropna(
        subset=["log_relative_units", "rating", "initial_units", "era"]
    )
    print(
        f"Rows dropped for missing analysis variables: {n_before - len(used)} "
        "(none expected; all four weeks of every album are complete)"
    )
    assert len(used) == n_before
    week = used.reset_index(drop=True)

    week = week.sort_values(["album_id", "week"]).reset_index(drop=True)

    rating_mean = float(week["rating"].mean())
    week["rating_c"] = week["rating"] - rating_mean
    week["lns1"] = np.log(week["initial_units"])
    lns1_mean = float(week["lns1"].mean())
    week["lns1_c"] = week["lns1"] - lns1_mean

    rating_c = week["rating_c"].to_numpy(dtype=float)
    lns1_c = week["lns1_c"].to_numpy(dtype=float)
    groups = week["album_id"].to_numpy()
    y = np.log(week["weekly_units"].to_numpy(dtype=float))

    # =========================================================== saturated
    X, names = design_saturated(week, rating_c, lns1_c)
    res, t_df = cluster_fit(X, y, groups, names)
    k_params = X.shape[1]
    n_obs = X.shape[0]
    n_clusters = int(pd.Series(groups).nunique())
    print(
        f"\nSaturated model: N={n_obs}, albums={n_clusters}, "
        f"parameters={k_params}, residual df={n_obs - k_params}"
    )

    # ---- identification ----
    rank = int(np.linalg.matrix_rank(X))
    within_blocks = [
        f"w{k}" for k in WEEKS
    ] + [f"rating_w{k}" for k in WEEKS] + [
        f"top10_w{k}" for k in WEEKS
    ] + [f"lns1_w{k}" for k in WEEKS]
    w_idx = [names.index(n) for n in within_blocks]
    Xw = within_transform(X[:, w_idx], groups)
    within_rank = int(np.linalg.matrix_rank(Xw))
    assert rank == k_params, f"design not full rank: {rank} < {k_params}"
    assert within_rank == len(within_blocks), (
        f"within design rank {within_rank} < {len(within_blocks)}"
    )

    # ---- clustered SE re-computation (implementation check) ----
    XtX_inv = np.linalg.inv(X.T @ X)
    u = res.resid
    meat = np.zeros((k_params, k_params))
    for g in np.unique(groups):
        m = groups == g
        s = X[m].T @ u[m]
        meat += np.outer(s, s)
    V_raw = XtX_inv @ meat @ XtX_inv
    corr = (n_clusters / (n_clusters - 1.0)) * (
        (n_obs - 1.0) / (n_obs - k_params)
    )
    # Recover the finite-sample factor actually applied by statsmodels and
    # confirm it is the documented CR1 factor, rather than assuming it.
    ratio = res.cov_params() / V_raw
    emp_corr = float(np.median(ratio[np.abs(V_raw) > 1e-12]))
    max_cov_diff = float(np.max(np.abs(V_raw * emp_corr - res.cov_params())))
    assert max_cov_diff < 1e-9, f"cluster covariance mismatch: {max_cov_diff}"
    assert abs(emp_corr - corr) < 1e-6, (
        f"unexpected small-sample factor: {emp_corr} vs {corr}"
    )
    corr = emp_corr

    # ---- within (relative-units) equivalent model ----
    y_rel = week["log_relative_units"].to_numpy(dtype=float)
    X12 = X[:, w_idx]
    res_rel, _ = cluster_fit(X12, y_rel, groups, within_blocks)
    coef_diff = float(
        np.max(np.abs(res_rel.params - res.params[w_idx]))
    )
    assert coef_diff < 1e-8, f"relative-units coefficients differ: {coef_diff}"
    se_ratio = res.bse[w_idx] / res_rel.bse
    assert float(np.ptp(se_ratio)) < 1e-8, (
        "levels and within SEs differ by more than the df correction"
    )

    # ---- multicollinearity on the within-transformed regressors ----
    vif = vif_table(Xw, within_blocks)
    norms = np.linalg.norm(Xw, axis=0)
    cond_norm = float(np.linalg.cond(Xw / norms))
    within_sd = pd.Series(Xw.std(axis=0, ddof=1), index=within_blocks)
    corr_mat = pd.DataFrame(
        np.corrcoef(Xw, rowvar=False), index=within_blocks, columns=within_blocks
    )
    corr_mat.round(4).to_csv(OUT_CORR, index_label="term")

    # ---- model fit ----
    ssr = float(res.ssr)
    sst_levels = float(((y - y.mean()) ** 2).sum())
    r2_levels = 1.0 - ssr / sst_levels
    ssr_rel = float(res_rel.ssr)
    sst_rel = float(((y_rel - y_rel.mean()) ** 2).sum())
    r2_within = 1.0 - ssr_rel / sst_rel
    r2_within_adj = 1.0 - (1.0 - r2_within) * (n_obs - 1) / (
        n_obs - len(within_blocks) - 1
    )
    rmse_rel = float(np.sqrt(ssr_rel / (n_obs - len(within_blocks))))
    sigma_levels = float(np.sqrt(ssr / (n_obs - k_params)))
    llf = float(res.llf)
    aic = float(res.aic)
    bic = float(res.bic)

    # ============================================================== linear
    Xl, names_l = design_linear(week, rating_c, lns1_c)
    res_l, t_df_l = cluster_fit(Xl, y, groups, names_l)
    k_l = Xl.shape[1]
    ssr_l = float(res_l.ssr)
    r2_levels_l = 1.0 - ssr_l / sst_levels
    # within R2 of the linear model: same algebra, FE removed
    y_rel_l = y_rel
    Xl_w_idx = [names_l.index(n) for n in ["trend", "rating_trend", "top10_trend", "lns1_trend"]]
    res_l_rel = sm.OLS(y_rel_l, Xl[:, Xl_w_idx]).fit(
        cov_type="cluster", cov_kwds={"groups": groups}
    )
    ssr_l_rel = float(res_l_rel.ssr)
    r2_within_l = 1.0 - ssr_l_rel / sst_rel
    rank_l = int(np.linalg.matrix_rank(Xl))
    assert rank_l == k_l

    # ============================================================= outputs
    coef = tidy(res, names, t_df, keep=within_blocks)
    coef.to_csv(OUT_COEF, index=False)

    lin = tidy(res_l, names_l, t_df_l, keep=["trend", "rating_trend", "top10_trend", "lns1_trend"])
    lin.insert(0, "model", "linear_trend")
    lin_sat = coef.copy()
    lin_sat.insert(0, "model", "saturated_week")
    lin_all = pd.concat([lin_sat, lin], ignore_index=True)
    lin_all.to_csv(OUT_LIN, index=False)

    # ---- fit table ----
    mean_log_rel_w4 = float(
        week.loc[week["week"] == 4, "log_relative_units"].mean()
    )
    fit_rows = [
        {
            "model": "saturated_week",
            "n_obs": n_obs,
            "n_albums": n_clusters,
            "n_parameters": k_params,
            "residual_df": n_obs - k_params,
            "r2_levels": round(r2_levels, 6),
            "r2_within": round(r2_within, 6),
            "r2_within_adj": round(r2_within_adj, 6),
            "rmse_within_log": round(rmse_rel, 6),
            "sigma_levels": round(sigma_levels, 6),
            "log_likelihood": round(llf, 3),
            "aic": round(aic, 3),
            "bic": round(bic, 3),
            "cov_type": "album-cluster CR1",
            "small_sample_correction": round(corr, 6),
            "inference_df": t_df,
        },
        {
            "model": "linear_trend",
            "n_obs": n_obs,
            "n_albums": n_clusters,
            "n_parameters": k_l,
            "residual_df": n_obs - k_l,
            "r2_levels": round(r2_levels_l, 6),
            "r2_within": round(r2_within_l, 6),
            "r2_within_adj": np.nan,
            "rmse_within_log": round(
                float(np.sqrt(ssr_l_rel / (n_obs - len(Xl_w_idx)))), 6
            ),
            "sigma_levels": round(
                float(np.sqrt(ssr_l / (n_obs - k_l))), 6
            ),
            "log_likelihood": round(float(res_l.llf), 3),
            "aic": round(float(res_l.aic), 3),
            "bic": round(float(res_l.bic), 3),
            "cov_type": "album-cluster CR1",
            "small_sample_correction": round(
                (n_clusters / (n_clusters - 1.0))
                * ((n_obs - 1.0) / (n_obs - k_l)),
                6,
            ),
            "inference_df": t_df_l,
        },
    ]
    pd.DataFrame(fit_rows).to_csv(OUT_FIT, index=False)

    # ---- diagnostics table ----
    max_vif_row = vif.loc[vif["vif"].idxmax()]
    diag_rows = [
        ("n_obs", n_obs, "album-weeks used"),
        ("n_albums", n_clusters, "album clusters"),
        ("n_parameters", k_params, "album dummies + 12 week/interaction terms"),
        ("design_rank", rank, "must equal n_parameters"),
        ("residual_df", n_obs - k_params, "N - K"),
        ("within_design_rank", within_rank, "rank of the 12 demeaned regressors"),
        ("obs_per_album_min", int(week.groupby("album_id").size().min()), ""),
        ("obs_per_album_max", int(week.groupby("album_id").size().max()), ""),
        ("min_cluster_size", int(week.groupby("album_id").size().min()), "no singleton clusters"),
        ("condition_number_normalized", round(cond_norm, 4),
         "within-transformed regressors, columns scaled to unit norm"),
        ("max_vif", float(max_vif_row["vif"]), f"term: {max_vif_row['term']}"),
        ("min_within_sd", round(float(within_sd.min()), 6),
         f"term: {within_sd.idxmin()}"),
        ("max_abs_regressor_corr", round(float(
            corr_mat.where(~np.eye(len(corr_mat), dtype=bool)).abs().max().max()
        ), 4), "off-diagonal within-transformed correlation"),
        ("cluster_cov_max_abs_diff", max_cov_diff,
         "manual vs statsmodels clustered covariance"),
        ("relative_model_max_abs_coef_diff", coef_diff,
         "levels-with-FE vs log-relative-units coefficients"),
        ("relative_model_se_ratio", round(float(se_ratio[0]), 6),
         "levels SE / within SE; constant across terms, equals the df-correction ratio"),
        ("headline_se_levels", round(float(res.bse[names.index('rating_w4')]), 6),
         "rating_w4 SE with 338 album dummies in K"),
        ("headline_se_within", round(float(res_rel.bse[within_blocks.index('rating_w4')]), 6),
         "rating_w4 SE with K = 12 within regressors only"),
        ("small_sample_correction", round(corr, 6), "G/(G-1) * (N-1)/(N-K)"),
        ("rating_centering_value", round(rating_mean, 6), "sample mean of rating"),
        ("lns1_centering_value", round(lns1_mean, 6), "sample mean of ln(initial units)"),
        ("sd_rating", round(float(week.drop_duplicates("album_id")["rating"].std(ddof=1)), 6),
         "album-level SD, used for magnitude scaling"),
        ("iqr_rating", round(float(
            week.drop_duplicates("album_id")["rating"].quantile(0.75)
            - week.drop_duplicates("album_id")["rating"].quantile(0.25)
        ), 6), "album-level IQR"),
        ("mean_log_retention_w4", round(mean_log_rel_w4, 6),
         "unconditional mean of ln(S_i4 / S_i1)"),
    ]
    pd.DataFrame(diag_rows, columns=["metric", "value", "note"]).to_csv(
        OUT_DIAG, index=False
    )

    # ---- joint tests ----
    def wald_block(terms: list[str]) -> tuple[float, int, float]:
        idx = [names.index(t) for t in terms]
        R = np.zeros((len(idx), k_params))
        for r, j in enumerate(idx):
            R[r, j] = 1.0
        w = res.wald_test(R, scalar=True)
        return float(w.statistic), len(idx), float(w.pvalue)

    joint_rows = []
    for label, terms in [
        ("score_x_week", [f"rating_w{k}" for k in WEEKS]),
        ("era_x_week", [f"top10_w{k}" for k in WEEKS]),
        ("lns1_x_week", [f"lns1_w{k}" for k in WEEKS]),
        ("week_main", [f"w{k}" for k in WEEKS]),
        ("all_interactions", [f"rating_w{k}" for k in WEEKS]
            + [f"top10_w{k}" for k in WEEKS] + [f"lns1_w{k}" for k in WEEKS]),
    ]:
        stat, df, p = wald_block(terms)
        joint_rows.append(
            {
                "block": label,
                "terms": " + ".join(terms),
                "df": len(terms),
                "wald_chi2": round(stat, 4),
                "p_value": fmt_p(p),
            }
        )
    pd.DataFrame(joint_rows).to_csv(OUT_JOINT, index=False)

    # ---- magnitudes ----
    sd_rating = float(week.drop_duplicates("album_id")["rating"].std(ddof=1))
    iqr_rating = float(
        week.drop_duplicates("album_id")["rating"].quantile(0.75)
        - week.drop_duplicates("album_id")["rating"].quantile(0.25)
    )
    b = {t: float(res.params[names.index(t)]) for t in within_blocks}
    se = {t: float(res.bse[names.index(t)]) for t in within_blocks}
    crit = float(stats.t.ppf(0.975, t_df))

    def pct(x: float) -> float:
        return 100.0 * (np.exp(x) - 1.0)

    ref_index_w4 = 100.0 * np.exp(b["w4"])
    mag_rows = []
    for k in WEEKS:
        mag_rows.append(
            {
                "quantity": f"week{k}_log_points_per_rating_point",
                "value": round(b[f"rating_w{k}"], 6),
                "ci95_low": round(b[f"rating_w{k}"] - crit * se[f"rating_w{k}"], 6),
                "ci95_high": round(b[f"rating_w{k}"] + crit * se[f"rating_w{k}"], 6),
                "note": "coefficient on rating x week dummy",
            }
        )
    mag_rows += [
        {
            "quantity": "week4_pct_change_per_1_rating_point",
            "value": round(pct(b["rating_w4"]), 4),
            "ci95_low": round(pct(b["rating_w4"] - crit * se["rating_w4"]), 4),
            "ci95_high": round(pct(b["rating_w4"] + crit * se["rating_w4"]), 4),
            "note": "100*(exp(b)-1): proportional week-4 consumption difference",
        },
        {
            "quantity": "week4_pct_change_per_1_sd_rating",
            "value": round(pct(b["rating_w4"] * sd_rating), 4),
            "ci95_low": round(pct((b["rating_w4"] - crit * se["rating_w4"]) * sd_rating), 4),
            "ci95_high": round(pct((b["rating_w4"] + crit * se["rating_w4"]) * sd_rating), 4),
            "note": f"sd_rating = {sd_rating:.4f}",
        },
        {
            "quantity": "week4_pct_change_per_1_iqr_rating",
            "value": round(pct(b["rating_w4"] * iqr_rating), 4),
            "ci95_low": round(pct((b["rating_w4"] - crit * se["rating_w4"]) * iqr_rating), 4),
            "ci95_high": round(pct((b["rating_w4"] + crit * se["rating_w4"]) * iqr_rating), 4),
            "note": f"iqr_rating = {iqr_rating:.4f}",
        },
        {
            "quantity": "model_implied_week4_index_reference",
            "value": round(ref_index_w4, 4),
            "ci95_low": round(100.0 * np.exp(b["w4"] - crit * se["w4"]), 4),
            "ci95_high": round(100.0 * np.exp(b["w4"] + crit * se["w4"]), 4),
            "note": "top-40, mean rating, mean ln S1; week 1 = 100",
        },
        {
            "quantity": "model_implied_week4_index_plus1_point",
            "value": round(100.0 * np.exp(b["w4"] + b["rating_w4"]), 4),
            "ci95_low": np.nan,
            "ci95_high": np.nan,
            "note": "same album one rating point higher",
        },
        {
            "quantity": "observed_mean_log_retention_w4",
            "value": round(mean_log_rel_w4, 6),
            "ci95_low": np.nan,
            "ci95_high": np.nan,
            "note": "unconditional; exp() = geometric mean index",
        },
        {
            "quantity": "observed_geometric_mean_week4_index",
            "value": round(100.0 * np.exp(mean_log_rel_w4), 4),
            "ci95_low": np.nan,
            "ci95_high": np.nan,
            "note": "100*exp(mean log retention)",
        },
        {
            "quantity": "week4_sd_effect_as_share_of_mean_log_decline",
            "value": round(abs(b["rating_w4"] * sd_rating) / abs(mean_log_rel_w4), 4),
            "ci95_low": np.nan,
            "ci95_high": np.nan,
            "note": "|b*sd| / |mean ln(S4/S1)|",
        },
        {
            "quantity": "rating_sd",
            "value": round(sd_rating, 6),
            "ci95_low": np.nan,
            "ci95_high": np.nan,
            "note": "album-level SD",
        },
        {
            "quantity": "rating_iqr",
            "value": round(iqr_rating, 6),
            "ci95_low": np.nan,
            "ci95_high": np.nan,
            "note": "album-level IQR",
        },
    ]
    pd.DataFrame(mag_rows).to_csv(OUT_MAG, index=False)

    # ---- influence on the headline week-4 score coefficient ----
    h = np.einsum("ij,jk,ik->i", X, XtX_inv, X)
    assert h.max() < 1.0
    j4_rel = within_blocks.index("rating_w4")
    # Exact leave-one-album-out change in the week-4 score coefficient.
    # Deleting an album also deletes its fixed effect, so the fixed-design
    # dfbeta formula does not apply; refitting the 12-column within model is
    # exact and cheap. Four weekly observations per album are not independent,
    # so the unit of influence is the album.
    b_full = float(res_rel.params[j4_rel])
    loo = {}
    for g in np.unique(groups):
        m = groups != g
        bg = np.linalg.lstsq(X12[m], y_rel[m], rcond=None)[0][j4_rel]
        loo[g] = b_full - float(bg)

    meta = album.set_index("album_id")[
        ["mt_artist", "mt_album", "rating", "era", "retention_w4", "flag_any"]
    ]
    infl_album = pd.DataFrame(
        {
            "album_id": list(loo.keys()),
            "dfbeta_rating_w4": list(loo.values()),
            "max_leverage": [
                float(h[groups == g].max()) for g in loo
            ],
        }
    ).join(meta, on="album_id")
    infl_album["share_of_estimate"] = (
        infl_album["dfbeta_rating_w4"] / b_full
    ).round(4)
    infl_album["dfbeta_rating_w4"] = infl_album["dfbeta_rating_w4"].round(6)
    infl_album["max_leverage"] = infl_album["max_leverage"].round(6)
    infl_album = infl_album.sort_values(
        "dfbeta_rating_w4", key=np.abs, ascending=False
    )
    infl_album.to_csv(OUT_INFL, index=False)

    # ---- predicted vs observed mean log retention by week and era ----
    week = week.assign(pred_rel=res_rel.fittedvalues)
    fitweek_rows = []
    for era in ["top40", "top10"]:
        for wk in [1, 2, 3, 4]:
            sub = week[(week["era"] == era) & (week["week"] == wk)]
            fitweek_rows.append(
                {
                    "era": era,
                    "week": wk,
                    "n": len(sub),
                    "observed_mean_log": round(
                        float(sub["log_relative_units"].mean()), 6
                    ),
                    "predicted_mean_log": round(float(sub["pred_rel"].mean()), 6),
                    "observed_mean_index": round(
                        100.0 * float(np.exp(sub["log_relative_units"].mean())), 4
                    ),
                    "predicted_mean_index": round(
                        100.0 * float(np.exp(sub["pred_rel"].mean())), 4
                    ),
                    "note": (
                        "predicted equals observed by construction: the "
                        "era x week terms are saturated, so residuals sum to "
                        "zero in each cell; this checks week/era coding, not fit"
                    ),
                }
            )
    fitweek = pd.DataFrame(fitweek_rows)
    fitweek.to_csv(OUT_FITWEEK, index=False)

    # ------------------------------------------------------------- print
    print("\nPrimary (saturated week) coefficients:")
    show = coef[["term", "estimate", "std_error", "ci95_low", "ci95_high", "p_value"]]
    print(show.to_string(index=False))

    print("\nJoint tests:")
    print(pd.DataFrame(joint_rows)[["block", "df", "wald_chi2", "p_value"]].to_string(index=False))

    print("\nFit:")
    print(
        pd.DataFrame(fit_rows)[
            ["model", "n_obs", "n_albums", "n_parameters", "r2_within",
             "rmse_within_log", "aic", "bic"]
        ].to_string(index=False)
    )

    print("\nMulticollinearity (within-transformed):")
    print(vif.sort_values("vif", ascending=False).to_string(index=False))
    print(f"Condition number (normalized): {cond_norm:.3f}")

    print("\nMagnitudes (week 4):")
    print(
        pd.DataFrame(mag_rows)[["quantity", "value", "ci95_low", "ci95_high"]]
        .to_string(index=False)
    )

    print("\nLargest album-level influence on the week-4 score coefficient:")
    print(
        infl_album.head(5)[
            ["album_id", "mt_artist", "mt_album", "rating",
             "dfbeta_rating_w4", "share_of_estimate", "flag_any"]
        ].to_string(index=False)
    )

    print("\nPredicted vs observed mean log retention:")
    print(fitweek.drop(columns=["note"]).to_string(index=False))

    print("\nLinear (plan-literal) comparison:")
    print(lin[["term", "estimate", "std_error", "ci95_low", "ci95_high", "p_value"]].to_string(index=False))

    print("\nSaved:")
    for path in [
        OUT_COEF, OUT_FIT, OUT_DIAG, OUT_JOINT, OUT_MAG, OUT_LIN, OUT_CORR,
        OUT_INFL, OUT_FITWEEK,
    ]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
