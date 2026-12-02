# Study summary — Pitchfork scores and short-term chart persistence

**Status:** Consolidated summary of Stages 1–4. First written 2026-12-01 for
independent verification; **revised 2026-12-01** after the chronology correction
to Stages 1–3 (see §9, item 7). The pre-correction version of this note, the
pre-correction results and the pre-correction derived samples are preserved in
`archive/2026-12-01_pre_chronology_correction/`. Every number below is taken from
a file in `results/` or `data/derived/`; the milestone notes give the full detail
and are cited rather than reproduced.

Independent verification is in `verification/reports/final-audit.md` and
`verification/verification-spec.md`. The corrected samples and estimates below
match the verifier's benchmarks; the one intentional difference is the era
definition, explained in §2.

---

## 1. Research question and its evolution

**Original design.** Compare commercial performance before and after review
publication. This was abandoned because MediaTraffic observes an album only while
it charts, and most matched reviews precede the album's first chart week: 1,166
of 1,293 under the corrected chronology. Across all matched reviews, only 34 have
both pre- and post-review chart weeks (all of them within-chart-run reviews), and
only 7 meet a strict two-before/two-after window
(`src/07_profile_relative_weeks.py` → `results/relative_week_*.csv`). A
before/after window would therefore have selected a small, unrepresentative set of
albums already charting when reviewed.

**Revised question (`plan.md` §1).** Are Pitchfork review scores associated with
differences in albums' consumption trajectories during their first four
consecutive weeks on the MediaTraffic chart, accounting for initial consumption
and calendar period? Review dates still matter: they define eligibility (review
published strictly before the true date of the first chart page).

**Hypotheses (`plan.md` §11).**

- **H0** — no systematic association between scores and retention trajectories.
- **H1 (quality signalling)** — higher scores associated with better retention or
  slower decline.
- **H2 (publicity / nonlinear)** — both unusually low and unusually high scores
  associated with better retention than moderate scores.

All estimates are **conditional associations, not causal effects of reviews**.
Score is not randomly assigned, and initial consumption is measured after the
review, so the estimand is retention *given* initial success.

---

## 2. Data and samples

**Sources.** Pitchfork review metadata from the public
`mattismegevand/pitchfork` dataset (`data/raw/reviews.csv`, 24,738 reviews after
exact-duplicate removal, `src/01_remove_duplicates.py`). MediaTraffic historical
weekly album charts scraped once from `previous2.htm`
(`src/02_scrape_mediatraffic.py`; 1,194 weekly pages, 0 fetch failures, 0
unparsed pages, raw HTML cached read-only in `data/raw/mediatraffic_pages/`).
Chart data: 32,840 album-week rows, 7,990 unique artist+album entities
(`data/derived/mediatraffic_clean.csv`, `results/mediatraffic_cleaning_report.csv`).

**Matching.** One review ↔ one chart entity, priority exact → symbol alias →
number → suffix (`notes/matching-spec.md`, `src/06_merge_reviews.py`). Result:
1,293 matched pairs / 8,936 album-week rows in `data/derived/analysis_panel.csv`
(`results/merge_report.csv`). 35 unmatched chart anomalies remain flagged;
2004–2005 rows have no unit figures and keep `weekly_units` null. The chronology
correction did not change matching, panel rows or entity counts.

**Corrected chart chronology.** Seven year-end pages are misdated into early
January of the same year (page_seq 53, 262, 314, 366, 627, 888, 940; e.g. 2004
week 53 recorded as 2004-01-01). `src/06_merge_reviews.py` now builds one row per
`(year, week)` page, orders pages by `(year, week)`, and defines
`chart_week_index = page_seq`. True dates are reconstructed as
`next_page_recorded_date − 7 days` for the seven non-monotone pages; the full
1,194-page sequence is then strictly increasing and exactly seven days apart.
`analysis_panel.csv` carries `page_seq`, `chart_date_true`, `chart_depth` and the
corrected `relative_week`.

