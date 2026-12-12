// Render scene with Revit's own colours (model-color.glb, see tools/build_scene_color.py). Every element keeps its
// place; it appears by growing away from the connector it shares with its upstream neighbour (ARC/STR rise from
// their base). Each page drives it through cfg.state(t):
//   { grow: { <group>: 0..1 }, sat: 0..1 or { <group>: 0..1 } (0 = black and white), edges: 0..1, cutZ: mm | null,
//     ghost: 0..1 (ARC/STR fade), box: [x0, y0, x1, y1] | null (section box around one part of the floor),
//     grey: 0..1 (ARC/STR to one flat grey), ceil: 0 hides the ceilings,
//     explode: 0..1 (systems stack apart) or lift: { <group>: mm } (each system raised on its own) }
// Groups: context_str, context_arc, air, chw (chiller water, condensate), water (plumbing), fire, elec. The page draws its own texts in cfg.overlay(t).
// Layers (<html data-layer>): "overlay" texts only, "lines" edges + cfg.glow(t) halo + texts, both transparent for Blender frames.
import * as THREE from './lib/three.module.js';
import { CENTRE } from './project.js';

export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const smooth = (p) => { p = clamp(p); return p * p * (3 - 2 * p); };
export const GROUPS = ['context_str', 'context_arc', 'air', 'chw', 'water', 'fire', 'elec'];
export const MEP = ['air', 'chw', 'water', 'fire', 'elec'];
export const EXPLODE_ORDER = ['elec', 'water', 'chw', 'air', 'fire'];   // bottom to top when the systems stack apart
export const SPAN = 0.18;   // share of the window architecture takes to rise (build_scene_color.py folds it into _GROW.x: the moment each vertex appears)
/** Height (mm) a system is raised by: state.lift[g] when the page lifts layers one by one, else its place in the explode stack. */
export const liftOf = (g, s) => s.lift?.[g] ?? (EXPLODE_ORDER.indexOf(g) + 1) * (s.explode ?? 0) * (s.explodeGap ?? 2600);

function readGlb(buf) {
  const dv = new DataView(buf);
  const n = dv.getUint32(12, true);
  const g = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, n)));
  const base = 20 + n + 8;
  const view = (a, T, k) => { const acc = g.accessors[a], bv = g.bufferViews[acc.bufferView]; return new T(buf, base + bv.byteOffset, acc.count * k); };
  return g.nodes.map((node) => {
    const [tri, line] = g.meshes[node.mesh].primitives;
    const at = tri.attributes;
    return { name: node.name, pos: view(at.POSITION, Float32Array, 3), col: view(at.COLOR_0, Float32Array, 4),
      grow: view(at._GROW, Float32Array, 2), tri: view(tri.indices, Uint32Array, 1), line: view(line.indices, Uint32Array, 1) };
  });
}

// shared shader pieces: hide what has not grown yet (and, for the draw-on effect, what lies above uDrawZ), desaturate on demand
const growVert = (s) => s.replace('#include <common>', '#include <common>\nattribute vec2 grow;\nvarying vec2 vGrow;\nvarying float vWZ;\nuniform float uLift2;')
  .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGrow = grow;\ntransformed.z += uLift2 * step(0.5, grow.y);   // part 1 of a system lifts on its own (state.lift2)\nvWZ = (modelMatrix * vec4(transformed, 1.0)).z;');
const growFrag = (s) => s.replace('#include <common>', `#include <common>
varying vec2 vGrow; varying float vWZ;
uniform float uProg; uniform float uSat; uniform float uDrawZ;
bool notGrown() { return uProg <= 0.0 || vGrow.x > uProg + 1e-4 || vWZ > uDrawZ; }`);

// the realistic look: glass and pipes catch the sky, walls stay matte
const REAL_SURFACE = { glass: { roughness: 0.05, metalness: 0.1, envMapIntensity: 1.6 }, mep: { roughness: 0.4, metalness: 0.35, envMapIntensity: 1.0 },
  context: { roughness: 0.8, metalness: 0, envMapIntensity: 0.45 } };

