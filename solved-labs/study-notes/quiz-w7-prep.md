# Quiz W7 prep: Evaluation II (testing methods, MBT, Lean)

**Based on** `evaluation/02 Evaluation II.md` (main), `evaluation/mbt.md` and `evaluation/lean.md`.
Running example: the W1 triage system (`schema.py`, `extract.py`, `router.py`, `cli.py`).

**Key idea:** a test is code that checks a claim about the code against a spec. Choose a test by
**how much of the system runs** (scope) and **where inputs and the oracle come from**.

**The lecturer's question style** (quizzes 2–4): 4 questions × 25 points, each one of:
*"List N …"*, *"Define X: what is the input and the output?"*, *"What are the components of X?"*,
*"How does one do X using tool Y?"*. Good answers give a one-line definition, then a short list,
then (for "how") a tiny code example.

## 1. Two axes of testing

| Concept | Meaning |
|---|---|
| **Scope axis** | How much of the system runs: **unit**, **integration**, **end-to-end (E2E)**. |
| **Inputs and oracle axis** | Where test inputs come from and who decides the output is right: **example-based**, **property-based**, **fuzzing**, **model-based**. |
| **Oracle** | The thing that decides whether an output is correct; usually the hardest part of testing. |
| **Unit test** | One function or class in isolation, dependencies mocked. Fast, deterministic, precise; misses interaction bugs, and mocks can tie tests to implementation details. Tools: `pytest`, `vitest`/`jest`. |
| **Integration test** | Several real components together (code + real DB, queue, module). Catches interface mismatches: schema drift, serialization, API contracts. Slower, needs setup (containers). |
| **E2E test** | Drives the whole deployed system like a user (UI or public API). Most confidence in real flows, but slow, brittle, flaky and hard to locate the fault. Tools: Playwright, Cypress. |
| **Test pyramid** | Many unit tests, fewer integration tests, a handful of E2E tests. |

## 2. Inputs and oracle: four techniques

| Concept | Meaning |
|---|---|
| **Example-based** | You pick inputs and write the expected outputs by hand; covers only the cases you thought of. |
| **Property-based testing (PBT)** | You state an **invariant that holds for all inputs**; the framework generates hundreds of random inputs and **shrinks** a failure to a minimal case. |
| **Shrinking** | After a failure, the framework simplifies the input step by step until it finds the smallest input that still fails. |
| **5 kinds of property** | **Round-trip** `decode(encode(x)) == x` · **invariant** (size/sum preserved) · **idempotence** `f(f(x)) == f(x)` · **agreement with a reference implementation** · **metamorphic** (compare outputs of related inputs). |
| **Fuzzing** | Huge volumes of random or malformed input; the oracle is just "it didn't crash/hang". **Coverage-guided**: mutates inputs that reached new code. Good for parsers and untrusted input. Tools: AFL++, Atheris, Jazzer.js. |
| **PBT vs fuzzing** | PBT = fuzzing with a **semantic oracle** and structured generators; fuzzing = PBT at large scale with **coverage feedback**. |
| **Model-based testing (MBT)** | Write an abstract **model** (state machine or simple reference implementation), generate **sequences of operations**, run them on model and system, check they **agree**. For stateful systems (caches, queues, protocols, CRUD APIs). |
| **Why MBT** | Finds bugs that appear only after a particular **sequence of calls**, which single-input tests never reach. |

## 3. Extra techniques, and why they matter with AI

| Concept | Meaning |
|---|---|
| **Mutation testing** | **Tests your tests**: plants small bugs (mutants, e.g. `<` → `<=`) and checks the suite catches them. A stronger signal than line coverage. Tools: mutmut, Stryker. |
| **Surviving mutant** | A planted bug no test caught; it shows exactly which test is missing. |
| **Differential testing** | Run two implementations on the same inputs and flag any disagreement (old vs new, yours vs a reference). |
| **Static type checking** | mypy/pyright, `tsc --strict`: not testing, but removes a whole class of bugs. |
| **Why generative tests with AI** | If an agent writes both code and example tests, both can miss the **same edge cases**. Generated inputs and independent oracles are hard to cheat. |

## 4. Python Hypothesis (and fast-check)

| Concept | Meaning |
|---|---|
| **Hypothesis** | Python PBT library; **fast-check** is the TypeScript equivalent (`fc.assert(fc.property(...))`). |
| **`@given(strategy)`** | Decorator: runs the test on many inputs generated from the strategy (**100 examples by default**). |
| **Strategy** | A generator of inputs: `st.integers()`, `st.lists(...)`, `st.floats(min_value=0, max_value=1)`, `st.sampled_from([...])`, `st.just(x)`, `st.none()`, `st.text()`, `st.builds(Class, field=strategy, ...)`. |
| **`@settings(max_examples=300)`** | Changes how many examples are tried (and `deadline=None` to drop the time limit). |
| **`@example(...)`** | Forces one specific input to always be tried, e.g. a past counterexample or the `0.6` boundary. |
| **Example database** | Hypothesis stores failing examples locally; copy each into an `@example` so CI and teammates check it too. |
| **`RuleBasedStateMachine`** | Hypothesis's MBT tool: rules = operations, interleaved randomly, invariants checked after each step (fast-check: `commands`). |

