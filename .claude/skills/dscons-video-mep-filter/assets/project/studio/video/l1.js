// Long film, narrated, about 2.5 minutes, in both frames (l1-wide.html, l1-tall.html). The building rises in black and
// white; each course day grows its system in Revit's filter colours, then the camera goes inside (ceilings hidden, ARC/STR
// grey), through section boxes of the floor, and around the outside with the architecture colours on.
// Timings: l1-timeline.js (tools/voice_layout.py, specs/20-phim-dai.json). Shots: shots.js.
import { BRAND, logoImg, badge } from './brand.js';
import { mount, clamp, smooth, MEP, layoutAudit } from './scene-color.js';
import { INSIDE as I, PARTS as P, OUT as O, focus, cameraOf, lookState, spread, playing, SIZE, TALL } from './shots.js';
import { CENTRE, CUT_Z } from './project.js';
import { DURATION, SECTIONS } from './l1-timeline.js';

document.body.innerHTML = `<canvas id="c" width="${SIZE[0]}" height="${SIZE[1]}"></canvas>
<div id="fade"></div>
<div id="panel"><div class="k"></div><div class="t"></div></div>
${logoImg('logo')}
<div id="end">${logoImg()}<div class="t">${BRAND.endTitle}</div><div class="s">${BRAND.endSub}</div>${badge()}</div>`;

const S = Object.fromEntries(SECTIONS.map((s) => [s.id, s]));
const win = (t, a, b) => clamp((t - a) / (b - a));
const build = (eye0, eye1, target) => ({ look: 'build', eye: [eye0, eye1], target: [target, target], fov: 35 });
const B = {
  far: build([-9000, -21000, 21000], [-3000, -24000, 21000], [12000, 10000, 1500]),
  se: build([30000, -11000, 15000], [33000, -5000, 15000], [12500, 10500, 2000]),
  air: build([2000, -9000, 13000], [6000, -10000, 13000], [14000, 10500, 2800]),
};
const half = (s, a, b) => { const m = s.t + (s.end - s.t) * 0.55; return [[s.t, m, a], [m, s.end, b]]; };
const SHOTS = [
  [0, S.promise.t, B.far], [S.promise.t, S.air.t, B.se], ...half(S.air, B.air, focus('air')),
  ...spread(S.air2.t, S.air2.end, [focus('air', -60), I.hallE]), ...spread(S.practice.t, S.practice.end, [P.hall]),
  ...half(S.chw, focus('chw'), I.roomB), ...half(S.water, focus('water'), P.core),
  ...spread(S.fireelec.t, S.fireelec.end, [focus('fire'), focus('elec', -60), I.east]),
  ...spread(S.inside.t, S.inside.end, [I.hallE, I.hallUp, I.hallW, I.roomA, I.roomBack, I.eastFcu]),
  ...spread(S.parts.t, S.parts.end, [P.fcu, P.core, P.east]),
  ...spread(S.outside.t, S.outside.end, [O.rise, O.glide]), [S.result.t, DURATION, { ...O.top, cutZ: CUT_Z }],
];
const LABEL = {
  air: ['Ngày 1 · Khởi công', 'Dựng phần ống gió'], air2: ['Ngày 2', 'Hệ ống gió'], practice: ['Ngày 3, 5, 7, 9', 'Kiểm tra'],
  chw: ['Ngày 4', 'Nước lạnh chiller · FCU'], water: ['Ngày 6', 'Cấp thoát nước'], fireelec: ['Ngày 8', 'Chữa cháy · Điện'],
  inside: ['Đi vào', 'Bên trong công trình'], parts: ['Nhìn', 'Từng phần'], outside: ['Đi một vòng', 'Bên ngoài'],
};
const growth = (t) => ({ context_str: win(t, 0.2, 1.8), context_arc: win(t, 0.8, 3.0), air: win(t, S.air.t + 0.2, S.air2.t + 2.5), chw: win(t, S.chw.t, S.chw.end - 1),
  water: win(t, S.water.t, S.water.end - 1), fire: win(t, S.fireelec.t, S.fireelec.end - 2), elec: win(t, S.fireelec.t + 0.4, S.fireelec.end - 1.2) });

const panel = document.getElementById('panel'), [pk, pt] = panel.children, end = document.getElementById('end'), logo = document.getElementById('logo'), fade = document.getElementById('fade');
await mount({
  size: SIZE, duration: DURATION,
  events: SECTIONS.map((s) => ({ t: s.t, id: s.id, sound: null })),
  camera: (t) => cameraOf(SHOTS, t),
  state: (t) => {
    const { shot } = playing(SHOTS, t);
    // black and white while building, grey inside, the architecture turns to colour on the way out
    const ctx = t >= S.outside.t ? smooth(win(t, S.outside.t + 0.8, S.outside.t + 3)) : 0;
    const look = lookState(shot);
    if (shot.look === 'out') look.grey = 1 - ctx;
    return {
      grow: growth(t), sat: Object.fromEntries([['context_str', ctx], ['context_arc', ctx], ...MEP.map((g) => [g, 1])]),
      cutZ: t < S.air.t - 0.6 ? null : CUT_Z, ceil: t < S.air.t ? 1 : 0, ...look,
    };
  },
  overlay: (t) => {
    const s = [...SECTIONS].reverse().find((x) => t >= x.t);
    const label = LABEL[s.id];
    panel.style.display = label ? '' : 'none';
    if (label) { [pk.textContent, pt.textContent] = label; panel.style.opacity = smooth((t - s.t) / 0.35); }
    end.style.display = t >= S.cta.t ? '' : 'none';
    end.style.opacity = smooth((t - S.cta.t - 0.3) / 0.6);
    logo.style.opacity = t >= S.cta.t ? 1 - smooth((t - S.cta.t) / 0.4) : 1;
    const { start, end: e } = playing(SHOTS, t);
    fade.style.opacity = start > 0 ? Math.max(0, 1 - (t - start) / 0.22, 1 - (e - t) / 0.22) * 0.9 : 0;
  },
  layout: (render) => layoutAudit(render, SECTIONS.map((s) => Math.min(s.t + 1.2, DURATION - 0.1)), TALL ? ['panel', 'end'] : ['panel', 'logo', 'end'], TALL ? [80, 360, 900, 1436] : [48, 48, 1872, 930]),
});
