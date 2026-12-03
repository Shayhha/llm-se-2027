"""The theorem statements of ../lean/Mst/Spec.lean, as executable checks for property tests."""
from mst.kruskal import Graph, connected, nodes


def is_subgraph(t: Graph, g: Graph) -> bool:          # kruskal_subgraph
    return all(e in g for e in t)


def spans(t: Graph, g: Graph) -> bool:                # kruskal_spanning
    ns = nodes(g)
    return all(connected(t, ns[0], y) for y in ns) if ns else True


def is_tree(t: Graph) -> bool:                        # kruskal_tree
    ns = nodes(t)
    return t == () or (all(connected(t, ns[0], y) for y in ns) and len(t) + 1 == len(ns))
