// Camera shots of the long video set, framed on the plan of Level 5 (mm). Three looks:
//   inside: eye level in a room, ceilings hidden, ARC/STR one flat grey so the systems overhead stand out;
//   part:   a section box around one part of the floor, seen from above and orbiting, ARC/STR grey;
//   out:    orbit around the building with Revit's architecture colours on.
// A shot has either eye/target pairs (start, end) or an orbit { c, r, z, a: [deg, deg] }. `build` shots are the
// page's own (growth seen from above).
import { DENSE } from './dense.js';
import { CENTRE, CUT_Z } from './project.js';

const lerp = (a, b, p) => a.map((x, i) => x + (b[i] - x) * p);

export const INSIDE = {
  hallE: { look: 'inside', eye: [[16500, 6000, 1450], [11500, 6000, 1450]], target: [[8000, 6000, 3000], [3500, 6000, 3000]], fov: 62 },
  hallW: { look: 'inside', eye: [[3000, 6000, 1500], [7000, 6000, 1500]], target: [[12000, 6000, 3000], [16000, 6000, 3000]], fov: 62 },
  hallUp: { look: 'inside', eye: [[6000, 6000, 1250], [7200, 6000, 1250]], target: [[4800, 7000, 3600], [8600, 7000, 3600]], fov: 80 },
  roomB: { look: 'inside', eye: [[15800, 10500, 1300], [15800, 12000, 1300]], target: [[15600, 16000, 3600], [15600, 16500, 3600]], fov: 66 },
  roomA: { look: 'inside', eye: [[11000, 10600, 1300], [11300, 12000, 1300]], target: [[12300, 16000, 3600], [12400, 16500, 3600]], fov: 66 },
  roomBack: { look: 'inside', eye: [[9900, 17500, 1300], [10300, 16700, 1300]], target: [[12500, 12500, 3600], [12900, 12000, 3600]], fov: 66 },
  east: { look: 'inside', eye: [[18800, 7800, 1500], [19500, 8700, 1500]], target: [[21000, 12500, 3300], [21300, 13000, 3300]], fov: 66 },
  eastFcu: { look: 'inside', eye: [[19200, 12800, 1300], [19500, 12100, 1300]], target: [[22000, 9300, 3400], [22300, 9000, 3400]], fov: 66 },
};

// orbits are slow 3D moves: a short arc while the camera rises or sinks (z: [start, end]), never a spin
export const PARTS = {
  fcu: { look: 'part', box: [11000, 11500, 18000, 18600], c: [14500, 15000, 2600], r: 10700, z: [11000, 8500], a: [-100, -80], fov: 30 },
  core: { look: 'part', box: [9000, 7000, 18000, 11000], c: [13500, 9000, 2600], r: 7600, z: [10000, 8000], a: [-95, -77], fov: 30 },
  east: { look: 'part', box: [18500, 7000, 23600, 18800], c: [21000, 12500, 2400], r: 13000, z: [12500, 10000], a: [-30, -10], fov: 30 },
  hall: { look: 'part', box: [1200, 3500, 18000, 7500], c: [9500, 5500, 2800], r: 11000, z: [9500, 7500], a: [-105, -88], fov: 38 },
};

export const OUT = {
  rise: { look: 'out', c: CENTRE, r: 34000, z: [3500, 12000], a: [-12, 12], fov: 30 },    // crane up on the glass side
  glide: { look: 'out', c: CENTRE, r: 32000, z: [15000, 8000], a: [55, 78], fov: 30 },    // sink past the north-east corner
  top: { look: 'out', c: CENTRE, r: 36000, z: [22000, 17000], a: [-75, -55], fov: 30 },   // settle over the whole floor
};

/** A full circle around c (mm) at radius r, from height z0 to z1, starting at angle a0 (deg): for a system shown on its own. */
export const turn = (c, r, z0, z1, a0 = -100, fov = 34) => ({ look: 'build', turn: true, c, r, z: [z0, z1], a: [a0, a0 + 360], fov });

/** Close shot on the part of the floor where system `g` has the most elements (dense.js), cut out by a section box. */
export function focus(g, a0 = -115, sweep = 16) {
  const d = DENSE[g], m = 2500;
  const c = [d.c[0], d.c[1], g === 'elec' ? 3000 : d.c[2]];
  return { look: 'build', c, r: 10000, z: [c[2] + 10500, c[2] + 7500], a: [a0, a0 + sweep], fov: 35, box: [d.box[0] - m, d.box[1] - m, d.box[2] + m, d.box[3] + m] };
}