function makeMaterials(transparent, clip, real = null) {
  const u = { uProg: { value: 1 }, uSat: { value: 1 }, uAlpha: { value: 1 }, uEdge: { value: 1 }, uGrey: { value: 0 }, uDrawZ: { value: 1e9 }, uFace: { value: 1 }, uLift2: { value: 0 } };
  const face = new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, side: THREE.DoubleSide, roughness: 0.85, metalness: 0,
    transparent: true, depthWrite: !transparent, clippingPlanes: clip, clipShadows: true, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1,
    ...(real ?? {}) });
  face.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = growVert(sh.vertexShader);
    sh.fragmentShader = growFrag(sh.fragmentShader).replace('#include <common>', '#include <common>\nuniform float uAlpha; uniform float uGrey; uniform float uFace;')
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (notGrown()) discard;')
      .replace('#include <color_fragment>', `#include <color_fragment>
diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114))), diffuseColor.rgb, uSat);
diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.62), uGrey);
diffuseColor.a *= uAlpha * uFace;`);
  };
  const edge = new THREE.LineBasicMaterial({ color: 0x1b232b, transparent: true, depthWrite: false, clippingPlanes: clip });
  edge.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = growVert(sh.vertexShader);
    sh.fragmentShader = growFrag(sh.fragmentShader).replace('#include <common>', '#include <common>\nuniform float uAlpha; uniform float uEdge;')
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (notGrown()) discard;')
      .replace('#include <color_fragment>', `#include <color_fragment>\ndiffuseColor.a *= ${real ? '0.3' : '0.8'} * uEdge * uAlpha;`);
  };
  // the glow pass of the lines layer: the element's shape in white, grown and cut as above
  const mask = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide, clippingPlanes: clip });
  mask.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = growVert(sh.vertexShader);
    sh.fragmentShader = growFrag(sh.fragmentShader).replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (notGrown()) discard;');
  };
  return { face, edge, mask, u };
}

/** Soft halo around what a draw call paints white, for the lines layer: mask at half size, blurred twice, outer rim kept. */
function makeGlow(renderer, W, H, rgb = [100, 200, 220]) {
  const ss = renderer.getPixelRatio(), w = Math.round(W * ss / 2), h = Math.round(H * ss / 2);
  const [mask, a, b] = [0, 1, 2].map(() => new THREE.WebGLRenderTarget(w, h));
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  quad.frustumCulled = false;
  scene.add(quad);
  const vertexShader = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
  const blur = new THREE.ShaderMaterial({ uniforms: { tex: { value: null }, dir: { value: new THREE.Vector2() } }, vertexShader, depthTest: false, depthWrite: false,
    fragmentShader: `uniform sampler2D tex; uniform vec2 dir; varying vec2 vUv;
void main() { float w[5]; w[0] = 0.2270; w[1] = 0.1946; w[2] = 0.1216; w[3] = 0.0541; w[4] = 0.0162;
  float s = texture2D(tex, vUv).r * w[0];
  for (int i = 1; i < 5; i++) s += (texture2D(tex, vUv + dir * float(i)).r + texture2D(tex, vUv - dir * float(i)).r) * w[i];
  gl_FragColor = vec4(vec3(s), 1.0); }` });
  // the accent colour, given as raw sRGB values: this shader writes to the canvas without colour conversion
  const comp = new THREE.ShaderMaterial({ uniforms: { blur: { value: b.texture }, mask: { value: mask.texture }, k: { value: 0 }, col: { value: new THREE.Vector3(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255) } },
    vertexShader, transparent: true, depthTest: false, depthWrite: false,
    fragmentShader: `uniform sampler2D blur; uniform sampler2D mask; uniform float k; uniform vec3 col; varying vec2 vUv;
void main() { float h = clamp(texture2D(blur, vUv).r * 2.2, 0.0, 1.0) * (1.0 - texture2D(mask, vUv).r); gl_FragColor = vec4(col, h * k); }` });
  const pass = (mat, target) => { quad.material = mat; renderer.setRenderTarget(target); renderer.render(scene, cam); };
  return {
    build(draw) {
      renderer.setRenderTarget(mask);
      draw();
      let src = mask;
      for (let i = 0; i < 2; i++) {
        blur.uniforms.tex.value = src.texture; blur.uniforms.dir.value.set(2.2 / w, 0); pass(blur, a);
        blur.uniforms.tex.value = a.texture; blur.uniforms.dir.value.set(0, 2.2 / h); pass(blur, b);
        src = b;
      }
      renderer.setRenderTarget(null);
    },
    composite(k) {
      comp.uniforms.k.value = k;
      renderer.autoClear = false;
      pass(comp, null);
      renderer.autoClear = true;
    },
  };
}

/**
 * cfg: { size: [w, h], fov, duration, keys: [{eye, target}], keyTimes, state(t), overlay(t), clear, layout() → issues[] }
 */
