"""Rebuild the scene with Revit's own colours and a growth order, from the Revit readback in scene/revit-readback/ (the add-in's export):

- colour per element as the exported 3D view shows it (view-graphics.json): the first matching view filter that sets a surface
  colour, else a category override, else the element's main material (shading colour, or the render appearance when
  the material uses it); transparency from the category override or the material. FBX carried no material, so the
  colours come from Revit only. One colour per element: a family with several materials shows its largest one.
  When the readback already carries each element's final colour ("resolved", as the Revit add-in writes it), that
  colour is used as it is, so the colour rules live in one place.
- growth: MEP elements follow their connector network (connector-network.json) breadth-first from the largest element
  of each connected run; each element grows away from the connector it shares with its parent. ARC/STR rise from
  their lowest point, columns and beams before walls.
- edges: feature edges (> 25 deg) per element, as Revit's "Shading with Edges".

    python build_scene_color.py   (paths are the trial folder's own)

Writes scene/model-color.glb: per group an opaque and a transparent node; attributes POSITION, COLOR_0 (RGBA),
_GROW (order 0..1 within the group, s 0..1 along the element); primitive 0 triangles, primitive 1 edge lines.
"""
import heapq, json, os, re, struct, sys, unicodedata
from collections import defaultdict, deque
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mep_config import CONFIG, category_name, link_kind, system_prefixes, unknown_links   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENE = os.path.join(ROOT, 'scene')
RB = os.path.join(SCENE, 'revit-readback')
# colours the film shows instead of the view's, per Revit category (mep-video.json "video_colours"), for categories the
# view leaves grey; the model itself is never changed
VIDEO_COLOURS = CONFIG.get('video_colours') or {}
# the scene's translation from Revit mm, recorded by fbx_extract.py (None until it has run)
_CHECK = os.path.join(SCENE, 'geometry-check.json')
OFFSET = np.array(json.load(open(_CHECK, encoding='utf8'))['scene_origin_offset_mm']) if os.path.exists(_CHECK) else None
SPAN = 0.18   # share of the window architecture takes to rise (as scene-color.js)
# a system can be drawn in successive parts: each part is its own front from the shaft, inside its own share of the group's
# 0..1 growth, so one lesson can show plumbing supply and its fixtures first and the drainage after, or cable trays before conduit
PART_WINDOWS = {'water': [(0.0, 0.5), (0.5, 1.0)], 'elec': [(0.0, 0.3), (0.3, 1.0)]}


def part_of(g, category, stype):
    """Index of the part (PART_WINDOWS) an element of group g is drawn in."""
    if g == 'water':   # supply and every fixture first; waste, soil, vent and rain pipes after
        return 0 if category == 'Plumbing Fixtures' or str(stype).startswith(system_prefixes('water_first')) else 1
    if g == 'elec':    # cable trays first, then conduit, boxes, devices, lights and panels
        return 0 if category in ('Cable Trays', 'Cable Tray Fittings') else 1
    return 0
DEFAULT = '#A0A0A0'
EDGE_DEG = 25


def read_glb(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n])
    base = 20 + n + 8
    out = {}
    for node in g['nodes']:
        prim = g['meshes'][node['mesh']]['primitives'][0]
        pa, ia = g['accessors'][prim['attributes']['POSITION']], g['accessors'][prim['indices']]
        pv, iv = g['bufferViews'][pa['bufferView']], g['bufferViews'][ia['bufferView']]
        pos = np.frombuffer(b, np.float32, pa['count'] * 3, base + pv['byteOffset']).reshape(-1, 3)
        idx = np.frombuffer(b, np.uint32, ia['count'], base + iv['byteOffset']).reshape(-1, 3)
        out[node['name']] = (pos, idx)
    return out


def rgb(h):
    h = h or DEFAULT
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def material_colour(m):
    if not m:
        return None, 0
    app = (m.get('appearance') or {}).get('color')
    return (app if m.get('use_render_appearance') and app else m['color']), m.get('transparency') or 0


