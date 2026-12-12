// 30-second showcase of the whole model, music only: the building turns to its five systems, which stack apart and are
// named one by one (each with its own kind of explanation, never more than two at a time), join again, and the camera
// dives in one unbroken move through the open top, down the hall and into a room to stand under an FCU.
// Pages: tl30-real.html / tl30-lines.html (16:9), tl30t-real.html / tl30t-lines.html (9:16). TRACK for Blender: --data TRACK.
import { logoImg } from './brand.js';
import { mount, clamp, smooth, MEP } from './scene-color.js';
import { SIZE, TALL } from './shots.js';
import { CENTRE, CUT_Z } from './project.js';
import { FLOW, SYSTEMS } from './flow.js';
import { LABELS } from './labels.js';
import { flow, callouts, layerLabels, miniMap, scan } from './fx.js';

const [W, H] = SIZE, DURATION = 30, [cx, cy] = CENTRE;
document.body.innerHTML = `<canvas id="c" width="${W}" height="${H}"></canvas>
<div id="fade"></div>
<div id="panel"><div class="k"></div><div class="t"></div><div class="s"></div></div>
${logoImg('logo')}
<div id="end">${logoImg()}<div class="t">Mô hình Cơ Điện trong&nbsp;Revit</div><div class="s">Ống gió · Nước lạnh · Cấp thoát nước · Chữa cháy · Điện</div></div>`;

const win = (t, a, b) => clamp((t - a) / (b - a));
const NAMES = Object.fromEntries(SYSTEMS.map((y) => [y.group, y.name]));

// --- timeline (s) ----------------------------------------------------------------------------------------------
const CUT = [2.4, 3.6], EXPLODE = [3.4, 5.4], JOIN = [15.4, 17.0], LAYER0 = 5.4, PER = 2.0, END = 28.6;
const ORDER = ['elec', 'water', 'chw', 'air', 'fire'];   // bottom to top of the stack
const span = (g) => [LAYER0 + ORDER.indexOf(g) * PER, LAYER0 + (ORDER.indexOf(g) + 1) * PER];
const emph = (g, t) => { const [a, b] = span(g); return smooth(win(t, a - 0.25, a + 0.15)) * (1 - smooth(win(t, b - 0.15, b + 0.25))); };
const DETAIL = {
  elec: 'Ống luồn dây · hộp nối · ổ cắm · công tắc · đèn · máng cáp',
  water: 'Ống cấp · ống thoát · thiết bị vệ sinh · bình nóng lạnh',
  chw: 'Ống cấp · ống hồi · ống nước ngưng · FCU',
  air: 'Gió cấp · gió hồi · gió tươi · gió thải',
  fire: 'Ống sprinkler · đầu phun · tủ chữa cháy',
};
const FLOWS = [['water', ...span('water')], ['chw', ...span('chw')], ['air', ...span('air')], ['fire', ...span('fire')], ['chw', 25.6, END]];
const GLOWS = ['elec', 'air', 'fire'];

