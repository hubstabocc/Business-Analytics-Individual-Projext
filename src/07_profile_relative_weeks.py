# 07_profile_relative_weeks.py
#
# Reads:  data/derived/analysis_panel.csv
# Writes: results/relative_week_review_profile.csv
#         results/relative_week_window_counts.csv
#         results/relative_week_summary.csv
#         results/relative_week_by_score.csv
#         results/relative_week_week0_nearest.csv
#
# Diagnostic only. No pre/post window is imposed and no statistical model is
# estimated. The goal is to show:
#   - how many matched reviews have chart weeks before and/or after week 0;
#   - how many have >= k weeks on both sides, for k = 1..12;
#   - how those counts change when only rows with unit figures are used;
#   - whether availability differs by score_category;
#   - which reviews needed the nearest-week fallback for week 0.
#
# Definitions:
#   pre  = relative_week < 0
#   post = relative_week > 0
#   at   = relative_week == 0
#   both = at least one pre and at least one post week
#   balanced_weeks = min(n_pre, n_post)
# A review with no pre/post weeks but a week-0 row is "at_only".
# A review with no rows at all cannot occur (matched entities have chart rows).
# In the units sample, reviews with no unit rows are reported separately.

import numpy as np
import pandas as pd

PANEL = "data/derived/analysis_panel.csv"

OUT_PROFILE = "results/relative_week_review_profile.csv"
OUT_WINDOW = "results/relative_week_window_counts.csv"
OUT_SUMMARY = "results/relative_week_summary.csv"
OUT_SCORE = "results/relative_week_by_score.csv"
OUT_WINDOW_SCORE = "results/relative_week_window_by_score.csv"
OUT_POSITION = "results/relative_week_review_position.csv"
OUT_WEEK0 = "results/relative_week_week0_nearest.csv"

K_MAX = 12


def availability(n_pre: pd.Series, n_post: pd.Series) -> pd.Series:
    out = pd.Series("at_only", index=n_pre.index, dtype="object")
    out.loc[n_post > 0] = "post_only"
    out.loc[n_pre > 0] = "pre_only"
    out.loc[(n_pre > 0) & (n_post > 0)] = "both"
    return out


def build_profile(panel: pd.DataFrame) -> pd.DataFrame:
    panel = panel.copy()
    panel["pair_id"] = (
        panel["rv_artist"].astype(str) + " || " + panel["rv_album"].astype(str)
    )

    base = panel.groupby("pair_id").agg(
        rv_artist=("rv_artist", "first"),
        rv_album=("rv_album", "first"),
        rating=("rating", "first"),
        score_category=("score_category", "first"),
        reviewed=("reviewed", "first"),
        match_rule=("match_rule", "first"),
        week0_rule=("week0_rule", "first"),
        review_week_date=("review_week_date", "first"),
    )

    flags = panel.assign(
        n_pre=(panel["relative_week"] < 0).astype("int64"),
        n_post=(panel["relative_week"] > 0).astype("int64"),
        n_at=(panel["relative_week"] == 0).astype("int64"),
    )
    counts = flags.groupby("pair_id")[["n_pre", "n_post", "n_at"]].sum()
    rng = panel.groupby("pair_id")["relative_week"].agg(
        n_chart_weeks="size", min_relative_week="min", max_relative_week="max"
    )

    units = panel[panel["weekly_units"].notna()].copy()
    uflags = units.assign(
        n_pre_units=(units["relative_week"] < 0).astype("int64"),
        n_post_units=(units["relative_week"] > 0).astype("int64"),
        n_at_units=(units["relative_week"] == 0).astype("int64"),
    )
    ucounts = uflags.groupby("pair_id")[
        ["n_pre_units", "n_post_units", "n_at_units"]
    ].sum()
    urng = units.groupby("pair_id")["relative_week"].agg(
        n_units_weeks="size",
        min_relative_week_units="min",
        max_relative_week_units="max",
    )

    ucounts = ucounts.reindex(base.index, fill_value=0)
    urng = urng.reindex(base.index)
    urng["n_units_weeks"] = urng["n_units_weeks"].fillna(0).astype("int64")

    profile = base.join(counts).join(rng).join(ucounts).join(urng)

    profile["balanced_weeks"] = np.minimum(profile["n_pre"], profile["n_post"])
    profile["availability"] = availability(profile["n_pre"], profile["n_post"])

    profile["balanced_weeks_units"] = np.where(
        profile["n_units_weeks"] > 0,
        np.minimum(profile["n_pre_units"], profile["n_post_units"]),
        np.nan,
    )
    profile["availability_units"] = np.where(
        profile["n_units_weeks"] > 0,
        availability(profile["n_pre_units"], profile["n_post_units"]),
        "no_units_rows",
    )

    return profile.sort_values(["rv_artist", "rv_album"]).reset_index(drop=False)


