# Phase B — Unblinded comparison and critical audit

**Study:** Pitchfork review scores and post-entry commercial retention on the Media Traffic chart.
**Verifier:** independent verification agent.
**Date:** 2026-12-01.

## Authorization record

On 2026-12-01 the researcher explicitly authorized Phase B (unblinding and comparison against the original scripts, results, notes and study summary). In the same exchange the researcher instructed that the CR1 degrees-of-freedom convention be **reported under both conventions** in Phase A and **decided in Phase B**.

Phase A findings in `verification/reports/phase-a.md` are preserved unchanged. Where Phase A contains an error, the correction is recorded in this file (section 4.5) and `phase-a.md` is not edited.

---

## 1. Verdict summary

1. **The estimation code is sound.** Restricting the spec-conformant data to the original album set reproduces every original retention estimate to five decimal places: the continuous week-interaction model, the categorical contrasts, the top-40 restriction, the week-2-jump exclusion, and the album-level regression. The estimator, album fixed effects, CR1 clustering, `t(G−1)` inference, contrasts and joint Wald tests are implemented correctly. The discrepancies below are therefore **sample-construction** discrepancies, not estimation discrepancies.

2. **The four-week retention sample is materially wrong.** The original uses 307 albums / 1,228 album-weeks; the specification requires 338 / 1,352. The cause is the original's use of the date-based `chart_week_index` and `chart_date` ordering for entry and consecutiveness, which `verification-spec.md` §3.3 and §4.2 explicitly prohibit. The original's 307 is a strict subset of the spec's 338: **31 eligible albums are omitted**, not 31 ineligible albums added. The omitted albums are those whose chart run includes one of the seven misdated year-end pages; many are Q4 releases, but the defining feature is a run long enough to cross a year-end page. The omission is therefore correlated with chart-run length and release timing, not random.

