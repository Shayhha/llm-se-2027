// Example-based unit tests: the cases someone thought of.
import { describe, it, expect } from "vitest";
import { makeEmptyQueue, claim, expire, commit, isValidLease, Claimed, Queue } from "../src/queue";
import { bind, isOk, isFailure, makeOk } from "../src/shared/result";

describe("JobQueue examples", () => {
    it("commits a job claimed by a worker", () => {
        const r = bind(claim(makeEmptyQueue(["j1"]), "w1", "j1"), (c: Claimed) => commit(c.queue, c.lease));
        expect(isOk(r) && r.value.jobs.j1.status).toEqual("done");
    });

    it("refuses to claim a job that is already leased", () => {
        const r = bind(claim(makeEmptyQueue(["j1"]), "w1", "j1"), (c: Claimed) => claim(c.queue, "w2", "j1"));
        expect(r).toSatisfy(isFailure);
    });

    it("rejects a commit with a stale lease (the GC-pause scenario)", () => {
        const r = bind(claim(makeEmptyQueue(["j1"]), "w1", "j1"), (c1: Claimed) =>
                  bind(expire(c1.queue, "j1"), (q: Queue) =>
                  bind(claim(q, "w2", "j1"), (c2: Claimed) =>
                  makeOk([c1.lease, c2] as const))));
        expect(r).toSatisfy(isOk);
        if (isOk(r)) {
            const [stale, c2] = r.value;
            expect(isValidLease(c2.queue, stale)).toBe(false);
            expect(commit(c2.queue, stale)).toSatisfy(isFailure);
            expect(commit(c2.queue, c2.lease)).toSatisfy(isOk);
        }
    });
});
