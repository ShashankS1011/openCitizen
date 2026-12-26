"""The office houses, side windows, roofs and lab fronts: same result every time, within their size, and never in a walker's way."""
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import corners, crescents, fittings, guildhalls, hoods, labs, layers, plazas, roofdecks, sidewalls, wayside
from Tools.sites.city_gen_v2.districts.offices import DECK, HALF
from Tools.sites.city_gen_v2.districts.offices.houses import HOUSES
from Tools.sites.city_gen_v2.districts.roofdecks import install as decks
from Tools.sites.city_gen_v2.districts.sidewalls import install as sides
from Tools.sites.city_gen_v2.urban_blocks import kit


def points(m): return np.concatenate([np.asarray(t, float).reshape(-1, 3) for t in m.mesh.triangles().values() if len(t)])


class NewForms(unittest.TestCase):
    def test_layers_are_known(self):
        for name in ("houses", "sides", "roofdecks", "labs", "crescents", "guildhalls", "hoods"): self.assertIn(name, layers.NAMES)

    def test_houses_stand_on_the_old_ground_floor(self):
        for name, build in HOUSES.items():
            with self.subTest(name):
                m = kit.studio(); build(m); p = points(m)
                self.assertGreater(p[:, 2].min(), DECK-1.); self.assertTrue((abs(p[:, :2]).max(0) < HALF+1.6).all(), abs(p[:, :2]).max(0))

    def test_lab_fronts_repeat_and_keep_to_their_boxes(self):
        for face, (wall, a, b) in labs.FACES.items():
            for v in "abcx":
                with self.subTest(face=face, v=v):
                    one, two = kit.studio(), kit.studio(); labs.build(one, face, v); labs.build(two, face, v); p = points(one); self.assertTrue(np.array_equal(p, points(two)))
                    g = np.radians(face-90); out = p[:, :2]@[np.cos(g), np.sin(g)]-wall
                    self.assertGreater(p[:, 2].min(), 14.); self.assertLess(out.max(), max([1.35]+[q[4] for q in labs.boxes(face, v)])+.12); self.assertGreater(out.min(), -.06)

    def test_no_roof_name_reads_as_a_collision_mesh(self):
        self.assertFalse([n for n in decks.LABEL.values() if len(n) < 2]); self.assertEqual(set(roofdecks.HOSTS) & set(labs.PREFIX), set())

    def test_wall_pieces_split_without_loss_or_overlap(self):
        for k in range(3):
            self.assertEqual(sides.third(f"low{k}"), k); self.assertEqual((sides.third(f"low{k}a"), sides.third(f"low{k}b")), (k, k+.5)); self.assertEqual(sides.level(f"high{k}b"), "high")
        box = [((-10, -6, 0), (10, -6, 0), (10, -6, 12)), ((-10, -6, 0), (10, -6, 12), (-10, -6, 12)), ((-10, 6, 0), (10, 6, 12), (10, 6, 0)), ((-10, 6, 0), (-10, 6, 12), (10, 6, 12))]
        whole = {h: self.openings(np.array(box, float), h) for h in ("low1", "low1a", "low1b")}
        self.assertEqual(len(whole["low1"]), len(whole["low1a"])+len(whole["low1b"])); self.assertTrue(whole["low1"])

    def openings(self, tris, half):
        side = sidewalls.Side(tris, 0); sides.dress(kit.studio(), side, sides.HOSTS["cdi3_hillside_terrace_townhomes_24m"][0], seed=1, half=sides.level(half), third=sides.third(half))
        self.assertTrue(all(b-a < 30 for a, b, *_ in side.openings)); return [o for o in side.openings if o[2] > .1]

    def test_crescent_backs_repeat_stay_within_their_depth_and_keep_the_door_free(self):
        for look in "abcx":
            for face, half in crescents.pieces(look):
                one, two = kit.studio(), kit.studio(); side = crescents.build(one, face, look, half); crescents.build(two, face, look, half); p = points(one); self.assertTrue(np.array_equal(p, points(two)))
                self.assertTrue(len(p)); q = p.reshape(-1, 3)
                far = [min(float(np.hypot(*(np.array([x, y])-side.place(u, 0.)))) for u in np.linspace(side.u0, side.u1, 90)) for x, y in q[:: max(1, len(q)//300), :2]]
                self.assertLess(max(far), crescents.DEEP+.2 if half == "high" and look != "x" else 1.3 if face == "back" else .45)
                if half == "low": self.assertFalse(((q[:, 0] > 1.95) & (q[:, 0] < 3.75) & (q[:, 2] < 2.9) & (face == "back")).any())


    def test_guild_rooms_repeat_stay_inside_and_leave_the_gate_free(self):
        for name in guildhalls.ROOMS:
            with self.subTest(name):
                one, two = kit.studio(), kit.studio(); guildhalls.build(one, name); guildhalls.build(two, name); p = points(one); self.assertTrue(np.array_equal(p, points(two)))
                x0, x1 = (guildhalls.X0, guildhalls.X1) if name in guildhalls.EAST else (guildhalls.W0, guildhalls.W1)
                self.assertGreater(p[:, 0].min(), x0-.6); self.assertLess(p[:, 0].max(), x1+.6); self.assertGreater(p[:, 1].min(), -7.45); self.assertLess(p[:, 1].max(), 9.6)
                stop = np.concatenate([np.asarray(t, float).reshape(-1, 3) for (_, solid), t in one.mesh.triangles().items() if solid and len(t)]); low = stop[stop[:, 2] < 2.2]
                self.assertTrue(len(low))
                if name in guildhalls.EAST: self.assertFalse(((low[:, 0] > 2.5) & (low[:, 0] < 11) & (low[:, 1] < -5.9)).any(), "something solid stands in the gate")

    def test_hood_storeys_sit_on_their_slopes_and_spare_the_relief(self):
        for s, slope, z0, n, high, skip in ((-1, hoods.front, 96.75, 7, 3.9, hoods.EMBLEM), (1, hoods.back, 113.2, 4, 4.15, None)):
            m = kit.studio(); hoods.terraces(m, slope, s, z0, n, high, 3, True, skip); p = points(m)
            self.assertLess((s*(p[:, 1]-np.array([slope(z) for z in p[:, 2]]))).max(), high*.7+.9); self.assertLess(abs(p[:, 0]).max(), 44)
            if skip: self.assertFalse(((abs(p[:, 0]) < skip[0]-5.5) & (p[:, 2] > skip[1]+2.) & (p[:, 2] < skip[2]-3.)).any())


    def test_corner_doors_repeat_and_stay_before_their_plate(self):
        for kind in corners.KINDS:
            with self.subTest(kind):
                one, two = kit.studio(), kit.studio(); corners.build(one, kind); corners.build(two, kind); p = points(one); self.assertTrue(np.array_equal(p, points(two)))
                self.assertLess(abs(p[:, 0]).max(), corners.HALF+.05); self.assertGreater(p[:, 1].min(), -.45); self.assertLess(p[:, 1].max(), .06); self.assertGreater(p[:, 2].min(), -.01); self.assertLess(p[:, 2].max(), corners.HIGH+.02)


    def test_square_centres_repeat_fit_the_old_footprint_and_leave_room_for_the_artwork(self):
        for kind in plazas.KINDS:
            with self.subTest(kind):
                one, two = kit.studio(), kit.studio(); plazas.build(one, kind); plazas.build(two, kind); p = points(one); self.assertTrue(np.array_equal(p, points(two)))
                self.assertLess(np.hypot(p[:, 0], p[:, 1]).max(), 8.1); self.assertLess(abs(p[:, :2]).max(), 7.8); self.assertAlmostEqual(p[:, 2].min(), plazas.FOOT, places=2)
                self.assertTrue(any(solid for (_, solid), t in one.mesh.triangles().items() if len(t)))
                if kind in plazas.SOCKET:
                    x, y, z = plazas.SOCKET[kind]; q = p[np.hypot(p[:, 0]-x, p[:, 1]-y) < 1.9]; self.assertFalse((q[:, 2] > z+.03).any(), "something stands where the artwork goes")


    def test_wayside_things_repeat_and_stay_small(self):
        for kind in wayside.KINDS:
            with self.subTest(kind):
                one, two = kit.studio(), kit.studio(); wayside.build(one, kind); wayside.build(two, kind); p = points(one); self.assertTrue(np.array_equal(p, points(two)))
                self.assertLess(np.hypot(p[:, 0], p[:, 1]).max(), .8); self.assertAlmostEqual(p[:, 2].min(), wayside.FOOT, places=2); self.assertTrue(any(solid for (_, solid), t in one.mesh.triangles().items() if len(t)))


    def test_wall_fittings_repeat_and_keep_to_the_frame_of_the_old_units(self):
        for kind in fittings.KINDS:
            with self.subTest(kind):
                one, two = kit.studio(), kit.studio(); fittings.build(one, kind); fittings.build(two, kind); p = points(one); self.assertTrue(np.array_equal(p, points(two)))
                self.assertLess(abs(p[:, 0]).max(), 1.13); self.assertGreater(p[:, 1].min(), -.7 if kind == "lockers" else -.56); self.assertLess(p[:, 1].max(), .12 if kind == "garden" else .01); self.assertGreater(p[:, 2].min(), 1.0); self.assertLess(p[:, 2].max(), 3.46)
                self.assertTrue(any(solid for (_, solid), t in one.mesh.triangles().items() if len(t)))


if __name__ == "__main__": unittest.main()
