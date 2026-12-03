---
course: LLM-SE 2027
week: W6
tags:
  - Lean
  - Verification
  - Tools
---
# Lean: What It Is and How to Install It

## What Lean does

[Lean 4](https://lean-lang.org/) is two things in one language.

1. **A functional programming language.** You write programs with algebraic data types, pattern matching and recursion, much like Racket, Haskell or ML. Lean compiles them to C, so they run fast. You can build command-line tools in Lean, such as the `mst-oracle` in [mbt.md](mbt.md).
2. **A proof assistant.** You can state a theorem about your program and prove it, and Lean checks the proof. A checked proof covers *every* input (while a test covers only the inputs it runs).

The two parts use the same language: that is the key idea of Lean, called *propositions as types*: a theorem is a type, a proof is a program of that type, and checking a proof means type-checking that program. A small, trusted core of Lean, the **kernel**, checks the proofs. If the kernel accepts a proof, the proof is correct.

```lean
-- A program: Lean is a functional programming language.
def sumList : List Nat → Nat
  | [] => 0
  | x :: xs => x + sumList xs

#eval sumList [1, 2, 3]          -- 6
#guard sumList [1, 2, 3] == 6    -- a test, run at compile time

-- A theorem about the program, for every input, and its proof.
theorem sumList_append (xs ys : List Nat) :
    sumList (xs ++ ys) = sumList xs + sumList ys := by
  induction xs with
  | nil => simp [sumList]
  | cons x xs ih => simp [sumList, ih, Nat.add_assoc]
```

The proof after `by` is written with **tactics**: commands that change the goal step by step. Here, `induction` splits the goal into the empty-list case and the cons case, and `simp` rewrites with definitions and known lemmas. A wrong statement cannot be proved. If you try `sumList xs = xs.length`, Lean replies `simp made no progress`, and no tactic will make it go through.

Lean also requires every function to **terminate**. A function that might loop forever could be used to "prove" anything, so Lean must see why each recursive call gets smaller. Usually it sees this by itself. When it doesn't, you give a measure with `termination_by` and prove that it decreases, as in the `reach` function of [mbt.md](mbt.md) §B.2.

### Why Lean Matters for Software Engineering with AI

A coding agent can now write proofs in the same way that it writes code, and producing a proof no longer requires a specialist. The kernel checks every proof, so **you do not need to trust the agent's proof**. What you do have to trust is the **statement**: does the theorem say what you mean?

This changes the reviewer's job. Instead of reading 300 lines of proof, you read 5 lines of theorem statement, and you check its definitions and hypotheses. [mbt.md](mbt.md) Part B walks through this workflow, including a checklist for reviewing statements.

| | Tests | Lean proof |
|---|---|---|
| Covers | The inputs that were run | Every input that satisfies the hypotheses |
| Who checks the evidence | Test runner | Lean's kernel |
| What a human must check | The test cases and their oracle | The theorem statement |
| What it covers | The code that ran | The Lean code (a port to another language must still be tested) |

## Installation

Lean is installed with **elan**, a toolchain manager similar to `rustup` or `nvm`. Each Lean project pins its Lean version in a `lean-toolchain` file, and elan downloads and selects that version automatically. **lake** is Lean's build tool and package manager, and it comes with every toolchain.

### macOS and Linux

```sh
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh
```

This installs into `~/.elan`, downloads the latest stable Lean, and adds `~/.elan/bin` to your PATH in `~/.profile`, `~/.zprofile` and `~/.bash_profile`. Open a new terminal, or run `source ~/.elan/env`, then check the installation:

```sh
lean --version      # Lean (version 4.36.0, ...)
lake --version
```

Options:
- `sh -s -- -y` skips the questions.
- `--no-modify-path` leaves your shell files alone.
- On macOS you can use `brew install elan-init` instead.

### Windows

Download and run the installer script in PowerShell:

```powershell
curl -O --location https://elan.lean-lang.org/elan-init.ps1
powershell -ExecutionPolicy Bypass -f elan-init.ps1
del elan-init.ps1
```

Or use WSL and follow the Linux instructions.

### Editor

Install the **Lean 4** extension in VS Code (`leanprover.lean4`). Open any `.lean` file, and the *Lean Infoview* panel shows the proof state at the cursor: the hypotheses you have, and the goal that is left to prove.
Working on proofs without the Infoview is like debugging without a debugger. If your toolchain is missing, the extension also offers to install elan.

### Check the installation

```sh
lake new hello && cd hello
lake build              # Build completed successfully
lake exe hello          # Hello, world!
```

For the course example:

```sh
cd evaluation/mbt-examples/mst/lean
lake build              # builds the library, runs the #guard tests, builds mst-oracle
make                    # fails while any proof is unfinished (`sorry`)
```

The `#guard` tests run during `lake build`. If one fails, the build fails.
While the theorems in `Spec.lean` still contain `sorry`, `lake build` prints `declaration uses 'sorry'` warnings and `make` fails on purpose.

## Day-to-day commands

| Command | What it does |
|---|---|
| `lake new NAME` | Create a project: `lakefile.toml`, `lean-toolchain`, `Main.lean` |
| `lake build` | Compile everything; check all proofs; run `#guard` tests |
| `lake exe NAME` | Run an executable target |
| `lean File.lean` | Check one file that does not belong to a project |
| `lake update` | Update dependencies (and `lake-manifest.json`) |
| `elan show` | Show the installed toolchains and which one is active here |
| `elan self update` | Update elan itself |

Commit `lean-toolchain`, `lakefile.toml` and `lake-manifest.json`. Do not commit `.lake/`, the build directory: it is large and is rebuilt from source. If the project is in a synced folder (OneDrive, Dropbox), exclude `.lake/` from syncing too.

## Libraries: Mathlib or not

[Mathlib](https://github.com/leanprover-community/mathlib4) is Lean's large mathematics library. It has thousands of lemmas about lists, finite sets, graphs and numbers, and many powerful tactics.
It is also big: several gigabytes once built. To add it to a project, run `lake exe cache get` to download prebuilt files instead of compiling them for hours.

For the course examples, **do not use Mathlib**. The core library has `List`, `String`, `Int`, `simp`, `omega` (linear arithmetic) and `decide`, which is enough for algorithms on lists and graphs. It also keeps proofs closer to the code. The Brown *Return to Moravia* assignment gives the same advice.

## Working with an agent

- **Pin the version.** Tell the agent the exact Lean version (from `lean-toolchain`). Lean's library changes quickly, and agents often use names that were renamed or removed. For example, `String.dropRightWhile` no longer exists in 4.36.
- **Iterate against the compiler.** Let the agent run `lake build` after every change and read the errors. Never accept a "proof" that has not been compiled.
- **Freeze the statements.** Tell the agent not to change definitions, theorem statements or hypotheses. Then diff them yourself after the agent is done. An agent that cannot prove a statement may weaken it instead.
- **No escape hatches.** `sorry`, `admit`, `axiom` and `partial def` let a build succeed without a complete proof. Check for them in CI, for example with `grep -rn "sorry\|admit\|axiom" *.lean`.

## Readings

- [Functional Programming in Lean](https://lean-lang.org/functional_programming_in_lean/): Lean as a programming language
- [Theorem Proving in Lean 4](https://lean-lang.org/theorem_proving_in_lean4/): propositions as types, tactics, induction
- [Lean documentation and installation](https://lean-lang.org/install/)
- [mbt.md](mbt.md) Part B: a verified Kruskal implementation, used as the test oracle for TypeScript and Python ports
