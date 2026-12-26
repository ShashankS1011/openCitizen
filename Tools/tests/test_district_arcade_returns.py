"""Exact slab and door returns, gallery circulation and signed stock reuse."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import arcade_returns as arcades
from Tools.sites.city_gen_v2.districts.arcade_returns import survey as ar, allocation, millwork
from Tools.sites.city_gen_v2.districts.lookouts import layout
from Tools.sites.city_gen_v2.districts.rainwalk import clearance, sweeps
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.quarters.plan import Axis
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


def plane(x0, x1, z0, z1, y=0.0):
    p = np.asarray([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]])
    return p[[[0, 1, 2], [0, 2, 3]]]


def site(profile, source=(0.0, 0.0, 0.0, 0.0)):
    mount = ar.Seat("rear", 1, 0, Axis(0.0, 0.0, 0.0), 0.0, profile)
    return ar.Fit(17, 1, ar.GALLERIA, source, mount, "bourse", "capitol_civic")


class Seats(unittest.TestCase):
    def test_actual_wall_required(self):
        q = site("case").socket
        wall = plane(-1.6, 1.6, -0.1, 3.8)
        self.assertFalse(ar.exposed(wall, q))
        self.assertTrue(ar.exposed(wall[:, ::-1], q))
        self.assertTrue(ar.exposed(wall, q, np.array([True, False])))
        # A convex hull, a corner sample, or the shorter old proxy would all
        # bridge this 16 mm seam. The two standing triangles must actually meet.
        interrupted = np.concatenate(
            [plane(a, b, -0.1, 3.8) for a, b in ((-1.6, 0.34), (0.356, 1.6))]
        )
        self.assertEqual(ar.exposed(interrupted, q), "partial seat")
        beyond = np.concatenate([wall, plane(0.33, 0.67, 0.75, 0.83, -0.334)])
        self.assertFalse(ar.exposed(beyond, q))
        obstruction = np.concatenate([wall, plane(0.33, 0.67, 0.75, 0.83, -0.126)])
        self.assertEqual(ar.exposed(obstruction, q), "existing relief")

    def test_existing_louvre_stays(self):
        q = site("cornice").socket
        wall = plane(-3.0, 3.0, -0.1, 0.82)
        grille = plane(-0.45, 0.45, 0.08, 0.402, -0.134)
        self.assertFalse(ar.exposed(np.concatenate([wall, grille]), q))
        for translation in ((0.11, 0.0, 0.0), (0.0, 0.0, 0.083)):
            self.assertTrue(ar.exposed(np.concatenate([wall, grille + translation]), q))

    def test_landing_underside(self):
        q = site("soffit").socket
        slab = plane(-3.76, 3.76, -0.1, 6.2)[:, :, (0, 2, 1)] * [1.0, -1.0, 1.0] + [0.0, 0.0, 0.69]
        self.assertFalse(ar.exposed(slab, q))
        self.assertTrue(ar.exposed(slab + [0.0, 0.0, 0.01], q))
        self.assertTrue(ar.exposed(slab + [0.12, 0.0, 0.0], q))

    def test_forecourt_direction(self):
        q = site("case")
        body = ar.Fronts(
            {
                "chunks": [
                    {
                        "streets": [
                            dict(
                                p0=[-60.0, 21.0, 0.0],
                                p1=[88.0, 21.0, 0.0],
                                width_m=12.0,
                                sidewalk_m=3.0,
                            )
                        ]
                    }
                ]
            },
            [],
        )
        self.assertTrue(body.facing(q))
        # Same distance to the centreline, but a different approach vector.
        self.assertFalse(body.facing(replace(q, index=18, source=(0.0, 0.0, 0.0, 180.0))))
        self.assertFalse(body.facing(replace(q, index=19, source=(0.0, 0.0, 12.0, 0.0))))

    def test_exact_owner(self):
        q = site("case", (8.5, 12.0, 4.27, 188.0))
        self.assertTrue(ar.bearing(q, "base[17]", q.source))
        self.assertFalse(ar.bearing(q, "base[16]", q.source))
        self.assertFalse(ar.bearing(q, "base[17]", q.source[:-1] + (188.01,)))
        self.assertFalse(ar.bearing(q, "quarter[17]", q.source))
        # An identical wall from a second host is still an obstruction.
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            m = kit.studio()
            m.box(0.0, 0.05, 2.0, 4.0, 0.11, 4.0, m.stone, True)
            kit.export(m, ar.GALLERIA, folder, study=False)
            scene = Sources((folder,))
            row = (ar.GALLERIA, [0.0, 0.0, *q.source], "base[17]")

            def blocked(rows):
                with (
                    patch.object(clearance, "installed", return_value=rows),
                    patch.object(clearance.scene, "calibration", return_value={}),
                ):
                    return clearance.intruders(scene, {}, [], [q], {}, host=ar.bearing)

            self.assertFalse(blocked([row]))
            self.assertIn(0, blocked([row, (*row[:2], "base[18]")]))
            self.assertIn(0, blocked([]))


class Programme(unittest.TestCase):
    def test_delivery_and_clear_aisle(self):
        q = site("vault")

        def pass_at(y, z, use):
            route = [(-4.0, y, z), (4.0, y, z)]
            with patch.object(
                sweeps.deck_pockets, "_uses", return_value=[(use, route, 0.57, 0.2, 2.25, 0.7)]
            ):
                return sweeps.protect(None, {}, [], [q])

        self.assertFalse(pass_at(-1.82, 0.0, "walks"))
        self.assertTrue(pass_at(-1.82, 0.51, "walks"))
        self.assertTrue(pass_at(-1.24, 0.0, "walks"))
        self.assertTrue(pass_at(-0.77, 0.0, "activity"))
        self.assertFalse(pass_at(-1.82, 4.4, "walks"))

    def test_chamber_and_bay_choice(self):
        original = site("case")
        q = [replace(original, socket=s) for s in ar.sockets(ar.GALLERIA)]
        self.assertFalse(allocation.conflicts(ar.approve(q)))
        seats = ar.approve(q)
        self.assertTrue(any(v.socket.profile == "soffit" for v in seats))
        alone = [x for x in seats if x.socket.wing >= 0]
        self.assertFalse(any(i.fit.socket.profile == "soffit" for i in allocation.schedule(alone)))
        first = list(allocation.schedule(seats))
        self.assertTrue(any(i.fit.socket.profile == "soffit" for i in first))
        self.assertEqual(first, list(allocation.schedule(list(reversed(seats)))))
        self.assertEqual(sum(i.style == "orrery" for i in first), 1)
        duplicate = replace(original, index=21)
        self.assertEqual(len(list(allocation.schedule([original, duplicate]))), 1)
        high = [q for q in q if q.socket.profile != "case"]
        self.assertTrue(
            any(
                q.socket.face == "rear" and q.socket.bay == 0 and q.socket.profile == "insert"
                for q in ar.approve(high)
            )
        )

    def test_shared_stock_receipt(self):
        fitted = allocation.Installation(site("retail"), "market")
        poses = list(fitted.placements())
        self.assertEqual(len(poses), 5)
        self.assertTrue(all(k in millwork.STOCK for k, p in poses[1:]))
        keys = {k for k, p in poses}
        # A lower street cabinet can be used twice in the same sealed run.
        poses.append([poses[-1][0], [420.0, 27.0, 8.0, 90.0]])
        rows = [{"id": k, "collision_triangles": 12} for k in sorted(keys)]
        shell = dict(assemblies=[], placements=[["ub49_span_keel", [0.0, 0.0, 0.0, 0.0]]], parts=[])
        layout._place(shell, rows, poses)
        layout.strip(shell)
        self.assertEqual(shell["placements"], [["ub49_span_keel", [0.0, 0.0, 0.0, 0.0]]])
        self.assertFalse(shell["parts"])
        self.assertFalse(millwork.inventory(None, rows))

    def test_merchandise_support(self):
        for style in arcades.STYLES["retail"]:
            m = arcades.model("retail", style)
            t = np.concatenate(list(m.mesh.triangles().values()))
            for x in millwork.CENTRES:
                pts = t - [x, -millwork.RECESS, millwork.BASE]
                # Visible frames and collision kit must clear all shelves,
                # including the stock toe and the top of the door actuators.
                bad = (
                    (pts.min(1) <= [0.721, 0.022, 2.599]) & (pts.max(1) >= [-0.721, -0.588, 0.0004])
                ).all(1)
                self.assertFalse(bad.any())
                slab = pts[np.max(abs(pts[:, :, 2]), axis=1) < 0.0002]
                self.assertGreater(len(slab), 1)
                self.assertTrue(
                    s.union_all(s.polygons(slab[:, :, :2])).covers(
                        s.box(-0.719, -0.586, 0.719, 0.019)
                    )
                )
            self.assertTrue(
                all(v - u > 1.444 for u, v in zip(millwork.CENTRES, millwork.CENTRES[1:]))
            )


class Models(unittest.TestCase):
    def test_pairing_metal_contact_and_cost(self):
        visual = collision = 0
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for family, styles in arcades.STYLES.items():
                for name in styles:
                    with self.subTest(family=family, name=name):
                        key = ar.PREFIX + family + "_" + name
                        row = kit.export(arcades.model(family, name), key, folder, study=False)
                        self.assertFalse(row["lights"])
                        a, b = (
                            read_triangles((folder / (key + suffix + ".glb")).read_bytes())
                            for suffix in ("", "_c")
                        )
                        self.assertEqual(len(b), row["collision_triangles"])
                        self.assertGreater(len(b), 0)
                        self.assertEqual(len(np.unique(groups(a))), 1)
                        if family == "soffit":
                            self.assertGreater(a[:, :, 2].max(), 0.69)
                        else:
                            self.assertGreater(a[:, :, 1].max(), 0.001)
                        visual += len(a)
                        collision += len(b)
        self.assertLess(visual, 95000)
        self.assertLess(collision, 3900)
