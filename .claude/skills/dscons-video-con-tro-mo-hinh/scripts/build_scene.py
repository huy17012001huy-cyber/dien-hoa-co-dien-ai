"""Build the film's scene from a Revit-exported FBX (the MEP host with the ARC/STR links, 3D view).

Writes <out_dir>/ (the folder `scene/` inside the page folder):
  solid.bin     uint32 n | float32 xyz*n (metres, three.js Y-up, centred on the model) | uint16 element index*n  (triangles)
  edges.bin     the same layout for feature edges (angle > 25 degrees)
  elements.json one entry per element: g (system group), sys, src (host/ARC/STR), id (Revit ElementId), label, node,
                size_mm, c (centre), lo/hi (bounding box), tris. apply_filter_colours.py adds col (Revit colour) later.

The FBX has no view filters or System Type, so groups come from family/type names with scripts/rules.json.
Usage: python build_scene.py <model.fbx> <out_dir> [--rules rules.json]
Needs: Python 3.10+, numpy.
"""
import json
import os
import re
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fbx_model  # noqa: E402  (FBX node hierarchy -> world-space triangles per Revit element)
from fbx_model import load  # noqa: E402


def group_of(e, rules):
    if e['source'] == 'STR':
        return 'str'
    if e['source'] == 'ARC':
        return None if re.search(r'Ceiling', e['node']) else 'arc'
    if e['source'] in ('SKIP', 'LINK?'):                    # a link left out on purpose, or one nobody could name
        return None
    for pat, g in rules:
        if re.search(pat, e['node']):
            return g
    return 'other'


def label_of(node, labels, fcu_pattern):
    n = re.sub(r'\s*\[\d+\]\s*$', '', node)
    m = re.search(fcu_pattern, n)
    if m:
        return m.group(1)
    for pat, name in labels:
        if re.search(pat, n):
            return name
    return n[:28]


def feature_edges(v, t, deg=25.0):
    """Edges shared by one triangle, or by two triangles whose normals differ by more than deg degrees."""
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    fn = np.cross(b - a, c - a)
    ln = np.linalg.norm(fn, axis=1)
    keep = ln > 1e-12
    t, fn = t[keep], fn[keep] / ln[keep, None]
    if not len(t):
        return np.zeros((0, 2, 3))
    # weld vertices (FBX repeats them per face) so neighbouring faces share edge keys
    q = np.round(v / 0.5).astype(np.int64)  # 0.5 mm
    _, inv = np.unique(q, axis=0, return_inverse=True)
    inv = inv.ravel()
    tw = inv[t]
    e = np.concatenate([tw[:, [0, 1]], tw[:, [1, 2]], tw[:, [2, 0]]])
    fi = np.tile(np.arange(len(t)), 3)
    e.sort(axis=1)
    key = e[:, 0] * (inv.max() + 1) + e[:, 1]
    order = np.argsort(key, kind='stable')
    key, fi, e = key[order], fi[order], e[order]
    rep = np.zeros(inv.max() + 1, dtype=np.int64)
    rep[inv] = np.arange(len(v))
    out = []
    cosl = np.cos(np.radians(deg))
    starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    ends = np.r_[starts[1:], len(key)]
    for s, en in zip(starts, ends):
        if en - s == 1:
            out.append(e[s])
        elif en - s == 2 and np.dot(fn[fi[s]], fn[fi[s + 1]]) < cosl:
            out.append(e[s])
    if not out:
        return np.zeros((0, 2, 3))
    return v[rep[np.array(out)]]


