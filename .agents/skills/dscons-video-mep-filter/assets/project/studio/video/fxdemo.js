// Effect showcase, 44 s, at most two effects per part (never more in one view), their names in the corner: the page to look at (stills or a short render)
// before choosing effects for a film, and a working example of how a page wires fx.js. Pages: fxdemo-wide, fxdemo-real.
import { mount, clamp, smooth, MEP } from './scene-color.js';
import { INSIDE as I, PARTS as P, OUT as O, focus, cameraOf, lookState, playing } from './shots.js';
import { CENTRE, CUT_Z } from './project.js';
import { FLOW, SYSTEMS } from './flow.js';
import { LABELS } from './labels.js';
import { flow, legend, miniMap, callouts, layerLabels, scan } from './fx.js';

document.body.innerHTML = `<canvas id="c" width="1920" height="1080"></canvas><div id="chip"></div>`;

const c = P.core.c, ISO = { look: 'build', eye: [[c[0] - 24000, c[1] - 26000, 25000], [c[0] - 26000, c[1] - 24000, 25000]],
  target: [[c[0], c[1], 1500], [c[0], c[1], 1500]], fov: 30, ortho: 4800, box: P.core.box };
// side view far enough to hold the floor and the five layers above it
const STACK = { look: 'build', eye: [[CENTRE[0] + 30000, CENTRE[1] - 34000, 15000], [CENTRE[0] + 34000, CENTRE[1] - 30000, 14000]],
  target: [[CENTRE[0], CENTRE[1], 7000], [CENTRE[0], CENTRE[1], 7000]], fov: 32 };
const SHOTS = [[0, 7, O.rise], [7, 14, O.top], [14, 22, focus('chw')], [22, 30, I.roomB], [30, 37, STACK], [37, 44, ISO]];
const PARTS = [[0, 'Nét viền vẽ dần'], [7, 'Chú giải hệ theo màu filter'], [14, 'Dòng chảy đúng chiều · bản đồ nhỏ'],
  [22, 'Lật trần · thẻ chú thích'], [30, 'Tách lớp hệ thống'], [37, 'Hình cắt isometric · tia quét · dòng chảy']];
const NAMES = Object.fromEntries(SYSTEMS.map((y) => [y.group, y.name]));
const at = (list, t) => [...list].reverse().find(([s]) => t >= s) || list[0];
const win = (t, a, b) => clamp((t - a) / (b - a));
const ACTIVE = [[7.8, 'air'], [9.2, 'chw'], [10.6, 'water'], [12, 'fire'], [13.4, null]];

const chip = document.getElementById('chip');
await mount({
  size: [1920, 1080], duration: 44,
  camera: (t) => {
    const cam = cameraOf(SHOTS, t), { shot } = playing(SHOTS, t);
    return shot.ortho ? { ...cam, ortho: shot.ortho } : cam;
  },
  fx: [flow(FLOW), legend(SYSTEMS), miniMap(), scan(),
    callouts(LABELS, [{ name: 'FCU', sub: 'Dàn lạnh trong phòng', t0: 26.2, t1: 29.8, goal: [700, 640] },
      { name: 'Ống nước lạnh cấp', t0: 26.8, t1: 29.8, goal: [1300, 640] }]),
    layerLabels(NAMES, SYSTEMS)],
  state: (t) => {
    const { shot } = playing(SHOTS, t), look = lookState(shot);
    const s = { grow: Object.fromEntries([['context_str', 1], ['context_arc', 1], ...MEP.map((g) => [g, 1])]), cutZ: CUT_Z, ceil: 0, ...look };
    if (t < 7) {                       // the drawing rises into the model
      Object.assign(s, { cutZ: null, ceil: 1, drawZ: -500 + 6500 * smooth(win(t, 0.4, 4.6)), faces: smooth(win(t, 4.4, 6.6)), edgeColor: 0x1f5fa8, edges: 3 });
    } else if (t < 14) {               // legend: the system named is the one in colour
      const a = at(ACTIVE, t)[1];
      Object.assign(s, { grey: 1, sat: Object.fromEntries(MEP.map((g) => [g, !a || g === a ? 1 : 0.12])), legend: { k: smooth(win(t, 7.2, 7.8)), active: a } });
    } else if (t < 22) {               // flow in the chilled water, legend and mini map
      Object.assign(s, { flow: { groups: ['chw'], k: smooth(win(t, 14.6, 15.4)) }, minimap: smooth(win(t, 15, 15.6)) });
    } else if (t < 30) {               // the ceiling wipes away over the systems, then callouts
      Object.assign(s, { ceil: 1, ceilReveal: smooth(win(t, 22.8, 26)) });
    } else if (t < 37) {               // the systems stack apart
      Object.assign(s, { grey: 1, ghost: 0.6, explode: smooth(win(t, 30.6, 33.4)) });
    } else {                           // isometric section with the plumbing flowing and a scan line
      Object.assign(s, { flow: { groups: ['water'], k: smooth(win(t, 38.6, 39.4)) }, scan: win(t, 37.2, 39.2) });
    }
    return s;
  },
  overlay: (t) => {
    const [tc, name] = at(PARTS, t);
    chip.textContent = name;
    chip.style.opacity = smooth((t - tc) / 0.35);
  },
});
