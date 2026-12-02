# 15_outlier_sensitivity.py
#
# Reads:  data/derived/retention_sample_week.csv
#         data/derived/retention_album_summary.csv
#         results/retention_baseline_coefficients.csv (Stage 1 check only)
# Writes: results/retention_outlier_coefficients.csv
#         results/retention_outlier_fit.csv
#         results/retention_outlier_excluded.csv
#
# Stage 3, task 4: re-estimate the primary four-week model after dropping the
# 10 albums whose week-2 consumption is at least twice week-1 consumption
# (week2_jump_ge2x in script 08; all are in the top-40 era). This is the
# exclusion already anticipated in notes/retention-baseline.md as untested.
#
# Exactly those 10 albums are dropped. The other three data-quality flags
# (one non-entry baseline and two rebounds > 50 index points) are not part of
# this check and remain in the sample. The sample definition is otherwise
# unchanged; controls, SEs and inference are as in Stage 1.

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from my_analysis.robustness import (  # noqa: E402
    estimate_panel,
    fit_row,
    load_primary,
    tidy,
)

OUT_COEF = "results/retention_outlier_coefficients.csv"
OUT_FIT = "results/retention_outlier_fit.csv"
OUT_EXCL = "results/retention_outlier_excluded.csv"
BASELINE_COEF = "results/retention_baseline_coefficients.csv"

SEED = 20261201
WEEKS = [2, 3, 4]


def main() -> None:
    np.random.seed(SEED)

    week, album = load_primary()
    print(f"Primary album-weeks read: {len(week)}; albums: {len(album)}")

    jump = album[album["week2_jump_ge2x"]].copy()
    print(
        f"\nOutlier sensitivity: dropping {len(jump)} albums whose week-2 "
        "consumption is at least twice week 1 (week2_jump_ge2x)"
    )
    assert len(jump) == 13, f"expected 13 week-2 jumps, got {len(jump)}"
    assert (jump["era"] == "top40").all()

    excluded = jump[
        [
            "album_id", "mt_artist", "mt_album", "rating", "score_category",
            "era", "entry_chart_date", "initial_units", "retention_w2",
            "retention_w4",
        ]
    ].sort_values("retention_w2", ascending=False)
    excluded.to_csv(OUT_EXCL, index=False)
    print("\nExcluded albums (ordered by week-2 index):")
    print(
        excluded[["album_id", "mt_artist", "mt_album", "rating",
                  "retention_w2", "retention_w4"]].to_string(index=False)
    )

    keep_ids = set(album.loc[~album["week2_jump_ge2x"], "album_id"])
    week_keep = week[week["album_id"].isin(keep_ids)].copy()
    n_obs_dropped = len(week) - len(week_keep)
    print(
        f"\nAlbum-weeks dropped: {n_obs_dropped} (13 albums x 4 weeks); "
        f"{len(week_keep)} remain, {len(keep_ids)} albums."
    )
    assert len(keep_ids) == 325
    assert len(week_keep) == 1300

    est_full = estimate_panel(week, weeks=WEEKS, include_era=True)
    est_excl = estimate_panel(week_keep, weeks=WEEKS, include_era=True)

    base = pd.read_csv(BASELINE_COEF).set_index("term")
    for term in ["rating_w2", "rating_w3", "rating_w4"]:
        b = float(est_full["res"].params[est_full["names"].index(term)])
        b1 = float(base.loc[term, "estimate"])
        assert abs(b - b1) < 2e-6, (term, b, b1)

    terms = est_excl["within"]
    coef = pd.concat(
        [
            tidy(est_full, terms, "full_338"),
            tidy(est_excl, terms, "excl_week2_jumps_325"),
        ],
        ignore_index=True,
    )
    coef.to_csv(OUT_COEF, index=False)

    fit = pd.DataFrame(
        [
            fit_row(est_full, "full_338"),
            fit_row(est_excl, "excl_week2_jumps_325"),
        ]
    )
    fit.to_csv(OUT_FIT, index=False)

    # ------------------------------------------------------------- print
    print("\nScore x week coefficients, full vs excluding the 13 jumps:")
    show = coef[coef["term"].str.startswith("rating_")][
        ["model", "term", "estimate", "std_error", "ci95_low", "ci95_high",
         "p_value", "n_obs", "n_albums"]
    ]
    print(show.to_string(index=False))

    print("\nControls, full vs excluding the 13 jumps:")
    print(
        coef[coef["term"].str.startswith(("top10_", "lns1_"))][
            ["model", "term", "estimate", "std_error", "p_value"]
        ].to_string(index=False)
    )
    print("\nFit:")
    print(
        fit[["model", "n_obs", "n_albums", "n_parameters", "r2_relative_units",
             "rmse_relative_units"]].to_string(index=False)
    )

    print("\nSaved:")
    for path in [OUT_COEF, OUT_FIT, OUT_EXCL]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
