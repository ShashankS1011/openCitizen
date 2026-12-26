"""The search for flickering surfaces finds planted faults, and only those."""
import unittest

try:
    import numpy as np
    from Tools.qa import coplanar
except ImportError as missing:
    raise unittest.SkipTest(str(missing))


def slab(x, y, z, sx, sy, sz):
    """A closed box from its lowest corner, all faces looking out."""
    p = np.array([[x + sx * (i >> 2 & 1), y + sy * (i >> 1 & 1), z + sz * (i & 1)] for i in range(8)], float)
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    t = np.array([[p[a], p[b], p[c]] for q in quads for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
    out = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    t[(out * (t.mean(1) - p.mean(0))).sum(1) < 0] = t[(out * (t.mean(1) - p.mean(0))).sum(1) < 0][:, ::-1]
    return t


ROAD = slab(0, 0, 0, 10, 10, 0.2)


class Coplanar(unittest.TestCase):
    def found(self, lift, turn=None, thick=0.1):
        a = coplanar.patches([("Road", ROAD)])
        b = coplanar.patches([("Paint", slab(0, 0, 0.2 - thick, 1, 1, thick))])
        return coplanar.match(a, b, turn, np.array([4, 4, lift]))

    def test_paint_in_the_plane_of_the_road(self):
        rows = self.found(0)
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0][2], 0, 5)
        self.assertAlmostEqual(rows[0][3], 1, 2)
        self.assertTrue(np.allclose(rows[0][4][:, 2], 0.2))
        self.assertTrue((rows[0][4][:, :2] > 4).all() and (rows[0][4][:, :2] < 5).all())

    def test_gap_keeps_its_sign_and_ends_at_the_limit(self):
        self.assertAlmostEqual(self.found(0.004)[0][2], 0.004, 5)
        self.assertAlmostEqual(self.found(-0.004)[0][2], -0.004, 5)
        self.assertEqual(self.found(0.015), [])

    def test_faces_that_look_away_do_not_count(self):
        a = coplanar.patches([("Road", ROAD)])
        b = coplanar.patches([("Box", slab(4, 4, 0.2, 1, 1, 1))])
        self.assertEqual(coplanar.match(a, b), [])

    def test_leaning_plate_counts_only_where_it_is_close(self):
        s = np.radians(0.6)
        turn = np.array([[np.cos(s), 0, np.sin(s)], [0, 1, 0], [-np.sin(s), 0, np.cos(s)]])
        a = coplanar.patches([("Road", ROAD)])
        b = coplanar.patches([("Plate", slab(-2, 0, -0.1, 4, 1, 0.1))])
        rows = coplanar.match(a, b, turn, np.array([5, 4, 0.2]))
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0][3], 2 * 0.01 / np.tan(s), 1)

    def test_inside_one_part_and_one_material_twice(self):
        a = coplanar.patches([("Road", ROAD), ("Paint", slab(4, 4, 0.1, 1, 1, 0.1)), ("Road", slab(7, 7, 0.1, 1, 1, 0.1))])
        self.assertEqual(len(coplanar.match(a, a, same=True)), 1)
        self.assertEqual([(name, round(area, 2)) for name, area, _ in a["twice"]], [("Road", 1.0)])

    def test_turned_and_scaled_part(self):
        s = np.radians(30)
        turn = 2 * np.array([[np.cos(s), np.sin(s), 0], [-np.sin(s), np.cos(s), 0], [0, 0, 1]])
        a = coplanar.patches([("Road", ROAD)])
        b = coplanar.patches([("Paint", slab(0, 0, 0, 1, 1, 0.1))])
        rows = coplanar.match(a, b, turn, np.array([4, 4, 0.0]))
        self.assertAlmostEqual(rows[0][3], 4, 2)


if __name__ == "__main__":
    unittest.main()
