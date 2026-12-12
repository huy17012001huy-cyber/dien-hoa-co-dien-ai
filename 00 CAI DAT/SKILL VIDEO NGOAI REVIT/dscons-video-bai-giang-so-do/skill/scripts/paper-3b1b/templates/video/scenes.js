// DSCons starter scenes for a 3b1b-style lecture on a light engineering-drawing page (first made for demo D9).
// One scene per idea; motion keyed to spoken words via W(id, 'word'). Lines in walkthrough.json; every claim in
// data/facts.md. Keep the palette, the helpers, the MEP symbols and the overlay; replace the two example scenes and
// write one scene per idea (the full D9 lecture is the skill's example/scenes-d09.js).
const { clamp, prog, lerp, T, W, h, at, tex, svgRoot, setOp, move, fade, write, draw, pulse, fmt, C, alpha } = K;

// DSCons palette (brand): #005082 lines and text accents, #64C8DC only for large fills (water, flow), #EBF5FA paper.
const NAVY = '#005082', WATER = '#64C8DC', PAPER = '#EBF5FA', WHITE = '#ffffff', RED = '#b3261e', INK = '#1d2a33', MUTE = '#5b6b76';
Object.assign(C, { bg: PAPER, ink: INK, ink2: '#33434f', mute: MUTE, line: '#9fb8c8', blue: NAVY, teal: NAVY, yellow: NAVY,
  gold: NAVY, red: RED, green: NAVY, purple: NAVY, pink: RED });

// ───────── shared helpers ─────────
const box = (p, x, y, w, hh, html, col = NAVY, css = {}) =>
  at(p, x, y, 'box', html, { width: w + 'px', height: hh + 'px', borderColor: col, background: WHITE, ...css });
