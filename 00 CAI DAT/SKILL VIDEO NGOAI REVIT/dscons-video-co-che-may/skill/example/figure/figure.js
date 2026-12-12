import * as k from "../../kit/iso-kit.mjs";
import * as G from "../../kit/lathe.mjs";
import * as A from "../../kit/audit.mjs";
import * as INLINE from "../../kit/inline-kit.mjs";
import { tubePieces, tubeSvg } from "../../kit/tube.mjs";

// Bàn thử cút ống gió (DSCons, bản thử). A fan plenum feeds two test branches on one bench: a square duct elbow,
// open on top so the air shows, with a cassette of turning vanes that slides down two guide posts into its corner,
// and a round elbow. Each branch has a damper on the plenum and its own dial gauge, which reads an illustrative
// 0–10 index of the pressure loss ("minh họa"). Every number the card shows comes from MODEL; none is measured data.
export function build({ argv: args = [], read, exists = () => false } = {}) {
const process = { argv: ["node", "figure.js", ...args], exitCode: 0 };
const theme = process.argv.includes("--light") ? "light" : "dark";
const kitScript = () => INLINE.kitScript(read);

// ---------- the model: illustrative values only ----------
const MODEL = { vanes: 4, channels: 5, scale: 10, loss: { square: 8, vanes: 3, round: 3 } };

// ---------- the world (x, y on the bench, z up; the viewer looks from +x +y) ----------
const WIDTH = 600;
const HEIGHT = 400;
const PLATE = { x: -158, y: -100, w: 258, d: 228, r: 8 };
const PLATE_H = 12;
const FOOT_H = 5;

// square duct: floor top FZ, walls to WZ, inner width W, wall T. Air runs +x along the inlet, then turns to +y.
const FZ = 10, WZ = 28, H = WZ - FZ, W = 44, T = 3;
const CUT = 5; // the near walls are cut down to a curb so the inside shows (a cutaway)
const XI = -114;            // inlet end (its flange sits on the plenum face at x = -118)
const XC = 20, YC = -62;    // the corner's square: x 20..64, y -62..-18
const YO = 92;              // outlet end, at the front
const INNER = [XC, YC + W]; // the inner corner (20, -18), where the flow lets go of the wall
const OUTER = [XC + W, YC]; // the outer corner (64, -62)
const WALLS = {
  far: { x: XI, y: YC - T, w: XC + W + T - XI, d: T, r: 0.4 },        // the outer wall of the inlet and the corner (far)
  inOut: { x: XC - T, y: YC + W, w: T, d: YO - (YC + W), r: 0.4 },     // the outlet's inner wall (far)
  inIn: { x: XI, y: YC + W, w: XC - T - XI, d: T, r: 0.4 },           // the inlet's inner wall (near, cut)
  right: { x: XC + W, y: YC, w: T, d: YO - YC, r: 0.4 },              // the outlet's outer wall (near, cut)
};
const FLOOR_RING = [[XI, YC - T], [XC + W + T, YC - T], [XC + W + T, YO], [XC - T, YO], [XC - T, YC + W + T], [XI, YC + W + T]];

// the vane cassette: 4 vanes on the corner's diagonal hanging from a bar whose end blocks ride two guide posts
const RV = 14, VT = 0.6;
const DIAG = (f) => [INNER[0] + (OUTER[0] - INNER[0]) * f, INNER[1] + (OUTER[1] - INNER[1]) * f];
const VANES = Array.from({ length: MODEL.vanes }, (_, i) => {
  const d = DIAG((i + 1) / (MODEL.vanes + 1));
  return { d, c: [d[0] - RV * Math.SQRT1_2, d[1] + RV * Math.SQRT1_2] };
});
// a vane turns the air seen from above: heading +x at its leading edge, +y at its trailing edge
const arcPts = (c, r, n = 16) => Array.from({ length: n + 1 }, (_, i) => { const t = ((Math.PI / 2) * i) / n; return [c[0] + r * Math.sin(t), c[1] - r * Math.cos(t)]; });
const vaneRing = (c) => [...arcPts(c, RV + VT), ...arcPts(c, RV - VT).reverse()];
const band = (a, b, h) => { const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy), n = [-dy / l * h, dx / l * h]; return [[a[0] + n[0], a[1] + n[1]], [b[0] + n[0], b[1] + n[1]], [b[0] - n[0], b[1] - n[1]], [a[0] - n[0], a[1] - n[1]]]; };
const DIRB = [Math.SQRT1_2, -Math.SQRT1_2];
const MID = DIAG(0.5);
const POST_IN = [6, -4], POST_OUT = [74, -72], POST_R = 2.6, POST_TOP = 96;
const along = (p, d) => [p[0] + DIRB[0] * d, p[1] + DIRB[1] * d];
const blockRing = (c) => band(along(c, -2.8), along(c, 2.8), 3);
const BLOCK_L = blockRing(along(POST_IN, 5.4)), BLOCK_R = blockRing(along(POST_OUT, -5.4));
const BEAM_RING = band(along(POST_IN, 8.2), along(POST_OUT, -8.2), 2.2);
const BEAM_Z = WZ, BEAM_H = 3, BLOCK_Z = WZ - 2, BLOCK_H = 7;
const LIFT = 46;

// the plenum, the fan and the two dampers
const PLENUM = { x: -150, y: -76, w: 32, d: 156, r: 2 };
const PLENUM_H = 48;
const FAN = [-134, 10], FAN_R = 13;
const DAMPERS = { square: [-127, -46], round: [-127, 62] };

