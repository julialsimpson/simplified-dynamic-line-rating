/*
  dlr.js — interactive figures for the simplified dynamic line rating page.
  Created 2026-12-11. Geometry comes from docs/data/corridor.json (web/export_web_data.py).
  The heat balance below mirrors dlr_example/ieee738.py; tests/test_example.py checks they agree.
*/
import { el, scale, ticks, axes, tip, clear } from './charts.js';

const C = { s1: '#1E73A8', s2: '#C8553D', s3: '#8E5BB0', ink: '#3A3C22', grid: '#E6DCCB', paper: '#FAF3EA', olive: '#6B6D43', muted: '#5A5C36' };

/* ---------- IEEE 738-2023 steady state (mirror of ieee738.py) ---------- */
const COND = { D: 0.02814, Rlo: 7.283e-5, Rhi: 8.688e-5, Tlo: 25, Thi: 75, eps: 0.8, alpha: 0.8, Tmax: 95 };
function kAngle(phiDeg) {
  let phi = Math.abs(phiDeg) % 180; if (phi > 90) phi = 180 - phi;
  const p = (phi * Math.PI) / 180;
  return 1.194 - Math.cos(p) + 0.194 * Math.cos(2 * p) + 0.368 * Math.sin(2 * p);
}
function windConductorAngle(windFrom, bearing) { let d = Math.abs((((windFrom - bearing) % 180) + 180) % 180); return d > 90 ? 180 - d : d; }
function ampacity(Ta, V, phi, irradiance, c = COND) {
  const Ts = c.Tmax, Tf = (Ts + Ta) / 2, dT = Ts - Ta;
  const rho = 1.293 / (1 + 0.00367 * Tf);
  const mu = (1.458e-6 * (Tf + 273) ** 1.5) / (Tf + 383.4);
  const k = 2.424e-2 + 7.477e-5 * Tf - 4.407e-9 * Tf * Tf;
  const qcn = 3.645 * Math.sqrt(rho) * c.D ** 0.75 * Math.max(dT, 0) ** 1.25;
  const Re = Math.max((c.D * rho * V) / mu, 1e-9), K = kAngle(phi);
  const forced = V <= 0 ? 0 : Math.max(K * (1.01 + 1.35 * Re ** 0.52) * k * dT, K * 0.754 * Re ** 0.6 * k * dT);
  const qc = Math.max(qcn, forced);
  const qr = 17.8 * c.D * c.eps * (((Ts + 273) / 100) ** 4 - ((Ta + 273) / 100) ** 4);
  const qs = c.alpha * irradiance * c.D;
  const R = ((c.Rhi - c.Rlo) / (c.Thi - c.Tlo)) * (Ts - c.Tlo) + c.Rlo;
  const q = qc + qr - qs;
  return q > 0 ? Math.sqrt(q / R) : NaN;
}

/* sequential single-hue ramp, light -> dark */
const lerp = (a, b, t) => Math.round(a + (b - a) * t);
function seq(t) { t = Math.max(0, Math.min(1, t)); const a = [207, 227, 240], b = [11, 63, 99]; return `rgb(${lerp(a[0], b[0], t)},${lerp(a[1], b[1], t)},${lerp(a[2], b[2], t)})`; }

const svgPoint = (svg, e) => { const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; return p.matrixTransform(svg.getScreenCTM().inverse()); };

