---
course: LLM-SE 2027
week: W6
tags:
  - Evaluation
  - Testing
  - Model-based testing
  - TLA+
  - Lean
---
# Model-Based Testing in Practice: TLA+ and Lean

Evaluation II (§2.4) defines model-based testing (MBT): you write an abstract **model** of how the system should behave, generate inputs or operation sequences, run them on the model and on the **implementation**, and check that the two **agree**.
This page puts that definition into practice with two tools, on two examples:

| | Part A: TLA+ with everystate | Part B: Lean |
|---|---|---|
| Example | A job queue with leases (concurrent, stateful) | Minimum spanning trees with Kruskal's algorithm (a pure function) |
| The model is | A state machine of the *design*: every step that can interleave | A *reference implementation*, proved correct |
| How the model is checked | Model checking: every reachable state, at small bounds | Proof: for every input |
| What the tests generate | Operation sequences | Input graphs |
| Oracle for the implementation | "Is this run a behaviour of the spec?" (`everystate conform`) | "Is this output a minimum spanning tree?" (the verified oracle) |
| Implementation | TypeScript and Python | TypeScript and Python, ported from Lean |

In both parts the formal artifact pays twice. First it finds design bugs before there is any code. Then it becomes the **test oracle** for the code, which is the hardest part of testing to get right (Evaluation II, §2).

**Why now.** Writing a TLA+ spec or a Lean proof used to cost weeks of specialist time. A coding agent now produces a first draft in minutes, and the tools check the draft mechanically.
What remains for the human is the part no tool can do: **deciding whether the model and the theorem statements say what you mean**. Most of the steps below are about doing that part well.