export async function mount(cfg) {
  const [W, H] = cfg.size;
  window.SIZE = `${W}x${H}`;
  window.DURATION = cfg.duration;
  window.EV = cfg.events || [];
  // <html data-layer="overlay">: texts only on a transparent page, laid over frames another engine drew
  const OVERLAY = document.documentElement.dataset.layer === 'overlay';
  // <html data-layer="lines">: on a transparent page, the model's edges (hidden where a face is in front, as in the
  // frames below), a halo around the system cfg.glow(t) names, and the page's texts: laid over Blender frames
  const LINES = document.documentElement.dataset.layer === 'lines';
  const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, preserveDrawingBuffer: true, alpha: OVERLAY || LINES });
  // draw at cfg.ss times the frame (default 2) and let the page scale it down: thin pipes and edges stay sharp
  renderer.setPixelRatio(cfg.ss ?? Number(new URLSearchParams(location.search).get('ss') || 2));
  renderer.setSize(W, H);
  renderer.setClearColor(LINES ? 0x000000 : cfg.clear ?? 0xf3f5f7, LINES ? 0 : 1);
  renderer.localClippingEnabled = true;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(cfg.fov ?? 35, W / H, 50, 200000);
  camera.up.set(0, 0, 1);
  // shift the picture sideways (px) so a page can keep one side of the frame for its own panel
  const shift = (t) => {
    const f = (v) => (typeof v === 'function' ? v(t) : v) || 0;
    if (cfg.shiftX || cfg.shiftY) camera.setViewOffset(W, H, -f(cfg.shiftX), -f(cfg.shiftY), W, H);
  };
  // <html data-look="real">: sun shadows, a sky for reflections, filmic tone (core three.js only, nothing downloaded)
  const REAL = (cfg.look ?? document.documentElement.dataset.look) === 'real';
  const sun = new THREE.DirectionalLight(0xfff4e5, REAL ? 3.2 : 1.3);
  if (REAL) {
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.NeutralToneMapping;   // keeps Revit's colours as vivid as they are
    renderer.toneMappingExposure = cfg.exposure ?? 0.95;
    const c = new THREE.Vector3(CENTRE[0], CENTRE[1], 0), dir = new THREE.Vector3(-0.7, -1, 1.1).normalize();
    sun.position.copy(c).addScaledVector(dir, 40000);
    sun.target.position.copy(c);
    scene.add(sun.target);
    sun.castShadow = true;
    Object.assign(sun.shadow.camera, { left: -17000, right: 17000, top: 17000, bottom: -17000, near: 1000, far: 90000 });
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.mapSize.set(4096, 4096);
    sun.shadow.bias = -0.0004;
    sun.shadow.normalBias = 25;
    sun.shadow.radius = 3;
    // sky dome for reflections: zenith blue, horizon haze, warm ground
    const sky = new THREE.Scene();
    sky.add(new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, vertexShader:
      'varying vec3 vP; void main() { vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader:
      'varying vec3 vP; void main() { float h = normalize(vP).z; vec3 c = h > 0.0 ? mix(vec3(0.86, 0.9, 0.94), vec3(0.42, 0.62, 0.86), pow(h, 0.6)) : mix(vec3(0.8, 0.78, 0.74), vec3(0.45, 0.42, 0.38), -h); gl_FragColor = vec4(c * 0.9, 1.0); }' })));
    scene.environment = new THREE.PMREMGenerator(renderer).fromScene(sky, 0.02).texture;
    scene.add(new THREE.HemisphereLight(0xdbe8f5, 0x8a8478, 0.25));
    // ground under the floor plate, to catch the building's shadow
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(400000, 400000), new THREE.MeshStandardMaterial({ color: 0xcfcbc3, roughness: 0.95 }));
    ground.position.set(CENTRE[0], CENTRE[1], 200);
    ground.receiveShadow = true;
    scene.add(ground);
  } else {
    sun.position.set(-0.6, -1, 1.4);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x9aa4ae, 1.9));
  }
  scene.add(sun);

  const cut = new THREE.Plane(new THREE.Vector3(0, 0, -1), 1e9);
  const box = [[1, 0], [0, 1], [-1, 0], [0, -1]].map(([x, y]) => new THREE.Plane(new THREE.Vector3(x, y, 0), 1e9));
  const reveal = new THREE.Plane(new THREE.Vector3(1, 0, 0), 1e9);   // ceilings only: keeps x >= the wipe front
  const groups = {}, bounds = {};
  for (const n of OVERLAY ? [] : readGlb(await (await fetch(cfg.model || 'model-color.glb')).arrayBuffer())) {
    const [group, t] = n.name.split('__');
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(n.pos, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(n.col, 4));
    geo.setAttribute('grow', new THREE.BufferAttribute(n.grow, 2));
    const lineGeo = geo.clone();
    geo.setIndex(new THREE.BufferAttribute(n.tri, 1));
    lineGeo.setIndex(new THREE.BufferAttribute(n.line, 1));
    const isContext = group.startsWith('context_');
    // realistic look: floors and beams solid (the view shows them see-through, which hides every shadow), glass stays clear
    const solid = REAL && t && group === 'context_str';
    const surface = REAL ? REAL_SURFACE[t && !solid ? 'glass' : isContext ? 'context' : 'mep'] : null;
    const m = makeMaterials(!!t && !solid, isContext ? [cut, ...box, ...(group === 'context_ceil' ? [reveal] : [])] : box, surface);
    geo.computeBoundingBox();
    (bounds[group] ||= new THREE.Box3()).union(geo.boundingBox);
    if (solid) m.face.transparent = false;
    if (LINES) {   // faces only hide the edges behind them; glass hides nothing
      m.face.colorWrite = false; m.face.transparent = false; m.face.depthWrite = !t;
    }
    const mesh = new THREE.Mesh(geo, m.face), lines = new THREE.LineSegments(lineGeo, m.edge);
    mesh.receiveShadow = REAL;
    mesh.castShadow = REAL && (!t || solid);
    mesh.renderOrder = t ? 2 : 0; lines.renderOrder = 3;
    mesh.frustumCulled = lines.frustumCulled = false;
    scene.add(mesh, lines);
    (groups[group] ||= []).push({ mesh, lines, u: m.u, face: m.face, mask: m.mask });
  }
  const glow = LINES && makeGlow(renderer, W, H, cfg.glowColor);
  // isometric or plan shots: cfg.camera(t) returns { ortho: half height in mm } and this camera takes over
  const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 10, 400000);
  ortho.up.set(0, 0, 1);
  let active = camera;
  // the glow mask: groups `on` in white, every other face only hiding what is behind it
  const drawMask = (on) => () => {
    const all = Object.entries(groups).flatMap(([g, parts]) => parts.map((p) => [g, p, p.lines.visible]));
    for (const [g, p] of all) { p.lines.visible = false; p.mesh.material = on.includes(g) ? p.mask : p.face; }
    renderer.render(scene, active);
    for (const [, p, lv] of all) { p.lines.visible = lv; p.mesh.material = p.face; }
  };
  // effects (fx.js): each cfg.fx entry is ctx => { update(t, s, cam), after(t, s, cam) }; their 3D parts go in fxScene,
  // drawn after the model with its depth kept, so the model hides them where it is in front
  const fxScene = new THREE.Scene();
  const ctx = { THREE, scene, fxScene, groups, bounds, renderer, W, H, LINES, REAL, cfg };
  const fx = (cfg.fx || []).map((make) => make(ctx));

  // camera: cfg.camera(t) → {eye, target, fov?} for cut-based pages, else a smooth path through cfg.keys
  const curve = (k) => new THREE.CatmullRomCurve3(cfg.keys.map((x) => new THREE.Vector3(...x[k])), false, 'centripetal');
  const eyeCurve = cfg.keys && curve('eye'), tgtCurve = cfg.keys && curve('target');
  const KT = cfg.keyTimes;
  const cameraAt = (t) => {
    shift(t);
    if (cfg.camera) {
      const c = cfg.camera(t);
      active = c.ortho ? ortho : camera;
      active.position.set(...c.eye); active.lookAt(...c.target);
      if (c.ortho) Object.assign(ortho, { left: -c.ortho * W / H, right: c.ortho * W / H, top: c.ortho, bottom: -c.ortho });
      else if (c.fov) camera.fov = c.fov;
      active.updateProjectionMatrix();
      active.updateMatrixWorld();
      return;
    }
    active = camera;
    const i = Math.min(KT.length - 2, Math.max(0, KT.findIndex((k, j) => t < KT[j + 1])));
    const u = (i + clamp((t - KT[i]) / (KT[i + 1] - KT[i]))) / (KT.length - 1);
    camera.position.copy(eyeCurve.getPoint(u));
    camera.lookAt(tgtCurve.getPoint(u));
    if (cfg.fovAt) { camera.fov = cfg.fovAt(t); }
    camera.updateProjectionMatrix();
  };

  // puts the model and the camera in the state of time t (no drawing); render() and probe() both start here
  const apply = (t) => {
    const s = cfg.state(t);
    cut.constant = s.cutZ ?? 1e9;
    const b = s.box;
    box.forEach((p, i) => { p.constant = b ? [-b[0], -b[1], b[2], b[3]][i] : 1e9; });
    // ceilings wipe away along x (ceilReveal 0..1) and/or lift (ceilLift mm); systems stack apart (explode 0..1)
    const cb = bounds.context_ceil;
    reveal.constant = s.ceilReveal > 0 && cb ? -(cb.min.x + s.ceilReveal * (cb.max.x - cb.min.x)) : 1e9;
    for (const [g, parts] of Object.entries(groups)) {
      const key = g === 'context_ceil' ? 'context_arc' : g;   // ceilings follow the architecture unless a shot hides them
      const prog = g === 'context_ceil' && s.ceil === 0 ? 0 : s.grow?.[key] ?? 1;
      const alpha = g.startsWith('context_') ? 1 - (s.ghost ?? 0) * 0.7 : 1;
      const dz = g === 'context_ceil' ? s.ceilLift ?? 0 : liftOf(g, s);
      for (const p of parts) {
        p.u.uProg.value = prog; p.u.uSat.value = typeof s.sat === 'object' ? (s.sat[key] ?? 1) : (s.sat ?? 1); p.u.uAlpha.value = alpha; p.u.uEdge.value = s.edges !== null && typeof s.edges === 'object' ? (s.edges[key] ?? 1) : (s.edges ?? 1);   // edges: 0..1, or { <group>: 0..1 } p.u.uGrey.value = g.startsWith('context_') ? (s.grey ?? 0) : 0;
        p.u.uDrawZ.value = s.drawZ ?? 1e9; p.u.uFace.value = s.faces ?? 1; p.u.uLift2.value = s.lift2?.[g] ?? 0;
        p.lines.material.color.set(s.edgeColor ?? 0x1b232b);
        p.mesh.position.z = p.lines.position.z = EXPLODE_ORDER.includes(g) || g === 'context_ceil' ? dz : 0;
        p.mesh.visible = p.lines.visible = prog > 0;
        if (LINES && g.startsWith('context_') && (s.ghost ?? 0) > 0.05) p.mesh.visible = false;   // see-through walls hide no edges
        // the shadow pass draws whole elements: a system casts shadows once it has fully grown
        if (REAL && !g.startsWith('context_')) p.mesh.castShadow = prog >= 1;
      }
    }
    cameraAt(t);
    return s;
  };

  const render = (t) => {
    const s = apply(t);
    cfg.overlay?.(t);
    for (const f of fx) f.update?.(t, s, active);
    if (OVERLAY) return;
    const g = LINES && cfg.glow?.(t), on = g && g.k > 0.01 ? g.groups : null;   // { groups: [...], k: 0..1 }
    if (on) glow.build(drawMask(on));
    renderer.render(scene, active);
    if (fx.length) {   // effects over the model, its depth kept
      renderer.autoClear = false;
      renderer.render(fxScene, active);
      renderer.autoClear = true;
    }
    if (on) glow.composite(g.k);
    for (const f of fx) f.after?.(t, s, active);
  };
  /**
   * Where `on` groups (names, e.g. ['air', 'chw']) are visible at time t: a small image, white where one of them is seen and
   * black elsewhere, with every other group hiding what is behind it (ghost walls and glass hide nothing). view = [x, y, w, h]
   * asks for that part of the frame in frame pixels (it may reach beyond the frame). Used by pages to keep their own texts off
   * the systems and to choose elements a card can really point at. Returns { data (RGBA bytes), w, h, cam }.
   */
  const probeTargets = {};
  const probe = (t, on, { w = 480, view = null } = {}) => {
    const s = apply(t);
    const vw = view ? view[2] : W, vh = view ? view[3] : H, ph = Math.round(w * vh / vw);
    const rt = (probeTargets[`${w}x${ph}`] ||= new THREE.WebGLRenderTarget(w, ph));
    if (view) { active.setViewOffset(W, H, view[0], view[1], vw, vh); active.updateProjectionMatrix(); }
    const saved = [];
    for (const [g, parts] of Object.entries(groups)) {
      for (const p of parts) {
        saved.push([p, p.mesh.material, p.mesh.visible, p.lines.visible, p.face.colorWrite, p.face.transparent, p.mesh.renderOrder]);
        p.lines.visible = false;
        if (on.includes(g)) { p.mesh.material = p.mask; p.mesh.renderOrder = 5; }   // drawn after every occluder: colour already written is never erased
        else {
          p.mesh.renderOrder = -5;
          p.mesh.material = p.face; p.face.colorWrite = false; p.face.transparent = false;   // an occluder: depth only, drawn before the transparent queue
          if (!p.face.depthWrite || (g.startsWith('context_') && (s.ghost ?? 0) > 0.05)) p.mesh.visible = false;
        }
      }
    }
    const clear = new THREE.Color(), alpha = renderer.getClearAlpha();
    renderer.getClearColor(clear);
    renderer.setClearColor(0x000000, 1);
    renderer.setRenderTarget(rt);
    renderer.clear();
    renderer.render(scene, active);
    const data = new Uint8Array(w * ph * 4);
    renderer.readRenderTargetPixels(rt, 0, 0, w, ph, data);
    renderer.setRenderTarget(null);
    renderer.setClearColor(clear, alpha);
    for (const [p, m, v, lv, cw, tr, ro] of saved) { p.mesh.material = m; p.mesh.visible = v; p.lines.visible = lv; p.face.colorWrite = cw; p.face.transparent = tr; p.mesh.renderOrder = ro; }
    if (view) { active.clearViewOffset(); active.updateProjectionMatrix(); }
    return { data, w, h: ph, cam: active };
  };
  ctx.probe = probe;
  window.PROBE = probe; window.CTX = ctx;   // for checks from a script (tools/page_eval.py)
  ctx.apply = apply;
  // a page may settle its layout once the model is loaded (cfg.plan(ctx), then each effect's plan(ctx)), before the camera track is written
  await cfg.plan?.(ctx);
  for (const f of fx) await f.plan?.(ctx);
  window.renderFrame = render;  // cfg.track: camera and scene state of every frame, for other engines (render_page.py <page> --data TRACK)
  if (cfg.track) {
    const fps = cfg.fps ?? 30, frames = [];
    for (let i = 0; i < Math.round(cfg.duration * fps); i++) {
      const t = i / fps, s = cfg.state(t), c = cfg.camera(t);
      const per = (f) => Object.fromEntries([...GROUPS, 'context_ceil'].map((g) => [g, f(g, g === 'context_ceil' ? 'context_arc' : g)]));
      frames.push({ t, eye: c.eye, target: c.target, fov: c.fov ?? camera.fov,
        grow: per((g, k) => (g === 'context_ceil' && s.ceil === 0 ? 0 : s.grow?.[k] ?? 1)),
        sat: per((g, k) => (typeof s.sat === 'object' ? (s.sat[k] ?? 1) : (s.sat ?? 1))),
        grey: s.grey ?? 0, ghost: s.ghost ?? 0, cutZ: s.cutZ ?? null, box: s.box ?? null,
        lift: Object.fromEntries(EXPLODE_ORDER.map((g) => [g, liftOf(g, s)])), lift2: Object.fromEntries(EXPLODE_ORDER.map((g) => [g, s.lift2?.[g] ?? 0])) });
    }
    window.TRACK = { fps, size: [W, H], frames };
  }
  await document.fonts.ready;
  for (const img of document.images) await img.decode().catch(() => {});
  window.LAYOUT = cfg.layout ? cfg.layout(render) : [];
  render(0);
  window.READY = true;
  const q = new URLSearchParams(location.search);
  if (!q.has('render') && q.has('t')) render(Number(q.get('t')));
  return { camera: () => active, render, probe };
}

/** Text boxes outside `safe` [x0, y0, x1, y1] or overlapping each other, for every time in `times` (ids of elements). */
export function layoutAudit(render, times, ids, safe) {
  const out = [];
  for (const t of times) {
    render(t);
    const boxes = ids.map((id) => [id, document.getElementById(id)]).filter(([, el]) => el && getComputedStyle(el).display !== 'none' && +getComputedStyle(el).opacity > 0.05 && el.offsetWidth)
      .map(([id, el]) => [id, el.getBoundingClientRect()]);
    for (const [id, r] of boxes) if (r.left < safe[0] || r.top < safe[1] || r.right > safe[2] || r.bottom > safe[3]) out.push({ t, id, issue: 'margin', box: [r.left, r.top, r.right, r.bottom].map(Math.round) });
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i][1], b = boxes[j][1];
      if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom) out.push({ t, id: `${boxes[i][0]}+${boxes[j][0]}`, issue: 'overlap' });
    }
  }
  return out;
}
