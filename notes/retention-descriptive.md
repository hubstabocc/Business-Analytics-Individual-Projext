# Workstream: Four-week commercial-retention descriptive analysis

## Status
Descriptive stage complete (2026-11-27). The approved 307-album four-week
sample is built, normalized, described, and plotted. No regression, hypothesis
test, causal claim, or change to `plan.md` in this stage. Stage 1 estimation is
documented separately in `notes/retention-baseline.md`.

> **Correction (2026-12-01) — descriptive sample rebuilt.** Everything below
> this block is the pre-correction record (307 albums). After the year-end
> page-date fix in `src/06_merge_reviews.py` and
> `src/08_build_retention_sample.py`, `src/09_describe_retention.py` was re-run
> on the spec-conformant **338-album / 1,352 album-week** sample. Pre-correction
> outputs are archived in `archive/2026-12-01_pre_chronology_correction/`.
>
> - **Construction:** 1,293 → (112 no entry units) 1,181 → (776 fewer than four
>   rows) 405 → (35 non-consecutive first four pages) 370 → (0 non-positive
>   units) 370 → (32 review not before true entry) 338. The replaced 71/27 steps
>   below reflect the date-based ordering.
> - **Composition:** 82 low / 169 medium / 87 high; 253 top-40 / 85 top-10;
>   entry years still 2006-2023; median initial units 260,000.
> - **Trajectory (index, week 1 = 100):** mean 100.0 / 88.9 / 52.6 / 41.5;
>   median 100.0 / 45.0 / 32.6 / 26.8 at weeks 1-4.
> - **Week 4 by category:** means low 55.7, medium 42.1, high 27.1; medians
>   27.6, 28.5, 24.3 (n = 82 / 169 / 87). The ordering of means is still
>   low > medium > high; medians remain close.
> - **Data quality:** the rebuilt sample has **13** week-2 jumps (not 10), 1
>   partial baseline (Tool) and 16 albums with any flag. The three additional
>   jumps are among the 31 albums admitted by the corrected chronology.
> - **Selection:** 338 of 1,076 pre-entry albums with a first-week unit figure
>   survive four weeks (31.4%); the two-week figure is 601.
>
> The descriptive reading is unchanged: a steep, nonlinear decline; broad
> dispersion; and category differences that are small relative to it.

## Scripts and outputs
- `src/08_build_retention_sample.py`
  → `data/derived/retention_sample_week.csv`,
  `data/derived/retention_album_summary.csv`,
  `results/retention_sample_construction.csv`,
  `results/retention_attrition_by_group.csv`,
  `results/retention_sample_composition.csv`,
  `results/retention_selection_comparison.csv`,
  `results/retention_data_quality_flags.csv`.
- `src/09_describe_retention.py`
  → `results/retention_trajectory_stats.csv`,
  `results/retention_week4_stats.csv`,
  `results/retention_trajectory_shapes.csv`,
  `results/retention_notable_trajectories.csv`,
  `results/retention_initial_units_by_group.csv`,
  `results/retention_sensitivity_excl_flags.csv`,
  `results/retention_descriptive_summary.csv`,
  and the four figures `results/fig_retention_*.png`.

An end-to-end rerun on 2026-11-27 (`08` then `09`) reproduced all 12
`retention_*.csv` files byte-for-byte (identical SHA256); the figures were
regenerated at identical sizes. Raw data were not modified.

## Sample construction
Source: `results/retention_sample_construction.csv` (script 08).

1,293 matched review–album entities → 307 albums / 1,228 album-weeks.

| Step | Excluded | Remaining | Reason |
|---|---:|---:|---|
| Matched entities | — | 1,293 | starting panel |
| First chart week has no units | 112 | 1,181 | all 2004–2005 entries; source has no figures |
| Fewer than four chart rows | 776 | 405 | album left before a fourth week |
| First four rows not consecutive | 71 | 334 | chart exit and re-entry |
| Units missing/non-positive | 0 | 334 | none after entry-units filter |
| Review not before entry | 27 | 307 | review on/after first chart date |

Definitions:
- first chart appearance = earliest `chart_date` observed for the matched
  MediaTraffic entity;
- the first four appearances must be four consecutive global chart weeks
  (`chart_week_index` differs by exactly 1);
- `weekly_units` must be positive in all four weeks;
- the review must be strictly before the first chart date.

Score categories use the fixed matched-review cutoffs (low ≤ 5.7, medium
5.7–7.7, high > 7.7); they were not recomputed. Composition: 73 low, 150
medium, 84 high (`results/retention_sample_composition.csv`).

Era uses the chart depth actually observed at entry: top-40 for first chart
dates on or before 2016-06-18, top-10 from 2016-06-25. The source changes depth
mid-2016 and has no sustained 20-row period. Composition: 230 top-40, 77
top-10. Entry years: 2006–2023; median initial units 243,000.

**Correction (2026-12-01).** The clause "has no sustained 20-row period" is wrong
for the full dataset: pages of depth 20 run from 2024-04-06 onward (39 pages in
2024, all 52 weeks of 2025, 46 weeks of 2026). The sentence was written against the
2006–2023 entry window used by this sample and was not re-checked against the
complete 2004–2026 page series. It does not affect this stage — no album in the 307
sample enters after 2023 — but Stage 4 correctly defines a top-20 era
(`notes/chart-survival.md`). The original sentence is kept for the record.

