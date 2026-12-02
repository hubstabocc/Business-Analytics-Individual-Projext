# Milestone: Stage 3 robustness analysis

**Status:** Stage 3 complete 2026-12-01, awaiting researcher review. The primary
reference is unchanged: the Stage 1 continuous-score four-week panel model
(`notes/retention-baseline.md`). No sample definition, score cutoff, raw data
value or `plan.md` item was changed. No chart-survival analysis was started.

Scripts: `src/12_robustness_visualization.py`,
`src/13_two_week_robustness.py`, `src/14_era_robustness.py`,
`src/15_outlier_sensitivity.py`, `src/16_album_level_retention.py`, sharing the
estimator in `src/my_analysis/robustness.py`. Two full runs produced
byte-identical results (19 outputs checked, including the two derived two-week
datasets). Seeds: 20261201 (no stochastic step in estimation).

> **Correction (2026-12-01) — rebuilt on the corrected chronology.** Everything
> below this block is the pre-correction record (307 four-week / 573 two-week
> albums). Stages 3A-3E were re-run after the year-end page-date fix in
> `src/06_merge_reviews.py` and `src/my_analysis/robustness.py`; pre-correction
> outputs are archived in `archive/2026-12-01_pre_chronology_correction/`.
> Corrected sample sizes and estimates:
>
> | Specification | Sample | Estimate | 95% CI | p |
> |---|---|---:|---|---:|
> | Primary 338, 4 weeks (w4) | 338 / 1,352 | -0.0396 | [-0.0782, -0.0011] | 0.044 |
> | A: 601 two-week albums (w2) | 601 / 1,202 | -0.0334 | [-0.0674, 0.0006] | 0.054 |
> | B: 338, two weeks (w2) | 338 / 676 | -0.0533 | [-0.1047, -0.0019] | 0.042 |
> | C: 338, four weeks (w2) | 338 / 1,352 | -0.0533 | [-0.0953, -0.0113] | 0.013 |
> | Top-40 only (w4) | 253 / 1,012 | -0.0502 | [-0.0944, -0.0060] | 0.026 |
> | Excluding 13 week-2 jumps (w4) | 325 / 1,300 | -0.0184 | [-0.0497, 0.0130] | 0.250 |
> | Album-level Delta (score) | 338 | -0.0396 | [-0.0730, -0.0063] | 0.020 |
>
> - The two-week sample is 601 albums (1,202 album-weeks; 492 dropped at the
>   two-row filter, 24 for non-consecutive pages, 64 for review timing). All 338
>   four-week albums are nested in it; 263 albums are two-week-only.
> - The top-40 restriction keeps 253 albums / 1,012 album-weeks; joint
>   score x week chi2(3) = 8.47, p = 0.037.
> - The outlier rule now excludes **13** albums (not 10): the rebuilt sample
>   brought in three more week-2 jumps. R2 rises 0.570 -> 0.726 and RMSE falls
>   0.484 -> 0.325; all coefficients shrink toward zero and week-4 becomes
>   non-significant.
> - Corrected week-4 correlations: all 338 r = -0.086 (p = 0.113); top-40 253
>   r = -0.110 (p = 0.081); top-10 85 r = +0.068 (p = 0.538).
> - Fit (relative-units definition): A 0.536/0.369, B 0.517/0.406, C 0.570/0.484;
>   album-level R2 0.285.
>
> The qualitative synthesis survives with one change: week 4 is now nominally
> significant in the full sample (p = 0.044) and in the top-40 restriction
> (p = 0.026), but the approved jump exclusion removes it (p = 0.250). The
> conclusion is "suggestive, not robust", not a clean null.

## Specifications compared

All panel models keep album fixed effects, week dummies, score x week,
era x week (unless the era is constant), ln(S_i1) x week, album-clustered CR1
SEs and t(G-1) inference. Only the sample or the horizon changes.

