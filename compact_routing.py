"""Experimental compact undirected routing engine; not yet wired into Flask."""
from functools import lru_cache
from threading import RLock
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra


class CompactGraph:
    def __init__(self, node_ids, matrix):
        self.node_ids = np.asarray(node_ids, dtype=np.int64)
        self.matrix = matrix
        self.city_to_node = {}

    @classmethod
    def from_edges(cls, edges):
        """Small-graph prototype. Full dataset requires a chunked builder."""
        edges = list(edges)
        ids = np.array(sorted({n for a, b, w in edges for n in (a, b)}),
                       dtype=np.int64)
        positions = {int(n): i for i, n in enumerate(ids)}
        weights = {}
        for a, b, w in edges:
            w = float(w)
            if not np.isfinite(w) or w < 0:
                raise ValueError("Invalid road weight")
            for u, v in ((positions[a], positions[b]), (positions[b], positions[a])):
                weights[u, v] = min(w, weights.get((u, v), float("inf")))
        rows, cols, data = [], [], []
        for (u, v), w in weights.items():
            rows.append(u)
            cols.append(v)
            data.append(w)
        matrix = csr_matrix((np.asarray(data, dtype=np.float64),
                             (np.asarray(rows, dtype=np.int32),
                              np.asarray(cols, dtype=np.int32))),
                            shape=(len(ids), len(ids)))
        return cls(ids, matrix)

    def shortest_path(self, start, end):
        """Return original node IDs and distance in input weight units."""
        a = int(np.searchsorted(self.node_ids, start))
        b = int(np.searchsorted(self.node_ids, end))
        if (a >= len(self.node_ids) or b >= len(self.node_ids)
                or self.node_ids[a] != start or self.node_ids[b] != end):
            return None, float("inf")
        distances, predecessors = dijkstra(self.matrix, directed=True,
                                           indices=a, return_predecessors=True)
        if not np.isfinite(distances[b]):
            return None, float("inf")
        path = [b]
        while path[-1] != a:
            path.append(int(predecessors[path[-1]]))
        return [int(self.node_ids[i]) for i in reversed(path)], float(distances[b])


class CityCompactGraph(CompactGraph):
    def __init__(self, node_ids, matrix):
        super().__init__(node_ids, matrix)
        self._route_lock = RLock()
        self._cached_route = lru_cache(maxsize=128)(self._calculate_route)

    def shortest_path(self, start, end):
        with self._route_lock:
            path, miles = self._cached_route(start, end)
        return (list(path) if path is not None else None), miles

    @classmethod
    def load(cls, directory):
        import json
        from pathlib import Path
        root = Path(directory)
        if not (root / "edges_complete").is_file():
            raise ValueError("Incomplete compact graph")
        ids = np.load(root / "node_ids.npy", mmap_mode="r")
        offsets = np.load(root / "offsets.npy", mmap_mode="r")
        neighbors = np.load(root / "neighbors.npy", mmap_mode="r")
        weights = np.load(root / "weights.npy", mmap_mode="r")
        if len(offsets) != len(ids)+1 or int(offsets[-1]) != len(neighbors) or len(weights) != len(neighbors):
            raise ValueError("Inconsistent compact arrays")
        graph = cls(ids, csr_matrix((weights, neighbors, offsets),
                    shape=(len(ids), len(ids)), copy=False))
        graph.city_to_node = json.loads((root / "cities.json").read_text(encoding="utf-8"))
        graph._names = {v:k for k,v in graph.city_to_node.items()}
        return graph

    def _calculate_route(self, start, end):
        if start not in self.city_to_node or end not in self.city_to_node:
            raise ValueError("Unknown city")
        path, miles = super().shortest_path(self.city_to_node[start], self.city_to_node[end])
        if path is None:
            return None, miles
        names = [self._names.get(n, n) for n in path]
        names[0] = start
        if len(names) > 1:
            names[-1] = end
        elif start != end:
            names.append(end)
        return tuple(names), miles
