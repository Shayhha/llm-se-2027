# W8 lab: what it taught

**Lab theme:** Recursive Language Models (`dspy.RLM`). Count D&D spells in about 480k characters
(3 episodes, about 120k tokens) of *Critical Role* transcripts (OOLONG-real), letting the model
**write Python to read the text** instead of pasting it into the prompt.
Lab repo: [tpinhas/llm-se-2027-w8-lab](https://github.com/tpinhas/llm-se-2027-w8-lab). Submitted
on Moodle: [`outputs/w8-results-shay-hahiashvili.json`](outputs/w8-results-shay-hahiashvili.json).
Notebook: [`notebooks/w8_lab.ipynb`](notebooks/w8_lab.ipynb).
Models: `gemini/gemini-3-flash-preview` (main) and `gemini/gemini-3.5-flash-lite` (sub-LM).

## What each part showed

The right answer for Jester in episode 1 is 9 spells. The score is `0.75 ** |difference|`
(OOLONG's metric).

| Part | Technique | Result | Calls · time | What it showed |
|---|---|---|---|---|
| 2 | One big prompt (`dspy.Predict`, episode 1, about 41.6k tokens) | 7 → 0.56 | 1 · 51 s | It works for one episode, but not for 141 episodes (6M tokens): the "wall", plus context rot |
| 3 | **RLM**, no sub-LM (`max_iters=10`, `max_llm_calls=0`) | 6 → 0.42 | 6 · 199 s | More calls, each small (about 5.5k tokens in per call, against 41.6k). It used a keyword search over Laura's lines. |
| 5 | **RLM + sub-LM** (`llm_query_batched`) over all 3 episodes, Fjord's first spells | 2 of 3 right → 0.67 | 26 · 267 s | The sub-LM got whole episodes and answered wrong (other players' spells); the main model's code checked it and fixed 2 of 3 |
| 6 | **Typed output** (`list[SpellCast]` with an exact `quote`) | 8 casts, 8 exact → 0.75 | 26 · 194 s | Every quote can be checked in plain Python (`check_quotes`) |
| 6.2 | The same typed task as one big prompt | 9 casts, 9 exact → **1.0** | 1 · 16 s | In our run the big prompt won. The notebook expected it to rewrite its quotes; with Gemini it didn't. |

## Remember for the quiz

1. **The RLM idea:** the long context is a **variable in a sandboxed Python REPL**, not part of
   the prompt. The root LM sees only its name, type, size and a preview, writes code, and
   sees what the code prints. It ends with `SUBMIT(...)`; the paper calls it `FINAL`.
2. **Why:** context rot and lost-in-the-middle (Liu et al. 2023). Quality drops as the prompt
   grows, worst for facts in the middle. RAG selects the context before the call, so it fails
   on **whole-collection** questions ("count every X").
3. **Who selects the context:**
   - prompt stuffing: nobody;
   - RAG: your code, once;
   - ReAct: the model, through fixed tools;
   - RLM: the model, **by writing code**.
4. **Sub-LM:** `llm_query(prompt)` and `llm_query_batched([...])` handle *meaning* in chunks.
   The usual pattern is: split in code, ask the sub-LM about each chunk, add up in code.
5. **The cost contract:** `max_iters` bounds the root loop, and `max_llm_calls` bounds the
   sub-calls; set both. When `max_iters` runs out, DSPy "extracts" a best answer. Report
   p50, p95 and the maximum cost, not only the mean.
6. **Make the output checkable:** typed output with exact quotes, then plain code that checks
   them. A number alone cannot be checked.
7. **The cautions:**
   - security: model-written code runs over untrusted text, so use a WASM sandbox with no
     network and no host files, and keep the text in a variable, never in the instructions;
   - cost variance;
   - non-determinism (evaluate with repeats, pass^k);
   - the trajectory is the only explanation, so store it.
8. **Best use is often offline,** to build or audit the context; then deterministic RAG
   serves it online (lecturer, W5/03 §4.7).
9. **One run proves nothing.** Our Part 6.2 contradicted the notebook's expectation, and
   Gemini's free tier (20 requests per day per model per project) shaped how we could run it.
