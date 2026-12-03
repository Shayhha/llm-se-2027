"""A job queue with leases and fencing tokens.

Model: ../spec/JobQueue.tla (each public operation is one action of the spec).
All values are immutable; every operation returns a new queue.
"""
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from jobqueue.result import Failure, Ok, Result, bind

type Status = Literal["queued", "leased", "done"]

NO_OWNER = "None"  # the model value None of the spec


@dataclass(frozen=True)
class Job:
    status: Status
    owner: str
    token: int
    commits: int


@dataclass(frozen=True)
class Queue:
    jobs: Mapping[str, Job]


@dataclass(frozen=True)
class Lease:
    worker: str
    job: str
    token: int


@dataclass(frozen=True)
class Claimed:
    queue: Queue
    lease: Lease


def make_empty_queue(job_ids: list[str]) -> Queue:
    return Queue({j: Job("queued", NO_OWNER, 0, 0) for j in job_ids})


def _get_job(q: Queue, j: str) -> Result[Job]:
    return Ok(q.jobs[j]) if j in q.jobs else Failure(f"Unknown job {j}")


def _set_job(q: Queue, j: str, job: Job) -> Queue:
    return Queue({**q.jobs, j: job})


def claim(q: Queue, worker: str, j: str) -> Result[Claimed]:
    """Spec action Claim(w, j): a new lease, with the next token."""
    return bind(_get_job(q, j), lambda job:
        Failure(f"Job {j} is {job.status}") if job.status != "queued" else
        Ok(Claimed(_set_job(q, j, Job("leased", worker, job.token + 1, job.commits)),
                   Lease(worker, j, job.token + 1))))


def expire(q: Queue, j: str) -> Result[Queue]:
    """Spec action Expire(j): called by the lease timer. The worker is not told."""
    return bind(_get_job(q, j), lambda job:
        Failure(f"Job {j} is not leased") if job.status != "leased" else
        Ok(_set_job(q, j, Job("queued", NO_OWNER, job.token, job.commits))))


def is_valid_lease(q: Queue, lease: Lease) -> bool:
    """Spec action Check(w): does the worker still hold the job?"""
    return (lease.job in q.jobs
            and q.jobs[lease.job].status == "leased"
            and q.jobs[lease.job].owner == lease.worker)


def commit(q: Queue, lease: Lease) -> Result[Queue]:
    """Spec action Commit(w): a conditional write, accepted only with the current token."""
    return bind(_get_job(q, lease.job), lambda job:
        Failure(f"Stale lease {lease.token}: current is {job.token}") if job.token != lease.token else
        Failure(f"Job {lease.job} is already done") if job.status == "done" else
        Ok(_set_job(q, lease.job, Job("done", NO_OWNER, job.token, job.commits + 1))))