// --- camera: one path, a cubic through keys, so the orbit flows into the dive without a seam --------------------
const rad = (d) => d * Math.PI / 180;
// opens close on the building, draws back to hold the five stacked layers, then closes in again for the dive
const orbit = (t) => {
  const a = rad(-115 + 115 * (t / 17)), draw = smooth(win(t, 2.4, 5.6));
  const wide = TALL ? 1.25 - 0.25 * draw : 1;   // the tall frame sees less sideways: start further back
  const R = (34000 * wide + 26000 * draw) - 16000 * smooth(win(t, 15.2, 17)), z = 12000 + 16000 * draw - 3000 * (t / 17);
  return { eye: [cx + R * Math.cos(a), cy + R * Math.sin(a), z], target: [cx, cy, 3000 + 12500 * draw] };
};
const KEYS = [
  ...[0, 2, 4, 6, 8, 10, 12, 14, 16, 17].map((t) => ({ t, ...orbit(t), fov: t < 17 ? 34 : 36 })),
  { t: 18.6, eye: [36000, 5000, 15000], target: [14000, 6000, 1800], fov: 42 },
  { t: 20.0, eye: [25000, 5000, 8500], target: [12000, 6000, 2000], fov: 52 },
  { t: 21.0, eye: [19800, 5900, 5200], target: [8000, 6000, 2600], fov: 62 },   // above the cut wall at the hall's east end
  { t: 22.0, eye: [17600, 6000, 4400], target: [8000, 6000, 2800], fov: 62 },
  { t: 23.0, eye: [15400, 6000, 1500], target: [10000, 6000, 3000], fov: 62 },
  { t: 24.0, eye: [14100, 6000, 1450], target: [12200, 6000, 3000], fov: 62 },
  { t: 24.8, eye: [14000, 6700, 3400], target: [13600, 10500, 3200], fov: 62 },   // rises over the hall's north wall, above the pipes
  { t: 25.6, eye: [13900, 7800, 4700], target: [13300, 11500, 3300], fov: 62 },
  { t: 27.0, eye: [13300, 9300, 4500], target: [12300, 13000, 3700], fov: 62 },
  { t: 28.6, eye: [12900, 10600, 4300], target: [12080, 12848, 3750], fov: 62 },
  { t: 30.0, eye: [12850, 10800, 4200], target: [12085, 12850, 3750], fov: 62 },
];
const hermite = (v0, v1, m0, m1, s, h) => {
  const s2 = s * s, s3 = s2 * s;
  return (2 * s3 - 3 * s2 + 1) * v0 + (s3 - 2 * s2 + s) * h * m0 + (-2 * s3 + 3 * s2) * v1 + (s3 - s2) * h * m1;
};
function pathAt(t) {
  let i = KEYS.findIndex((k) => k.t > t);
  if (i < 0) i = KEYS.length - 1;
  if (i === 0) i = 1;
  const k0 = KEYS[i - 1], k1 = KEYS[i], h = k1.t - k0.t, s = clamp((t - k0.t) / h);
  const slope = (j, d, f) => {   // finite-difference tangent of component d of field f at key j
    const a = KEYS[Math.max(j - 1, 0)], b = KEYS[Math.min(j + 1, KEYS.length - 1)];
    return (f(b)[d] - f(a)[d]) / (b.t - a.t);
  };
  const vec = (f) => [0, 1, 2].map((d) => hermite(f(k0)[d], f(k1)[d], slope(i - 1, d, f), slope(i, d, f), s, h));
  const fov = hermite(k0.fov, k1.fov, slope(i - 1, 0, (k) => [k.fov]), slope(i, 0, (k) => [k.fov]), s, h);
  return { eye: vec((k) => k.eye), target: vec((k) => k.target), fov };
}
// in the tall frame the same view needs a wider vertical lens
const camera = (t) => {
  const c = pathAt(t);
  const scale = TALL ? 1.5 - 0.3 * smooth(win(t, 17, 20)) : 1;
  return { ...c, fov: c.fov * scale };
};

// --- state ------------------------------------------------------------------------------------------------------
const state = (t) => {
  const cut = smooth(win(t, CUT[0], CUT[1])), ex = smooth(win(t, EXPLODE[0], EXPLODE[1])) * (1 - smooth(win(t, JOIN[0], JOIN[1])));
  const e = Object.fromEntries(MEP.map((g) => [g, emph(g, t)])), any = Math.min(1, MEP.reduce((n, g) => n + e[g], 0));
  const s = {
    grow: Object.fromEntries([['context_str', 1], ['context_arc', 1], ...MEP.map((g) => [g, 1])]),
    cutZ: cut > 0 ? 30000 + (CUT_Z - 30000) * cut : null,   // the roof is sliced away from the top down
    ceil: t < CUT[0] + 0.6 ? 1 : 0, grey: cut, ghost: (t < 17 ? 0.6 : 0.55 * (1 - smooth(win(t, 19.0, 20.6)))) * cut,   // walls go opaque once the camera is inside
    explode: ex, explodeGap: 4800,
    sat: Object.fromEntries(MEP.map((g) => [g, 1 - 0.88 * any * (1 - e[g])])),
    labels: Object.fromEntries(MEP.map((g) => [g, smooth(win(t, 4.2, 4.8)) * (1 - smooth(win(t, 15.2, 15.8)))])),
    minimap: smooth(win(t, 20.2, 20.8)) * (1 - smooth(win(t, 25.0, 25.5))),
    scan: t > 17.2 && t < 20.0 ? win(t, 17.2, 20.0) : null,
  };
  for (const [g, a, b] of FLOWS) {
    const k = smooth(win(t, a + 0.1, a + 0.5)) * (1 - smooth(win(t, b - 0.3, b)));
    if (k > 0.01) s.flow = { groups: [g], k };
  }
  return s;
};
const glow = (t) => {
  for (const g of GLOWS) { const k = emph(g, t); if (k > 0.01) return { groups: [g], k: k * 0.9 }; }
  return null;
};

