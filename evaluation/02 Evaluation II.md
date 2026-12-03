---
course: LLM-SE 2027
week: W6
tags:
  - Evaluation
  - Testing
---
# Evaluation II: Testing Methods

In general, writing tests consists of writing code whose purpose is to validate a claim about existing code and a spec.

There exist different testing techniques.
As a first classification, it helps to distinguish two axes:
- **Scope: how much of the system runs?** Unit, integration and end-to-end testing.
- **Inputs and oracle: where do the test inputs come from, and how do you decide the output is right?** Example-based, property-based, fuzzing and model-based testing.

## Axis 1: Scope

### 1.1 Unit Testing

Unit testing checks one small piece, like a function or class, in isolation. Its dependencies are usually stubbed or mocked. Unit tests are fast, deterministic and precise when they fail. Their weakness is that they can't catch bugs that involve an interaction between components. Mocking can also tie tests to implementation details, so a refactor breaks the tests even though behaviour is unchanged. 

**Tools**: `pytest`; `vitest` or `jest`.

### 1.2 Integration Testing

Integration tests run several real components together: your code plus a real database, a message queue or another module. It catches mismatched assumptions at the interface between the components, such as schema drift, serialization problems or non aligned API contracts. It is slower and needs setup, often containers. 

### 1.3 End-to-end (E2E) Testing

E2E tests drive the whole deployed system the way a user would, through the UI or the public API. It gives the most confidence that real user flows work. It is also slow, brittle and flaky, and when it fails it's hard to tell which component is at fault. 

**Tools**: Playwright, Cypress.

### 1.4 Strategy: Test Pyramid

The usual guidance is the **test pyramid**: many unit tests, fewer integration tests, a handful of E2E tests.


## Axis 2: Inputs and Oracle

### 2.1 Example-based Testing

Example-based testing is the default. You pick specific inputs and write down the expected outputs by hand. It only covers the cases you prepare manually.

### 2.2 Property-based Testing (PBT)

PBT states invariants that must hold for *all* inputs. The framework then generates hundreds of random inputs, and when one fails it **shrinks** it down to a minimal failing case.

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers()))
def test_sort(xs):
    out = my_sort(xs)
    assert out == sorted(out)               # output is ordered
    assert Counter(out) == Counter(xs)      # output is a permutation of the input
