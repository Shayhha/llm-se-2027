# W8 lab: practice notes

Tasks, tools, concepts, findings and practice questions for the W8 lab. Shorter version:
[TAKEAWAYS.md](TAKEAWAYS.md). All labs:
[../study-notes/labs-practice-guide.md](../study-notes/labs-practice-guide.md).

**Lecture background:** RLM in the lecturer's `W5/03 Retrieval as Context Assembly.md` §4.
**Lab:** "The Campaign Chronicler": spell statistics over three D&D episodes with `dspy.RLM`.

## Tasks we had to do

### 0. Preparation (before the lab)
1. Clone `tpinhas/llm-se-2027-w8-lab`. There is no private repo this week.
2. Copy `.env.example` to `.env` with one provider key, `LLM_MODEL` (capable: it writes the
   code) and `SUB_LLM_MODEL` (small and cheap, **same provider**).
3. Run `uv sync` (Python 3.13, DSPy 3.3.1, Deno), then `uv run python tools/get_data.py`
   (about 27 MB).
4. Run `uv run python tools/check_setup.py`: every line must say `[ ok ]`.

### 1. The lab (`notebooks/w8_lab.ipynb`)
1. **Part 2:** run one big `dspy.Predict` on episode 1, to see the wall.
2. **TODO 1:** `rlm = dspy.RLM("episode: str, cast: str, question: str -> answer: int", max_iters=10, max_llm_calls=0)`.
3. **TODO 2:** read the trajectory (`show_trajectory`) and answer:
   - the first step;
   - how it searched;
   - one way it can fail.
4. **TODO 3:** an RLM over the `episodes` dict with a sub-LM:
   `max_iters=10, max_llm_calls=30, sub_lm=sub_lm`, output `answer: list[str]`.
5. Answer which step called the sub-LM, how it split the text, and what it asked.
6. **TODO 4:** the Pydantic `SpellCast` (`episode`, `character`, `spell`, and a `quote` with
   `Field(description=...)` saying "copied exactly"), then compare with one big prompt.
7. **TODO 5:** RLM in our project (P1 ReceiptLens). Then `save_results(NAME)`, and upload
   `outputs/w8-results-<name>.json` to Moodle.

## Tools

| Tool | What it was for |
|---|---|
| `dspy.RLM(signature, max_iters, max_llm_calls, sub_lm, max_output_chars, verbose)` | The RLM module: the root LM writes code in a loop |
| Deno + Pyodide (WASM) sandbox (`dspy[deno]`) | Runs the model's Python with no network and no host files |
| `llm_query`, `llm_query_batched` | Called from inside the sandbox code: one or many sub-LM calls |
| `SUBMIT(field=...)` | How the model's code returns the final typed answer |
| `pred.trajectory`, `show_trajectory` | Each step's reasoning, code and printed output |
| `dspy.Predict` | The baseline: one big prompt |
| `dspy.Signature(..., custom_types={...})` + Pydantic | Typed output (`list[SpellCast]`) |
| `measure`, `record`, `save_results` (lab helpers) | Time, calls, tokens and cost per part; the results file |
| `check_quotes` | Plain-code check: is each quote in the episode, word for word? |
| LiteLLM `drop_params=True` | Our fix: Gemini 3.x models reject `temperature` |
| DSPy disk cache | A rerun with the same input is free, so we reran only Part 6 after the quota ran out |

## Concepts
- **Context rot and lost-in-the-middle:** answer quality falls as the context grows, and is
  worst for facts in the middle of the prompt (the U-shaped curve).
- **Context assembly strategies:** prompt stuffing, RAG, a tool agent (ReAct), and RLM.
- **RLM:** the context is a REPL variable plus metadata. The root LM writes code, the REPL
  runs it, and the root LM sees the printed output. Sub-LM calls work on pieces. It ends
  with `SUBMIT`.
- **Recursion depth 1:** the root LM calls a sub-LM, and the sub-LM does not recurse.
- **Dense, whole-collection questions** (count every X) as RLM's target. Semi-structured
  context (JSON, headings) helps, because code can exploit the structure.