## Descriptive findings
All numbers below are in `results/retention_trajectory_stats.csv`,
`results/retention_week4_stats.csv`, or `results/retention_trajectory_shapes.csv`
(script 09).

Overall normalized index (week 1 = 100):

| Week | Mean | Median | P25 | P75 |
|---:|---:|---:|---:|---:|
| 1 | 100.0 | 100.0 | 100.0 | 100.0 |
| 2 | 84.3 | 44.9 | 35.8 | 56.3 |
| 3 | 49.6 | 32.3 | 24.5 | 43.5 |
| 4 | 38.9 | 26.2 | 19.8 | 36.1 |

The median decline is steepest between weeks 1 and 2 (−55.1 index points),
then flattens (−12.6, then −6.2). A linear week trend is therefore unlikely to
describe the trajectory well.

Week-4 retention by score category:

| Category | n | Mean | Median | SD | P25 | P75 |
|---|---:|---:|---:|---:|---:|---:|
| Low | 73 | 50.6 | 27.3 | 97.8 | 20.1 | 34.4 |
| Medium | 150 | 39.8 | 27.2 | 69.2 | 20.4 | 38.2 |
| High | 84 | 27.2 | 24.3 | 14.2 | 17.8 | 31.6 |

The category medians are close (24.3–27.3) while the means span 27.2–50.6.
The mean differences are driven by a small number of extreme low/medium
trajectories, not by a broad category shift. High-rated albums have much
smaller dispersion and no week-4 index above 100.

Trajectory shapes: 257 albums decline in all three steps, 49 have at least one
week-on-week increase, and 1 is flat. 11 albums end above 100 at week 4, 8 end
above 150, and 271 end below 50.

Era:
- Top-40: n = 230, mean week 4 = 41.4, median = 25.6, median initial units =
  204,500.
- Top-10: n = 77, mean week 4 = 31.4, median = 28.7, median initial units =
  349,000.

Within-era category medians are not consistently ordered: top-40 low 27.7,
medium 26.0, high 23.4; top-10 low 26.1, medium 30.8, high 27.2. Top-10 cells
contain only 15–46 albums.

## Data quality and outliers
`results/retention_data_quality_flags.csv` (script 08) lists 13 albums:

- **10 albums** have week-2 consumption at least twice week 1. All are in the
  top-40 era. The largest are Coldplay *Mylo Xyloto* (week-2 index 3,696.7),
  Pink Floyd *The Endless River* (2,193.3), and Madonna *Hard Candy* (1,722.7).
  These look like partial or preliminary first-week figures in the source, not
  genuine week-2 surges.
- **1 album** (Tool *10.000 Days*) has a baseline that is actually chart week 2:
  the source lists 2006-05-20 under “10,000 Days” (756,000) and the matched
  entity “10.000 Days” starts on 2006-05-27.
- **2 further albums** have a later week-on-week increase above 50 index points
  without a week-2 jump (Lil Wayne *I Am Not A Human Being*, Mark Ronson
  *Uptown Special*).

A descriptive sensitivity (not an approved exclusion) shows the influence:
full sample mean/median week 4 = 38.9 / 26.2; excluding the 10 week-2 jumps =
29.1 / 25.9; excluding all 13 flagged albums = 28.8 / 25.7. The mean moves by
about 10 index points; the median barely moves. See
`results/retention_sensitivity_excl_flags.csv`.

## Selection and implications for the planned model
Source: `results/retention_selection_comparison.csv` and
`results/retention_attrition_by_group.csv` (script 08).

- 307 of 1,048 pre-entry albums with a first-week unit figure survive four
  consecutive weeks (29.3%); 573 survive two weeks.
- Attrition is differential: 75.0% of top-10-era albums are dropped for having
  fewer than four chart rows, versus 61.1% in the top-40 era.
- The high-rated share rises from 23.4% in the pre-entry-with-units cohort to
  27.4% in the four-week sample; the low-rated share falls from 24.5% to 23.8%.
- Median initial units rise from 91,000 in the pre-entry-with-units cohort to
  243,000 in the four-week sample.

Consequences for estimation:
1. Results are for four-week chart survivors only; selection on chart
   longevity, era, and initial scale is substantial.
2. Mean trajectories are not robust summaries. The 10 extreme week-2 jumps
   should be handled explicitly (keep with influence diagnostics, exclude as a
   sensitivity, or use a different baseline rule); the choice needs approval.
3. The decline is strongly nonlinear; week should probably enter categorically
   rather than as a single linear term.
4. Category differences are small relative to dispersion; power for
   score-by-week interactions is limited, especially in the top-10 era.
5. Era and initial units are confounded: top-10 albums are much larger, and the
   planned era-by-week and ln(S1)-by-week terms may be collinear.
6. The top-40 group includes first-half-2016 entries whose week-4 window crosses
   into the top-10 period. A stricter 2006–2015 robustness sample would avoid
   that overlap.

## Open decisions before estimation
- How to treat the 10 week-2 jumps and the Tool baseline (keep + diagnostics,
  exclude, change baseline, or another rule).
- Week specification (categorical vs linear vs log-time).
- Era definition for robustness (entry-date split vs 2006–2015 only).
- Whether and how to condition on initial consumption, given the selection
  evidence above.

No changes to `plan.md` or the approved design have been made. The open
decisions listed here were resolved before Stage 1: week is categorical in the
baseline (with a linear comparison), and all 307 albums are retained. See
`notes/retention-baseline.md`.