def from_resolved(r):
    """(colour, transparency, why) from a readback's own final answer; colour None when the view hides the element."""
    why = ' '.join(x for x in (r.get('source') or 'resolved', r.get('source_name')) if x)
    if r.get('hidden'):
        return None, 0, 'hidden by ' + why
    return r.get('color') or DEFAULT, r.get('transparency') or 0, why


def fitting_filter(e, filters):
    if category_name(e) not in ('Pipe Fittings', 'Pipe Accessories'):
        return None
    for i in e.get('filters', []):
        f = filters[i]
        name = unicodedata.normalize('NFKD', f.get('name') or '').encode('ascii', 'ignore').decode().lower()
        words = set(re.findall(r'[a-z]+', name))
        if words & {'fit', 'fitting', 'fittings', 'acc', 'accessory', 'accessories', 'valve', 'valves'} or ('phu' in words and 'kien' in words) or 'van' in words:
            override = f.get('overrides') or {}
            candidate = override.get('surface_foreground_color')
            if f.get('visible', True) and candidate and override.get('surface_foreground_visible', True):
                return candidate, 'filter ' + f['name']
    return None


def resolve_host(e, filters, catov, materials):
    r = e.get('resolved')
    if r:   # the readback already applied the view's rules (filters in their applied order, overrides, material)
        colour, transparency, src = from_resolved(r)
        preferred = fitting_filter(e, filters) if colour is not None else None
        if preferred:
            colour, src = preferred
        if colour is not None and category_name(e) in VIDEO_COLOURS:
            return VIDEO_COLOURS[category_name(e)], transparency, 'mep-video.json'
        return colour, transparency, src
    colour = transparency = None
    for i in e.get('filters', []):
        f = filters[i]
        o = f['overrides'] or {}
        if not f['visible']:
            return None, 0, 'hidden by ' + f['name']
        if colour is None and o.get('surface_foreground_color') and o.get('surface_foreground_visible', True):
            colour, src = o['surface_foreground_color'], 'filter ' + f['name']
        if transparency is None and o.get('surface_transparency'):
            transparency = o['surface_transparency']
    co = catov.get(str(e.get('category_id'))) or {}
    if colour is None and co.get('surface_foreground_color'):
        colour, src = co['surface_foreground_color'], 'category override'
    if transparency is None and co.get('surface_transparency'):
        transparency = co['surface_transparency']
    if colour is None:
        mid = e['materials'][0]['id'] if e['materials'] else e.get('category_material_id')
        colour, mt = material_colour(materials.get(str(mid)))
        src = 'material ' + (materials.get(str(mid)) or {}).get('name', '-') if colour else 'default'
        transparency = transparency if transparency is not None else mt
    preferred = fitting_filter(e, filters)
    if preferred:
        colour, src = preferred
    if category_name(e) in VIDEO_COLOURS:
        return VIDEO_COLOURS[category_name(e)], transparency or 0, 'mep-video.json'
    return colour or DEFAULT, transparency or 0, src