```python
from hypothesis import given, strategies as st
@given(st.lists(st.integers()))
def test_sort(xs):
    out = my_sort(xs)
    assert out == sorted(out)            # ordered
    assert Counter(out) == Counter(xs)   # a permutation of the input
```

The router example: a `st.builds(TriageRecord, ...)` generator plus the one-line rule
`escalate == (severity == critical or (severity == high and confidence < 0.6))` finds the
"critical bug without repro steps is not escalated" bug within the default 100 examples.

## 5. When to write which test (methodology)

| Stage | Tests to write | Written by |
|---|---|---|
| **Specification** | **Acceptance tests**, one per Given/When/Then scenario; they are the *definition of done* | Human (or agent, reviewed), before code |
| **Architecture design** | **Properties** and contract tests, written next to the design decision | Designer |
| **Implementation** | **Unit tests, TDD** | Developer or agent, test first |
| **Integration** | **Integration tests**, replay cassettes, a few **E2E** smoke tests | Developer |
| **Production** | **Regression tests** from real failures | Whoever fixes the bug, before the fix |
| **Refactoring / migration** | **Differential tests**, mutation testing | Developer |

| Concept | Meaning |
|---|---|
| **Acceptance test rules** | Test via the **public interface**; keep **traceability** to the scenario; **stub the LM** (test the deterministic contract, not model quality); **protect tests from the agent** (read-only, CODEOWNERS). |
| **Agent edits an acceptance test** | It has changed the spec, not fixed the code. |
| **Hard-to-write acceptance tests** | A sign the component's interface design is wrong. |
| **Properties as design artifacts** | Each component guarantee (determinism, totality, round-trip, invariant) becomes a PBT test. **If you can't state a property, the boundary is probably wrong.** |
| **TDD** | Red (one failing test) → green (minimum code) → refactor. Tests come from **contract boundaries** (0, 1999, 2000, 2001), not from the code. |
| **TDD with an agent** | Tests first in a separate step, reviewed and committed; then code, with tests frozen. Check the tests **fail** first. **Mock only boundaries you own** (LM client, GitHub client). |
| **Regression rule** | **Every confirmed bug becomes a failing test before it is fixed**, at the lowest level that reproduces it, and stays forever. |
| **Model misclassification** | **Not** a unit test (it would be flaky): add it to the **evaluation dataset**. |
| **Test plan per component** | Choose by what the component *is*: data → properties; pure function → properties + mutation; LLM wrapper → acceptance with stub + dataset eval; I/O → integration + fuzzing; stateful → MBT; entry point → E2E smoke. |
| **Single-source warning** | If one agent wrote all tests in the same step as the code, the plan has only one source, whatever the coverage. |

## 6. MBT with TLA+ / everystate (mbt.md Part A)

| Concept | Meaning |
|---|---|
| **The promise** | The property to verify, e.g. "each job's result is committed **at most once**"; pick one whose violation hurts a user. |
| **Model = 3 parts** | **State** (variables), **actions** (atomic steps with a **guard**), **invariant** (true in every reachable state). |
| **Action granularity** | One action per step that can **interleave** (one per SQL statement). A read then a write = two steps, unless locked. |
| **Model checker** | Explores **every** interleaving at small bounds (e.g. 2 workers, 1 job) and returns a **counterexample trace** if an invariant breaks. |
| **Small scope hypothesis** | Most design bugs already show up with very small configurations. |
| **TOCTOU bug** | *Time of check to time of use*: w1 checks its lease, pauses, the lease expires, w2 claims and both commit → 2 commits. |
| **Fencing token** | Fix: `claim` increments a token; `commit` is a **conditional write** accepted only if the token is still current, so check + write are one atomic step. |
| **`conform` (code → spec)** | Record code runs as JSON traces; everystate checks each run is a behaviour the spec allows. The **spec is the expected output**. |
| **`-simulate` (spec → code)** | Generate random spec behaviours and replay them on the code; catches the code **refusing** steps the spec allows. |
| **Plant bugs** | Insert realistic bugs to prove the tests can fail; example tests often pass while MBT fails. |
| **Disagreement** | When code and model disagree, deciding which is wrong is a **product decision**. Never weaken the model until it passes. |
| **What a pass covers** | The model at the stated bounds and generated runs; **not** the real DB, network or clock (those need integration tests). |

