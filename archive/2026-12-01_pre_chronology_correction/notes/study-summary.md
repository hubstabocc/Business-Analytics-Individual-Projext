# Study summary — Pitchfork scores and short-term chart persistence

**Status:** Consolidated summary of Stages 1–4, written 2026-12-01 for independent
verification. No new analysis was run and no existing script, dataset or result was
modified. Every number below is taken from a file in `results/` or
`data/derived/`; the milestone notes give the full detail and are cited rather
than reproduced.

---

## 1. Research question and its evolution

**Original design.** Compare commercial performance before and after review
publication. This was abandoned because MediaTraffic observes an album only while
it charts, and most matched reviews precede the album's first chart week: of the
1,133 pre-entry reviews in the feasibility pass, only 66 had any pre- and
post-review weeks and 7 met a strict two-before/two-after window
(`src/07_profile_relative_weeks.py` → `results/relative_week_*.csv`,
`notes/merge-panel.md`). A before/after window would therefore have selected a
small, unrepresentative set of albums already charting when reviewed.

**Revised question (`plan.md` §1).** Are Pitchfork review scores associated with
differences in albums' consumption trajectories during their first four
consecutive weeks on the MediaTraffic chart, accounting for initial consumption
and calendar period? Review dates still matter: they define eligibility (review
published strictly before first chart appearance).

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
2004–2005 rows have no unit figures and keep `weekly_units` null.

**Primary four-week sample (307 albums, 1,228 album-weeks).** Built by
`src/08_build_retention_sample.py`; step counts in
`results/retention_sample_construction.csv`:

| Step | Excluded | Remaining | Reason |
|---|---:|---:|---|
| Matched entities | — | 1,293 | starting panel |
| No entry-week units | 112 | 1,181 | all 2004–2005 |
| Fewer than 4 chart rows | 776 | 405 | exited before week 4 |
| First 4 rows not consecutive | 71 | 334 | exit and re-entry |
| Non-positive units | 0 | 334 | none |
| Review not before entry | 27 | 307 | ineligible timing |

Entry years 2006–2023; 230 top-40 and 77 top-10 era albums; composition 73 low /
150 medium / 84 high (`results/retention_sample_composition.csv`).

**Two-week sample (573 albums, 1,146 album-weeks).** Same filters at k = 2
(`src/13_two_week_robustness.py`, `results/retention_two_week_construction.csv`);
contains 266 albums absent from the 307.

**Score categories.** Fixed matched-review quartile cutoffs, **not recomputed**:
low ≤ 5.7, medium 5.7–7.7, high > 7.7 (`plan.md` §3). Continuous rating is the
primary regressor.

**Corrected chart chronology (Stage 4).** Seven year-end pages are misdated into
early January of the same year (e.g. 2004 week 53 dated 2004-01-01). Chart order
is therefore taken from `(year, week)`, with true dates reconstructed from the
1,194-page continuous weekly sequence (`notes/chart-survival.md`). This changes
which albums count as pre-entry: 1,133 → **1,166**.

**Stage 4 cohort.** 1,293 entities → 1,166 reviewed before the corrected first
appearance (127 excluded) → 1,159 genuine new entries (`weeks_on_chart == 1`;
7 partial baselines excluded) → 1,156 regression sample (3 top-20 catalog entries
excluded from models). Counts in `results/chart_survival_construction.csv`;
the 33-album difference from 1,133 is itemised in
`results/chart_survival_cohort_difference.csv`. Right-censoring: 0 at both
horizons (`results/chart_survival_data_quality.csv`).

---

## 3. Methodology

**Stage 1 — continuous-score panel (primary).** `src/10_baseline_retention_regression.py`.
OLS on log weekly consumption with album fixed effects, week dummies
(k = 2,3,4; week 1 reference), score × week, era × week (top-40 reference) and
ln(S_i1) × week; score centred at 6.772 and ln(S_i1) at 12.396. Album-clustered
CR1 SEs, t(306). 1,228 obs, 307 albums, 319 parameters. The plan-literal linear
trend was also fitted and rejected on fit (see §4).

