import pytest

pytest.importorskip("numpy")
pytest.importorskip("scipy")

from compact_routing import CompactGraph


def test_shortest_weighted_path():
    graph = CompactGraph.from_edges([(1, 2, 5), (2, 3, 4), (1, 3, 15)])
    assert graph.shortest_path(1, 3) == ([1, 2, 3], 9.0)


def test_large_ids_parallel_edges_and_reverse():
    a, b = 9320815916, 4911931094
    graph = CompactGraph.from_edges([(a, b, 10), (a, b, 3)])
    assert graph.shortest_path(b, a) == ([b, a], 3.0)


def test_disconnected_and_unknown():
    graph = CompactGraph.from_edges([(1, 2, 1), (3, 4, 1)])
    assert graph.shortest_path(1, 4) == (None, float("inf"))
    assert graph.shortest_path(1, 99) == (None, float("inf"))


def test_zero_weight_and_same_node():
    graph = CompactGraph.from_edges([(1, 2, 0)])
    assert graph.shortest_path(1, 2) == ([1, 2], 0.0)
    assert graph.shortest_path(1, 1) == ([1], 0.0)


def test_invalid_weight():
    with pytest.raises(ValueError):
        CompactGraph.from_edges([(1, 2, -1)])
