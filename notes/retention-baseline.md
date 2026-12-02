# Milestone: baseline four-week retention regression

**Status:** Stage 1 approved 2026-11-27. Consolidates the earlier draft note,
which was removed to avoid duplicate summaries.
Script: `src/10_baseline_retention_regression.py`.

> **Correction (2026-12-01) — rebuilt on the corrected chronology.** Everything
> below this block is the pre-correction record (307 albums, date-based
> chronology). The year-end page-date error described in `mistakes.md` was fixed
> in `src/06_merge_reviews.py` and `src/08_build_retention_sample.py`, and Stage 1
> was re-estimated on the spec-conformant 338-album sample. Pre-correction
> outputs are archived in `archive/2026-12-01_pre_chronology_correction/`;
> current files in `results/` hold the corrected values.
>
> - **Sample and fit:** 1,352 album-weeks, 338 albums, 350 parameters
>   (K = G+p convention), residual df 1,002. Score centred at 6.7231, ln(S_i1) at
>   12.4372; CR1 factor 1.3523; t(337). Within R2 0.570, RMSE 0.484, AIC 930.6,
>   max VIF 2.17.
> - **Coefficients:** score x week 2 -0.0533 (SE 0.0213), p = 0.013; week 3
>   -0.0509 (SE 0.0199), p = 0.011; **week 4 -0.0396 (SE 0.0196), p = 0.044**
>   [95% CI -0.0782, -0.0011]. Joint chi2(3) = 7.50, p = 0.058.
> - **Linear comparison:** -0.0117 [-0.0233, 0.0000], p = 0.050; within R2 0.508,
>   AIC 1,308.3.
> - **Convention:** the week-4 p-value is 0.044 under the project's K = G+p
>   convention and 0.020 under the alternative K = p convention. The project
>   retains K = G+p; see `notes/study-summary.md` §3.
>
> The week-4 association is now nominally significant in the corrected full
> sample, a change from the -0.0299 (p = 0.133) recorded below. It remains
> fragile: excluding the 13 flagged week-2 jumps gives -0.0184 (p = 0.250,
> `notes/robustness.md`). The corrected conclusion is "suggestive, not robust".

## Model and reference categories

Panel regression of log weekly consumption, 1,228 album-weeks, 307 albums
(4 weeks each), 319 parameters, residual df 909:

```
ln(S_it) = alpha_i + sum_k d_k 1[week=k] + sum_k b_k (Score_i x 1[week=k])
         + sum_k g_k (Era_i x 1[week=k]) + sum_k h_k (ln S_i1 x 1[week=k]) + e_it
```

k = 2,3,4. Reference categories: **week 1**, **top-40 era**. Score is centred
at its sample mean 6.772 and ln(S_i1) at 12.396. Album fixed effects absorb the
score, era and ln(S_i1) main effects; only their week interactions are
identified. Standard errors are album-clustered CR1 (factor 1.3542), inference
on t(306).

## Main coefficients

Source: `results/retention_baseline_coefficients.csv`,
`results/retention_baseline_joint_tests.csv`.

| Term | Estimate | SE | 95% CI | p |
|---|---:|---:|---|---:|
| Score x week 2 | -0.0450 | 0.0220 | [-0.0884, -0.0017] | 0.042 |
| Score x week 3 | -0.0414 | 0.0202 | [-0.0811, -0.0016] | 0.042 |
| Score x week 4 | -0.0299 | 0.0199 | [-0.0690, 0.0092] | 0.133 |

Joint score x week test: chi2(3) = 5.31, p = 0.151.

## Interpretation

**Week 4 (headline).** The point estimate is negative: a one-point higher
rating is associated with 2.95% lower week-4 consumption relative to week 1
(95% CI: 6.67% lower to 0.92% higher). The CI includes zero and modest effects
in both directions, so the data do not establish an association at week 4, nor
do they rule one out.

