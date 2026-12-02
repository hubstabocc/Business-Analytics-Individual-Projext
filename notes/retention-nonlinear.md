# Milestone: categorical score groups (Stage 2)

**Status:** Stage 2 complete 2026-11-27, awaiting researcher review. Same
307-album sample and controls as Stage 1. No robustness sample, survival
analysis, or causal claim. Script: `src/11_retention_score_categories.py`.

> **Correction (2026-12-01) — rebuilt on the corrected chronology.** Everything
> below this block is the pre-correction record (307 albums, 73/150/84
> categories). Stage 2 was re-estimated on the corrected 338-album sample after
> the year-end page-date fix; pre-correction outputs are archived in
> `archive/2026-12-01_pre_chronology_correction/`. Corrected values:
>
> - **Sample:** 1,352 album-weeks, 338 albums (82 low / 169 medium / 87 high),
>   353 parameters (K = G+p), residual df 999; CR1 factor 1.3564; t(337).
> - **Week-4 contrasts:** low vs medium +0.0635 (p = 0.513); **high vs medium
>   -0.1583 (p = 0.039)**; high vs low -0.2217 (p = 0.019); curvature -0.0948
>   (p = 0.518).
> - **Joint tests:** all category x week chi2(6) = 13.17, p = 0.040; linear
>   component chi2(3) = 8.69, p = 0.034; curvature chi2(3) = 4.25, p = 0.236;
>   week-4 2-df chi2 = 7.20, p = 0.027.
> - **Fit:** within R2 0.573, RMSE 0.483, AIC 925.9. Point ordering remains
>   low > medium > high at every week, so H2 (U-shape) is still contradicted.
>
> The corrected sample strengthens the high-vs-medium week-4 contrast and makes
> the 6-df category x week test nominally significant (p = 0.040 vs 0.175
> below). The substantive reading is unchanged: a monotone negative gradient, no
> U-shape, and (in the continuous specification) fragility to excluding the
> flagged week-2 jumps (`notes/robustness.md`). The categorical pattern was not
> re-tested under that exclusion.

## Model and reference categories

```
ln(S_it) = alpha_i + sum_k d_k 1[week=k]
         + sum_k bL_k (Low_i  x 1[week=k])
         + sum_k bH_k (High_i x 1[week=k])
         + sum_k g_k  (Era_i  x 1[week=k])
         + sum_k h_k  (ln S_i1 x 1[week=k]) + e_it,   k = 2,3,4
```

References: **week 1**, **medium score group** (150 albums; low 73, high 84).
The existing fixed cutoffs are used unchanged (low <= 5.7, medium 5.7-7.7,
high > 7.7). Album fixed effects absorb group main effects, so `bL_k` and
`bH_k` are differences in within-album change relative to medium. 1,228
album-weeks, 322 parameters, residual df 906, album-clustered CR1 SEs
(factor 1.3587), t(306) inference.

## Week-4 contrasts

Source: `results/retention_category_contrasts.csv`.

| Contrast | Estimate | 95% CI | p | % change [95% CI] |
|---|---:|---|---:|---|
| Low vs medium | +0.0807 | [-0.1074, 0.2688] | 0.399 | +8.4% [-10.2, +30.8] |
| High vs medium | -0.0890 | [-0.2352, 0.0571] | 0.231 | -8.5% [-21.0, +5.9] |
| High vs low | -0.1697 | [-0.3568, 0.0173] | 0.075 | -15.6% [-30.0, +1.7] |
| Curvature (low + high) | -0.0083 | [-0.2885, 0.2718] | 0.953 | -0.8% |

All week-4 CIs include zero. The high-vs-low gap is 13.4% of the average
four-week log decline (-1.268); that benchmark is descriptive, not a
decision threshold.

## Weeks 2 and 3

Source: `results/retention_category_contrasts.csv`.

| Week | Contrast | Estimate | 95% CI | p |
|---:|---|---:|---|---:|
| 2 | Low vs medium | +0.1440 | [-0.0748, 0.3628] | 0.196 |
| 2 | High vs medium | -0.0857 | [-0.2167, 0.0453] | 0.199 |
| 2 | High vs low | -0.2297 | [-0.4363, -0.0231] | 0.029 |
| 3 | Low vs medium | +0.0774 | [-0.1144, 0.2691] | 0.428 |
| 3 | High vs medium | -0.1308 | [-0.2698, 0.0082] | 0.065 |
| 3 | High vs low | -0.2082 | [-0.3934, -0.0230] | 0.028 |

