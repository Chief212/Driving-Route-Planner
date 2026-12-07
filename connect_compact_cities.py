"""Connect Census city locations using the original planar distance metric."""
import csv
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from build_compact_dataset import chunks, indices

def main():
    root = Path("data/compact_work")
    if not (root / "edges_complete").is_file():
        raise RuntimeError("Complete stage two first")
    ids = np.load(root / "node_ids.npy", mmap_mode="r")
    with open("data/texas_city_locations.csv", newline="", encoding="utf-8-sig") as f:
        cities = list(csv.DictReader(f))
    if not cities:
        raise ValueError("No city locations")
    points = np.array([(float(c["longitude"])*95000, float(c["latitude"])*111320) for c in cities])
    best = np.full(len(cities), np.inf)
    chosen = np.zeros(len(cities), dtype=np.int64)
    dtype = np.dtype([("id", np.int64), ("lon", np.float64), ("lat", np.float64)])
    for rows in chunks("texas_roads/texas_nodes.csv", dtype, (0,1,2)):
        coords = np.column_stack((rows["lon"]*95000, rows["lat"]*111320))
        distances, positions = cKDTree(coords).query(points)
        better = distances < best
        best[better] = distances[better]
        chosen[better] = rows["id"][positions[better]]
    mapping = {}
    for c, node, distance in zip(cities, chosen, best):
        if distance <= 25000:
            indices(ids, np.array([node]))
            mapping[c["city"]] = int(node)
        else:
            print("Skipped", c["city"], distance)
    (root / "cities.json").write_text(json.dumps(mapping, indent=2), encoding="utf-8")
    print(f"Connected {len(mapping):,} cities", flush=True)

if __name__ == "__main__":
    main()
