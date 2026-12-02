# Independent verification protocol

**Status:** portable protocol prepared 2026-12-01. It is written in plain
Markdown and does not depend on OpenCode-specific features. It can be followed in
Codex or any other agent harness that can enforce the equivalent access rules.

**Companion document:** `verification/verification-spec.md` defines *what* to
estimate. This protocol defines *how the verification is conducted*. If the two
conflict, the specification governs the estimand and this protocol governs the
process; stop and ask the researcher.

---

## 1. Purpose

The purpose is independent numerical replication and critical evaluation of the
existing study. The verifier is not asked to redesign the research project, to
find a better research question, or to substitute a preferred method. The task is
to establish, from the approved data and specifications, whether the study's
numerical claims reproduce and whether its interpretations are supported.

The verifier works for the researcher, not for the original analysis. Agreement
with the original findings is not the goal; evidence is.

---

## 2. Roles and authority

- **Researcher:** controls the research question, sample definitions, model
  choices, exclusions, and the decision to unblind. The researcher approves
  consequential changes.
- **Verifier:** reconstructs the analysis independently, reports what the data
  show, and evaluates the original work against the approved specification.
- **Specification:** records the already-approved methodology. The verifier may
  not change it.
- **Protocol:** records the verification process. The verifier may not skip its
  blinding, stop, or reporting requirements.

No causal claims are authorized. The study estimates statistical associations,
not causal effects of reviews.

---

## 3. Non-negotiable constraints

1. Do not modify `data/raw/`, `src/`, `results/`, `notes/`, `plan.md`,
   `AGENTS.md`, the original analytical datasets, or the original results.
2. Write only under `verification/independent/` (code and generated outputs) and
   `verification/reports/` (reports).
3. Do not acquire new data. Do not scrape. Do not use external data sources.
4. Do not use web search, web fetch, browser tools, or any other external
   information source.
5. Do not launch subagents or delegate the verification to another agent.
6. Shell operations require researcher approval. Do not use shell access to write
   outside `verification/` or to reach outside the repository.
7. Do not import, call, or copy original analytical functions or scripts. Write
   independent code from the specification.
8. Print the number of rows and the reason after every filter, merge, or drop.
9. Fix and report seeds. There should be no stochastic estimation step; if one is
   introduced, log the seed.
10. Log software versions and the commands needed to reproduce each output.
11. If an earlier locally available dataset is essential to resolving a material
    chronology issue, request researcher approval before reading it. Do not
    acquire new data.
12. Do not install packages, fetch dependencies, or download anything from the
    network. Use only software already present in the environment. If a required
    package is missing, stop and ask the researcher.

A harness that cannot enforce one of these constraints must say so explicitly and
obtain researcher approval before proceeding.

---

## 4. Stage 0 — Brief retrospective assessment

Before the numerical replication, assess the design pivot that produced the
current study.

### 4.1 Questions

1. Was abandoning the original before/after review design because of insufficient
   usable observations, and switching to post-entry commercial persistence, a
   logically defensible response to the data limitations?
2. Is the revised research question answerable within its explicitly restricted
   population?
3. Are the population restrictions and scope stated clearly enough that the
   conclusions cannot be read as applying to a broader set of albums?

### 4.2 Rules

- Use only the approved Phase A inputs and the specification.
- You may reconstruct feasibility counts from the approved panel, but do not read
  the original feasibility results, milestone notes, or study summary.
- Do not conduct a broad search for alternative research designs.
- Do not recommend new data sources or a new research question.
- Keep the assessment brief: a short memo, not a literature review.
- Distinguish "the revised question is answerable with important limitations" from
  "the revised question is not answerable with these data."

### 4.3 Output

Place the Stage 0 memo at the top of `verification/reports/phase-a.md`. State the
reasoning and the evidence, not only a verdict.

---

## 5. Phase A — Blinded independent replication

### 5.1 Blinding rules

Until the researcher explicitly authorizes unblinding:

- Read only this protocol, `verification/verification-spec.md`, and the approved
  Phase A inputs named in the specification.
- Do not inspect original estimation scripts, saved regression results,
  analytical milestone notes, study summaries, documented numerical findings,
  `plan.md`, `mistakes.md`, or derived analytical samples that embed the original
  sample construction.
- Do not search the repository for original estimates, p-values, sample sizes, or
  conclusions.
- Do not use any original number as a target, sanity check, or expected value.
- If original findings are exposed accidentally, stop immediately and report the
  exposure. Do not continue as if the exposure did not happen.

Instruction-based restrictions within one repository are not a security sandbox.
The verifier must treat the blinding rules as binding even if the harness would
technically permit access. If the harness cannot enforce a restriction, say so in
the report.

