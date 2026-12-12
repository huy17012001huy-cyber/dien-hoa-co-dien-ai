// D9 DSCons: "Đọc nhanh sơ đồ nguyên lý cấp nước tòa nhà", the 3b1b engine on a light engineering-drawing page.
// One scene per idea; motion keyed to spoken words via W(id, 'word'). Lines in walkthrough.json; claims in data/facts.md.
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

// ───────── the building schematic (left half), the same coordinates in every scene ─────────
const slab = i => 230 + 62.5 * i;                 // 8 floors between the roof (230) and the ground (730)
const by = k => slab(k + 1) - 22;                 // branch height of floor k (0 = top)
const RISER = 'M600,840 L600,120 L680,120 L680,140', DOWN = 'M860,215 L860,712';
function plant(sv) {
  const P = {};
  P.hl = grp(sv);                                 // route highlights sit under the pipes
  P.zones = grp(sv);
  P.bld = grp(sv);
  P.outline = path(P.bld, 'M180,730 L180,230 L960,230 L960,730', NAVY, 2.5, { 'stroke-opacity': .5 });
  P.slabs = [];
  for (let i = 1; i < 8; i++) P.slabs.push(path(P.bld, `M180,${slab(i)} L960,${slab(i)}`, NAVY, 1.5, { 'stroke-opacity': .28 }));
  P.gnd = grp(sv);
  P.ground = path(P.gnd, 'M140,730 L1000,730', NAVY, 3);
  for (let x = 156; x <= 996; x += 24) path(P.gnd, `M${x},734 l-14,14`, NAVY, 1.5, { 'stroke-opacity': .4 });
  P.ut = grp(sv);
  P.utWater = h('rect', { x: 213, y: 773, width: 214, height: 84, fill: alpha(WATER, .6) }, P.ut);
  P.utBox = path(P.ut, 'M210,760 H430 V860 H210 Z', NAVY, 3);
  P.rt = grp(sv);
  P.rtWater = h('rect', { x: 643, y: 158, width: 254, height: 54, fill: alpha(WATER, .6) }, P.rt);
  P.rtBox = path(P.rt, 'M640,140 H900 V215 H640 Z', NAVY, 3);
  P.pipes = grp(sv);
  P.suc = [path(P.pipes, 'M430,785 L490,785'), path(P.pipes, 'M430,840 L490,840')];
  P.dis = [path(P.pipes, 'M530,785 L600,785'), path(P.pipes, 'M530,840 L600,840')];
  P.riser = path(P.pipes, RISER);
  P.down = path(P.pipes, DOWN);
  P.br = [];
  for (let k = 0; k < 8; k++) P.br.push(path(P.pipes, `M860,${by(k)} L770,${by(k)} l0,12`, NAVY, 2.5));
  P.dev = grp(sv);                                // pumps, valves, gauges
  P.pump = [sPump(P.dev, 510, 785), sPump(P.dev, 510, 840)];
  P.gS = [sGate(P.dev, 462, 785), sGate(P.dev, 462, 840)];
  P.ck = [sCheck(P.dev, 553, 785), sCheck(P.dev, 553, 840)];
  P.gD = [sGate(P.dev, 578, 785), sGate(P.dev, 578, 840)];
  P.gTop = sGate(P.dev, 860, 245, 11, true);
  P.gauge1 = sGauge(P.dev, 600, 690, 28);
  P.prv = sPRV(P.dev, 860, 487);
  P.gauge2 = sGauge(P.dev, 860, 512, 28);
  P.stationDevices = [...P.gS, ...P.ck, ...P.gD];
  return P;
}
const showAll = P => [P.bld, P.gnd, P.ut, P.rt, P.pipes, P.dev].forEach(g => vis(g, 1));
// the labels of the parts, placed the same way in every scene
const partLabels = root => ({
  ut: lbl(root, 320, 895, 'Bể ngầm'), pump: lbl(root, 530, 895, 'Trạm bơm'), riser: lbl(root, 585, 420, 'Ống đứng', 'r'),
  rt: lbl(root, 915, 177, 'Bể mái', 'l'), floors: lbl(root, 755, 322, 'Các tầng', 'r'), prv: lbl(root, 906, 487, 'Van giảm áp', 'l'),
});