**Stage 2 — categorical scores.** `src/11_retention_score_categories.py`. Same
panel and controls, low/high indicators with medium as reference; joint 6-df
Wald test of all category × week terms.

**Stage 3 — robustness.** `src/12`–`src/16` with a shared estimator in
`src/my_analysis/robustness.py`: broader two-week sample, top-40-only, exclusion
of 10 suspected week-2 jumps, and an album-level Δ regression. Seeds 20261201
(no stochastic step in estimation).

**Stage 4 — chart survival.** `src/17_chart_survival.py`. Entity-level cohort;
survival = still continuously charted at week 2 (entry + 1), week 3 (entry + 2)
and week 4 (entry + 3), with any gap-and-re-entry counted as exit and absence
treated as a genuine exit at the published depth. Logistic models on score
(continuous and categorical) plus era, n = 1,156; descriptive survival on the
1,159 new entries. Weeks 2 and 4 were in the original Stage 4 run; week 3 was
added on 2026-12-01 to match `plan.md` §9, using the same cohort, era and score
definitions and writing separate `*_week3_*` outputs.

---

## 4. Results

**Stage 1 (headline).** `results/retention_baseline_coefficients.csv`,
`retention_baseline_joint_tests.csv`:

| Term | Estimate | 95% CI | p |
|---|---:|---|---:|
| Score × week 2 | −0.0450 | [−0.0884, −0.0017] | 0.042 |
| Score × week 3 | −0.0414 | [−0.0811, −0.0016] | 0.042 |
| Score × week 4 | −0.0299 | [−0.0690, 0.0092] | 0.133 |

Joint score × week: χ²(3) = 5.31, p = 0.151. Week 4 implies −2.95% per rating
point, −4.72% per SD (1.617), CI [−10.56%, +1.50%]. Within R² 0.610, RMSE 0.453,
AIC 689.4; max VIF 2.19. The linear-trend alternative gives −0.0086
[−0.0204, 0.0032], p = 0.152, with much worse fit (within R² 0.545, AIC 1,077.7).
The week-2/3 estimates are nominally significant but not jointly, and they do not
accumulate — they should be read as suggestive at most.

**Stage 2 (H2).** `results/retention_category_contrasts.csv`,
`retention_category_joint_tests.csv`. Week-4 contrasts: low vs medium +0.081
[−0.107, 0.269], p = 0.399; high vs medium −0.089 [−0.235, 0.057], p = 0.231;
high vs low −0.170 [−0.357, 0.017], p = 0.075; joint 6-df p = 0.175. The
week-4 curvature contrast is −0.008 [−0.288, 0.272], p = 0.953. The point
ordering is low > medium > high, i.e. the *opposite* of the U-shape H2 predicts,
though nothing is significant. H2 is not supported.

**Stage 3 (robustness).** Week-4 score coefficient by specification:

| Specification | Estimate | 95% CI | p |
|---|---:|---|---:|
| Primary 307, 4 weeks | −0.0299 | [−0.0690, 0.0092] | 0.133 |
| 573 two-week albums (week 2) | −0.0276 | [−0.0622, 0.0070] | 0.118 |
| Top-40 only, 230 albums | −0.0377 | [−0.0818, 0.0064] | 0.093 |
| Excluding 10 week-2 jumps (297) | −0.0118 | [−0.0439, 0.0203] | 0.471 |
| Album-level Δ (307) | −0.0299 | [−0.0637, 0.0039] | 0.083 |

Every point estimate is negative, no CI excludes zero, and none is positive. The
album-level model is algebraically the Stage 1 week-4 equation, so it confirms
the panel coefficient rather than adding independent evidence. Excluding the 10
week-2 jumps shrinks all coefficients toward zero and removes nominal week-2/3
significance (R² 0.610 → 0.748), so the "suggestive" weekly pattern is fragile.

