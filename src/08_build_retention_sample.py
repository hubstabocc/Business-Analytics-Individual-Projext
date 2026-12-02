# 08_build_retention_sample.py
#
# Reads:  data/derived/analysis_panel.csv
# Writes: data/derived/retention_sample_week.csv
#         data/derived/retention_album_summary.csv
#         results/retention_sample_construction.csv
#         results/retention_attrition_by_group.csv
#         results/retention_sample_composition.csv
#         results/retention_selection_comparison.csv
#         results/retention_data_quality_flags.csv
#
# Builds the approved primary four-week sample:
#   - one row per matched MediaTraffic album entity (artist + album);
#   - chart order is the (year, week) page sequence (page_seq), not chart_date;
#   - first chart appearance = earliest page_seq observed for that entity;
#   - the first four chart appearances must be four consecutive chart pages
#     (page_seq differs by exactly 1);
#   - consumption (weekly_units) must be present and positive in all four weeks;
#   - the matched review must be published strictly before the reconstructed
#     true date of the entry page (the pre-entry cohort in plan.md section 3).
#
# The seven misdated year-end pages are corrected in analysis_panel.csv by
# script 06; chart_date_true is used for every review-versus-entry comparison.
#
# Score categories are taken from analysis_panel.csv and use the fixed
# matched-review cutoffs (q25 = 5.7, q75 = 7.7); they are NOT recomputed here.
#
# Era is the descriptive grouping used throughout the retention work, defined
# by the recorded entry date: top40 on or before 2016-06-18, top10 after. This
# deliberately keeps the study's original era definition: changing it to observed
# page depth would be a separate methodological change. entry_chart_depth (the
# maximum rank printed on the entry page) is carried for verification; it agrees
# with era except for the single top20 entry in the two-week sample.
#
# No statistical model, no hypothesis test, no regression. No raw data edited.

import numpy as np
import pandas as pd

PANEL = "data/derived/analysis_panel.csv"

OUT_WEEK = "data/derived/retention_sample_week.csv"
OUT_ALBUM = "data/derived/retention_album_summary.csv"

OUT_CONSTRUCTION = "results/retention_sample_construction.csv"
OUT_ATTRITION = "results/retention_attrition_by_group.csv"
OUT_COMPOSITION = "results/retention_sample_composition.csv"
OUT_SELECTION = "results/retention_selection_comparison.csv"
OUT_FLAGS = "results/retention_data_quality_flags.csv"

KEYS = ["mt_artist", "mt_album"]
LAST_TOP40_DATE = pd.Timestamp("2016-06-18")


def first_k_consecutive(panel: pd.DataFrame, k: int) -> pd.Series:
    """True when the first k appearances are k consecutive chart pages."""
    sub = panel[panel["appearance"] <= k]
    return sub.groupby(KEYS)["page_seq"].agg(
        lambda s: len(s) == k and bool(np.all(np.diff(np.sort(s.to_numpy())) == 1))
    )


def first_k_units(panel: pd.DataFrame, k: int) -> pd.DataFrame:
    """Count/min of weekly_units over the first k appearances."""
    sub = panel[panel["appearance"] <= k]
    return sub.groupby(KEYS)["weekly_units"].agg(["count", "min"])


def prefix_sample_ids(panel: pd.DataFrame, first: pd.DataFrame, k: int) -> pd.Index:
    """Album ids with k consecutive weeks of positive units from first entry."""
    ids = first.index[first["entry_units"].notna()]
    ids = ids[first.loc[ids, "n_chart_rows"] >= k]
    cons = first_k_consecutive(panel, k).reindex(ids).fillna(False).astype(bool)
    ids = ids[cons.to_numpy()]
    units = first_k_units(panel, k).reindex(ids)
    ok = (units["count"] == k) & (units["min"] > 0)
    return ids[ok.to_numpy()]


