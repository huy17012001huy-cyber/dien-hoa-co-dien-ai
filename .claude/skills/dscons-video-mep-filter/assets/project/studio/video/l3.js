// Long kinetic type on the voice, on a dark stage, in both frames (l3-wide.html, l3-tall.html): each line builds word by
// word beside (16:9) or above (9:16) the model: day by day growth, then inside (ARC/STR grey), then outside with the
// architecture colours on. Timings: l3-timeline.js (tools/voice_layout.py, specs/22-chu-dong-dai.json).
import { BRAND, logoImg, badge } from './brand.js';
import { mount, clamp, smooth, MEP, layoutAudit } from './scene-color.js';
import { INSIDE as I, PARTS as P, OUT as O, focus, cameraOf, lookState, spread, playing, SIZE, TALL } from './shots.js';
import { CENTRE, CUT_Z } from './project.js';
import { DURATION, SECTIONS, LINES } from './l3-timeline.js';

document.body.innerHTML = `<canvas id="c" width="${SIZE[0]}" height="${SIZE[1]}"></canvas>
<div id="shade"></div>
${logoImg('logo', true)}
<div id="words"></div>
<div id="end">${logoImg()}<div class="t">${BRAND.endTitleOneLine}</div>${badge()}</div>`;

const S = Object.fromEntries(SECTIONS.map((s) => [s.id, s]));
const win = (t, a, b) => clamp((t - a) / (b - a));
const HL = /^(Revit|9|ngày\.?|Ngày|[1-9]\.|Ống|gió\.?|ống|Chiller|FCU\.?|Cấp|thoát|nước\.?|Chữa|cháy\.?|điện\.?|Kiểm|tra\.?|Khởi|công\.?|thật\.?|xám\.?|Cơ|Điện|bạn|bạn dựng\.|trình thật\.)$/;
// each word starts at its share of the line, weighted by length (Vietnamese syllables are close to one word each)
const WORDS = LINES.flatMap((l) => {
  const ws = l.caption.split(/\s+/).filter(Boolean);
  if (ws.length >= 3) ws.splice(-2, 2, ws.slice(-2).join(' '));   // the last two words share a line, never one alone
  const total = ws.reduce((a, w) => a + w.length + 2, 0);
  let acc = 0;
  return ws.map((w) => { const t = l.t + (l.end - l.t) * acc / total; acc += w.length + 2; return { w, t, line: l }; });
});
const build = (eye0, eye1, target) => ({ look: 'build', eye: [eye0, eye1], target: [target, target], fov: 35 });
const B = {
  wide: build([12000, -9000, 30000], [13000, -10000, 30000], [12000, 9500, 1500]), low: build([-3000, 3000, 9000], [-1500, 4000, 9000], [9000, 6000, 2500]),
};
const SHOTS = [[0, S.s3.t, B.wide], [S.s3.t, S.d1.t, B.low], [S.d1.t, S.d2.t, focus('air')], [S.d2.t, S.d3.t, focus('air', -60)], [S.d3.t, S.d4.t, I.hallUp],
  [S.d4.t, S.d5.t, focus('chw')], [S.d5.t, S.d6.t, I.roomB], [S.d6.t, S.d7.t, focus('water')], [S.d7.t, S.d8.t, P.core],
  ...spread(S.d8.t, S.d9.t, [focus('fire'), focus('elec', -60)]), [S.d9.t, S.in.t, P.east],
  ...spread(S.in.t, S.in2.t, [I.hallE, I.hallW]), ...spread(S.in2.t, S.out.t, [I.hallUp, I.roomA, P.fcu, P.core]),
  [S.out.t, S.s10.t, O.rise], [S.s10.t, DURATION, O.glide]];

const box = document.getElementById('words'), end = document.getElementById('end');
let shown = null;
await mount({
  size: SIZE, duration: DURATION, clear: 0x0c1822, ...(TALL ? { shiftY: 340 } : { shiftX: 420 }),
  events: LINES.map((l) => ({ t: l.t, id: l.caption, sound: null })),
  camera: (t) => cameraOf(SHOTS, t),
  state: (t) => {
    const { shot } = playing(SHOTS, t);
    const ctx = t >= S.out.t ? smooth(win(t, S.out.t + 1, S.out.t + 2.6)) : 0;
    const look = lookState(shot);
    if (shot.look === 'out') look.grey = 1 - ctx;
    return {
      grow: { context_str: win(t, 0.1, 1.2), context_arc: win(t, 0.4, 1.8), air: win(t, S.d1.t + 2, S.d3.t - 0.3), chw: win(t, S.d4.t, S.d5.t - 0.2), water: win(t, S.d6.t, S.d7.t - 0.2), fire: win(t, S.d8.t, S.d9.t - 0.6), elec: win(t, S.d8.t + 0.8, S.d9.t - 0.2) },
      sat: Object.fromEntries([['context_str', ctx], ['context_arc', ctx], ...MEP.map((g) => [g, 1])]),
      ghost: shot.look === 'build' ? 0.35 : 0, cutZ: t >= S.d1.t - 0.3 ? CUT_Z : null, ceil: t >= S.d1.t ? 0 : 1, ...look,
    };
  },
  overlay: (t) => {
    const line = [...LINES].reverse().find((l) => t >= l.t - 0.05);
    const cta = t >= S.cta.t;
    box.style.display = line && !cta ? '' : 'none';
    end.style.display = cta ? '' : 'none';
    end.style.opacity = smooth((t - S.cta.t) / 0.4);
    if (!line || cta) return;
    if (shown !== line) { box.innerHTML = WORDS.filter((x) => x.line === line).map((x) => `<span class="w${HL.test(x.w) ? ' hl' : ''}">${x.w}</span>`).join(''); shown = line; }
    WORDS.filter((x) => x.line === line).forEach((x, i) => {
      const el = box.children[i], p = smooth((t - x.t) / 0.16);
      el.style.opacity = p; el.style.transform = `translateY(${(1 - p) * 40}px) scale(${1.25 - 0.25 * p})`;
    });
  },
  layout: (render) => layoutAudit(render, [...LINES.map((l) => l.end - 0.05), DURATION - 0.5], ['words', 'end'], TALL ? [80, 360, 900, 1436] : [48, 48, 1000, 1032]),
});