**Primary four-week sample (338 albums, 1,352 album-weeks).** Built by
`src/08_build_retention_sample.py`; step counts in
`results/retention_sample_construction.csv`:

| Step | Excluded | Remaining | Reason |
|---|---:|---:|---|
| Matched entities | — | 1,293 | starting panel |
| No entry-week units | 112 | 1,181 | all 2004–2005 |
| Fewer than 4 chart rows | 776 | 405 | exited before week 4 |
| First 4 pages not consecutive | 35 | 370 | page-sequence gap (exit and re-entry) |
| Non-positive units | 0 | 370 | none |
| Review not before true entry | 32 | 338 | ineligible timing |

Entry years 2006–2023; 253 top-40 and 85 top-10 era albums; composition 82 low /
169 medium / 87 high (`results/retention_sample_composition.csv`). The
date-based chronology wrongly excluded 31 eligible albums, mostly runs that
crossed a misdated year-end page; the corrected 338 is a superset of the old 307.

**Two-week sample (601 albums, 1,202 album-weeks).** Same filters at k = 2
(`src/my_analysis/robustness.py`, `results/retention_two_week_construction.csv`):
1,293 → 112 → 492 → 24 → 0 → 64 → 601 excluded/remaining. It contains 263 albums
absent from the 338. All 338 four-week albums are in the two-week sample.

**Score categories.** Fixed matched-review quartile cutoffs, **not recomputed**:
low ≤ 5.7, medium 5.8–7.7, high > 7.7 (`plan.md` §3). Continuous rating is the
primary regressor.

**Era definition.** The study keeps its original descriptive grouping by recorded
entry date: top40 on or before 2016-06-18, top10 after. This deliberately avoids a
separate methodological change. The observed entry-page depth is also carried as
`entry_chart_depth`; it agrees with the date-based era for every four-week album.
In the two-week sample one entry (Djo, *Decide*, 2026w3) has observed depth 20 but
the date-based label top10. The verifier's depth-based construction gives 441
top40 / 159 top10 / 1 top20; this study uses 441 / 160. The two-week estimate is
essentially unchanged (`-0.033384` here vs `-0.03338` verifier; §4).

**Stage 4 cohort.** 1,293 entities → 1,166 reviewed before the corrected first
appearance (127 excluded) → 1,159 genuine new entries (`weeks_on_chart == 1`;
7 partial baselines excluded) → 1,156 regression sample (3 top-20 catalog entries
excluded from models). Counts in `results/chart_survival_construction.csv`;
right-censoring is 0 at all horizons. Stage 4 was already on the corrected
chronology; it is unaffected by this revision.

---

## 3. Methodology

**Stage 1 — continuous-score panel (primary).**
`src/10_baseline_retention_regression.py`. OLS on log weekly consumption with
album fixed effects, week dummies (k = 2,3,4; week 1 reference), score × week,
era × week (top-40 reference) and ln(S_i1) × week; score centred at 6.7231 and
ln(S_i1) at 12.4372. Album-clustered CR1 SEs, t(337). **1,352 observations, 338
albums, 350 parameters**, residual df 1,002.

**CR1 convention.** The main results keep the project's original convention:
statsmodels `cov_type="cluster"` with the CR1 factor
`G/(G−1) × (N−1)/(N−K)`, where `K` counts **all** estimated parameters
(`K = G + 12 = 350`). This is the "literal K = G+p" convention. An alternative
that counts only the 12 within regressors (`K = p`) gives smaller SEs and smaller
p-values. It is reported only as a distinction, not adopted: under it the
week-4 coefficient has p = 0.0199, the joint test p = 0.0183, and the two-week
estimate p = 0.0065 (`verification/independent/outputs/12_phaseB_kconvention.txt`),
versus p = 0.0439, 0.0575 and 0.0544 under the project convention. The choice is
not made after seeing results; the project retains K = G+p throughout.