async function main() {
  const cor = await (await fetch(new URL('../data/corridor.json', import.meta.url))).json();
  const P = cor.points;
  let selected = 8;

  /* projection */
  const lons = cor.line.map((d) => d[0]), lats = cor.line.map((d) => d[1]);
  const lat0 = (Math.min(...lats) + Math.max(...lats)) / 2, kx = Math.cos((lat0 * Math.PI) / 180);
  const [lo0, lo1, la0, la1] = [Math.min(...lons), Math.max(...lons), Math.min(...lats), Math.max(...lats)];
  const W = 640, H = 300, pad = 40;
  const sc = Math.min((W - 2 * pad) / ((lo1 - lo0) * kx), (H - 2 * pad) / (la1 - la0));
  const ox = pad + ((W - 2 * pad) - (lo1 - lo0) * kx * sc) / 2, oy = pad + ((H - 2 * pad) - (la1 - la0) * sc) / 2;
  const px = (lon) => ox + (lon - lo0) * kx * sc, py = (lat) => oy + (la1 - lat) * sc;
  const kmPerPx = 111.32 / sc;

  const ids = ['wd', 'ws', 'ta', 'sun'], units = { wd: '°', ws: ' m/s', ta: ' °C', sun: ' W/m²' };
  const val = () => Object.fromEntries(ids.map((i) => [i, +document.getElementById(i).value]));
  const compass = (d) => ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][Math.round(d / 45) % 8];
  const staticA = ampacity(40, 0.61, 90, 1000);

  const map = document.getElementById('map'), bars = document.getElementById('bars');
  function draw() {
    const v = val();
    ids.forEach((i) => { document.getElementById(`${i}-o`).textContent = i === 'wd' ? `${v.wd}° (${compass(v.wd)})` : v[i] + units[i]; });
    const rows = P.map((p) => { const phi = windConductorAngle(v.wd, p.bearing); return { ...p, phi, K: kAngle(phi), A: ampacity(v.ta, v.ws, phi, v.sun) }; });
    const amin = Math.min(...rows.map((r) => r.A)), amax = Math.max(...rows.map((r) => r.A));
    const weakest = rows.findIndex((r) => r.A === amin);

    /* map */
    clear(map);
    el('path', { d: cor.line.map((d, i) => `${i ? 'L' : 'M'}${px(d[0]).toFixed(1)},${py(d[1]).toFixed(1)}`).join(''), fill: 'none', stroke: '#ABA66F', 'stroke-width': 3, 'stroke-linejoin': 'round' }, map);
    const t1 = el('text', { x: px(P[0].lon) + 12, y: py(P[0].lat) - 10, 'font-size': 13 }, map); t1.textContent = cor.terminals.east;
    const t2 = el('text', { x: px(P[12].lon) - 6, y: py(P[12].lat) + 28, 'text-anchor': 'start', 'font-size': 13 }, map); t2.textContent = cor.terminals.west;
    rows.forEach((r) => {
      const x = px(r.lon), y = py(r.lat), isW = r.i === weakest;
      // conductor axis tick
      const b = (r.bearing * Math.PI) / 180, L = 11;
      el('line', { x1: x - L * Math.sin(b), y1: y + L * Math.cos(b), x2: x + L * Math.sin(b), y2: y - L * Math.cos(b), stroke: C.ink, 'stroke-width': 1.2, opacity: 0.5 }, map);
      const c = el('circle', { cx: x, cy: y, r: isW ? 10 : 8, fill: isW ? C.s2 : seq((r.A - 700) / 1100), stroke: r.monitored ? C.ink : C.paper, 'stroke-width': r.monitored ? 2.2 : 1.5 }, map);
      const lab = el('text', { x, y: y - 14, 'text-anchor': 'middle', 'font-size': 10, fill: C.muted }, map); lab.textContent = r.i;
      c.style.cursor = 'pointer';
      c.addEventListener('mousemove', (e) => tip(`<b>Point ${r.i}</b> (${r.monitored ? 'monitored' : 'predicted'})<br>${r.km} km from Holbrook<br>conductor bearing ${r.bearing.toFixed(0)}°<br>wind-to-conductor angle ${r.phi.toFixed(0)}°, K<sub>angle</sub> ${r.K.toFixed(2)}<br><b>${r.A.toFixed(0)} A</b>${isW ? ' (weakest)' : ''}`, e));
      c.addEventListener('mouseleave', () => tip());
      c.addEventListener('click', () => { selected = r.i; document.getElementById('kp').value = r.i; drawK(); });
    });
    /* wind arrow (points downwind) and north */
    const cx = 700, cy = 70, R = 34;
    el('circle', { cx, cy, r: R, fill: 'none', stroke: C.grid, 'stroke-width': 1.5 }, map);
    const n = el('text', { x: cx, y: cy - R - 6, 'text-anchor': 'middle', 'font-size': 11 }, map); n.textContent = 'N';
    const a = ((v.wd + 180) * Math.PI) / 180;
    const x0 = cx - R * Math.sin(a) * 0.85, y0 = cy + R * Math.cos(a) * 0.85, x1 = cx + R * Math.sin(a) * 0.85, y1 = cy - R * Math.cos(a) * 0.85;
    el('line', { x1: x0, y1: y0, x2: x1, y2: y1, stroke: C.ink, 'stroke-width': 2.5 }, map);
    const ah = 8, ang = Math.atan2(y1 - y0, x1 - x0);
    el('path', { d: `M${x1},${y1}L${x1 - ah * Math.cos(ang - 0.45)},${y1 - ah * Math.sin(ang - 0.45)}L${x1 - ah * Math.cos(ang + 0.45)},${y1 - ah * Math.sin(ang + 0.45)}Z`, fill: C.ink }, map);
    const wl = el('text', { x: cx, y: cy + R + 16, 'text-anchor': 'middle', 'font-size': 11 }, map); wl.textContent = 'wind';
    /* scale bar: 5 km */
    const sb = 5 / kmPerPx;
    el('line', { x1: 40, x2: 40 + sb, y1: 300, y2: 300, stroke: C.ink, 'stroke-width': 2 }, map);
    const sbt = el('text', { x: 40 + sb / 2, y: 292, 'text-anchor': 'middle', 'font-size': 11 }, map); sbt.textContent = '5 km';
    const att = el('text', { x: 755, y: 325, 'text-anchor': 'end', 'font-size': 9, fill: C.muted }, map); att.textContent = '© OpenStreetMap contributors';

    /* bars */
    clear(bars);
    const x = scale(-0.6, 12.6, 70, 740), y = scale(0, Math.max(1600, Math.ceil(amax / 200) * 200), 210, 15);
    axes(bars, x, y, { xlabel: 'Rating point (0 = Holbrook, 12 = Ruland Road)', ylabel: 'Ampacity (A)', xt: [...Array(13).keys()] });
    rows.forEach((r) => {
      const bw = 30, isW = r.i === weakest;
      const rect = el('rect', { x: x(r.i) - bw / 2, y: y(r.A), width: bw, height: y(0) - y(r.A), rx: 4, fill: isW ? C.s2 : seq((r.A - 700) / 1100) }, bars);
      rect.addEventListener('mousemove', (e) => tip(`Point ${r.i}: <b>${r.A.toFixed(0)} A</b><br>K<sub>angle</sub> ${r.K.toFixed(2)}`, e));
      rect.addEventListener('mouseleave', () => tip());
    });
    el('line', { x1: 70, x2: 740, y1: y(staticA), y2: y(staticA), stroke: C.ink, 'stroke-dasharray': '6 4', 'stroke-width': 1.5 }, bars);
    const sl = el('text', { x: 738, y: y(staticA) + 16, 'text-anchor': 'end', 'font-size': 11, class: 'halo' }, bars); sl.textContent = `static rating ${staticA.toFixed(0)} A`;
    el('line', { x1: 70, x2: 740, y1: y(amin), y2: y(amin), stroke: C.s2, 'stroke-width': 1.5 }, bars);

    document.getElementById('readout').innerHTML = `
      <div><b>${amin.toFixed(0)} A</b><span>corridor rating (weakest point)</span></div>
      <div><b>point ${weakest}</b><span>weakest point, ${P[weakest].monitored ? 'monitored' : 'not monitored'}</span></div>
      <div><b>${(amax - amin).toFixed(0)} A</b><span>spread between strongest and weakest point</span></div>
      <div><b>${((amin / staticA - 1) * 100).toFixed(0)}%</b><span>corridor rating vs. static rating</span></div>`;
    drawK();
  }

  /* K_angle chart */
  const ksel = document.getElementById('kp');
  P.forEach((p) => { const o = document.createElement('option'); o.value = p.i; o.textContent = `${p.i} (bearing ${p.bearing.toFixed(0)}°)`; ksel.appendChild(o); });
  ksel.value = selected; ksel.onchange = () => { selected = +ksel.value; drawK(); };
  const kc = document.getElementById('kchart');
  function drawK() {
    clear(kc);
    const x = scale(0, 90, 70, 740), y = scale(0.3, 1.05, 210, 15);
    axes(kc, x, y, { xlabel: 'Angle between wind and conductor, φ (degrees)', ylabel: 'K_angle', xt: [0, 15, 30, 45, 60, 75, 90], yt: [0.4, 0.6, 0.8, 1.0], fmt: (t) => +t.toFixed(1) });
    let d = ''; for (let f = 0; f <= 90; f += 1) d += `${f ? 'L' : 'M'}${x(f)},${y(kAngle(f))}`;
    el('path', { d, fill: 'none', stroke: C.s1, 'stroke-width': 2 }, kc);
    const v = val(), p = P[selected], phi = windConductorAngle(v.wd, p.bearing);
    el('circle', { cx: x(phi), cy: y(kAngle(phi)), r: 7, fill: C.s2, stroke: C.paper, 'stroke-width': 2 }, kc);
    const t = el('text', { x: x(phi) + (phi > 70 ? -10 : 10), y: y(kAngle(phi)) + 22, 'text-anchor': phi > 70 ? 'end' : 'start', 'font-size': 12 }, kc);
    t.textContent = `point ${p.i}: φ = ${phi.toFixed(0)}°, K = ${kAngle(phi).toFixed(2)}`;
    [['parallel', 0], ['perpendicular', 90]].forEach(([s, f]) => { const tt = el('text', { x: x(f), y: 238 + 14, 'text-anchor': f ? 'end' : 'start', 'font-size': 10, fill: C.muted }, kc); tt.textContent = s; });
  }

  ids.forEach((i) => document.getElementById(i).addEventListener('input', draw));
  let timer = null;
  document.getElementById('spin').addEventListener('change', (e) => {
    if (e.target.checked) timer = setInterval(() => { const s = document.getElementById('wd'); s.value = (+s.value + 2) % 360; draw(); }, 60);
    else clearInterval(timer);
  });
  draw();
}

