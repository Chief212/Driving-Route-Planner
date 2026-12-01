"""Load the supplied Texas road-node and road-edge CSV files.

Expected columns:
  nodes: node_id, longitude, latitude
  roads: start_node, end_node, distance_meters, osm_way_id

The supplied network is treated as undirected, as confirmed for this project.
Only the Python standard library is required.
"""

import csv
import math
from collections import defaultdict
from decimal import Decimal, InvalidOperation

from routing import WeightedGraph

METERS_PER_MILE = 1609.344
# Texas-wide local planar approximation for indexing nearby coordinates.
_METERS_PER_DEG_LAT = 111_320.0
_METERS_PER_DEG_LON = 95_000.0


def parse_node_id(value):
    """Parse numeric OSM IDs without passing through floating point.

    Decimal handles text such as '12345' or '1.2345E4' exactly. IDs are
    returned as ints, avoiding Excel-style scientific-notation precision loss.
    """
    value = str(value).strip()
    if not value:
        raise ValueError("Encountered an empty road-node ID.")
    try:
        number = Decimal(value)
        if number.is_finite() and number == number.to_integral_value():
            return int(number)
    except InvalidOperation:
        pass
    return value


class RoadNodeIndex:
    """Uniform spatial grid for finding a nearby road node without extra packages."""

    def __init__(self, cell_size_m=5000):
        self.cell_size_m = float(cell_size_m)
        self.cells = defaultdict(list)
        self.node_count = 0

    @staticmethod
    def project(longitude, latitude):
        return (float(longitude) * _METERS_PER_DEG_LON,
                float(latitude) * _METERS_PER_DEG_LAT)

    def add(self, node_id, longitude, latitude):
        x, y = self.project(longitude, latitude)
        cell = (math.floor(x / self.cell_size_m), math.floor(y / self.cell_size_m))
        self.cells[cell].append((node_id, x, y))
        self.node_count += 1

    def nearest(self, longitude, latitude):
        """Return (node_id, distance_meters) for the nearest indexed node."""
        if not self.cells:
            raise ValueError("The road-node index is empty.")
        x, y = self.project(longitude, latitude)
        size = self.cell_size_m
        cx, cy = math.floor(x / size), math.floor(y / size)
        best_id = None
        best_squared = math.inf
        radius = 0

        while True:
            # Inspect only the newly exposed perimeter of the search square.
            for ix in range(cx - radius, cx + radius + 1):
                for iy in range(cy - radius, cy + radius + 1):
                    if radius and abs(ix - cx) != radius and abs(iy - cy) != radius:
                        continue
                    for node_id, node_x, node_y in self.cells.get((ix, iy), ()):
                        squared = (node_x - x) ** 2 + (node_y - y) ** 2
                        if squared < best_squared:
                            best_squared = squared
                            best_id = node_id

            if best_id is not None:
                left = x - (cx - radius) * size
                right = (cx + radius + 1) * size - x
                bottom = y - (cy - radius) * size
                top = (cy + radius + 1) * size - y
                distance_to_unsearched_area = min(left, right, bottom, top)
                if math.sqrt(best_squared) <= distance_to_unsearched_area:
                    return best_id, math.sqrt(best_squared)

            radius += 1


def load_node_index(nodes_csv, graph=None):
    """Read all road nodes and build a spatial index; optionally add graph nodes."""
    required = {"node_id", "longitude", "latitude"}
    index = RoadNodeIndex()
    with open(nodes_csv, newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        missing = required - set(reader.fieldnames or ())
        if missing:
            raise ValueError("Node CSV is missing columns: " + ", ".join(sorted(missing)))
        for line_number, row in enumerate(reader, start=2):
            try:
                node_id = parse_node_id(row["node_id"])
                longitude = float(row["longitude"])
                latitude = float(row["latitude"])
                if not (math.isfinite(longitude) and math.isfinite(latitude)):
                    raise ValueError("coordinates must be finite")
                if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
                    raise ValueError("coordinates are outside valid ranges")
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid node row {line_number}: {error}") from error
            index.add(node_id, longitude, latitude)
            if graph is not None:
                graph.add_node(node_id)
    return index


def load_road_graph(roads_csv, graph=None):
    """Load undirected road edges and convert distance_meters to miles."""
    graph = graph or WeightedGraph()
    required = {"start_node", "end_node", "distance_meters"}
    edge_count = 0
    with open(roads_csv, newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        missing = required - set(reader.fieldnames or ())
        if missing:
            raise ValueError("Road CSV is missing columns: " + ", ".join(sorted(missing)))
        for line_number, row in enumerate(reader, start=2):
            try:
                node_a = parse_node_id(row["start_node"])
                node_b = parse_node_id(row["end_node"])
                meters = float(row["distance_meters"])
                if not math.isfinite(meters) or meters < 0:
                    raise ValueError("distance_meters must be finite and non-negative")
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid road row {line_number}: {error}") from error
            graph.add_road(node_a, node_b, meters / METERS_PER_MILE)
            edge_count += 1
    return graph, edge_count