| Label | Sample | Horizon | Score term compared |
|---|---|---|---|
| Primary (Stage 1) | 307 four-week survivors | weeks 1-4 | score x week 4 |
| A | 573 two-week albums | weeks 1-2 | score x week 2 |
| B | 307 survivors | weeks 1-2 | score x week 2 |
| C | 307 survivors | weeks 1-4 | score x week 2 |
| Top-40 | 230 top-40-era albums | weeks 1-4 | score x week 4 |
| Excl. jumps | 297 albums | weeks 1-4 | score x week 4 |
| Album level | 307 survivors | week 4 vs 1 | score coefficient |

Analysis choices: score and ln(S_i1) are centred at each estimation sample's
mean (slopes are unaffected); the top-40 model omits era x week because era is
constant there; the outlier model drops exactly the 10 `week2_jump_ge2x`
albums and keeps the other three data-quality flags; the album-level model is
OLS with HC1 SEs and t(n-4). Fit statistics use the Stage 1 relative-units
definition (log retention regressed on the week/interaction terms), not the
demeaned within R², so they are comparable to `retention_baseline_fit.csv`.

## 1. Visualization

Source: `results/fig_robustness_score_vs_week4.png`,
`results/retention_score_week4_correlations.csv`,
`results/retention_score_week4_lowess.csv` (script 12).

One point per album: score against `ln(S4/S1)`. Robust LOWESS (fraction 2/3,
3 bisquare iterations) is shown overall and by era; the 10 week-2 jumps are
marked and downweighted by the robust fit but remain visible.

- Pearson r: all 307 -0.075 (p = 0.188); top-40 230 -0.099 (p = 0.136);
  top-10 77 +0.079 (p = 0.497). Spearman is similar (-0.044 overall).
- The overall LOWESS is shallow and non-monotone: fitted log retention is
  -1.388 at score 4, -1.340 at 6, -1.304 at 7, then -1.398 at 9 (index 25.0,
  26.2, 27.1, 24.7). This is an unadjusted description, not the model.

The plot shows no clear monotone trend. If anything, the unadjusted curve is a
very shallow inverted U, which does not support H1 (higher scores, better
retention) and is not the U-shape H2 requires.

## 2. Two-week retention (plan section 8)

Source: `results/retention_two_week_coefficients.csv`,
`retention_two_week_fit.csv`, `retention_two_week_sample.csv`,
`retention_two_week_construction.csv` (script 13); derived data
`data/derived/retention_two_week_week.csv` and `_album.csv`.

The 573-album sample is rebuilt with the approved script-08 filters at k = 2:
1,293 matched entities -> 1,181 with entry units (112 dropped, 2004-2005 has no
unit figures) -> 689 with two chart rows (492 dropped) -> 632 consecutive
(57 dropped) -> 632 with positive units (0 dropped) -> 573 pre-entry reviews
(59 dropped). It contains 266 albums absent from the 307.

| Model | n albums / obs | Estimate | 95% CI | p |
|---|---|---:|---|---:|
| A: 573, two weeks | 573 / 1,146 | -0.0276 | [-0.0622, 0.0070] | 0.118 |
| B: 307, two weeks | 307 / 614 | -0.0450 | [-0.0981, 0.0081] | 0.096 |
| C: 307, four weeks | 307 / 1,228 | -0.0450 | [-0.0884, -0.0017] | 0.042 |

Estimates are log points per 1.0 rating point at week 2.

- **A vs B:** the broader sample gives a smaller negative estimate
  (-0.0276 vs -0.0450) and a narrower CI. The week-2 association seen among
  four-week survivors is weaker among all two-week albums, so the survivor
  restriction matters for this coefficient.
- **B vs C:** the point estimate is identical by construction (the week-2
  equation is separate under saturated week terms); only precision changes.
  Two weeks of data give a larger SE (0.0270 vs 0.0220), and week-2 nominal
  significance in C becomes p = 0.096 in B. That is a precision difference,
  not a different estimate.
