# 14_era_robustness.py
#
# Reads:  data/derived/retention_sample_week.csv
#         data/derived/retention_album_summary.csv
#         results/retention_baseline_coefficients.csv (Stage 1 comparison)
# Writes: results/retention_era_top40_coefficients.csv
#         results/retention_era_top40_joint_tests.csv
#         results/retention_era_top40_fit.csv
#         results/retention_era_top40_comparison.csv
#
# Stage 3, task 3: re-estimate the primary four-week model on the older
# top-40 era only (first chart date on or before 2016-06-18; n = 253).
#
# The era definition is unchanged from script 08. In a top-40-only sample the
# era indicator is constant and is absorbed by the album fixed effects, so the
# Era x week block is dropped rather than estimated as a zero-variance term.
# All other controls (week dummies, Score x week, ln S_i1 x week), album
# fixed effects, album-clustered CR1 SEs and t(G-1) inference are unchanged.
#
# The primary reference remains the 338-album model in Stage 1; this script
# recomputes it for the side-by-side comparison table.

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from my_analysis.robustness import (  # noqa: E402
    estimate_panel,
    fit_row,
    joint_test,
    load_primary,
    tidy,
)

OUT_COEF = "results/retention_era_top40_coefficients.csv"
OUT_JOINT = "results/retention_era_top40_joint_tests.csv"
OUT_FIT = "results/retention_era_top40_fit.csv"
OUT_COMP = "results/retention_era_top40_comparison.csv"
BASELINE_COEF = "results/retention_baseline_coefficients.csv"

SEED = 20261201
WEEKS = [2, 3, 4]


def main() -> None:
    np.random.seed(SEED)

    week, album = load_primary()
    print(f"Primary album-weeks read: {len(week)}; albums: {len(album)}")

    # ------------------------------------------------------------- restriction
    n_before = album["era"].value_counts().to_dict()
    top40_ids = set(album.loc[album["era"] == "top40", "album_id"])
    n_dropped = len(album) - len(top40_ids)
    print(
        f"\nEra restriction: dropping {n_dropped} top-10-era albums "
        f"(first chart date after 2016-06-18); {len(top40_ids)} remain. "
        f"Before: {n_before}"
    )
    week40 = week[week["album_id"].isin(top40_ids)].copy()
    album40 = album[album["album_id"].isin(top40_ids)].copy()
    print(f"Top-40 album-weeks: {len(week40)}")
    assert len(album40) == 253
    assert len(week40) == 1012
    assert album40["era"].eq("top40").all()

    # ------------------------------------------------------------------ models
    est40 = estimate_panel(week40, weeks=WEEKS, include_era=False)
    est_full = estimate_panel(week, weeks=WEEKS, include_era=True)
    print(
        f"\nTop-40 model: N={est40['n_obs']}, albums={est40['n_albums']}, "
        f"parameters={est40['n_parameters']}, within rank={est40['n_within_parameters']}"
    )
    print(
        f"Full model:   N={est_full['n_obs']}, albums={est_full['n_albums']}, "
        f"parameters={est_full['n_parameters']}"
    )

    # Implementation check: the full model reproduces Stage 1.
    base = pd.read_csv(BASELINE_COEF).set_index("term")
    for term in ["rating_w2", "rating_w3", "rating_w4"]:
        b = float(est_full["res"].params[est_full["names"].index(term)])
        b1 = float(base.loc[term, "estimate"])
        assert abs(b - b1) < 2e-6, (term, b, b1)

    score_terms = ["rating_w2", "rating_w3", "rating_w4"]
    coef = tidy(est40, est40["within"], "top40_253")
    coef.to_csv(OUT_COEF, index=False)

    jt = pd.DataFrame([joint_test(est40, score_terms, "score_x_week")])
    jt.to_csv(OUT_JOINT, index=False)

    fit = pd.DataFrame(
        [
            fit_row(est_full, "full_338"),
            fit_row(est40, "top40_253"),
        ]
    )
    fit.to_csv(OUT_FIT, index=False)

    # -------------------------------------------------------- comparison table
    full_tidy = tidy(est_full, score_terms, "full_338").set_index("term")
    top_tidy = coef[coef["term"].isin(score_terms)].set_index("term")
    comp_rows = []
    for term in score_terms:
        f = full_tidy.loc[term]
        t = top_tidy.loc[term]
        comp_rows.append(
            {
                "term": term,
                "full_338_estimate": f["estimate"],
                "full_338_se": f["std_error"],
                "full_338_ci95_low": f["ci95_low"],
                "full_338_ci95_high": f["ci95_high"],
                "full_338_p": f["p_value"],
                "top40_253_estimate": t["estimate"],
                "top40_253_se": t["std_error"],
                "top40_253_ci95_low": t["ci95_low"],
                "top40_253_ci95_high": t["ci95_high"],
                "top40_253_p": t["p_value"],
                "estimate_change": round(float(t["estimate"] - f["estimate"]), 6),
                "se_ratio_top40_over_full": round(
                    float(t["std_error"] / f["std_error"]), 4
                ),
            }
        )
    pd.DataFrame(comp_rows).to_csv(OUT_COMP, index=False)

    # ---------------------------------------------------------------- print
    print("\nTop-40 coefficients (week terms and controls):")
    print(
        coef[["term", "estimate", "std_error", "ci95_low", "ci95_high",
              "p_value"]].to_string(index=False)
    )
    print("\nScore x week joint test (top-40):")
    print(jt[["block", "df", "wald_chi2", "p_value"]].to_string(index=False))

    print("\nFull vs top-40, score x week:")
    print(
        pd.DataFrame(comp_rows)[
            ["term", "full_338_estimate", "top40_253_estimate",
             "estimate_change", "top40_253_p"]
        ].to_string(index=False)
    )
    print("\nFit:")
    print(
        fit[["model", "n_obs", "n_albums", "n_parameters", "r2_relative_units",
             "rmse_relative_units"]].to_string(index=False)
    )

    print("\nSaved:")
    for path in [OUT_COEF, OUT_JOINT, OUT_FIT, OUT_COMP]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
