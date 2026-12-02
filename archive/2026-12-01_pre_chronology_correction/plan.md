# Research Plan — Music Reviews and Commercial Performance

**Status:** Revised 2026-11-26. This plan supersedes the original before/after design.
Detailed feasibility evidence is in `results/relative_week_*.csv` and
`notes/merge-panel.md`; the headline sample counts quoted below will be persisted
to `results/` by the first implementation script.

## 1. Research Question

Are Pitchfork review scores associated with differences in albums' commercial
consumption trajectories during their first four consecutive weeks on the Media
Traffic chart, accounting for initial consumption and calendar-period differences?

Two features are of particular interest:

- whether higher-rated albums decline more slowly;
- whether unusually positive or unusually negative reviews are associated with
  different trajectories from moderate reviews.

The analysis estimates **statistical associations, not causal effects of reviews**.

## 2. Why the Original Design Was Abandoned

The original design compared commercial performance before and after review
publication. Media Traffic observes an album only while it is charting, and most
matched reviews precede the album's first chart week. As a result, pre-review
weeks are almost never observed, and a balanced before/after window selects a
small, non-representative group of albums that were already charting when
reviewed.

The feasibility evidence (1,133 pre-entry reviews, 66 with any pre- and post-
review weeks, 7 meeting a strict two-before/two-after requirement) is in
`src/07_profile_relative_weeks.py` → `results/relative_week_*.csv` and
`notes/merge-panel.md`.

The revised design studies **commercial retention after initial chart entry**.
Review publication dates remain essential: they define the eligible cohort
(reviews published before the album first charts).

## 3. Data and Analytical Sample

