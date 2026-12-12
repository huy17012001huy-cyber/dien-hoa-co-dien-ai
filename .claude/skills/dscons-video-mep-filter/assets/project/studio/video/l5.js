// Showcase, 60 s, music only (audio/bed-l5.wav), 16:9: the finished floor outside, then black and white with each
// system growing where it has most elements, inside (ARC/STR grey), section boxes, and outside again in colour.
// The same film is drawn by three engines: this page (three.js), and Blender EEVEE / Cycles from its TRACK (camera
// and scene state per frame) with the texts of l5-overlay.html laid over. Pages: l5-wide, l5-real, l5-overlay, and
// l5-lines: the texts plus the model's edges, a halo on the system being built and its name labels, for EEVEE frames.
import { BRAND, logoImg, badge } from './brand.js';
import * as THREE from './lib/three.module.js';
import { mount, layoutAudit, clamp, smooth, MEP, SPAN } from './scene-color.js';
import { INSIDE as I, PARTS as P, OUT as O, focus, cameraOf, lookState, playing } from './shots.js';
import { CENTRE, CUT_Z } from './project.js';
import { LABELS } from './labels.js';

document.body.innerHTML = `<canvas id="c" width="1920" height="1080"></canvas>
<div id="fade"></div>
<div id="chip"></div>
${logoImg('logo')}
<div id="end">${logoImg()}<div class="t">${BRAND.endTitle}</div><div class="s">${BRAND.endSub}</div>${badge()}</div>`;

const DURATION = 60, BUILD = 8, INSIDE = 31, PART = 43, OUTSIDE = 49, END = 55;
const SHOTS = [[0, BUILD, O.rise], [8, 14, focus('air')], [14, 20, focus('chw')], [20, 26, focus('water')], [26, INSIDE, focus('fire')],
  [31, 34, I.hallUp], [34, 37, I.roomB], [37, 40, I.east], [40, PART, I.hallE], [43, 46, P.fcu], [46, OUTSIDE, P.core],
  [OUTSIDE, END, O.glide], [END, DURATION, O.top]];
const CHIP = [[0, 'Một tầng công trình thật'], [8, 'Ống gió'], [14, 'Nước lạnh chiller · FCU'], [20, 'Cấp thoát nước'], [26, 'Chữa cháy · Điện'],
  [INSIDE, 'Bên trong công trình'], [PART, 'Từng phần'], [OUTSIDE, 'Bên ngoài'], [END, null]];
const WINDOW = { air: [8.3, 13.5], chw: [14.2, 19.5], water: [20.2, 25.5], fire: [26.2, 30.2], elec: [26.6, 30.8] };
const win = (t, a, b) => clamp((t - a) / (b - a));
const at = (list, t) => [...list].reverse().find(([s]) => t >= s) || list[0];

// lines layer: a halo on the system being built, and names (never sizes) on elements of it that have grown and sit in frame
const LINES = document.documentElement.dataset.layer === 'lines';
const GLOW = [[8, 14, ['air']], [14, 20, ['chw']], [20, 26, ['water']], [26, INSIDE, ['fire', 'elec']]];
const TAGS = [[8, 14, ['Ống gió tươi', 'FCU', 'Ống gió thải']], [14, 20, ['Ống nước lạnh cấp', 'Ống nước lạnh hồi', 'Ống nước ngưng']],
  [20, 26, ['Ống cấp nước lạnh', 'Ống thoát nước thải', 'Ống cấp nước nóng']], [26, INSIDE, ['Ống chữa cháy', 'Đầu phun sprinkler']],
  [PART, 46, ['FCU', 'Ống nước lạnh cấp', 'Ống gió tươi']]];
