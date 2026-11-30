# Quiz W6 cheat sheet: Evaluation I

**Core idea:** a claim needs evidence; for a stochastic component the evidence is **statistical**.

**Claims and specs**

| | |
|---|---|
| **5 parts of a claim** | property · population · instrument · sample + aggregation · decision rule |
| **Unit test** | the simplest case: listed examples, exact oracle, all, 100% → binary |
| **Verification / validation** | built right (meets spec) / right thing (spec meets need) |
| **Spec test** | can't say how to evaluate it → not specified; write the eval **before** implementation |
| **IAA** | human agreement = upper bound on model performance |
| **Failures** | count `TriageFailure` as wrong; excluding it rewards failing on hard inputs |
| **Acceptance criterion vs evaluation** | one scenario, exact, pass/fail / a distribution, metric + threshold, estimate with uncertainty |
| **Design principle** | keep the stochastic part small, everything else deterministic (extraction ≠ routing) |

**Datasets**

| | |
|---|---|
| **Datasheet (5)** | source · sampling · time window · label provenance · version (hash) |
| **Splits** | dev (tune freely) · test (sealed, look once) · regression (past failures) · targeted (separate, never averaged) |
| **Representative / targeted** | matches production (stratified) / probes behaviors and attacks |
| **CheckList** | minimum functionality · invariance · directional; the last two = **metamorphic** (no gold label) |
| **Slices** | report per repo / class / length; averages hide failing groups |
| **Accuracy vs macro-F1** | always-`bug` (60%): accuracy 0.60, macro-F1 0.15; report the trivial baseline |
| **Pitfalls** | missing labels (unverifiable target) · selection bias · leakage (use a temporal split) · drift (keep sampling production) |

**Rubrics:** decompose · binary/3-level observable anchors · **gates** (must-have, fail alone) vs **grades** · independent
criteria · write from 20–30 real outputs · validate with 2 humans before an LLM judge (calibrate the judge).

**Threshold contract (Planguage)**

| | |
|---|---|
| **Scale / Meter** | what is measured / how (command, dataset hash, n ≥ 400) |
| **Must / Plan / Wish** | CI lower bound ≥ 0.70 / point ≥ 0.75 / ≥ 0.85 (human ceiling) |
| **Qualifier** | pinned dated model snapshot, temperature 0, prompt SHA |
| **Extensions** | slice floor (repo ≥ 0.60) · non-regression (drop ≤ 0.02 vs main, paired) · budget (cost, p95 latency) |
| **Sources** | trivial baseline · current process · human ceiling · downstream cost (asymmetric) · capacity |
| **As code** | `eval/contract.yaml`, CODEOWNERS review, treated like a public API |

**CI**

| | |
|---|---|
| **Regression sources** | your code · prompt/program · data · **provider** (→ nightly run) |
| **Layers** | L0 static · L1 unit (model stubbed) · L2 replay cassettes · L3 live eval (statistical) · L4 targeted · L5 drift watch |
| **Cassette key** | (model_id, prompt_hash, input_hash, params) |
| **Regression set** | from confirmed failures; separate metric; don't delete flaky cases (boundary cases) |
| **Non-determinism** | sampling · temp 0 still varies (float order, batching) · provider · retries/timeouts |
| **Rules** | pin + record provenance · replay · **never retry until green** (1 − (1−p)^r; 30% fail, 3 tries → passes 97.3%) · infra (429) ≠ quality |

**Statistics**

| | |
|---|---|
| **One run** | one Bernoulli sample; pass/fail only fits p = 0 or 1 |
| **Variance** | item sampling + output sampling |
| **pass@k / pass^k** | ≥ 1 of k succeeds (verifier) / all k succeed = pᵏ (0.9 → 0.73 @3, 0.43 @8) |
| **Must-pass rule** | run n = 10, require ≥ 9 |
| **SE, n** | √(p(1−p)/n); n ≈ 1.96²·p(1−p)/m² (p 0.8: ±0.05 → 250, ±0.03 → 680) |
| **Intervals** | Wilson (proportions, small n) · bootstrap (F1) · 0.80 on 50 → [0.67, 0.89] |
| **Flaky gate** | point ≥ 0.75 on n = 50: true 0.70 passes 22%, 0.75 → 51%, 0.80 → 81% |
| **Gate rules** | lower bound ≥ T (release) · upper bound < T fails (PR) · otherwise **inconclusive** |
| **Paired / McNemar** | same items; only b (fixed) vs c (broken) count; 18 vs 8 → p ≈ 0.076; inspect broken items |
| **Non-inferiority** | lower bound of (new − old) ≥ −δ (δ = 0.02) |