**Weeks 2 and 3 (suggestive).** Both are nominally significant at 5%, with
similar negative point estimates (-0.045 and -0.041 log points per rating point,
about -4.4% and -4.1%). Three weekly
tests were examined and the joint test is not significant (p = 0.151), so these
should be read as suggestive, not as a robust pattern. The cumulative score gap
is largest at week 2 and shrinks at weeks 3 and 4, so it does not accumulate as
a constant weekly divergence.

**Economic magnitude.** Per 1 SD of rating (1.617 points) the week-4 estimate
is -4.72% (95% CI: -10.56% to +1.50%); per IQR (2.0 points), -5.81%
[-12.89%, +1.86%]. The 1-SD estimate is 3.8% of the average four-week log
decline (-1.268, `retention_baseline_magnitudes.csv`). On that benchmark the
effect is small, but "small" is a judgment about decision relevance: no cost of
error or substantive threshold is specified here, so the magnitude should be
read against the benchmark rather than labelled negligible.

**Causal interpretation.** None. The score is not randomly assigned, and the
estimate is a conditional association among four-week chart survivors, not a
review effect. Conditioning on initial consumption, which is measured after the
review, changes the estimand to retention given initial success.

## Comparison with the linear-week specification

Source: `results/retention_baseline_linear_comparison.csv`,
`retention_baseline_fit.csv`.

The plan-literal single-trend model gives score x (t-1) = -0.0086
[-0.0204, 0.0032], p = 0.152. It agrees qualitatively with the saturated
model but fits the trajectory much worse: within R2 0.545 vs 0.610, AIC 1,077.7
vs 689.4. The saturated form is preferred; the linear form forces equal weekly
declines that the data reject.

## Fit and validity

`retention_baseline_fit.csv`, `retention_baseline_diagnostics.csv`,
`retention_baseline_regressor_correlation.csv`,
`retention_baseline_influence.csv`.

- Within R2 = 0.610; RMSE = 0.453 log points; AIC 689.4.
- Full rank 319/319; within rank 12/12; 307 clusters, 4 observations each.
- Max VIF 2.19, normalised condition number 3.78, max within correlation 0.50.
  No collinearity problem.
- Controls matter: era x week chi2(3) = 25.0 (p = 1.5e-5); ln(S_i1) x week
  chi2(3) = 67.8 (p = 1.3e-14).
- Implementation checks: manual CR1 covariance matches statsmodels to 3e-16;
  levels-with-FE and log-relative-units coefficients match to 3e-14; the
  levels/within SE ratio is a constant 1.1566.
- Influence: the largest single-album effect on the week-4 coefficient is 20.0%
  of the estimate (U2, *No Line On The Horizon*, a flagged week-2 jump). No
  album changes the sign or the significance conclusion.

## Limitations and unresolved questions

1. Four-week chart survivors only; selection on longevity, era and initial
   scale is substantial, so results do not generalise to all reviewed albums.
2. Initial consumption is measured after the review; the estimand is retention
   given initial success and may be selection-affected.
3. The 10 week-2 jumps remain in the baseline; they inflate residual variance
   and SEs. Their exclusion is untested.
4. Power is limited: the week-4 95% CI is about 7.6 percentage points wide per
   rating point, and the top-10 era has 77 albums.
5. Era is a binary entry-date split at 2016-06; early-2016 entries have week-4
   windows crossing into the top-10 period.
6. Four weeks is a coarse trajectory; the score x week profile should not be
   read as a functional shape.

Unresolved: flag-exclusion sensitivity, two-week retention, chart survival,
nonlinear score specification (H2), album-level Delta regression, era-restricted
samples.

## Reproducible files

Script: `src/10_baseline_retention_regression.py` (two runs produced
byte-identical CSVs).

Outputs:

- `results/retention_baseline_coefficients.csv`
- `results/retention_baseline_fit.csv`
- `results/retention_baseline_fit_by_week.csv`
- `results/retention_baseline_diagnostics.csv`
- `results/retention_baseline_joint_tests.csv`
- `results/retention_baseline_magnitudes.csv`
- `results/retention_baseline_linear_comparison.csv`
- `results/retention_baseline_regressor_correlation.csv`
- `results/retention_baseline_influence.csv`
