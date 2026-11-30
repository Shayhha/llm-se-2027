# Quiz W6 prep: Evaluation I

**Based on** `evaluation/01 Evaluation I.md`. Running example: the W1 triage feature (an LLM fills issue
fields → validated `TriageRecord` → deterministic routing).

**Key idea:** every engineering claim needs evidence. For a non-deterministic (AI) component, the evidence is **statistical**.

## 1. Claims and evidence

| Concept | Meaning |
|---|---|
| **5 parts of a claim** | **Property** (what is claimed) · **Population** (over which inputs) · **Instrument** (how one input is judged) · **Sample + aggregation** (which inputs, combined how) · **Decision rule** (when the evidence is enough). |
| **Unit test** | The simplest case: listed examples, exact check, all must pass. It is binary because every part is binary. |
| **Why AI is different** | The input population is huge, the judge is often a human, and one output is just one sample of many possible outputs. |
| **Verification** | "Building the product right": does it meet the spec. |
| **Validation** | "Building the right product": does the spec meet the real need. |
| **Why evaluation matters more with AI** | Code is cheap, so **checking** is the bottleneck; models change without commits; tuning on dev overfits; agent-written tests only agree with agent code. |

## 2. Specification and evaluation

| Concept | Meaning |
|---|---|
| **Spec test** | If you can't say how you'd evaluate a task, you haven't specified it. Write the evaluation **before** the implementation is finished. |
| **Annotation guidelines** | The real spec of a labeling task: they decide the borderline cases. |
| **Inter-Annotator Agreement (IAA)** | How often two humans agree; an **upper bound** on what the model can achieve. |
| **Acceptance criterion** | One scenario (Given/When/Then), exact pass/fail; a failure is a bug. For **deterministic** parts. |
| **Evaluation** | A metric over a dataset with a threshold, giving an estimate with uncertainty. For **stochastic** parts. |
| **Common mistake** | A per-example unit test on model output is either useless or **flaky**; make it a dataset item instead. |
| **Design principle** | Keep the stochastic part **as small as possible**; everything around it deterministic and unit-tested. |

## 3. Datasets

| Concept | Meaning |
|---|---|
| **Datasheet** | Documents the dataset: **source, sampling, time window, label provenance, version**. |
| **dev split** | For tuning prompts and models, used freely. |
| **test split** | Held out and looked at **once**, at decision time. Change the system after looking → it's a second dev. |
| **Regression set** | Past failures; grows over time, runs in CI, reported separately. |
| **Representative set** | Matches the production mix (**stratified**); estimates real quality. |
| **Targeted set** | Probes specific behaviors or attacks (injection, empty bodies); **never averaged** into the main score. |
| **CheckList** | Minimum functionality · **invariance** (irrelevant change → same output) · **directional** (change → output moves the expected way). |
| **Metamorphic tests** | Invariance and directional tests need **no gold label**, only a relation between two outputs. |
| **Slices** | Report the metric per subgroup (repo, class); an average can hide a failing group. |
| **Accuracy vs macro-F1** | Accuracy favors the majority class; macro-F1 gives every class equal weight. Always show the trivial baseline. |
| **Selection bias** | Only some items are labeled (e.g. easy ones), so they aren't a random sample. |
| **Leakage** | The model already saw test items (pretraining, few-shot examples). Defense: a **temporal split**. |
| **Drift** | Production inputs change over time, so old test scores go stale; keep sampling new data. |

## 4. Rubrics

| Concept | Meaning |
|---|---|
| **Rubric** | For outputs with no single right answer: several criteria, each with a scale and anchored level descriptions. |
| **Decompose** | Several specific criteria, not one 1–10 score, so you know what to fix. |
| **Observable criteria** | Binary or 3-level, checkable ("no blaming the reporter", not "polite"). |
| **Gate vs grade** | A **gate** is a must-have that fails the item by itself; a **grade** is scored. A high average must not hide a gate failure. |
| **Independent criteria** | Criteria that always move together count the same thing twice. |
| **Build from real outputs** | Grade 20–30 real outputs by hand before freezing the rubric. |
| **Validate** | Two humans grade the same items; low agreement = ambiguous rubric. Calibrate an **LLM judge** against humans. |

