// "9 ngày, 9 lớp": each course day lifts the systems drawn that day above the floor as their own layer and grows them
// along the connector network in Revit's filter colours while the camera circles once; the layer lowers into place and
// the camera circles once more; then a slow walk through the corridor and rooms with only that day's systems shown. Practice days show their one system finished; day 9 stacks all
// five apart, joins them and takes the long tour. At most two three.js effects in any view.
// Timings: tl9-timeline.js (tools/voice_layout.py from tach-lop-script.json). Pages: tl9-real.html.
import { BRAND, logoImg, badge } from './brand.js';
import { mount, clamp, smooth, MEP, layoutAudit } from './scene-color.js';
import { INSIDE as I, PARTS as P, OUT as O, focus, turn, cameraOf, lookState, spread, playing, SIZE } from './shots.js';
import { CENTRE, CUT_Z } from './project.js';
import { FLOW, SYSTEMS } from './flow.js';
import { LABELS } from './labels.js';
import { flow, callouts, layerLabels } from './fx.js';
import { DURATION, SECTIONS } from './tl9-timeline.js';

document.body.innerHTML = `<canvas id="c" width="${SIZE[0]}" height="${SIZE[1]}"></canvas>
<div id="fade"></div>
<div id="panel"><div class="k"></div><div class="t"></div></div>
<div id="result"></div>
<div id="title"><div class="k">Chín ngày</div><div class="t">5 hệ Cơ Điện</div><div class="s">Thi công từng lớp theo ngày</div></div>
${logoImg('logo')}
<div id="end">${logoImg()}<div class="t">${BRAND.endTitle}</div><div class="s">${BRAND.endSub}</div>${badge()}</div>`;

const S = Object.fromEntries(SECTIONS.map((s) => [s.id, s]));
const win = (t, a, b) => clamp((t - a) / (b - a));
const [cx, cy] = CENTRE;
const LIFT = 6500;   // mm a day's layer floats above the floor while it grows: clear of the tallest riser

// the systems each day builds (day 9 joins all five)
const DAY = {
  d1: { groups: ['air'], k: 'Ngày 1 · Khởi công', t: 'Nhận mặt bằng · Hệ ống gió' },
  d2: { groups: ['air'], k: 'Ngày 2', t: 'Hệ ống gió' },
  d3: { groups: ['air'], k: 'Ngày 3 · Kiểm tra', t: 'Rà lại toàn bộ hệ ống gió', result: 'Kết quả: hệ ống gió hoàn chỉnh' },
  d4: { groups: ['chw'], k: 'Ngày 4', t: 'Chiller, FCU, nước ngưng, van, bảo ôn' },
  d5: { groups: ['chw'], k: 'Ngày 5 · Kiểm tra', t: 'FCU, nước ngưng, van, bảo ôn cả tầng', result: 'Kết quả: hệ nước lạnh hoàn chỉnh' },
  d6: { groups: ['water'], k: 'Ngày 6', t: 'Cấp thoát nước, thiết bị' },
  d7: { groups: ['water'], k: 'Ngày 7 · Kiểm tra', t: 'Cấp thoát nước khu vệ sinh', result: 'Kết quả: hệ cấp thoát nước hoàn chỉnh' },
  d8: { groups: ['fire', 'elec'], k: 'Ngày 8', t: 'Chữa cháy và điện' },
  d9: { groups: MEP, k: 'Ngày 9 · Kiểm tra tổng hợp', t: 'Ghép đủ 5 hệ', result: 'Kết quả: một tầng Cơ Điện hoàn chỉnh' },
};
const ORDER = ['d1', 'd2', 'd3', 'd4', 'd5', 'd6', 'd7', 'd8', 'd9'];
const firstDay = Object.fromEntries(MEP.map((g) => [g, ORDER.find((d) => DAY[d].groups.includes(g))]));   // air: d1 ...

