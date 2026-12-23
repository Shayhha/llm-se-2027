---
course: LLM-SE 2027
unit: W7
tags:
  - Lab
---
# W7 Lab: Build a Judge, Calibrate it, Measure Agreement

- **Format:** a Jupyter notebook, [`lab/judge_lab.ipynb`](lab/judge_lab.ipynb), done in pairs outside the session. 
- **Time:** about 2 hours. 
- **Setup:** 5 minutes, reusing your W1 `.env`.

This lab shows an example of the whole expected [M2 judge procedure](../M2/milestone_2.md) (blind labels, κ, rubric revision, judge
tuned on one split and calibrated on another, bias probe) on a toy dataset where every answer is known. 
You are expected to run a similar procedure for M2 on your own data.

## The Task

You review **24 short Python functions**. For each one, we are asked to verify: *does the code do what its docstring says?* 
Some functions contain a seeded defect: an off-by-one, a wrong rounding mode, an input mutated in place, a comparison done on strings instead of numbers. 
Hidden tests confirm every label.

This is code review in miniature, the same task as SWE-PRBench on a very small scale and synthetic data. 
Because the gold is known, you can align and compare **yourself, your partner and an LLM judge**:

- your detection rate and false alarms, reading only;
- your agreement with your partner (κ), and the rubric clauses that caused the disagreements;
- the judge's detection rate and false alarms, on items it was not tuned on;
- whether the judge is within the human range, with confidence intervals;
- whether the judge changes its verdict when the implementations are swapped, or when
  the code contains a comment saying it was reviewed.

You also label a second, subjective criterion (docstring **adequacy**, 0–2) that has no gold. 
That one is calibrated only against the two of you, as in M2.

## Setup

```bash
cp -r <course-materials>/W7/lab <your-W1-lab-repo>/w7-lab
cd <your-W1-lab-repo>/w7-lab
uv sync
```

Open `judge_lab.ipynb` in VS Code and select the `.venv` kernel. The notebook reads
`LLM_MODEL` and your provider key from the W1 `.env` in the parent folder. The whole lab
makes about 120 short model calls.

| File | Content |
|---|---|
| `judge_lab.ipynb` | The lab. Work through it top to bottom. |
| `judgelab.py` | Low level utilities: loading, label files, bootstrap CIs, running tests, parallel judge calls |
| `label_app.py` | Local web app for labelling in Part 1: `uv run python label_app.py`, then open http://127.0.0.1:8765 |
| `data/items.jsonl` | The 24 functions dataset |
| `data/sealed/gold.jsonl.gz` | Gold labels, defect explanations, hidden tests and fixed versions. **Sealed until Part 3.** |
| `tools/build_items.py` | Instructor script that generates the dataset. **Do not open it**: it contains the gold in plain text. |
| `AGENTS.md`, `CLAUDE.md` | Instructions for coding agents: what they must not read |

## Plan

| Part | What you do | Time |
|---|---|---|
| 0 | Setup | 10 min |
| 1 | Write predictions, then label the 24 items alone, reading only | 30 min |
| 2 | Implement κ; agreement with your partner; disagreements → rubric v1 | 15 min |
| 3 | Unseal the gold; compute your detection rate | 10 min |
| 4 | Build the judge; tune its rubric on 8 items | 20 min |
| 5 | Calibrate the frozen judge, once, on the other 16 items | 15 min |
| 6 | Probe position bias and authority bias | 10 min |
| 7 | Write-up | 10 min |

Cells marked ★ are additional optional goals: adequacy judge, correcting an aggregate rate with the judge's error rates, and a "second agent review" experiment.

## Rules

- **Label alone**, reading only: no running the code, no AI, no discussion with your
  partner. Commit your label file before you exchange files.
- **Do not open `data/sealed/`** before Part 3. **Do not open `tools/`**: it contains the
  script that generates the dataset, with every gold label, defect explanation and fix
  in plain text. Reading it turns the lab into a copying exercise and makes your numbers
  meaningless.
- **The same applies to coding agents.** `AGENTS.md` (and `CLAUDE.md`, which imports it)
  tells an agent not to read these paths, but an instruction file is a request, not a
  lock. If you use an agent, start it after Part 3. Do not ask it to search, index or
  summarize the whole folder, and check its session log for reads of `tools/` or
  `data/sealed/`.
- **Predictions before runs.** The notebook has prediction cells. Fill them in before
  the cell they predict, and do not edit them afterwards.
- **No item-specific hints in the judge's rubric.** The rubric states the construct,
  not the answers.
- **The calibration run happens once.** If you revise the judge after it, say so in the
  write-up: the calibration items have become tuning items.
- Solo? Do everything except the human–human κ, and say so in the write-up.

## Submission

We will not grade your submission, but if you want to ask for feedback, follow these steps.
Commit to your W1 lab repository, in `w7-lab/`:

- [ ] `labels/<your-name>.csv`, committed **before** the exchange, and your partner's file
- [ ] `judge_lab.ipynb` with outputs, including the predictions written before the runs
- [ ] The rubric history: v0 → v1 → frozen judge rubric, each change with its reason
- [ ] The write-up (Part 7), in the notebook or in `report.md`

## How this Connects to M2

| In the lab | In M2 (§3.5, §4.4) |
|---|---|
| 24 items, labelled blind by two people | ≥ 100 items, the first 30 blind |
| Rubric v0 → v1 from the disagreements | Rubric before and after the first κ round (#23) |
| κ with a bootstrap CI on 24 items | κ on 30, then on the rest (#25) |
| 8 tuning items, 16 calibration items, scored once | Tune on part of the labels, calibrate on the rest (#27) |
| Judge vs gold, judge vs each human, human vs human | Calibration report: agreement, κ, error rates per class (#27) |
| Position and authority probes | Judge biases in the judge-design ADR; red-team items aimed at the judge |
| "Which instrument should decide faithfulness?" | "For which claims is the judge the wrong instrument?" (#27) |

## About the Items

The functions were written by the course staff, with AI assistance, for this lab. Each
label is checked by executing the hidden tests: tests pass on every `OK` item and on
every fixed version, and fail on every `DEFECT` item. The notebook re-runs this check
when you unseal the gold. One item is marked **contested**: its gold label is
defensible, but so is the other label. Part 3 asks you to think about what that means
for a gold set.

The judge you use may be from the same model family that helped write the items. Keep
that in mind when you interpret the judge's results (lecture §4, self-preference).
