// The machine's page: the figure is built here, in the browser, by its own module (figures/<name>/figure.js, the
// source's build script as a function), then shown one of two ways.
//
// - Opened as it is (no ?render, no ?t): the figure's standalone page, exactly as the build script wrote it, with its
//   live script on the real clock: tour, pointer, keys, reduced motion, stopping offscreen.
// - With ?render=1 (reelcrew render) or ?t=<s> (a preview): the video frame. The figure's live script runs on a
//   virtual clock: requestAnimationFrame, timers, performance.now, IntersectionObserver and Math.random are the
//   page's, ticked once per video frame from 0 (the figure's springs take their own 4 sub-steps in each tick, so the
//   motion is integrated at dt = 1/(fps·4)), so renderFrame(t) is a function of t. Each worker keeps its state and
//   steps forward while t grows; when t goes back it builds the figure again from 0.
//
// Flags come from the query string and from window.MX_FLAGS (a check page sets them, since reelcrew render takes a
// file): theme=light, audit=1, lines=1, zoom=x,y,s (viewBox units), state=<json> (a state set at 0), webgl=0,
// reduced=1, t=<s>, plain=1 (the figure
// page at its own size), pdf=<file> (the figure has that PDF: its card shows the PDF button), turncheck=<kind> with
// from, step, fine, states, angles, until, dump, frames, part, rounds (a 3D check: turn-check.js).
// Contract: READY, SIZE, DURATION, renderFrame(t), SCENES, SFX_CUES, AUDIT, LINES, ORBIT, MODEL, STATES, PROBLEMS,
// LAYOUT, EXPORT_HTML, EXPORT_SVG, TURN_CHECK.
const Q = new URLSearchParams(location.search);
for (const [k, v] of Object.entries(window.MX_FLAGS ?? {})) Q.set(k, String(v));
const M = window.MACHINE ?? {};
const TL = window.TIMELINE ?? null;
const RENDER = Q.has("render") || Q.has("t");
const THEME = Q.get("theme") ?? TL?.theme ?? M.theme ?? "dark";
const ASPECT = TL?.aspect ?? M.aspect ?? "16:9";
const [W, H] = ASPECT === "9:16" ? [1080, 1920] : [1920, 1080];
const FPS = TL?.fps ?? 30;
const DT = 1 / FPS; // one tick of the figure's loop per frame; its springs sub-step 4 times inside
const PLAIN = Q.has("plain") || Q.has("lines") || Q.has("audit") || Q.has("sheet");
const SCALE = Math.max(1, Math.min(4, Number(Q.get("scale") ?? 1)));

window.READY = false;
window.SIZE = PLAIN ? `${1280 * SCALE}x${960 * SCALE}` : `${W}x${H}`;
window.DURATION = TL?.duration ?? 12;
window.SCENES = TL?.scenes ?? [];
window.SFX_CUES = [];
window.PROBLEMS = [];
window.AUDIT = null;
window.ORBIT = null;
window.LINES = null;
window.MODEL = null;
window.LAYOUT = null;

// ---------- the figure, built here ----------
const figureUrl = new URL(M.figure ? `../figures/${M.figure}/${M.entry ?? "figure.js"}` : "../figure/figure.js", location.href);
/** A file next to the figure module, read synchronously as the build script read it with readFileSync. */
function read(name) {
  const x = new XMLHttpRequest();
  x.open("GET", new URL(name, figureUrl).href, false);
  x.overrideMimeType("text/plain; charset=utf-8");
  x.send();
  if (x.status !== 0 && x.status !== 200) throw new Error(`cannot read ${name} (${x.status})`);
  return x.responseText;
}
const exists = (name) => Q.get("pdf") === name;
// ?sheet=1: the figure's sheet.json (print-sheet.py); its views are frozen in the light theme, calm unless it says not
const SHEET = Q.has("sheet") ? JSON.parse(read("sheet.json")) : null;
if (SHEET) Q.set("reduced", SHEET.reduced === false ? "0" : "1");
const argv = [...(THEME === "light" ? ["--light"] : []), ...(Q.has("audit") ? ["--audit"] : []), ...(Q.get("argv") ?? "").split(",").filter(Boolean)];