// the round elbow: in front, from the plenum along +x, then toward the viewer (+y) into an outlet box
const RR = 10, RZ = 20, RY = 60, RX = -50;
const ROUND_ROUTE = G.fillet([[PLENUM.x + PLENUM.w, RY, RZ], [RX, RY, RZ], [RX, 108, RZ]], 30, 12);
const BOX = { x: RX - 16, y: 108, w: 32, d: 14, r: 1.5 };
const BOX_H = 40;
const FL_T = 2.5, FL_R = 14;

// the gauges: one on its own stand for the square branch, one on the round branch's outlet box
const SWEEP = Math.PI * 1.5, SWEEP_FROM = -Math.PI * 0.75;
const GBASE = { x: -30, y: 6, w: 24, d: 24, r: 2 };
const GBASE_H = 7;
const GAUGES = {
  square: { at: [-18, 18], r: 13, z: 40, h: 6 },
  round: { at: [RX, 115], r: 9.5, z: BOX_H + 12, h: 5 },
};
const PORTS = { sqA: [-26, 10, GBASE_H], sqB: [-10, 10, GBASE_H], rdA: [-61, 111.5, BOX_H], rdB: [-39, 111.5, BOX_H] };
const TAPS = { sqA: [-40, YC + W + T / 2, FZ + CUT], sqB: [XC - T / 2, 30, WZ], rdA: [-96, RY, RZ + RR], rdB: [RX, 92, RZ + RR] };

const P = k.fitProjection(
  [...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0), [POST_IN[0], POST_IN[1], POST_TOP + 2], [POST_OUT[0], POST_OUT[1], POST_TOP + 2], [FAN[0], FAN[1], PLENUM_H + 8]],
  WIDTH, HEIGHT, { pad: 24, azimuth: 45, elevation: 52 },
);
const at = (p) => k.iso(p, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (points, style) => k.dotsSvg(points, style);
const byDepth = (points) => [...points].sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));
const R = A.recorder(P);
const rec = R.solid;
const put = (name, ref, svg, shapes, extra = {}) => R.put({ name, at: ref, svg, shapes, piece: "bench", ...extra });

// ---------- the bench ----------
{
  const out = [`<path class="iso-halo" d="${k.haloOf(PLATE, -PLATE_H - FOOT_H, PLATE_H, P)}"/>`];
  const shapes = [rec(A.slab(PLATE, -PLATE_H, PLATE_H, { name: "stand.plate" }))];
  for (const [x, y] of byDepth(k.corners(PLATE, 24))) {
    out.push(S(k.cylinder(x, y, 7, -PLATE_H - FOOT_H, 1.6, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, FOOT_H - 1.6, P, 28), { tone: "mid" }));
    shapes.push(rec(A.cylinder(x, y, 7, -PLATE_H - FOOT_H, 1.6, { name: "stand.foot.pad" })), rec(A.cylinder(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, FOOT_H - 1.6, { name: "stand.foot" })));
  }
  out.push(S(k.slabOf(PLATE, -PLATE_H, PLATE_H, P, 8, 1.6), { tone: "mid", inner: L(k.sideSeam(PLATE, -PLATE_H / 2, P, 8), { tone: "faint" }) }));
  out.push(L(k.planOutline(k.insetPlan(PLATE, 5), 0, P), { tone: "lo" }));
  const screws = k.corners(PLATE, 11);
  out.push(L(screws.map(([x, y]) => k.ring(x, y, 2.2, 0, P, 16)).join(""), { tone: "lo" }), D(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));
  // ruler strip along the right edge, ticks every 5 with a major every 25
  const strip = { x: 26, y: PLATE.y + PLATE.d - 15, w: 60, d: 7, r: 1 };
  out.push(S(k.slabOf(strip, 0, 0.6, P, 3), { tone: "lo", crease: "none" }));
  const ticks = k.topTicks(strip.x + 4, strip.x + strip.w - 4, 4, 5, strip.y + 0.8, 0.6, [2, 3.6], P);
  out.push(L(ticks.minor, { tone: "lo" }), L(ticks.major, { tone: "mid" }));
  out.push(D([at([strip.x + 2, strip.y + 3.5, 0.6]), at([strip.x + strip.w - 2, strip.y + 3.5, 0.6])], { size: 0.45 }));
  // label plate at the front, three rule lines for printed text
  const label = { x: -24, y: 98, w: 44, d: 16, r: 1.2 };
  out.push(S(k.slabOf(label, 0, 0.8, P, 4), { tone: "hi", crease: "lo" }));
  out.push(L(k.planOutline(k.insetPlan(label, 1.6), 0.8, P, 4), { tone: "faint" }));
  [[5, 4, 30], [5, 8, 22], [5, 12, 26]].forEach(([dx, dy, len]) => out.push(L(k.lineOnTop([label.x + dx, label.y + dy], [label.x + dx + len, label.y + dy], 0.8, P), { tone: "lo", free: true })));
  out.push(D([at([label.x + 40, label.y + 4, 0.8]), at([label.x + 40, label.y + 12, 0.8])], { size: 0.45 }));
  put("stand.plate", [0, 0, -PLATE_H / 2], out.join(""), shapes, { bias: -1000 });
}

