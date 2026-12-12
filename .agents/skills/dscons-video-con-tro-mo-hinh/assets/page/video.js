// The film. A swarm of cursors orbits the logo, a laser scan lays down the architecture, then one chapter per system:
// the camera moves to that system and every cursor clicks its part of it into place, each click making exactly what is
// under it appear in its Revit colour. Then the finished floor: a glow sweep, each system lit in turn, and the call
// to action pressed on the music drop. Everything is a pure function of t: window.renderFrame(t).
import { makeCursor, preview, clamp, ease, out, back, rand, lerp, W, H } from './common.js';
import { loadColourScene } from './color-scene.js';
import { CONFIG, TL } from './config.js';

const { DURATION, SCAN0, SCAN1, CH0, CH_LEN, OVER0, GLOW0, GLOW1, SPOT0, SPOT_LEN, END_IN, CTA_CLICK } = TL;
const CHAPTERS = CONFIG.chapters.map(([sys, title], i) => ({ sys, title, t0: CH0 + i * CH_LEN, t1: CH0 + (i + 1) * CH_LEN }));
const NCUR = CONFIG.cursors;
const COLOURS = Array.from({ length: NCUR }, (_, c) => CONFIG.cursorColours[c % CONFIG.cursorColours.length]);
// Pieces that get a crosshair-dragged box when clicked (equipment): matched on the element label from scripts/rules.json
const EQUIP = /FCU|Tủ chữa cháy|Bình nóng lạnh|Tủ điện|Quạt hút|Hộp tiêu âm|Chụp hút|Máng cáp|Bồn cầu|Lavabo/;

const S = await loadColourScene({ cutY: 1.25, glowCss: 'drop-shadow(0 0 3px rgba(100,200,220,.95)) drop-shadow(0 0 9px rgba(100,200,220,.5))' });
const { els } = S;
window.DURATION = DURATION; window.SIZE = `${W}x${H}`;
const mepEls = els.filter((e) => !e.ctx && !e.hide);
const sysOf = (e) => (CHAPTERS.some((c) => c.sys === e.sys) ? e.sys : e.g);

// ---------- camera: overview, then each chapter leans to its system, then back out ----------
const OVERVIEW = { target: [0.4, 1.3, -0.2], dist: 27 };
CHAPTERS.forEach((ch) => {
  const es = mepEls.filter((e) => sysOf(e) === ch.sys);
  const c = es.length ? [0, 2].map((k) => es.reduce((a, e) => a + e.c[k], 0) / es.length) : [OVERVIEW.target[0], OVERVIEW.target[2]];
  ch.focus = { target: [lerp(OVERVIEW.target[0], c[0], 0.6), 1.6, lerp(OVERVIEW.target[2], c[1], 0.6)], dist: 20 };
});
const camAt = (t) => {
  let wsum = 0, tg = [0, 0, 0], dd = 0;
  for (const ch of CHAPTERS) {
    const k = ease((t - ch.t0 + 0.9) / 1.4) * (1 - ease((t - ch.t1 + 0.5) / 1.4));
    wsum += k; ch.focus.target.forEach((v, i) => { tg[i] += k * v; }); dd += k * ch.focus.dist;
  }
  const k = Math.min(1, wsum), target = wsum > 0 ? OVERVIEW.target.map((v, i) => lerp(v, tg[i] / wsum, k)) : OVERVIEW.target;
  const dist = wsum > 0 ? lerp(OVERVIEW.dist, dd / wsum, k) : OVERVIEW.dist;
  const e = ease((t - END_IN + 1) / 3);
  return { target, az: 22 + 0.55 * t, el: 47 + 4 * e, dist: dist + 3 * e };
};