/**
 * A figure whose build outlasts reelcrew render's 30-s READY window (the painter's-order proof of a large figure
 * takes minutes) ships its built pages in build/: manifest.json holds the sha256 of every input the build reads
 * (the figure's files and the kit) and, per argv, the pages (gzip) and the build's console lines (its audit). They
 * are used only when every input still has its hash; an edited figure is built here again.
 */
async function cached() {
  let manifest;
  try { manifest = JSON.parse(read("build/manifest.json")); } catch { return null; }
  const entry = manifest.builds?.[(M.entry && M.entry !== "figure.js" ? `${M.entry}:` : "") + argv.join(" ")];
  if (!entry) return null;
  const sha = async (text) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)))].map((b) => b.toString(16).padStart(2, "0")).join("");
  for (const [file, hash] of Object.entries(manifest.inputs)) {
    let text;
    try { text = read(file); } catch { return null; }
    if ((await sha(text)) !== hash) return null;
  }
  const gunzip = async (file) => {
    const x = new XMLHttpRequest();
    x.open("GET", new URL(file, figureUrl).href, false);
    x.overrideMimeType("text/plain; charset=x-user-defined");
    x.send();
    const bytes = Uint8Array.from(x.responseText, (c) => c.charCodeAt(0) & 0xff);
    return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
  };
  const out = [];
  for (const [name, file] of Object.entries(entry.pages)) out.push([name, await gunzip(file)]);
  logs.push(...(entry.logs ?? []));
  window.MX_CACHE = { argv: entry.argv, failed: Boolean(entry.failed), made: manifest.made };
  return out;
}

const logs = [];
const log0 = console.log;
globalThis.process ??= { env: {} };
// The 3D builder packs its tables with Buffer.from(bytes).toString("base64"), a Node call: the same in the browser.
globalThis.Buffer ??= { from: (data) => { const bytes = data instanceof ArrayBuffer ? new Uint8Array(data) : ArrayBuffer.isView(data) ? new Uint8Array(data.buffer, data.byteOffset, data.byteLength) : Uint8Array.from(data); return { toString(kind) { if (kind !== "base64") throw new Error(`Buffer shim: ${kind}`); let s = ""; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000)); return btoa(s); } }; } };
Object.assign(globalThis.process, { argv: ["node", "figure.js", ...argv], exitCode: 0 });
// ?turncheck=<kind> (check-figure.py --only turncheck): fidelity and bench read the figure's turning model, which only
// a build made here returns, so they never take the cache
const TURNCHECK = Q.get("turncheck");
let pages = TURNCHECK === "fidelity" || TURNCHECK === "bench" ? null : await cached();
console.log = (...a) => { logs.push(a.join(" ")); log0(...a); };
try {
  if (!pages) {
    const figure = await import(figureUrl.href);
    pages = figure.build({ argv, read, exists });
  }
} catch (err) {
  // reelcrew render reports a page error once READY is set: say what broke instead of timing out
  window.PROBLEMS.push(String(err?.stack ?? err));
  window.READY = true;
  throw err;
} finally { console.log = log0; }
window.MX_TURN = pages.turn ?? null; // a 3D figure's { T, P, follow } (references/3d.md)
const exitCode = window.MX_CACHE ? (window.MX_CACHE.failed ? 1 : 0) : globalThis.process.exitCode;
if (Q.has("audit")) {
  const passed = logs.some((l) => /^(turn )?audit passed/.test(l)) && !logs.some((l) => /audit failed/.test(l));
  window.AUDIT = { passed, failed: exitCode ? 1 : 0, cached: Boolean(window.MX_CACHE), lines: logs, summary: logs.filter((l) => /^(turn |orbit )?audit (passed|failed)|^audit ·|^orbit/.test(l)) };
  window.ORBIT = { lines: logs.filter((l) => /orbit|turn audit/i.test(l)), passed: !logs.some((l) => /turn audit failed|orbit.*failed/i.test(l)) };
}
const slug = M.figure ?? "figure";
const [, html] = pages.find(([n]) => n.endsWith(THEME === "light" ? "-light.html" : ".html") && (THEME === "light" || !n.endsWith("-light.html"))) ?? pages[0];
// the video's handle on the figure: hook.js for figure.js, <entry>.hook.js for another entry (turning-dial's stress.js has none)
const hook = (() => { try { return read(M.entry && M.entry !== "figure.js" ? M.entry.replace(/\.js$/, ".hook.js") : "hook.js"); } catch { return ""; } })();
window.EXPORT_HTML = html; // export-page.py: the standalone page, as the build wrote it

