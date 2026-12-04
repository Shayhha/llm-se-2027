// Test driver: runs a sequence of commands against the queue implementation
// and records the trace that `everystate conform` checks against JobQueue.tla.
import { readFileSync } from "node:fs";
import { fromPairs, map, reduce } from "ramda";
import { conform, ConformResult, Observation } from "everystate";
import { Queue, Lease, Job, Claimed, makeEmptyQueue, claim, expire, isValidLease, commit } from "../src/queue";
import { either } from "../src/shared/result";
import { Optional, makeSome, makeNone, isSome } from "../src/shared/optional";

// ========================================================
// Commands: the actions of the spec, as the test chooses them

export type ClaimCmd = {tag: "ClaimCmd"; worker: string; job: string; }
export type ExpireCmd = {tag: "ExpireCmd"; job: string; }
export type CheckCmd = {tag: "CheckCmd"; worker: string; }
export type CommitCmd = {tag: "CommitCmd"; worker: string; }
export type Cmd = ClaimCmd | ExpireCmd | CheckCmd | CommitCmd;

export const makeClaimCmd = (worker: string, job: string): ClaimCmd => ({tag: "ClaimCmd", worker: worker, job: job});
export const makeExpireCmd = (job: string): ExpireCmd => ({tag: "ExpireCmd", job: job});
export const makeCheckCmd = (worker: string): CheckCmd => ({tag: "CheckCmd", worker: worker});
export const makeCommitCmd = (worker: string): CommitCmd => ({tag: "CommitCmd", worker: worker});

export const isClaimCmd = (x: any): x is ClaimCmd => x.tag === "ClaimCmd";
export const isExpireCmd = (x: any): x is ExpireCmd => x.tag === "ExpireCmd";
export const isCheckCmd = (x: any): x is CheckCmd => x.tag === "CheckCmd";
export const isCommitCmd = (x: any): x is CommitCmd => x.tag === "CommitCmd";

// ========================================================
// Workers: the client side of the protocol (pc, holds and held in the spec)

export type Idle = {tag: "Idle"; }
export type Working = {tag: "Working"; lease: Lease; }
export type Checked = {tag: "Checked"; lease: Lease; }
export type WorkerState = Idle | Working | Checked;

const makeIdle = (): Idle => ({tag: "Idle"});
const makeWorking = (lease: Lease): Working => ({tag: "Working", lease: lease});
const makeChecked = (lease: Lease): Checked => ({tag: "Checked", lease: lease});
const isIdle = (x: any): x is Idle => x.tag === "Idle";
const isWorking = (x: any): x is Working => x.tag === "Working";
const isChecked = (x: any): x is Checked => x.tag === "Checked";

export type World = {tag: "World"; queue: Queue; workers: Record<string, WorkerState>; }
const makeWorld = (queue: Queue, workers: Record<string, WorkerState>): World =>
    ({tag: "World", queue: queue, workers: workers});
const setWorker = (w: World, worker: string, s: WorkerState): Record<string, WorkerState> =>
    ({...w.workers, [worker]: s});

// Small scope: two workers and one job are enough for every interleaving that matters here.
export const Workers = ["w1", "w2"];
export const Jobs = ["j1"];

export const initialWorld = (): World =>
    makeWorld(makeEmptyQueue(Jobs), fromPairs(map((w: string): [string, WorkerState] => [w, makeIdle()], Workers)));

// ========================================================
// Observations: the queue's variables after each step, in the spec's names

const snapshot = (q: Queue): Record<string, unknown> => ({
    status: map((j: Job) => j.status, q.jobs),
    owner: map((j: Job) => j.owner, q.jobs),
    token: map((j: Job) => j.token, q.jobs),
    commits: map((j: Job) => j.commits, q.jobs),
});

const observe = (action: string, params: string[], q: Queue): Observation =>
    ({action: action, params: params, state: snapshot(q)});

type Step = [World, Observation];

