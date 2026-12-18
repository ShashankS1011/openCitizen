"""Check the modelling contract used by SpaceCaravan on real source geometry."""
from collections import defaultdict
import json
from pathlib import Path
from struct import unpack_from
import unittest


ROOT = Path(__file__).resolve().parents[2]


def heights(path):
    raw = path.read_bytes()
    assert raw[:4] == b"glTF"
    length, tag = unpack_from("<I4s", raw, 12)
    assert tag == b"JSON"
    doc = json.loads(raw[20:20+length])
    (node,) = doc["nodes"]
    assert not (set(node) & {"rotation", "scale", "translation", "matrix"})
    assert raw[24+length:28+length] == b"BIN\0"
    for prim in doc["meshes"][node["mesh"]]["primitives"]:
        pos = doc["accessors"][prim["attributes"]["POSITION"]]
        assert pos["componentType"] == 5126 and pos["type"] == "VEC3"
        view = doc["bufferViews"][pos["bufferView"]]
        assert view["buffer"] == 0
        offset = 28+length+view.get("byteOffset", 0)+pos.get("byteOffset", 0)
        # glTF is Y-up. Read the actual vertices, independently of declared bounds.
        for i in range(pos["count"]):
            yield unpack_from("<f", raw, offset+i*view.get("byteStride", 12)+4)[0]


class CaravanTest(unittest.TestCase):
    def test_original_feet(self):
        plan = json.loads((ROOT/"Content/Data/Caravan.json").read_bytes())
        parts = {row[0] for row in plan["instances"]}
        self.assertGreaterEqual(len(parts), 16)
        assets = defaultdict(list)
        for glb in (ROOT/"SourceAssets/generated/loc_kit").rglob("*.glb"):
            if glb.stem in parts:
                assets[glb.stem].append(glb)
        for name in sorted(parts):
            with self.subTest(mesh=name):
                self.assertEqual(len(assets[name]), 1)
                values = list(heights(assets[name][0]))
                self.assertLessEqual(abs(min(values)), .0035)
                self.assertGreater(sum(abs(y) < .012 for y in values), 2)
                self.assertGreater(max(values), .35)


if __name__ == "__main__":
    unittest.main()
