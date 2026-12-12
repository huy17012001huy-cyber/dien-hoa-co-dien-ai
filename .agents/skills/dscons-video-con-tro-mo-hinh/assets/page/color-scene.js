// Coloured "real" look of the Revit scene: sun with soft shadows, a sky for reflections, neutral tone mapping that keeps
// the colours vivid, grey Revit-style edges, architecture cut low so the MEP above stays visible. Each element has a
// state (reveal, edge glow, emissive flash, pop scale) that the film sets every frame through set().
import * as THREE from './lib/three.module.js';
import { W, H, bin, stateTex, VS, FS_EDGE } from './common.js';

// Fallback colour per system when scene/elements.json has no Revit colour ("col") for an element.
export const COLOUR = {
  air: '#2F86F2', chw: '#11B88A', water: '#16B9D4', drain: '#8E5BD6', fire: '#E8392F', elec: '#FF9A14',
  arc: '#F4F2EC', str: '#C9CDD2', other: '#A0A0A0',
};
// The add-in colour applies to both the main model and linked models.
const colourOf = (e) => e.col || COLOUR[e.g] || COLOUR.other;

// Per-element state read in the vertex shader: shrink to the element centre by pop scale, hide while not revealed,
// and add an emissive flash from the glow channel.
const inject = (mat, uniforms, glow) => {
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute float aEl; uniform sampler2D uState, uCenter; uniform vec2 uTex; varying float vGlow;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vec2 uvE = (vec2(mod(aEl, uTex.x), floor(aEl / uTex.x)) + 0.5) / uTex;
vec4 stE = texture2D(uState, uvE); vec3 cE = texture2D(uCenter, uvE).xyz;
transformed = cE + (transformed - cE) * (stE.r > 0.002 ? stE.a : 0.0);
vGlow = stE.b;`);
    if (glow) sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vGlow; uniform vec3 uGlowCol;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += uGlowCol * vGlow * 0.9;');
  };
};

export async function loadColourScene({ cutY = 1.3, glowColour = '#64C8DC', glowCss } = {}) {
  const meta = await (await fetch('scene/elements.json')).json();
  const els = meta.elements, N = els.length, TW = 64, TH = Math.ceil(N / TW);
  const [solid, edges] = await Promise.all([bin('scene/solid.bin'), bin('scene/edges.bin')]);
  els.forEach((e) => { e.ctx = e.g === 'arc' || e.g === 'str'; });

  const stage = document.getElementById('stage');
  const mk = (cls) => { const c = document.createElement('canvas'); c.className = cls; stage.appendChild(c); return c; };
  const base = new THREE.WebGLRenderer({ canvas: mk('gl base'), antialias: true, preserveDrawingBuffer: true });
  const glowR = new THREE.WebGLRenderer({ canvas: mk('gl glow'), antialias: true, alpha: true, preserveDrawingBuffer: true, premultipliedAlpha: false });
  for (const r of [base, glowR]) { r.setPixelRatio(2); r.setSize(W, H, false); }
  glowR.setClearColor(0x000000, 0);
  if (glowCss) glowR.domElement.style.filter = glowCss;
  base.shadowMap.enabled = true; base.shadowMap.type = THREE.PCFSoftShadowMap;
  base.toneMapping = THREE.NeutralToneMapping; base.toneMappingExposure = 1.0;
  base.localClippingEnabled = true;

  const state = new Float32Array(TW * TH * 4), centre = new Float32Array(TW * TH * 4);
  els.forEach((e, i) => { centre.set([...e.c, 1], i * 4); state.set([0, 0, 0, 1], i * 4); });
  const tState = stateTex(N, TW, state), tCentre = stateTex(N, TW, centre);
  const glowCol = new THREE.Color(glowColour);
  const U = { uState: { value: tState }, uCenter: { value: tCentre }, uTex: { value: new THREE.Vector2(TW, TH) }, uColor: { value: tState }, uGlowCol: { value: glowCol } };

  const scene = new THREE.Scene(), glowScene = new THREE.Scene();
  scene.background = new THREE.Color('#EAF2F7');
  // sky dome for reflections (Y up)
  const sky = new THREE.Scene();
  sky.add(new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide,
    vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: 'varying vec3 vP; void main(){ float h = normalize(vP).y; vec3 c = h > 0.0 ? mix(vec3(0.88,0.92,0.95), vec3(0.42,0.62,0.86), pow(h,0.6)) : mix(vec3(0.82,0.8,0.76), vec3(0.45,0.42,0.38), -h); gl_FragColor = vec4(c*0.9,1.0); }' })));
  scene.environment = new THREE.PMREMGenerator(base).fromScene(sky, 0.02).texture;
  scene.add(new THREE.HemisphereLight(0xdbe8f5, 0x8a8478, 0.3));
  const sun = new THREE.DirectionalLight(0xfff4e5, 3.6);
  sun.position.set(-14, 26, 12); sun.target.position.set(0, 0, 0); scene.add(sun, sun.target);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, { left: -17, right: 17, top: 17, bottom: -17, near: 1, far: 80 });
  sun.shadow.camera.updateProjectionMatrix(); sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.025; sun.shadow.radius = 3;
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ color: '#D9DEE2', roughness: 0.95 }));
  ground.rotation.x = -Math.PI / 2; ground.position.y = -0.02; ground.receiveShadow = true; scene.add(ground);

  // one geometry per layer: keep the vertices whose element passes pick(), colour them, keep the element index
  const split = (src, pick, withColour) => {
    const keep = []; for (let v = 0; v < src.n; v++) if (pick(els[src.ids[v]])) keep.push(v);
    const p = new Float32Array(keep.length * 3), id = new Float32Array(keep.length), col = withColour ? new Float32Array(keep.length * 3) : null;
    const cache = {};
    keep.forEach((v, k) => {
      p.set(src.pos.subarray(v * 3, v * 3 + 3), k * 3); id[k] = src.ids[v];
      if (col) { const e = els[src.ids[v]], key = colourOf(e); const c = cache[key] || (cache[key] = new THREE.Color(key)); col[k * 3] = c.r; col[k * 3 + 1] = c.g; col[k * 3 + 2] = c.b; }
    });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('aEl', new THREE.BufferAttribute(id, 1));
    if (col) { g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.computeVertexNormals(); }
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 100); return g;
  };
  const cut = new THREE.Plane(new THREE.Vector3(0, -1, 0), cutY);   // architecture is cut at cutY metres: walls stay low
  const mepMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.38, metalness: 0.25, envMapIntensity: 0.6, side: THREE.DoubleSide });
  const ctxMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0, side: THREE.DoubleSide, clippingPlanes: [cut], clipShadows: true });
  inject(mepMat, U, true); inject(ctxMat, U, true);
  const depthMat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); inject(depthMat, U, false);
  const depthCtx = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, clippingPlanes: [cut] }); inject(depthCtx, U, false);
  const mep = new THREE.Mesh(split(solid, (e) => !e.ctx, true), mepMat), ctx = new THREE.Mesh(split(solid, (e) => e.ctx, true), ctxMat);
  mep.customDepthMaterial = depthMat; ctx.customDepthMaterial = depthCtx;
  for (const m of [mep, ctx]) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); }

  // grey Revit edges on the revealed MEP (Shading with Edges); glow edges on a second canvas
  const edgeGeo = (pick) => split(edges, pick, false);
  const greyMat = new THREE.ShaderMaterial({ vertexShader: '#define SOLID true\n' + VS, uniforms: { ...U, uA: { value: 0.55 } }, transparent: true, depthWrite: false,
    fragmentShader: 'varying vec4 vS; uniform float uA; void main(){ gl_FragColor = vec4(0.13,0.17,0.2, uA * vS.r); }' });
  const greyLines = new THREE.LineSegments(edgeGeo((e) => !e.ctx), greyMat); greyLines.frustumCulled = false; scene.add(greyLines);
  const glowMat = new THREE.ShaderMaterial({ vertexShader: '#define SOLID false\n' + VS, fragmentShader: FS_EDGE, transparent: true, depthWrite: false,
    uniforms: { ...U, uEdge: { value: new THREE.Color('#2A9FC0') }, uGlow: { value: glowCol }, uClipX: { value: 99 }, uAlpha: { value: 1 } } });
  const glowLines = new THREE.LineSegments(edgeGeo(() => true), glowMat); glowLines.frustumCulled = false; glowScene.add(glowLines);

  // laser sheet: a vertical plane across the model, scan lines inside, soft at the edges
  const ext = els.reduce((a, e) => ({ lo: a.lo.map((v, k) => Math.min(v, e.lo[k], e.hi[k])), hi: a.hi.map((v, k) => Math.max(v, e.lo[k], e.hi[k])) }), { lo: [1e9, 1e9, 1e9], hi: [-1e9, -1e9, -1e9] });
  const laserMat = new THREE.ShaderMaterial({ uniforms: { uCol: { value: glowCol }, uA: { value: 0 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: `varying vec2 vUv; uniform vec3 uCol; uniform float uA;
      void main(){ float e = smoothstep(0.0,0.08,vUv.y)*smoothstep(1.0,0.92,vUv.y)*smoothstep(0.0,0.05,vUv.x)*smoothstep(1.0,0.95,vUv.x);
      float lines = 0.55 + 0.45*step(0.5, fract(vUv.y*40.0)); gl_FragColor = vec4(uCol, uA*0.6*e*lines); }` });
  const laser = new THREE.Mesh(new THREE.PlaneGeometry(ext.hi[2] - ext.lo[2] + 2, ext.hi[1] - ext.lo[1] + 1.4), laserMat);
  laser.rotation.y = Math.PI / 2; laser.position.y = (ext.lo[1] + ext.hi[1]) / 2; laser.visible = false; glowScene.add(laser);

  const camera = new THREE.PerspectiveCamera(34, W / H, 0.1, 400);
  const v = new THREE.Vector3();
  const project = (p) => { v.set(p[0], p[1], p[2]).project(camera); return { x: (v.x + 1) / 2 * W, y: (1 - v.y) / 2 * H, z: v.z }; };
  // screen rectangle of an element's bounding box (scale > 1 grows it around its centre); front = all corners in front of the camera
  const rectOf = (e, scale = 1) => {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, front = true;
    for (let k = 0; k < 8; k++) {
      const q = [0, 1, 2].map((a) => { const m = (e.lo[a] + e.hi[a]) / 2, h = (e.hi[a] - e.lo[a]) / 2 * scale; return (k >> a) & 1 ? m + h : m - h; });
      const s = project(q); if (s.z > 1) front = false;
      x0 = Math.min(x0, s.x); y0 = Math.min(y0, s.y); x1 = Math.max(x1, s.x); y1 = Math.max(y1, s.y);
    }
    return { x: x0, y: y0, w: x1 - x0, h: y1 - y0, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, front };
  };
  // camera on an orbit: target [x,y,z] in metres, azimuth and elevation in degrees, distance in metres
  const setOrbit = ({ target, az, el, dist }) => {
    const a = THREE.MathUtils.degToRad(az), b = THREE.MathUtils.degToRad(el);
    camera.position.set(target[0] + dist * Math.cos(b) * Math.sin(a), target[1] + dist * Math.sin(b), target[2] + dist * Math.cos(b) * Math.cos(a));
    camera.lookAt(...target); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  };
  // state of element i: s = solid revealed 0-1, w = wireframe 0-1, g = glow 0-1, pop = scale from its centre
  const set = (i, s, w, g, pop = 1) => { const o = i * 4; state[o] = s; state[o + 1] = w; state[o + 2] = g; state[o + 3] = pop; };
  const setLaser = (x, a) => { laser.visible = a > 0.001; laser.position.x = x; laserMat.uniforms.uA.value = a; glowMat.uniforms.uClipX.value = 99; };
  const render = () => { tState.needsUpdate = true; base.render(scene, camera); glowR.render(glowScene, camera); };
  return { els, N, ext, camera, set, setLaser, setOrbit, project, rectOf, render, glowMat, greyMat };
}
