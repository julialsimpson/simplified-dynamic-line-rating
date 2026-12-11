# Data

## line_138-882_geometry.geojson

Routed centerline of the Long Island Power Authority's Holbrook – Ruland Road 138 kV line (138-882), as a GeoJSON LineString in WGS84 (`[longitude, latitude]`), 205 vertices, 35.71 km routed.

* **Source:** OpenStreetMap, ways tagged `ref=138-882`, retrieved 2026-07-01 through the Overpass API. Six through-segments stitched east to west; a substation-yard spur at the Holbrook end excluded; one 45.7 m digitizing gap bridged by a straight segment. Coordinates rounded to 5 decimal places (about 1 m).
* **License:** © OpenStreetMap contributors. Available under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). If you redistribute this file or a derivative database, keep this attribution and the ODbL.
* **Open check:** an independent overlay against the HIFLD Electric Power Transmission Lines layer has not been done yet.
* **Use here:** `dlr_example/corridor.py` places 13 equally spaced rating points along the line and computes each point's conductor bearing. The interactive page draws the line and points from `docs/data/corridor.json`, which `web/export_web_data.py` writes from this file.
