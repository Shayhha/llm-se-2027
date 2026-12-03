// Two oracles for "is this a minimum spanning tree?".
import { spawnSync } from "node:child_process";
import { map, reduce } from "ramda";
import { List, isNonEmptyList, first, rest, cons } from "../src/shared/list";
import { Edge, Graph, nodes, weight, spans, isTree } from "../src/kruskal";

// Built with `lake build` in ../lean: .lake/build/bin/mst-oracle
export const leanOracle = process.env.MST_ORACLE;

// All the sublists of xs with k elements
const combinations = <T>(k: number, xs: List<T>): List<List<T>> =>
    k === 0 ? [[]] :
    isNonEmptyList<T>(xs) ?
        [...map((c: List<T>) => cons(first(xs), c), combinations(k - 1, rest(xs))), ...combinations(k, rest(xs))] :
    [];

// Small-scope model: try every set of |V|-1 edges. Exponential, so for tiny graphs only.
export const bruteForceMinWeight = (g: Graph): number =>
    reduce((m: number, w: number) => Math.min(m, w), Infinity,
           map(weight, combinations(Math.max(nodes(g).length - 1, 0), g)
                           .filter((t: Graph) => spans(t, g) && isTree(t))));

const format = (g: Graph): string => map((e: Edge) => `${e.a} ${e.b} ${e.w}\n`, g).join("");

// The verified oracle: kruskal_minimum makes it exact on graphs of any size.
export const askLeanOracle = (g: Graph, t: Graph): {ok: boolean; report: string} => {
    const r = spawnSync(leanOracle as string, [], {input: format(g) + "---\n" + format(t), encoding: "utf8"});
    return {ok: r.status === 0, report: r.stdout.trim()};
}
