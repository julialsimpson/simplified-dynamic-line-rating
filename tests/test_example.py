"""
test_example.py — fast checks for the simplified DLR example.

Created: 2026-12-11
Goal:    The rating reproduces the IEEE 738-2023 worked example; K_angle has its
         documented range; the corridor statistic stays inside its bracket; the
         corridor geometry matches the routed line; the JavaScript mirror of the
         heat balance agrees with the Python.
Modifications: (none)
"""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from dlr_example.corridor import load_corridor
from dlr_example.corridor_rating import bracket, gaussian_copula_draws
from dlr_example.ieee738 import Conductor, ampacity, k_angle, solar_gain_position

ROOT = Path(__file__).resolve().parents[1]


def test_ieee738_worked_example():
    # IEEE Std 738-2023 Sec. 4.6.1: Drake at 100 C, 40 C air, 0.61 m/s perpendicular,
    # latitude 30 N, 10 June, 11:00 solar time, line running east-west -> about 1025 A.
    c = Conductor(T_max_C=100.0)
    qs = solar_gain_position(c, 30, 161, 11, 90)
    assert abs(float(ampacity(40, 0.61, 90, qs, c)) - 1025) < 1.0


def test_k_angle_range():
    assert np.isclose(k_angle(0), 0.388, atol=1e-3)
    assert np.isclose(k_angle(90), 1.0, atol=1e-3)
    assert np.all(np.diff(k_angle(np.arange(0, 91))) > 0)


def test_bracket_holds_for_any_correlation():
    for rho in (0, 0.3, 0.7, 1.0):
        A = gaussian_copula_draws([1100, 1200, 1300, 1400], [0.25] * 4, rho, n=5000)
        b = bracket(A)
        assert b["frechet_lower"] <= b["corridor_quantile"] <= b["comonotone"] + 1e-9


def test_corridor_geometry():
    cor = load_corridor()
    assert abs(cor.length_km - 35.71) < 0.05
    assert np.allclose(np.diff(cor.distance_km), 2.976, atol=0.01)
    b = cor.bearing_deg
    assert 345 < b[0] < 360 and 180 < b[8] < 205 and 180 < b[9] < 200


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_javascript_rating_matches_python():
    js = (ROOT / "docs" / "assets" / "dlr.js").read_text()
    block = js[js.index("const COND"):js.index("/* sequential")]
    cases = [(30, 2.0, 45.0, 1000.0), (-5, 6.0, 90.0, 0.0), (35, 0.61, 10.0, 800.0)]
    call = ";".join(f"console.log(ampacity({a},{b},{c},{d}))" for a, b, c, d in cases)
    out = subprocess.run(["node", "-e", block + call], capture_output=True, text=True, check=True).stdout.split()
    c = Conductor()
    for (Ta, V, phi, irr), j in zip(cases, out):
        p = float(ampacity(Ta, V, phi, c.absorptivity * irr * c.diameter_m, c))
        assert np.isclose(float(j), p, rtol=1e-9)


def test_web_data_matches_code():
    data = json.loads((ROOT / "docs" / "data" / "corridor.json").read_text())
    cor = load_corridor()
    assert [p["bearing"] for p in data["points"]] == [round(float(b), 1) for b in cor.bearing_deg]