// ---------- the plenum, its fan and dampers ----------
function fanSpokes(angle) {
  const [fx, fy] = FAN;
  return Array.from({ length: 5 }, (_, i) => { const a = angle + (i / 5) * Math.PI * 2; return k.lineOnTop([fx + Math.cos(a) * 3.4, fy + Math.sin(a) * 3.4], [fx + Math.cos(a) * (FAN_R - 1.6), fy + Math.sin(a) * (FAN_R - 1.6)], PLENUM_H + 6.4, P); }).join("");
}
function leverAt(dx, dy, open) {
  // open 1: the lever lies along the branch (+x), the damper open; 0: across it, shut
  const a = (1 - open) * Math.PI / 2;
  return k.lineOnTop([dx, dy], [dx + Math.cos(a) * 9, dy + Math.sin(a) * 9], PLENUM_H + 2.4, P);
}
{
  const out = [S(k.slabOf(PLENUM, 0, PLENUM_H, P, 3, 0.8), { tone: "mid", inner: L(k.sideSeam(PLENUM, PLENUM_H / 2, P, 3), { tone: "faint" }) })];
  out.push(L(k.planOutline(k.insetPlan(PLENUM, 3), PLENUM_H, P, 3), { tone: "faint" }));
  out.push(D(k.corners(PLENUM, 3.5).map(([x, y]) => at([x, y, PLENUM_H])), { size: 0.45 }));
  put("plenum", [PLENUM.x + PLENUM.w / 2, PLENUM.y + PLENUM.d / 2, PLENUM_H / 2], out.join(""), [rec(A.slab(PLENUM, 0, PLENUM_H, { name: "plenum.box" }, 3))]);
  const [fx, fy] = FAN;
  const fan = [S(k.cylinder(fx, fy, FAN_R + 1.5, PLENUM_H, 1.4, P, 56), { tone: "lo" }), S(k.cylinder(fx, fy, FAN_R, PLENUM_H + 1.4, 5, P, 56, 0.6), { tone: "mid", inner: L(k.sideArc(fx, fy, FAN_R, PLENUM_H + 3.6, P, 32), { tone: "faint" }) })];
  fan.push(L(k.ring(fx, fy, FAN_R - 1.6, PLENUM_H + 6.4, P, 56), { tone: "lo" }));
  fan.push(`<g data-part="fan-blades">${L(fanSpokes(0), { tone: "mid" })}</g>`);
  fan.push(S(k.cylinder(fx, fy, 3.4, PLENUM_H + 6.4, 1.6, P, 24), { tone: "hi" }));
  fan.push(D(Array.from({ length: 6 }, (_, i) => { const a = (i / 6) * Math.PI * 2; return at([fx + Math.cos(a) * (FAN_R + 0.8), fy + Math.sin(a) * (FAN_R + 0.8), PLENUM_H + 1.4]); }), { size: 0.4 }));
  put("fan", [fx, fy, PLENUM_H + 3], `<g data-part="fan">${fan.join("")}</g>`, [rec(A.cylinder(fx, fy, FAN_R + 1.5, PLENUM_H, 1.4, { name: "fan.flange" })), rec(A.cylinder(fx, fy, FAN_R, PLENUM_H + 1.4, 5, { name: "fan.drum" })), rec(A.cylinder(fx, fy, 3.4, PLENUM_H + 6.4, 1.6, { name: "fan.hub" }))]);
  for (const [id, [dx, dy]] of Object.entries(DAMPERS)) {
    const plate = { x: dx - 6, y: dy - 8, w: 12, d: 16, r: 1.5 };
    const d = [S(k.slabOf(plate, PLENUM_H, 1, P, 3, 0.3), { tone: "mid" })];
    d.push(L(k.planOutline(k.insetPlan(plate, 1.2), PLENUM_H + 1, P, 3), { tone: "faint" }));
    d.push(D([at([dx + 4, dy - 5, PLENUM_H + 1]), at([dx - 4, dy + 5, PLENUM_H + 1])], { size: 0.5, tone: "mid" }));
    d.push(`<g data-part="damper-${id}"><path class="iso-line" data-tone="hi" data-free="end" style="stroke-width:1.8" d="${leverAt(dx, dy, id === "square" ? 1 : 0)}"/></g>`);
    d.push(S(k.cylinder(dx, dy, 1.6, PLENUM_H + 1, 1.4, P, 16), { tone: "hi" }));
    put(`damper.${id}`, [dx, dy, PLENUM_H + 1], d.join(""), [rec(A.slab(plate, PLENUM_H, 1, { name: `damper.${id}.plate` }, 3)), rec(A.cylinder(dx, dy, 1.6, PLENUM_H + 1, 1.4, { name: `damper.${id}.pivot` }))]);
  }
}

