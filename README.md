# Studying the relationship between critical acclaim and the commercial performance of music albums

In this project, I wanted to find out whether critical acclaim is associated with an album's commercial performance. The intuitive idea is that the better an album's reviews, the more likely people are to listen to it, boosting its sales or streams. Some might argue that negative reviews can also attract attention and make people curious about a record — in other words, that *all publicity is good publicity*. I wanted to explore both possibilities, which I formalized into the following hypotheses:

|Hypothesis|Description|
|-|-|
|H0|Pitchfork review scores have no systematic association with albums' commercial persistence.|
|H1|Higher review scores are associated with stronger commercial retention or chart survival.|
|H2|Both unusually positive and unusually negative reviews are associated with better commercial persistence than moderate reviews ("all publicity is good publicity").|

To conduct the study, I needed information on both critical acclaim and commercial performance. The first part wasn't too difficult to find: a [dataset](https://huggingface.co/datasets/mattismegevand/pitchfork) containing 24,738 unique Pitchfork reviews was available on Hugging Face. Pitchfork is a well-known and influential online music publication. Its numerical scores, on a scale from 0 to 10, made statistical analysis easier.

Data on sales were harder to find, as many sources are behind paywalls. Streaming services such as Spotify don't provide comprehensive historical album-level streaming figures through their public APIs. Fortunately, I found [Media Traffic](https://www.mediatraffic.de/previous2.htm), a website with historical weekly charts and estimated global album consumption figures covering 2004–2026. Since these data only cover charting albums, our analysis is limited mainly to commercially successful music. I still considered the question interesting, while acknowledging that the findings might not generalize to all albums.

The analysis was conducted with the help of AI agents using OpenCode. The project had five main stages:

1. Scraping and cleaning the Media Traffic data.
2. Merging the two datasets for reviewed albums and choosing feasible statistical methods.
3. Conducting the analysis itself, in four analytical stages.
4. Independent verification by a separate AI agent, which first replicated the study without access to the original scripts or results, then evaluated the original analysis.
5. Correcting and finalizing the original analysis based on the verifier's findings.

The original idea was to conduct a before-and-after analysis comparing album sales trajectories around the publication of positive and negative reviews. Unfortunately, this had to be abandoned because too few albums had at least two chart observations both before and after the review date. Most albums entered the charts only after their review was published. However, we identified **338 reviewed albums with four consecutive weeks of positive consumption observations**, which allowed us to reshape the question: *Are review scores associated with sales retention and chart survival after an album enters the chart?* We examined both numerical scores and fixed score categories (low, medium and high), as well as running robustness checks on a broader two-week sample and after excluding albums with unusual consumption jumps.

The detailed findings are available in the \[Results at a Glance](notes/results-at-a-glance.md) and the \[Study Summary](notes/study-summary.md). Briefly, higher review scores were associated with slightly faster declines in consumption — the opposite of what I initially expected. The negative association was statistically significant in some specifications, but became smaller and insignificant after excluding albums with unusually large second-week consumption increases. We therefore considered the evidence **suggestive but not robust**, rather than concluding that higher scores genuinely lead to worse sales. We also found no convincing U-shaped pattern and no statistically significant association between review scores and chart survival. None of these results establishes a causal effect of reviews.

## Repository structure

```text
my-analysis/
├── .opencode/agents/verifier.md  # Independent verification agent
├── data/                         # Raw and processed datasets
├── src/                          # Python analysis pipeline
├── results/                      # Tables, estimates and figures
├── notes/
│   ├── results-at-a-glance.md    # Quick overview of methods and key findings
│   ├── study-summary.md          # Detailed guide to the study and findings
│   └── ...                       # Detailed notes by analysis stage
├── verification/
│   ├── verification-spec.md      # Specifications for independent replication
│   ├── verification-protocol.md  # Verification workflow
│   ├── independent/              # Verifier's code and outputs
│   └── reports/                  # Independent findings and final audit
├── plan.md                       # Research plan
├── mistakes.md                   # Error analysis and corrections
├── AGENTS.md                     # General agent instructions
├── pyproject.toml                # Python project configuration
├── REFLECTION.md                 # Personal reflection
└── README.md
```

Start with [results at a glance](notes/results-at-a-glance.md) for a quick overview, the [study summary](notes/study-summary.md) for the detailed analysis, or the [independent audit](verification/reports/final-audit.md) for verification.
REFLECTION.md contains a personal reflection of the difficulties I've faces and what I have learned from this project.



[mistakes.md](mistakes.md) includes the list of errors and correction the agents made.

The personal reflection will be added separately.

