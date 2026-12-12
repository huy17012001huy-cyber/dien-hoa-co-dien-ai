// Long teaser, 72 s, music only (synth bed 120 BPM, drop at 30 s: audio/bed-l2.wav), in both frames (l2-wide.html,
// l2-tall.html). Hard cuts on the bar (2 s): black and white hook, the nine days one bar each, then after the drop inside
// views (ARC/STR grey), section boxes, and an orbit outside with the architecture colours on.
import { BRAND, logoImg, badge } from './brand.js';
import { mount, clamp, smooth, MEP, layoutAudit } from './scene-color.js';
import { INSIDE as I, PARTS as P, OUT as O, focus, cameraOf, lookState, spread, playing, SIZE, TALL } from './shots.js';
import { CENTRE, CUT_Z } from './project.js';

document.body.innerHTML = `<canvas id="c" width="${SIZE[0]}" height="${SIZE[1]}"></canvas>
<div id="flash"></div>
${logoImg('logo')}
<div id="big"></div>
<div id="chip"></div>
<div id="end"><div class="k">${BRAND.teaserKicker}</div><div class="t">${BRAND.teaserTitle}</div>${badge()}</div>`;

const DROP = 30, TOUR = 46, OUTSIDE = 54, END = 66, DURATION = 72;
const build = (eye0, eye1, target) => ({ look: 'build', eye: [eye0, eye1], target: [target, target], fov: 35 });
const B = [
  build([-2000, -16000, 26000], [2500, -17000, 26000], [12000, 10500, 1500]),
  build([-3000, 3000, 9000], [-2000, 4800, 8600], [9000, 6000, 2500]),
  build([6000, -4000, 14000], [7500, -3200, 13000], [15000, 12000, 3500]),
  build([26000, -3000, 15000], [24000, -4200, 15000], [13000, 11000, 2500]),
  build([12000, -7000, 30000], [12000, 1500, 34000], [12000, 10500, 1500]),
  build([30000, -11000, 16000], [29000, -12500, 16500], [12500, 10500, 2000]),
];
// each building day zooms on the part of the floor where its system has the most elements
const DAYS = [focus('air'), focus('air', -60), I.hallE, focus('chw'), I.roomB, focus('water'), P.core, focus('fire'), P.east];
const SHOTS = [...spread(0, 12, B), ...spread(12, DROP, DAYS),
  ...spread(DROP, TOUR, [I.hallE, I.hallUp, I.roomA, I.roomB, I.roomBack, I.east, I.eastFcu, I.hallW]),
  ...spread(TOUR, OUTSIDE, [P.fcu, P.core, P.east, P.hall]),
  ...spread(OUTSIDE, END, [O.rise, O.glide]), [END, DURATION, O.top]];
const TEXT = [[0, 'Mô hình Cơ Điện'], [2, 'Thi công theo ngày'], [4, '9 ngày'], [6, '1 tầng công trình thật'], [8, 'Từng hệ, từng ngày'], [10, 'Mỗi ngày một bước'],
  ...[1, 2, 3, 4, 5, 6, 7, 8, 9].map((d) => [12 + (d - 1) * 2, `Ngày ${d}`]), [DROP, 'Đi vào bên trong'], [34, null], [TOUR, 'Từng phần'], [48, null], [OUTSIDE, 'Bật màu kiến trúc'], [58, null], [60, 'Đủ 5 hệ Cơ Điện'], [62, BRAND.badgeShort], [END, null]];
const CHIP = [[0, null], [12, 'Khởi công · ống gió'], [14, 'Hệ ống gió'], [16, 'Kiểm tra'], [18, 'Chiller · FCU · van · bảo ôn'], [20, 'Kiểm tra'], [22, 'Cấp thoát nước · thiết bị'], [24, 'Kiểm tra'], [26, 'Chữa cháy · điện'], [28, 'Kiểm tra'], [DROP, null],
  [34, 'Ống gió'], [36, 'FCU'], [38, 'Ống nước'], [40, 'Chữa cháy'], [42, 'Máng cáp · đèn'], [44, 'Toàn tầng'], [TOUR, null], [58, 'Cả tầng công trình'], [60, null], [62, 'Đúng màu filter'], [END, null]];
const at = (list, t) => [...list].reverse().find(([s]) => t >= s) || list[0];
const win = (t, a, b) => clamp((t - a) / (b - a));

const big = document.getElementById('big'), chip = document.getElementById('chip'), end = document.getElementById('end'), flash = document.getElementById('flash');
await mount({
  size: SIZE, duration: DURATION,
  events: [...TEXT.filter(([, s]) => s).map(([t, s]) => ({ t, id: s, sound: null })), { t: DROP, id: 'drop', sound: 'whoosh' }],
  camera: (t) => cameraOf(SHOTS, t),
  state: (t) => {
    const { shot } = playing(SHOTS, t);
    const ctx = t >= OUTSIDE ? smooth(win(t, OUTSIDE + 0.5, OUTSIDE + 2)) : 0;
    const look = lookState(shot);
    if (shot.look === 'out') look.grey = 1 - ctx;
    return {
      grow: { context_str: win(t, 0, 1.2), context_arc: win(t, 0.4, 1.9), air: win(t, 12.2, 15.6), chw: win(t, 18.1, 19.8), water: win(t, 22.1, 23.8), fire: win(t, 26.1, 27.4), elec: win(t, 26.5, 27.8) },
      sat: Object.fromEntries([['context_str', ctx], ['context_arc', ctx], ...MEP.map((g) => [g, t >= 12 ? 1 : 0])]),
      cutZ: t >= 10 ? CUT_Z : null, ceil: t >= 10 ? 0 : 1, ...look,
    };
  },
  overlay: (t) => {
    const [ts, s] = at(TEXT, t);
    big.style.display = s ? '' : 'none';
    if (s) {
      if (big.dataset.s !== s) { big.innerHTML = `<span>${TALL ? s.replace(/ (\S+)$/, ' $1') : s}</span>`; big.dataset.s = s; }
      const p = smooth((t - ts) / 0.18);
      big.style.opacity = p; big.style.transform = `scale(${1.06 - 0.06 * p})`; big.style.transformOrigin = '0 0';
    }
    const [tc, c] = at(CHIP, t);
    chip.style.display = c ? '' : 'none';
    if (c) { chip.textContent = c; chip.style.opacity = smooth((t - tc) / 0.12); }
    end.style.display = t >= END ? '' : 'none';
    end.style.opacity = smooth((t - END - 0.2) / 0.4);
    flash.style.opacity = t >= DROP && t < DROP + 0.4 ? 1 - smooth((t - DROP) / 0.4) : t >= OUTSIDE && t < OUTSIDE + 0.4 ? 1 - smooth((t - OUTSIDE) / 0.4) : 0;
  },
  layout: (render) => layoutAudit(render, [...TEXT, ...CHIP].filter(([, s]) => s).map(([t]) => t + 1).concat(DURATION - 1), TALL ? ['big', 'chip', 'end'] : ['big', 'chip', 'end', 'logo'], TALL ? [80, 360, 900, 1436] : [48, 48, 1872, 1032]),
});
