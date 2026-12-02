# 12_robustness_visualization.py
#
# Reads:  data/derived/retention_album_summary.csv
# Writes: results/fig_robustness_score_vs_week4.png
#         results/retention_score_week4_correlations.csv
#         results/retention_score_week4_lowess.csv
#
# Stage 3, task 1: continuous Pitchfork score against four-week log retention.
#
#   y = ln(S_i4 / S_i1) = log_retention_w4
#
# One point per album (338 four-week survivors). The smoothed trend is a
# LOWESS curve (fraction 2/3, 3 robust bisquare iterations), shown overall and
# separately by chart era. Robust iterations downweight the known extreme
# week-2 consumption jumps; the raw points are all plotted, with those 10
# albums marked by open squares so the tail is visible rather than hidden.
#
# The LOWESS curve coordinates are saved so every statement about the trend
# can be traced to a results file. No model, test or sample change here.

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.nonparametric.smoothers_lowess import lowess

sys.path.insert(0, str(Path(__file__).resolve().parent))
from my_analysis.robustness import ALBUM_FILE  # noqa: E402

OUT_FIG = "results/fig_robustness_score_vs_week4.png"
OUT_CORR = "results/retention_score_week4_correlations.csv"
OUT_LOWESS = "results/retention_score_week4_lowess.csv"

SEED = 20261201
FRAC = 2.0 / 3.0
ROBUST_IT = 3
ERA_LABEL = {"top40": "Top-40 era", "top10": "Top-10 era"}
ERA_COLOR = {"top40": "#0072B2", "top10": "#D55E00"}