## 7. Lean: verified oracle (lean.md + mbt.md Part B)

| Concept | Meaning |
|---|---|
| **Lean 4** | A **functional programming language** and a **proof assistant** in one language. |
| **Propositions as types** | A theorem is a type, a proof is a program of that type; checking a proof = type-checking. |
| **Kernel** | Small trusted core that checks every proof; if it accepts, the proof is correct. |
| **Proof vs test** | A test covers the inputs it ran; a proof covers **every input** meeting the hypotheses. |
| **`#guard`** | A test that runs at compile time (`lake build` fails if it fails). |
| **Tactics** | Commands that transform the goal step by step: `rfl` (both sides compute equal), `simp` (rewrite with definitions), `induction`, `omega` (linear arithmetic). |
| **Termination** | Lean accepts recursion only if it terminates; `termination_by` gives a decreasing measure. |
| **`partial def`** | "Trust me, it terminates": compiles and runs, but **no proof can look inside it**. |
| **Kruskal fix** | Delete a node's edges when expanding it, so `g.length + frontier.length` decreases. |
| **3 theorems** | The output is a **tree**, **spanning**, and **minimum** (plus `subgraph`). |
| **Review the statement, not the proof** | The kernel checks the proof; humans must check the theorem says what they mean. |
| **Statement checklist** | Spec **independent of the code**; right **hypotheses** (none impossible); **edge cases** match; definitions really mean what they claim. |
| **Escape hatches** | `sorry`, `admit`, `axiom`, `partial` let a build pass without a proof; grep for them in CI. |
| **Agent rules** | Pin the Lean version; iterate against the compiler; **freeze statements** (diff them); no escape hatches; no Mathlib. |
| **Correlated error** | Comparing with a second implementation misses bugs both share. |
| **Verified oracle** | A proved Lean implementation used to check ports: `t` is an MST iff it spans `g` and `weight t = weight (kruskal g)`. Proofs cover the Lean code; ports must still be **tested**. |
| **TLA+ vs Lean** | Interleaving steps (queues, leases, caches) → **TLA+**. Pure function with a precise spec → **Lean**. Proof too costly → **PBT** with a brute-force small-scope oracle. |

## Practice Q&A (in the lecturer's style)

**Likely 25-point questions**

1. List the two axes for classifying testing techniques and the techniques on each axis.<details><summary>Answer</summary>Scope: unit, integration, E2E. Inputs and oracle: example-based, property-based, fuzzing, model-based.</details>
2. Define property-based testing: what does the tester write, and what does the framework do?<details><summary>Answer</summary>The tester writes a strategy for inputs and an invariant that must hold for all of them. The framework generates hundreds of inputs, runs the test, and shrinks any failure to a minimal case.</details>
3. List 4 kinds of properties used in property-based testing.<details><summary>Answer</summary>Round-trip (`decode(encode(x)) == x`), invariants (size or sum preserved), idempotence (`f(f(x)) == f(x)`), agreement with a reference implementation, metamorphic relations.</details>
4. How does one write a property-based test using Python Hypothesis?<details><summary>Answer</summary>Decorate the test with `@given(strategy)` (e.g. `st.lists(st.integers())`, `st.builds(...)`) and assert the property inside; tune with `@settings(max_examples=...)` and pin cases with `@example(...)`.</details>
5. Define model-based testing: what is the input, what is the oracle, and what kind of system is it for?<details><summary>Answer</summary>Input: generated sequences of operations, run on both an abstract model and the real system. Oracle: the two must agree. It is for stateful systems like caches, queues and protocols.</details>
6. Compare property-based testing and fuzzing.<details><summary>Answer</summary>PBT uses structured generators and a semantic oracle (a property). Fuzzing uses huge numbers of mutated inputs with coverage feedback, and its oracle is only "it didn't crash".</details>
7. What is mutation testing and why is it better than line coverage?<details><summary>Answer</summary>It plants small bugs in the code and checks whether the tests catch them. Coverage only shows code ran; a surviving mutant shows a check is missing.</details>
8. List the stages of development and the kind of test written at each.<details><summary>Answer</summary>Spec → acceptance tests; design → properties; implementation → unit tests/TDD; integration → integration and E2E smoke tests; production → regression tests; refactoring → differential and mutation tests.</details>
9. What are the guidelines for writing acceptance tests when an agent implements the code?<details><summary>Answer</summary>Test through the public interface, keep traceability to the scenario, stub the LM, and make the tests read-only for the agent (CODEOWNERS).</details>
10. What are the components of a TLA+ model used for model-based testing?<details><summary>Answer</summary>State (variables, with `Init`), actions (atomic steps with guards, combined in `Next`) and the promise as an invariant; plus a `.cfg` file with constants and bounds.</details>
11. How does one use a verified Lean implementation as a test oracle for a Python port?<details><summary>Answer</summary>Prove the Lean code correct (tree, spanning, minimum), build it as an oracle executable, then generate inputs with Hypothesis and assert the oracle accepts the port's output.</details>
12. Why is generative testing more valuable in AI-assisted development?<details><summary>Answer</summary>When an agent writes both the code and the example tests, both can miss the same edge cases. Generated inputs and independent oracles are much harder to cheat.</details>

