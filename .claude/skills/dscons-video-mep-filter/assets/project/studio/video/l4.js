// Long roadmap infographic, in both frames (l4-wide.html, l4-tall.html): the nine days, one lit per day, with the model
// beside (16:9) or below (9:16) it: a system per checkpoint, the practice days in a section box with ARC/STR grey. After
// day 9 the panel slides away for the tour inside and the orbit outside with the architecture colours on. Captions are
// drawn here because the panel takes part of the frame. Timings: l4-timeline.js (specs/23-lo-trinh-dai.json).
import { BRAND, logoImg, badge } from './brand.js';
import { mount, clamp, smooth, MEP, layoutAudit } from './scene-color.js';
import { INSIDE as I, PARTS as P, OUT as O, focus, cameraOf, lookState, spread, playing, SIZE, TALL } from './shots.js';
import { CENTRE, CUT_Z } from './project.js';
import { DURATION, SECTIONS, LINES } from './l4-timeline.js';

const ROWS = BRAND.days;
document.body.innerHTML = `<canvas id="c" width="${SIZE[0]}" height="${SIZE[1]}"></canvas>
<div id="side">
  ${logoImg('logo')}
  <h1 id="title">${BRAND.roadmapTitle}</h1>
  <div id="days">${ROWS.map((r, i) => `<div class="day${r === 'Kiểm tra' ? ' p' : ''}" id="day${i + 1}"><b><i>Ngày </i>${i + 1}</b><span>${r}</span></div>`).join('')}</div>
  <div id="card"><div class="k"></div><div class="t"></div></div>
  ${badge('fee')}
</div>
<div id="tag"></div>
<div id="end">${logoImg()}<div class="t">${BRAND.endTitle}</div><div class="s">${BRAND.endSub}</div>${badge()}</div>
<div id="sub"></div>`;

const S = Object.fromEntries(SECTIONS.map((s) => [s.id, s]));
const win = (t, a, b) => clamp((t - a) / (b - a));
const AERIAL = (a0, a1) => ({ look: 'build', c: [CENTRE[0], CENTRE[1], 1900], r: 34000, z: 21000, a: [a0, a1], fov: 34 });
// building days: the whole floor first, then the part where that day's system has the most elements
const SHOTS = [[0, S.d1.t, AERIAL(-117, -100)], ...spread(S.d1.t, S.d1.end, [AERIAL(-100, -90), focus('air')]), [S.d2.t, S.d3.t, focus('air', -60)], [S.d3.t, S.d4.t, P.hall],
  ...spread(S.d4.t, S.d4.end, [AERIAL(-90, -80), focus('chw')]), [S.d5.t, S.d6.t, P.fcu],
  ...spread(S.d6.t, S.d6.end, [AERIAL(-80, -70), focus('water')]), [S.d7.t, S.d8.t, P.core],
  ...spread(S.d8.t, S.d8.end, [focus('fire'), focus('elec', -60)]), [S.d9.t, S.inside.t, P.east],
  ...spread(S.inside.t, S.inside.end, [I.hallUp, I.hallE, I.roomA, I.roomB, I.east]),
  ...spread(S.outside.t, S.outside.end, [O.rise, O.glide]), [S.cta.t, DURATION, O.top]];
const K = (s) => (s.look === 'part' ? 1.25 : 1);
const panelOut = (t) => smooth(win(t, S.inside.t, S.inside.t + 0.7));

const days = Array.from({ length: 9 }, (_, i) => [S['d' + (i + 1)], document.getElementById('day' + (i + 1))]);
const side = document.getElementById('side'), tag = document.getElementById('tag'), end = document.getElementById('end'), sub = document.getElementById('sub');
const card = document.getElementById('card'), [ck, ct] = card.children, fee = document.getElementById('fee');
await mount({
  size: SIZE, duration: DURATION, ...(TALL ? { shiftY: (t) => 280 * (1 - panelOut(t)) } : { shiftX: (t) => 380 * (1 - panelOut(t)) }),
  events: SECTIONS.map((s) => ({ t: s.t, id: s.id, sound: null })),
  camera: (t) => cameraOf(SHOTS, t, K),
  state: (t) => {
    const { shot } = playing(SHOTS, t);
    const ctx = t >= S.outside.t ? smooth(win(t, S.outside.t + 0.8, S.outside.t + 3)) : 0;
    const look = lookState(shot);
    if (shot.look === 'out') look.grey = 1 - ctx;
    return {
      grow: { context_str: win(t, 0.2, 1.4), context_arc: win(t, 0.5, 2.0), air: win(t, S.d1.t + 0.3, S.d2.end - 0.3), chw: win(t, S.d4.t + 0.3, S.d4.end - 0.3), water: win(t, S.d6.t + 0.3, S.d6.end - 0.3), fire: win(t, S.d8.t + 0.3, S.d8.end - 0.6), elec: win(t, S.d8.t + 0.8, S.d8.end - 0.3) },
      sat: Object.fromEntries([['context_str', ctx], ['context_arc', ctx], ...MEP.map((g) => [g, 1])]),
      cutZ: CUT_Z, ceil: 0, ...look,
    };
  },
  overlay: (t) => {
    let now = -1;
    days.forEach(([s, el], i) => { const on = t >= s.t && t < s.end; if (on) now = i; el.classList.toggle('on', on); el.classList.toggle('done', t >= s.end); });
    card.style.visibility = now >= 0 ? 'visible' : 'hidden';
    if (TALL) fee.style.display = now >= 0 ? 'none' : '';   // the fee waits in the card's place until day 1
    if (now >= 0) { ck.textContent = `Ngày ${now + 1}`; ct.textContent = ROWS[now]; }
    const out = panelOut(t);
    side.style.transform = TALL ? `translateY(${-900 * out}px)` : `translateX(${-800 * out}px)`;
    side.style.display = out >= 1 ? 'none' : '';
    const label = t >= S.cta.t ? null : t >= S.outside.t ? 'Bên ngoài' : t >= S.inside.t ? 'Bên trong công trình' : null;
    tag.style.display = label ? '' : 'none';
    if (label) tag.textContent = label;
    end.style.display = t >= S.cta.t ? '' : 'none';
    end.style.opacity = smooth((t - S.cta.t - 0.2) / 0.6);
    const line = LINES.find((l) => t >= l.t && t < l.end + 0.25);
    sub.style.display = line ? '' : 'none';
    if (line) sub.textContent = line.caption;
    if (!TALL) {   // over the model while the panel is up, centred once it has gone
      const left = 800 * (1 - out) + 240 * out, right = 64 * (1 - out) + 240 * out;
      sub.style.left = left + 'px'; sub.style.width = 1920 - left - right + 'px';
    }
  },
  layout: (render) => layoutAudit(render, LINES.map((l) => l.t + 0.5), TALL ? ['title', 'days', 'card', 'sub', 'tag', 'end'] : ['days', 'sub', 'logo', 'tag', 'end'], TALL ? [80, 360, 900, 1436] : [48, 40, 1872, 1040]),
});
