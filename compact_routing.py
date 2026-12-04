"""Experimental compact undirected routing engine; not yet wired into Flask."""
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