**Stage 4 (survival).** `results/chart_survival_descriptive.csv`,
`chart_survival_models.csv`, plus the week-3 addendum
(`chart_survival_week3_*.csv`). Descriptive survival (n = 1,159): 57.1% at week 2,
41.4% at week 3 and 33.0% at week 4; by era 64.7%/48.1%/38.3% top-40 and
41.8%/28.2%/22.4% top-10. Logistic ORs (n = 1,156): score 0.984 [0.910, 1.065],
p = 0.694 at week 2; 0.994 [0.920, 1.074], p = 0.876 at week 3; and 1.025
[0.946, 1.111], p = 0.551 at week 4. Top-10 vs top-40: 0.392 [0.305, 0.505],
0.423 [0.325, 0.551] and 0.465 [0.351, 0.616], all p < 0.001. Categorical score
terms are null at every horizon (joint p = 0.994, 0.954 and 0.771); pseudo-R² 0.034,
0.027 and 0.021. Moving from score 5.0 to 8.5 changes predicted survival by about
one percentage point or less at each horizon. The week-3 addendum was run after the
original Stage 4 note; it leaves every week-2/week-4 output byte-identical.

---

## 5. Overall conclusion (provisional)

Across four stages and every specification tried, Pitchfork scores show **limited
evidence of an association with short-term commercial persistence among charting
albums**. Point estimates for the continuous score are small, negative and never
distinguishable from zero; the categorical pattern, if anything, runs against the
quality-signalling hypothesis; and chart survival is essentially flat in score at
weeks 2, 3 and 4.

Three qualifications matter and should travel with the conclusion:

1. **Not evidence of absence.** Every 95% CI includes modest effects in both
   directions (week-4 retention: −6.7% to +0.9% per rating point). A small real
   association is compatible with these data.
2. **Not a formally established lack of predictive usefulness.** No equivalence
   bound, decision threshold or power calculation was pre-specified, so the study
   cannot claim the score is useless for prediction — only that it does not
   detect a reliable association here.
3. **Scope.** The retention results apply to four-week chart survivors, not to all
   reviewed albums; the survival results apply to the pre-entry cohort at the
   published chart depth.

The defensible statement is: *in this sample and design, review score is not a
reliable predictor of short-horizon chart persistence; the estimates are
uniformly small and the confidence intervals do not exclude zero.*

---

## 6. Robustness and limitations

**What holds up.** The week-4 null is stable in sign and significance across the
broader two-week sample, the top-40 restriction, jump exclusion, album-level
estimation and all three survival horizons. Chart-depth sensitivity checks in
Stage 4 (excluding windows crossing the 2016 shrink, excluding review-to-entry gaps
over 365 days, excluding 2004 entries) leave the score OR unchanged at weeks 2, 3
and 4 (`results/chart_survival_sensitivity.csv`,
`chart_survival_week3_sensitivity.csv`).

**What does not.** The nominally significant week-2/3 coefficients depend on
10 albums whose week-2 figure is ≥ 2× week 1 (likely partial first-week data);
dropping them removes significance. They also weaken in the 573-album sample.
They should not be reported as a robust pattern.

**Selection.** Four-week survival is itself an outcome: the 307 are larger,
slightly higher-rated and more often top-40 than the 573. The two-week and
survival analyses bound this selection but cannot correct it.

**Chart era.** Survival levels differ sharply by era (38.3% vs 22.4% at week 4),
but chart depth changed 40 → 10 → 20 rows, so "surviving" is not the same event
across eras. Era and depth are collinear by construction; I am not sure how much
of the gap is depth versus period, and it should not be read as a substantive
decline.

**Data quality.** 10 week-2 jumps, 3 further flags, 35 unmatched chart anomalies,
no unit figures for 2004–2005, and the seven misdated year-end pages. Units are
estimated global consumption, not audited sales.

