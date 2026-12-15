---
course: LLM-SE 2027
week: W5
---
# W5: LLMs as Typed Components; Retrieval and Context Assembly [C]

The running example is the W1 triage feature (see
[`W1/triage-spec-examples`](../W1/triage-spec-examples/README.md)): an LLM enriches a GitHub
issue from litestar, hono or textual with structured fields, the output is validated into
a `TriageRecord`, and a deterministic router assigns a queue.

This week we turn that single model call into an engineered component. It gets a
contract, defined behaviour under failure, an explicit decomposition, and a context that
is assembled from the repositories themselves. The hardest part of that context is the
*component vocabulary*, and the week's main question is where it comes from.

## Notes

| File | Topic |
|---|---|
| [01 LLM as an Unreliable Typed Function](01%20LLM%20as%20an%20Unreliable%20Typed%20Function.md) | Contracts, validation, retries, fallbacks, defined degradation, task decomposition |
| [02 Prompt Programs with DSPy](02%20Prompt%20Programs%20with%20DSPy.md) | Signatures, modules, metrics, optimizers (bootstrapping, MIPROv2, GEPA); the compiled program as a build artifact |
| [03 Retrieval as Context Assembly](03%20Retrieval%20as%20Context%20Assembly.md) | RAG as context construction; data architecture as a precondition; Recursive Language Models |
| [04 Recovering Components from a Codebase](04%20Recovering%20Components%20from%20a%20Codebase.md) | Can folders be trusted? Reflexion models; structural, evolutionary, lexical, organizational and work-based views; evaluating a partition |
| [lab.md](lab.md) | Lab: triage as a prompt program, with a repository profile, a component registry, retrieval, optimization and an RLM variant |

## Key points

- An LLM call has the type you declare only after the boundary enforces it. Contracts
  handle form, vocabulary, grounding and coherence. Plausible-but-wrong output needs
  evaluation (W6).
- Retries must change something, fallbacks must honor the same contract, and degraded
  modes are part of the specification.
- Decompose where evidence or verification changes. Deterministic steps are where
  reliability comes from.
- Prompts are parameters. Optimizers fit them to a metric, with every risk that fitting
  brings. Optimizers cannot add information that the context lacks.
- The context is bounded by the data model. In the W1 snapshot, a label means different
  things in different repositories, the vocabulary drifts, absence is not represented,
  and only 2 of 720 training issues have a component label.
- Folder structure is a hypothesis about architecture. On our three repositories it holds
  for hono, mostly holds for litestar, and fails for textual. Import graphs, co-change and
  fix histories show where.

## Readings

- O. Khattab, A. Singhvi, P. Maheshwari, Z. Zhang, K. Santhanam, S. Vardhamanan, S. Haq,
  A. Sharma, T. T. Joshi, H. Moazam, H. Miller, M. Zaharia, C. Potts,
  [*DSPy: Compiling Declarative Language Model Calls into Self-Improving
  Pipelines*](https://arxiv.org/abs/2310.03714), arXiv:2310.03714, 2023 (ICLR 2024).
- L. A. Agrawal, S. Tan, D. Soylu, N. Ziems, R. Khare, K. Opsahl-Ong, A. Singhvi,
  H. Shandilya, M. J. Ryan, M. Jiang, C. Potts, K. Sen, A. G. Dimakis, I. Stoica, D. Klein,
  M. Zaharia, O. Khattab, [*GEPA: Reflective Prompt Evolution Can Outperform Reinforcement
  Learning*](https://arxiv.org/abs/2507.19457), arXiv:2507.19457, 2025 (ICLR 2026, oral).
- A. L. Zhang, T. Kraska, O. Khattab, [*Recursive Language
  Models*](https://arxiv.org/abs/2512.24601), arXiv:2512.24601, 2025. See also the
  [blog post](https://alexzhang13.github.io/blog/2025/rlm/) and the
  [`dspy.RLM` documentation](https://dspy.ai/api/modules/RLM/).

### Background (optional)

- B. Meyer, *Applying "Design by Contract"*, IEEE Computer 25(10), 1992.
- G. C. Murphy, D. Notkin, K. Sullivan, *Software Reflexion Models: Bridging the Gap
  between Source and High-Level Models*, FSE 1995.
- S. Mancoridis, B. S. Mitchell, C. Rorres, Y. Chen, E. R. Gansner, *Using Automatic
  Clustering to Produce High-Level System Organizations of Source Code*, IWPC 1998.
- H. Gall, K. Hajek, M. Jazayeri, *Detection of Logical Coupling Based on Product Release
  History*, ICSM 1998.
- V. Tzerpos, R. C. Holt, *ACDC: An Algorithm for Comprehension-Driven Clustering*,
  WCRE 2000.
- T. Zimmermann, P. Weißgerber, S. Diehl, A. Zeller, *Mining Version Histories to Guide
  Software Changes*, ICSE 2004.
- Z. Wen, V. Tzerpos, *An Effectiveness Measure for Software Clustering Algorithms*
  (MoJoFM), IWPC 2004.
- A. Kuhn, S. Ducasse, T. Gîrba, *Semantic Clustering: Identifying Topics in Source
  Code*, Information and Software Technology 49(3), 2007.
- J. Garcia, I. Ivkovic, N. Medvidovic, *A Comparative Analysis of Software Architecture
  Recovery Techniques*, ASE 2013.
- T. Lutellier, D. Chollak, J. Garcia, L. Tan, D. Rayside, N. Medvidovic, R. Kroeger,
  *Comparing Software Architecture Recovery Techniques Using Accurate Dependencies*,
  ICSE 2015 (SEIP).
- [`LLMs/06.5 RAG.md`](../LLMs/06.5%20RAG.md): RAG fundamentals and RAG evaluation metrics.
