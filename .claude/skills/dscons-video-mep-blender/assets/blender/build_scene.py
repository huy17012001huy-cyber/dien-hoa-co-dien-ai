"""Build the Blender scene of a film from the three.js page's TRACK, for EEVEE and Cycles (Blender 5.3, run headless):

    blender -b --factory-startup -P build_scene.py -- --track renders/l5-track.json --look revit --out renders/blender/l5-revit.blend

- Geometry and colours from video/model-color.glb (per group, the colour Revit shows and a growth order per vertex).
- Everything the page animates is a keyframed custom property on each group object, read by the material:
  prog (growth), sat (0 = black and white), grey (ARC/STR to one grey), ghost (ARC/STR fade), cutz (m, ARC/STR only), box x0 y0 x1 y1 (m);
  a system lifted as its own layer (TRACK lift, mm) is keyframed on the object's location z.
- The camera follows the page's eye/target/fov frame by frame; texts are laid over later (l5-overlay).
- One look only (revit): every element in the exact colour the view's filters give it, matte, no metallic sheen. The real-
  material and hybrid looks were dropped: they greyed the flex ducts and made the systems hard to tell apart.
"""
import json, math, os, struct, sys
import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # studio/
MM = 0.001
SPAN = 0.18   # as scene-color.js: share of a group's growth window one element takes to grow
GREY = 0.62
SUN_DIR = Vector((-0.7, -1, 1.1)).normalized()   # towards the sun, as the three.js realistic look
NO = 1e6      # "no cut" in metres



def args():
    a = sys.argv[sys.argv.index('--') + 1:]
    return {a[i].lstrip('-'): a[i + 1] for i in range(0, len(a), 2)}


def read_glb(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n])
    base = 20 + n + 8
    def view(a, dtype, k):
        acc = g['accessors'][a]; bv = g['bufferViews'][acc['bufferView']]
        return np.frombuffer(b, dtype, acc['count'] * k, base + bv['byteOffset'])
    out = []
    for node in g['nodes']:
        tri = g['meshes'][node['mesh']]['primitives'][0]
        at = tri['attributes']
        out.append((node['name'], view(at['POSITION'], np.float32, 3).reshape(-1, 3), view(at['COLOR_0'], np.float32, 4).reshape(-1, 4),
                    view(at['_GROW'], np.float32, 2).reshape(-1, 2), view(tri['indices'], np.uint32, 1).reshape(-1, 3)))
    return out


