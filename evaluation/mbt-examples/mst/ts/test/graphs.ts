// fast-check arbitraries for well-formed graphs: connected, no self-loops, parallel edges allowed.
import fc from "fast-check";
import { Edge, makeEdge } from "../src/kruskal";

const NAMES = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");

const edge = ([a, b]: [string, string], w: number, flip: boolean): Edge =>
    flip ? makeEdge(b, a, w) : makeEdge(a, b, w);

export const connectedGraph = (maxNodes: number, maxExtra: number): fc.Arbitrary<Edge[]> =>
    fc.integer({min: 1, max: maxNodes}).chain((n: number) => {
        const names = NAMES.slice(0, n);
        const tree = fc.tuple(...names.slice(1).map((x: string, i: number) =>
            fc.integer({min: 0, max: i}).map((j: number): [string, string] => [x, names[j]])));
        const extra = n < 2 ? fc.constant([] as [string, string][]) :
            fc.array(fc.tuple(fc.constantFrom(...names), fc.constantFrom(...names))
                       .filter(([a, b]) => a !== b), {maxLength: maxExtra});
        return fc.tuple(tree, extra)
            .chain(([t, x]) => fc.shuffledSubarray([...t, ...x], {minLength: t.length + x.length}))
            .chain((pairs: [string, string][]) =>
                fc.tuple(...pairs.map((p) => fc.tuple(fc.integer({min: -3, max: 9}), fc.boolean())
                                               .map(([w, flip]) => edge(p, w, flip)))))
            .map((edges) => [...edges]);
    });
