// Effects for scene-color.js pages. A page lists them in mount({ fx: [flow(FLOW), legend(SYSTEMS), ...] }) and drives
// them from its state(t) with the keys each one names below. 3D parts sit in ctx.fxScene (drawn over the model with its
// depth, so walls hide them); words are HTML so they stay sharp and the layout check sees them.
// The model's own new keys (no effect needed): drawZ (mm, edges and faces above it hidden: the draw-on), faces 0..1,
// edgeColor, ceilReveal 0..1 (ceilings wipe away along x), ceilLift (mm), explode 0..1 (+ explodeGap mm), and
// camera(t) → { ortho: half height in mm } for isometric or plan shots.
import * as THREE from './lib/three.module.js';
import { smooth, EXPLODE_ORDER, liftOf } from './scene-color.js';

const STYLE = `
.fx-legend { position: absolute; box-sizing: border-box; background: rgba(255,255,255,.95); border-left: 10px solid var(--dark); padding: 18px 24px 20px; font-family: Arial, sans-serif; color: var(--ink); }
.fx-legend .h { font-size: 26px; font-weight: 700; color: var(--dark); margin-bottom: 10px; }
.fx-legend .row { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; padding: 6px 0; transition: none; }
.fx-legend .row > i { width: 22px; height: 22px; border-radius: 4px; flex: none; }
.fx-legend .row > b { font-size: 30px; }
.fx-legend .kinds { flex-basis: 100%; display: none; flex-wrap: wrap; gap: 6px 16px; padding-left: 34px; font-size: 22px; color: var(--mute); }
.fx-legend .kinds span { display: inline-flex; align-items: center; gap: 8px; }
.fx-legend .kinds i { width: 14px; height: 14px; border-radius: 3px; display: inline-block; }
.fx-legend .row.on .kinds { display: flex; }
.fx-frame { position: absolute; box-sizing: border-box; border: 3px solid var(--dark); pointer-events: none; }
.fx-frame span { position: absolute; left: 0; top: -40px; background: var(--dark); color: #fff; font: 700 22px Arial, sans-serif; padding: 6px 12px; }
.fx-card { position: absolute; left: 0; top: 0; width: 0; height: 0; }
.fx-card i { position: absolute; left: -9px; top: -9px; width: 10px; height: 10px; border-radius: 50%; background: #fff; border: 4px solid var(--dark); }
.fx-card s { position: absolute; left: -1.5px; top: -94px; width: 3px; height: 85px; background: var(--dark); }
.fx-card div { position: absolute; left: -20px; bottom: 94px; background: rgba(255,255,255,.96); border-left: 8px solid var(--dark); padding: 10px 20px 12px 16px; white-space: nowrap; font-family: Arial, sans-serif; }
.fx-card.flip div { left: auto; right: -20px; }
.fx-card b { display: block; font-size: 34px; color: var(--dark); }
.fx-card em { display: block; font-style: normal; font-size: 24px; color: var(--mute); margin-top: 4px; }
.fx-pin { position: absolute; z-index: 6; background: rgba(255,255,255,.96); border-left: 8px solid var(--dark); padding: 10px 22px 12px 16px; font-family: Arial, sans-serif; white-space: nowrap; }
.fx-pin b { display: block; font-size: 34px; color: var(--dark); }
.fx-pin em { display: block; font-style: normal; font-size: 24px; color: var(--mute); margin-top: 4px; }
#fx-leaders { position: absolute; left: 0; top: 0; z-index: 5; pointer-events: none; }
.fx-layer { position: absolute; left: 0; top: 0; font: 700 30px Arial, sans-serif; color: var(--dark); background: rgba(255,255,255,.94); padding: 8px 16px; border-left: 8px solid; white-space: nowrap; transform-origin: left center; }
`;
let styled = false;
function style() {
  if (styled) return;
  styled = true;
  const el = document.createElement('style');
  el.textContent = STYLE;
  document.head.appendChild(el);
}
const lift = liftOf;
// text that comes from the model (system, filter and label names) is shown as text, never read as HTML
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const project = (p, cam, W, H) => {
  const v = new THREE.Vector3(...p).project(cam);
  return v.z > 1 || v.z < -1 ? null : [(v.x + 1) * W / 2, (1 - v.y) * H / 2];
};

