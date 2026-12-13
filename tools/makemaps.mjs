// Run by the GitHub workflow the first time (when maps/ is missing).
// Builds one small JSON map file per "waters" region: land (or lake) outlines
// already projected to the 1280x800 screen, plus the projection numbers the
// page needs to place boats on the same map.
import fs from 'node:fs';
import * as d3 from 'd3-geo';
import * as topo from 'topojson-client';

const W = 1280, H = 800;
const load = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const land110 = load('node_modules/world-atlas/land-110m.json');
const land50 = load('node_modules/world-atlas/land-50m.json');
const lakes = load('/tmp/lakes.geojson');

const REGIONS = [
  { id: 'world', name: 'The World', lon: [-180, 180], lat: [-56, 80], center: 10, src: land110, pad: 30, grat: 30 },
  { id: 'atlantic', name: 'The Atlantic', lon: [-98, 22], lat: [-8, 64], center: -38, src: land50, pad: 10, grat: 10 },
  { id: 'caribbean', name: 'The Caribbean', lon: [-89, -59], lat: [9, 27.5], center: -74, src: land50, tol: 0.6, pad: 10, grat: 5 },
  { id: 'mediterranean', name: 'The Mediterranean', lon: [-7, 37], lat: [29.5, 46.5], center: 15, src: land50, tol: 0.6, pad: 10, grat: 5 },
  { id: 'pacific', name: 'The Pacific', lon: [118, 292], lat: [-50, 60], center: -155, src: land50, pad: 10, grat: 15 },
  { id: 'greatlakes', name: 'The Great Lakes', lon: [-92.4, -75.6], lat: [41.2, 49.1], center: -84, lakes: true, pad: 50, grat: 2 }
];

function bboxFeature(lon, lat) {
  const pts = [];
  for (let i = 0; i <= 20; i++) {
    const x = lon[0] + (lon[1] - lon[0]) * i / 20;
    pts.push([x, lat[0]], [x, lat[1]]);
  }
  return { type: 'MultiPoint', coordinates: pts };
}

const r1 = (n) => Math.round(n * 10) / 10;
function compact(d) {
  return d ? d.replace(/-?\d+\.\d+/g, (m) => String(r1(+m))) : '';
}

// Drop points closer than `tol` px to the last kept point, and rings smaller than ~2 px.
function thin(d, tol) {
  if (!d) return '';
  const out = [];
  for (const ring of d.split('M').filter(Boolean)) {
    const closed = /Z\s*$/.test(ring);
    const pts = ring.replace(/Z/g, '').split('L').map((p) => p.split(',').map(Number));
    const kept = [pts[0]];
    let minx = pts[0][0], maxx = minx, miny = pts[0][1], maxy = miny;
    for (let i = 1; i < pts.length; i++) {
      const [x, y] = pts[i], [lx, ly] = kept[kept.length - 1];
      minx = Math.min(minx, x); maxx = Math.max(maxx, x); miny = Math.min(miny, y); maxy = Math.max(maxy, y);
      if (Math.hypot(x - lx, y - ly) >= tol || i === pts.length - 1) kept.push([x, y]);
    }
    if (maxx - minx < 2 && maxy - miny < 2) continue;
    out.push('M' + kept.map(([x, y]) => r1(x) + ' ' + r1(y)).join('L') + (closed ? 'Z' : ''));
  }
  return out.join('');
}

const OUT = process.argv[2] || 'out/maps';
fs.mkdirSync(OUT, { recursive: true });
for (const R of REGIONS) {
  const proj = d3.geoMercator().rotate([-R.center, 0]).precision(0.2);
  proj.fitExtent([[R.pad, R.pad + 20], [W - R.pad, H - R.pad - 20]], bboxFeature(R.lon, R.lat));
  proj.clipExtent([[-10, -10], [W + 10, H + 10]]);
  const path = d3.geoPath(proj);
  let landD = '', lakesD = '';
  if (R.lakes) {
    const sel = {
      type: 'FeatureCollection',
      features: lakes.features.filter((f) => {
        const [[x0, y0], [x1, y1]] = d3.geoBounds(f);
        return x1 > -93 && x0 < -75 && y1 > 41 && y0 < 49.5 && d3.geoArea(f) > 2e-6;
      })
    };
    lakesD = thin(path(sel), 0.6);
  } else {
    landD = thin(path(topo.feature(R.src, R.src.objects.land)), R.tol || 0.8);
  }
  const grat = compact(path(d3.geoGraticule().step([R.grat, R.grat])()));
  const [tx, ty] = proj.translate();
  const out = { id: R.id, name: R.name, w: W, h: H, k: proj.scale(), tx, ty, rot: -R.center, land: landD, lakes: lakesD, grat };
  fs.writeFileSync(`${OUT}/${R.id}.json`, JSON.stringify(out));
  console.log(R.id, (JSON.stringify(out).length / 1024).toFixed(0) + ' KB');
}
