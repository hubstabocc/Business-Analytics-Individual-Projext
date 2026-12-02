# 09_describe_retention.py
#
# Reads:  data/derived/retention_sample_week.csv
#         data/derived/retention_album_summary.csv
#         results/retention_selection_comparison.csv
#         results/retention_sample_composition.csv
# Writes: results/retention_trajectory_stats.csv
#         results/retention_week4_stats.csv
#         results/retention_trajectory_shapes.csv
#         results/retention_notable_trajectories.csv
#         results/retention_initial_units_by_group.csv
#         results/retention_sensitivity_excl_flags.csv
#         results/retention_descriptive_summary.csv
#         results/fig_retention_mean_median_by_category.png
#         results/fig_retention_distribution_by_category.png
#         results/fig_retention_era_median_by_category.png
#         results/fig_retention_initial_units_by_category.png
#
# Descriptive only. No regression, no hypothesis test, no p-values.
# "95% mean interval" = mean +/- 1.96 * (SD / sqrt(n)); it is a descriptive
# summary of the sampling-like variability of the group mean, not a test.
#
# The main figures show means and medians separately because the mean is
# strongly influenced by 10 albums whose week-2 consumption is at least twice
# their week-1 consumption. Medians and IQRs are the robust summaries.

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

WEEK = "data/derived/retention_sample_week.csv"
ALBUM = "data/derived/retention_album_summary.csv"
SELECTION = "results/retention_selection_comparison.csv"
COMPOSITION = "results/retention_sample_composition.csv"

OUT_TRAJ = "results/retention_trajectory_stats.csv"
OUT_W4 = "results/retention_week4_stats.csv"
OUT_SHAPES = "results/retention_trajectory_shapes.csv"
OUT_NOTABLE = "results/retention_notable_trajectories.csv"
OUT_UNITS = "results/retention_initial_units_by_group.csv"
OUT_SENS = "results/retention_sensitivity_excl_flags.csv"
OUT_SUMMARY = "results/retention_descriptive_summary.csv"

FIG_MAIN = "results/fig_retention_mean_median_by_category.png"
FIG_BOX = "results/fig_retention_distribution_by_category.png"
FIG_ERA = "results/fig_retention_era_median_by_category.png"
FIG_UNITS = "results/fig_retention_initial_units_by_category.png"

CATS = ["low", "medium", "high"]
COLORS = {"low": "#D55E00", "medium": "#0072B2", "high": "#009E73"}
CAT_LABEL = {
    "low": "Low (score <= 5.7)",
    "medium": "Medium (5.7-7.7)",
    "high": "High (score > 7.7)",
}
ERA_LABEL = {"top40": "Top-40 era", "top10": "Top-10 era"}


def stats(s: pd.Series) -> dict:
    n = int(s.size)
    mean = float(s.mean())
    median = float(s.median())
    sd = float(s.std(ddof=1)) if n > 1 else np.nan
    se = sd / np.sqrt(n) if n > 1 else 0.0
    p10, p25, p75, p90 = [float(s.quantile(q)) for q in (0.10, 0.25, 0.75, 0.90)]
    return {
        "n": n,
        "mean": round(mean, 4),
        "median": round(median, 4),
        "sd": round(sd, 4),
        "se": round(se, 4),
        "ci95_low": round(mean - 1.96 * se, 4),
        "ci95_high": round(mean + 1.96 * se, 4),
        "p10": round(p10, 4),
        "p25": round(p25, 4),
        "p75": round(p75, 4),
        "p90": round(p90, 4),
        "min": round(float(s.min()), 4),
        "max": round(float(s.max()), 4),
        "skew": round(float(s.skew()), 4) if sd > 0 else 0.0,
        "n_gt_100": int((s > 100).sum()),
        "n_lt_50": int((s < 50).sum()),
    }


def group_masks(df: pd.DataFrame) -> list[tuple[str, str, pd.Series]]:
    out: list[tuple[str, str, pd.Series]] = [
        ("overall", "all", pd.Series(True, index=df.index)),
    ]
    for cat in CATS:
        out.append(("score_category", cat, df["score_category"] == cat))
    for era in ["top40", "top10"]:
        out.append(("era", era, df["era"] == era))
    for era in ["top40", "top10"]:
        for cat in CATS:
            out.append(
                (
                    "era_category",
                    f"{era} | {cat}",
                    (df["era"] == era) & (df["score_category"] == cat),
                )
            )
    return out


