"""Extract world-space triangles per Revit element from a Revit-exported binary FBX.

Applies the FBX node hierarchy (Lcl T/R/S, pivots, pre/post rotation, geometric
transform) and converts feet to millimetres. Writes a GLB with one node per
presentation group and a JSON map from every triangle range to its Revit source.
A linked model is told apart by its instance id (the [id] ending its FBX node), so
several architecture or structure links in one view keep their own elements.
"""
import sys, os, re, json, struct, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from fbx_parse import parse, find
from mep_config import category_name, link_kind, system_prefixes, unknown_links

FT_TO_MM = 304.8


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


GROUP_ORDER = ['context_str', 'context_arc', 'air', 'water', 'fire', 'elec']


def classify(e, detail):
    if e['source'] == 'STR':
        return 'context_str'
    if e['source'] == 'ARC':
        return 'context_arc'
    if e['source'] != 'host':   # a link that is neither architecture nor structure: its ids are not the host's
        return None
    d = detail.get(e['element_id'])
    if d is None:
        return None
    cat = d['category']
    st = (d['parameters'].get('System Type') or '')
    fire = system_prefixes('fire')
    if cat in ('Cable Trays', 'Cable Tray Fittings', 'Lighting Fixtures', 'Conduits', 'Conduit Fittings', 'Electrical Fixtures',
               'Electrical Equipment', 'Lighting Devices'):
        return 'elec'
    if cat in ('Ducts', 'Duct Fittings', 'Duct Accessories', 'Flex Ducts', 'Air Terminals', 'Mechanical Equipment'):
        return 'air'
    if cat == 'Pipe Insulations':
        cls = d['parameters'].get('System Classification') or ''
        if 'Air' in cls:
            return 'air'
        return 'fire' if st.startswith(fire) else 'water'
    if cat == 'Sprinklers' or st.startswith(fire):
        return 'fire'
    if cat in ('Pipes', 'Pipe Fittings', 'Pipe Accessories', 'Plumbing Fixtures'):
        return 'water'
    return None


def write_glb(path, groups):
    """groups: list of (name, positions float32 Nx3, indices uint32 Mx3)."""
    bin_parts, views, accessors, meshes, nodes = [], [], [], [], []
    off = 0

    def add(data, target):
        nonlocal off
        b = data.tobytes()
        pad = (-len(b)) % 4
        views.append(dict(buffer=0, byteOffset=off, byteLength=len(b), target=target))
        bin_parts.append(b + b'\0' * pad)
        off += len(b) + pad
        return len(views) - 1

    for name, pos, idx in groups:
        vi = add(pos.astype(np.float32), 34962)
        ii = add(idx.astype(np.uint32).ravel(), 34963)
        accessors.append(dict(bufferView=vi, componentType=5126, count=len(pos), type='VEC3',
                              min=pos.min(0).tolist(), max=pos.max(0).tolist()))
        accessors.append(dict(bufferView=ii, componentType=5125, count=idx.size, type='SCALAR'))
        meshes.append(dict(name=name, primitives=[dict(attributes=dict(POSITION=len(accessors) - 2), indices=len(accessors) - 1)]))
        nodes.append(dict(name=name, mesh=len(meshes) - 1))
    gltf = dict(asset=dict(version='2.0', generator='fbx extract'), scene=0,
                scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes,
                accessors=accessors, bufferViews=views, buffers=[dict(byteLength=off)])
    js = json.dumps(gltf).encode()
    js += b' ' * ((-len(js)) % 4)
    binb = b''.join(bin_parts)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binb)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binb), 0x004E4942)); f.write(binb)


