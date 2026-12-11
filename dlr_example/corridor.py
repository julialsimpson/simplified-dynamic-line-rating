"""
corridor.py — the study corridor as thirteen rating points with conductor bearings.

Created: 2026-12-11
Goal:
    Load the routed centerline of the Holbrook - Ruland Road 138 kV line
    (138-882, Long Island, NY), place thirteen points at equal distance along
    it, and give each point its conductor bearing.

Inputs:  data/line_138-882_geometry.geojson (OpenStreetMap, ODbL)
Outputs: Corridor with lon, lat, distance_km, bearing_deg per point.

Decisions and assumptions:
    # DECISION: 13 points, equally spaced along the routed line, ordered from
    #   Holbrook (east, point 0) to Ruland Road (west, point 12), as in the paper.
    # DECISION: bearing = direction of the line between points 250 m before
    #   and after each rating point (clipped at the ends), in degrees clockwise
    #   from north. A conductor is an axis, so only bearing mod 180 matters to
    #   the rating.
    # ASSUMPTION: local equirectangular projection; errors are far below the
    #   3 km weather grid the research version uses.
    # SOURCE: OpenStreetMap way ref=138-882, retrieved 2026-07-01 via Overpass
    #   (see data/line_138-882_geometry_provenance.md). (c) OpenStreetMap contributors, ODbL.

Modifications: (none)
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[1] / "data"
R_EARTH_KM = 6371.0088
MONITORED = (0, 3, 6, 9, 12)   # the five-sensor configuration of the paper's headline results


@dataclass
class Corridor:
    lon: np.ndarray
    lat: np.ndarray
    distance_km: np.ndarray
    bearing_deg: np.ndarray
    line_lonlat: np.ndarray
    length_km: float

    @property
    def n(self):
        return len(self.lon)


def _xy_km(lon, lat, lat0):
    x = np.radians(lon) * R_EARTH_KM * np.cos(np.radians(lat0))
    y = np.radians(lat) * R_EARTH_KM
    return x, y


def load_corridor(n_points=13, window_km=0.25, path=DATA / "line_138-882_geometry.geojson"):
    g = json.loads(Path(path).read_text())
    coords = np.asarray(g["features"][0]["geometry"]["coordinates"], float)
    lon, lat = coords[:, 0], coords[:, 1]
    x, y = _xy_km(lon, lat, lat.mean())
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    L = s[-1]
    d = np.linspace(0, L, n_points)
    interp = lambda arr, q: np.interp(q, s, arr)  # noqa: E731
    px, py = interp(x, d), interp(y, d)
    a = np.clip(d - window_km, 0, L)
    b = np.clip(d + window_km, 0, L)
    dx = interp(x, b) - interp(x, a)
    dy = interp(y, b) - interp(y, a)
    bearing = (np.degrees(np.arctan2(dx, dy)) + 360) % 360
    return Corridor(lon=interp(lon, d), lat=interp(lat, d), distance_km=d,
                    bearing_deg=bearing, line_lonlat=coords, length_km=float(L))