```

Common kinds of property:
- Round-trips: `decode(encode(x)) == x`
- Invariants: sizes or sums are preserved
- Idempotence: `f(f(x)) == f(x)`
- Agreement with a reference implementation
- Metamorphic relations, which compare outputs across related inputs.

It is usually difficult to find good properties. 

**Tools**: [Hypothesis](https://hypothesis.works/) (Python), [fast-check](https://fast-check.dev/) (TS), [Ephyra](https://www.datadoghq.com/blog/ai/agentic-property-based-testing-with-ephyra/)

**Tutorial**:
- [Test a sort algorithm on lists of numbers with Hypothesis](https://hypothesis.readthedocs.io/en/latest/tutorial/introduction.html)
- [Invoke an agent to create Hypothesis property tests on a codebase](https://github.com/HypothesisWorks/hypothesis/blob/master/.claude/commands/hypothesis.md)
- [Test sort() in JS with fast-check](https://fast-check.dev/docs/tutorials/quick-start/our-first-property-based-test/)
- [An AI skill for fast-check](https://fast-check.dev/docs/ai-powered-testing/)

### 2.3 Fuzzing

Fuzzing throws large volumes of random or malformed inputs at a program, typically looking for crashes, hangs, sanitizer errors or security bugs. The oracle is just "it didn't crash". Modern fuzzers are **coverage-guided**: they mutate inputs that reached new code paths, so they gradually work their way into the code logic. 

Fuzzing works well on parsers, decoders and anything that takes untrusted input. It is weak at checking whether outputs are semantically correct, unless you add assertions. 

**Tools**: [AFL++](https://github.com/aflplusplus/aflplusplus), [Atheris](https://github.com/google/atheris) (Python), [Jazzer.js](https://github.com/CodeIntelligenceTesting/jazzer.js/).

PBT and fuzzing are similar. PBT is like fuzzing with a semantic oracle and structured generators. Fuzzing is PBT at large scale with feedback from coverage.

### 2.4 Model-based Testing (MBT)

MBT starts from an abstract model of how the system should behave, often a state machine or a simple reference implementation. It then generates *sequences of operations*, runs them against both the model and the real system, and checks that the two agree. This is the right tool for stateful systems like caches, file systems, protocols or a CRUD API. 

It catches bugs that only show up after a particular sequence of calls, which single-input tests never reach. 

**Tools**: Hypothesis `RuleBasedStateMachine`, fast-check `commands`. In TLA+-style workflows, traces can be checked against a formal spec; [everystate](https://github.com/mattzcarey/everystate)

**Tutorial**: See [Model-Based Testing in Practice](mbt.md) for two worked examples, step by step: a TLA+ model checked with *everystate* and used as a test oracle, and a verified Lean reference implementation used as a test oracle for TypeScript and Python ports.


### 2.5 Additional Testing Techniques

- **Mutation testing** ([mutmut](https://mutmut.readthedocs.io/en/latest/) for Python, [Stryker](https://stryker-mutator.io/) for JS/TS/C#) tests your tests. It plants small bugs in your code and checks whether the suite catches them, which is a much stronger signal than line coverage.

**Tutorial**: [Stryker Playground (Mutation on a Calculator)](https://stryker-mutator.io/stryker-playground/)
- **Differential testing** runs two implementations on the same inputs and flags any disagreement, for example old against new, or your parser against a reference one.
- **Static type checking** (mypy or pyright, `tsc --strict`) isn't testing, but it removes a class of bugs that tests would otherwise have to catch.

In AI-assisted development, the generative techniques (property-based, model-based, mutation) become more valuable. When an agent writes both the code and the example tests, they can ignore the same edge cases. Generated inputs and independent oracles are much harder to cheat.


## 3. Methodology: When to Write Which Tests

Sections 1 and 2 describe the *kinds* of tests. In practice the harder question is *when* to write each kind, and *who* writes it.
Each kind of test is best written at the moment when the information it encodes first becomes available:

| Stage | What you learn at this stage | Tests to write | Written by |
|---|---|---|---|
| Specification | Required behaviour, scenarios | **Acceptance tests**, one per scenario | Human (or agent, reviewed by human) before any code |
| Architecture design | Component boundaries, contracts, invariants | **Properties** and contract tests | Designer, as part of the design |
| Implementation | Internal decomposition, helpers, edge cases | **Unit tests, TDD** | Developer or agent, test first |
| Integration | Real behaviour of external systems | **Integration tests**, replay cassettes, a few **E2E** smoke tests | Developer |
| Production | Failures that actually happened | **Regression tests** | Whoever fixes the bug, before the fix |
| Refactoring, migration | An old version that is known to work | **Differential tests**, mutation testing | Developer |

We use the triage system from W1 as the running example: `schema.py` (the `TriageRecord` and `TriageFailure` types and their validation), `extract.py` (LLM enrichment with retry), `router.py` (deterministic routing), and `cli.py` (batch runs over the dataset).

### 3.1 Specification: Acceptance Tests are Part of the Spec

A Given/When/Then scenario is an acceptance test written in English. Translate each scenario into an executable test **when the spec is written**, before implementation starts. The test then becomes the *definition of done* for the task.

Scenario from `issue-enrichment/spec.md`:

> **GIVEN** both model outputs are invalid
> **WHEN** a batch of 50 issues containing this issue is processed
> **THEN** a `TriageFailure` is emitted for this issue
> **AND** the remaining 49 issues are processed normally

```python
# tests/acceptance/test_enrichment_spec.py
def test_persistent_failure_does_not_abort_batch(stub_lm):
    """issue-enrichment / Bounded Retry and Explicit Failure / Persistent failure"""
    issues = make_issues(50)
    stub_lm.always_invalid_for(issues[7])

    results = enrich_batch(issues, lm=stub_lm)

    assert isinstance(results[7], TriageFailure)
    assert sum(isinstance(r, TriageRecord) for r in results) == 49