// ---------- clicks: clusters of neighbouring pieces of one system ----------
const free = new Set(mepEls.map((e) => e.i)), clusters = [];
const vol = (e) => e.size_mm[0] * e.size_mm[1] * e.size_mm[2];
for (const seed of [...mepEls].sort((a, b) => vol(b) - vol(a))) {
  if (!free.has(seed.i)) continue;
  free.delete(seed.i);
  const big = EQUIP.test(seed.label), s = sysOf(seed);
  const near = big ? [] : mepEls.filter((e) => free.has(e.i) && sysOf(e) === s && Math.hypot(e.c[0] - seed.c[0], e.c[1] - seed.c[1], e.c[2] - seed.c[2]) < 0.8)
    .sort((a, b) => Math.hypot(a.c[0] - seed.c[0], a.c[2] - seed.c[2]) - Math.hypot(b.c[0] - seed.c[0], b.c[2] - seed.c[2])).slice(0, 2);
  near.forEach((e) => free.delete(e.i));
  clusters.push({ seed, items: [seed, ...near], big, sys: s, id: clusters.length });
}
// per chapter: one region per cursor (farthest-point start + k-means), nearest-neighbour tour, clicks over the chapter
const plans = COLOURS.map(() => []);
for (const ch of CHAPTERS) {
  const ks = clusters.filter((k) => k.sys === ch.sys);
  if (!ks.length) continue;
  const P = ks.map((k) => [k.seed.c[0], k.seed.c[2]]), n = Math.min(NCUR, ks.length);
  let cent = [P[0]];
  const dmin = P.map((p) => Math.hypot(p[0] - P[0][0], p[1] - P[0][1]));
  while (cent.length < n) { let bi = 0; dmin.forEach((d, i) => { if (d > dmin[bi]) bi = i; }); cent.push(P[bi]); P.forEach((p, i) => { dmin[i] = Math.min(dmin[i], Math.hypot(p[0] - P[bi][0], p[1] - P[bi][1])); }); }
  for (let it = 0; it < 10; it++) {
    const acc = cent.map(() => [0, 0, 0]);
    for (const k of ks) {
      let best = 0, bd = 1e9; cent.forEach((m, c) => { const d = (m[0] - k.seed.c[0]) ** 2 + (m[1] - k.seed.c[2]) ** 2; if (d < bd) { bd = d; best = c; } });
      k.cur = best; acc[best][0] += k.seed.c[0]; acc[best][1] += k.seed.c[2]; acc[best][2]++;
    }
    cent = cent.map((m, c) => acc[c][2] ? [acc[c][0] / acc[c][2], acc[c][1] / acc[c][2]] : m);
  }
  // cursors keep a stable hand-off: region r goes to the cursor whose last click is nearest
  const lastAt = (c) => { const p = plans[c][plans[c].length - 1]; return p ? [p.seed.c[0], p.seed.c[2]] : [0, 0]; };
  const owner = new Array(n), taken = new Set();
  cent.map((m, r) => ({ m, r })).sort((a, b) => ks.filter((k) => k.cur === b.r).length - ks.filter((k) => k.cur === a.r).length).forEach(({ m, r }) => {
    let bc = -1, bd = 1e9; for (let c = 0; c < NCUR; c++) { if (taken.has(c)) continue; const l = lastAt(c), d = Math.hypot(l[0] - m[0], l[1] - m[1]); if (d < bd) { bd = d; bc = c; } }
    owner[r] = bc; taken.add(bc);
  });
  for (let r = 0; r < n; r++) {
    const left = ks.filter((k) => k.cur === r), tour = [], c = owner[r];
    let at = [cent[r][0], 0, cent[r][1]];
    while (left.length) {
      let bi = 0, bd = 1e9; left.forEach((k, i) => { const d = Math.hypot(k.seed.c[0] - at[0], k.seed.c[2] - at[2]); if (d < bd) { bd = d; bi = i; } });
      const k = left.splice(bi, 1)[0]; tour.push(k); at = k.seed.c;
    }
    const w0 = ch.t0 + 0.55, w1 = ch.t1 - 0.35, step = (w1 - w0) / Math.max(1, tour.length);
    tour.forEach((k, j) => { k.t = w0 + c * 0.012 + (j + 0.5) * step + (rand(k.id) - 0.5) * step * 0.3; k.cur = c; plans[c].push(k); });
  }
}
plans.forEach((p) => p.sort((a, b) => a.t - b.t));
const reveal = new Float32Array(els.length).fill(-1);
for (const k of clusters) if (k.t != null) k.items.forEach((e, j) => { reveal[e.i] = k.t + j * 0.03; });
const clicks = clusters.filter((k) => k.t != null).sort((a, b) => a.t - b.t);