// --- text and cards ----------------------------------------------------------------------------------------------
const fx = (a, b) => [W * a, H * b];
const SAFE = TALL ? [80, 520, 1000, 1500] : [180, 330, 1740, 960];
const CARDS = [
  { name: 'Ống luồn dây', sub: 'Điện', group: 'elec', t0: 5.8, t1: 7.3, goal: fx(TALL ? 0.3 : 0.42, 0.55) },
  { name: 'Hộp nối', sub: 'Điện', group: 'elec', t0: 6.0, t1: 7.3, goal: fx(TALL ? 0.74 : 0.66, 0.42) },
  { name: 'Bình nóng lạnh', sub: 'Cấp thoát nước', group: 'water', t0: 7.8, t1: 9.3, goal: fx(0.55, 0.55) },
  { name: 'FCU', sub: 'Dàn lạnh trong phòng', group: 'chw', t0: 9.8, t1: 11.3, goal: fx(0.55, 0.5) },
  { name: 'Tủ chữa cháy', sub: 'Hệ chữa cháy', p: [8222, 5243, 1205], t0: 21.6, t1: 23.4, goal: fx(0.4, 0.62) },
  { name: 'Tủ điện', sub: 'Hệ điện', p: [11444, 7739, 2053], t0: 24.4, t1: 25.8, goal: fx(0.35, 0.6) },
  { name: 'FCU', sub: 'Nước cấp chảy vào, nước hồi chảy ra', p: [12080, 12848, 3827], t0: 26.4, t1: 28.4, goal: fx(0.5, 0.4) },
];
const CHIPS = [[0.3, 2.4, 'Mô hình Cơ Điện trong Revit', '5 hệ Cơ Điện · 1 tầng nhà thật', '']]
  .concat(ORDER.map((g, i) => [span(g)[0], span(g)[1], `Hệ ${i + 1} / 5`, NAMES[g], DETAIL[g]]));

const panel = document.getElementById('panel'), [pk, pt, ps] = panel.children;
const end = document.getElementById('end'), logo = document.getElementById('logo'), fade = document.getElementById('fade');
await mount({
  size: SIZE, duration: DURATION, track: true, glowColor: [100, 200, 220],
  camera, state, glow,
  fx: [layerLabels(NAMES, SYSTEMS), flow(FLOW, { size: TALL ? 10 : 12 }),
    miniMap(TALL ? { x: 600, y: 1130, w: 420, h: 300 } : { x: 1416, y: 676, w: 440, h: 320 }),
    scan(), callouts(LABELS, CARDS, { safe: SAFE })],
  overlay: (t) => {
    const chip = CHIPS.find(([a, b]) => t >= a && t < b);
    panel.style.display = chip ? '' : 'none';
    if (chip) {
      [pk.textContent, pt.textContent, ps.textContent] = chip.slice(2);
      ps.style.display = chip[4] ? '' : 'none';
      panel.style.opacity = smooth((t - chip[0]) / 0.3) * (1 - smooth((t - chip[1] + 0.3) / 0.3));
    }
    end.style.display = t >= END ? '' : 'none';
    end.style.opacity = smooth((t - END - 0.3) / 0.5);
    logo.style.opacity = t >= END ? 1 - smooth((t - END) / 0.3) : 1;
    fade.style.opacity = Math.max(1 - smooth(t / 0.5), 0.88 * smooth((t - END + 0.4) / 0.6));
  },
});