// ───────── 1. Hook: a tangle of symbols, then the one path of the water ─────────
scene({ beats: [1, 2, 3], build(root) {
  const sv = svgRoot(root);
  const jam = grp(sv), items = [];
  for (let i = 0; i < 26; i++) {
    const x = 300 + rnd() * 1320, y = 220 + rnd() * 600, k = i % 5, s = 12 + rnd() * 8;
    const g = grp(jam);
    path(g, rnd() > .5 ? `M${x - 70},${y} L${x + 70},${y}` : `M${x},${y - 60} L${x},${y + 60}`, NAVY, 2.5, { 'stroke-opacity': .55 });
    if (k === 0) sGate(g, x, y, s); else if (k === 1) sCheck(g, x, y, s); else if (k === 2) sPump(g, x, y, s * 1.5);
    else if (k === 3) sGauge(g, x, y, 24, s); else sGate(g, x, y, s, true);
    vis(g, 0); items.push(g);
  }
  const ground = path(sv, 'M380,800 L1540,800', NAVY, 3);
  const up = path(sv, 'M560,800 L560,250', NAVY, 6), across = path(sv, 'M560,250 L1360,250', NAVY, 6);
  const fall = path(sv, 'M1360,250 L1360,780', NAVY, 6);
  const taps = [370, 480, 590, 700].map(y => path(sv, `M1360,${y} L1240,${y}`, NAVY, 4));
  const fl = flow(sv, 'M560,800 L560,250 L1360,250 L1360,780', 14, 8);
  const lDuoi = at(root, 560, 845, 't', 'dưới đất', { color: NAVY, fontWeight: 700 });
  const lMai = at(root, 960, 205, 't', 'lên mái', { color: NAVY, fontWeight: 700 });
  const lTang = at(root, 1400, 520, 't', 'xuống từng tầng', { color: NAVY, fontWeight: 700 }, 'l');
  return t => {
    const calm = 1 - .85 * prog(t, W(2, 'đơn giản') - .3, .8);
    items.forEach((g, i) => vis(g, prog(t, T(1) + .07 * i, .35) * calm));
    draw(ground, t, T(3) - .4, .6);
    draw(up, t, W(3, 'dưới') - .2, .8); write(lDuoi, t, W(3, 'dưới') - .2, .6);
    draw(across, t, W(3, 'lên') - .2, .8); write(lMai, t, W(3, 'lên') - .2, .6);
    draw(fall, t, W(3, 'xuống') - .2, .8); write(lTang, t, W(3, 'xuống') - .1, .7);
    taps.forEach((p, i) => draw(p, t, W(3, 'xuống') + .2 + .15 * i, .4));
    fl.update(t, prog(t, W(3, 'xuống') + .5, .5), 220);
  };
} });

// ───────── 2. Title ─────────
scene({ beats: [4], build(root) {
  const a = at(root, 960, 400, 'huge', 'Đọc nhanh sơ đồ nguyên lý', { color: NAVY, fontSize: '84px' });
  const b = at(root, 960, 510, 'huge', 'cấp nước tòa nhà', { color: NAVY, fontSize: '84px' });
  const rule = at(root, 960, 600, '', '', { width: '220px', height: '6px', background: WATER, borderRadius: '3px' });
  const c = at(root, 960, 670, 'lbl', 'Diễn họa Cơ Điện bằng AI · Bài giảng mẫu', { color: INK });
  return t => { write(a, t, T(4) - .3, 1.0); write(b, t, T(4) + .3, .9); fade(rule, t, T(4) + .9, .5); fade(c, t, T(4) + 1.2, .6); };
} });