def main() -> None:
    week = pd.read_csv(
        WEEK, parse_dates=["chart_date", "reviewed", "entry_chart_date"]
    )
    album = pd.read_csv(ALBUM, parse_dates=["reviewed", "entry_chart_date"])
    sel = pd.read_csv(SELECTION)
    comp = pd.read_csv(COMPOSITION)

    assert len(week) == 1352, f"expected 1,352 album-weeks, got {len(week)}"
    assert len(album) == 338, f"expected 338 albums, got {len(album)}"
    assert week.groupby("album_id").size().eq(4).all()
    assert week["retention_index"].notna().all()

    week["era_category"] = week["era"] + " | " + week["score_category"]
    album["era_category"] = album["era"] + " | " + album["score_category"]

    # ------------------------------------------------------- trajectory stats
    traj_rows: list[dict] = []
    for group_type, name, mask in group_masks(week):
        sub = week[mask]
        for w in [1, 2, 3, 4]:
            s = sub.loc[sub["week"] == w, "retention_index"]
            traj_rows.append(
                {
                    "group_type": group_type,
                    "group": name,
                    "week": w,
                    **stats(s),
                }
            )
    traj = pd.DataFrame(traj_rows)
    traj.to_csv(OUT_TRAJ, index=False)

    # ------------------------------------------------------------ week 4
    w4_rows: list[dict] = []
    for group_type, name, mask in group_masks(week):
        sub = week[mask & (week["week"] == 4)]
        s = sub["retention_index"]
        log_s = np.log(s / 100.0)
        d = stats(s)
        w4_rows.append(
            {
                "group_type": group_type,
                "group": name,
                "n": d["n"],
                "mean": d["mean"],
                "median": d["median"],
                "sd": d["sd"],
                "iqr": round(d["p75"] - d["p25"], 4),
                "p10": d["p10"],
                "p25": d["p25"],
                "p75": d["p75"],
                "p90": d["p90"],
                "min": d["min"],
                "max": d["max"],
                "skew": d["skew"],
                "mean_log_retention": round(float(log_s.mean()), 4),
                "median_log_retention": round(float(log_s.median()), 4),
                "sd_log_retention": round(float(log_s.std(ddof=1)), 4),
                "n_gt_100": d["n_gt_100"],
                "share_gt_100": round(d["n_gt_100"] / d["n"], 4),
                "n_lt_50": d["n_lt_50"],
                "share_lt_50": round(d["n_lt_50"] / d["n"], 4),
                "n_gt_150": int((s > 150).sum()),
            }
        )
    w4 = pd.DataFrame(w4_rows)
    w4.to_csv(OUT_W4, index=False)

    # ------------------------------------------------------------- shapes
    shape_rows: list[dict] = []
    for group_type, name, mask in group_masks(album):
        sub = album[mask]
        n = len(sub)
        n_any = int(sub["any_increase"].sum())
        n_strict = int(sub["strict_decline"].sum())
        n_flat = n - n_any - n_strict
        shape_rows.append(
            {
                "group_type": group_type,
                "group": name,
                "n": n,
                "n_strict_decline": n_strict,
                "share_strict_decline": round(n_strict / n, 4),
                "n_any_increase": n_any,
                "share_any_increase": round(n_any / n, 4),
                "n_flat": n_flat,
                "n_week2_jump_ge2x": int(sub["week2_jump_ge2x"].sum()),
                "n_max_increase_gt10": int((sub["max_week_increase"] > 10).sum()),
                "n_max_increase_gt50": int((sub["max_week_increase"] > 50).sum()),
                "n_r4_gt100": int((sub["retention_w4"] > 100).sum()),
                "n_r4_gt150": int((sub["retention_w4"] > 150).sum()),
                "n_r4_lt50": int((sub["retention_w4"] < 50).sum()),
            }
        )
    shapes = pd.DataFrame(shape_rows)
    shapes.to_csv(OUT_SHAPES, index=False)

    # ---------------------------------------------------- notable albums
    cols = [
        "mt_artist", "mt_album", "rating", "score_category", "era",
        "entry_chart_date", "entry_rank", "initial_units",
        "retention_w2", "retention_w3", "retention_w4",
        "max_week_increase", "partial_baseline", "week2_jump_ge2x",
    ]

    def add_note(df: pd.DataFrame, note_type: str) -> pd.DataFrame:
        out = df[cols].copy()
        out.insert(0, "note_type", note_type)
        out.insert(1, "rank_within", np.arange(1, len(out) + 1))
        return out

    high = add_note(album.nlargest(10, "retention_w4"), "highest_week4")
    low = add_note(album.nsmallest(10, "retention_w4"), "lowest_week4")
    rebound = album[
        (~album["week2_jump_ge2x"]) & (album["max_week_increase"] > 10)
    ].nlargest(10, "max_week_increase")
    rebound = add_note(rebound, "largest_rebound_excl_jump")
    notable = pd.concat([high, low, rebound], ignore_index=True)
    notable.to_csv(OUT_NOTABLE, index=False)

    # --------------------------------------------------- initial units table
    units_rows: list[dict] = []
    for group_type, name, mask in group_masks(album):
        sub = album[mask]
        s = sub["initial_units"]
        units_rows.append(
            {
                "group_type": group_type,
                "group": name,
                "n": len(sub),
                "median": round(float(s.median()), 1),
                "q25": round(float(s.quantile(0.25)), 1),
                "q75": round(float(s.quantile(0.75)), 1),
                "mean": round(float(s.mean()), 1),
                "sd": round(float(s.std(ddof=1)), 1),
                "min": round(float(s.min()), 1),
                "max": round(float(s.max()), 1),
                "median_entry_rank": float(sub["entry_rank"].median()),
            }
        )
    pd.DataFrame(units_rows).to_csv(OUT_UNITS, index=False)

    # ------------------------------------------------------- sensitivity
    variants = [
        (
            "full_338",
            pd.Series(True, index=album.index),
            "approved primary sample",
        ),
        (
            "excl_week2_jump_ge2x",
            ~album["week2_jump_ge2x"],
            "excludes 13 albums whose week-2 consumption is at least twice week 1",
        ),
        (
            "excl_all_data_quality_flags",
            ~album["flag_any"],
            "excludes 16 albums with a week-2 jump, a rebound > 50 points, or a non-entry baseline",
        ),
    ]
    sens_rows: list[dict] = []
    for variant, mask, note in variants:
        for group in ["all", "low", "medium", "high"]:
            sub = album[mask]
            if group != "all":
                sub = sub[sub["score_category"] == group]
            sens_rows.append(
                {
                    "variant": variant,
                    "group": group,
                    "n": len(sub),
                    "mean_w2": round(float(sub["retention_w2"].mean()), 2),
                    "median_w2": round(float(sub["retention_w2"].median()), 2),
                    "mean_w4": round(float(sub["retention_w4"].mean()), 2),
                    "median_w4": round(float(sub["retention_w4"].median()), 2),
                    "sd_w4": round(float(sub["retention_w4"].std(ddof=1)), 2),
                    "variant_note": note,
                }
            )
    sens = pd.DataFrame(sens_rows)
    sens.to_csv(OUT_SENS, index=False)

    # ---------------------------------------------------- summary metrics
    def tval(group_type: str, group: str, w: int, col: str) -> float:
        row = traj[
            (traj["group_type"] == group_type)
            & (traj["group"] == group)
            & (traj["week"] == w)
        ]
        return float(row[col].iloc[0])

    def w4val(group_type: str, group: str, col: str) -> float:
        row = w4[(w4["group_type"] == group_type) & (w4["group"] == group)]
        return float(row[col].iloc[0])

    def selval(cohort: str, col: str) -> float:
        return float(sel.loc[sel["cohort"] == cohort, col].iloc[0])

    def compval(group_type: str, group: str, col: str) -> float:
        row = comp[(comp["group_type"] == group_type) & (comp["group"] == group)]
        return float(row[col].iloc[0])

    n_pre_units = int(selval("pre_entry_with_entry_units", "n"))
    metrics = [
        ("n_albums", 338, "primary four-week sample"),
        ("n_album_weeks", 1352, "338 albums x 4 weeks"),
        ("n_low", 82, "score <= 5.7"),
        ("n_medium", 169, "5.8 <= score <= 7.7"),
        ("n_high", 87, "score > 7.7"),
        ("n_top40", 253, "first chart date on or before 2016-06-18"),
        ("n_top10", 85, "first chart date on or after 2016-06-25"),
        ("rating_mean", round(float(album["rating"].mean()), 3), "album review score"),
        ("rating_median", round(float(album["rating"].median()), 3), "album review score"),
        ("initial_units_median", compval("overall", "all", "initial_units_median"), "first chart week"),
        ("entry_rank_median", compval("overall", "all", "entry_rank_median"), "rank in first chart week"),
        ("days_before_entry_median", compval("overall", "all", "days_before_entry_median"), "review date to first chart date"),
        ("mean_retention_w2", tval("overall", "all", 2, "mean"), "normalized index"),
        ("median_retention_w2", tval("overall", "all", 2, "median"), "normalized index"),
        ("mean_retention_w3", tval("overall", "all", 3, "mean"), "normalized index"),
        ("median_retention_w3", tval("overall", "all", 3, "median"), "normalized index"),
        ("mean_retention_w4", tval("overall", "all", 4, "mean"), "normalized index"),
        ("median_retention_w4", tval("overall", "all", 4, "median"), "normalized index"),
        ("mean_w4_low", w4val("score_category", "low", "mean"), "normalized index"),
        ("median_w4_low", w4val("score_category", "low", "median"), "normalized index"),
        ("mean_w4_medium", w4val("score_category", "medium", "mean"), "normalized index"),
        ("median_w4_medium", w4val("score_category", "medium", "median"), "normalized index"),
        ("mean_w4_high", w4val("score_category", "high", "mean"), "normalized index"),
        ("median_w4_high", w4val("score_category", "high", "median"), "normalized index"),
        ("mean_w4_top40", w4val("era", "top40", "mean"), "normalized index"),
        ("median_w4_top40", w4val("era", "top40", "median"), "normalized index"),
        ("mean_w4_top10", w4val("era", "top10", "mean"), "normalized index"),
        ("median_w4_top10", w4val("era", "top10", "median"), "normalized index"),
        ("median_initial_units_top40", compval("era", "top40", "initial_units_median"), "first chart week"),
        ("median_initial_units_top10", compval("era", "top10", "initial_units_median"), "first chart week"),
        ("n_week2_jump_ge2x", int(album["week2_jump_ge2x"].sum()), "week-2 index >= 200"),
        ("n_partial_baseline", int(album["partial_baseline"].sum()), "first observed week is not chart week 1"),
        ("n_r4_gt100", int((album["retention_w4"] > 100).sum()), "week-4 index > 100"),
        ("n_r4_gt150", int((album["retention_w4"] > 150).sum()), "week-4 index > 150"),
        ("n_r4_lt50", int((album["retention_w4"] < 50).sum()), "week-4 index < 50"),
        ("n_any_increase", int(album["any_increase"].sum()), "at least one week-on-week increase"),
        ("n_strict_decline", int(album["strict_decline"].sum()), "declines in all three steps"),
        ("n_flagged_any", int(album["flag_any"].sum()), "union of data-quality flags"),
        ("n_pre_entry_reviews", int(selval("pre_entry_reviews", "n")), "eligible pre-entry cohort"),
        ("n_pre_entry_with_entry_units", n_pre_units, "pre-entry cohort with a first-week figure"),
        ("n_two_week_sample", int(selval("two_week_sample", "n")), "two consecutive weeks"),
        ("n_four_week_sample", 338, "four consecutive weeks"),
        ("share_four_week_of_pre_entry_units", round(338 / n_pre_units, 4), "338 / 1,076"),
        ("share_high_pre_entry_units", selval("pre_entry_with_entry_units", "share_high"), "high-rated share before retention filter"),
        ("share_high_four_week", selval("four_week_sample", "share_high"), "high-rated share in the sample"),
        ("share_low_pre_entry_units", selval("pre_entry_with_entry_units", "share_low"), "low-rated share before retention filter"),
        ("share_low_four_week", selval("four_week_sample", "share_low"), "low-rated share in the sample"),
        ("mean_w4_excl_week2_jump", float(sens[(sens.variant == "excl_week2_jump_ge2x") & (sens.group == "all")]["mean_w4"].iloc[0]), "diagnostic, not an approved exclusion"),
        ("median_w4_excl_week2_jump", float(sens[(sens.variant == "excl_week2_jump_ge2x") & (sens.group == "all")]["median_w4"].iloc[0]), "diagnostic, not an approved exclusion"),
        ("mean_w4_excl_all_flags", float(sens[(sens.variant == "excl_all_data_quality_flags") & (sens.group == "all")]["mean_w4"].iloc[0]), "diagnostic, not an approved exclusion"),
        ("median_w4_excl_all_flags", float(sens[(sens.variant == "excl_all_data_quality_flags") & (sens.group == "all")]["median_w4"].iloc[0]), "diagnostic, not an approved exclusion"),
    ]
    pd.DataFrame(metrics, columns=["metric", "value", "note"]).to_csv(OUT_SUMMARY, index=False)

    # -------------------------------------------------------------- figures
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

    # Figure 1: mean and median in separate rows, category panels.
    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.8), sharex=True)
    for j, cat in enumerate(CATS):
        sub = traj[
            (traj["group_type"] == "score_category") & (traj["group"] == cat)
        ].sort_values("week")
        n = int(sub["n"].iloc[0])
        for i, (stat, lo, hi, ylim, ylab) in enumerate(
            [
                ("mean", "ci95_low", "ci95_high", (0, 220), "Mean retention index"),
                ("median", "p25", "p75", (0, 110), "Median retention index"),
            ]
        ):
            ax = axes[i, j]
            ax.plot(
                sub["week"], sub[stat], color=COLORS[cat], marker="o",
                markersize=4, linewidth=1.8,
            )
            ax.fill_between(
                sub["week"], sub[lo], sub[hi], color=COLORS[cat],
                alpha=0.18, linewidth=0,
            )
            ax.axhline(100, color="0.60", linewidth=0.8, linestyle=":")
            ax.set_ylim(*ylim)
            ax.set_xticks([1, 2, 3, 4])
            if j == 0:
                ax.set_ylabel(ylab)
            if i == 1:
                ax.set_xlabel("Chart week")
        axes[0, j].set_title(f"{CAT_LABEL[cat]} (n={n})")
    fig.suptitle(
        "Normalized consumption trajectories by review-score category",
        y=0.98,
    )
    fig.text(
        0.5, 0.01,
        "Top row: mean with descriptive 95% mean interval. Bottom row: median "
        "with interquartile range. The mean is sensitive to 10 albums with "
        "week-2 consumption at least twice week 1.",
        ha="center", fontsize=7.5,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.95])
    fig.savefig(FIG_MAIN, bbox_inches="tight")
    plt.close(fig)

    # Figure 2: distributions by week, log scale.
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.2), sharey=True)
    for ax, cat in zip(axes, CATS):
        data = [
            week.loc[
                (week["score_category"] == cat) & (week["week"] == w),
                "retention_index",
            ].to_numpy()
            for w in [1, 2, 3, 4]
        ]
        bp = ax.boxplot(
            data,
            positions=[1, 2, 3, 4],
            widths=0.55,
            patch_artist=True,
            medianprops=dict(color="black", linewidth=1.2),
            whiskerprops=dict(color="0.35"),
            capprops=dict(color="0.35"),
            flierprops=dict(
                marker="o", markersize=3, markerfacecolor=COLORS[cat],
                markeredgecolor="none", alpha=0.6,
            ),
        )
        for patch in bp["boxes"]:
            patch.set_facecolor(COLORS[cat])
            patch.set_alpha(0.45)
        ax.set_yscale("log")
        ax.set_ylim(5, 5000)
        ax.set_yticks([10, 25, 50, 100, 250, 500, 1000, 2500])
        ax.set_yticklabels(["10", "25", "50", "100", "250", "500", "1,000", "2,500"])
        ax.axhline(100, color="0.60", linewidth=0.8, linestyle=":")
        ax.set_xticks([1, 2, 3, 4])
        ax.set_xlabel("Chart week")
        n = int((week["score_category"] == cat).sum() / 4)
        ax.set_title(f"{CAT_LABEL[cat]} (n={n})")
    axes[0].set_ylabel("Retention index (log scale)")
    fig.suptitle("Distribution of normalized consumption by week and score category", y=1.02)
    fig.text(
        0.5, -0.04,
        "Log scale. Boxes: interquartile range; line: median; whiskers: 1.5 IQR; "
        "dots: albums outside the whiskers.",
        ha="center", fontsize=7.5,
    )
    fig.tight_layout()
    fig.savefig(FIG_BOX, bbox_inches="tight")
    plt.close(fig)

    # Figure 3: era comparison, medians only.
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), sharey=True)
    for ax, era in zip(axes, ["top40", "top10"]):
        for cat in CATS:
            sub = traj[
                (traj["group_type"] == "era_category")
                & (traj["group"] == f"{era} | {cat}")
            ].sort_values("week")
            ax.plot(
                sub["week"], sub["median"], color=COLORS[cat], marker="o",
                markersize=4, linewidth=1.8,
                label=CAT_LABEL[cat].split(" (")[0],
            )
        ax.axhline(100, color="0.60", linewidth=0.8, linestyle=":")
        ax.set_ylim(0, 110)
        ax.set_xticks([1, 2, 3, 4])
        ax.set_xlabel("Chart week")
        n = int(album[album["era"] == era].shape[0])
        ax.set_title(f"{ERA_LABEL[era]} (n={n})")
    axes[0].set_ylabel("Median retention index")
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.suptitle("Median retention trajectories by era and score category", y=1.02)
    fig.text(
        0.5, -0.04,
        "Medians only; cell means are in retention_week4_stats.csv and are "
        "sensitive to the 13 extreme week-2 jumps, all in the top-40 era.",
        ha="center", fontsize=7.5,
    )
    fig.tight_layout()
    fig.savefig(FIG_ERA, bbox_inches="tight")
    plt.close(fig)

    # Figure 4: initial units comparability.
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), sharey=True)
    for ax, era in zip(axes, ["top40", "top10"]):
        data = [
            album.loc[
                (album["era"] == era) & (album["score_category"] == cat),
                "initial_units",
            ].to_numpy()
            for cat in CATS
        ]
        bp = ax.boxplot(
            data,
            positions=[1, 2, 3],
            widths=0.55,
            patch_artist=True,
            medianprops=dict(color="black", linewidth=1.2),
            whiskerprops=dict(color="0.35"),
            capprops=dict(color="0.35"),
            flierprops=dict(
                marker="o", markersize=3, markerfacecolor="0.4",
                markeredgecolor="none", alpha=0.6,
            ),
        )
        for patch, cat in zip(bp["boxes"], CATS):
            patch.set_facecolor(COLORS[cat])
            patch.set_alpha(0.45)
        for i, cat in enumerate(CATS):
            med = float(np.median(data[i]))
            ax.text(i + 1, med * 1.12, f"{med / 1000:.0f}k", ha="center", fontsize=7)
        ax.set_yscale("log")
        ax.set_ylim(20000, 3000000)
        ax.set_xticks([1, 2, 3])
        ax.set_xticklabels(["Low", "Medium", "High"])
        n = int(album[album["era"] == era].shape[0])
        ax.set_title(f"{ERA_LABEL[era]} (n={n})")
    axes[0].set_ylabel("Initial-week units (log scale)")
    fig.suptitle("Initial-week consumption by era and score category", y=1.02)
    fig.text(
        0.5, -0.04,
        "Log scale. Boxes: interquartile range; line: median; labels give median "
        "initial units. Top-10-era albums are larger because chart depth is 10.",
        ha="center", fontsize=7.5,
    )
    fig.tight_layout()
    fig.savefig(FIG_UNITS, bbox_inches="tight")
    plt.close(fig)

    # -------------------------------------------------------------- print
    print(f"Albums: {len(album)} | album-weeks: {len(week)}")
    print("\nWeek-4 retention by score category:")
    print(
        w4[w4["group_type"] == "score_category"][
            ["group", "n", "mean", "median", "sd", "p25", "p75", "min", "max"]
        ].to_string(index=False)
    )
    print("\nTrajectory medians (all albums):")
    print(
        traj[(traj["group_type"] == "overall")][
            ["week", "n", "mean", "median", "p25", "p75", "ci95_low", "ci95_high"]
        ].to_string(index=False)
    )
    print("\nSensitivity to data-quality flags (week 4):")
    print(
        sens[sens["group"] == "all"][
            ["variant", "n", "mean_w4", "median_w4"]
        ].to_string(index=False)
    )
    print("\nSaved:")
    for path in [
        OUT_TRAJ, OUT_W4, OUT_SHAPES, OUT_NOTABLE, OUT_UNITS, OUT_SENS,
        OUT_SUMMARY, FIG_MAIN, FIG_BOX, FIG_ERA, FIG_UNITS,
    ]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
