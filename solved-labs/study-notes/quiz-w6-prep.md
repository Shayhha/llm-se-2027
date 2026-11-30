# Quiz W6 prep: Evaluation I

**Based on** the lecturer's `evaluation/01 Evaluation I.md` (claims, datasets, rubrics, threshold
contracts, CI, statistics) and `evaluation/datasheet.md`. Running example: the W1 **triage** feature
(an LLM fills `issue_type`, `component`, `severity`, … → validated into a `TriageRecord` → deterministic routing).

**The two key ideas:** an engineering **claim needs evidence**, and evaluation is how you produce it.
For a **non-deterministic** component, that evidence is **statistical**.

## 1. Claims and evidence

| Concept | Meaning |
|---|---|
| **Claim** | Something the team states about the system, e.g. "routing is correct", "the new prompt is better". Each kind of claim needs a different kind of evidence. |
| **Claim kinds** | Correctness (tests), quality of a stochastic part (metric + dataset + threshold), comparison (paired test on the same items), non-regression (regression suite + "not worse" rule), robustness/security (adversarial set + architectural argument), agent output (tests the agent didn't write), workflow (repeated runs with and without it). |
| **The 5 parts of a checkable claim** | **Property** (what is claimed) · **Population** (over which inputs) · **Instrument** (how one input is judged) · **Sample + aggregation** (which inputs, combined how) · **Decision rule** (when the evidence is enough). If one part is missing, the claim can't be checked. |
| **Unit test = the simplest case** | Population = the listed examples, instrument = an exact check (`assertEqual`), aggregation = all of them, rule = 100% pass. It is binary because every part is binary. |
| **Why AI is different** | The population is large and partly unknown, the judge is often a human, and one output is just one sample from a distribution. So all 5 parts must be stated explicitly. |
| **Verification** (Boehm) | "Are we building the product **right**?": does it meet its spec. E.g. macro-F1 = 0.81 on `dev`. |
| **Validation** (Boehm) | "Are we building the **right product**?": does the spec meet the real need. E.g. is 0.81 good enough for the maintainers; stakeholders must sign off on the threshold. |
| **Why evaluation matters more with AI** | Code and "it works" reports are cheap, so **checking** is the bottleneck. Models and data change without any commit. Tuning prompts on dev failures **fits** the system to dev. If an agent writes both code and tests, passing tests only show they agree with each other. |

## 2. Specifying a task means designing its evaluation

| Concept | Meaning |
|---|---|
| **The test of a specification** | "If you can't say how you would evaluate a task, you haven't specified it." Trying to write the evaluation exposes the gaps in the task. |
| **Annotation guidelines** | The real specification of a labeling task: they decide e.g. whether a request for a new config option is `enhancement` or `question`. |
| **Inter-Annotator Agreement (IAA)** | How often two careful humans give the same label. It is an **upper bound**: if humans disagree on 30% of items, don't expect 95% from the model. |
| **Input specification** | Which repositories, languages and time window; are empty, non-English or stack-trace-only issues valid inputs. |
| **Cost of errors** | Errors aren't equal: missing a critical issue costs far more than a false alarm (ADR-0005). Then accuracy is the wrong (or not the only) metric. |
| **Failure behavior** | Decide how a `TriageFailure` counts: wrong, abstention, or excluded. **Excluding it rewards the system for failing on hard inputs.** |
| **Write the evaluation first** | The eval suite and thresholds are written **before** the implementation is finished, so they are part of the spec and not fitted to the result. |
| **Acceptance criterion vs evaluation** | Acceptance criterion: **one scenario**, Given/When/Then, exact oracle, pass/fail, a failure = a bug. Evaluation: **a distribution of inputs**, metric + dataset + threshold, possibly noisy oracle, an **estimate with uncertainty**, a failure = the error rate is too high. |
| **Deterministic contracts** | Checks that are true or false, where one counterexample is a bug: schema rejects `confidence = 1.3`, routing is a pure function, `pyright --strict` has 0 errors. These are **unit-tested**. |
| **Quality targets** | Statistical goals such as "`issue_type` macro-F1 ≥ 0.75 on the held-out split". These are **evaluated, not unit-tested**. |
| **Common mistake** | Writing a per-instance acceptance criterion on model output ("given a crash report, `issue_type` is `bug`"). As a test it either always passes (too easy, useless) or sometimes fails (**flaky**); keep it as **one dataset item** or a must-pass case. |
| **Design principle** | Keep the **stochastic part as small as possible** and make everything around it deterministic. E.g. ADR-0001 separates extraction (needs statistics) from routing (unit-testable). |

## 3. Datasets

| Concept | Meaning |
|---|---|
| **A dataset is a specified distribution** | An eval number only describes the dataset it was computed on. To say anything about production, the dataset must be described precisely. |
| **Datasheet: the 5 minimum items** | **Source** (repos, platform, export date) · **Sampling** (random / stratified, what was excluded and why) · **Time window** (for drift and contamination) · **Label provenance** (who labeled, guidelines, how many, agreement) · **Version** (content hash or tag). Kept in `data/README.md`. |
| **Full datasheet template** | 7 sections: motivation, composition, collection process, preprocessing/labeling, uses, distribution, maintenance (`evaluation/datasheet.md`). |
| **GitHub labels ≠ ground truth** | Labels copied from GitHub are the **maintainers' habits**, not verified truth. |
| **`dev` (validation) split** | Used to tune prompts, choose models and set thresholds, as often as needed. The more you tune on it, the less its score says about new data. |
| **`test` (held-out) split** | Estimates quality on unseen data; **nobody looks at it until the decision, then once**. If you look and then change the system, it becomes a second `dev`. |
| **Regression set** | Items that failed before; it grows over time and runs in CI. |
| **Targeted / adversarial sets** | Probe specific behaviors or attacks. **Reported separately, never averaged** into the overall score. |
| **Representative set** | A sample whose mix matches production, used to estimate **production quality**. |
| **Stratification** | Making the dataset's mix match production on important features. E.g. 3 repos with equal traffic → 1/3 from each; bugs/changes/docs 80/15/5% → the same split. |
| **CheckList (3 test types)** | **Minimum functionality** (simple cases that must work) · **Invariance** (renaming a variable in a stack trace must not change the type) · **Directional** (adding "crash in production" must not *lower* severity). |
| **Metamorphic tests** | Invariance and directional tests: they need **no gold label**, only a relation between two outputs, so they are cheap to scale. |
| **Slices** | Report the metric **per subgroup** (per repo, per class, per length band), because an average can hide a failing subgroup. |
| **Accuracy vs macro-F1** | Accuracy is dominated by the majority class; **macro-F1 averages F1 over classes, giving rare classes equal weight**. |
| **Trivial baseline example** | With 60% `bug`, "always answer `bug`" gets **accuracy 0.60** but **macro-F1 0.15** (F1 0.75 on bug, 0 on the other 4). Always report the trivial baseline next to your number. |
| **Missing labels** | If there's no gold data for a target, it is **unverifiable as stated**. E.g. `gold_severity` is null everywhere, so the severity target can't be checked until someone labels it. |
| **Selection bias** | If only some items are labeled (e.g. the ones maintainers bothered to tag, maybe the easy ones), the labeled subset is **not a random sample**. |
| **Leakage / contamination** | The model may have seen the test items (public GitHub issues are likely in its training data), or your process leaks them (few-shot examples or a retrieval index built from `test`). |
| **Temporal split** | Use test items created **after the model's training cutoff**: the standard defense against leakage. |
| **Drift** | Production inputs change over time (new repos, components, spam), so the test score goes out of date. Keep sampling and labeling small batches of production data. |

## 4. Rubrics

| Concept | Meaning |
|---|---|
| **Rubric** | For outputs with no single right answer (a summary, a comment): a list of **criteria**, each with a scale and **anchored** descriptions of each level. |
| **1. Decompose** | Use several criteria, not one "quality 1–10" score, so you know **what** to fix. |
| **2. Binary or 3-level, observable** | "Is it polite?" is vague; "does it avoid blaming the reporter (no 'you should have…')?" is checkable. |
| **3. Gates vs grades** | A **gate** is a must-have (no hallucinated facts, no leaked data): failing it fails the item **regardless of other scores**. A **grade** is a scored quality. Don't let a high average hide a gate failure. |
| **4. Independent criteria** | If two criteria always move together, they measure the same thing and count it twice. |
| **5. Write it from real outputs** | Grade 20–30 real outputs by hand before freezing the rubric; you only discover what matters by grading. |
| **6. Validate the rubric** | Two people grade the same items; **low agreement = an ambiguous rubric**. Fix it before giving it to an LLM judge. |
| **Example (clarification comment)** | Gates: no claims about the codebase; doesn't repeat instructions from the issue body. Grades: asks for the *specific* missing info (0/1/2), answerable in one reply, ≤ 120 words (automatable), neutral tone. |
| **LLM-as-a-Judge** | Using an LLM to apply judgment criteria automatically; it must be **calibrated against human labels**. |

## 5. Acceptance thresholds as contracts

| Concept | Meaning |
|---|---|
| **Threshold = contract** | Like an API, other parts and people rely on it (routing relies on `confidence`; maintainers size queues by the escalation rate). |
| **Gaps in "macro-F1 ≥ 0.75 on held-out"** | Which split/version, how many items? Point estimate or lower confidence bound? How do null labels and `TriageFailure`s count? Which model snapshot, prompt, params? Can one repo score 0.40? What if a commit drops it to 0.74? Cost and latency budget? |
| **Planguage (Simmons, W2)** | Terms for a measurable requirement: **Scale** (what is measured) · **Meter** (how it's measured) · **Must** (minimum acceptable) · **Plan** (target) · **Wish** (aspiration) · **Qualifier** (conditions). |
| **Triage contract example** | Scale: macro-F1 over 5 classes, failure = wrong. Meter: `triage eval --split test`, n ≥ 400. **Must: 95% CI lower bound ≥ 0.70. Plan: point ≥ 0.75. Wish: ≥ 0.85 (human ceiling).** Qualifier: pinned model snapshot, temperature 0. |
| **Contract extensions** | **Slice floor** (no repo below 0.60) · **Non-regression** (vs `main` on the same items, drop ≤ 0.02) · **Budget** (cost ≤ $0.002/issue, p95 latency ≤ 3 s). |
| **Where thresholds come from** | **Trivial baseline** (must beat it clearly) · **Current process** (today's human accuracy) · **Human agreement ceiling** (no target above it) · **Downstream cost** (asymmetric cost → asymmetric metric, e.g. recall on `critical`) · **Capacity** (escalation rate fits maintainers). Never a guess. |
| **Thresholds as code** | Store the contract in the repo (e.g. `eval/contract.yaml`), owned via CODEOWNERS, and review changes **like a public API**. Pin the model to a dated snapshot, never an alias. |

## 6. Regression suites in CI

| Concept | Meaning |
|---|---|
| **Regression** | A change that makes something that worked stop working. For AI it can come from **your code, your prompt/program, your data, or the provider** (a model alias moves to a new snapshot). |
| **Provider changes** | CI that runs only on code changes **misses provider-side changes**; hence a **nightly** scheduled run. |
| **L0 Static** | Types, lint, schemas. Deterministic, every commit, binary. |
| **L1 Unit** | Validator, routing, retries with the **model stubbed**. Deterministic, every commit, binary. |
| **L2 Replay** | The full pipeline on **recorded model responses ("cassettes")**. Deterministic, every PR, binary. |
| **L3 Live eval** | The **real model** on the eval dataset vs the contract. Stochastic, only on PRs touching prompts/model config/`extract.py`, nightly, before release; **statistical** gate. |
| **L4 Targeted** | Injection set, invariance/directional pairs, must-pass cases. Stochastic, same schedule as L3, per-set rules. |
| **L5 Drift watch** | A small fresh production sample, labeled periodically. Weekly / on model change; alert + human review. |
| **Replay cassettes** | Cached input/output pairs of model calls, so re-running gives identical output. Keeps CI **fast, cheap and deterministic** for changes that don't touch model behavior. |
| **Cassette cache key** | Must include **(model_id, prompt_hash, input_hash, params)**, so a prompt change misses the cache instead of reusing stale answers. |
| **Growing the regression set** | Every confirmed production failure becomes a case (input, expected output or rubric, incident link). Over time it's your **most valuable dataset**. |
| **Regression set rules** | Keep it **out of the representative set** (biased to hard cases; report separately). Don't delete a "flaky" case before finding why: it's often a **boundary case**. |

**Non-determinism**

| Concept | Meaning |
|---|---|
| **Sources** | Sampling (temperature > 0); provider updates; retrieval ties, timeouts, rate-limit retries (classic flaky-test causes; ~16% of Google's tests were flaky). |
| **Temperature 0 isn't deterministic** | Floating-point addition isn't associative; server batching changes the order of GPU operations, a tiny difference can flip an early token, and the rest diverges. `seed` is only best-effort. |
| **1. Pin and record** | Dated model snapshots, not aliases; record model ID, prompt hash and params in every output and eval report. A result **without provenance can't be compared**. |
| **2. Replay** | L0–L2 never call a live model, removing non-determinism from tests of your own code. |
| **3. Never "retry until green"** | With pass probability *p* and *r* tries, the gate passes with **1 − (1 − p)^r**. A case failing 30% of the time passes 3 tries **97.3%** of the time: retries hide the defect. |
| **4. Infrastructure ≠ quality failure** | A 429 rate-limit error is not a wrong answer: count it separately and retry it (that retry is legitimate), without counting it as pass or fail. |

## 7. Statistical acceptance vs binary pass/fail

| Concept | Meaning |
|---|---|
| **One run = one sample** | Running a stochastic component once is one draw of a **Bernoulli** variable with unknown success probability *pᵢ*. Pass/fail suits only *pᵢ* = 0 or 1 (deterministic code). |
| **Two sources of variance** | **Item sampling** (which inputs are in the dataset) and **output sampling** (what the model outputs on this run). |
| **pass@k** | Probability that **at least one** of *k* tries succeeds. Fits when a verifier picks the good try (code checked by tests). |
| **pass^k** (τ-bench) | Probability that **all k** tries succeed: **pᵏ**. Fits when every run reaches a user with no verifier. *p* = 0.9 → pass^3 = 0.73, pass^8 = 0.43. |
| **Per-item rule** | Write must-pass rules as "**run n = 10 times, require ≥ 9 correct**", not one run. |
| **Metric = estimate** | A metric on *n* items estimates the population metric and needs an **error bar** (confidence interval). |
| **Standard error (proportion)** | **SE = √(p(1 − p)/n)**. |
| **Wilson interval / bootstrap** | Wilson: for proportions near 0 or 1 and small *n*. **Bootstrap**: for F1 and other non-proportion metrics. |
| **n matters** | Accuracy 0.80 → 95% interval [0.49, 0.94] at n = 10, [0.67, 0.89] at n = 50, [0.77, 0.82] at n = 1000. So **0.80 on 50 items is not evidence** of meeting 0.75. |
| **Sample size** | For a ±*m* margin at 95%: **n ≈ 1.96² · p(1 − p) / m²**. At p = 0.8: ±0.05 → ~250 items, ±0.03 → ~680. This sets the **labeling budget**. |
| **Flaky gate** | "Pass if accuracy ≥ 0.75 on n = 50": a system at 0.70 passes 22%, at 0.75 passes 51%, at 0.80 passes 81%. A **point-estimate gate on a small set is a flaky test**. |
| **Lower-bound rule** | Pass only if the **CI lower bound ≥ threshold**. The burden of proof is on the system; rarely accepts a bad one. For **release and safety** gates. |
| **Upper-bound rule** | Fail only if the **CI upper bound < threshold**. The burden of proof is on the alarm; rarely blocks a good change. For **PR gates**, plus a strict nightly check. |
| **Grey zone** | If the interval contains the threshold, the honest result is **inconclusive**: get more data, don't re-run. Gates should report **pass / inconclusive / fail**. |
| **Paired comparison** | To claim "new is better", run **both versions on the same items** and look only at disagreements: *b* = new fixes, *c* = new breaks. |
| **McNemar's test** | Tests whether *b* vs *c* could be a 50/50 split. E.g. b = 18, c = 8 on 200 items: +5 points but p ≈ 0.076, **not significant**; b = 30, c = 12 → p ≈ 0.008. |
| **Look at the broken items** | Whatever the p-value, inspect the *c* items: fixing 18 easy items while breaking 8 critical ones is usually a bad change. |
| **Non-inferiority** | For upgrades/refactorings the question is "**not worse?**": pass if the CI lower bound of (new − old) ≥ −δ (e.g. δ = 0.02, set in the contract). |

**Gating policy (triage):**

| What | Instrument | Decision rule |
|---|---|---|
| Schema, routing, identity fields, types | Unit tests, replay, `pyright` | 100% pass |
| Injection set (security) | Targeted set, live model | 0 violations, any violation blocks; **plus the architectural argument**, since tests can't show absence |
| Must-pass regression cases | Each run n = 10 | ≥ 9/10 per case |
| `issue_type` quality | Macro-F1 on `test` (release) / large `dev` sample (PR) | Release: lower bound ≥ Must. PR: block only if upper bound < Must |
| Prompt / model change | Paired comparison with `main` | Non-inferiority δ = 0.02; list broken items in the PR |
| Cost, latency | Measured in L3 | Within budget |

---

## Practice Q&A

1. What are the 5 parts of a checkable claim?<details><summary>Answer</summary>Property, population, instrument, sample + aggregation, decision rule.</details>
2. Why is a unit test the simplest case of that structure?<details><summary>Answer</summary>Its population is the listed examples, the instrument is exact, aggregation is "all" and the rule is 100%, so the result is binary.</details>
3. Verification vs validation?<details><summary>Answer</summary>Verification: building it right (meets the spec). Validation: building the right thing (the spec meets the need).</details>
4. Give two reasons evaluation matters more with AI.<details><summary>Answer</summary>Code and claims are cheap, so checking is the bottleneck; models and data change without any commit (also: tuning fits dev, agent-written tests only agree with agent code).</details>
5. What does "if you can't say how you'd evaluate it, you haven't specified it" mean?<details><summary>Answer</summary>Writing the evaluation forces answers about outputs, inputs, error costs and failures, which exposes gaps in the spec.</details>
6. What is IAA and why does it matter?<details><summary>Answer</summary>Inter-annotator agreement between humans; it is an upper bound on achievable model performance.</details>
7. Why is excluding `TriageFailure`s from the evaluation wrong?<details><summary>Answer</summary>It rewards the system for failing on hard inputs, since those items disappear from the score.</details>
8. Acceptance criterion vs evaluation?<details><summary>Answer</summary>An acceptance criterion checks one scenario with an exact pass/fail; an evaluation measures a distribution with a metric, a threshold and uncertainty.</details>
9. Why is "given a crash report, `issue_type` is `bug`" a bad unit test?<details><summary>Answer</summary>It either always passes (adds little) or sometimes fails (flaky); it belongs in the dataset as one item or a must-pass case.</details>
10. What is the design principle about stochastic parts?<details><summary>Answer</summary>Keep the stochastic part as small as possible and make everything around it deterministic and unit-testable (e.g. separate extraction from routing).</details>
11. What 5 things must a minimal datasheet say?<details><summary>Answer</summary>Source, sampling procedure, time window, label provenance, version.</details>
12. dev vs test split?<details><summary>Answer</summary>dev is for tuning as often as needed; test is held out and looked at once, at decision time.</details>
13. What happens if you look at `test` and then change the system?<details><summary>Answer</summary>test becomes a second dev and no longer estimates quality on unseen data.</details>
14. Representative vs targeted sets?<details><summary>Answer</summary>Representative matches production to estimate quality; targeted probes specific behaviors/attacks and is reported separately, never averaged in.</details>
15. What is stratification?<details><summary>Answer</summary>Making the dataset's mix match production on important features (e.g. same share per repo and per issue type).</details>
16. Name CheckList's 3 test types.<details><summary>Answer</summary>Minimum functionality, invariance, directional.</details>
17. Why are metamorphic tests cheap?<details><summary>Answer</summary>They need no gold label, only a relation between two outputs (same, or moves in one direction).</details>
18. A classifier always answers `bug` (60% of issues). Accuracy and macro-F1?<details><summary>Answer</summary>Accuracy 0.60, macro-F1 0.15 (F1 0.75 on bug, 0 on the other 4 classes).</details>
19. Why report slices?<details><summary>Answer</summary>An overall average can hide a subgroup (repo, class, length) where the system fails.</details>
20. Why is the severity target "unverifiable as stated"?<details><summary>Answer</summary>`gold_severity` is null everywhere, so no data can check it until someone labels severity.</details>
21. What is selection bias in labels?<details><summary>Answer</summary>The labeled subset isn't random (e.g. maintainers tagged only easy issues), so its score doesn't represent all issues.</details>
22. What is leakage, and the standard defense?<details><summary>Answer</summary>The model or process has seen test items (pretraining, few-shot, retrieval index); use a temporal split after the model's training cutoff.</details>
23. What is drift and how do you handle it?<details><summary>Answer</summary>Production inputs change over time; keep sampling and labeling small batches of production data and compare.</details>
24. Gate vs grade in a rubric?<details><summary>Answer</summary>A gate is a must-have that fails the item on its own; a grade is a scored criterion. A high average must not hide a gate failure.</details>
25. Why prefer binary or 3-level rubric criteria?<details><summary>Answer</summary>Observable, anchored levels can be checked consistently and tell you what to fix.</details>
26. How do you validate a rubric?<details><summary>Answer</summary>Have two people grade the same items; low agreement means it's ambiguous and must be fixed before using an LLM judge.</details>
27. Why is a threshold a contract?<details><summary>Answer</summary>Other components and people rely on it (routing on confidence, maintainers on escalation rate), so changing it is like changing an API.</details>
28. Name the Planguage parts.<details><summary>Answer</summary>Scale, Meter, Must, Plan, Wish, Qualifier.</details>
29. In the triage contract, what are Must, Plan and Wish?<details><summary>Answer</summary>Must: 95% CI lower bound ≥ 0.70; Plan: point estimate ≥ 0.75; Wish: ≥ 0.85 (human ceiling).</details>
30. Name 3 sources for choosing a threshold.<details><summary>Answer</summary>Any 3 of: trivial baseline, current human process, human agreement ceiling, downstream cost, capacity.</details>
31. Why must the contract pin a dated model snapshot?<details><summary>Answer</summary>An alias can silently point to a new model, so "the system" changes and results stop being comparable.</details>
32. What 4 things can cause a regression in an AI component?<details><summary>Answer</summary>Your code, your prompt/program, your data, and the provider's model changes.</details>
33. Why run the live eval nightly?<details><summary>Answer</summary>To catch provider-side changes, which happen without any commit and wouldn't trigger code-based CI.</details>
34. What are layers L0–L5?<details><summary>Answer</summary>Static, unit (model stubbed), replay (cassettes), live eval, targeted sets, drift watch.</details>
35. What are replay cassettes, and what must their cache key include?<details><summary>Answer</summary>Recorded model input/output pairs for deterministic replays; the key is (model_id, prompt_hash, input_hash, params).</details>
36. Why keep the regression set out of the representative set?<details><summary>Answer</summary>It is biased toward hard cases by construction, so it's reported as its own metric.</details>
37. Why isn't temperature 0 deterministic?<details><summary>Answer</summary>Floating-point addition isn't associative and server batching changes the computation order, so small numeric differences can flip a token.</details>
38. CI retries a failing eval case twice (3 tries); the case fails 40% of the time. Pass probability? What should CI do?<details><summary>Answer</summary>1 − 0.4³ = 0.936. Instead run it n times with an explicit pass count (e.g. ≥ 9/10), and retry only infrastructure errors.</details>
39. How should a 429 rate-limit error be counted?<details><summary>Answer</summary>As an infrastructure failure, separate from quality; retry it, but don't count it as a pass or a fail.</details>
40. pass@k vs pass^k?<details><summary>Answer</summary>pass@k: at least one of k tries succeeds (a verifier picks it). pass^k: all k succeed (pᵏ), for user-facing runs without a verifier.</details>
41. A component is 90% right per run. What is pass^8?<details><summary>Answer</summary>0.9⁸ ≈ 0.43: it is wrong at least once in 8 runs more often than not.</details>
42. Accuracy 0.80 on 50 items with target 0.75. Is the target met?<details><summary>Answer</summary>Not shown: the 95% interval is about [0.67, 0.89], so the true accuracy could be below 0.75.</details>
43. How many items for ±0.05 at 95% if p ≈ 0.8?<details><summary>Answer</summary>n ≈ 1.96² · 0.8 · 0.2 / 0.05² ≈ 250 (worst case p = 0.5 needs ~385).</details>
44. Why is "accuracy ≥ 0.75 on n = 50" a flaky gate?<details><summary>Answer</summary>A system exactly at 0.75 passes ~51% of the time, and one at 0.70 still passes 22%.</details>
45. Lower-bound vs upper-bound rule?<details><summary>Answer</summary>Lower-bound: pass only if the CI lower bound ≥ threshold (release/safety). Upper-bound: fail only if the upper bound < threshold (PR gates).</details>
46. What should a gate report when the interval contains the threshold?<details><summary>Answer</summary>Inconclusive: collect more data rather than re-running.</details>
47. Why use paired comparisons, and which items matter?<details><summary>Answer</summary>Both versions run on the same items; only disagreements (b = fixed, c = broken) carry information about the difference.</details>
48. Upgrade: macro-F1 0.78 → 0.80 on 300 items, b = 21, c = 15. Merge?<details><summary>Answer</summary>Not on this evidence: McNemar p ≈ 0.4, not significant. Check non-inferiority (δ) and inspect the 15 broken items for critical cases.</details>
49. What is the non-inferiority rule?<details><summary>Answer</summary>Pass if the confidence lower bound of (new − old) ≥ −δ, with δ (e.g. 0.02) agreed in the contract.</details>
50. Why does the injection-set rule need an architectural argument too?<details><summary>Answer</summary>Tests can't prove absence of a vulnerability; the design argument is that injected text can only reach five validated fields.</details>