def main(fbx, detail_path, catalog_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    ver, elems = load(fbx)
    detail = {e['id']: e for b in json.load(open(detail_path, encoding='utf8')) for e in b['elements']}
    cat = json.load(open(catalog_path, encoding='utf8'))
    src_name = {s['source_id']: ('host', None) if s['source_id'] == 'host' else (link_kind(s['document']), s.get('link_instance_id'))
                for s in cat['meta']['sources']}
    catalog = {src_name[i['source_id']] + (i['id'],): i for i in cat['items']}
    for (src, _, eid), item in catalog.items():   # the English category, whatever the language of Revit
        item['category'] = category_name(item)
        if src == 'host' and eid in detail:
            detail[eid]['category'] = item['category']
    by_kind = {}
    for kind, link, eid in catalog:
        by_kind.setdefault((kind, eid), []).append((kind, link, eid))

    def catalog_key(e):
        """The catalog entry of an FBX element: the same link instance; when the FBX node or the catalog does not name the
        instance, the one entry of that kind of link with that id."""
        key = (e['source'], e['link'], e['element_id'])
        if key in catalog or e['source'] == 'host':
            return key
        fits = [k for k in by_kind.get((e['source'], e['element_id']), []) if e['link'] is None or k[1] is None]
        return fits[0] if len(fits) == 1 else key

    # Bounding-box check: FBX world mesh bounds against Revit catalog bounds (both mm, host frame).
    checks, by_elem = [], {}
    for e in elems:
        key = catalog_key(e)
        b = by_elem.setdefault(key, [np.full(3, 1e30), np.full(3, -1e30)])
        b[0] = np.minimum(b[0], e['v'].min(0)); b[1] = np.maximum(b[1], e['v'].max(0))
    for key, (mn, mx) in by_elem.items():
        c = catalog.get(key)
        if not c or not c.get('bounding_box_mm'):
            checks.append(dict(source=key[0], element_id=key[2], matched=False)); continue
        rmn, rmx = np.array(c['bounding_box_mm']['min']), np.array(c['bounding_box_mm']['max'])
        dev = float(max(np.abs(mn - rmn).max(), np.abs(mx - rmx).max()))
        checks.append(dict(source=key[0], element_id=key[2], matched=True, max_dev_mm=round(dev, 2),
                           unique_id=c['unique_id'], category=c['category']))

    groups = {g: ([], [], []) for g in GROUP_ORDER}
    mapping, skipped = [], []
    for e in elems:
        g = classify(e, detail)
        if g is None:
            skipped.append(dict(node=e['node'], source=e['source'], element_id=e['element_id'])); continue
        pos, idx, _ = groups[g]
        base = sum(len(p) for p in pos)
        tstart = sum(len(i) for i in idx)
        pos.append(e['v']); idx.append(e['t'] + base)
        key = catalog_key(e)
        c = catalog.get(key, {})
        d = detail.get(e['element_id']) if e['source'] == 'host' else None
        m = dict(group=g, tri_start=int(tstart), tri_count=int(len(e['t'])), source=e['source'],
                 element_id=e['element_id'], unique_id=c.get('unique_id'), category=c.get('category'),
                 system_type=(d or {}).get('parameters', {}).get('System Type'), fbx_node=e['node'])
        if e['source'] != 'host':   # which link: its instance id, as view-graphics.json and the catalog name it
            m['link_instance_id'] = e['link'] if e['link'] is not None else key[1]
        mapping.append(m)

    # One shared scene offset (recorded) so float32 keeps precision; no per-group centring or scaling.
    allv = np.concatenate([np.concatenate(p) for p, _, _ in groups.values() if p])
    origin = np.floor(allv.min(0) / 1000.0) * 1000.0
    glb_groups = []
    for g in GROUP_ORDER:
        pos, idx, _ = groups[g]
        if pos:
            glb_groups.append((g, np.concatenate(pos) - origin, np.concatenate(idx)))
    write_glb(os.path.join(out_dir, 'model.glb'), glb_groups)

    devs = [c['max_dev_mm'] for c in checks if c.get('matched')]
    summary = dict(
        fbx=os.path.basename(fbx), fbx_version=ver, units='mm (FBX feet x 304.8)', axes='Revit host internal, Z up',
        scene_origin_offset_mm=origin.tolist(), scene_transform='p_scene = p_revit_mm - scene_origin_offset_mm (translation only)',
        fbx_mesh_nodes=len(elems), fbx_elements=len(by_elem),
        elements_by_source={s: sum(1 for k in by_elem if k[0] == s) for s in ('host', 'ARC', 'STR')},
        triangles={g: int(len(np.concatenate(groups[g][1]))) if groups[g][1] else 0 for g in GROUP_ORDER},
        elements_per_group={g: len({(m['source'], m.get('link_instance_id'), m['element_id']) for m in mapping if m['group'] == g})
                            for g in GROUP_ORDER},
        skipped_nodes=skipped,
        bbox_check=dict(matched=len(devs), unmatched=[c for c in checks if not c.get('matched')],
                        max_dev_mm_p50=float(np.percentile(devs, 50)), p95=float(np.percentile(devs, 95)),
                        max=float(max(devs)), over_5mm=sorted([c for c in checks if c.get('matched') and c['max_dev_mm'] > 5],
                                                             key=lambda c: -c['max_dev_mm'])[:40]),
        catalog_elements_without_fbx_mesh=sorted([f'{k[0]}:{k[2]} {v["category"]}' for k, v in catalog.items() if k not in by_elem]),
    )
    json.dump(summary, open(os.path.join(out_dir, 'geometry-check.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    json.dump(mapping, open(os.path.join(out_dir, 'source-map.json'), 'w', encoding='utf8'), ensure_ascii=False)
    s = dict(summary); s.pop('catalog_elements_without_fbx_mesh'); s['bbox_check'] = {k: v for k, v in summary['bbox_check'].items() if k != 'over_5mm'}
    s['bbox_check']['over_5mm_count'] = len([c for c in checks if c.get('matched') and c['max_dev_mm'] > 5])
    s['catalog_without_mesh_count'] = len(summary['catalog_elements_without_fbx_mesh'])
    print(json.dumps(s, ensure_ascii=False, indent=1)[:4000])
    # a link that is not architecture, structure or skipped is not in the film: say so last, where it is seen
    for kind, says in (('SKIP', 'bỏ khỏi phim theo "skip" của mep-video.json'), ('LINK?', None)):
        names = sorted({e['link_name'] for e in elems if e['source'] == kind})
        if names and says:
            print(f'  Link {", ".join(names)}: {says}.')
        elif names:
            print(unknown_links(f'{x} ({len({e["element_id"] for e in elems if e["link_name"] == x})} phần tử)' for x in names))


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # any console code page: names and paths may be Vietnamese
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    if len(sys.argv) != 5:
        sys.exit('usage: python fbx_extract.py <view.fbx> <mep-element-detail.json> <model-element-catalog.json> <out folder>')
    main(*sys.argv[1:5])