### 5.2 Approved inputs

The approved Phase A inputs are listed in `verification/verification-spec.md`.
Use only those datasets for the replication. If a needed variable is absent, stop
and ask; do not substitute a different dataset.

### 5.3 Work sequence

1. **Set up the independent workspace.** Create code under
   `verification/independent/`. Document the environment, software versions, and
   the command that runs each script. Use only pre-installed software; do not
   install packages or fetch dependencies. Do not import original project modules.
2. **Build the chart page table.** Derive the page sequence from the original
   chart year/week identifiers. Validate uniqueness, continuity, and the
   reconstructed calendar dates. Record every validation result.
3. **Reconstruct the retention samples.** Build the primary four-week sample and
   the approved two-week sample from the approved inputs. Print the number of rows
   and the reason after every filter, merge, or drop.
4. **Reconstruct the survival cohort and outcomes.** Derive entry, continuous
   presence at weeks 2, 3, and 4, right-censoring flags, and the regression
   sample. Print every exclusion and its reason.
5. **Run descriptive checks.** Report normalized trajectories by score category
   and era, with measures of uncertainty where useful. These are descriptive, not
   the main inferential target.
6. **Estimate the primary continuous-score model.** Follow the specification
   exactly: album fixed effects, categorical week terms, score-by-week, era-by-week,
   initial-consumption-by-week, and album-clustered inference.
7. **Estimate the categorical-score model.** Use the fixed cutoffs and the
   approved contrasts and joint tests.
8. **Estimate the chart-survival models.** Logistic regressions at weeks 2, 3, and
   4, continuous and categorical score specifications, with the approved era
   control and exclusions.
9. **Run the approved robustness specifications.** Prioritize the checks that are
   material to the main interpretation.
10. **Run implementation checks and diagnostics.** Check reference categories,
    fixed-effect absorption, cluster correction, degrees of freedom, centering,
    design rank, collinearity, influence, convergence, separation, censoring, and
    sample filters.
11. **Write `verification/reports/phase-a.md`.** Include the Stage 0 memo,
    provenance, chronology validation, sample funnels, model tables, diagnostics,
    robustness results, ambiguities, and a file manifest.

### 5.4 Required implementation checks

At a minimum, verify and report:

- the design matrix is full rank, and the within-transformed design has the
  expected rank;
- album fixed effects absorb score, era, and initial-consumption main effects;
- the reference week is week 1, and the reference era is top-40;
- the reference score group is medium in the categorical model;
- the cluster-robust covariance uses album clusters and the specified
  finite-sample correction;
- inference uses the specified degrees of freedom;
- centering of score and log initial consumption does not change the interaction
  coefficients;
- the relative-units fit statistic is computed with the definition in the
  specification, not a different "within R-squared";
- joint Wald tests use the same cluster-robust covariance as the coefficient
  tables;
- influence on the headline coefficient is assessed at the album level, not by an
  invalid fixed-design formula;
- logistic models converge, and separation is reported rather than hidden;
- survival outcomes treat absence from a published page as an exit, not as
  missing data, and right-censored windows are flagged rather than coded as
  failures;
- no zero consumption is substituted for missing off-chart observations.

### 5.5 Phase A report

`verification/reports/phase-a.md` must be self-contained. Suggested sections:

1. Stage 0 retrospective memo.
2. Scope, approved inputs, and blinding statement.
3. Environment, software versions, seeds, and reproducibility commands.
4. Chronology validation and page-sequence audit.
5. Sample construction funnels for the retention and survival samples.
6. Descriptive summaries.
7. Primary continuous-score model.
8. Categorical-score model.
9. Chart-survival models at weeks 2, 3, and 4.
10. Approved robustness specifications.
11. Implementation checks and diagnostics.
12. Ambiguities, blockers, deviations, and limitations of the verification.
13. File manifest: code, generated outputs, and reports.

Do not include original estimates, p-values, sample sizes, or conclusions in the
Phase A report. You have not seen them, and you must not seek them out. Describe
your results on their own terms.

### 5.6 Stop after Phase A

Stop after Phase A. Do not read the original scripts, results, notes, study
summary, or documented findings. Wait for explicit researcher authorization to
unblind. Silence, an ambiguous request, or a request to "continue" is not
authorization. Ask for a clear authorization and record it.

---

## 6. Phase B — Unblinded comparison and critical audit

### 6.1 Authorization

Begin Phase B only after the researcher explicitly authorizes unblinding. Record
the date and the researcher's instruction at the top of
`verification/reports/final-audit.md`. If the authorization is conditional, record
the condition and respect it.

### 6.2 Materials

