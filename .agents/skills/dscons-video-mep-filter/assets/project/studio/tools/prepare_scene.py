"""After the scene is built (tools/build_scene_color.py → scene/model-color.glb), make everything the video pages read:
the model next to the pages, video/project.js (centre and cut height of this project), dense.js (where each system
has most elements), labels.js (where name labels may sit), flow.js (centre lines and flow for fx.js) and the page files.

    python prepare_scene.py          (from studio/tools; reads ../../mep-video.json)

mep-video.json: { "cut_elevation_revit_mm": 21050, "centre_scene_mm": null }
  cut_elevation_revit_mm: the Revit elevation (mm) where architecture and structure are cut open, usually just under
  the floor above; centre_scene_mm: [x, y, z] the orbit centre, or null to take the middle of the model.
"""
import json, os, shutil, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCENE = os.path.join(ROOT, 'scene')
VIDEO = os.path.join(ROOT, 'studio', 'video')


def glb_bounds(path):
    """Min and max of every POSITION accessor (glTF stores them), without reading the vertex data."""
    b = open(path, 'rb').read(20 + struct.unpack('<I', open(path, 'rb').read(16)[12:16])[0])
    g = json.loads(b[20:])
    lo, hi = [1e18] * 3, [-1e18] * 3
    for m in g['meshes']:
        acc = g['accessors'][m['primitives'][0]['attributes']['POSITION']]
        lo = [min(a, b) for a, b in zip(lo, acc['min'])]
        hi = [max(a, b) for a, b in zip(hi, acc['max'])]
    return lo, hi


def project_values(cfg, offset, lo, hi):
    cut = cfg['cut_elevation_revit_mm'] - offset[2]
    centre = cfg.get('centre_scene_mm') or [round((lo[0] + hi[0]) / 2), round((lo[1] + hi[1]) / 2), round((max(lo[2], 0) + cut) / 2)]
    return [round(v) for v in centre], round(cut)


def main():
    cfg = json.load(open(os.path.join(ROOT, 'mep-video.json'), encoding='utf-8'))
    glb = os.path.join(SCENE, 'model-color.glb')
    if not os.path.exists(glb):
        sys.exit('scene/model-color.glb is missing: run tools/fbx_extract.py, then tools/build_scene_color.py')
    offset = json.load(open(os.path.join(SCENE, 'geometry-check.json'), encoding='utf-8'))['scene_origin_offset_mm']
    shutil.copy2(glb, os.path.join(VIDEO, 'model-color.glb'))
    centre, cut = project_values(cfg, offset, *glb_bounds(glb))
    with open(os.path.join(VIDEO, 'project.js'), 'w', encoding='utf-8') as f:
        f.write('// Written by studio/tools/prepare_scene.py from mep-video.json; scene mm = Revit mm - OFFSET.\n')
        f.write(f'export const OFFSET = {json.dumps(offset)};\nexport const CENTRE = {json.dumps(centre)};\nexport const CUT_Z = {cut};\n')
    print(f'project.js: centre {centre}, cut at scene z {cut} (Revit {cfg["cut_elevation_revit_mm"]})')
    for script in ('densest_views.py', 'label_points.py', 'flow_paths.py', 'long_pages.py'):
        r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(HERE, script)], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode:
            sys.exit(f'{script} failed:\n{r.stderr[-1500:]}')
        print(f'{script}: ok')


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
