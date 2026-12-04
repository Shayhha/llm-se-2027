# Quiz W7 cheat sheet: Evaluation II

**Core idea:** a test checks a claim about code against a spec. Classify by **scope** and by **inputs + oracle**.

**Two axes**

| | |
|---|---|
| **Scope** | unit (isolated, mocked, fast) · integration (real components, interface bugs) · E2E (whole system as a user, slow/flaky) |
| **Test pyramid** | many unit · fewer integration · a handful of E2E |
| **Inputs + oracle** | example-based (hand-picked, hand-written) · PBT (generated, property) · fuzzing (mutated, "no crash") · MBT (op sequences, agree with model) |
| **PBT vs fuzzing** | PBT = semantic oracle + structured generators · fuzzing = scale + coverage feedback |
| **Properties (5)** | round-trip · invariant · idempotence · reference agreement · metamorphic |
| **Mutation testing** | plant small bugs, see if tests catch them; surviving mutant = missing test (mutmut, Stryker) |
| **Differential** | two implementations, same inputs, flag disagreement |
| **AI angle** | agent writes code + examples → same blind spots; generated inputs + independent oracles resist this |

**Hypothesis**

| | |
|---|---|
| `@given(st...)` | run on generated inputs (100 by default) |
| strategies | `integers`, `lists`, `floats(min,max)`, `sampled_from`, `just`, `builds(Class, f=...)` |
| `@settings(max_examples=N)` | more or fewer examples; `deadline=None` |
| `@example(x)` | always try this input (past counterexample, boundary) |
| shrinking + DB | failure reduced to minimal case; stored locally → copy into `@example` |
| `RuleBasedStateMachine` | MBT: random interleaving of rules, invariants after each step |
| fast-check (TS) | `fc.assert(fc.property(arb, fn))`, `fc.commands` |

**When to write which test**

| | |
|---|---|
| Spec | acceptance tests (Given/When/Then), definition of done; public interface, traceable, LM stubbed, read-only for the agent |
| Design | properties next to the decision; no property → wrong boundary |
| Implementation | TDD red → green → refactor; tests from contract boundaries; tests and code in separate agent steps |
| Integration | real systems, replay cassettes, a few E2E smoke |
| Production | regression: bug → failing test before fix, lowest level, forever; model mislabel → eval dataset |
| Refactor | differential (old = oracle) + mutation |

**TLA+ / everystate**

| | |
|---|---|
| Model | state (variables) · actions (atomic, guarded, one per interleaving step) · invariant |
| Checker | all interleavings at small bounds → counterexample trace (small scope hypothesis) |
| TOCTOU | check lease → pause → expire → other claims → both commit |
| Fencing token | claim bumps token; commit = conditional write `WHERE token = :t` |
| `conform` / `-simulate` | code run allowed by spec? / spec runs replayed on code |
| Disagreement | product decision; never weaken the model; plant bugs to prove tests fail |

**Lean**

| | |
|---|---|
| Lean 4 | functional language + proof assistant; propositions as types; kernel checks proofs |
| Proof vs test | every input meeting hypotheses vs only inputs run |
| Tools | `#guard` (compile-time test) · tactics `rfl`, `simp`, `induction`, `omega` · `termination_by` |
| `partial` | runs, but no proof can see inside it |
| Review | the **statement**: spec independent of code, right hypotheses, edge cases |
| Escape hatches | `sorry`, `admit`, `axiom`, `partial` → grep in CI; freeze statements, no Mathlib |
| Verified oracle | avoids correlated error; MST iff spanning tree and weight = `kruskal` weight; ports still tested |
| Choose | interleaving/state → TLA+ · pure precise function → Lean · proof too costly → PBT + brute force |
