"""Probe the visible workwear with the same sampled geometry as -ArmReview."""
import unittest

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "Requires numpy")
class GarmentShell(unittest.TestCase):
    def test_legacy_take_and_carried_cases(self):
        from Tools.qa.garment_shell import hand_contacts

        self.assertEqual(hand_contacts([{"enabled": 1}]), {})
        empty = dict(natural_swing="1", thumb_01_l_flex_deg="", index_02_r_flex_deg="0.00", case_prop="")
        small = dict(empty, case_prop="prop_cargo_crate_small", case_left_cm=".04", case_right_cm=".02",
                     case_thumb_up=".97", thumb_01_l_flex_deg="23.", index_02_r_flex_deg="20.")
        large = dict(small, case_prop="prop_cargo_crate", case_right_cm=".18", case_thumb_up=".95")
        result = hand_contacts([empty, small, large])
        self.assertEqual(result["prop_cargo_crate_small"]["error_cm_median_max"], [.03, .04])
        self.assertEqual(result["prop_cargo_crate"]["min_thumb_up"], .95)
        self.assertEqual(result["index_02_flex_deg_median"], 20.)
        self.assertEqual(result["thumb_01_flex_deg_median"], 23.)
        self.assertNotIn("pinky_02_flex_deg_median", result)

    def test_nonuniform_intervals_and_actor_teleport(self):
        from Tools.qa.garment_shell import wrist_motion

        times = (0., .018, .05, .074, .094, .122, .45, .468)
        rows = []
        for i, time in enumerate(times):
            # A discontinuous origin shift must not move a wrist in the pose.
            centre = (1234567. if i >= 3 else .02)+i*.12
            row = dict(time=time)
            for key in ("hand_l", "hand_r", "pelvis"):
                for axis in "xyz":
                    row[key+"_"+axis] = centre
            row["hand_l_x"] += time*63.
            rows.append(row)
        self.assertEqual(wrist_motion(rows)["wrist_residual_cm_peak"], 0.)
        rows[3]["hand_r_y"] += 7.
        rows[6]["hand_l_z"] -= 50.  # over a gap in the recording
        result = wrist_motion(rows)
        self.assertEqual(result["wrist_residual_cm_peak"], 7.)
        self.assertEqual(result["wrist_residual_time_side"], (.074, "r"))

    def test_visible_mesh_bind_roundtrip(self):
        from Tools.qa.garment_shell import Garment, STREET, SUITS, TABLE

        paths = (SUITS / "SKM_Orbital_flight_pilot.fbx", SUITS / "SKM_Orbital_colonist.fbx",
                 SUITS / "SKM_Orbital_heavysetfemale.fbx", STREET / "SK_Street_pilot.fbx")
        if not all(p.is_file() for p in paths):
            self.skipTest("Requires the original wardrobe and street exports")
        baked = TABLE.read_text()
        for path in paths:
            with self.subTest(path=path.name):
                g = Garment(path)
                self.assertTrue(10. < g.bind["upperarm_l"][0, 3] < 23.)
                self.assertGreater(g.bind["hand_l"][1, 3], 12.)
                self.assertGreater(g.sleeves["l"].sum(), 50)
                self.assertTrue(np.allclose(g.skin(g.bind)[g.valid], g.vertices[g.valid], atol=.0001))
                self.assertIn(g.profile_row(), baked)
                # All nine regions are disjoint. The compact skin must
                # agree with full skinning at their original vertex ids.
                masks = [g.torso, *g.thighs.values(), *g.caps.values(),
                         *g.sleeves.values(), *g.palms.values()]
                self.assertLessEqual(np.sum(masks, axis=0).max(), 1)
                reference = np.concatenate([g.vertices[m] for m in masks])
                self.assertTrue(np.allclose(g._points(g.bind), reference, atol=.0001))
                # Local arm measures must survive a planetary frame change.
                world = np.eye(4)
                world[:3, :3] = [[0., -1., 0.], [0., 0., 1.], [-1., 0., 0.]]
                world[:3, 3] = [912., 21.e5, -1.e6]
                rotated = {name: world @ bone for name, bone in g.bind.items()}
                self.assertTrue(np.allclose(g.posture(g.bind), g.posture(rotated), atol=.001))

    def test_thighs_and_pockets_follow_the_leg(self):
        from Tools.qa.garment_shell import Garment, SUITS

        path = SUITS / "SKM_Orbital_flight_pilot.fbx"
        if not path.is_file():
            self.skipTest("Requires the pilot export")
        g = Garment(path)
        waist = g.profile()[1]
        for side in "lr":
            bone = g.bind["thigh_"+side]
            pocket = np.array(g.pocket(side, waist))
            centre = bone[:3, :3] @ pocket + bone[:3, 3]
            self.assertGreater(abs(centre[0]), waist+1.)
            self.assertLess(centre[2], bone[2, 3]-9.)
            self.assertIn(side, g.thighs)
            self.assertGreater(g.vertices[g.thighs[side], 2].min(),
                               g.bind["calf_"+side][2, 3]+6.)
        # An upward step must not treat a forward-projecting shoe as
        # part of the torso. Probe the same leg in both orientations.
        up = np.array([0., 0., 1.])
        out = np.array([1., 0., 0.])
        thigh = np.array([[10., 0., z] for z in range(-24, 0)])
        probes = np.array([[8., 0., -14.], [11., 0., -14.], [2., 0., -65.]])
        rotation = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
        for r in (np.eye(3), rotation):
            gaps = g._gap(thigh @ r.T, probes @ r.T, np.zeros(3), -35.*r @ up, r @ out)
            self.assertTrue(np.allclose(gaps[:2], [-2., 1.]))
            self.assertTrue(np.isinf(gaps[2]))

    def test_visible_sleeve_intersection(self):
        from Tools.qa.garment_shell import Garment, SUITS

        path = SUITS / "SKM_Orbital_flight_pilot.fbx"
        if not path.is_file():
            self.skipTest("Requires the pilot export")
        garment = Garment(path)

        def sample(angle):
            bones = {k: v.copy() for k, v in garment.bind.items()}
            c, s = np.cos(angle), np.sin(angle)
            for side, sign in (("l", 1.), ("r", -1.)):
                pivot = bones["upperarm_"+side][:3, 3].copy()
                turn = np.eye(4)
                turn[:3, :3] = [[c, 0., sign*s], [0., 1., 0.], [-sign*s, 0., c]]
                turn[:3, 3] = pivot - turn[:3, :3] @ pivot
                for key in ("upperarm_", "lowerarm_", "hand_"):
                    bones[key+side] = turn @ bones[key+side]
            span, gaps, palms = garment.surface(bones)
            self.assertGreater(span, 30.)
            self.assertGreater(palms["l"].size, 100)
            return [np.mean(q < -.5) for q in gaps.values()]

        # Pull both sleeves in against the suit. Their actual skinned
        # surfaces should cross the torso much more than in the A pose.
        link = garment.bind["lowerarm_l"][:3, 3]-garment.bind["upperarm_l"][:3, 3]
        apart, touching = sample(0.), sample(np.arctan2(link[0], -link[2]))
        for old, new in zip(apart, touching):
            self.assertLess(old, .01)
            self.assertGreater(new, .23)


if __name__ == "__main__":
    unittest.main()
