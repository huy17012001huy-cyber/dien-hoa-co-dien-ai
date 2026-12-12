"""Still images (and posters) of an MEP model in Revit's filter colours, rendered headless by Blender (5.x):

    blender --gpu-backend opengl -b --factory-startup -P anh_tinh.py -- --glb <model-color.glb> --out-dir <02 SAN PHAM/ANH>
        [--ten tang-5] [--goc goc-3-4[,tren,truoc,ben,goc-3-4-b,quay]] [--huong 225 --cao 35] [--zoom 1.0]
        [--mat x,y,z --nhin x,y,z] [--fov 40] [--size 1920x1080] [--engine EEVEE|CYCLES] [--samples N] [--thiet-bi GPU|CPU]
        [--thu] [--mo-tuong 0.6] [--cat-z auto|none|<mm>] [--an air,elec | --chi water] [--tran] [--khung he|tat-ca]
        [--nen troi|trang|trong] [--logo none|tu-dong|duong|am] [--logo-rong 0.16] [--anh-sang mem|nang]

- model-color.glb comes from dscons-video-mep-filter (tools/build_scene_color.py): one node per group (context_arc,
  context_str, context_ceil, air, chw, water, fire, elec; "__t" = see-through), positions in mm, Z up, COLOR_0 = the
  colour the Revit view shows. Coordinates given here (--mat, --nhin, --cat-z) are in the same mm.
- --goc renders several views in one run (batch); each image is <ten>_<goc>_<WxH>[_thu].png with a .json beside it that
  records the camera, so a view can be repeated or nudged (--mat/--nhin from the .json).
- --thu: quick test (40 % size, few samples), suffix _thu. Look at it before the full size.
- Engines: EEVEE (fast, needs a graphics card), CYCLES (slower, nicer light for posters; --thiet-bi CPU without a
  suitable card). Engine settings come from dscons-video-mep-blender's render.py (reused, not copied).
- No logo by default (--logo none): the student's images are theirs. Asked for the DSCons logo, --logo tu-dong (or
  duong / am) lays the official PNG of ../assets over after the render, pixel for pixel: never drawn in the scene, so
  colour management does not change its colours.
Outside Blender only the pure helpers load (scripts/tests).
"""
import argparse, json, math, os, struct, sys, unicodedata

try:
    import bpy
    from mathutils import Vector
except ImportError:   # outside Blender: the pure helpers only
    bpy = None

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
ASSETS = os.path.join(SKILL, 'assets')
LOGO = {'duong': '07_DSCons_XepNgang_DuongBan_KhongNen.png', 'am': '09_DSCons_XepNgang_AmBan-Trang_KhongNen.png'}
# the engine settings of the video skill (EEVEE samples, Cycles device and denoise), reused
RENDER_PY = os.path.join(os.path.dirname(SKILL), 'dscons-video-mep-blender', 'assets', 'blender')
MM = 0.001
CONTEXT = ('context_arc', 'context_str', 'context_ceil')
MEP = ('air', 'chw', 'water', 'fire', 'elec')
# preset views: (azimuth from +X counter-clockwise, elevation), degrees; 'tren' is a top view (orthographic)
VIEWS = {'goc-3-4': (-125, 35), 'goc-3-4-b': (55, 35), 'truoc': (-90, 12), 'ben': (180, 12), 'tren': (0, 90)}