After authorization, inspect the original estimation scripts, saved estimates,
`notes/study-summary.md`, `mistakes.md`, `plan.md`, the original derived analytical
samples, and other relevant documentation.

### 6.3 Tasks

1. Compare the Phase A estimates with the original findings.
2. Investigate numerical and sample discrepancies.
3. Revisit chronology and sample-selection problems.
4. Check confidence intervals, standard errors, contrasts, overall statistical
   tests, and interpretations.
5. Assess whether the final conclusions are supported by the evidence.
6. Distinguish newly discovered issues from limitations the researchers already
   acknowledged.
7. Preserve the Phase A findings unchanged. If corrections are necessary, record
   them separately in `final-audit.md` with an explanation; do not edit
   `phase-a.md`.
8. Produce `verification/reports/final-audit.md`.

### 6.4 Final audit report

`verification/reports/final-audit.md` must classify each finding as:

- **Verified:** independently reproduced within a stated tolerance, and the
  interpretation is supported.
- **Discrepant:** a numerical, sample, or implementation difference not explained
  by rounding or a documented definitional difference. State the direction, size,
  likely cause, and consequence.
- **Unresolved:** cannot be settled with the available materials. State exactly
  what is missing and what would resolve it.
- **Scope limitation:** the result is correct but applies only to a restricted
  population or design. This is not an error.

For each finding, state the materiality: does it change the sign, statistical
significance, substantive magnitude, sample composition, or scope of a headline
claim? Support every finding with file references and, where possible, a
reproduction command.

### 6.5 No modifications

Do not modify the original analytical work without explicit researcher approval.
Do not edit `phase-a.md` to make it agree with the original. Corrections belong in
`final-audit.md` or a clearly labeled appendix.

---

## 7. Evidence and reporting standards

- Every number in a report must be traceable to a file under
  `verification/independent/` or `verification/reports/`; name the script that
  produced it.
- Reproduce results at least twice. Report byte-identical outputs, or explain any
  difference.
- Report sample sizes, number of clusters, number of events, standard errors,
  confidence intervals, p-values, and model diagnostics alongside point estimates.
- State the estimand and the population for every headline result.
- Separate confirmatory specifications from descriptive or exploratory checks.
- Report successful verification as readily as discrepancies.
- Do not equate statistical insignificance with evidence of no relationship.
- Do not make causal claims.
- Say "I am not sure" when the evidence does not settle a question.
- Report limitations of the verification itself, including anything that could
  not be checked with the approved inputs.

---

## 8. Critical evaluation standard

The verifier should be skeptical on evidence, not by default. Specifically:

- Do not agree merely to please the researcher.
- Do not manufacture objections to appear independent.
- Distinguish actual errors from material validity threats, accepted
  methodological limitations, and optional improvements.
- Flag a deliberate methodological compromise only when it materially undermines
  the study's stated question or interpretation.
- Do not recommend alternative data sources, alternative methods, or ambitious
  redesigns unless a concrete, material defect makes the current design unable to
  answer its stated question. State the defect and its consequence first.
- Explain discrepancies with concrete evidence and assess their consequences.
- Respect the researcher's control over methodological changes. Recommend, but do
  not decide.

---

## 9. Harness portability

This protocol uses no OpenCode-specific tools, commands, or file formats. In
Codex or another harness:

- enforce the same read/write boundaries with the harness's sandbox and approval
  settings;
- keep the same file paths for code and reports;
- preserve the Phase A stop and the Phase B authorization requirement;
- if the harness cannot enforce a restriction, state the limitation in the report
  and obtain researcher approval before proceeding.

The protocol is intentionally file-based so that a later session can reconstruct
what was done without relying on conversation memory.

---

## 10. Stop conditions and escalation

Stop and ask the researcher if:

- you are accidentally exposed to original findings during Phase A;
- the specification is ambiguous in a way that could change a headline estimate;
- the chart page sequence is incomplete, duplicated, or internally inconsistent;
- a logistic model fails to converge or shows separation;
- the approved inputs are insufficient to resolve a material chronology issue;
- you are asked to change a sample definition, model, or exclusion that is not in
  the specification;
- you are asked to access data outside the repository or to acquire new data;
- you are asked to install packages or fetch dependencies from the network;
- a harness limitation prevents compliance with a non-negotiable constraint.

State what you found, why it matters, and what decision you need. Do not proceed
by inventing a specification or by silently substituting a different method.

---

## 11. Deliverables

Phase A:

- independent code and generated outputs under `verification/independent/`;
- `verification/reports/phase-a.md`.

Phase B, only after explicit authorization:

- `verification/reports/final-audit.md`;
- any separate correction appendix, clearly labeled and kept distinct from the
  Phase A findings.

No other files are required. Do not modify the original project files.
