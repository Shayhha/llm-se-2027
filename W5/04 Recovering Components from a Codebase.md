---
course: LLM-SE 2027
unit: W5
tags:
  - Architecture recovery
  - Components
  - Data architecture
  - Mining software repositories
---
# Where Do Components Come From? Recovering Architecture from a Codebase

To triage an issue to a component, you need a set of components to choose from. In the
W1 lab that set came from a hand-written table in `config/repos.toml`. That table is empty
for textual, has two entries for hono, and has five for litestar, one of which does not
match the repository's own label. The [retrieval section](03%20Retrieval%20as%20Context%20Assembly.md)
showed that labels cannot fill the gap. This section asks where a component vocabulary *can*
come from, and in particular: **can we trust the folder structure, or do we need deeper
analysis of the code?**

Key points:
* A folder tree is a *declared* architecture: what someone intended when they created the
  folders. Treat it as a hypothesis, and test it against what the code actually does.
* The trust you can place in folders varies by repository. We measure this on the three
  lab repositories below.
* Structure (imports), evolution (co-change), vocabulary (names, docs), organization
  (owners, commit scopes) and the work itself (files changed by fixes) each show a
  different architecture. None is "the" right one.  You must decide which one is most 
  useful for the downstream task of routing issues to teams.
* For triage, a good component partition is one that **makes fixes local** and that
  **reporters can name**. Both properties can be measured.

All measurements in this section were taken on shallow clones of the three upstream
repositories at their December 2026 HEAD (last 600 commits). Re-run them yourself in the
lab. The numbers will move, and that variation is a finding (§5, stability).

---

## 1. What a Component is *for*

"Component" has no single definition. Compilers, deployment, ownership and documentation
each want a different unit. For **triage**, a component is useful when it is:

1. **Nameable by reporters.** Someone filing an issue can recognise it ("the DataTable",
   "JWT middleware", "OpenAPI schema generation").
2. **Owned and fixed as a unit.** A bug in it is usually fixed by changes inside it.
3. **Backed by evidence.** It has a code footprint (paths, public symbols, exports), so the
   context assembler can link issue text to it.
4. **Stable.** It still means the same thing next month.

These criteria differ from the criterion of "minimizes coupling between packages", which is what most
clustering algorithms optimize. Choosing a partition is therefore a **design decision
evaluated against a purpose**. 
Empirical comparisons of architecture-recovery techniques (Garcia et al., 2013; Lutellier et al., 2015) reached
a consensus: different techniques produce different architectures, and none of them match
the ground-truth architectures well. Most of those ground truths were themselves built by
hand, with experts.

---

## 2. Folders as a Declared Architecture: Three Repositories

### 2.1 hono: the Folders are the Components

- `src/middleware/` has 27 sub-folders (`cors`, `jwt`, `basic-auth`, …), `src/helper/` has
  15, `src/router/` has 5 router implementations, plus `jsx/`, `client/` and `validator/`.
- **`package.json` declares 70 subpath exports**: `hono/jwt`, `hono/cors`,
  `hono/router/trie-router`, `hono/jsx/dom`, … This is the *public API contract*, and it
  is a better component boundary than the folders, for two reasons. It is stable by
  necessity (breaking it breaks users), and **users write it in their issues**
  (`import { jwt } from 'hono/jwt'`). An export path in an issue is direct evidence.
- The **commit scopes** maintainers use (`fix(client)`, `feat(jsx)`, `fix(jwt)`) which match the
  export names. The most frequent are `client` (30), `types` (29), `jsx` (28),
  `context` (19), `jwt` (18), `request` (17) and `adapters` (17).
- **But the layout moves.** Issue #3891 in the dev split (hono 4.3.11) cites
  `adapter/netlify/index.ts`. At HEAD there is no `src/adapter/`. The runtime adapters are
  now separate workspace packages under a top-level `adapters/` folder
  (`pnpm-workspace.yaml`). A component map taken from HEAD and applied to old issues needs
  a mapping across versions.

**Verdict:** you can trust the folders, and the exports even more. Watch for moves.

### 2.2 litestar: mostly coherent, with public/private splits

- Feature folders: `dto/`, `openapi/`, `channels/`, `middleware/`, `stores/`, `plugins/`,
  `security/`, `cli/`, `di/`, … (27 sub-packages), plus 17 single-file modules at the top
  level (`app.py`, `router.py`, `controller.py`, …).
