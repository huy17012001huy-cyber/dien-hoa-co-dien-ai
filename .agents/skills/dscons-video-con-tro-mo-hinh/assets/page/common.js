// Shared helpers of the cursor-swarm video: easing, the per-element shaders, binary scene loader, cursor sprites and a
// preview mode. Every frame of the film depends only on t (window.renderFrame(t)), so any frame can be rendered alone.
import * as THREE from './lib/three.module.js';

export const W = 1920, H = 1080;
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const ease = (p) => { p = clamp(p); return p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2; };
export const out = (p) => 1 - Math.pow(1 - clamp(p), 3);
export const back = (p) => { p = clamp(p); const c = 1.7; return 1 + (c + 1) * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2); };
export const rand = (s) => { const x = Math.sin(s * 9301 + 49297) * 233280; return x - Math.floor(x); };
export const lerp = (a, b, p) => a + (b - a) * p;

// Vertex stage shared by the grey edges and the glowing edges. Every vertex carries the index of its Revit element
// (aEl); the element's state comes from a float texture: r = solid revealed, g = wireframe, b = glow, a = pop scale.
// SOLID is defined by the material: true draws while r > 0, false (edge layers) while g > 0.
export const VS = /* glsl */`
attribute float aEl;
uniform sampler2D uState, uColor, uCenter; uniform vec2 uTex;
varying vec3 vWorld; varying vec4 vS; varying vec3 vCol;
vec2 uvOf(float i) { return (vec2(mod(i, uTex.x), floor(i / uTex.x)) + 0.5) / uTex; }
void main() {
  vec2 uv = uvOf(aEl);
  vS = texture2D(uState, uv); vCol = texture2D(uColor, uv).rgb; vec3 c = texture2D(uCenter, uv).xyz;
  float on = SOLID ? vS.r : vS.g;
  if (on <= 0.002) { gl_Position = vec4(0.0, 0.0, -2.0, 1.0); return; }
  vec3 p = c + (position - c) * vS.a;
  vec4 w = modelMatrix * vec4(p, 1.0); vWorld = w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
}`;

// Glowing wireframe: base edge colour, pushed toward the glow colour by the element's glow (b) and by the laser.
export const FS_EDGE = /* glsl */`
varying vec3 vWorld; varying vec4 vS; varying vec3 vCol;
uniform vec3 uEdge, uGlow; uniform float uClipX, uAlpha;
void main() {
  if (vWorld.x > uClipX) discard;
  float near = 1.0 - smoothstep(0.0, 1.2, uClipX - vWorld.x);
  vec3 col = mix(uEdge, uGlow, max(vS.b, near));
  gl_FragColor = vec4(col + near * 0.35, vS.g * uAlpha * (1.0 + near));
}`;

export function stateTex(N, w, data) {
  const h = Math.ceil(N / w);
  const t = new THREE.DataTexture(data, w, h, THREE.RGBAFormat, THREE.FloatType);
  t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true;
  return t;
}

// scene/*.bin layout (scripts/build_scene.py): uint32 vertex count | float32 xyz * n | uint16 element index * n
export async function bin(url) {
  const b = await (await fetch(url)).arrayBuffer();
  const n = new Uint32Array(b, 0, 1)[0];
  const pos = new Float32Array(b, 4, n * 3);
  const ids16 = new Uint16Array(b, 4 + n * 12, n);
  const ids = new Float32Array(n); for (let i = 0; i < n; i++) ids[i] = ids16[i];
  return { pos, ids, n };
}

// Cursor sprites: arrow, crosshair (drag a box), pen and I-beam. name = optional tag next to the cursor.
export const CURSOR_SVG = {
  arrow: (c) => `<svg width="30" height="34" viewBox="0 0 34 38"><path d="M2 2 L2 32 L10 24 L16 36 L22 33 L16 21 L28 21 Z" fill="${c}" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"/></svg>`,
  cross: (c) => `<svg width="34" height="34" viewBox="-17 -17 34 34" style="margin:-17px 0 0 -17px"><path d="M0 -15 V-4 M0 4 V15 M-15 0 H-4 M4 0 H15" stroke="#fff" stroke-width="5" stroke-linecap="round"/><path d="M0 -15 V-4 M0 4 V15 M-15 0 H-4 M4 0 H15" stroke="${c}" stroke-width="2.4" stroke-linecap="round"/></svg>`,
  pen: (c) => `<svg width="30" height="34" viewBox="0 0 30 34"><path d="M3 3 L9 25 L15 21 L21 27 L25 23 L19 17 L23 11 Z" fill="${c}" stroke="#fff" stroke-width="2.2" stroke-linejoin="round"/><circle cx="12" cy="14" r="2" fill="#fff"/></svg>`,
  ibeam: (c) => `<svg width="20" height="34" viewBox="0 0 20 34" style="margin:-17px 0 0 -10px"><path d="M4 3 H16 M10 3 V31 M4 31 H16" stroke="#fff" stroke-width="5" stroke-linecap="round"/><path d="M4 3 H16 M10 3 V31 M4 31 H16" stroke="${c}" stroke-width="2.2" stroke-linecap="round"/></svg>`,
};
export function makeCursor(layer, name, colour) {
  const d = document.createElement('div'); d.className = 'cur';
  d.innerHTML = `<i class="icon"></i>${name ? `<span style="background:${colour}">${name}</span>` : ''}`;
  layer.appendChild(d);
  const icon = d.querySelector('.icon'); let kind = '';
  return {
    el: d, colour,
    set(x, y, { kind: k = 'arrow', press = 0, alpha = 1 } = {}) {
      if (k !== kind) { icon.innerHTML = CURSOR_SVG[k](colour); kind = k; d.dataset.kind = k; }
      d.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) scale(${(1 - 0.18 * press).toFixed(3)})`;
      d.style.opacity = alpha.toFixed(3);
    },
  };
}

// Preview in a normal browser: index.html?t=3.5 (left/right 0.1 s, shift 1 s, space plays). Skipped with ?render.
export function preview(duration) {
  const q = new URLSearchParams(location.search);
  if (q.has('render')) return;
  let now = Number(q.get('t') ?? 0), playing = false, last = 0;
  const show = () => { now = clamp(now, 0, duration); window.renderFrame(now); document.title = `${now.toFixed(2)} s`; };
  addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight') now += e.shiftKey ? 1 : 0.1;
    if (e.key === 'ArrowLeft') now -= e.shiftKey ? 1 : 0.1;
    if (e.key === ' ') { playing = !playing; last = performance.now(); }
    show();
  });
  const loop = (ms) => { if (playing) { now += (ms - last) / 1000; last = ms; show(); } requestAnimationFrame(loop); };
  requestAnimationFrame(loop); show();
}
