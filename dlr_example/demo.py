"""
demo.py — two short experiments that carry the paper's two transferable ideas.

Created: 2026-12-11
Goal:
    (1) Geometry: rate all thirteen corridor points under the SAME weather while
        the wind direction turns through 360 degrees. Ratings differ from span
        to span only because the line bends, and the weakest span moves.
    (2) Statistic: for joint ampacity draws whose cross-span correlation goes
        from 0 to 1, compare the corridor 10th percentile with the minimum of
        per-span 10th percentiles and with the Frechet lower bound.

Inputs:  data/line_138-882_geometry.geojson
Outputs: results/bearing_sweep.csv, results/frechet_sweep.csv,
         results/bearing_sweep.png, results/frechet_sweep.png

Usage:
    python -m dlr_example.demo

Decisions and assumptions:
    # ASSUMPTION (illustrative): experiment 1 uses one fixed weather state
    #   (30 C, 2 m/s, 1000 W/m^2 normal to the conductor) at every point.
    # ASSUMPTION (illustrative): experiment 2 uses lognormal span ampacities
    #   joined by an equicorrelated Gaussian copula; medians come from
    #   experiment 1 at a southwest wind, spread 25%. No HRRR data, no vine.
    # LIMITATION: neither experiment is a result of the paper. The paper fits
    #   a spatial vine copula to HRRR weather and scores it on held-out years.

Modifications: (none)
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from .corridor import MONITORED, load_corridor
from .corridor_rating import bracket, gaussian_copula_draws
from .ieee738 import Conductor, ampacity, solar_gain_measured, wind_conductor_angle

ROOT = Path(__file__).resolve().parents[1]
WEATHER = {"air_temp_C": 30.0, "wind_ms": 2.0, "irradiance_W_m2": 1000.0}


def bearing_sweep(cor, cond, directions=np.arange(0, 360, 5)):
    qs = solar_gain_measured(WEATHER["irradiance_W_m2"], cond)
    rows = []
    for wd in directions:
        phi = wind_conductor_angle(wd, cor.bearing_deg)
        A = ampacity(WEATHER["air_temp_C"], WEATHER["wind_ms"], phi, qs, cond)
        rows.append({"wind_from_deg": int(wd), **{f"span_{k}": round(float(a), 1) for k, a in enumerate(A)},
                     "corridor_min": round(float(A.min()), 1), "critical_span": int(A.argmin())})
    return rows


def frechet_sweep(medians, spread=0.25, p=0.10, rhos=np.linspace(0, 1, 11)):
    rows = []
    for rho in rhos:
        A = gaussian_copula_draws(medians, [spread] * len(medians), rho, n=20_000, seed=1)
        rows.append({"rho": round(float(rho), 2), **{k: round(v, 1) for k, v in bracket(A, p).items()}})
    return rows


def run(out=ROOT / "results"):
    out.mkdir(exist_ok=True)
    cor, cond = load_corridor(), Conductor()
    sweep = bearing_sweep(cor, cond)
    sw = next(r for r in sweep if r["wind_from_deg"] == 225)
    medians = [sw[f"span_{k}"] for k in range(cor.n)]
    fre = frechet_sweep(medians)
    for name, rows in (("bearing_sweep.csv", sweep), ("frechet_sweep.csv", fre)):
        with open(out / name, "w", newline="") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    try:
        from .plots import plot_bearing_sweep, plot_frechet
        plot_bearing_sweep(sweep, cor, out / "bearing_sweep.png")
        plot_frechet(fre, out / "frechet_sweep.png")
    except ImportError:
        print("matplotlib not installed; skipped figures")
    crit = {r["critical_span"] for r in sweep}
    print(f"corridor {cor.length_km:.2f} km, {cor.n} points; monitored {MONITORED}")
    print("bearings:", np.round(cor.bearing_deg).astype(int).tolist())
    print(f"weakest span over a full turn of the wind: {sorted(crit)}")
    for r in fre[::5]:
        print(r)
    return sweep, fre


if __name__ == "__main__":
    run()