- **Public and private halves live in separate folders**: `openapi/` next to `_openapi/`,
  and the dependency-injection API in `di/` next to parameter resolution in
  `_request_parameters/`.
- **Import-graph communities** (Louvain, §4.1) on 308 modules:

  | Folder | Modules | Placement in communities |
  |---|---|---|
  | `dto/` | 11 | all 11 in one community: **coherent** |
  | `di/` | 10 | 9 in one community: **coherent** |
  | `openapi/` + `_openapi/` | 38 + 21 | 33 and 12 in the **same** community: **two folders, one component** |
  | `channels/` | 10 | 9 in one community |
  | `middleware/` | 24 | 15 / 4 / 4 / 1: several components |
  | `plugins/` | 28 | 10 / 10 / 4 / 2: cross-cutting integration glue |

- **Labels refer to code that is gone.** `area/contrib` is the most frequent area label on
  training issues (11), and `litestar/contrib/` no longer exists at HEAD. Version 3 moved
  those integrations out.
- Folder-partition modularity is **0.259**, against **0.397** for the communities. The
  folders capture much of the structure, but not all of it.

**Verdict:** a good starting hypothesis. Merge public/private pairs, split `middleware/`,
treat `plugins/` as cross-cutting, and map old labels to current code.

### 2.3 textual: a flat package where folders say little

- `src/textual/` holds **122 modules at the top level** and 8 sub-folders. Of 247 modules
  in total, most have no folder that could serve as a component. Many are private
  (`_compositor.py`, `_arrange.py`, `_tree_sitter.py`).
- `widgets/` follows a *public/private naming convention* rather than a component
  structure. `widgets/__init__.py` lazily re-exports classes from private modules
  (`_data_table.py` → `DataTable`), and some widgets also have a public sub-module
  (`widgets/data_table.py`) for their auxiliary types.
- **Import-graph communities**: folder-partition modularity is **0.086**, against **0.367**
  for 14 Louvain communities. `css/` is coherent (17 of 20 modules in one community), and
  so is `drivers/` (12 of 12). `widgets/` (58 modules) **splits across 5 communities**.
- **A component that crosses folders.** One community of 13 modules contains the whole
  `document/` package (`_document`, `_document_navigator`, `_edit`, `_history`,
  `_syntax_aware_document`, `_wrapped_document`), plus `_tree_sitter`, `_text_area_theme`,
  `_wrap`, `_cells`, `expand_tabs`, and `widgets/_text_area` with its public module. That
  is a **text-editor component**. Reporters call it "TextArea", and it is spread over
  three locations in the tree.
- **Commit scopes** are sparse and named after widgets (`datatable`, `input`, `footer`,
  `text-area`). Most commits have none.

**Verdict:** folders are not a good description of components. You need the deeper analyses of §4.

---

## 3. Testing the Folder Hypothesis: Reflexion Models

Murphy, Notkin and Sullivan (1995) proposed a simple and still very practical method for
checking a claimed architecture against code:

1. **State the high-level model**: components (here, one per folder) and the dependencies
   you *expect* between them ("widgets depend on css, css does not depend on widgets").
2. **Map** source entities to components (path globs).
3. **Extract** the source model: the actual dependency graph (imports).
4. **Compute the reflexion model**. Every high-level edge is a *convergence* (expected and
   present), a *divergence* (present but not expected) or an *absence* (expected but not
   present).

```mermaid
flowchart LR
  subgraph Declared["Declared (folders)"]
    W[widgets] --> C[css]
    W --> D[document]
  end
  subgraph Reflexion["Reflexion against imports"]
    W2[widgets] ==>|convergence| C2[css]
    W2 ==>|convergence| D2[document]
    D2 -.->|"divergence:<br/>document → _tree_sitter"| TS[_tree_sitter]
    C2 -.->|"divergence?<br/>css → widgets"| W2
  end
```

Each divergence is a question for a maintainer: is the code wrong, or is the declared
model wrong? For our purpose (a component vocabulary for triage), the divergences show
*where folders mislead*. Those are the places where an issue's evidence (a traceback path)
would be mapped to the wrong component if you trusted the folders.

Reflexion is cheap: the mapping is a dictionary from glob to component, and the source
model comes from the import extractor of §4.1. Its output is reviewable. Show it to
someone who knows the code before you trust any clustering.

---

## 4. Deeper Component Analyses: Five Views of the Same Code

