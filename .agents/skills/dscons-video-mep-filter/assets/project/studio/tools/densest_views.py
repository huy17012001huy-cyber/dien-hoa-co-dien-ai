"""Find, for each system group, the part of Level 5 where it has the most elements, so the course day that builds that
system can zoom in there. Counts element centres (mep-element-detail.json bounding boxes, scene coordinates) in a sliding
window; groups as in build_scene_color.py (water with an M_ system type is chiller water).

    python densest_views.py      → video/dense.js
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCENE = os.path.join(ROOT, 'scene')
OUT = os.path.join(ROOT, 'studio', 'video', 'dense.js')
OFFSET = np.array(json.load(open(os.path.join(SCENE, 'geometry-check.json'), encoding='utf8'))['scene_origin_offset_mm'])
WIN = (9000, 6000)   # mm, about what a close shot holds
STEP = 250


def main():
    smap = json.load(open(os.path.join(SCENE, 'source-map.json'), encoding='utf8'))
    detail = {e['id']: e for b in json.load(open(os.path.join(SCENE, 'revit-readback', 'mep-element-detail.json'), encoding='utf8')) for e in b['elements']}
    pts = {}
    for item in smap:
        g, eid = item['group'], item['element_id']
        if item['source'] != 'host' or g.startswith('context'):
            continue
        d = detail.get(eid) or {}
        if g == 'water' and str((d.get('parameters') or {}).get('System Type') or '').startswith('M_'):
            g = 'chw'
        bb = d.get('bounding_box')
        if not bb:
            continue
        c = np.mean([[bb[m][k + '_mm'] for k in 'xyz'] for m in ('min', 'max')], axis=0) - OFFSET
        pts.setdefault(g, []).append(c)
    out = {}
    for g, p in sorted(pts.items()):
        p = np.array(p)
        best = None
        for w, h in (WIN, WIN[::-1]):
            for x0 in np.arange(p[:, 0].min() - w / 2, p[:, 0].max(), STEP):
                inx = (p[:, 0] >= x0) & (p[:, 0] < x0 + w)
                if not inx.any():
                    continue
                for y0 in np.arange(p[:, 1].min() - h / 2, p[:, 1].max(), STEP):
                    n = int((inx & (p[:, 1] >= y0) & (p[:, 1] < y0 + h)).sum())
                    if not best or n > best[0]:
                        best = (n, x0, y0, w, h)
        n, x0, y0, w, h = best
        sel = (p[:, 0] >= x0) & (p[:, 0] < x0 + w) & (p[:, 1] >= y0) & (p[:, 1] < y0 + h)
        c = p[sel].mean(axis=0)
        out[g] = {'c': [round(float(v)) for v in c], 'box': [round(float(v)) for v in (x0, y0, x0 + w, y0 + h)], 'count': n, 'of': len(p)}
        print(f'{g:6} {n:4} of {len(p):4} elements in {w}x{h} at {out[g]["c"]}')
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('// Written by studio/tools/densest_views.py: per system, the window of the floor holding most of its elements.\n')
        f.write(f'export const DENSE = {json.dumps(out)};\n')


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