- **Budgets as a cost contract:** `max_iters` and `max_llm_calls`.
- **Verifiable output:** typed records with evidence (quotes), checked by deterministic code.
- **RLM security:** model-written code over untrusted input needs an ADR (sandbox, data kept
  in variables, the same output contract).
- **Online vs offline use:** use RLM to build or audit the context offline, and RAG online.

## What we found
- **Setup:**
  - `gemini-3.8-flash` and `gemini-3.5-flash` returned 503 (high demand).
  - `gemini-3.8-flash` and `3.5-flash-lite` reject `temperature`, so we added `drop_params=True`
    to the lab's `connect()`.
  - The 2.5 models returned 404, and the pro models 429 on the free tier.
  - `gemini-3-flash-preview` worked.
- **Free-tier quota:** 20 requests per day per model **per project**. Part 6 hit it, so we
  continued with a key from a **new** project; a new key in the same project shares the
  quota. The cache made Parts 1–5 free to replay.
- **Part 3 (RLM, 0.42):**
  - It explored first: the head and tail of the episode, Laura's lines, mentions of "cast".
  - Then it ran keyword searches over spell names.
  - It found 6 of 9, because it counted only spells that Laura names in her own lines.
- **Part 5 (0.67):**
  - Its sub-LM step was one `llm_query_batched` call with 3 prompts, each holding a **whole
    episode**: no chunking.
  - The sub-LM answered Guiding Bolt (Jester's spell), Friends (the word "friends") and
    Witch Bolt.
  - The root model distrusted these, checked them with text search, and found Hex and
    Eldritch Blast.
  - Episode 3 (Disguise Self) stayed wrong.
  - It used all 10 steps.
- **Part 6:**
  - The RLM found 8 casts with exact quotes. It skipped "Invoke Duplicity" as a class
    feature, called "Blessing of the Trickster" "Bless", and one response hit
    `max_tokens=16000`.
  - The big prompt found all 9 casts with exact quotes, in 1 call and 16 s.
  - So the notebook's claim (the big prompt rewrites quotes) did not hold for Gemini in this
    run.
- **Tokens per call:** the RLM's calls were small (about 2k–9k tokens in per call); the big
  prompt's one call was 41.6k. The RLM costs more calls and time but scales past the window.

## Remember
1. In an RLM, the input is a variable, not the prompt. The model reads it through code.
2. Text search finds *where* a word is; a sub-LM finds *what a line means*.
3. Set `max_iters` and `max_llm_calls`: they are your cost contract.
4. Ask for evidence (exact quotes) and check it in code.
5. Read the trajectory: it is the only explanation of the answer.
6. Small inputs (one episode, one receipt) don't need an RLM. Whole collections do.

## Practice questions (W8)

**1.** Define a Recursive Language Model. What is its input, what does the root LM actually see, and how does a run end?
<details><summary>Answer</summary>The long context is stored as a variable in a sandboxed Python REPL. The root LM sees the question plus metadata about the variable (its name, type, length and a preview), not the text itself. In a loop, it writes code, the REPL runs it, and the root LM sees what the code printed (capped by `max_output_chars`). The code may call a sub-LM on pieces. The run ends when the code calls `SUBMIT(answer=...)`, or, when `max_iters` runs out, when DSPy extracts a best answer.</details>

**2.** List the parameters of `dspy.RLM` and what each one bounds or controls.
<details><summary>Answer</summary>
- `signature`: the inputs (they become REPL variables) and the typed outputs.
- `max_iters`: the number of root code steps.
- `max_llm_calls`: the number of sub-LM calls the code may make.
- `sub_lm`: the model that `llm_query` calls, usually small and cheap.
- `max_output_chars`: how much printed output the root LM sees per step.
- `verbose`: print the steps live.
- `tools`: extra functions the code may call.

`max_iters` and `max_llm_calls` together are the cost contract.</details>

**3.** How does one count every spell a character casts across 3 long episodes using `dspy.RLM`? Give the code.
<details><summary>Answer</summary>

```python
rlm = dspy.RLM("episodes: dict[str, str], cast: str, question: str -> answer: int",
               max_iters=10, max_llm_calls=30, sub_lm=sub_lm)
pred = rlm(episodes=episodes, cast=cast, question="How many spells did Jester cast?")
pred.answer, pred.trajectory
```

Inside, the model's code typically:
1. maps the character to the player through `cast`;
2. splits each episode into chunks or lines;
3. calls `llm_query_batched` with one prompt per chunk ("list the spells cast by Laura in
   this text");
4. adds up the counts in code, then calls `SUBMIT(answer=total)`.</details>

**4.** Compare prompt stuffing, RAG, a ReAct agent and an RLM: who selects the context, and when?
<details><summary>Answer</summary>
- **Stuffing:** nobody selects; everything goes into the prompt. It doesn't scale past the
  window, and quality degrades.
- **RAG:** your code selects, once, before the call. It is predictable and testable, but poor
  for whole-collection questions.
- **ReAct:** the model selects, per step, through fixed tools. It scales partly, and slowly.
- **RLM:** the model selects, per step, by writing code. It scales past the window and is
  good for whole-collection questions, but has a variable, long-tailed cost and is hard to
  test.</details>

**5.** What is context rot / lost-in-the-middle, and how does an RLM avoid it?
<details><summary>Answer</summary>Answer quality drops as the context grows. Liu et al. (2023) show a U-shaped curve: facts at the start or end of the prompt are used well, and facts in the middle poorly, sometimes worse than with no context. An RLM never puts the long text in one prompt. Each root call sees only short printed outputs, and each sub-LM call sees one small chunk with a fresh context.</details>

**6.** `llm_query` vs plain Python inside an RLM: what is each for? Give an example from the lab.
<details><summary>Answer</summary>Plain code handles *where* and *how many*: split, regex, `in`, filtering by "Laura:", counting and summing. It is cheap and exact, but blind to meaning. `llm_query` handles *what a line means*: is "I cast my vote" a spell? Is "Blessing of the Trickster" a spell or a class feature? Is a spell narrated by the DM without the word "cast"? In Part 3, the RLM had no sub-LM and found 6 of 9 by keyword search alone.</details>

**7.** Why did Part 6 ask for `list[SpellCast]` with a `quote`, and how was it checked?
<details><summary>Answer</summary>A number alone cannot be checked. Each cast with the exact transcript line is evidence. `check_quotes` (plain code) normalises whitespace and tests that each quote is a substring of that episode. A made-up or rewritten quote fails, so you can trust, or reject, each item. It is the same idea as citations in P3 and P5.</details>

**8.** List four engineering cautions for using an RLM in a product.
<details><summary>Answer</summary>
1. **Security:** it runs model-written code over untrusted input. It needs an ADR requiring a
   WASM sandbox with no network and no host files, the input kept in a variable (never in the
   instructions), and the same output contract.
2. **Cost and latency variance:** set `max_iters` and `max_llm_calls`, and report p50, p95 and
   the maximum.
3. **Non-determinism:** trajectories differ between runs, so evaluate with repeats (pass^k).
4. **Observability:** store the trajectory; it is the only explanation.</details>

**9.** In our run the big prompt scored 1.0 on the dense typed task and the RLM 0.75. Does that mean RLM is useless?
<details><summary>Answer</summary>No. One episode (about 41k tokens) still fits comfortably in Gemini's window, so the big prompt was cheaper and better there. The RLM's value is scaling past the window: 141 episodes, about 6M tokens, cannot be one prompt. One run with one model proves nothing either; compare across repeats and models. The RLM's miss was a judgment call (Invoke Duplicity counted as a class feature), the kind of error a clearer question, or a sub-LM check, would fix.</details>

**10.** Would an RLM be worth it in ReceiptLens (P1)? Where, and why?
<details><summary>Answer</summary>Not online, per receipt: one receipt fits in one call, and an RLM adds cost variance, non-determinism and a code-running attack surface (injection on the receipt image, M4). It could help offline, over the whole Ledger or the dev set as a variable, for audits and failure analysis. There, `llm_query` judges meaning (category, near-duplicates) and plain code does the arithmetic rules, the plausible range and the totals.</details>
