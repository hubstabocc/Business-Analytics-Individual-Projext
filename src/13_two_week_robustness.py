# 13_two_week_robustness.py
#
# Reads:  data/derived/analysis_panel.csv
#         data/derived/retention_sample_week.csv
#         data/derived/retention_album_summary.csv
#         results/retention_baseline_coefficients.csv (Stage 1 check only)
# Writes: data/derived/retention_two_week_week.csv
#         data/derived/retention_two_week_album.csv
#         results/retention_two_week_construction.csv
#         results/retention_two_week_sample.csv
#         results/retention_two_week_coefficients.csv
#         results/retention_two_week_fit.csv
#
# Stage 3, task 2 (plan.md section 8, comparisons A/B/C).
#
#   A. 601 albums with two consecutive weeks of consumption.
#   B. The same two-week model restricted to the 338 four-week survivors.
#   C. The primary four-week model on the 338 albums; the week-2 score
#      coefficient is the point of comparison.
#
# All three use identical controls: album fixed effects, week dummies,
# Score x week, Era x week and ln(S_i1) x week, album-clustered CR1 SEs and
# t(G-1) inference. A and B use k = 2 only; C uses k = 2,3,4.
#
# A vs B isolates how restricting to four-week survivors changes the week-2
# estimate. B vs C isolates the measurement horizon (with the same albums, the
# week-2 point estimate is algebraically the same; only its precision changes).
#
# The two-week sample is built with the approved filters from script 08 with
# k = 2. The approved four-week sample is not changed.

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from my_analysis.robustness import (  # noqa: E402
    KEYS,
    build_two_week_sample,
    estimate_panel,
    fit_row,
    joint_test,
    load_primary,
    tidy,
)

OUT_WEEK = "data/derived/retention_two_week_week.csv"
OUT_ALBUM = "data/derived/retention_two_week_album.csv"
OUT_CONSTR = "results/retention_two_week_construction.csv"
OUT_SAMPLE = "results/retention_two_week_sample.csv"
OUT_COEF = "results/retention_two_week_coefficients.csv"
OUT_FIT = "results/retention_two_week_fit.csv"
BASELINE_COEF = "results/retention_baseline_coefficients.csv"

SEED = 20261201


def composition_row(
    label: str, album: pd.DataFrame, note: str
) -> dict:
    n = len(album)
    return {
        "cohort": label,
        "n": n,
        "rating_mean": round(float(album["rating"].mean()), 4),
        "rating_sd": round(float(album["rating"].std(ddof=1)), 4),
        "rating_median": round(float(album["rating"].median()), 4),
        "share_low": round(float((album["score_category"] == "low").mean()), 4),
        "share_medium": round(float((album["score_category"] == "medium").mean()), 4),
        "share_high": round(float((album["score_category"] == "high").mean()), 4),
        "share_top40": round(float((album["era"] == "top40").mean()), 4),
        "initial_units_median": float(album["initial_units"].median()),
        "note": note,
    }


