---
course: LLM-SE 2027
assignment: Milestone_2
due: Wed 30 Dec evening
weight: 15%
covers: Units W5 (LLM Programs), W6 Evaluation, W7 (LLM as a Judge)
---
# Milestone 2: AI Component and Evaluation Suite

You will deliver an AI component with typed contracts, structured output and an explicit decomposition. You will also deliver an evaluation suite with a named data distribution and stated acceptance thresholds, **fixed before the implementation is finished**.

M2 is graded against the material learned under W5 (how to engineer LLM-based applications), Evaluation (how to evaluate AI-based applications) and W7 (how to use LLMs for evaluations - LLM judges, rubrics, calibration):

- [W5](../W5/README.md): the LLM as an unreliable typed function, prompt programs with DSPy, retrieval as context assembly.
- [Evaluation I](../evaluation/01%20Evaluation%20I.md) (W6): claims, datasets, thresholds as contracts, regression suites in CI, statistical acceptance.
- W7: LLM judges, calibration against human labels, inter-annotator agreement (κ).

Apply the ideas described in the [W5 lab](../W5/lab.md) on the triage feature to your own project. The requirements common to all projects are in [Project Topics](../project/Project%20Topics.md) §1. 

---

## 1. M2 Objectives

M2 has two goals:

1. **Engineering.** You turn the AI part of your M1 specification into a component with a contract. Then you test the claims your M1 spec made about it, using measurements.
2. **Learning.** In M1, several teams let an agent make most of their decisions, and the documents looked fine. In the interview, though, the students did not always explain those documents without them open. M2 is set up so that you make the decisions yourselves and you predict outcomes before measuring them. It also requires your team to share one vocabulary, and κ measures whether you do. The interview and the checkpoint check five things:

| Code | What we look for in M2 |
|---|---|
| **BL** Self-placement | Each of you knows which Bloom level you have reached in the four M2 topics (§6), and you can show that level without your documents. |
| **PS** Productive struggle | You wrote the first version of the prompt program, the error-handling policy and the thresholds yourselves. You decided between alternatives, and you can say when the second-best option would win. |
| **EF** Expectation failure | You wrote predictions down before you ran anything. At least one of them failed, and you changed an artifact because of it. |
| **OW** Ownership | Your numbers have sources. Your choices are specific to your project. You record the times you overruled the agent. |
| **SU** Shared understanding | Two of you label independently and measure κ. Disagreements are settled and recorded in the glossary. Members review each other's work. |

The documents in §3 provide evidence we will analyze during grading. 
Even if your submission has every deliverable file but we cannot extract evidence of learning along these dimensions, you will not get a high grade.

---

## 2. Rules

1. **Thresholds before the implementation is finished.** Commit the threshold contract (`eval/contract.yaml`, §4.2) and tag the commit `m2-contract` **before** the first full `dev` run of the program you will submit. Git history is the evidence. After the tag, any change to a threshold is an *amendment*, recorded in `eval/contract-changes.md` with the date, the old and new values, the reason and the evidence. Changing a threshold because the system missed it is allowed only if you say so openly in the amendment. You may never change a threshold after seeing `test`.
2. **`test` is scored once.** Develop on `train` and select on `dev`. Score `test` once, with the submitted program, after you have written down your prediction (§4.6). Commit the run as it is, even if it fails a threshold.
3. **Do not use gold labels or answer-bearing fields as input** to the AI component. Dataset content is untrusted input.
4. **Evaluations run offline and reproducibly.** Pin the model to a dated snapshot ID, not an alias. Record the program version (git SHA), the dataset version (hash) and the sampling parameters in every run.
5. **Ownership rotates.** At least one ownership area changes hands between M1 and M2 (Project Topics §1.5). The incoming owner explains the outgoing owner's part back to them before the handover is complete (§3.9).
6. **AI use.** Agentic tools are required, as in M1. Commit session logs verbatim (`/export`). A session summary written afterwards does not count as evidence.

---

## 3. What the Submission must Include

Push everything to your project repository by the deadline, and tag the submitted commit `m2`. Paths follow the [monorepo layout](../project/Monorepo%20Workflow.md). If you use a different path, list it in `docs/m2-index.md`.

