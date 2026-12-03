// Kruskal's algorithm with reachability, ported from ../../lean/Mst/Kruskal.lean.
import { all, append, concat, filter, head, map, reduce, sortBy, sum, uniq } from "ramda";
import { List, isNonEmptyList, first, rest } from "./shared/list";

// ========================================================
// Data types

export type Edge = {tag: "Edge"; a: string; b: string; w: number; }
export type Graph = List<Edge>;

export const makeEdge = (a: string, b: string, w: number): Edge => ({tag: "Edge", a: a, b: b, w: w});
export const isEdge = (x: any): x is Edge => x.tag === "Edge";

// ========================================================
// Kruskal

const touches = (n: string, e: Edge): boolean => e.a === n || e.b === n;
const other = (n: string, e: Edge): string => e.a === n ? e.b : e.a;

// Stable sort by weight, as insertByWeight
export const sortByWeight = (g: Graph): Graph => sortBy((e: Edge) => e.w, g);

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

export const connected = (g: Graph, x: string, y: string): boolean => reach(y, g, [x]);

export const kruskal = (g: Graph): Graph =>
    reduce((tree: Graph, e: Edge) => connected(tree, e.a, e.b) ? tree : append(e, tree),
           [],
           sortByWeight(g));

export const weight = (g: Graph): number => sum(map((e: Edge) => e.w, g));

export const nodes = (g: Graph): List<string> => uniq(concat(map((e: Edge) => e.a, g), map((e: Edge) => e.b, g)));

// ========================================================
// The theorem statements of ../../lean/Mst/Spec.lean, as executable checks

export const isSubgraph = (t: Graph, g: Graph): boolean =>
    all((e: Edge) => g.some((f: Edge) => e.a === f.a && e.b === f.b && e.w === f.w), t);

export const spans = (t: Graph, g: Graph): boolean =>
    isNonEmptyList<string>(nodes(g)) ?
        all((y: string) => connected(t, head(nodes(g)) as string, y), nodes(g)) :
    true;

export const isTree = (t: Graph): boolean =>
    !isNonEmptyList<Edge>(t) ||
    (spans(t, t) && t.length + 1 === nodes(t).length);
