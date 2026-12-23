---
course: LLM-SE 2027
unit: W5
tags:
  - Lab
---
# W5 Lab: Triage as a Prompt Program, with Context Built from the Repository

You will rebuild **your own** W1 triage feature (`src/triage/`, typed and validated in W3)
as a prompt program. It must have an explicit decomposition, contracts at each step, and a
**context assembly step that draws on the repositories themselves**: their issue types,
the labels their maintainers actually use, and components derived from their code.

Most of the lab's weight is on one question:

> **Where does the component vocabulary come from?** Can we trust the repository's folder
> structure, or do we need deeper analysis to identify components?

Work in your W1 lab repository. Read the four W5 notes first; this handout refers to them
as *typed-function*, *DSPy*, *retrieval* and *components*.

**In session (2 h):** Parts 0 to 3, with Part 3 scoped to one repository.
**Homework (feeds Milestone 2):** finish Part 3 for all three repositories, then Parts 4
to 6.

Keep `improvement-log.md` open as in W1. Record every place where the agent, or your own
plan, went wrong.

---

## Rules

- `data/snapshot/test.json` stays **sealed**. Develop on `train`, select on `dev`.
- **Never use an issue's own `labels` as input** when triaging it. For litestar they
  contain the answer (the bug form applies `Bug :bug:` automatically). Labels of *other*,
  training issues are fair context.
- **Issue text is untrusted** (ADR-0004). It should not reach a shell, a path or an
  interpolated command. It should not reach a tool-enabled model, except in Part 6 and only
  after you have written the ADR about safety guardrails.
- **GitHub API**: use a `GITHUB_TOKEN` (in `.env`, not committed). Fetch **once per
  team**, cache the responses under `data/github-cache/`, and do not call the API during an
  evaluation run. Evaluations must be reproducible offline.
- **Upstream clones** go outside your repository (or in a git-ignored folder). You need
  history for co-change analysis:
  ```bash
  git clone --filter=blob:none https://github.com/Textualize/textual.git ../upstream/textual
  git clone --filter=blob:none https://github.com/litestar-org/litestar.git ../upstream/litestar
  git clone --filter=blob:none https://github.com/honojs/hono.git ../upstream/hono
  ```
  Record the commit you analysed (`git -C ../upstream/textual rev-parse HEAD`). 
  The metric numbers you will report depend on this commit.

---

## Part 0: Baseline (15 min)

Run your current `src/triage/` over `dev.json` and record, in `eval/w5-baseline.json`:

- `issue_type` accuracy and macro-F1 **on items that have a `gold_type`** (about 100 of
  240), with the count;
- the validity rate (outputs that passed your contract on the first try), the retry rate
  and the failure-record rate;
- the distribution of `component` per repository, including the share of `unknown`;
- the total cost and the p50 and p95 latency.

Question for the log: 
- For how many dev issues can you check the `component` you produced? 
- What does that say about any claim you make about component quality?

---

## Part 1: Contracts and Decomposition (30 min)

1. **Draw the decomposition** of your new program (see [*typed-function*](./01%20LLM%20as%20an%20Unreliable%20Typed%20Function.md) §7.3). Mark each
   step deterministic (D) or LLM (L).
   Commit the diagram as `docs/w5-decomposition.md`.
2. **Write the contract** of every LLM step: its signature, its semantic postconditions
   (at least *vocabulary membership* and *grounding of quoted evidence*), and the
   step's policy on failure.
3. **Write the degradation table** ([*typed-function*](./01%20LLM%20as%20an%20Unreliable%20Typed%20Function.md) §6): each mode, its condition, the
   record it produces, and the routing consequence. Make the modes values of your output
   type.
4. **Implement** `TriageProgram(dspy.Module)` in `src/triage/`. Requirements:
   - a template-section parser for hono and litestar issue forms (deterministic);
   - bounded retries that **actually change something**. With DSPy's cache on, a plain
     retry returns the same output. Use `dspy.Refine`, or give the error back to the
     model;
   - provenance on every record: model, program version, and the path taken (primary,
     retry, fallback or degraded);
   - a counter for every coercion, if you coerce at all ([*typed-function*](./01%20LLM%20as%20an%20Unreliable%20Typed%20Function.md) §3.3).
5. Add tests under `tests/triage/` for the deterministic steps and for each degraded mode.
   Use a stub LM, so tests do not call the model.

---

## Part 2: The Repository Profile (30 min)

Build `tools/build_profile.py`. For each repository it writes `data/profile/<repo>.json`
with:

1. **Label vocabulary**: every label (`GET /repos/{owner}/{repo}/labels` gives the name,
   colour and description), with its count on *training* issues.
2. **A facet mapping**: each label assigned to *type*, *area*, *status*, *resolution*,
   *version*, *contributor* or *other*, in a reviewed table (`config/label_facets.toml`)
   that you write. This is your anti-corruption layer (*retrieval* §3.3).
3. **Issue forms**: parse `.github/ISSUE_TEMPLATE/*`, and record, per form, its name, the
   labels it auto-applies and its section headings.
4. **Label provenance** (stretch goal): for a sample of 30 training issues per repository,
   fetch the timeline and record *who* applied each type label: the form, a bot or a
   maintainer.

Questions for `docs/w5-findings.md`:

- Which labels are not *types* at all? Which facet does each belong to?
- For each repository, what does `gold_type = bug` actually mean? (Look at what the bug
  form applies.)
- Which labels named in `config/repos.toml` do not exist on the repository, or exist
  under another spelling?

---

## Part 3: Recovering Components

**In session:** do this for **textual**, the hardest case. **Homework:** litestar and
hono.

### 3a. State the Folder Hypothesis

