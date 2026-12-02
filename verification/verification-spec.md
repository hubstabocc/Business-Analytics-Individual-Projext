# Verification specification — Phase A (blinded)

**Status:** prepared 2026-12-01. This is the authoritative Phase A specification
for independent numerical replication. It describes **what** to estimate and
which definitions to use. It deliberately does not describe how the original code
implemented the analysis.

**Blinding:** this document intentionally omits original regression estimates,
p-values, observed sample sizes, data-quality counts, chronology findings, and
empirical conclusions. Phase A must not read the original scripts, results,
milestone notes, study summary, `plan.md`, `mistakes.md`, or the original derived
analytical samples. The approved inputs are listed in section 3.

**Companion document:** `verification/verification-protocol.md` governs the
process. If this specification is ambiguous in a way that could change a headline
estimate, stop and ask the researcher; do not invent a definition.

---

## 1. Research question and hypotheses

### 1.1 Revised research question

Are Pitchfork review scores associated with differences in albums' commercial
consumption trajectories during their first four consecutive weeks on the Media
Traffic chart, accounting for initial consumption and calendar-period differences?

Two features are of particular interest:

- whether higher-rated albums decline more slowly;
- whether unusually positive or unusually negative reviews are associated with
  different trajectories from moderate reviews.

The analysis estimates **statistical associations, not causal effects of
reviews**. Review scores are not randomly assigned, and initial consumption is
measured after the review.

### 1.2 Hypotheses

- **H0 — No association:** review scores are not systematically associated with
  commercial retention trajectories.
- **H1 — Quality signalling:** higher scores are associated with better retention
  or slower decline.
- **H2 — Nonlinear / publicity-style pattern:** both unusually low and unusually
  high scores are associated with better retention than moderate scores.

H1 is examined with the continuous score. H2 is examined through the categorical
score specification and the approved contrasts. A U-shaped relationship would be
consistent with a publicity-style interpretation but would not prove that reviews
caused additional attention or consumption.

### 1.3 Scope

The retention results apply to **four-week chart survivors** in the approved
sample, not to all reviewed albums. The chart-survival results apply to the
pre-entry cohort at the published chart depth. These scope restrictions must
travel with every headline result.

---

## 2. The feasibility-driven pivot

The original design compared commercial performance before and after review
publication. Media Traffic observes an album only while it is charting, and most
matched reviews precede the album's first chart week. A balanced before/after
window would therefore have selected a small, non-representative group of albums
that were already charting when reviewed. The project abandoned that design
because the usable pre-review observations were insufficient.

The revised design studies **commercial retention after initial chart entry**.
Review publication dates remain essential: they define the eligible cohort, which
is the set of reviews published strictly before the album first charts. The pivot
is a response to the data structure, not a new research question about a different
phenomenon.

Stage 0 of the verification protocol asks whether this pivot was logically
defensible and whether the revised question is answerable within its restricted
population.

---

## 3. Approved Phase A inputs

Use only these datasets for Phase A:

| Path | Role |
|---|---|
| `data/derived/analysis_panel.csv` | Merged matched review–album–chart-week panel. Use for entity keys, review score, review date, chart year/week, rank, weeks on chart, new-entry flag, weekly units, and match provenance. |
| `data/derived/mediatraffic_clean.csv` | Cleaned Media Traffic chart pages. Use for the page sequence, chart depth, chronology validation, and entity-level chart presence. |

### 3.1 Columns to use

From `data/derived/analysis_panel.csv`:

- `mt_artist`, `mt_album` — matched Media Traffic entity key.
- `year`, `week` — original chart page identifiers.
- `chart_date` — recorded page date. Use only as a recorded value, not as the
  authoritative ordering.
- `rank` — published rank on the page.
- `weeks_on_chart` — source count of weeks on chart at that row.
- `is_new` — source new-entry indicator.
- `weekly_units` — estimated global consumption; numeric.
- `rating` — Pitchfork review score.
- `score_category` — existing category label; verify it against the fixed cutoffs
  in section 4.4.
