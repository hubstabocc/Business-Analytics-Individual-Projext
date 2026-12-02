# Phase A — Blinded independent replication

**Study:** Pitchfork review scores and post-entry commercial retention on the Media
Traffic chart.
**Verifier:** independent verification agent.
**Date:** 2026-12-01.
**Status:** Phase A complete. Phase B not started; no original scripts, results,
notes, `plan.md`, `mistakes.md`, or original derived samples were read.

All numbers below are traceable to files under `verification/independent/outputs/`.
Each section names the script that produced the numbers.

---

## 1. Stage 0 — Brief retrospective memo

**Question 1. Was abandoning the before/after review design, and switching to
post-entry commercial persistence, a logically defensible response to the data
limitations?**

Yes. Reconstructed from the approved panel (`v11_feasibility.py` →
`11_feasibility.txt`):

| Feasibility quantity | Entities |
|---|---:|
| Matched review–album entities | 1,293 |
| Review strictly before first chart week | 1,166 (90.2%) |
| No chart week before the review date | 1,169 (90.4%) |
| At least 1 chart week before the review | 124 (9.6%) |
| At least 2 chart weeks before the review | 53 (4.1%) |
| At least 4 chart weeks before the review | 29 (2.2%) |
| Balanced window, ≥2 weeks before and ≥2 after | 15 |
| Balanced window, ≥4 weeks before and ≥4 after | 5 |

For about 90% of matched albums the review precedes the first chart week, so a
before/after design has no pre-review chart window at all. A balanced window with
four weeks on each side exists for five albums; even a minimal two-week window
exists for fifteen. A before/after design would therefore have rested on a tiny
and selected group — precisely the albums already charting when reviewed. The
pivot is a response to the observed data structure, not a switch to a different
phenomenon: review publication dates still define the eligible cohort (reviews
strictly before first charting), and the outcome changes from before/after to
post-entry retention.

**Question 2. Is the revised research question answerable within its explicitly
restricted population?**

Yes, with important limitations. The revised design yields:

- a four-week retention sample of 338 albums (253 top40, 85 top10) and 1,352
  album-weeks (`04_samples.txt`);
- a chart-survival regression sample of 1,156 pre-entry new entries (776 top40,
  380 top10) with 661, 480 and 382 events at weeks 2, 3 and 4 respectively.

The limitations are real but do not make the question unanswerable:

- The retention sample is 26% of the 1,293 matched entities and is conditional on
  four-week survival. It is a selected 56% of the two-week sample, with larger
  initial consumption (mean entry units 354k vs 251k; `10_checks.txt`).
- All 2004–2005 entries (112 entities) are excluded from retention because the
  source publishes no entry-week units for those pages. Retention entries therefore
  begin in 2006.
- Top20 entries are almost absent: 0 in the four-week retention sample, 3 in the
  survival risk set (reported descriptively, excluded from the logits).
- The era indicator is a deterministic function of the chart-depth regime, which
  is also a calendar period (top40 to 2016w24; top10 2016w25–2024w13; top20 from
  2024w14). It cannot separate a depth effect from a period effect.

These are scope and interpretation limitations, not failures of answerability.

**Question 3. Are the population restrictions and scope stated clearly enough that
the conclusions cannot be read as applying to a broader set of albums?**

The specification states them explicitly (section 1.3): four-week chart survivors,
and the pre-entry cohort at the published chart depth. That is adequate if every
headline sentence carries the population. Two misreadings remain possible:

1. "Era" can be read as chart depth alone, whereas it is also a calendar regime.
   Any "era difference" is simultaneously a period difference.
2. "Retention" is conditional on surviving four weeks. It is not the average
   trajectory of reviewed albums, and the sample over-represents albums with
   larger initial consumption.

**Verdict:** the revised question is answerable with important, stated limitations.
The conclusions cannot be read as applying to all reviewed albums, and the "era"
coefficient should be described as a period/depth regime difference, not as a pure
depth effect.

---

## 2. Scope, approved inputs, and blinding statement

**Approved inputs actually used:**

- `data/derived/analysis_panel.csv` — 8,936 rows, 1,293 entities, 1,164 pages.
- `data/derived/mediatraffic_clean.csv` — 32,840 rows, 1,194 pages, 2004w1–2026w46.

No other dataset was read. The precomputed chronology columns in the panel
(`chart_week_index`, `review_week_index`, `review_week_date`, `week0_rule`,
`relative_week`, `days_since_review`) were **not** used. Chronology was rebuilt from
`(year, week)`.

**Blinding:** I read only `verification/verification-protocol.md`,
`verification/verification-spec.md`, the two approved CSVs above, and files I
created. I did not read `src/`, `results/`, `notes/`, `plan.md`, `mistakes.md`, or
any prohibited derived sample, and I did not search for original estimates, sample
sizes, or conclusions. The harness cannot technically enforce this restriction;
compliance was by instruction. No original findings were exposed during Phase A.

**No causal claims.** All results are conditional associations.