def main() -> None:
    np.random.seed(SEED)

    album = pd.read_csv(ALBUM_FILE, parse_dates=["reviewed", "entry_chart_date"])
    print(f"Albums read: {len(album)}")
    n_before = len(album)
    album = album.dropna(subset=["rating", "log_retention_w4", "era"])
    print(
        f"Rows dropped for missing plot variables: {n_before - len(album)} "
        "(none expected; all four-week survivors have a score and a week-4 figure)"
    )
    assert len(album) == 338

    print("\nSample for the plot:")
    for era in ["top40", "top10"]:
        sub = album[album["era"] == era]
        print(
            f"  {era:6s} n={len(sub):3d}  "
            f"week2_jump_ge2x={int(sub['week2_jump_ge2x'].sum())}"
        )

    # ------------------------------------------------------------- correlations
    corr_rows = []
    groups = [
        ("all", album, "all four-week survivors"),
        ("top40", album[album["era"] == "top40"], "top-40 era"),
        ("top10", album[album["era"] == "top10"], "top-10 era"),
    ]
    for name, sub, note in groups:
        x = sub["rating"].to_numpy(dtype=float)
        y = sub["log_retention_w4"].to_numpy(dtype=float)
        pr, pp = stats.pearsonr(x, y)
        sr, sp = stats.spearmanr(x, y)
        corr_rows.append(
            {
                "group": name,
                "n": len(sub),
                "pearson_r": round(float(pr), 4),
                "pearson_p": round(float(pp), 6),
                "spearman_rho": round(float(sr), 4),
                "spearman_p": round(float(sp), 6),
                "note": note,
            }
        )
    corr = pd.DataFrame(corr_rows)
    corr.to_csv(OUT_CORR, index=False)

    # ---------------------------------------------------------------- LOWESS
    lowess_rows = []
    curves = {}
    for name, sub, _ in groups:
        x = sub["rating"].to_numpy(dtype=float)
        y = sub["log_retention_w4"].to_numpy(dtype=float)
        fit = lowess(y, x, frac=FRAC, it=ROBUST_IT, return_sorted=True)
        curves[name] = fit
        for xi, yi in fit:
            lowess_rows.append(
                {
                    "group": name,
                    "rating": round(float(xi), 6),
                    "fitted_log_retention": round(float(yi), 6),
                    "fitted_retention_index": round(100.0 * float(np.exp(yi)), 4),
                    "frac": FRAC,
                    "robust_iterations": ROBUST_IT,
                    "n": len(sub),
                }
            )
    lowess_df = pd.DataFrame(lowess_rows).drop_duplicates(
        subset=["group", "rating", "fitted_log_retention"]
    )
    lowess_df.to_csv(OUT_LOWESS, index=False)

    # ---------------------------------------------------------------- figure
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.titlesize": 9.5,
            "axes.labelsize": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 200,
            "savefig.dpi": 200,
        }
    )

    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.3), sharey=True)

    # Panel A: all albums, one smoother.
    ax = axes[0]
    regular = album[~album["week2_jump_ge2x"]]
    jumped = album[album["week2_jump_ge2x"]]
    ax.scatter(
        regular["rating"], regular["log_retention_w4"],
        s=16, color="0.35", alpha=0.55, linewidths=0, label="Album",
    )
    ax.scatter(
        jumped["rating"], jumped["log_retention_w4"],
        s=24, facecolors="none", edgecolors="#CC79A7", linewidths=1.1,
        label="Week-2 jump >= 2x (n=13)",
    )
    fit = curves["all"]
    ax.plot(fit[:, 0], fit[:, 1], color="#009E73", linewidth=2.2,
            label="LOWESS, all albums")
    ax.axhline(0, color="0.6", linewidth=0.8, linestyle=":")
    ax.set_xlim(1.1, 10.2)
    ax.set_xlabel("Pitchfork review score")
    ax.set_ylabel("log week-4 retention, ln(S4 / S1)")
    ax.set_title(f"All four-week survivors (n={len(album)})")
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")

    # Panel B: by era, with era-specific smoothers.
    ax = axes[1]
    for era in ["top40", "top10"]:
        sub = album[album["era"] == era]
        ax.scatter(
            sub["rating"], sub["log_retention_w4"],
            s=16, color=ERA_COLOR[era], alpha=0.55, linewidths=0,
            label=f"{ERA_LABEL[era]} (n={len(sub)})",
        )
        fit = curves[era]
        ax.plot(fit[:, 0], fit[:, 1], color=ERA_COLOR[era], linewidth=2.0)
    ax.plot(
        curves["all"][:, 0], curves["all"][:, 1],
        color="0.45", linewidth=1.2, linestyle="--", label="LOWESS, all albums",
    )
    ax.axhline(0, color="0.6", linewidth=0.8, linestyle=":")
    ax.set_xlim(1.1, 10.2)
    ax.set_xlabel("Pitchfork review score")
    ax.set_title("By chart era")
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")

    fig.suptitle(
        "Review score and four-week consumption retention (one point per album)",
        y=0.99,
    )
    fig.text(
        0.5, 0.01,
        "y = ln(week-4 consumption / week-1 consumption); 0 = no change. "
        "LOWESS: fraction 2/3, 3 robust iterations. The top-10 smoother rests "
        "on 77 albums and is less stable.",
        ha="center", fontsize=7.2,
    )
    fig.tight_layout(rect=[0, 0.05, 1, 0.95])
    fig.savefig(OUT_FIG, bbox_inches="tight")
    plt.close(fig)

    print("\nCorrelations (score vs log week-4 retention):")
    print(corr[["group", "n", "pearson_r", "pearson_p", "spearman_rho"]]
          .to_string(index=False))

    print("\nLOWESS fitted values at selected scores (all albums):")
    fa = pd.DataFrame(curves["all"], columns=["rating", "fitted"])
    for x0 in [4.0, 5.0, 6.0, 7.0, 8.0, 9.0]:
        row = fa.iloc[(fa["rating"] - x0).abs().argsort().iloc[0]]
        print(f"  score {x0:.1f}: fitted {float(row['fitted']):+.4f} "
              f"(index {100 * np.exp(float(row['fitted'])):.1f})")

    print("\nSaved:")
    for path in [OUT_FIG, OUT_CORR, OUT_LOWESS]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
