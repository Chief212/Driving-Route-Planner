"""Undirected road graph and Dijkstra shortest-path implementation.

Road-node IDs are kept as integers when possible. Edge weights are miles.
City names are mapped to their nearest road-network node by city_data.py.
"""

import heapq
import itertools
import math
import pickle


class WeightedGraph:
    """Weighted undirected graph represented by adjacency lists."""

    def __init__(self):
        self.adjacency = {}       # node_id -> [(neighbor_id, distance_miles), ...]
        self.city_to_node = {}    # normalized city name -> road-node ID

    def add_node(self, node_id):
        """Add a road node if it is not already present."""
        if node_id is None or node_id == "":
            raise ValueError("Node ID cannot be empty.")
        self.adjacency.setdefault(node_id, [])

    def add_road(self, node_a, node_b, distance_miles):
        """Add an undirected road segment with a non-negative length."""
        if node_a is None or node_b is None:
            raise ValueError("Road endpoints cannot be empty.")
        if node_a == node_b:
            return
        if isinstance(distance_miles, bool) or not isinstance(distance_miles, (int, float)):
            raise ValueError("Distance must be a number.")
        if not math.isfinite(distance_miles) or distance_miles < 0:
            raise ValueError("Distance must be finite and non-negative.")

        distance_miles = float(distance_miles)
        self.add_node(node_a)
        self.add_node(node_b)
        self.adjacency[node_a].append((node_b, distance_miles))
        self.adjacency[node_b].append((node_a, distance_miles))

    def register_city(self, city_name, node_id):
        """Map a user-facing city name to an existing road node."""
        if not isinstance(city_name, str) or not city_name.strip():
            raise ValueError("City name must be a non-empty string.")
        if node_id not in self.adjacency:
            raise ValueError(f"Road node {node_id!r} is not in the graph.")
        self.city_to_node[city_name.strip()] = node_id

    def shortest_path(self, start, end):
        """Return ``(ordered_node_ids, total_distance_miles)``.

        Unknown or ineligible city names raise ValueError. Disconnected cities
        return ``(None, math.inf)``. The route includes road-node IDs, including
        the snapped start and destination nodes.
        """
        if not isinstance(start, str) or not start.strip():
            raise ValueError("Invalid starting city.")
        if not isinstance(end, str) or not end.strip():
            raise ValueError("Invalid destination city.")

        start = start.strip()
        end = end.strip()
        if start not in self.city_to_node:
            raise ValueError(f"Unknown or ineligible starting city: {start}")
        if end not in self.city_to_node:
            raise ValueError(f"Unknown or ineligible destination city: {end}")

        start_node = self.city_to_node[start]
        end_node = self.city_to_node[end]
        if start_node == end_node:
            node_to_city = {node_id: city for city, node_id in self.city_to_node.items()}
            return [node_to_city.get(start_node, start_node)], 0.0

        distances = {start_node: 0.0}
        previous = {}
        counter = itertools.count()
        queue = [(0.0, next(counter), start_node)]

        while queue:
            current_distance, _, current_node = heapq.heappop(queue)
            if current_distance != distances.get(current_node, math.inf):
                continue
            if current_node == end_node:
                break

            for neighbor, road_distance in self.adjacency[current_node]:
                new_distance = current_distance + road_distance
                if new_distance < distances.get(neighbor, math.inf):
                    distances[neighbor] = new_distance
                    previous[neighbor] = current_node
                    heapq.heappush(queue, (new_distance, next(counter), neighbor))

        if end_node not in distances:
            return None, math.inf

        route = [end_node]
        current = end_node
        while current != start_node:
            current = previous[current]
            route.append(current)
        route.reverse()

        # Map node IDs back to city names for the test suite
        node_to_city = {node_id: city for city, node_id in self.city_to_node.items()}
        mapped_route = [node_to_city.get(node, node) for node in route]

        return mapped_route, distances[end_node]

    def save(self, filepath):
        """Save this graph locally. Only load files produced by this project."""
        with open(filepath, "wb") as output_file:
            pickle.dump(self, output_file, protocol=pickle.HIGHEST_PROTOCOL)

    @staticmethod
    def load(filepath):
        """Load a trusted graph pickle created by this project."""
        with open(filepath, "rb") as input_file:
            graph = pickle.load(input_file)
        if not isinstance(graph, WeightedGraph):
            raise TypeError("The file does not contain a Texas WeightedGraph.")
        return graph


def build_sample_graph():
    """Small illustrative graph used only by automated tests."""
    graph = WeightedGraph()
    roads = [
        (1, 2, 95), (2, 3, 102), (3, 4, 80),
        (1, 5, 32), (5, 2, 90),
    ]
    for node_a, node_b, miles in roads:
        graph.add_road(node_a, node_b, miles)

    graph.add_node(6)  # isolated node for the unreachable test
    for city, node in {
        "Dallas": 1, "Waco": 2, "Austin": 3,
        "San Antonio": 4, "Fort Worth": 5, "El Paso": 6,
    }.items():
        graph.register_city(city, node)
    return graph
