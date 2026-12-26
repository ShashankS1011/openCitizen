"""Selective street-wall salvage on signed, sloped and partially dressed faces."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.chunk_mesh import _GLB
from Tools.sites.city_gen_v2.districts.lower_city import quays, survey
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


def span(**changes):
    q = survey.Span(
        bid=37,
        edge=1,
        zone="east_foundry",
        axis=survey.Axis(2.0, -7.0, 0.0),
        z=17.0,
        x0=-12.0,
        x1=12.0,
        left=14.66,
        right=15.68,
        pavement=2.6,
        depth=0.0,
        profile=((-12.0, 14.66), (-0.92, 14.82), (3.0, 15.19), (12.0, 15.68)),
        sill_left=14.664,
        sill_right=15.684,
        hosts=("meridian_next_chunk_15",),
    )
    return replace(q, **changes)


class QuayTests(unittest.TestCase):
    def test_partial_aperture_and_station_landings_do_not_cost_whole_street(self):
        q = span()
        solid = s.box(-12.0, -2.6, 12.0, 0.0)
        gap = s.box(-1.3, -3.0, 1.6, -0.75)
        # Another stair at the right leaves too little width for a last unit.
        entries = [q.axis.box(7.0, -0.19, 10.4, 0.14)]
        slots = list(quays.plan([q], {q: solid.difference(gap)}, entries))
        self.assertEqual(len(slots), 2)
        self.assertLessEqual(slots[0].right, -1.3 - quays.END_MARGIN + 0.001)
        self.assertGreaterEqual(slots[1].left, 1.6 + quays.END_MARGIN - 0.001)
        self.assertLessEqual(slots[1].right, 7.0 - quays.END_MARGIN + 0.001)
        self.assertGreater(sum(v.width for v in slots), 14.0)
        self.assertEqual(list(quays.plan([q], {}, entries)), [])

    def test_raw_backing_excludes_finished_sections_and_inward_returns(self):
        q = span()

        def section(a, b):
            pts = np.array([(a, 0.0, -2.7), (b, 0.0, -2.7), (b, 0.0, 0.0), (a, 0.0, 0.0)])
            return pts[np.array([[0, 1, 2], [0, 2, 3]])].astype(np.float32)

        doc = _GLB("check")
        doc.primitive(section(0.0, 12.0), ("mer_plaza_granite", (0.4, 0.44, 0.48)))
        doc.primitive(section(-12.0, -0.11), ("mn_retaining_wall", (0.22, 0.24, 0.28)))
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "wall.glb"
            doc.write(path)
            faces = quays._raw(path)
        origin = [q.axis.x, q.axis.y, q.z]
        self.assertEqual(len(faces), 2)
        signed = quays._backing(q, origin, faces)
        self.assertTrue(signed.contains(s.Point(-4.0, -1.0)))
        self.assertFalse(signed.contains(s.Point(4.0, -1.0)))
        self.assertTrue(quays._backing(q, origin, faces[:, ::-1]).is_empty)
        self.assertTrue(quays._backing(q, origin, faces + [0.0, 0.012, 0.0]).is_empty)

    def test_export_all_styles_and_stay_clear_of_pavement_and_coping(self):
        zones = (
            "east_foundry",
            "maritime_harbor",
            "midtown_residential",
            "neon_underworld",
            "grand_starport",
        )
        strips = [quays.Strip(span(zone=z), -11.6, 11.6) for z in zones]
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            records = list(quays.assemble(folder, strips))
            self.assertEqual(len(records), len(zones))
            self.assertGreaterEqual(len({r["triangles"] for r, _ in records}), 4)
            for (record, (key, pose)), stripe in zip(records, strips, strict=True):
                q = stripe.span
                self.assertEqual(pose, stripe.pose)
                self.assertFalse(record["lights"])
                self.assertGreater(record["collision_triangles"], 0)
                for ext in (".glb", "_c.glb"):
                    f = read_triangles((folder / (key + ext)).read_bytes())
                    self.assertTrue(np.isfinite(f).all())
                    self.assertLess(abs(f[:, :, 0]).max(), stripe.width * 0.5)
                    self.assertGreater(f[:, :, 1].min(), -0.19)
                    self.assertLess(f[:, :, 1].max(), 0.005)
                    self.assertLess(f[:, :, 2].max(), -0.10)
                    gap = f[:, :, 2] + q.z - q.floor(f[:, :, 0] + stripe.centre)
                    self.assertGreater(gap.min(), 0.11)
            self.assertEqual(
                [r["signature"] for r, _ in records],
                [r["signature"] for r, _ in quays.assemble(folder, strips)],
            )

    def test_pending_walk_and_pose_inventory_does_not_mutate_the_business_manifest(self):
        data = dict(walks=[[0, 12]], block_part_ids=["foo"], instances=[[0, 0, 1.0, 2.0, 3.0, 0.0]])
        jobs = [dict(walks=[[4, 17]], activity=[{"id": "counter"}])]
        pending = quays._pending(
            data, jobs, [("foo", [2.0, 1.0, 3.0, 0.0]), ("bar", [1.0, 2.0, 3.0, 0.0])]
        )
        self.assertEqual(data["block_part_ids"], ["foo"])
        self.assertEqual(len(data["walks"]), 1)
        self.assertEqual(len(data["instances"]), 1)
        self.assertEqual([v[0] for v in pending["instances"]], [0, 0, 1])
        self.assertEqual(pending["walks"], [[0, 12], [4, 17]])
        self.assertEqual(pending["activity"]["places"], [{"id": "counter"}])
        with self.assertRaises(ValueError):
            quays._pending(dict(data, block_part_ids=[quays.PREFIX + "occupied"]), jobs, [])


if __name__ == "__main__":
    unittest.main()
