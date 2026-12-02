"""Shared helpers for the Stage 3 robustness scripts (12-16).

The panel estimator here is the Stage 1 specification
(src/10_baseline_retention_regression.py):

    ln(S_it) = alpha_i + sum_k d_k 1[week=k]
             + sum_k b_k (Score_i x 1[week=k])
             + sum_k g_k (Era_i   x 1[week=k])
             + sum_k h_k (ln S_i1 x 1[week=k]) + e_it

with album fixed effects, week 1 as the time reference, album-clustered CR1
standard errors and t(G-1) inference.  The number of weeks and whether the
era block is included are arguments, so the same code produces the two-week
and top-40 robustness models.

Reusing this code is what keeps the controls identical across specifications.
Score and ln(S_i1) are centred at the mean of whichever sample is being
estimated; centring changes only the week main effects (nuisance terms), not
the score, era or ln(S_i1) slopes.

The two-week sample builder re-applies the approved filters from script 08
with k = 2 (two consecutive weeks of positive units starting at first chart
appearance, review strictly before entry).  It does not alter the approved
four-week sample.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

KEYS = ["mt_artist", "mt_album"]
LAST_TOP40_DATE = pd.Timestamp("2016-06-18")

WEEK_FILE = "data/derived/retention_sample_week.csv"
ALBUM_FILE = "data/derived/retention_album_summary.csv"
PANEL_FILE = "data/derived/analysis_panel.csv"


def fmt_p(p: float) -> float:
    """Keep small p-values readable instead of rounding them to 0.0."""
    return float(f"{p:.3g}") if p < 1e-6 else round(p, 6)


def pct(x: float) -> float:
    """Proportional change implied by a log-point difference."""
    return 100.0 * (np.exp(x) - 1.0)


# --------------------------------------------------------------------------
# primary four-week data
# --------------------------------------------------------------------------
def load_primary() -> tuple[pd.DataFrame, pd.DataFrame]:
    week = pd.read_csv(
        WEEK_FILE,
        parse_dates=["chart_date", "reviewed", "entry_chart_date"],
    )
    album = pd.read_csv(
        ALBUM_FILE, parse_dates=["reviewed", "entry_chart_date"]
    )
    assert len(week) == 1352, f"expected 1,352 album-weeks, got {len(week)}"
    assert len(album) == 338, f"expected 338 albums, got {len(album)}"
    return week, album


# --------------------------------------------------------------------------
# two-week sample (same approved filters, k = 2)
# --------------------------------------------------------------------------
def build_two_week_sample() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    panel = pd.read_csv(
        PANEL_FILE,
        parse_dates=["chart_date", "chart_date_true", "reviewed"],
        low_memory=False,
    )
    panel = panel.sort_values(KEYS + ["page_seq"]).reset_index(drop=True)
    panel["appearance"] = panel.groupby(KEYS, sort=False).cumcount() + 1

    first = panel[panel["appearance"] == 1].copy()
    first = first.rename(
        columns={
            "chart_date": "entry_chart_date",
            "chart_date_true": "entry_chart_date_true",
            "page_seq": "entry_page_seq",
            "weekly_units": "entry_units",
            "rank": "entry_rank",
        }
    )
    first["entry_year"] = first["year"].astype(int)
    first["era"] = np.where(
        first["entry_chart_date"] <= LAST_TOP40_DATE, "top40", "top10"
    )
    first["days_before_entry"] = (
        first["entry_chart_date_true"] - first["reviewed"]
    ).dt.days
    n_rows = panel.groupby(KEYS).size().rename("n_chart_rows").reset_index()
    first = first.merge(n_rows, on=KEYS, how="left").set_index(KEYS)

    construction: list[dict] = []

    def add(step: int, stage: str, at_risk: int, excluded: int, reason: str) -> None:
        construction.append(
            {
                "step": step,
                "stage": stage,
                "n_at_risk": at_risk,
                "n_excluded": excluded,
                "n_remaining": at_risk - excluded,
                "reason": reason,
            }
        )

    remaining = first.index
    add(
        0,
        "matched_entities",
        len(remaining),
        0,
        "matched review-album entities in analysis_panel.csv",
    )

    mask = first.loc[remaining, "entry_units"].notna().to_numpy()
    add(
        1,
        "first_week_units",
        len(remaining),
        int((~mask).sum()),
        "first observed chart week has no weekly_units value (all 2004-2005 "
        "entries, where the source pages contain no unit figures)",
    )
    remaining = remaining[mask]

    mask = (first.loc[remaining, "n_chart_rows"] >= 2).to_numpy()
    add(
        2,
        "at_least_two_rows",
        len(remaining),
        int((~mask).sum()),
        "entity has fewer than two chart appearances in total",
    )
    remaining = remaining[mask]

    sub = panel[panel["appearance"] <= 2]
    cons = sub.groupby(KEYS)["page_seq"].agg(
        lambda s: len(s) == 2
        and bool(np.all(np.diff(np.sort(s.to_numpy())) == 1))
    )
    mask = cons.reindex(remaining).fillna(False).astype(bool).to_numpy()
    add(
        3,
        "consecutive_first_two",
        len(remaining),
        int((~mask).sum()),
        "the first two chart appearances are not consecutive chart pages "
        "(chart exit and re-entry)",
    )
    remaining = remaining[mask]

    units = sub.groupby(KEYS)["weekly_units"].agg(["count", "min"]).reindex(remaining)
    mask = ((units["count"] == 2) & (units["min"] > 0)).to_numpy()
    add(
        4,
        "positive_units_first_two",
        len(remaining),
        int((~mask).sum()),
        "weekly_units missing or non-positive in one of the first two weeks",
    )
    remaining = remaining[mask]

    mask = (
        first.loc[remaining, "reviewed"]
        < first.loc[remaining, "entry_chart_date_true"]
    ).to_numpy()
    add(
        5,
        "review_before_entry",
        len(remaining),
        int((~mask).sum()),
        "review published on or after the true entry-page date",
    )
    remaining = remaining[mask]

    ids = remaining
    add(
        6,
        "two_week_sample",
        len(ids),
        0,
        "approved filters with a two-week horizon: two consecutive weeks of "
        "positive consumption",
    )
    assert len(ids) == 601, f"expected 601 two-week albums, got {len(ids)}"

    print("\nTwo-week sample construction (approved filters, k = 2):")
    for row in construction:
        print(
            f"  step {row['step']} {row['stage']:24s} "
            f"at risk={row['n_at_risk']:5d} excluded={row['n_excluded']:4d} "
            f"remaining={row['n_remaining']:5d} | {row['reason']}"
        )

    keys_df = pd.DataFrame(list(ids), columns=KEYS)
    wk = panel.merge(keys_df, on=KEYS, how="inner")
    wk = wk[wk["appearance"] <= 2].copy()
    wk = wk.sort_values(KEYS + ["appearance"]).reset_index(drop=True)
    wk["week"] = wk["appearance"].astype(int)
    wk["initial_units"] = wk.groupby(KEYS)["weekly_units"].transform("first")
    wk["retention_index"] = 100.0 * wk["weekly_units"] / wk["initial_units"]
    wk["log_relative_units"] = np.log(wk["weekly_units"] / wk["initial_units"])

    album = first.loc[ids].copy()
    album = album.sort_values(["entry_chart_date", "mt_artist", "mt_album"])
    album["album_id"] = [f"A{i:03d}" for i in range(1, len(album) + 1)]

    ret = wk.pivot(index=KEYS, columns="week", values="retention_index")
    ret.columns = [f"retention_w{c}" for c in ret.columns]
    units_w = wk.pivot(index=KEYS, columns="week", values="weekly_units")
    units_w.columns = [f"units_w{c}" for c in units_w.columns]

    album = album.join(ret).join(units_w)
    album["initial_units"] = album["entry_units"]
    album["log_retention_w2"] = np.log(album["retention_w2"] / 100.0)

    wk = wk.merge(
        album.reset_index()[
            [
                "mt_artist", "mt_album", "album_id", "entry_chart_date",
                "entry_chart_date_true", "entry_year", "era",
            ]
        ],
        on=KEYS,
        how="left",
    )

    assert len(wk) == 1202, f"expected 1,202 album-weeks, got {len(wk)}"
    assert wk.groupby("album_id").size().eq(2).all()
    assert not wk.duplicated(["album_id", "week"]).any()
    assert wk["weekly_units"].gt(0).all()
    assert (wk.loc[wk["week"] == 1, "retention_index"] == 100).all()
    assert (wk["reviewed"] < wk["entry_chart_date_true"]).all()
    era_counts = album["era"].value_counts().to_dict()
    assert era_counts == {"top40": 441, "top10": 160}, era_counts
    assert album["rating"].notna().all()

    construction_df = pd.DataFrame(construction)
    return wk, album, construction_df


# --------------------------------------------------------------------------
# panel estimation
# --------------------------------------------------------------------------
def panel_design(
    df: pd.DataFrame, weeks: list[int], include_era: bool
) -> tuple[np.ndarray, list[str], list[str]]:
    """Album dummies + week dummies + score, era and ln(S1) interactions."""
    albums = sorted(df["album_id"].unique())
    dummies = pd.get_dummies(df["album_id"], dtype=float)
    dummies = dummies.reindex(columns=albums, fill_value=0.0)

    blocks = [dummies.to_numpy()]
    names = [f"alb_{a}" for a in albums]
    within: list[str] = []

    for k in weeks:
        blocks.append((df["week"] == k).to_numpy(dtype=float)[:, None])
        names.append(f"w{k}")
        within.append(f"w{k}")
    for k in weeks:
        d = (df["week"] == k).to_numpy(dtype=float)
        blocks.append((df["rating_c"].to_numpy(dtype=float) * d)[:, None])
        names.append(f"rating_w{k}")
        within.append(f"rating_w{k}")
    if include_era:
        for k in weeks:
            d = (df["week"] == k).to_numpy(dtype=float)
            blocks.append(
                ((df["era"] == "top10").to_numpy(dtype=float) * d)[:, None]
            )
            names.append(f"top10_w{k}")
            within.append(f"top10_w{k}")
    for k in weeks:
        d = (df["week"] == k).to_numpy(dtype=float)
        blocks.append((df["lns1_c"].to_numpy(dtype=float) * d)[:, None])
        names.append(f"lns1_w{k}")
        within.append(f"lns1_w{k}")

    return np.column_stack(blocks), names, within


def estimate_panel(
    df: pd.DataFrame, weeks: list[int], include_era: bool = True
) -> dict:
    """Fit the Stage 1 panel specification and return results and fit stats."""
    df = df.sort_values(["album_id", "week"]).reset_index(drop=True).copy()
    assert df.groupby("album_id").size().eq(len(weeks) + 1).all()
    assert df["week"].isin(weeks + [1]).all()
    assert df["weekly_units"].gt(0).all()
    assert df["rating"].notna().all()
    assert df["initial_units"].gt(0).all()

    df["lns1"] = np.log(df["initial_units"])
    rating_mean = float(df["rating"].mean())
    lns1_mean = float(df["lns1"].mean())
    df["rating_c"] = df["rating"] - rating_mean
    df["lns1_c"] = df["lns1"] - lns1_mean

    groups = df["album_id"].to_numpy()
    y = np.log(df["weekly_units"].to_numpy(dtype=float))
    X, names, within = panel_design(df, weeks, include_era)
    k_params = X.shape[1]
    n_obs = X.shape[0]
    n_albums = int(pd.Series(groups).nunique())
    t_df = n_albums - 1

    rank = int(np.linalg.matrix_rank(X))
    assert rank == k_params, f"design not full rank: {rank} < {k_params}"

    res = sm.OLS(y, X).fit(
        cov_type="cluster", cov_kwds={"groups": groups}
    )

    # Relative-units fit, using the Stage 1 definition: log retention regressed
    # on the week/interaction terms (no album dummies). This is the R2 and RMSE
    # reported in results/retention_baseline_fit.csv; it is not the demeaned
    # within R2 of the fixed-effects model.
    y_rel = df["log_relative_units"].to_numpy(dtype=float)
    Xw = X[:, [names.index(n) for n in within]]
    res_rel = sm.OLS(y_rel, Xw).fit()
    ssr = float(res_rel.ssr)
    sst = float(((y_rel - y_rel.mean()) ** 2).sum())
    r2_rel = 1.0 - ssr / sst
    rmse_rel = float(np.sqrt(ssr / (n_obs - len(within))))

    return {
        "res": res,
        "names": names,
        "within": within,
        "df": df,
        "groups": groups,
        "t_df": t_df,
        "n_obs": n_obs,
        "n_albums": n_albums,
        "n_parameters": k_params,
        "n_within_parameters": len(within),
        "r2_relative_units": r2_rel,
        "rmse_relative_units": rmse_rel,
        "rating_mean": rating_mean,
        "lns1_mean": lns1_mean,
        "rating_sd": float(df.drop_duplicates("album_id")["rating"].std(ddof=1)),
    }


def tidy(
    est: dict, terms: list[str], model: str
) -> pd.DataFrame:
    """Coefficient table with t(G-1) inference."""
    res = est["res"]
    names = est["names"]
    t_df = est["t_df"]
    rows = []
    for term in terms:
        j = names.index(term)
        b = float(res.params[j])
        se = float(res.bse[j])
        tstat = b / se
        p = float(2.0 * stats.t.sf(abs(tstat), t_df))
        crit = float(stats.t.ppf(0.975, t_df))
        rows.append(
            {
                "model": model,
                "term": term,
                "estimate": round(b, 6),
                "std_error": round(se, 6),
                "ci95_low": round(b - crit * se, 6),
                "ci95_high": round(b + crit * se, 6),
                "pct_change": round(pct(b), 4),
                "pct_ci95_low": round(pct(b - crit * se), 4),
                "pct_ci95_high": round(pct(b + crit * se), 4),
                "t_stat": round(tstat, 4),
                "p_value": fmt_p(p),
                "n_obs": est["n_obs"],
                "n_albums": est["n_albums"],
            }
        )
    return pd.DataFrame(rows)


def joint_test(est: dict, terms: list[str], label: str) -> dict:
    res = est["res"]
    names = est["names"]
    idx = [names.index(t) for t in terms]
    R = np.zeros((len(idx), len(names)))
    for r, j in enumerate(idx):
        R[r, j] = 1.0
    w = res.wald_test(R, scalar=True)
    return {
        "block": label,
        "terms": " + ".join(terms),
        "df": len(terms),
        "wald_chi2": round(float(w.statistic), 4),
        "p_value": fmt_p(float(w.pvalue)),
        "n_obs": est["n_obs"],
        "n_albums": est["n_albums"],
    }


def fit_row(est: dict, model: str) -> dict:
    return {
        "model": model,
        "n_obs": est["n_obs"],
        "n_albums": est["n_albums"],
        "n_parameters": est["n_parameters"],
        "n_within_parameters": est["n_within_parameters"],
        "residual_df": est["n_obs"] - est["n_parameters"],
        "r2_relative_units": round(est["r2_relative_units"], 6),
        "rmse_relative_units": round(est["rmse_relative_units"], 6),
        "cov_type": "album-cluster CR1",
        "inference_df": est["t_df"],
        "rating_mean": round(est["rating_mean"], 6),
        "lns1_mean": round(est["lns1_mean"], 6),
        "rating_sd": round(est["rating_sd"], 6),
    }
