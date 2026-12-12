"""FBX (Revit export) -> world-space triangles per element, with no project configuration.

Applies the FBX node hierarchy (Lcl T/R/S, pivots, pre/post rotation, geometric transform) and converts feet to millimetres.
load(path) -> (fbx version, [ {node, element_id, source, v (Nx3 mm), t (Mx3 indices)} ]), where source is 'host' for the
model itself or 'ARC' / 'STR' / 'SKIP' / 'LINK?' for a linked model, decided by words in the link's name (LINKS below,
which build_scene.py overrides from rules.json). Needs numpy and fbx_parse.py.
"""
import unicodedata
import sys, os, re, json, struct, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from fbx_parse import parse, find

FT_TO_MM = 304.8

# words that make a linked model architecture or structure (compared word by word, ignoring case and accents; a number
# glued after the word is allowed: STR01). 'SKIP' words are checked first and leave the link out on purpose.
LINKS = {'ARC': ['ARC', 'ARCH', 'ARCHI', 'ARCHITECTURE', 'KT', 'KIENTRUC', 'KIEN TRUC'],
         'STR': ['STR', 'STRUCT', 'STRUCTURE', 'KC', 'KETCAU', 'KET CAU'], 'SKIP': []}


def _words(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.findall(r'[^\W_]+', s)


def link_kind(name):
    toks = _words(name)
    for kind in ('SKIP', 'ARC', 'STR'):
        for w in LINKS.get(kind, []):
            ws = _words(w)
            if any(toks[i:i + len(ws)] == ws or (len(ws) == 1 and toks[i].startswith(ws[0]) and toks[i][len(ws[0]):].isdigit())
                   for i in range(len(toks))):
                return kind
    return None



def props70(node):
    out = {}
    for p in find(node, 'Properties70'):
        for q in p.kids:
            out[q.props[0]] = q.props[4:]
    return out


def rot(deg, order=0):
    x, y, z = [math.radians(a) for a in deg]
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    Rx = np.array([[1, 0, 0, 0], [0, cx, -sx, 0], [0, sx, cx, 0], [0, 0, 0, 1]])
    Ry = np.array([[cy, 0, sy, 0], [0, 1, 0, 0], [-sy, 0, cy, 0], [0, 0, 0, 1]])
    Rz = np.array([[cz, -sz, 0, 0], [sz, cz, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    if order != 0:
        raise ValueError(f'unsupported RotationOrder {order}')
    return Rz @ Ry @ Rx  # eEulerXYZ: X applied first


def tr(v):
    m = np.eye(4); m[:3, 3] = v; return m


def sc(v):
    return np.diag([v[0], v[1], v[2], 1.0])


def local_matrix(p):
    g = lambda k, d: np.array(p.get(k, d)[:3], dtype=float)
    order = int(p.get('RotationOrder', [0])[0])
    T, R, S = g('Lcl Translation', [0, 0, 0]), g('Lcl Rotation', [0, 0, 0]), g('Lcl Scaling', [1, 1, 1])
    Roff, Rp = g('RotationOffset', [0, 0, 0]), g('RotationPivot', [0, 0, 0])
    Soff, Sp = g('ScalingOffset', [0, 0, 0]), g('ScalingPivot', [0, 0, 0])
    Rpre, Rpost = g('PreRotation', [0, 0, 0]), g('PostRotation', [0, 0, 0])
    L = (tr(T) @ tr(Roff) @ tr(Rp) @ rot(Rpre) @ rot(R, order) @ np.linalg.inv(rot(Rpost))
         @ tr(-Rp) @ tr(Soff) @ tr(Sp) @ sc(S) @ tr(-Sp))
    G = tr(g('GeometricTranslation', [0, 0, 0])) @ rot(g('GeometricRotation', [0, 0, 0])) @ sc(g('GeometricScaling', [1, 1, 1]))
    return L, G


def triangulate(pvi):
    tris = []
    poly = []
    for i in pvi:
        if i < 0:
            poly.append(~i)
            for k in range(1, len(poly) - 1):
                tris.append((poly[0], poly[k], poly[k + 1]))
            poly = []
        else:
            poly.append(i)
    return np.array(tris, dtype=np.int64).reshape(-1, 3)


def load(path):
    ver, roots = parse(path)
    r = {x.name: x for x in roots}
    objs = r['Objects'].kids
    models = {m.props[0]: m for m in objs if m.name == 'Model'}
    geoms = {g.props[0]: g for g in objs if g.name == 'Geometry'}
    parent, geom_of = {}, {}
    for c in find(r['Connections'], 'C'):
        if c.props[0] != 'OO':
            continue
        a, b = c.props[1], c.props[2]
        if a in models and b in models:
            parent[a] = b
        elif a in geoms and b in models:
            geom_of[b] = a
    p70 = {k: props70(m) for k, m in models.items()}
    for k, p in p70.items():
        if 'RotationOrder' in p and int(p['RotationOrder'][0]) != 0:
            raise ValueError(f'model {k} uses RotationOrder {p["RotationOrder"][0]}')
    cache = {}

    def world(k):
        if k in cache:
            return cache[k]
        L, _ = local_matrix(p70[k])
        W = world(parent[k]) @ L if k in parent else L
        cache[k] = W
        return W

    name = lambda k: models[k].props[1].split('\x00')[0]

    def source_of(k):
        """('host', None, None), or the link's kind ('ARC', 'STR', 'SKIP', 'LINK?'), instance id and node name."""
        while k in parent:
            k = parent[k]
            n = name(k)
            if n.startswith('Linked Revit Model'):
                m = re.search(r'\[(\d+)\]\s*$', n)
                # which is which: mep-video.json "links"
                return link_kind(n) or 'LINK?', int(m.group(1)) if m else None, n[len('Linked Revit Model'):].strip()
        return 'host', None, None

    elems = []
    for k, gid in geom_of.items():
        g = geoms[gid]
        v = find(g, 'Vertices')[0].props[0].reshape(-1, 3).astype(np.float64)
        t = triangulate(find(g, 'PolygonVertexIndex')[0].props[0])
        _, G = local_matrix(p70[k])
        M = world(k) @ G
        vw = (np.c_[v, np.ones(len(v))] @ M.T)[:, :3] * FT_TO_MM
        if np.linalg.det(M[:3, :3]) < 0:
            t = t[:, [0, 2, 1]]
        n = name(k)
        m = re.search(r'\[(\d+)\]\s*$', n)
        src, link, link_name = source_of(k)
        elems.append(dict(node=n, element_id=int(m.group(1)) if m else None, source=src, link=link, link_name=link_name,
                          v=vw, t=t))
    return ver, elems