- Controls also differ across samples: `lns1_w2` is -0.224 in A and -0.426 in
  B; `top10_w2` is 0.045 in A and 0.105 in B.
- Composition: 573 albums have mean rating 6.66, 24.3% low / 51.3% medium /
  24.3% high, 73.1% top-40, median initial units 157,000. The 307 have mean
  6.77, 23.8% / 48.9% / 27.4%, 74.9% top-40, median 243,000.

Model C reproduces the Stage 1 week-2 coefficient (-0.045031).
Relative-units R²/RMSE: A 0.575/0.346, B 0.556/0.380, C 0.610/0.453.

## 3. Era robustness: top-40 only

Source: `results/retention_era_top40_coefficients.csv`,
`retention_era_top40_joint_tests.csv`, `retention_era_top40_fit.csv`,
`retention_era_top40_comparison.csv` (script 14).

Dropped the 77 top-10-era albums (first chart date after 2016-06-18);
230 albums / 920 album-weeks remain.

| Term | Estimate | 95% CI | p |
|---|---:|---|---:|
| Score x week 2 | -0.0539 | [-0.1040, -0.0037] | 0.035 |
| Score x week 3 | -0.0509 | [-0.0964, -0.0054] | 0.028 |
| Score x week 4 | -0.0377 | [-0.0818, 0.0064] | 0.093 |

Joint score x week: chi2(3) = 5.69, p = 0.128 (full sample: 5.31, p = 0.151).
Relative-units R²/RMSE 0.572/0.503.

The top-40 estimates are slightly more negative than the full-sample ones
(week 4: -0.0377 vs -0.0299) and weeks 2-3 remain nominally significant. The
week-4 conclusion is unchanged: negative point estimate, CI includes zero. The
top-40 definition still includes early-2016 entries whose week-4 window crosses
into the top-10 period; that known overlap is not changed here.

## 4. Outlier sensitivity: 10 week-2 jumps

Source: `results/retention_outlier_coefficients.csv`,
`retention_outlier_fit.csv`, `retention_outlier_excluded.csv` (script 15).

Excluded the 10 albums with week-2 consumption at least twice week 1 (all
top-40; ratings 4.2-10.0), leaving 297 albums / 1,188 album-weeks.

| Term | Full 307 | Excl. 10 jumps (297) |
|---|---:|---:|
| Score x week 2 | -0.0450 [-0.0884, -0.0017], p = 0.042 | -0.0196 [-0.0433, 0.0041], p = 0.105 |
| Score x week 3 | -0.0414 [-0.0811, -0.0016], p = 0.042 | -0.0214 [-0.0510, 0.0081], p = 0.155 |
| Score x week 4 | -0.0299 [-0.0690, 0.0092], p = 0.133 | -0.0118 [-0.0439, 0.0203], p = 0.471 |

Relative-units R² rises from 0.610 to 0.748 and RMSE falls from 0.453 to 0.313,
confirming that these 10 observations were a large share of the residual
variation.

The 10 jumps materially affect the main coefficients: the negative point
estimates shrink toward zero at every week, and the nominal week-2/3
significance disappears. The week-4 result remains null either way. The jumps
are plausibly partial first-week figures in the source, so this sensitivity is
informative about fragility, but 297 albums is not the approved primary sample.

## 5. Album-level alternative specification

Source: `results/retention_album_level_coefficients.csv`,
`retention_album_level_fit.csv`, `retention_album_level_comparison.csv`
(script 16).

OLS of `ln(S4/S1)` on score, `ln(S1)` and a top-10 indicator; n = 307,
HC1 SEs, t(303), R² = 0.318.