// Purpose: apply one command. makeNone() when the command is not a step:
//          the worker is not in the right phase, or the queue refuses the operation.
export const step = (w: World, c: Cmd): Optional<Step> =>
    isClaimCmd(c) ? (isIdle(w.workers[c.worker]) ?
        either(claim(w.queue, c.worker, c.job),
               (r: Claimed): Optional<Step> =>
                   makeSome([makeWorld(r.queue, setWorker(w, c.worker, makeWorking(r.lease))),
                             observe("Claim", [c.worker, c.job], r.queue)]),
               (_) => makeNone()) :
        makeNone()) :
    isExpireCmd(c) ?
        either(expire(w.queue, c.job),
               (q: Queue): Optional<Step> => makeSome([makeWorld(q, w.workers), observe("Expire", [c.job], q)]),
               (_) => makeNone()) :
    isCheckCmd(c) ? checkStep(w, c.worker, w.workers[c.worker]) :
    isCommitCmd(c) ? commitStep(w, c.worker, w.workers[c.worker]) :
    c;

const checkStep = (w: World, worker: string, s: WorkerState): Optional<Step> =>
    isWorking(s) ?
        makeSome([makeWorld(w.queue, setWorker(w, worker, isValidLease(w.queue, s.lease) ? makeChecked(s.lease) : makeIdle())),
                  observe("Check", [worker], w.queue)]) :
    makeNone();

// A rejected commit is still a step: the worker drops its lease.
const commitStep = (w: World, worker: string, s: WorkerState): Optional<Step> => {
    if (!isChecked(s)) {
        return makeNone();
    }
    const q = either(commit(w.queue, s.lease), (q2: Queue) => q2, (_) => w.queue);
    return makeSome([makeWorld(q, setWorker(w, worker, makeIdle())), observe("Commit", [worker], q)]);
}

// Purpose: run the commands, skip those that are not steps, return the trace.
//          The first observation is the initial state.
export const run = (cmds: Cmd[]): Observation[] =>
    reduce(([w, trace]: [World, Observation[]], c: Cmd): [World, Observation[]] => {
               const s = step(w, c);
               return isSome(s) ? [s.value[0], [...trace, s.value[1]]] : [w, trace];
           },
           [initialWorld(), [{state: snapshot(initialWorld().queue)}]],
           cmds)[1];

// Purpose: run the commands that the spec generated. Every one of them must be a step.
//          Returns the index of the first command the implementation refused, or -1.
export const firstRefused = (cmds: Cmd[]): number =>
    reduce(([w, refused]: [World, number], [c, i]: [Cmd, number]): [World, number] => {
               if (refused >= 0) {
                   return [w, refused];
               }
               const s = step(w, c);
               return isSome(s) ? [s.value[0], -1] : [w, i];
           },
           [initialWorld(), -1],
           cmds.map((c, i): [Cmd, number] => [c, i]))[1];

// ========================================================
// The oracle: is the trace a behaviour of the spec?

const specDir = new URL("../../spec/", import.meta.url);
const spec = readFileSync(new URL("JobQueue.tla", specDir), "utf8");
const config = readFileSync(new URL("JobQueueConform.cfg", specDir), "utf8");

export const conformsToSpec = (trace: Observation[]): ConformResult =>
    conform({root: "JobQueue", modules: {JobQueue: spec}, config: config, trace: trace});

// Purpose: a readable failure message, in the words of the spec
export const explain = (r: ConformResult): string =>
    r.status === "conforms" ? "conforms" :
    [`${r.status} at observation ${r.failed?.index}: ${JSON.stringify(r.failed?.observation)}`,
     ...map((n) => `  closest spec step ${n.action}: ${JSON.stringify(n.differs)}`, r.nearest ?? []),
     ...(r.hints ?? [])].join("\n");

// ========================================================
// Behaviours generated by the spec (`everystate -simulate num=N,file=...`)

// Each step of a simulated behaviour starts with a line such as  \* <Claim(w1,j1) line 40, ...>
export const parseBehaviour = (text: string): Cmd[] =>
    [...text.matchAll(/^\\\* <(\w+)(?:\(([^)]*)\))? line/gm)]
        .map((m) => [m[1], m[2] === undefined ? [] : m[2].split(",")] as [string, string[]])
        .filter(([action, _]) => action !== "Init")
        .map(([action, args]) =>
            action === "Claim" ? makeClaimCmd(args[0], args[1]) :
            action === "Expire" ? makeExpireCmd(args[0]) :
            action === "Check" ? makeCheckCmd(args[0]) :
            makeCommitCmd(args[0]));