/* ---------- corridor statistic explorer ---------- */
function mulberry32(a) { return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function normals(n, seed) { const r = mulberry32(seed), out = new Float64Array(n); for (let i = 0; i < n; i += 2) { const u = Math.max(r(), 1e-12), v = r(), m = Math.sqrt(-2 * Math.log(u)); out[i] = m * Math.cos(2 * Math.PI * v); if (i + 1 < n) out[i + 1] = m * Math.sin(2 * Math.PI * v); } return out; }
const quantile = (sorted, p) => { const h = (sorted.length - 1) * p, i = Math.floor(h); return sorted[i] + (h - i) * ((sorted[i + 1] ?? sorted[i]) - sorted[i]); };

function frechet() {
  const N = 4000, KMAX = 13;
  const common = normals(N, 7), own = normals(N * KMAX, 11);
  const svg = document.getElementById('fchart');
  function draw() {
    const K = +document.getElementById('fk').value, rho = +document.getElementById('fr').value, p = +document.getElementById('fp').value;
    document.getElementById('fk-o').textContent = K; document.getElementById('fr-o').textContent = rho.toFixed(2); document.getElementById('fp-o').textContent = `P${Math.round(p * 100)}`;
    const med = Array.from({ length: K }, (_, k) => 1100 + (300 * ((k * 7) % K)) / Math.max(K - 1, 1));
    const cols = Array.from({ length: K }, () => new Float64Array(N)), mins = new Float64Array(N);
    for (let i = 0; i < N; i++) {
      let m = Infinity;
      for (let k = 0; k < K; k++) { const z = Math.sqrt(rho) * common[i] + Math.sqrt(1 - rho) * own[i * KMAX + k]; const a = med[k] * Math.exp(0.25 * z); cols[k][i] = a; if (a < m) m = a; }
      mins[i] = m;
    }
    const sm = Array.from(mins).sort((a, b) => a - b);
    const corr = quantile(sm, p);
    const perSpan = cols.map((c) => quantile(Array.from(c).sort((a, b) => a - b), p));
    const como = Math.min(...perSpan);
    const all = []; cols.forEach((c) => c.forEach((v) => all.push(v))); all.sort((a, b) => a - b);
    const low = all[Math.min(all.length - 1, Math.ceil(p * N) - 1)]; // sum_k F_k(x) >= p  <=>  at least p*N of all K*N values <= x
    clear(svg);
    const lo = Math.min(sm[0], low) * 0.97, hi = quantile(sm, 0.995);
    const x = scale(lo, hi, 70, 740), nb = 50, hist = new Array(nb).fill(0);
    sm.forEach((v) => { const b = Math.floor(((v - lo) / (hi - lo)) * nb); if (b >= 0 && b < nb) hist[b]++; });
    const y = scale(0, Math.max(...hist) * 1.25, 240, 20), bw = (740 - 70) / nb;
    axes(svg, x, y, { xlabel: 'Corridor rating in a joint draw: weakest span (A)', ylabel: 'Draws', yt: [] });
    hist.forEach((c, i) => el('rect', { x: 70 + i * bw + 1, y: y(c), width: bw - 2, height: y(0) - y(c), fill: '#CFE3F0', rx: 2 }, svg));
    const vline = (v, color, dash, label, row) => {
      el('line', { x1: x(v), x2: x(v), y1: 240, y2: 20, stroke: color, 'stroke-width': 2.5, ...(dash ? { 'stroke-dasharray': dash } : {}) }, svg);
    };
    vline(low, C.s3, '2 4', `Fréchet lower bound ${low.toFixed(0)} A`, 2);
    vline(corr, C.s1, null, `corridor P${Math.round(p * 100)} ${corr.toFixed(0)} A`, 1);
    vline(como, C.s2, '7 4', `min of per-span P${Math.round(p * 100)}s ${como.toFixed(0)} A`, 0);
    const frac = sm.filter((v) => v < como).length / N;
    document.getElementById('freadout').innerHTML = `
      <div><b>${corr.toFixed(0)} A</b><span>corridor ${Math.round(p * 100)}th percentile (correct statistic)</span></div>
      <div><b>${como.toFixed(0)} A</b><span>min of per-span ${Math.round(p * 100)}th percentiles</span></div>
      <div><b>${low.toFixed(0)} A</b><span>Fréchet lower bound (any dependence)</span></div>
      <div><b>${(100 * frac).toFixed(1)}%</b><span>of draws fall below the per-span statistic (nominal ${Math.round(p * 100)}%)</span></div>
      <div><b>${como - low > 1 ? Math.round((100 * (corr - low)) / (como - low)) : 100}%</b><span>position of the corridor statistic inside the bracket</span></div>`;
  }
  ['fk', 'fr', 'fp'].forEach((i) => document.getElementById(i).addEventListener('input', draw));
  draw();
}

/* ---------- method steps ---------- */
function steps() {
  const S = [
    ['Weather', 'HRRR at 13 points', 'Sub-hourly High-Resolution Rapid Refresh weather (wind speed, wind direction, air temperature) at 13 points along the line, 2023–2025. Five points play the role of sensors.'],
    ['Margins', 'Remove cycles', 'Each variable at each point is turned into uniform scores after removing annual and diurnal cycles and persistence. Direction gets a circular margin with one common cut, because per-point cuts destroy spatial dependence.'],
    ['Vine', 'Spatial vine copula', 'A regular vine over (variable, point) pairs. Each pair’s dependence is a regression on separation and on the difference in conductor bearing (an extension of Erhardt et al., 2015, to several variables).'],
    ['Predict', 'Unmonitored spans', 'New points are attached as leaves, and their weather is drawn conditionally on the monitored points: 500 joint draws per hour.'],
    ['Rate', 'IEEE 738-2023', 'Each draw at each span goes through the heat balance with that span’s own conductor bearing. This repository has the same rating code (dlr_example/ieee738.py).'],
    ['Corridor', 'Quantile of the minimum', 'Rate the corridor by the chosen percentile of the weakest span across joint draws, bracketed by the Fréchet bounds (dlr_example/corridor_rating.py).'],
    ['Score', 'Against the incumbent rule', 'Compare with the utility’s stepped re-rating rule, interpolation, and the nearest sensor: calibration, exceedance frequency, and depth of exceedance, on years the model never saw.'],
  ];
  const box = document.getElementById('steps'), det = document.getElementById('step-detail');
  const btns = S.map(([k, t, d], i) => {
    const b = document.createElement('button'); b.type = 'button'; b.innerHTML = `<b>${i + 1}. ${k}</b>${t}`;
    b.onclick = () => { btns.forEach((x) => x.setAttribute('aria-pressed', x === b)); det.innerHTML = `<h3>${i + 1}. ${t}</h3><p>${d}</p>`; };
    box.appendChild(b); return b;
  });
  btns[0].click();
}

main(); frechet(); steps();
export { ampacity, kAngle, windConductorAngle };
