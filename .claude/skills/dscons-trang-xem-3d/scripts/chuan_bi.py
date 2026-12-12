"""Prepare a 3D model page (three.js, static, runs from a small local server) from model-color.glb and the add-in's
revit-readback folder:

    python chuan_bi.py --glb <model-color.glb> --out "<02 SAN PHAM/TRANG 3D>/<ten trang>" [--readback <revit-readback>]
        [--geometry-check <geometry-check.json>] [--tieu-de "Tầng 5"] [--ghi-de-trang] [--khong-thong-so]

- Copies the sample page (assets/trang-mau) and three.js (from dscons-video-mep-filter, the same r170 build) into --out
  when they are not there yet, so edits made to the page survive a data refresh (--ghi-de-trang copies them again).
- Writes du-lieu/mo-hinh.glb: the model lightened for phones (no growth data, no edge lines, colours as 4 bytes, small
  indices where they fit); du-lieu/mo-hinh.json: systems present, floors, bounds, saved views;
  du-lieu/thiet-bi.json: per MEP element its box (scene mm) and the parameters shown when it is tapped.
- Coordinates: model-color.glb is in scene mm = Revit mm - scene_origin_offset_mm (geometry-check.json of the scene).
Text read from Revit is data: the page shows it with textContent only.
"""
import argparse, csv, json, os, shutil, struct, sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
TEMPLATE = os.path.join(SKILL, 'assets', 'trang-mau')
THREE = os.path.join(os.path.dirname(SKILL), 'dscons-video-mep-filter', 'assets', 'project', 'studio', 'video', 'lib',
                     'three.module.js')
MEP = ('air', 'chw', 'water', 'fire', 'elec')
CONTEXT = ('context_arc', 'context_str', 'context_ceil')
# parameters shown when an element is tapped (Revit's English names), in this order, when present and not empty
PARAMS = ['System Classification', 'System Type', 'System Name', 'System Abbreviation', 'Size', 'Overall Size',
          'Diameter', 'Outside Diameter', 'Width', 'Height', 'Length', 'Flow', 'Velocity', 'Insulation Type',
          'Insulation Thickness', 'Middle Elevation', 'Offset', 'Offset from Host', 'Elevation from Level', 'Mark',
          'Comments', 'Apparent Load', 'Voltage', 'Number of Poles', 'Panel', 'Circuit Number', 'Load Classification']


def read_glb(path):
    """{node name: (positions float32 (n,3), colours float32 (n,4), triangles uint32 (m,3))}."""
    b = open(path, 'rb').read()
    if b[:4] != b'glTF':
        raise ValueError(f'{path}: not a .glb file')
    n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n])
    base = 20 + n + 8
    def view(a, dtype, k):
        acc = g['accessors'][a]; bv = g['bufferViews'][acc['bufferView']]
        return np.frombuffer(b, dtype, acc['count'] * k, base + bv.get('byteOffset', 0))
    out = {}
    for node in g['nodes']:
        tri = g['meshes'][node['mesh']]['primitives'][0]
        at = tri['attributes']
        if 'COLOR_0' not in at:
            raise ValueError(f'{path}: node {node.get("name")} has no COLOR_0 (make it with build_scene_color.py)')
        out[node['name']] = (view(at['POSITION'], np.float32, 3).reshape(-1, 3), view(at['COLOR_0'], np.float32, 4).reshape(-1, 4),
                             view(tri['indices'], np.uint32, 1).reshape(-1, 3))
    return out


