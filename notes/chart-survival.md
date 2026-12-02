# Milestone: Stage 4 chart survival

**Status:** Stage 4 complete 2026-12-01, awaiting researcher review. No raw data,
`plan.md` or earlier analytical output was modified. This stage uses associations,
not causal effects. **Week-3 addendum added 2026-12-01** (see below): the plan asks
for survival at weeks 2, 3 and 4, and only weeks 2 and 4 were originally estimated.

Script: `src/17_chart_survival.py` → entity-level cohort
`data/derived/chart_survival_cohort.csv` and the `results/chart_survival_*.csv`
outputs plus `results/fig_chart_survival_descriptive.png`. The week-3 block writes
`data/derived/chart_survival_week3.csv` and `results/chart_survival_week3_*.csv`
only; re-running the script leaves all week-2/week-4 files byte-identical. Two full
runs produced byte-identical outputs. No stochastic step (seed not needed).

## Definitions and sample

- **Chronology.** Chart position in time comes from `(year, week)`, not
  `chart_date`. Seven year-end pages are misdated into early January of the same
  year (e.g. 2004 week 53 is dated 2004-01-01); for those pages the true date is
  the next page's date minus 7 days. The 1,194 weekly pages form a continuous
  sequence with no missing weeks.
- **Cohort.** Unique `(mt_artist, mt_album)` entities whose Pitchfork review date
  is strictly before their first observed chart week.
- **Survival.** Still continuously charted at week 2 (entry week + 1) and week 4
  (entry + 3). "Continuous" requires presence in every intervening weekly page;
  a gap and later re-entry counts as an exit. Absence from a page is a genuine
  exit at the published depth, not missing data.
- **Era.** Depth at entry: top-40 (2004-01-03 to 2016-06-18), top-10
  (2016-06-25 to 2024-03-30), top-20 (2024-04-06 onward).
- **Score categories** reuse the existing quartile rule from
  `analysis_panel.csv`: low ≤ 5.7, medium 5.7–7.7, high > 7.7.

Construction (all counts in `results/chart_survival_construction.csv`):

| Stage | Remaining | Excluded | Reason |
|---|---:|---:|---|
| Entities with any chart appearance | 1,293 | 0 | unique artist+album |
| Reviewed before date-based first appearance | 1,133 | 160 | previously documented count (contains week-53 artefact) |
| Reviewed before corrected first appearance | **1,166** | 127 | primary cohort |
| Genuine new entry (`weeks_on_chart == 1`) | **1,159** | 7 | partial baselines cannot be measured from initial entry |
| Regression sample (top-40/top-10 eras) | **1,156** | 3 | top-20 catalog entries excluded |

The corrected cohort is 33 larger than the documented 1,133. Thirty-two are
albums whose date-based "first appearance" is a mislabelled year-end page; the
thirty-third is Paul McCartney *McCartney III*, reviewed 2020-12-23 and first
charted on the mislabelled 2020 week-53 page (true date 2021-01-02). The full
list is `results/chart_survival_cohort_difference.csv`. The 7 partial baselines
all have `weeks_on_chart > 1` (`results/chart_survival_cohort.csv`).

Right-censoring at the dataset end: **0** for both week 2 and week 4
(`results/chart_survival_data_quality.csv`). The last matched entry is 2026-01-17
and the weekly series runs to 2026-11-14.

## Descriptive survival

Survival risk set n = 1,159 (`results/chart_survival_descriptive.csv`):

| Group | n | Week-2 % | Week-4 % |
|---|---:|---:|---:|
| All | 1,159 | 57.1 | 33.0 |
| Low score | 287 | 57.5 | 33.1 |
| Medium score | 600 | 56.3 | 31.7 |
| High score | 272 | 58.5 | 35.7 |
| Top-40 era | 776 | 64.7 | 38.3 |
| Top-10 era | 380 | 41.8 | 22.4 |
| Top-20 era | 3 | 33.3 | 0.0 |

Within each era the score-category rates are close (for example top-40 week 4:
39.0% low, 37.2% medium, 39.5% high; top-10 week 4: 19.5%, 22.4%, 25.7%). The
large era gap is a chart-depth difference: a top-40 page has 40 slots against 10
in the top-10 era, so an album has mechanically more room to remain listed. It is
not evidence that later albums are less popular or worse received.

