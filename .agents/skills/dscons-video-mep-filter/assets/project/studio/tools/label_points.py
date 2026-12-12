"""Where the showcase's name labels may sit: the centre of every element that carries one (a pipe or duct of a named
system, a piece of equipment), with the order it grows in, exactly as build_scene_color.py computes it for
model-color.glb (connector network, normalised per group), so a page can show a label only once its element is there.
Names only, never sizes or flows.

    python label_points.py      → video/labels.js
"""
import json, os, re, sys
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from build_scene_color import SCENE, RB, read_glb, resolve_host, growth_order, weld   # noqa: E402
from mep_config import system_labels, system_prefixes                                # noqa: E402

OUT = os.path.join(ROOT, 'studio', 'video', 'labels.js')
# by system type: pipes and ducts only (fittings and insulation sit on them anyway)
SYSTEM = {'01.PRIMARY FRESH AIR': 'Ống gió tươi', '01.SUPPLY AIR': 'Ống gió cấp', '02.RETURN AIR': 'Ống gió hồi',
          '03.EXHAUST AIR': 'Ống gió thải', 'M_CHILLER WATER SUPPLY': 'Ống nước lạnh cấp',
          'M_CHILLER WATER RETURN': 'Ống nước lạnh hồi', 'M_DRAIN PIPE': 'Ống nước ngưng',
          'P_COLD WATER SUPPLY': 'Ống cấp nước lạnh', 'P_HOT WATER SUPPLY': 'Ống cấp nước nóng',
          'P_WASTE PIPE': 'Ống thoát nước thải', 'F_FIRE FIGHTING SPRINKLER': 'Ống chữa cháy', 'P_VENT PIPE': 'Ống thông hơi',
          'P_SOIL PIPE': 'Ống thoát xí', 'P_RAIN WATER': 'Ống thoát nước mưa', '03.KITCHEN EXHAUST AIR': 'Ống hút khói bếp',
          '03.SMOKE EXHAUST': 'Ống hút khói'}
SYSTEM.update(system_labels())   # the project's own system names (mep-video.json "system_labels")
# by family name (fbx node), for equipment and fixtures
FAMILY = [(r'FCU', 'FCU'), (r'Fan', 'Quạt hút'), (r'Chụp hút bếp', 'Chụp hút bếp'), (r'BinhNongLanh', 'Bình nóng lạnh'),
          (r'Spinkler', 'Đầu phun sprinkler'), (r'Fire Box', 'Tủ chữa cháy'), (r'Hop noi|Junction Box', 'Hộp nối')]
CATEGORY = {'Cable Trays': 'Máng cáp', 'Conduits': 'Ống luồn dây', 'Electrical Fixtures': 'Ổ cắm', 'Electrical Equipment': 'Tủ điện',
            'Lighting Devices': 'Công tắc', 'Lighting Fixtures': 'Đèn'}


def label_of(item, system):
    if item['category'] in ('Pipes', 'Ducts'):
        return SYSTEM.get(system)
    if item['category'] in CATEGORY:
        return CATEGORY[item['category']]
    return next((text for pat, text in FAMILY if re.search(pat, item['fbx_node'])), None)


def main():
    groups = read_glb(os.path.join(SCENE, 'model.glb'))
    smap = json.load(open(os.path.join(SCENE, 'source-map.json'), encoding='utf8'))
    vg = json.load(open(os.path.join(RB, 'view-graphics.json'), encoding='utf8'))
    net = json.load(open(os.path.join(RB, 'connector-network.json'), encoding='utf8'))
    detail = {e['id']: e for b in json.load(open(os.path.join(RB, 'mep-element-detail.json'), encoding='utf8')) for e in b['elements']}
    host = {e['id']: e for e in vg['elements']}
    depth, _ = growth_order(net, detail)
    centre = lambda eid: np.mean([[detail[eid]['bounding_box'][m][k + '_mm'] for k in 'xyz'] for m in ('min', 'max')], axis=0) if detail.get(eid, {}).get('bounding_box') else None
    networked = [eid for eid in depth if centre(eid) is not None]
    net_c = np.array([centre(e) for e in networked])

    rank_max, found = defaultdict(float), []
    for item in smap:
        g, eid = item['group'], item['element_id']
        if item['source'] != 'host':
            continue
        system = str(detail.get(eid, {}).get('parameters', {}).get('System Type') or item.get('system_type') or '')
        if g == 'water' and system.startswith(system_prefixes('chw')):
            g = 'chw'
        if resolve_host(host[eid], vg['filters'], vg['category_overrides'], vg['materials'])[0] is None:
            continue   # hidden in the view, so not in the scene either
        if eid in depth:
            rank = float(depth[eid])
        else:
            c = centre(eid)
            rank = float(depth[networked[int(np.argmin(np.linalg.norm(net_c - c, axis=1))) if c is not None else 0]])
        rank_max[g] = max(rank_max[g], rank)
        text = label_of(item, system)
        if text:
            pos, idx = groups[item['group']]
            v, _ = weld(pos, idx[item['tri_start']:item['tri_start'] + item['tri_count']])
            found.append((text, g, v.mean(axis=0), rank))

    out = [{'text': t, 'group': g, 'p': [round(float(x)) for x in p], 'order': round(r / max(rank_max[g], 1e-6), 4)} for t, g, p, r in found]
    with open(OUT, 'w', encoding='utf8') as f:
        f.write('// Written by studio/tools/label_points.py: element centres (scene mm) that may carry a name label, with their growth order.\n')
        f.write('export const LABELS = ' + json.dumps(out, ensure_ascii=False) + ';\n')
    count = defaultdict(int)
    for x in out:
        count[(x['group'], x['text'])] += 1
    for k, n in sorted(count.items()):
        print(k, n)


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