All the code is in [mbt-examples/](mbt-examples/). The TypeScript follows the style of the BGU PPL course ([bguppl/interpreters](https://github.com/bguppl/interpreters)): disjoint union types with a `tag` field, `makeX` constructors and `isX` type predicates, expressions with conditional chains to express a Match, `Result` for operations that can fail, and ramda for basic functional abstractions. The Python follows the same functional style: frozen dataclasses, `match`, folds and recursion instead of loops.

[Learn TLA+](https://learntla.com/index.html#) by Hilled Wayne is a good introduction to TLA+ which is the language used to specify models used by everystate.

---

## Part A: TLA+ with everystate

### A.0 Tools

[everystate](https://github.com/mattzcarey/everystate) is a TLA+ model checker. It reads `.tla` specs and TLC `.cfg` files, has TLC's command line, output and exit codes, and needs no Java. Two features make it useful for testing as well as design:

- `everystate conform` checks that a **trace recorded from the running code** is a behaviour the spec allows.
- `everystate -simulate num=N,file=...` writes random **behaviours of the spec** to files, which can be replayed on the code.

```sh
npm install -g everystate          # or: brew install mattzcarey/tap/everystate, or npx everystate
```

The repository also has an agent skill ([`skills/formal-verification/SKILL.md`](https://github.com/mattzcarey/everystate/blob/main/skills/formal-verification/SKILL.md)). Copy it into `.claude/skills/` so that a coding agent follows the method below when you ask it to "model-check this design".

Files: [mbt-examples/jobqueue/](mbt-examples/jobqueue/): `spec/` (TLA+), `ts/`, `py/`.

### A.1 Pick a Promise

Workers take jobs from a queue. A worker *claims* a job and receives a **lease**. If the worker is slow (a GC pause, a network partition, a laptop going to sleep), the lease *expires* and the job goes back to the queue, where another worker can claim it.
When a worker finishes, it *checks* that its lease is still valid, then *commits* its result.

The promise we want to verify is: **the result of each job is committed at most once.**
Choose a promise whose violation hurts a user: a duplicate payment, a duplicate email, two conflicting writes.

### A.2 Model the steps, not the code

We build the model in three steps: the **state** (variables), the **operations** (actions), and the **promise** (an invariant).
We start with the simplest design, the one most people would write first. It has no protection against slow workers. In A.4 the model checker finds its bug, and in A.5 we fix it.
The spec of this first design is [JobQueueUnfenced.tla](mbt-examples/jobqueue/spec/JobQueueUnfenced.tla).

#### A.2.1 State: What the queue stores, What each worker knows

The system has two kinds of state.

**The queue's state is persistent and shared.** The queue could be implemented with an SQL server, with one row per job:

```sql
CREATE TABLE jobs (
  id      TEXT PRIMARY KEY,
  status  TEXT NOT NULL,   -- 'queued' | 'leased' | 'done'
  owner   TEXT,            -- the worker that holds the lease, or NULL
  commits INT  NOT NULL    -- how many results were committed for this job
);
```

Every worker reads and writes this table, and each SQL statement is **atomic**: no other statement runs in the middle of it.
In a real system, `commits` would be the result itself: a row in a `results` table, a payment, a sent email. 
The model is more abstract: it only counts how many times the result was committed, because that is all we need to state the promise.

**Each worker's state is private.** A worker is a separate process with its own memory. 
It only knows what it last read from the database, and that information can be out of date by the time it acts on it (because another process may have updated this information).

| Variable | Belongs to | Values | Meaning |
|---|---|---|---|
| Job |
| `status[j]` | queue (a column of `jobs`) | `"queued"`, `"leased"`, `"done"` | where job `j` is in its life cycle |
| `owner[j]` | queue (a column of `jobs`) | a worker, or `None` | who holds the lease on `j` |
| `commits[j]` | queue (a column of `jobs`) | 0, 1, 2, ... | how many results were committed for `j` |
| Worker |
| `pc[w]` | worker (memory) | `"idle"`, `"working"`, `"checked"` | where worker `w` is in its loop: claim, work, check, commit |
| `holds[w]` | worker (memory) | a job, or `None` | the job that `w` *believes* it holds |

In TLA+, each variable is a **function**: `status` maps each job to its status, and `pc` maps each worker to its position.
The sets of workers and jobs are **constants**. The spec does not provide these constants, they are provided instead in a configuration file (A.3)
so that the same spec can be run with different configurations (number of workers or number of jobs).

```tla
CONSTANTS
  Workers,     \* e.g. {w1, w2}
  Jobs,        \* e.g. {j1}
  None         \* no worker / no job

VARIABLES
  status, owner, commits,   \* queue: one row per job
  pc, holds                 \* worker: private memory

Init ==
  /\ status  = [j \in Jobs |-> "queued"]
  /\ owner   = [j \in Jobs |-> None]
  /\ commits = [j \in Jobs |-> 0]
  /\ pc      = [w \in Workers |-> "idle"]
  /\ holds   = [w \in Workers |-> None]
```

`Init` describes the initial state: every job is queued with no owner and no commit, and every worker is idle and holds nothing.
`[j \in Jobs |-> "queued"]` is the function that maps every job to `"queued"`, and `/\` means "and".

> Note that this specification creates an **illusion of a global shared memory**: the model checker can see the state of all the independent processes as if they shared a common memory. This illusion is what allows the model checker to verify the correctness of the configurations. It is naturally an illusion - no one can reconstruct this shared memory view at runtime in a reliable manner.

#### A.2.2 Operations

An **action** describes one atomic step in the model, think of it as a transition in a state machine.
Each state is described as a configuration of values for the variables.
The operation is a formula about the current state (`status`) and the next state (`status'`, read "status prime"):
- The conditions on the current state come first. They are the **guard**: the action can only happen when they are true.
- `[f EXCEPT ![k] = v]` is the function `f` with the value at `k` replaced by `v`. Inside it, `@` stands for the old value `f[k]`.
- `UNCHANGED <<a, b>>` means `a' = a /\ b' = b`. Every action must say what happens to *every* variable, either with a prime or with `UNCHANGED`.

The rule for choosing actions is that **one action is performed per step that can interleave with other steps.** 
In this example, that is one action per SQL statement.

In the description of the operations below, note that SQL represents what the queue performs on its side, and the TLA code represents what happens over the whole distributed system, as an oracle of what the 'true' state of the system is after each operation is performed.
The SQL is just provided to illustrate the logic of what we expect the queue manager to perform, it could naturally be implemented in a different manner.

**Claim(w, j).** An idle worker `w` takes a queued job `j`. 
The queue marks the job as leased by `w`, and the worker remembers that it holds `j` and starts working.
This is an operation that is triggered by a worker and leads to a change in the queue manager state.

```sql
UPDATE jobs SET status = 'leased', owner = :w WHERE id = :j AND status = 'queued'
```

```tla
Claim(w, j) ==
  /\ pc[w] = "idle"                            \* guard: w is free
  /\ status[j] = "queued"                      \* guard: j is available
  /\ status' = [status EXCEPT ![j] = "leased"]
  /\ owner'  = [owner  EXCEPT ![j] = w]
  /\ pc'     = [pc     EXCEPT ![w] = "working"]
  /\ holds'  = [holds  EXCEPT ![w] = j]
  /\ UNCHANGED commits
```

> The test `status = 'queued'` and the write are in the same `UPDATE`, so two workers cannot both claim the same job. That is why `Claim` is a single atomic action.

**Expire(j).** A timer on the queue side notices that the lease on `j` is too old, and puts the job back in the queue.

```sql
UPDATE jobs SET status = 'queued', owner = NULL WHERE id = :j AND status = 'leased'
```

```tla
Expire(j) ==
  /\ status[j] = "leased"
  /\ status' = [status EXCEPT ![j] = "queued"]
  /\ owner'  = [owner  EXCEPT ![j] = None]
  /\ UNCHANGED <<commits, pc, holds>>
```

> Note `UNCHANGED <<pc, holds>>`: **the worker is not told.** It still believes that it holds the job. 
The guard does not mention time at all: the lease can expire at any moment, which models a worker that is arbitrarily slow. 
(This setting reflects faithfully the fact that in distributed systems, clocks are not synchroninzed, and the worker and the queue manager may count time at different rates.)



**Check(w).** When a worker has finished its work, it asks the queue whether its lease is still valid. 
This is a **read** of the persistent state. The worker then decides on its own, in memory, what to do next.

```sql
SELECT status, owner FROM jobs WHERE id = :j     -- then the worker tests: leased, and owned by me?
```

```tla
Check(w) ==
  LET j == holds[w] IN        \* j is the job that w believes it currently holds
  /\ pc[w] = "working"
  /\ IF status[j] = "leased" /\ owner[j] = w
       THEN pc' = [pc EXCEPT ![w] = "checked"] /\ UNCHANGED holds                   \* still mine: go on
       ELSE pc' = [pc EXCEPT ![w] = "idle"] /\ holds' = [holds EXCEPT ![w] = None]  \* lost it: give up
  /\ UNCHANGED <<status, owner, commits>>
```

> `Check` changes only the worker's variables. The queue's row is read, not written.

**Commit(w).** A worker that passed its check writes its result. 
This is a **write** of the persistent state. 
In this first design, the queue accepts it unconditionally, since the worker has already checked its lease.

```sql
UPDATE jobs SET status = 'done', owner = NULL, commits = commits + 1 WHERE id = :j
```

```tla
Commit(w) ==
  LET j == holds[w] IN
  /\ pc[w] = "checked"
  /\ status'  = [status  EXCEPT ![j] = "done"]
  /\ owner'   = [owner   EXCEPT ![j] = None]
  /\ commits' = [commits EXCEPT ![j] = @ + 1]
  /\ pc'      = [pc      EXCEPT ![w] = "idle"]
  /\ holds'   = [holds   EXCEPT ![w] = None]
```

**Key modelling decision: `Check` and `Commit` are two separate actions.** In the code they are two separate SQL statements, two round trips to the database. Between the `SELECT` and the `UPDATE`, the worker can pause (a GC pause, a network delay), and any other action can happen: the timer can fire, and another worker can claim the job.
A read followed by a write is two steps, unless a lock or a transaction makes it one. If we merged them into a single action, the model would be unable to show the bug.

**All the steps together.** `Next` says that each step of the system is one of the actions, for some worker or some job. 
`Spec` says that a behaviour starts in `Init` and then takes `Next` steps, in any order.

```tla
Next ==
  \/ \E w \in Workers, j \in Jobs : Claim(w, j)
  \/ \E j \in Jobs : Expire(j)
  \/ \E w \in Workers : Check(w) \/ Commit(w)

Spec == Init /\ [][Next]_vars
```

`\/` means "or" and `\E` means "there exists". The model checker explores every choice.

#### A.2.3 Promise

The promise of A.1 is an **invariant**: a formula that must be true in every reachable state.

```tla
CommittedAtMostOnce == \A j \in Jobs : commits[j] <= 1
```

### A.3 Configuration: Bounds on Reachable State Exploration

The `.cfg` file chooses the constants and keeps the model finite. Most design bugs already show up with 2 workers and 1 job (the *small scope hypothesis*). ([JobQueueUnfenced.cfg](mbt-examples/jobqueue/spec/JobQueueUnfenced.cfg))

```
CONSTANTS
  Workers = {w1, w2}
  Jobs = {j1}
  None = None
SPECIFICATION Spec
INVARIANTS TypeOK CommittedAtMostOnce
CHECK_DEADLOCK FALSE
```

`TypeOK` is a type invariant: each variable stays within its declared values (see the spec file). 
It should appear first: it catches modelling mistakes before they turn into confusing counterexamples.
`CHECK_DEADLOCK FALSE` is needed because the system legitimately stops once the job is done.
(In other settings, the fact that the system has nothing to do and cannot proceed is a fault, not in our case.)

### A.4 Run the Model Checker, Understand the Detected Failure

With the provider configuration, the model checker will explore all possible sequences of operations with 2 workers and 1 job
that can be generated by the provided model. On each state, it checks whether the invariant holds.

```
$ everystate spec/JobQueueUnfenced.tla
Error: Invariant CommittedAtMostOnce is violated.
State 1: <Initial predicate>
State 2: <Claim(w1,j1) ...>        status = (j1 :> "leased"), owner = (j1 :> w1)
State 3: <Check(w1) ...>           pc = (w1 :> "checked" @@ w2 :> "idle")
State 4: <Expire(j1) ...>          status = (j1 :> "queued"), owner = (j1 :> None)
State 5: <Claim(w2,j1) ...>        status = (j1 :> "leased"), owner = (j1 :> w2)
State 6: <Check(w2) ...>           pc = (w1 :> "checked" @@ w2 :> "checked")
State 7: <Commit(w1) ...>          status = (j1 :> "done"), commits = (j1 :> 1)
State 8: <Commit(w2) ...>          commits = (j1 :> 2)
```

(Shortened: the real output prints every variable in every state. Exit code 12.)

What the model checker identified is a specific sequence of operations which leads to an invariant violation.
This is a sequence of 7 transitions (leading from Initial state to State 8).

**Let us retell the trace in the code's words.** 

Here it is as a timeline of SQL statements:

| Step | Worker w1 | Timer | Worker w2 | Row of `j1` after the step |
|---|---|---|---|---|
| 2 | claim: `UPDATE ... status='leased', owner='w1'` | | | leased, owner w1, commits 0 |
| 3 | check: `SELECT` returns (leased, w1), OK | | | unchanged |
| | *pauses* | | | |
| 4 | | expire: `UPDATE ... status='queued'` | | queued, no owner |
| 5 | | | claim: `UPDATE ... owner='w2'` | leased, owner w2 |
| 6 | | | check: `SELECT` returns (leased, w2), OK | unchanged |
| 7 | *wakes up*, commit: `UPDATE ... commits+1` | | | done, commits **1** |
| 8 | | | commit: `UPDATE ... commits+1` | done, commits **2** |

w1's check was true *when it ran*. By the time w1 acted on it, the answer was out of date. This bug pattern is called *time of check to time of use* (TOCTOU).

Every step looks correct when you read it alone, and the bug only appears in this particular interleaving. That is why example tests rarely find it, and why code review often misses it.
After we see the model checker failure trace, we keep the failing spec in the repository as evidence that the claimed property is not supported.

### A.5 Fix the Design with Fencing Tokens

The worker cannot keep its check valid while it pauses. 
So the **queue** must reject the stale commit. 
A standard fix to this frequent scenario is to introduce a **fencing token** (Kleppmann 2016, see Readings):
- The job row gets a new column `token`. The `claim` operation increments it, and the worker keeps the token of its lease.
- The `commit` operation provides the token as an additional argument, and the queue accepts it only if the token is still the job's current one. This is a **conditional write**:

```sql
UPDATE jobs SET status = 'done', owner = NULL, commits = commits + 1
WHERE id = :j AND token = :t      -- 0 rows updated: the lease is stale, and the commit is rejected
```

The test and the write are now in the same atomic statement on the database side, so no other step can come between them. The worker's `Check` is still useful, since it lets a worker give up early, but safety no longer depends on it.

The changes to the model:

| | Unfenced (A.2) | Fenced |
|---|---|---|
| Queue variables | `status`, `owner`, `commits` | adds `token[j]`, the number of the job's latest lease |
| Worker variables | `pc`, `holds` | adds `held[w]`, the token of the lease that `w` holds |
| `Claim(w, j)` | | `token' = token[j] + 1`, and the worker sets `held' = token[j] + 1` |
| `Commit(w)` | always accepted | accepted only if `token[j] = held[w]`. Otherwise the queue is unchanged, and the worker goes back to idle |
| `Expire`, `Check` | | unchanged (they also leave `token` unchanged; `Check` resets `held` when it gives up) |

The new `Commit`, from [JobQueue.tla](mbt-examples/jobqueue/spec/JobQueue.tla):

```tla
Commit(w) ==
  LET j == holds[w]
      accepted == IF Fenced THEN token[j] = held[w] ELSE TRUE
  IN /\ pc[w] = "checked"
     /\ IF accepted
          THEN /\ status'  = [status  EXCEPT ![j] = "done"]
               /\ owner'   = [owner   EXCEPT ![j] = None]
               /\ commits' = [commits EXCEPT ![j] = @ + 1]
          ELSE UNCHANGED <<status, owner, commits>>
     /\ pc'    = [pc    EXCEPT ![w] = "idle"]
     /\ holds' = [holds EXCEPT ![w] = None]
     /\ held'  = [held  EXCEPT ![w] = 0]
     /\ UNCHANGED token
```

`JobQueue.tla` keeps both designs, selected by the constant `Fenced`. With `Fenced = FALSE` ([JobQueueNoFence.cfg](mbt-examples/jobqueue/spec/JobQueueNoFence.cfg)), it behaves like `JobQueueUnfenced.tla` and fails with the same trace.

The token adds one new problem for the model checker: it grows by one at every claim, and a job can be claimed, expire and be claimed again forever, so the state space is now infinite. A new constant `MaxClaims` bounds it. `Claim` gets the guard `token[j] < MaxClaims`. Three claims are enough for a lease to be taken over twice.

```
CONSTANTS
  Workers = {w1, w2}
  Jobs = {j1}
  None = None
  Fenced = TRUE
  MaxClaims = 3
SPECIFICATION Spec
INVARIANTS TypeOK CommittedAtMostOnce DoneIffCommitted
CHECK_DEADLOCK FALSE
```

`DoneIffCommitted` is a second invariant: a job is `"done"` exactly when one result was committed. It checks that a rejected commit leaves no trace in the queue.

```
$ everystate spec/JobQueue.tla
Model checking completed. No error has been found.
199 states generated, 103 distinct states found, 0 states left on queue.
```

A pass means that **every** interleaving of these actions, with 2 workers, 1 job and up to 3 claims, keeps the promise.
Replay the failing trace on the fenced design: at step 5, w2's claim sets the token to 2, so at step 7 w1's commit carries token 1 and is rejected. Only w2's result is committed.

### A.6 Implement the Design

The implementation is a pure state-transition module. 
Each operation takes a queue and returns a new queue, or a `Failure`. 
Each exported operation is one action of the spec.
The `Queue` value plays the role of the `jobs` table of A.2: in production each operation would be one SQL statement, and here it is a function on an immutable value, so that tests run without a database. ([queue.ts](mbt-examples/jobqueue/ts/src/queue.ts), [queue.py](mbt-examples/jobqueue/py/jobqueue/queue.py))

```ts
// Spec action Commit(w): a conditional write, accepted only with the current token (fencing)
export const commit = (q: Queue, lease: Lease): Result<Queue> =>
    bind(getJob(q, lease.job), (job: Job) =>
        job.token !== lease.token ? makeFailure(`Stale lease ${lease.token}: current is ${job.token}`) :
        job.status === "done" ? makeFailure(`Job ${lease.job} is already done`) :
        makeOk(setJob(q, lease.job, makeJob("done", NoOwner, job.token, job.commits + 1))));
```

```python
def commit(q: Queue, lease: Lease) -> Result[Queue]:
    """Spec action Commit(w): a conditional write, accepted only with the current token."""
    return bind(_get_job(q, lease.job), lambda job:
        Failure(f"Stale lease {lease.token}: current is {job.token}") if job.token != lease.token else
        Failure(f"Job {lease.job} is already done") if job.status == "done" else
        Ok(_set_job(q, lease.job, Job("done", NO_OWNER, job.token, job.commits + 1))))
```

Lease expiry is an explicit operation, `expire(q, j)`, called by a timer. 
**By making time an input** we make the code testable: a test can expire a lease at any point without waiting for a clock.


### A.7 Connect the Code to the Model: Record Traces

A model check verifies the model, not the code. To check the code, record what it does in the model's vocabulary: **one JSON line per action, with the action name, its parameters, and the variables the code knows after the step.**

```json
{"state": {"status": {"j1": "queued"}, "owner": {"j1": "None"}, "token": {"j1": 0}, "commits": {"j1": 0}}}
{"action": "Claim", "params": ["w2", "j1"], "state": {"status": {"j1": "leased"}, "owner": {"j1": "w2"}, "token": {"j1": 1}, "commits": {"j1": 0}}}
{"action": "Check", "params": ["w2"], "state": {"status": {"j1": "leased"}, ...}}
```

In a deployed system, an `observe(action, state)` call writes these lines from the places where each step takes effect. 
It is enabled by an environment variable and costs nothing otherwise (see the everystate skill).

In tests, a **driver** does the same ([driver.ts](mbt-examples/jobqueue/ts/test/driver.ts), [driver.py](mbt-examples/jobqueue/py/tests/driver.py)). It runs a list of commands against the implementation. It also plays the client side of the protocol (idle, then working, then checked), and it writes one observation for each step that the code accepted.

```ts
export const step = (w: World, c: Cmd): Optional<Step> =>
    isClaimCmd(c) ? (isIdle(w.workers[c.worker]) ?
        either(claim(w.queue, c.worker, c.job),
               (r: Claimed): Optional<Step> =>
                   makeSome([makeWorld(r.queue, setWorker(w, c.worker, makeWorking(r.lease))),
                             observe("Claim", [c.worker, c.job], r.queue)]),
               (_) => makeNone()) :
        makeNone()) :
    isExpireCmd(c) ? ... :
    isCheckCmd(c) ? checkStep(w, c.worker, w.workers[c.worker]) :
    isCommitCmd(c) ? commitStep(w, c.worker, w.workers[c.worker]) :
    c;
```

### A.8 Generate Runs of the Code, Check Them against the Spec

This is MBT in the *code to spec* direction. 
A property-based testing library generates random command sequences, the driver runs them, and **everystate is the oracle**: is the recorded run a behaviour of `JobQueue.tla`?

```ts
const cmd: fc.Arbitrary<Cmd> = fc.oneof(
    fc.tuple(worker, job).map(([w, j]) => makeClaimCmd(w, j)),
    job.map(makeExpireCmd),
    worker.map(makeCheckCmd),
    worker.map(makeCommitCmd));

it("every run of the implementation is a behaviour of the spec", () => {
    fc.assert(fc.property(fc.array(cmd, {maxLength: 40}), (cmds: Cmd[]) => {
        const r = conformsToSpec(run(cmds));          // everystate's conform(), in-process (WebAssembly)
        expect(r.status, explain(r)).toBe("conforms");
    }), {numRuns: 300});
});
```

```python
@settings(max_examples=300, deadline=None)
@given(st.lists(cmd, max_size=40))
def test_every_run_of_the_implementation_is_a_behaviour_of_the_spec(cmds):
    r = conform(run(cmds))                            # everystate conform -json -trace ... (native binary)
    assert r["status"] == "conforms", explain(r)
```

The conformance check uses its own configuration, [JobQueueConform.cfg](mbt-examples/jobqueue/spec/JobQueueConform.cfg). Conformance does not enumerate the state space, so the bound on claims can be large enough for any generated run.

In this approach, you do not write expected outputs, instead, the spec is the expected output. 
When a run fails, the generator **shrinks** it to a minimal command sequence, and `conform` reports the first step that the spec does not allow.


### A.9 Generate Behaviours of the Spec, Run them on the Code

This is the *spec to code* direction. The check in A.8 has a blind spot. 
When the queue refuses a `claim` or an `expire`, the driver logs nothing, so the trace still conforms.
For example, a queue that never lets an expired job be claimed again passes A.8. 
To find refusals like that, let the spec generate the tests:

```sh
everystate -simulate num=200,file=spec/sim/b -depth 30 -seed 1 spec/JobQueue.tla
```

Each file is one behaviour of the spec, and each step has a label such as `\* <Claim(w1,j1) line 40, ...>`. 
The test parses the labels into commands, runs them on the implementation, and asserts that **every step is accepted** and that the resulting trace conforms.
With a fixed seed, the generated suite is reproducible.

### A.10 See the Tests Fail: Plant Bugs

Plant two realistic bugs, one at a time, and run all the tests:

| Bug planted in the implementation | 3 example tests | A.8: code to spec | A.9: spec to code |
|---|---|---|---|
| None | pass | pass | pass |
| *Stale timer*: `expire` does not check that the job is leased, so a late timer re-queues a job that is already done | pass | **fail** | pass |
| *Owner check*: `commit` checks `job.owner === lease.worker` instead of the token | pass | **fail** | **fail** |

The results are the same in TypeScript (fast-check) and Python (Hypothesis).

The example tests include the classic stale-lease scenario, and they pass in both cases. For the owner-check bug, fast-check shrinks the failure to four steps:

```
Counterexample: [Claim(w2,j1), Check(w2), Expire(j1), Commit(w2)]
```

and `everystate conform` explains it:

```
Error: Trace does not conform to JobQueue: line 5 (observation 5 of 5) cannot be matched.
  line 5: {"action":"Commit","params":["w2"],"state":{"status":{"j1":"queued"},...,"commits":{"j1":0}}}
Commit can happen here, but it does not produce the observed values.
Closest step the spec allows:
  Commit(w2): status is {"j1":"done"} in the spec, {"j1":"queued"} in the trace
              commits is {"j1":1} in the spec, {"j1":0} in the trace
```

**Decide which side is wrong.** The lease expired, but nobody else claimed the job, so the token is still current. The spec accepts the commit. The owner-check code rejects it, and the finished work is thrown away.
Is that a bug in the code, or should the spec reject it too? This is a product decision, not a testing decision. Before MBT, it was hidden in an implementation detail. Now it is a visible disagreement between two artifacts.
Never resolve a disagreement by weakening the property or the model until the test passes.

Generation scope matters. With 3 workers and 2 jobs, Hypothesis did not find the owner-check bug in 100 examples. With 2 workers and 1 job, it finds it every time. Keep the generated scope as small as the model's.

### A.11 Package the TLA+ Verification

- Commit the spec, the `.cfg` files and the driver next to the code. Record which function each action stands for, the bounds, and the command that runs the check.
- In CI: run `everystate spec/JobQueue.tla` (fast) and the MBT tests on every PR. Also run `everystate spec/JobQueueUnfenced.tla` and `everystate -config spec/JobQueueNoFence.cfg spec/JobQueue.tla`, and expect exit code 12, so that the "see it fail" evidence keeps working.
- **What a pass covers.** The model check covers the model at the stated bounds. The conformance tests cover the generated runs, on the logged variables only, and with the driver's version of the worker protocol. Model checks and Conformance tests do not cover the database, the network or the real clock. Those need integration tests that log traces through the same `observe` calls (Evaluation II, §3.4).

---

## Part B: Lean: Verified Reference as Test Oracle

### B.0 Tools and source

[Lean 4](https://lean-lang.org/) is a functional programming language and a proof assistant. See [lean.md](lean.md) for what that means, how to install Lean, and how to set up the editor. In short, install it with `elan` (the toolchain manager) and build with `lake`:

```sh
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh    # installs elan, lean, lake
cd mbt-examples/mst/lean && lake build                    # builds the library and the oracle
```

Do not use Mathlib. It is large, and this example does not need it.

Part B follows two assignments of Brown's CSCI 0190, [MST](https://cs.brown.edu/courses/csci0190/2026/mst.html) and [Return to Moravia](https://cs.brown.edu/courses/csci0190/2026/moravia.html):
1. Implement Kruskal's algorithm. To decide whether an edge closes a cycle, use a reachability search instead of union-find.
2. Test it against a "sorta-oracle": a check that the output is a spanning tree with the same weight as a second implementation (Prim's).
3. With an AI assistant, translate the code to Lean, make it terminate, and prove three theorems: the output is **minimum**, **spanning** and a **tree**.

We then take one step further. Once the Lean implementation is proved correct, it becomes a **verified oracle** for implementations in other languages.

Files: [mbt-examples/mst/](mbt-examples/mst/): `lean/`, `ts/`, `py/`.

### B.1 Translate, and Keep the Tests

We start with a very simple implementation of Kruskal's algorithm, implemented in Python or TypeScript according to your preference.

This only implements the basic idea of the algorithm (we do not yet use the union-find optimization which makes the algorithm fast): iterate over the edges of the graph ordered by ascending weight, and keep adding edges to the results as long as the two nodes of the edge are not already connected in the resulting tree.  
We check whether two nodes are connected in a graph by writing a standard breadth-first search algorithm in the method `reach(graph,a,b,frontier,seen)` which tests whether there exists a path from `a` to `b` in `graph` - `frontier` is the list of nodes which are not yet explored, and `seen` is the list of nodes that have already been explored, so that we don't enter into a loop. 

We then ask the agent to transliterate as closely as possible, so that the Lean code is still recognisably yours. Translate the manual tests as well.
This is using Lean as a functional programming language.  We can also code directly in Lean.
In Lean, `#guard` runs a test at compile time. ([KruskalFirst.lean](mbt-examples/mst/lean/Mst/KruskalFirst.lean))

```lean
structure Edge where
  a : String
  b : String
  w : Int
deriving Repr, DecidableEq

abbrev Graph := List Edge

def touches (n : String) (e : Edge) : Bool := e.a == n || e.b == n
def other (n : String) (e : Edge) : String := if e.a == n then e.b else e.a

/-- The neighbours of node `n`, one per edge of `n`. -/
def neighbours (n : String) (g : Graph) : List String := (g.filter (touches n)).map (other n)

/-- Is `target` reachable from a node of `frontier`, using the edges of `g`?
    `seen` holds the nodes already expanded, so that a cycle does not make the search loop forever. -/
partial def reach (g : Graph) (target : String) (frontier : List String) (seen : List String) : Bool :=
  match frontier with
  | [] => false
  | n :: rest =>
    if n == target then true
    else if seen.contains n then reach g target rest seen                 -- (1) already expanded: skip it
    else reach g target (rest ++ neighbours n g) (n :: seen)              -- (2) expand n

def connected (g : Graph) (x y : String) : Bool := reach g y [x] []

/-- Add the edges by increasing weight, skipping an edge whose ends are already connected. -/
def kruskal (g : Graph) : Graph :=
  (sortByWeight g).foldl (fun tree e => if connected tree e.a e.b then tree else tree ++ [e]) []

def triangle : Graph := [⟨"A", "B", 3⟩, ⟨"C", "B", 4⟩, ⟨"C", "A", 5⟩]
#guard weight (kruskal triangle) == 7
#guard kruskal [⟨"A", "B", 3⟩, ⟨"A", "B", 5⟩] == [⟨"A", "B", 3⟩]           -- parallel edges
#guard weight (kruskal [⟨"A", "B", 0⟩, ⟨"B", "C", -2⟩, ⟨"A", "C", -1⟩]) == -3
#guard connected triangle "A" "C"
#guard !connected [⟨"A", "B", 1⟩] "A" "C"
```

This is the usual breadth-first search: `frontier` are the nodes still to visit, 
and `seen` the list of nodes already explored so that a cycle in the graph does not make the search loop forever. 
It compiles, and all the tests pass. (The tests are written using Lean's `#guard` construct.)

But `reach` is marked `partial`, we explain this problem next, and solve it.

### B.2 Prove Termination of the Algorithm

The value of writing the algorithm in Lean is that we can use the definition to prove properties over the algorithm.  
For example, we can attempt to prove that a recursive function always terminates. 
We could also prove the correctness of Kruskal's algorithm by proving that the output it returns is always a tree, 
that it is a spanning tree of the original graph, and that it is a minimal spanning tree.

We note, however, that in this first version of the `reach` function, we labeled it in Lean as a `partial` function.

**Why `partial`?** Lean accepts a recursive function only if it can prove that the function terminates. Without `partial`, Lean rejects `reach`:

```
error: fail to show termination for KruskalFirst.reach
...
Could not find a decreasing measure.
The basic measures relate at each recursive call as follows:
            #1 seen
1) 45:33-57  <    =
2) 46:9-60   ?    ?
#1: frontier
```

The message shows what Lean tried. At call (1), the node is skipped: `frontier` gets smaller (`<`) and `seen` stays the same (`=`). At call (2), the node is expanded: `frontier` loses `n` but gains all its neighbours, `seen` gets longer, and `g` does not change. Nothing that Lean can measure gets smaller.

**Why not leave it `partial`?** `partial def` tells Lean "trust me, it terminates". Lean compiles the function, so `#guard` can run it, but it does not let a proof look inside it. Even the simplest fact about `connected` cannot be proved. Try to prove that `A` and `B` are connected in the graph that has the single edge `A–B`:

```lean
example : connected [⟨"A", "B", 1⟩] "A" "B" = true := by
  simp [connected, reach, neighbours, touches, other]
-- error: unsolved goals  ⊢ reach [{ a := "A", b := "B", w := 1 }] "B" ["A"] [] = true
-- warning: This simp argument is unused: reach
```

How to read this proof:
- `example : P := proof` states a proposition `P` without giving it a name, and proves it. `by` starts a proof written with **tactics**: commands that transform the goal (what is left to prove) step by step, until nothing is left. This process is similar to logic programming (as in Prolog),
with more flexibility in describing how steps of the proof derivation are derived.
The most common tactics to prove theorems are rfl, induction, or simplification.
- The simplest tactic is `rfl` (*reflexivity*: everything is equal to itself). It proves `a = b` when Lean can compute both sides and get the same value, for example `example : 2 + 3 = 5 := by rfl`. It is the proof version of `#guard`. But it fails here, because to prove the proposition about `connected`, we need to use the definition of `reach` and because it is partial, we cannot prove anything based on it.  (Even on a terminating version of `reach` that we will show here, Lean does not unfold a function defined with `termination_by` when it computes inside a proof. Doing so would mean computing with the termination proof itself, which is slow and often gets stuck.)
- `simp [f, g, ...]` (*simplify*) is the tactic to use here. It rewrites the goal with the **equations** of the listed definitions. For example, the equations of `reach` say what `reach` returns for an empty frontier and for a non-empty one. `simp` keeps rewriting until the goal becomes `true = true`.

You can see examples of proving properties in Lean over a simple inductive function in [sumList.lean](./sumList.lean) using different tactics.

On the terminating version of B.2, this `simp` call proves the goal. On the `partial` version, it gets stuck at `reach`, and Lean warns that `reach` was never used. A `partial` function has no equations that a proof can use. To the logic it is an opaque constant: Lean knows its type and nothing else.

The problem spreads. `kruskal` is not marked `partial`, but it calls `connected`, so a proof about `kruskal` gets stuck at the first edge, where it has to know whether `connected` returned `true` or `false`. None of the theorems in B.3 can be proved about this version.

**Why is termination hard to prove here?** The search does terminate, and the argument is this: at call (2), the number of nodes of `g` that are *not* in `seen` goes down by one, because `n` is added to `seen`. But that argument only works if `n` is a node of `g`, so it needs an **invariant**: every node in the frontier is either a node of `g` or the start node. That is a fact about the whole search, not about one call, and stating and proving it is more work than the rest of `reach`.

**Proposed fix: change the code so that the measure is obvious.** Instead of remembering which nodes were expanded, **delete a node's edges from the graph when the node is expanded** (remember, this is a functional program, there are no side-effects, deleting edges from a graph means constructing a new graph without these edges):

| | First version (B.1) | Terminating version |
|---|---|---|
| Arguments | `g`, `frontier`, `seen` | `g`, `frontier` |
| Expanding `n` | add `n` to `seen`, keep `g` | remove the edges of `n` from `g` |
| A node met a second time | skipped, because it is in `seen` | expanded again, but it has no edges left, so it adds no neighbours |
| What gets smaller | not visible to Lean | `g.length + frontier.length` |

This makes the `seen` list unnecessary. When `n` is expanded, its edges move from the graph to the frontier: the graph loses `k` edges, and the frontier gains `k` neighbours, one per edge, and loses `n`. So `g.length + frontier.length` goes down by exactly one at every call:

```lean
/-- The graph without the edges of node `n`. -/
def dropNode (n : String) (g : Graph) : Graph := g.filter (fun e => !touches n e)

/-- The neighbours of node `n`, one per edge of `n`. -/
def neighbours (n : String) (g : Graph) : List String := (g.filter (touches n)).map (other n)

/-- This is a proof of the theorem: Number of edges in (dropNode n g) and (neighbours n g) 
    is the same as the number of edges in g -/
theorem dropNode_neighbours_length (n : String) (g : Graph) :
    (dropNode n g).length + (neighbours n g).length = g.length := by
  induction g with
  | nil => rfl
  | cons e es ih =>
    simp only [dropNode, neighbours, List.length_map] at *
    cases h : touches n e <;> simp [h] <;> omega

/-- This is the new version of reach with parameters target, graph, frontier (without seen) 
    On this version, we can prove termination (and remove the "partial") -/
def reach (target : String) : Graph → List String → Bool
  | _, [] => false
  | g, n :: rest =>
    if n == target then true
    else reach target (dropNode n g) (rest ++ neighbours n g)
termination_by g frontier => g.length + frontier.length
decreasing_by
  have := dropNode_neighbours_length n g
  simp only [List.length_append, List.length_cons]
  omega

def connected (g : Graph) (x y : String) : Bool := reach y g [x]
```

`termination_by` explains how Lean what objects should be measured to verify that they decrease at each recursion. 
`decreasing_by` proves that the measure goes down at the recursive call: the lemma gives the count, and `omega` (a decision procedure for linear arithmetic) is necessary to work out the integer arithmetic comparisons.

It helps to keep `dropNode` and `neighbours` as separate functions. If the `filter` calls are merged directly inside `reach`, Lean rewrites them while it builds the termination proof, and the lemma no longer matches the goal.

Re-run the `#guard` tests after this change: [Kruskal.lean](mbt-examples/mst/lean/Mst/Kruskal.lean) has the same tests as [KruskalFirst.lean](mbt-examples/mst/lean/Mst/KruskalFirst.lean). The refactoring was done to make the proof possible, and the tests check that it did not change the behaviour. Both files are kept in the repository, so that you can compare the two versions.

#### B.2.1 Proof Explanation

Let us look at the details of the proof as written in Lean.
A proof is built by recursively decomposing a goal (prove the a proposition is true) into sub-goals.  There are different ways to decompose goals and different ways to prove that a sub-goal is true.  These ways are called **tactics**.

Let's go over the tactics used to prove this theorem:

```lean
theorem dropNode_neighbours_length (n : String) (g : Graph) :
    (dropNode n g).length + (neighbours n g).length = g.length := by
  induction g with
  | nil => rfl
  | cons e es ih =>
    simp only [dropNode, neighbours, List.length_map] at *
    cases h : touches n e <;> simp [h] <;> omega
```

##### `induction g` creates two goals. 
The `nil` goal is the empty graph. The `cons e es` goal is a graph `e :: es`, and `ih` is the theorem already proved for `es`.  This induction decomposition is based on the type definition of the `Graph` datatype which is defined as an algebraic data type - Graph is a union of two disjoint sub-types, nil (empty list of edges) and (cons e es) - a pair of an edge and a list of edges.

##### `rfl`: proof by computation

`rfl` (reflexivity) proves `a = b` when Lean can evaluate both sides and get the same value. In the `nil` case the goal is:

```
(dropNode n []).length + (neighbours n []).length = [].length
```

`dropNode` and `neighbours` are plain definitions with no recursion, so Lean can expand them. Filtering `[]` gives `[]`, and mapping over `[]` gives `[]`. Both sides reduce to `0`, so `0 + 0 = 0` holds by computation. You don't need to name any lemma.

##### `simp only [dropNode, neighbours, List.length_map] at *`

- **`simp`** rewrites the goal with equations until nothing more applies.
- **`only [...]`** limits it to the listed rules and leaves out Lean's default lemmas. Here the rules are:
  - `dropNode` and `neighbours`: replace each name with its definition (`g.filter ...`).
  - `List.length_map`: `(l.map f).length = l.length`. This removes the `map (other n)` from `neighbours`, because only the length matters.
- **`at *`** rewrites every hypothesis as well as the goal. 

After this step, the state of the proof is:

```
ih : (List.filter (fun e => !touches n e) es).length + (List.filter (touches n) es).length = es.length
⊢  (List.filter (fun e => !touches n e) (e :: es)).length + (List.filter (touches n) (e :: es)).length = (e :: es).length
```

If you wrote only `at ⊢` (the goal alone), `ih` would still mention `dropNode` and `neighbours`. `omega` would then see different terms in `ih` and in the goal and fail.

##### `cases h : touches n e`: case split on a Boolean

`touches n e` is a `Bool`, so `cases` splits the proof into its two possible values, `false` and `true`. The `h :` part names the equation and keeps it as a hypothesis:

```
case cons.false   h : touches n e = false
case cons.true    h : touches n e = true
```

Without `h :`, the two cases would not record which value `touches n e` has. The next step needs that fact to resolve the `if` inside `filter`.

##### `simp [h]`: simplify, using `h` as an extra rule

Square brackets after plain `simp` add rules to its default set; they don't replace it. `simp` already knows `List.filter_cons`:

```
filter p (a :: l) = if p a then a :: filter p l else filter p l
```

With `h`, `simp` can decide `touches n e`, so the `if` reduces. `List.length_cons` then turns the length of `a :: l` into `length l + 1`. The goals become:

```
false:  (filter (!touches n) es).length + 1 + (filter (touches n) es).length     = es.length + 1
true:   (filter (!touches n) es).length + ((filter (touches n) es).length + 1)   = es.length + 1
```

In the `false` case, `e` is kept by `dropNode`. In the `true` case, it goes to `neighbours`.

##### `<;>`: run the next tactic on every resulting goal

`t₁ <;> t₂` runs `t₁`, then runs `t₂` on **each** goal that `t₁` produced. So the line

```lean
cases h : touches n e <;> simp [h] <;> omega
```

means: split into two goals, run `simp [h]` on both, then run `omega` on whatever goals remain. It does the same as this longer version:

```lean
cases h : touches n e
· simp [h]; omega
· simp [h]; omega
```

This works because both branches call the hypothesis `h`, even though it says `= false` in one branch and `= true` in the other.

##### `omega`: the final step

`omega` decides linear arithmetic over `Nat` and `Int`. It treats the two filter lengths as unknowns, `a` and `b`. From `ih : a + b = L` it proves `a + 1 + b = L + 1` and `a + (b + 1) = L + 1`.


### B.3 Formulate Theorems, and Check Statements

This is the step that cannot be delegated to agents.  
We need to formulate precisely what statements we want to prove to verify that the implementation of the algorithm is correct.
This is done in [Spec.lean](mbt-examples/mst/lean/Mst/Spec.lean).

```lean
/-- `x` and `y` are joined by a path of edges of `g`. Edges can be used in both directions. -/
inductive Joined (g : Graph) : String → String → Prop
  | refl (x : String) : Joined g x x
  | fwd {z : String} (e : Edge) : e ∈ g → Joined g e.b z → Joined g e.a z
  | bwd {z : String} (e : Edge) : e ∈ g → Joined g e.a z → Joined g e.b z

def Connected (g : Graph) : Prop := ∀ x ∈ nodes g, ∀ y ∈ nodes g, Joined g x y
def Spans (t g : Graph) : Prop := ∀ x ∈ nodes g, ∀ y ∈ nodes g, Joined t x y
def IsTree (t : Graph) : Prop := Connected t ∧ (t = [] ∨ t.length + 1 = (nodes t).length)
def IsSpanningTree (t g : Graph) : Prop := (∀ e ∈ t, e ∈ g) ∧ Spans t g ∧ IsTree t

theorem connected_iff_joined (g : Graph) (x y : String) :
    connected g x y = true ↔ Joined g x y
theorem kruskal_subgraph (g : Graph) : ∀ e ∈ kruskal g, e ∈ g
theorem kruskal_spanning (g : Graph) (h : Connected g) : Spans (kruskal g) g
theorem kruskal_tree (g : Graph) (h : Connected g) : IsTree (kruskal g)
theorem kruskal_minimum (g : Graph) (h : Connected g) (t : Graph) (ht : IsSpanningTree t g) :
    weight (kruskal g) ≤ weight t
```

#### Reading the Theorems

`Prop` is the type of logical statements. 
The key idea in Lean, is that **a proof of a statement is a value of that statement's type**. 
`inductive Joined` uses this to define "x and y are joined by a path in g" as a statement with exactly three ways to prove it.

##### `Prop` Definition

`Prop` is the type whose elements are propositions:

```lean
2 + 2 = 4          : Prop
"A" ∈ ["A", "B"]   : Prop
Joined g "A" "C"   : Prop
```

Each proposition is itself a type, and its values are its proofs.
Note: this may be a new concept not discussed in traditional programming languages, 
Prop is a type whose values are types.

| Programming | Logic |
|---|---|
| a type `T` | a proposition `P : Prop` |
| a value `t : T` | a proof `p : P` |
| a function `A → B` | an implication: turns a proof of A into a proof of B |

This correspondence is called **Curry–Howard**. 
A proposition is true when you can build a value of its type. 
A false proposition, such as `Joined [] "A" "B"`, is an empty type: no value of that type exists. 
Checking a proof is performed using type checking.

Three properties set `Prop` apart from ordinary types:

1. **Proofs carry no data at runtime.** Lean treats any two proofs of the same proposition as equal (*proof irrelevance*). The compiler removes proofs.
2. **`Prop` is not `Bool`.** A `Bool` is a value you compute, with `#eval connected g x y`. A `Prop` is a statement you prove, and Lean cannot in general decide whether it holds. You cannot `#eval` a `Joined`.
3. **The two are linked by a theorem.** `connected` is the fast, computable check. `Joined` is the clear definition of what "connected" should mean. `connected_iff_joined` proves that the two agree:

   ```lean
   theorem connected_iff_joined (g : Graph) (x y : String) :
       connected g x y = true ↔ Joined g x y
   ```

##### Reading `inductive Joined`

```lean
inductive Joined (g : Graph) : String → String → Prop
```

`inductive` defines a new type by listing its **constructors**: the only ways to build a value of it. You already know the idea from data types; `List` has exactly two constructors, `[]` and `::`. Here the "values" are proofs, so the constructors are the only ways to prove `Joined`.

The colon separates the input parameters which are used in all constructors:

- `(g : Graph)` comes before the colon. It is a **parameter**, the same in every constructor.
- `String → String → Prop` comes after the colon. The two strings are **indices**, and they may differ between constructors.

So `Joined` itself has type `Graph → String → String → Prop`. For each graph and two nodes, it gives a proposition: "x is joined to y in g".

##### The constructors are inference rules

Read each constructor as a rule: from the facts before the last arrow, conclude the proposition after it.

```lean
| refl (x : String) : Joined g x x
```
Every node is joined to itself. This is a path of length 0.

```lean
| fwd {z : String} (e : Edge) : e ∈ g → Joined g e.b z → Joined g e.a z
```
If `e` is an edge of `g`, and `e.b` is joined to `z`, then `e.a` is joined to `z`. In other words, take edge `e` forward from `a` to `b`, then continue the path to `z`.

```lean
| bwd {z : String} (e : Edge) : e ∈ g → Joined g e.a z → Joined g e.b z
```
The same rule with the edge taken backward, from `b` to `a`. Together `fwd` and `bwd` make the graph undirected.

`{z : String}` is an **implicit argument**. Lean works out `z` from the expected type, so you never write it.

##### A proof is a path

Because the constructors are the only rules, a proof of `Joined g x y` is a list of edges from `x` to `y`, each with a proof that the edge belongs to `g`:

```lean
def ab : Edge := ⟨"A", "B", 1⟩
def bc : Edge := ⟨"B", "C", 2⟩

-- A → B → C
example : Joined [ab, bc] "A" "C" :=
  Joined.fwd ab (by simp)          -- edge ab is in the graph; go A → B
    (Joined.fwd bc (by simp)       -- edge bc is in the graph; go B → C
      (Joined.refl "C"))           -- arrived

-- B → A, using ab backward
example : Joined [ab] "B" "A" :=
  Joined.bwd ab (by simp) (Joined.refl "A")
```

`(by simp)` proves the `e ∈ g` premise of each step.

Being inductive also means **nothing else is a proof**. No rule builds `Joined g x y` for two nodes that have no path between them. This is what makes it possible to prove the hard direction of `connected_iff_joined`: you do induction on the proof itself. There is one case per constructor, as with induction on a list.

Questions to ask about each statement:
- **Is the spec independent of the code?** Paths are defined by an inductive relation (`Joined`), not with the implementation's `reach`. A spec that reuses the code being verified can only confirm that the code agrees with itself. `connected_iff_joined` is the bridge: it proves that the executable `connected` decides `Joined`.
- **Are the hypotheses the right ones?** `kruskal_spanning` needs `Connected g`. Without it, the statement is false for a disconnected graph, and the agent will get stuck, or worse, add a hypothesis that makes the theorem trivially true. Read every hypothesis the agent adds. A hypothesis that can never hold (for example `g.length < 0`) proves anything.
- **Do the edge cases match the problem statement?** A graph with no edges has no nodes, and its tree is `[]`. Is that why `IsTree` has the `t = [] ∨` case? Parallel edges and negative weights are allowed. Does any definition quietly exclude them?
- **Does "tree" really mean tree?** The definition uses the fact that a connected graph with |V| − 1 edges has no cycle. Is that true for your notion of `nodes`?

### B.4 Prove: let the Agent Work, let Lean Check

Prompt the agent along these lines: *"Prove the theorems in Spec.lean. Do not change any definition or theorem statement. Do not add hypotheses. Do not use Mathlib. If a statement looks false, stop and show me a counterexample."*
The gate is mechanical: `make` builds the project and fails while any `sorry` (an unfinished proof) is left ([Makefile](mbt-examples/mst/lean/Makefile)).
You do not need to understand the proofs. Lean checks them. You do need to understand the statements, and you need to check that the agent did not change them. Diff `Spec.lean` against the version you reviewed.

`kruskal_minimum` is the hard one: it needs the classic *exchange argument*. 
If the agent struggles, ask it for helper lemmas first, for example "adding an edge between two unconnected nodes keeps a forest a forest".

### B.5 Build an Oracle on the Proved Implementation

Testing that a spanning tree is a minimal spanning tree is complex - because we must compare the weight of the candidate with all possible spanning trees,
and there can be an exponential number of such trees given an input graph.  There can also be multiple minimal spanning trees that tie.

In such cases, it is possible to use an **Oracle testing strategy**: we compare weights against a second implementation, 
and if both implementations have the same bug, the comparison cannot see it (a *correlated error*).
A proved implementation removes that weakness. **`t` is a minimum spanning tree of `g` if and only if `t` is a spanning tree of `g` and `weight t = weight (kruskal g)`**, because `kruskal_minimum` proves that no spanning tree weighs less. ([Oracle.lean](mbt-examples/mst/lean/Mst/Oracle.lean))

```lean
def checkMst (g t : Graph) : Except String Unit := do
  unless t.all (fun e => g.any (sameEdge e)) do
    throw "the candidate uses an edge that is not in the graph"
  match nodes g with
  | [] => unless t.isEmpty do throw "the graph has no nodes, the candidate has edges"
  | x :: xs =>
    unless (x :: xs).all (connected t x) do throw "the candidate does not span the graph"
    unless t.length + 1 == (x :: xs).length do
      throw s!"a spanning tree has {xs.length} edges, the candidate has {t.length}"
  unless weight t == weight (kruskal g) do
    throw s!"the candidate weighs {weight t}, a minimum spanning tree weighs {weight (kruskal g)}"
```

`lake build` produces an executable, `.lake/build/bin/mst-oracle`. It reads a graph and a candidate tree on stdin, one edge `a b w` per line with a `---` line between the two, and prints `{"ok": true}` or the reason for rejecting the candidate.
Because it compares weights rather than trees, it accepts *any* correct answer. That matters, because a graph can have several minimum spanning trees.

### B.6 Port to TypeScript or Python

The ports are close transliterations of the Lean code, in functional style. 
([kruskal.ts](mbt-examples/mst/ts/src/kruskal.ts), 
 [kruskal.py](mbt-examples/mst/py/mst/kruskal.py))

```ts
// Purpose: is target reachable from a node of the frontier, using the edges of g?
//          When a node leaves the frontier, its edges leave the graph (this is why it terminates).
export const reach = (target: string, g: Graph, frontier: List<string>): boolean =>
    isNonEmptyList<string>(frontier) ? reachFrom(target, g, first(frontier), rest(frontier)) :
    false;

const reachFrom = (target: string, g: Graph, n: string, frontier: List<string>): boolean =>
    n === target ||
    reach(target,
          filter((e: Edge) => !touches(n, e), g),
          concat(frontier, map((e: Edge) => other(n, e), filter((e: Edge) => touches(n, e), g))));

export const kruskal = (g: Graph): Graph =>
    reduce((tree: Graph, e: Edge) => connected(tree, e.a, e.b) ? tree : append(e, tree),
           [],
           sortByWeight(g));
```

```python
def reach(target: str, g: Graph, frontier: tuple[str, ...]) -> bool:
    match frontier:
        case ():
            return False
        case (n, *rest):
            return n == target or reach(
                target,
                tuple(e for e in g if not touches(n, e)),
                (*rest, *(other(n, e) for e in g if touches(n, e))))


def kruskal(g: Graph) -> Graph:
    return reduce(lambda tree, e: tree if connected(tree, e.a, e.b) else (*tree, e),
                  sort_by_weight(g), ())
```

The proofs cover the Lean code, not the ports. 
The ports have to be **tested** against what was proved.

### B.7 Port the Theorems as Properties, and Test against the Oracle

Each theorem statement becomes a property test. The generator produces only graphs that satisfy the theorems' hypotheses: connected, with no self-loops, and with parallel edges and zero or negative weights allowed, as the MST assignment requires. ([graphs.py](mbt-examples/mst/py/tests/graphs.py), [graphs.ts](mbt-examples/mst/ts/test/graphs.ts))

| Lean theorem | Property test | Oracle |
|---|---|---|
| `kruskal_subgraph` | every output edge is in the input | `is_subgraph` |
| `kruskal_spanning` | the output connects every node of the input | `spans` |
| `kruskal_tree` | the output is connected and has \|V\| − 1 edges | `is_tree` |
| `kruskal_minimum` (graphs of up to 6 nodes) | weight = minimum over all sets of \|V\| − 1 edges | brute force: an independent small-scope model |
| `kruskal_minimum` (graphs of up to 20 nodes) | `mst-oracle` accepts the output | **the verified oracle** |

```python
@pytest.mark.skipif(LEAN_ORACLE is None, reason="set MST_ORACLE to the built Lean oracle")
@settings(max_examples=300, deadline=None)
@given(connected_graphs(max_nodes=20, max_extra=30))
def test_minimum_verified_oracle(g):                   # kruskal_minimum, against the verified oracle
    ok, report = lean_oracle(g, kruskal(g))
    assert ok, report
```

```sh
cd mst/lean && lake build && export MST_ORACLE=$PWD/.lake/build/bin/mst-oracle
cd ../py && uv run pytest                 # or: cd ../ts && npm test
```

The first three properties reuse the port's own `connected`, so a bug in the port's `connected` could make `kruskal` and the checks wrong in the same way. 
The Lean oracle runs its own, proved `connected`, so it is not exposed to that correlated error.

### B.8 See the Tests Fail: Plant Bugs

Results in Python (Hypothesis). TypeScript (fast-check) catches the same bugs.

| Bug planted in `kruskal.py` | 5 example tests | Property tests that fail |
|---|---|---|
| Sort by decreasing weight (a *maximum* spanning tree) | 3 fail | minimum |
| `other(n, e)` always returns `e.b` (edges become one-way) | 2 fail | spanning, tree, minimum |
| Add an edge with weight ≤ 0 even when its ends are already connected | **all pass** | tree, minimum |

The third bug creates a cycle whenever there are non-positive weights. The examples include zero and negative weights, and they still miss it. fast-check shrinks the failure to two parallel edges of weight 0: `[B–A 0, B–A 0]`.

---

## Choosing between TLA+ and Lean for MBT

| Your component | Model | Tool |
|---|---|---|
| Steps that interleave: retries, leases, locks, queues, caches, protocols | State machine of the design | TLA+ with everystate: model check, then `conform` and `-simulate` |
| A pure function with a precise specification: algorithms, parsers, data transformations | Reference implementation and theorems | Lean: prove once, then use as the oracle for every port and optimisation |
| A pure function where proof is too expensive | Executable properties | Property-based testing (Evaluation II, §2.2), with a brute-force oracle at small scope |

In both cases, the steps follow the same pattern:
1. State the promise or the theorem.
2. Build the model.
3. Have it checked mechanically.
4. **See it fail.**
5. Generate tests from it.
6. **Plant bugs** to confirm that the tests can fail.
7. For each disagreement, determine whether the code is wrong, or the model is.

The AI agent can do most of the writing. 
You must formulate the claim statements, and the decisions about disagreements.

## Exercises

1. **Liveness.** `CommittedAtMostOnce` is a **safety** property: *nothing bad ever happens*. A queue that never runs any job satisfies it. This exercise adds a **liveness** property: *something good eventually happens*, here "every job is eventually done".

   **Background: temporal operators.** An invariant is checked one state at a time. A liveness property is about a whole **behaviour**, the infinite sequence of states that `Spec` allows. TLA+ uses two temporal operators:
   - `[]P` (*always P*): `P` is true in every state of the behaviour. (For example, an invariant `Inv` in the `.cfg` file means `[]Inv`).
   - `<>P` (*eventually P*): `P` is true in some state of the behaviour.

   A behaviour that stops is still infinite: `[][Next]_vars` allows *stuttering* steps, which change no variable, so a behaviour can stutter forever. Stuttering never breaks a safety property, but it can break a liveness property: a system that stops doing anything is allowed by `Spec`. **Fairness** assumptions rule this out. `WF_vars(A)` (*weak fairness* of action `A`) says: if `A` stays enabled forever, then `A` eventually happens. The `.cfg` file lists temporal properties under `PROPERTIES` rather than `INVARIANTS`. A violation exits with code 13, and its counterexample ends either in `Stuttering` or in a loop back to an earlier state.

   a. Add to `JobQueue.tla`:

      ```tla
      AllDone  == <>(\A j \in Jobs : status[j] = "done")
      FairSpec == Spec /\ WF_vars(Next)
      ```

      Write `JobQueueLive.cfg`: copy `JobQueue.cfg`, keep `SPECIFICATION Spec`, and replace the `INVARIANTS` line with `PROPERTIES AllDone`. Run `everystate -config spec/JobQueueLive.cfg spec/JobQueue.tla`. Read the counterexample: which step does the system never take? Retell it in the code's words, as in A.4.

   b. Change the configuration to `SPECIFICATION FairSpec` and run again. The property still fails. Read the new counterexample. Is it a bug in the design, a side effect of the bound `MaxClaims = 3`, or an assumption about the environment (leases can *always* expire)? What would the same behaviour look like in a deployed system with no bound on claims?

   c. A realistic assumption is that workers are not slow forever: eventually some worker finishes within its lease. One way to model it is that the *last* lease allowed by the bound never expires. Add the guard `token[j] < MaxClaims` to `Expire`. Predict the result with `Spec` and with `FairSpec`, then run both. Why should this guard be added only for the liveness check, and not to the spec used for the safety check of A.5? (Hint: what does the guard do to the set of behaviours that the invariants are checked on?)

   d. `WF_vars(Next)` is a coarse assumption: *the system as a whole* keeps taking steps. Replace it with per-action fairness, which names who must not stop:

      ```tla
      WorkerFair == Spec /\ \A w \in Workers : WF_vars(Check(w)) /\ WF_vars(Commit(w))
      QueueFair  == WorkerFair /\ \A j \in Jobs : WF_vars(\E w \in Workers : Claim(w, j))
      ```

      Which of the two is enough for `AllDone`? Explain the counterexample of the other one. For each fairness assumption, say what it requires from the real system (workers, the queue's dispatcher), and whether you would believe it in production.

   e. Run the liveness check of (c), with `FairSpec` and the guard on `Expire`, but now with `Fenced = FALSE`. Does `AllDone` hold? Why does that not contradict A.4? What does this tell you about checking safety and liveness properties separately?

   f. With `Jobs = {j1, j2}`, compare `AllDone` with `EachDone == \A j \in Jobs : <>(status[j] = "done")`. Do they mean the same thing? Would they still mean the same thing if a finished job could be re-queued?
2. **Retries.** A worker's commit request can time out on the client side even though the queue processed it. Model a commit retry. Does fencing still give at-most-once? Extend the driver and the trace, and check the implementation.
3. **Union-find.** Implement Kruskal with union-find in Lean and prove that it returns a tree of the same weight as the reachability version. Then use *both* Lean implementations to test a union-find port in TypeScript.
4. **Prim.** Port Prim's algorithm to Python. Which of the tests in B.7 apply to it unchanged, and why can't the example tests compare its output tree with Kruskal's?
5. **Fencing or a commit-once guard?** (Based on a question Nikko asked in class.) A.5 fixes the TOCTOU bug with a fencing token. A simpler fix is possible: the queue already stores `commits[j]`, so it could reject any commit once a result exists:

   ```sql
   UPDATE jobs SET status = 'done', owner = NULL, commits = commits + 1
   WHERE id = :j AND commits = 0     -- 0 rows updated: a result was already committed
   ```

   - Write this design as a third variant of `JobQueue.tla`, and run the model checker with the invariants of A.5. Does it keep the promise of A.1?
   - Replay the trace of A.4 on both designs. Which worker's result is committed in each one? What does a lease guarantee to the worker holding it in each design?
   - List the differences between the two designs that matter in a real system. Think about jobs that write more than once before they commit, jobs that may legitimately run again, and commit requests that are retried (Exercise 2). Is one design strictly better, or does each protect against something the other does not?
   - If both designs pass the same model check, the promise is weaker than what we mean by a "lease". Refine it: state one or more new properties (invariants, or action properties of the form `[][A]_vars`) that the model checker accepts for one design and rejects for the other, with a counterexample trace for each property. Then decide which of the new properties you actually want, and check that it does not also reject the behaviour that A.10 deliberately allows.
   - Carry the refined promise over to the implementation: would the A.8 and A.9 tests detect a queue that implements the wrong design? If not, what must the driver log?

## Readings

- everystate: [README](https://github.com/mattzcarey/everystate) and the [formal-verification skill](https://github.com/mattzcarey/everystate/blob/main/skills/formal-verification/SKILL.md)
- Brown CSCI 0190: [MST](https://cs.brown.edu/courses/csci0190/2026/mst.html) and [Return to Moravia](https://cs.brown.edu/courses/csci0190/2026/moravia.html)
- Martin Kleppmann, [How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html) (2016): the fencing-token argument used in Part A
- Leslie Lamport, [Specifying Systems](https://lamport.azurewebsites.net/tla/book.html) (TLA+)
- [Functional Programming in Lean](https://lean-lang.org/functional_programming_in_lean/) and [Theorem Proving in Lean 4](https://lean-lang.org/theorem_proving_in_lean4/)
- [TLAPS-Bench: Formally Proving Correctness of Real-World System Specifications with TLA+ Proof System](https://arxiv.org/abs/2611.02849) (2 Nov 2026) TLAPS-Bench contains 265 proof targets (each encodes a property to prove) from 95 TLA+ specifications of real-world systems. TLAPS-Bench provides a proof harness that supports iterative proof development atop the TLA+ Proof System (TLAPS), where agents are equipped with proof tools and libraries, with safeguards against reward hacking. 
