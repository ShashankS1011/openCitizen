"""The importer of the city's mended parts, without the editor: it compares sizes from model to model and leaves the glass out of a room."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"Tools/unreal"))
import import_city_mends as mends  # noqa: E402


def glb(path, sheets, spare=()):
    """sheets: paint -> list of corners (triangles in order). spare: corners that no triangle uses."""
    data, views, accessors, prims, paints = b"", [], [], [], []
    for name, corners in sheets.items():
        at = [*corners, *spare]
        for raw, kind, code, count in ((b"".join(struct.pack("<3f", *c) for c in at), "VEC3", 5126, len(at)),
                                       (b"".join(struct.pack("<I", i) for i in range(len(corners))), "SCALAR", 5125, len(corners))):
            views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(raw)})
            row = {"bufferView": len(views)-1, "componentType": code, "type": kind, "count": count}
            if kind == "VEC3":
                row.update(min=[min(v) for v in zip(*at)], max=[max(v) for v in zip(*at)])
            accessors.append(row)
            data += raw
        paints.append({"name": name})
        prims.append({"attributes": {"POSITION": len(accessors)-2}, "indices": len(accessors)-1, "material": len(paints)-1})
    doc = json.dumps({"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "meshes": [{"primitives": prims}],
                      "materials": paints, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(data)}]}).encode()
    doc += b" "*(-len(doc) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28+len(doc)+len(data)) + struct.pack("<I4s", len(doc), b"JSON") + doc
                     + struct.pack("<I4s", len(data), b"BIN\0") + data)


WALL = [(0, 0, 0), (4, 0, 0), (0, 3, 0)]
PANE = [(0, 0, 1), (6, 0, 1), (0, 3, 1)]


class CityMends(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.at = Path(folder.name)

    def test_corners_nobody_uses_do_not_count(self):
        glb(self.at/"a.glb", {"MI_Wall": WALL}, spare=[(0, 9, 0)])
        self.assertEqual(mends.boxes(self.at/"a.glb"), {"mi_wall": [[0, 0, 0], [4, 3, 0]]})

    def test_a_missing_piece_shows(self):
        glb(self.at/"a.glb", {"MI_Wall": WALL + [(0, 0, 0), (0, 9, 0), (4, 0, 0)]})
        glb(self.at/"b.glb", {"MI_Wall": WALL}, spare=[(0, 9, 0)])
        self.assertAlmostEqual(mends.moved(mends.boxes(self.at/"a.glb"), mends.boxes(self.at/"b.glb"), ["mi_wall"]), 6.)

    def run_one(self, asset, was, now, paints):
        glb(self.at/"was.glb", was)
        glb(self.at/"now.glb", now)
        row = {"asset": asset, "glb": "now.glb", "triangles": sum(len(v)//3 for v in now.values()), "source": "x",
               "boxes": mends.boxes(self.at/"was.glb")}
        game = mock.Mock()
        game.EditorAssetLibrary.does_asset_exist.return_value = True
        given = []
        with mock.patch.object(mends, "unreal", game), mock.patch.object(mends, "installed_from", return_value=True), \
                mock.patch.object(mends, "paints", return_value=paints), mock.patch.object(mends.imk, "PROJECT", self.at), \
                mock.patch.object(mends.imk, "prepare_multimat_glb", side_effect=lambda path, *_: path), \
                mock.patch.object(mends.im, "swap", side_effect=lambda r: given.append(r) or ""):
            return mends.one(row), given

    def test_a_part_goes_through_to_the_swap(self):
        fault, given = self.run_one("/Game/X/SM_a", {"MI_Wall": WALL}, {"MI_Wall": WALL*2}, ["mi_wall"])
        self.assertEqual((fault, len(given)), ("", 1))

    def test_a_room_goes_without_its_glass(self):
        both = {"MI_Wall": WALL, "MI_Pane": PANE}
        fault, given = self.run_one("/Game/X/SM_a_room", both, both, ["mi_wall"])
        self.assertEqual(fault, "")
        self.assertEqual([mends.im.plain(s) for s in given[0]["slots"]], ["mi_wall"])

    def test_a_part_that_moved_is_not_swapped(self):
        fault, given = self.run_one("/Game/X/SM_a", {"MI_Wall": WALL}, {"MI_Wall": [(x+.05, y, z) for x, y, z in WALL]}, ["mi_wall"])
        self.assertIn("5.0 cm off", fault)
        self.assertFalse(given)


if __name__ == "__main__":
    unittest.main()
