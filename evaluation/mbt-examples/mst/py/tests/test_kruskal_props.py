"""Property tests: the Lean theorem statements, checked on generated graphs."""
import pytest
from hypothesis import given, settings

from mst.kruskal import kruskal, weight
from mst.spec import is_subgraph, is_tree, spans
from tests.graphs import connected_graphs
from tests.oracles import LEAN_ORACLE, brute_force_min_weight, lean_oracle


@given(connected_graphs())
def test_subgraph(g):                                  # kruskal_subgraph
    assert is_subgraph(kruskal(g), g)


@given(connected_graphs())
def test_spanning(g):                                  # kruskal_spanning
    assert spans(kruskal(g), g)


@given(connected_graphs())
def test_tree(g):                                      # kruskal_tree
    assert is_tree(kruskal(g))


@given(connected_graphs(max_nodes=6, max_extra=4))
def test_minimum_small_scope(g):                       # kruskal_minimum, against brute force
    assert weight(kruskal(g)) == brute_force_min_weight(g)


@pytest.mark.skipif(LEAN_ORACLE is None, reason="set MST_ORACLE to the built Lean oracle")
@settings(max_examples=300, deadline=None)
@given(connected_graphs(max_nodes=20, max_extra=30))
def test_minimum_verified_oracle(g):                   # kruskal_minimum, against the verified oracle
    ok, report = lean_oracle(g, kruskal(g))
    assert ok, report