// ---------- DOM ----------
document.getElementById('endTitle').textContent = CONFIG.end.title;
document.getElementById('endSub').textContent = CONFIG.end.sub;
document.getElementById('cta').textContent = CONFIG.end.cta;
const ov = document.getElementById('ov');
const add = (cls, html = '') => { const d = document.createElement('div'); d.className = cls; d.innerHTML = html; ov.appendChild(d); return d; };
const ripples = Array.from({ length: 70 }, () => add('rip'));
const boxes = Array.from({ length: 12 }, () => add('sel'));
const curs = COLOURS.map((col) => makeCursor(ov, '', col));   // no text next to the cursors
const chip = document.getElementById('chip'), chipN = document.getElementById('chipN'), chipT = document.getElementById('chipT');

const pt = (k) => { const r = S.rectOf(k.seed, 1.1); return { x: r.cx, y: r.cy, r }; };
function flock(c, t, cx, cy, rad) {
  const a = t * (0.8 + 0.09 * (c % 7)) * (c % 2 ? 1 : -1) + c * 2.399;
  const r = rad * (0.55 + 0.45 * rand(c + 3)) + 18 * Math.sin(t * 1.7 + c);
  return { x: cx + Math.cos(a) * r * 1.4, y: cy + Math.sin(a) * r, kind: 'arrow', press: 0 };
}
function planPos(c, t) {
  const tour = plans[c];
  let prev = flock(c, CH0 - 1.2, 960, 540, 230), prevT = SCAN1 - 0.6;
  for (const k of tour) {
    const lead = k.big ? 0.34 : 0, arrive = k.t - lead - 0.04;
    if (t < arrive) {
      const span = Math.max(0.1, Math.min(0.8, arrive - prevT)), p = ease((t - (arrive - span)) / span);
      const q = pt(k), s = k.big ? { x: q.r.x, y: q.r.y } : q, bend = (rand(k.id) - 0.5) * 70 * Math.sin(p * Math.PI);
      if (t < arrive - span) return { x: prev.x + 14 * Math.sin(t * 1.3 + c), y: prev.y + 10 * Math.cos(t + c), kind: 'arrow', press: 0 };
      return { x: lerp(prev.x, s.x, p) + bend, y: lerp(prev.y, s.y, p) - bend * 0.5, kind: 'arrow', press: 0 };
    }
    if (t < k.t + 0.05) {
      if (k.big) { const r = pt(k).r, p = ease((t - (k.t - lead)) / lead); return { x: lerp(r.x, r.x + r.w, p), y: lerp(r.y, r.y + r.h, p), kind: 'cross', press: 1 }; }
      return { ...pt(k), kind: 'arrow', press: clamp(1 - Math.abs(t - k.t) / 0.06) };
    }
    const e = pt(k); prev = k.big ? { x: e.r.x + e.r.w, y: e.r.y + e.r.h } : e; prevT = k.t + 0.05;
  }
  return { x: prev.x + 16 * Math.sin(t * 1.3 + c), y: prev.y + 11 * Math.cos(t + c), kind: 'arrow', press: 0 };
}
const ctaEl = document.getElementById('cta');
function cursorPos(c, t) {
  if (t < SCAN0) return flock(c, t, 960, 540, 230);
  if (t < CH0 + 0.6) { const k = ease((t - SCAN0) / (CH0 + 0.6 - SCAN0)), a = flock(c, t, 960, 540, 230 + 200 * k), b = planPos(c, t); return { ...b, x: lerp(a.x, b.x, k * k), y: lerp(a.y, b.y, k * k), press: k > 0.95 ? b.press : 0 }; }
  if (t < OVER0) return planPos(c, t);
  const fk = ease((t - OVER0) / 1.2), f = flock(c, t, 960, 600, 360), p = planPos(c, t);
  if (t < END_IN + 0.8) return { ...f, x: lerp(p.x, f.x, fk), y: lerp(p.y, f.y, fk) };
  // gather on the button, cursor 0 presses it (positions in stage CSS pixels, so undo the render scale window.K)
  const r = ctaEl.getBoundingClientRect(), sr = document.getElementById('stage').getBoundingClientRect();
  const K = window.K || 1, g = { x: (r.left - sr.left + r.width * 0.55) / K, y: (r.top - sr.top + r.height * 0.6) / K };
  const gk = ease((t - (CTA_CLICK - 1.6)) / 1.2), o = flock(c, t, g.x, g.y + 60 * (c ? 1 : 0), lerp(360, c ? 150 : 0, gk));
  return { ...o, press: c === 0 ? clamp(1 - Math.abs(t - CTA_CLICK) / 0.12) : 0 };
}

