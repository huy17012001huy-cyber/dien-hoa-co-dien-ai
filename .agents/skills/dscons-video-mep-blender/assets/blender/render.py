"""Render frames of a scene from build_scene.py, headless, resumable (frames already on disk are skipped):

    blender -b renders/blender/l5-revit.blend -P render.py -- --engine EEVEE|CYCLES --out renders/blender/eevee-revit --frames 1-1800 [--samples 32] [--raytracing off]
    --frames also takes a list (1,300,900) for stills and benchmarks, or @file for a long list; the time of each frame is printed.
    Cycles only: --device CPU renders on the processor (beside a GPU job); --reverse yes walks the frames backwards.
"""
import os, sys, time
try:
    import bpy
except ImportError:   # outside Blender: only the pure helpers load (scripts/tests)
    bpy = None

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def args():
    a = sys.argv[sys.argv.index('--') + 1:]
    return {a[i].lstrip('-'): a[i + 1] for i in range(0, len(a), 2)}


def frames(spec):
    if spec.startswith('@'):   # a file of frame numbers or ranges, one per line or comma separated (long lists)
        spec = ','.join(open(spec[1:], encoding='utf-8').read().split())
    out = []
    for part in spec.split(','):
        a, _, b = part.partition('-')
        out += list(range(int(a), int(b or a) + 1))
    return out


def setup(sc, engine, samples, device='GPU', raytracing=True):
    r = sc.render
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'
    r.use_persistent_data = True
    if engine == 'EEVEE':
        r.engine = 'BLENDER_EEVEE'
        e = sc.eevee
        e.taa_render_samples = samples or 32
        e.use_raytracing = raytracing   # matte filter colours barely reflect: off renders much faster
        e.use_shadows = True
        e.use_fast_gi = os.environ.get('EEVEE_FAST_GI', '1') != '0'
    else:
        r.engine = 'CYCLES'
        c = sc.cycles
        if device == 'CPU':   # beside a GPU job: leave two threads for it
            c.device = 'CPU'
            r.threads_mode = 'FIXED'; r.threads = max(1, os.cpu_count() - 2)
        else:
            prefs = bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
            for d in prefs.devices:
                d.use = d.type == 'OPTIX'
            c.device = 'GPU'
        c.samples = samples or 64
        c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03 if (samples or 64) > 16 else 0.06
        c.use_denoising = True
        c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 4; c.transparent_max_bounces = 16


def main():
    a = args()
    sc = bpy.context.scene
    setup(sc, a['engine'], int(a.get('samples', 0)), a.get('device', 'GPU'), a.get('raytracing', 'on') != 'off')
    out = os.path.join(ROOT, a['out'])
    os.makedirs(out, exist_ok=True)
    todo = frames(a['frames'])
    # --reverse yes: last frame first, so a second job can share a range from the other end
    for f in (todo[::-1] if a.get('reverse') == 'yes' else todo):
        path = os.path.join(out, f'f_{f:04d}.png')
        if os.path.exists(path):
            continue
        sc.frame_set(f)
        sc.render.filepath = path
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'FRAME {f} {time.time() - t:.1f}s', flush=True)


if bpy is not None and __name__ == '__main__':
    main()