def make_mesh(name, pos, col, grow, tri):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(pos)); me.vertices.foreach_set('co', (pos * MM).astype(np.float32).ravel())
    me.loops.add(tri.size); me.loops.foreach_set('vertex_index', tri.astype(np.int32).ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set('loop_start', np.arange(0, tri.size, 3, dtype=np.int32))
    me.update(); me.validate(clean_customdata=False)
    c = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', col.astype(np.float32).ravel())
    g = me.attributes.new('grow', 'FLOAT2', 'POINT'); g.data.foreach_set('vector', grow.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.zeros(len(tri), bool))
    return me


class Nodes:
    """Small helper to wire a material's node tree."""
    def __init__(self, mat):
        self.t = mat.node_tree; self.n = self.t.nodes; self.l = self.t.links
        self.n.clear()
    def new(self, kind, **kw):
        node = self.n.new(kind)
        for k, v in kw.items():
            setattr(node, k, v)
        return node
    def link(self, a, b):
        self.l.new(a, b)
    def math(self, op, a, b=None, clamp=False):
        m = self.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: self.link(v, m.inputs[i])
        return m.outputs[0]
    def prop(self, name):
        return self.new('ShaderNodeAttribute', attribute_type='OBJECT', attribute_name=name).outputs['Fac']


def material(name, group, transparent, look):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = 'DITHERED'
    # opaque shadows: a transparent-shadow material makes EEVEE redraw every shadow map on every sample, 5-10x slower on
    # close interior views. What must not shade (hidden or not yet grown) is switched off per frame on the object instead.
    mat.use_transparent_shadow = False
    N = Nodes(mat)
    col = N.new('ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='col')
    grow = N.new('ShaderNodeSeparateXYZ'); N.link(N.new('ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='grow').outputs['Vector'], grow.inputs[0])
    pos = N.new('ShaderNodeSeparateXYZ'); N.link(N.new('ShaderNodeNewGeometry').outputs['Position'], pos.inputs[0])
    prog = N.prop('prog')
    # grown: prog > 0 and the vertex's moment (_GROW.x, 0..1) has been reached
    grown = N.math('MULTIPLY', N.math('LESS_THAN', grow.outputs['X'], N.math('ADD', prog, 1e-4)), N.math('GREATER_THAN', prog, 0.0))
    inside = N.math('MULTIPLY', N.math('GREATER_THAN', pos.outputs['X'], N.prop('bx0')), N.math('LESS_THAN', pos.outputs['X'], N.prop('bx1')))
    inside = N.math('MULTIPLY', inside, N.math('MULTIPLY', N.math('GREATER_THAN', pos.outputs['Y'], N.prop('by0')), N.math('LESS_THAN', pos.outputs['Y'], N.prop('by1'))))
    shown = N.math('MULTIPLY', grown, inside)
    if group.startswith('context_'):
        shown = N.math('MULTIPLY', shown, N.math('LESS_THAN', pos.outputs['Z'], N.prop('cutz')))
    # colour: Revit's filter colour, then black and white by sat, then flat grey by grey
    bsdf = N.new('ShaderNodeBsdfPrincipled')
    lum = N.new('ShaderNodeRGBToBW'); N.link(col.outputs['Color'], lum.inputs[0])
    bw = N.new('ShaderNodeMix', data_type='RGBA'); N.link(N.prop('sat'), bw.inputs['Factor']); N.link(lum.outputs[0], bw.inputs['A']); N.link(col.outputs['Color'], bw.inputs['B'])
    flat = N.new('ShaderNodeMix', data_type='RGBA'); N.link(N.prop('grey'), flat.inputs['Factor']); N.link(bw.outputs['Result'], flat.inputs['A'])
    flat.inputs['B'].default_value = (GREY, GREY, GREY, 1)
    N.link(flat.outputs['Result'], bsdf.inputs['Base Color'])
    metal, rough = 0.0, (0.8 if group.startswith('context_') else 0.6)   # matte: the filter colour as Revit shows it
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    own_alpha = None
    if transparent and group == 'context_arc':           # glass: Revit's tint and transparency, mirror-smooth
        own_alpha = col.outputs['Alpha']
        bsdf.inputs['Roughness'].default_value = 0.03
        bsdf.inputs['Metallic'].default_value = 0.0
    elif transparent and group not in ('context_str',):    # see-through overrides (insulation, ...): Revit's alpha
        own_alpha = col.outputs['Alpha']
    if group.startswith('context_'):   # architecture and structure fade with the page's ghost (TRACK ghost, 0.7 at most)
        fade = N.math('SUBTRACT', 1.0, N.math('MULTIPLY', N.prop('ghost'), 0.7))
        N.link(N.math('MULTIPLY', own_alpha, fade) if own_alpha else fade, bsdf.inputs['Alpha'])
    elif own_alpha:
        N.link(own_alpha, bsdf.inputs['Alpha'])
    mix = N.new('ShaderNodeMixShader')
    N.link(shown, mix.inputs['Fac']); N.link(N.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1]); N.link(bsdf.outputs[0], mix.inputs[2])
    N.link(mix.outputs[0], N.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return mat


BUILTIN = ('location', 'hide_render', 'visible_shadow')


def keyframes(obj, path, values, index=-1):
    """One key per frame, constant between frames (values: one per frame, frame 1 = first). A custom property, or a
    built-in one (BUILTIN): with index >= 0 one axis of a vector such as location, else a switch such as hide_render."""
    if path in BUILTIN and index < 0:
        setattr(obj, path, bool(values[0])); dp = path
    elif index < 0:
        obj[path] = float(values[0]); dp = f'["{path}"]'
    else:
        getattr(obj, path)[index] = float(values[0]); dp = path
    fc = obj.animation_data_create() and None
    act = obj.animation_data.action or bpy.data.actions.new(obj.name + '_act')
    obj.animation_data.action = act
    obj.keyframe_insert(dp, index=index, frame=1)
    fcu = next(f for f in fcurves(obj) if f.data_path == dp and (index < 0 or f.array_index == index))
    fcu.keyframe_points.clear()
    fcu.keyframe_points.add(len(values))
    co = np.empty(len(values) * 2, np.float32); co[0::2] = np.arange(1, len(values) + 1); co[1::2] = values
    fcu.keyframe_points.foreach_set('co', co)
    fcu.keyframe_points.foreach_set('interpolation', np.zeros(len(values), np.int32))   # CONSTANT
    fcu.update()


def fcurves(obj):
    """F-curves of an object's action (5.x layered actions keep them in channelbags)."""
    act = obj.animation_data.action
    if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])):
        return act.fcurves
    from bpy_extras import anim_utils
    bag = anim_utils.action_get_channelbag_for_slot(act, obj.animation_data.action_slot)
    return bag.fcurves


def main():
    a = args()
    track = json.load(open(os.path.join(ROOT, a['track']), encoding='utf-8'))
    frames = track['frames']; nf = len(frames)
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc.render.resolution_x, sc.render.resolution_y = track['size']
    sc.render.fps = track['fps']
    sc.frame_start, sc.frame_end = 1, nf
    sc.unit_settings.system = 'METRIC'

    cutz = np.array([f['cutZ'] * MM if f['cutZ'] is not None else NO for f in frames])
    boxes = np.array([[v * MM for v in f['box']] if f['box'] else [-NO, -NO, NO, NO] for f in frames])
    cut_all = [f['cutZ'] * MM for f in frames if f['cutZ'] is not None]
    cut_ref = min(cut_all) if cut_all else None   # the lowest cut height the film uses (a section cut away above it)
    for name, pos, col, grow, tri in read_glb(os.path.join(ROOT, 'video', 'model-color.glb')):
        group, t = (name.split('__') + [''])[:2]
        isctx = group.startswith('context_')
        mat = material(name, group, bool(t), a['look'])
        parts = [(name, tri, False, False)]
        if isctx and cut_ref is not None:   # triangles wholly above the cut: an object of their own, switched off while cut
            up = pos[tri.reshape(-1), 2].reshape(-1, 3).min(axis=1) * MM >= cut_ref - 1e-6
            if up.any():
                parts = ([(name, tri[~up], False, False)] if not up.all() else []) + [(name + '__up', tri[up], True, False)]
        if not isctx and any((f.get('lift2') or {}).get(group, 0.0) for f in frames):   # part 1 (_GROW.y) lifts on its own: an object of its own
            p1 = grow[tri.reshape(-1), 1].reshape(-1, 3).max(axis=1) > 0.5
            if p1.any():
                parts = ([(name, tri[~p1], False, False)] if not p1.all() else []) + [(name + '__p1', tri[p1], False, True)]
        prog = np.array([f['grow'][group] for f in frames])
        for pname, ptri, upper, part1 in parts:
            obj = bpy.data.objects.new(pname, make_mesh(pname, pos, col, grow, ptri))
            sc.collection.objects.link(obj)
            obj.data.materials.append(mat)
            keyframes(obj, 'prog', prog)
            keyframes(obj, 'sat', np.array([f['sat'][group] for f in frames]))
            keyframes(obj, 'grey', np.array([f['grey'] if isctx else 0.0 for f in frames]))
            keyframes(obj, 'ghost', np.array([f['ghost'] if isctx else 0.0 for f in frames]))
            keyframes(obj, 'cutz', cutz if isctx else np.full(nf, NO))
            for i, k in enumerate(('bx0', 'by0', 'bx1', 'by1')):
                keyframes(obj, k, boxes[:, i])
            lift = np.array([((f.get('lift') or {}).get(group, 0.0) + ((f.get('lift2') or {}).get(group, 0.0) if part1 else 0.0)) * MM for f in frames])   # a system raised as its own layer
            if lift.any():
                keyframes(obj, 'location', lift, index=2)
            keyframes(obj, 'hide_render', (prog <= 0) | ((cutz <= cut_ref + 1e-6) if upper else False))
            # shadows as the page casts them: a system shades once fully grown; glass shades nothing
            sectioned = boxes[:, 0] > -NO / 2   # a section box on: the walls it hides would still shade the part left in view
            keyframes(obj, 'visible_shadow', (prog >= 1) & (not (isctx and t)) & ~(sectioned if isctx else False))

    # ground to catch the building's shadow
    bpy.ops.mesh.primitive_plane_add(size=1500, location=(12.06, 9.85, 0.2))   # 12 km made the ground flash dark on some frames (shadow pages), so keep it small
    ground = bpy.context.active_object; ground.name = 'ground'
    gm = bpy.data.materials.new('ground'); gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.62, 0.6, 0.56, 1)
    gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
    ground.data.materials.append(gm)

    # sky and sun
    w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True
    wn = w.node_tree.nodes; wn.clear()
    sky = wn.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
    elev = math.asin(SUN_DIR.z); azim = math.atan2(SUN_DIR.y, SUN_DIR.x)
    sky.sun_elevation = elev; sky.sun_rotation = azim - math.pi / 2; sky.sun_disc = False
    bg = wn.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.14
    w.node_tree.links.new(sky.outputs[0], bg.inputs[0]); w.node_tree.links.new(bg.outputs[0], wn.new('ShaderNodeOutputWorld').inputs[0])
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 5.5; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.96, 0.9)
    sun.rotation_mode = 'QUATERNION'; sun.rotation_quaternion = (-SUN_DIR).to_track_quat('-Z', 'Y')

    # camera, frame by frame
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = 0.05; cam.data.clip_end = 6000
    cam.rotation_mode = 'QUATERNION'
    eye = np.array([f['eye'] for f in frames]) * MM
    quats = np.array([tuple((Vector(f['target']) - Vector(f['eye'])).to_track_quat('-Z', 'Y')) for f in frames])
    lens = np.array([12 / math.tan(math.radians(f['fov']) / 2) for f in frames])
    cam.animation_data_create(); cam.animation_data.action = bpy.data.actions.new('cam_act')
    for path, n, data, owner in (('location', 3, eye, cam), ('rotation_quaternion', 4, quats, cam)):
        owner.keyframe_insert(path, frame=1)
        for i in range(n):
            fcu = next(f for f in fcurves(owner) if f.data_path == path and f.array_index == i)
            fcu.keyframe_points.clear(); fcu.keyframe_points.add(nf)
            co = np.empty(nf * 2, np.float32); co[0::2] = np.arange(1, nf + 1); co[1::2] = data[:, i]
            fcu.keyframe_points.foreach_set('co', co); fcu.keyframe_points.foreach_set('interpolation', np.zeros(nf, np.int32)); fcu.update()
    cd = cam.data; cd.lens = float(lens[0]); cd.keyframe_insert('lens', frame=1)
    cd.animation_data.action.name = 'lens_act'
    fcu = next(f for f in fcurves(cd) if f.data_path == 'lens')
    fcu.keyframe_points.clear(); fcu.keyframe_points.add(nf)
    co = np.empty(nf * 2, np.float32); co[0::2] = np.arange(1, nf + 1); co[1::2] = lens
    fcu.keyframe_points.foreach_set('co', co); fcu.keyframe_points.foreach_set('interpolation', np.zeros(nf, np.int32)); fcu.update()

    # Khronos PBR Neutral keeps base colours as they are (Revit's filter colours stay recognisable)
    for vt in ('Khronos PBR Neutral', 'AgX', 'Standard'):
        try:
            sc.view_settings.view_transform = vt; break
        except TypeError:
            continue
    sc.view_settings.exposure = float(a.get('exposure', -0.4))
    out = os.path.join(ROOT, a['out'])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('saved', out, nf, 'frames', 'view', sc.view_settings.view_transform)


main()