// --- camera -----------------------------------------------------------------------------------------------------
const TURN = 14;   // s: one full circle, the layer rising (or lowering) in its first 3 s
// one circle around the floor with a layer `top` mm high above it (top 4500: the floor alone)
const circle = (top, a0) => {
  if (top <= 4500) return turn([cx, cy, 1800], 31000, 17000, 13500, a0);   // the floor alone: closer, a little lower
  const f = top / (LIFT + 4500); return turn([cx, cy, top * 0.45], 40000 * f, 20000 * f, 17000 * f, a0);
};
const TOUR = {   // per system: the places it is best seen from, walked slowly
  air: [I.hallE, I.roomA], chw: [I.roomB, I.eastFcu], water: [focus('water'), I.hallW],
  fireelec: [I.hallUp, I.roomBack],
};
const PRACTICE = { air: [focus('air'), I.hallW], chw: [focus('chw'), I.roomA], water: [focus('water', -60), P.core] };
const FINAL = [I.hallE, I.roomB, I.roomA];

// a lesson section: circle with the layer up, circle with it in place, then the tour
const PHASE = {};   // id: { up: [t0, t1] | null, down: [t0, t1] | null, tour: t }
const lesson = (s, a0, tour, { up = true, down = true } = {}) => {
  const high = s.id === 'd8' ? LIFT * 2 + 4500 : LIFT + 4500;
  const u = up ? [s.t, s.t + TURN] : null, d0 = up ? s.t + TURN : s.t, d = down ? [d0, d0 + TURN] : null, tt = down ? d0 + TURN : d0;
  PHASE[s.id] = { up: u, down: d, tour: tt };
  return [...(u ? [[u[0], u[1], circle(high, a0)]] : []), ...(d ? [[d[0], d[1], circle(4500, a0 + 30)]] : []), ...(tour.length ? spread(tt, s.end, tour) : [])];
};
const d9 = S.d9, stackTop = 5 * 4800 + 4500;
PHASE.d9 = { up: [d9.t, d9.t + TURN + 1], down: [d9.t + TURN + 1, d9.t + 2 * TURN + 2], tour: d9.t + 2 * TURN + 2 };
const SHOTS = [
  [0, S.d1.t, O.rise],
  ...lesson(S.d1, -110, [], { down: false }),
  ...lesson(S.d2, -110, TOUR.air, { up: false }),
  ...spread(S.d3.t, S.d3.end, PRACTICE.air),
  ...lesson(S.d4, -70, TOUR.chw),
  ...spread(S.d5.t, S.d5.end, PRACTICE.chw),
  ...lesson(S.d6, -110, TOUR.water),
  ...spread(S.d7.t, S.d7.end, PRACTICE.water),
  ...lesson(S.d8, -70, TOUR.fireelec),
  [PHASE.d9.up[0], PHASE.d9.up[1], turn([cx, cy, stackTop * 0.56], 72000, 34000, 30000, -100)],
  [PHASE.d9.down[0], PHASE.d9.down[1], circle(4500, -70)],
  ...spread(PHASE.d9.tour, d9.end, FINAL),
  [S.end.t, DURATION, { ...O.top, cutZ: CUT_Z }],
];

// --- systems ------------------------------------------------------------------------------------------------------
const sectionAt = (t) => [...SECTIONS].reverse().find((x) => t >= x.t) || SECTIONS[0];
function systems(t) {
  const s = sectionAt(t), id = s.id, day = DAY[id], ph = PHASE[id];
  const grow = {}, lift = {}, sat = {}, labels = {};
  const done = (d) => ORDER.indexOf(d) < ORDER.indexOf(id) || id === 'end';
  for (const g of MEP) {
    const f = firstDay[g];
    lift[g] = 0; sat[g] = 1; labels[g] = 0;
    if (id === 'open') { grow[g] = 0; continue; }
    if (id === 'd9' || id === 'end') { grow[g] = 1; continue; }
    const today = day.groups.includes(g);
    if (!today) {   // earlier days stay in the floor, faded, while the camera circles; hidden on the walk inside
      grow[g] = done(f) && ph && t < ph.tour ? 1 : 0; sat[g] = 0.12;
      continue;
    }
    if (day.result) { grow[g] = 1; continue; }          // practice day: the system finished
    const high = id === 'd8' && g === 'elec' ? LIFT * 2 : LIFT;
    if (ph.up) {   // up, growing while the camera circles
      const [u0, u1] = ph.up, a = u0 + 2.5, b = u1 - 2;
      lift[g] = high * smooth(win(t, u0, u0 + 3)) * (ph.down ? 1 - smooth(win(t, u1, u1 + 3)) : 1);
      grow[g] = id === 'd8' ? (g === 'fire' ? win(t, a, (a + b) / 2) : win(t, (a + b) / 2 - 1, b)) : win(t, a, b);
      labels[g] = smooth(win(t, u0 + 2, u0 + 3)) * (1 - smooth(win(t, u1 - 0.5, u1)));
    } else {       // the layer grown the day before comes down
      const d0 = ph.down[0];
      lift[g] = high * (1 - smooth(win(t, d0, d0 + 3)));
      grow[g] = 1; labels[g] = 1 - smooth(win(t, d0, d0 + 1));
    }
  }
  if (id === 'd9') {   // the five stack apart and are named while the camera circles, then join and it circles again
    const [u0] = PHASE.d9.up, [d0] = PHASE.d9.down;
    const k = smooth(win(t, u0 + 0.5, u0 + 4)) * (1 - smooth(win(t, d0, d0 + 3.5)));
    return { grow, sat, explode: k, explodeGap: 4800, labels: Object.fromEntries(MEP.map((g) => [g, smooth((k - 0.5) / 0.4)])) };
  }
  return { grow, lift, sat, labels };
}