---

## 3. Environment, seeds, and reproduction

| Item | Value |
|---|---|
| OS | Windows 11 (10.0.26300) |
| Python | 3.14.6 (Anaconda) |
| pandas | 3.0.3 |
| numpy | 2.4.6 |
| scipy | 1.18.0 |
| statsmodels | 0.14.6 |
| Seed | 20261201 recorded in `vlib.py`; no stochastic estimation step is used |

Reproduction:

```
C:\Users\huber\anaconda3\python.exe verification\independent\run_all.py
C:\Users\huber\anaconda3\python.exe verification\independent\hash_outputs.py verification\independent\hashes_run1.txt
```

The full pipeline was run twice from scratch. All 26 generated output files were
byte-identical across the two runs (`hashes_run1.txt` vs `hashes_run2.txt`).
LOWESS is deterministic given the data and `frac=2/3, it=3`.

---

## 4. Chronology validation and page-sequence audit

Source: `v02_chronology.py` → `02_chronology.txt`, `02_page_table.csv`;
`v03_consistency.py` → `03_consistency.txt`.

**Page table.** 1,194 unique `(year, week)` pages, 2004w1 to 2026w46. `(year, week)`
is unique; each page has exactly one recorded date; every page has ranks 1..depth
with no duplicate ranks. Weeks run 1..52 or 1..53 within each year with no internal
gaps; year transitions always go from week 52/53 to week 1.

**Chart depth.** Three regimes, exactly:

| Pages | Depth |
|---|---:|
| 2004w1 – 2016w24 | 40 |
| 2016w25 – 2024w13 | 10 |
| 2024w14 – 2026w46 | 20 |

No page has a depth outside {10, 20, 40}.

**Recorded dates.** All 1,194 dates parse. 1,187 are Saturdays; 7 are not, and all
7 are year-end pages whose recorded date carries the **wrong year** (same month and
day, one year earlier). These 7 pages break monotonicity and 7-day spacing:

| page_seq | year | week | recorded date | reconstructed date |
|---:|---:|---:|---|---|
| 53 | 2004 | 53 | 2004-01-01 | 2005-01-01 |
| 262 | 2008 | 53 | 2008-01-03 | 2009-01-03 |
| 314 | 2009 | 52 | 2009-01-02 | 2010-01-02 |
| 366 | 2010 | 52 | 2010-01-01 | 2011-01-01 |
| 627 | 2015 | 53 | 2015-01-02 | 2016-01-02 |
| 888 | 2020 | 53 | 2020-01-02 | 2021-01-02 |
| 940 | 2021 | 52 | 2021-01-01 | 2022-01-01 |

**Rule used.** Anchor at page_seq 2 (recorded 2004-01-10, which is consistent with
its neighbours) and build a 7-day grid over page_seq. A page's true date is its
recorded date when it lies on the grid, and the grid date otherwise. Only the 7
pages above were reconstructed. After reconstruction, all 1,194 pages are strictly
increasing and exactly 7 days apart.

The 58 pages where ISO year/week differs from the chart year/week are **not** errors:
they follow from the chart year being 52/53 weeks long and starting in early
January. Page order, not ISO labels, defines consecutiveness.

**Consequence of the correction.** One album's pre-entry classification changes:
Paul McCartney, *McCartney III*, reviewed 2020-12-23, entered on page_seq 888
(2020w53). With the recorded date (2020-01-02) it would be classified as reviewed
after entry; with the reconstructed date (2021-01-02) it is pre-entry. It has only
one chart week, so it enters the survival cohort (as a non-event at all horizons)
but not the retention samples (`10_checks.txt`).

**Panel–page consistency.** Every one of the 8,936 panel rows matches a cleaned
chart row on normalized artist/album, year and week, with identical rank and
identical weekly units. For the 1,293 matched entities, every chart appearance is
present in the panel: 8,936 panel entity-page pairs and 8,936 chart entity-page
pairs, with 0 missing and 0 extra. Absence from the panel is therefore a genuine
absence from the published page, which validates using panel absence as a chart
exit. Thirty chart pages have no matched album at all; this does not affect the
survival definition because the panel is complete for matched entities.

**Units.** 1,065 panel rows (105 pages, all in 2004–2005) have no published units
(`units_status = not_in_source`). All other rows are reported. There are no zero
or negative units anywhere in the panel.

**Scores.** All ratings lie on the 0.1 grid; none fall strictly between 5.7 and 5.8.
The existing `score_category` column matches the fixed cutoffs exactly (0
mismatches): low ≤ 5.7, medium 5.8–7.7, high > 7.7. Boundary values 5.7 and 7.7 are
confirmed as low and medium respectively (`10_checks.txt`).

---

## 5. Sample construction funnels

Source: `v04_samples.py` → `04_samples.txt`.

### 5.1 Four-week retention sample

