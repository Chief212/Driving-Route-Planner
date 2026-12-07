"""Load disk-backed CSR and validate representative statewide routes."""
import json
import time
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from compact_routing import CompactGraph

def main():
    root = Path("data/compact_work")
    if not (root / "edges_complete").is_file():
        raise RuntimeError("Incomplete edge arrays")
    start = time.perf_counter()
    ids = np.load(root / "node_ids.npy", mmap_mode="r")
    offsets = np.load(root / "offsets.npy", mmap_mode="r")
    neighbors = np.load(root / "neighbors.npy", mmap_mode="r")
    weights = np.load(root / "weights.npy", mmap_mode="r")
    matrix = csr_matrix((weights, neighbors, offsets), shape=(len(ids), len(ids)), copy=False)
    graph = CompactGraph(ids, matrix)
    cities = json.loads((root / "cities.json").read_text(encoding="utf-8"))
    print(f"Loaded {len(cities)} cities in {time.perf_counter()-start:.2f}s", flush=True)
    for a,b,expected in [
        ("Dallas city","Fort Worth city",36.152053258967605),
        ("Dallas city","Austin city",193.64),
        ("Houston city","San Antonio city",194.50),
        ("El Paso city","Dallas city",610.78),
    ]:
        start = time.perf_counter()
        path, miles = graph.shortest_path(cities[a], cities[b])
        elapsed = time.perf_counter()-start
        print(f"{a} -> {b}: {miles:.4f} miles; {len(path or [])} nodes; {elapsed:.2f}s; reference {expected:.4f}; delta {miles-expected:+.4f}", flush=True)
        if not np.isfinite(miles) or abs(miles-expected)>0.02:
            raise AssertionError("Route differs from original reference")
    print("All four reference distances matched within 0.02 miles.", flush=True)

if __name__ == "__main__":
    main()
