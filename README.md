# Software Engineering with AI — LLM-SE 2027

Course materials (syllabus, lecture slides, and code demos) for *Software
Engineering with AI*, Ben-Gurion University.

## Contents

| Path | What's in it |
| --- | --- |
| [`syllabus-software-engineering-with-ai.md`](syllabus-software-engineering-with-ai.md) | Current syllabus |
| [`Intro/`](intro.md) | course scope and introduction |
| [`W1 Case Study`](W1/) | Example case, used as a running example in the notes: how to annotate Github issues and route them to teams - specs, code, dataset tests | 
| [`W2 SDLC with AI`](W2/) | How AI agents impact the software development lifecycle |
| [`W3 LLMs`](LLMs/) | LLM fundamentals: tokenization, transformers, decoding, pre/post-training, prompting |
| [`W4 mental_model`](mental_model/) | Programming as theory building; Git mental model as an example | 
| [`W5 LLM Programs`](W5/) | LLMs as typed components (contracts, retries, fallbacks, degradation, decomposition), DSPy prompt programs and optimizers (GEPA), retrieval as context assembly, data architecture, Recursive Language Models, recovering components from a codebase; W5 lab |
| [`dspy/`](dspy/) | DSPy demos, MCP client/server examples, MLflow tracing (separate uv project) |
| [`W6 evaluation 1`](evaluation/) | Evaluation: claims, datasets, rubrics, threshold contracts, CI regression suites, statistical acceptance; testing methods; model-based testing with TLA+ and with Lean |
| [`W7 evaluation 2`](W7/) | More evaluation: LLM as a Judge; inter-annotator agreement; W7 lab |



## Setup

This repo uses [uv](https://docs.astral.sh/uv/) with Python 3.14 (pinned in
`.python-version`).

```bash
uv sync            # creates .venv and installs the dev group
uv run jupyter lab # launch notebooks
```

The `dspy/` demos are a **separate uv project** (also on Python 3.14, with its
own lockfile, since they pull in a much heavier dependency set). Work on them
from that directory:

```bash
cd dspy
uv sync
uv run python discover_mcp_tools.py
```

## Large files

The DSPy retrieval demos use a Wikipedia abstracts corpus and its BM25 index
(~5 GB). These are **not** in git — see `.gitignore`. Regenerate or re-download
them locally as described in [`dspy/README.md`](dspy/README.md).

## Feedback

![Provide feedback on the course](seker-horaa.png)