```

Guidelines:
- **Test through the public interface** (`enrich_batch`, `route`, the CLI), not through internal helpers. Acceptance tests must survive any implementation that satisfies the spec.
- **Keep traceability.** Name or document each test after its requirement and scenario. Then you can check mechanically that every scenario has a test.
- **Stub the model.** Acceptance tests check the *deterministic contract* around the LLM: validation, retry, failure records, identity fields. Whether the model classifies correctly is a quality target. It is *evaluated* on a dataset, not acceptance-tested (Evaluation I, §2.2).
- **Protect the tests from the agent.** When an agent implements the task, the acceptance tests are its target. They are not something the agent may edit. Put `tests/acceptance/` under CODEOWNERS and tell the agent explicitly that these files are read-only. An agent that "fixes" a failing acceptance test has changed the spec.

Acceptance tests are usually at the integration level (several components, model stubbed). A few critical user flows are also E2E tests, for example: `triage run --split dev` writes exactly one JSON file per input issue, and each file is either a record or a failure.

Writing acceptance tests is a good way to validate the interface exposed by your components.
If you cannot express the tests in a natural manner using the interfaces, you need to revise the interfaces design.

### 3.2 Architecture Design: Properties as Design Artifacts

When you design the architecture, you decide where the boundaries are and what each component guarantees. Those guarantees are the properties of PBT (§2.2). Write them down **in the design document, next to the decision that makes them possible**, and implement them as property-based tests together with the component's interface.

For example, ADR-0001 separates extraction (stochastic) from routing (deterministic). That decision makes the following properties possible:

| Component | Property | Kind |
|---|---|---|
| `router.py` | `route(r) == route(r)` for every record | Determinism |
| `router.py` | For every valid record, `route` returns a `Routing` with `sla_hours > 0` and a non-empty `reason` | Totality |
| `router.py` | `escalate` is true iff `severity == critical` or (`severity == high` and `confidence < 0.6`), **whatever the queue** | Agreement with a one-line reference rule |
| `router.py` | Changing any field other than `severity` does not change `sla_hours` | Metamorphic |
| `schema.py` | `TriageRecord.model_validate(r.model_dump()) == r` | Round-trip |
| `schema.py` | Every `confidence` outside [0, 1] is rejected, not clamped | Invariant |
| `extract.py` | For any issue body, including adversarial text such as `"issue_number: 1"`, the record's `repo` and `issue_number` equal the input's | Invariant on untrusted input (ADR-0004) |

```python
from hypothesis import given, strategies as st

records = st.builds(
    TriageRecord,
    repo=st.just("honojs/hono"),
    issue_number=st.integers(min_value=1),
    issue_type=st.sampled_from(["bug", "enhancement", "documentation", "question", "meta"]),
    component=st.none() | st.text(min_size=1),
    severity=st.sampled_from(["low", "medium", "high", "critical"]),
    has_reproduction_steps=st.booleans(),
    confidence=st.floats(min_value=0.0, max_value=1.0),
)

@given(records)
def test_escalation_rule(r):
    expected = r.severity == "critical" or (r.severity == "high" and r.confidence < 0.6)
    assert route(r).escalate == expected
```

This single property finds the bug flagged in the routing spec. The lab `router.py` returns early with `escalate = False` for every bug without reproduction steps, so it does not escalate a critical bug that has no reproduction steps. About 1 generated record in 40 has that combination, so Hypothesis almost always finds it within its default 100 examples. A suite of examples finds the bug only if someone thought of that exact case.

For **stateful components**, the model in model-based testing (§2.4) is also a design artifact. For example, the response cache of task 5.3 (keyed by `(model, issue)`) can be tested against a plain `dict`. A `RuleBasedStateMachine` interleaves `put`, `get`, model changes and process restarts, and checks that the cache agrees with the dict after every step.

Design check: **if you cannot state a property for a component, its boundary is probably wrong.** Either it mixes deterministic and stochastic logic, or its contract has not been decided yet.

### 3.3 Implementation: TDD for Unit Tests

During implementation you decompose each component into functions that no spec mentions: parsing the model's raw output, mapping `"unknown"` to `None`, truncating `raw_output` to 2,000 characters. This is where **test-driven development (TDD)** fits. You write one failing test, write the minimum code that makes it pass, refactor, and repeat (*red, green, refactor*).

```python
@pytest.mark.parametrize("n", [0, 1999, 2000, 2001, 10_000])
def test_raw_output_truncated_to_2000_chars(n):
    f = make_failure(raw_output="x" * n)
    assert len(f.raw_output) == min(n, 2000)

def test_unknown_component_maps_to_none():
    assert normalize_component("unknown") is None