// ---------- the square duct elbow, the vanes and the guide posts (one assembly, drawn in its own order) ----------
const duct = [], ductShapes = [];
const DS = (shape) => { ductShapes.push(rec(shape)); return shape; };
const wallSvg = (plan, h = H) => S(k.slabOf(plan, FZ, h, P, 2, 0.4), { tone: "hi", crease: "lo", inner: h < H ? L(k.sideSeam(plan, FZ + h - 1.2, P, 2), { tone: "faint" }) : "" });
const postSvg = ([x, y]) => S(k.cylinder(x, y, 4.4, 0, 2, P, 24), { tone: "lo" }) + S(k.cylinder(x, y, POST_R, 2, POST_TOP - 2, P, 24), { tone: "mid", crease: "none", inner: L([24, 48, 72].map((z) => k.sideArc(x, y, POST_R, z, P, 12)).join(""), { tone: "faint" }) }) + S(k.cylinder(x, y, 3.4, POST_TOP, 2, P, 24, 0.3), { tone: "mid" });
const postShapes = ([x, y], id) => [A.cylinder(x, y, 4.4, 0, 2, { name: `post.${id}.foot` }), A.cylinder(x, y, POST_R, 2, POST_TOP - 2, { name: `post.${id}` }), A.cylinder(x, y, 3.4, POST_TOP, 2, { name: `post.${id}.cap` })];
// saddles under the floor
for (const plan of [{ x: -94, y: YC - T - 3, w: 6, d: W + 2 * T + 6, r: 1 }, { x: -24, y: YC - T - 3, w: 6, d: W + 2 * T + 6, r: 1 }, { x: XC - T - 3, y: 53, w: W + 2 * T + 6, d: 6, r: 1 }]) {
  duct.push(S(k.slabOf(plan, 0, FZ - 2, P, 2, 0.4), { tone: "mid" }));
  DS(A.slab(plan, 0, FZ - 2, { name: "duct.saddle" }, 2));
}
duct.push(S(k.extrude(FLOOR_RING, FZ - 2, 2, P, { convex: false }), { tone: "mid" }));
DS(A.extruded(FLOOR_RING, FZ - 2, 2, { name: "duct.floor" }));
// the inlet flange on the plenum face: a U frame, its near bar cut down with the near wall
const IN_FL = [{ x: XI - 4, y: YC - T - 4, w: 4, d: 4, r: 0.6, z: FZ - 6, h: H + 10 }, { x: XI - 4, y: YC + W + T, w: 4, d: 4, r: 0.6, z: FZ - 6, h: CUT + 6 }, { x: XI - 4, y: YC - T, w: 4, d: W + 2 * T, r: 0.4, z: FZ - 6, h: 4 }];
for (const f of IN_FL) { duct.push(S(k.slabOf(f, f.z, f.h, P, 2, 0.3), { tone: "mid" })); DS(A.slab(f, f.z, f.h, { name: "duct.flange.in" }, 2)); }
duct.push(D([...[FZ - 2, FZ + 6, FZ + 14, FZ + 21].map((z) => at([XI, YC - T - 2, z])), ...[FZ - 2, FZ + 4].map((z) => at([XI, YC + W + T + 2, z]))], { size: 0.45 }));
// far walls
duct.push(wallSvg(WALLS.far)); DS(A.slab(WALLS.far, FZ, H, { name: "duct.wall.far" }, 2));
duct.push(wallSvg(WALLS.inOut)); DS(A.slab(WALLS.inOut, FZ, H, { name: "duct.wall.in-out" }, 2));
// the outer guide post behind the far corner, and its block (the block moves with the cassette)
duct.push(postSvg(POST_OUT)); postShapes(POST_OUT, "out").forEach(DS);
duct.push(`<g data-move="cassette" data-part="block-out">${S(k.extrude(BLOCK_R, BLOCK_Z, BLOCK_H, P, { bevel: 0.4 }), { tone: "mid" })}</g>`);
DS(A.extruded(BLOCK_R, BLOCK_Z, BLOCK_H, { name: "cassette.block.out" }));
// the air: a pale tint on the floor and the flow lines
const tint = k.pathOf([[XI, YC], [XC + W, YC], [XC + W, YO], [XC, YO], [XC, YC + W], [XI, YC + W]].map(([x, y]) => at([x, y, FZ]))) + "Z";
duct.push(`<path data-part="air" class="dc-air" d="${tint}"/>`);
const flowPath = (pts, r) => k.pathOf(G.fillet(pts.map(([x, y]) => [x, y, FZ + 0.2]), r, 10).map(at));
const STREAMS = 5;
const ys = Array.from({ length: STREAMS }, (_, j) => YC + (W * (j + 0.5)) / STREAMS);
const plain = ys.map((y) => { const even = 2 - y; const squeezed = XC + W - (XC + W - even) * 0.5; return flowPath([[XI, y], [squeezed, y], [squeezed, 8], [even, 52], [even, YO]], 8); });
const vaned = ys.map((y) => { const x = 2 - y; return flowPath([[XI, y], [x, y], [x, YO]], 13); });
const stream = (d) => `<g class="dc-stream">${L(d, { tone: "lit" })}${L(d, { tone: "lit", flow: true })}</g>`;
duct.push(`<g data-part="flow-plain">${plain.map(stream).join("")}</g>`);
const EDDY = [[28.5, 8, 7.6, 18], [28.5, 6.5, 5, 12], [28.5, 5, 2.4, 6]];
const eddyPath = ([cx, cy, a, b]) => k.onTop(Array.from({ length: 40 }, (_, i) => { const t = (i / 40) * Math.PI * 2; return [cx + a * Math.cos(t), cy + b * Math.sin(t)]; }), FZ + 0.2, P, true);
duct.push(`<g data-part="eddy">${EDDY.map((e) => stream(eddyPath(e))).join("")}</g>`);
duct.push(`<g data-part="flow-vanes" style="opacity:0">${vaned.map(stream).join("")}</g>`);
// the vanes, masked by the near curbs (they sit behind them); the cassette moves them up and down
const maskD = [WALLS.inIn, WALLS.right].map((plan) => k.slabOf(plan, FZ, CUT, P, 2).fill).join(" ");
const vaneSvg = VANES.map(({ c }) => S(k.extrude(vaneRing(c), FZ, H, P, { convex: false }), { tone: "hi", crease: "lo", lit: true })).join("");
VANES.forEach(({ c }, i) => DS(A.extruded(vaneRing(c), FZ, H, { name: `cassette.vane#${i + 1}` })));
duct.push(`<mask id="dc-vmask" maskUnits="userSpaceOnUse" x="${-WIDTH}" y="${-HEIGHT}" width="${WIDTH * 3}" height="${HEIGHT * 3}"><rect x="${-WIDTH}" y="${-HEIGHT}" width="${WIDTH * 3}" height="${HEIGHT * 3}" fill="#fff"/><path d="${maskD}" fill="#000"/></mask>`);
duct.push(`<g mask="url(#dc-vmask)"><g data-move="cassette" data-part="vanes">${vaneSvg}</g></g>`);
// near curbs, the inner post, the outlet flange, the taps
duct.push(wallSvg(WALLS.inIn, CUT)); DS(A.slab(WALLS.inIn, FZ, CUT, { name: "duct.wall.in-in" }, 2));
duct.push(wallSvg(WALLS.right, CUT)); DS(A.slab(WALLS.right, FZ, CUT, { name: "duct.wall.right" }, 2));
duct.push(postSvg(POST_IN)); postShapes(POST_IN, "in").forEach(DS);
const OUT_FL = [{ x: XC - T - 4, y: YO, w: 4, d: 4, r: 0.6, z: FZ - 6, h: H + 10 }, { x: XC + W + T, y: YO, w: 4, d: 4, r: 0.6, z: FZ - 6, h: CUT + 6 }, { x: XC - T, y: YO, w: W + 2 * T, d: 4, r: 0.4, z: FZ - 6, h: 4 }];
for (const f of OUT_FL) { duct.push(S(k.slabOf(f, f.z, f.h, P, 2, 0.3), { tone: "mid" })); DS(A.slab(f, f.z, f.h, { name: "duct.flange.out" }, 2)); }
duct.push(D([...[FZ - 2, FZ + 6, FZ + 14, FZ + 21].map((z) => at([XC - T - 2, YO + 4, z])), ...[FZ - 2, FZ + 4].map((z) => at([XC + W + T + 2, YO + 4, z]))], { size: 0.45 }));
for (const id of ["sqA", "sqB"]) {
  const [x, y, z] = TAPS[id];
  duct.push(S(k.cylinder(x, y, 1.3, z, 2, P, 16), { tone: "mid" }));
  DS(A.cylinder(x, y, 1.3, z, 2, { name: `duct.tap.${id}` }));
}
// the cassette bar with a lifting knob, then the inner block, on top
duct.push(`<g data-move="cassette" data-part="cassette-beam">${S(k.extrude(BEAM_RING, BEAM_Z, BEAM_H, P, { bevel: 0.4 }), { tone: "mid" })}${D([0.2, 0.35, 0.65, 0.8].map((f) => { const p = DIAG(f); return at([p[0], p[1], BEAM_Z + BEAM_H]); }), { size: 0.45 })}${S(k.cylinder(MID[0], MID[1], 2.6, BEAM_Z + BEAM_H, 3, P, 20), { tone: "mid" })}${L(k.knurl(MID[0], MID[1], 2.6, BEAM_Z + BEAM_H, BEAM_Z + BEAM_H + 3, 16, P), { tone: "lo" })}${S(k.extrude(BLOCK_L, BLOCK_Z, BLOCK_H, P, { bevel: 0.4 }), { tone: "mid" })}</g>`);
DS(A.extruded(BEAM_RING, BEAM_Z, BEAM_H, { name: "cassette.beam" })); DS(A.cylinder(MID[0], MID[1], 2.6, BEAM_Z + BEAM_H, 3, { name: "cassette.knob" }));
DS(A.extruded(BLOCK_L, BLOCK_Z, BLOCK_H, { name: "cassette.block.in" }));
put("duct", [XC, YC, FZ], `<g data-part="duct">${duct.join("")}</g>`, ductShapes);

