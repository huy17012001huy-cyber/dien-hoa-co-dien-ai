"""Centre lines of the pipes and ducts with the way the medium really flows, and one colour per system (as the view
shows it), for the flow effect and the legend in fx.js → video/flow.js.

    python flow_paths.py          (from studio/tools; reads scene/ like build_scene_color.py)

Direction comes from the terminals each system serves, never from a guess at where a run starts:
  chilled water supply flows INTO the FCU, return and condensate flow OUT of it; hot water flows out of the water
  heater; cold water flows to the fixtures and heaters; waste, soil and vent flow away from the fixtures; supply and
  fresh air flow to the grilles (fresh air also to the FCU), return and exhaust air away from them, kitchen exhaust
  away from the hood; sprinkler water flows to the heads and the fire box.
Gravity drainage (waste, soil, rain water, condensate) flows by gravity to its outlet, the lowest point of each
connected run, which holds even where the model leaves fixtures unconnected.
For each system, the distance to its nearest terminal (or outlet) is measured along the pipe network itself (connector
to connector, Dijkstra); flow toward it runs down that distance, flow away runs up. A pipe that reaches none gets no
flow at all: an unknown direction is not drawn (fresh air, exhaust and vent are often not connected in a model).
"""
import heapq, json, os, sys
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
from build_scene_color import SCENE, RB, OFFSET, resolve_host   # noqa: E402
from label_points import SYSTEM                                  # noqa: E402
from mep_config import system_prefixes                           # noqa: E402

OUT = os.path.join(ROOT, 'studio', 'video', 'flow.js')
MEP = ('air', 'chw', 'water', 'fire', 'elec')
GROUP_NAME = {'air': 'Ống gió', 'chw': 'Nước lạnh chiller', 'water': 'Cấp thoát nước', 'fire': 'Chữa cháy', 'elec': 'Điện'}
RUNS = {'Pipes', 'Pipe Fittings', 'Pipe Accessories', 'Flex Pipes', 'Ducts', 'Duct Fittings', 'Duct Accessories', 'Flex Ducts'}
TERMINAL = {   # (category, family) → is this element a terminal of that kind
    'fcu': lambda c, f: c == 'Mechanical Equipment' and 'FCU' in f,
    'heater': lambda c, f: c == 'Plumbing Fixtures' and 'BinhNongLanh' in f,
    'fixture': lambda c, f: c == 'Plumbing Fixtures',
    'fire': lambda c, f: c == 'Sprinklers' or 'Fire Box' in f,
    'grille': lambda c, f: c == 'Air Terminals',
    'fresh': lambda c, f: c == 'Air Terminals' or (c == 'Mechanical Equipment' and 'FCU' in f),
    'hood': lambda c, f: c == 'Mechanical Equipment' and 'hút bếp' in f,
}


def rule(system):
    """(terminal kind, 'to' or 'from') for a Revit system type, or None when its direction is not known."""
    s = system.upper()
    if any(w in s for w in ('WASTE', 'SOIL', 'RAIN', 'DRAIN')):
        return 'outlet', 'to'
    if s.startswith('M_CHILLER WATER SUPPLY'):
        return 'fcu', 'to'
    if s.startswith('M_CHILLER WATER RETURN'):
        return 'fcu', 'from'
    if s.startswith('P_') and 'HOT WATER' in s:
        return 'heater', 'from'
    if s.startswith('P_') and ('SUPPLY' in s or 'DRINKING' in s):
        return 'fixture', 'to'
    if s.startswith('F_'):
        return 'fire', 'to'
    if 'KITCHEN' in s:
        return 'hood', 'from'
    if 'FRESH' in s:
        return 'fresh', 'to'
    if 'SUPPLY' in s:
        return 'grille', 'to'
    if 'RETURN' in s or 'EXHAUST' in s:
        return 'grille', 'from'
    return None


def outlets(members, con, pos):
    """The lowest connector of each connected run of `members`: where gravity drainage leaves it."""
    seen, out = set(), []
    for start in members:
        if start in seen:
            continue
        seen.add(start)
        stack, low = [start], None
        while stack:
            e = stack.pop()
            for j, c in enumerate(con[e]):
                if low is None or pos[(e, j)][2] < pos[low][2]:
                    low = (e, j)
                for o in c.get('connected_element_ids') or []:
                    if o in members and o not in seen:
                        seen.add(o)
                        stack.append(o)
        if low:
            out.append(low)
    return out