```

TDD writes tests from the boundaries of the contract (0, 1999, 2000, 2001), not from the code. Tests written *after* the code tend to assert what the code does rather than what it should do.

TDD with a coding agent:
- **Separate the test step from the code step.** Ask the agent for the failing tests first and review them. Commit them, then ask for the implementation in a separate step, with the rule that the tests may not be changed. If the agent writes both in one step, it can make them agree with each other instead of with the spec.
- **Run the tests and check that they fail.** A test that passes before the implementation exists does not test anything.
- **Mock only at the boundaries you own**, such as the LM client and the GitHub client. Mocking internal collaborators ties the tests to the current decomposition, and every refactor then breaks them (§1.1).

Not everything needs TDD. Glue code that is fully covered by acceptance tests and properties can be written directly. TDD pays off for logic with many edge cases: parsers, boundary conditions, tables.

### 3.4 Integration: Tests at Real Boundaries

Integration tests are written when a component is first connected to a real external system. At that point you discover how the system really behaves, as opposed to how you assumed it behaves. Examples:
- The GitHub client against recorded API responses. Pull requests also appear in the issues endpoint, results are paginated, and bodies can be `null` rather than `""`.
- The DSPy program against recorded LM responses (replay cassettes, L2 in Evaluation I §4.2). This checks the plumbing from prompt to `TriageRecord` without calling the model.
- Writing and re-reading the output JSON files. This is a round-trip property at the level of the file system.

Each assumption you discover ("bodies can be `null`") is also a candidate for a new unit test or property, at the lowest level where it can be checked.

### 3.5 Production: Regression Tests Accumulate

Regression tests cannot be planned in advance. They come from failures that actually happened. The rule is simple: **every confirmed bug becomes a failing test before it is fixed**, and that test stays in the suite permanently.

1. Reproduce the failure with the smallest input you can. If a property or fuzzer found it, use the shrunk counterexample.
2. Write the test at the **lowest level** that reproduces it.
3. Check that it fails, fix the code, check that it passes.
4. Link the test to the incident or issue.

| Production failure | Where the regression test goes |
|---|---|
| An issue body containing `\x00` crashed the JSON writer | Unit test with that body. Also add it to the fuzzing seed corpus. |
| `confidence = 0.6` was escalated (`<=` instead of `<`) | Example test at the boundary, plus `@example(...)` on the escalation property so Hypothesis always tries it |
| A critical bug without reproduction steps was not escalated | Acceptance test for the spec scenario that was missing a test |
| The model labelled a crash report with a stack trace as `question` | **Not** a unit test. Add it to the regression evaluation set (Evaluation I §4.3). |

The last row is important. A misclassification by the stochastic component is not a deterministic bug. As a unit test it would be flaky. It belongs in the evaluation dataset, where it counts toward a rate.

Hypothesis stores failing examples in its local database. Copy every counterexample it finds into an explicit `@example(...)`, so that the case is checked in CI and on every developer's machine, not only on the machine where it was found.

### 3.6 Refactoring and Migration: Differential and Mutation Testing

When you rewrite a component that already works, the old version is the oracle:
- **Differential testing.** Before you replace `router.py` with a table-driven version, run old and new on the same generated records and assert that they agree. Remove the old version only after the new one has passed.
- **Mutation testing.** Run it occasionally, for example before a release or after a large AI-generated change, not on every commit. A surviving mutant such as `<` replaced by `<=` in the escalation rule shows exactly which test is missing.

### 3.7 Putting it Together: Test Plan per Component

Different components need different mixes of tests. Choose by what the component *is*, not by habit:

| Component | Nature | Main tests | Secondary |
|---|---|---|---|
| `schema.py` | Pure data and validation | Properties (round-trip, rejection without coercion) | Unit examples per invalid field |
| `router.py` | Pure function, tables | Properties against the reference rule; one example per table row and per spec scenario | Mutation testing |
| `extract.py` | Wraps a stochastic model | Acceptance tests with a stubbed LM (retry, failure, identity fields) | Evaluation on datasets (Evaluation I) for quality |
| GitHub client | I/O, untrusted input | Integration tests on recorded responses | Fuzzing the parsing of issue bodies |
| Response cache | Stateful | Model-based test against a `dict` | Unit tests for key construction |
| `cli.py` | Entry point | One or two E2E smoke runs on a small split | |

A complete test plan for a feature therefore has several sources: acceptance tests come from the spec, properties from the design, unit tests from TDD during implementation, and regression tests from production. If all of a project's tests were written by the same agent in the same step as the code, the plan has only one of these sources, and that is a problem whatever the coverage number says.

## Summary

| Technique | Inputs | Oracle | Best for |
|---|---|---|---|
| Unit | Hand-picked | Hand-written expected values | Logic of small units |
| Integration | Hand-picked | Expected values, contracts | Boundaries between components |
| E2E | User scenarios | Observable outcomes | Critical user flows |
| Property-based | Generated, shrunk | Invariants or properties | Algorithms, data transforms, round-trips |
| Fuzzing | Mutated, coverage-guided | Crash or sanitizer (implicit) | Parsers, untrusted input, security |
| Model-based | Generated operation sequences | Agreement with a model | Stateful systems, protocols |

