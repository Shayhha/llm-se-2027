// A job queue with leases and fencing tokens.
// Model: ../../spec/JobQueue.tla (each exported operation is one action of the spec).
import { fromPairs, map } from "ramda";
import { Result, makeOk, makeFailure, bind } from "./shared/result";

// ========================================================
// Data types

export type Status = "queued" | "leased" | "done";

export type Job = {tag: "Job"; status: Status; owner: string; token: number; commits: number; }
export type Queue = {tag: "Queue"; jobs: Record<string, Job>; }
export type Lease = {tag: "Lease"; worker: string; job: string; token: number; }
export type Claimed = {tag: "Claimed"; queue: Queue; lease: Lease; }

export const NoOwner = "None";      // the model value None of the spec

export const makeJob = (status: Status, owner: string, token: number, commits: number): Job =>
    ({tag: "Job", status: status, owner: owner, token: token, commits: commits});
export const makeQueue = (jobs: Record<string, Job>): Queue => ({tag: "Queue", jobs: jobs});
export const makeLease = (worker: string, job: string, token: number): Lease =>
    ({tag: "Lease", worker: worker, job: job, token: token});
export const makeClaimed = (queue: Queue, lease: Lease): Claimed =>
    ({tag: "Claimed", queue: queue, lease: lease});

export const isJob = (x: any): x is Job => x.tag === "Job";
export const isQueue = (x: any): x is Queue => x.tag === "Queue";
export const isLease = (x: any): x is Lease => x.tag === "Lease";

// ========================================================
// Queue operations

// Purpose: a queue where every job is queued and has never been leased
export const makeEmptyQueue = (jobIds: string[]): Queue =>
    makeQueue(fromPairs(map((j: string): [string, Job] => [j, makeJob("queued", NoOwner, 0, 0)], jobIds)));

const getJob = (q: Queue, j: string): Result<Job> =>
    j in q.jobs ? makeOk(q.jobs[j]) : makeFailure(`Unknown job ${j}`);

const setJob = (q: Queue, j: string, job: Job): Queue =>
    // The spread notation replaces the entry for j with the new job, and keeps all other jobs unchanged
    // This is a functional update, not a mutation of the original queue.    
    makeQueue({...q.jobs, [j]: job});

// Spec action Claim(w, j): a new lease, with the next token
export const claim = (q: Queue, worker: string, j: string): Result<Claimed> =>
    bind(getJob(q, j), (job: Job) =>
        job.status !== "queued" ? makeFailure(`Job ${j} is ${job.status}`) :
        makeOk(makeClaimed(setJob(q, j, makeJob("leased", worker, job.token + 1, job.commits)),
                           makeLease(worker, j, job.token + 1))));

// Spec action Expire(j): called by the lease timer. The worker is not told.
export const expire = (q: Queue, j: string): Result<Queue> =>
    bind(getJob(q, j), (job: Job) =>
        job.status !== "leased" ? makeFailure(`Job ${j} is not leased`) :
        makeOk(setJob(q, j, makeJob("queued", NoOwner, job.token, job.commits))));

// Spec action Check(w): does the worker still hold the job?
export const isValidLease = (q: Queue, lease: Lease): boolean =>
    lease.job in q.jobs &&
    q.jobs[lease.job].status === "leased" &&
    q.jobs[lease.job].owner === lease.worker;

// Spec action Commit(w): a conditional write, accepted only with the current token (fencing)
export const commit = (q: Queue, lease: Lease): Result<Queue> =>
    bind(getJob(q, lease.job), (job: Job) =>
        job.token !== lease.token ? makeFailure(`Stale lease ${lease.token}: current is ${job.token}`) :
        job.status === "done" ? makeFailure(`Job ${lease.job} is already done`) :
        makeOk(setJob(q, lease.job, makeJob("done", NoOwner, job.token, job.commits + 1))));
