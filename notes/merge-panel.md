# Workstream: MediaTraffic ↔ Pitchfork merge

## Status: merge and diagnostics complete (2026-11-26); post-entry retention
descriptive stage complete (2026-11-27) — see `notes/retention-descriptive.md`

> **Correction (2026-12-01) — chronology fields rebuilt.** Matching, panel rows
> and entity counts below are unchanged, but the panel's time index was rebuilt
> from `(year, week)` page order after the seven misdated year-end pages were
> found. `src/06_merge_reviews.py` now adds `page_seq`, `chart_date_true` and
> `chart_depth`, sets `chart_week_index = page_seq`, and recomputes
> `relative_week` from true dates. The body below is the pre-correction record
> (1,133 pre-entry reviews; `relative_week` range -959 to +1,045). The corrected
> range is -911 to +1,045. Corrected diagnostics
> (`src/07_profile_relative_weeks.py`):
>
> - **1,166 of 1,293 reviews (90.2%) were published before the album's true
>   first chart page**, up from 1,133. Of all 1,293 reviews, 34 have both pre-
>   and post-review chart weeks, 90 are pre-only, 1,132 post-only and 37 at-only
>   (`results/relative_week_summary.csv`); the 1,166 pre-entry reviews are the
>   post-only plus at-only groups. The balanced design remains infeasible: 15
>   reviews have at least two pre and two post weeks anywhere, and only 7 meet
>   the strict ±2 window (`results/relative_week_window_counts.csv`). The
>   date-based counts below (66 both, 1,099 post-only) are superseded — the
>   year-end date scramble had created false pre-week observations.
> - Panel: 1,293 matched pairs / 8,936 rows; unit figures on 7,871 rows;
>   missing on 1,065 (all 2004-2005).
>
> The corrected four-week and two-week samples are 338 and 601, described in
> `notes/retention-descriptive.md` and `notes/robustness.md`.

## Scripts
- `src/05_prepare_mediatraffic.py` → `data/derived/mediatraffic_clean.csv`,
  `results/mediatraffic_cleaning_report.csv`
- `src/06_merge_reviews.py` → `data/derived/analysis_panel.csv`,
  `results/merge_report.csv`

## Decisions implemented
- **2004–2005:** option B — keep all 4,200 rows; `weekly_units` is null because
  the source has no figures. Rank remains usable.
- **Units:** dotted-thousands strings → integer (`weekly_units`); raw kept.
- **weeks_on_chart:** 7,916 `is_new == 1` rows set to 1 (definitional); 7 Eminem
  rows recovered from the trailing `wek NN` typo (13–19).
- **Anomalies fixed only where matched and not 2004–2005:** Billie Eilish
  *Happier Than Ever* and Harry Styles *Fine Line* orphan rows. 35 anomalies
  left unresolved and flagged (30 ambiguous-dash rows, 5 remaining no-dash rows).
- **Matching:** exact → symbol → number → suffix, as in
  `notes/matching-spec.md`. Tie-break: most chart weeks, then lexicographically
  smallest `(artist, album)` (deterministic from 2026-12-01).
- **Multi-review pairs:** choose review closest to the album's chart span,
  tie-break earlier. 15 pairs exist; 0 match, so the rule is inert.
- **`score_category`:** matched-review cutoffs (q25 = 5.7, q75 = 7.7);
  low ≤ 5.7, medium 5.7–7.7, high > 7.7. Review counts: 334 / 647 / 312.
- **`relative_week`:** chart-week index minus review-week index. Week 0 is the
  chart week whose `[chart_date − 6 days, chart_date]` window contains
  `reviewed`; 6 reviews (82 rows) before the 2004 chart start use the nearest
  week. No pre/post window applied.

## Key results
- **1,293 matched review↔album pairs**, covering **8,936 chart rows**.
  - exact 1,288 pairs / 8,827 rows
  - symbol 3 / 102
  - number 0 / 0
  - suffix 2 / 7
- Panel rows by era: 1,065 (2004–2005, units null), 7,559 (2006–2023),
  312 (2024–2026, post-Pitchfork re-entries).
- Units reported on 7,871 panel rows; missing on 1,065 (all 2004–2005).
- Unmatched: 23,429 usable review pairs; 6,697 MediaTraffic entities.
- `relative_week` range: −959 to +1,045.

## Diagnostic 07 (2026-11-26)
Script: `src/07_profile_relative_weeks.py` → `results/relative_week_*.csv`.

- **66 / 1,293 reviews (5.1%)** have both pre and post chart weeks.
  1,099 are post-only, 91 pre-only, 37 at-only.
- **1,133 reviews (87.6%) were published before the album's chart run began**;
  79 (6.1%) after it ended; 81 (6.3%) within it. All 66 "both" reviews are
  within-chart-run reviews.
- 2/2 requirement (≥2 pre and ≥2 post anywhere): **15 reviews / 560 rows**;
  strict ±2 window: **7 reviews / 35 rows**.
- Units-only: 57 both; 2/2 anywhere **12 reviews / 457 rows**; strict ±2
  **5 reviews / 25 rows**.
- Balanced samples over-represent low scores: any-both share 8.1% low vs 4.5%
  medium vs 3.2% high; strict k=2 = 3 low / 1 medium / 3 high.
- 6 reviews from 2002–2003 use nearest week 0 (2004-01-01) because the chart
  starts in 2004; none have pre weeks.

**Implication:** the balanced pre/post window is not viable as the main
analysis. The panel is dominated by reviews published before chart entry, so
pre-periods are mostly unobserved. A design decision is needed: post-entry /
chart-outcome design, unbalanced post-review analysis, or new continuous
sales/streaming data.

## Known issues / limitations
- 5 rows with empty artist remain (unresolved, unmatched).
- 2004–2005 has no unit figures; units analyses lose 1,065 matched chart rows.
- Reviews can be years away from the album's chart run (retrospective reviews,
  catalog re-entries), so some panel rows are far from week 0.
- Chart presence is censored: units/rank observed only while the album charts.
- `year_released` is only a year, so release-date confounding can be controlled
  only coarsely.
- No pre/post window or statistical analysis yet.

## Next
- The design decision was resolved as a post-entry, chart-outcome design. The
  approved 307-album four-week sample is built and described in
  `notes/retention-descriptive.md` (scripts `src/08_build_retention_sample.py`,
  `src/09_describe_retention.py`).
- Await researcher approval on the open decisions listed there (week-2 jumps and
  Tool baseline, week specification, era robustness, initial-units conditioning)
  before any estimation.
