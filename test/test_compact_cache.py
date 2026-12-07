import pytest
pytest.importorskip("numpy")
pytest.importorskip("scipy")
from compact_routing import CompactGraph, CityCompactGraph

def test_city_route_cache(monkeypatch):
    base = CompactGraph.from_edges([(1,2,5),(2,3,4)])
    graph = CityCompactGraph(base.node_ids, base.matrix)
    graph.city_to_node = {"A":1,"B":3}
    graph._names = {1:"A",3:"B"}
    original = CompactGraph.shortest_path
    calls = []
    def counted(self, start, end):
        calls.append((start,end))
        return original(self,start,end)
    monkeypatch.setattr(CompactGraph,"shortest_path",counted)
    path, miles = graph.shortest_path("A","B")
    assert (path,miles) == (["A",2,"B"],9)
    path.clear()
    assert graph.shortest_path("A","B") == (["A",2,"B"],9)
    assert calls == [(1,3)]
    assert graph.shortest_path("B","A") == (["B",2,"A"],9)
    assert graph._cached_route.cache_info().maxsize == 128