// ---------- the round elbow ----------
{
  const total = G.pathLength(ROUND_ROUTE);
  const gaps = [[0, FL_T], [total - FL_T, total]];
  R.route("round", ROUND_ROUTE, RR, { gaps, piece: "bench", touch: ["round.saddle"] });
  tubePieces(ROUND_ROUTE, RR, P, { maxLength: 24, spacing: 2, gaps }).forEach((piece, index) =>
    put(`round:${index}`, piece.mid, `<g data-part="round">${tubeSvg(piece, { tone: "hi" })}</g>`, [A.tube(piece.points, piece.radii, { name: `round:${index}` })], { route: "round", chunk: index }),
  );
  [0, 1].forEach((end) => {
    const p = end ? ROUND_ROUTE[ROUND_ROUTE.length - 1] : ROUND_ROUTE[0];
    const t = G.tangentAlong(ROUND_ROUTE, end ? total : 0);
    const F = G.frameAlong(p, t);
    const [s0, s1] = end ? [-FL_T, 0] : [0, FL_T];
    const face = end ? s0 : s1;
    const dots = D(G.dotsOf(F, face, FL_R - 1.8, 8, P, { all: true }), { size: 0.45 });
    put(`round.flange${end}`, G.add3(p, G.mul3(t, (s0 + s1) / 2)), `<g data-part="round">${S(G.disc(s0, s1, FL_R, F, P, { bevel: 0.3 }), { tone: "mid" })}${dots}</g>`, [rec(A.disc(F, s0, s1, FL_R, { name: `round.flange${end}`, owner: "round" }))], { bias: 0.1 });
  });
  for (const id of ["rdA", "rdB"]) {
    const [x, y, z] = TAPS[id];
    put(`round.tap.${id}`, [x, y, z + 1], S(k.cylinder(x, y, 1.3, z - 0.2, 2.2, P, 16), { tone: "mid" }), [rec(A.cylinder(x, y, 1.3, z - 0.2, 2.2, { name: `round.tap.${id}`, owner: "round" }))], { bias: 0.2 });
  }
  for (const plan of [{ x: -100, y: RY - 9, w: 6, d: 18, r: 1 }, { x: RX - 9, y: 98, w: 18, d: 6, r: 1 }]) {
    put("round.saddle", [plan.x + plan.w / 2, plan.y + plan.d / 2, 5], S(k.slabOf(plan, 0, RZ - RR, P, 2, 0.4), { tone: "mid" }), [rec(A.slab(plan, 0, RZ - RR, { name: "round.saddle" }, 2))]);
  }
  const box = [S(k.slabOf(BOX, 0, BOX_H, P, 3, 0.6), { tone: "mid", inner: L(k.sideSeam(BOX, BOX_H - 6, P, 3), { tone: "faint" }) })];
  box.push(L(k.planOutline(k.insetPlan(BOX, 2), BOX_H, P, 3), { tone: "faint" }));
  put("round.box", [BOX.x + BOX.w / 2, BOX.y + BOX.d / 2, BOX_H / 2], box.join(""), [rec(A.slab(BOX, 0, BOX_H, { name: "round.box" }, 3))]);
}

