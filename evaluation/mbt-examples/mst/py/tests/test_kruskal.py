"""Example tests: the manual tests of the MST assignment (also #guard lines in Kruskal.lean)."""
from mst.kruskal import Edge, connected, kruskal, weight

TRIANGLE = (Edge("A", "B", 3), Edge("C", "B", 4), Edge("C", "A", 5))


def test_triangle():
    assert kruskal(TRIANGLE) == (Edge("A", "B", 3), Edge("C", "B", 4))
    assert weight(kruskal(TRIANGLE)) == 7


def test_parallel_edges():
    assert kruskal((Edge("A", "B", 3), Edge("A", "B", 5))) == (Edge("A", "B", 3),)


def test_zero_and_negative_weights():
    assert weight(kruskal((Edge("A", "B", 0), Edge("B", "C", -2), Edge("A", "C", -1)))) == -3


def test_empty_graph():
    assert kruskal(()) == ()


def test_connected():
    assert connected(TRIANGLE, "A", "C")
    assert not connected((Edge("A", "B", 1),), "A", "C")
