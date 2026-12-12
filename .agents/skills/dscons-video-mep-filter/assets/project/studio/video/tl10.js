// "9 ngày, 9 lớp", second version, narrated, about 3 min 50 s. Each lesson day shows ONLY that day's system(s) in the building:
// the system lifts off the floor, the camera turns ONCE around it while it grows, it settles back, then the camera walks
// in (corridor, rooms, the wet area for plumbing) with the system explained by cards that stay where they are on screen
// (only a thin leader follows the real pipe). Practice days show their one system finished. Day 9 stacks all five, turns once
// naming them one by one, joins them and walks through. At most two three.js effects in any view.
// Timings: tl10-timeline.js (tools/voice_layout.py from tach-lop-script2.json). Pages: tl10-real.html, tl10-lines.html.
import { BRAND, logoImg, badge } from './brand.js';
import { mount, clamp, smooth, MEP } from './scene-color.js';
import { INSIDE as I, PARTS as P, OUT as O, focus, turn, cameraOf, lookState, spread, playing, SIZE } from './shots.js';
import { CENTRE, CUT_Z } from './project.js';
import { FLOW, SYSTEMS } from './flow.js';
import { LABELS } from './labels.js';
import { flow, legend, callouts, miniMap } from './fx.js';
import { DURATION, SECTIONS } from './tl10-timeline.js';

const [W, H] = SIZE, [cx, cy] = CENTRE;
document.body.innerHTML = `<canvas id="c" width="${W}" height="${H}"></canvas>
<div id="fade"></div>
<div id="panel"><div class="k"></div><div class="t"></div><div class="s"></div></div>
${logoImg('logo')}
<div id="end">${logoImg()}<div class="t">${BRAND.endTitle}</div><div class="s">${BRAND.endSub}</div>${badge()}</div>`;

const S = Object.fromEntries(SECTIONS.map((s) => [s.id, s]));
const win = (t, a, b) => clamp((t - a) / (b - a));
const sectionAt = (t) => [...SECTIONS].reverse().find((x) => t >= x.t) || SECTIONS[0];

// --- what is on screen in each section ---------------------------------------------------------------------------
const TODAY = { open: [], d1: ['air'], d2: ['air'], d3: ['air'], d4: ['chw'], d5: ['chw'], d6: ['water'], d7: ['water'], d8: ['fire', 'elec'], d9: MEP, end: MEP };
const UP = { d1: 20, d4: 17, d6: 17, d8: 17, d9: 19 };   // seconds of lift + one turn at the start of the section
const LIFT = { air: 6500, chw: 6500, water: 6500, fire: 6500, elec: 13000 };
const HIGH = (id) => (id === 'd8' ? 17500 : 11000);        // height the camera frames while a layer floats
const ring = (top, a0) => { const f = top / 11000; return turn([cx, cy, top * 0.45], 40000 * f, 20000 * f, 17000 * f, a0); };
const stackTop = 5 * 4800 + 4500;
const STACK = turn([cx, cy, stackTop * 0.56], 70000, 33000, 29000, -100);
// the wet area (toilets, water heaters): rooms on the east side, camera inside looking up at the pipes
const W1 = { look: 'inside', ghost: 0.3, eye: [[21000, 12900, 1400], [21500, 12700, 1400]], target: [[22300, 13500, 3400], [22000, 13300, 3400]], fov: 72 };
const W2 = { look: 'inside', ghost: 0.3, eye: [[18700, 13200, 1400], [18900, 12600, 1400]], target: [[18000, 14600, 3400], [18200, 14300, 3400]], fov: 72 };

const SHOTS = [[0, S.d1.t, O.rise]];
const lesson = (id, a0, tour) => {
  const s = S[id], u = UP[id];
  SHOTS.push([s.t, s.t + u, id === 'd9' ? STACK : ring(HIGH(id), a0)]);
  if (tour.length && s.t + u < s.end - 0.5) SHOTS.push(...spread(s.t + u, s.end, tour));
};
lesson('d1', -110, []);
SHOTS.push(...spread(S.d2.t, S.d2.end, [I.hallE, I.roomA]));
SHOTS.push([S.d3.t, S.d3.end, focus('air')]);
lesson('d4', -70, [I.roomB, I.eastFcu]);
SHOTS.push([S.d5.t, S.d5.end, focus('chw')]);
lesson('d6', -110, [W1, W2]);
SHOTS.push([S.d7.t, S.d7.end, W2]);
lesson('d8', -70, [I.hallUp, I.roomBack]);
lesson('d9', -100, [I.hallE, I.roomB, I.roomA]);
SHOTS.push([S.end.t, DURATION, { ...O.top, cutZ: CUT_Z }]);