| Step | Remaining | Excluded | Reason |
|---|---:|---:|---|
| 0. Matched entities | 1,293 | — | — |
| 1. Entry-week units present | 1,181 | 112 | entry row has no published units (all 2004–2005 entries) |
| 2. ≥4 chart appearances | 405 | 776 | fewer than 4 appearances |
| 3. First 4 appearances consecutive | 370 | 35 | a gap in the first 4 appearances |
| 4. Positive units in all 4 weeks | 370 | 0 | none missing or non-positive |
| 5. Review strictly before true entry date | 338 | 32 | review on or after entry |

**Final: 338 albums, 1,352 album-weeks.** Era: top40 253, top10 85, top20 0.
Score groups: medium 169, high 87, low 82. Flags retained: `week2_jump_ge2x` 13,
`partial_baseline` 1, `rebound_gt50` 15, any flag 16.

### 5.2 Two-week retention sample

| Step | Remaining | Excluded | Reason |
|---|---:|---:|---|
| 0. Matched entities | 1,293 | — | — |
| 1. Entry-week units present | 1,181 | 112 | no entry-week units |
| 2. ≥2 chart appearances | 689 | 492 | fewer than 2 appearances |
| 3. First 2 appearances consecutive | 665 | 24 | a gap between the first 2 |
| 4. Positive units in both weeks | 665 | 0 | none missing or non-positive |
| 5. Review strictly before true entry date | 601 | 64 | review on or after entry |

**Final: 601 albums, 1,202 album-weeks.** Era: top40 441, top10 159, top20 1.
The single top20 album is Djo, *Decide* (rating 6.8); it is flagged and excluded
from the two-week comparison model A (section 10.1), with an alternative-coding
sensitivity reported there.

### 5.3 Chart-survival cohort

| Step | Remaining | Excluded | Reason |
|---|---:|---:|---|
| 0. Matched entities | 1,293 | — | — |
| 1. Review strictly before true entry date | 1,166 | 127 | review on or after entry |
| 2. `weeks_on_chart == 1` at entry | 1,159 | 7 | partial baseline |
| 3. top40 or top10 only | 1,156 | 3 | top20 entries, descriptive only |

Equivalence check: entries with `weeks_on_chart == 1` = 1,159 and non-partial-baseline
entries = 1,159, so the filter is exact (`04_samples.txt`).

**Outcomes (regression sample):**

| Horizon | N | Events | Non-events | Right-censored |
|---|---:|---:|---:|---:|
| Week 2 | 1,156 | 661 | 495 | 0 |
| Week 3 | 1,156 | 480 | 676 | 0 |
| Week 4 | 1,156 | 382 | 774 | 0 |

No window is right-censored: the last page is page_seq 1,194 (2026w46) and no
entry is close enough to the end to require censoring. Absence from a published
page is coded as an exit, not as missing data, and no zero consumption is
substituted.

Top20 outcomes (descriptive only, excluded from the logits): week 2, 1 event and 2
non-events; week 3, 0 and 3; week 4, 0 and 3.

---

## 6. Descriptive summaries

Source: `v05_descriptives.py` → `05_descriptives.txt`, `05_trajectories.csv`;
`v05b_outliers.py` → `05b_outliers.txt`.

**Retention index (four-week sample, n=338):**

| Week | Mean | Median | SD | SE |
|---:|---:|---:|---:|---:|
| 1 | 100.0 | 100.0 | 0.0 | 0.0 |
| 2 | 88.9 | 45.0 | 277.3 | 15.1 |
| 3 | 52.6 | 32.6 | 104.3 | 5.7 |
| 4 | 41.5 | 26.8 | 73.4 | 4.0 |

The means are dominated by a small number of very large week-2 jumps: the 99th
percentile of the week-2 index is 1,323.8 and the maximum is 3,696.7. Thirteen
albums have a week-2 index of at least 200 (3.4× to 37× the entry week); they are
release-timing artifacts (a partial first week followed by a full week). The
primary sample keeps them by specification; section 10.3 reports the approved
sensitivity that excludes them.

**Week-4 log change by score group (unadjusted):**

| Group | n | Mean ln(S₄/S₁) | SD | Median |
|---|---:|---:|---:|---:|
| high | 87 | −1.418 | 0.470 | −1.414 |
| medium | 169 | −1.180 | 0.649 | −1.255 |
| low | 82 | −1.149 | 0.800 | −1.288 |

**Unadjusted associations (descriptive only):** Pearson r(score, week-4 log change)
= −0.086; Spearman ρ = −0.062; n = 338. The LOWESS curve (frac 2/3, it 3) is
non-monotonic: it falls slightly from rating 1 to 4, rises to a maximum near rating
7, then falls to its lowest value near rating 10. These are unadjusted descriptions,
not inferential targets.

**Selection.** The four-week sample has mean rating 6.723 (SD 1.613), mean entry
units 354k, and a week-2-jump share of 3.8%. The two-week sample has mean rating
6.640, mean entry units 251k, and a jump share of 2.2%. The survival sample has
mean rating 6.635, mean entry units 171k, and a jump share of 1.1%
(`10_checks.txt`). The retention sample is a selected subset with larger initial
consumption.