const MAX_TURN = 14;     // deg/s the view may turn (a brisk showcase; the calm film used 5)
const MAX_WALK = 2600;   // mm/s the eye may move inside (a brisk walk)
const angle = (u, v) => { const d = (w) => Math.hypot(...w); return Math.acos(Math.min(1, Math.max(-1, u.reduce((a, x, i) => a + x * v[i], 0) / (d(u) * d(v))))) * 180 / Math.PI; };
/** Share of a shot's own move that fits in `dur` seconds at the speed limits, played around the shot's middle. */
function calm(shot, dur) {
  if (!dur) return 1;
  let turn, walk = 0;
  if (shot.c) {
    const z = [].concat(shot.z), tilt = (zz) => Math.atan2(zz - shot.c[2], shot.r) * 180 / Math.PI;
    turn = Math.abs(shot.a[1] - shot.a[0]) + Math.abs(tilt(z[z.length - 1]) - tilt(z[0]));
  } else {
    const dir = (i) => shot.target[i].map((x, j) => x - shot.eye[i][j]);
    turn = angle(dir(0), dir(1));
    if (shot.look === 'inside') walk = Math.hypot(...shot.eye[1].map((x, j) => x - shot.eye[0][j]));
  }
  return Math.min(1, MAX_TURN * dur / Math.max(turn, 1e-6), walk ? MAX_WALK * dur / walk : 1);
}

/** Camera pose of `shot` at progress p (0..1) of a `dur` second cut, pulled back by k from its target. */
export function pose(shot, p, k = 1, dur = 0) {
  // a `turn` shot is a full slow circle the user asked for: eased in and out, never shortened by the speed limits
  p = shot.turn ? p * p * (3 - 2 * p) : 0.5 + (p - 0.5) * calm(shot, dur);
  if (shot.c) {
    const a = (shot.a[0] + (shot.a[1] - shot.a[0]) * p) * Math.PI / 180;
    const z = [].concat(shot.z), h = z[0] + (z[z.length - 1] - z[0]) * p;
    const [x, y] = shot.c;
    const eye = [x + shot.r * Math.cos(a), y + shot.r * Math.sin(a), h];
    return { eye: lerp(shot.c, eye, k), target: shot.c, fov: shot.fov };
  }
  const eye = lerp(shot.eye[0], shot.eye[1], p), target = lerp(shot.target[0], shot.target[1], p);
  return { eye: shot.look === 'inside' ? eye : lerp(target, eye, k), target, fov: shot.fov };
}

// every page exists in both frames: <html data-format="wide|tall">
export const TALL = document.documentElement.dataset.format === 'tall';
export const SIZE = TALL ? [1080, 1920] : [1920, 1080];

/** pose() fitted to the page's frame: a 9:16 frame sees less sideways, so it stands higher and uses a longer lens. */
export function frame(shot, p, k = 1, dur = 0) {
  if (!TALL) return pose(shot, p, k, dur);
  if (shot.look === 'out') return pose({ ...shot, r: shot.r * 0.88, z: [].concat(shot.z).map((z) => z + 6000), fov: 50 }, p, 1, dur);
  if (shot.look === 'part') return pose(shot, p, 1.7, dur);
  if (shot.look === 'build') return pose({ ...shot, fov: 50 }, p, shot.c ? 1.35 : 1, dur);
  return pose(shot, p, 1, dur);
}

/**
 * Aim the camera a little off the subject, so the subject sits at `off` = [x, y] on screen (-1..1 from the middle; x > 0 moves it right,
 * y > 0 up): room for texts on one side. The same pose goes to the page and to Blender, whose frames come from this camera.
 */
export function aimOff(c, off) {
  if (!off || (!off[0] && !off[1])) return c;
  const sub = (a, b) => a.map((x, i) => x - b[i]), dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const unit = (a) => { const n = Math.hypot(...a); return a.map((x) => x / n); };
  const v = sub(c.target, c.eye), d = Math.hypot(...v), fwd = unit(v), right = unit(cross(fwd, [0, 0, 1])), up = cross(right, fwd);
  const tv = Math.tan((c.fov ?? 35) * Math.PI / 360), th = tv * SIZE[0] / SIZE[1];
  const dir = unit(fwd.map((x, i) => x - off[0] * th * right[i] - off[1] * tv * up[i]));
  return { ...c, target: c.eye.map((x, i) => x + dir[i] * d) };
}

/** Camera of a [[start, end, shot], ...] list at t. */
export function cameraOf(list, t, k = () => 1) {
  const { shot, p, start, end } = playing(list, t);
  return aimOff(frame(shot, p, k(shot), end - start), shot.off);
}

/** State the look of `shot` puts over the page's own state. */
export function lookState(shot) {
  if (shot.look === 'inside') return { grey: 1, ceil: 0, cutZ: null, box: null };
  if (shot.look === 'part') return { grey: 1, ceil: 0, cutZ: CUT_Z, box: shot.box };
  if (shot.look === 'out') return { grey: 0, ceil: 1, cutZ: shot.cutZ ?? null, box: null };
  return { box: shot.box ?? null };
}

/** Share the time from t0 to t1 evenly between shots: [[start, end, shot], ...]. */
export const spread = (t0, t1, shots) => shots.map((s, i) => [t0 + (t1 - t0) * i / shots.length, t0 + (t1 - t0) * (i + 1) / shots.length, s]);

/** The entry of a [[start, end, shot], ...] list playing at t, with its progress. */
export function playing(list, t) {
  const e = list.find(([a, b]) => t >= a && t < b) || list[list.length - 1];
  return { shot: e[2], p: Math.min(1, Math.max(0, (t - e[0]) / (e[1] - e[0]))), start: e[0], end: e[1] };
}