// --- state ------------------------------------------------------------------------------------------------------------
const DAYORDER = ['elec', 'water', 'chw', 'air', 'fire'];
function systems(t) {
  const s = sectionAt(t), id = s.id, today = TODAY[id], u = UP[id] || 0, up = u > 0 && t < s.t + u;
  const grow = {}, lift = {}, sat = {};
  for (const g of MEP) {
    sat[g] = 1; lift[g] = 0;
    if (!today.includes(g)) { grow[g] = 0; continue; }
    grow[g] = 1;
    if (up && id !== 'd9') {
      const a = s.t + 2.2, b = s.t + u - 5;
      grow[g] = id === 'd8' ? (g === 'fire' ? win(t, a, (a + b) / 2) : win(t, (a + b) / 2 - 1, b)) : win(t, a, b);
      lift[g] = LIFT[g] * smooth(win(t, s.t, s.t + 2.5)) * (1 - smooth(win(t, s.t + u - 4.5, s.t + u - 1.5)));
    }
  }
  const out = { grow, lift, sat };
  if (id === 'd9') {   // five layers apart, named one by one, then back together
    const ex = smooth(win(t, s.t + 0.5, s.t + 3.5)) * (1 - smooth(win(t, s.t + u - 5, s.t + u - 1.5)));
    Object.assign(out, { explode: ex, explodeGap: 4800 });
    delete out.lift;
    const j = Math.floor((t - (s.t + 4)) / 2), on = j >= 0 && j < 5 && ex > 0.9 ? DAYORDER[j] : null;
    for (const g of MEP) sat[g] = on && g !== on ? 0.12 : 1;
    out.recap = on;
  }
  return out;
}
const FLOWS = [];   // [group, t0, t1]
for (const [id, g] of [['d1', 'air'], ['d4', 'chw'], ['d6', 'water']]) FLOWS.push([g, S[id].t + 4.5, S[id].t + UP[id] - 1.5]);
FLOWS.push(['air', S.d2.t + 1.5, S.d2.end - 0.5], ['chw', S.d4.t + UP.d4 + 0.5, S.d4.end - 0.3], ['water', S.d6.t + UP.d6 + 0.5, S.d6.end - 0.3], ['fire', S.d8.t + 5, S.d8.t + UP.d8 - 1.5]);

function state(t) {
  const { shot } = playing(SHOTS, t), look = lookState(shot), s = sectionAt(t), id = s.id;
  const st = { cutZ: CUT_Z, ceil: 0, ...look, ...systems(t) };
  if (shot.look === 'build' || shot.look === 'part') Object.assign(st, { grey: 1, ghost: 0.6 });
  if (shot.ghost != null) st.ghost = shot.ghost;
  for (const [g, a, b] of FLOWS) {
    const k = smooth(win(t, a, a + 0.6)) * (1 - smooth(win(t, b - 0.4, b)));
    if (k > 0.01) st.flow = { groups: [g], k };
  }
  // legend: the system being explained is lit and lists its kinds
  const u = UP[id] || 0;
  if (u && t >= s.t + 1 && t < s.t + u - 1) {
    const active = id === 'd9' ? st.recap : id === 'd8' ? (t < s.t + 9 ? 'fire' : 'elec') : TODAY[id][0];
    if (active) st.legend = { k: smooth(win(t, s.t + 1, s.t + 1.6)) * (1 - smooth(win(t, s.t + u - 1.6, s.t + u - 1))), active };
  }
  const tourStart = u ? s.t + u : s.t;
  st.minimap = id === 'd9' ? smooth(win(t, tourStart + 1, tourStart + 1.6)) * (1 - smooth(win(t, s.end - 0.8, s.end - 0.2))) : 0;
  return st;
}
const glow = (t) => {   // halo on the layer being explained (day 8)
  const s = S.d8;
  if (t < s.t + 2 || t >= s.t + UP.d8 - 1) return null;
  return { groups: [t < s.t + 9 ? 'fire' : 'elec'], k: 0.9 * smooth(win(t, s.t + 2, s.t + 2.6)) * (1 - smooth(win(t, s.t + UP.d8 - 1.6, s.t + UP.d8 - 1))) };
};