const line = (sv, x1, y1, x2, y2, col = NAVY, w = 3, extra = {}) => h('line', { x1, y1, x2, y2, stroke: col, 'stroke-width': w, 'stroke-linecap': 'round', ...extra }, sv);
const grp = (p, attrs = {}) => h('g', attrs, p);
const path = (p, d, col = NAVY, w = 3, extra = {}) =>
  h('path', { d, fill: 'none', stroke: col, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', ...extra }, p);
// arrow = drawn shaft + head that pops in when the shaft lands
const arrow = (sv, x1, y1, x2, y2, col = NAVY, w = 3) => {
  const g = h('g', {}, sv), a = Math.atan2(y2 - y1, x2 - x1), L = 16;
  const sh = line(g, x1, y1, x2 - Math.cos(a) * 6, y2 - Math.sin(a) * 6, col, w);
  const hd = h('polygon', { points: `${x2},${y2} ${x2 - L * Math.cos(a - .42)},${y2 - L * Math.sin(a - .42)} ${x2 - L * Math.cos(a + .42)},${y2 - L * Math.sin(a + .42)}`, fill: col }, g);
  return { g, update: (t, t0, d = .6, t1 = null) => { draw(sh, t, t0, d, t1); setOp(hd, (t >= t0 + d * .85 ? 1 : 0) * (t1 == null ? 1 : 1 - prog(t, t1, .4))); } };
};
const topTitle = (root, s) => at(root, 960, 92, 'title', s, { color: NAVY });
const lbl = (root, x, y, s, anchor = 'c', css = {}) =>
  at(root, x, y, 'lbl', s, { fontSize: '26px', color: NAVY, fontWeight: 700, background: alpha(PAPER, .92), padding: '2px 8px', borderRadius: '4px', ...css }, anchor);
const note = (root, s) => at(root, 1790, 905, 'note', s, {}, 'r');
const rnd = (seed => () => ((seed = (seed * 16807) % 2147483647) / 2147483647))(11);    // deterministic noise
const vis = (el, o) => { el.style.opacity = o; };

// ───────── drawn symbols (illustrative, labelled on screen) ─────────
// gate valve (van chặn): a bowtie; closed = filled
function sGate(p, x, y, s = 11, vert = false) {
  const g = grp(p, { transform: `translate(${x},${y}) rotate(${vert ? 90 : 0})` });
  g.body = h('path', { d: `M${-s},${-.8 * s} L${s},${.8 * s} L${s},${-.8 * s} L${-s},${.8 * s} Z`, fill: WHITE, stroke: NAVY,
    'stroke-width': Math.max(2, s / 5), 'stroke-linejoin': 'round' }, g);
  return g;
}
// check valve (van một chiều): a triangle pointing the way the water may go, with a stop bar
function sCheck(p, x, y, s = 11, rot = 0) {
  const g = grp(p, { transform: `translate(${x},${y}) rotate(${rot})` });
  h('path', { d: `M${-s},${-.85 * s} L${.7 * s},0 L${-s},${.85 * s} Z`, fill: WHITE, stroke: NAVY, 'stroke-width': Math.max(2, s / 5), 'stroke-linejoin': 'round' }, g);
  h('line', { x1: .7 * s, y1: -.85 * s, x2: .7 * s, y2: .85 * s, stroke: NAVY, 'stroke-width': Math.max(2.5, s / 4), 'stroke-linecap': 'round' }, g);
  return g;
}
// pressure reducing valve (van giảm áp), on a vertical pipe: a bowtie with an actuator box and an adjust arrow
function sPRV(p, x, y, s = 13) {
  const g = grp(p, { transform: `translate(${x},${y})` });
  h('path', { d: `M${-.8 * s},${-s} L${.8 * s},${s} L${-.8 * s},${s} L${.8 * s},${-s} Z`, fill: WHITE, stroke: NAVY, 'stroke-width': Math.max(2, s / 5), 'stroke-linejoin': 'round' }, g);
  h('line', { x1: 0, y1: 0, x2: 1.6 * s, y2: 0, stroke: NAVY, 'stroke-width': 2 }, g);
  h('rect', { x: 1.6 * s, y: -.6 * s, width: 1.1 * s, height: 1.2 * s, fill: WHITE, stroke: NAVY, 'stroke-width': 2 }, g);
  h('line', { x1: 1.5 * s, y1: .8 * s, x2: 2.8 * s, y2: -.8 * s, stroke: NAVY, 'stroke-width': 2 }, g);
  return g;
}
// pressure gauge (đồng hồ áp): a stem off the pipe, a dial and a needle
function sGauge(p, px, py, dx = 30, r = 11) {
  const g = grp(p), sgn = Math.sign(dx) || 1, cx = px + dx + sgn * r;
  h('line', { x1: px, y1: py, x2: px + dx, y2: py, stroke: NAVY, 'stroke-width': 2.5 }, g);
  h('circle', { cx, cy: py, r, fill: WHITE, stroke: NAVY, 'stroke-width': Math.max(2, r / 6) }, g);
  g.needle = h('line', { x1: cx, y1: py, x2: cx, y2: py - r * .75, stroke: NAVY, 'stroke-width': Math.max(2, r / 8), 'stroke-linecap': 'round' }, g);
  g.cx = cx; g.cy = py; g.r = r;
  g.setNeedle = deg => g.needle.setAttribute('transform', `rotate(${deg},${cx},${py})`);
  return g;
}
// centrifugal pump (bơm): a circle with a triangle
function sPump(p, x, y, r = 20) {
  const g = grp(p);
  g.ring = h('circle', { cx: x, cy: y, r, fill: WHITE, stroke: NAVY, 'stroke-width': Math.max(3, r / 8) }, g);
  h('path', { d: `M${x - r * .45},${y - r * .55} L${x + r * .6},${y} L${x - r * .45},${y + r * .55} Z`, fill: NAVY }, g);
  return g;
}
// water drops travelling along a path (a pure function of t)
function flow(p, d, n, r = 6) {
  const pa = h('path', { d, fill: 'none', stroke: 'none' }, p);
  const L = pa.getTotalLength();
  const dots = Array.from({ length: n }, () => h('circle', { r, fill: WATER, stroke: NAVY, 'stroke-width': 1.5, style: { opacity: 0 } }, p));
  return { update(t, o, speed = 140) {
    dots.forEach((c, i) => {
      const s = (((t * speed + i * L / n) % L) + L) % L, q = pa.getPointAtLength(s);
      c.setAttribute('cx', q.x); c.setAttribute('cy', q.y); c.style.opacity = o;
    });
  } };
}


// ───────── 1. Hook (example: replace with the lecture's own) ─────────
scene({ beats: [1], build(root) {
  const q = at(root, 960, 300, 'title', 'Câu hỏi mở đầu của bài', { color: NAVY });
  const sv = svgRoot(root), pipe = path(sv, 'M560,620 L1360,620', NAVY, 6);
  const pump = sPump(sv, 640, 620, 34), valve = sGate(sv, 900, 620, 18), chk = sCheck(sv, 1080, 620, 18);
  const gauge = sGauge(sv, 1240, 620, 0, 26);
  const fl = flow(sv, 'M560,620 L1360,620', 8, 8);
  const labels = [lbl(root, 640, 700, 'Bơm'), lbl(root, 900, 700, 'Van chặn'), lbl(root, 1080, 700, 'Van một chiều'), lbl(root, 1266, 560, 'Đồng hồ áp')];
  [pump, valve, chk, gauge].forEach(g => vis(g, 0));
  return t => {
    write(q, t, T(1) - .2, .9);
    draw(pipe, t, T(1) + .3, .8);
    [pump, valve, chk, gauge].forEach((g, i) => vis(g, prog(t, T(1) + .8 + i * .3, .4)));
    labels.forEach((l, i) => fade(l, t, T(1) + 1 + i * .3, .4));
    gauge.setNeedle(-60 + 100 * prog(t, T(1) + 2, 1.2));
    fl.update(t, prog(t, T(1) + 2, .5));
  };
} });

// ───────── 2. Title card ─────────
scene({ beats: [2], build(root) {
  const a = at(root, 960, 430, 'huge', 'Tên bài giảng', { color: NAVY, fontSize: '84px' });
  const rule = at(root, 960, 530, '', '', { width: '220px', height: '6px', background: WATER, borderRadius: '3px' });
  const c = at(root, 960, 600, 'lbl', 'Tên khóa · Bài số', { color: INK });
  return t => { write(a, t, T(2) - .3, 1.0); fade(rule, t, T(2) + .6, .5); fade(c, t, T(2) + .9, .6); };
} });

// ───────── last. The question back to the viewer, with the logo ─────────
{
  const LAST = window.TIMELINE.beats[window.TIMELINE.beats.length - 1].id;
  scene({ beats: [LAST], build(root) {
    const a = at(root, 960, 400, 'huge', 'Câu hỏi lại người xem?', { color: NAVY, fontSize: '72px' });
    const c = at(root, 960, 520, 't', 'Kể mình nghe nhé.', { color: INK, fontSize: '46px' });
    const logo = at(root, 960, 690, '', '<img src="assets/07_DSCons_XepNgang_DuongBan_KhongNen.svg" style="height:96px;display:block">');
    return t => { write(a, t, T(LAST) - .3, .9); fade(c, t, T(LAST) + .6, .5); fade(logo, t, T(LAST) + 1, .6); };
  } });
}

// ───────── overlay on every frame: draft tag, logo, captions (registered last, so it sits on top) ─────────
scene({ beats: window.TIMELINE.beats.map(b => b.id), build(root) {
  const beats = window.TIMELINE.beats;
  h('div', { cls: 'draft' }, root, 'Bản thử – nội dung chờ kiểm');
  const logo = h('img', { cls: 'logo', src: 'assets/07_DSCons_XepNgang_DuongBan_KhongNen.svg' }, root);
  const cap = h('div', { cls: 'cap' }, root);
  let shown = null;
  const last = beats[beats.length - 1];
  return t => {
    let cur = null;
    for (const b of beats) if (t >= b.vo_start - .15) cur = b;
    const txt = cur ? cur.text : '';
    if (txt !== shown) { cap.textContent = txt; shown = txt; }
    cap.style.opacity = cur ? 1 : 0;
    logo.style.opacity = 1 - prog(t, last.vo_start - .4, .4);
  };
} });
