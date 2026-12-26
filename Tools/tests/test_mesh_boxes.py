"""The box of a mesh: what stops a build."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"Tools/unreal"))
import check_mesh_boxes as boxes  # noqa: E402

NONE = [0.]*6
MODEL = [(-100., 100.), (-50., 80.), (0., 300.)]


class MeshBoxes(unittest.TestCase):
    def test_a_good_box(self):
        self.assertEqual(boxes.fault((-100, -50, 0), (100, 80, 300), NONE, MODEL), "")

    def test_mirrored_as_the_game_does(self):
        self.assertEqual(boxes.fault((-100, -80, 0), (100, 50, 300), NONE, MODEL), "")

    def test_wider_is_no_fault(self):
        self.assertEqual(boxes.fault((-190, -140, -60), (190, 170, 390), NONE, MODEL), "")
        self.assertGreater(boxes.room((-400, -140, -60), (400, 170, 390), MODEL), .5)

    def test_not_a_number(self):
        nan = float("nan")
        self.assertIn("not finite", boxes.fault((nan, -50, 0), (100, 80, 300), NONE, MODEL))
        self.assertIn("not finite", boxes.fault((-100, -50, 0), (100, 80, float("inf")), NONE, None))
        self.assertIn("not finite", boxes.fault((-100, -50, 0), (100, 80, 300), [nan, 0, 0, 0, 0, 0], MODEL))

    def test_the_two_of_tonight(self):
        self.assertIn("reaches", boxes.fault((-100, -50, 0), (2.6e25, 80, 300), NONE, MODEL))
        self.assertIn("extension", boxes.fault((-100, -50, 0), (101.5, 80, 300), [1.5, 0, 0, 0, 0, 0], MODEL))

    def test_without_size(self):
        self.assertIn("no size", boxes.fault((0, 0, 0), (0, 0, 0), NONE, None))
        self.assertIn("no size", boxes.fault((0, 0, 0), (-5, 10, 10), NONE, None))
        self.assertEqual(boxes.fault((0, 0, 0), (10, 10, 0), NONE, None), "")

    def test_a_model_that_sticks_out(self):
        self.assertIn("2.0 cm outside", boxes.fault((-98, -50, 0), (100, 80, 300), NONE, MODEL))
        self.assertEqual(boxes.fault((-99.5, -50, 0), (100, 80, 300), NONE, MODEL), "")


if __name__ == "__main__":
    unittest.main()