- `reviewed` — review publication date.
- `match_rule`, `mt_flags`, `cleaning_flags` — provenance only; not analysis
  variables.

From `data/derived/mediatraffic_clean.csv`:

- `year`, `week`, `chart_date`, `rank` — page sequence and depth.
- `artist`, `album` — source entity strings.
- `weekly_units`, `weeks_on_chart`, `is_new` — chart outcomes and entry status.
- `flags`, `cleaning_flags` — provenance only.

### 3.2 Prohibited Phase A inputs

Do not read any of the following during Phase A:

- `src/**` — original analytical scripts.
- `results/**` — saved estimates, tables, figures, and reports.
- `notes/**` — milestone notes, including the study summary and all
  `retention-*`, `chart-survival`, `robustness`, and `merge-panel` notes.
- `plan.md` — the research plan contains original feasibility counts and sample
  descriptions.
- `mistakes.md` — contains original data-quality findings.
- `data/derived/retention_sample_week.csv`
- `data/derived/retention_album_summary.csv`
- `data/derived/retention_two_week_week.csv`
- `data/derived/retention_two_week_album.csv`
- `data/derived/chart_survival_cohort.csv`
- `data/derived/chart_survival_week3.csv`
- Any other derived analytical sample, saved estimate, or summary that embeds the
  original sample construction or findings.

`data/raw/` is read-only and is not approved for Phase A. If an earlier locally
available dataset is essential to resolving a material chronology issue, ask the
researcher for approval before reading it. Do not acquire new data.

### 3.3 Do not use precomputed chronology columns

`analysis_panel.csv` contains columns such as `chart_week_index`,
`review_week_index`, `review_week_date`, `week0_rule`, `relative_week`, and
`days_since_review`. These were derived using a particular date-based chronology.
Do not use them to order chart weeks, define entry, define consecutive weeks, or
compare review dates with entry dates. Reconstruct chronology from `(year, week)`
as specified in section 4.2.

---

## 4. Variables, definitions, and chronology

### 4.1 Entity and page keys

- **Entity:** a unique matched `(mt_artist, mt_album)` pair. One entity is one
  album. Do not merge different entities by title alone.
- **Page:** a unique `(year, week)` chart page. One page is one weekly chart.
- **Entry:** the earliest page, in page order, on which the entity appears.
- **Chart run:** the set of pages on which the entity appears. A gap followed by
  a later reappearance is a gap and re-entry, not a continuous run.

### 4.2 Chronology rules

1. Build a page table from `mediatraffic_clean.csv`: one row per `(year, week)`,
   with the recorded `chart_date`, the maximum published `rank` on the page
   (chart depth), and the page order by `year` then `week`.
2. Validate that `(year, week)` is unique, that the pages form a continuous weekly
   sequence with no missing weeks, and that the page order is strictly increasing.
   If validation fails, stop and report; do not splice or impute pages.