// ───────── 3. The spine: the water's path, then the roadmap ─────────
scene({ beats: [5, 6, 7], build(root) {
  const sv = svgRoot(root), P = plant(sv);
  vis(P.prv, 0); vis(P.gauge2, 0);
  const steps = [['Bể ngầm', 'bể ngầm'], ['Trạm bơm', 'trạm'], ['Ống đứng', 'ống đứng'], ['Bể mái', 'bể mái'], ['Các tầng', 'các tầng']]
    .map(([s, w], i) => ({ w, el: box(root, 1440, 230 + i * 120, 380, 70, s, NAVY, { fontWeight: 700 }) }));
  const arr = [0, 1, 2, 3].map(i => arrow(sv, 1440, 268 + i * 120, 1440, 312 + i * 120, NAVY, 3));
  const chips = ['① Trạm bơm', '② Lên bể mái', '③ Vùng áp lực', '④ Van và đồng hồ']
    .map((s, i) => box(root, 1440, 300 + i * 120, 440, 80, s, NAVY, { fontSize: '34px', fontWeight: 700, color: NAVY }));
  const chipW = ['trạm', 'đường lên', 'vùng', 'van'];
  return t => {
    const out = T(7) - .25;
    draw(P.outline, t, T(5) - .3, 1.0); P.slabs.forEach((s, i) => draw(s, t, T(5) + .1 * i, .6));
    draw(P.ground, t, W(5, 'dưới') - .3, .8);
    vis(P.gnd, prog(t, W(5, 'dưới') - .3, .4));
    vis(P.ut, prog(t, W(5, 'bể ngầm') - .2, .5)); vis(P.rt, prog(t, W(5, 'bể mái') - .2, .5));
    const tP = W(6, 'trạm') - .2;
    P.suc.concat(P.dis).forEach(p => draw(p, t, tP, .5));
    [...P.pump, ...P.stationDevices].forEach(g => vis(g, prog(t, tP + .2, .4)));
    draw(P.riser, t, W(6, 'ống đứng') - .3, 1.0); vis(P.gauge1, prog(t, W(6, 'ống đứng') + .5, .4));
    vis(P.gTop, prog(t, W(6, 'các tầng') - .3, .4));
    draw(P.down, t, W(6, 'các tầng') - .4, .8); P.br.forEach((p, i) => draw(p, t, W(6, 'các tầng') + .1 * i, .4));
    steps.forEach((s, i) => fade(s.el, t, W(6, s.w) - .2, .4, out));
    arr.forEach((a, i) => a.update(t, W(6, steps[i + 1].w) - .3, .3, out));
    chips.forEach((c, i) => fade(c, t, W(7, chipW[i]) - .2, .45));
  };
} });