## 5. Thresholds as contracts

| Concept | Meaning |
|---|---|
| **Threshold = contract** | Others rely on it like an API, so it must be explicit and changes reviewed. |
| **Planguage parts** | **Scale** (what), **Meter** (how), **Must** (minimum), **Plan** (target), **Wish** (aspiration), **Qualifier** (conditions, e.g. pinned model). |
| **Extensions** | Slice floor, non-regression vs `main`, cost/latency budget. |
| **Where thresholds come from** | Trivial baseline, current human process, human agreement ceiling, cost of errors, team capacity. Never a guess. |
| **Thresholds as code** | Store the contract in the repo (`eval/contract.yaml`) and review changes like a public API. Pin a **dated model snapshot**, not an alias. |

## 6. Regression testing in CI

| Concept | Meaning |
|---|---|
| **Regression sources** | Your code, prompt, data, or **the provider** changing the model (so run evals **nightly**, not only on commits). |
| **Layers** | L0 static · L1 unit (model **stubbed**) · L2 **replay** · L3 **live eval** (real model, statistical) · L4 targeted · L5 drift watch. |
| **Replay cassettes** | Recorded model responses so the pipeline reruns identically: fast, cheap, deterministic CI. Cache key includes model, prompt, input and params. |
| **When L3 runs** | Only when model behavior can change (prompt, model config, extraction code), nightly, and before release. |
| **Non-determinism** | Sampling, provider updates, retries; even **temperature 0** isn't deterministic (GPU batching, floating point). |
| **Pin and record** | Record model ID, prompt hash and params with every result; without provenance results can't be compared. |
| **Never retry until green** | Retries make a failing case pass and **hide the defect**. |
| **Infra ≠ quality failure** | A rate-limit (429) error isn't a wrong answer: count it separately, retrying it is fine. |
| **Flaky regression case** | Don't just delete it; it's often a **boundary case**. |

## 7. Statistical acceptance

| Concept | Meaning |
|---|---|
| **One run = one sample** | A single pass says little about a stochastic component; pass/fail fits only deterministic code. |
| **Two variance sources** | **Item sampling** (which inputs) and **output sampling** (what the model outputs this time). |
| **pass@k** | At least one of k tries succeeds; fits when a verifier picks the good one (code + tests). |
| **pass^k** | All k tries succeed; fits user-facing runs with no verifier. Much stricter. |
| **Error bars** | A metric on n items is an **estimate**; report a confidence interval. Small n → wide interval. |
| **Flaky gate** | "Pass if score ≥ threshold" on a small set passes or fails by luck. |
| **Lower-bound rule** | Pass only if the CI lower bound ≥ threshold. Strict: for **release / safety**. |
| **Upper-bound rule** | Fail only if the CI upper bound < threshold. Lenient: for **PR gates**. |
| **Inconclusive** | Interval contains the threshold → collect more data. Gates report **pass / inconclusive / fail**. |
| **Paired comparison** | Run both versions on the **same items**; only disagreements (fixed vs broken) matter. Tested with **McNemar's test**. Always inspect the broken items. |
| **Non-inferiority** | For upgrades: show the new version is **not worse** than the old by more than an agreed δ. |

---

## Practice Q&A

