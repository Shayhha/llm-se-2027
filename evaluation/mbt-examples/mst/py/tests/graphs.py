"""Hypothesis strategies for well-formed graphs: connected, no self-loops, parallel edges allowed."""
from hypothesis import strategies as st

from mst.kruskal import Edge

NAMES = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


@st.composite
def connected_graphs(draw, max_nodes: int = 7, max_extra: int = 6):
    n = draw(st.integers(1, max_nodes))
    names = NAMES[:n]
    weight = st.integers(-3, 9)                      # zero and negative weights are allowed
    tree = [(names[i], names[draw(st.integers(0, i - 1))]) for i in range(1, n)]
    extra = [] if n < 2 else draw(st.lists(
        st.tuples(st.sampled_from(names), st.sampled_from(names)).filter(lambda p: p[0] != p[1]),
        max_size=max_extra))
    pairs = draw(st.permutations(tree + extra))
    return tuple(Edge(a, b, draw(weight)) if draw(st.booleans()) else Edge(b, a, draw(weight))
                 for a, b in pairs)