**Stage 2 — categorical scores.** `src/11_retention_score_categories.py`. Same
panel and controls, low/high indicators with medium as reference; joint 6-df Wald
test of all category × week terms.

**Stage 3 — robustness.** `src/12`–`src/16` with a shared estimator in
`src/my_analysis/robustness.py`: broader two-week sample (601), top-40-only (253),
exclusion of 13 suspected week-2 jumps (325), and an album-level Δ regression
(338). Seeds 20261201 (no stochastic step in estimation).

**Stage 4 — chart survival.** `src/17_chart_survival.py`. Entity-level cohort;
survival = still continuously charted at week 2 (entry + 1), week 3 (entry + 2)
and week 4 (entry + 3), with any gap-and-re-entry counted as exit and absence
treated as a genuine exit at the published depth. Logistic models on score
(continuous and categorical) plus era, n = 1,156; descriptive survival on the
1,159 new entries.

---

## 4. Results

**Stage 1 (headline).** `results/retention_baseline_coefficients.csv`,
`retention_baseline_joint_tests.csv`:

| Term | Estimate | 95% CI | p |
|---|---:|---|---:|
| Score × week 2 | −0.0533 | [−0.0953, −0.0113] | 0.013 |
| Score × week 3 | −0.0509 | [−0.0900, −0.0118] | 0.011 |
| Score × week 4 | −0.0396 | [−0.0782, −0.0011] | 0.044 |

Joint score × week: χ²(3) = 7.50, p = 0.058 (K = G+p; p = 0.018 under K = p).
Week 4 implies −3.89% per rating point, −6.19% per SD (1.613), CI
[−11.84%, −0.18%]. Within R² 0.570, RMSE 0.484, AIC 930.6; max VIF 2.17. The
linear-trend alternative gives −0.0117 [−0.0233, 0.0000], p = 0.050, with much
worse fit (within R² 0.508, AIC 1,308.3).

The week-2, week-3 and week-4 coefficients are all negative and nominally
significant under the project convention. The joint test is just above 0.05, so
the weekly evidence is not jointly decisive. This is a change from the
pre-correction sample, where the week-4 estimate was −0.0299 (p = 0.133).

**Stage 2 (H2).** `results/retention_category_contrasts.csv`,
`retention_category_joint_tests.csv`. Week-4 contrasts: low vs medium +0.063
[−0.127, 0.254], p = 0.513; high vs medium −0.158 [−0.308, −0.008], p = 0.039;
high vs low −0.222 [−0.408, −0.036], p = 0.019; joint 6-df χ²(6) = 13.17,
p = 0.040. The week-4 curvature contrast is −0.095 [−0.383, 0.193], p = 0.518.
The point ordering is low > medium > high at every week, i.e. the *opposite* of
the U-shape H2 predicts. H2 is not supported.

**Stage 3 (robustness).** Week-4 score coefficient (week-2 for the two-week row)
by specification:

| Specification | Estimate | 95% CI | p |
|---|---:|---|---:|
| Primary 338, 4 weeks | −0.0396 | [−0.0782, −0.0011] | 0.044 |
| 601 two-week albums (week 2) | −0.0334 | [−0.0674, 0.0006] | 0.054 |
| Top-40 only, 253 albums | −0.0502 | [−0.0944, −0.0060] | 0.026 |
| Excluding 13 week-2 jumps (325) | −0.0184 | [−0.0497, 0.0130] | 0.250 |
| Album-level Δ (338) | −0.0396 | [−0.0730, −0.0063] | 0.020 |

Every point estimate is negative. Three of the five CIs exclude zero; the
two-week estimate is borderline (p = 0.054) and the jump-exclusion estimate is
not significant. The album-level model is algebraically the Stage 1 week-4
equation, so it confirms the panel coefficient rather than adding independent
evidence. Excluding the 13 week-2 jumps shrinks all coefficients toward zero and
removes nominal significance (R² 0.570 → 0.726), so the weekly pattern is fragile.

