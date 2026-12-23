# Using AI to Learn, Not Only to Produce – M2 to M4

The course asks you to use AI heavily. This handout shows how to do it so that you still learn. The milestones are graded on what you can explain and defend, without your documents, in the interview, the checkpoint and the M4 live demo. We assume the agent writes most of your artifacts. We also expect you to demonstrate your understanding of how you applied knowledge gained in the course to your specific project and how the project works.

We include here prompts which can help you organize your learning around the course activities and your specific project.

## General Principles

1. **You go first.** Before you ask an agent for an answer, write your own answer, even a rough one, in 5–10 minutes. Then use the agent to critique it. 
You learn by writing the draft; you then compare it with the agent's draft.
2. **Ask for questions, options and critiques, avoid asking for decisions.** When the agent recommends, you approve. 
   When it gives options without recommending, you have to decide.
3. **Predict before you run.** Before an eval run, or an agent task, write down what you expect. You learn by comparing your expectation with the situation.
4. **Keep track of your process in a log.** Each scenario below indicates what information to record: a journal, improvement log and AI sessions history.
   These form your evidence in the reflection.

Replace the `<…>` placeholders. Point the agent at your repo files so its questions are about your project.

---

## 1. Know Where you Stand

Schedule checkpoints to assess where you stand regularly.
Use these weekly, and before the checkpoint. 
They show you the gap between what you have read and what you can do.

**Quiz me up the ladder**
```
I own <artifact, e.g. the retry/fallback design in services/ai/>. Read <files>.
Ask me 5 questions about it, one at a time, going up Bloom's levels: remember, understand,
apply, analyze, evaluate, create. Wait for my answer each time. Do not give me
the answer. After each answer, tell me which level I showed and what was missing.
Be strict: a correct answer that only repeats the document counts as "remember".
```
*Log:* the level where you got stuck, and what you did about it.

**Explain-back**
```
I will explain <concept, e.g. why our threshold uses the Wilson lower bound> in
my own words. Tell me what is wrong, missing or vague. Do not rewrite my
explanation; only point at the problems.
```

**Questions for a teammate**
```
Read <teammate's spec or module>. Write 3 questions that someone who really
understood it could answer and someone who only read it could not. Don't
include the answers.
```
Ask your teammate the questions yourself, face to face. Then swap.

---

## 2. Productive Struggle

Use these when you own a decision: an ADR, a prompt design, an error-handling policy, or a threshold.

**Options without a recommendation**
```
I need to decide <decision>. Before you propose anything, ask me which options
I have considered and what I think the main trade-off is. Then list only the
options I missed, with what each one would cost us in <our project>.
Do not recommend one.
```

**Argue for the option I rejected**
```
We chose <A> over <B> for <reasons>. Make the strongest case for <B> in our
project specifically. What would have to be true for <B> to be the better choice?
```
*Log:* the condition under which you would switch. Add it in the ADR's Alternatives section, rephrased in your words.

**What must I know before I decide?**
```
List the questions I need to answer before deciding <decision>. For each one,
say how I could answer it with a measurement or an experiment under <budget>.
Don't answer the questions.
```

**Critique my first version** 
```
Here is my first version of <the signature / the error-handling policy>, written
without help. Find the cases it handles badly, using real items from <dataset
split>. Don't fix it. I will.
```

In M2, use this prompt for your DSPy program, the typed model boundary, retry and fallback policies.
---

## 3. Make your Expectations Fail

Use these around every run.

**Record a prediction before the run**

Write in the journal, before running:

> **Prediction:** `dev` <metric> ≈ __. The 3 most common failures will be: __, __, __. The baseline will reach __.

After the run, add **Observed** and **What I believed that was wrong**.

**Design a falsification test**
```
My design assumes <assumption, e.g. "voting raises accuracy because errors are
uncorrelated">. Design the smallest experiment, within 30 minutes and <budget>,
whose result could show this assumption is false. Tell me which result would
mean I am wrong.
```

**Categorize failures yourself first**
```
Here are 20 failed items from the last run. Do not categorize them yet. I will
categorize the first 10 and give you my categories. Then categorize all 20 your
way and show me where we disagree and why.
```
*Log:* the categories that surprised you. They start your failure taxonomy (M4 improvement log).

**Predict the agent's failures** (M3: agent task suite)
```
Here are our <N> agent tasks and our AGENTS.md. Before we run anything: I
predict the agent fails tasks <list> because <reasons>. Write my prediction into
<file> unchanged. After the run, I will paste the results and we will compare.
```

---

## 4. Keep your Own Voice

This will help you focus on what is **your** contribution to the project beyond following a set of rules and applying them with limited understanding.

**Find the generic sentences**
```
Read <my section of the spec / my reflection>. Mark every sentence that would
be equally true of any team on any project. Mark every number whose source is
not given. Don't rewrite anything.
```

**Record when you overrule the AI**

When you reject or change an agent's recommendation, add one line to the ADR or journal: 
*"The agent proposed X; we chose Y because Z."* 
These lines are some of the strongest evidence of your own judgment.

**Explain a number**
```
Here is <number from our spec, e.g. the 30 s timeout>. Ask me how it was chosen
and what would happen at half and at twice its value. Push back if my answer
is vague.
```

---

## 5. Build a shared understanding

**Compare independent definitions**

Each member writes a one-sentence definition of a key term, without looking at the glossary or at each other's. Then:
```
Here are 4 definitions of "<term>", written separately by 4 team members, and
our glossary entry. Find where they disagree in ways that would produce
different code or different tests. Give one concrete item from <dataset> that
two of the definitions would treat differently.
```
*Log:* the disagreement and how you settled it. Link to it from the glossary entry.

**The new-member test** (M3: `AGENTS.md`)
```
Act as a new team member who has read only docs/glossary.md and AGENTS.md.
List the questions you would need answered to implement <requirement> or to
complete <agent task>. Don't look at any other file.
```
Each question it asks shows a gap in your shared language.

**Label before the rubric is final** (M2: team-labelled dimension)

Each labeller labels the first 30 items alone, with no AI help and no discussion. Compute κ. Then:
```
Here are the items where labeller A and labeller B disagree, with both labels
and our rubric. For each item, say which part of the rubric allows both readings.
Don't decide who is right.
```
Change the rubric together, then label the rest. Only then show the rubric to an LLM judge.

**Ownership handover** (between milestones)

The incoming owner explains the outgoing owner's part back to them, with the "Questions for a teammate" prompt in §1, before the handover is complete.

---

## Prompts to avoid, and what to ask instead

| Instead of | Ask |
|---|---|
| "Write the spec for X." | "Here is my draft spec for X. Which scenarios are missing? Which requirement can't be verified?" |
| "Fix the failing tests." | "Explain why this test fails. Don't change any code." Then fix it yourself, or decide what to delegate. |
| "Which provider / model / option should we use?" | §2, options without a recommendation. |
| "Summarize this session for the journal." | Write the journal entry yourself at the end of the session, and export the session verbatim. A reconstructed session is not evidence. |
| "Make this reflection sound better." | Write the observations yourself. AI may polish the prose only after the content is yours (syllabus AI policy). |
| "Analyze the eval results." | §3, categorize failures yourself first. |