// sound events for scripts/make_audio.py (read with: render.mjs --data EV): thinned clicks, chapter swooshes, scans, the press
const ev = [{ t: SCAN0, id: 'scan', sound: 'laser' }, { t: GLOW0, id: 'scan-2', sound: 'laser' }, { t: CTA_CLICK, id: 'cta-press', sound: 'click-big' },
  ...CHAPTERS.slice(1).map((ch, i) => ({ t: ch.t0 - 0.4, id: 'chapter-' + i, sound: 'whoosh-soft' }))];
let lastT = -1;
for (const k of clicks) if (k.t - lastT >= 0.07) { ev.push({ t: +k.t.toFixed(3), id: 'c' + k.id, sound: 'click' }); lastT = k.t; }
window.EV = ev.sort((a, b) => a.t - b.t);
window.TIMELINE = { ...TL, chapters: CHAPTERS.map((c) => ({ sys: c.sys, title: c.title, t0: c.t0, t1: c.t1 })) };
window.STATS = { clicks: clicks.length, perChapter: CHAPTERS.map((ch) => clicks.filter((k) => k.sys === ch.sys).length), unplaced: clusters.length - clicks.length };

// ---------- frame ----------
const shade = document.getElementById('shade'), end = document.getElementById('end'), logo0 = document.getElementById('logo0'), grid = document.getElementById('grid');
logo0.hidden = !CONFIG.showLogo;
end.querySelector('img').hidden = !CONFIG.showLogo;
const rulers = ['rt', 'rl', 'rc'].map((id) => document.getElementById(id));
const show = (d, a) => { d.style.opacity = a.toFixed(3); d.style.display = a > 0.002 ? '' : 'none'; };
const spotOf = (t) => { const i = Math.floor((t - SPOT0) / SPOT_LEN); return t >= SPOT0 && i < CHAPTERS.length ? i : -1; };