def growth_order(net, detail):
    """How far (mm, along the pipes and ducts) every element lies from its system's technical shaft, so a system can be
    drawn as one front that runs out from the shaft at a steady speed and ends at the grilles, FCUs and fixtures.
    Sources: the vertical risers (a pipe or duct taller than 1.8 m) and electrical panels; a run with neither starts at its
    largest element. Returns (depth, entry): depth[eid] = distance of the element's nearest connector, entry[eid] = that connector."""
    con = {x['element_id']: [c for c in x['connectors'] if c.get('origin')] for x in net}
    con = {e: cs for e, cs in con.items() if cs}
    pos = {(e, j): np.array([c['origin'][k] for k in ('x_mm', 'y_mm', 'z_mm')], float) for e, cs in con.items() for j, c in enumerate(cs)}
    adj = defaultdict(list)
    for e, cs in con.items():
        for i in range(len(cs)):
            for j in range(len(cs)):
                if i != j:
                    adj[(e, i)].append(((e, j), float(np.linalg.norm(pos[(e, i)] - pos[(e, j)]))))
        for j, c in enumerate(cs):
            for o in c.get('connected_element_ids') or []:
                if o in con:
                    k = min(range(len(con[o])), key=lambda m: float(np.linalg.norm(pos[(o, m)] - pos[(e, j)])))
                    adj[(e, j)].append(((o, k), 0.0)); adj[(o, k)].append(((e, j), 0.0))
    # runs of connected elements
    run, runs = {}, []
    for e in con:
        if e in run:
            continue
        stack, members = [e], []
        run[e] = len(runs)
        while stack:
            a = stack.pop(); members.append(a)
            for j in range(len(con[a])):
                for (o, _), _w in adj[(a, j)]:
                    if o not in run:
                        run[o] = len(runs); stack.append(o)
        runs.append(members)
    size = lambda eid: max([max(c.get('width_mm') or 0, 2 * (c.get('radius_mm') or 0)) for c in con[eid]] or [0])

    def height(eid):
        b = (detail.get(eid) or {}).get('bounding_box')
        return (b['max']['z_mm'] - b['min']['z_mm']) if b else 0

    KIND = {'Ducts': 'duct', 'Duct Fittings': 'duct', 'Duct Accessories': 'duct', 'Flex Ducts': 'duct', 'Air Terminals': 'duct',
            'Pipes': 'pipe', 'Pipe Fittings': 'pipe', 'Pipe Accessories': 'pipe', 'Flex Pipes': 'pipe', 'Plumbing Fixtures': 'pipe', 'Sprinklers': 'pipe',
            'Conduits': 'elec', 'Conduit Fittings': 'elec', 'Cable Trays': 'elec', 'Cable Tray Fittings': 'elec', 'Electrical Fixtures': 'elec',
            'Lighting Devices': 'elec', 'Lighting Fixtures': 'elec', 'Electrical Equipment': 'elec'}
    kind = lambda e: KIND.get((detail.get(e) or {}).get('category'), 'pipe')
    stype = lambda e: str(((detail.get(e) or {}).get('parameters') or {}).get('System Type') or '')

    def is_riser(eid):
        d = detail.get(eid) or {}
        return d.get('category') in ('Pipes', 'Ducts') and height(eid) >= 1800

    # the technical shafts: tall risers of each system (and electrical panels); a run with none of its own starts where the
    # shafts are, delayed by its straight-line distance from them, so every run of a system is reached by one front
    anchors, by_kind = defaultdict(list), defaultdict(list)
    for e in con:
        panel = (detail.get(e) or {}).get('category') == 'Electrical Equipment'
        if is_riser(e) or panel:
            pts = [pos[(e, j)] for j in range(len(con[e]))]
            anchors[(kind(e), stype(e))].extend(pts); by_kind[kind(e)].extend(pts)
    for e, d in detail.items():   # panels may carry no connector: their box centre is the shaft
        b = d.get('bounding_box')
        if d.get('category') == 'Electrical Equipment' and b and e not in con:
            c = np.array([(b['min'][k] + b['max'][k]) / 2 for k in ('x_mm', 'y_mm', 'z_mm')])
            anchors[('elec', stype(e))].append(c); by_kind['elec'].append(c)

    heap, dist = [], {}
    for members in runs:
        own = [e for e in members if is_riser(e) or (detail.get(e) or {}).get('category') == 'Electrical Equipment']
        if own:
            for e in own:
                for j in range(len(con[e])):
                    dist[(e, j)] = 0.0; heapq.heappush(heap, (0.0, (e, j)))
            continue
        k = max(set(kind(e) for e in members), key=lambda x: sum(kind(e) == x for e in members))
        s = max(set(stype(e) for e in members), key=lambda x: sum(stype(e) == x for e in members))
        pts = anchors.get((k, s)) or by_kind.get(k)
        if pts:
            A = np.array(pts)
            best = min(((float(np.min(np.linalg.norm(A - pos[(e, j)], axis=1))), (e, j)) for e in members for j in range(len(con[e]))), key=lambda x: x[0])
            dist[best[1]] = best[0]; heapq.heappush(heap, best)
        else:
            e = max(members, key=lambda x: (size(x), -x))
            for j in range(len(con[e])):
                dist[(e, j)] = 0.0; heapq.heappush(heap, (0.0, (e, j)))
    while heap:
        d, n = heapq.heappop(heap)
        if d > dist.get(n, 1e18):
            continue
        for m, w in adj[n]:
            if d + w < dist.get(m, 1e18):
                dist[m] = d + w; heapq.heappush(heap, (d + w, m))
    depth, entry = {}, {}
    for e, cs in con.items():
        j = min(range(len(cs)), key=lambda m: dist.get((e, m), 1e18))
        depth[e] = dist.get((e, j), 0.0)
        o = cs[j]['origin']; entry[e] = dict(x_mm=o['x_mm'], y_mm=o['y_mm'], z_mm=o['z_mm'])
    return depth, entry