// ───────── 4. ① The underground tank and the pump station ─────────
scene({ beats: [8, 9, 10, 11, 12], build(root) {
  const sv = svgRoot(root), P = plant(sv), L = partLabels(root);
  vis(P.prv, 0); vis(P.gauge2, 0);
  const ttl = topTitle(root, '① Bể ngầm và trạm bơm');
  const mag = h('circle', { cx: 515, cy: 812, r: 78, fill: 'none', stroke: NAVY, 'stroke-width': 3, 'stroke-dasharray': '10 8' }, sv);
  const lead = path(sv, 'M593,800 L1110,520', NAVY, 2, { 'stroke-dasharray': '8 8', 'stroke-opacity': .6 });
  // enlarged pump set on the right: two pumps in parallel
  const z = grp(sv);
  const zl = [path(z, 'M1160,380 L1160,640'), path(z, 'M1160,400 L1386,400'), path(z, 'M1160,620 L1386,620'),
    path(z, 'M1474,400 L1700,400'), path(z, 'M1474,620 L1700,620'), path(z, 'M1700,640 L1700,300')];
  const zHead = h('polygon', { points: '1700,282 1688,304 1712,304', fill: NAVY }, z);
  const zp = [sPump(z, 1430, 400, 44), sPump(z, 1430, 620, 44)];
  const zv = [sGate(z, 1260, 400, 16), sGate(z, 1260, 620, 16), sCheck(z, 1560, 400, 16), sCheck(z, 1560, 620, 16), sGate(z, 1630, 400, 16), sGate(z, 1630, 620, 16)];
  const xA = line(z, 1400, 370, 1460, 430, RED, 6), xB = line(z, 1460, 370, 1400, 430, RED, 6);
  const f1 = flow(z, 'M1160,400 L1700,400 L1700,300', 7, 7), f2 = flow(z, 'M1160,620 L1700,620 L1700,300', 7, 7);
  const lMain = at(root, 1430, 330, 'lbl', 'Bơm chính', { color: NAVY, fontWeight: 700 });
  const lStby = at(root, 1430, 692, 'lbl', 'Bơm dự phòng', { color: NAVY, fontWeight: 700 });
  const lBad = at(root, 1430, 472, 'lbl', 'hỏng / bảo trì', { color: RED, fontSize: '28px', fontWeight: 700 });
  const ok = box(root, 1430, 800, 560, 72, 'Cấp nước không gián đoạn', NAVY, { fontWeight: 700, color: NAVY });
  const nt = note(root, 'Ký hiệu minh họa');
  return t => {
    write(ttl, t, T(8) - .4, .8);
    const dimO = 1 - .7 * prog(t, T(8) - .4, .5);
    [P.bld, P.rt, P.riser, P.down, P.gTop, P.gauge1].concat(P.br).forEach(g => vis(g, dimO));
    P.utWater.setAttribute('y', lerp(857, 773, prog(t, W(8, 'trữ') - .3, 1.2)));
    P.utWater.setAttribute('height', lerp(0, 84, prog(t, W(8, 'trữ') - .3, 1.2)));
    fade(L.ut, t, W(8, 'bể ngầm') - .2, .4);
    setOp(mag, prog(t, T(9) - .2, .5)); setOp(lead, prog(t, T(9) + .3, .5));
    zl.forEach((p, i) => draw(p, t, W(9, 'trạm') - .2 + .08 * i, .5));
    setOp(zHead, prog(t, W(9, 'trạm') + .4, .3));
    zv.forEach((v, i) => vis(v, prog(t, W(9, 'trạm') + .3 + .05 * i, .3)));
    fade(L.pump, t, W(9, 'trạm') - .2, .4);
    vis(zp[0], prog(t, W(9, 'bơm chính') - .2, .4)); fade(lMain, t, W(9, 'bơm chính') - .1, .4);
    vis(zp[1], prog(t, W(9, 'dự phòng') - .2, .4)); fade(lStby, t, W(9, 'dự phòng') - .1, .4);
    const broke = W(11, 'hỏng') - .1;
    f1.update(t, prog(t, W(10, 'chạy') - .3, .4) * (1 - prog(t, broke, .3)));
    draw(xA, t, broke, .25); draw(xB, t, broke + .15, .25); fade(lBad, t, broke + .2, .4);
    zp[0].ring.setAttribute('stroke', t >= broke ? RED : NAVY);
    f2.update(t, prog(t, W(11, 'dự phòng') - .2, .4));
    zp[1].ring.setAttribute('stroke-width', t >= W(11, 'dự phòng') - .2 && t < W(11, 'dự phòng') + .8 ? 9 : 5.5);
    fade(ok, t, T(12) - .1, .5);
    fade(nt, t, T(9), .5);
  };
} });