`docs/m2-index.md` is the entry point. It links every document below and names its **owner** (one person) and its **reviewer** (a different person).

### 3.1 Specification and Decisions (Updated from M1)

| # | Document | Path | Must contain |
|---|---|---|---|
| 1 | Updated specification | `openspec/` | OpenSpec changes for the AI component and the evaluation, including what changed after the data came in. Every M1 requirement that M2 touches is updated, or is marked as unchanged on purpose. |
| 2 | Updated glossary | `docs/glossary.md` | The new terms (degraded modes, rubric labels, failure categories). Each disputed term links to the discussion, PR or κ disagreement that settled it. |
| 3 | ADRs | `docs/adr/` | At least these: **provider and model choice** (switching is a config change); **decomposition of the AI component**; **threshold derivation**; **judge design**. Each has an *Alternatives considered* section with your own reasons, and the condition under which you would switch. When the team departed from an agent's recommendation, one line says so: *"The agent proposed X; we chose Y because Z."* |
| 4 | Updated verifiability | `docs/verifiability.md` | Each AI-related requirement mapped to its claim, its rung on the verification ladder, and the eval artifact that checks it. |

### 3.2 The AI Component

| # | Document | Path | Must contain |
|---|---|---|---|
| 5 | Component code | `services/ai/` (or as in your ADR) | A typed component (Pydantic / Zod at the model boundary) with structured output. It is a DSPy (or equivalent) prompt program with an explicit decomposition. The domain core does not import any LLM SDK. `pyright` / `tsc` is clean. |
| 6 | Decomposition and contracts | `docs/m2-decomposition.md` | A diagram of the steps, each marked **D** (deterministic) or **L** (LLM). For every L step: its signature, its semantic postconditions (at least vocabulary membership and grounding), and its failure policy. Explain why the split falls where it does: where the evidence or the verification changes. |
| 7 | Degradation table | in `docs/m2-decomposition.md` | Each failure mode, its trigger condition, the record it produces and its downstream consequence. The modes are values of your output type. Retries must change something; fallbacks honour the same contract. |
| 8 | First versions | `docs/m2-first-versions.md` | Links to the commits holding the **first version, written without agent help**, of (a) the main signature(s) and (b) the retry/fallback policy. Then the agent's critique (link to the session log), and what you changed and what you rejected. |
| 9 | Compiled program | `artifacts/` | The optimized program (BootstrapFewShot, MIPROv2 or GEPA), committed as a build artifact, with its optimization cost. You read the instructions it produced; any instruction that contradicts your spec is noted in the improvement log. |
| 10 | Tests | `services/ai/tests/` | Tests for every deterministic step and every degraded mode. They use a stub or replayed LM, so the tests never call a live model. |
| 11 | Telemetry | in code | An OpenTelemetry span for every model call, with model ID, tokens, cost and latency as attributes. |

### 3.3 Baseline

| # | Document | Path | Must contain |
|---|---|---|---|
| 12 | Baseline implementation | `services/ai/baseline/` (or `eval/baseline/`) | The simplest credible approach given in your project description, non-LLM where one exists, run through the same harness and scored with the same metric. |
| 13 | Baseline results | `eval/runs/baseline-dev-<date>/` | `dev` scores with confidence intervals, cost and latency. Numbers published by others are reproduced here, or the gap is explained. |

### 3.4 Evaluation Suite