// ---------- the gauges ----------
const needleAt = (id, value) => {
  const g = GAUGES[id];
  const a = SWEEP_FROM + SWEEP * (value / MODEL.scale);
  const [x, y] = g.at;
  return lineOnTop([x - Math.sin(a) * g.r * 0.22, y + Math.cos(a) * g.r * 0.22], [x + Math.sin(a) * g.r * 0.72, y - Math.cos(a) * g.r * 0.72], g.z + g.h + 0.2, P);
};
const lineOnTop = k.lineOnTop;
function gaugeSvg(id, baseTop, shapes) {
  const g = GAUGES[id];
  const [x, y] = g.at, top = g.z + g.h;
  const out = [S(k.cylinder(x, y, 2.2, baseTop, g.z - baseTop, P, 20), { tone: "mid", crease: "none" })];
  shapes.push(rec(A.cylinder(x, y, 2.2, baseTop, g.z - baseTop, { name: `gauge.${id}.post` })));
  out.push(S(k.cylinder(x, y, g.r, g.z, g.h, P, 64, 0.8), { tone: "hi", crease: "lo" }));
  shapes.push(rec(A.cylinder(x, y, g.r, g.z, g.h, { name: `gauge.${id}.dial` })));
  out.push(L(k.knurl(x, y, g.r, top - 2.4, top, 64, P, 0.3), { tone: "lo" }), L(k.sideArc(x, y, g.r, top - 2.4, P, 40), { tone: "faint" }));
  out.push(L(k.ring(x, y, g.r - 1.6, top, P, 64), { tone: "lo" }));
  const ticks = k.radialTicks(x, y, g.r - 2, 50, 5, top, [g.r * 0.09, g.r * 0.18], P, SWEEP_FROM, SWEEP * (51 / 50));
  out.push(L(ticks.minor, { tone: "lo" }), L(ticks.major, { tone: "mid" }));
  out.push(k.faceTextSvg(k.topMatrix([x, y + g.r * 0.48], top, P, "x"), "minh họa", { size: g.r * 0.15, tone: "lo", anchor: "middle" }));
  out.push(`<path data-part="needle-${id}" class="iso-line" data-tone="lit" data-free="start" style="stroke-width:1.2" d="${needleAt(id, id === "square" ? MODEL.loss.square : 0)}"/>`);
  out.push(L(k.ring(x, y, 1.3, top + 0.2, P, 16), { tone: "mid" }));
  return out.join("");
}
{
  const g = [S(k.slabOf(GBASE, 0, GBASE_H, P, 3, 0.6), { tone: "mid" })];
  g.push(L(k.planOutline(k.insetPlan(GBASE, 2), GBASE_H, P, 3), { tone: "faint" }));
  g.push(D(k.corners(GBASE, 2.6).map(([px, py]) => at([px, py, GBASE_H])), { size: 0.45 }));
  const shapes = [rec(A.slab(GBASE, 0, GBASE_H, { name: "gauge.square.base" }, 3))];
  for (const id of ["sqA", "sqB"]) { const [px, py, pz] = PORTS[id]; g.push(S(k.cylinder(px, py, 1.4, pz, 2, P, 16), { tone: "mid" })); shapes.push(rec(A.cylinder(px, py, 1.4, pz, 2, { name: `gauge.port.${id}` }))); }
  g.push(gaugeSvg("square", GBASE_H, shapes));
  put("gauge.square", [GAUGES.square.at[0], GAUGES.square.at[1], 20], `<g data-part="gauge-square">${g.join("")}</g>`, shapes);
}
{
  const shapes = [];
  const g = [];
  for (const id of ["rdA", "rdB"]) { const [px, py, pz] = PORTS[id]; g.push(S(k.cylinder(px, py, 1.4, pz, 2, P, 16), { tone: "mid" })); shapes.push(rec(A.cylinder(px, py, 1.4, pz, 2, { name: `gauge.port.${id}` }))); }
  g.push(gaugeSvg("round", BOX_H, shapes));
  put("gauge.round", [GAUGES.round.at[0], GAUGES.round.at[1], BOX_H + 6], `<g data-part="gauge-round">${g.join("")}</g>`, shapes, { bias: 1 });
}

A.settle(R, P);
R.items.sort((a, b) => a.key - b.key);
A.auditOrExit(R, P, { argv: process.argv });

