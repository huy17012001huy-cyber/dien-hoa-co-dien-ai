"""Tests for the pure parts of anh_tinh.py (outside Blender: bpy is optional there).

    python -m unittest discover -s scripts/tests
"""
import json, math, os, struct, sys, tempfile, unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import anh_tinh as A  # noqa: E402


def write_glb(path, nodes):
    """A minimal model-color.glb: per node POSITION, COLOR_0 (float RGBA), triangles."""
    bufs, views, accs, meshes, gnodes, off = [], [], [], [], [], 0
    def add(arr, ctype, kind):
        nonlocal off
        d = arr.tobytes(); views.append(dict(buffer=0, byteOffset=off, byteLength=len(d))); bufs.append(d); off += len(d)
        accs.append(dict(bufferView=len(views) - 1, componentType=ctype, count=len(arr) if arr.ndim > 1 else arr.size, type=kind))
        return len(accs) - 1
    for name, pos, col, tri in nodes:
        p = add(np.asarray(pos, np.float32), 5126, 'VEC3'); c = add(np.asarray(col, np.float32), 5126, 'VEC4')
        i = add(np.asarray(tri, np.uint32).ravel(), 5125, 'SCALAR')
        meshes.append(dict(primitives=[dict(attributes=dict(POSITION=p, COLOR_0=c), indices=i)])); gnodes.append(dict(name=name, mesh=len(meshes) - 1))
    binb = b''.join(bufs)
    js = json.dumps(dict(asset=dict(version='2.0'), nodes=gnodes, meshes=meshes, accessors=accs, bufferViews=views,
                         buffers=[dict(byteLength=len(binb))])).encode()
    js += b' ' * ((-len(js)) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(binb)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(binb), 0x004E4942) + binb)


TRI = [[0, 1, 2]]
RED = [[1, 0, 0, 1]] * 3


class Args(unittest.TestCase):
    def test_defaults_and_batch(self):
        o = A.parse(['--glb', 'm.glb', '--out-dir', 'ANH', '--goc', 'goc-3-4, tren,truoc', '--size', '800x600', '--thu'])
        self.assertEqual(o.goc, ['goc-3-4', 'tren', 'truoc'])
        self.assertEqual(o.size, (800, 600))
        self.assertTrue(o.thu)
        self.assertEqual(o.engine, 'EEVEE')
        self.assertEqual(o.logo, 'none')   # no logo unless the user asks for one
        self.assertEqual(A.parse(['--glb', 'm.glb', '--out-dir', 'ANH', '--logo', 'tu-dong']).logo, 'tu-dong')

    def test_custom_eye_overrides_presets(self):
        o = A.parse(['--glb', 'm.glb', '--out-dir', 'ANH', '--mat', '1,2,3', '--nhin', '4,5,6', '--engine', 'cycles'])
        self.assertEqual((o.goc, o.mat, o.nhin, o.engine), (['rieng'], [1, 2, 3], [4, 5, 6], 'CYCLES'))

    def test_bad_input_is_refused(self):
        for bad in (['--goc', 'xien'], ['--mat', '1,2,3'], ['--mo-tuong', '2'], ['--size', '5x5']):
            with self.assertRaises((SystemExit, ValueError)):
                A.parse(['--glb', 'm.glb', '--out-dir', 'ANH'] + bad)


class Names(unittest.TestCase):
    def test_vietnamese_name_becomes_a_safe_file_name(self):
        self.assertEqual(A.slug('Tầng 5 – Đường ống'), 'tang-5-duong-ong')
        self.assertEqual(A.file_name('Mặt bằng', 'tren', (1920, 1080), True), 'mat-bang_tren_1920x1080_thu.png')
        self.assertEqual(A.slug('***'), 'anh')


class Model(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.glb = os.path.join(self.tmp.name, 'model-color.glb')
        write_glb(self.glb, [
            ('air', [[0, 0, 500], [1000, 0, 500], [0, 1000, 3000]], RED, TRI),
            ('context_str__t', [[-500, -500, 0], [2000, -500, 0], [0, 2000, 4300]], RED, TRI),
        ])

    def tearDown(self):
        self.tmp.cleanup()

    def test_reads_groups_and_bounds(self):
        nodes = A.read_glb(self.glb)
        self.assertEqual([n[0] for n in nodes], ['air', 'context_str__t'])
        lo, hi = A.bounds(nodes, A.MEP)
        self.assertEqual((lo.tolist(), hi.tolist()), ([0, 0, 500], [1000, 1000, 3000]))
        self.assertAlmostEqual(A.auto_cut(nodes), 500 + 0.85 * 2500)

    def test_not_a_glb(self):
        p = os.path.join(self.tmp.name, 'x.glb'); open(p, 'wb').write(b'nope' * 10)
        with self.assertRaises(ValueError):
            A.read_glb(p)


class Views(unittest.TestCase):
    def test_camera_sees_the_whole_box(self):
        lo, hi = [0, 0, 0], [20000, 10000, 4000]
        eye, target = A.camera_for(lo, hi, -125, 35, 40, 1.0)
        self.assertEqual(target, [10000, 5000, 2000])
        r = math.dist(lo, hi) / 2
        d = math.dist(eye, target)
        self.assertGreaterEqual(math.degrees(2 * math.asin(r / d)), 39.9)   # the box's sphere fits the 40° view
        self.assertGreater(eye[2], target[2])                               # looking down

    def test_which_groups_show(self):
        self.assertFalse(A.keep('context_ceil', set(), set(), False))
        self.assertTrue(A.keep('context_ceil', set(), set(), True))
        self.assertFalse(A.keep('air', set(), {'water'}, False))
        self.assertTrue(A.keep('context_arc', set(), {'water'}, False))
        self.assertFalse(A.keep('elec', {'elec'}, set(), False))


class Logo(unittest.TestCase):
    def test_logo_box_keeps_the_official_ratio_inside_the_image(self):
        x, y, w, h = A.logo_box(1920, 1080, 0.16)
        self.assertEqual(w, 307)
        self.assertAlmostEqual(w / h, 6624 / 2000, delta=0.02)
        self.assertTrue(x + w < 1920 and y > 0)

    def test_alpha_over(self):
        base = np.zeros((4, 4, 4), np.float32); base[..., 3] = 1
        top = np.ones((2, 2, 4), np.float32); top[..., 3] = 0.5
        A.blend_over(base, top, 1, 1)
        self.assertAlmostEqual(float(base[1, 1, 0]), 0.5)
        self.assertEqual(float(base[0, 0, 0]), 0.0)
        self.assertEqual(float(base[1, 1, 3]), 1.0)

    def test_official_logos_are_shipped(self):
        for f in A.LOGO.values():
            self.assertTrue(os.path.isfile(os.path.join(A.ASSETS, f)), f)


if __name__ == '__main__':
    unittest.main()
