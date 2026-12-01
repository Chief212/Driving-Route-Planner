"""Join Texas population estimates to 2025 Census Gazetteer coordinates."""

import csv
import io
import math
import urllib.request
import zipfile
from pathlib import Path

from road_data import RoadNodeIndex

GAZETTEER_URL = (
    "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/"
    "2025_Gazetteer/2025_Gaz_place_national.zip"
)


def normalize_place_name(name):
    """Normalize whitespace/case while preserving legal place-type suffixes."""
    return " ".join(str(name).strip().casefold().split())


def download_gazetteer(destination):
    """Download and extract the official 2025 national Places Gazetteer file."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        return destination

    request = urllib.request.Request(
        GAZETTEER_URL,
        headers={"User-Agent": "TexasRoutePlanner/1.0 (academic project)"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        archive_bytes = response.read()

    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        text_files = [name for name in archive.namelist() if name.lower().endswith(".txt")]
        if not text_files:
            raise ValueError("The Census Gazetteer ZIP did not contain a text file.")
        # The national ZIP contains one place table.
        with archive.open(text_files[0]) as source, open(destination, "wb") as output:
            output.write(source.read())
    return destination


def load_texas_city_locations(cities_csv, gazetteer_txt, minimum_population=5000):
    """Return eligible Texas cities with Gazetteer representative coordinates.

    Input city CSV columns: city,population_2025,state,estimate_year.
    Gazetteer is pipe-delimited and supplies USPS, NAME, INTPTLAT, INTPTLONG.
    Matching is exact after case/whitespace normalization; no fuzzy name joins.
    """
    gazetteer_by_name = {}
    with open(gazetteer_txt, newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source, delimiter="|")
        required = {"USPS", "NAME", "INTPTLAT", "INTPTLONG"}
        missing = required - set(reader.fieldnames or ())
        if missing:
            raise ValueError("Gazetteer is missing columns: " + ", ".join(sorted(missing)))
        for row in reader:
            if row["USPS"].strip().upper() != "TX":
                continue
            key = normalize_place_name(row["NAME"])
            gazetteer_by_name.setdefault(key, []).append(row)

    eligible = []
    unmatched = []
    duplicates = []
    with open(cities_csv, newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        required = {"city", "population_2025", "state", "estimate_year"}
        missing = required - set(reader.fieldnames or ())
        if missing:
            raise ValueError("City CSV is missing columns: " + ", ".join(sorted(missing)))

        for line_number, row in enumerate(reader, start=2):
            if row["state"].strip().upper() != "TX":
                continue
            try:
                population = int(row["population_2025"])
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid population on city CSV row {line_number}.") from error
            if population < minimum_population:
                continue

            city = row["city"].strip()
            matches = gazetteer_by_name.get(normalize_place_name(city), [])
            if not matches:
                unmatched.append(city)
                continue
            if len(matches) > 1:
                duplicates.append(city)
                continue

            gaz = matches[0]
            latitude = float(gaz["INTPTLAT"])
            longitude = float(gaz["INTPTLONG"])
            if not (math.isfinite(latitude) and math.isfinite(longitude)):
                unmatched.append(city)
                continue
            eligible.append({
                "city": city,
                "population_2025": population,
                "state": "TX",
                "estimate_year": row["estimate_year"].strip(),
                "latitude": latitude,
                "longitude": longitude,
                "gazetteer_geoid": gaz.get("GEOID", "").strip(),
            })

    if duplicates:
        raise ValueError(
            "More than one Texas Gazetteer place matched these names; disambiguate: "
            + ", ".join(duplicates[:20])
        )
    if not eligible:
        raise ValueError("No eligible Texas cities matched the Census Gazetteer.")
    return eligible, unmatched


def connect_cities_to_graph(graph, cities, node_index, max_snap_distance_m=25000):
    """Snap each eligible city point to its nearest road node and register it."""
    connected = []
    skipped = []
    for city in cities:
        node_id, snap_distance = node_index.nearest(city["longitude"], city["latitude"])
        if snap_distance > max_snap_distance_m:
            skipped.append((city["city"], snap_distance))
            continue
        if node_id not in graph.adjacency:
            # A node may exist in the node CSV but have no road edge.
            graph.add_node(node_id)
        graph.register_city(city["city"], node_id)
        connected.append((city["city"], snap_distance))
    return {"connected_cities": connected, "skipped_cities": skipped}


def write_city_location_csv(cities, output_path):
    """Write the joined population/coordinate table for reproducibility."""
    fields = ["city", "population_2025", "state", "estimate_year",
              "latitude", "longitude", "gazetteer_geoid"]
    with open(output_path, "w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(cities)