window.renderFrame = (t) => {
  S.setOrbit(camAt(t));
  const scanX = lerp(-12.8, 12.8, ease((t - SCAN0) / (SCAN1 - SCAN0))), glowX = lerp(12.8, -12.8, ease((t - GLOW0) / (GLOW1 - GLOW0)));
  const scanning = t > SCAN0 && t < SCAN1, glowing = t > GLOW0 && t < GLOW1;
  S.setLaser(scanning ? scanX : glowX, scanning ? out((t - SCAN0) / 0.2) * (1 - out((t - SCAN1 + 0.25) / 0.25)) : glowing ? 0.8 * out((t - GLOW0) / 0.2) * (1 - out((t - GLOW1 + 0.25) / 0.25)) : 0);
  const si = spotOf(t), spotSys = si >= 0 ? CHAPTERS[si].sys : null, spotK = si >= 0 ? clamp(1 - Math.abs((t - SPOT0) / SPOT_LEN - si - 0.5) * 2) : 0;
  for (const e of els) {
    const gl = glowing ? clamp(1 - Math.abs(e.c[0] - glowX) / 1.3) : 0;
    if (e.ctx) {
      const r = (e.c[0] + 12.8) / 25.6 * (SCAN1 - SCAN0) + SCAN0, s = clamp((t - r) / 0.25);
      const flash = t < SCAN1 + 0.6 ? clamp(1 - Math.abs(t - r) / 0.35) : 0;
      S.set(e.i, s, flash, flash * 0.25, 0.97 + 0.03 * out(s)); continue;
    }
    if (e.hide) { S.set(e.i, 0, 0, 0); continue; }
    const r = reveal[e.i], s = r < 0 ? 0 : clamp((t - r) / 0.22), since = t - r;
    const flash = r < 0 || since < 0 ? 0 : clamp(1 - since / 0.55);
    const spot = spotSys && sysOf(e) === spotSys ? Math.min(1, spotK * 1.6) : 0;
    S.set(e.i, s, Math.max(flash, gl, spot), Math.max(flash * 0.8, gl * 0.7, spot * 0.6), s > 0 ? 0.55 + 0.45 * back(s) : 1);
  }
  S.render();

  // ripples and drag boxes of the clicks around now
  let ri = 0, bi = 0, lo = 0, hi = clicks.length;
  while (lo < hi) { const m = (lo + hi) >> 1; if (clicks[m].t < t - 0.5) lo = m + 1; else hi = m; }
  for (let i = lo; i < clicks.length && clicks[i].t <= t + 0.36; i++) {
    const k = clicks[i], u = t - k.t;
    if (u >= 0 && u < 0.5 && ri < ripples.length) {
      const d = ripples[ri++], p = out(u / 0.5), q = pt(k);
      d.style.display = ''; d.style.borderColor = COLOURS[k.cur];
      d.style.transform = `translate(${q.x.toFixed(1)}px, ${q.y.toFixed(1)}px) scale(${(0.25 + 1.1 * p).toFixed(3)})`; d.style.opacity = (0.9 * (1 - p)).toFixed(3);
    }
    if (k.big && u > -0.34 && u < 0.3 && bi < boxes.length) {
      const d = boxes[bi++], r = pt(k).r, p = ease((u + 0.34) / 0.34);
      d.style.display = ''; d.style.opacity = (u < 0 ? 1 : 1 - u / 0.3).toFixed(3);
      Object.assign(d.style, { transform: `translate(${r.x.toFixed(1)}px, ${r.y.toFixed(1)}px)`, width: (r.w * p).toFixed(1) + 'px', height: (r.h * p).toFixed(1) + 'px' });
    }
  }
  for (; ri < ripples.length; ri++) ripples[ri].style.display = 'none';
  for (; bi < boxes.length; bi++) boxes[bi].style.display = 'none';

  // chip: chapter while building, system name while each system is lit
  const ci = CHAPTERS.findIndex((ch) => t >= ch.t0 - 0.2 && t < ch.t1 - 0.1);
  if (ci >= 0) {
    const ch = CHAPTERS[ci], a = out((t - ch.t0 + 0.2) / 0.35) * (1 - out((t - ch.t1 + 0.4) / 0.3));
    chipN.textContent = `${CONFIG.labels.chapter} ${ci + 1} / ${CHAPTERS.length}`; chipT.textContent = ch.title; show(chip, a); chip.style.transform = `translateX(${(-30 * (1 - a)).toFixed(1)}px)`;
  } else if (si >= 0) {
    chipN.textContent = CONFIG.labels.finish; chipT.textContent = CHAPTERS[si].title; show(chip, Math.min(1, spotK * 2)); chip.style.transform = 'none';
  } else show(chip, 0);

  const intro = 1 - out((t - SCAN0) / 0.5);
  show(logo0, CONFIG.showLogo ? out(t / 0.5) * intro : 0); logo0.style.transform = `scale(${(0.9 + 0.1 * out(t / 0.6) - 0.2 * (1 - intro)).toFixed(3)})`;
  grid.style.opacity = (0.8 * out(t / 0.6) * (1 - out((t - SCAN0) / 1.6))).toFixed(3);
  rulers.forEach((d) => show(d, out((t - 0.2) / 0.5) * (1 - out((t - END_IN) / 0.5))));
  show(shade, out((t - END_IN) / 0.7));
  const pe = out((t - END_IN - 0.4) / 0.6);
  show(end, pe); end.style.transform = `translate(-50%, calc(-50% + ${(30 * (1 - pe)).toFixed(1)}px))`;
  const press = clamp(1 - Math.abs(t - CTA_CLICK) / 0.14);
  ctaEl.style.transform = `scale(${(1 - 0.06 * press).toFixed(3)})`;
  ctaEl.style.boxShadow = t > CTA_CLICK ? `0 0 0 ${(20 * out((t - CTA_CLICK) / 0.5)).toFixed(1)}px rgba(100,200,220,${(0.7 * (1 - clamp((t - CTA_CLICK) / 0.9))).toFixed(3)})` : 'none';
  curs.forEach((cu, c) => { const p = cursorPos(c, t); cu.set(p.x, p.y, { kind: p.kind, press: p.press, alpha: clamp((t - 0.2 - c * 0.025) / 0.35) }); });
};

window.renderFrame(0);
window.READY = true;
preview(DURATION);
