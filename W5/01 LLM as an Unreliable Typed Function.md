---
course: LLM-SE 2027
week: W5
tags:
  - Contracts
  - Validation
  - Reliability
  - Decomposition
---
# The LLM as an Unreliable Typed Function

In W3 you made your triage feature (`src/triage/`) typed and validated end to end.
This week we look at that boundary as an engineering object in its own right. A model
call looks like a function with a type. It behaves like a remote service that is sometimes
down and sometimes returns well-formed nonsense, and whose output is a sample from a
distribution.

Key points:
* Writing down the type of the call is usually easy. Design is need to decide 
  what inputs can be used reliably, how to decompose the computation in stages, and what 
  happens when the call does not honor it.
* Validation catches the failures you can detect on one call. Evaluation catches the
  ones you can only see statistically (over a population of inputs). 
* Degraded behaviour is part of the specification. If you do not specify it, it still
  happens, unplanned and unmeasured.
* Decomposition is the main tool for putting each piece of the task where it can be
  verified.

---

## 1. Typing is a Promise the Model cannot Keep

The W1 specification gives triage a clean signature:

```python
def triage(issue: Issue) -> TriageRecord: ...
```

The function you actually call behaves more like this:

```text
triage : Issue -> Distribution[ TriageRecord            # well-formed, maybe right
                              | TriageRecord            # well-formed, wrong
                              | Malformed(text)         # not parseable / schema violation
                              | Refusal(text)
                              | Truncated(text)         # hit max_tokens mid-object
                              | TransportError ]        # timeout, 429, 5xx
```

