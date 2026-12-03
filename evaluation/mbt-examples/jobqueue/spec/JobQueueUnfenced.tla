---- MODULE JobQueueUnfenced ----
\* First design of the job queue with leases: no fencing tokens.
\* This is the step-by-step version presented in mbt.md, A.2.
\* It violates CommittedAtMostOnce; JobQueue.tla is the fixed design.
\*
\* The queue keeps one row per job in a database:
\*   jobs(id, status, owner, commits)
\* Each worker keeps its own progress in memory.
EXTENDS Naturals

CONSTANTS
  Workers,     \* model values, e.g. {w1, w2}
  Jobs,        \* model values, e.g. {j1}
  None         \* model value: no worker / no job

VARIABLES
  status,      \* queue:  [Jobs -> {"queued", "leased", "done"}]
  owner,       \* queue:  [Jobs -> Workers \cup {None}], who holds the lease
  commits,     \* queue:  [Jobs -> Nat], how many results were committed
  pc,          \* worker: [Workers -> {"idle", "working", "checked"}]
  holds        \* worker: [Workers -> Jobs \cup {None}], the job it believes it holds

vars == <<status, owner, commits, pc, holds>>

Init ==
  /\ status  = [j \in Jobs |-> "queued"]
  /\ owner   = [j \in Jobs |-> None]
  /\ commits = [j \in Jobs |-> 0]
  /\ pc      = [w \in Workers |-> "idle"]
  /\ holds   = [w \in Workers |-> None]

\* queue.claim(w, j)
\* UPDATE jobs SET status = 'leased', owner = :w WHERE id = :j AND status = 'queued'
Claim(w, j) ==
  /\ pc[w] = "idle"
  /\ status[j] = "queued"
  /\ status' = [status EXCEPT ![j] = "leased"]
  /\ owner'  = [owner  EXCEPT ![j] = w]
  /\ pc'     = [pc     EXCEPT ![w] = "working"]
  /\ holds'  = [holds  EXCEPT ![w] = j]
  /\ UNCHANGED commits

\* queue.expire(j): the lease timed out. The worker is not told.
\* UPDATE jobs SET status = 'queued', owner = NULL WHERE id = :j AND status = 'leased'
Expire(j) ==
  /\ status[j] = "leased"
  /\ status' = [status EXCEPT ![j] = "queued"]
  /\ owner'  = [owner  EXCEPT ![j] = None]
  /\ UNCHANGED <<commits, pc, holds>>

\* worker: queue.check(w, j). If the lease is gone, the worker gives up.
\* SELECT status, owner FROM jobs WHERE id = :j
Check(w) ==
  LET j == holds[w] IN
  /\ pc[w] = "working"
  /\ IF status[j] = "leased" /\ owner[j] = w
       THEN pc' = [pc EXCEPT ![w] = "checked"] /\ UNCHANGED holds
       ELSE pc' = [pc EXCEPT ![w] = "idle"] /\ holds' = [holds EXCEPT ![w] = None]
  /\ UNCHANGED <<status, owner, commits>>

\* worker: queue.commit(w, j, result). Time may pass between Check and Commit.
\* UPDATE jobs SET status = 'done', owner = NULL, commits = commits + 1 WHERE id = :j
Commit(w) ==
  LET j == holds[w] IN
  /\ pc[w] = "checked"
  /\ status'  = [status  EXCEPT ![j] = "done"]
  /\ owner'   = [owner   EXCEPT ![j] = None]
  /\ commits' = [commits EXCEPT ![j] = @ + 1]
  /\ pc'      = [pc      EXCEPT ![w] = "idle"]
  /\ holds'   = [holds   EXCEPT ![w] = None]

Next ==
  \/ \E w \in Workers, j \in Jobs : Claim(w, j)
  \/ \E j \in Jobs : Expire(j)
  \/ \E w \in Workers : Check(w) \/ Commit(w)

Spec == Init /\ [][Next]_vars

TypeOK ==
  /\ status  \in [Jobs -> {"queued", "leased", "done"}]
  /\ owner   \in [Jobs -> Workers \cup {None}]
  /\ commits \in [Jobs -> Nat]
  /\ pc      \in [Workers -> {"idle", "working", "checked"}]
  /\ holds   \in [Workers -> Jobs \cup {None}]

CommittedAtMostOnce == \A j \in Jobs : commits[j] <= 1
====