**Stage 4 (survival).** `results/chart_survival_descriptive.csv`,
`chart_survival_models.csv`, plus the week-3 addendum
(`chart_survival_week3_*.csv`). Descriptive survival (n = 1,159): 57.1% at week 2,
41.4% at week 3 and 33.0% at week 4; by era 64.7%/48.1%/38.3% top-40 and
41.8%/28.2%/22.4% top-10. Logistic ORs (n = 1,156): score 0.984 [0.910, 1.065],
p = 0.694 at week 2; 0.994 [0.920, 1.074], p = 0.876 at week 3; and 1.025
[0.946, 1.111], p = 0.551 at week 4. Top-10 vs top-40: 0.392 [0.305, 0.505],
0.423 [0.325, 0.551] and 0.465 [0.351, 0.616], all p < 0.001. Categorical score
terms are null at every horizon (joint p = 0.994, 0.954 and 0.771); pseudo-R² 0.034,
0.027 and 0.021. These results are unchanged by the Stage 1–3 rebuild.

---

## 5. Overall conclusion (revised)

In the spec-conformant sample, higher Pitchfork scores are associated with
somewhat faster relative decline over the first four weeks on the chart. The
week-4 continuous estimate is −0.040 log points per rating point (p = 0.044 under
the project's K = G+p convention; p = 0.020 under K = p), and the high-versus-
medium categorical contrast is −0.158 (p = 0.039). The association is small and is
attenuated to insignificance when the 13 albums with a week-2 jump of at least 2×
are excluded (β = −0.018, p = 0.250). It is therefore **suggestive, not robust**:
neither a reliable association nor a clean null.

There is **no evidence of a U-shape** (curvature p = 0.518; the point ordering is
monotone decreasing in score), and **chart survival is flat in score** at weeks
2–4 (odds ratios 0.98–1.02). These remain the study's most stable findings.

Qualifications that must travel with the conclusion:

1. **Not causal.** Score is not randomly assigned; initial consumption is measured
   after the review; the estimand is retention given initial success.
2. **Scope.** Retention results apply to four-week chart survivors, not to all
   reviewed albums. Survival results apply to the pre-entry cohort at the
   published chart depth.
3. **Fragility.** The week-4 association depends on 13 flagged albums with
   implausible week-2 jumps. The approved exclusion removes it.
4. **Not evidence of absence.** The week-4 CI still includes modest effects in
   both directions; no equivalence bound or power calculation was pre-specified.
5. **Multiplicity.** About 65 inferential tests were examined with no multiplicity
   adjustment. Individual 5% statements should be read in that light.

---

## 6. Robustness and limitations

**What holds up.** The sign (small negative), the monotone categorical ordering,
the absence of a U-shape, and the flat survival–score relationship are stable
across specifications. Chart-depth sensitivity checks in Stage 4 leave the score
OR essentially unchanged at weeks 2, 3 and 4
(`results/chart_survival_sensitivity.csv`, `chart_survival_week3_sensitivity.csv`).

**What does not.** The week-4 association is not robust to the approved exclusion
of the 13 week-2 jumps. The two-week estimate is borderline. The joint continuous
test is convention-dependent: p = 0.058 under K = G+p, p = 0.018 under K = p.

**Selection.** Four-week survival is itself an outcome: the 338 are larger,
slightly higher-rated and more often top-40 than the 601 (mean entry units 354k
vs 251k in the verifier's comparison). The two-week and survival analyses bound
this selection but cannot correct it.

**Chart era.** Survival levels differ sharply by era (38.3% vs 22.4% at week 4),
but chart depth changed 40 → 10 → 20 rows, so "surviving" is not the same event
across eras. Era and depth are collinear by construction; I am not sure how much
of the gap is depth versus period, and it should not be read as a substantive
decline.

**Data quality.** 13 week-2 jumps, 1 partial baseline, 16 albums with any flag,
35 unmatched chart anomalies, no unit figures for 2004–2005, and the seven
misdated year-end pages (now corrected in the panel). Units are estimated global
consumption, not audited sales.

**Open methodological points.** No multiplicity adjustment across robustness
specifications; these are sensitivity checks, not model selection. The era label
remains date-based by choice, with the one top-20 two-week entry documented above.

---

## 7. Reproducibility

| Stage | Script | Key data | Key results |
|---|---|---|---|
| Prep | `01_remove_duplicates.py` | `data/derived/reviews_dedup.csv` | — |
| Scrape | `02_scrape_mediatraffic.py` | `data/raw/mediatraffic_pages/` | `results/mediatraffic_extraction_report.csv` |
| Clean | `03`, `05_prepare_mediatraffic.py` | `data/derived/mediatraffic_clean.csv` | `results/mediatraffic_cleaning_report.csv` |
| Match + chronology | `06_merge_reviews.py` | `data/derived/analysis_panel.csv` | `results/merge_report.csv` |
| Feasibility | `07_profile_relative_weeks.py` | — | `results/relative_week_*.csv` |
| Sample | `08_build_retention_sample.py` | `data/derived/retention_sample_week.csv` | `results/retention_sample_construction.csv` |
| Describe | `09_describe_retention.py` | — | `results/retention_trajectory_stats.csv`, `fig_retention_*.png` |
| Stage 1 | `10_baseline_retention_regression.py` | — | `results/retention_baseline_coefficients.csv` |
| Stage 2 | `11_retention_score_categories.py` | — | `results/retention_category_contrasts.csv` |
| Stage 3 | `12`–`16` + `my_analysis/robustness.py` | `data/derived/retention_two_week_*.csv` | `results/retention_two_week_coefficients.csv`, `retention_era_top40_*.csv`, `retention_outlier_*.csv`, `retention_album_level_*.csv` |
| Stage 4 | `17_chart_survival.py` | `data/derived/chart_survival_cohort.csv`, `chart_survival_week3.csv` | `results/chart_survival_*.csv`, `chart_survival_week3_*.csv`, `fig_chart_survival_descriptive.png` |

Run `python src/<script>.py` from the project root in numeric order. The
pre-correction outputs are in `archive/2026-12-01_pre_chronology_correction/`.
Raw data untouched. Environment: project `.venv`, Python with pandas/statsmodels.

**Reproducibility check (2026-12-01).** Two fresh-process runs of `06`, `08`,
`10`–`17` produced byte-identical outputs for all 74 checked result and derived
files; `07` and `09` were also re-run twice and their result files were identical.
The first attempt failed because the matching tie-break used set iteration order;
`src/06_merge_reviews.py` now breaks equal-week ties lexicographically (see
`mistakes.md`). That change leaves all counts and Stage 1–3 estimates unchanged.

---

## 8. Verification checklist (corrected)

Numerical claims to reproduce independently:

1. 1,293 matched entities / 8,936 panel rows (`results/merge_report.csv`).
2. Seven reconstructed year-end pages, all 1,194 true dates seven days apart
   (`results/merge_report.csv`, `analysis_panel.csv`).
3. 338 albums / 1,352 album-weeks with 82/169/87 category split
   (`retention_sample_construction.csv`, `retention_sample_composition.csv`).
4. Stage 1: −0.0396 [−0.0782, −0.0011], p = 0.044 at week 4; joint p = 0.058
   (`retention_baseline_coefficients.csv`, `retention_baseline_joint_tests.csv`).
5. Stage 2: joint 6-df p = 0.040; high vs medium −0.158, p = 0.039
   (`retention_category_contrasts.csv`, `retention_category_joint_tests.csv`).
6. Stage 3: two-week −0.0334 (p = 0.054), top-40 −0.0502 (p = 0.026),
   jump-exclusion −0.0184 (p = 0.250), album-level −0.0396 (p = 0.020)
   (`retention_two_week_coefficients.csv`, `retention_era_top40_coefficients.csv`,
   `retention_outlier_coefficients.csv`, `retention_album_level_coefficients.csv`).
7. Stage 4: 1,166 → 1,159 → 1,156 and 57.1% / 41.4% / 33.0% survival at weeks
   2/3/4 (`chart_survival_construction.csv`, `chart_survival_descriptive.csv`,
   `chart_survival_week3_descriptive.csv`).
8. Stage 4: score OR 0.984 [0.910, 1.065], 0.994 [0.920, 1.074] and 1.025
   [0.946, 1.111] (`chart_survival_models.csv`, `chart_survival_week3_models.csv`).
9. Zero right-censored outcomes at weeks 2, 3 and 4
   (`chart_survival_data_quality.csv`, `chart_survival_week3_data_quality.csv`).

Interpretive claims to test:

10. That the week-4 association is fragile: re-run excluding the 13
    `week2_jump_ge2x` albums.
11. That the categorical ordering is low > medium > high, not U-shaped, and that
    curvature is null (p = 0.518).
12. That the album-level regression is algebraically the panel week-4 equation.
13. That the overall conclusion in §5 is justified: suggestive but not robust,
    with explicit non-equivalence, scope and multiplicity caveats.

**Verification priority — chronology.** The seven misdated year-end pages drive
both the 1,133 → 1,166 cohort change and the 307 → 338 retention-sample change.
Verify (a) the seven pages and reconstructed dates, (b) the 1,194-page 7-day grid,
and (c) that the corrected samples match the verifier's 338 / 601 benchmarks.

---

## 9. Inconsistencies: status after the 2026-12-01 correction

1. **Pre-entry cohort: 1,133 vs 1,166 — CLOSED.** Documented in `mistakes.md`
   and `notes/chart-survival.md`. `plan.md` §2 and `notes/merge-panel.md` still
   quote 1,133 because they describe the earlier feasibility pass; they are left
   as the historical record.
2. **2016 chart depth — CLOSED.** `notes/scraping-mediatraffic.md` records that
   2016 splits into 24 pages at 40 rows and 28 at 10 rows, with no depth-20 page
   before 2024.
3. **"No sustained 20-row period" — CLOSED.** `notes/retention-descriptive.md`
   records that 20-row pages run from 2024-04-06 onward.
4. **Empty-artist rows: 7 vs 5 — CLOSED.** Seven rows carry the combined
   `no_dash_separator;artist_missing` flag; five have an empty `artist` value,
   matching `merge_report.csv`. Corrected in `notes/matching-spec.md`.
5. **Pilot vs implemented rows: 8,934 vs 8,936 — CLOSED, not an error.**
6. **Week-3 survival missing — CLOSED.** `src/17_chart_survival.py` estimates
   week 3 with the same cohort; all week-2/week-4 files remain byte-identical.
7. **Retention samples not rebuilt under the corrected chronology — CLOSED
   (2026-12-01).** `src/06`, `src/08` and `src/my_analysis/robustness.py` now
   order by `(year, week)` page sequence and compare reviews with reconstructed
   true entry dates. The four-week sample is 338 (not 307) and the two-week
   sample is 601 (not 573). The old "0 overlap / practical impact nil" check was
   misdirected: it asked whether the old samples *contained* corrected-only
   albums rather than whether they *omitted* them. They omitted 31 eligible
   four-week albums, changing the week-4 p-value from 0.133 to 0.044. See
   `mistakes.md` (2026-12-01 entry) and `notes/retention-baseline.md`,
   `notes/retention-nonlinear.md`, `notes/robustness.md`,
   `notes/retention-descriptive.md` and `notes/merge-panel.md` for dated
   corrections. Stages 1–3 were re-run; Stage 4 is unchanged.
8. **Era label for one two-week entry — DOCUMENTED, not changed.** Djo *Decide*
   (2026w3) is top20 by observed entry depth and top10 by the study's date-based
   label. The study keeps the original date-based definition; the verifier's
   depth-based two-week sample has one top20 entry. Estimates differ in the fifth
   decimal.
