import { describe, it, expect } from "vitest";
import fc from "fast-check";
import { makeEdge, kruskal, weight, connected, isSubgraph, spans, isTree } from "../src/kruskal";
import { connectedGraph } from "./graphs";
import { bruteForceMinWeight, leanOracle, askLeanOracle } from "./oracles";

const triangle = [makeEdge("A", "B", 3), makeEdge("C", "B", 4), makeEdge("C", "A", 5)];

// Example tests: the manual tests of the MST assignment (also #guard lines in Kruskal.lean)
describe("Kruskal examples", () => {
    it("finds the MST of a triangle", () => {
        expect(kruskal(triangle)).toEqual([makeEdge("A", "B", 3), makeEdge("C", "B", 4)]);
        expect(weight(kruskal(triangle))).toEqual(7);
    });
    it("keeps the lighter of two parallel edges", () => {
        expect(kruskal([makeEdge("A", "B", 3), makeEdge("A", "B", 5)])).toEqual([makeEdge("A", "B", 3)]);
    });
    it("handles zero and negative weights", () => {
        expect(weight(kruskal([makeEdge("A", "B", 0), makeEdge("B", "C", -2), makeEdge("A", "C", -1)]))).toEqual(-3);
    });
    it("returns no edges for the empty graph", () => {
        expect(kruskal([])).toEqual([]);
    });
    it("decides reachability", () => {
        expect(connected(triangle, "A", "C")).toBe(true);
        expect(connected([makeEdge("A", "B", 1)], "A", "C")).toBe(false);
    });
});

// Property tests: the Lean theorem statements, checked on generated graphs
describe("Kruskal properties", () => {
    it("uses only edges of the graph (kruskal_subgraph)", () => {
        fc.assert(fc.property(connectedGraph(7, 6), (g) => isSubgraph(kruskal(g), g)));
    });
    it("spans the graph (kruskal_spanning)", () => {
        fc.assert(fc.property(connectedGraph(7, 6), (g) => spans(kruskal(g), g)));
    });
    it("is a tree (kruskal_tree)", () => {
        fc.assert(fc.property(connectedGraph(7, 6), (g) => isTree(kruskal(g))));
    });
    it("has minimum weight on small graphs (kruskal_minimum, brute force)", () => {
        fc.assert(fc.property(connectedGraph(6, 4), (g) => weight(kruskal(g)) === bruteForceMinWeight(g)));
    });
    it.skipIf(leanOracle === undefined)("has minimum weight (kruskal_minimum, verified oracle)", () => {
        fc.assert(fc.property(connectedGraph(20, 30), (g) => {
            const r = askLeanOracle(g, kruskal(g));
            expect(r.ok, r.report).toBe(true);
        }), {numRuns: 300});
    });
});
