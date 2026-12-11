# simplified-dynamic-line-rating

A small, self-contained example of **probabilistic dynamic line rating (DLR) along a transmission corridor**, with an interactive explainer page.

**Interactive page:** https://julialsimpson.github.io/simplified-dynamic-line-rating/ (served from `docs/` once GitHub Pages is turned on)

> This is a simplified teaching version of the research in *Probabilistic Dynamic Line Rating for an Offshore-Wind Export Corridor from a Multivariate Spatial Vine Copula: A Sunrise Wind Case Study* (J. L. Simpson et al., in preparation). It keeps the IEEE 738-2023 heat balance, the real corridor geometry, and the corridor statistic, and leaves out the HRRR weather and the vine copula. **Nothing this repository computes is a result of the paper.** The full reproduction repository will be released with the preprint.

## The idea in four sentences

A line's thermal rating is set jointly by wind speed, wind direction, and air temperature, and sensors sit on only a few of its spans. The corridor is rated by its weakest span, and which span is weakest moves with the weather. Because the line bends, the angle between wind and conductor differs from span to span, so geometry alone spreads the ratings out. And the corridor's 10th-percentile rating has to be computed from *joint* draws (the 10th percentile of the weakest span), not as the weakest of the per-span 10th percentiles, which silently assumes all spans have their bad hours together.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate      # or: conda env create -f environment.yml
pip install -r requirements.txt
python -m dlr_example.demo             # two short experiments (seconds)
python web/export_web_data.py          # refresh the JSON the interactive page reads
pytest -q                              # tests, including the IEEE 738 worked example
```

To view the page locally: `python -m http.server -d docs` and open http://localhost:8000.

## What is here

| Path | What it does |
|---|---|
| `dlr_example/ieee738.py` | IEEE Std 738-2023 steady-state ampacity: convection with K<sub>angle</sub>, radiation, solar gain (measured or from sun position). Reproduces the standard's 1025 A worked example. Trimmed from the research code. |
| `dlr_example/corridor.py` | Loads the routed centerline of line 138-882 (Holbrook – Ruland Road, 138 kV, 35.7 km) and places 13 rating points 2.98 km apart, each with its conductor bearing. |
| `dlr_example/corridor_rating.py` | Corridor quantile, the comonotone "min of per-span quantiles", and the Fréchet lower bound, with the bracket asserted. |
| `dlr_example/demo.py` | (1) Rates every point under one weather state as the wind turns 360°. (2) Shows the corridor statistic moving inside its bracket as cross-span correlation goes from 0 to 1. Writes `results/`. |
| `dlr_example/plots.py` | Static figures for the demo. |
| `data/line_138-882_geometry.geojson` | Routed centerline from OpenStreetMap (see `data/README.md`). |
| `web/export_web_data.py` | Writes `docs/data/corridor.json` so the page's geometry comes from this code. |
| `docs/` | The interactive page (plain HTML/SVG/JavaScript, no build step, no external libraries). |
| `tests/` | IEEE 738 validation, K<sub>angle</sub> range, bracket inequalities, geometry, JavaScript-vs-Python agreement. |

## The interactive page

1. **The same wind rates each span differently**: map of the 13 points and a bar chart of ampacity; sliders for wind direction, speed, air temperature, and sun; the weakest span is highlighted; optional "turn the wind" animation.
2. **Why direction is modeled**: the K<sub>angle</sub> curve with the selected point's current wind-to-conductor angle.
3. **The weakest span's 10th percentile is not the 10th percentile of the weakest span**: random joint draws with adjustable span count, correlation, and risk level; the corridor percentile, the per-span shortcut, and the Fréchet lower bound (illustrative draws, labeled as such).
4. **The approach**: clickable outline of the research method.

Sections for findings and limitations are marked `[PLACEHOLDER]` until the preprint posts. Per the website plan, the page will use only the corrected corridor statistic, and any megawatt figure will be labeled hypothetical.

### Linking from the personal site

The same figures are embedded directly on https://julialsimpson.github.io/research/dynamic-line-rating.html (copies of `docs/assets/*.js` and `docs/data/*.json` live in the website repository under `assets/interactive/`; copy changes across when the figures change). The JavaScript finds its data relative to its own location, so it works in both places unchanged.

To also serve this repository's standalone page, turn on Pages (Settings → Pages → Deploy from branch → `main` / `docs`); it is then at `https://julialsimpson.github.io/simplified-dynamic-line-rating/`. Anchors: `#corridor`, `#kangle`, `#frechet`, `#method`. To embed:

```html
<iframe src="https://julialsimpson.github.io/simplified-dynamic-line-rating/#corridor" width="100%" height="1100" loading="lazy" title="Dynamic line rating explainer"></iframe>
```

## Simplifications relative to the research version

| Research version | This example |
|---|---|
| HRRR sub-hourly weather at 13 points, 2023–2025 | Weather chosen with sliders, uniform along the line |
| Spatial R-vine over (wind speed, circular direction, temperature) × points; dependence regressed on separation and bearing difference | Equicorrelated Gaussian copula over lognormal span ampacities, for illustration only |
| Conditional simulation at 8 unmonitored points, 500 draws per hour | No prediction step |
| Scored against LIPA's stepped re-rating rule, interpolation, and nearest sensor | No scoring |
| Per-point worst-case frame within each hour | One weather state |

The bearing at each point is the line direction over ±250 m. It agrees with the bearings quoted in the paper draft (353° at point 0, 200° and 190° at points 8 and 9, 248–290° elsewhere) to within about 5°.

## Data and attribution

* Line geometry: © OpenStreetMap contributors, available under the Open Database License (ODbL). See `data/README.md`.
* IEEE Std 738-2023 is cited, not reproduced; the equations are implemented from the standard and referenced by equation number.

## Before making this repository public

* [ ] **DECISION:** code license (MIT is in `LICENSE` as a draft; BSD-3 is the alternative) and figure/text license (proposed CC-BY-4.0). The ODbL applies to `data/line_138-882_geometry.geojson` whatever is chosen.
* [ ] **DECISION:** co-authors in `CITATION.cff`, matching the paper.
* [ ] Confirm the OSM routing against HIFLD before relying on the geometry beyond illustration (open item in the research repository's provenance note).
* [ ] Turn on GitHub Pages (`main` / `docs`) and check the page on a phone.
* [ ] Replace the `[PLACEHOLDER]` sections once the preprint is posted.