def main(fbx, out_dir, rules_path):
    cfg = json.load(open(rules_path, encoding='utf8'))
    rules, labels, fcu = cfg['rules'], cfg['labels'], cfg.get('fcu_pattern', r'(FCU-\d+)')
    os.makedirs(out_dir, exist_ok=True)
    for kind, words in cfg.get('links', {}).items():
        fbx_model.LINKS[kind] = words
    _, elems = load(fbx)
    unknown = Counter(e['link_name'] for e in elems if e['source'] == 'LINK?')
    if unknown:
        print('WARNING linked models left out because their name says neither architecture nor structure:', dict(unknown))
        print('         add words of the name to "links" ("ARC", "STR" or "SKIP" to leave it out on purpose) in rules.json')
    keep = [(group_of(e, rules), e) for e in elems]
    keep = [(g, e) for g, e in keep if g]
    if not keep:
        sys.exit('No element left to draw: check the FBX (3D view of the MEP host with its links) and rules.json.')
    allv = np.concatenate([e['v'] for _, e in keep])
    centre = (allv.min(0) + allv.max(0)) / 2
    centre[2] = allv.min(0)[2]                              # floor of the model on y = 0
    to3 = lambda p: np.c_[p[:, 0], p[:, 2], -p[:, 1]] / 1000.0  # Revit mm Z-up -> metres Y-up

    by = {}                                                 # merge FBX nodes that belong to one element
    for g, e in keep:
        by.setdefault((e['source'], e.get('link'), e['element_id'], e['node']), (g, e['node'], []))[2].append(e)
    pos, ids, epos, eids, meta = [], [], [], [], []
    for idx, ((src, link_id, eid, node), (g, nm, parts)) in enumerate(by.items()):
        v = np.concatenate([p['v'] for p in parts])
        offs = np.cumsum([0] + [len(p['v']) for p in parts[:-1]])
        t = np.concatenate([p['t'] + o for p, o in zip(parts, offs)])
        vc = v - centre
        tri = vc[t].reshape(-1, 3)
        pos.append(to3(tri)); ids.append(np.full(len(tri), idx, np.uint16))
        fe = feature_edges(vc, t).reshape(-1, 3)
        epos.append(to3(fe)); eids.append(np.full(len(fe), idx, np.uint16))
        mn, mx = vc.min(0), vc.max(0)
        meta.append(dict(i=idx, g=g, sys=g, src=src, link_instance_id=link_id, id=eid, label=label_of(nm, labels, fcu), node=re.sub(r'\s*\[\d+\]\s*$', '', nm)[:60],
                         size_mm=[int(round(s)) for s in (mx - mn)],
                         c=[round(float(x), 3) for x in to3(((mn + mx) / 2)[None])[0]],
                         lo=[round(float(x), 3) for x in to3(mn[None])[0]], hi=[round(float(x), 3) for x in to3(mx[None])[0]],
                         tris=int(len(t))))
    if len(meta) >= 65535:
        sys.exit('More than 65535 elements: the element index is stored as uint16. Split the model or raise the limit in build_scene.py and common.js.')

    def dump(path, P, I):
        P = np.concatenate(P).astype(np.float32); I = np.concatenate(I).astype(np.uint16)
        with open(path, 'wb') as f:
            f.write(np.array([len(P)], np.uint32).tobytes()); f.write(P.tobytes()); f.write(I.tobytes())
        return len(P)

    nv = dump(os.path.join(out_dir, 'solid.bin'), pos, ids)
    ne = dump(os.path.join(out_dir, 'edges.bin'), epos, eids)
    json.dump(dict(centre_mm=centre.tolist(), elements=meta), open(os.path.join(out_dir, 'elements.json'), 'w', encoding='utf8'), ensure_ascii=False)
    print('elements', len(meta), dict(Counter(m['g'] for m in meta)))
    print('solid verts', nv, '| edge verts', ne)
    print('extent m', to3(allv.min(0)[None] - centre).round(1).tolist(), to3(allv.max(0)[None] - centre).round(1).tolist())
    print('Chapters in assets/page/config.js must use these system keys; a system with 0 elements shows nothing.')


if __name__ == '__main__':
    args = sys.argv[1:]
    rules = os.path.join(HERE, 'rules.json')
    if '--rules' in args:
        i = args.index('--rules'); rules = args[i + 1]; del args[i:i + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    main(args[0], args[1], rules)