def parse(argv):
    a = argparse.ArgumentParser(prog='anh_tinh.py')
    a.add_argument('--glb', required=True)
    a.add_argument('--out-dir', required=True)
    a.add_argument('--ten', default='anh')
    a.add_argument('--goc', default='goc-3-4')
    a.add_argument('--huong', type=float, default=225.0)
    a.add_argument('--cao', type=float, default=35.0)
    a.add_argument('--zoom', type=float, default=1.0)
    a.add_argument('--mat'); a.add_argument('--nhin')
    a.add_argument('--fov', type=float, default=40.0)
    a.add_argument('--size', default='1920x1080')
    a.add_argument('--engine', default='EEVEE', type=str.upper, choices=('EEVEE', 'CYCLES'))
    a.add_argument('--samples', type=int, default=0)
    a.add_argument('--thiet-bi', default='GPU', type=str.upper, choices=('GPU', 'CPU'))
    a.add_argument('--thu', action='store_true')
    a.add_argument('--mo-tuong', type=float, default=0.6)
    a.add_argument('--cat-z', default='auto')
    a.add_argument('--an', default='')
    a.add_argument('--chi', default='')
    a.add_argument('--tran', action='store_true')
    a.add_argument('--khung', default='he', choices=('he', 'tat-ca'))
    a.add_argument('--nen', default='troi', choices=('troi', 'trang', 'trong'))
    a.add_argument('--logo', default='none', choices=('none', 'tu-dong', 'duong', 'am'))
    a.add_argument('--logo-rong', type=float, default=0.16)
    a.add_argument('--anh-sang', default='mem', choices=('mem', 'nang'))
    o = a.parse_args(argv)
    o.size = parse_size(o.size)
    o.goc = [g.strip() for g in o.goc.split(',') if g.strip()]
    for g in o.goc:
        if g not in VIEWS and g not in ('quay', 'rieng'):
            a.error(f'--goc {g!r}: dùng {", ".join(list(VIEWS) + ["quay", "rieng"])}')
    if (o.mat is None) != (o.nhin is None):
        a.error('--mat và --nhin đi cùng nhau')
    if o.mat:
        o.mat, o.nhin = vec3(o.mat), vec3(o.nhin)
        o.goc = ['rieng']
    if not 0 <= o.mo_tuong <= 1:
        a.error('--mo-tuong từ 0 (đặc) đến 1 (ẩn hẳn)')
    return o


def parse_size(s):
    w, h = (int(v) for v in str(s).lower().split('x'))
    if not (16 <= w <= 16384 and 16 <= h <= 16384):
        raise ValueError(f'size {s}: 16..16384 px each side')
    return w, h


def vec3(s):
    v = [float(x) for x in str(s).split(',')]
    if len(v) != 3:
        raise ValueError(f'{s!r}: cần x,y,z (mm)')
    return v


def slug(s):
    """A file-name-safe form of a Vietnamese name: no accents, lowercase, hyphens."""
    s = unicodedata.normalize('NFD', s.replace('đ', 'd').replace('Đ', 'D'))
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()
    out = ''.join(c if c.isascii() and c.isalnum() else '-' for c in s)
    return '-'.join(p for p in out.split('-') if p) or 'anh'


def file_name(ten, goc, size, thu):
    return f'{slug(ten)}_{goc}_{size[0]}x{size[1]}{"_thu" if thu else ""}.png'


def read_glb(path):
    """[(node name, positions mm (n,3), colours RGBA (n,4), triangles (m,3))] of a model-color.glb (as build_scene.py)."""
    b = open(path, 'rb').read()
    if b[:4] != b'glTF':
        raise ValueError(f'{path}: not a .glb file')
    n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n])
    base = 20 + n + 8
    def view(a, dtype, k):
        acc = g['accessors'][a]; bv = g['bufferViews'][acc['bufferView']]
        return np.frombuffer(b, dtype, acc['count'] * k, base + bv.get('byteOffset', 0))
    out = []
    for node in g['nodes']:
        tri = g['meshes'][node['mesh']]['primitives'][0]
        at = tri['attributes']
        if 'COLOR_0' not in at:
            raise ValueError(f'{path}: node {node.get("name")} has no COLOR_0: make it with build_scene_color.py')
        out.append((node['name'], view(at['POSITION'], np.float32, 3).reshape(-1, 3),
                    view(at['COLOR_0'], np.float32, 4).reshape(-1, 4), view(tri['indices'], np.uint32, 1).reshape(-1, 3)))
    return out


def group_of(name):
    return name.split('__')[0]


def keep(group, an, chi, tran):
    """Whether a group is drawn: --chi lists the only MEP systems shown, --an the ones hidden; ceilings only with --tran."""
    if group == 'context_ceil' and not tran:
        return False
    if group in CONTEXT:
        return group not in an
    return group not in an and (not chi or group in chi)