1. What are the 5 parts of a checkable claim?<details><summary>Answer</summary>Property, population, instrument, sample + aggregation, decision rule.</details>
2. Verification vs validation?<details><summary>Answer</summary>Verification: built right (meets the spec). Validation: right product (the spec meets the need).</details>
3. Why does evaluation matter more with AI?<details><summary>Answer</summary>Code is cheap so checking is the bottleneck, and models and data change even without commits.</details>
4. What does "if you can't evaluate it, you haven't specified it" mean?<details><summary>Answer</summary>Designing the evaluation exposes the gaps in the task; so write it before implementing.</details>
5. What is IAA and why does it matter?<details><summary>Answer</summary>Agreement between human labelers; it's an upper bound on model performance.</details>
6. Acceptance criterion vs evaluation?<details><summary>Answer</summary>An acceptance criterion checks one scenario with exact pass/fail; an evaluation measures a distribution with a metric and threshold.</details>
7. Why is a per-example unit test on model output a bad idea?<details><summary>Answer</summary>It's either always passing (useless) or flaky; it should be a dataset item.</details>
8. What is the design principle for stochastic parts?<details><summary>Answer</summary>Keep them as small as possible and make everything around them deterministic and unit-testable.</details>
9. What does a datasheet record?<details><summary>Answer</summary>Source, sampling, time window, label provenance and version.</details>
10. dev vs test split?<details><summary>Answer</summary>dev is for tuning freely; test is held out and looked at once, at decision time.</details>
11. Representative vs targeted sets?<details><summary>Answer</summary>Representative matches production to estimate quality; targeted probes specific behaviors and is reported separately.</details>
12. What are CheckList's 3 test types?<details><summary>Answer</summary>Minimum functionality, invariance, directional.</details>
13. Why are metamorphic tests cheap?<details><summary>Answer</summary>They need no gold label, only a relation between two outputs.</details>
14. Why report slices?<details><summary>Answer</summary>An overall average can hide a subgroup where the system fails.</details>
15. Accuracy vs macro-F1?<details><summary>Answer</summary>Accuracy is dominated by the majority class; macro-F1 weighs every class equally.</details>
16. What is leakage, and how do you defend against it?<details><summary>Answer</summary>The model already saw test items; use a temporal split after its training cutoff.</details>
17. What is drift?<details><summary>Answer</summary>Production inputs change over time, so test scores go stale; keep sampling fresh data.</details>
18. Gate vs grade in a rubric?<details><summary>Answer</summary>A gate is a must-have that fails the item on its own; a grade is a scored criterion.</details>
19. How do you validate a rubric?<details><summary>Answer</summary>Two people grade the same items; low agreement means it's ambiguous. Then calibrate any LLM judge against humans.</details>
20. Why is a threshold a contract?<details><summary>Answer</summary>Other parts and people rely on it, so it must be explicit and changes reviewed like an API.</details>
21. Name the Planguage parts.<details><summary>Answer</summary>Scale, Meter, Must, Plan, Wish, Qualifier.</details>
22. Where should thresholds come from?<details><summary>Answer</summary>Trivial baseline, current process, human agreement ceiling, cost of errors, capacity; never a guess.</details>
23. Why pin a dated model snapshot?<details><summary>Answer</summary>An alias can silently change to a new model, making results incomparable.</details>
24. What can cause a regression in an AI component?<details><summary>Answer</summary>Your code, prompt, data, or the provider's model changes.</details>
25. What are the CI layers L0–L5?<details><summary>Answer</summary>Static, unit (model stubbed), replay, live eval, targeted, drift watch.</details>
26. What are replay cassettes for?<details><summary>Answer</summary>Recorded model responses that make CI fast, cheap and deterministic for changes that don't touch the model.</details>
27. Why is temperature 0 still not deterministic?<details><summary>Answer</summary>Server batching and floating-point order cause small differences that can change a token.</details>
28. Why never "retry until green"?<details><summary>Answer</summary>Retries let a failing case pass and hide the defect.</details>
29. How should a 429 rate-limit error count?<details><summary>Answer</summary>As an infrastructure failure, separate from quality results; retrying it is fine.</details>
30. pass@k vs pass^k?<details><summary>Answer</summary>pass@k: at least one try succeeds (with a verifier). pass^k: all tries succeed (user-facing, no verifier).</details>
31. Why does a metric need error bars?<details><summary>Answer</summary>It's an estimate from a sample; on small n the true value could be far off.</details>
32. Lower-bound vs upper-bound gate rule?<details><summary>Answer</summary>Lower-bound: pass only if CI lower bound ≥ threshold (release). Upper-bound: fail only if upper bound < threshold (PRs).</details>
33. What should a gate do when the result is unclear?<details><summary>Answer</summary>Report "inconclusive" and collect more data, not re-run.</details>
34. How do you compare two versions properly?<details><summary>Answer</summary>Run both on the same items and look at disagreements (McNemar's test); inspect the broken items.</details>
35. What is non-inferiority?<details><summary>Answer</summary>Showing the new version isn't worse than the old one by more than an agreed margin δ.</details>
