# Mistakes.md

A running log of mistakes, how they were discovered, and how they were fixed.
Each entry keeps the analysis honest — the goal is to surface errors, not hide them.

## Entry format

```
### [date] — one-line description
- **What went wrong:** ...
- **How I found out:** ...
- **Fix:** ...
- **Lesson (optional):** ...
```

---

### 2026-11-12 — Ambiguous missing-data report created confusion
- **What went wrong:** When reporting the 2004–2005 extraction results, I said the units
  were "missing" without stating precisely what was missing. The user reasonably understood
  "rows missing" and was confused because all 4,200 rows are visibly present in the file.
  What was actually missing was only the `weekly_units_raw` column values (the source pages
  from that era contain no sales figures at all — verified against the raw HTML).
- **How I found out:** The user manually inspected the data in Excel and saw the rows; only
  after their objection did I clarify that rows were present and only the figures were absent.
- **Fix:** Reports of missing data must name the exact field/element affected, whether the
  rows/observations themselves are present, and the evidence for why (source property vs.
  processing error).
- **Lesson:** "Missing" is meaningless without a referent: missing rows ≠ missing values ≠
  missing source fields. Always state which one.

### 2026-11-27 — Fixed-design dfbeta is invalid with album fixed effects
- **What went wrong:** For the Stage 1 influence diagnostic I first aggregated
  observation-level dfbeta values to the album, then tried the exact fixed-design
  cluster formula `(X'X)^-1 X_g' (I - H_gg)^-1 u_g`. Neither is valid here: each
  album's dummy columns span its four rows, so `H_gg = I` and `I - H_gg` is
  singular. Deleting an album also deletes its fixed effect, which the fixed-design
  formula assumes away.
- **How I found out:** `numpy.linalg.solve` raised `LinAlgError: Singular matrix`
  on the 4x4 within-album block before any output was written.
- **Fix:** refit the 12-column log-relative-units model once per album, leaving that
  album out, and report the exact change in the week-4 score coefficient
  (`results/retention_baseline_influence.csv`).
- **Lesson:** with unit fixed effects, leave-one-unit-out influence must re-estimate
  without that unit's fixed effect; fixed-design dfbeta formulas do not apply.

### 2026-11-27 — Rank-deficient cross-check silently rescaled coefficients
- **What went wrong:** A throwaway verification script used
  `C(album_id) + C(week)` in a patsy formula. Album dummies and the four week
  dummies share the intercept, so the design was rank deficient. statsmodels
  returned arbitrary week-1 terms and meaningless standard errors; only the
  week-2–4 score interactions were still correct.
- **How I found out:** `SingularMatrixWarning: The design matrix is rank-deficient`,
  plus a week-1 SE of 0 and a joint Wald statistic of 830,642.
- **Fix:** dropped the week-1 level (reference week) and cross-checked against the
  hand-built design, which matches to 3.3e-14. The verification script was
  discarded; only the validated script writes results.
- **Lesson:** when album dummies are present, a week factor must omit one level;
  always read rank warnings in verification code rather than trusting the numbers.

### 2026-12-01 — Fit metric initially used a different R² definition than Stage 1
- **What went wrong:** In the shared Stage 3 estimator I first computed "within
  R²" after album-demeaning log retention. That gave 0.805 for the primary
  model, while Stage 1 reports 0.610 from its relative-units regression, which
  does not demean. The two numbers measure different things, so the Stage 3 fit
  table would not have been comparable with `retention_baseline_fit.csv`.
- **How I found out:** Model C in script 13 reproduced the Stage 1 week-2
  coefficient, but the printed R² disagreed with the Stage 1 fit file; the
  mismatch was traced to the demeaning step.
- **Fix:** compute R² and RMSE exactly as script 10 does (log retention on the
  week/interaction terms, no demeaning) and label the columns
  `r2_relative_units` / `rmse_relative_units`. Model C now reproduces
  0.609857 / 0.452838, matching Stage 1.
- **Lesson:** when reusing a reported fit statistic across stages, reproduce its
  exact definition and check a known value, not only the coefficients.

### 2026-12-01 — Chart-date conversion misdated seven year-end pages and hid 33 pre-entry albums
- **What went wrong:** `03_format_chart_dates.py` built `chart_date` by appending the
  page's `year` column to the page label ("January 1" + 2004 → 2004-01-01). For the
  seven final chart pages of 2004, 2008, 2009, 2010, 2015, 2020 and 2021 the label is
  an early-January date that belongs to the *following* calendar year, so the
  constructed dates (2004-01-01 … 2021-01-01) fall before the rest of their own year.
  Any comparison or sort on `chart_date` therefore placed those pages at the start of
  the year instead of the end. Consequence: reviews published in the last days of a
  year were treated as published *after* an album's first chart week, so the
  pre-entry cohort was understated — 1,133 instead of 1,166. The same date-based
  comparison is used by `08_build_retention_sample.py`, so the 307/573 retention
  samples could in principle be affected too.
- **How I found out:** In Stage 4 I ordered the 1,194 pages by `(year, week)` instead
  of `chart_date` and the date sequence went backwards at exactly 7 pages. Recomputing
  pre-entry status with corrected entry dates gave 1,166, i.e. 33 more than the
  documented 1,133. The difference file showed all 33 entered on those seven pages
  (32 albums whose date-based "first appearance" was the mislabelled year-end page,
  plus Paul McCartney *McCartney III*, reviewed 2020-12-23 and first charted on the
  mislabelled 2020 week-53 page).
- **Fix:** Stage 4 derives chronology from `(year, week)` and reconstructs true dates
  as the next page's date minus 7 days for the seven non-monotone pages
  (`src/17_chart_survival.py`, `build_pages`). The cohort is 1,166, the survival risk
  set 1,159, and the regression sample 1,156; the 33-album difference is itemised in
  `results/chart_survival_cohort_difference.csv`. The error and the correction are
  recorded in `notes/chart-survival.md` and in the inconsistency list of
  `notes/study-summary.md`.
- **Verification status:** internal checks pass — 7 pages identified, 33 = 32 + 1,
  0 right-censored outcomes, week-3 survival nests inside weeks 2 and 4. Independent
  verification is still pending. The Stage 1–3 samples were **not** rebuilt under the
  corrected chronology: an inspection found 0 overlap between the 307/573 samples and
  the 33 corrected-only albums and 0 entries dated on a misdated page, so the samples
  are probably unaffected, but this remains an open verification item.
- **Lesson:** a date assembled from a page label plus a year column is not a
  chronology; validate that page dates are strictly increasing in chart order before
  using them for any filter.
