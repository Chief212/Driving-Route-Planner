"""Stage one of compact graph construction: sorted IDs and degree counts."""
import argparse
from pathlib import Path
import numpy as np

def chunks(path, dtype, columns, size=250000):
    with open(path, encoding="utf-8-sig") as source:
        next(source)
        while True:
            rows = np.loadtxt(source, delimiter=",", dtype=dtype,
                              usecols=columns, max_rows=size, ndmin=1)
            if not len(rows):
                break
            yield rows
            if len(rows) < size:
                break

def indices(ids, values):
    pos = np.searchsorted(ids, values)
    if np.any(pos >= len(ids)) or np.any(ids[pos] != values):
        raise ValueError("Road endpoint absent from node dataset")
    return pos

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--nodes", default="texas_roads/texas_nodes.csv")
    parser.add_argument("--roads", default="texas_roads/texas_roads.csv")
    parser.add_argument("--output", default="data/compact_work")
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    ids = np.concatenate(list(chunks(args.nodes, np.int64, (0,))))
    ids.sort()
    if np.any(ids[1:] == ids[:-1]):
        raise ValueError("Duplicate node IDs")
    if len(ids) >= 2**31:
        raise ValueError("Too many nodes for int32 indices")
    print(f"Indexed {len(ids):,} nodes", flush=True)
    degrees = np.zeros(len(ids), dtype=np.int64)
    count = 0
    dtype = np.dtype([("a", np.int64), ("b", np.int64), ("meters", np.float64)])
    for rows in chunks(args.roads, dtype, (0, 1, 2)):
        if np.any(~np.isfinite(rows["meters"])) or np.any(rows["meters"] < 0):
            raise ValueError("Invalid road distance")
        a, b = indices(ids, rows["a"]), indices(ids, rows["b"])
        np.add.at(degrees, a, 1)
        np.add.at(degrees, b, 1)
        count += len(rows)
        if count % 5000000 == 0:
            print(f"Counted {count:,} segments", flush=True)
    offsets = np.empty(len(ids)+1, dtype=np.int64)
    offsets[0] = 0
    np.cumsum(degrees, out=offsets[1:])
    if offsets[-1] >= 2**31:
        raise ValueError("Too many adjacency entries for int32 offsets")
    np.save(output / "node_ids.npy", ids)
    np.save(output / "offsets.npy", offsets.astype(np.int32))
    print(f"Stage one complete: {count:,} segments, {offsets[-1]:,} adjacency entries", flush=True)

if __name__ == "__main__":
    main()
