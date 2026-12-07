"""Stage two: populate CSR arrays using the stage-one index."""
import argparse
from pathlib import Path
import numpy as np
from build_compact_dataset import chunks, indices

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--roads", default="texas_roads/texas_roads.csv")
    p.add_argument("--output", default="data/compact_work")
    args = p.parse_args()
    root = Path(args.output)
    ids = np.load(root / "node_ids.npy", mmap_mode="r")
    offsets = np.load(root / "offsets.npy", mmap_mode="r")
    marker = root / "edges_complete"
    marker.unlink(missing_ok=True)
    cursor = offsets[:-1].copy()
    total = int(offsets[-1])
    neighbors = np.lib.format.open_memmap(root / "neighbors.npy", mode="w+", dtype=np.int32, shape=(total,))
    weights = np.lib.format.open_memmap(root / "weights.npy", mode="w+", dtype=np.float64, shape=(total,))
    dtype = np.dtype([("a", np.int64), ("b", np.int64), ("meters", np.float64)])
    count = 0
    for rows in chunks(args.roads, dtype, (0, 1, 2)):
        a, b = indices(ids, rows["a"]), indices(ids, rows["b"])
        if np.any(~np.isfinite(rows["meters"])) or np.any(rows["meters"] < 0):
            raise ValueError("Invalid road distance")
        src = np.concatenate((a,b))
        dst = np.concatenate((b,a))
        dist = np.tile(rows["meters"] / 1609.344, 2)
        order = np.argsort(src, kind="stable")
        src, dst, dist = src[order], dst[order], dist[order]
        starts = np.flatnonzero(np.r_[True, src[1:] != src[:-1]])
        sizes = np.diff(np.r_[starts, len(src)])
        unique = src[starts]
        slots = cursor[src].astype(np.int64) + np.arange(len(src)) - np.repeat(starts, sizes)
        if np.any(slots >= offsets[src+1]):
            raise ValueError("Road counts differ from stage one")
        neighbors[slots] = dst
        weights[slots] = dist
        cursor[unique] += sizes.astype(np.int32)
        count += len(rows)
        if count % 5000000 == 0:
            print(f"Stored {count:,} segments", flush=True)
    if not np.array_equal(cursor, offsets[1:]):
        raise ValueError("Incomplete adjacency arrays")
    neighbors.flush()
    weights.flush()
    marker.write_text(str(count), encoding="ascii")
    print(f"Stage two complete: {count:,} segments, {total:,} adjacency entries", flush=True)

if __name__ == "__main__":
    main()
