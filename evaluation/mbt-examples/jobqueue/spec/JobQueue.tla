---- MODULE JobQueue ----
\* A job queue with leases.
\* A worker claims a job and receives a lease, numbered by a token.
\* A lease can expire at any moment (the worker is slow, paused, or cut off),
\* and the job then goes back to the queue, where another worker can claim it.
\* A worker finishes in two steps: it checks that its lease is still valid,
\* then it commits its result.
\* Promise: the result of each job is committed at most once.
EXTENDS Naturals

CONSTANTS
  Workers,     \* model values, e.g. {w1, w2}
  Jobs,        \* model values, e.g. {j1}
  None,        \* model value: no worker / no job
  Fenced,      \* TRUE: commit() is accepted only with the job's current token
  MaxClaims    \* bound on how many times one job can be claimed

VARIABLES
  status,      \* queue:  [Jobs -> {"queued", "leased", "done"}]
  owner,       \* queue:  [Jobs -> Workers \cup {None}]
  token,       \* queue:  [Jobs -> Nat], number of the job's latest lease
  commits,     \* queue:  [Jobs -> Nat], how many results were committed
  pc,          \* worker: [Workers -> {"idle", "working", "checked"}]
  holds,       \* worker: [Workers -> Jobs \cup {None}], the job it believes it holds
  held         \* worker: [Workers -> Nat], the token of that lease

vars == <<status, owner, token, commits, pc, holds, held>>

Init ==
  /\ status  = [j \in Jobs |-> "queued"]
  /\ owner   = [j \in Jobs |-> None]
  /\ token   = [j \in Jobs |-> 0]
  /\ commits = [j \in Jobs |-> 0]
  /\ pc      = [w \in Workers |-> "idle"]
  /\ holds   = [w \in Workers |-> None]
  /\ held    = [w \in Workers |-> 0]

\* queue.claim(w, j)
Claim(w, j) ==
  /\ pc[w] = "idle" /\ status[j] = "queued" /\ token[j] < MaxClaims
  /\ status' = [status EXCEPT ![j] = "leased"]
  /\ owner'  = [owner  EXCEPT ![j] = w]
  /\ token'  = [token  EXCEPT ![j] = @ + 1]
  /\ pc'     = [pc     EXCEPT ![w] = "working"]
  /\ holds'  = [holds  EXCEPT ![w] = j]
  /\ held'   = [held   EXCEPT ![w] = token[j] + 1]
  /\ UNCHANGED commits

\* queue.expire(j): the lease timed out. The worker is not told.
Expire(j) ==
  /\ status[j] = "leased"
  /\ status' = [status EXCEPT ![j] = "queued"]
  /\ owner'  = [owner  EXCEPT ![j] = None]
  /\ UNCHANGED <<token, commits, pc, holds, held>>

\* worker: queue.check(lease). If the lease is gone, the worker gives up.
Check(w) ==
  LET j == holds[w] IN
  /\ pc[w] = "working"
  /\ IF status[j] = "leased" /\ owner[j] = w
       THEN pc' = [pc EXCEPT ![w] = "checked"] /\ UNCHANGED <<holds, held>>
       ELSE pc' = [pc EXCEPT ![w] = "idle"] /\ holds' = [holds EXCEPT ![w] = None]
            /\ held' = [held EXCEPT ![w] = 0]
  /\ UNCHANGED <<status, owner, token, commits>>

\* worker: queue.commit(lease, result). Time may pass between Check and Commit.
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

Next ==
  \/ \E w \in Workers, j \in Jobs : Claim(w, j)
  \/ \E j \in Jobs : Expire(j)
  \/ \E w \in Workers : Check(w) \/ Commit(w)

Spec == Init /\ [][Next]_vars

TypeOK ==
  /\ status  \in [Jobs -> {"queued", "leased", "done"}]
  /\ owner   \in [Jobs -> Workers \cup {None}]
  /\ token   \in [Jobs -> 0..MaxClaims]
  /\ commits \in [Jobs -> Nat]
  /\ pc      \in [Workers -> {"idle", "working", "checked"}]
  /\ holds   \in [Workers -> Jobs \cup {None}]
  /\ held    \in [Workers -> 0..MaxClaims]

CommittedAtMostOnce == \A j \in Jobs : commits[j] <= 1
DoneIffCommitted    == \A j \in Jobs : (status[j] = "done") <=> (commits[j] = 1)
====