// ───────── 5. ② Up to the roof tank, down to the floors ─────────
scene({ beats: [13, 14, 15, 16], build(root) {
  const sv = svgRoot(root), P = plant(sv), L = partLabels(root);
  vis(P.prv, 0); vis(P.gauge2, 0);
  const ttl = topTitle(root, '② Lên bể mái, xuống các tầng');
  const hlUp = path(P.hl, RISER, WATER, 16, { 'stroke-opacity': .55 });
  const hlDown = path(P.hl, DOWN, WATER, 16, { 'stroke-opacity': .55 });
  const hlBr = [0, 1, 2, 3, 4, 5, 6, 7].map(k => path(P.hl, `M860,${by(k)} L770,${by(k)}`, WATER, 12, { 'stroke-opacity': .55 }));
  const fUp = flow(sv, RISER, 9, 7), fDown = flow(sv, DOWN, 7, 7);
  const fBr = [0, 1, 2, 3, 4, 5, 6, 7].map(k => flow(sv, `M860,${by(k)} L770,${by(k)}`, 2, 5));
  const grav = arrow(sv, 995, 300, 995, 680, NAVY, 4);
  const items = [['↑ Ống đứng: bơm đẩy lên', 13, 'ống'], ['■ Bể mái: trữ nước trên cao', 14, 'bể mái'], ['↓ Xuống tầng: nhờ trọng lực', 15, 'trọng']]
    .map(([s, b, w], i) => ({ b, w, el: at(root, 1110, 300 + i * 90, 't', s, { color: INK, fontSize: '36px' }, 'l') }));
  const lg = [['Đường lên mái', 16, 'lên mái'], ['Đường xuống từng tầng', 16, 'xuống']]
    .map(([s, b, w], i) => ({ b, w, el: at(root, 1190, 650 + i * 80, 'lbl', s, { color: NAVY, fontWeight: 700 }, 'l'),
      sw: h('rect', { x: 1110, y: 640 + i * 80, width: 60, height: 20, rx: 4, fill: alpha(WATER, .6), style: { opacity: 0 } }, sv) }));
  return t => {
    write(ttl, t, T(13) - .4, .8);
    fade(L.ut, t, T(13) - .4, .4); fade(L.pump, t, T(13) - .4, .4);
    fUp.update(t, prog(t, W(13, 'đẩy') - .2, .4), 160); fade(L.riser, t, W(13, 'ống đứng') - .2, .4);
    const fill = prog(t, W(14, 'bể mái') - .3, 1.4);
    P.rtWater.setAttribute('y', lerp(212, 158, fill)); P.rtWater.setAttribute('height', lerp(0, 54, fill));
    fade(L.rt, t, W(14, 'bể mái') - .2, .4);
    fDown.update(t, prog(t, W(15, 'chảy') - .2, .4), 120);
    fBr.forEach((f, k) => f.update(t, prog(t, W(15, 'các tầng') + .08 * k, .3), 60));
    fade(L.floors, t, W(15, 'các tầng') - .1, .4);
    grav.update(t, W(15, 'trọng') - .3, .8);
    items.forEach(it => write(it.el, t, W(it.b, it.w) - .25, .7));
    draw(hlUp, t, W(16, 'lên mái') - .3, .8);
    draw(hlDown, t, W(16, 'xuống') - .3, .7); hlBr.forEach((p, k) => draw(p, t, W(16, 'xuống') + .1 + .07 * k, .3));
    lg.forEach(x => { fade(x.el, t, W(x.b, x.w) - .2, .4); setOp(x.sw, prog(t, W(x.b, x.w) - .2, .4)); });
  };
} });

