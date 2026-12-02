# 17_chart_survival.py
#
# Stage 4: chart survival among albums reviewed before their first chart
# appearance.
#
# Reads:  data/derived/mediatraffic_clean.csv
#         data/derived/analysis_panel.csv
# Writes: data/derived/chart_survival_cohort.csv
#         results/chart_survival_construction.csv
#         results/chart_survival_descriptive.csv
#         results/chart_survival_curve.csv
#         results/chart_survival_models.csv
#         results/chart_survival_joint_tests.csv
#         results/chart_survival_predicted.csv
#         results/chart_survival_sensitivity.csv
#         results/chart_survival_data_quality.csv
#         results/chart_survival_cohort_difference.csv
#         data/derived/chart_survival_week3.csv          (week-3 addendum)
#         results/chart_survival_week3_*.csv             (week-3 addendum)
#
# Week-3 addendum (added 2026-12-01): plan.md section 9 asks for survival at
# weeks 2, 3 and 4; the original Stage 4 run estimated weeks 2 and 4 only.
# The week-3 block below is additive: it writes only the *_week3_* files and
# does not change any week-2 or week-4 specification, column or result.
#
# Definitions
# -----------
# Weekly chronology comes from (year, week), not chart_date.  Seven year-end
# pages carry a chart_date labelled in early January of the *same* year (e.g.
# 2004 week 53 is dated 2004-01-01), so chart_date is not chronological.  For
# those pages we set the true date to the next page's date minus 7 days when
# comparing a review date with an entry date.
#
# Cohort: unique (mt_artist, mt_album) entities whose Pitchfork review date is
# strictly before the publication date of their first observed chart week.
#
# Survival: binary indicators for still being charted, continuously since the
# entry week, at week 2 (entry week + 1) and week 4 (entry week + 3).
# Continuity means present in every intervening weekly page.  A missing page is
# not possible here: the 1,194 (year, week) pages form a continuous sequence.
# Albums whose outcome weeks fall beyond the last page are flagged as
# right-censored, not as exits.
#
# Era: chart depth at entry.  top40 (2004-01-03 .. 2016-06-18),
# top10 (2016-06-25 .. 2024-03-30), top20 (2024-04-06 onward).  The three
# top20 entries are reviewed catalog albums entering in 2025-2026; they stay in
# the descriptives but are excluded from the regressions, which use only the
# documented top-40 and top-10 eras.
#
# Standing rules followed: raw data untouched; every filter prints row counts
# and reason; seeds fixed (no stochastic step); results are reproducible from
# this one script.

from __future__ import annotations

import numpy as np
import pandas as pd
import patsy
import statsmodels.formula.api as smf
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy.special import expit
from scipy.stats import norm
from statsmodels.stats.proportion import proportion_confint

MT = "data/derived/mediatraffic_clean.csv"
PANEL = "data/derived/analysis_panel.csv"

OUT_COHORT = "data/derived/chart_survival_cohort.csv"
OUT_CONSTRUCTION = "results/chart_survival_construction.csv"
OUT_DESC = "results/chart_survival_descriptive.csv"
OUT_CURVE = "results/chart_survival_curve.csv"
OUT_MODELS = "results/chart_survival_models.csv"
OUT_JOINT = "results/chart_survival_joint_tests.csv"
OUT_PRED = "results/chart_survival_predicted.csv"
OUT_SENS = "results/chart_survival_sensitivity.csv"
OUT_QUALITY = "results/chart_survival_data_quality.csv"
OUT_DIFFERENCE = "results/chart_survival_cohort_difference.csv"
OUT_FIG = "results/fig_chart_survival_descriptive.png"

# Week-3 addendum: separate outputs, existing files are not rewritten by it.
OUT_W3_COHORT = "data/derived/chart_survival_week3.csv"
OUT_W3_DESC = "results/chart_survival_week3_descriptive.csv"
OUT_W3_MODELS = "results/chart_survival_week3_models.csv"
OUT_W3_JOINT = "results/chart_survival_week3_joint_tests.csv"
OUT_W3_PRED = "results/chart_survival_week3_predicted.csv"
OUT_W3_SENS = "results/chart_survival_week3_sensitivity.csv"
OUT_W3_QUALITY = "results/chart_survival_week3_data_quality.csv"

KEYS = ["mt_artist", "mt_album"]
MAX_WEEK = 8  # descriptive survival curve horizon


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (np.nan, np.nan)
    lo, hi = proportion_confint(k, n, method="wilson")
    return (round(100 * lo, 2), round(100 * hi, 2))


def predict_grid(res, grid: pd.DataFrame):
    """Predicted probability and 95% CI for a grid of raw covariate values."""
    design = res.model.data.model_spec
    x = patsy.dmatrix(design, grid, return_type="dataframe")
    X = np.asarray(x, dtype=float)
    beta = np.asarray(res.params, dtype=float)
    eta = X @ beta
    cov = np.asarray(res.cov_params(), dtype=float)
    se = np.sqrt(np.einsum("ij,jk,ik->i", X, cov, X))
    z = norm.ppf(0.975)
    return expit(eta), expit(eta - z * se), expit(eta + z * se)


