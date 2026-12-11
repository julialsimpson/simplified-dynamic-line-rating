"""
export_web_data.py — write the JSON the interactive page reads.

Created: 2026-12-11
Goal:    Every geometric number on the page (points, distances, bearings, static
         rating) is generated here from the repository's own code.
Inputs:  data/line_138-882_geometry.geojson
Outputs: docs/data/corridor.json

Modifications: (none)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlr_example.corridor import MONITORED, load_corridor  # noqa: E402
from dlr_example.ieee738 import Conductor, ampacity, solar_gain_measured  # noqa: E402


def main():
    cor, c = load_corridor(), Conductor()
    static = float(ampacity(40.0, 0.61, 90.0, solar_gain_measured(1000.0, c), c))
    out = {
        "line": np.round(cor.line_lonlat, 5).tolist(),
        "length_km": round(cor.length_km, 2),
        "points": [{"i": i, "lon": round(float(cor.lon[i]), 5), "lat": round(float(cor.lat[i]), 5),
                    "km": round(float(cor.distance_km[i]), 2), "bearing": round(float(cor.bearing_deg[i]), 1),
                    "monitored": i in MONITORED} for i in range(cor.n)],
        "terminals": {"east": "Holbrook", "west": "Ruland Road"},
        "conductor": {k: getattr(c, k) for k in ("name", "diameter_m", "R_low_ohm_per_m", "R_high_ohm_per_m",
                                                  "T_low_C", "T_high_C", "emissivity", "absorptivity", "T_max_C")},
        "static_rating_A": round(static, 1),
        "static_rating_weather": "40 °C, 0.61 m/s perpendicular, 1000 W/m²",
        "attribution": "Line geometry © OpenStreetMap contributors (ODbL), way ref=138-882",
    }
    dest = ROOT / "docs" / "data"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "corridor.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    print(f"wrote {dest/'corridor.json'}; static rating {static:.1f} A")


if __name__ == "__main__":
    main()