// sense hoses: each from a tap to a port, a sagging curve with a terminal dot at each end
const hose = (from, to, ctrl) => {
  const pts = Array.from({ length: 29 }, (_, i) => { const t = i / 28, u = 1 - t; return [0, 1, 2].map((c) => u * u * from[c] + 2 * u * t * ctrl[c] + t * t * to[c]); });
  return `<g class="iso-wire" data-tone="lo">${L(k.pathOf(pts.map(at)), { tone: "lo" })}${[from, to].map((p) => { const [sx, sy] = at(p); return `<circle class="iso-wire-end" cx="${sx.toFixed(1)}" cy="${sy.toFixed(1)}" r="0.9"/>`; }).join("")}</g>`;
};
const tapTop = (id) => { const [x, y, z] = TAPS[id]; return [x, y, z + 2]; };
const portTop = (id) => { const [x, y, z] = PORTS[id]; return [x, y, z + 2]; };
// the hoses run behind the gauges' dials and posts: masked by their outlines
const gaugeMask = (id, baseTop) => { const g = GAUGES[id]; const [x, y] = g.at; const d = k.cylinder(x, y, g.r, g.z, g.h, P, 64).fill + " " + k.cylinder(x, y, 2.2, baseTop, g.z - baseTop, P, 20).fill; return `<mask id="dc-hmask-${id}" maskUnits="userSpaceOnUse" x="${-WIDTH}" y="${-HEIGHT}" width="${WIDTH * 3}" height="${HEIGHT * 3}"><rect x="${-WIDTH}" y="${-HEIGHT}" width="${WIDTH * 3}" height="${HEIGHT * 3}" fill="#fff"/><path d="${d}" fill="#000"/></mask>`; };
const hoses = [
  gaugeMask("square", GBASE_H), gaugeMask("round", BOX_H),
  `<g data-part="hose-square" mask="url(#dc-hmask-square)">${hose(tapTop("sqA"), portTop("sqA"), [-34, -6, 26])}${hose(tapTop("sqB"), portTop("sqB"), [4, 18, 36])}</g>`,
  `<g data-part="hose-round" mask="url(#dc-hmask-round)">${hose(tapTop("rdA"), portTop("rdA"), [-104, 108, 40])}${hose(tapTop("rdB"), portTop("rdB"), [-42, 100, 46])}</g>`,
];

const css = `<style>
.iso{--dc-air:#64C8DC;--mx-mono:Arial,Helvetica,sans-serif}
.iso[data-theme="light"]{--mx-lit:#005082;--mx-page:#EBF5FA;--mx-card:#ffffff;--mx-paper:#ffffff;--mx-strong:#1b1b1d;
  --mx-hi:#0d1a26;--mx-mid:#3c4a57;--mx-lo:#5d6b78;--mx-faint:#9aa6b1;--mx-weight:1px;--mx-dot:#1d2a36;
  --mx-shade-0:#b4c6d3;--mx-shade-1:#c8d7e2;--mx-shade-2:#d9e4ec;--mx-shade-3:#e8eff4;--mx-lit-shade:#d2e1ec}
.iso,.iso-page{font-family:Arial,Helvetica,sans-serif}
.dc-air{fill:var(--dc-air);opacity:.34;stroke:none}
.dc-stream>.iso-line:not([data-flow]){opacity:.4}
.dc-stream>.iso-line[data-flow]{stroke-width:1.6;stroke-dasharray:4 4}
</style>`;

const svg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  label: "Bàn thử cút ống gió: một hộp quạt cấp gió cho hai nhánh. Nhánh sau là cút ống gió vuông mở nắp, có hộp cánh hướng dòng trượt xuống theo hai cột dẫn; nhánh trước là cút tròn. Mỗi nhánh có van và đồng hồ đọc tổn thất áp minh họa.",
  body: [...R.items.map((item) => item.svg), ...hoses],
});

