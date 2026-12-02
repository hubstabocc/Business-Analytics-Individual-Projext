# 16_album_level_retention.py
#
# Reads:  data/derived/retention_album_summary.csv
#         results/retention_baseline_coefficients.csv (Stage 1 comparison)
# Writes: results/retention_album_level_coefficients.csv
#         results/retention_album_level_fit.csv
#         results/retention_album_level_comparison.csv
#
# Stage 3, task 5: album-level regression of four-week log retention
#
#   Delta_i = ln(S_i4 / S_i1)
#           = a + b * Score_i + c * ln(S_i1) + d * 1[top-10 era]_i + u_i
#
# estimated by OLS on the 338 four-week survivors with heteroskedasticity-
# robust HC1 standard errors and t(n-4) inference.
#
# This is the album-level summary anticipated in plan.md section 5. Because
# the primary panel model is saturated in week, differencing its week-4 and
# week-1 equations gives exactly this regression: b, c and d equal the Stage 1
# week-4 coefficients rating_w4, lns1_w4 and top10_w4. The script asserts that
# identity and records the two inference approaches side by side. The point
# estimate is therefore not an independent estimate; the alternative is in the
# standard-error convention (album-level HC1 vs the panel CR1 correction that
# counts 319 parameters).
#
# No change to the approved sample, score categories or primary model.

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from my_analysis.robustness import (  # noqa: E402
    ALBUM_FILE,
    fmt_p,
    pct,
)

OUT_COEF = "results/retention_album_level_coefficients.csv"
OUT_FIT = "results/retention_album_level_fit.csv"
OUT_COMP = "results/retention_album_level_comparison.csv"
BASELINE_COEF = "results/retention_baseline_coefficients.csv"

SEED = 20261201
TERM_LABEL = {
    "const": "intercept",
    "rating": "review score, per 1.0 point",
    "lns1": "ln(initial units), per 1 log point",
    "top10": "top-10 vs top-40 era",
}
TERM_TO_PANEL = {
    "rating": "rating_w4",
    "lns1": "lns1_w4",
    "top10": "top10_w4",
}