| View | Signal | Captures | Blind spots |
|---|---|---|---|
| **Structural** | Static dependencies: imports, calls, inheritance | Coupling through code | Dynamic dispatch, message passing (textual is event-driven), hub modules |
| **Evolutionary** | Files that change in the same commits | Hidden coupling ("change one, change the other") | Needs history depth; noisy sweeping commits; renames |
| **Lexical** | Identifiers, docstrings, docs table of contents | **Reporters' vocabulary** | Names lie; synonyms |
| **Organizational** | CODEOWNERS, authorship, commit scopes | Who owns and fixes what (Conway's law) | Often absent: litestar's CODEOWNERS is one global rule |
| **Work-based** | Files changed by the PR that closed an issue | *Exactly what triage needs*: where fixes land | Only closed, linked issues; fixes also touch tests and docs |

### 4.1 Structural: Import Graph and Community Detection

```python
import ast, networkx as nx
from pathlib import Path

def import_graph(root: Path, pkg: str) -> nx.DiGraph:
    def name(p: Path) -> str:
        parts = p.relative_to(root).with_suffix("").parts
        return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
    mods = {name(p): p for p in (root / pkg).rglob("*.py")}
    g = nx.DiGraph(); g.add_nodes_from(mods)
    for m, p in mods.items():
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                targets = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
            elif isinstance(node, ast.Import):
                targets = [a.name for a in node.names]
            else:
                continue
            for t in targets:
                while t and t not in mods:          # resolve to the nearest known module
                    t = t.rpartition(".")[0]
                if t and t != m:
                    g.add_edge(m, t)
    return g

g = import_graph(Path("textual/src"), "textual")
communities = nx.community.louvain_communities(g.to_undirected(), seed=0)
```

(This sketch ignores relative imports, `from . import x`. textual has none, but litestar
has about 120 among roughly 1,500 imports, so resolve `node.level` before you analyse
litestar. Also note that `if TYPE_CHECKING:` imports appear as edges although they do not
exist at runtime. Decide whether you want them. For TypeScript, [`dependency-cruiser`](https://github.com/sverweij/dependency-cruiser) or
[`madge`](https://github.com/pahen/madge) produces the same graph.)

Things to know before you trust the output:

- **Hubs dominate.** In textual, `geometry` is imported by 55 modules, `widget` by 53, the
  package root by 51 and `app` by 50. Such modules pull everything into one "core"
  community. Clustering tools treat them as *omnipresent* modules and remove them before
  clustering (Mancoridis et al., 1998, 1999).
- **Modularity is a property of the graph, not of usefulness.** It tells you that the
  communities are denser inside than chance would predict. It does not tell you that a
  reporter can name them.
- **Algorithms are seeded and resolution-dependent.** Fix the seed, vary the resolution,
  and report how much the partition moves.
- Classical alternatives: Bunch (search-based modularization), ACDC (pattern-based,
  Tzerpos and Holt, 2000) and LIMBO. Louvain or Leiden is the convenient modern default.

### 4.2 Evolutionary: co-change Coupling

Files that keep changing together are coupled, whether or not either one imports the
other (Gall et al., 1998; Zimmermann et al., 2004).

```python
import collections, itertools, subprocess

def cochange(repo: str, prefix: str, max_files: int = 8):
    log = subprocess.run(["git", "-C", repo, "log", "--no-merges", "--name-only",
                          "--format=tformat:@@"], capture_output=True, text=True, check=True).stdout
    commits = [[f for f in c.split("\n") if f.startswith(prefix) and f.endswith(".py")]
               for c in log.split("@@")]
    commits = [c for c in commits if 2 <= len(c) <= max_files]   # drop sweeping commits
    n = collections.Counter(f for c in commits for f in c)
    pair = collections.Counter(frozenset(p) for c in commits
                               for p in itertools.combinations(sorted(set(c)), 2))
    return n, pair            # confidence(a -> b) = pair[{a, b}] / n[a]
```

(Here the repository path and prefix are your own constants, never issue text: ADR-0004.)

On textual, `widgets/_text_area.py` changed in 82 usable commits. Its strongest partners:

| Co-changes with | Confidence | Import link? |
|---|---|---|
| `document/_wrapped_document.py` | 0.29 | yes |
| `widgets/_input.py` | **0.22** | **no** |
| `document/_document_navigator.py` | 0.17 | yes |
| `app.py` | 0.15 | hub |

`TextArea` and `Input` share no import, but one in five TextArea changes also touches
Input. Both implement text editing: cursor movement, selection, key bindings. A bug report
about selection behaviour might belong to either. That coupling exists in the *behaviour*
and in the maintainers' habits, not in the import graph.

Caveats: on litestar, the same 600-commit window leaves only 113 usable commits for the
`litestar/` source tree, and `dto/_backend.py` appears in just 4 of them. Co-change needs
**history depth**: clone with more history, or use the GitHub API. Filter out sweeping
commits (formatting, dependency bumps; litestar has 129 `deps` commits) and follow renames.

### 4.3 Lexical: the Reporters' Vocabulary

Reporters do not write `textual._compositor`. They write "the screen doesn't refresh".
We need a way to map these natural language descriptions to an internal list of components.
Lexical sources of the following types can help:

- **Public symbols**: `__all__`, lazy re-export tables (`widgets/__init__.py`), the
  `package.json` exports.
- **The docs table of contents.** textual's docs have one page per widget and guide
  chapters (CSS, layout, events, screens, workers, …). This documentation is a taxonomy *written for
  users*, which is close to the vocabulary used in issues text.
- **Docstrings and identifiers**, clustered with topic models or embeddings (Kuhn et al.,
  2007, "semantic clustering").

**LLMs are good at this layer.** Given a cluster's paths, public symbols and docstrings,
an LLM can write a component card: a name, a two-sentence description in user language,
and aliases ("TextArea", "code editor", "syntax highlighting"). The model is good at naming
findings detected by structural and evolutionary analyses. 

### 4.4 Organizational: Owners and Scopes

- **CODEOWNERS** maps paths to teams. It is the strongest ownership signal when it is
  maintained. In litestar it is a single global rule, so it says nothing here.
- **Conventional-commit scopes** (`fix(openapi): …`) are a component vocabulary written
  by maintainers. litestar and hono use them consistently. Normalize the spellings
  (`DTO`/`dto`/`dto-v2`) through the same anti-corruption table as the labels.
- The [`add-component-owners`](../W1/triage-spec-examples/openspec/changes/add-component-owners) change in the W1 OpenSpec examples assumes an
  `owners.toml` that maps components to teams. That change is only implementable once
  the components exist.

### 4.5 Work-based: where Fixes Happen

The most directly relevant evidence is the files changed by the PR that closed an issue.

```text
issue #N ──closedByPullRequestsReferences──▶ PR #M ──files──▶ [paths] ──registry──▶ components
```

The GitHub information can be queried using a sophisticated [GraphQL API](https://docs.github.com/en/graphql).
This provides rich information about the whole mental model of Github activities - issues, PRs, commits.

- **Get the link** from GitHub: the GraphQL field `closedByPullRequestsReferences` on
  `Issue`, or the issue timeline events in REST. The changed files come from
  `GET /repos/{owner}/{repo}/pulls/{M}/files`. As §3.1 of the [retrieval section](./03%20Retrieval%20as%20Context%20Assembly.md) showed,
  commit messages reference PRs, not issues, so `git log` alone will not give you the link.
- **Filter**: drop `tests/`, `docs/` and changelog files, or weight them down.
- **Coverage is partial**: only closed issues with a linked PR. Many enhancement requests
  are never implemented, and many questions never touch code.

This gives you **weak gold labels** for components, from the work itself, without the cost 
of manual labelling of issues. It is a way to deal with the problem we identified that only 
"2 of 720 issues have a `gold_component`".

### 4.6 Combining the Views

A practical recipe:

1. Start from the **declared** model: folders, plus exports for hono.
2. Build a weighted graph: `w = α·imports + β·co-change + γ·lexical similarity`, with hubs
   removed.
3. Cluster, then run a **reflexion** comparison against step 1. Accept merges and splits
   that are supported by two or more views.
4. Have an LLM draft component cards. A human reviews them.
5. **Evaluate the partition for triage** (§5), and choose between the candidates on that
   evidence.
6. Record the decision in an ADR, and the result in a versioned registry (§6).

Without access to repo experts, we would have to skip steps 3 and 4.

---

## 5. Evaluating a Partition *for Triage*

Compare candidate partitions (F = folders, S = structural communities, E = evolutionary,
or a combination) on criteria that follow from §1:

| Criterion | Metric | Data |
|---|---|---|
| **Fix locality** | Fraction of linked fixes whose non-test source changes fall in **one** component; or the mean entropy of a fix's files over components | Closed issues with linked PRs (§4.5) |
| **Coverage** | Fraction of issues with ≥ 1 candidate from the context assembler; fraction not `unknown` | Dev issues |
| **Nameability** | Inter-annotator agreement (κ) when two people assign issues to components using only the cards | 30 to 50 issues, two annotators |
| **Granularity** | Number of components; issues per component (too fine is sparse, too coarse is useless for owners) | Train issues |
| **Stability** | MoJoFM (Wen and Tzerpos, 2004), or the Jaccard overlap of matched components, between partitions computed at two commits | Two snapshots |
| **Downstream value** | Does owner routing (`add-component-owners`) or retrieval recall improve? | Your eval suite |

A partition that maximizes modularity can still lose on fix locality, and the reverse. A
partition with a single component has perfect fix locality and no value, which is why
granularity and coverage appear in the table. Report the criteria together.

**Avoid circularity.** Fix-locality labels are sets of *files*, and each candidate
partition maps those files to its own components. Comparing partitions on the same file
sets is fair. Tuning a partition on the fixes in `dev` and then reporting fix locality on
`dev` is not. Split the linked issues as you split everything else.

---

## 6. The Output: a Component Registry

The result is a reviewed, versioned file that replaces the hand-written
`component_labels` tables in [`config/repos.toml`](../W1/config/repos.toml):

```toml
# data/registry/textual.toml
[meta]
repo = "Textualize/textual"
derived_at = "a3f9c1e"          # commit the analysis ran on
method = "louvain(imports, hubs removed) + cochange, reviewed; see ADR-0007"

[[components]]
name = "text-editor"
title = "TextArea and the document model"
description = "Multi-line text editing: the TextArea widget, cursor and selection, undo history, soft wrapping, and syntax highlighting with tree-sitter."
paths = ["src/textual/document/**", "src/textual/widgets/_text_area.py",
         "src/textual/widgets/text_area.py", "src/textual/_tree_sitter.py",
         "src/textual/_text_area_theme.py", "src/textual/_wrap.py"]
public_symbols = ["TextArea", "Document", "SyntaxAwareDocument", "TextAreaTheme", "Selection"]
aliases = ["text area", "code editor", "syntax highlighting", "tree-sitter", "soft wrap"]
related = ["input"]             # co-change 0.22, no import edge
evidence = { community = 5, fix_locality_dev = "n/a (train only)" }
owners = []
```

Each field has a consumer:

| Field | Used by |
|---|---|
| `paths` | Traceback and fix-file → component resolution (deterministic) |
| `public_symbols` | Identifier hits in issue text (deterministic) |
| `description`, `aliases` | Lexical/semantic retrieval; the component card shown to the model |
| `related` | Ambiguity hints ("also consider `input`") |
| `derived_at`, `method` | Provenance; recomputation; the stability check |
| `owners` | Ownership routing (`add-component-owners`) |

This file is a bounded-context map of your domain model, made concrete and machine-readable. 
It is shared by the triage model, the router and the people who maintain the code.

---

## 7. Summary

- A component vocabulary is a design decision for a purpose. For triage, the purpose is
  nameable, owned, evidenced and stable units.
- Folders are a declared architecture: test them before you trust them. Measured on our
  three repos: hono's folders and exports match its components; litestar's mostly do,
  with public/private splits and labels for removed code; textual's flat package needs
  deeper analysis (folder modularity 0.086 against 0.367 for import communities).
- Reflexion models make the comparison between declared and actual structure explicit and
  reviewable.
- Structural, evolutionary, lexical, organizational and work-based views each show
  different coupling. Combine them, remove hubs, and require agreement between views.
- Evaluate partitions on fix locality, coverage, agreement, granularity and stability,
  and avoid tuning and reporting on the same fixes.
- Publish the result as a versioned component registry, and let the context assembler,
  the router and the owners table all read from it.

**Check yourself**

1. Why is high modularity neither necessary nor sufficient for a good triage partition?
2. In litestar, `openapi/` and `_openapi/` fall in one community. Should they be one
   component for triage? Argue from the criteria in §1.
3. `TextArea` and `Input` co-change at 0.22 with no import edge. Should they be one
   component? What extra evidence would settle it?
4. You have 40 closed textual issues with linked PRs. Design the comparison between the
   folder partition and the community partition, including the split.