def window_table(panel: pd.DataFrame, profile: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []

    for sample in ["all_rows", "units_rows"]:
        if sample == "all_rows":
            sub_panel = panel
            pre, post = profile["n_pre"], profile["n_post"]
            balanced = profile["balanced_weeks"]
        else:
            sub_panel = panel[panel["weekly_units"].notna()]
            pre, post = profile["n_pre_units"], profile["n_post_units"]
            balanced = profile["balanced_weeks_units"]

        for k in range(1, K_MAX + 1):
            # Definition A: at least k pre and k post weeks ANYWHERE for the review.
            ge_pre = pre >= k
            ge_post = post >= k
            both = ge_pre & ge_post
            ids = profile.loc[both, "pair_id"]
            sub = sub_panel[sub_panel["pair_id"].isin(ids)]

            # Definition B: at least k pre and k post weeks INSIDE [-k, +k].
            win_all = sub_panel[sub_panel["relative_week"].between(-k, k)]
            wg = win_all.assign(
                pre_w=(win_all["relative_week"] < 0).astype("int64"),
                post_w=(win_all["relative_week"] > 0).astype("int64"),
            ).groupby("pair_id")[["pre_w", "post_w"]].sum()
            strict_ids = wg[(wg["pre_w"] >= k) & (wg["post_w"] >= k)].index
            win = win_all[win_all["pair_id"].isin(strict_ids)]

            rows.append(
                {
                    "sample": sample,
                    "k": k,
                    "n_reviews_ge_k_pre": int(ge_pre.sum()),
                    "n_reviews_ge_k_post": int(ge_post.sum()),
                    "n_reviews_both_ge_k": int(both.sum()),
                    "n_reviews_both_eq_k": int((balanced == k).sum()),
                    "n_reviews_balanced_window_k": int(len(strict_ids)),
                    "n_rows_all_for_both": len(sub),
                    "n_rows_in_window": len(win),
                }
            )

    return pd.DataFrame(rows)


def summary_table(profile: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []

    for sample in ["all_rows", "units_rows"]:
        if sample == "all_rows":
            pre, post = profile["n_pre"], profile["n_post"]
            balanced = profile["balanced_weeks"]
            avail = profile["availability"]
        else:
            pre, post = profile["n_pre_units"], profile["n_post_units"]
            balanced = profile["balanced_weeks_units"]
            avail = profile["availability_units"]

        def add(metric: str, value) -> None:
            rows.append({"sample": sample, "metric": metric, "value": value})

        add("n_reviews", len(profile))
        add("n_reviews_with_units_rows", int((profile["n_units_weeks"] > 0).sum()))
        add("n_reviews_no_units_rows", int((profile["n_units_weeks"] == 0).sum()))
        add("n_both", int((avail == "both").sum()))
        add("n_pre_only", int((avail == "pre_only").sum()))
        add("n_post_only", int((avail == "post_only").sum()))
        add("n_at_only", int((avail == "at_only").sum()))
        add("n_no_units_rows_category", int((avail == "no_units_rows").sum()))
        add("n_any_pre", int((pre > 0).sum()))
        add("n_any_post", int((post > 0).sum()))
        add("median_n_pre", float(pre.median()))
        add("median_n_post", float(post.median()))
        add("p90_n_pre", float(pre.quantile(0.90)))
        add("p90_n_post", float(post.quantile(0.90)))
        add("median_balanced_weeks", float(balanced.median()))
        add("n_balanced_ge_1", int((balanced >= 1).sum()))
        add("n_balanced_ge_2", int((balanced >= 2).sum()))
        add("n_balanced_ge_4", int((balanced >= 4).sum()))
        add("median_min_relative_week", float(profile["min_relative_week"].median()))
        add("median_max_relative_week", float(profile["max_relative_week"].median()))
        add("n_week0_nearest", int((profile["week0_rule"] == "nearest").sum()))

    return pd.DataFrame(rows)


def by_score_table(profile: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []

    for sample in ["all_rows", "units_rows"]:
        for cat in ["all", "low", "medium", "high"]:
            sub = profile if cat == "all" else profile[profile["score_category"] == cat]

            if sample == "all_rows":
                pre, post = sub["n_pre"], sub["n_post"]
                balanced = sub["balanced_weeks"]
                avail = sub["availability"]
            else:
                pre, post = sub["n_pre_units"], sub["n_post_units"]
                balanced = sub["balanced_weeks_units"]
                avail = sub["availability_units"]

            n = len(sub)
            n_units_rows = int((sub["n_units_weeks"] > 0).sum())
            n_both = int((avail == "both").sum())

            rows.append(
                {
                    "sample": sample,
                    "score_category": cat,
                    "n_reviews": n,
                    "n_with_units_rows": n_units_rows,
                    "n_both": n_both,
                    "share_both_all": round(n_both / n, 4) if n else np.nan,
                    "share_both_with_units": (
                        round(n_both / n_units_rows, 4) if n_units_rows else np.nan
                    ),
                    "n_any_pre": int((pre > 0).sum()),
                    "n_any_post": int((post > 0).sum()),
                    "median_n_pre": float(pre.median()),
                    "median_n_post": float(post.median()),
                    "median_balanced_weeks": float(balanced.median()),
                }
            )

    return pd.DataFrame(rows)


def position_table(profile: pd.DataFrame) -> pd.DataFrame:
    """Reviews by where the review falls relative to the album's chart run."""
    return (
        profile.groupby(["review_position", "score_category", "availability"])
        .size()
        .reset_index(name="n_reviews")
    )


def window_by_score(panel: pd.DataFrame, profile: pd.DataFrame) -> pd.DataFrame:
    """Strict balanced-window composition by score category, k = 1..6."""
    rows: list[dict] = []

    for sample in ["all_rows", "units_rows"]:
        sub_panel = panel if sample == "all_rows" else panel[panel["weekly_units"].notna()]

        for k in range(1, 7):
            win_all = sub_panel[sub_panel["relative_week"].between(-k, k)]
            wg = win_all.assign(
                pre_w=(win_all["relative_week"] < 0).astype("int64"),
                post_w=(win_all["relative_week"] > 0).astype("int64"),
            ).groupby("pair_id")[["pre_w", "post_w"]].sum()
            strict_ids = set(wg[(wg["pre_w"] >= k) & (wg["post_w"] >= k)].index)

            for cat in ["low", "medium", "high"]:
                ids = set(profile.loc[profile["score_category"] == cat, "pair_id"]) & strict_ids
                rows.append(
                    {
                        "sample": sample,
                        "k": k,
                        "score_category": cat,
                        "n_reviews": len(ids),
                        "n_rows": int(win_all["pair_id"].isin(ids).sum()),
                    }
                )

    return pd.DataFrame(rows)


def main() -> None:
    panel = pd.read_csv(
        PANEL,
        parse_dates=["chart_date", "chart_date_true", "reviewed"],
        low_memory=False,
    )
    print(f"Panel rows loaded: {len(panel)}")
    print(f"Matched reviews: {panel[['rv_artist', 'rv_album']].drop_duplicates().shape[0]}")

    panel["pair_id"] = (
        panel["rv_artist"].astype(str) + " || " + panel["rv_album"].astype(str)
    )
    profile = build_profile(panel)

    # Add first/last chart dates (reconstructed true dates) for the week-0 audit.
    first_last = panel.groupby(
        panel["rv_artist"].astype(str) + " || " + panel["rv_album"].astype(str)
    )["chart_date_true"].agg(first_chart_date="min", last_chart_date="max")
    first_last.index.name = "pair_id"
    profile = profile.merge(first_last, on="pair_id", how="left")

    profile["review_position"] = np.where(
        profile["reviewed"] < profile["first_chart_date"],
        "before_chart_run",
        np.where(
            profile["reviewed"] > profile["last_chart_date"],
            "after_chart_run",
            "within_chart_run",
        ),
    )

    window = window_table(panel, profile)
    summary = summary_table(profile)
    by_score = by_score_table(profile)
    window_score = window_by_score(panel, profile)
    position = position_table(profile)

    week0 = profile[profile["week0_rule"] == "nearest"][
        [
            "rv_artist", "rv_album", "reviewed", "review_week_date",
            "first_chart_date", "last_chart_date", "n_chart_weeks",
            "min_relative_week", "max_relative_week",
        ]
    ].sort_values("reviewed")

    # ------------------------------------------------------------------ save
    profile.to_csv(OUT_PROFILE, index=False)
    window.to_csv(OUT_WINDOW, index=False)
    summary.to_csv(OUT_SUMMARY, index=False)
    by_score.to_csv(OUT_SCORE, index=False)
    window_score.to_csv(OUT_WINDOW_SCORE, index=False)
    position.to_csv(OUT_POSITION, index=False)
    week0.to_csv(OUT_WEEK0, index=False)

    # --------------------------------------------------------------- print
    print("\nAvailability (all chart rows):")
    s = summary[summary["sample"] == "all_rows"].set_index("metric")["value"]
    print(f"  both={s['n_both']} | pre_only={s['n_pre_only']} | "
          f"post_only={s['n_post_only']} | at_only={s['n_at_only']}")
    print(f"  any_pre={s['n_any_pre']} | any_post={s['n_any_post']} | "
          f"median pre/post={s['median_n_pre']:.0f}/{s['median_n_post']:.0f} | "
          f"median balanced={s['median_balanced_weeks']:.0f}")

    print("\nAvailability (rows with unit figures only):")
    s = summary[summary["sample"] == "units_rows"].set_index("metric")["value"]
    print(f"  both={s['n_both']} | pre_only={s['n_pre_only']} | "
          f"post_only={s['n_post_only']} | at_only={s['n_at_only']} | "
          f"no_units_rows={s['n_no_units_rows_category']}")
    print(f"  any_pre={s['n_any_pre']} | any_post={s['n_any_post']} | "
          f"median pre/post={s['median_n_pre']:.0f}/{s['median_n_post']:.0f} | "
          f"median balanced={s['median_balanced_weeks']:.0f}")

    print("\nBalanced-window tradeoff (k weeks before and after):")
    print("  both_ge_k = >=k pre and >=k post ANYWHERE; "
          "balanced_window_k = >=k pre and >=k post INSIDE [-k,+k]")
    print("  all chart rows:")
    print(window[window["sample"] == "all_rows"][
        ["k", "n_reviews_both_ge_k", "n_reviews_balanced_window_k",
         "n_rows_in_window", "n_rows_all_for_both"]
    ].to_string(index=False))
    print("  unit rows only:")
    print(window[window["sample"] == "units_rows"][
        ["k", "n_reviews_both_ge_k", "n_reviews_balanced_window_k",
         "n_rows_in_window", "n_rows_all_for_both"]
    ].to_string(index=False))

    print("\nBy score category (all chart rows):")
    print(by_score[(by_score["sample"] == "all_rows")][
        ["score_category", "n_reviews", "n_both", "share_both_all",
         "median_n_pre", "median_n_post", "median_balanced_weeks"]
    ].to_string(index=False))

    print("\nStrict balanced-window composition by score (all chart rows, k=1..3):")
    print(window_score[
        (window_score["sample"] == "all_rows") & (window_score["k"] <= 3)
    ].pivot(index="k", columns="score_category", values="n_reviews").to_string())

    print("\nWhere the review falls relative to the album's chart run:")
    print(pd.crosstab(
        profile["review_position"], profile["availability"], margins=True
    ).to_string())

    print(f"\nReviews using nearest-week week 0: {len(week0)}")
    print(week0.to_string(index=False))

    print("\nSaved:")
    for path in [
        OUT_PROFILE, OUT_WINDOW, OUT_SUMMARY, OUT_SCORE, OUT_WINDOW_SCORE,
        OUT_POSITION, OUT_WEEK0
    ]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
