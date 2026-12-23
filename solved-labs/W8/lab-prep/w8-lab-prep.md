# W8 Lab Prep: Recursive Language Models (`dspy.RLM`)

Lab repo: https://github.com/tpinhas/llm-se-2027-w8-lab (cloned to `SE-LLM\llm-se-2027-w8-lab`).
No private repo this week: the submission is `outputs/w8-results-<name>.json`, uploaded to Moodle.
Background reading from the lecturer: `W5/03 Retrieval as Context Assembly.md` §4 (RLM).

## Setup status (2026-12-23)

| Step | Status |
|---|---|
| 1. clone | done (`e741069`) |
| 2. `.env` | **to do, by me**: see below |
| 3. `uv sync` + `tools/get_data.py` | done: episodes 1/2/3 = 151k/171k/161k chars, 80 questions |
| 4. `tools/check_setup.py` | python, dspy 3.3.1, data and sandbox are ok; `.env` is the only failure |

`.env`: copy the W3 one (`Copy-Item ..\llm-se-2027-w3-lab-Shayhha\.env .env`). It has a Gemini
key but `LLM_MODEL=gemini/gemini-3.5-flash-lite`, which is too weak to write code. Change it to:

```
LLM_MODEL=gemini/gemini-3.8-flash
SUB_LLM_MODEL=gemini/gemini-3.5-flash-lite
```

**What actually happened:** `3.8-flash` was overloaded (503) and rejects `temperature`, so we used `gemini/gemini-3-flash-preview` and added `drop_params=True` to `connect()`. See [../PRACTICE.md](../PRACTICE.md).

Both models must come from the **same provider**. Then run `uv run python tools/check_setup.py` again: every line should say `[ ok ]`.
In VS Code, pick the `.venv` kernel of the W8 folder, not the W3 one.

## RLM in one paragraph

The long context is **not put in the prompt**. It becomes a **variable in a Python REPL**
(a Deno + Pyodide WASM sandbox, with no network and no host files). The root LM sees only the
variable's name, type, size and a preview. In a loop, it writes code; the sandbox runs it, and the
model sees what the code printed (capped by `max_output_chars`). The code can call a **sub-LM**
with `llm_query(prompt)` or `llm_query_batched([...])` to understand the meaning of a chunk. The
run ends with `SUBMIT(field=...)` (the paper calls it `FINAL`). If `max_iters` runs out, DSPy
"extracts" a best answer instead.

- **Why:** context rot / lost-in-the-middle. Answers get worse as the prompt grows. RAG picks the
  context *before* the call, so it fails on whole-collection questions such as "count all X".
- **Cost contract:** `max_iters` bounds the root loop and `max_llm_calls` bounds the sub-calls.
  Set both. Report p50, p95 and the maximum cost, not only the mean.
- **Cautions** (lecturer §4.6):
  - security: the model runs code over untrusted text, so an ADR is needed (sandbox, the data
    kept in a variable, the same output contract);
  - variance;
  - non-determinism (use pass^k);
  - the trajectory is the only explanation, so store it.
- **Best use** (§4.7): **offline**, to build the context; then deterministic RAG serves it online.
- Comparison with the other approaches (§4.3):
  - prompt stuffing: nobody selects the context;
  - RAG: your code selects it, before the call;
  - ReAct: the model selects it, through fixed tools;
  - RLM: the model selects it **by writing code**.

## Notebook map and ready answers to the TODOs

| Part | What happens | TODO |
|---|---|---|
| 1 | `connect()` returns `lm` and `sub_lm`; `check_sandbox()` | — |
| 2 | one big prompt, `dspy.Predict`, episode 1 (about 38k tokens) | — |
| 3 | first RLM, same question | **TODO 1** |
| 4 | `show_trajectory(rlm_pred)` | **TODO 2**: 3 short answers |
| 5 | sub-LM over all 3 episodes (about 120k tokens) | **TODO 3** + 3 answers |
| 6 | typed output with quotes; then the same task with one big prompt | **TODO 4** + 3 answers |
| 7 | RLM in our project; `save_results(NAME)` | **TODO 5** + submit |

**TODO 1** (checked: it constructs in dspy 3.3.1):
```python
rlm = dspy.RLM("episode: str, cast: str, question: str -> answer: int", max_iters=10, max_llm_calls=0)
```

**TODO 3:**
```python
rlm_sub = dspy.RLM(
    "episodes: dict[str, str], cast: str, question: str -> answer: list[str]",
    max_iters=10, max_llm_calls=30, sub_lm=sub_lm,
)
```

**TODO 4:**
```python
class SpellCast(BaseModel):
    episode: int
    character: str
    spell: str
    quote: str = Field(description="The transcript line that shows the cast, copied exactly, word for word, from the episode text")
```

**What to look for in the trajectories:**
- TODO 2 (Part 4):
  - The first step usually **explores**: `len()`, a preview, and `cast` to map Jester to Laura.
  - Then it **searches** with `re` or `in` on "cast", "Laura:" and so on.
  - A failure mode: the transcript names the **player**, not the character. "cast" also appears in
    non-spell lines ("I cast my vote"), and some spells are named without the word "cast", so the
    count can be too high or too low.
- Part 5:
  - Find the step with `llm_query_batched` and count its prompts.
  - Note how the code split the text: by episode, by fixed-size chunks, or only the lines it found.
  - Note what the code asked the sub-LM.
- Part 6:
  - The RLM's code copies quotes straight from the text, so they pass `check_quotes`.
  - One big prompt tends to rewrite quotes (a real line, trimmed), so they show as `NOT EXACT`.
  - Show the players the result whose quotes can be checked.

**TODO 5, draft for ReceiptLens (P1):** my own view; rewrite it in my own words in the lab.
- **Variable:**
  - Per receipt, the input is small (one receipt), so there is no wall.
  - The large input is the **whole Ledger**, or the dev set of receipt JSONs, as a variable.
- **`llm_query` vs plain code:**
  - `llm_query` handles meaning: the expense category of a line, or "are these two receipts the
    same purchase?" (a near-duplicate).
  - Plain code handles the arithmetic rules (Σ lines = subtotal; subtotal + tax + service = total),
    the Plausible Range, the currency check, exact duplicates and sums per category.
- **Worth it?**
  - Online, per receipt: no. A receipt fits in one call, and an RLM adds cost variance,
    non-determinism and a code-running attack surface (receipt-image injection, M4).
  - Offline, maybe: auditing a month of the ledger, or failure analysis over the dev set, as in
    lecturer §4.7.