**Open methodological points.**
- The 307 and 573 retention samples were built on date-based chronology and were
  not rebuilt under the corrected `(year, week)` ordering. A check shows 0 overlap
  between either sample and the 33 corrected-only albums and 0 entries dated on a
  misdated page, so the practical impact appears nil — but the rebuild itself was
  not performed and remains an explicit item for independent verification.
- No multiplicity adjustment across robustness specifications; these are
  sensitivity checks, not model selection.

---

## 7. Reproducibility

| Stage | Script | Key data | Key results |
|---|---|---|---|
| Prep | `01_remove_duplicates.py` | `data/derived/reviews_dedup.csv` | — |
| Scrape | `02_scrape_mediatraffic.py` | `data/raw/mediatraffic_pages/` | `results/mediatraffic_extraction_report.csv` |
| Clean | `03`, `05_prepare_mediatraffic.py` | `data/derived/mediatraffic_clean.csv` | `results/mediatraffic_cleaning_report.csv` |
| Match | `06_merge_reviews.py` | `data/derived/analysis_panel.csv` | `results/merge_report.csv` |
| Sample | `08_build_retention_sample.py` | `data/derived/retention_sample_week.csv` | `results/retention_sample_construction.csv` |
| Describe | `09_describe_retention.py` | — | `results/retention_trajectory_stats.csv`, `fig_retention_*.png` |
| Stage 1 | `10_baseline_retention_regression.py` | — | `results/retention_baseline_coefficients.csv` |
| Stage 2 | `11_retention_score_categories.py` | — | `results/retention_category_contrasts.csv` |
| Stage 3 | `12`–`16` + `my_analysis/robustness.py` | `data/derived/retention_two_week_*.csv` | `results/retention_two_week_coefficients.csv`, `retention_era_top40_*.csv`, `retention_outlier_*.csv`, `retention_album_level_*.csv` |
| Stage 4 | `17_chart_survival.py` | `data/derived/chart_survival_cohort.csv`, `chart_survival_week3.csv` | `results/chart_survival_*.csv`, `chart_survival_week3_*.csv`, `fig_chart_survival_descriptive.png` |

All stages rerun to byte-identical outputs (Stages 1, 3, 4 explicitly checked;
Stage 2 shares the same estimator). The week-3 addendum re-ran Stage 4 and left
every pre-existing `chart_survival_*` file byte-identical (SHA256 compared before
and after). Raw data untouched. Environment: project `.venv`, Python with
pandas/statsmodels; run `python src/<script>.py` from the project root in numeric
order.

---

## 8. Verification checklist

Numerical claims to reproduce independently:

1. 1,293 matched entities / 8,936 panel rows (`results/merge_report.csv`).
2. 307 albums / 1,228 album-weeks with 73/150/84 category split
   (`retention_sample_construction.csv`, `retention_sample_composition.csv`).
3. Stage 1: −0.0299 [−0.0690, 0.0092], p = 0.133 at week 4; joint p = 0.151
   (`retention_baseline_coefficients.csv`, `retention_baseline_joint_tests.csv`).
4. Stage 2: joint 6-df p = 0.175; high vs low −0.170 [−0.357, 0.017]
   (`retention_category_contrasts.csv`).
5. Stage 3: five week-4/week-2 estimates in §4 all negative with CIs spanning
   zero (`retention_two_week_coefficients.csv`, `retention_era_top40_coefficients.csv`,
   `retention_outlier_coefficients.csv`, `retention_album_level_coefficients.csv`).
6. Stage 4: 1,166 → 1,159 → 1,156 and 57.1% / 41.4% / 33.0% survival at weeks
   2/3/4 (`chart_survival_construction.csv`, `chart_survival_descriptive.csv`,
   `chart_survival_week3_descriptive.csv`).
7. Stage 4: score OR 0.984 [0.910, 1.065], 0.994 [0.920, 1.074] and 1.025
   [0.946, 1.111] (`chart_survival_models.csv`, `chart_survival_week3_models.csv`).