---

## 7. Primary continuous-score model

Source: `v06_models.py` → `06_primary.txt`, `06_primary_coefs.csv`,
`06_primary_summary.json`.

**Estimand.** βₖ is the difference in log consumption at week k relative to week 1
associated with a one-point higher review score, holding the album's initial
consumption and era-specific trajectory constant. It is a conditional association
among four-week chart survivors, not a causal effect of the review.

**Specification.** OLS with album fixed effects (within transformation), categorical
week terms (weeks 2–4 vs week 1), score×week, era×week (top10 vs top40),
ln S₁×week. N = 1,352; G = 338 albums; within parameters = 12. Album-clustered CR1
covariance; t(G−1) = t(337) inference.

| Term | Estimate | SE | t | p | 95% CI |
|---|---:|---:|---:|---:|---|
| score × week 2 | −0.05332 | 0.02134 | −2.499 | 0.0129 | [−0.09529, −0.01135] |
| score × week 3 | −0.05092 | 0.01988 | −2.561 | 0.0109 | [−0.09002, −0.01182] |
| score × week 4 | −0.03964 | 0.01959 | −2.023 | 0.0439 | [−0.07818, −0.00109] |
| era × week 2 | 0.06309 | 0.04924 | 1.281 | 0.201 | [−0.03377, 0.15995] |
| era × week 3 | 0.14460 | 0.05529 | 2.615 | 0.0093 | [0.03585, 0.25335] |
| era × week 4 | 0.20871 | 0.06170 | 3.383 | 0.0008 | [0.08735, 0.33007] |
| ln S₁ × week 2 | −0.41507 | 0.08185 | −5.071 | <0.0001 | [−0.57608, −0.25406] |
| ln S₁ × week 3 | −0.43389 | 0.06984 | −6.213 | <0.0001 | [−0.57126, −0.29651] |
| ln S₁ × week 4 | −0.44639 | 0.07000 | −6.377 | <0.0001 | [−0.58408, −0.30870] |

**Joint tests (same cluster-robust covariance):**

| Block | χ² | df | p (χ²) | F | p (F) |
|---|---:|---:|---:|---:|---:|
| score × week | 7.5017 | 3 | 0.0575 | 2.5006 | 0.0594 |
| era × week | 15.8100 | 3 | 0.0012 | 5.2700 | 0.0015 |
| ln S₁ × week | 50.4991 | 3 | <0.0001 | 16.8330 | <0.0001 |

**Magnitude.** A one-point higher score is associated with a 3.9% lower week-4
consumption relative to week 1 (100·(exp(−0.0396)−1) = −3.88%). A one-SD higher
score (1.61 points) is associated with about 6.2% lower week-4 relative consumption.
These are small associations.

**Fit** (definitions stated; `06_primary.txt`):

- Relative-units R², computed as specified — OLS of ln(Sᵢₜ/Sᵢ₁) on the week and
  interaction terms without album dummies: **0.5695**.