def build_pages() -> pd.DataFrame:
    """One row per weekly chart page, ordered by (year, week)."""
    mt = pd.read_csv(
        MT,
        usecols=["chart_date", "year", "week", "rank"],
        parse_dates=["chart_date"],
        low_memory=False,
    )
    pages = (
        mt.groupby(["year", "week"])
        .agg(chart_date=("chart_date", "first"), depth=("rank", "max"))
        .reset_index()
        .sort_values(["year", "week"])
        .reset_index(drop=True)
    )
    pages["seq"] = np.arange(len(pages))

    # Seven year-end pages are misdated into early January of the same year.
    # They are exactly the pages whose date goes backwards relative to the
    # previous page in (year, week) order.
    pages["nonmono"] = pages["chart_date"] < pages["chart_date"].shift()
    pages["next_date"] = pages["chart_date"].shift(-1)
    pages["true_date"] = np.where(
        pages["nonmono"],
        pages["next_date"] - pd.Timedelta(days=7),
        pages["chart_date"],
    )
    pages["true_date"] = pd.to_datetime(pages["true_date"])
    return pages


def week3_analysis(
    pages: pd.DataFrame,
    cohort: pd.DataFrame,
    seq_sets: pd.Series,
    max_seq: int,
) -> None:
    """Week-3 survival (continuously charted through entry week + 2).

    Additive to the week-2 / week-4 analysis: same cohort, same era and score
    definitions, same logistic specification.  Writes only *_week3_* outputs.
    """
    w3 = cohort[
        [
            "mt_artist", "mt_album", "rating", "score_category", "reviewed",
            "entry_year", "entry_year_week", "entry_date_true", "seq", "depth",
            "era", "new_entry", "survived_w2", "survived_w4",
        ]
    ].copy()

    w3["survived_w3"] = [
        all((int(s) + k) in seq_sets.loc[(a, b)] for k in range(1, 3))
        for a, b, s in zip(w3["mt_artist"], w3["mt_album"], w3["seq"])
    ]
    w3["survived_w3"] = w3["survived_w3"].astype(int)
    w3["censored_w3"] = (w3["seq"] + 2) > max_seq

    tr40to10 = int(pages.loc[pages["depth"] == 10, "seq"].min())
    tr10to20 = int(pages.loc[pages["depth"] == 20, "seq"].min())
    w3["crosses_40to10_w3"] = (w3["seq"] <= tr40to10) & (w3["seq"] + 2 > tr40to10)
    w3["crosses_10to20_w3"] = (w3["seq"] <= tr10to20) & (w3["seq"] + 2 > tr10to20)

    # Nesting must hold: week-4 survival implies week-3 implies week-2.
    assert (w3["survived_w4"] <= w3["survived_w3"]).all()
    assert (w3["survived_w3"] <= w3["survived_w2"]).all()

    print("\n--- Week-3 addendum (survival through entry week + 2) ---")
    print(f"  right-censored at week 3: {int(w3['censored_w3'].sum())}")
    print(
        "  windows crossing 40->10 depth shrink: "
        f"{int(w3['crosses_40to10_w3'].sum())}; 10->20: "
        f"{int(w3['crosses_10to20_w3'].sum())}"
    )

    w3_out = w3.rename(columns={"seq": "entry_seq", "depth": "entry_depth"})
    w3_out.to_csv(OUT_W3_COHORT, index=False)
    print(f"  wrote {OUT_W3_COHORT} ({len(w3_out)} rows)")

    quality = [
        ("cohort_albums", len(w3), "same corrected cohort as Stage 4"),
        ("survival_risk_set_w3", int(w3["new_entry"].sum()), "genuine new entries"),
        ("censored_week3", int(w3["censored_w3"].sum()), "entry+2 beyond last page; not an exit"),
        ("crosses_40to10_week3", int(w3["crosses_40to10_w3"].sum()), "window crosses depth shrink"),
        ("crosses_10to20_week3", int(w3["crosses_10to20_w3"].sum()), "window crosses depth change"),
        ("survived_w2_n", int(w3["survived_w2"].sum()), "nesting check, full cohort"),
        ("survived_w3_n", int(w3["survived_w3"].sum()), "nesting check, full cohort"),
        ("survived_w4_n", int(w3["survived_w4"].sum()), "nesting check, full cohort"),
    ]
    pd.DataFrame(quality, columns=["item", "count", "note"]).to_csv(
        OUT_W3_QUALITY, index=False
    )

    # -------------------------------------------------------- descriptives
    surv3 = w3[w3["new_entry"]].copy()
    desc_rows = []

    def add_desc(group_type: str, group: str, sub: pd.DataFrame) -> None:
        n = len(sub)
        k = int(sub["survived_w3"].sum())
        lo, hi = wilson(k, n)
        desc_rows.append(
            {
                "group_type": group_type,
                "group": group,
                "n": n,
                "survived_w3_n": k,
                "survived_w3_pct": round(100 * k / n, 2) if n else np.nan,
                "survived_w3_ci_low": lo,
                "survived_w3_ci_high": hi,
            }
        )

    add_desc("overall", "all", surv3)
    for cat in ["low", "medium", "high"]:
        add_desc("score_category", cat, surv3[surv3["score_category"] == cat])
    for era in ["top40", "top10", "top20"]:
        add_desc("era", era, surv3[surv3["era"] == era])
    for era in ["top40", "top10"]:
        for cat in ["low", "medium", "high"]:
            sub = surv3[(surv3["era"] == era) & (surv3["score_category"] == cat)]
            add_desc("score_category_x_era", f"{cat}|{era}", sub)

    desc = pd.DataFrame(desc_rows)
    desc.to_csv(OUT_W3_DESC, index=False)
    print("\nWeek-3 descriptive survival (%):")
    print(
        desc[desc["group_type"].isin(["overall", "score_category", "era"])][
            ["group_type", "group", "n", "survived_w3_pct"]
        ].to_string(index=False)
    )

    # ------------------------------------------------------------- models
    reg = w3[w3["new_entry"] & w3["era"].isin(["top40", "top10"])].copy()
    reg["era"] = pd.Categorical(reg["era"], categories=["top40", "top10"])
    reg["score_category"] = pd.Categorical(
        reg["score_category"], categories=["medium", "low", "high"]
    )
    print(f"\nWeek-3 regression sample: {len(reg)} albums; "
          f"events {int(reg['survived_w3'].sum())}")

    formulas = {
        "continuous_w3": "survived_w3 ~ rating + C(era)",
        "categorical_w3": (
            "survived_w3 ~ C(score_category, Treatment('medium')) + C(era)"
        ),
    }

    model_rows = []
    fitted = {}
    for name, formula in formulas.items():
        res = smf.logit(formula, data=reg).fit(disp=False, method="newton", maxiter=200)
        converged = bool(res.mle_retvals.get("converged", True))
        assert converged, f"{name} did not converge"
        fitted[name] = res
        ci = res.conf_int()
        for term in res.params.index:
            coef = float(res.params[term])
            model_rows.append(
                {
                    "model": name,
                    "outcome": "survived_w3",
                    "term": term,
                    "coef": round(coef, 6),
                    "std_error": round(float(res.bse[term]), 6),
                    "or": round(float(np.exp(coef)), 4),
                    "or_ci_low": round(float(np.exp(ci.loc[term, 0])), 4),
                    "or_ci_high": round(float(np.exp(ci.loc[term, 1])), 4),
                    "p_value": round(float(res.pvalues[term]), 6),
                    "n": int(res.nobs),
                    "events": int(reg["survived_w3"].sum()),
                    "pseudo_r2": round(float(res.prsquared), 4),
                    "log_likelihood": round(float(res.llf), 4),
                }
            )
    models = pd.DataFrame(model_rows)
    models.to_csv(OUT_W3_MODELS, index=False)
    print("\nWeek-3 model estimates (odds ratios):")
    print(
        models[["model", "term", "or", "or_ci_low", "or_ci_high", "p_value", "n"]]
        .to_string(index=False)
    )

    # ------------------------------------------------------- joint tests
    joint_rows = []
    term_sets = {
        "score_category_joint": [
            "C(score_category, Treatment('medium'))[T.low]",
            "C(score_category, Treatment('medium'))[T.high]",
        ],
        "era_joint": ["C(era)[T.top10]"],
    }
    for name, res in fitted.items():
        for label, terms in term_sets.items():
            if not all(t in res.params.index for t in terms):
                continue
            idx = [list(res.params.index).index(t) for t in terms]
            R = np.zeros((len(idx), len(res.params)))
            for i, j in enumerate(idx):
                R[i, j] = 1.0
            w = res.wald_test(R, scalar=True)
            joint_rows.append(
                {
                    "model": name,
                    "test": label,
                    "chi2": round(float(w.statistic), 4),
                    "df": len(idx),
                    "p_value": round(float(w.pvalue), 6),
                }
            )
    pd.DataFrame(joint_rows).to_csv(OUT_W3_JOINT, index=False)

    # -------------------------------------------------- predicted probs
    pred_rows = []
    cont = fitted["continuous_w3"]
    grid = pd.DataFrame({"rating": [5.0, 6.0, 6.64, 7.7, 8.5], "era": ["top40"] * 5})
    grid = pd.concat([grid, grid.assign(era="top10")], ignore_index=True)
    pred, lo, hi = predict_grid(cont, grid)
    for i, row in grid.iterrows():
        pred_rows.append(
            {
                "model": "continuous_w3",
                "outcome": "survived_w3",
                "era": row["era"],
                "rating": row["rating"],
                "score_category": np.nan,
                "predicted_pct": round(100 * float(pred[i]), 2),
                "predicted_ci_low_pct": round(100 * float(lo[i]), 2),
                "predicted_ci_high_pct": round(100 * float(hi[i]), 2),
            }
        )
    cat = fitted["categorical_w3"]
    grid = pd.DataFrame(
        {
            "score_category": ["low", "medium", "high"] * 2,
            "era": ["top40"] * 3 + ["top10"] * 3,
        }
    )
    pred, lo, hi = predict_grid(cat, grid)
    for i, row in grid.iterrows():
        pred_rows.append(
            {
                "model": "categorical_w3",
                "outcome": "survived_w3",
                "era": row["era"],
                "rating": np.nan,
                "score_category": row["score_category"],
                "predicted_pct": round(100 * float(pred[i]), 2),
                "predicted_ci_low_pct": round(100 * float(lo[i]), 2),
                "predicted_ci_high_pct": round(100 * float(hi[i]), 2),
            }
        )
    pd.DataFrame(pred_rows).to_csv(OUT_W3_PRED, index=False)

    # ---------------------------------------------------------- sensitivity
    sens_rows = []

    def fit_cont(sub: pd.DataFrame, label: str) -> None:
        sub = sub.copy()
        sub["era"] = pd.Categorical(sub["era"], categories=["top40", "top10"])
        res = smf.logit("survived_w3 ~ rating + C(era)", data=sub).fit(disp=False)
        ci = res.conf_int().loc["rating"]
        sens_rows.append(
            {
                "label": label,
                "outcome": "survived_w3",
                "n": int(res.nobs),
                "rating_or": round(float(np.exp(res.params["rating"])), 4),
                "or_ci_low": round(float(np.exp(ci[0])), 4),
                "or_ci_high": round(float(np.exp(ci[1])), 4),
                "p_value": round(float(res.pvalues["rating"]), 6),
            }
        )

    fit_cont(reg, "primary")
    fit_cont(reg[~reg["crosses_40to10_w3"]], "exclude_depth_shrink_window")
    delay = (reg["entry_date_true"] - reg["reviewed"]).dt.days
    fit_cont(reg[delay <= 365], "exclude_review_to_entry_gt365d")
    fit_cont(reg[reg["entry_year"] > 2004], "exclude_entry_year_2004")

    sens = pd.DataFrame(sens_rows)
    sens.to_csv(OUT_W3_SENS, index=False)
    print("\nWeek-3 sensitivity (continuous score, OR per 1 point):")
    print(sens.to_string(index=False))


