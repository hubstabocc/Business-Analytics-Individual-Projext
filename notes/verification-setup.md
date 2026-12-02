# Verification setup — status note

**Date:** 2026-12-01

## What was set up

- `.opencode/agents/verifier.md` — primary OpenCode agent for independent
  verification. Edits restricted to `verification/independent/**` and
  `verification/reports/**`; shell requires approval; no external access, network,
  subagents, or package installation.
- `verification/verification-protocol.md` — portable Stage 0 / Phase A / STOP /
  Phase B workflow.
- `verification/verification-spec.md` — blinded Phase A estimands, sample
  definitions, chronology rules, models, and robustness checks.
- `verification/independent/` — empty; intended for the verifier's code and
  generated outputs.
- `verification/reports/` — empty; intended for `phase-a.md` and
  `final-audit.md`.

## Approved Phase A inputs

- `data/derived/analysis_panel.csv`
- `data/derived/mediatraffic_clean.csv`

All other derived analytical samples, `src/`, `results/`, `notes/`, `plan.md`, and
`mistakes.md` are prohibited during Phase A.

## Decisions recorded in the spec

- Categorical week terms are the primary specification; the linear trend is a
  comparison only.
- Era is defined by observed entry-page depth (top40 / top10 / top20).
- Fixed score cutoffs: low <= 5.7; medium 5.8–7.7; high > 7.7.
- Survival models are logistic with an era control and no initial-consumption
  control.
- Only `week2_jump_ge2x` is excluded in the approved outlier sensitivity.

## Status

Setup only. No Stage 0, Phase A, or Phase B analysis has been run. The verifier
must stop after Phase A and wait for explicit researcher authorization before
unblinding.

## AGENTS.md conflicts (not modified)

`AGENTS.md` instructs the agent to read `plan.md` at task start, to source every
number from `results/`, and to write summaries in `notes/` or `mistakes.md`. Those
instructions would breach Phase A blinding or the verifier's write boundary. The
verifier agent prompt suspends them for verification work while keeping the
substantive integrity rules (no edits to `data/raw/`, row-count reporting, fixed
seeds, model-call logging, no causal claims).