**Short concept checks**

13. Unit vs integration vs E2E: one weakness of each?<details><summary>Answer</summary>Unit misses interaction bugs; integration is slower and needs setup; E2E is slow, flaky, and hard to locate the fault.</details>
14. What is the test pyramid?<details><summary>Answer</summary>Many unit tests, fewer integration tests, a handful of E2E tests.</details>
15. What is shrinking?<details><summary>Answer</summary>Reducing a failing generated input to the smallest input that still fails.</details>
16. How many examples does Hypothesis try by default, and how do you change it?<details><summary>Answer</summary>100; use `@settings(max_examples=N)`.</details>
17. What does `st.builds` do?<details><summary>Answer</summary>It generates objects by calling a class or function with values drawn from a strategy for each field.</details>
18. What is `@example` for?<details><summary>Answer</summary>It forces a specific input to always be tested, such as a past counterexample or a boundary like `confidence = 0.6`.</details>
19. Which Hypothesis feature supports model-based testing?<details><summary>Answer</summary>`RuleBasedStateMachine`: rules are operations interleaved randomly, with invariants checked after each step.</details>
20. What is differential testing?<details><summary>Answer</summary>Running two implementations on the same inputs and flagging any disagreement, e.g. old vs new during a refactor.</details>
21. What is TDD, and where do its tests come from?<details><summary>Answer</summary>Red, green, refactor: one failing test, minimum code, clean up. Tests come from the contract's boundaries, not from the code.</details>
22. Why separate the test step from the code step when an agent does TDD?<details><summary>Answer</summary>If it writes both together, it can make them agree with each other instead of with the spec.</details>
23. What is the rule for regression tests?<details><summary>Answer</summary>Every confirmed bug becomes a failing test before the fix, at the lowest level that reproduces it, and stays in the suite.</details>
24. A model mislabels a crash report: where does the regression go?<details><summary>Answer</summary>Into the evaluation dataset, not a unit test, because the stochastic behaviour would make a unit test flaky.</details>
25. What does it mean if you cannot state a property for a component?<details><summary>Answer</summary>Its boundary is probably wrong: it mixes deterministic and stochastic logic, or its contract isn't decided.</details>
26. What is TOCTOU in the job-queue example?<details><summary>Answer</summary>A worker checks its lease, pauses, and commits after the lease expired and another worker claimed the job, so the job commits twice.</details>
27. How does a fencing token fix it?<details><summary>Answer</summary>Each claim increments a token and the commit is a conditional write accepted only with the current token, so check and write are one atomic step.</details>
28. Why must Check and Commit be separate actions in the model?<details><summary>Answer</summary>They are two separate DB statements and other steps can happen between them; merging them would hide the bug.</details>
29. What is the small scope hypothesis?<details><summary>Answer</summary>Most design bugs show up already with tiny configurations, such as 2 workers and 1 job.</details>
30. `conform` vs `-simulate`?<details><summary>Answer</summary>`conform` checks a recorded code run is allowed by the spec (code → spec); `-simulate` generates spec behaviours to replay on the code (spec → code).</details>
31. Code and model disagree: what do you do?<details><summary>Answer</summary>Decide which side is wrong as a product decision; never weaken the property or model just to pass.</details>
32. What does "propositions as types" mean in Lean?<details><summary>Answer</summary>A theorem is a type and a proof is a program of that type, so checking a proof is type-checking.</details>
33. Why is `partial def` a problem?<details><summary>Answer</summary>Lean compiles it but no proof can look inside it, so nothing about it (or its callers) can be proved.</details>
34. With a Lean proof, what must the human review?<details><summary>Answer</summary>The theorem statement: its definitions, hypotheses and edge cases. The kernel checks the proof.</details>
35. List the escape hatches to forbid in Lean.<details><summary>Answer</summary>`sorry`, `admit`, `axiom` and `partial def`.</details>
36. What is a correlated error, and how does a verified oracle avoid it?<details><summary>Answer</summary>Two implementations sharing the same bug agree, so comparison misses it. A proved oracle is correct for every input, so it can't share the bug.</details>
37. When do you choose TLA+ vs Lean vs plain PBT?<details><summary>Answer</summary>TLA+ for interleaving stateful steps; Lean for a pure function with a precise spec; PBT with a brute-force small oracle when proof is too costly.</details>
