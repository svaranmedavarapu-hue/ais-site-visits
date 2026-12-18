"""Turn vessel tracks into trips to a site.

A tug towing a scow can show up as two vessels, and a vessel working near the edge of the
site can cross the line several times. Both would be overcounted, so there are two merges:

1. visits by the same vessel less than MERGE_GAP apart become one visit
2. visits by different vessels that start within GROUP_GAP of each other become one trip
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from shapely.geometry import Point
from shapely.prepared import prep

FIX_GAP = timedelta(minutes=30)  # longer silence inside the site ends the visit
MERGE_GAP = timedelta(minutes=90)
GROUP_GAP = timedelta(minutes=60)


@dataclass
class Visit:
    mmsi: str
    enter: datetime
    leave: datetime


@dataclass
class Trip:
    visits: list

    @property
    def enter(self):
        return self.visits[0].enter

    @property
    def leave(self):
        return max(visit.leave for visit in self.visits)

    @property
    def vessels(self):
        return sorted({visit.mmsi for visit in self.visits})


def find_visits(vessel, site):
    """Find each stretch of time that one vessel spent inside the site polygon."""
    site = prep(site)
    visits, current = [], None
    for time, lat, lon in vessel.fixes:
        if not site.contains(Point(lon, lat)):
            current = None
        elif current and time - current.leave <= FIX_GAP:
            current.leave = time
        else:
            current = Visit(vessel.mmsi, time, time)
            visits.append(current)

    merged = []
    for visit in visits:
        if merged and visit.enter - merged[-1].leave <= MERGE_GAP:
            merged[-1].leave = visit.leave
        else:
            merged.append(visit)
    return merged


def find_trips(vessels, site):
    visits = [visit for vessel in vessels for visit in find_visits(vessel, site)]
    visits.sort(key=lambda visit: visit.enter)
    trips = []
    for visit in visits:
        if trips and visit.enter - trips[-1].enter <= GROUP_GAP:
            trips[-1].visits.append(visit)
        else:
            trips.append(Trip([visit]))
    return trips