const live = `
const P = ${JSON.stringify(P)};
const MODEL = ${JSON.stringify(MODEL)};
const FAN = ${JSON.stringify(FAN)}, FAN_R = ${FAN_R}, PLENUM_H = ${PLENUM_H}, LIFT = ${LIFT};
const DAMPERS = ${JSON.stringify(DAMPERS)};
const GAUGES = ${JSON.stringify(GAUGES)}, SWEEP = ${SWEEP}, SWEEP_FROM = ${SWEEP_FROM};
const fanSpokes = ${fanSpokes.toString().replace(/k\./g, "")};
const leverAt = ${leverAt.toString().replace(/k\./g, "")};
const needleAt = ${needleAt.toString()};
const stage = document.querySelector(".iso-stage");
const svgEl = stage.querySelector("svg");
const q = (s) => svgEl.querySelector(s);
const moving = [...svgEl.querySelectorAll('[data-move="cassette"]')];
const blades = q('[data-part="fan-blades"] path');
const levers = { square: q('[data-part="damper-square"] path'), round: q('[data-part="damper-round"] path') };
const needles = { square: q('[data-part="needle-square"]'), round: q('[data-part="needle-round"]') };
const fPlain = q('[data-part="flow-plain"]'), fEddy = q('[data-part="eddy"]'), fVanes = q('[data-part="flow-vanes"]'), fAir = q('[data-part="air"]');
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const ST = { vanes: 0, branch: "square" };
const now = { lift: LIFT, rate: 0, sq: 1, rd: 0, fan: 0, g: { square: { v: MODEL.loss.square, r: 0 }, round: { v: 0, r: 0 } } };
let frame = 0, last = 0, clock = 0, touring = !still.matches, visible = false, idleTimer = 0;
const TOUR = [{ vanes: 0, branch: "square" }, { vanes: 1, branch: "square" }, { vanes: 1, branch: "round" }];
const lossOf = () => (ST.branch === "round" ? MODEL.loss.round : ST.vanes ? MODEL.loss.vanes : MODEL.loss.square);
const follow = (v, to, dt, s) => (still.matches ? to : v + (to - v) * (1 - Math.exp(-dt / s)));
function draw() {
  const lift = translateAlong(P, [0, 0, now.lift]);
  for (const el of moving) el.setAttribute("transform", lift);
  blades.setAttribute("d", fanSpokes(now.fan));
  levers.square.setAttribute("d", leverAt(DAMPERS.square[0], DAMPERS.square[1], now.sq));
  levers.round.setAttribute("d", leverAt(DAMPERS.round[0], DAMPERS.round[1], now.rd));
  needles.square.setAttribute("d", needleAt("square", now.g.square.v));
  needles.round.setAttribute("d", needleAt("round", now.g.round.v));
  // the air in the square branch: on while its damper is open; the plain pattern (with its eddy) until the vanes are down
  const down = 1 - Math.min(1, Math.max(0, now.lift / 16));
  fPlain.style.opacity = (now.sq * (1 - down)).toFixed(3);
  fEddy.style.opacity = (now.sq * (1 - down)).toFixed(3);
  fVanes.style.opacity = (now.sq * down).toFixed(3);
  fAir.style.opacity = (0.16 * now.sq).toFixed(3);
  const name = ST.branch === "round" ? "cút tròn" : ST.vanes ? "cút vuông có cánh" : "cút vuông chưa có cánh";
  const text = name + " · tổn thất áp (minh họa): " + lossOf() + " / " + MODEL.scale;
  if (readout.textContent !== text) readout.textContent = text;
}
function tick(t) {
  const dt = last ? Math.min((t - last) / 1000, 1 / 30) : 1 / 60;
  last = t;
  if (touring) { clock += dt; Object.assign(ST, TOUR[Math.floor(clock / 3.2) % TOUR.length]); }
  const liftTo = ST.vanes ? 0 : LIFT;
  const want = { square: ST.branch === "square" ? (ST.vanes ? MODEL.loss.vanes : MODEL.loss.square) : 0, round: ST.branch === "round" ? MODEL.loss.round : 0 };
  if (still.matches) { now.lift = liftTo; now.g.square.v = want.square; now.g.round.v = want.round; }
  else for (let i = 0; i < 4; i++) {
    now.rate += ((liftTo - now.lift) * 30 - now.rate * 2 * Math.sqrt(30)) * dt / 4; now.lift += now.rate * dt / 4;
    for (const id of ["square", "round"]) { const g = now.g[id]; g.r += ((want[id] - g.v) * 50 - g.r * 2 * 0.75 * Math.sqrt(50)) * dt / 4; g.v += g.r * dt / 4; }
  }
  now.sq = follow(now.sq, ST.branch === "square" ? 1 : 0, dt, 0.35);
  now.rd = follow(now.rd, ST.branch === "round" ? 1 : 0, dt, 0.35);
  if (!still.matches) now.fan += dt * 5.5;
  draw();
  frame = visible ? requestAnimationFrame(tick) : 0;
}
const run = () => { if (!frame && visible) { last = 0; frame = requestAnimationFrame(tick); } };
const steer = (next) => { touring = false; Object.assign(ST, next); clearTimeout(idleTimer); idleTimer = setTimeout(() => { touring = !still.matches; clock = 0; run(); }, 5000); run(); };
new IntersectionObserver((entries) => { visible = entries[entries.length - 1].isIntersecting; if (visible) run(); else { cancelAnimationFrame(frame); frame = 0; } }, { rootMargin: "120px 0px" }).observe(stage);
stage.addEventListener("keydown", (e) => { if (e.key === "ArrowDown") steer({ vanes: 1 }); if (e.key === "ArrowUp") steer({ vanes: 0 }); if (e.key === "ArrowLeft") steer({ branch: "round" }); if (e.key === "ArrowRight") steer({ branch: "square" }); });
stage.addEventListener("pointerdown", () => { const i = (TOUR.findIndex((s) => s.vanes === ST.vanes && s.branch === ST.branch) + 1) % TOUR.length; steer(TOUR[i]); });
draw();
`;

const body = css + k.plateHtml({
  fig: "Hình 1",
  title: "Bàn thử cút ống gió",
  hint: "Bấm để đổi: chưa cánh, có cánh, cút tròn",
  readout: `cút vuông chưa có cánh · tổn thất áp (minh họa): ${MODEL.loss.square} / ${MODEL.scale}`,
  keys: [{ mark: "lit", label: "Dòng gió" }, { mark: "raised", label: "Cánh hướng dòng" }, { mark: "flat", label: "Đồng hồ: số minh họa, không phải số đo" }],
  caption: "Bản thử – nội dung chờ kiểm. Gió đổi hướng gắt ở cút vuông thì tách khỏi góc trong và cuộn xoáy; cánh hướng dòng chia dòng thành các rãnh nhỏ để gió rẽ êm. Số trên đồng hồ là số minh họa của mô hình.",
  body: `<div class="iso-stage" tabindex="0" role="button" aria-label="Bàn thử cút ống gió: bấm để đổi kiểu cút">${svg}</div>`,
});
const name = theme === "light" ? "figure-light.html" : "figure.html";
return [[name, k.pageHtml({ title: "Bàn thử cút ống gió", theme, body, script: kitScript() + live })]];
}