if (TURNCHECK) {
  // The source's 3D checks run in the figure's own page on the real clock (templates/video/turn-check.js); each call
  // does what fits in render's READY window and says where the next one resumes.
  const problems = [];
  for (const kind of ["error", "warn"]) {
    const was = console[kind];
    console[kind] = (...a) => { problems.push(`console.${kind === "warn" ? "warning" : kind}: ${a.map(String).join(" ").slice(0, 400)}`); was(...a); };
  }
  if (Q.get("webgl") === "0") {
    const get = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return /webgl/.test(String(kind)) && !this.dataset.check ? null : get.call(this, kind, ...rest); };
  }
  document.open();
  document.write(html);
  document.close();
  addEventListener("error", (e) => problems.push(`exception: ${String(e.error?.stack ?? e.message).slice(0, 400)}`));
  for (let i = 0; i < 200 && !window.__isoTurn && !["fidelity", "bench"].includes(TURNCHECK); i++) await new Promise((r) => setTimeout(r, 50));
  try {
    if (!window.__isoTurn && !["fidelity", "bench"].includes(TURNCHECK)) throw new Error("this page has no window.__isoTurn: it is not a 3D figure (turning groups)");
    await new Promise((r) => setTimeout(r, 300)); // the source's checks start once the page has settled
    const { turnCheck } = await import(new URL("turn-check.js", import.meta.url).href);
    const num = (k, d) => (Q.has(k) ? Number(Q.get(k)) : d);
    const list = (k) => (Q.get(k) ? JSON.parse(Q.get(k)) : null);
    window.TURN_CHECK = { ...(await turnCheck(TURNCHECK, { from: num("from", 0), step: num("step", 1), fine: num("fine", 0.1), states: list("states"), angles: list("angles"), until: num("until", 22000), dump: Q.has("dump"), frames: num("frames", 240), part: Q.get("part"), rounds: num("rounds", 7) })), problems };
  } catch (err) {
    window.TURN_CHECK = { kind: TURNCHECK, error: String(err?.stack ?? err).slice(0, 800), problems };
  }
  window.READY = true;
} else if (!RENDER && !PLAIN) {
  // The interactive page: the build's own page, unchanged, on the real clock.
  window.READY = true;
  document.open();
  document.write(html);
  document.close();
} else {
  try { await boot(); } catch (err) { window.PROBLEMS.push(String(err?.stack ?? err)); window.READY = true; throw err; }
}

