// "Gió": an original presenter robot of DSCons, first made for demo D8 (made up for DSCons, not from any picture, not a known character,
// not a real person). A round white head with a dark screen visor, a light-blue hard hat with a brim, a white torso with
// a DSCons-blue vest panel and a glowing drop on the chest, jointed arms with blue mitten hands, blue legs with white
// shoes, and a small "outdoor unit" backpack with a fan grille for the side and back views.
window.CHARACTER = {
  name: 'Gió',
  compare: { expr: 'happy' },
  parts: [
    { id: 'torso', role: 'body', shape: 'roundedBox', size: [0.62, 0.56, 0.44], radius: 0.13, color: 'body' },
    { id: 'vest', parent: 'torso', shape: 'roundedBox', size: [0.5, 0.4, 0.05], radius: 0.06, at: [0, -0.01, 0.215], color: 'trim' },
    { id: 'chest', parent: 'vest', shape: 'extrude', path: 'drop', size: [0.13, 0.16, 0.02], at: [0, 0.03, 0.03], color: 'glow', finish: 'glow', glow: 0.5 },
    { id: 'belt', parent: 'torso', shape: 'roundedBox', size: [0.64, 0.07, 0.46], radius: 0.03, at: [0, -0.2, 0], color: 'part' },
    { id: 'pack', parent: 'torso', shape: 'roundedBox', size: [0.5, 0.44, 0.2], radius: 0.06, at: [0, 0.02, -0.3], color: 'body' },
    { id: 'fan', parent: 'pack', shape: 'cylinder', size: [0.3, 0.03, 0.3], at: [0, 0.02, -0.105], rotate: [90, 0, 0], color: 'part' },
    { id: 'grille', parent: 'pack', shape: 'torus', size: [0.32, 0.32, 0.03], at: [0, 0.02, -0.115], color: 'trim' },
    { id: 'neck', parent: 'torso', shape: 'cylinder', size: [0.2, 0.1, 0.2], at: [0, 0.31, 0], color: 'part' },
    { id: 'head', parent: 'torso', role: 'head', shape: 'sphere', size: [0.86, 0.74, 0.76], squareness: 0.2, at: [0, 0.66, 0], color: 'body',
      face: { kind: 'screen', eyes: 'smooth', cheeks: 'cheek', span: [90, 56], lift: 2, rim: { color: 'trim', width: 0.035 } } },
    { id: 'helmet', parent: 'head', role: 'accessory', shape: 'lathe', profile: [[0, 1], [0.35, 0.95], [0.7, 0.6], [0.92, 0.05], [1, -1]], size: [0.9, 0.36, 0.84], at: [0, 0.34, -0.01], color: 'hat' },
    { id: 'ridge', parent: 'helmet', shape: 'roundedBox', size: [0.1, 0.07, 0.74], radius: 0.03, at: [0, 0.15, 0], color: 'hat' },
    { id: 'brim', parent: 'helmet', shape: 'cylinder', size: [1.0, 0.04, 0.94], at: [0, -0.17, 0.04], color: 'hat' },
    { id: 'earpod', parent: 'head', shape: 'cylinder', size: [0.18, 0.08, 0.18], at: [0.43, 0, 0], rotate: [0, 0, 90], color: 'trim', mirror: 'x' },
    { id: 'arm', parent: 'torso', role: 'arm', shape: 'capsule', size: [0.13, 0.2, 0.13], at: [0.39, 0.11, 0], rotate: [0, 0, 12], bend: 15, color: 'body', mirror: 'x' },
    { id: 'shoulder', parent: 'arm', shape: 'sphere', size: 0.17, at: [0, 0.08, 0], color: 'trim' },
    { id: 'forearm', parent: 'arm', role: 'forearm', shape: 'capsule', size: [0.12, 0.2, 0.12], at: [0, -0.17, 0], color: 'body' },
    { id: 'hand', parent: 'forearm', role: 'hand', shape: 'sphere', size: [0.17, 0.16, 0.15], at: [0, -0.13, 0.01], color: 'trim' },
    { id: 'leg', parent: 'torso', role: 'leg', shape: 'capsule', size: [0.16, 0.24, 0.16], at: [0.15, -0.36, 0], color: 'trim', mirror: 'x' },
    { id: 'shoe', parent: 'leg', role: 'foot', shape: 'roundedBox', size: [0.22, 0.12, 0.32], radius: 0.06, at: [0, -0.14, 0.05], color: 'body' },
    { id: 'sole', parent: 'shoe', shape: 'roundedBox', size: [0.23, 0.035, 0.33], radius: 0.015, at: [0, -0.055, 0], color: 'part' },
  ],
  colors: {
    body: '#F4F9FC', trim: '#005082', part: '#1E2A33', hand: '#005082',
    eye: '#64C8DC', glow: '#64C8DC', hat: '#64C8DC', cheek: '#64C8DC',
  },
  colorways: { dark: { body: '#005082', trim: '#F4F9FC', hand: '#F4F9FC' } },
  mini: { top: 'antenna', color: '#F4F9FC' },
};
