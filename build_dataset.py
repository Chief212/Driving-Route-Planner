"""Build a reusable Texas routing graph from the supplied CSV datasets."""

import argparse
from pathlib import Path

from city_data import (
    connect_cities_to_graph,
    download_gazetteer,
    load_texas_city_locations,
    write_city_location_csv,
)
from road_data import load_node_index, load_road_graph
from routing import WeightedGraph


def main():
    parser = argparse.ArgumentParser(
        description="Build the Texas city-to-city shortest-distance graph."
    )
    parser.add_argument("--nodes", default="texas_roads/texas_nodes.csv",
                        help="CSV with node_id,longitude,latitude")
    parser.add_argument("--roads", default="texas_roads/texas_roads.csv",
                        help="CSV with start_node,end_node,distance_meters,osm_way_id")
    parser.add_argument("--cities", default="data/texas_cities.csv",
                        help="CSV with city,population_2025,state,estimate_year")
    parser.add_argument("--gazetteer", default="data/2025_Gaz_place_national.txt",
                        help="Extracted 2025 Census Places Gazetteer text file")
    parser.add_argument("--output", default="data/texas_routes.pkl",
                        help="Output graph pickle")
    parser.add_argument("--max-snap-distance", type=float, default=25000,
                        help="Maximum city-to-road-node snap distance in meters")
    args = parser.parse_args()

    for filename in (args.nodes, args.roads, args.cities):
        if not Path(filename).is_file():
            parser.error(f"Required CSV not found: {filename}")

    gazetteer_path = download_gazetteer(args.gazetteer)

    print("Reading road nodes and building spatial index...")
    graph = WeightedGraph()
    node_index = load_node_index(args.nodes)
    print(f"Loaded {node_index.node_count:,} road nodes.")

    print("Reading undirected road segments...")
    graph, edge_count = load_road_graph(args.roads, graph=graph)
    print(f"Loaded {edge_count:,} road segments ({edge_count * 2:,} directed adjacency entries).")

    print("Joining eligible city populations to the 2025 Census Gazetteer...")
    cities, unmatched = load_texas_city_locations(args.cities, gazetteer_path)
    print(f"Matched {len(cities):,} cities with population >= 5,000.")
    if unmatched:
        print(f"No exact Gazetteer match for {len(unmatched)} eligible cities:")
        print("  " + ", ".join(unmatched[:30]))

    locations_path = Path("data/texas_city_locations.csv")
    write_city_location_csv(cities, locations_path)

    print("Snapping city coordinates to nearest road nodes...")
    report = connect_cities_to_graph(
        graph, cities, node_index, max_snap_distance_m=args.max_snap_distance
    )
    print(f"Connected cities: {len(report['connected_cities']):,}")
    if report["skipped_cities"]:
        print("Skipped cities beyond snap limit:")
        for name, distance in report["skipped_cities"][:30]:
            print(f"  {name}: {distance:,.0f} m")

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    graph.save(output_path)
    print(f"Saved graph to {output_path}")
    print("Note: routes use undirected road segments and do not enforce one-way or turn restrictions.")


if __name__ == "__main__":
    main()