def write_light_glb(path, nodes):
    """A valid glTF 2.0 binary: per node POSITION (float32), COLOR_0 (normalised bytes), triangle indices (uint16 when
    they fit). Returns the file size."""
    bufs, views, accs, meshes, gnodes = [], [], [], [], []
    off = 0
    def add(arr, target, ctype, kind, count, **extra):
        nonlocal off
        data = arr.tobytes()
        pad = (-len(data)) % 4
        views.append(dict(buffer=0, byteOffset=off, byteLength=len(data), target=target))
        bufs.append(data + b'\0' * pad); off += len(data) + pad
        accs.append(dict(bufferView=len(views) - 1, componentType=ctype, count=count, type=kind, **extra))
        return len(accs) - 1
    for name, (pos, col, tri) in nodes.items():
        if not len(tri):
            continue
        p = add(np.ascontiguousarray(pos, np.float32), 34962, 5126, 'VEC3', len(pos),
                min=pos.min(axis=0).tolist(), max=pos.max(axis=0).tolist())
        c = add(np.clip(np.round(col * 255), 0, 255).astype(np.uint8), 34962, 5121, 'VEC4', len(col), normalized=True)
        small = len(pos) < 65536
        i = add(tri.astype(np.uint16 if small else np.uint32).ravel(), 34963, 5123 if small else 5125, 'SCALAR', tri.size)
        meshes.append(dict(name=name, primitives=[dict(attributes=dict(POSITION=p, COLOR_0=c), indices=i, mode=4)]))
        gnodes.append(dict(name=name, mesh=len(meshes) - 1))
    binb = b''.join(bufs)
    js = json.dumps(dict(asset=dict(version='2.0', generator='dscons-trang-xem-3d'), scene=0,
                         scenes=[dict(nodes=list(range(len(gnodes))))], nodes=gnodes, meshes=meshes, accessors=accs,
                         bufferViews=views, buffers=[dict(byteLength=len(binb))]), separators=(',', ':')).encode()
    js += b' ' * ((-len(js)) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binb)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binb), 0x004E4942)); f.write(binb)
    return os.path.getsize(path)


def group_of(name):
    return name.split('__')[0]


def bounds(nodes, groups):
    pts = [p for n, (p, _, _) in nodes.items() if group_of(n) in groups and len(p)]
    if not pts:
        return None
    a = np.concatenate(pts)
    return a.min(axis=0).tolist(), a.max(axis=0).tolist()


def views_for(lo, hi):
    """Saved views (eye and target, mm): whole model from a corner, from above, from the front."""
    lo, hi = np.array(lo), np.array(hi)
    c = (lo + hi) / 2; r = float(np.linalg.norm(hi - lo)) / 2
    def v(ten, d):
        d = np.array(d, float); d /= np.linalg.norm(d)
        return dict(ten=ten, mat=[round(x) for x in (c + d * r * 2.4)], nhin=[round(x) for x in c])
    return [v('Tổng thể', (-0.75, -1.0, 0.8)), v('Từ trên', (0.0, -0.02, 1.0)), v('Phía trước', (0.0, -1.0, 0.25))]


