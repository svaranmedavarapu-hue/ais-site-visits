"""List trips to a site: python -m ais_visits AIS_2022_03_21.zip AIS_2022_03_22.zip"""

import argparse
import json

from shapely.geometry import shape

from .tracks import load_vessels
from .trips import find_trips

# AIS ship types: towing (21, 22, 31, 32, 52), dredging (33), or not reported
WORK_VESSELS = {"21", "22", "31", "32", "52", "33", ""}
MARGIN = 0.1  # degrees read around the site


def main():
    parser = argparse.ArgumentParser(prog="ais_visits", description=__doc__)
    parser.add_argument("files", nargs="+", help="MarineCadastre daily AIS zips")
    parser.add_argument("--site", default="data/iosn.geojson", help="GeoJSON polygon")
    args = parser.parse_args()

    with open(args.site) as f:
        site = shape(json.load(f)["geometry"])
    west, south, east, north = site.bounds
    box = (west - MARGIN, south - MARGIN, east + MARGIN, north + MARGIN)

    vessels, _hours = load_vessels(args.files, box, WORK_VESSELS)
    trips = find_trips(vessels.values(), site)
    for trip in trips:
        minutes = (trip.leave - trip.enter).total_seconds() / 60
        names = " + ".join(trip.vessels)
        print(f"{trip.enter:%Y-%m-%d %H:%M} UTC  {minutes:4.0f} min  {names}")
    print(f"{len(trips)} trips")


if __name__ == "__main__":
    main()
