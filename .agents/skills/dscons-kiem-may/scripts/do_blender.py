"""Time a few small renders inside Blender, for the machine check (kiem_may.py runs this; it is not run by hand).

    blender --gpu-backend opengl -b --factory-startup -P do_blender.py -- --out <ket-qua.json> [--glb <model-color.glb>]
        [--res 1920x1080] [--khung 4] [--cycles-res 960x540] [--cycles-samples 32] [--khong-cycles]

- Scene: the model-color.glb of the user's project when given (the real load), else a small built-in scene of pipes,
  ducts, a slab and walls (light, so the time is a lower bound).
- EEVEE: renders --khung frames at --res, each timed; the first one also compiles shaders, so kiem_may.py leaves it out.
- Cycles: one frame at --cycles-res and --cycles-samples, on the graphics card when Blender finds one, else the CPU.
- Writes only the JSON result and the frames in a temporary folder it deletes; never saves a .blend.
"""
import json, math, os, shutil, sys, tempfile, time

import bpy
from mathutils import Vector


def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    o = {'out': None, 'glb': None, 'res': '1920x1080', 'khung': 4, 'cycles_res': '960x540', 'cycles_samples': 32,
         'cycles': True}
    i = 0
    while i < len(argv):
        k = argv[i]
        if k == '--khong-cycles':
            o['cycles'] = False
            i += 1
            continue
        if i + 1 >= len(argv):
            raise SystemExit(f'thiếu giá trị sau {k}')
        v = argv[i + 1]
        if k == '--out':
            o['out'] = v
        elif k == '--glb':
            o['glb'] = v
        elif k == '--res':
            o['res'] = v
        elif k == '--khung':
            o['khung'] = max(2, min(12, int(v)))
        elif k == '--cycles-res':
            o['cycles_res'] = v
        elif k == '--cycles-samples':
            o['cycles_samples'] = max(1, min(4096, int(v)))
        else:
            raise SystemExit(f'không hiểu {k}')
        i += 2
    if not o['out']:
        raise SystemExit('cần --out <tệp json>')
    return o


def wh(text):
    w, h = (int(x) for x in text.lower().split('x'))
    if not (64 <= w <= 8192 and 64 <= h <= 8192):
        raise SystemExit(f'cỡ ảnh không hợp lệ: {text}')
    return w, h


def material(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*rgb, 1)
        bsdf.inputs['Roughness'].default_value = 0.5
    return m


def built_in_scene():
    """About 300 pipes and ducts over a slab, a few walls: a light stand-in for one MEP floor."""
    mats = [material(n, c) for n, c in (('ong-gio', (0.2, 0.55, 0.85)), ('nuoc-lanh', (0.1, 0.7, 0.3)),
                                        ('chua-chay', (0.85, 0.15, 0.1)), ('dien', (0.95, 0.75, 0.1)))]
    grey = material('kien-truc', (0.75, 0.75, 0.75))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.1))
    slab = bpy.context.object
    slab.scale = (40, 24, 0.2)
    slab.data.materials.append(grey)
    for k in range(6):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-18 + k * 7.2, 0, 1.6))
        w = bpy.context.object
        w.scale = (0.2, 20, 3.2)
        w.data.materials.append(grey)
    n = 0
    for row in range(12):
        for seg in range(25):
            m = mats[row % 4]
            x = -19 + seg * 1.6
            y = -10 + row * 1.8
            z = 2.6 + (row % 3) * 0.25
            if row % 4 == 0:
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
                o = bpy.context.object
                o.scale = (1.5, 0.5, 0.35)
            else:
                bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.08 + 0.03 * (row % 3), depth=1.5,
                                                    location=(x, y, z), rotation=(0, math.pi / 2, 0))
                o = bpy.context.object
            o.data.materials.append(m)
            n += 1
    return n


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    for o in new:   # model-color.glb is in millimetres
        o.scale = tuple(s * 0.001 for s in o.scale)
    bpy.context.view_layer.update()
    return len(new)


def frame_all():
    pts = []
    for o in bpy.data.objects:
        if o.type == 'MESH':
            for c in o.bound_box:
                pts.append(o.matrix_world @ Vector(c))
    if not pts:
        return (0, 0, 0), 10.0
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    mid = tuple((a + b) / 2 for a, b in zip(lo, hi))
    size = max(hi[i] - lo[i] for i in range(3)) or 10.0
    return mid, size


def camera_and_light():
    mid, size = frame_all()
    cam_data = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_data)
    bpy.context.scene.collection.objects.link(cam)
    d = size * 1.1
    cam.location = (mid[0] + d * 0.7, mid[1] - d * 0.7, mid[2] + d * 0.55)
    direction = Vector(mid) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam_data.clip_end = max(1000.0, size * 10)
    bpy.context.scene.camera = cam
    sun_data = bpy.data.lights.new('nang', 'SUN')
    sun_data.energy = 3.0
    sun = bpy.data.objects.new('nang', sun_data)
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    bpy.context.scene.collection.objects.link(sun)


def eevee_name():
    items = bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()
    return 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in items else 'BLENDER_EEVEE'


def cycles_device():
    """'GPU' with the backend name when Blender sees a graphics card for Cycles, else ('CPU', '')."""
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
    except KeyError:
        return 'CPU', ''
    for backend in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == backend]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == backend
            return 'GPU', backend
    prefs.compute_device_type = 'NONE'
    return 'CPU', ''


def render_once(folder, name):
    scene = bpy.context.scene
    scene.render.filepath = os.path.join(folder, name)
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - t, 3)


def main():
    o = args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    if o['glb'] and os.path.isfile(o['glb']):
        nguon, so = 'model-color.glb', import_glb(o['glb'])
    else:
        nguon, so = 'cảnh tối thiểu có sẵn trong skill', built_in_scene()
    camera_and_light()
    world = bpy.data.worlds.new('nen')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.88, 0.95, 1)
    scene.world = world
    scene.render.image_settings.file_format = 'PNG'
    folder = tempfile.mkdtemp(prefix='kiem-may-')
    res = {'blender': bpy.app.version_string, 'nguon_canh': nguon, 'so_doi_tuong': so}
    try:
        w, h = wh(o['res'])
        scene.render.engine = eevee_name()
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
        res['eevee'] = {'res': [w, h], 'giay_moi_khung': []}
        for i in range(o['khung']):
            scene.frame_set(i + 1)
            res['eevee']['giay_moi_khung'].append(render_once(folder, f'eevee-{i + 1:02d}.png'))
            print(f'EEVEE khung {i + 1}: {res["eevee"]["giay_moi_khung"][-1]} s', flush=True)
        if o['cycles']:
            cw, ch = wh(o['cycles_res'])
            scene.render.engine = 'CYCLES'
            dev, backend = cycles_device()
            scene.cycles.device = dev
            scene.cycles.samples = o['cycles_samples']
            scene.render.resolution_x, scene.render.resolution_y = cw, ch
            giay = render_once(folder, 'cycles.png')
            res['cycles'] = {'res': [cw, ch], 'samples': o['cycles_samples'], 'thiet_bi': dev, 'kieu': backend, 'giay': giay}
            print(f'Cycles {cw}x{ch} {o["cycles_samples"]} mẫu ({dev} {backend}): {giay} s', flush=True)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    with open(o['out'], 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:   # the caller reads the exit code and this line
        print(f'LỖI trong Blender: {e}', file=sys.stderr, flush=True)
        sys.exit(1)