- **Pitchfork:** [Hugging Face dataset](https://huggingface.co/datasets/mattismegevand/pitchfork).
  Album and artist names, numerical ratings, review dates (`reviewed`), release
  years (`year_released`).
- **Media Traffic:** [historical album charts](https://www.mediatraffic.de/previous2.htm).
  Weekly estimated global album consumption and chart ranks.

Matching rules and data-quality decisions are documented in
`notes/matching-spec.md`, `notes/merge-panel.md`, and `results/merge_report.csv`.
The principal cohort is the set of matched reviews published before the album's
first chart appearance, subject to validation of unique album identifiers and
match quality.

The **primary four-week sample** contains 307 albums with consumption quantities
for four consecutive weeks starting at first chart appearance. It spans
chart-entry years 2006–2023 (2004–2005 has no unit figures). Score and era
composition are documented in the feasibility diagnostics; they are not
duplicated here.

Score categories use the existing matched-review quantile cutoffs
(q25 = 5.7, q75 = 7.7: low ≤ 5.7, medium 5.7–7.7, high > 7.7). These cutoffs are
fixed and must **not** be recomputed on the selected sample. The continuous
rating is the primary regressor; categories are used for description and
nonlinearity checks.

Weekly figures are estimated global consumption, not audited sales.

## 4. Primary Analysis: Four-Week Consumption Retention

For each album, normalize weekly consumption to its first chart week:

$$
R_{it} = 100\,\frac{S_{it}}{S_{i1}},
\qquad t \in \{1,2,3,4\},
$$

where \(S_{it}\) is album \(i\)'s consumption in chart week \(t\) and \(S_{i1}\)
is its initial chart-week consumption. Every album therefore starts at an index
of 100, making proportional trajectories comparable across very different
absolute sales levels.

The primary analysis asks:

- whether higher ratings are associated with better retention;
- whether retention differs across the three score categories;
- whether the score–retention relationship is approximately linear or nonlinear;
- whether low and high scores behave similarly relative to medium scores, as a
  publicity-style pattern would imply.

Report descriptive normalized trajectories by rating category with measures of
uncertainty.

## 5. Proposed Statistical Model

The preferred starting point is a panel regression of log weekly consumption
with album-specific intercepts and score-by-week interactions:

$$
\ln(S_{it}) =
\alpha_i
+ \beta_1 (t-1)
+ \beta_2 \big[\text{Score}_i \times (t-1)\big]
+ \gamma_{\text{era}} (t-1)
+ \theta \big[\ln(S_{i1}) \times (t-1)\big]
+ \varepsilon_{it}.
$$

- \(\alpha_i\) absorbs time-invariant differences in consumption levels.
- \(\beta_1\) is the typical within-album trajectory.
- \(\beta_2\) tests whether the rate of decline varies with the review score.
- \(\gamma_{\text{era}}\) allows era-specific trajectories.
- \(\theta\) allows albums with different initial popularity to decline at
  different rates.

Use album-clustered standard errors. Consider whether chart week should be
categorical rather than linear to capture nonlinear trajectories. Avoid excessive
complexity given the sample size.

An album-level summary is a useful complement:

$$
\Delta_i = \ln\!\left(\frac{S_{i4}}{S_{i1}}\right),
$$

regressed on the review score with initial-consumption and calendar-period
controls. It gives an interpretable estimate of the association between scores
and overall four-week retention.

This specification is illustrative. The final model must be justified during
implementation; if a simpler model is statistically preferable, explain why
before changing the approved approach.

## 6. Initial Popularity and Comparability

Feasibility work found substantial overlap in initial consumption across score
categories (pairwise overlap coefficients roughly 0.77–0.83), so the groups are
reasonably comparable in initial commercial scale.

Nevertheless:

- normalize trajectories;
- control for initial consumption in the statistical model;
- test whether results are sensitive to differences in initial popularity.

Initial consumption is measured **after** the review. Conditioning on it changes
the interpretation to *retention given initial success* rather than the total
review–outcome relationship, and may introduce selection-related bias.
Normalization and controls improve comparability but do not remove unobserved
differences between artists.

## 7. Calendar-Era Differences

Media Traffic chart depth changed over time: top-40 in the earlier period, a
transition in 2016, and top-10 in the later period. Chart depth affects which
albums remain observable and how long they can appear.

Planned response:

1. Include era-specific trajectories in the main model.
2. Run a robustness analysis restricted to the earlier top-40 era.
3. Interpret modern-era estimates cautiously given the smaller sample.
4. Explain explicitly how chart depth affects observability.

Time-invariant era indicators are absorbed by the album fixed effects; era-by-week
interactions, not era main effects, are the relevant terms in the panel model.

## 8. Robustness: Two-Week Retention

Three related comparisons using comparable specifications:

- **A.** Two-week retention among the 573 eligible albums with consumption in the
  first two consecutive chart weeks.
- **B.** Two-week retention restricted to the primary four-week sample.
- **C.** Four-week retention among the primary sample.

A versus B isolates how restricting to longer-charting albums changes estimates;
B versus C isolates the change in measurement horizon. Report effect sizes and
confidence intervals, not only statistical significance.

## 9. Secondary Analysis: Chart Survival

Chart survival is a secondary outcome, using the broader eligible cohort. Test
whether review scores are associated with remaining charted in week 2, through
week 3, and through week 4. A logistic or survival-type model may be used as
feasibility allows.

Account for calendar era and, where available and relevant, initial consumption.
Distinguish genuine chart exits from missing observations or incomplete dataset
coverage. This analysis incorporates albums that disappear before four weeks and
therefore complements the retention analysis.

## 10. Survivor Selection and Interpretation

The primary sample contains only albums that remain charted for four consecutive
weeks. Selection into that sample may be related to review score, initial
popularity, era and other characteristics, and normalization plus controls do not
eliminate it.

Primary conclusions must therefore be stated explicitly for **four-week chart
survivors**, not for all reviewed albums. The two-week analysis and the survival
analysis assess sensitivity to this selection but cannot fully correct it.

Do **not** substitute zero consumption for missing off-chart observations.

## 11. Hypotheses, Interpretation and Falsification

- **H0 — No association:** Review scores are not systematically associated with
  commercial retention trajectories.
- **H1 — Quality signaling:** Higher scores are associated with better retention
  or slower decline.
- **H2 — Nonlinear / publicity-style pattern:** Both unusually low and unusually
  high scores are associated with better retention than moderate scores.

H1 is examined with the continuous score. H2 is examined through categorical
comparisons and/or a nonlinear score specification. A U-shaped relationship would
be consistent with a publicity-style interpretation but would not prove that
reviews caused additional attention or consumption.

Falsification:

- H0 is contradicted by credible evidence of a nonzero association.
- H1 is contradicted by associations inconsistent with its predicted direction.
- H2 is contradicted if negative reviews are associated with worse retention than
  moderate reviews rather than better.

Report effect sizes, uncertainty, model limitations and economically meaningful
interpretations. Do not equate statistical insignificance with evidence of no
relationship.

## 12. Workflow and Independent Verification

The project no longer uses permanently specialized data-engineering and
statistics agents. Work proceeds flexibly across separate OpenCode conversations
under researcher supervision, with one separately designated agent to
independently reproduce and evaluate the study.

The workflow preserves:

- researcher approval of consequential decisions;
- reproducible analytical scripts;
- untouched raw datasets;
- documented transformations and model decisions;
- independent verification of headline results;
- reflection on agent mistakes and methodological corrections
  (`mistakes.md`).

Standing rules and context-management requirements are defined in `AGENTS.md`.
