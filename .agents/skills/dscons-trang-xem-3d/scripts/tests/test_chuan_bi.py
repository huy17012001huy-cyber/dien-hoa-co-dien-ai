"""Tests for chuan_bi.py and mo_trang.py on a small made-up model (no customer data).

    python -m unittest discover -s scripts/tests
"""
import csv, io, json, os, struct, sys, tempfile, threading, unittest, urllib.request
from contextlib import redirect_stdout

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import chuan_bi as C  # noqa: E402
import mo_trang as M  # noqa: E402


def write_glb(path, nodes):
    bufs, views, accs, meshes, gnodes, off = [], [], [], [], [], 0
    def add(arr, ctype, kind):
        nonlocal off
        d = arr.tobytes(); views.append(dict(buffer=0, byteOffset=off, byteLength=len(d))); bufs.append(d); off += len(d)
        accs.append(dict(bufferView=len(views) - 1, componentType=ctype, count=len(arr) if arr.ndim > 1 else arr.size, type=kind))
        return len(accs) - 1
    for name, pos, col, tri in nodes:
        p = add(np.asarray(pos, np.float32), 5126, 'VEC3'); c = add(np.asarray(col, np.float32), 5126, 'VEC4')
        g = add(np.zeros((len(pos), 2), np.float32), 5126, 'VEC2')
        i = add(np.asarray(tri, np.uint32).ravel(), 5125, 'SCALAR')
        meshes.append(dict(primitives=[dict(attributes=dict(POSITION=p, COLOR_0=c, _GROW=g), indices=i)]))
        gnodes.append(dict(name=name, mesh=len(meshes) - 1))
    binb = b''.join(bufs)
    js = json.dumps(dict(asset=dict(version='2.0'), nodes=gnodes, meshes=meshes, accessors=accs, bufferViews=views,
                         buffers=[dict(byteLength=len(binb))])).encode()
    js += b' ' * ((-len(js)) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(binb)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(binb), 0x004E4942) + binb)