- Relative-units RMSE (same regression, √(SSR/N)): **0.4822**.
- Demeaned within R² (a separate statistic, not the project's label): **0.7765**.
- AIC = N ln(SSR/N) + 2K, K = 350: **−2906.22**.
- Residual σ = √(SSR/(N−K)): **0.3061**.

Note: the specified relative-units regression reproduces the within interaction
coefficients to 3.2×10⁻¹¹; its R² is the fit of the same trajectory on the relative
scale, not the demeaned within R². The two are different objects, as the
specification warns.

**Linear-trend comparison** (not primary): score × trend = −0.01165, SE 0.00593,
p = 0.0504, 95% CI [−0.02332, 0.00002]; relative-units R² = 0.4076.

**Association, not causation.** Among four-week chart survivors, higher-rated albums
decline somewhat faster in relative consumption. This is an association; review
scores are not randomly assigned.

---

## 8. Categorical-score model

Source: `v07_categorical.py` → `07_categorical.txt`, `07_categorical_coefs.csv`,
`07_contrasts.csv`.

Same sample, week structure, era and initial-consumption controls, and album fixed
effects as the primary model. Low (≤5.7) and high (>7.7) indicators; medium
(5.8–7.7) is the reference group. N = 1,352; G = 338; within parameters = 15;
CR1 factor 1.3564; t(337).

**Week-4 contrasts (the headline week):**

| Contrast | Estimate | SE | p | 95% CI | Proportional change |
|---|---:|---:|---:|---|---:|
| low − medium | 0.06349 | 0.09689 | 0.513 | [−0.12709, 0.25408] | +6.6% [−11.9%, +28.9%] |
| high − medium | −0.15825 | 0.07619 | 0.0385 | [−0.30812, −0.00839] | −14.6% [−26.5%, −0.8%] |
| high − low | −0.22175 | 0.09445 | 0.0195 | [−0.40754, −0.03596] | −19.9% [−33.5%, −3.5%] |
| curvature (low + high) | −0.09476 | 0.14650 | 0.518 | [−0.38294, 0.19342] | −9.0% [−31.8%, +21.3%] |

**Weeks 2 and 3 (high − medium):** week 2 −0.12359 (SE 0.06879, p = 0.0733);
week 3 −0.17941 (SE 0.07086, p = 0.0118). Low − medium is positive but
insignificant at every week (week 2 p = 0.175; week 3 p = 0.380).

**Joint tests:**

| Test | χ² | df | p |
|---|---:|---:|---:|
| All score-category × week terms | 13.1689 | 6 | 0.0404 |
| Linear component (high − low) across weeks | 8.6926 | 3 | 0.0337 |
| Curvature (low + high) across weeks | 4.2451 | 3 | 0.2362 |
| Score categories, week 2 | 8.4282 | 2 | 0.0148 |
| Score categories, week 3 | 10.8526 | 2 | 0.0044 |
| Score categories, week 4 | 7.1997 | 2 | 0.0273 |

**Pattern.** At every week the point-estimate ordering is low > medium > high, i.e.
**monotonic decreasing with score**, not U-shaped. The curvature contrast is small
and statistically indistinguishable from zero at every week (all p > 0.5), so the
publicity-style U-shape (H2) is not supported. The low-versus-medium difference is
not distinguishable from zero; the significant contrast is high versus low/medium.
This classification uses point estimates only; the inference comes from the
contrasts and joint tests above.

**Fit:** relative-units R² 0.5729; RMSE 0.4803; demeaned within R² 0.7783;
AIC −2910.93. The categorical model fits marginally better than the continuous one
(ΔAIC ≈ 4.7), but the difference is small and AIC is not the model-selection
criterion; the continuous score remains the primary regressor.

**Tests examined:** 12 contrast tests and 7 joint tests in this section; no
multiplicity adjustment (per specification).

---

## 9. Chart-survival models

Source: `v08_survival.py` → `08_survival.txt`, `08_survival.csv`.

**Estimand.** Association between review score and the odds of remaining on the
published chart through week h, among pre-entry new entries at the published chart
depth (top40/top10). No initial-consumption or entry-rank controls (deliberate
restriction). Maximum likelihood; normal-approximation Wald intervals; no cluster
correction (no cluster-robust convention is specified for these models).

**Continuous specification — odds ratios per one-point score:**

| Horizon | N | Events | OR (score) | 95% CI | p | OR (top10 vs top40) | 95% CI | p | McFadden R² |
|---|---:|---:|---:|---|---:|---:|---|---:|---:|
| Week 2 | 1,156 | 661 | 0.9844 | [0.9100, 1.0648] | 0.694 | 0.3924 | [0.3052, 0.5046] | <0.0001 | 0.0345 |
| Week 3 | 1,156 | 480 | 0.9939 | [0.9199, 1.0738] | 0.876 | 0.4234 | [0.3251, 0.5514] | <0.0001 | 0.0273 |
| Week 4 | 1,156 | 382 | 1.0248 | [0.9455, 1.1108] | 0.551 | 0.4650 | [0.3510, 0.6162] | <0.0001 | 0.0209 |

**Categorical specification:** all score terms are far from significance (joint
χ²(2) p = 0.994 at week 2, 0.954 at week 3, 0.771 at week 4). Era remains strong
(OR ≈ 0.39–0.47 for top10 vs top40).

**Interpretation.** There is no detectable association between review score and
whether an album remains on the chart at weeks 2, 3 or 4. The era/depth regime is
strongly associated with survival: top10 entries are much less likely to remain
listed than top40 entries. This is expected mechanically, because the top10 chart
is shallower; it is also a period difference (section 12).

**Convergence and separation.** All six models converged (4–5 Newton iterations,
maximum gradient < 2×10⁻¹³). Fitted probabilities lie within [0.20, 0.68]; no
fitted value is within 10⁻⁶ of 0 or 1. The six score×era cells all contain both
events and non-events. No separation or quasi-separation was detected.

**Predicted week-4 survival** (descriptive, fitted model): top40 0.3675 at rating
4 rising to 0.4023 at rating 10; top10 0.2127 rising to 0.2384. The score gradient
is small.

**Sensitivity (continuous specification):**

| Horizon | Check | N | Events | OR | 95% CI | p |
|---|---|---:|---:|---:|---|---:|
| 2 | baseline | 1,156 | 661 | 0.9844 | [0.9100, 1.0648] | 0.694 |
| 2 | exclude depth-change windows (2) | 1,154 | 660 | 0.9836 | [0.9092, 1.0640] | 0.680 |
| 2 | exclude gap > 365 days (5) | 1,151 | 659 | 0.9862 | [0.9116, 1.0669] | 0.729 |
| 2 | exclude 2004 entries (37) | 1,119 | 634 | 0.9823 | [0.9066, 1.0644] | 0.664 |
| 3 | baseline | 1,156 | 480 | 0.9939 | [0.9199, 1.0738] | 0.876 |
| 3 | exclude depth-change windows (4) | 1,152 | 480 | 0.9934 | [0.9195, 1.0733] | 0.867 |
| 3 | exclude gap > 365 days (5) | 1,151 | 478 | 0.9942 | [0.9201, 1.0743] | 0.883 |
| 3 | exclude 2004 entries (37) | 1,119 | 458 | 0.9951 | [0.9193, 1.0772] | 0.903 |
| 4 | baseline | 1,156 | 382 | 1.0248 | [0.9455, 1.1108] | 0.551 |
| 4 | exclude depth-change windows (7) | 1,149 | 381 | 1.0222 | [0.9431, 1.1079] | 0.593 |
| 4 | exclude gap > 365 days (5) | 1,151 | 381 | 1.0280 | [0.9483, 1.1144] | 0.503 |
| 4 | exclude 2004 entries (37) | 1,119 | 364 | 1.0256 | [0.9442, 1.1141] | 0.549 |

The score odds ratio is stable near 1 in every check. None of the sensitivity
checks changes the conclusion.

---

## 10. Approved robustness specifications

Source: `v09_robustness.py` → `09_robustness.txt`, `09_robustness.csv`;
influence from `v06_models.py` → `06_influence.csv`.

### 10.1 Two-week A/B/C

| Model | Sample | N | G | β₂ | SE | p | 95% CI | Within R² |
|---|---|---:|---:|---:|---:|---:|---|---:|
| A | two-week sample, weeks 1–2 | 1,200 | 600 | −0.03344 | 0.01732 | 0.0540 | [−0.06746, 0.00057] | 0.685 |
| B | four-week sample, weeks 1–2 | 676 | 338 | −0.05332 | 0.02612 | 0.0420 | [−0.10470, −0.00193] | 0.642 |
| C | four-week sample, weeks 1–4 | 1,352 | 338 | −0.05332 | 0.02134 | 0.0129 | [−0.09529, −0.01135] | 0.776 |

**B vs C identity:** β₂(B) = β₂(C) = −0.053316433388 to an absolute difference of
3.4×10⁻¹⁴. The week-2 point estimate is algebraically identical; only precision
changes (SE ratio B/C = 1.224). This confirms the specification's expectation
rather than assuming it.

**A vs B:** restricting to four-week survivors makes the week-2 score association
more negative (from −0.0334 to −0.0533, a difference of 0.0199). This is a selection
effect: four-week survivors are not representative of the two-week population.

**Top20 handling:** the single top20 album (Djo, *Decide*) is excluded from A.
Coding it as top10 or as top40 gives β₂ = −0.03338, SE 0.01732, p = 0.054 in both
cases, so the exclusion does not drive the result.

### 10.2 Top40-only specification

N = 1,012; G = 253; within parameters = 9; CR1 factor 1.3533; t(252).

| Term | Estimate | SE | p | 95% CI |
|---|---:|---:|---:|---|
| score × week 2 | −0.06603 | 0.02502 | 0.0088 | [−0.11531, −0.01674] |
| score × week 3 | −0.06390 | 0.02306 | 0.0060 | [−0.10932, −0.01848] |
| score × week 4 | −0.05019 | 0.02244 | 0.0262 | [−0.09438, −0.00601] |

Joint score × week: χ²(3) = 6.9577, p = 0.0733. Within R² = 0.7400. The top40-only
estimates are slightly larger in magnitude than the full-sample estimates; the
direction and approximate size are unchanged.

### 10.3 Excluding `week2_jump_ge2x`

13 albums (52 rows) dropped; N = 1,300; G = 325; within parameters = 12.

| Term | Estimate | SE | p | 95% CI |
|---|---:|---:|---:|---|
| score × week 2 | −0.02404 | 0.01164 | 0.0397 | [−0.04693, −0.00115] |
| score × week 3 | −0.02768 | 0.01460 | 0.0589 | [−0.05640, 0.00105] |
| score × week 4 | −0.01835 | 0.01591 | 0.2496 | [−0.04965, 0.01295] |

Joint score × week: χ²(3) = 3.0530, p = 0.3835. Within R² = 0.8791.

**This is the most important robustness result.** Excluding the 13 albums with
implausible week-2 jumps halves the week-4 coefficient (from −0.0396 to −0.0184)
and makes it statistically indistinguishable from zero (p = 0.250). The week-2
association remains nominally significant (p = 0.040) but is also halved. The
week-4 association is therefore not robust to this approved exclusion. The
direction remains negative, but the magnitude and the evidence are materially
weaker.

### 10.4 Album-level four-week retention

OLS of ln(Sᵢ₄/Sᵢ₁) on score, ln S₁ and era; HC1 standard errors; t(n−4); n = 338,
residual df = 334.

| Term | Estimate | SE (HC1) | t | p | 95% CI |
|---|---:|---:|---:|---:|---|
| constant | 4.53200 | 0.79597 | 5.694 | <0.0001 | [2.96626, 6.09774] |
| rating | −0.03964 | 0.01695 | −2.338 | 0.0200 | [−0.07298, −0.00629] |
| ln S₁ | −0.44639 | 0.06056 | −7.372 | <0.0001 | [−0.56551, −0.32727] |
| top10 | 0.20871 | 0.05337 | 3.911 | 0.0001 | [0.10372, 0.31369] |

R² = 0.2848; residual df = 334.

**Algebraic identity:** the album-level rating coefficient equals the panel week-4
coefficient exactly (−0.039635225615; absolute difference 1.3×10⁻¹³). This confirms
that the album-level regression is the panel week-4 equation with a different
standard-error convention. It is not independent evidence.

### 10.5 Influence on β₄

Refitting the primary model with one album excluded at a time (338 refits, each
removing that album's fixed effect):

- Full-sample β₄ = −0.039635.
- Largest absolute change: 0.005176 (13.1% of β₄), from U2, *No Line On The Horizon*.
- No single album flips the sign of β₄.
- The largest single album accounts for 2.7% of the total absolute change across
  all albums.

The week-4 estimate is not driven by one observation, but the largest influence is
a week-2-jump album, consistent with the fragility in section 10.3.

---

## 11. Implementation checks and diagnostics

Source: `06_primary.txt`, `07_categorical.txt`, `08_survival.txt`, `10_checks.txt`.

| Check | Result |
|---|---|
| Within design rank (continuous) | 12 / 12 (full rank) |
| Within design rank (categorical) | 15 / 15 (full rank) |
| Full-dummy design rank | 350 / 350 |
| Album FE absorb score, era, ln S₁ main effects | Within-transformed values exactly 0 |
| Reference week | Week 1 |
| Reference era | top40 |
| Reference score group | medium |
| Cluster-robust covariance | Album clusters; CR1 factor as reported |
| Degrees of freedom | t(G−1); G = 338 (or model-specific) |
| Centering invariance | 9 interaction coefficients change by ≤2.4×10⁻¹² |
| Relative-units R² definition | Computed as specified; reproduces within coefficients to 3.2×10⁻¹¹ |
| Joint Wald covariance | Same cluster-robust covariance as coefficient tables |
| Influence | Album-level refits with the album's FE removed |
| Logistic convergence | All models converged |
| Separation | None detected; fitted probabilities in [0.20, 0.68] |
| Survival absence = exit | Confirmed by direct recount (0 mismatches) |
| Right-censoring | 0 at all horizons, flagged not failed |
| Zero substitution | None; no zero or missing units in analysis samples |
| Fixed score cutoffs | Verified, including boundaries 5.7 and 7.7 |

**Design conditioning.** The uncentered within design has a maximum VIF of 411.5
(the week dummies, nearly collinear with the ln S₁×week terms) and a maximum
within-regressor correlation of 0.9979 (week 3 with ln S₁×week 3). The normalized
condition number is 83.1. After centering score and ln S₁ — which leaves the
interaction coefficients unchanged — the maximum VIF is 2.17. The near-collinearity
is a parameterization artifact of interacting a variable with a large mean with
week dummies; it inflates the week main-effect standard errors but does not prevent
identification of the score interactions. Centered week main effects are the
interpretable average log changes at the means: week 2 −0.705, week 3 −1.060,
week 4 −1.286.

**CR1 degrees-of-freedom convention.** The specification says K is "the number of
estimated parameters". The model contains G album intercepts, so the literal
reading is K = G + p; the within-only reading is K = p. The point estimates are
unaffected, but inference is not:

| Term | Estimate | SE (K = G+p) | p | SE (K = p) | p |
|---|---:|---:|---:|---:|---:|
| score × week 2 | −0.05332 | 0.02134 | 0.0129 | 0.01845 | 0.0041 |
| score × week 3 | −0.05092 | 0.01988 | 0.0109 | 0.01719 | 0.0033 |
| score × week 4 | −0.03964 | 0.01959 | 0.0439 | 0.01694 | 0.0199 |
| joint score × week | — | — | 0.0575 | — | 0.0183 |

The joint test crosses 0.05 depending on the convention. Two pieces of evidence
favor K = p: (i) the K = G + p correction does not vanish as G grows with T fixed —
it tends to 2 when T = 2 and 4/3 when T = 4 — so it is not a consistent finite-sample
adjustment; (ii) the album-level HC1 regression, which the specification itself
describes as the same week-4 equation, gives SE 0.01695 and p = 0.0200, matching
K = p. I report both and recommend K = p, but the decision is the researcher's
(this is recorded as a decision needed, section 12).

---

## 12. Ambiguities, blockers, deviations, and limitations

**Decisions needed from the researcher**

1. **CR1 degrees-of-freedom convention (material).** Literal K = G + p vs
   within-only K = p. Point estimates are identical; the joint score×week test
   moves from p = 0.058 to p = 0.018, and β₄ from p = 0.044 to p = 0.020. I report
   both throughout. I recommend K = p for the reasons in section 11.

**Ambiguities resolved without changing a headline estimate**

2. **Top20 in the two-week sample.** One album (Djo, *Decide*) enters at depth 20.
   The binary era control cannot represent it, so it is excluded from model A and
   flagged. Coding it either way changes β₂ by 0.00006 and leaves p = 0.054. The
   four-week sample contains no top20 entries.
3. **Relative-units R².** Computed exactly as specified (OLS of ln(Sᵢₜ/Sᵢ₁) on the
   week and interaction terms without album dummies). It equals 0.5695; the
   demeaned within R² is 0.7765 and is labeled separately.
4. **`week2_jump_ge2x` definition.** Computed on the second appearance. In the
   four-week sample the first four appearances are consecutive, so this is the
   consecutive week 2.

**Deviations**

- Model A excludes the single top20 album (documented, with sensitivity).
- No other deviations from the specification.

**Limitations of the verification**

- The review–album matching and the source unit figures cannot be verified from
  the approved inputs. I verified only that the panel is an exact, complete subset
  of the cleaned chart pages (rank and units agree on every row; no matched-entity
  chart appearance is missing).
- The original feasibility counts and data-quality decisions were not read
  (blinding), so the Stage 0 memo rests on my own reconstruction.
- The era indicator is collinear with calendar period by construction. "Era"
  differences are also period differences; the model cannot separate them.
- The 2004–2005 unit gap removes 112 entities from retention. The retention
  results apply to 2006–2023 entries only.
- Thirty chart pages have no matched album. This does not affect the survival
  outcomes because the panel is complete for matched entities and absence is
  defined on the panel.
- The review data end in 2023-07, so entries after that are sparse (2 in 2025, 1
  in 2026).

**Materiality assessment (Phase A, without comparison to original findings)**

- The **sign and approximate magnitude** of the week-4 score association are stable
  across the continuous, categorical (high vs medium), top40-only and album-level
  specifications, and across both K conventions.
- The **statistical strength** of the week-4 association is not stable: it depends
  on the K convention and, more importantly, on whether the 13 week-2-jump albums
  are included. Excluding them halves the coefficient and makes it insignificant.
- The **survival** results show no score association at any horizon under any
  approved check; this is a consistent null, not a fragile one.
- The **curvature/U-shape** hypothesis is not supported: the curvature contrast is
  small and insignificant at every week under both K conventions.

**Number of tests.** Approximately 65 inferential tests are reported across the
primary, categorical, survival, sensitivity and robustness sections. No
multiplicity adjustment is approved or applied. Individual 5% significance
statements should be read with that in mind.

---

## 13. File manifest

**Code** (`verification/independent/`):

| File | Purpose |
|---|---|
| `vlib.py` | Shared loaders, page table, CR1 OLS, Wald tests |
| `v01_audit.py` | Read-only audit of the two approved inputs |
| `v02_chronology.py` | Page table, chronology validation, date reconstruction |
| `v03_consistency.py` | Panel vs chart-page consistency and completeness |
| `v04_samples.py` | Retention samples, survival cohort, data-quality flags |
| `v05_descriptives.py` | Descriptive trajectories and correlations |
| `v05b_outliers.py` | Inspection of extreme retention observations |
| `v06_models.py` | Primary continuous model, linear trend, diagnostics, influence |
| `v07_categorical.py` | Categorical model, contrasts, joint tests, patterns |
| `v08_survival.py` | Chart-survival logits, diagnostics, sensitivity |
| `v09_robustness.py` | A/B/C, top40-only, week2-jump exclusion, album-level |
| `v10_checks.py` | Final consistency, selection, K-convention table |
| `v11_feasibility.py` | Stage 0 feasibility counts |
| `run_all.py` | Runs the full pipeline in order |
| `hash_outputs.py` | SHA-256 of generated outputs |

**Generated outputs** (`verification/independent/outputs/`): 26 files —
`01_input_audit.txt`, `02_chronology.txt`, `02_page_table.csv`,
`03_consistency.txt`, `04_samples.txt`, `05_descriptives.txt`,
`05_trajectories.csv`, `05b_outliers.txt`, `06_primary.txt`,
`06_primary_coefs.csv`, `06_linear_trend_coefs.csv`, `06_primary_summary.json`,
`06_influence.csv`, `07_categorical.txt`, `07_categorical_coefs.csv`,
`07_contrasts.csv`, `08_survival.txt`, `08_survival.csv`, `09_robustness.txt`,
`09_robustness.csv`, `10_checks.txt`, `11_feasibility.txt`, `entity_master.csv`,
`retention4_week.csv`, `retention2_week.csv`, `survival_cohort.csv`.

**Reproducibility records:** `hashes_run1.txt`, `hashes_run2.txt` (byte-identical).

**This report:** `verification/reports/phase-a.md`.

---

*End of Phase A. Phase B has not begun. No original findings were read or used.*
