# W8 Lab: Recursive Language Models

You are the chronicler of a Dungeons & Dragons campaign, with three episode
transcripts of about 480,000 characters. In this lab, the model writes Python
code to read them, with `dspy.RLM`.

**Lab:** Work alone or in a pair. You need what you installed for W1: `git`, `uv`
and VSCode.

---

## Before the lab: Setup

Do steps 1–4 **before the lab** if you can, so the lab starts with a working
setup. They are only downloads and setup.

### 1. Clone this repository and open it in VSCode

In a terminal, in the folder where you keep course work:

```
git clone https://github.com/tpinhas/llm-se-2027-w8-lab.git
```

Then in VSCode: **File** → **Open Folder…** → choose the `llm-se-2027-w8-lab` folder.

You only run the lab locally.

### 2. Add your model key

1. Copy `.env.example` to a new file named `.env` (in the repo's top folder).
   You can copy your `.env` from the W3 lab.
2. In `.env`, fill in **one** provider key and set two models of that provider:
   - `LLM_MODEL`: the main model. It writes Python code, so choose a capable one.
   - `SUB_LLM_MODEL`: a small, cheap model. It is called many times.

   The comments in the file show examples.
3. `.env` is ignored by git. **Never** paste your key anywhere else.

**Check your credit.** The lab makes a few dozen model calls, some at the same
time; with a Claude Sonnet main model it costs about $1–2. A free tier may stop
you halfway through the lab.

### 3. Install the packages and download the data

Open a terminal in VSCode (**Terminal** → **New Terminal**) and run:

```
uv sync
uv run python tools/get_data.py
```

`uv sync` installs Python 3.13, DSPy 3.3.1 and **Deno**. Deno runs the model's
code in a sandbox on your computer.
`get_data.py` downloads about 27 MB and saves the transcripts in `data/`.

### 4. Check the setup

```
uv run python tools/check_setup.py
```

It starts the sandbox and makes one tiny call to each of your models. Every line
should say `[ ok ]`. The **first** sandbox start downloads about 20 MB.

| If this fails | Try |
|---|---|
| Sandbox | Turn off VPN, use another network, run step 4 again |
| A model: authentication | Check the key in `.env` |
| A model: quota or rate limit | Add credit, or use another provider |
| Lab data | Run `uv run python tools/get_data.py` again |

---

## In the lab

Open `notebooks/w8_lab.ipynb`. Click **Select Kernel** (top right) →
**Python Environments…** → the `.venv` of this folder. Work through the notebook
from the top.

## Submit

The last cell of the notebook saves `outputs/w8-results-<your name>.json`.
**Upload that file to Moodle.** In a pair, both partners upload the same file.

---

*Data: the [OOLONG-real](https://huggingface.co/datasets/oolongbench/oolong-real)
benchmark (MIT; Bertsch et al., 2025), built on fan transcripts of the show
Critical Role as prepared in the CRD3 dataset (Rameshkumar & Bailey, 2020),
with spell and roll counts from [CritRoleStats](https://www.critrolestats.com/).
The data is downloaded from Hugging Face and is not part of this repo.
The transcripts contain strong language.*
