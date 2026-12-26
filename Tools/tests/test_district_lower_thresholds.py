"""Thresholds must follow a bending public street and clear the real sill."""

from __future__ import annotations

from types import SimpleNamespace
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts.lower_city import addresses, lining, survey
from Tools.sites.city_gen_v2.districts.street_edges.survey import Wall
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact


def room(dip):
    # A six-metre unit at one end of a longer frontage, with an off-centre
    # break in the grade. A straight chord would miss the pavement by ~7 cm.
    p = survey.Span(
        bid=1,
        edge=2,
        zone="harbor",
        axis=survey.Axis(118.4, -432.8, 31.0),
        z=22.0,
        x0=-6.0,
        x1=8.0,
        left=16.0,
        right=16.0,
        pavement=2.0,
        depth=4.0,
        sill_left=15.996,
        sill_right=16.004,
        profile=(
            (-6.0, 16.0),
            (1.0, 16.0),
            (3.62, 16.0 - dip),
            (7.0, 16.0),
            (8.0, 16.0),
        ),
        hosts=("meridian_next_chunk_22",),
    )
    return addresses.House(p, 1.0, 7.0, 16.0, 20.5, False, 4)


def installed(h):
    model = studio()
    lining._floor(model, h, SimpleNamespace(accent=lining.ALLOY, lamp=lining.INK))
    sections = model.mesh.triangles()
    solid = np.concatenate([t for (_, collides), t in sections.items() if collides])
    trim = np.concatenate([t for (_, collides), t in sections.items() if not collides])
    return Wall(1, 2, h.z, h.axis, h.width, solid, None), trim


class ThresholdTests(unittest.TestCase):
    def test_lip_follows_street_and_wall_covers_cut(self):
        self.assertGreaterEqual(lining.LIP, -survey.FRONT)
        for bend in (0.071, -0.084):
            h = room(bend)
            floor, _ = installed(h)
            xs = np.r_[np.linspace(-h.reveal, h.reveal, 221), -0.38]
            street = h.span.floor(xs + h.centre)
            lip = floor.floor(xs, lining.LIP) + h.z
            self.assertGreater((lip - street).min(), 0.005)
            self.assertLess((lip - street).max(), 0.020)
            cut = np.interp(xs, [-h.reveal, h.reveal], h.sill)
            wall = floor.floor(xs, 0.0) + h.z
            self.assertGreater((wall - cut).min(), 0.00999)
            # The rising floor must cross the wall before relaxing to level.
            self.assertGreaterEqual((wall - lip).min(), -1e-6)
            np.testing.assert_allclose(floor.floor(xs, lining.THROAT), 0.0, atol=1e-6)

    def test_ramp_has_no_missing_faces_and_entering_feet_stay_on_it(self):
        h = room(0.071)
        floor, _ = installed(h)
        width = 2 * (h.reveal + 0.074)
        t = floor.faces[floor.up & (floor.hi[:, 1] < lining.THROAT + 1e-5)].astype(
            float
        )
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        self.assertAlmostEqual(
            normal[:, 2].sum() * 0.5, width * (lining.THROAT - lining.LIP), places=5
        )
        xs, ys = np.meshgrid(
            np.linspace(-h.reveal, h.reveal, 61),
            np.linspace(lining.LIP, lining.THROAT, 31),
        )
        self.assertTrue(np.isfinite(floor.floor(xs, ys)).all())
        y = np.r_[-0.067, ys[:, 0]]
        expected = [lining.ramp_z(h, 0.0, v) for v in y]
        np.testing.assert_allclose(floor.floor(0.0, y), expected, atol=1e-6)

    def test_angled_merged_floor_hits_the_end_of_the_entrance_exactly(self):
        # Exact station of the last stride on interior.entrance. Oblique
        # frontage poses round each merged float32 position independently.
        h = room(0.071)
        pose = survey.Axis(27.347, -12.903, 31.0)
        z = -6.84
        model = studio()
        lining._floor(
            model.moved(pose.x, pose.y, z, pose.angle),
            h,
            SimpleNamespace(accent=lining.ALLOY, lamp=lining.INK),
        )
        sections = model.mesh.triangles()
        scene = Triangles()
        scene.index_faces(
            np.concatenate([t for (_, solid), t in sections.items() if solid])
        )
        points = np.array(
            [
                (*pose.xy(x, lining.THROAT + dy), z)
                for x in np.linspace(-h.reveal, h.reveal, 47)
                for dy in (-1e-6, -1e-7, 0.0, 1e-7, 1e-6)
            ]
        )
        np.testing.assert_allclose(contact(scene, points), 0.0, atol=1e-6)

    def test_both_light_strips_and_threshold_trim_conform_to_the_slope(self):
        for h in (room(0.071), room(-0.084)):
            floor, trim = installed(h)
            bands = trim[trim[:, :, 1].min(1) < lining.THROAT - 1e-5]
            self.assertTrue((bands[:, :, 1].min(1) < 0.18).any())
            self.assertTrue((bands[:, :, 1].max(1) > 1.0).any())
            x, y, z = np.vstack((bands.reshape(-1, 3), bands.mean(1))).T
            clearance = z - floor.floor(x, y)
            self.assertGreater(clearance.min(), 0.001)
            self.assertLess(clearance.max(), 0.008)


if __name__ == "__main__":
    unittest.main()
