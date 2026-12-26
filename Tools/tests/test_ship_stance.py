"""The boxes a fighter meets the world with (SpaceShipStance.h) against her hull and her legs."""
from pathlib import Path
import re
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"Tools/blender/ships_v7"))
import kestrel3_gear, kestrel3_hull, shrike3_gear, shrike3_hull      # noqa: E402, E401

TEXT = (ROOT/"Source/SpaceGame/Private/SpaceShipStance.h").read_text(encoding="utf-8")


def stance(name):
    body = re.search(rf"FStance {name}\{{(.*?)\)\)\}};", TEXT, re.S)[1]
    feet, rest = body.split("}},", 1) if "}}," in body else body.split("}}", 1)
    numbers = [float(k) for k in re.findall(r"-?\d*\.\d+|-?\d+\.?", rest)]
    feet = np.array([float(k) for k in re.findall(r"-?\d*\.\d+|-?\d+\.?", feet)]).reshape(-1, 3)
    return feet, numbers[0], np.array(numbers[1:]).reshape(2, 2, 3)


class Stance(unittest.TestCase):
    def test_hulls_lie_in_their_boxes(self):
        for name, hull in (("Kestrel", kestrel3_hull), ("Shrike", shrike3_hull)):
            _, _, (body, wings) = stance(name)
            q = np.concatenate([np.asarray(t).reshape(-1, 3) for v in hull.outside().p.values() for t in v])*(1., -1., 1.)
            inside = np.zeros(len(q), bool)
            for low, high in (body, wings):
                inside |= ((q > low-.12) & (q < high+.12)).all(1)
            # (Wing tips and fins reach lower than the box of the wings: a hand's breadth of thin metal stops no landing.)
            self.assertGreater(inside.mean(), .93, name)

    def test_feet_stand_under_the_legs(self):
        for name, gear in (("Kestrel", kestrel3_gear), ("Shrike", shrike3_gear)):
            feet, half, _ = stance(name)
            legs = [np.concatenate([np.asarray(t).reshape(-1, 3) for v in gear.placed(leg).p.values() for t in v])*(1., -1., 1.) for leg in gear.LEGS]
            self.assertEqual(len(feet), len(legs), name)
            for q in legs:
                sole = q[q[:, 2] < q[:, 2].min()+.05][:, :2].mean(0)
                self.assertLess(np.linalg.norm(feet[:, :2]-sole, axis=1).min(), .35, f"{name}: {sole}")


if __name__ == "__main__":
    unittest.main()
