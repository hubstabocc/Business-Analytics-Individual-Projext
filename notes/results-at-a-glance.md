# Results at a Glance

## Data and research question

We combined numerical Pitchfork album reviews with Media Traffic's weekly chart data. Albums were matched mainly by cleaned **artist and album names**, with matching and cleaning decisions documented in [`matching-spec.md`](matching-spec.md) and [`merge-panel.md`](merge-panel.md). Because Media Traffic only records albums while they are charting, our results concern **charted albums**, not music releases in general. Its consumption figures are estimates, not direct Spotify stream counts.

We initially wanted to compare sales before and after a review. That was not feasible: most reviews appeared before the album entered the chart, leaving too few albums with observations on both sides of the review date. Instead, we asked whether **review scores are associated with how well albums maintain commercial performance after chart entry**. We examined both the change in reported consumption among albums charted for four consecutive weeks and the chance of staying on the chart.

For the categorical analysis, we used **low (score ≤ 5.7), medium (5.8–7.7), and high (> 7.7)** review scores. The intention was to compare lower and higher ratings with the middle group, including a possible *“all publicity is good publicity”* pattern. The cutoffs were fixed before model fitting and were **not recalculated** from the final sample.

## Main results

| Analysis | Comparison / outcome | Estimate | p-value | Albums |
|:--|:--|--:|--:|--:|
| **Stage 1: Continuous scores** | Score × week 2 | −0.0533 | **0.013** | 338 |
| | Score × week 3 | −0.0509 | **0.011** | 338 |
| | Score × week 4 | −0.0396 | **0.044** | 338 |
| | Joint score × week test | — | 0.058 | 338 |
| **Stage 2: Score categories** | High vs. medium, week 4 | −0.1583 | **0.039** | 338 |
| | Overall category × week test | — | **0.040** | 338 |
| **Stage 3: Robustness** | Broader two-week sample, week 2 | −0.0334 | 0.054 | 601 |
| | Top-40-chart sample, week 4 | −0.0502 | **0.026** | 253 |
| | Excluding 13 large week-2 jumps, week 4 | −0.0184 | 0.250 | 325 |
| | Album-level regression, week 4 | −0.0396 | **0.020** | 338 |
| **Stage 4: Chart survival** | Still charted through week 2 | 0.984 (OR) | 0.694 | 1,156 |
| | Still charted through week 3 | 0.994 (OR) | 0.876 | 1,156 |
| | Still charted through week 4 | 1.025 (OR) | 0.551 | 1,156 |

*Retention estimates are changes in log consumption relative to week 1 per additional rating point, except for the category comparison. Survival estimates are **odds ratios (OR)**, not comparable regression coefficients. Bold p-values are below 0.05. Stages 1–3 use the project's original CR1 convention; the independent audit discusses an alternative standard-error correction.*

### Stage 1 — Continuous review scores

**Question:** Are higher scores associated with slower declines in consumption? Surprisingly, we found the opposite: higher Pitchfork scores were associated with slightly **faster** declines. Each additional rating point corresponded to approximately **3.9% lower week-4 retention**, and that week-4 coefficient was statistically significant (p = 0.044). However, the overall test of the score relationship across weeks 2–4 narrowly missed significance (p = 0.058).

### Stage 2 — Low, medium and high scores

**Question:** Does the relationship look different for very low or very high scores, as the *“all publicity is good publicity”* idea suggests? The estimated ordering was **low > medium > high** retention, not the expected U-shape. High-rated albums had significantly lower week-4 retention than medium-rated albums (p = 0.039), and the overall category test was significant (p = 0.040). There was **no convincing evidence of a U-shaped pattern**.

### Stage 3 — Robustness checks

**Question:** Does the negative relationship survive reasonable changes to the sample or estimation approach? The broader **601-album two-week sample** included albums that did not stay charted for weeks 3 and 4; its negative estimate was smaller and just missed significance (p = 0.054). The top-40-only analysis still showed a significant negative association, while the album-level regression gave the same week-4 coefficient with a different standard-error calculation. Most importantly, excluding **13 albums with unusually large second-week consumption jumps** roughly halved the week-4 estimate and made it insignificant (p = 0.250). This means the negative association is **suggestive but fragile**—not simply absent, but not consistently reliable either.

### Stage 4 — Chart survival

**Question:** Are higher-scored albums more likely to remain on the chart for two, three or four consecutive weeks? We found **no statistically significant association** at any of these horizons (all p-values > 0.5). Chart era was much more strongly related to survival, partly because a top-10 chart is harder to remain on than a top-40 chart; era also reflects different historical periods.

## Overall conclusion

Higher review scores were associated with slightly **worse short-term consumption retention** in the corrected full sample, contrary to our initial expectation. But the relationship weakened sharply when unusual second-week jumps were excluded. We found neither evidence for the proposed U-shape nor a significant relationship between scores and chart survival. These are **associations among charting albums**, not evidence that reviews cause sales to rise or fall.

For full methods and diagnostics, see the [study summary](study-summary.md). For the chronology error discovered by independent verification, see the [final audit](../verification/reports/final-audit.md).