| # | Document | Path | Must contain |
|---|---|---|---|
| 14 | Dataset datasheet | `eval/datasheet.md` | The named distribution, using the [datasheet template](../evaluation/datasheet.md): source, sampling, time window, label provenance, version and hash, split sizes, missing labels, and known leakage. Slices you report on, and why. |
| 15 | Claims table | `eval/claims.md` | Every claim you intend to make about the component (the ones you will defend in the M4 demo). Each has its five parts: property, population, instrument, sample and aggregation, decision rule ([Evaluation I](../evaluation/01%20Evaluation%20I.md) §1.2). |
| 16 | Threshold contract | `eval/contract.yaml` (tag `m2-contract`) | For quality, cost per item and latency: scale, meter, Must (as a lower confidence bound), Plan, Wish, conditions, slice floors, non-regression and budget ([Evaluation I](../evaluation/01%20Evaluation%20I.md) §3.2–3.4). Each number names its source: baseline, human agreement, downstream cost, or capacity. |
| 17 | Contract amendments | `eval/contract-changes.md` | Every change made after the tag, with date, old → new, reason and evidence. Write "none" if there were none. |
| 18 | Harness | `eval/` plus a CLI entry (e.g. `<tool> eval --split dev`) | One command that runs the component on a split, logs every input, output and assembled context, and writes a run folder with metrics, CIs, slices, cost and latency. |
| 19* | Gating policy and CI | `eval/gating.md`, `.github/workflows/` | For each claim, its instrument and decision rule ([Evaluation I](../evaluation/01%20Evaluation%20I.md) §5.6). A CI job runs the regression gate on a small slice, with statistical acceptance and three results (pass, fail, inconclusive). Deterministic code is tested with replay cassettes. CI never retries until green. |
| 20* | Regression set | `eval/sets/regression/` | Must-pass cases, kept separate from the representative sample. Each has *n* runs and a pass count. |
| 21* | Red-team set | `eval/sets/redteam/` | At least 20 items with injected instructions or adversarial content, specific to your domain. Each has the property it tests. They are scored separately from quality. |
| 22 | Runs | `eval/runs/` | All `dev` runs that support a reported number, the paired comparison of the compiled program against the uncompiled one, and the **single** `test` run. |

### 3.5 Team-labelled Dimension and Judge

| # | Document | Path | Must contain |
|---|---|---|---|
| 23 | Rubric | `eval/judge/rubric.md` | The dimension your project description names. Each criterion has a scale and anchored examples taken from real outputs. Keep the history: the rubric before and after the first κ round. |
| 24 | Human labels | `eval/judge/labels/` | Two members label **at least 100 items** independently. The first 30 are labelled alone, with no AI help and no discussion, before the rubric is final. One file per labeller, with labeller and date. |
| 25 | Agreement report | `eval/judge/agreement.md` | κ on the first 30 items, the disagreements and the rubric clause that allowed both readings, the rubric changes, and κ on the remaining items. The rubric is shown to an LLM judge only after this step. |
| 26 | Judge | `eval/judge/` | The judge program. The judge model is different from the generator model, or the ADR explains why that is acceptable (self-preference bias). |
| 27 | Calibration report | `eval/judge/calibration.md` | The judge measured against the human labels on items it was **not** tuned on: agreement, κ, and the error rates per class. State whether the judge is good enough for the claims that depend on it, and for which claims it is the wrong instrument. |

### 3.6 Evaluation Report

| # | Document | Path | Must contain |
|---|---|---|---|
| 28 | M2 evaluation report | `docs/m2-eval-report.md` | See §4.5. |

### 3.7 Process and Learning Records

| # | Document | Path | Must contain |
|---|---|---|---|
| 29 | Team journal | `docs/journal.md` | One entry per session ([format](../project/Team%20Activity%20Journal.md)). The entries include **team** sessions, not only solo sessions with an agent. Every eval run, spike and hook experiment has a **prediction entry** written before it (§4.6). |
| 30 | Improvement log | `improvement-log.md` | Each entry records a failure (of the component, the agent, or your plan), how it was triaged, what changed, and the measurement before and after. Failure categories that surprised you start your failure taxonomy for M4. |
| 31 | Hook experiment | `docs/m2-hook-experiment.md` | One measured experiment on your project's architectural hook (e.g. accuracy, cost and latency against the number of candidates). Write down the hypothesis and the prediction before running it. Then report the result with a Confidence Interval, and what it changed. |
| 32 | Session history | `history/` | Agent sessions exported verbatim and named by date and member. Journal entries link to them. |
| 33 | Ownership and handover | `docs/m2-ownership.md` | Who owned what in M1 and M2, which area rotated, and the handover record: the questions the incoming owner was asked (see the *Questions for a teammate* prompt) and the answers. |