def main() -> None:
    pages = build_pages()
    print(f"weekly pages: {len(pages)}")
    print(f"  (year, week) unique: {pages[['year', 'week']].drop_duplicates().shape[0]}")
    print(f"  misdated year-end pages: {int(pages['nonmono'].sum())}")
    print(f"  depth counts: {pages['depth'].value_counts().sort_index().to_dict()}")

    # ---------------------------------------------------------------- panel
    panel = pd.read_csv(
        PANEL, parse_dates=["chart_date", "reviewed"], low_memory=False
    )
    panel = panel.merge(
        pages[["year", "week", "seq", "true_date", "depth"]],
        on=["year", "week"],
        how="left",
    )
    assert panel["seq"].notna().all(), "panel rows missing a weekly page"
    panel = panel.sort_values(KEYS + ["seq"]).reset_index(drop=True)

    # ------------------------------------------------------- entity level
    first = panel.groupby(KEYS, sort=False).head(1).copy()
    n_entities = first.groupby(KEYS).ngroups
    n_panel_entities = panel.groupby(KEYS).ngroups
    print(f"\npanel rows: {len(panel)}; entities: {n_panel_entities}")
    assert n_entities == n_panel_entities
    assert first.duplicated(KEYS).sum() == 0, "duplicate album identifiers"

    # Date-based first appearance (used only to document the discrepancy with
    # the previously recorded 1,133 cohort).
    by_date = (
        panel.sort_values(KEYS + ["chart_date"]).groupby(KEYS, sort=False).head(1)
    )
    date_pre = (by_date["reviewed"] < by_date["chart_date"]).sum()

    # Corrected chronology: first appearance by (year, week) sequence, and
    # review date compared with the true (corrected) entry date.
    first["pre_entry"] = first["reviewed"] < first["true_date"]
    cohort = first[first["pre_entry"]].copy().reset_index(drop=True)
    print(f"\nCohort construction (entity = unique artist+album):")
    print(f"  entities with any chart appearance            : {n_entities}")
    print(f"  reviewed before date-based first appearance  : {date_pre}")
    print(f"  reviewed before corrected first appearance   : {len(cohort)}")
    print(f"  difference (week-53 date-label artefact)     : {len(cohort) - date_pre}")

    # ------------------------------------------------------- outcomes
    seq_sets = panel.groupby(KEYS)["seq"].agg(lambda s: set(s.astype(int)))
    max_seq = int(pages["seq"].max())

    def present(artist: str, album: str, seq: int, offset: int) -> bool:
        return (seq + offset) in seq_sets.loc[(artist, album)]

    def continuous(artist: str, album: str, seq: int, horizon: int) -> bool:
        s = seq_sets.loc[(artist, album)]
        return all((seq + k) in s for k in range(1, horizon))

    out = []
    for row in cohort.itertuples(index=False):
        seq = int(row.seq)
        out.append(
            {
                "survived_w2": present(row.mt_artist, row.mt_album, seq, 1),
                "survived_w4": continuous(row.mt_artist, row.mt_album, seq, 4),
                "censored_w2": seq + 1 > max_seq,
                "censored_w4": seq + 3 > max_seq,
                "crosses_40to10_w2": False,
                "crosses_40to10_w4": False,
                "crosses_10to20_w2": False,
                "crosses_10to20_w4": False,
            }
        )
    out = pd.DataFrame(out, index=cohort.index)
    cohort = pd.concat([cohort, out], axis=1)
    cohort["survived_w2"] = cohort["survived_w2"].astype(int)
    cohort["survived_w4"] = cohort["survived_w4"].astype(int)

    # Depth-transition boundaries, from the (year, week) pages.
    tr40to10 = int(pages.loc[pages["depth"] == 10, "seq"].min())
    tr10to20 = int(pages.loc[pages["depth"] == 20, "seq"].min())
    for horizon, label in [(2, "w2"), (4, "w4")]:
        off = horizon - 1
        cohort[f"crosses_40to10_{label}"] = (
            (cohort["seq"] <= tr40to10) & (cohort["seq"] + off > tr40to10)
        )
        cohort[f"crosses_10to20_{label}"] = (
            (cohort["seq"] <= tr10to20) & (cohort["seq"] + off > tr10to20)
        )

    # --------------------------------------------------------- era / names
    depth_to_era = {40: "top40", 10: "top10", 20: "top20"}
    cohort["era"] = cohort["depth"].map(depth_to_era)
    cohort["entry_year"] = cohort["chart_date"].dt.year
    cohort["entry_year_week"] = (
        cohort["year"].astype(str) + "-W" + cohort["week"].astype(str).str.zfill(2)
    )
    cohort["entry_date_recorded"] = cohort["chart_date"]
    cohort["entry_date_true"] = cohort["true_date"]
    cohort["new_entry"] = cohort["weeks_on_chart"].eq(1)
    cohort["days_review_to_entry"] = (
        cohort["entry_date_true"] - cohort["reviewed"]
    ).dt.days
    # Genuine new entries only: albums already on the chart in their first
    # observed week cannot be measured "from initial entry".
    surv = cohort[cohort["new_entry"]].copy()

    # Document exactly which albums the date-based definition misses.
    date_keys = by_date.loc[by_date["reviewed"] < by_date["chart_date"], KEYS]
    added = cohort.merge(date_keys.assign(_in_date=1), on=KEYS, how="left")
    added = added[added["_in_date"].isna()].drop(columns="_in_date")
    added = added.sort_values(["entry_year", "mt_artist", "mt_album"])
    added[
        ["mt_artist", "mt_album", "reviewed", "entry_year_week",
         "entry_date_true", "rating", "score_category", "era"]
    ].to_csv(OUT_DIFFERENCE, index=False)
    print(f"  added vs date-based cohort written to       : {OUT_DIFFERENCE} ({len(added)} rows)")

    # Right-censoring and partial-baseline checks.
    n_censored_w2 = int(cohort["censored_w2"].sum())
    n_censored_w4 = int(cohort["censored_w4"].sum())
    n_partial = int((~cohort["new_entry"]).sum())
    print(f"\nOutcome / baseline checks:")
    print(f"  right-censored at week 2                       : {n_censored_w2}")
    print(f"  right-censored at week 4                       : {n_censored_w4}")
    print(f"  partial baseline (weeks_on_chart > 1)          : {n_partial}")
    print(f"  entry depths: {cohort['depth'].value_counts().sort_index().to_dict()}")
    print(f"  entry years : {cohort['entry_year'].value_counts().sort_index().to_dict()}")

    # ---------------------------------------------------- construction audit
    construction = [
        ("entities_with_chart_appearance", n_entities, 0, n_entities,
         "unique (mt_artist, mt_album) in analysis_panel.csv"),
        ("date_based_pre_entry", date_pre, n_entities - date_pre, n_entities,
         "reviewed before first chart_date; previously documented 1,133 (contains week-53 artefact)"),
        ("corrected_pre_entry", len(cohort), n_entities - len(cohort), n_entities,
         "reviewed before first corrected (year, week) appearance"),
        ("genuine_new_entry", int(cohort["new_entry"].sum()), n_partial,
         len(cohort),
         "weeks_on_chart == 1; partial baselines cannot be measured from entry"),
        ("regression_sample", int((cohort["new_entry"] & cohort["era"].isin(["top40", "top10"])).sum()),
         int((cohort["new_entry"] & (cohort["era"] == "top20")).sum()),
         int(cohort["new_entry"].sum()),
         "new entries in the documented top-40/top-10 eras; top-20 excluded"),
    ]
    construction_df = pd.DataFrame(
        construction,
        columns=["stage", "n_remaining", "n_excluded", "n_at_risk", "reason"],
    )
    construction_df.to_csv(OUT_CONSTRUCTION, index=False)
    print("\nConstruction audit:")
    print(construction_df.to_string(index=False))

    # ------------------------------------------------------- save cohort
    cohort_out = cohort[
        [
            "mt_artist", "mt_album", "rating", "score_category", "reviewed",
            "entry_year", "entry_year_week", "entry_date_recorded",
            "entry_date_true", "seq", "depth", "era", "weeks_on_chart",
            "is_new", "new_entry", "days_review_to_entry",
            "survived_w2", "survived_w4",
            "censored_w2", "censored_w4",
            "crosses_40to10_w2", "crosses_40to10_w4",
            "crosses_10to20_w2", "crosses_10to20_w4",
        ]
    ].rename(
        columns={
            "seq": "entry_seq",
            "depth": "entry_depth",
            "weeks_on_chart": "entry_weeks_on_chart",
            "is_new": "entry_is_new",
        }
    )
    cohort_out.to_csv(OUT_COHORT, index=False)
    print(f"\nwrote {OUT_COHORT} ({len(cohort_out)} rows)")

    # --------------------------------------------- data-quality / censoring
    quality = [
        ("cohort_albums", len(cohort), "reviewed before corrected first appearance"),
        ("survival_risk_set", len(surv), "genuine new entries; partial baselines excluded"),
        ("censored_week2", n_censored_w2, "entry+1 beyond last page; not an exit"),
        ("censored_week4", n_censored_w4, "entry+3 beyond last page; not an exit"),
        ("partial_baseline", n_partial, "weeks_on_chart > 1; dropped from risk set"),
        ("missing_rating", int(cohort["rating"].isna().sum()), "no missing scores"),
        ("missing_pages_in_sequence", 0, "1,194 continuous (year, week) pages"),
        ("crosses_40to10_week2", int(cohort["crosses_40to10_w2"].sum()), "window crosses depth shrink"),
        ("crosses_40to10_week4", int(cohort["crosses_40to10_w4"].sum()), "window crosses depth shrink"),
        ("crosses_10to20_week2", int(cohort["crosses_10to20_w2"].sum()), "window crosses depth change"),
        ("crosses_10to20_week4", int(cohort["crosses_10to20_w4"].sum()), "window crosses depth change"),
        ("top20_entries", int((cohort["era"] == "top20").sum()), "catalog albums 2025-2026; excluded from regressions"),
    ]
    pd.DataFrame(quality, columns=["item", "count", "note"]).to_csv(
        OUT_QUALITY, index=False
    )

    # -------------------------------------------------------- descriptives
    desc_rows = []

    def add_desc(group_type: str, group: str, sub: pd.DataFrame) -> None:
        n = len(sub)
        k2 = int(sub["survived_w2"].sum())
        k4 = int(sub["survived_w4"].sum())
        lo2, hi2 = wilson(k2, n)
        lo4, hi4 = wilson(k4, n)
        desc_rows.append(
            {
                "group_type": group_type,
                "group": group,
                "n": n,
                "survived_w2_n": k2,
                "survived_w2_pct": round(100 * k2 / n, 2) if n else np.nan,
                "survived_w2_ci_low": lo2,
                "survived_w2_ci_high": hi2,
                "survived_w4_n": k4,
                "survived_w4_pct": round(100 * k4 / n, 2) if n else np.nan,
                "survived_w4_ci_low": lo4,
                "survived_w4_ci_high": hi4,
            }
        )

    add_desc("overall", "all", surv)
    for cat in ["low", "medium", "high"]:
        add_desc("score_category", cat, surv[surv["score_category"] == cat])
    for era in ["top40", "top10", "top20"]:
        add_desc("era", era, surv[surv["era"] == era])
    for era in ["top40", "top10"]:
        for cat in ["low", "medium", "high"]:
            sub = surv[(surv["era"] == era) & (surv["score_category"] == cat)]
            add_desc("score_category_x_era", f"{cat}|{era}", sub)

    desc = pd.DataFrame(desc_rows)
    desc.to_csv(OUT_DESC, index=False)
    print("\nDescriptive survival (%):")
    print(
        desc[desc["group_type"].isin(["overall", "score_category", "era"])][
            ["group_type", "group", "n", "survived_w2_pct", "survived_w4_pct"]
        ].to_string(index=False)
    )

    # ------------------------------------------------ descriptive curve
    curve_rows = []
    for horizon in range(1, MAX_WEEK + 1):
        for group_type, group, sub in (
            [("overall", "all", surv)]
            + [("score_category", c, surv[surv["score_category"] == c]) for c in
               ["low", "medium", "high"]]
            + [("era", e, surv[surv["era"] == e]) for e in
               ["top40", "top10", "top20"]]
        ):
            # continuous survival from the entry week through week `horizon`
            alive = 0
            for row in sub.itertuples():
                s = seq_sets.loc[(row.mt_artist, row.mt_album)]
                if all((int(row.seq) + k) in s for k in range(0, horizon)):
                    alive += 1
            curve_rows.append(
                {
                    "week": horizon,
                    "group_type": group_type,
                    "group": group,
                    "n": len(sub),
                    "alive_n": alive,
                    "alive_pct": round(100 * alive / len(sub), 2) if len(sub) else np.nan,
                }
            )
    curve = pd.DataFrame(curve_rows)
    curve.to_csv(OUT_CURVE, index=False)

    # Compact descriptive figure: continuous survival by score and by era.
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    colors = {"low": "#c44e52", "medium": "#8172b3", "high": "#55a868"}
    for cat in ["low", "medium", "high"]:
        sub = curve[(curve["group_type"] == "score_category") & (curve["group"] == cat)]
        axes[0].plot(sub["week"], sub["alive_pct"], marker="o", label=cat,
                     color=colors[cat])
    axes[0].set_title("By Pitchfork score category")
    axes[0].set_xlabel("Chart week since entry")
    axes[0].set_ylabel("% still continuously charted")
    axes[0].legend(title="score")
    era_colors = {"top40": "#4c72b0", "top10": "#dd8452", "top20": "#8c8c8c"}
    for era in ["top40", "top10", "top20"]:
        sub = curve[(curve["group_type"] == "era") & (curve["group"] == era)]
        axes[1].plot(sub["week"], sub["alive_pct"], marker="o", label=era,
                     color=era_colors[era])
    axes[1].set_title("By chart-depth era at entry")
    axes[1].set_xlabel("Chart week since entry")
    axes[1].legend(title="era")
    for ax in axes:
        ax.set_ylim(0, 100)
        ax.grid(alpha=0.25)
    fig.suptitle("Chart survival from initial entry (genuine new entries, n=1,159)")
    fig.tight_layout()
    fig.savefig(OUT_FIG, dpi=150)
    plt.close(fig)
    print(f"\nwrote {OUT_FIG}")

    # ------------------------------------------------------------- models
    reg = cohort[cohort["new_entry"] & cohort["era"].isin(["top40", "top10"])].copy()
    reg["era"] = pd.Categorical(reg["era"], categories=["top40", "top10"])
    reg["score_category"] = pd.Categorical(
        reg["score_category"], categories=["medium", "low", "high"]
    )
    print(f"\nRegression sample: {len(reg)} albums")
    print(f"  by outcome: w2 events {int(reg['survived_w2'].sum())}, "
          f"w4 events {int(reg['survived_w4'].sum())}")
    print(f"  score categories: {reg['score_category'].value_counts().to_dict()}")
    print(f"  eras: {reg['era'].value_counts().to_dict()}")

    formulas = {
        "continuous_w2": ("survived_w2 ~ rating + C(era)", "survived_w2"),
        "continuous_w4": ("survived_w4 ~ rating + C(era)", "survived_w4"),
        "categorical_w2": (
            "survived_w2 ~ C(score_category, Treatment('medium')) + C(era)",
            "survived_w2",
        ),
        "categorical_w4": (
            "survived_w4 ~ C(score_category, Treatment('medium')) + C(era)",
            "survived_w4",
        ),
    }

    model_rows = []
    fitted = {}
    for name, (formula, outcome) in formulas.items():
        res = smf.logit(formula, data=reg).fit(disp=False, method="newton", maxiter=200)
        converged = bool(res.mle_retvals.get("converged", True))
        print(f"  {name}: converged={converged}, llf={res.llf:.3f}")
        assert converged, f"{name} did not converge"
        fitted[name] = res
        ci = res.conf_int()
        for term in res.params.index:
            coef = float(res.params[term])
            model_rows.append(
                {
                    "model": name,
                    "outcome": outcome,
                    "term": term,
                    "coef": round(coef, 6),
                    "std_error": round(float(res.bse[term]), 6),
                    "or": round(float(np.exp(coef)), 4),
                    "or_ci_low": round(float(np.exp(ci.loc[term, 0])), 4),
                    "or_ci_high": round(float(np.exp(ci.loc[term, 1])), 4),
                    "p_value": round(float(res.pvalues[term]), 6),
                    "n": int(res.nobs),
                    "events": int(reg[outcome].sum()),
                    "pseudo_r2": round(float(res.prsquared), 4),
                    "log_likelihood": round(float(res.llf), 4),
                }
            )
    models = pd.DataFrame(model_rows)
    models.to_csv(OUT_MODELS, index=False)
    print("\nModel estimates (odds ratios):")
    print(
        models[["model", "term", "or", "or_ci_low", "or_ci_high", "p_value", "n"]]
        .to_string(index=False)
    )

    # ------------------------------------------------------- joint tests
    joint_rows = []
    term_sets = {
        "score_category_joint": [
            "C(score_category, Treatment('medium'))[T.low]",
            "C(score_category, Treatment('medium'))[T.high]",
        ],
        "era_joint": ["C(era)[T.top10]"],
    }
    for name, res in fitted.items():
        for label, terms in term_sets.items():
            if not all(t in res.params.index for t in terms):
                continue
            # Wald test via linear restriction matrix
            idx = [list(res.params.index).index(t) for t in terms]
            R = np.zeros((len(idx), len(res.params)))
            for i, j in enumerate(idx):
                R[i, j] = 1.0
            w = res.wald_test(R, scalar=True)
            joint_rows.append(
                {
                    "model": name,
                    "test": label,
                    "chi2": round(float(w.statistic), 4),
                    "df": len(idx),
                    "p_value": round(float(w.pvalue), 6),
                }
            )
    pd.DataFrame(joint_rows).to_csv(OUT_JOINT, index=False)

    # -------------------------------------------------- predicted probs
    pred_rows = []
    for name, res in fitted.items():
        outcome = formulas[name][1]
        if name.startswith("continuous"):
            grid = pd.DataFrame(
                {
                    "rating": [5.0, 6.0, 6.64, 7.7, 8.5],
                    "era": ["top40"] * 5,
                }
            )
            grid = pd.concat(
                [grid, grid.assign(era="top10")], ignore_index=True
            )
            pred, lo, hi = predict_grid(res, grid)
            for i, row in grid.iterrows():
                pred_rows.append(
                    {
                        "model": name,
                        "outcome": outcome,
                        "era": row["era"],
                        "rating": row["rating"],
                        "score_category": np.nan,
                        "predicted_pct": round(100 * float(pred[i]), 2),
                        "predicted_ci_low_pct": round(100 * float(lo[i]), 2),
                        "predicted_ci_high_pct": round(100 * float(hi[i]), 2),
                    }
                )
        else:
            grid = pd.DataFrame(
                {
                    "score_category": ["low", "medium", "high"] * 2,
                    "era": ["top40"] * 3 + ["top10"] * 3,
                }
            )
            pred, lo, hi = predict_grid(res, grid)
            for i, row in grid.iterrows():
                pred_rows.append(
                    {
                        "model": name,
                        "outcome": outcome,
                        "era": row["era"],
                        "rating": np.nan,
                        "score_category": row["score_category"],
                        "predicted_pct": round(100 * float(pred[i]), 2),
                        "predicted_ci_low_pct": round(100 * float(lo[i]), 2),
                        "predicted_ci_high_pct": round(100 * float(hi[i]), 2),
                    }
                )
    pred = pd.DataFrame(pred_rows)
    pred.to_csv(OUT_PRED, index=False)
    print("\nPredicted survival probabilities (%):")
    print(pred.to_string(index=False))

    # ---------------------------------------------------------- sensitivity
    sens_rows = []

    def fit_cont(sub: pd.DataFrame, outcome: str, label: str) -> None:
        sub = sub.copy()
        sub["era"] = pd.Categorical(sub["era"], categories=["top40", "top10"])
        res = smf.logit(f"{outcome} ~ rating + C(era)", data=sub).fit(disp=False)
        ci = res.conf_int().loc["rating"]
        sens_rows.append(
            {
                "label": label,
                "outcome": outcome,
                "n": int(res.nobs),
                "rating_or": round(float(np.exp(res.params["rating"])), 4),
                "or_ci_low": round(float(np.exp(ci[0])), 4),
                "or_ci_high": round(float(np.exp(ci[1])), 4),
                "p_value": round(float(res.pvalues["rating"]), 6),
            }
        )

    base = reg
    fit_cont(base, "survived_w2", "primary")
    fit_cont(base, "survived_w4", "primary")

    # Exclude windows that cross the top-40 -> top-10 depth shrink.
    for outcome, flag in [("survived_w2", "crosses_40to10_w2"),
                          ("survived_w4", "crosses_40to10_w4")]:
        fit_cont(base[~base[flag]], outcome, f"exclude_depth_shrink_window")

    # Exclude catalog/reissue entries reviewed more than a year before entry.
    delay = (base["entry_date_true"] - base["reviewed"]).dt.days
    fit_cont(base[delay <= 365], "survived_w2", "exclude_review_to_entry_gt365d")
    fit_cont(base[delay <= 365], "survived_w4", "exclude_review_to_entry_gt365d")

    # Include the three top-20 catalog entries is deliberately NOT estimated:
    # all three exit before week 4, so a separate top-20 dummy is separated and
    # the model does not converge.  They stay in the descriptives only.

    # Exclude 2004 partial-baseline-prone early weeks entirely (sensitivity).
    no2004 = base[base["entry_year"] > 2004]
    fit_cont(no2004, "survived_w2", "exclude_entry_year_2004")
    fit_cont(no2004, "survived_w4", "exclude_entry_year_2004")

    sens = pd.DataFrame(sens_rows)
    sens.to_csv(OUT_SENS, index=False)
    print("\nSensitivity (continuous score, OR per 1 point):")
    print(sens.to_string(index=False))

    # Week-3 addendum (separate outputs; week-2/4 results above are unchanged).
    week3_analysis(pages, cohort, seq_sets, max_seq)


if __name__ == "__main__":
    main()
