"""Tests for the deterministic parts of the scene builder: link names, system rules, labels, feature edges, and the
timeline of assets/page/config.js (read with Node when it is installed).
Run: python -m unittest discover -s scripts/tests   (from the skill folder)
"""
import json
import os
import shutil
import subprocess
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)
import build_scene as bs  # noqa: E402
import fbx_model  # noqa: E402

RULES = json.load(open(os.path.join(SCRIPTS, 'rules.json'), encoding='utf8'))


class LinkNames(unittest.TestCase):
    def test_architecture_and_structure(self):
        self.assertEqual(fbx_model.link_kind('CONG_TRINH_ARC_L5'), 'ARC')
        self.assertEqual(fbx_model.link_kind('CONG_TRINH_STR_L5'), 'STR')
        self.assertEqual(fbx_model.link_kind('Kiến trúc tầng 5'), 'ARC')   # accents are ignored
        self.assertEqual(fbx_model.link_kind('STR01'), 'STR')              # a number glued after the word is allowed

    def test_words_are_not_substrings(self):
        self.assertIsNone(fbx_model.link_kind('CONSTRUCTION'))             # contains "str" but is not the word STR


class Rules(unittest.TestCase):
    def elem(self, node, source='host'):
        return {'node': node, 'source': source}

    def test_first_match_wins_and_none_hides(self):
        g = lambda n, s='host': bs.group_of(self.elem(n, s), RULES['rules'])
        self.assertIsNone(g('Pipe Insulation Sekisui [1]'))                # insulation is not drawn
        self.assertEqual(g('Pipe Types uPVC Pipe - PN6 [2]'), 'drain')
        self.assertEqual(g('M3.DSC_FCU Daikin_FWW-VC FCU-02 [3]'), 'air')
        self.assertEqual(g('Conduit with Fittings Conduit [4]'), 'elec')
        self.assertEqual(g('Something unknown [5]'), 'other')
        self.assertEqual(g('Basic Wall 02.Wall [6]', 'ARC'), 'arc')
        self.assertIsNone(g('Compound Ceiling Ceiling 2600 [7]', 'ARC'))  # ceilings hide the pipes
        self.assertEqual(g('M_Concrete-Rectangular Beam [8]', 'STR'), 'str')
        self.assertIsNone(g('Anything [9]', 'SKIP'))

    def test_labels(self):
        lab = lambda n: bs.label_of(n, RULES['labels'], RULES['fcu_pattern'])
        self.assertEqual(lab('M3.DSC_FCU Daikin_FWW-VC FCU-02_FWW300VC [10]'), 'FCU-02')
        self.assertEqual(lab('P1_DSC_PX_BinhNongLanh50-80L 80L [11]'), 'Bình nóng lạnh')


class FeatureEdges(unittest.TestCase):
    def test_cube_has_twelve_sharp_edges_and_no_face_diagonals(self):
        v = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
        idx = lambda x, y, z: x * 4 + y * 2 + z
        quads = [(0, 0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1), (1, 0, 0, 1, 0, 1, 1, 1, 1, 1, 1, 0),
                 (0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1), (0, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0),
                 (0, 0, 0, 0, 1, 0, 1, 1, 0, 1, 0, 0), (0, 0, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1)]
        tris = []
        for q in quads:
            a, b, c, d = (idx(*q[i:i + 3]) for i in (0, 3, 6, 9))
            tris += [[a, b, c], [a, c, d]]
        edges = bs.feature_edges(v, np.array(tris))
        self.assertEqual(len(edges), 12)


@unittest.skipUnless(shutil.which('node'), 'Node is not installed')
class Timeline(unittest.TestCase):
    def test_six_chapters_give_the_sixty_second_film(self):
        cfg = os.path.join(SCRIPTS, '..', 'assets', 'page', 'config.js')
        code = ("import {TL} from 'file://" + os.path.abspath(cfg).replace('\\', '/') + "'; console.log(JSON.stringify(TL))")
        tl = json.loads(subprocess.run(['node', '--input-type=module', '-e', code], capture_output=True, text=True, check=True).stdout)
        self.assertAlmostEqual(tl['DURATION'], 60.0, places=3)
        self.assertAlmostEqual(tl['END_IN'], 52.2, places=3)
        self.assertAlmostEqual(tl['CTA_CLICK'], 55.71, places=3)


if __name__ == '__main__':
    unittest.main()