// ───────── 6. ③ Pressure zones and the pressure reducing valve ─────────
scene({ beats: [17, 18, 19, 20, 21, 22, 23], build(root) {
  const sv = svgRoot(root), P = plant(sv), L = partLabels(root);
  vis(P.gauge2, 0);
  const ttl = topTitle(root, '③ Chia vùng áp lực');
  const zUp = h('rect', { x: 182, y: 232, width: 776, height: 247, fill: alpha(NAVY, .05), style: { opacity: 0 } }, P.zones);
  const zLo = h('rect', { x: 182, y: 481, width: 776, height: 247, fill: alpha(WATER, .16), style: { opacity: 0 } }, P.zones);
  const bound = path(sv, 'M160,480 L980,480', NAVY, 3, { 'stroke-dasharray': '14 10' });
  const brU = path(sv, 'M150,236 L162,236 L162,474 L150,474', NAVY, 3), brL = path(sv, 'M150,486 L162,486 L162,724 L150,724', NAVY, 3);
  const zlU = lbl(root, 196, 300, 'Vùng trên', 'l'), zlL = lbl(root, 196, 660, 'Vùng dưới', 'l');
  const len0 = k => 50 + 32 * k, len1 = k => (k < 4 ? len0(k) : 50 + 32 * (k - 4));
  const bars = [0, 1, 2, 3, 4, 5, 6, 7].map(k => h('rect', { x: 990, y: by(k) - 9, width: 0, height: 18, rx: 3, fill: alpha(WATER, .85), stroke: NAVY, 'stroke-width': 1.5 }, sv));
  const bh = at(root, 990, 247, 'note', 'Áp lực (minh họa, không theo tỉ lệ)', { color: MUTE }, 'l');
  const head = at(root, 1310, 300, 't', 'Tòa cao tầng', { color: NAVY, fontWeight: 700, fontSize: '40px' }, 'l');
  const r1 = at(root, 1310, 390, 't', 'Càng thấp, áp càng lớn', { color: INK, fontSize: '34px' }, 'l');
  const r2 = at(root, 1310, 460, 't', 'Áp quá cao: nhanh hỏng', { color: RED, fontSize: '34px', fontWeight: 700 }, 'l');
  const r3 = at(root, 1310, 560, 't', 'Chia nhiều vùng áp lực', { color: NAVY, fontSize: '34px', fontWeight: 700 }, 'l');
  const r4 = at(root, 1310, 630, 't', 'Vùng thấp: qua van giảm áp', { color: INK, fontSize: '34px' }, 'l');
  const nt = note(root, 'Ký hiệu minh họa');
  return t => {
    write(ttl, t, T(17) - .4, .8);
    write(head, t, T(17) + .1, .6);
    const grow = W(18, 'càng') - .2, shrink = W(23, 'hạ') - .2, hot = W(19, 'áp quá') - .2;
    bars.forEach((b, k) => {
      const g = prog(t, grow + .12 * k, .5), s = prog(t, shrink, .9);
      b.setAttribute('width', lerp(len0(k), len1(k), s) * g);
      const red = k >= 5 && t >= hot && s < .5;
      b.setAttribute('fill', red ? alpha(RED, .75) : alpha(WATER, .85)); b.setAttribute('stroke', red ? RED : NAVY);
    });
    fade(bh, t, grow, .4); write(r1, t, W(18, 'càng') - .1, .7); write(r2, t, hot, .7);
    setOp(bound, prog(t, W(20, 'chia') - .2, .5));
    draw(brU, t, W(20, 'vùng') - .2, .5); draw(brL, t, W(20, 'vùng') - .1, .5);
    fade(zlU, t, W(20, 'vùng'), .4); fade(zlL, t, W(20, 'vùng') + .15, .4); write(r3, t, W(20, 'chia') - .1, .7);
    setOp(zUp, prog(t, W(21, 'nhóm') - .2, .5)); setOp(zLo, prog(t, W(21, 'nhóm') - .1, .5));
    const tv = W(22, 'van giảm') - .25;
    vis(P.prv, prog(t, tv, .3)); P.prv.setAttribute('transform', `translate(860,487) scale(${pulse(t, tv + .2, .8, .35)})`);
    fade(L.prv, t, tv + .2, .4); write(r4, t, tv, .7);
    fade(nt, t, tv, .5);
  };
} });

