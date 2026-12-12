"""Generate a tiny FBX and pair it with synthetic add-in output."""
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]

def prop(p):
    if isinstance(p, int):
        return b'L' + struct.pack('<q', p)
    if isinstance(p, str):
        b = p.encode('utf8')
        return b'S' + struct.pack('<I', len(b)) + b
    kind, values = p
    raw = struct.pack(f'<{len(values)}{kind}', *values)
    return kind.encode() + struct.pack('<III', len(values), 0, len(raw)) + raw

def node(name, props=(), kids=(), at=0):
    pb = b''.join(prop(p) for p in props)
    body = at + 13 + len(name) + len(pb)
    kb = b''
    for k in kids:
        kb += node(*k, at=body + len(kb))
    if kids:
        kb += b'\0' * 13
    return struct.pack('<IIIB', body + len(kb), len(props), len(pb), len(name)) + name.encode() + pb + kb

def make_fbx(path):
    objects, conns, nid = [], [], [1000]
    def new():
        nid[0] += 1
        return nid[0]
    def element(eid, parent):
        m, g = new(), new()
        objects.append(('Model', (m, f'Elem [{eid}]\x00\x01Model', 'Mesh')))
        objects.append(('Geometry', (g, 'G\x00\x01Geometry', 'Mesh'), (
            ('Vertices', (('d', [0.0, 0, 0, 1, 0, 0, 0, 1, 0]),)),
            ('PolygonVertexIndex', (('i', [0, 1, -3]),)))))
        conns.extend([('C', ('OO', m, parent)), ('C', ('OO', g, m))])
    element(1, 0)
    for lid in (71, 72):
        link = new()
        objects.append(('Model', (link, f'Linked Revit Model A_ARC.rvt [{lid}]\x00\x01Model', 'Null')))
        conns.append(('C', ('OO', link, 0)))
        element(7, link)
    head = b'Kaydara FBX Binary  \x00\x1a\x00' + struct.pack('<I', 7400)
    body = node('Objects', (), objects, at=len(head))
    body += node('Connections', (), conns, at=len(head) + len(body))
    path.write_bytes(head + body + b'\0' * 13 + b'\0' * 160)

class IntegrationTest(unittest.TestCase):
    def test_scene_build_and_matching_link_colours(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fbx, scene, rb = root/'model.fbx', root/'scene', root/'readback'
            rb.mkdir()
            make_fbx(fbx)
            view = {'view': {'name': 'test'}, 'elements': [{'id': 1, 'resolved': {'color': '#112233'}}],
                    'link_elements': [{'title': 'A_ARC', 'link_instance_id': i,
                                       'elements': [{'id': 7, 'resolved': {'color': colour}}]}
                                      for i, colour in [(71,'#AABBCC'),(72,'#DDEEFF')]]}
            (rb/'view-graphics.json').write_text(json.dumps(view), encoding='utf8')
            subprocess.run([sys.executable, '-X', 'utf8', str(HERE/'build_scene.py'), str(fbx), str(scene)],
                           check=True, capture_output=True, text=True, encoding='utf8')
            subprocess.run([sys.executable, '-X', 'utf8', str(HERE/'apply_filter_colours.py'), str(scene), str(rb)],
                           check=True, capture_output=True, text=True, encoding='utf8')
            entries = json.loads((scene/'elements.json').read_text(encoding='utf8'))['elements']
            self.assertEqual(len(entries), 3)
            self.assertEqual({(e['src'], e.get('link_instance_id')): e['col'] for e in entries},
                             {('host', None): '#112233', ('ARC', 71): '#AABBCC', ('ARC', 72): '#DDEEFF'})

if __name__ == '__main__':
    unittest.main()
