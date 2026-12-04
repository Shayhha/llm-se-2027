"""Kruskal's algorithm with reachability, ported from ../lean/Mst/Kruskal.lean.

Functional style: immutable values, recursion and folds, no mutation.
"""
from dataclasses import dataclass
from functools import reduce


@dataclass(frozen=True)
class Edge:
    a: str
    b: str
    w: int


type Graph = tuple[Edge, ...]


def touches(n: str, e: Edge) -> bool:
    return e.a == n or e.b == n


def other(n: str, e: Edge) -> str:
    return e.b if e.a == n else e.a


def sort_by_weight(g: Graph) -> Graph:
    return tuple(sorted(g, key=lambda e: e.w))  # stable, as insertByWeight


def reach(target: str, g: Graph, frontier: tuple[str, ...]) -> bool:
    """Is target reachable from the frontier? A node's edges leave g when the node leaves the frontier."""
    match frontier:
        case ():
            return False
        case (n, *rest):
            return n == target or reach(
                target,
                tuple(e for e in g if not touches(n, e)),
                (*rest, *(other(n, e) for e in g if touches(n, e))))


def connected(g: Graph, x: str, y: str) -> bool:
    return reach(y, g, (x,))


def kruskal(g: Graph) -> Graph:
    return reduce(lambda tree, e: tree if connected(tree, e.a, e.b) else (*tree, e),
                  sort_by_weight(g), ())


def weight(g: Graph) -> int:
    return sum(e.w for e in g)


def nodes(g: Graph) -> tuple[str, ...]:
    return tuple(dict.fromkeys(n for e in g for n in (e.a, e.b)))