class Prepare(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.scene = os.path.join(t, 'scene'); rb = os.path.join(self.scene, 'revit-readback'); os.makedirs(rb)
        self.glb = os.path.join(self.scene, 'model-color.glb')
        write_glb(self.glb, [
            ('air', [[0, 0, 3000], [1000, 0, 3000], [0, 400, 3200]], [[0, 1, 1, 1]] * 3, [[0, 1, 2]]),
            ('context_arc__t', [[-100, -100, 0], [2000, -100, 0], [0, 2000, 4000]], [[0.5, 0.7, 1, 0.3]] * 3, [[0, 1, 2]]),
        ])
        off = [10000, 20000, 5000]
        json.dump(dict(scene_origin_offset_mm=off), open(os.path.join(self.scene, 'geometry-check.json'), 'w'))
        box = dict(min=dict(x_mm=10000, y_mm=20000, z_mm=8000), max=dict(x_mm=11000, y_mm=20400, z_mm=8200))
        json.dump([dict(elements=[dict(id=7, category='Ducts', family_or_type='Hộp gió', system_name='Cấp gió 1',
                                       bounding_box=box, parameters={'Size': '400x200', 'Comments': '<b>chữ</b>', 'Mark': ''})])],
                  open(os.path.join(rb, 'mep-element-detail.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        json.dump(dict(meta={}, items=[dict(source_id='host', id=7, level_name='Tầng 2',
                                            bounding_box_mm=dict(min=[10000, 20000, 8000], max=[11000, 20400, 8200]))]),
                  open(os.path.join(rb, 'model-element-catalog.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        with open(os.path.join(rb, 'phan-tu.csv'), 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f); w.writerow(['nguon', 'element_id', 'family', 'mau']); w.writerow(['host', '7', 'Rectangular Duct', '#00FFFF'])
        self.out = os.path.join(t, 'TRANG 3D', 'TANG 2')

    def tearDown(self):
        self.tmp.cleanup()

    def run_prepare(self, *extra):
        with redirect_stdout(io.StringIO()) as s:
            C.main(['--glb', self.glb, '--out', self.out, '--tieu-de', 'Tầng 2', *extra])
        return s.getvalue()

    def test_page_and_data_are_written(self):
        self.run_prepare()
        for f in ('index.html', 'xem.js', 'xem.css', 'lib/three.module.js', 'du-lieu/mo-hinh.glb', 'du-lieu/mo-hinh.json', 'du-lieu/thiet-bi.json'):
            self.assertTrue(os.path.isfile(os.path.join(self.out, f)), f)
        info = json.load(open(os.path.join(self.out, 'du-lieu', 'mo-hinh.json'), encoding='utf-8'))
        self.assertEqual(info['nhom'], ['air', 'context_arc'])
        self.assertEqual(info['tang'], [{'ten': 'Tầng 2', 'z': 3000}])
        self.assertEqual([g['ten'] for g in info['goc_nhin']], ['Tổng thể', 'Từ trên', 'Phía trước'])
        el = json.load(open(os.path.join(self.out, 'du-lieu', 'thiet-bi.json'), encoding='utf-8'))[0]
        self.assertEqual(el['hop'], [0, 0, 3000, 1000, 400, 3200])   # Revit mm minus the scene offset
        self.assertEqual((el['ho'], el['mau'], el['tang']), ('Rectangular Duct', '#00FFFF', 'Tầng 2'))
        self.assertEqual(el['thong_so'], [['Size', '400x200'], ['Comments', '<b>chữ</b>']])   # empty values dropped

    def test_light_glb_keeps_geometry_and_colours(self):
        self.run_prepare()
        b = open(os.path.join(self.out, 'du-lieu', 'mo-hinh.glb'), 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n])
        prim = g['meshes'][0]['primitives'][0]
        self.assertEqual(set(prim['attributes']), {'POSITION', 'COLOR_0'})           # no growth data
        col = g['accessors'][prim['attributes']['COLOR_0']]
        self.assertEqual((col['componentType'], col['normalized']), (5121, True))
        self.assertEqual(g['accessors'][prim['indices']]['componentType'], 5123)       # small model: 16-bit indices
        self.assertEqual(g['accessors'][prim['attributes']['POSITION']]['max'], [1000, 400, 3200])
        base = 20 + n + 8; bv = g['bufferViews'][col['bufferView']]
        alpha = b[base + bv['byteOffset']:base + bv['byteOffset'] + 12][3::4]
        self.assertEqual(list(g['meshes'][1]['primitives'][0]['attributes']), ['POSITION', 'COLOR_0'])
        self.assertEqual(alpha, bytes([255, 255, 255]))

    def test_edited_page_survives_a_data_refresh(self):
        self.run_prepare()
        page = os.path.join(self.out, 'xem.js')
        open(page, 'a', encoding='utf-8').write('\n// sửa riêng\n')
        self.run_prepare()
        self.assertTrue(open(page, encoding='utf-8').read().endswith('// sửa riêng\n'))
        self.run_prepare('--ghi-de-trang')
        self.assertFalse(open(page, encoding='utf-8').read().endswith('// sửa riêng\n'))

    def test_missing_readback_is_explained(self):
        os.remove(os.path.join(self.scene, 'geometry-check.json'))
        with self.assertRaises(SystemExit) as e:
            self.run_prepare()
        self.assertIn('geometry-check.json', str(e.exception))
        self.run_prepare('--khong-thong-so')
        info = json.load(open(os.path.join(self.out, 'du-lieu', 'mo-hinh.json'), encoding='utf-8'))
        self.assertFalse(info['co_thong_so'])

    def test_page_shows_revit_text_as_text_only(self):
        js = open(os.path.join(C.TEMPLATE, 'xem.js'), encoding='utf-8').read()
        self.assertNotIn('innerHTML', js)


class Server(unittest.TestCase):
    def test_module_types_and_missing_page(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(SystemExit):
                M.main([t, '--cong', '0'])
            open(os.path.join(t, 'index.html'), 'w').write('<p>ok</p>')
            open(os.path.join(t, 'a.js'), 'w').write('export {}')
            import functools, http.server
            srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(M.Handler, directory=t))
            th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
            try:
                r = urllib.request.urlopen(f'http://127.0.0.1:{srv.server_address[1]}/a.js')
                self.assertEqual(r.headers['Content-Type'], 'text/javascript')
                self.assertEqual(r.headers['Cache-Control'], 'no-cache')
            finally:
                srv.shutdown(); srv.server_close()


if __name__ == '__main__':
    unittest.main()