// ---------- the video frame ----------
async function boot() {
  const doc = new DOMParser().parseFromString(html, "text/html");
  for (const s of doc.head.querySelectorAll("style")) document.head.append(s.cloneNode(true));
  const own = document.createElement("link");
  own.rel = "stylesheet";
  own.href = new URL("page.css", import.meta.url).href;
  document.head.append(own);
  await new Promise((ok) => (own.sheet ? ok() : own.addEventListener("load", ok, { once: true })));
  const width = Number((doc.head.textContent.match(/\.iso-page\{width:min\((\d+)px/) ?? [])[1] ?? 650);
  const main = doc.querySelector("main.iso-page");
  const script = doc.querySelector("script")?.textContent ?? "";
  document.body.className = `iso mx-${PLAIN ? "plain" : "video"}`;
  document.body.dataset.theme = THEME;
  document.body.dataset.aspect = ASPECT;
  if (PLAIN && SCALE > 1) document.body.style.zoom = String(SCALE);
  document.body.innerHTML = PLAIN
    ? `<main class="iso-page" id="mx-plate"></main>`
    : `<div id="mx-frame" style="width:${W}px;height:${H}px"><div id="mx-title"></div><div id="mx-card"><div id="mx-cam"><main class="iso-page" id="mx-plate" style="width:${width}px"></main></div></div><div id="mx-readout"></div><div id="dc-tags"></div><div id="mx-captions"></div><div id="mx-credit"></div></div>`;
  const plate = document.getElementById("mx-plate");
  const pristine = main.innerHTML;
  // export-page.py --svg: the drawing at rest as one standalone SVG file (the kit's figureSvg({ standalone }))
  const still = main.querySelector("svg.iso-svg");
  if (still) {
    const { ISO_CSS } = await import(new URL("../kit/iso-kit.mjs", location.href).href);
    const svgOut = still.cloneNode(true);
    svgOut.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    svgOut.setAttribute("class", `${svgOut.getAttribute("class")} iso`);
    svgOut.setAttribute("data-theme", THEME);
    window.EXPORT_SVG = svgOut.outerHTML.replace(/^(<svg[^>]*>)/, `$1<style>${ISO_CSS}</style>`);
  }
  if (Q.get("webgl") === "0") {
    const real = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return /webgl/i.test(kind) ? null : real.call(this, kind, ...rest); };
  }

  // Catching up to a frame (a worker that starts mid-video, a still late in a timeline) steps many ticks that are never
  // captured: their WebGL draws are skipped, since every figure keeps its GL state in JS (uniforms, packed histories)
  // and a draw only paints. The tick before a capture draws. A plume under SwiftShader costs seconds a draw.
  let quiet = false;
  if (Q.get("webgl") !== "0") {
    const real = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (kind, ...rest) {
      const gl = real.call(this, kind, ...rest);
      if (gl && /webgl/i.test(kind) && !gl.__mxQuiet) {
        for (const name of ["drawArrays", "drawElements", "drawArraysInstanced", "drawElementsInstanced", "clear"]) {
          const draw = gl[name];
          if (typeof draw === "function") gl[name] = function (...a) { return quiet ? undefined : draw.apply(this, a); };
        }
        gl.__mxQuiet = true;
      }
      return gl;
    };
  }

  const svgEl = () => plate.querySelector("svg.iso-svg, svg");
  const vbOf = () => svgEl()?.viewBox?.baseVal;
  // The virtual clock the figure's live script sees.
  let V = null;
  const clock = () => {
    let seed = 0x9e3779b9;
    const random = () => { seed = (seed + 0x6d2b79f5) | 0; let x = Math.imul(seed ^ (seed >>> 15), 1 | seed); x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; };
    const c = { now: 0, seq: 0, frames: [], timers: [] };
    c.raf = (cb) => { const id = ++c.seq; c.frames.push({ id, cb }); return id; };
    c.caf = (id) => { c.frames = c.frames.filter((f) => f.id !== id); };
    c.timeout = (cb, ms = 0, ...a) => { const id = ++c.seq; c.timers.push({ id, at: c.now + Math.max(0, Number(ms) || 0) / 1000, cb: () => cb(...a) }); return id; };
    c.interval = (cb, ms = 0, ...a) => { const id = ++c.seq; const every = Math.max(1, Number(ms) || 0) / 1000; const t = { id, at: c.now + every, every, cb: () => cb(...a) }; c.timers.push(t); return id; };
    c.clear = (id) => { c.timers = c.timers.filter((t) => t.id !== id); };
    c.performance = { now: () => c.now * 1000, mark() {}, measure() {} };
    c.math = Object.create(Math, { random: { value: random } });
    // the wall-clock date too: Date.now() and new Date() read the virtual clock on a fixed day
    const epoch = Date.UTC(2026, 0, 1);
    const Real = globalThis.Date;
    c.Date = function Date(...a) {
      if (!new.target) return new Real(epoch + c.now * 1000).toString(); // Date() called as a function: a string
      return a.length ? new Real(...a) : new Real(epoch + c.now * 1000);
    };
    Object.setPrototypeOf(c.Date, Real);
    c.Date.prototype = Real.prototype;
    c.Date.now = () => epoch + c.now * 1000;
    c.Observer = class { constructor(cb) { this.cb = cb; } observe(el) { c.timeout(() => this.cb([{ isIntersecting: true, intersectionRatio: 1, target: el }], this)); } unobserve() {} disconnect() {} takeRecords() { return []; } };
    // the first size report (the plate never changes size in a video) comes inside a step, under the opening camera
    c.Resize = class { constructor(cb) { this.cb = cb; } observe(el) { c.timeout(() => { const r = el.getBoundingClientRect(); this.cb([{ target: el, contentRect: r, borderBoxSize: [{ inlineSize: r.width, blockSize: r.height }], contentBoxSize: [{ inlineSize: r.width, blockSize: r.height }] }], this); }); } unobserve() {} disconnect() {} };
    const reduced = Q.get("reduced") === "1";
    c.matchMedia = (q) => (/prefers-reduced-motion/.test(q) ? { matches: reduced && /reduce/.test(q), media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {}, onchange: null } : matchMedia(q));
    c.step = () => {
      c.now = Math.round((c.now + DT) * 1e9) / 1e9;
      for (;;) {
        const due = c.timers.filter((t) => t.at <= c.now + 1e-9).sort((a, b) => a.at - b.at || a.id - b.id)[0];
        if (!due) break;
        if (due.every) due.at += due.every; else c.clear(due.id);
        due.cb();
      }
      const run = c.frames;
      c.frames = [];
      for (const f of run) f.cb(c.now * 1000);
      motion();
    };
    return c;
  };
  // CSS transitions and keyframe animations (a glow fading in, a blinking cursor, the kit's flow and pulse lines) on the
  // virtual clock too: each one is paused when first seen, at the step that started it, and set from the clock after
  // every step. Reading the animations flushes style, so a running-through and a catching-up worker see a change made
  // in a step (a timer, a frame callback) or by what is due before it (due() below) start at the same step.
  let born = new WeakMap();
  function motion() {
    for (const a of document.getAnimations()) {
      if (!born.has(a)) { born.set(a, V.now); a.pause(); }
      a.currentTime = Math.max(0, (V.now - born.get(a)) * 1000);
    }
  }

  let applied = 0;
  let lit = ""; // the focus selector lit now (focus() below); the plate's parts are new after a restart
  function start() {
    // the camera's transform off: the live script measures the plate (a 3D figure's unit) as a fresh page does
    document.getElementById("mx-cam")?.style.removeProperty("transform");
    plate.innerHTML = pristine;
    plate.classList.remove("mx-dim");
    lit = "";
    V = clock();
    born = new WeakMap();
    applied = 0;
    window.MX_FIGURE = null;
    const el = document.createElement("script");
    el.textContent = `window.__mxLive = function (requestAnimationFrame, cancelAnimationFrame, setTimeout, clearTimeout, setInterval, clearInterval, performance, IntersectionObserver, ResizeObserver, matchMedia, Math, Date) {\n"use strict";\n${script}\n;${hook}\n};`;
    document.head.append(el);
    el.remove();
    window.__mxLive(V.raf, V.caf, V.timeout, V.clear, V.interval, V.clear, V.performance, V.Observer, V.Resize, V.matchMedia, V.math, V.Date);
    motion();
  }
  start();
  window.MODEL = window.MX_FIGURE?.model ?? null;
  // where each named part is, in viewBox units, for a camera's focus: reelcrew render video/index.html --data PARTS
  window.PARTS = {};
  if (vbOf()) {
    const box = svgEl().getBoundingClientRect(), v = vbOf(), k = v.width / box.width;
    for (const el of plate.querySelectorAll("[data-part], [data-piece]")) {
      const r = el.getBoundingClientRect();
      if (!r.width && !r.height) continue;
      const id = el.dataset.part ?? el.dataset.piece;
      window.PARTS[id] ??= [Math.round(v.x + (r.left + r.width / 2 - box.left) * k), Math.round(v.y + (r.top + r.height / 2 - box.top) * k)];
    }
  }
  window.STATES = window.MX_FIGURE?.states ?? null;
  for (const scene of TL?.scenes ?? []) for (const sel of scene.focus ?? []) {
    let n = 0;
    try { n = plate.querySelectorAll(sel).length; } catch { n = -1; }
    if (n <= 0) window.PROBLEMS.push(`scene ${scene.index ?? "?"} (${scene.kind}): focus ${JSON.stringify(sel)} ${n < 0 ? "is not a CSS selector" : "matches no part"}`);
  }

  // States from the timeline: applied when the clock passes their time, inside the stepping.
  const STATES = [...(Q.get("state") ? [{ at: 0, state: JSON.parse(Q.get("state")) }] : []), ...(TL?.states ?? [])].sort((a, b) => a.at - b.at);
  const advance = (t) => {
    if (t < V.now - 1e-9) start();
    // the live script measures the plate (a 3D figure's unit) under the opening camera, whatever frame came before
    if (opening) document.getElementById("mx-cam").style.transform = opening;
    while (V.now + DT <= t + 1e-9) {
      due();
      quiet = V.now + 2 * DT <= t + 1e-9;
      V.step();
    }
    quiet = false;
    due();
    motion();
  };
  // What is due at this step: the story's states and the scene's focus. A change they make outside a step (a set()
  // that writes the page at once, the focus dim) starts its transition here, whether this frame is drawn after the
  // one before or reached in one jump.
  function due() {
    let changed = false;
    while (applied < STATES.length && STATES[applied].at <= V.now + 1e-9) { window.MX_FIGURE?.set?.(STATES[applied++].state); changed = true; }
    if (!PLAIN && focus(V.now)) changed = true;
    if (changed) motion();
  }

  // ---------- layout, camera, words ----------
  const cam = document.getElementById("mx-cam");
  const card = document.getElementById("mx-card");
  const svg = plate.querySelector("svg.iso-svg, svg");
  const vb = svg?.viewBox?.baseVal;
  let base = null;
  let opening = ""; // the camera at t = 0, held while the clock steps (advance)
  if (!PLAIN) {
    const box = { w: plate.offsetWidth, h: plate.offsetHeight };
    // 9:16: inside the platforms' safe box (x 80–900, y 360–1436 of 1080×1920; reelcrew check --page … --platform all)
    const area = ASPECT === "9:16" ? { x: 80, y: 545, w: 820, h: 640 } : { x: 0.2 * W, y: 0.05 * H, w: 0.6 * W, h: 0.74 * H };
    const s = Math.min(area.w / box.w, area.h / box.h);
    const sb = svg.getBoundingClientRect(), pb = plate.getBoundingClientRect();
    base = { s, cx: area.x + area.w / 2, cy: area.y + area.h / 2, box, svg: { x: sb.left - pb.left, y: sb.top - pb.top, w: sb.width, h: sb.height } };
    Object.assign(card.style, { left: `${area.x}px`, top: `${area.y}px`, width: `${area.w}px`, height: `${area.h}px` });
    window.LAYOUT = { size: [W, H], card: [area.x + area.w / 2 - (box.w * s) / 2, area.y + area.h / 2 - (box.h * s) / 2, box.w * s, box.h * s], scale: s, plate: [box.w, box.h], centre: vb ? [Math.round(vb.x + vb.width / 2), Math.round(vb.y + vb.height / 2)] : null };
  }
  /** A viewBox point → plate pixels (unscaled). */
  const plateAt = ([x, y]) => (vb && base ? [base.svg.x + ((x - vb.x) / vb.width) * base.svg.w, base.svg.y + ((y - vb.y) / vb.height) * base.svg.h] : [base.box.w / 2, base.box.h / 2]);
  const KEYS = (TL?.camera ?? []).slice().sort((a, b) => a.at - b.at);
  const settle = (from, to, dt, w = 6) => to + (from - to) * (1 + w * dt) * Math.exp(-w * dt);
  /** The camera at t: zoom and the plate point at the card's centre, eased from key to key with a critically damped settle. */
  function cameraAt(t) {
    const fixed = Q.get("zoom")?.split(",").map(Number);
    if (fixed?.length === 3) return { z: fixed[2], p: plateAt(fixed) };
    const home = { z: 1, p: [base.box.w / 2, base.box.h / 2] };
    let now = home;
    for (const key of KEYS) {
      if (key.at > t) break;
      const want = { z: Math.min(4, key.zoom ?? 1), p: key.focus ? plateAt(key.focus) : home.p };
      const dt = t - key.at;
      now = { z: settle(now.z, want.z, dt), p: [settle(now.p[0], want.p[0], dt), settle(now.p[1], want.p[1], dt)] };
    }
    return now;
  }
  // The hint corner is the interactive page's (export-page.py): a video never shows the figure's hint. Music-only puts
  // the scene's title there, a narrated video leaves it empty.
  // the corner is looked up on every frame: a restart (t going back) replaces the plate's elements, and a live script may write it
  function cardWords(t) {
    const hint = plate.querySelector('[data-corner="hint"]');
    if (!hint) return;
    const scene = TL?.mode === "music-only" ? (TL.scenes ?? []).find((s) => t >= s.start && t < s.end) : null;
    const text = scene?.title ?? "";
    if (hint.textContent !== text) hint.textContent = text;
  }
  let repaint = false;
  function camOf({ z, p }) {
    const s = base.s * z;
    return `translate(${base.cx - card.offsetLeft - p[0] * s}px, ${base.cy - card.offsetTop - p[1] * s}px) scale(${s})`;
  }
  function frame(t) {
    if (PLAIN) return;
    cardWords(t);
    const now = cameraAt(t);
    const z = now.z;
    cam.style.transform = camOf(now);
    // the whole card painted again each frame: Chrome repaints only what changed, and under the camera's scale text
    // that changed leaves edge pixels behind, so a frame drawn after others would differ from the same frame drawn first
    repaint = !repaint;
    cam.style.backgroundImage = repaint ? "linear-gradient(transparent, transparent)" : "none";
    // 9:16: pushed in, the card's corner words would leave the safe box; they hide and the live readout gets its own line
    const zoomed = ASPECT === "9:16" && z > 1.02;
    plate.classList.toggle("mx-zoomed", zoomed);
    const live = zoomed ? plate.querySelector("[data-readout]")?.textContent ?? "" : "";
    const line = document.getElementById("mx-readout");
    if (line.textContent !== live) line.textContent = live;
    words(t);
    focus(t);
    tags(t);
  }
  // DSCons: part-name tags on the drawing that follow the camera. They come from story.json (build-timeline.py does
  // not carry them): a scene's "tags": ["fan", "duct"] names the figure's data-part groups to label in that scene, and
  // the story's "tagNames" maps each to its label: "fan": "Quạt cấp gió", or ["Quạt cấp gió", "up" | "down", fx, fy]
  // (the tag hangs above or below the point fx, fy of the part's box, 0-1; default "up", 0.5, 0.3). No tags: none shown.
  const DC_STORY = (() => {
    try {
      const x = new XMLHttpRequest();
      x.open("GET", new URL("../story.json", location.href).href, false);
      x.overrideMimeType("application/json; charset=utf-8");
      x.send();
      return x.status === 0 || x.status === 200 ? JSON.parse(x.responseText) : {};
    } catch { return {}; }
  })();
  const DC_NAMES = DC_STORY.tagNames ?? {};
  const DC_TAGS = (DC_STORY.scenes ?? []).map((s) => (Array.isArray(s.tags) ? s.tags : []));
  const dcName = (part) => {
    const v = DC_NAMES[part];
    if (!v) return null;
    const [name, dir = "up", fx = 0.5, fy = 0.3] = Array.isArray(v) ? v : [v];
    return { name, dir: dir === "down" ? "down" : "up", fx: Number(fx), fy: Number(fy) };
  };
  let tagKey = null;
  function tags(t) {
    const box = document.getElementById("dc-tags");
    const scenes = TL?.scenes ?? [];
    const i = scenes.findIndex((s) => t >= s.start && t < s.end);
    const list = i < 0 ? [] : DC_TAGS[(scenes[i].index ?? i + 1) - 1] ?? [];
    const frameBox = document.getElementById("mx-frame").getBoundingClientRect();
    const html = list.map((part) => {
      const tag = dcName(part);
      const el = tag && plate.querySelector(`[data-part="${part}"]`);
      if (!el) return "";
      const r = el.getBoundingClientRect();
      if (!r.width && !r.height) return "";
      const x = r.left + r.width * tag.fx - frameBox.left, y = r.top + r.height * tag.fy - frameBox.top;
      if (x < 80 || x > W - 80 || y < 140 || y > H * 0.8) return "";
      return `<div class="dc-tag dc-${tag.dir}" style="left:${x.toFixed(1)}px;top:${y.toFixed(1)}px"><i></i><b>${esc(tag.name)}</b></div>`;
    }).join("");
    if (html !== tagKey) { box.innerHTML = html; tagKey = html; }
  }
  const at = (list, t) => (list ?? []).find((c) => t >= c.start && t < c.end);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  let shown = "";
  function words(t) {
    const title = at(TL?.titles, t);
    const cue = at(TL?.captions, t);
    const credit = TL?.credit && t >= (TL.credit.from ?? 0) ? TL.credit.text : "";
    const html = `${title ? title.text : ""}\u0000${cue ? cue.words.map((w) => `<span class="${t >= w.start && t < w.end ? "mx-now" : t >= w.end ? "mx-said" : ""}">${esc(w.word)}</span>`).join(" ") : ""}\u0000${credit}`;
    if (html === shown) return;
    shown = html;
    const [a, b, c] = html.split("\u0000");
    const head = document.getElementById("mx-title");
    head.innerHTML = a ? `<span>${esc(a)}</span>` : "";
    head.classList.toggle("mx-long", a.length > 56);
    document.getElementById("mx-captions").innerHTML = b ? `<div class="mx-cue">${b}</div>` : "";
    document.getElementById("mx-credit").textContent = c;
  }
  function focus(t) {
    const scene = (TL?.scenes ?? []).find((s) => t >= s.start && t < s.end);
    const sel = scene?.focus?.length ? scene.focus.join(",") : "";
    if (sel === lit) return false;
    lit = sel;
    for (const el of plate.querySelectorAll(".mx-lit")) el.classList.remove("mx-lit");
    plate.classList.toggle("mx-dim", Boolean(sel));
    if (sel) for (const el of plate.querySelectorAll(sel)) el.classList.add("mx-lit");
    return true;
  }

  if (!PLAIN) opening = camOf(cameraAt(0));
  window.renderFrame = (t) => {
    advance(t);
    frame(t);
    motion();
  };

  // Sounds from the figure's own events: each state change names its sound through the figure's hook, a camera move
  // is a whoosh. Names are generic (click, thock, spring, whoosh); sfx-needed.py maps them to catalog names.
  let prev = {};
  for (const s of STATES) {
    for (const name of window.MX_FIGURE?.sounds?.(prev, s.state) ?? []) window.SFX_CUES.push({ t: Math.round(s.at * 1000) / 1000, name, gain: 1 });
    prev = { ...prev, ...s.state };
  }
  for (const key of KEYS) if (key.whoosh !== false && key.at > 0.05) window.SFX_CUES.push({ t: Math.round(Math.max(0, key.at - 0.1) * 1000) / 1000, name: "whoosh", gain: 0.6 });
  window.SFX_CUES.sort((a, b) => a.t - b.t);

  if (Q.has("lines")) {
    advance(Number(Q.get("t") ?? 2));
    const { LINE_ENDS } = await import(new URL("line-ends.js", import.meta.url).href);
    window.LINES = (0, eval)(`(${LINE_ENDS})`)({ show: true });
  }
  if (SHEET) {
    // each view from a fresh figure: its state set at 0, then the clock run until it has settled
    const { configOf, captureOf } = await import(new URL("sheet-capture.js", import.meta.url).href);
    const out = { views: {}, css: "" };
    for (const [name, view] of Object.entries(SHEET.views ?? { rest: {} })) {
      // a view that continues runs on from the one before (the arcade's coin, then its fall, then the self-test)
      if (!view.continue || !V) start();
      const from = V.now;
      if (view.state) window.MX_FIGURE?.set?.(view.state);
      const until = from + (view.wait ?? (view.until ? 0 : SHEET.settle ?? 2.5));
      while (V.now + DT <= until + 1e-9) V.step();
      if (view.until) {
        const done = new Function(`return (${view.until});`);
        const most = V.now + (view.within ?? 30);
        while (!done() && V.now < most) V.step();
        if (!done()) throw new Error(`sheet view ${name}: "${view.until}" did not come true within ${view.within ?? 30} s`);
        for (let i = 0; i < Math.round((view.after ?? 0) * FPS); i++) V.step();
      }
      const r = captureOf(configOf(SHEET));
      if (r.error) throw new Error(`sheet view ${name}: ${r.error}`);
      out.css = r.css;
      const { __print, ...rest } = r;
      out.views[name] = { ...rest, t: Math.round(V.now * 1000) / 1000, continue: Boolean(view.continue), state: view.state ?? null, raster: view.raster ? { region: view.raster.region ?? r.vb } : undefined };
    }
    window.SHEET_VIEWS = out;
  }
  const t0 = Number(Q.get("t") ?? 0);
  if (Q.has("t") && !Q.has("render")) renderFrame(t0);
  else frame(0);
  window.READY = true;
}