const NAMES = Object.fromEntries(SYSTEMS.map((y) => [y.group, y.name]));
const tourStart = PHASE.d4.tour;
const panel = document.getElementById('panel'), [pk, pt] = panel.children, result = document.getElementById('result');
const title = document.getElementById('title'), end = document.getElementById('end'), logo = document.getElementById('logo'), fade = document.getElementById('fade');
await mount({
  size: SIZE, duration: DURATION, track: true,
  events: SECTIONS.map((s) => ({ t: s.t, id: s.id, sound: null })),
  camera: (t) => cameraOf(SHOTS, t),
  fx: [layerLabels(NAMES, SYSTEMS), flow(FLOW),
    callouts(LABELS, [{ name: 'FCU', sub: 'Dàn lạnh trong phòng', t0: tourStart + 1.5, t1: tourStart + 8, goal: [760, 620] },
      { name: 'Ống nước lạnh cấp', sub: 'Chảy vào FCU', t0: tourStart + 2.2, t1: tourStart + 8, goal: [1250, 560] }])],
  state: (t) => {
    const { shot } = playing(SHOTS, t), look = lookState(shot), s = sectionAt(t);
    const st = { cutZ: CUT_Z, ceil: 0, ...look, ...systems(t) };
    if (shot.look === 'build') Object.assign(st, { grey: 1, ghost: 0.6 });   // walls see-through enough to show the systems inside
    if (s.id === 'open') Object.assign(st, { ceil: 1, cutZ: null, grey: 0 });
    // chilled water tour: the flow, the right way round (two effects with the callouts, nothing else)
    if (s.id === 'd4' && t >= tourStart) st.flow = { groups: ['chw'], k: smooth(win(t, tourStart + 0.5, tourStart + 1.5)) };
    return st;
  },
  overlay: (t) => {
    const s = sectionAt(t), day = DAY[s.id];
    panel.style.display = day ? '' : 'none';
    if (day) { pk.textContent = day.k; pt.textContent = day.t; panel.style.opacity = smooth((t - s.t) / 0.5); }
    result.style.display = day?.result ? '' : 'none';
    if (day?.result) {   // day 9: the result once the five layers have joined, not over the stack
      const r0 = s.id === 'd9' ? PHASE.d9.down[0] + 4 : s.t + 4;
      result.textContent = day.result; result.style.opacity = smooth((t - r0) / 0.6) * (1 - smooth((t - s.end + 0.8) / 0.5));
    }
    title.style.display = s.id === 'open' ? '' : 'none';
    title.style.opacity = smooth((t - 1.2) / 0.8) * (1 - smooth((t - S.d1.t + 1) / 0.6));
    end.style.display = s.id === 'end' ? '' : 'none';
    end.style.opacity = smooth((t - S.end.t - 0.3) / 0.6);
    logo.style.opacity = s.id === 'end' ? 1 - smooth((t - S.end.t) / 0.4) : 1;
    const { start, end: e } = playing(SHOTS, t);
    fade.style.opacity = start > 0 ? Math.max(0, 1 - (t - start) / 0.5, 1 - (e - t) / 0.5) * 0.85 : 0;
  },
  layout: (render) => layoutAudit(render, SECTIONS.map((s) => Math.min(s.t + 5, DURATION - 0.1)), ['panel', 'logo', 'result', 'end'], [48, 48, 1872, 930]),
});