def main() -> None:
    np.random.seed(SEED)

    album = pd.read_csv(ALBUM_FILE, parse_dates=["reviewed", "entry_chart_date"])
    print(f"Albums read: {len(album)}")
    n_before = len(album)
    album = album.dropna(
        subset=["log_retention_w4", "rating", "initial_units", "era"]
    )
    print(
        f"Rows dropped for missing analysis variables: {n_before - len(album)} "
        "(none expected; all four-week survivors are complete)"
    )
    assert len(album) == 338

    album["lns1"] = np.log(album["initial_units"])
    album["top10"] = (album["era"] == "top10").astype(float)
    y = album["log_retention_w4"].to_numpy(dtype=float)
    X = sm.add_constant(album[["rating", "lns1", "top10"]].to_numpy(dtype=float))
    names = ["const", "rating", "lns1", "top10"]

    res = sm.OLS(y, X).fit(cov_type="HC1")
    n = len(album)
    k = X.shape[1]
    t_df = n - k
    crit = float(stats.t.ppf(0.975, t_df))

    rows = []
    for j, term in enumerate(names):
        b = float(res.params[j])
        se = float(res.bse[j])
        tstat = b / se
        p = float(2.0 * stats.t.sf(abs(tstat), t_df))
        is_const = term == "const"
        rows.append(
            {
                "term": term,
                "description": TERM_LABEL[term],
                "estimate": round(b, 6),
                "std_error": round(se, 6),
                "ci95_low": round(b - crit * se, 6),
                "ci95_high": round(b + crit * se, 6),
                "pct_change": np.nan if is_const else round(pct(b), 4),
                "pct_ci95_low": (
                    np.nan if is_const else round(pct(b - crit * se), 4)
                ),
                "pct_ci95_high": (
                    np.nan if is_const else round(pct(b + crit * se), 4)
                ),
                "t_stat": round(tstat, 4),
                "p_value": fmt_p(p),
                "n_obs": n,
            }
        )
    coef = pd.DataFrame(rows)
    coef.to_csv(OUT_COEF, index=False)

    sd_rating = float(album["rating"].std(ddof=1))
    iqr_rating = float(
        album["rating"].quantile(0.75) - album["rating"].quantile(0.25)
    )
    b_rating = float(res.params[names.index("rating")])
    se_rating = float(res.bse[names.index("rating")])
    mean_log = float(album["log_retention_w4"].mean())
    fit = pd.DataFrame(
        [
            {
                "model": "album_level_HC1",
                "n_obs": n,
                "n_parameters": k,
                "residual_df": t_df,
                "r2": round(float(res.rsquared), 6),
                "r2_adj": round(float(res.rsquared_adj), 6),
                "rmse_log": round(float(np.sqrt(res.ssr / t_df)), 6),
                "cov_type": "HC1",
                "inference_df": t_df,
                "rating_sd": round(sd_rating, 6),
                "rating_iqr": round(iqr_rating, 6),
                "pct_change_per_1_sd_rating": round(pct(b_rating * sd_rating), 4),
                "pct_ci95_per_1_sd_low": round(
                    pct((b_rating - crit * se_rating) * sd_rating), 4
                ),
                "pct_ci95_per_1_sd_high": round(
                    pct((b_rating + crit * se_rating) * sd_rating), 4
                ),
                "pct_change_per_1_iqr_rating": round(pct(b_rating * iqr_rating), 4),
                "pct_ci95_per_1_iqr_low": round(
                    pct((b_rating - crit * se_rating) * iqr_rating), 4
                ),
                "pct_ci95_per_1_iqr_high": round(
                    pct((b_rating + crit * se_rating) * iqr_rating), 4
                ),
                "mean_log_retention_w4": round(mean_log, 6),
                "sd_effect_share_of_mean_decline": round(
                    abs(b_rating * sd_rating) / abs(mean_log), 4
                ),
            }
        ]
    )
    fit.to_csv(OUT_FIT, index=False)

    # -------------------------------------------------- comparison with Stage 1
    base = pd.read_csv(BASELINE_COEF).set_index("term")
    comp_rows = []
    for term, panel_term in TERM_TO_PANEL.items():
        j = names.index(term)
        b = float(res.params[j])
        se = float(res.bse[j])
        p = float(2.0 * stats.t.sf(abs(b / se), t_df))
        bp = float(base.loc[panel_term, "estimate"])
        sep = float(base.loc[panel_term, "std_error"])
        pp = float(base.loc[panel_term, "p_value"])
        assert abs(b - bp) < 2e-6, (term, b, bp)
        comp_rows.append(
            {
                "term": term,
                "panel_term": panel_term,
                "panel_estimate": round(bp, 6),
                "panel_se": round(sep, 6),
                "panel_p": pp,
                "album_estimate": round(b, 6),
                "album_se": round(se, 6),
                "album_p": fmt_p(p),
                "estimate_difference": round(b - bp, 8),
                "se_ratio_panel_over_album": round(sep / se, 4),
                "note": (
                    "point estimates identical by construction: the panel "
                    "week-4 equation is this album-level regression"
                ),
            }
        )
    comp = pd.DataFrame(comp_rows)
    comp.to_csv(OUT_COMP, index=False)

    # ---------------------------------------------------------------- print
    print("\nAlbum-level regression of ln(S4/S1), HC1 SEs:")
    print(
        coef[["term", "estimate", "std_error", "ci95_low", "ci95_high",
              "pct_change", "p_value"]].to_string(index=False)
    )
    print(
        f"\nFit: n={n}, R2={float(res.rsquared):.4f}, "
        f"adj R2={float(res.rsquared_adj):.4f}, "
        f"residual df={t_df}"
    )
    print(
        f"Rating per 1 SD ({sd_rating:.4f}): "
        f"{fit.loc[0, 'pct_change_per_1_sd_rating']:+.2f}% "
        f"[{fit.loc[0, 'pct_ci95_per_1_sd_low']:+.2f}, "
        f"{fit.loc[0, 'pct_ci95_per_1_sd_high']:+.2f}]"
    )
    print("\nPanel (Stage 1) vs album-level:")
    print(
        comp[["term", "panel_estimate", "panel_se", "album_estimate",
              "album_se", "se_ratio_panel_over_album"]].to_string(index=False)
    )

    print("\nSaved:")
    for path in [OUT_COEF, OUT_FIT, OUT_COMP]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