def main() -> None:
    np.random.seed(SEED)

    week2, album2, construction = build_two_week_sample()
    week4, album4 = load_primary()

    print(f"\nTwo-week album-weeks: {len(week2)}; albums: {len(album2)}")
    print(f"Primary four-week album-weeks: {len(week4)}; albums: {len(album4)}")

    # ------------------------------------------------------ persist derived data
    week2[
        [
            "album_id", "mt_artist", "mt_album", "rating", "score_category",
            "era", "entry_year", "entry_chart_date", "week", "chart_date",
            "chart_week_index", "rank", "weekly_units", "initial_units",
            "retention_index", "log_relative_units",
        ]
    ].to_csv(OUT_WEEK, index=False)
    album2.reset_index()[
        [
            "album_id", "mt_artist", "mt_album", "rating", "score_category",
            "era", "entry_year", "entry_chart_date", "entry_rank",
            "entry_units", "initial_units", "units_w2", "retention_w2",
            "log_retention_w2",
        ]
    ].to_csv(OUT_ALBUM, index=False)
    construction.to_csv(OUT_CONSTR, index=False)

    # ------------------------------------------------------------ sample table
    primary_keys = set(map(tuple, album4[KEYS].to_numpy()))
    album2_keys = list(album2.index.to_numpy())
    in_primary = np.array([k in primary_keys for k in album2_keys])
    album2_four = album2[in_primary].copy()
    print(
        f"\nTwo-week albums also in the four-week sample: {len(album2_four)}; "
        f"two-week only: {int((~in_primary).sum())}"
    )
    assert len(album2_four) == 338

    sample = pd.DataFrame(
        [
            composition_row(
                "two_week_601",
                album2,
                "two consecutive weeks of positive consumption",
            ),
            composition_row(
                "four_week_338",
                album4,
                "four consecutive weeks of positive consumption",
            ),
        ]
    )
    sample.to_csv(OUT_SAMPLE, index=False)
    print("\nSample composition:")
    print(
        sample[
            ["cohort", "n", "rating_mean", "share_low", "share_medium",
             "share_high", "share_top40", "initial_units_median"]
        ].to_string(index=False)
    )

    # ---------------------------------------------------------------- models
    # A: all 601 two-week albums.
    est_a = estimate_panel(week2, weeks=[2], include_era=True)
    print(
        f"\nModel A (601, two weeks): N={est_a['n_obs']}, "
        f"albums={est_a['n_albums']}, parameters={est_a['n_parameters']}"
    )

    # B: the 338 four-week survivors, two-week horizon only.
    keys_four = set(album2_four.index.to_numpy())
    mask_b = np.array([k in keys_four for k in map(tuple, week2[KEYS].to_numpy())])
    week2_b = week2[mask_b].copy()
    est_b = estimate_panel(week2_b, weeks=[2], include_era=True)
    print(
        f"Model B (338, two weeks): N={est_b['n_obs']}, "
        f"albums={est_b['n_albums']}, parameters={est_b['n_parameters']}"
    )

    # C: primary four-week model; week-2 score coefficient is the comparison.
    est_c = estimate_panel(week4, weeks=[2, 3, 4], include_era=True)
    print(
        f"Model C (338, four weeks): N={est_c['n_obs']}, "
        f"albums={est_c['n_albums']}, parameters={est_c['n_parameters']}"
    )

    # Implementation check: C reproduces the Stage 1 week-2 coefficient.
    base = pd.read_csv(BASELINE_COEF).set_index("term")
    b_c = float(est_c["res"].params[est_c["names"].index("rating_w2")])
    b_s1 = float(base.loc["rating_w2", "estimate"])
    print(
        f"\nCheck: model C rating_w2 = {b_c:.6f} vs Stage 1 "
        f"{b_s1:.6f}; difference {b_c - b_s1:+.2e}"
    )
    assert abs(b_c - b_s1) < 2e-6

    terms = ["rating_w2", "top10_w2", "lns1_w2"]
    coef = pd.concat(
        [
            tidy(est_a, terms, "A_two_week_601"),
            tidy(est_b, terms, "B_two_week_338"),
            tidy(est_c, ["rating_w2"], "C_four_week_338_week2"),
        ],
        ignore_index=True,
    )
    coef.to_csv(OUT_COEF, index=False)

    fit = pd.DataFrame(
        [
            fit_row(est_a, "A_two_week_601"),
            fit_row(est_b, "B_two_week_338"),
            fit_row(est_c, "C_four_week_338"),
        ]
    )
    fit.to_csv(OUT_FIT, index=False)

    # ---------------------------------------------------------------- print
    print("\nScore x week-2 coefficient across horizons and samples:")
    show = coef[coef["term"] == "rating_w2"][
        ["model", "estimate", "std_error", "ci95_low", "ci95_high",
         "pct_change", "p_value", "n_obs", "n_albums"]
    ]
    print(show.to_string(index=False))

    print("\nControl coefficients (week 2):")
    print(
        coef[coef["term"].isin(["top10_w2", "lns1_w2"])][
            ["model", "term", "estimate", "std_error", "p_value"]
        ].to_string(index=False)
    )

    print("\nScore x week joint tests:")
    for est, label in [(est_a, "A_two_week_601"), (est_b, "B_two_week_338")]:
        jt = joint_test(est, ["rating_w2"], label)
        print(f"  {label}: chi2({jt['df']}) = {jt['wald_chi2']}, "
              f"p = {jt['p_value']}")

    print("\nFit:")
    print(
        fit[["model", "n_obs", "n_albums", "n_parameters", "r2_relative_units",
             "rmse_relative_units"]].to_string(index=False)
    )

    print("\nSaved:")
    for path in [OUT_WEEK, OUT_ALBUM, OUT_CONSTR, OUT_SAMPLE, OUT_COEF, OUT_FIT]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