def main() -> None:
    panel = pd.read_csv(
        PANEL, parse_dates=["chart_date", "chart_date_true", "reviewed"],
        low_memory=False,
    )
    panel = panel.sort_values(KEYS + ["page_seq"]).reset_index(drop=True)
    panel["appearance"] = panel.groupby(KEYS, sort=False).cumcount() + 1

    print(f"Panel rows loaded: {len(panel)}")
    print(f"Matched album entities: {panel.groupby(KEYS).ngroups}")

    # ---------------------------------------------------------- entity frame
    first = panel[panel["appearance"] == 1].copy()
    first = first.rename(
        columns={
            "chart_date": "entry_chart_date",
            "chart_date_true": "entry_chart_date_true",
            "page_seq": "entry_page_seq",
            "chart_week_index": "entry_chart_week_index",
            "chart_depth": "entry_chart_depth",
            "rank": "entry_rank",
            "weeks_on_chart": "entry_weeks_on_chart",
            "is_new": "entry_is_new",
            "weekly_units": "entry_units",
        }
    )
    first["entry_year"] = first["year"].astype(int)
    first["era"] = np.where(
        first["entry_chart_date"] <= LAST_TOP40_DATE, "top40", "top10"
    )
    first["days_before_entry"] = (
        first["entry_chart_date_true"] - first["reviewed"]
    ).dt.days
    n_chart_rows = panel.groupby(KEYS).size().rename("n_chart_rows").reset_index()
    first = first.merge(n_chart_rows, on=KEYS, how="left")

    assert len(first) == 1293
    assert first["n_chart_rows"].ge(1).all()
    assert first["entry_chart_depth"].notna().all()

    first = first.set_index(KEYS)

    # ------------------------------------------------------------- funnel
    construction: list[dict] = []
    attrition: list[dict] = []
    stage_records: list[tuple[str, pd.Index, pd.Index]] = []

    remaining = first.index.copy()
    construction.append(
        {
            "step": 0,
            "stage": "matched_entities",
            "n_at_risk": len(remaining),
            "n_excluded": 0,
            "n_remaining": len(remaining),
            "reason": "matched review-album entities in analysis_panel.csv",
        }
    )

    # 1. first observed chart week must have a unit figure
    mask = first.loc[remaining, "entry_units"].notna()
    excluded = remaining[~mask.to_numpy()]
    stage_records.append(("first_week_units", remaining, excluded))
    construction.append(
        {
            "step": 1,
            "stage": "first_week_units",
            "n_at_risk": len(remaining),
            "n_excluded": len(excluded),
            "n_remaining": int(mask.sum()),
            "reason": (
                "first observed chart week has no weekly_units value. "
                f"All {len(excluded)} are "
                f"{int(first.loc[excluded, 'entry_year'].min())}-"
                f"{int(first.loc[excluded, 'entry_year'].max())} entries, where the "
                "source pages contain no unit figures"
            ),
        }
    )
    remaining = remaining[mask.to_numpy()]

    # 2. at least four chart appearances
    mask = first.loc[remaining, "n_chart_rows"] >= 4
    excluded = remaining[~mask.to_numpy()]
    stage_records.append(("at_least_four_rows", remaining, excluded))
    construction.append(
        {
            "step": 2,
            "stage": "at_least_four_rows",
            "n_at_risk": len(remaining),
            "n_excluded": len(excluded),
            "n_remaining": int(mask.sum()),
            "reason": (
                "entity has fewer than four chart appearances in total; the album "
                "left the chart before a fourth week (or the entity covers a "
                "shorter run)"
            ),
        }
    )
    remaining = remaining[mask.to_numpy()]

    # 3. first four appearances must be consecutive chart pages
    cons = first_k_consecutive(panel, 4).reindex(remaining).fillna(False).astype(bool)
    excluded = remaining[~cons.to_numpy()]
    stage_records.append(("consecutive_first_four", remaining, excluded))
    construction.append(
        {
            "step": 3,
            "stage": "consecutive_first_four",
            "n_at_risk": len(remaining),
            "n_excluded": len(excluded),
            "n_remaining": int(cons.sum()),
            "reason": (
                "the first four chart appearances include a page-sequence gap "
                "(chart exit and re-entry), so they are not four consecutive weeks"
            ),
        }
    )
    remaining = remaining[cons.to_numpy()]

    # 4. unit figures must be positive in all four weeks
    units = first_k_units(panel, 4).reindex(remaining)
    ok = (units["count"] == 4) & (units["min"] > 0)
    excluded = remaining[~ok.to_numpy()]
    stage_records.append(("positive_units_first_four", remaining, excluded))
    construction.append(
        {
            "step": 4,
            "stage": "positive_units_first_four",
            "n_at_risk": len(remaining),
            "n_excluded": len(excluded),
            "n_remaining": int(ok.sum()),
            "reason": (
                "weekly_units missing or non-positive in one of the first four "
                "weeks (expected to be zero after the entry-units filter)"
            ),
        }
    )
    remaining = remaining[ok.to_numpy()]

    # 5. review strictly before the true date of the entry page
    mask = (
        first.loc[remaining, "reviewed"]
        < first.loc[remaining, "entry_chart_date_true"]
    )
    excluded = remaining[~mask.to_numpy()]
    stage_records.append(("review_before_entry", remaining, excluded))
    construction.append(
        {
            "step": 5,
            "stage": "review_before_entry",
            "n_at_risk": len(remaining),
            "n_excluded": len(excluded),
            "n_remaining": int(mask.sum()),
            "reason": (
                "review published on or after the true entry-page date; not a "
                "pre-entry review"
            ),
        }
    )
    remaining = remaining[mask.to_numpy()]

    sample_ids = remaining
    construction.append(
        {
            "step": 6,
            "stage": "primary_four_week_sample",
            "n_at_risk": len(sample_ids),
            "n_excluded": 0,
            "n_remaining": len(sample_ids),
            "reason": "approved primary sample: 4 consecutive weeks of consumption",
        }
    )

    assert len(sample_ids) == 338, f"expected 338 albums, got {len(sample_ids)}"

    # Print every filter with row counts and reason (standing rule 2).
    print("\nSample construction:")
    for row in construction:
        print(
            f"  step {row['step']} {row['stage']:25s} "
            f"at risk={row['n_at_risk']:5d} excluded={row['n_excluded']:4d} "
            f"remaining={row['n_remaining']:5d} | {row['reason']}"
        )

    # ------------------------------------------------- attrition by group
    for stage, at_risk, excluded in stage_records:
        for group_type, groups, col in [
            ("score_category", ["low", "medium", "high"], "score_category"),
            ("era", ["top40", "top10"], "era"),
        ]:
            for g in groups:
                n_at = int((first.loc[at_risk, col] == g).sum())
                n_ex = int((first.loc[excluded, col] == g).sum())
                attrition.append(
                    {
                        "stage": stage,
                        "group_type": group_type,
                        "group": g,
                        "n_at_risk": n_at,
                        "n_excluded": n_ex,
                        "pct_excluded": round(n_ex / n_at, 4) if n_at else np.nan,
                        "n_remaining": n_at - n_ex,
                    }
                )

    pd.DataFrame(attrition).to_csv(OUT_ATTRITION, index=False)

    # --------------------------------------------------------- week table
    keys_df = pd.DataFrame(list(sample_ids), columns=KEYS)
    wk = panel.merge(keys_df, on=KEYS, how="inner")
    wk = wk[wk["appearance"] <= 4].copy()
    wk = wk.sort_values(KEYS + ["appearance"]).reset_index(drop=True)

    wk["initial_units"] = wk.groupby(KEYS)["weekly_units"].transform("first")
    wk["retention_index"] = 100.0 * wk["weekly_units"] / wk["initial_units"]
    wk["log_relative_units"] = np.log(wk["weekly_units"] / wk["initial_units"])
    wk["week"] = wk["appearance"].astype(int)

    # ------------------------------------------------------ album summary
    cut = wk[wk["week"] == 1].set_index(KEYS)
    album = first.loc[sample_ids].copy()
    album["album_id"] = [
        f"A{i:03d}"
        for i in range(1, len(sample_ids) + 1)
    ]
    # Order ids by entry date, then artist/album, so ids are stable across runs.
    order = album.sort_values(["entry_chart_date", "mt_artist", "mt_album"]).index
    album = album.loc[order]
    album["album_id"] = [f"A{i:03d}" for i in range(1, len(album) + 1)]

    ret = wk.pivot(index=KEYS, columns="week", values="retention_index")
    ret.columns = [f"retention_w{c}" for c in ret.columns]
    units = wk.pivot(index=KEYS, columns="week", values="weekly_units")
    units.columns = [f"units_w{c}" for c in units.columns]
    ranks = wk.pivot(index=KEYS, columns="week", values="rank")
    ranks.columns = [f"rank_w{c}" for c in ranks.columns]

    album = album.join(ret).join(units).join(ranks)
    album["initial_units"] = album["entry_units"]
    album["delta_w2"] = album["retention_w2"] - album["retention_w1"]
    album["delta_w3"] = album["retention_w3"] - album["retention_w2"]
    album["delta_w4"] = album["retention_w4"] - album["retention_w3"]
    album["max_week_increase"] = album[
        ["delta_w2", "delta_w3", "delta_w4"]
    ].max(axis=1)
    album["n_week_increases"] = (
        album[["delta_w2", "delta_w3", "delta_w4"]] > 0
    ).sum(axis=1)
    album["any_increase"] = album["n_week_increases"] > 0
    album["strict_decline"] = (
        album[["delta_w2", "delta_w3", "delta_w4"]] < 0
    ).all(axis=1)
    album["log_retention_w4"] = np.log(album["retention_w4"] / 100.0)
    album["week2_jump_ge2x"] = album["retention_w2"] >= 2.0 * album["retention_w1"]
    album["partial_baseline"] = album["entry_weeks_on_chart"] > 1
    album["rebound_gt50"] = album["max_week_increase"] > 50.0
    album["flag_any"] = (
        album["partial_baseline"]
        | album["week2_jump_ge2x"]
        | album["rebound_gt50"]
    )

    # Broadcast album-level descriptors and flags to the week table.
    meta_cols = [
        "mt_artist", "mt_album", "album_id", "entry_year", "era",
        "entry_chart_date", "entry_chart_date_true", "entry_page_seq",
        "entry_chart_depth", "entry_rank",
        "entry_weeks_on_chart", "days_before_entry",
    ]
    wk = wk.merge(
        album.reset_index()[meta_cols], on=KEYS, how="left"
    )
    wk = wk.merge(
        album[["week2_jump_ge2x", "partial_baseline"]].reset_index(),
        on=KEYS,
        how="left",
    )

    # ---------------------------------------------------------- validation
    assert len(wk) == 1352, f"expected 1,352 album-weeks, got {len(wk)}"
    assert wk.groupby(KEYS).size().eq(4).all()
    assert not wk.duplicated(KEYS + ["week"]).any()
    assert wk["weekly_units"].gt(0).all()
    assert wk["initial_units"].gt(0).all()
    assert (wk.loc[wk["week"] == 1, "retention_index"] == 100).all()
    assert wk.groupby(KEYS)["page_seq"].agg(
        lambda s: bool(np.all(np.diff(np.sort(s.to_numpy())) == 1))
    ).all()
    assert (wk["reviewed"] < wk["entry_chart_date_true"]).all()
    assert album["score_category"].value_counts().to_dict() == {
        "medium": 169,
        "low": 82,
        "high": 87,
    }
    assert album["era"].value_counts().to_dict() == {"top40": 253, "top10": 85}
    assert (
        album["entry_chart_depth"]
        == album["era"].map({"top40": 40, "top10": 10})
    ).all()
    assert album["reviewed"].lt(album["entry_chart_date_true"]).all()

    # ------------------------------------------------------------- outputs
    week_cols = [
        "album_id", "mt_artist", "mt_album", "rating", "score_category",
        "reviewed", "year_released", "genre", "label", "match_rule",
        "entry_year", "era", "entry_chart_date", "entry_chart_date_true",
        "entry_page_seq", "entry_chart_depth",
        "entry_rank", "entry_weeks_on_chart", "days_before_entry",
        "week", "chart_date", "chart_date_true", "page_seq",
        "chart_week_index", "rank", "weeks_on_chart",
        "weekly_units", "initial_units", "retention_index",
        "log_relative_units", "week2_jump_ge2x", "partial_baseline",
    ]
    wk = wk.sort_values(["album_id", "week"]).reset_index(drop=True)
    wk[week_cols].to_csv(OUT_WEEK, index=False)

    album_cols = [
        "album_id", "mt_artist", "mt_album", "rating", "score_category",
        "reviewed", "year_released", "genre", "label", "match_rule",
        "entry_year", "era", "entry_chart_date", "entry_chart_date_true",
        "entry_page_seq", "entry_chart_depth",
        "entry_rank", "entry_weeks_on_chart", "days_before_entry",
        "initial_units", "units_w2", "units_w3", "units_w4",
        "rank_w2", "rank_w3", "rank_w4",
        "retention_w2", "retention_w3", "retention_w4",
        "delta_w2", "delta_w3", "delta_w4", "max_week_increase",
        "n_week_increases", "any_increase", "strict_decline",
        "log_retention_w4", "week2_jump_ge2x", "partial_baseline",
        "rebound_gt50", "flag_any",
    ]
    album_out = album.reset_index()[album_cols].sort_values("album_id")
    album_out.to_csv(OUT_ALBUM, index=False)

    pd.DataFrame(construction).to_csv(OUT_CONSTRUCTION, index=False)

    # ------------------------------------------------------ composition
    comp_rows: list[dict] = []

    def add_comp(group_type: str, group: str, sub: pd.DataFrame) -> None:
        n = len(sub)
        comp_rows.append(
            {
                "group_type": group_type,
                "group": group,
                "n": n,
                "share_of_sample": round(n / len(album), 4),
                "rating_mean": round(sub["rating"].mean(), 3),
                "rating_median": round(sub["rating"].median(), 3),
                "rating_min": round(sub["rating"].min(), 3),
                "rating_max": round(sub["rating"].max(), 3),
                "entry_rank_median": float(sub["entry_rank"].median()),
                "entry_rank_q25": float(sub["entry_rank"].quantile(0.25)),
                "entry_rank_q75": float(sub["entry_rank"].quantile(0.75)),
                "initial_units_median": float(sub["entry_units"].median()),
                "initial_units_q25": float(sub["entry_units"].quantile(0.25)),
                "initial_units_q75": float(sub["entry_units"].quantile(0.75)),
                "entry_year_min": int(sub["entry_year"].min()),
                "entry_year_max": int(sub["entry_year"].max()),
                "days_before_entry_median": float(sub["days_before_entry"].median()),
            }
        )

    add_comp("overall", "all", album)
    for g in ["low", "medium", "high"]:
        add_comp("score_category", g, album[album["score_category"] == g])
    for g in ["top40", "top10"]:
        add_comp("era", g, album[album["era"] == g])
    for era in ["top40", "top10"]:
        for cat in ["low", "medium", "high"]:
            add_comp(
                "era_category",
                f"{era} | {cat}",
                album[(album["era"] == era) & (album["score_category"] == cat)],
            )

    pd.DataFrame(comp_rows).to_csv(OUT_COMPOSITION, index=False)

    # -------------------------------------------------- selection comparison
    two_week_ids = prefix_sample_ids(panel, first, 2)
    two_week_ids = two_week_ids[
        (
            first.loc[two_week_ids, "reviewed"]
            < first.loc[two_week_ids, "entry_chart_date_true"]
        ).to_numpy()
    ]
    assert len(two_week_ids) == 601, f"expected 601 two-week albums, got {len(two_week_ids)}"

    pre_entry_ids = first.index[
        (first["reviewed"] < first["entry_chart_date_true"]).to_numpy()
    ]
    pre_entry_units_ids = pre_entry_ids[
        first.loc[pre_entry_ids, "entry_units"].notna().to_numpy()
    ]
    assert len(pre_entry_ids) == 1166, f"expected 1,166 pre-entry albums, got {len(pre_entry_ids)}"
    assert len(pre_entry_units_ids) == 1076, (
        f"expected 1,076 pre-entry albums with entry units, got {len(pre_entry_units_ids)}"
    )

    cohorts = [
        (
            "all_matched_entities",
            first.index,
            "all matched review-album entities, before data filters",
        ),
        (
            "pre_entry_reviews",
            pre_entry_ids,
            "reviews published strictly before the first chart date",
        ),
        (
            "pre_entry_with_entry_units",
            pre_entry_units_ids,
            "pre-entry reviews whose first chart week has a unit figure",
        ),
        (
            "two_week_sample",
            two_week_ids,
            "pre-entry albums with two consecutive weeks of positive units",
        ),
        (
            "four_week_sample",
            sample_ids,
            "approved primary sample: four consecutive weeks of positive units",
        ),
    ]

    sel_rows: list[dict] = []
    for label, ids, note in cohorts:
        sub = first.loc[ids]
        n = len(sub)
        sel_rows.append(
            {
                "cohort": label,
                "n": n,
                "n_with_entry_units": int(sub["entry_units"].notna().sum()),
                "share_low": round((sub["score_category"] == "low").mean(), 4),
                "share_medium": round((sub["score_category"] == "medium").mean(), 4),
                "share_high": round((sub["score_category"] == "high").mean(), 4),
                "rating_median": round(sub["rating"].median(), 3),
                "share_top40": round((sub["era"] == "top40").mean(), 4),
                "share_top10": round((sub["era"] == "top10").mean(), 4),
                "initial_units_median": float(sub["entry_units"].median()),
                "note": note,
            }
        )
    pd.DataFrame(sel_rows).to_csv(OUT_SELECTION, index=False)

    # ------------------------------------------------- data-quality flags
    flag_rows: list[dict] = []
    for keys, r in album[album["flag_any"]].sort_values(
        ["week2_jump_ge2x", "max_week_increase"], ascending=[False, False]
    ).iterrows():
        artist, album_name = keys
        notes = []
        if r["partial_baseline"]:
            notes.append(
                "Baseline is not the true first chart week: the source lists an "
                "earlier week under a different entity string (2006-05-20, "
                "'10,000 Days', 756,000 units); this entity starts at chart week 2."
            )
        if r["week2_jump_ge2x"]:
            notes.append(
                "Week-2 consumption is at least twice week 1; consistent with a "
                "partial or preliminary first-week figure in the source."
            )
        if r["rebound_gt50"]:
            notes.append(
                "At least one week-on-week increase exceeds 50 index points."
            )
        flag_rows.append(
            {
                "mt_artist": artist,
                "mt_album": album_name,
                "rating": r["rating"],
                "score_category": r["score_category"],
                "era": r["era"],
                "entry_chart_date": r["entry_chart_date"],
                "entry_weeks_on_chart": r["entry_weeks_on_chart"],
                "entry_rank": r["entry_rank"],
                "initial_units": r["initial_units"],
                "retention_w2": round(r["retention_w2"], 2),
                "retention_w3": round(r["retention_w3"], 2),
                "retention_w4": round(r["retention_w4"], 2),
                "max_week_increase": round(r["max_week_increase"], 2),
                "partial_baseline": bool(r["partial_baseline"]),
                "week2_jump_ge2x": bool(r["week2_jump_ge2x"]),
                "rebound_gt50": bool(r["rebound_gt50"]),
                "note": " ".join(notes),
            }
        )
    pd.DataFrame(flag_rows).to_csv(OUT_FLAGS, index=False)

    # -------------------------------------------------------------- print
    print("\nSample composition:")
    for row in comp_rows:
        print(
            f"  {row['group_type']:13s} {row['group']:15s} n={row['n']:3d} "
            f"rating_med={row['rating_median']:.1f} "
            f"initial_units_med={row['initial_units_median']:,.0f}"
        )

    print("\nSelection comparison:")
    print(
        pd.DataFrame(sel_rows)[
            ["cohort", "n", "share_low", "share_medium", "share_high", "share_top40"]
        ].to_string(index=False)
    )

    print(f"\nData-quality flagged albums: {len(flag_rows)}")
    print(f"  week-2 jump >= 2x: {int(album['week2_jump_ge2x'].sum())}")
    print(f"  partial baseline:  {int(album['partial_baseline'].sum())}")
    print(f"  rebound > 50 pts:  {int(album['rebound_gt50'].sum())}")
    print(f"  any flag:          {int(album['flag_any'].sum())}")

    print("\nSaved:")
    for path in [
        OUT_WEEK, OUT_ALBUM, OUT_CONSTRUCTION, OUT_ATTRITION,
        OUT_COMPOSITION, OUT_SELECTION, OUT_FLAGS,
    ]:
        print(f"  {path}")


if __name__ == "__main__":
    main()
