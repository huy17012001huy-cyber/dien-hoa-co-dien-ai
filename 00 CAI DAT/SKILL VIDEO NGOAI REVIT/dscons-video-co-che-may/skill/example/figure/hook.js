// The video's handle on the elbow bench, run inside the live script's scope (render mode only), after it.
window.MX_FIGURE = {
  model: MODEL,
  states: {
    vanes: "true: the vane cassette down in the square elbow's corner; false: lifted clear",
    branch: "\"square\": the square branch's damper open (air shows in it); \"round\": the round branch's damper open",
    tour: "true: the figure's own tour (no vanes, vanes, round)",
  },
  set(want) {
    clearTimeout(idleTimer);
    touring = Boolean(want.tour);
    if ("vanes" in want) ST.vanes = want.vanes ? 1 : 0;
    if ("branch" in want) ST.branch = want.branch === "round" ? "round" : "square";
    run();
  },
  sounds(before, after) {
    const out = [];
    if ("vanes" in after && Boolean(after.vanes) !== Boolean(before.vanes)) out.push(after.vanes ? "thock" : "slide");
    if ("branch" in after && after.branch !== (before.branch ?? "square")) out.push("click");
    return out;
  },
};
// viewBox points the story's camera aims at (reelcrew render video/index.html --data MX_POINTS)
window.MX_POINTS = Object.fromEntries(Object.entries({ vanesIn: [42, -40, 19], eddy: [28.5, 8, 10], inner: [20, -18, 10], corner: [42, -40, 10], bend: [-62, 72, 20], gaugeSquare: [-18, 18, 46], gaugeRound: [-50, 115, 57], fan: [-134, 22, 54] }).map(([k, p]) => [k, iso(p, P).map(Math.round)]));