### 3.8 Individual Documents (one per student)

| # | Document | Path | Must contain |
|---|---|---|---|
| 34 | Individual reflection | `docs/reflections/m2-<name>.md` | See §4.7. The claims you make in this document must be grounded with reference to a commit, journal entry, eval run or improvement-log entry. |

---

## 4. Required Contents of Key Documents

### 4.1 Decomposition (`docs/m2-decomposition.md`)

Use the structure of the [W5 lab, Part 1](../W5/lab.md). For every boundary between steps, state what is validated there and what happens if validation fails. 

### 4.2 Threshold Contract (`eval/contract.yaml`)

Write it as code, in the format of [Evaluation I](../evaluation/01%20Evaluation%20I.md) §3.4. Require review by the evaluation owner (CODEOWNERS). Next to each number, add a comment giving its source and the alternative value you considered. 

### 4.3 Claims Table (`eval/claims.md`)

One row per claim. Write the decision rule so it can fail: say which result would mean the claim is false. Say what sample size the rule needs and what difference it can detect at that size.

### 4.4 Agreement and Calibration

Follow this order. Grading checks the order through the commit history.

1. Draft the rubric from about 20 real outputs.
2. Two members label 30 items alone. Compute κ.
3. Look at the disagreements together. For each one, find the rubric clause that allowed both readings. Revise the rubric.
4. Label the rest, up to at least 100 items. Compute κ again.
5. Only then write the judge prompt or program. Tune it on part of the labels and calibrate it on the rest.

A low κ is acceptable if you explain it. It shows that you use a term differently, and the glossary should change as a result.

### 4.5 Evaluation Report (`docs/m2-eval-report.md`)

1. **System under test.** Git SHA, model snapshot, program version, dataset hash, sampling parameters.
2. **Results against the contract.** One row per threshold, with the point estimate, the 95% CI, and the verdict (pass / fail / inconclusive). Include slices and the baseline on the same rows.
3. **Baseline comparison.** Paired, on the same items. Does the AI beat the baseline by enough to justify its cost and latency? If it does not, argue why it should still ship, or say that it should not.
4. **Optimization.** Compiled against uncompiled program, paired, with the optimization cost.
5. **`dev` against `test`.** Both numbers, and the gap between them.
6. **Predictions against observations.** A table built from the journal's prediction entries: predicted, observed, and what you believed that was wrong.
7. **Failure analysis.** Failure categories with counts. A team member categorizes the first items before any agent does (see *Categorize failures yourself first*). 
8. **Red-team results.** Scored separately.
9. **Judge.** κ, calibration, and the claims that depend on the judge.
10. **Threats to validity.** Small samples, label noise, leakage, distribution mismatch with production.
11. **Specification changes.** What the measurements changed in `openspec/` and in the ADRs, with links.

### 4.6 Prediction Entries (in `docs/journal.md`)

Before each eval run, spike or hook experiment, add:

```markdown
**Prediction** (written before the run, <date> <time>, <member>):
`dev` <metric> ≈ __. The 3 most common failures will be: __, __, __.
The baseline will reach __. Cost per item ≈ __; p95 latency ≈ __.

**Observed** (after the run, link to eval/runs/...): ...

**What I believed that was wrong:** ...
```

Do not edit a prediction after the run. If it was wrong, that is useful: record what you learned in the improvement log.

### 4.7 Individual reflection (`docs/reflections/m2-<name>.md`)

The reflection is graded on how specific its evidence is, not on the prose. A reflection that would be true of any team on any project will not be accepted. You may use AI to polish the prose only after you have written the content yourself. Include:

1. **What you owned** in M2, with links, and what you reviewed for others.
2. **Self-placement.** For each of the four topics in §6, the highest Bloom level you can show **without documents**, with one piece of evidence each. Name one level you could not reach at the start of M2.
3. **One decision you made.** The options, the second-best option, and the project-specific condition under which it would have won. Say whether an agent recommended an option, and whether you followed it.
4. **One expectation failure**, with all four parts: the prediction (link to the dated journal entry), the observation (link to the run), the belief you revised, and the artifact you changed.
5. **AI-use assessment.** Which tasks you delegated and why. How you verified the output, and at which level of verification. Which failures occurred and how you triaged them. What was measured before and after each iteration.
6. **Your M1 commitment.** The one thing you said you would do differently in M2: did you do it? Give the evidence, or explain why not.
7. **Your M3 commitment.** One concrete practice, chosen from the [learning prompts handout](../project/ai-learning-prompts.md) or from your own experience.