// ───────── 7. ④ Valves and gauges ─────────
scene({ beats: [24, 25, 26, 27, 28, 29], build(root) {
  const sv = svgRoot(root), P = plant(sv);
  const ttl = topTitle(root, '④ Van và đồng hồ');
  const mag = h('circle', { cx: 530, cy: 805, r: 92, fill: 'none', stroke: NAVY, 'stroke-width': 3, 'stroke-dasharray': '10 8' }, sv);
  const lead = path(sv, 'M615,770 L1110,560', NAVY, 2, { 'stroke-dasharray': '8 8', 'stroke-opacity': .6 });
  // enlarged line on the right: gate · pump · check · gate · riser with a gauge
  const z = grp(sv);
  const iso = h('rect', { x: 1215, y: 520, width: 330, height: 80, rx: 8, fill: alpha(MUTE, .18), style: { opacity: 0 } }, z);
  const main = path(z, 'M1110,560 L1700,560 L1700,300', NAVY, 5);
  const head = h('polygon', { points: '1700,280 1686,306 1714,306', fill: NAVY, style: { opacity: 0 } }, z);
  const gA = sGate(z, 1200, 560, 20), pump = sPump(z, 1320, 560, 42), ck = sCheck(z, 1450, 560, 20), gB = sGate(z, 1580, 560, 20);
  const gg = sGauge(z, 1700, 380, 36, 20);
  const fwd = flow(z, 'M1110,560 L1700,560 L1700,300', 8, 7);
  const back = arrow(sv, 1545, 512, 1385, 512, RED, 4);
  const xA = line(sv, 1435, 497, 1465, 527, RED, 5), xB = line(sv, 1465, 497, 1435, 527, RED, 5);
  const lCk = at(root, 1450, 470, 'lbl', 'Van một chiều', { color: NAVY, fontWeight: 700, fontSize: '28px' });
  const lPump = at(root, 1320, 630, 'lbl', 'Bơm', { color: INK, fontSize: '28px' });
  const lgA = at(root, 1200, 630, 'lbl', 'Van chặn', { color: NAVY, fontWeight: 700, fontSize: '28px' });
  const lgB = at(root, 1580, 630, 'lbl', 'Van chặn', { color: NAVY, fontWeight: 700, fontSize: '28px' });
  const lGg = at(root, 1676, 380, 'lbl', 'Đồng hồ áp', { color: NAVY, fontWeight: 700, fontSize: '28px' }, 'r');
  const lIso = at(root, 1380, 700, 'lbl', 'Đoạn cô lập để bảo trì', { color: INK, fontSize: '28px' });
  const lRun = at(root, 1380, 750, 'lbl', 'Phần còn lại vẫn chạy', { color: NAVY, fontSize: '28px', fontWeight: 700 });
  const nt = note(root, 'Ký hiệu minh họa, mỗi bản vẽ có thể khác');
  return t => {
    write(ttl, t, T(24) - .4, .8);
    const dim = 1 - .65 * prog(t, T(24), .5);
    [P.bld, P.rt, P.riser, P.down, P.gTop, P.prv, P.gauge1, P.gauge2, P.ut].concat(P.br).forEach(g => vis(g, dim));
    setOp(mag, prog(t, W(24, 'ký hiệu') - .3, .5)); setOp(lead, prog(t, W(24, 'đường ống') - .2, .5));
    draw(main, t, T(25) - .5, .9); setOp(head, prog(t, T(25) + .3, .3));
    vis(pump, prog(t, T(25) - .2, .4)); fade(lPump, t, T(25), .4);
    const tc = W(25, 'một chiều') - .3;
    vis(ck, prog(t, tc, .3)); ck.setAttribute('transform', `translate(1450,560) scale(${pulse(t, tc + .2, .8, .3)})`); fade(lCk, t, tc, .4);
    const stop = W(26, 'chặn') - .2;
    fwd.update(t, prog(t, W(26, 'đi lên') - .3, .4) * (1 - prog(t, stop, .3)), 150);
    back.update(t, stop, .6, T(27) - .2); draw(xA, t, stop + .5, .2, T(27) - .2); draw(xB, t, stop + .6, .2, T(27) - .2);
    const tg = W(27, 'van chặn') - .3;
    [gA, gB].forEach((g, i) => vis(g, prog(t, tg + .15 * i, .3)));
    fade(lgA, t, tg, .4); fade(lgB, t, tg + .15, .4);
    vis(P.gTop, Math.max(dim, prog(t, W(27, 'nhánh') - .2, .3)));
    P.gTop.setAttribute('transform', `translate(860,245) rotate(90) scale(${pulse(t, W(27, 'nhánh'), .8, .5)})`);
    const shut = W(28, 'đóng') - .2;
    [gA, gB].forEach(g => g.body.setAttribute('fill', t >= shut ? NAVY : WHITE));
    setOp(iso, prog(t, W(28, 'cô lập') - .2, .4)); fade(lIso, t, W(28, 'cô lập') - .1, .4);
    fade(lRun, t, W(28, 'còn lại') - .2, .4);
    const tq = W(29, 'đồng hồ') - .3;
    vis(gg, prog(t, tq, .4)); fade(lGg, t, tq, .4);
    gg.setNeedle(lerp(-50, 40, prog(t, W(29, 'kiểm tra') - .3, 1.2)));
    [P.gauge1, P.gauge2].forEach(g => { if (t >= tq) vis(g, 1); });
    fade(nt, t, T(25), .5);
  };
} });