8. Zero right-censored outcomes at weeks 2, 3 and 4
   (`chart_survival_data_quality.csv`, `chart_survival_week3_data_quality.csv`).
9. Week-3 nesting: 388 (w4) ⊆ 486 (w3) ⊆ 668 (w2) survivors on the full cohort
   (`chart_survival_week3_data_quality.csv`).

Interpretive claims to test:

10. That the week-2/3 nominal significance is fragile (re-run excluding the 10
    `week2_jump_ge2x` albums and the 573 sample).
11. That the categorical ordering is low > medium > high, not U-shaped, and that
    the week-3 categorical terms are null (joint p = 0.954).
12. That the album-level regression is algebraically the panel week-4 equation
    (coefficients should match to numerical precision).
13. That **the overall conclusion in §5 is justified**: small, sign-stable,
    never-significant estimates across specifications, with explicit
    non-equivalence caveats and correct scope restrictions.
14. That the week-3 addendum is genuinely additive: re-running
    `17_chart_survival.py` reproduces the week-2/week-4 files byte-for-byte.

**Verification priority — week-53 chronology.** The seven misdated year-end
pages drive the 1,133 → 1,166 cohort change and are the single largest known
data-quality correction. Verify (a) the seven page dates and reconstructed true
dates, (b) the 33-album difference list
(`chart_survival_cohort_difference.csv`: 32 affected albums plus Paul McCartney
*McCartney III*), and (c) that no Stage 1–3 sample is affected.

---

## 9. Inconsistencies: status after the 2026-12-01 documentation pass

These were documentation/consistency issues, not new analysis. None changed a
headline result. Six are now closed; one remains open for independent verification.

1. **Pre-entry cohort: 1,133 vs 1,166 — CLOSED.** The cause is documented as a
   substantive entry in `mistakes.md` (chart-date conversion misdating seven
   year-end pages) and in `notes/chart-survival.md`. `plan.md` §2 and
   `notes/merge-panel.md` still quote 1,133 because they describe the earlier
   feasibility pass; they are left as the historical record.
2. **2016 chart depth — CLOSED.** `notes/scraping-mediatraffic.md` now carries a
   dated correction: 2016 splits into 24 pages at 40 rows and 28 at 10 rows, and no
   depth-20 page exists before 2024.
3. **"No sustained 20-row period" — CLOSED.** `notes/retention-descriptive.md` now
   carries a dated correction: 20-row pages run from 2024-04-06 onward. The
   original sentence is retained for the record.
4. **Empty-artist rows: 7 vs 5 — CLOSED.** The two numbers count different things.
   Seven rows carry the combined `no_dash_separator;artist_missing` flag; five of
   them actually have an empty `artist` value, matching
   `merge_report.csv` (`mt_empty_artist_rows` = 5). The other two (Harry Styles
   *Fine Line*, Billie Eilish *Happier Than Ever*) were recovered. Corrected in
   `notes/matching-spec.md`.
5. **Pilot vs implemented rows: 8,934 vs 8,936 — CLOSED, was not an error.**
   `notes/matching-spec.md` already explained the 2-row difference (recovered
   orphan weeks); the reconciliation is now stated explicitly.
6. **Week-3 survival missing — CLOSED.** `src/17_chart_survival.py` now estimates
   week 3 (entry + 2) with the same cohort and specification, writing separate
   `chart_survival_week3_*` outputs; all week-2/week-4 files are byte-identical
   before and after. See `notes/chart-survival.md`.
7. **Retention samples not rebuilt under the corrected chronology — OPEN.**
   `results/retention_sample_construction.csv` still derives entry dates from
   `chart_date`. No album in the 307 or 573 samples is affected by the seven
   misdated pages (0 overlap with the 33 corrected-only albums, 0 entries on a
   misdated date), so the samples are probably unchanged — but this is an
   inspection result, not a rebuild, and the scripts were not re-run. Explicitly
   left for independent verification.