def weld(pos, tri):
    key = np.round(pos[tri.ravel()] * 2).astype(np.int64)   # 0.5 mm
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    v = pos[tri.ravel()][first]
    return v, inv.reshape(-1, 3).astype(np.uint32)


def feature_edges(v, t):
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    f = np.tile(np.arange(len(t)), 3)
    e.sort(axis=1)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, f = e[order], f[order]
    same = np.all(e[1:] == e[:-1], axis=1)
    keep = np.ones(len(e), bool)                      # boundary edges stay
    pair = np.where(same)[0]
    cos = np.einsum('ij,ij->i', n[f[pair]], n[f[pair + 1]])
    keep[pair] = cos < np.cos(np.radians(EDGE_DEG))   # crease: keep the first of the pair
    keep[pair + 1] = False
    return e[keep]


def link_tables(vg_links):
    """{(kind, instance id): link} of view-graphics.json, and a function giving the key of a link element of
    source-map.json. Several links of one kind (architecture split by floor) each keep their own elements; when one side
    does not name the instance (a source-map.json written before fbx_extract.py recorded it), the kind's one link is
    used, and the build stops when that kind has several. Links under "skip" or of no known kind are not in the table."""
    links = {(link_kind(l.get('title')), l.get('link_instance_id')): l for l in vg_links
             if link_kind(l.get('title')) in ('ARC', 'STR')}
    per_kind = defaultdict(list)
    for k in links:
        per_kind[k[0]].append(k)

    def key(item):
        src, lid = item['source'], item.get('link_instance_id')
        if (src, lid) in links:
            return (src, lid)
        loose = [k for k in per_kind.get(src, []) if lid is None or k[1] is None]
        if len(loose) == 1:
            return loose[0]
        if lid is None and len(per_kind.get(src, [])) > 1:
            sys.exit(f'view-graphics.json has {len(per_kind[src])} {src} links but source-map.json does not say which one '
                     f'element {item["element_id"]} belongs to: run tools/fbx_extract.py again, then this')
        sys.exit(f'{src} link {lid} of the FBX is not in view-graphics.json: export the readback again from the 3D view '
                 f'of the FBX (python tools/kiem_readback.py <fbx> names what is missing)')
    return links, key


