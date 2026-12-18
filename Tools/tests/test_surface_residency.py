"""CPU tests for the cooked terrain residency report."""
import tempfile
import unittest
from pathlib import Path

from Tools.qa.check_surface_residency import check, inspect, resident_size, FOUNDATION, ROSETTES


def make_row(**values):
    base = dict(path="/Game/T_Ground_ORM", role="LooseORM", width=4096, height=1024,
                total_mips=13, resident_mips=13, srgb=0, format="PF_DXT5")
    return {k: str(v) for k, v in {**base, **values}.items()}


class SurfaceResidency(unittest.TestCase):
    def test_packaged_cap_vs_streaming(self):
        self.assertEqual(check(make_row(), (4096, 1024)), [])
        issues = check(make_row(), (8192, 2048))
        self.assertEqual(len(issues), 1)
        self.assertIn("cooked", issues[0])
        issues = check(make_row(resident_mips=11), (4096, 1024))
        self.assertEqual(len(issues), 1)
        self.assertIn("resident (1024, 256)", issues[0])
        self.assertEqual(check(make_row(role="", resident_mips=9), (4096, 1024)), [])

    def test_rectangular_texture_tail(self):
        self.assertEqual(resident_size(make_row(resident_mips=2)), (2, 1))
        self.assertEqual(resident_size(make_row(resident_mips=0)), (0, 0))
        with self.assertRaises(ValueError):
            resident_size(make_row(resident_mips=14))

    def test_height_and_normal_compression(self):
        self.assertIn("missing height channel", check(make_row(format="PF_DXT1"), (4096, 1024)))
        normal = make_row(path="/Game/T_Snow_N", role="BiomeSurfN", srgb=1)
        self.assertEqual(len(check(normal, (4096, 1024))), 2)
        self.assertFalse(check(dict(normal, srgb="0", format="PF_BC5"), (4096, 1024)))

    def test_static_bed_data_and_rosette_streaming(self):
        self.assertEqual((len(FOUNDATION),len(ROSETTES)), (21,4))
        bed = make_row(path="/Game/Planet/Ground/T_Snow_A",role="bed_T_Snow_A",format="PF_DXT1")
        self.assertEqual(check(bed,(4096,1024)), ["missing height channel"])
        leaf = make_row(path="/Game/Planet/Cover/T_Cheiridopsis_N",role="",format="PF_BC5",resident_mips=7)
        self.assertEqual(check(leaf,(4096,1024)), [])
        self.assertIn("colour space",check(dict(leaf,srgb="1"),(4096,1024)))

    def test_ignore_unbound_placeholders_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "raw").mkdir()
            log = root / "auto_qa.log"
            capture = "[texels] #376 render=100.0% history=100.0% max_aniso=16 bias=0.000\n"
            capture += "[texels] #376 OpticalMaps=0.00000/0.00000/0.00000\n"
            log.write_text(capture)
            table = root / "raw/textures_376.csv"
            table.write_text("path,role,width,height,format,total_mips,resident_mips,srgb\n"
                             "T_Frost_N,BiomeSurfN,4096,1024,PF_BC5,13,13,0\n"
                             "T_Frost_ORM,BiomeSurfORM,4096,1024,PF_DXT5,13,13,0\n"
                             "T_Frost_BC,BiomeSurfD,4096,1024,PF_DXT1,13,13,1\n"
                             "T_Placeholder,ScanOptics|LooseOptics,2048,2048,PF_DXT1,12,7,0\n")
            source = {"T_Frost_" + key: (4096, 1024) for key in ("BC", "N", "ORM")}
            self.assertFalse(inspect(root, source)["defects"])
            self.assertEqual(len(inspect(root, source, True)["defects"]), 3)
            self.assertEqual(set(inspect(root, source, False, True)["defects"]), FOUNDATION)
            log.write_text(capture.replace("OpticalMaps=0", "OpticalMaps=1"))
            self.assertIn("T_Placeholder", inspect(root, source)["defects"])
            log.write_text(capture.replace("render=100", "render=68"))
            self.assertIn("#376", inspect(root, source)["defects"])


if __name__ == "__main__":
    unittest.main()