(HTTP return code 429 means "Too Many Requests" - it is returned by a server that has a rate limiting functionality.
A code 5xx - for example, 503 indicates a server error when processing the HTTP request.  See [HTTP return codes](https://en.wikipedia.org/wiki/List_of_HTTP_status_codes))

An LLM call differs from an ordinary function in three ways:

1. **Partial.** Some calls return nothing usable.
2. **Non-deterministic.** The same input can produce different outputs (sampling,
   batching, provider-side changes behind a model alias).
3. **Wrong but well-typed.** The worst outputs are those that pass every check you write but are still semantically wrong.

Accordingly, the work of implementing the LLM call in a safe manner splits into three parts:

| Part | Question | Where |
|---|---|---|
| **Contract** | What may a caller rely on? | Types, invariants, the spec |
| **Enforcement** | How is the contract checked at the boundary? | Parser, validators |
| **Policy** | What happens when enforcement fails? | Retry, fallback, degraded result |

```mermaid
flowchart LR
  I[Issue] --> Pre{Preconditions<br/>fence, size, repo known}
  Pre -->|ok| LLM[[LLM call]]
  Pre -->|violated| Deg
  LLM --> Parse{Parse}
  Parse -->|ok| Syn{Schema valid?}
  Parse -->|fail| Pol
  Syn -->|ok| Sem{Semantic<br/>invariants?}
  Syn -->|fail| Pol
  Sem -->|ok| Rec[TriageRecord]
  Sem -->|fail| Pol{Policy}
  Pol -->|retry| LLM
  Pol -->|fallback| FB[Alternative method]
  Pol -->|give up| Deg[Degraded result<br/>defined by spec]
  FB --> Syn
```

The details are not critical, but **every path must end in a value of the output type.**
No exception should reach the caller, and no issue silently disappear. 

---

## 2. A Failure Taxonomy for one Model Call

Your policy has to name the failures it responds to. This taxonomy is ordered by how hard
each failure is to detect:

| # | Failure | Triage example | Detected by | Typical response |
|---|---|---|---|---|
| 1 | Transport | timeout, HTTP 429, 5xx | Exception from the client | Retry with backoff; honor `retry-after` |
| 2 | Truncation | `max_tokens` reached inside the JSON | `finish_reason == "length"`, then a parse error | Raise the budget, or shorten the input deterministically |
| 3 | Format | Prose around the JSON; a missing field | Adapter / parser (`AdapterParseError` in DSPy) | Retry, giving the parse error as feedback |
| 4 | Schema | `issue_type = "defect"` | Pydantic `Literal` | Reject, or coerce through an explicit alias table (§3.3) |
| 5 | Semantic invariant | Component not in this repo's vocabulary; a quoted signal that does not occur in the issue | Custom validators | Reject, then repair or degrade |
| 6 | Refusal | "I can't help with that" | Pattern, or a missing structured output | Fallback |
| 7 | Plausible but wrong | `enhancement` for a confirmed bug | **Not detectable per call** | Measured on a dataset |
| 8 | Adversarial steering | Injected text pushes severity to `critical` | Partly: injection scan. Mostly: architecture | Containment [ADR-0004](../W1/triage-spec-examples/docs/adr/0004-issue-text-is-untrusted.md), escalation [ADR-0005](../W1/triage-spec-examples/docs/adr/0005-escalate-on-low-confidence.md) |

Rows 1 to 6 are the contract's job. Rows 7 and 8 are where your effort goes. Constrained
decoding removes rows 3 and 4 almost entirely and does nothing for rows 5 to 8. A
JSON schema guarantees the *form* of a record, never its *truth*.

> A useful habit: for every check you write, name the row it belongs to. If most of your
> code handles rows 3 and 4 and nothing measures row 7, you should plan to reallocate effort accordingly.

---

## 3. Contracts at the Model Boundary

Design by Contract (Meyer, 1992) defines a vocabular to specify safety contraxts: 
* **preconditions** the caller guarantees, 
* **postconditions** the component guarantees, 
* **invariants** always hold. 

For an LLM component, the postconditions are claims about *every* output, which the model cannot guarantee, so the boundary (our code) must check them.

### 3.1 Preconditions

These are checked *before* you pay for a call:

- The issue text is fenced as untrusted data ([ADR-0004](../W1/triage-spec-examples/docs/adr/0004-issue-text-is-untrusted.md)).
- The input fits the budget. Truncate the body deterministically, for example by keeping
  the title, the template sections and the first *n* characters, and **record that you
  truncated** (silent truncation would be a silent quality drop).
- The repository is known and has a component vocabulary. If it does not, you already
  know `component` will be `unknown`. Do not ask the model to invent one.

### 3.2 Postconditions: Syntactic, Semantic, Provenance

Most teams stop at the syntactic layer. 
The semantic layer is also important and can catch many defects.

| Layer | Example check | Catches |
|---|---|---|
| Syntactic | `issue_type ∈ {bug, enhancement, …}`, `0 ≤ confidence ≤ 1` | Shape errors |
| Vocabulary | `component ∈ components_for(repo) ∪ {unknown}` | Invented components |
| Grounding | every `key_signal` is a substring of the issue text | Fabricated evidence |
| Cross-field | `severity == unknown` unless `issue_type == bug` (if the spec says so) | Incoherent records |
| Provenance | model id, program version and path taken (primary / retry / fallback) are recorded | Unreproducible results |

Testing for grounding of AI decisions is critical: in W1, our DSPy reference signature asks for
[`key_signals`](../W1/src/triage/extract.py) which are described as "short quoted phrases from the issue". 
You can verify that in the returned values are indeed present in the issue text.
This turns the free-text field into a checkable claim. 

In general, Pydantic validators can take *context*, so the per-call facts (the issue text, the repo's
vocabulary) can be used by the validator without requiring a global state:

```python
from typing import Literal, Self
from pydantic import BaseModel, ValidationInfo, model_validator

IssueType = Literal["bug", "enhancement", "documentation", "question", "meta", "unknown"]

class RawTriage(BaseModel):
    issue_type: IssueType
    component: str
    key_signals: list[str]
    confidence: float

    @model_validator(mode="after")
    def check_against_input(self, info: ValidationInfo) -> Self:
        ctx = info.context or {}
        allowed: set[str] = ctx.get("allowed_components", set())
        text: str = ctx.get("issue_text", "").lower()
        if self.component not in allowed | {"unknown"}:
            raise ValueError(f"component {self.component!r} not in vocabulary")
        missing = [s for s in self.key_signals if s.lower() not in text]
        if missing:
            raise ValueError(f"key_signals not found in issue text: {missing}")
        return self

raw = RawTriage.model_validate(
    payload,
    context={"allowed_components": {"dto", "openapi"}, "issue_text": title + "\n" + body},
)
```

### 3.3 Coerce or Reject?

W1 artifacts disagree with each other in the following points:

- **[SRS FR-E-04](../W1/triage-spec-examples/docs/srs-excerpt.md)**: "ITS shall reject any model output that does not satisfy Table 1,
  *without coercion*."
- A typical implementation ([`normalize.py`](../W1/src/triage/normalize.py) in the W1 reference solution) maps
  `"defect" → bug`, `"feature request" → enhancement`, `"minor" → low`.

Both positions are defensible. Coercion saves a retry and is visible in one table. Rejection
is a conservative choice, it has the benefit that it makes a drifting model show up as failures rather than as
quietly re-labelled output. What is *not* defensible is leaving the choice implicit. If you coerce:

1. Put the alias table in one place, under review, like any other policy.
2. **Count every coercion** and report the coercion rate next to accuracy. A coercion rate
   that rises after a model upgrade is an early drift signal.
3. Never coerce into a value that changes routing without a trace. Mapping `"blocker"` to
   `critical` triggers escalation ([FR-R-05](../W1/triage-spec-examples/docs/srs-excerpt.md)), so the record should say it was coerced.

---

## 4. Retries

A retry is only useful if the second attempt differs from the first.

| Cause of failure | Will a plain retry help? |
|---|---|
| Transient transport (403, 429, timeout) | Yes, with [exponential backoff and jitter](https://prismatic.io/blog/how-do-i-implement-exponential-backoff-with-jitter/) |
| Stochastic format slip at temperature > 0 | Often |
| Same prompt, temperature 0 | Rarely, since you get the same answer |
| Same prompt, **response cache on** | **Never**: you get the *cached* failure back |
| Missing information in the context | No: the model cannot know what it was not told |

Be careful of the cache issue: DSPy caches LM calls by default (`dspy.LM(..., cache=True)`),
which is what makes our evaluation runs reproducible (the [replay cassette](../evaluation/01 Evaluation I.md)). A naïve `for attempt in range(2)` around a `dspy.Predict` call returns the identical, still invalid, answer twice. A retry must change something:

- **Repair prompting**: give the validation error back to the model ("`component` must be
  one of …; you returned `routing`"). `dspy.Refine` does this automatically. It runs the
  module up to *N* times and, after each failed attempt, generates feedback that becomes a
  hint for the next one.
- **Fresh sample**: a different rollout at temperature > 0. `dspy.BestOfN` runs *N*
  rollouts and keeps the first one that reaches the reward threshold (otherwise the best
  one).
- **More budget**: to deal with truncation (increase `max_tokens`).

```python
def reward(args: dict, pred: dspy.Prediction) -> float:
    try:
        RawTriage.model_validate(pred.toDict(), context=contract_context(args))
        return 1.0
    except ValidationError:
        return 0.0

classify = dspy.Refine(module=dspy.Predict(TriageIssue), N=2, reward_fn=reward, threshold=1.0)
```

(`dspy.Refine` and `dspy.BestOfN` used to be called `dspy.Assert` / `dspy.Suggest` in DSPy 2.6.)

Three rules are important to control retries:

1. **Bound retries.** [FR-E-05](../W1/triage-spec-examples/docs/srs-excerpt.md) says at most one retry. Bound total latency and cost as well:
   one retry on a 5% failure rate costs 1.05 calls on average, but 2 calls for that 5% of
   issues.
2. **Log every attempt.** The retry rate is a metric. A component that "works" with 30%
   retry rate is a component with a 30% failure rate and a hidden cost.
3. **Evaluate the system as deployed, retries included.** Retry-until-valid is a selection
   procedure: it shifts the output distribution toward outputs that pass the validator.
   That is usually what you want, but it means the single-call accuracy you measured is not
   the accuracy you ship.

---

## 5. Fallbacks

A fallback is a different *method* for the same contract. For triage, a reasonable chain
ordered by trust is:

1. **Primary**: the decomposed prompt program (§7).
2. **Alternative model or provider**: protects against outages and refusals by the provider. 
   It is important to make the repeated calls **diverse**: A second model behind the same provider 
   would share the provider outage, and a second prompt on the same model would share the same 
   invocation problems.
3. **Non-LLM method**: rules. Both `hono` and `litestar` use GitHub *issue forms*. hono's bug
   form has a section headed `What steps can reproduce the bug?`, and litestar's `BUG.yml`
   form auto-applies the `Bug :bug:` label. A rule that reads the template structure gives
   you `issue_type` and `has_reproduction_steps` with no model at all, on the issues that
   used a template. In general, it is helpful to analyze how data is generated.
4. **Human**: the failure record is routed to `triage-manual` ([FR-R-06](../W1/triage-spec-examples/docs/srs-excerpt.md)).

Principles:

- **Same type, declared quality.** A fallback returns the same output type, and the record
  says which path produced it. Downstream code may treat a rule-based record differently,
  for example by capping its confidence.
- **Fallbacks are code that runs when things are already going wrong**, so they are the
  least exercised and least tested code in the system. Give each one its own tests and its
  own row in the evaluation report.
- **Watch for correlated failure.** If an injected instruction fools the primary model, will
  it fool the fallback model too? A rule-based fallback has different failure modes, and
  that is its value.

---

## 6. Defined Degradation

"Graceful degradation" is a desirable quality attribute of a system. 
It must be specified explicitly. 
Write it down as a table in the spec, with the downstream consequence of each mode:

| Mode | Condition | Record produced | Routing consequence |
|---|---|---|---|
| **Full** | All steps valid | All fields | Normal routing (FR-R-02…05) |
| **No component** | The component step abstains or fails validation | `component = null`, other fields set | Route by type. Owner routing (`add-component-owners`) falls back to `engineering` |
| **Rules only** | The LLM is unavailable - use a template for the issue | Type and repro from the template, `severity = unknown`, `confidence ≤ 0.5` | Escalation flag set |
| **Failure** | Nothing valid | `TriageFailure` with the error | `triage-manual`, 72 h ([FR-R-06](../W1/triage-spec-examples/docs/srs-excerpt.md)) |

Make the modes values of the output type, so the type checker forces every consumer to
handle them:

```python
from typing import Annotated, Literal
from pydantic import BaseModel, Field

class Full(BaseModel):
    mode: Literal["full"] = "full"
    record: TriageRecord

class Partial(BaseModel):
    mode: Literal["partial"] = "partial"
    record: TriageRecord            # with the missing fields set to None
    missing: list[str]              # which fields, and why
    via: Literal["llm", "rules"]

class Failed(BaseModel):
    mode: Literal["failed"] = "failed"
    error: str

# Disjoint union type with 'mode' discriminator
TriageResult = Annotated[Full | Partial | Failed, Field(discriminator="mode")]
```

Then **monitor the mix**. "Partial: 4% last week, 19% today" is a better incident signal
than any accuracy number, because you have it without labels and you have it immediately.

---

## 7. Task Decomposition

The W1 extractor is one call that returns eight fields. Each field needs different
evidence and can be checked in a different way, and a single call hides all of this complexity.

### 7.1 Why Decompose

1. **Each step gets its own contract and its own evaluation.** When the record is wrong,
   you can tell which step failed.
2. **Steps need different evidence.** Type needs the issue text. Component needs knowledge
   of the *codebase* (next notes). Severity matters only for bugs.
3. **Some steps stop being stochastic.** Template parsing, injection scanning, confidence
   aggregation and routing are ordinary code with ordinary tests.
4. **Steps can use different models.** A small model for type, a larger one for the
   component choice, none for templates.
5. **Optimizers work per step.** DSPy tunes each predictor's instructions and
   demonstrations separately (see the DSPy notes).

### 7.2 Decomposition Cost

- **More calls**: more latency (unless parallel), more cost.
- **Compounding error**: if three steps must all be right and each is right 90% of the
  time independently, the record is fully right 73% of the time.
- **Lost joint context**: a step that sees only part of the evidence cannot use the rest.
  This problem can be avoided by routing the output of one sub-call to another, but this 
  in turn prevents parallel calls.
- **Interfaces become your problem**: each arrow between two steps is an internal contract.

**Rule of thumb**: split where the *evidence* or the *verification method* changes. Do not
split where two steps would only re-read the same text to answer closely related
questions. 

### 7.3 Example: A Decomposition of Triage

```mermaid
flowchart TD
  A[Issue title + body] --> S["(D) Fence + injection scan"]
  S --> T["(D) Parse template sections<br/>version, runtime, repro, expected"]
  T --> TY["(L) Classify issue_type"]
  T --> RP["(D+L) Reproduction steps?<br/>section present → LLM judges content"]
  TY -->|bug| SV["(L) Severity"]
  S --> C1["(D) Assemble context<br/>symbol hits, similar issues, component cards"]
  C1 --> C2["(L) Choose component<br/>from candidates, or abstain"]
  TY --> AG["(D) Aggregate: confidence,<br/>review reasons, mode"]
  RP --> AG
  SV --> AG
  C2 --> AG
  AG --> R["(D) Route (W1 router)"]
```

`(D)` marks a deterministic step and `(L)` an LLM step. Note `has_reproduction_steps`: the
template tells you a repro *section* exists and is non-empty, which is a strong
deterministic signal, but only a reader can tell a real repro from "see above". A hybrid
step uses the rule where it is decisive and the model where it is not.

### 7.4 Confidence in a Decomposed Program

The W1 signature asks the model for `confidence` and routes on it ([FR-R-05](../W1/triage-spec-examples/docs/srs-excerpt.md): escalate when severity is high and confidence < 0.6). Self-reported confidence is poorly calibrated. In a
decomposed program you can derive confidence from evidence instead:

- **Agreement** between the template signal and the model's type.
- **Support** from the context: did retrieval find any candidate component at all, and
  did the chosen one have a symbol hit?
- **Stability**: do *k* samples at temperature > 0 agree?

Whatever you choose, **[calibration](https://scikit-learn.org/stable/modules/calibration.html)** is an evaluation question: bin by confidence and check that items at 0.8 are right about 80% of the time.

---

## 8. Summary

- An LLM call has the type you declare once you enforce it. Separate the
  contract, its enforcement, and the policy for violations.
- Classify failures by detectability. Contracts handle form, vocabulary, grounding and
  coherence. Plausible-but-wrong output needs evaluation.
- Semantic postconditions such as vocabulary membership, grounding of quoted evidence and
  cross-field rules are cheap and often effective.
- Coercion is a policy. Make it explicit and count how often it happens.
- A retry must change something: feedback, sample or budget. With caching on, a plain
  retry returns the same failure.
- Fallbacks honor the same contract, record their provenance, and must be tested like primary
  code.
- Degraded modes belong in the spec, as values of the output type with defined routing
  consequences.

**Check Yourself**

1. Your validator rejects 6% of outputs. After you add a retry with `cache=True` and an
   identical prompt, the rejection rate is still 6%. Why?
2. Which of the eight failure rows can constrained decoding eliminate? Which can a
   grounding check reduce?
3. In W1, under [FR-E-04](../W1/triage-spec-examples/docs/srs-excerpt.md), is mapping `"feature request" → enhancement` allowed? Write the ADR
   that would allow it.
4. Give a case where decomposing triage further *lowers* end-to-end accuracy.