def main():
    if OFFSET is None:
        sys.exit('scene/geometry-check.json is missing: run tools/fbx_extract.py first')
    groups = read_glb(os.path.join(SCENE, 'model.glb'))
    smap = json.load(open(os.path.join(SCENE, 'source-map.json'), encoding='utf8'))
    vg = json.load(open(os.path.join(RB, 'view-graphics.json'), encoding='utf8'))
    net = json.load(open(os.path.join(RB, 'connector-network.json'), encoding='utf8'))
    detail = {e['id']: e for b in json.load(open(os.path.join(RB, 'mep-element-detail.json'), encoding='utf8')) for e in b['elements']}
    host = {e['id']: e for e in vg['elements']}
    for eid, d in detail.items():   # the English category, whatever the language of Revit
        d['category'] = category_name(host.get(eid), d.get('category'))
    links, link_key = link_tables(vg['link_elements'])   # which link is which: mep-video.json "links"
    unknown = [f'{l.get("title")} ({len(l.get("elements") or [])} phần tử)' for l in vg['link_elements']
               if l.get('elements') and link_kind(l.get('title')) is None]
    link_el = {k: {e['id']: e for e in l['elements']} for k, l in links.items()}

    depth, entry = growth_order(net, detail)
    centre = lambda eid: np.mean([[detail[eid]['bounding_box'][m][k + '_mm'] for k in 'xyz'] for m in ('min', 'max')], axis=0) if detail.get(eid, {}).get('bounding_box') else None
    networked = [eid for eid in depth if centre(eid) is not None]
    net_c = np.array([centre(e) for e in networked])

    out, report = defaultdict(lambda: defaultdict(list)), defaultdict(int)
    for item in smap:
        g, eid, src = item['group'], item['element_id'], item['source']
        pos, idx = groups[g]
        # chiller water and condensate (M_ systems) apart from plumbing: they are built on different course days
        if g == 'water' and str(detail.get(eid, {}).get('parameters', {}).get('System Type') or '').startswith(system_prefixes('chw')):
            g = 'chw'
        # the FCU joins both the ducts and the chiller water: it is drawn in both groups, so each system's day shows it
        fcu = g == 'air' and item['category'] == 'Mechanical Equipment' and 'FCU' in item['fbx_node']
        tri = idx[item['tri_start']:item['tri_start'] + item['tri_count']]
        v, t = weld(pos, tri)
        if src == 'host':
            colour, transp, why = resolve_host(host[eid], vg['filters'], vg['category_overrides'], vg['materials'])
            if colour is None:
                report['hidden'] += 1
                continue
            if eid in depth:
                d, ent = depth[eid], entry[eid]
            else:   # no connector (insulation, loose fixtures): borrow the nearest networked element's timing
                c = centre(eid)
                j = int(np.argmin(np.linalg.norm(net_c - c, axis=1))) if c is not None else 0
                d, ent = depth[networked[j]], entry[networked[j]]
            p0 = np.array([ent['x_mm'], ent['y_mm'], ent['z_mm']]) - OFFSET
            part = part_of(g, item['category'], (detail.get(eid, {}).get('parameters') or {}).get('System Type'))
            gxy = np.c_[d + np.linalg.norm(v - p0, axis=1), np.full(len(v), part), np.full(len(v), part)]   # mm along the run from the shaft; one steady front
        else:
            lk = link_key(item)
            le = link_el[lk].get(eid)
            if le is None:
                sys.exit(f'{src} element {eid} of the FBX is not in its link in view-graphics.json: run '
                         f'python tools/kiem_readback.py <fbx>, which says how to export again')
            le_cat = category_name(le)
            if le_cat == 'Ceilings':   # a group of its own: interior shots hide it to show the systems above
                g = 'context_ceil'
            if le.get('resolved'):   # the readback's own final colour for this linked element
                colour, transp, why = from_resolved(le['resolved'])
                if colour is None:
                    report['hidden'] += 1
                    continue
                why = 'link ' + why
            else:
                mid = le['materials'][0]['id'] if le['materials'] else le.get('category_material_id')
                m = links[lk]['materials'].get(str(mid))
                colour, transp = material_colour(m)
                co = vg['category_overrides'].get(str(le.get('category_id'))) or {}
                transp = co.get('surface_transparency') or transp
                why = 'link material ' + (m or {}).get('name', '-')
                colour = colour or DEFAULT
            z = v[:, 2]
            s = (z - z.min()) / max(z.max() - z.min(), 1e-6)
            stage = {'Structural Columns': 0, 'Structural Framing': 1, 'Floors': 2}.get(le_cat, 3)
            rank = stage + float(np.mean(v[:, 0]) / 30000.0)    # within a stage, west to east
            gxy = np.c_[np.full(len(v), rank), s, np.zeros(len(v))]
        report[why.split(' ')[0] + ('' if src == 'host' else '')] += 1
        alpha = 1 - (transp or 0) / 100
        for gg in (['air', 'chw'] if fcu else [g]):
            layer = gg + ('__t' if alpha < 0.999 else '')
            b = out[layer]
            base = sum(len(x) for x in b['v'])
            b['v'].append(v); b['t'].append(t + base); b['e'].append(feature_edges(v, t) + base)
            b['c'].append(np.tile(rgb(colour) + [alpha], (len(v), 1)))
            b['g'].append(gxy)

    # order: distance (or rank) normalised to 0..1 within each group and part, then placed in the part's window
    rank_max = defaultdict(float)
    for layer, b in out.items():
        for x in b['g']:
            for pt in np.unique(x[:, 2]):
                k = (layer.split('__')[0], int(pt))
                rank_max[k] = max(rank_max[k], float(x[x[:, 2] == pt, 0].max()))
    nodes = []
    for layer, b in sorted(out.items()):
        grow = np.concatenate(b['g']).astype(np.float32)
        gname = layer.split('__')[0]
        for pt in np.unique(grow[:, 2]):
            sel = grow[:, 2] == pt
            lo, hi = PART_WINDOWS.get(gname, [(0.0, 1.0)])[int(pt)] if gname in PART_WINDOWS else (0.0, 1.0)
            grow[sel, 0] = lo + grow[sel, 0] / max(rank_max[(gname, int(pt))], 1e-6) * (hi - lo)
        if layer.startswith('context_'):   # architecture rises: fold its height into the one threshold
            grow[:, 0] = grow[:, 0] * (1 - SPAN) + grow[:, 1] * SPAN
        if layer.startswith('context_'):
            grow[:, 1] = 0.0               # architecture: folded into x above
        # _GROW.x is the moment (0..1) the vertex appears; _GROW.y of a system is its part (0 or 1): scene-color.js and Blender lift part 1 on its own
        nodes.append((layer, np.concatenate(b['v']).astype(np.float32), np.concatenate(b['c']).astype(np.float32), np.ascontiguousarray(grow[:, :2]),
                      np.concatenate(b['t']).astype(np.uint32), np.concatenate(b['e']).astype(np.uint32)))
    write(os.path.join(SCENE, 'model-color.glb'), nodes)
    print('colour sources:', dict(report))
    for name, v, c, g, t, e in nodes:
        print(f'  {name:16} verts {len(v):8} tris {len(t):8} edges {len(e):8}')
    if unknown:   # never left out without a word, and said last, where it is seen
        print(unknown_links(unknown))