// --- cards: fixed on screen, a leader follows the pipe ---------------------------------------------------------------
const ROW = [200, 330, 460, 590];
const card = (name, sub, t0, t1, row, extra = {}) => ({ name, sub, t0, t1, pos: [W - 560, ROW[row]], ...extra });
const tourOf = (id) => S[id].t + UP[id];
const CARDS = [
  card('Ống gió tươi', 'Gió ngoài đưa vào', S.d2.t + 2.5, S.d2.t + 10.5, 0), card('Ống gió thải', 'Gió thải đưa ra ngoài', S.d2.t + 3.5, S.d2.t + 10.5, 1),
  card('FCU', 'Dàn lạnh trong phòng', S.d2.t + 12.5, S.d2.end - 0.5, 0),
  card('FCU', 'Dàn lạnh trong phòng', tourOf('d4') + 1, tourOf('d4') + 8, 0), card('Ống nước lạnh cấp', 'Chảy vào FCU', tourOf('d4') + 2, tourOf('d4') + 8, 1),
  card('Ống nước lạnh hồi', 'Chảy ra khỏi FCU', tourOf('d4') + 3, tourOf('d4') + 8, 2),
  card('FCU', 'Dàn lạnh trong phòng', tourOf('d4') + 8.6, S.d4.end - 0.5, 0), card('Ống nước ngưng', 'Thoát nước ngưng', tourOf('d4') + 9.6, S.d4.end - 0.5, 1),
  card('Bình nóng lạnh', 'Nước nóng', tourOf('d6') + 1, tourOf('d6') + 9, 0), card('Ống thoát xí', 'Thoát xí', tourOf('d6') + 2, tourOf('d6') + 9, 1),
  card('Ống cấp nước lạnh', 'Cấp nước vào thiết bị', tourOf('d6') + 9.6, S.d6.end - 0.5, 0), card('Ống thoát nước thải', 'Dẫn về ống đứng', tourOf('d6') + 10.6, S.d6.end - 0.5, 1),
  card('Ống chữa cháy', 'Nước tới từng đầu phun', tourOf('d8') + 1, tourOf('d8') + 8, 0), card('Đầu phun sprinkler', 'Chữa cháy', tourOf('d8') + 2, tourOf('d8') + 8, 1),
  card('Ống luồn dây', 'Điện', tourOf('d8') + 8.6, S.d8.end - 0.5, 0), card('Hộp nối', 'Điện', tourOf('d8') + 9.6, S.d8.end - 0.5, 1),
  card('Ổ cắm', 'Điện', tourOf('d8') + 10.6, S.d8.end - 0.5, 2),
  card('FCU', 'Dàn lạnh trong phòng', S.d9.end - 6, S.d9.end - 0.5, 0),
];

// --- texts ------------------------------------------------------------------------------------------------------------
const LABEL = {
  open: ['Mô hình Cơ Điện trong Revit', 'Một tầng nhà thật · 5 hệ Cơ Điện', ''],
  d1: ['Ngày 1 · Khởi công', 'Hệ ống gió', 'Nhận mặt bằng, lắp hệ ống gió'],
  d2: ['Ngày 2', 'Hệ ống gió', 'Gió cấp · gió hồi · gió tươi · gió thải'],
  d3: ['Ngày 3 · Kiểm tra', 'Rà lại hệ ống gió', 'Kết quả: hệ ống gió hoàn chỉnh'],
  d4: ['Ngày 4', 'Nước lạnh chiller', 'Ống cấp · ống hồi · ống nước ngưng · FCU · van · bảo ôn'],
  d5: ['Ngày 5 · Kiểm tra', 'FCU, nước ngưng, van, bảo ôn', 'Kết quả: hệ nước lạnh hoàn chỉnh'],
  d6: ['Ngày 6', 'Cấp thoát nước', 'Ống cấp · ống thoát · thiết bị vệ sinh'],
  d7: ['Ngày 7 · Kiểm tra', 'Cấp thoát nước khu vệ sinh', 'Kết quả: hệ cấp thoát nước hoàn chỉnh'],
  d8: ['Ngày 8', 'Chữa cháy và điện', 'Ống sprinkler · ống luồn dây · hộp nối · ổ cắm'],
  d9: ['Ngày 9 · Kiểm tra tổng hợp', 'Ghép đủ 5 hệ', 'Kết quả: một tầng Cơ Điện hoàn chỉnh'],
};
const panel = document.getElementById('panel'), [pk, pt, ps] = panel.children, end = document.getElementById('end'), logo = document.getElementById('logo'), fade = document.getElementById('fade');
await mount({
  size: SIZE, duration: DURATION, track: true, glowColor: BRAND.glow,
  events: SECTIONS.map((s) => ({ t: s.t, id: s.id, sound: null })),
  camera: (t) => cameraOf(SHOTS, t), state, glow,
  fx: [legend(SYSTEMS, { left: 64, top: 56, width: 560, title: 'Các hệ trong mô hình' }), flow(FLOW, { size: 12 }), miniMap(), callouts(LABELS, CARDS)],
  overlay: (t) => {
    const s = sectionAt(t), L = LABEL[s.id];
    panel.style.display = L ? '' : 'none';
    if (L) { [pk.textContent, pt.textContent, ps.textContent] = L; ps.style.display = L[2] ? '' : 'none'; panel.style.opacity = smooth((t - s.t) / 0.4); }
    end.style.display = s.id === 'end' ? '' : 'none';
    end.style.opacity = smooth((t - S.end.t - 0.3) / 0.6);
    logo.style.opacity = s.id === 'end' ? 1 - smooth((t - S.end.t) / 0.4) : 1;
    const { start, end: e } = playing(SHOTS, t);
    fade.style.opacity = start > 0 ? Math.max(0, 1 - (t - start) / 0.4, 1 - (e - t) / 0.4) * 0.85 : 0;
  },
});
