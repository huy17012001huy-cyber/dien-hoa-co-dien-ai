"""Tests for the pure parts of the Blender render script (runs outside Blender: bpy is optional there).

    python -m unittest discover -s scripts/tests
"""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'blender'))
import render  # noqa: E402


class Frames(unittest.TestCase):
    def test_ranges_and_lists(self):
        self.assertEqual(render.frames('1-3,10'), [1, 2, 3, 10])

    def test_cut_ranges_of_the_20_second_film(self):
        self.assertEqual(len(render.frames('1-240,421-600,1561-1740')), 600)


if __name__ == '__main__':
    unittest.main()