def write(path, nodes):
    parts, views, acc, meshes, gnodes, off = [], [], [], [], [], 0

    def add(a, target, ctype, n, typ, mm=False):
        nonlocal off
        bb = a.tobytes(); pad = (-len(bb)) % 4
        views.append(dict(buffer=0, byteOffset=off, byteLength=len(bb), target=target))
        parts.append(bb + b'\0' * pad); off += len(bb) + pad
        d = dict(bufferView=len(views) - 1, componentType=ctype, count=n, type=typ)
        if mm:
            d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        acc.append(d); return len(acc) - 1

    for name, v, c, g, t, e in nodes:
        attrs = dict(POSITION=add(v, 34962, 5126, len(v), 'VEC3', True), COLOR_0=add(c, 34962, 5126, len(c), 'VEC4'),
                     _GROW=add(g, 34962, 5126, len(g), 'VEC2'))
        prims = [dict(attributes=attrs, indices=add(t.ravel(), 34963, 5125, t.size, 'SCALAR'), mode=4),
                 dict(attributes=attrs, indices=add(e.ravel(), 34963, 5125, e.size, 'SCALAR'), mode=1)]
        meshes.append(dict(name=name, primitives=prims)); gnodes.append(dict(name=name, mesh=len(meshes) - 1))
    gltf = dict(asset=dict(version='2.0', generator='build_scene_color'), scene=0, scenes=[dict(nodes=list(range(len(gnodes))))],
                nodes=gnodes, meshes=meshes, accessors=acc, bufferViews=views, buffers=[dict(byteLength=off)])
    js = json.dumps(gltf).encode(); js += b' ' * ((-len(js)) % 4)
    binb = b''.join(parts)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binb)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binb), 0x004E4942)); f.write(binb)


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # any console code page: names and paths may be Vietnamese
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
