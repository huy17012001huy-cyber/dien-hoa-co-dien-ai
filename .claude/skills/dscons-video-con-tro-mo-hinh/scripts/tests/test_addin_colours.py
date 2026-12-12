import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply_filter_colours import apply


class AddinColoursTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.scene = root / "scene"
        self.readback = root / "revit-readback"
        self.scene.mkdir()
        self.readback.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, elements, graphics):
        (self.scene / "elements.json").write_text(
            json.dumps({"elements": elements}), encoding="utf8")
        (self.readback / "view-graphics.json").write_text(
            json.dumps(graphics), encoding="utf8")

    def read(self):
        return json.loads((self.scene / "elements.json").read_text(encoding="utf8"))["elements"]

    def test_host_two_links_and_hidden_element(self):
        self.write(
            [{"src": "host", "id": 1, "g": "air"},
             {"src": "host", "id": 2, "g": "water"},
             {"src": "ARC", "link_instance_id": 21, "id": 7, "g": "arc"},
             {"src": "ARC", "link_instance_id": 22, "id": 7, "g": "arc"}],
            {"elements": [{"id": 1, "resolved": {"color": "#123456"}},
                          {"id": 2, "resolved": {"hidden": True}}],
             "link_elements": [
                 {"title": "ARC TANG A", "link_instance_id": 21,
                  "elements": [{"id": 7, "resolved": {"color": "#ABCDEF"}}]},
                 {"title": "ARC TANG B", "link_instance_id": 22,
                  "elements": [{"id": 7, "resolved": {"color": "#112233"}}]}]})
        apply(self.scene, self.readback)
        out = self.read()
        self.assertEqual(out[0]["col"], "#123456")
        self.assertTrue(out[1]["hide"])
        self.assertEqual([e["col"] for e in out[2:]], ["#ABCDEF", "#112233"])

    def test_ambiguous_links_leave_original_unchanged(self):
        elements = [{"src": "ARC", "id": 7, "g": "arc"}]
        self.write(elements, {"elements": [], "link_elements": [
            {"title": "ARC A", "link_instance_id": 21,
             "elements": [{"id": 7, "resolved": {"color": "#123456"}}]},
            {"title": "ARC B", "link_instance_id": 22,
             "elements": [{"id": 7, "resolved": {"color": "#654321"}}]}]})
        before = (self.scene / "elements.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "không xác định"):
            apply(self.scene, self.readback)
        self.assertEqual((self.scene / "elements.json").read_bytes(), before)

    def test_link_material_is_read_from_its_own_document(self):
        self.write([{"src": "STR", "id": 12, "g": "str"}],
                   {"elements": [], "materials": {"8": {"color": "#000000"}},
                    "link_elements": [{"title": "STR", "materials": {"8": {"color": "#445566"}},
                                       "elements": [{"id": 12, "materials": [{"id": 8}]}]}]})
        apply(self.scene, self.readback)
        self.assertEqual(self.read()[0]["col"], "#445566")

    def test_missing_colour_does_not_overwrite_scene(self):
        self.write([{"src": "host", "id": 1, "g": "air"}],
                   {"elements": [{"id": 1, "resolved": {"color": "wrong"}}]})
        before = (self.scene / "elements.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "màu hợp lệ"):
            apply(self.scene, self.readback)
        self.assertEqual((self.scene / "elements.json").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