3. **The two-week retention sample is also wrong, and the two samples are not nested.** Original 573 / 1,146; spec 601 / 1,202. Twenty-nine albums are in the spec sample but not the original; one album (Juice WRLD, *Fighting Demons*) is in the original but not the spec. The same date scramble both destroys true consecutiveness (29 albums) and creates false consecutiveness (Juice WRLD's genuine 2021w51→2022w1 gap looks consecutive because the intervening 2021w52 page is misdated to 2021-01-01).

4. **The sample error materially changes the central inference.** Under the spec sample the week-4 continuous score coefficient is −0.0396 (SE 0.0196), p = 0.0439 under the literal K = G+p convention and p = 0.0199 under K = p; the categorical high−medium contrast is −0.158 (p = 0.0385); the top-40 week-4 coefficient is −0.0502 (p = 0.0261). Under the original sample these are −0.0299 (p = 0.1333), −0.089 (p = 0.2315) and −0.0377 (p = 0.0932). The study's headline claim that the week-4 estimate is **"never distinguishable from zero" is false under the spec-conformant sample.**

5. **The association is nonetheless not robust.** Excluding the 13 albums with a week-2 jump ≥ 2× (the approved sensitivity) attenuates the spec-sample week-4 coefficient to −0.0184 (p = 0.2496 under K = G+p; 0.1832 under K = p). The study's own warning that the week-2/3 pattern is fragile is correct and, if anything, more important than the study conveys. The defensible reading is **suggestive but not robust**, not a clean null and not a reliable association.

6. **The chart-survival results are verified exactly and are unaffected.** N = 1,156; events 661 / 480 / 382; score odds ratios 0.9844 / 0.9939 / 1.0248 (p = 0.694 / 0.876 / 0.551); era odds ratios 0.3924 / 0.4234 / 0.4650. These match `results/chart_survival_models.csv` and `results/chart_survival_week3_models.csv` to the published precision. The survival cohort is built on the corrected chronology and is spec-conformant.

7. **The chronology correction is verified, but Stages 1–3 were not rebuilt on it.** The seven misdated year-end pages are real; the reconstruction is correct; no spec-sample album enters on a misdated page. The defect is that `src/08_build_retention_sample.py` and the Stage 1–3 scripts still use the pre-correction date ordering. The study summary flags this as open item #7 but concludes "the practical impact appears nil"; that conclusion is wrong (section 4.3).

8. **The study's substantive direction survives, its inferential wording does not.** The sign (small negative), the absence of a U-shape (curvature p > 0.5 in both samples), and the flat survival–score relationship are robust. The claim of "never distinguishable from zero" and the associated "limited evidence" framing must be revised to reflect a small negative week-4 association that is nominally significant in the full spec sample but fragile to the approved jump exclusion.

---

## 2. What was compared and how

**Original materials read in Phase B (authorized):**

- Estimation and sample scripts: `src/06_merge_reviews.py`, `src/08_build_retention_sample.py`, `src/10_baseline_retention_regression.py`, `src/11_retention_score_categories.py`, `src/12`–`src/16`, `src/17_chart_survival.py`, `src/my_analysis/robustness.py`.
- Results: `results/retention_baseline_coefficients.csv`, `retention_baseline_joint_tests.csv`, `retention_baseline_fit.csv`, `retention_category_contrasts.csv`, `retention_category_joint_tests.csv`, `retention_two_week_coefficients.csv`, `retention_era_top40_coefficients.csv`, `retention_era_top40_joint_tests.csv`, `retention_outlier_coefficients.csv`, `retention_album_level_coefficients.csv`, `retention_sample_construction.csv`, `retention_two_week_construction.csv`, `chart_survival_models.csv`, `chart_survival_week3_models.csv`, `chart_survival_descriptive.csv`, `chart_survival_construction.csv`, `chart_survival_cohort_difference.csv`.
- Documentation: `notes/study-summary.md`, `mistakes.md`.

**Independent Phase B code (written from the specification, no original function imported or copied):**

| Script | Purpose | Output |
|---|---|---|
| `v12_phaseB_sample_diff.py` | Diagnose the 307 vs 338 difference; page sequences per album | `12_phaseB_sample_diff.txt` |
| `v13_phaseB_consequences.py` | Refit the primary model on 338, 307 and the 31 omitted albums | `12_phaseB_consequences.txt` |
| `v14_phaseB_models.py` | Reproduce categorical, top-40, jump-exclusion, album-level and two-week specifications | `12_phaseB_models.txt` |
| `v15_phaseB_checks.py` | Two-week symmetric difference; corrected joint tests; AIC definition | `12_phaseB_checks.txt` |
| `v16_phaseB_twoweek.py` | Isolate the non-nesting mechanism (Juice WRLD) | `12_phaseB_twoweek.txt` |
| `v17_phaseB_kconvention.py` | Both CR1 conventions on both samples | `12_phaseB_kconvention.txt` |

All six Phase B outputs were regenerated and are byte-identical (SHA-256) across two runs on 2026-12-01 (`hashes_phaseB.txt`). Phase A's 26 outputs were already byte-identical across two full runs (`hashes_run1.txt` vs `hashes_run2.txt`).

**Population and estimand for the headline result.** βₖ is the difference in log consumption at week k relative to week 1 associated with a one-point higher review score, among albums with a pre-entry review, four consecutive weeks of positive published consumption, and a published chart depth of 40 or 10, holding the album's initial consumption and era-specific trajectory constant. It is a conditional association among four-week chart survivors, not a causal effect of the review.

---

## 3. Verified findings

### 3.1 Model implementation (verified, material)

The decisive test is to apply the independent estimator to the original album set. Table 1 does that. The original set is the spec set minus the 31 albums the date-based construction excluded; refitting on that set reproduces the published estimates.

**Table 1 — Original estimates reproduced on the original 307-album set**

| Specification | Original published | Independent refit on 307 | Match |
|---|---|---|---|
| Continuous score × week 2 | −0.045031 (SE 0.022041, p 0.041906) | −0.04503 (0.02204, p 0.0419) | 5 dp |
| Continuous score × week 3 | −0.041363 (0.020211, p 0.041554) | −0.04136 (0.02021, p 0.0416) | 5 dp |
| Continuous score × week 4 | −0.029914 (0.019876, p 0.133338) | −0.02991 (0.01988, p 0.1333) | 5 dp |
| Continuous joint score × week | χ²(3) = 5.3062, p 0.150699 | χ²(3) = 5.3062, p 0.1507 | exact |
| Categorical low − medium (w4) | 0.080699 (0.095591, p 0.399212) | 0.08070 (0.09559, p 0.3992) | 5 dp |
| Categorical high − medium (w4) | −0.089037 (0.074261, p 0.231467) | −0.08904 (0.07426, p 0.2315) | 5 dp |
| Categorical high − low (w4) | −0.169736 (0.095071, p 0.075194) | −0.16974 (0.09507, p 0.0752) | 5 dp |
| Categorical curvature (w4) | −0.008338 (0.142359, p 0.953332) | −0.00834 (0.14236, p 0.9533) | 5 dp |
| Categorical joint 6 df | χ²(6) = 8.9829, p 0.174543 | χ²(6) = 8.9829, p 0.1745 | exact |
| Top-40 week-4 | −0.037712 (0.022373, p 0.093230) | −0.03771 (0.02237, p 0.0932) | 5 dp |
| Top-40 joint | χ²(3) = 5.6925, p 0.127569 | χ²(3) = 5.6925, p 0.1276 | exact |
| Jump-exclusion week-4 | −0.011795 (0.016325, p 0.470569) | −0.01179 (0.01633, p 0.4706) | 5 dp |
| Album-level rating | −0.029914 (0.017192, p 0.082869) | −0.029914 (0.01719, p 0.0829) | 5 dp |

Sources: `12_phaseB_consequences.txt`, `12_phaseB_models.txt`; original values from `results/retention_baseline_coefficients.csv`, `retention_baseline_joint_tests.csv`, `retention_category_contrasts.csv`, `retention_category_joint_tests.csv`, `retention_era_top40_coefficients.csv`, `retention_era_top40_joint_tests.csv`, `retention_outlier_coefficients.csv`, `retention_album_level_coefficients.csv`.

The album-level identity is also confirmed: the album-level rating coefficient equals the panel week-4 coefficient to 1.3×10⁻¹³ (`12_phaseB_models.txt`, `12_phaseB_consequences.txt`), as the specification predicts. The week-2 B-vs-C identity is confirmed to 3.4×10⁻¹⁴ (Phase A, section 10.1).

**What this verifies.** The estimator, the within transformation, the fixed effects, the CR1 covariance, the `t(G−1)` inference, the categorical contrasts and the joint tests all behave as the original results imply. There is no implementation defect to explain the numerical differences below. The differences are entirely in which albums enter the sample.

### 3.2 Chart-survival models (verified, material)

**Table 2 — Chart-survival logistic models, N = 1,156**

| Horizon | Events | Score OR | 95% CI | p | Era OR (top10 vs top40) | 95% CI | McFadden R² |
|---|---:|---:|---|---:|---:|---|---:|
| Week 2 | 661 | 0.9844 | [0.9100, 1.0648] | 0.694 | 0.3924 | [0.3052, 0.5046] | 0.0345 |
| Week 3 | 480 | 0.9939 | [0.9199, 1.0738] | 0.876 | 0.4234 | [0.3251, 0.5514] | 0.0273 |
| Week 4 | 382 | 1.0248 | [0.9455, 1.1108] | 0.551 | 0.4650 | [0.3510, 0.6162] | 0.0209 |

Sources: `verification/independent/outputs/08_survival.csv`, `08_survival.txt`; original values from `results/chart_survival_models.csv` and `results/chart_survival_week3_models.csv`. All point estimates, confidence intervals, p-values and pseudo-R² values match to the published precision. All six models converged; fitted probabilities lie in [0.20, 0.68]; no separation was detected (Phase A, section 9).

**Cohort construction (verified).** 1,293 matched entities → 1,166 pre-entry under corrected chronology → 1,159 genuine new entries (`weeks_on_chart == 1`) → 1,156 regression sample (3 top-20 excluded). Zero right-censored outcomes at weeks 2, 3 and 4. Sources: `04_samples.txt`, `results/chart_survival_construction.csv`.

**Interpretation.** There is no detectable association between review score and chart survival at weeks 2–4. The era coefficient is large and mechanically expected: top-10 entries are much less likely to remain listed than top-40 entries because the top-10 chart is shallower. The era coefficient is also a period difference (section 6).

### 3.3 Chronology reconstruction (verified, material to the diagnosis)

- 1,194 unique `(year, week)` pages, 2004w1–2026w46, continuous weekly sequence, depth regimes 40 / 10 / 20.
- Seven recorded dates are wrong: page_seq 53, 262, 314, 366, 627, 888, 940 (year-end pages dated into early January of the same year). After reconstruction from the page grid, all 1,194 pages are strictly increasing and exactly 7 days apart.
- No spec-sample album enters on a misdated page (`12_phaseB_consequences.txt`: "Spec-sample albums whose entry page is misdated: 0").
- The original Stage 4 correction is therefore correct, and the survival cohort that uses it is spec-conformant.

Sources: `02_chronology.txt`, `02_page_table.csv`, `12_phaseB_sample_diff.txt`, `12_phaseB_consequences.txt`; original documentation in `mistakes.md` (2026-12-01 entry).

### 3.4 Fixed cutoffs, categorical direction, and algebraic identities (verified, not material)

- The fixed cutoffs are implemented exactly: low ≤ 5.7, medium 5.8–7.7, high > 7.7; boundary values 5.7 and 7.7 fall in low and medium respectively; no rating lies strictly between 5.7 and 5.8 (`10_checks.txt`).
- The categorical point-estimate ordering is low > medium > high in both samples, i.e. monotonic decreasing with score, not U-shaped. The curvature contrast is small and insignificant in both samples (spec p = 0.518; original p = 0.953). H2 is not supported in either sample.
- The album-level regression is algebraically the panel week-4 equation; it is not independent evidence. Confirmed to 1.3×10⁻¹³.
- The AIC difference between the original (689.4) and Phase A (−2906.22) is definitional: the original reports `−2·LL + 2K` with a Gaussian log-likelihood; Phase A reports `N·ln(SSR/N) + 2K` without the `2π` and `+N` constants. The two are not comparable. This is not an error and not material (`12_phaseB_checks.txt`).

---

## 4. Discrepant findings

### 4.1 The four-week retention sample is wrong (discrepant, material)

**The numbers.** Original: 307 albums / 1,228 album-weeks (73 low / 150 medium / 84 high; 230 top-40 / 77 top-10). Spec: 338 albums / 1,352 album-weeks (82 low / 169 medium / 87 high; 253 top-40 / 85 top-10). Sources: `results/retention_sample_construction.csv`, `04_samples.txt`, `12_phaseB_consequences.txt`.

**The cause.** The specification requires page-order chronology:

> "Do not use them [`chart_week_index`, `relative_week`, etc.] to order chart weeks, define entry, define consecutive weeks, or compare review dates with entry dates. Reconstruct chronology from `(year, week)`." (`verification/verification-spec.md` §3.3)

> "Define consecutive chart weeks by a difference of exactly 1 in the page sequence, not by a difference in calendar days." (§4.2, rule 5)

The original sample violates this in three places:

1. `src/06_merge_reviews.py` lines 429–430 and 448 define `chart_week_index` as the rank of the recorded `chart_date` among unique dates. Because seven year-end pages are misdated into early January of the same year, this rank is a scrambled permutation of page order, not a chronology.
2. `src/08_build_retention_sample.py` line 87 sorts the panel by `chart_date` to define `appearance`, so the "first appearance" of an album whose run includes a misdated page can be a later page.
3. `src/08_build_retention_sample.py` lines 61–63 and 184 test consecutiveness with `np.diff(np.sort(chart_week_index)) == 1`, and line 223 compares the review date with the recorded `entry_chart_date`.

All three are prohibited by §3.3 and §4.2. The independent construction sorts by `page_seq` (the rank of `(year, week)` in the full chart), tests `np.diff(page_seq) == 1`, and compares the review with the reconstructed true entry date.

**The diagnosis.** The original 307 is a strict subset of the spec 338: `orig − spec = 0`, `spec − orig = 31` (`12_phaseB_sample_diff.txt`). Dropping exactly those 31 albums from the spec sample reproduces the original estimates to five decimal places (Table 1). Conversely, the 31 albums alone have a week-4 score coefficient of −0.0082 (SE 0.0790, p 0.918; `12_phaseB_consequences.txt`), so they are not a group with an extreme association; their inclusion changes the pooled estimate through the within-album variation and the score distribution.

**Funnel comparison.** The original excludes 71 albums at the consecutiveness step and 27 at the review-before-entry step; the spec excludes 35 and 32. The date scramble therefore excludes 36 extra albums as "non-consecutive" and 5 fewer as "review after entry," netting 31 extra exclusions. This is the signature of a chronology error, not a substantive sample restriction.

**Which albums are omitted.** The 31 are listed in `12_phaseB_sample_diff.txt`. Twenty-seven of them are on the study's own 33-album corrected-only list (`results/chart_survival_cohort_difference.csv`); the four not on that list are Harry Styles *Fine Line*, J.Cole *2014 Forest Hills Drive*, Kylie Minogue *X*, and Roddy Ricch *Please Excuse Me For Being Antisocial*. The omitted albums are those whose chart run includes one of the seven misdated year-end pages. Twenty-seven enter in 2008, 2009, 2010, 2015, 2020 or 2021 (the six misdated years with four-week-eligible entries): 6 in 2008, 4 in 2009, 5 in 2010, 6 in 2015, 2 in 2020, 4 in 2021. The other four enter in 2007, 2014 or 2019 and cross a misdated page later in their run. Many are Q4 releases, but the defining feature is a chart run long enough to cross a year-end page — Eminem's *Recovery*, for example, entered in July 2010 and charted long enough to cross the misdated 2010w52 page, which then sorted to the front of its run and became a false "entry." The omission is therefore correlated with chart-run length and release timing, not random. That is a validity threat beyond the change in p-values: the original sample systematically under-represents longer-charting albums, and because the outcome is chart persistence, this is selection on a dimension of the outcome, not merely on a covariate.

**The consequence for the estimates.** Table 3 compares the spec and original samples on the headline specifications.

**Table 3 — Spec sample (338) versus original sample (307)**

| Specification | Original 307 | Spec 338 | Change |
|---|---|---|---|
| Continuous score × week 2 | −0.04503 (p 0.0419) | −0.05332 (p 0.0129) | more negative |
| Continuous score × week 3 | −0.04136 (p 0.0416) | −0.05092 (p 0.0109) | more negative |
| Continuous score × week 4 | −0.02991 (p 0.1333) | −0.03964 (p 0.0439) | more negative, crosses 0.05 |
| Joint score × week | χ²(3) = 5.3062, p 0.1507 | χ²(3) = 7.5017, p 0.0575 | smaller p |
| Categorical high − medium (w4) | −0.08904 (p 0.2315) | −0.15825 (p 0.0385) | more negative, crosses 0.05 |
| Categorical joint 6 df | χ²(6) = 8.9829, p 0.1745 | χ²(6) = 13.1689, p 0.0404 | crosses 0.05 |
| Top-40 week-4 | −0.03771 (p 0.0932) | −0.05019 (p 0.0261) | more negative, crosses 0.05 |
| Top-40 joint | χ²(3) = 5.6925, p 0.1276 | χ²(3) = 8.4736, p 0.0372 | crosses 0.05 |
| Jump-exclusion week-4 | −0.01179 (p 0.4706) | −0.01835 (p 0.2496) | more negative, still null |
| Album-level rating | −0.029914 (p 0.0829) | −0.039635 (p 0.0200) | more negative, crosses 0.05 |

Sources: `12_phaseB_consequences.txt`, `12_phaseB_models.txt`, `12_phaseB_checks.txt`; original values from the result files named in Table 1.

**What this means.** The sample error biases the week-4 association toward zero. In the spec sample the week-4 continuous estimate, the categorical high−medium contrast, the top-40 estimate and the album-level estimate are all nominally significant at the 5% level under the literal K = G+p convention. The study's statement that the estimates are "never distinguishable from zero" is therefore not a property of the data under the specified chronology; it is a property of the mis-built sample.

**But the association is not robust.** The jump-exclusion sensitivity attenuates the spec week-4 coefficient from −0.0396 to −0.0184 and raises p to 0.2496 (K = G+p) / 0.1832 (K = p). The study's own caution about the week-2 jumps is correct. The correct conclusion is not "the association is significant"; it is "the association is negative and nominally significant in the full sample, but it is not robust to the approved exclusion of implausible week-2 jumps."

### 4.2 The two-week retention sample is wrong and not nested (discrepant, material)

**The numbers.** Original: 573 albums / 1,146 album-weeks. Spec: 601 albums / 1,202 album-weeks. Sources: `results/retention_two_week_construction.csv`, `04_samples.txt`, `12_phaseB_models.txt`.

**The structure.** The two samples are not nested:

- 29 albums are in the spec sample but not the original.
- 1 album is in the original but not the spec: Juice WRLD, *Fighting Demons* (rating 6.5, reviewed 2021-12-20).

Sources: `12_phaseB_checks.txt`, `12_phaseB_twoweek.txt`.

**The mechanism.** The same date scramble operates in both directions:

- **False negatives (29 albums).** The misdated year-end page sorts to early January, so the original's date-based "first appearance" can be a later page, or the misdated page can break the `chart_week_index` difference of 1. The album is then excluded as "not consecutive" or "review after entry" even though its first two pages are consecutive in page order. Example: Adele, *25* — page_seq 623–628 are consecutive; `chart_week_index` runs 623, 624, 625, 626, **574**, 627 because the misdated 2015w53 page (page_seq 627) has the early date 2015-01-02. The original's date sort puts page 627 first, so its first two appearances are `chart_week_index` 574 and 623 — not consecutive — and the album is excluded at the consecutiveness step. The spec puts page 623 first and includes the album.
- **False positive (Juice WRLD).** The album's true pages are 2021w51 (page_seq 939) and 2022w1 (page_seq 941). The intervening 2021w52 page (page_seq 940) is misdated to 2021-01-01, so in the date-ranked chronology the two appearances are `chart_week_index` 939 and 940 — consecutive. In page order they differ by 2, so the album has a genuine one-week gap and is correctly excluded by the spec. The original wrongly includes it.

This is the cleanest evidence that the date-based index is not a chronology: it both removes true consecutive runs and manufactures false ones.

**The consequence for the estimates.** The original two-week A model gives β₂ = −0.02761 (SE 0.017615, p 0.1176). The spec sample gives β₂ = −0.03338 (SE 0.017324, p 0.0545 under K = G+p; p 0.0065 under K = p). Restricting the spec-built table to the 572 albums common to both sets reproduces the original coefficient to 3×10⁻⁵ (−0.027643 vs −0.02761), confirming that the model implementation is sound and the residual difference is the single Juice WRLD album (`12_phaseB_models.txt`, `12_phaseB_kconvention.txt`). The original's two-week estimate is again attenuated toward zero.

**Funnel comparison.** The original excludes 57 albums at the consecutiveness step and 59 at the review-before-entry step; the spec excludes 24 and 64. The date scramble therefore excludes 33 extra albums as "non-consecutive" and 5 fewer as "review after entry," netting 28 extra exclusions (29 spec-only minus 1 original-only).

### 4.3 The study summary's "0 overlap / practical impact nil" check is misdirected (discrepant, material)

The study summary says:

> "A check shows 0 overlap between either sample and the 33 corrected-only albums and 0 entries dated on a misdated page, so the practical impact appears nil — but the rebuild itself was not performed." (`notes/study-summary.md` lines 243–247; repeated at lines 353–359)

The check asks whether the 307/573 samples **contain** any of the 33 corrected-only albums. They do not. But the relevant question is whether the 307/573 **omit** albums that the corrected chronology includes. They do: 27 of the 31 omitted four-week albums are on the 33-album corrected-only list, and the other 4 are also affected by the date scramble (`12_phaseB_models.txt`). The "0 overlap" result is therefore evidence **for** the error, not against it. The practical impact is not nil: it is 31 four-week albums and 30 two-week albums (29 spec-only plus 1 original-only), and it changes the week-4 inference from p = 0.133 to p = 0.044 (K = G+p).

This is a documentation/interpretation error, not a new analysis error, but it is material because it caused the open item to be treated as low priority.

### 4.4 "Never distinguishable from zero" is not supported (discrepant, material)

The study summary's overall conclusion says:

> "Point estimates for the continuous score are small, negative and never distinguishable from zero." (`notes/study-summary.md` §5)

Under the spec sample:

- Continuous score × week 2: p = 0.0129 (K = G+p) / 0.0041 (K = p).
- Continuous score × week 3: p = 0.0109 / 0.0033.
- Continuous score × week 4: p = 0.0439 / 0.0199.
- Categorical high − medium at week 4: p = 0.0385.
- Top-40 week-4: p = 0.0261.
- Album-level rating: p = 0.0200.

Every one of these is below 0.05 under the literal K = G+p convention, and the continuous ones are below 0.05 under both conventions. "Never distinguishable from zero" is false under the specified chronology.

The correct statement is narrower: the estimates are small and negative; the week-4 continuous and high−medium contrasts are nominally significant in the full spec sample; but the association is attenuated to insignificance when the 13 week-2-jump albums are excluded (p = 0.2496 / 0.1832), so it is **suggestive and fragile**, not a reliable association and not a clean null.

**The overstatement is also an internal inconsistency.** Even on the original sample, the week-2 and week-3 coefficients have p = 0.0419 and 0.0416 (`results/retention_baseline_coefficients.csv`), so "never distinguishable from zero" already contradicts the study's own Stage 1 table and its §4 acknowledgment that "the week-2/3 estimates are nominally significant but not jointly." The spec sample widens the inconsistency by adding week 4. The study summary's §6 claim that the week-4 null is "stable in sign and significance" across specifications is likewise not supported under the spec sample: the week-4 p-values range from 0.020 to 0.250, with three of the five specifications below 0.05 (primary 0.044, top-40 0.026, album-level 0.020), one at 0.0545 (two-week week 2), and one at 0.250 (jump exclusion).

**The joint test is convention-dependent.** The joint score × week test is χ²(3) = 7.5017, p = 0.0575 under K = G+p, and χ²(3) = 10.0321, p = 0.0183 under K = p. It crosses 0.05 only under the within-only convention. The two-week A test is similar: p = 0.0545 (K = G+p) / 0.0065 (K = p). The individual week-4 coefficient crosses under both conventions, but the joint evidence does not. This nuance should be stated rather than resolved by choosing the more favorable convention after the fact.

### 4.5 Phase A joint-test error in `v09_robustness.py` (verifier error, corrected here)

**What went wrong.** `v09_robustness.py` built the restriction matrix for the top-40 and jump-exclusion joint tests with three identical rows instead of three unit rows. The matrix had rank 1, but the Wald statistic was evaluated with `pinv` and referred to a χ²(3) distribution. The result was a too-small statistic and a too-large p-value. The individual coefficients and their standard errors were unaffected.

**Corrected values** (`12_phaseB_checks.txt`):

| Test | Phase A reported | Corrected | Original/reconstruction |
|---|---|---|---|
| Top-40 joint, spec 253 | χ²(3) = 6.9577, p 0.0733 | χ²(3) = 8.4736, p 0.0372 | — |
| Top-40 joint, reduced 230 | — | χ²(3) = 5.6925, p 0.1276 | original 5.6925, p 0.127569 |
| Jump-exclusion joint, spec 338 | χ²(3) = 3.0530, p 0.3835 | χ²(3) = 5.5343, p 0.1366 | — |
| Jump-exclusion joint, reduced 307 | — | χ²(3) = 3.9366, p 0.2684 | — |

The reduced-230 top-40 value matching the original's 5.6925 / 0.127569 confirms that the corrected machinery is right.

**Materiality.** The primary joint test (score × week in the main model) was computed in `v06_models.py`, not `v09`, and is unaffected. The individual coefficients in the top-40 and jump-exclusion sections are unaffected. The correction changes the top-40 joint p from 0.0733 to 0.0372 (it becomes nominally significant) and the jump-exclusion joint p from 0.3835 to 0.1366 (still non-significant). It does not change any Phase A conclusion of substance, but Phase A's section 10.2 and 10.3 joint p-values are wrong and should be read from this table. `phase-a.md` is preserved unchanged, as required.

**Lesson.** A Wald restriction matrix must have one unit row per restriction; `pinv` silently masks rank deficiency. The original project's `mistakes.md` records a similar rank-deficiency episode (2026-11-27), so this is a recurring failure mode worth a standing check.

---

## 5. Unresolved and not verified

| Item | Status | Materiality |
|---|---|---|
| Exact original two-week model including Juice WRLD | The spec-built table excludes Juice WRLD, so the reconstruction uses 572 of the original 573 albums. The residual is 3×10⁻⁵ in the coefficient and 5×10⁻⁶ in the SE. I did not rebuild the original two-week table with Juice WRLD included. | Not material; the residual is negligible and the direction is clear. |
| Original feasibility count 1,133 vs corrected 1,166 | The mechanism is clear (date-based pre-entry classification) and the corrected 1,166 is verified. I did not reproduce the original 1,133 because it depends on the prohibited date-based construction. | Not material to the retention estimates; the survival cohort is already on the corrected count. |
| Linear-trend comparison on the reduced 307 sample | Phase A reports the spec-sample linear trend (−0.01165, p 0.0504); I did not re-run it on the reduced 307. The original reports −0.0086, p 0.152. The difference is consistent with the sample difference. | Not material; the linear trend is a comparison, not the primary specification. |
| Decomposition of the 31-album influence | I quantified the pooled change and the 31-album-alone coefficient, but did not decompose the contribution album by album. | Not material; the aggregate diagnosis is sufficient. |
| Review–album matching and source unit figures | Cannot be verified from the approved inputs. I verified only that the panel is an exact, complete subset of the cleaned chart pages (rank and units agree on every row; no matched-entity chart appearance is missing). | A limitation of the verification, not a finding against the study. |
| Original influence diagnostic | Phase A re-ran album-level leave-one-out refits (338 models) and found no sign flip; the original's influence file is consistent. I did not re-run the original's exact dfbeta procedure (which `mistakes.md` says was invalid and replaced by refits). | Not material; both approaches agree on the qualitative conclusion. |

---

## 6. Scope limitations (accepted, not discrepancies)

These are limitations the study already states or that are inherent in the design. They are not errors and do not by themselves undermine the stated question.

1. **Era is collinear with calendar period.** Top-40 runs to 2016w24; top-10 from 2016w25 to 2024w13; top-20 from 2024w14. The era coefficient cannot separate chart depth from period. Any "era difference" is simultaneously a depth and a period difference. The study says this; it should travel with every era statement.
2. **Retention is conditional on four-week survival.** The sample is 56% of the two-week sample and over-represents albums with larger initial consumption (mean entry units 354k vs 251k). This is a selection effect, not a defect in the estimand.
3. **2004–2005 entries are excluded from retention** because the source publishes no entry-week units (112 entities). Retention results apply to 2006–2023 entries.
4. **Top-20 entries are almost absent.** Zero in the four-week retention sample; three in the survival risk set (descriptive only, excluded from the logits).
5. **No multiplicity adjustment** across approximately 65 inferential tests. Individual 5% statements should be read with that in mind.
6. **No equivalence bound or power calculation.** The study cannot claim the score is useless for prediction; it can only report the associations and their uncertainty.
7. **Units are estimated global consumption, not audited sales.** The source figures are what they are.
8. **The review data end in 2023-07**, so entries after that are sparse (2 in 2025, 1 in 2026).

**One scope-implementation gap.** The specification states the population clearly (four-week chart survivors with pre-entry reviews at the published depth). The original's sample construction did not implement that population correctly: it produced a narrower, non-randomly selected 307 instead of 338. This is not a problem with the scope statement; it is a problem with the sample's fidelity to it. It does not change the Stage 0 verdict: the pivot away from a before/after design was a defensible response to the data, and the revised question is answerable within its stated population. It does mean the original sample under-implemented that population.

---

## 7. Materiality assessment

**Material (changes a headline inference):**

- The four-week sample (307 vs 338) and the two-week sample (573 vs 601, non-nested).
- The resulting change in the week-4 continuous p-value (0.133 → 0.044 / 0.020), the categorical high−medium p-value (0.232 → 0.0385), the top-40 p-value (0.093 → 0.026) and the album-level p-value (0.083 → 0.020).
- The falsity of "never distinguishable from zero" under the spec sample.
- The misdirected "0 overlap / practical impact nil" check, which kept the open item low priority.
- The non-random selection of the original sample (albums whose runs cross a misdated year-end page are omitted), which is a validity threat independent of the p-values.

**Material but already acknowledged by the study (the study's caution is correct):**

- The week-2-jump fragility. The spec sample confirms it: β₄ falls to −0.0184 (p 0.2496 / 0.1832) when the 13 jumps are excluded. The study's warning should be retained and strengthened.
- The era/period collinearity.
- The conditional-on-survival selection.
- The absence of a multiplicity adjustment and an equivalence bound.

**Not material:**

- The AIC definitional difference.
- The within-R² difference (0.610 original vs 0.5695 spec) — consistent with the sample difference, not a definitional one; I did not re-derive it on the reduced sample, and the coefficients are the decisive comparison.
- The linear-trend comparison (secondary).
- The exact two-week reconstruction residual (3×10⁻⁵).

**Verified and unaffected:**

- The chart-survival models and cohort.
- The chronology reconstruction and the seven misdated pages.
- The algebraic album-level identity.
- The fixed score cutoffs and the categorical direction.
- The absence of a U-shape.

**Overall.** The study's substantive conclusion — a small negative association, no U-shape, flat survival — is broadly right in direction. Its inferential conclusion — "never distinguishable from zero" and "limited evidence" — is not supported under the specified chronology. The corrected sample shows a small negative week-4 association that is nominally significant in the full sample but fragile to the approved jump exclusion. That is a weaker claim than "significant" and a stronger claim than "null."

---

## 8. How the conclusions should be restated

The researcher controls the wording. The following is a recommendation, not a decision.

**Replace** "Point estimates for the continuous score are small, negative and never distinguishable from zero" **with** something like:

> "In the spec-conformant sample, higher review scores are associated with somewhat faster relative decline over the first four weeks on the chart. The week-4 continuous estimate is −0.040 log points per rating point (p = 0.044 under the literal CR1 convention, p = 0.020 under the within-only convention), and the high-versus-medium categorical contrast is −0.158 (p = 0.039). The association is small and is attenuated to insignificance when the 13 albums with a week-2 jump of at least 2× are excluded (β = −0.018, p = 0.250), so it is suggestive rather than robust. There is no evidence of a U-shape (curvature p > 0.5), and chart survival is flat in score at weeks 2–4 (odds ratios 0.98–1.02). These are conditional associations among four-week chart survivors, not causal effects of reviews."

**Retain** the survival conclusion as verified: no detectable score–survival association; top-10 entries are much less likely to remain listed, but that is also a period/depth difference.

**Retain and strengthen** the jump-exclusion caveat: it is the main threat to the week-4 association in both samples.

**Correct** the open item #7 in `notes/study-summary.md`: the retention samples are not merely "probably unaffected"; they are affected. The four-week sample omits 31 eligible albums and the two-week sample omits 29 and includes 1 it should exclude. Rebuild both under the `(year, week)` page sequence and re-run Stages 1–3 before treating the Stage 1–3 numbers as final.

**Report both K conventions** and pre-specify which one is primary. The individual week-4 coefficient crosses 0.05 under both; the joint test and the two-week test do not. The choice should not be made after seeing the results.

**Do not** describe the corrected result as a confirmed quality-signalling effect. The design is observational, the sample is selected on survival, the era is collinear with period, and the association is fragile to a defensible exclusion. "Suggestive but not robust" is the honest description.

---

## 9. Limitations of this verification

- I did not verify the review–album matching or the source unit figures; those require the raw review data and the scraped pages, which are outside the approved Phase A inputs. I verified that the panel is an exact, complete subset of the cleaned chart pages for matched entities.
- The spec sample is my reconstruction from `(year, week)` page order. It agrees with the original Stage 4 chronology and with the original's own 33-album correction list, which is strong corroboration, but it is still a reconstruction. The 31-album diagnosis is supported by the exact reproduction of every original estimate when those 31 are dropped, which would be an implausible coincidence if the diagnosis were wrong.
- I did not re-run the original's full Stage 1–3 pipeline; I reproduced its estimates from the spec-built week tables. The reproduction is exact on the original album set, which is the relevant check.
- The two-week reconstruction uses 572 of the original's 573 albums because the spec-built table excludes Juice WRLD. The residual is negligible, but it is a residual.
- I did not re-verify the original's influence diagnostic album by album; Phase A's independent leave-one-out refits agree qualitatively.
- I did not assess the original's figures or the LOWESS curve beyond the Phase A checks.
- The Phase A `v09` error is my own; it is corrected here, and the original study is not responsible for it.
- No causal claims are made. All results are conditional associations.

---

## 10. Phase B file manifest

**Code** (`verification/independent/`):

| File | Purpose |
|---|---|
| `v12_phaseB_sample_diff.py` | 307 vs 338 diagnosis; per-album page sequences |
| `v13_phaseB_consequences.py` | Primary model on 338, 307, and the 31 omitted albums |
| `v14_phaseB_models.py` | Categorical, top-40, jump-exclusion, album-level, two-week |
| `v15_phaseB_checks.py` | Two-week symmetric difference; corrected joint tests; AIC |
| `v16_phaseB_twoweek.py` | Juice WRLD mechanism; two-week non-nesting |
| `v17_phaseB_kconvention.py` | CR1 K = G+p vs K = p on both samples |

**Outputs** (`verification/independent/outputs/`):

| File | Contents |
|---|---|
| `12_phaseB_sample_diff.txt` | Page-date audit; 31-album list with page sequences |
| `12_phaseB_consequences.txt` | 338 / 307 / 31-album primary fits |
| `12_phaseB_models.txt` | All robustness specifications, spec vs reduced |
| `12_phaseB_checks.txt` | Two-week difference; corrected joint tests; AIC |
| `12_phaseB_twoweek.txt` | Juice WRLD page sequence; two-week extras |
| `12_phaseB_kconvention.txt` | Both CR1 conventions, both samples |

**Reproducibility record:** `hashes_phaseB.txt` — SHA-256 of the six Phase B outputs; all identical across two runs on 2026-12-01.

**Original files cited:** `src/06_merge_reviews.py` (lines 429–430, 448), `src/08_build_retention_sample.py` (lines 61–63, 87, 184, 223), `results/*.csv` as named in the tables, `notes/study-summary.md`, `mistakes.md`.

---

## Appendix A — The 31 omitted four-week albums

From `12_phaseB_sample_diff.txt`. The list is the set difference `spec 338 − original 307`; there are no albums in the original set that are absent from the spec set.

| Artist | Album | Rating | Entry year | On 33-list? |
|---|---|---:|---:|---|
| Abba | Voyage | 7.4 | 2021 | yes |
| Adele | 25 | 7.3 | 2015 | yes |
| Adele | 30 | 8.2 | 2021 | yes |
| Beyoncé | I Am... Sasha Fierce | 5.7 | 2008 | yes |
| Coldplay | A Head Full Of Dreams | 4.8 | 2015 | yes |
| Coldplay | Viva La Vida Or Death And All His Friends | 6.9 | 2008 | yes |
| Ed Sheeran | Equals | 3.6 | 2021 | yes |
| Ellie Goulding | Delirium | 7.2 | 2015 | yes |
| Eminem | Music To Be Murdered By | 5.5 | 2020 | yes |
| Eminem | Recovery | 2.8 | 2010 | yes |
| Enya | Dark Sky Island | 7.1 | 2015 | yes |
| Foo Fighters | Greatest Hits | 7.0 | 2009 | yes |
| Guns n' Roses | Chinese Democracy | 5.8 | 2008 | yes |
| Harry Styles | Fine Line | 6.0 | 2019 | no |
| J.Cole | 2014 Forest Hills Drive | 6.9 | 2014 | no |
| Justin Bieber | Purpose | 6.2 | 2015 | yes |
| Kanye West | My Beautiful Dark Twisted Fantasy | 10.0 | 2010 | yes |
| Kings Of Leon | Come Around Sundown | 3.6 | 2010 | yes |
| Kings Of Leon | Only By The Night | 3.8 | 2008 | yes |
| Kylie Minogue | X | 6.6 | 2007 | no |
| Metallica | Death Magnetic | 4.9 | 2008 | yes |
| Muse | The Resistance | 5.9 | 2009 | yes |
| Nicki Minaj | Pink Friday | 6.5 | 2010 | yes |
| Olivia Rodrigo | Sour | 7.0 | 2021 | yes |
| Rihanna | Loud | 7.6 | 2010 | yes |
| Rihanna | Rated R | 6.1 | 2009 | yes |
| Roddy Ricch | Please Excuse Me For Being Antisocial | 6.9 | 2019 | no |
| Snow Patrol | Up To Now | 5.1 | 2009 | yes |
| Taylor Swift | Evermore | 7.9 | 2020 | yes |
| The Killers | Day & Age | 5.9 | 2008 | yes |
| The Weeknd | Beauty Behind The Madness | 7.2 | 2015 | yes |

**Composition of the 31:** 9 low, 19 medium, 3 high; 23 top-40, 8 top-10. Adding them to the 307 gives the spec 338: 82 low, 169 medium, 87 high; 253 top-40, 85 top-10.

**Run-crossing pattern:** 27 of the 31 enter in 2008, 2009, 2010, 2015, 2020 or 2021 — the six misdated years (of the seven) that also have four-week-eligible entries. The other four enter in 2007, 2014 or 2019 and cross a misdated page later in their run. The defining feature is a chart run that includes a misdated year-end page, not the release quarter: several omitted albums (e.g. Eminem *Recovery*, entered July 2010; Coldplay *Viva La Vida*, entered June 2008) are mid-year entries with long runs.

---

## Appendix B — Reproduction of original estimates on the original set

Full table from `12_phaseB_models.txt` (reduced = original album set; spec = 338):

| Model | Spec estimate | Reduced estimate | Original published |
|---|---:|---:|---:|
| Continuous β₂ | −0.05332 (p 0.0129) | −0.04503 (p 0.0419) | −0.045031 (p 0.041906) |
| Continuous β₃ | −0.05092 (p 0.0109) | −0.04136 (p 0.0416) | −0.041363 (p 0.041554) |
| Continuous β₄ | −0.03964 (p 0.0439) | −0.02991 (p 0.1333) | −0.029914 (p 0.133338) |
| Continuous joint | χ² 7.5017 (p 0.0575) | χ² 5.3062 (p 0.1507) | χ² 5.3062 (p 0.150699) |
| Categorical joint 6 | χ² 13.1689 (p 0.0404) | χ² 8.9829 (p 0.1745) | χ² 8.9829 (p 0.174543) |
| Categorical high − medium | −0.15825 (p 0.0385) | −0.08904 (p 0.2315) | −0.089037 (p 0.231467) |
| Top-40 β₄ | −0.05019 (p 0.0261) | −0.03771 (p 0.0932) | −0.037712 (p 0.093230) |
| Top-40 joint | χ² 8.4736 (p 0.0372) | χ² 5.6925 (p 0.1276) | χ² 5.6925 (p 0.127569) |
| Jump-exclusion β₄ | −0.01835 (p 0.2496) | −0.01179 (p 0.4706) | −0.011795 (p 0.470569) |
| Album-level rating | −0.039635 (p 0.0200) | −0.029914 (p 0.0829) | −0.029914 (p 0.082869) |
| Two-week A β₂ | −0.03338 (p 0.0545) | −0.027643 (p 0.1172) | −0.027610 (p 0.117582) |

The reduced two-week row uses 572 albums, not 573, because the spec-built table excludes Juice WRLD; the residual is 3×10⁻⁵ in the coefficient.

---

*End of Phase B audit. Phase A findings remain unchanged in `verification/reports/phase-a.md`; the one Phase A error is corrected in section 4.5 above.*
