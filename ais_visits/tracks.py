"""Read vessel tracks from the daily AIS files published by MarineCadastre."""

import csv
import io
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Vessel:
    mmsi: str
    type_code: str
    fixes: list = field(default_factory=list)  # (time, lat, lon)


def _rows(path):
    with zipfile.ZipFile(path) as archive:
        name = next(n for n in archive.namelist() if n.endswith(".csv"))
        with archive.open(name) as raw:
            yield from csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", newline=""))


def load_vessels(paths, box, types):
    """Read one or more daily zips into {mmsi: Vessel}, keeping fixes inside the box.

    A day is about 8 million rows, so rows are streamed and dropped early. Days are joined
    per vessel, so a visit that runs past midnight stays in one piece. Also returns the set
    of UTC hours with at least one fix from any vessel, which shows when a receiver was up.
    """
    west, south, east, north = box
    vessels, hours = {}, set()
    for path in paths:
        for row in _rows(path):
            lat, lon = float(row["LAT"]), float(row["LON"])
            if not (south <= lat <= north and west <= lon <= east):
                continue
            time = datetime.fromisoformat(row["BaseDateTime"]).replace(tzinfo=timezone.utc)
            hours.add(time.replace(minute=0, second=0))
            if row["VesselType"] not in types:
                continue
            mmsi = row["MMSI"]
            vessels.setdefault(mmsi, Vessel(mmsi, row["VesselType"])).fixes.append((time, lat, lon))
    for vessel in vessels.values():
        vessel.fixes.sort()
    return vessels, hours
