import zipfile
from datetime import datetime, timedelta, timezone

import pytest
from shapely.geometry import box

from ais_visits.compare import load_days, score
from ais_visits.tracks import Vessel, load_vessels
from ais_visits.trips import find_trips, find_visits

SITE = box(0, 0, 1, 1)
START = datetime(2022, 3, 22, 10, 0, tzinfo=timezone.utc)
INSIDE, OUTSIDE = (0.5, 0.5), (5.0, 5.0)


def vessel(mmsi, *points):
    """points are (minutes after START, (lat, lon))"""
    return Vessel(mmsi, "31", [(START + timedelta(minutes=m), *place) for m, place in points])


def test_one_visit():
    v = vessel("A", (0, OUTSIDE), (10, INSIDE), (20, INSIDE), (30, OUTSIDE))
    (visit,) = find_visits(v, SITE)
    assert visit.enter == START + timedelta(minutes=10)
    assert visit.leave == START + timedelta(minutes=20)


def test_crossing_the_edge_twice_is_one_visit():
    v = vessel("A", (0, INSIDE), (10, OUTSIDE), (20, INSIDE))
    assert len(find_visits(v, SITE)) == 1


def test_coming_back_hours_later_is_a_second_visit():
    v = vessel("A", (0, INSIDE), (10, OUTSIDE), (200, INSIDE))
    assert len(find_visits(v, SITE)) == 2


def test_tug_and_scow_are_one_trip():
    trips = find_trips([vessel("TUG", (0, INSIDE)), vessel("SCOW", (5, INSIDE))], SITE)
    assert [trip.vessels for trip in trips] == [["SCOW", "TUG"]]


def test_two_tugs_hours_apart_are_two_trips():
    trips = find_trips([vessel("A", (0, INSIDE)), vessel("B", (180, INSIDE))], SITE)
    assert len(trips) == 2


def test_vessel_that_never_enters():
    assert find_trips([vessel("A", (0, OUTSIDE), (10, OUTSIDE))], SITE) == []


def test_loading_filters_by_box_and_type(tmp_path):
    path = tmp_path / "day.zip"
    lines = [
        "MMSI,BaseDateTime,LAT,LON,VesselType",
        "1,2022-03-22T10:05:00,0.5,0.5,31",
        "1,2022-03-22T10:00:00,0.4,0.4,31",
        "2,2022-03-22T11:00:00,0.5,0.5,70",
        "3,2022-03-22T12:00:00,9.0,9.0,31",
    ]
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("day.csv", "\n".join(lines))
    vessels, hours = load_vessels([path], (0, 0, 1, 1), {"31"})
    assert list(vessels) == ["1"]
    assert [fix[1] for fix in vessels["1"].fixes] == [0.4, 0.5]
    assert {h.hour for h in hours} == {10, 11}


def test_readme_numbers_match_the_data_file():
    result = score(load_days())
    assert (result["days"], result["logged"], result["matched"]) == (117, 146, 120)
    assert result["recall"] == pytest.approx(0.822, abs=0.001)
    assert result["mean_abs_error"] == pytest.approx(0.436, abs=0.001)