def bounds(nodes, groups):
    pts = [p for name, p, _, _ in nodes if group_of(name) in groups and len(p)]
    if not pts:
        return None
    allp = np.concatenate(pts)
    return allp.min(axis=0), allp.max(axis=0)


def auto_cut(nodes):
    """Section height (mm) for 'auto': 85 % up the MEP systems, so slabs and roofs above them are cut away."""
    b = bounds(nodes, MEP)
    if b is None:
        return None
    return float(b[0][2] + 0.85 * (b[1][2] - b[0][2]))


def camera_for(lo, hi, az, el, fov, zoom):
    """Eye and target (mm) looking at the box lo..hi from azimuth az, elevation el (degrees), the whole box in view."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c = (lo + hi) / 2
    r = float(np.linalg.norm(hi - lo)) / 2
    d = r / math.sin(math.radians(fov) / 2) * zoom
    a, e = math.radians(az), math.radians(el)
    eye = c + d * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    return eye.tolist(), c.tolist()


def logo_box(w, h, width_share):
    """(x, y, lw, lh) of the logo, bottom right, in image pixels from the bottom left (Blender's pixel order)."""
    lw = max(96, int(w * width_share))
    lh = int(round(lw * 2000 / 6624))   # the official horizontal logo is 6624 x 2000
    m = max(12, int(min(w, h) * 0.035))
    return w - lw - m, m, lw, lh


def blend_over(base, top, x, y):
    """Alpha-over top (h,w,4) onto base (H,W,4) at x, y; both 0..1, straight alpha."""
    h, w = top.shape[:2]
    reg = base[y:y + h, x:x + w]
    a = top[..., 3:4]
    reg[..., :3] = top[..., :3] * a + reg[..., :3] * (1 - a)
    reg[..., 3:4] = a + reg[..., 3:4] * (1 - a)
    return base


# ---- Blender ---------------------------------------------------------------------------------------------------------
def make_mesh(name, pos, col, tri):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(pos)); me.vertices.foreach_set('co', (pos * MM).astype(np.float32).ravel())
    me.loops.add(tri.size); me.loops.foreach_set('vertex_index', tri.astype(np.int32).ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set('loop_start', np.arange(0, tri.size, 3, dtype=np.int32))
    me.update(); me.validate(clean_customdata=False)
    c = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', col.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.zeros(len(tri), bool))
    return me


def material(name, group, see_through, ghost, cut_m):
    """Matte, the Revit colour; architecture and structure fade by ghost and vanish above cut_m (metres)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    # faded walls and floors blend smoothly; dithering leaves a grainy cloud where a floor is seen face on (top views)
    mat.surface_render_method = 'BLENDED' if (group in CONTEXT and ghost > 0) or see_through else 'DITHERED'
    mat.use_transparent_shadow = False   # opaque shadows: transparent ones make EEVEE much slower indoors
    t = mat.node_tree; n = t.nodes; n.clear(); L = t.links.new
    col = n.new('ShaderNodeAttribute'); col.attribute_type = 'GEOMETRY'; col.attribute_name = 'col'
    bsdf = n.new('ShaderNodeBsdfPrincipled')
    L(col.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.8 if group in CONTEXT else 0.55
    alpha = col.outputs['Alpha'] if see_through else None
    if group in CONTEXT and ghost > 0:
        fade = n.new('ShaderNodeMath'); fade.operation = 'MULTIPLY'
        fade.inputs[1].default_value = 1.0 - ghost
        if alpha is not None:
            L(alpha, fade.inputs[0])
        else:
            fade.inputs[0].default_value = 1.0
        alpha = fade.outputs[0]
    if alpha is not None:
        L(alpha, bsdf.inputs['Alpha'])
    surface = bsdf.outputs[0]
    if group in CONTEXT and cut_m is not None:   # section: what lies above the cut is not drawn
        sep = n.new('ShaderNodeSeparateXYZ'); L(n.new('ShaderNodeNewGeometry').outputs['Position'], sep.inputs[0])
        below = n.new('ShaderNodeMath'); below.operation = 'LESS_THAN'; below.inputs[1].default_value = cut_m
        L(sep.outputs['Z'], below.inputs[0])
        mix = n.new('ShaderNodeMixShader'); L(below.outputs[0], mix.inputs['Fac'])
        L(n.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1]); L(surface, mix.inputs[2])
        surface = mix.outputs[0]
    L(surface, n.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return mat


def build(o, nodes, cut_mm):
    sc = bpy.context.scene
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    an = {g.strip() for g in o.an.split(',') if g.strip()}
    chi = {g.strip() for g in o.chi.split(',') if g.strip()}
    cut_m = None if cut_mm is None else cut_mm * MM
    for name, pos, col, tri in nodes:
        g = group_of(name)
        if not keep(g, an, chi, o.tran) or not len(tri):
            continue
        ob = bpy.data.objects.new(name, make_mesh(name, pos, col, tri))
        sc.collection.objects.link(ob)
        ob.data.materials.append(material(name, g, name.endswith('__t'), o.mo_tuong if g in CONTEXT else 0.0, cut_m))
        if g in CONTEXT and (name.endswith('__t') or o.mo_tuong >= 0.5):
            ob.visible_shadow = False   # faded walls and glass do not darken the systems
    lo, _ = bounds(nodes, CONTEXT + MEP)
    # ground under the model
    bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 0, float(lo[2]) * MM - 0.02))
    gr = bpy.context.active_object; gr.name = 'ground'
    gm = bpy.data.materials.new('ground'); gm.use_nodes = True
    p = gm.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (0.78, 0.8, 0.8, 1); p.inputs['Roughness'].default_value = 0.95
    gr.data.materials.append(gm)
    # sky and sun (as build_scene.py); a wide sun disc gives soft shadows
    sun_dir = Vector((-0.7, -1, 1.1)).normalized()
    w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True
    wn = w.node_tree.nodes; wn.clear()
    bg = wn.new('ShaderNodeBackground')
    if o.nen == 'trang':
        bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = 0.9
    else:
        sky = wn.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
        sky.sun_elevation = math.asin(sun_dir.z); sky.sun_rotation = math.atan2(sun_dir.y, sun_dir.x) - math.pi / 2
        sky.sun_disc = False
        bg.inputs['Strength'].default_value = 0.14
        w.node_tree.links.new(sky.outputs[0], bg.inputs[0])
    w.node_tree.links.new(bg.outputs[0], wn.new('ShaderNodeOutputWorld').inputs[0])
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    soft = o.anh_sang == 'mem'
    sun.data.energy = 3.5 if soft else 5.5
    sun.data.angle = math.radians(12 if soft else 1.5)
    sun.data.color = (1.0, 0.97, 0.92)
    sun.rotation_mode = 'QUATERNION'; sun.rotation_quaternion = (-sun_dir).to_track_quat('-Z', 'Y')
    sc.render.film_transparent = o.nen == 'trong'
    for vt in ('Khronos PBR Neutral', 'AgX', 'Standard'):   # keeps Revit's filter colours recognisable
        try:
            sc.view_settings.view_transform = vt; break
        except TypeError:
            continue
    sc.view_settings.exposure = -0.4 if o.nen != 'trang' else -0.2
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
    cam.data.clip_start = 0.05; cam.data.clip_end = 6000
    cam.rotation_mode = 'QUATERNION'
    return cam


def place(cam, o, goc, box):
    lo, hi = box
    if goc == 'rieng':
        eye, target = o.mat, o.nhin
    elif goc == 'tren':
        c = (np.asarray(lo) + np.asarray(hi)) / 2
        eye, target = [c[0], c[1], hi[2] + 50000], c.tolist()
    else:
        az, el = (o.huong, o.cao) if goc == 'quay' else VIEWS[goc]
        eye, target = camera_for(lo, hi, az, el, o.fov, o.zoom)
    d = Vector(target) - Vector(eye)
    cam.location = Vector(eye) * MM
    cam.rotation_quaternion = d.to_track_quat('-Z', 'Y') if goc != 'tren' else Vector((0, 0, -1)).to_track_quat('-Z', 'Y')
    if goc == 'tren':
        cam.data.type = 'ORTHO'
        w, h = o.size
        span = max((hi[0] - lo[0]) * h / w, hi[1] - lo[1]) * 1.08 * o.zoom
        cam.data.sensor_fit = 'VERTICAL'; cam.data.ortho_scale = span * MM
    else:
        cam.data.type = 'PERSP'
        cam.data.lens = 12 / math.tan(math.radians(o.fov) / 2)
    return dict(eye_mm=[round(float(v), 1) for v in eye], target_mm=[round(float(v), 1) for v in target], fov=o.fov,
                ortho=goc == 'tren')


def add_logo(path, choice, share):
    img = bpy.data.images.load(path)
    W, H = img.size
    px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    x, y, lw, lh = logo_box(W, H, share)
    if choice == 'tu-dong':   # the corner's brightness picks the positive or the white logo
        reg = px[y:y + lh, x:x + lw, :3]
        choice = 'duong' if float((reg @ np.array([0.2126, 0.7152, 0.0722])).mean()) > 0.45 else 'am'
    logo = bpy.data.images.load(os.path.join(ASSETS, LOGO[choice]))
    logo.scale(lw, lh)
    lp = np.empty(lw * lh * 4, np.float32); logo.pixels.foreach_get(lp)
    blend_over(px, lp.reshape(lh, lw, 4), x, y)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path; img.file_format = 'PNG'
    img.save()
    return choice


def main(argv):
    o = parse(argv)
    sys.dont_write_bytecode = True   # no compiled-cache folder left in the other skill's folder
    sys.path.insert(0, RENDER_PY)
    try:
        import render as video_render   # dscons-video-mep-blender: engine settings
    except ImportError:
        sys.exit(f'không thấy render.py của skill dscons-video-mep-blender ở {RENDER_PY}: skill đó phải nằm cạnh skill này')
    nodes = read_glb(o.glb)
    cut = None if o.cat_z == 'none' else (auto_cut(nodes) if o.cat_z == 'auto' else float(o.cat_z))
    box = bounds(nodes, MEP if o.khung == 'he' else CONTEXT + MEP) or bounds(nodes, CONTEXT + MEP)
    if box is None:
        sys.exit('mô hình trống: không có nhóm nào trong tệp glb')
    sc = bpy.context.scene
    cam = build(o, nodes, cut)
    sc.render.resolution_x, sc.render.resolution_y = o.size
    sc.render.resolution_percentage = 40 if o.thu else 100
    samples = o.samples or ((8 if o.engine == 'EEVEE' else 16) if o.thu else 0)
    video_render.setup(sc, o.engine, samples, o.thiet_bi)
    sc.render.image_settings.color_mode = 'RGBA' if o.nen == 'trong' else 'RGB'
    os.makedirs(o.out_dir, exist_ok=True)
    import time
    for goc in o.goc:
        info = place(cam, o, goc, box)
        path = os.path.join(os.path.abspath(o.out_dir), file_name(o.ten, goc, o.size, o.thu))
        sc.render.filepath = path
        t = time.time()
        bpy.ops.render.render(write_still=True)
        logo = add_logo(path, o.logo, o.logo_rong) if o.logo != 'none' else 'none'
        info.update(file=os.path.basename(path), engine=o.engine, samples=samples or 'mac-dinh', size=o.size,
                    thu=o.thu, cat_z_mm=cut, mo_tuong=o.mo_tuong, an=o.an, chi=o.chi, nen=o.nen, logo=logo,
                    giay=round(time.time() - t, 1))
        with open(path[:-4] + '.json', 'w', encoding='utf-8') as f:
            json.dump(info, f, ensure_ascii=False, indent=1)
        print(f'ANH {path} {info["giay"]}s', flush=True)


if bpy is not None and __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