def elements(readback, offset):
    """Per MEP element of the readback: box in scene mm and the facts shown on tap."""
    detail = [e for b in json.load(open(os.path.join(readback, 'mep-element-detail.json'), encoding='utf-8')) for e in b['elements']]
    cat = json.load(open(os.path.join(readback, 'model-element-catalog.json'), encoding='utf-8'))
    level = {i['id']: i.get('level_name') for i in cat['items'] if i.get('source_id') == 'host'}
    rows = {}
    pt = os.path.join(readback, 'phan-tu.csv')
    if os.path.exists(pt):
        with open(pt, encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                if r.get('nguon') == 'host' and r.get('element_id', '').isdigit():
                    rows[int(r['element_id'])] = r
    off = np.array(offset, float)
    out = []
    for e in detail:
        bb = e.get('bounding_box')
        if not bb:
            continue
        lo = np.array([bb['min'][k + '_mm'] for k in 'xyz']) - off
        hi = np.array([bb['max'][k + '_mm'] for k in 'xyz']) - off
        prm = e.get('parameters') or {}
        r = rows.get(e['id'], {})
        out.append(dict(
            id=e['id'], loai=e.get('category'), ho=r.get('family') or None, kieu=e.get('family_or_type') or e.get('name'),
            he=e.get('system_name'), tang=level.get(e['id']), mau=r.get('mau') or None,
            hop=[round(float(x), 1) for x in (*lo, *hi)],
            thong_so=[[k, str(prm[k])] for k in PARAMS if prm.get(k) not in (None, '', 'None')]))
    floors = defaultdict(list)
    for i in cat['items']:
        b = i.get('bounding_box_mm')
        if i.get('source_id') == 'host' and i.get('level_name') and b:
            floors[i['level_name']].append(b['min'][2] - off[2])
    tang = sorted(({'ten': k, 'z': round(float(np.percentile(v, 5)))} for k, v in floors.items()), key=lambda t: t['z'])
    return out, tang


def copy_if_missing(src, dst, force):
    if force or not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        return True
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--glb', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--readback')
    ap.add_argument('--geometry-check')
    ap.add_argument('--tieu-de', default='Mô hình Cơ Điện')
    ap.add_argument('--ghi-de-trang', action='store_true')
    ap.add_argument('--khong-thong-so', action='store_true', help='no readback: the page shows no parameters on tap')
    a = ap.parse_args(argv)
    if not os.path.isfile(a.glb):
        sys.exit(f'không thấy tệp mô hình: {a.glb}')
    if not os.path.isfile(THREE):
        sys.exit(f'không thấy three.js của skill dscons-video-mep-filter ở {THREE}: skill đó phải nằm cạnh skill này')
    here = os.path.dirname(os.path.abspath(a.glb))
    readback = a.readback or os.path.join(here, 'revit-readback')
    gcheck = a.geometry_check or os.path.join(here, 'geometry-check.json')
    if not a.khong_thong_so:
        need = [p for p in (os.path.join(readback, 'mep-element-detail.json'), os.path.join(readback, 'model-element-catalog.json'), gcheck)
                if not os.path.isfile(p)]
        if need:
            sys.exit('thiếu tệp để hiện thông số khi bấm vào thiết bị:\n  ' + '\n  '.join(need) +
                     '\n(chỉ ra bằng --readback / --geometry-check, hoặc chạy với --khong-thong-so)')

    nodes = read_glb(a.glb)
    out = os.path.abspath(a.out)
    data = os.path.join(out, 'du-lieu')
    os.makedirs(data, exist_ok=True)
    copied = [f for f in sorted(os.listdir(TEMPLATE)) if copy_if_missing(os.path.join(TEMPLATE, f), os.path.join(out, f), a.ghi_de_trang)]
    copy_if_missing(THREE, os.path.join(out, 'lib', 'three.module.js'), a.ghi_de_trang)

    size = write_light_glb(os.path.join(data, 'mo-hinh.glb'), nodes)
    box = bounds(nodes, MEP) or bounds(nodes, MEP + CONTEXT)
    whole = bounds(nodes, MEP + CONTEXT)
    things, floors = ([], [])
    if not a.khong_thong_so:
        offset = json.load(open(gcheck, encoding='utf-8'))['scene_origin_offset_mm']
        things, floors = elements(readback, offset)
    groups = sorted({group_of(n) for n in nodes}, key=lambda g: (MEP + CONTEXT).index(g) if g in MEP + CONTEXT else 99)
    info = dict(tieu_de=a.tieu_de, nhom=groups, khung=box, ca_mo_hinh=whole, tang=floors, goc_nhin=views_for(*box),
                co_thong_so=bool(things))
    with open(os.path.join(data, 'mo-hinh.json'), 'w', encoding='utf-8') as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    with open(os.path.join(data, 'thiet-bi.json'), 'w', encoding='utf-8') as f:
        json.dump(things, f, ensure_ascii=False, separators=(',', ':'))
    print(f'✓ {out}')
    print(f'  mô hình: {os.path.getsize(a.glb) / 1e6:.1f} MB -> {size / 1e6:.1f} MB · {len(groups)} nhóm · '
          f'{len(things)} phần tử có thông số · {len(floors)} tầng')
    if copied:
        print('  đã chép trang mẫu: ' + ', '.join(copied))
    print(f'  mở: python "{os.path.join(HERE, "mo_trang.py")}" "{out}"')


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