The high-vs-low gap is the only contrast distinguishable from zero at 5%
(weeks 2 and 3). Neither extreme differs significantly from medium at any
week. Twelve contrasts were examined; no multiplicity adjustment is applied.

## Joint tests

Source: `results/retention_category_joint_tests.csv`.

| Block | df | chi2 | p |
|---|---:|---:|---:|
| All score-category x week | 6 | 8.98 | 0.175 |
| Linear component (high - low), all weeks | 3 | 5.80 | 0.122 |
| Curvature (low + high), all weeks | 3 | 4.14 | 0.247 |
| Score-category x week 2 | 2 | 5.46 | 0.065 |
| Score-category x week 3 | 2 | 6.32 | 0.042 |
| Score-category x week 4 | 2 | 3.50 | 0.174 |

The week-3 2-df test is nominally significant; the overall 6-df test is not.

## Pattern: monotonic, U-shaped, or neither

`results/retention_category_pattern.csv` classifies the point estimates.

At all three weeks the ordering is **low > medium > high**, i.e. point
estimates are monotonically decreasing in score, not U-shaped. The curvature
contrast is near zero at week 4 (-0.008, p = 0.953) and its CI spans
[-0.288, 0.272]; the all-week curvature test is p = 0.247. A U-shape (H2)
would require both extremes above medium; the high group is below medium at
every week, so the point estimates contradict H2 rather than support it.

The data do not establish the monotonic pattern. Only high-vs-low at weeks 2-3
is significant, no vs-medium contrast is, the overall 6-df test is p = 0.175,
and the week-4 CIs include zero and modest positive values for high vs medium
(up to +5.9%). The estimates are compatible with no association, with a mild
monotone gradient, and (at week 4) with a weak U-shape.

## Fit comparison

`results/retention_category_fit.csv`; Stage 1 figures from
`results/retention_baseline_fit.csv`.

- Categorical: within R2 = 0.6119, RMSE = 0.4522, AIC = 689.07.
- Continuous score (Stage 1): within R2 = 0.6099, RMSE = 0.4528, AIC = 689.40.
Three extra parameters improve AIC by 0.34, i.e. no material gain from
category-specific slopes.

## Validity

`results/retention_category_diagnostics.csv`.

- Full rank 322/322; within rank 15/15; 307 clusters, 4 observations each.
- Max VIF 3.97 (`w2`), normalised condition number 5.98. No collinearity
  problem.
- Manual CR1 covariance matches statsmodels to 1.7e-16; levels-with-FE and
  log-relative-units coefficients match to 4.8e-14.
- High-vs-low estimate and SE match a low-reference reparameterisation to
  5.3e-14 and 3.2e-16.
- Controls remain strong: era x week chi2(3) = 22.9 (p = 4.2e-5);
  ln(S_i1) x week chi2(3) = 65.5 (p = 3.9e-14).

## Limitations

1. Four-week chart survivors only; selection on longevity, era and initial
   scale is substantial.
2. Initial consumption is measured after the review; the estimand is retention
   given initial success.
3. The low group spans 1.3-5.7 (4.4 rating points), wider than medium
   (5.8-7.7) or high (7.8-10.0). A pattern concentrated among the most
   negative reviews would be diluted by the group mean.
4. Groups are unequal in size (73/150/84) and not equally spaced
   (means 4.54/6.82/8.64); the curvature contrast is therefore approximate.
5. Power is limited: vs-medium CIs span roughly +/-0.1 to 0.27 log points.
6. The 10 week-2 jumps remain in the sample; their influence on these
   contrasts is untested.
7. No causal identification: score is not randomly assigned.

Unresolved: robustness to flagged albums, era restriction, extreme-score
definitions, continuous nonlinear specification, album-level Delta regression.

## Files

Script: `src/11_retention_score_categories.py` (two runs produced byte-identical
CSVs).

Outputs:

- `results/retention_category_coefficients.csv`
- `results/retention_category_contrasts.csv`
- `results/retention_category_joint_tests.csv`
- `results/retention_category_fit.csv`
- `results/retention_category_pattern.csv`
- `results/retention_category_diagnostics.csv`