3. Validate that the recorded `chart_date` is strictly increasing in page order.
   If the recorded date is not monotonic, reconstruct the true date from the
   ordered page sequence (for example, from the adjacent pages' dates) and use the
   reconstructed date for review-versus-entry comparisons. Document the rule and
   every affected page. Do not use a recorded date that conflicts with page order.
4. Compare the review date with the **true date of the entry page**. The review
   must be strictly before entry; a review on the same date is not pre-entry.
5. Define consecutive chart weeks by a difference of exactly 1 in the page
   sequence, not by a difference in calendar days.
6. Do not use `chart_date` alone, `chart_week_index`, `relative_week`, or any other
   precomputed date-based index to order weeks or define entry.

### 4.3 Era definitions

Era is determined by the **published chart depth on the entry page**: the maximum
rank printed on that page.

| Entry-page depth | Era label |
|---:|---|
| 40 | top40 |
| 10 | top10 |
| 20 | top20 |

- **Retention models:** use a binary era indicator, top10 versus top40. If the
  reconstruction produces a top20 entry in a retention sample, do not silently
  collapse it into top10; flag it and ask the researcher.
- **Chart-survival models:** estimate only for top40 and top10 entries. Top20
  entries are excluded from the logistic regression sample by specification,
  because the approved era control is binary (top10 versus top40) and cannot
  represent a third depth. Report top20 outcomes descriptively and separately.
  If a top20 group turns out to be small or perfectly separated in a descriptive
  table, report that as a diagnostic; do not add a top20 regression term.
- Do not define era by a fixed calendar date when the observed page depth is
  available. If the observed depth and a calendar split disagree, the observed
  depth governs and the disagreement must be reported.

### 4.4 Score definitions

- `rating` is the numeric Pitchfork review score.
- Use the existing fixed cutoffs; do **not** recompute quantiles on the selected
  sample.

| Category | Rule |
|---|---|
| low | `rating <= 5.7` |
| medium | `5.8 <= rating <= 7.7` |
| high | `rating > 7.7` |

The boundary 5.7 belongs to low. The boundary 7.7 belongs to medium. If the data
contain values that are not on the one-decimal grid, or values strictly between
5.7 and 5.8, document them and ask before assigning a category. Do not silently
reassign boundary observations.

The `score_category` column may be used only after verifying that it matches these
rules exactly. If it does not, recompute the categories from `rating` and report
the discrepancy.

### 4.5 Consumption and retention

- `weekly_units` is estimated global consumption, not audited sales.
- `S_it` is the `weekly_units` value for album `i` in chart week `t`, where
  `t = 1` is the first observed chart week (entry).
- `S_i1` is the initial chart-week consumption.
- The normalized retention index is

  \[
  R_{it} = 100 \times \frac{S_{it}}{S_{i1}}.
  \]

- The log relative consumption is

  \[
  \ln(S_{it}/S_{i1}) = \ln S_{it} - \ln S_{i1}.
  \]

- Every album in the four-week sample starts at an index of 100 in week 1.
- Do not substitute zero for missing off-chart observations. An album that is not
  on a page is off the chart at the published depth, not a zero-consumption
  observation.

### 4.6 Data-quality flags

Define the following album-level flags from the approved inputs:

| Flag | Definition |
|---|---|
| `week2_jump_ge2x` | Week-2 `weekly_units` is at least twice week-1 `weekly_units` (equivalently, the week-2 retention index is at least 200). |
| `partial_baseline` | The entry row has `weeks_on_chart > 1`, so the first observed week is not the album's true first chart week. |
| `rebound_gt50` | At least one week-on-week increase in the retention index exceeds 50 index points. |
| `flag_any` | Any of the three flags above. |

The primary retention sample **keeps** all flagged albums. The only approved
exclusion of a flagged group is the `week2_jump_ge2x` robustness check in section
9.3; the other flags remain in that check. The survival risk set excludes
`partial_baseline` entries because survival from initial entry cannot be measured
for them.

Do not report the number of flagged albums as a specification input. Reconstruct
the flags independently and report your own counts in the Phase A report.

---

## 5. Sample construction

### 5.1 Primary four-week retention sample

Starting from the unique matched entities in `analysis_panel.csv`, apply these
filters in order. After each step, print the number of entities at risk, the
number excluded, the number remaining, and the reason.

1. **Matched entities.** One row per unique `(mt_artist, mt_album)` entity.
2. **Entry-week units present.** The first observed chart week must have a
   non-missing `weekly_units` value. The earliest chart period for which the
   source publishes no unit figures is excluded by this rule.
3. **At least four chart appearances.** The entity must have at least four rows in
   the panel.
4. **First four appearances consecutive.** The first four appearances must be four
   consecutive pages: the page-sequence difference between successive appearances
   is exactly 1.
5. **Positive units in all four weeks.** `weekly_units` must be present and
   strictly positive in each of the first four weeks.
6. **Review strictly before entry.** The review date must be strictly before the
   true date of the entry page.

No other exclusions are approved for the primary sample. In particular, do not
drop albums because of `week2_jump_ge2x`, `partial_baseline`, `rebound_gt50`, or
any other data-quality flag.

### 5.2 Two-week retention sample

Apply the same filters with a two-week horizon:

1. matched entities;
2. entry-week units present;
3. at least two chart appearances;
4. first two appearances consecutive;
5. positive units in both weeks;
6. review strictly before entry.

This sample is used for the approved two-week robustness comparisons. It is not a
replacement for the primary four-week sample.

### 5.3 Chart-survival cohort and risk set

1. **Cohort.** Unique matched entities whose review date is strictly before the
   true date of their first observed chart page.
2. **Genuine new entries.** Keep only entries with `weeks_on_chart == 1` at the
   entry row. Exclude partial baselines (`weeks_on_chart > 1`) from the risk set
   because survival from initial entry cannot be measured for them. Report the
   number excluded and the reason.
3. **Regression sample.** Keep top40 and top10 entries. Top20 entries remain in
   the descriptive tables but are excluded from the logistic regressions.
4. **Right-censoring.** If the outcome page for a horizon falls beyond the last
   available page, flag the observation as right-censored for that horizon and
   exclude it from that horizon's regression. Do not code censoring as a failure.

### 5.4 General sample rules

- Print rows and reasons after every filter, merge, or drop.
- Do not deduplicate chart rows by entity unless the specification says so.
- Do not drop albums because they are unusual unless the specification approves
  the exclusion.
- Do not use the original derived analytical samples as a shortcut. Rebuild from
  the approved inputs.

---

## 6. Primary continuous-score model

### 6.1 Model

For album `i` and chart week `t = 1, 2, 3, 4`, estimate

\[
\ln S_{it} =
\alpha_i
+ \sum_{k=2}^{4} d_k \, 1[t=k]
+ \sum_{k=2}^{4} \beta_k \left( Score_i \times 1[t=k] \right)
+ \sum_{k=2}^{4} \gamma_k \left( Era_i \times 1[t=k] \right)
+ \sum_{k=2}^{4} \theta_k \left( \ln S_{i1} \times 1[t=k] \right)
+ \varepsilon_{it},
\]

where:

- \(\alpha_i\) is an album fixed effect (one intercept per album). There is no
  separate common constant.
- Week 1 is the reference week. The week terms are changes relative to week 1.
- \(Score_i\) is the numeric review score.
- \(Era_i = 1\) for top10 and \(0\) for top40. Top40 is the reference era.
- \(\ln S_{i1}\) is the log of initial chart-week consumption.
- The album fixed effects absorb the score, era, and initial-consumption main
  effects. Only their week interactions are identified.

Score and \(\ln S_{i1}\) may be centered at the estimation sample's means.
Centering changes only the interpretation of the week main effects; it does not
change \(\beta_k\), \(\gamma_k\), or \(\theta_k\). Report the centering values if
used.

### 6.2 Estimand and interpretation

\(\beta_k\) is the difference in log consumption at week \(k\) relative to week 1
associated with a one-point higher review score, holding the album's initial
consumption and era-specific trajectory constant. It is a conditional association
among four-week chart survivors, not a causal effect of the review.

The headline quantity is \(\beta_4\), the week-4 score interaction. Report
\(\beta_2\) and \(\beta_3\) as well, and the joint test of all three.

### 6.3 Estimation and inference

- Estimate by ordinary least squares with album fixed effects.
- Use album-clustered standard errors with the CR1 finite-sample correction

  \[
  \frac{G}{G-1} \times \frac{N-1}{N-K},
  \]

  where \(G\) is the number of album clusters, \(N\) is the number of
  album-week observations, and \(K\) is the number of estimated parameters.
- Use a \(t\) distribution with \(G-1\) degrees of freedom for confidence
  intervals and p-values.
- Report the exact covariance convention and the software implementation.
- Joint Wald tests must use the same cluster-robust covariance.

### 6.4 Required outputs

For the continuous model, report:

- estimates, standard errors, 95% confidence intervals, t statistics, and
  p-values for \(\beta_2, \beta_3, \beta_4\);
- the joint Wald test that \(\beta_2 = \beta_3 = \beta_4 = 0\);
- the same for the era-by-week and initial-consumption-by-week blocks;
- the number of observations, albums, parameters, and residual degrees of freedom;
- the cluster count and the finite-sample correction factor;
- model fit: relative-units R-squared, relative-units RMSE, AIC, and any other fit
  statistic you report, with its exact definition;
- diagnostics: design rank, within-design rank, maximum VIF, normalized condition
  number, maximum within-regressor correlation, and album-level influence on
  \(\beta_4\);
- a clear statement that the estimate is an association among four-week
  survivors, not a causal effect.

### 6.5 Linear-week comparison

Estimate the plan-literal single-trend specification as a comparison, not as the
primary model:

\[
\ln S_{it} =
\alpha_i
+ \delta (t-1)
+ \beta \left( Score_i \times (t-1) \right)
+ \gamma \left( Era_i \times (t-1) \right)
+ \theta \left( \ln S_{i1} \times (t-1) \right)
+ \varepsilon_{it}.
\]

Report the score-by-trend coefficient, its confidence interval, and the fit
statistics. The primary model remains the categorical-week specification in
section 6.1. Do not substitute the linear model for the primary model.

---

## 7. Categorical-score model

### 7.1 Model

Use the same sample, week structure, era control, initial-consumption control, and
album fixed effects as the primary model, but replace the continuous score block
with low and high indicators. Medium is the reference group:

\[
\ln S_{it} =
\alpha_i
+ \sum_{k=2}^{4} d_k \, 1[t=k]
+ \sum_{k=2}^{4} \beta^{L}_k \left( Low_i \times 1[t=k] \right)
+ \sum_{k=2}^{4} \beta^{H}_k \left( High_i \times 1[t=k] \right)
+ \sum_{k=2}^{4} \gamma_k \left( Era_i \times 1[t=k] \right)
+ \sum_{k=2}^{4} \theta_k \left( \ln S_{i1} \times 1[t=k] \right)
+ \varepsilon_{it}.
\]

The fixed cutoffs are those in section 4.4. Album fixed effects absorb the group
main effects, so the coefficients are differences in within-album change relative
to medium.

### 7.2 Contrasts

At each week \(k = 2, 3, 4\), report:

- low minus medium: \(\beta^{L}_k\);
- high minus medium: \(\beta^{H}_k\);
- high minus low: \(\beta^{H}_k - \beta^{L}_k\);
- curvature (low plus high): \(\beta^{L}_k + \beta^{H}_k\).

For each contrast, report the estimate, cluster-robust standard error, 95%
confidence interval, p-value, and the proportional change
\(100(\exp(\text{estimate}) - 1)\) with its confidence interval.

The curvature contrast distinguishes a monotonic ordering (curvature near zero)
from a U-shape (positive) or an inverted U (negative). Interpret it with its
confidence interval, not only its sign.

### 7.3 Joint tests

Report joint Wald tests using the cluster-robust covariance for:

- all score-category-by-week terms (6 degrees of freedom);
- the linear component (high minus low) across weeks (3 degrees of freedom);
- the curvature component (low plus high) across weeks (3 degrees of freedom);
- the score-category terms at each week separately (2 degrees of freedom each).

Do not apply a multiplicity adjustment unless the researcher approves one. Report
the number of tests examined.

### 7.4 Pattern classification

Classify the point-estimate pattern at each week as one of: monotonic increasing,
monotonic decreasing, U-shaped, inverted U, or neither. State clearly that the
classification uses point estimates only and that inference comes from the
contrasts and joint tests. Do not describe a pattern as established when the
confidence intervals include no association.

### 7.5 Fit comparison

Report the categorical model's fit statistics using the same definitions as the
continuous model, and compare them descriptively. Do not select the model solely
on AIC; the continuous score is the primary regressor, and the categorical model
is the nonlinearity check.

---

## 8. Chart-survival models

### 8.1 Outcomes

For each entity in the survival risk set, with entry page sequence `e`:

- **Week 2 survival:** the entity is present on page `e + 1`.
- **Week 3 survival:** the entity is present on pages `e + 1` and `e + 2`.
- **Week 4 survival:** the entity is present on pages `e + 1`, `e + 2`, and
  `e + 3`.

"Present" means the entity appears in the approved panel for that page. Survival
is continuous from entry: a gap and later re-entry counts as an exit. Absence from
a published page is a genuine exit at the published depth, not missing data. Do
not substitute zero consumption for absence.

Right-censoring: if `e + horizon - 1` is beyond the last available page, flag the
observation as right-censored for that horizon and exclude it from that horizon's
regression. Do not count censoring as a failure. Report, for each horizon, the
number of observations at risk, the number right-censored, the number of events,
and the number of non-events.

### 8.2 Exclusions

- Cohort: unique matched entities with a review strictly before the true entry
  date.
- Risk set: genuine new entries only (`weeks_on_chart == 1` at entry). Exclude
  partial baselines and report the number and reason.
- Regression sample: top40 and top10 entries only. Top20 entries are descriptive
  only.
- Do not control for initial consumption or entry rank in the survival models.
  These are measured after the review and would change the estimand. This is a
  deliberate restriction, not an omission.

### 8.3 Logistic specifications

For each horizon \(h \in \{2,3,4\}\), estimate two logistic regressions by maximum
likelihood:

**Continuous score:**

\[
\operatorname{logit}\left( P(Y_{ih}=1) \right)
= a_h + b_h \, Score_i + c_h \, Era_i,
\]

where \(Era_i = 1\) for top10 and \(0\) for top40.

**Categorical score:**

\[
\operatorname{logit}\left( P(Y_{ih}=1) \right)
= a_h + b^{L}_h \, Low_i + b^{H}_h \, High_i + c_h \, Era_i,
\]

with medium as the reference score group.

Report odds ratios, 95% confidence intervals, standard errors, p-values, the
number of observations, the number of events, and McFadden's pseudo-R-squared.
Use maximum-likelihood estimates with normal-approximation Wald confidence
intervals and p-values; no cluster-robust or small-sample correction is specified
for these models, so state the convention you use. Report joint Wald tests for
the categorical score terms and for the era term. Report predicted probabilities
only if you state the grid and use the fitted model; predicted probabilities are
descriptive, not a separate test.

### 8.4 Sensitivity

For the continuous-score survival models, report the approved sensitivity checks:

- exclude windows that cross a chart-depth change;
- exclude entries whose review-to-entry gap exceeds 365 days;
- exclude entries from the earliest chart year, which has no unit figures.

For each, report the score odds ratio, 95% confidence interval, p-value, and the
number of observations. Do not add new sensitivity checks without approval.

---

## 9. Approved robustness specifications

### 9.1 Two-week retention A/B/C

Using the approved two-week and four-week samples, estimate three comparable
models with album fixed effects, week terms, score-by-week, era-by-week,
initial-consumption-by-week, album-clustered CR1 standard errors, and \(t(G-1)\)
inference:

- **A:** the two-week sample, weeks 1–2, score-by-week-2 coefficient.
- **B:** the four-week sample restricted to weeks 1–2, score-by-week-2
  coefficient.
- **C:** the four-week sample, weeks 1–4, score-by-week-2 coefficient.

Report the estimates, confidence intervals, and fit. A versus B isolates how
restricting to four-week survivors changes the week-2 estimate. B versus C
isolates the measurement horizon; with the same albums and a saturated week
specification, the week-2 point estimate should be algebraically the same, and
only precision should change. Verify that identity rather than assuming it.

### 9.2 Top-40-only specification

Restrict the primary four-week sample to top40-era albums. Because era is constant
in this subsample, omit the era-by-week block. Keep album fixed effects, week
terms, score-by-week, initial-consumption-by-week, album-clustered CR1 standard
errors, and \(t(G-1)\) inference. Report the score-by-week coefficients, the joint
score-by-week test, and fit. Do not interpret the top40 restriction as correcting
chart-depth differences; it is a sensitivity check.

### 9.3 Excluding week-2 jumps

Re-estimate the primary four-week continuous model after dropping exactly the
albums with `week2_jump_ge2x`. Keep all other flagged albums. Report the
coefficients, confidence intervals, fit, and the number of albums and observations
dropped. Do not extend this exclusion to the other flags unless the researcher
approves.

### 9.4 Album-level four-week retention

Estimate by OLS:

\[
\Delta_i = \ln\left(\frac{S_{i4}}{S_{i1}}\right)
= a + b \, Score_i + c \, \ln S_{i1} + d \, Era_i + u_i,
\]

where \(Era_i = 1\) for top10 and \(0\) for top40. Use heteroskedasticity-robust
HC1 standard errors and \(t(n-4)\) inference. Report the coefficients, confidence
intervals, p-values, R-squared, and residual degrees of freedom.

State explicitly that, under the saturated week specification, this album-level
regression is algebraically the panel week-4 equation. It confirms the panel
coefficient and provides a different standard-error convention; it is not
independent evidence.

### 9.5 Influence on the headline coefficient

Assess album-level influence on the week-4 continuous-score coefficient by
refitting the model with one album excluded at a time. Report the largest changes,
the share of the full-sample estimate they represent, and whether any single album
changes the sign or the substantive conclusion. Do not use a fixed-design dfbeta
formula that ignores the deletion of the album's fixed effect.

### 9.6 Descriptive checks

Report normalized trajectories by score category and era, with measures of
uncertainty where useful. A score-versus-week-4 correlation and a robust LOWESS
curve may be reported as descriptive checks, but they are not inferential targets
and must not be adjusted for era or initial scale unless the specification says
so. Label them as unadjusted descriptions.

---

## 10. Implementation details to check

The verifier must check and report at least:

- the design matrix is full rank, and the within-transformed design has the
  expected rank;
- album fixed effects absorb the score, era, and initial-consumption main effects;
- week 1 is the reference week; top40 is the reference era; medium is the
  reference score group;
- the cluster-robust covariance uses album clusters and the specified
  finite-sample correction;
- confidence intervals and p-values use the specified degrees of freedom;
- centering of score and log initial consumption does not change the interaction
  coefficients;
- the relative-units R-squared is computed as the R-squared from regressing
  \(\ln(S_{it}/S_{i1})\) on the week and interaction terms **without** album
  dummies. This is the project's "within R-squared" label. It is not the demeaned
  within R-squared. If you also report the demeaned version, label it separately.
- joint Wald tests use the same covariance as the coefficient tables;
- influence is assessed at the album level, with the album's fixed effect removed
  on refit;
- logistic models converge, and separation is reported rather than hidden;
- survival outcomes treat absence from a published page as an exit, and
  right-censored windows are flagged rather than coded as failures;
- no zero consumption is substituted for missing off-chart observations;
- the fixed score cutoffs are used unchanged and are not recomputed on the
  selected sample.

---

## 11. Reporting requirements

`verification/reports/phase-a.md` must include:

- the Stage 0 retrospective memo;
- a blinding statement and the list of approved inputs actually used;
- software versions, seeds, and reproduction commands;
- chronology validation results, including every reconstructed date and the rule
  used;
- sample-construction funnels with rows and reasons at every step;
- descriptive summaries;
- the continuous model, categorical model, survival models, and robustness
  results, each with estimates, standard errors, confidence intervals, p-values,
  sample sizes, cluster counts, and event counts where relevant;
- implementation checks and diagnostics;
- a list of ambiguities, blockers, deviations, and limitations of the
  verification;
- a file manifest naming every script and output.

Every number must be traceable to a file under `verification/independent/` or
`verification/reports/`; name the script that produced it. Reproduce results at
least twice and report byte-identical outputs or explain differences.

Do not include original estimates, p-values, sample sizes, or conclusions in the
Phase A report. You have not seen them, and you must not seek them out.

---

## 12. Out of scope

Do not do any of the following during verification:

- acquire new data, scrape, or use external data sources;
- install software packages, fetch dependencies, or download anything from the
  network. Use only software already present in the environment; if a required
  package is missing, stop and ask the researcher;
- create a new matching between reviews and chart entities;
- search for alternative data sources or alternative research designs;
- add causal identification strategies;
- conduct a literature review;
- change the research question, sample definitions, score cutoffs, model
  specifications, or exclusions;
- modify the original analytical files, results, notes, or plan;
- recommend a redesign unless a concrete, material defect makes the current design
  unable to answer its stated question.

---

## 13. Resolved definitions and open clarifications

### 13.1 Resolved definitions

These resolve points where the original research plan is outdated or ambiguous:

| Issue | Approved definition |
|---|---|
| Week specification | Categorical week terms (weeks 2, 3, 4 versus week 1) are primary. The single linear trend is a comparison only. |
| Era | Observed chart depth at entry: 40 = top40, 10 = top10, 20 = top20. Retention uses a binary top10-versus-top40 indicator. |
| Score categories | Fixed cutoffs: low <= 5.7; medium 5.8–7.7; high > 7.7. Not recomputed. |
| Initial consumption | \(\ln S_{i1}\) interacted with week terms. The estimand is retention given initial success, not the total review–outcome relationship. |
| Standard errors | Album-clustered CR1 with the stated finite-sample correction; \(t(G-1)\) inference for panel models. |
| Chart survival | Logistic models at weeks 2, 3, and 4; continuous and categorical score specifications; era control; no initial-consumption control. |
| Survival exclusions | Partial baselines excluded from the risk set; top20 entries descriptive only; right-censored windows flagged, not failures. |
| Two-week robustness | A = two-week sample; B = four-week sample at two weeks; C = four-week sample at four weeks, comparing the week-2 coefficient. |
| Album-level robustness | OLS of \(\ln(S_{i4}/S_{i1})\) on score, \(\ln S_{i1}\), and era; HC1 standard errors; \(t(n-4)\) inference. |
| Flag exclusion | Only `week2_jump_ge2x` is excluded in the approved outlier sensitivity. Other flags remain. |
| Multiplicity | No multiplicity adjustment is approved. Report the number of tests examined. |

### 13.2 Open clarifications and stop conditions

Stop and ask the researcher if:

- `rating` values are not on the one-decimal grid, or fall strictly between 5.7
  and 5.8, so the fixed cutoffs do not assign them unambiguously;
- a top20 entry appears in a retention sample and the binary era indicator cannot
  represent it;
- the page sequence has duplicate pages, missing weeks, or non-increasing page
  order that cannot be resolved from the approved inputs;
- a logistic model fails to converge or shows separation;
- the approved inputs are insufficient to resolve a material chronology issue;
- the specification is ambiguous in a way that could change a headline estimate;
- a sample reconstruction contradicts a documented expectation you were given
  before Phase A began. Do not anchor to an expected count; report the difference
  and wait for Phase B to investigate it against the original work;
- you are shown or told an original estimate, p-value, or sample size during
  Phase A. Treat this as an accidental exposure: stop, record what was disclosed,
  and do not adjust your results toward it.

Do not invent a definition to avoid asking. Do not silently substitute a different
method.