| Term | Estimate | 95% CI | p |
|---|---:|---|---:|
| Score, per 1.0 point | -0.0299 | [-0.0637, 0.0039] | 0.083 |
| ln(initial units) | -0.4701 | [-0.5860, -0.3543] | 2.9e-14 |
| Top-10 vs top-40 | 0.2751 | [0.1743, 0.3759] | 1.6e-7 |

Per 1 SD of score (1.617): -4.72% [-9.79, +0.64]; per point -2.95%.

**Important:** the point estimates are exactly the Stage 1 week-4 coefficients
(-0.029914, -0.470116, 0.275090). Under a saturated week specification,
differencing the week-4 and week-1 panel equations gives this album-level
regression. It is therefore not independent evidence; it verifies that the
panel week-4 coefficient is an album-level regression. The only difference is
inference: panel CR1 counts 319 parameters and gives SE 0.0199, while HC1 at
album level counts 4 and gives 0.0172 (ratio 1.156). Both CIs include zero; the
p-value moves from 0.133 to 0.083.

## Synthesis for researcher review

- The week-4 continuous-score coefficient is negative in every specification,
  with point estimates from -0.0377 (top-40) to -0.0118 (excluding jumps).
  Every 95% CI includes zero, and p-values range from 0.083 to 0.471. No
  specification establishes a negative association at 5%, and none produces a
  positive estimate. H1 is not supported, and the data do not rule out a modest
  negative association.
- The "suggestive" week-2/3 negative estimates are fragile: they survive the
  top-40 restriction but not the exclusion of 10 suspect week-2 observations,
  and the broader 573-album two-week sample gives a smaller, non-significant
  estimate. They should not be presented as a robust pattern.
- Selection into four-week survival matters: the week-2 estimate among the 573
  is smaller than the survivor-only estimate (-0.0276 vs -0.0450), and the 307
  are larger, slightly more high-rated and more likely top-40.
- H2 was examined in Stage 2 and is not re-tested here.
- These are statistical associations, not review effects. Initial consumption
  is measured after the review, so all estimates are retention given initial
  success.

## Limitations

1. Four-week survivors only; the two-week comparison shows the restriction
   changes the week-2 estimate but cannot correct selection.
2. The 10 week-2 jumps look like partial first-week figures; excluding them
   removes real variation as well as suspected error. The primary sample keeps
   them, as approved.
3. The top-40-only model excludes the 77 modern albums rather than modelling
   chart depth; the top-10 era is too small for a separate estimate.
4. The album-level specification is algebraically the panel week-4 equation,
   so it adds interpretation and a different SE convention, not new evidence.
5. No multiplicity adjustment across robustness specifications; these are
   sensitivity checks, not a model-selection exercise.
6. LOWESS is descriptive and unadjusted for era, initial scale or censoring.

## Files

Scripts:

- `src/my_analysis/robustness.py` (shared estimator)
- `src/12_robustness_visualization.py`
- `src/13_two_week_robustness.py`
- `src/14_era_robustness.py`
- `src/15_outlier_sensitivity.py`
- `src/16_album_level_retention.py`

Results:

- `results/fig_robustness_score_vs_week4.png`
- `results/retention_score_week4_correlations.csv`
- `results/retention_score_week4_lowess.csv`
- `results/retention_two_week_construction.csv`
- `results/retention_two_week_sample.csv`
- `results/retention_two_week_coefficients.csv`
- `results/retention_two_week_fit.csv`
- `results/retention_era_top40_coefficients.csv`
- `results/retention_era_top40_joint_tests.csv`
- `results/retention_era_top40_fit.csv`
- `results/retention_era_top40_comparison.csv`
- `results/retention_outlier_coefficients.csv`
- `results/retention_outlier_fit.csv`
- `results/retention_outlier_excluded.csv`
- `results/retention_album_level_coefficients.csv`
- `results/retention_album_level_fit.csv`
- `results/retention_album_level_comparison.csv`

Derived data:

- `data/derived/retention_two_week_week.csv`
- `data/derived/retention_two_week_album.csv`