/**
 * Flow: sparse soft streaks of light (a bright head, a fading tail) travel along the pipe and duct centre lines
 * (video/flow.js) in each system's view colour, the way the medium flows. Short pieces (fittings) carry none, so
 * crowded corners stay calm. state.flow = { groups: ['chw', ...], k: 0..1 }; follows state.box and explode.
 * A first version with dense ringed dots read as crawling insects: keep it sparse, soft and slow.
 */
const TRAIL = 8;
export const flow = (FLOW, { speed = 1100, spacing = 3200, size = 16, tail = 130, minLength = 400 } = {}) => (ctx) => {
  const ss = ctx.renderer.getPixelRatio(), sets = {};
  for (const [g, a] of Object.entries(FLOW)) {
    const p0 = [], p1 = [], run = [], k = [], col = [];
    for (let i = 0; i < a.length; i += 10) {
      if (a[i + 7] - a[i + 6] < minLength) continue;
      const n = Math.ceil((a[i + 7] - a[i + 6]) / spacing) + 1, c = new THREE.Color(a[i + 9]);
      for (let j = 0; j < n; j++) {
        for (let m = 0; m < TRAIL; m++) {   // k packs the head index and the place in its tail
          p0.push(a[i], a[i + 1], a[i + 2]); p1.push(a[i + 3], a[i + 4], a[i + 5]); run.push(a[i + 6], a[i + 7], a[i + 8]); k.push(j * TRAIL + m);
          col.push(c.r, c.g, c.b);
        }
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(p0, 3));
    geo.setAttribute('aEnd', new THREE.Float32BufferAttribute(p1, 3));
    geo.setAttribute('aRun', new THREE.Float32BufferAttribute(run, 3));
    geo.setAttribute('aK', new THREE.Float32BufferAttribute(k, 1));
    geo.setAttribute('aCol', new THREE.Float32BufferAttribute(col, 3));
    const mat = new THREE.ShaderMaterial({
      uniforms: { uOff: { value: 0 }, uSpacing: { value: spacing }, uSize: { value: size * ss }, uAlpha: { value: 0 }, uLift: { value: 0 },
        uTail: { value: tail }, uBox: { value: new THREE.Vector4(-1e9, -1e9, 1e9, 1e9) } },
      vertexShader: `attribute vec3 aEnd; attribute vec3 aRun; attribute float aK; attribute vec3 aCol;
uniform float uOff; uniform float uSpacing; uniform float uSize; uniform float uLift; uniform float uTail;
varying float vShow; varying float vFade; varying vec2 vXY; varying vec3 vCol;
void main() {
  float head = floor(aK / ${TRAIL}.0), m = aK - head * ${TRAIL}.0, s = aRun.z;
  float d0 = aRun.x, d1 = aRun.y, d = d0 + mod(uOff * s - d0, uSpacing) + head * uSpacing - s * m * uTail;
  vShow = d >= d0 && d <= d1 ? 1.0 : 0.0; vFade = 1.0 - m / ${TRAIL}.0;
  vCol = mix(aCol, vec3(1.0), 0.75 * vFade * vFade);
  vec3 p = mix(position, aEnd, clamp((d - d0) / max(d1 - d0, 1.0), 0.0, 1.0)); p.z += uLift; vXY = p.xy;
  // the centre line is inside the pipe: lift the streak just in front of the pipe's surface, toward the camera,
  // so the pipe itself does not hide it while walls in front still do
  vec4 mv = modelViewMatrix * vec4(p, 1.0); mv.xyz += normalize(-mv.xyz) * 260.0;
  gl_Position = projectionMatrix * mv; gl_PointSize = vShow * uSize * (0.45 + 0.55 * vFade);
}`,
      fragmentShader: `uniform float uAlpha; uniform vec4 uBox; varying float vShow; varying float vFade; varying vec2 vXY; varying vec3 vCol;
void main() {
  if (vShow < 0.5 || vXY.x < uBox.x || vXY.y < uBox.y || vXY.x > uBox.z || vXY.y > uBox.w) discard;
  float r = length(gl_PointCoord - 0.5); if (r > 0.5) discard;
  gl_FragColor = vec4(vCol, uAlpha * pow(vFade, 1.3) * exp(-r * r * 14.0));
}`,
      transparent: true, depthWrite: false });
    const pts = new THREE.Points(geo, mat);
    pts.frustumCulled = false;
    ctx.fxScene.add(pts);
    sets[g] = mat;
  }
  return {
    update(t, s) {
      const f = s.flow, b = s.box;
      for (const [g, mat] of Object.entries(sets)) {
        mat.uniforms.uOff.value = t * speed;
        mat.uniforms.uAlpha.value = f && f.groups.includes(g) ? f.k ?? 1 : 0;
        mat.uniforms.uLift.value = lift(g, s);
        mat.uniforms.uBox.value.set(...(b || [-1e9, -1e9, 1e9, 1e9]));
      }
    },
  };
};

/** Legend: one row per system in its view colour; the active one is lit and lists its kinds. state.legend = { k, active, kinds? }. */
export const legend = (SYSTEMS, { left = 64, top = null, bottom = 64, width = 560, title = 'Các hệ trong mô hình', only = false } = {}) => () => {
  style();
  const el = document.createElement('div');
  el.className = 'fx-legend';
  el.id = 'fx-legend';
  Object.assign(el.style, { left: `${left}px`, width: `${width}px`, ...(top != null ? { top: `${top}px` } : { bottom: `${bottom}px` }) });
  el.innerHTML = (only ? '' : `<div class="h">${esc(title)}</div>`) + SYSTEMS.map((y) => `<div class="row" data-g="${esc(y.group)}"><i style="background:${esc(y.colour)}"></i><b>${esc(y.name)}</b>`
    + `<div class="kinds">${y.kinds.map((k) => `<span data-k="${esc(k.name)}"><i style="background:${esc(k.colour)}"></i>${esc(k.name)}</span>`).join('')}</div></div>`).join('');
  document.body.appendChild(el);
  const rows = [...el.querySelectorAll('.row')], kinds = [...el.querySelectorAll('.kinds span')];
  return {
    update(t, s) {
      const L = s.legend;
      el.style.display = L && L.k > 0.01 ? '' : 'none';
      if (!L) return;
      el.style.opacity = L.k;
      if (L.at) Object.assign(el.style, { left: `${L.at[0]}px`, top: `${L.at[1]}px`, bottom: 'auto' });
      for (const r of rows) {
        const on = r.dataset.g === L.active;
        r.style.display = only && !on ? 'none' : '';   // only: just the system being introduced
        r.classList.toggle('on', on);
        r.style.opacity = !L.active || on ? 1 : 0.4;
      }
      // state.legend.kinds: names of the kinds being explained now; the others of the lit system dim
      for (const k of kinds) k.style.opacity = !L.kinds || L.kinds.includes(k.dataset.k) ? 1 : 0.3;
    },
  };
};

/**
 * Mini map: the whole floor from above in a corner, with a marker where the camera stands and looks, and the section
 * box when there is one. Drawn into its own corner of the canvas after the main picture. state.minimap = 0..1.
 */
export const miniMap = ({ x = 1416, y = 676, w = 440, h = 320, title = 'Vị trí' } = {}) => (ctx) => {
  style();
  const { renderer, scene, bounds, W, H } = ctx;
  const all = new THREE.Box3();
  for (const [g, b] of Object.entries(bounds)) if (g.startsWith('context_')) all.union(b);
  const c = all.getCenter(new THREE.Vector3()), size = all.getSize(new THREE.Vector3());
  const half = Math.max(size.y / 2, (size.x / 2) * (h / w)) * 1.08;
  const cam = new THREE.OrthographicCamera(-half * w / h, half * w / h, half, -half, 10, 400000);
  cam.up.set(0, 1, 0);
  cam.position.set(c.x, c.y, all.max.z + 100000);
  cam.lookAt(c.x, c.y, 0);
  cam.updateMatrixWorld();
  const marks = new THREE.Scene(), accent = new THREE.Color(0xe5141c);   // the marker: red, blinking
  const r = half * 0.085;
  const arrow = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape([new THREE.Vector2(r * 1.6, 0), new THREE.Vector2(-r, r), new THREE.Vector2(-r * 0.4, 0), new THREE.Vector2(-r, -r)])),
    new THREE.MeshBasicMaterial({ color: accent, transparent: true }));
  const spot = new THREE.Mesh(new THREE.RingGeometry(r * 0.6, r * 0.9, 32), new THREE.MeshBasicMaterial({ color: accent, transparent: true }));
  const boxLine = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints([0, 1, 2, 3].map(() => new THREE.Vector3())), new THREE.LineBasicMaterial({ color: accent }));
  marks.add(arrow, spot, boxLine);
  const frame = document.createElement('div');
  frame.className = 'fx-frame';
  frame.id = 'fx-minimap';
  Object.assign(frame.style, { left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px` });
  frame.innerHTML = `<span>${esc(title)}</span>`;
  document.body.appendChild(frame);
  const dir = new THREE.Vector3(), clear = new THREE.Color();
  return {
    after(t, s, view) {
      const k = s.minimap ?? 0;
      frame.style.display = k > 0.01 ? '' : 'none';
      if (k <= 0.01) return;
      frame.style.opacity = k;
      const X = s.minimapAt ? s.minimapAt[0] : x, Y = s.minimapAt ? s.minimapAt[1] : y;
      Object.assign(frame.style, { left: `${X}px`, top: `${Y}px` });
      view.getWorldDirection(dir);
      const top = Math.max(all.max.z + 1000, 0);
      arrow.position.set(view.position.x, view.position.y, top);
      arrow.rotation.z = Math.atan2(dir.y, dir.x);
      const hit = Math.abs(dir.z) > 1e-3 ? (c.z - view.position.z) / dir.z : 0;   // where the view meets the floor's mid height
      spot.position.set(view.position.x + dir.x * hit, view.position.y + dir.y * hit, top);
      boxLine.visible = !!s.box;
      if (s.box) {
        const [x0, y0, x1, y1] = s.box;
        boxLine.geometry.setFromPoints([[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(([px, py]) => new THREE.Vector3(px, py, top)));
      }
      const blink = 0.3 + 0.7 * (0.5 + 0.5 * Math.sin(t * 8.5));   // about 1.4 flashes a second
      arrow.material.opacity = spot.material.opacity = blink;
      renderer.getClearColor(clear);
      const alpha = renderer.getClearAlpha(), clip = renderer.localClippingEnabled;
      renderer.setScissorTest(true);
      renderer.setScissor(X, H - Y - h, w, h);
      renderer.setViewport(X, H - Y - h, w, h);
      renderer.setClearColor(0xffffff, 0.95 * k);
      renderer.localClippingEnabled = false;   // the whole floor, whatever the shot cuts away
      renderer.render(scene, cam);
      renderer.autoClear = false;
      renderer.render(marks, cam);
      renderer.autoClear = true;
      renderer.localClippingEnabled = clip;
      renderer.setClearColor(clear, alpha);
      renderer.setScissorTest(false);
      renderer.setViewport(0, 0, W, H);
    },
  };
};

/**
 * Callouts: a card with a name (and an optional second line) on a leader to a real element. items:
 * [{ name: label text in labels.js, sub?, t0, t1, goal?: [x, y] screen point to stay near, group?: 'elec' }]. The element is
 * chosen once, among those of that name, as the one that stays in the safe area for the whole time and sits nearest the
 * goal. `group` names the system it belongs to, so the card follows it while that system is lifted or stacked apart.
 * With `pos: [x, y]` the card stays at that place on screen and only a leader line follows the element (use this whenever
 * the camera turns: text that slides around is hard to read).
 */
export const callouts = (LABELS, items, { safe = [180, 330, 1740, 960], avoid = [], frame = null, place = null, minSet = 3, maxSet = 6, minFrac = 0.4 } = {}) => (ctx) => {
  style();
  const { W, H, cfg } = ctx;
  const persp = new THREE.PerspectiveCamera(35, W / H, 50, 200000), orth = new THREE.OrthographicCamera(-1, 1, 1, -1, 10, 400000);
  persp.up.set(0, 0, 1); orth.up.set(0, 0, 1);
  const at = (t) => {
    const c = cfg.camera(t), cam = c.ortho ? orth : persp;
    cam.position.set(...c.eye); cam.lookAt(...c.target);
    if (c.ortho) Object.assign(orth, { left: -c.ortho * W / H, right: c.ortho * W / H, top: c.ortho, bottom: -c.ortho });
    else cam.fov = c.fov ?? 35;
    cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    return cam;
  };
  const inside = (q, box = safe) => q && q[0] >= box[0] && q[0] <= box[2] && q[1] >= box[1] && q[1] <= box[3];
  const FRAME = frame || [60, 60, W - 60, H - 60];   // where a fixed card may point: the part of the picture its page leaves free
  const raised = (p, g, s) => (g ? [p[0], p[1], p[2] + lift(g, s)] : p);
  const cards = items.map((it, i) => {
    const goal = it.goal || [W / 2, H * 0.62];
    let best = null;
    for (const l of it.p ? [{ p: it.p }] : LABELS.filter((x) => x.text === it.name)) {
      const path = [it.t0, (it.t0 + it.t1) / 2, it.t1].map((t) => project(raised(l.p, it.group, cfg.state(t)), at(t), W, H));
      if (!path.every((q) => inside(q, it.pos || place ? FRAME : safe))) continue;
      const d = Math.hypot(path[1][0] - (it.pos || goal)[0], path[1][1] - (it.pos || goal)[1]);
      if (!best || d < best.d) best = { p: l.p, d };
    }
    const el = document.createElement('div');
    el.className = 'fx-card';
    el.innerHTML = `<i></i><s></s><div id="fx-card${i}"><b>${esc(it.title || it.name)}</b>${it.sub ? `<em>${esc(it.sub)}</em>` : ''}</div>`;
    document.body.appendChild(el);
    return { ...it, pos: it.pos || (place ? [W * 0.6, H * 0.2] : undefined), fixed: !!(it.pos || place), p: best && best.p, el };
  });
  window.FX_CALLOUTS = cards.map(({ name, p, t0, t1 }) => ({ name, p, t0, t1 }));
  // fixed cards: the text never moves while the model turns; a thin leader follows the real element
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.id = 'fx-leaders'; svg.setAttribute('width', W); svg.setAttribute('height', H);
  document.body.appendChild(svg);
  for (const c of cards) {
    if (!c.fixed) continue;
    c.pin = document.createElement('div');
    c.pin.className = 'fx-pin';
    c.pin.innerHTML = `<b>${esc(c.title || c.name)}</b>${c.sub ? `<em>${esc(c.sub)}</em>` : ''}`;
    Object.assign(c.pin.style, { left: `${c.pos[0]}px`, top: `${c.pos[1]}px` });
    document.body.appendChild(c.pin);
    c.line = document.createElementNS(NS, 'line');
    c.dot = document.createElementNS(NS, 'circle');
    c.line.setAttribute('stroke', '#263238'); c.line.setAttribute('stroke-width', 3);
    c.dot.setAttribute('r', 8); c.dot.setAttribute('fill', '#fff'); c.dot.setAttribute('stroke', '#263238'); c.dot.setAttribute('stroke-width', 4);
    svg.append(c.line, c.dot);
    c.el.style.display = 'none';
  }
  // fixed cards point only at elements that can really be seen: for each card the element is chosen among those of its name
  // that are in frame, outside the texts' own places (`avoid`) and not hidden by a wall (a probe of the model, ctx.probe) for the
  // whole time the card shows, nearest to the card; where it is hidden for a moment the card waits
  const STEP = 0.6;
  const planCards = () => {
    const MW = 800, k = MW / W, masks = new Map(), states = new Map();
    const stateAt = (t) => { const key = t.toFixed(2); if (!states.has(key)) states.set(key, cfg.state(t)); return states.get(key); };
    const maskAt = (t, g) => { const key = `${t.toFixed(2)}|${g}`; if (!masks.has(key)) masks.set(key, ctx.probe(t, [g], { w: MW })); return masks.get(key); };
    const hit = (m, q) => {
      const x = Math.round(q[0] * k), y = Math.round(q[1] * k);
      for (let dy = -3; dy <= 3; dy++) for (let dx = -3; dx <= 3; dx++) {
        const xx = x + dx, yy = y + dy;
        if (xx >= 0 && yy >= 0 && xx < m.w && yy < m.h && m.data[((m.h - 1 - yy) * m.w + xx) * 4] > 128) return true;
      }
      return false;
    };
    for (const c of cards) {
      if (!c.fixed) continue;
      const ts = [];
      for (let t = c.t0 + 0.4; t <= c.t1 - 0.3; t += STEP) ts.push(t);
      if (!ts.length) ts.push((c.t0 + c.t1) / 2);
      const cams = ts.map(at).map((cam) => cam.clone());
      const anchor = place ? [W / 2, H * 0.62] : [c.pos[0] + 150, c.pos[1] + 45];
      let best = null;
      for (const l of LABELS.filter((x) => x.text === c.name)) {
        const gr = c.maskGroup || l.group;   // an element drawn in another system's layer too (the FCU in the chilled-water lesson)
        const qs = ts.map((t, i) => project(raised(l.p, gr, stateAt(t)), cams[i], W, H));
        const ok = ts.map((t, i) => !!qs[i] && inside(qs[i], FRAME) && !avoid.some((r) => inside(qs[i], r)) && hit(maskAt(t, gr), qs[i]));
        const frac = ok.filter(Boolean).length / ts.length, mid = qs[Math.floor(qs.length / 2)];
        if (!mid) continue;
        const d = Math.hypot(mid[0] - anchor[0], mid[1] - anchor[1]);
        if (!best || frac > best.frac + 1e-6 || (Math.abs(frac - best.frac) < 1e-6 && d < best.d)) best = { l, frac, d, ok, ts, qs };
      }
      if (best) { c.p = best.l.p; c.group = c.maskGroup || best.l.group; c.vis = { ts: best.ts, ok: best.ok }; c.frac = best.frac; c.qs = best.qs; c.tsPlan = best.ts; }
      else c.p = null;
    }
    // cards of one `set` (one place, one moment) show together: those that can really be seen (at most maxSet), and only
    // if there are at least minSet of them: one lonely card looks silly
    const sets = new Map();
    for (const c of cards) if (c.set != null) (sets.get(c.set) || sets.set(c.set, []).get(c.set)).push(c);
    for (const list of sets.values()) {
      let keep = list.filter((c) => c.p && c.frac >= minFrac).sort((a, b) => b.frac - a.frac).slice(0, maxSet);
      if (keep.length < minSet) keep = [];
      for (const c of list) if (!keep.includes(c)) c.p = null;
    }
    if (place) {   // the page finds each card an empty spot near its element: place(card, [w, h], times, element's screen points)
      for (const c of cards) {
        if (!c.fixed || !c.p) continue;
        Object.assign(c.pin.style, { visibility: 'hidden', display: '' });
        const size = [c.pin.offsetWidth, c.pin.offsetHeight];
        Object.assign(c.pin.style, { visibility: '', display: 'none' });
        const at = place(c, size, c.tsPlan, c.qs);
        if (at) { c.pos = at; Object.assign(c.pin.style, { left: `${at[0]}px`, top: `${at[1]}px` }); } else c.p = null;
      }
    }
    window.FX_CALLOUTS = cards.map(({ name, p, t0, t1, frac }) => ({ name, p, t0, t1, frac }));
  };
  const seenAt = (c, t) => !c.vis || c.vis.ts.length < 2 || c.vis.ok[Math.min(c.vis.ok.length - 1, Math.max(0, Math.round((t - c.vis.ts[0]) / STEP)))];
  return {
    plan: planCards,
    update(t, s, cam) {
      for (const c of cards) {
        if (c.fixed) {
          const on = c.p && t >= c.t0 && t < c.t1 && seenAt(c, t), q = on && project(raised(c.p, c.group, s), cam, W, H);
          const show = !!(q && q[0] > FRAME[0] - 20 && q[0] < FRAME[2] && q[1] > FRAME[1] - 20 && q[1] < FRAME[3]);
          c.pin.style.display = c.line.style.display = c.dot.style.display = show ? '' : 'none';
          if (!show) continue;
          const k = smooth((t - c.t0) / 0.4) * (1 - smooth((t - c.t1 + 0.4) / 0.4));
          c.pin.style.opacity = k; c.line.style.opacity = k; c.dot.style.opacity = k;
          // the leader leaves the card at the point of its edge nearest the element
          const pw = c.pin.offsetWidth, ph = c.pin.offsetHeight;
          const x0 = Math.min(Math.max(q[0], c.pos[0]), c.pos[0] + pw), y0 = Math.min(Math.max(q[1], c.pos[1]), c.pos[1] + ph);
          c.line.setAttribute('x1', x0); c.line.setAttribute('y1', y0); c.line.setAttribute('x2', q[0].toFixed(1)); c.line.setAttribute('y2', q[1].toFixed(1));
          c.dot.setAttribute('cx', q[0].toFixed(1)); c.dot.setAttribute('cy', q[1].toFixed(1));
          continue;
        }
        const on = c.p && t >= c.t0 && t < c.t1, q = on && project(raised(c.p, c.group, s), cam, W, H);
        c.el.style.display = q ? '' : 'none';
        if (!q) continue;
        c.el.style.transform = `translate(${q[0].toFixed(1)}px, ${q[1].toFixed(1)}px)`;
        c.el.classList.toggle('flip', q[0] > W * 0.7);
        c.el.style.opacity = smooth((t - c.t0) / 0.4) * (1 - smooth((t - c.t1 + 0.4) / 0.4));
      }
    },
  };
};

/** Layer names just left of each system while they stack apart (state.explode > 0.3, or state.labels { <group>: 0..1 }). names: { air: 'Ống gió', ... } */
export const layerLabels = (names, SYSTEMS = []) => (ctx) => {
  style();
  const { bounds, W, H } = ctx;
  const colour = Object.fromEntries(SYSTEMS.map((y) => [y.group, y.colour]));
  const items = EXPLODE_ORDER.filter((g) => bounds[g] && names[g]).map((g) => {
    const el = document.createElement('div');
    el.className = 'fx-layer';
    el.id = `fx-layer-${g}`;
    el.style.borderLeftColor = colour[g] || 'var(--dark)';
    el.textContent = names[g];
    document.body.appendChild(el);
    return { g, el, b: bounds[g] };
  });
  return {
    update(t, s, cam) {
      const all = smooth(((s.explode ?? 0) - 0.3) / 0.5);
      for (const { g, el, b } of items) {
        const k = s.labels?.[g] ?? all;   // state.labels { <group>: 0..1 } shows layers one by one
        // just left of the layer as seen now (the camera may circle): the leftmost corner of its box, at its main runs
        const z = b.max.z - 300 + lift(g, s);   // the runs hang near the top of the box; risers only reach down
        const pts = k > 0.01 ? [b.min.x, b.max.x].flatMap((x) => [b.min.y, b.max.y].map((y) => project([x, y, z], cam, W, H))).filter(Boolean) : [];
        el.style.display = pts.length ? '' : 'none';
        if (!pts.length) continue;
        const left = pts.reduce((a, p) => (p[0] < a[0] ? p : a));
        const x = Math.max(24, left[0] - el.offsetWidth - 28);
        el.style.transform = `translate(${x.toFixed(1)}px, ${(left[1] - 24).toFixed(1)}px)`;
        el.style.opacity = k;
      }
    },
  };
};

/** Scan: a light plane sweeping across the model along x, for chapter changes. state.scan = 0..1 (null: none). */
export const scan = ({ colour = 0x64c8dc } = {}) => (ctx) => {
  const all = new THREE.Box3();
  for (const b of Object.values(ctx.bounds)) all.union(b);
  const size = all.getSize(new THREE.Vector3()), c = all.getCenter(new THREE.Vector3());
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(size.y * 1.1, size.z * 1.3), new THREE.MeshBasicMaterial({ color: colour, transparent: true, opacity: 0.28, side: THREE.DoubleSide, depthWrite: false }));
  plane.rotation.set(Math.PI / 2, Math.PI / 2, 0);
  plane.position.set(all.min.x, c.y, c.z);
  ctx.fxScene.add(plane);
  return {
    update(t, s) {
      plane.visible = s.scan != null && s.scan > 0 && s.scan < 1;
      if (plane.visible) plane.position.x = all.min.x + s.scan * size.x;
    },
  };
};