const SAFE = [200, 330, 1720, 960];   // where a label's point may go: its name sits above it, clear of the chip and logo
const proj = new THREE.PerspectiveCamera(35, 1920 / 1080, 50, 200000);
proj.up.set(0, 0, 1);
const toScreen = (p, t) => {
  const c = cameraOf(SHOTS, t);
  proj.position.set(...c.eye); proj.lookAt(...c.target); proj.fov = c.fov ?? 35;
  proj.updateProjectionMatrix(); proj.updateMatrixWorld();
  const v = new THREE.Vector3(...p).project(proj);
  return v.z > 1 ? null : [(v.x + 1) * 960, (1 - v.y) * 540];
};
const inside = (s, m = 0) => s && s[0] >= SAFE[0] + m && s[0] <= SAFE[2] - m && s[1] >= SAFE[1] + m && s[1] <= SAFE[3] - m;
// when an element has fully grown: the group's window, and the element's own order in it (as the shader reads it)
const grownAt = (l) => (WINDOW[l.group] ? WINDOW[l.group][0] + (l.order * (1 - SPAN) + SPAN) * (WINDOW[l.group][1] - WINDOW[l.group][0]) : 0);
const tags = [];
if (LINES) for (const [s, e, names] of TAGS) {
  const box = playing(SHOTS, (s + e) / 2).shot.box;
  names.forEach((text, i) => {
    const goal = [560 + 440 * i, 700];
    let best = null;
    for (const l of LABELS.filter((x) => x.text === text)) {
      if (box && (l.p[0] < box[0] + 300 || l.p[0] > box[2] - 300 || l.p[1] < box[1] + 300 || l.p[1] > box[3] - 300)) continue;
      const t0 = Math.max(s + 0.7 + 0.5 * i, grownAt(l) + 0.2), t1 = e - 0.1;
      if (t1 - t0 < 1.6) continue;
      const path = [t0, (t0 + t1) / 2, t1].map((t) => toScreen(l.p, t));
      if (!path.every((q) => inside(q))) continue;
      if (tags.some((o) => o.s === s && Math.hypot(o.mid[0] - path[1][0], o.mid[1] - path[1][1]) < 380)) continue;
      const score = Math.hypot(path[1][0] - goal[0], path[1][1] - goal[1]);
      if (!best || score < best.score) best = { text, p: l.p, s, t0, t1, mid: path[1], score };
    }
    if (best) tags.push(best);
  });
}
document.body.insertAdjacentHTML('beforeend', tags.map((g, i) => `<div class="tag" id="tagp${i}"><i></i><b></b><span id="tag${i}">${g.text}</span></div>`).join(''));
const tagEls = tags.map((_, i) => document.getElementById(`tagp${i}`));
window.TAGS = tags.map(({ text, p, t0, t1 }) => ({ text, p, t0, t1 }));

const chip = document.getElementById('chip'), end = document.getElementById('end'), logo = document.getElementById('logo'), fade = document.getElementById('fade');
await mount({
  size: [1920, 1080], duration: DURATION, track: true,
  glowColor: BRAND.glow,
  glow: (t) => {
    const g = GLOW.find(([a, b]) => t >= a && t < b);
    return g && { groups: g[2], k: 0.9 * smooth((t - g[0] - 0.2) / 0.6) * (1 - smooth((t - g[1] + 0.4) / 0.4)) };
  },
  layout: (render) => (LINES ? layoutAudit(render, Array.from({ length: 80 }, (_, i) => 8 + i * 0.5), ['chip', 'logo', ...tags.map((_, i) => `tag${i}`)], [64, 64, 1856, 1016]) : []),
  events: CHIP.filter(([, s]) => s).map(([t, s]) => ({ t, id: s, sound: null })),
  camera: (t) => cameraOf(SHOTS, t),
  state: (t) => {
    const { shot } = playing(SHOTS, t);
    // the finished floor in colour, then the build in black and white, colour again on the way out
    const ctx = t < BUILD ? 1 : t >= OUTSIDE ? smooth(win(t, OUTSIDE + 0.5, OUTSIDE + 2.5)) : 0;
    const look = lookState(shot);
    if (shot.look === 'out') look.grey = 1 - ctx;
    return {
      grow: Object.fromEntries([['context_str', 1], ['context_arc', 1], ...MEP.map((g) => [g, t < BUILD ? 1 : win(t, ...WINDOW[g])])]),
      sat: Object.fromEntries([['context_str', ctx], ['context_arc', ctx], ...MEP.map((g) => [g, 1])]),
      cutZ: t < BUILD ? null : CUT_Z, ceil: t < BUILD ? 1 : 0, ...look,
    };
  },
  overlay: (t) => {
    const [tc, c] = at(CHIP, t);
    chip.style.display = c ? '' : 'none';
    if (c) { chip.textContent = c; chip.style.opacity = smooth((t - tc) / 0.35); }
    end.style.display = t >= END ? '' : 'none';
    end.style.opacity = smooth((t - END - 0.3) / 0.6);
    logo.style.opacity = t >= END ? 1 - smooth((t - END) / 0.4) : 1;
    const { start, end: e } = playing(SHOTS, t);
    fade.style.opacity = start > 0 ? Math.max(0, 1 - (t - start) / 0.22, 1 - (e - t) / 0.22) * 0.9 : 0;
    tags.forEach((g, i) => {
      const on = t >= g.t0 && t < g.t1, el = tagEls[i];
      el.style.display = on ? '' : 'none';
      if (!on) return;
      const [x, y] = toScreen(g.p, t);
      el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
      el.classList.toggle('flip', x > 1400);   // name to the left of its point near the right edge
      el.style.opacity = smooth((t - g.t0) / 0.3) * (1 - smooth((t - g.t1 + 0.3) / 0.3));
    });
  },
});