Write partition **F**: one component per folder, or for hono, one per `package.json`
export. Write it as a mapping from glob to component. For textual, decide what to do
with the 122 top-level modules, and **write down your decision**.

### 3b. Extract Structure

Build the import graph ([*components*](./04%20Recovering%20Components%20from%20a%20Codebase.md) §4.1; `dependency-cruiser` or `madge` for hono).
Remove hubs. Run [**community detection**](https://asmithh.github.io/network-science-data-book/class_10_communities1.html) with a fixed seed, at two or three resolutions.
That gives partition **S**.

### 3c. Evolution (homework)

Compute co-change coupling (*components* §4.2) over at least 2,000 commits. Find pairs
with high co-change and **no** import edge. For each of the top five, what behaviour do
the two files share?

### 3e. Weak gold from fixes (homework)

For **at least 40 closed issues per repository** taken from the *train* period, fetch the
linked closing PRs (GraphQL `closedByPullRequestsReferences`) and their changed files.
Drop tests, docs and changelog files. Store the result in
`data/github-cache/fixes-<repo>.json`.

Then evaluate **F** against **S** (and any combined partition) on the criteria in
[*components*](./04%20Recovering%20Components%20from%20a%20Codebase.md) §5: fix locality, coverage, granularity, and stability between your commit
and one about six months earlier. Use half of the linked issues to make design choices
and report on the other half.

### 3f. Decide and Publish

- Write `data/registry/<repo>.toml` in the format of [*components*](./04%20Recovering%20Components%20from%20a%20Codebase.md) §6. 
  You may have an LLM draft the `description` and `aliases` from each cluster's paths, symbols and docstrings.
  **You review every card.**
- Write an ADR: *"How we define components for `<repo>`"*. It must state the options you
  considered, the evidence, the decision, and what would make you revisit it.

**The question to answer in `docs/w5-findings.md`, with numbers:** *For each repository,
can the folder structure be trusted as a component vocabulary for triage? Where does it
fail, and which analysis exposed each failure?*

---

## Part 4: Retrieval-backed Context Assembly (homework)

1. Build the assembler ([*retrieval*](./03%20Retrieval%20as%20Context%20Assembly.md) §2.2). It must use, in this order: structural hits
   (traceback paths, `hono/...` imports and backticked identifiers, resolved through the
   registry), BM25 over **training** issues (excluding the issue itself), and the
   component cards of the candidates.
2. **Log the assembled context of every call** to `runs/<run-id>/contexts.jsonl`.
3. **Measure retrieval separately**: recall@1, @3 and @5 of the weak-gold component
   (from 3e) among the candidates, on the linked dev-period issues. Then measure the
   choice accuracy given a correct candidate. Explain end-to-end accuracy as the product
   of the two ([*retrieval*](./03%20Retrieval%20as%20Context%20Assembly.md) §2.1).
4. Compare three sources of vocabulary on the same metrics: [`config/repos.toml](../W1/config/repos.toml) (the W1
   vocabulary), **F** and your registry.

---

## Part 5: Optimization (Homework)

1. Write the metric ([*DSPy*](./02%20Prompt%20Programs%20with%20DSPy.md) §4). It must handle missing gold labels explicitly, and it must
   include guard metrics (validity, abstention).
2. Compile with `BootstrapFewShot` **or** `GEPA` (`auto="light"`) on `train`, and select on
   a dev subset. For GEPA, write **feedback** that uses training-only information: the gold
   type, and the files of the fixing PR.
3. Save the compiled program to `artifacts/`, commit it, and **read the instructions it
   produced**. Note in the log any instruction that contradicts your spec.
4. Report the improvement over the uncompiled program as a **paired** comparison on dev,
   with the optimization cost ([*Evaluation I*](../evaluation/01%20Evaluation%20I.md) §5.5).

---

## Part 6: The RLM Variant (Homework)

1. **Write the ADR first.** An RLM executes model-written code over a context that
   contains untrusted text, which contradicts ADR-0004 ("the extraction model has **no
   tools**"). Your ADR must supersede that clause explicitly. Specify the sandbox
   (`dspy.RLM` uses a Deno + Pyodide WASM sandbox, with no network and no host
   filesystem), how the issue text enters the REPL (as a variable only), the budgets
   (`max_iters`, `max_llm_calls`), and the fact that the output passes **the same
   contract** as the RAG version.
2. Build a **semi-structured** context for each repository: the profile from Part 2, the
   registry from Part 3, the file tree, a symbol index, and the labelled training issues,
   as JSON. Run `dspy.RLM` for the component step only ([*retrieval*](./03%20Retrieval%20as%20Context%20Assembly.md) §4.4).
3. Compare with Part 4 on the linked dev-period issues: accuracy, abstention, cost
   (p50, p95 and maximum), latency, and the variance across 3 repeated runs.
4. Try the RLM **offline**: give it the whole profile and ask it to *propose* a component
   partition with evidence. Compare its proposal with your registry. Where does it agree?
   Where is it fluent but wrong?

---

## Checkoff

Push to your repository:

- [ ] `src/triage/`: the prompt program, typed (`uv run pyright` is clean), with tests (`uv run pytest`)
- [ ] `docs/w5-decomposition.md`: decomposition, contracts and degradation table
- [ ] `tools/build_profile.py`, `config/label_facets.toml`, `data/profile/*.json`
- [ ] `data/registry/<repo>.toml` and the ADR on component definition (textual in session; all three for homework)
- [ ] `docs/w5-findings.md`: answers to the Part 2 and Part 3 questions, with numbers and the commit SHAs analysed
- [ ] `eval/`: baseline and post-change results, including retrieval recall@k
- [ ] (homework) compiled program in `artifacts/`, the RLM ADR, and the RLM comparison
- [ ] `improvement-log.md` entries and `sessions/` logs, as in W1