## Logistic models

`results/chart_survival_models.csv`; top-40 is the era reference and medium the
score reference. OR = odds ratio, 95% CI in brackets, n = 1,156.

| Model | Term | OR [95% CI] | p |
|---|---|---|---:|
| Week 2, continuous | Score (per 1 point) | 0.984 [0.910, 1.065] | 0.694 |
| | Top-10 vs top-40 | 0.392 [0.305, 0.505] | <0.001 |
| Week 4, continuous | Score (per 1 point) | 1.025 [0.946, 1.111] | 0.551 |
| | Top-10 vs top-40 | 0.465 [0.351, 0.616] | <0.001 |
| Week 2, categorical | Low vs medium | 0.985 [0.736, 1.319] | 0.920 |
| | High vs medium | 1.002 [0.743, 1.352] | 0.990 |
| | Top-10 vs top-40 | 0.393 [0.305, 0.506] | <0.001 |
| Week 4, categorical | Low vs medium | 1.014 [0.748, 1.375] | 0.927 |
| | High vs medium | 1.117 [0.822, 1.518] | 0.481 |
| | Top-10 vs top-40 | 0.469 [0.353, 0.622] | <0.001 |

Joint Wald tests: score category is not jointly associated with survival
(week 2 p = 0.994; week 4 p = 0.771). Pseudo-R² is 0.034 (week 2) and 0.021
(week 4), so score and era explain little of the individual variation. The score
OR per standard deviation (SD = 1.53) is 0.98 for week 2 and 1.04 for week 4,
both effectively null.

Predicted probabilities (`results/chart_survival_predicted.csv`): with the
continuous model, week-2 survival is about 64–65% in the top-40 era and 41–42% in
the top-10 era across scores 5.0–8.5; week-4 survival is about 37–39% and
22–23%. Moving from a score of 5 to 8.5 changes the predicted probability by
roughly one percentage point or less.

## Week-3 addendum

Plan §9 asks for survival "in week 2, through week 3, and through week 4"; the
original run estimated weeks 2 and 4. Week 3 is entry week + 2 and, like week 4,
requires continuous presence in every intervening week (entry + 1 and entry + 2).
Same cohort, same era and score definitions, same logistic specification; only the
horizon changes. Sources: `results/chart_survival_week3_descriptive.csv`,
`chart_survival_week3_models.csv`, `chart_survival_week3_joint_tests.csv`,
`chart_survival_week3_sensitivity.csv`, `chart_survival_week3_data_quality.csv`,
`data/derived/chart_survival_week3.csv`.

Nesting holds by construction and is asserted in the script: week-4 survivors
(n = 388 on the full cohort) ⊆ week-3 (486) ⊆ week-2 (668). Right-censoring at
week 3 is 0; 3 windows cross the 2016 top-40→top-10 shrink and none crosses 2024.

Descriptive survival at week 3, risk set n = 1,159:

| Group | n | Week-3 % |
|---|---:|---:|
| All | 1,159 | 41.4 |
| Low score | 287 | 42.5 |
| Medium score | 600 | 40.2 |
| High score | 272 | 43.0 |
| Top-40 era | 776 | 48.1 |
| Top-10 era | 380 | 28.2 |
| Top-20 era | 3 | 0.0 |

Logistic models, n = 1,156, 480 events, top-40 and medium references:

| Model | Term | OR [95% CI] | p |
|---|---|---|---:|
| Week 3, continuous | Score (per 1 point) | 0.994 [0.920, 1.074] | 0.876 |
| | Top-10 vs top-40 | 0.423 [0.325, 0.551] | <0.001 |
| Week 3, categorical | Low vs medium | 1.039 [0.777, 1.391] | 0.795 |
| | High vs medium | 1.037 [0.771, 1.396] | 0.809 |
| | Top-10 vs top-40 | 0.425 [0.326, 0.554] | <0.001 |