// ───────── 8. Recap: follow the water ─────────
scene({ beats: [30, 31, 32, 33], build(root) {
  const sv = svgRoot(root), P = plant(sv), L = partLabels(root);
  const ttl = topTitle(root, 'Tóm lại');
  const route = flow(sv, RISER + ' M860,215 L860,712', 16, 7);
  const rows = [['Bể ngầm → trạm bơm (có dự phòng)', 31, 'bể ngầm'], ['Ống đứng → bể mái', 31, 'ống đứng'], ['Xuống các tầng theo từng vùng', 31, 'xuống']]
    .map(([s, b, w], i) => ({ b, w, el: at(root, 1110, 250 + i * 66, 't', s, { color: INK, fontSize: '32px' }, 'l') }));
  const icons = grp(sv);
  const dev = [['Van một chiều: chống chảy ngược', 'một chiều', g => sCheck(g, 1125, 0, 13)], ['Van giảm áp: hạ áp', 'giảm áp', g => sPRV(g, 1118, 0, 11)],
    ['Van chặn: để bảo trì', 'van chặn', g => sGate(g, 1125, 0, 13)], ['Đồng hồ áp: để kiểm tra', 'đồng hồ', g => sGauge(g, 1104, 0, 10, 12)]]
    .map(([s, w, mk], i) => {
      const y = 480 + i * 66, g = grp(icons, { transform: `translate(0,${y})`, style: { opacity: 0 } });
      mk(g);
      return { w, g, el: at(root, 1170, y, 't', s, { color: INK, fontSize: '32px' }, 'l') };
    });
  const tip = box(root, 1440, 800, 640, 76, 'Luôn đối chiếu bảng chú thích ký hiệu', NAVY, { fontWeight: 700, color: NAVY });
  return t => {
    write(ttl, t, T(30) - .4, .7);
    route.update(t, prog(t, W(30, 'lần theo') - .3, .5), 180);
    [['ut', 'bể ngầm'], ['pump', 'trạm'], ['riser', 'ống đứng'], ['rt', 'bể mái'], ['floors', 'các tầng']]
      .forEach(([k, w]) => fade(L[k], t, W(31, w) - .2, .4));
    fade(L.prv, t, W(32, 'giảm áp') - .2, .4);
    rows.forEach(r => write(r.el, t, W(r.b, r.w) - .25, .7));
    dev.forEach(d => { const t0 = W(32, d.w) - .25; vis(d.g, prog(t, t0, .4)); write(d.el, t, t0, .7); });
    fade(tip, t, W(33, 'đối chiếu') - .3, .5);
  };
} });

// ───────── 9. The question ─────────
scene({ beats: [34], build(root) {
  const a = at(root, 960, 380, 'huge', 'Anh chị đọc sơ đồ cấp nước', { color: NAVY, fontSize: '72px' });
  const b = at(root, 960, 470, 'huge', 'hay vướng chỗ nào?', { color: NAVY, fontSize: '72px' });
  const c = at(root, 960, 580, 't', 'Kể mình nghe nhé.', { color: INK, fontSize: '46px' });
  const logo = at(root, 960, 730, '', '<img src="assets/07_DSCons_XepNgang_DuongBan_KhongNen.svg" style="height:96px;display:block">');
  return t => { write(a, t, T(34) - .3, .9); write(b, t, T(34) + .3, .8); fade(c, t, W(34, 'kể') - .2, .5); fade(logo, t, W(34, 'kể') + .3, .6); };
} });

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