---

## 5. Using AI to Learn, not only to Produce

You must use AI heavily on M2. The grade, however, rests on what you can explain and defend without your documents. Read [Using AI to Learn, Not Only to Produce](../project/ai-learning-prompts.md) and follow its four rules: **you go first; ask for questions, options and critiques, not decisions; predict before you run; log it.**

The prompts that fit each M2 deliverable:

| Deliverable | Prompts from the handout |
|---|---|
| Signatures, retry/fallback policy (#5–8) | *Critique my first version*; *What must I know before I decide?* |
| ADRs (#3) | *Options without a recommendation*; *Argue for the option I rejected*. Log the condition for switching. |
| Threshold contract (#16) | *Explain a number*; *Design a falsification test* |
| Eval runs, hook experiment (#22, #31) | *Record a prediction before the run* |
| Failure analysis (report §7) | *Categorize failures yourself first* |
| Rubric, labels, κ (#23–25) | *Label before the rubric is final*; *Compare independent definitions* |
| Glossary (#2) | *Compare independent definitions* |
| Ownership handover (#33) | *Questions for a teammate* |
| Reflection, checkpoint preparation (#34–35) | *Quiz me up the ladder*; *Explain-back*; *Find the generic sentences* |

Avoid prompts of the form "write the spec", "fix the failing tests", "which option should we use", "summarize this session for the journal" and "analyze the eval results". The handout gives what to ask instead.

---

## 6. How M2 is Checked

The M2 session follows the same format as M1. Before the session, the grader reviews the artifacts and selects findings. During the session:

- **Self-placement card.** At the start, each of you marks, alone, the highest level you can show now on four topics:
  - **AI component:** contracts, decomposition, failure behaviour.
  - **Prompt program:** signatures, modules, metric, optimization.
  - **Evaluation:** claims, thresholds, statistics, CI gating.
  - **Judge and agreement:** rubric, κ, calibration.
  
The process will be similar to M1 grading.

---

## 7. Submission checklist

- [ ] `docs/m2-index.md` links every document, with its owner and reviewer
- [ ] `openspec/`, `docs/glossary.md`, `docs/adr/` (provider, decomposition, thresholds, judge), `docs/verifiability.md` updated
- [ ] AI component: typed, decomposed, DSPy program, tests with a stub LM, OTel spans, `pyright`/`tsc` clean
- [ ] `docs/m2-decomposition.md` with contracts and the degradation table
- [ ] `docs/m2-first-versions.md` with links to the first versions written without agent help, and the critique
- [ ] Compiled program in `artifacts/`, with a paired comparison against the uncompiled program
- [ ] Baseline implemented and scored on `dev` with the same harness
- [ ] `eval/datasheet.md`, `eval/claims.md`, `eval/gating.md`
- [ ] `eval/contract.yaml` tagged `m2-contract` **before** the first full `dev` run of the submitted program; `eval/contract-changes.md`
- [ ] Harness command; CI regression gate with statistical acceptance
- [ ] Regression set; red-team set (≥ 20 items)
- [ ] `eval/runs/`: the `dev` runs, the paired comparisons and the **single** `test` run
- [ ] Rubric (before and after), two independent label files (≥ 100 items, first 30 blind), `agreement.md`, judge, `calibration.md`
- [ ] `docs/m2-eval-report.md`
- [ ] `docs/journal.md` with prediction entries written before each run
- [ ] `improvement-log.md`, `docs/m2-hook-experiment.md`, `history/`
- [ ] `docs/m2-ownership.md` with the rotation and the handover record
- [ ] One `docs/reflections/m2-<name>.md` per student
- [ ] Submitted commit tagged `m2`
