# AGENTS.md — Standing Instructions

These rules apply to all work in this project. Do not deviate without asking.

## Starting rules

1. **Never modify anything in `data/raw/`.**
2. **After every filter, merge or drop, print the number of rows and the reason.**
3. **Every number in a write-up comes from a file in `results/`; name the script that made it.**
4. **Follow `plan.md`. Ask before changing anything in it, and list every analysis choice you make.**
5. **Fix random seeds, and log the prompt, output and model name of every model call.**
6. **No causal claims unless the design supports them. Say "I am not sure" when you are not sure.**

## Context management

- **Keep standing context lean.** Use this file for general rules, not lengthy task instructions or accumulated findings.
- **Retrieve on demand.** Read `plan.md` at the start of a research task. Read only the relevant data documentation, notes, code, and outputs for that task; do not load entire datasets or histories into context unnecessarily.
- **Maintain concise task summaries.** At meaningful milestones, update a workstream note in `notes/` with progress, decisions and reasons, created files, limitations, and unresolved issues. These are working summaries, not full handovers; avoid summaries after every minor action.
- **Handovers are user-triggered.** Create a self-contained Markdown handover in `handovers/` only when explicitly requested. Include completed work, key decisions, relevant file paths, known problems, and next steps. You may suggest a handover when a session becomes unwieldy, but do not initiate one yourself.
- **Do not rely on compaction.** OpenCode may compact conversation history; preserve important findings in project files beforehand through normal milestone summaries. Prefer a new session for each major task and restore context from relevant files, not assumed conversation memory.

## Behavior and critical evaluation

1. **Evaluate objectively.** Assess proposals based on evidence, reasoning, and project objectives. Do not agree merely to please the user, but do not manufacture objections to appear critical.
2. **Criticize selectively and proportionately.** Raise concerns only when they are specific, justified, and materially relevant. Distinguish serious problems from minor limitations or optional improvements. Do not force a pros-and-cons structure or invent weaknesses when an approach is sound.
3. **Be constructive and direct.** Acknowledge sound reasoning without unnecessary qualifications. When identifying a genuine problem, explain its practical consequences and suggest a solution where possible. Do not repeatedly raise limitations that have already been acknowledged unless new information makes them relevant.

## Autonomy and approval

- Within an approved task, carry out routine, reversible work and document meaningful choices. Respect OpenCode's Plan/Build modes and tool-approval controls.
- Ask before consequential decisions: changing the research question or `plan.md`, choosing assumptions that materially change the analysis, making substantial or uncertain sample exclusions or matches, starting bulk external data collection, or changing standing instructions.
- When a decision needs approval, present the available options and their practical consequences without making the choice on the user's behalf.

## Rule growth

- Record meaningful agent errors in `mistakes.md`, including what happened, how it was detected, and how it was corrected.
- When an error suggests a reusable safeguard, propose the **exact wording** of a new standing rule. Do not propose a permanent rule for every isolated or trivial mistake.
- Only after user approval, append the rule under **Added rules**, with a date. Never silently edit, remove, or add standing rules.

## Added rules

- **2026-11-12** — When reporting anything as missing, name exactly what is missing (rows, a
  column's values, or an element absent from the source), and say whether the observations
  themselves are present.

---

## Project structure (background)

- `data/raw/` — the dataset exactly as given; read-only.
- `data/derived/` — everything the code makes from it.
- `src/` — code the agent writes, numbered in the order it runs (`01_*`, `02_*`, ...).
- `results/` — every table and figure, each made by one script.
- `plan.md` — the research question, hypotheses, strategy, and planned workflow; changes require asking first.
- `mistakes.md` — meaningful errors and how they were detected and addressed.
- `notes/` — concise, regularly updated workstream summaries.
- `handovers/` — self-contained task handovers, created only at the user's request.