Joint score-category test: χ²(2) = 0.10, p = 0.954. Pseudo-R² is 0.027
(continuous). Predicted week-3 survival is 47.8–48.3% (top-40) and 27.9–28.4%
(top-10) across scores 5.0–8.5, a change of well under one percentage point.
Sensitivity: excluding depth-shrink windows (n = 1,153) OR 0.994 [0.920, 1.074];
excluding review-to-entry gaps over 365 days (n = 1,151) OR 0.994 [0.920, 1.074];
excluding 2004 entries (n = 1,119) OR 0.995 [0.919, 1.077].

The week-3 result is the same null as weeks 2 and 4: no score association, a large
era gap that reflects chart depth, and a categorical pattern that is neither
monotone nor U-shaped. It fills the plan's missing horizon without changing any
week-2 or week-4 estimate.

## Depth change, censoring, sensitivity

- Only 1 week-2 window and 5 week-4 windows cross the 2016-06-25 top-40→top-10
  shrink; none cross the 2024 top-10→top-20 change. Those albums are measured
  continuously; excluding them leaves the score OR unchanged
  (`results/chart_survival_sensitivity.csv`).
- Excluding entries reviewed more than 365 days before chart entry (catalog or
  reissue resurgences; 5 albums in the regression sample) also leaves the score
  OR unchanged.
- Excluding all 2004 entries leaves the score OR unchanged.
- The 3 top-20 entries are kept in the descriptive table only. All three exit
  before week 4, so a top-20 era dummy is separated and the model does not
  converge; they are therefore not used in the regressions.

## Limitations

- **Association only.** No model here identifies a causal effect of review score
  on chart survival. Reviews and chart entry are both selected by release
  timing, artist prominence and label promotion.
- **Era and depth are collinear by construction.** The era indicator captures
  both the published chart depth and any other change between calendar periods;
  I am not sure how much of the era gap is depth versus period. It should not be
  read as a substantive decline.
- **Survival depends on the chart rule.** "Surviving" in a top-40 chart and in a
  top-10 chart are not the same event, so cross-era survival levels are not
  directly comparable.
- **Score timing.** Scores are assigned before entry, which is the point of the
  design; initial sales and entry rank are deliberately not controlled because
  they occur after the review and would change the interpretation.
- **Catalog entries.** A few cohort albums are catalog/reissue resurgences
  reviewed years earlier. A sensitivity excluding review-to-entry gaps over one
  year does not change the result.
- **No causal claim about the null.** A null score association with wide
  confidence intervals is not proof that score does not matter; it means this
  design does not detect a difference in short-horizon chart survival.

## Files

- `src/17_chart_survival.py`
- `data/derived/chart_survival_cohort.csv`
- `data/derived/chart_survival_week3.csv` (week-3 addendum)
- `results/chart_survival_construction.csv`
- `results/chart_survival_data_quality.csv`
- `results/chart_survival_cohort_difference.csv`
- `results/chart_survival_descriptive.csv`
- `results/chart_survival_curve.csv`
- `results/chart_survival_models.csv`
- `results/chart_survival_joint_tests.csv`
- `results/chart_survival_predicted.csv`
- `results/chart_survival_sensitivity.csv`
- `results/chart_survival_week3_descriptive.csv`
- `results/chart_survival_week3_models.csv`
- `results/chart_survival_week3_joint_tests.csv`
- `results/chart_survival_week3_predicted.csv`
- `results/chart_survival_week3_sensitivity.csv`
- `results/chart_survival_week3_data_quality.csv`
- `results/fig_chart_survival_descriptive.png`

## Open point for the researcher

The primary cohort is 1,166 (1,159 in the survival risk set), not the 1,133 in
earlier notes, because of the year-end date-label correction. If consistency with
the earlier documented count is preferred, the 1,133 cohort can be run as a
sensitivity, but it would wrongly exclude 33 genuinely pre-entry albums.

**Update (2026-12-01).** Stages 1–3 have now been rebuilt on the same corrected
`(year, week)` chronology (`src/06`, `src/08`, `src/my_analysis/robustness.py`).
Stage 4 itself is unchanged: its cohort, risk set and estimates are identical to
the versions above. See `notes/study-summary.md` §9 item 7.