def distances(members, terminals, con, pos, starts=()):
    """Shortest distance along the network from each connector of `members` to the nearest terminal (or start node)."""
    def near(e, p):   # the connector of element e facing p: Revit says the two are connected, even when their
        # positions drift apart (an FCU's connector and its pipe end can be several centimetres off)
        return min(range(len(con[e])), key=lambda j: np.linalg.norm(pos[(e, j)] - p), default=None)
    dist, heap = {n: 0.0 for n in starts}, [(0.0, n) for n in starts]
    for t in terminals:
        for c in con.get(t, []):
            for o in c.get('connected_element_ids') or []:
                if o in members and (j := near(o, np.array([c['origin'][k] for k in ('x_mm', 'y_mm', 'z_mm')]) - OFFSET)) is not None:
                    dist[(o, j)] = 0.0
                    heapq.heappush(heap, (0.0, (o, j)))
    while heap:
        d, (e, i) = heapq.heappop(heap)
        if d > dist.get((e, i), 1e18):
            continue
        steps = [((e, j), float(np.linalg.norm(pos[(e, j)] - pos[(e, i)]))) for j in range(len(con[e])) if j != i]
        for o in con[e][i].get('connected_element_ids') or []:
            if o in members and (j := near(o, pos[(e, i)])) is not None:
                steps.append(((o, j), 0.0))
        for n, w in steps:
            if d + w < dist.get(n, 1e18):
                dist[n] = d + w
                heapq.heappush(heap, (d + w, n))
    return dist


def main():
    smap = json.load(open(os.path.join(SCENE, 'source-map.json'), encoding='utf8'))
    vg = json.load(open(os.path.join(RB, 'view-graphics.json'), encoding='utf8'))
    net = json.load(open(os.path.join(RB, 'connector-network.json'), encoding='utf8'))
    detail = {e['id']: e for b in json.load(open(os.path.join(RB, 'mep-element-detail.json'), encoding='utf8')) for e in b['elements']}
    host = {e['id']: e for e in vg['elements']}
    con = {x['element_id']: [c for c in x['connectors'] if c.get('origin')] for x in net}   # a few connectors carry no position
    pos = {(e, j): np.array([c['origin'][k] for k in ('x_mm', 'y_mm', 'z_mm')]) - OFFSET for e, cs in con.items() for j, c in enumerate(cs)}

    info, colours, by_system = {}, defaultdict(lambda: defaultdict(int)), defaultdict(set)
    for item in smap:
        g, eid = item['group'], item['element_id']
        if item['source'] != 'host' or g.startswith('context') or eid in info:
            continue
        system = str(detail.get(eid, {}).get('parameters', {}).get('System Type') or item.get('system_type') or '')
        if g == 'water' and system.startswith(system_prefixes('chw')):
            g = 'chw'
        colour = resolve_host(host[eid], vg['filters'], vg['category_overrides'], vg['materials'])[0]
        info[eid] = (g, system, item['category'], item['fbx_node'], colour)
        if colour is None:
            continue   # hidden in the view
        colours[g][(system, colour)] += 1
        if item['category'] in RUNS and eid in con:
            by_system[system].add(eid)
    # fittings and accessories with no system of their own often sit between a pipe and its terminal: the walk may
    # pass through them, but they carry no flow themselves
    bridges = by_system.pop('Undefined', set()) | by_system.pop('', set())

    segs, report = defaultdict(list), []
    for system, members in sorted(by_system.items()):
        r = rule(system)
        if not r:
            report.append(f'{system or "(no system)"}: direction unknown, no flow')
            continue
        kind, way = r
        if kind == 'outlet':
            terminals, dist = [], distances(members | bridges, [], con, pos, outlets(members | bridges, con, pos))
        else:
            terminals = [e for e, (_, _, cat, fam, _) in info.items() if TERMINAL[kind](cat, fam)]
            dist = distances(members | bridges, terminals, con, pos)
        sign, shown = (1 if way == 'to' else -1), 0
        for e in members:
            g, colour = info[e][0], info[e][4]
            reached = [(dist[(e, j)], j) for j in range(len(con[e])) if (e, j) in dist]
            if len(reached) < 2:
                continue
            far, jf = max(reached)
            for d, j in reached:
                if far - d > 1:   # along the element, toward the terminal: r = -distance grows
                    segs[g].extend([*map(round, pos[(e, jf)]), *map(round, pos[(e, j)]), round(-far), round(-d), sign, int(colour[1:], 16)])
            shown += 1
        report.append(f'{system}: {way} {kind}, {len(terminals)} terminals, {shown}/{len(members)} elements with flow')

    systems = []
    for g in MEP:
        by = sorted(colours[g].items(), key=lambda kv: -kv[1])
        if not by:
            continue
        kinds, names = [], set()   # one row per name: the colour most elements of that name carry
        for (s, c), n in by:
            name = SYSTEM.get(s, GROUP_NAME[g])
            if name not in names and len(kinds) < 4:
                names.add(name)
                kinds.append({'type': s, 'name': name, 'colour': c, 'count': n})
        systems.append({'group': g, 'name': GROUP_NAME[g], 'colour': by[0][0][1], 'kinds': kinds})
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('// Written by studio/tools/flow_paths.py: per group, centre-line segments [x0 y0 z0 x1 y1 z1 r0 r1 sign colour] in scene mm;\n'
                '// r = minus the distance to the nearest terminal along the network, sign +1 flows toward it, -1 away; and the systems.\n')
        f.write('export const FLOW = ' + json.dumps({g: segs[g] for g in MEP if segs[g]}, separators=(',', ':')) + ';\n')
        f.write('export const SYSTEMS = ' + json.dumps(systems, ensure_ascii=False) + ';\n')
    print('\n'.join(report))


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
