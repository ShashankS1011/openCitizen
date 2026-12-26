"""Measured brackets, swept routes, open shoulders and the reversible deck receipt."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import rainwalk
from Tools.sites.city_gen_v2.districts.lookouts import layout
from Tools.sites.city_gen_v2.districts.rainwalk import clearance, flights, shoulders, survey, sweeps
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.urban_blocks import kit, steps
from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


def site(kind, style, x=0.0, score=0.0):
    return survey.Site(
        1,
        kind,
        style,
        (x, 0.0, 0.0, 0.0),
        "ub49_lot1_walk",
        ((x, 2.491), (x, 4.004)) if kind == "edge" else (),
        score,
    )


def art(m):
    return np.concatenate([f for (slot, _), f in m.mesh.triangles().items() if slot >= 0])


def host(folder, name, build):
    m = kit.studio()
    build(m)
    return kit.export(m, name, folder, study=False)


class RainwalkModels(unittest.TestCase):
    def test_contacts_budget_and_envelopes(self):
        flight = kit.studio()
        steps.flight(flight)
        stair = art(flight)
        visible = colliders = 0
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for style, part in rainwalk.BUILDERS.items():
                with self.subTest(style=style):
                    kind = "flight" if part is flights else "edge" if part is shoulders else "well"
                    q = site(kind, style)
                    row = kit.export(rainwalk.model(style), q.part, root, study=False)
                    self.assertFalse(row["lights"])
                    a, b = (
                        read_triangles((root / (q.part + suffix + ".glb")).read_bytes())
                        for suffix in ("", "_c")
                    )
                    self.assertEqual(len(b), row["collision_triangles"])
                    self.assertGreater(len(b), 0)
                    visible += len(a)
                    colliders += len(b)
                    p = np.unique(np.concatenate([a, b]).reshape(-1, 3), axis=0)
                    covered = np.zeros(len(p), bool)
                    for i, (box, z, u) in enumerate(q.volumes()):
                        if i == 1 and kind == "edge":
                            continue
                        covered |= (
                            s.intersects_xy(box, p[:, 0], p[:, 1]) & (p[:, 2] >= z) & (p[:, 2] <= u)
                        )
                    self.assertTrue(covered.all(), p[~covered][:3])
                    if kind == "flight":
                        # All four sub-assemblies must meet the installed steel.
                        self.assertEqual(len(np.unique(groups(a))), 4)
                        labels = groups(np.concatenate([stair, a]))
                        self.assertFalse(set(labels[len(stair) :]) - set(labels[: len(stair)]))
                        # Continuous sloped prisms in the movement proof enclose
                        # all vertices, not just the simplified collision hull.
                        for x, y, z in p:
                            if x < 4.0:
                                self.assertTrue(0.976 <= x <= 3.192 and abs(y) <= 1.245)
                                self.assertTrue(-0.013 <= z <= flights.SLOPE * x - 0.30)
                            elif x > 7.0:
                                self.assertTrue(7.28 <= x <= 10.68 and abs(abs(y) - 0.649) <= 0.186)
                                self.assertTrue(-1.42 <= z - flights.SLOPE * x <= -1.18)
                            else:
                                self.assertTrue(
                                    abs(x - 5.6) < 0.582
                                    and abs(y) < 0.188
                                    and abs(z - 2.315) < 0.0645
                                )
                    else:
                        self.assertEqual(len(np.unique(groups(a))), 1)
                    if style in shoulders.TABLES:
                        # Cover the actual visitor side of a table. Every part
                        # beyond the high table is clear of a standing visitor.
                        self.assertGreater(a[:, :, 1].max(), 2.83)
                        self.assertGreater(p[p[:, 1] > 1.79, 2].min(), 2.33)
                    if style in shoulders.BEDS:
                        self.assertLess(p[:, 2].max(), 1.0)
            self.assertLess(visible, 70000)
            self.assertLess(colliders, 2000)

    def test_flight_mesh_audit_and_body(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            host(root, "ub49_stair", steps.flight)
            sources = Sources((root,))
            self.assertTrue(survey.stock_flight(sources))
            p = sources.proxy(root / "ub49_stair_c.glb")
            p[1, 1] = p[2, 0]
            self.assertFalse(survey.stock_flight(sources))
        q = site("flight", "silt")
        valid = [
            ((0.0, 0.0, 0.0), (4.8, 0.0, 2.62)),
            ((5.6, -2.0, 0.0), (5.6, 2.0, 0.0)),
            ((6.4, 0.0, 2.62), (11.2, 0.0, 5.24)),
        ]
        self.assertTrue(sweeps.stair_passage(q, valid))
        # Endpoints are both outside. The middle passes through the filter.
        self.assertFalse(sweeps.stair_passage(q, [((2.0, -4.0, 0.0), (2.0, 4.0, 0.0))]))


class RainwalkSites(unittest.TestCase):
    def test_bearing_slot_and_rail(self):
        slab = s.box(-10.0, 0.0, 10.0, 8.0)
        rail = s.box(-10.0, 0.04, 10.0, 0.17)
        job = {
            "bid": 1,
            "placements": [("ub49_stair", (0.0, 3.0, 0.0, 0.0))],
            "walks": [[1, 14, -9.0, 4.0, 0.0, 9.0, 4.0, 0.0]],
        }

        def stair(floor):
            return list(
                survey.flight_sites(
                    job, True, [("base", 0.0, floor)], "capitol_civic", rainwalk.Counter()
                )
            )

        self.assertEqual(len(stair(slab)), 1)
        self.assertFalse(stair(slab.difference(s.box(1.0, 3.0, 1.01, 3.15))))

        def edge(guard):
            return list(
                survey.edge_sites(job, "capitol_civic", "walk", 0.0, slab, guard, [(9.0, 8.0)])
            )

        self.assertTrue(edge(rail))
        self.assertFalse(edge(s.Polygon()))
        job["walks"] = []
        self.assertFalse(edge(rail))

    def test_door_activity_rail_and_route(self):
        fixtures = [site("edge", "rill"), site("flight", "silt", 21.0), site("well", "combs", 40.0)]

        def reject(use, line):
            with patch.object(
                sweeps.deck_pockets,
                "_uses",
                return_value=iter(((use, line, 0.57, 0.2, 2.25, 0.68),)),
            ):
                return set(sweeps.protect(None, {}, (), fixtures))

        self.assertEqual(reject("district", [(0.0, 2.998, 0.0)]), {0})
        self.assertFalse(reject("district", [(0.0, 3.1, 0.0)]))
        self.assertEqual(reject("activity", [(0.0, 3.1, 0.0)]), {0})
        self.assertEqual(reject("door_step", [(0.0, 3.1, 0.0)]), {0})
        self.assertEqual(reject("rail", [(23.0, -6.0, 0.0), (23.0, 6.0, 0.0)]), {1})
        self.assertEqual(reject("showcase", [(40.0, 0.0, -0.2)]), {2})
        self.assertFalse(reject("district", [(40.0, 0.0, -4.3)]))

    def test_staged_geometry_and_missing_support(self):
        q = site("edge", "veranda")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            host(root, q.mount, lambda m: m.box(0.0, 0.0, -0.46, 12.0, 16.0, 0.92, m.deck, True))
            host(
                root,
                "ub49_beam",
                lambda m: m.box(0.0, 0.0, 2.5, 15.0, 0.18, 0.18, m.graphite, True),
            )
            # Small bounding shells are always reserved. A giant room must also
            # remain unoccupied, even when the nearest physical wall is distant.
            host(
                root,
                "tn50_test",
                lambda m: (
                    m.box(-6.0, 0.0, 2.0, 0.4, 8.0, 4.0, m.hull, True),
                    m.box(6.0, 0.0, 2.0, 0.4, 8.0, 4.0, m.hull, True),
                ),
            )
            sources = Sources((root,))
            data = dict(
                renewal={"rows": []},
                concourse_floors=[],
                block_part_ids=[q.mount],
                instances=[[0, 0, 0.0, 0.0, 0.0, 0.0]],
            )
            with patch.object(clearance.scene, "retained", return_value=()):

                def hits(poses):
                    return clearance.intruders(sources, data, poses, [q], {})

                self.assertFalse(hits([["ub49_beam", [0.0, -1.0, 0.0, 0.0]]]))
                self.assertIn(0, hits([["ub49_beam", [0.0, 2.812, 0.0, 0.0]]]))
                self.assertIn(0, hits([["tn50_test", [0.0, 0.0, 0.0, 0.0]]]))
                data["instances"] = []
                self.assertEqual(hits([]), {0: "absent installed support"})

    def test_adjoining_rail_and_deck_receipt(self):
        a = site("edge", "veranda", 0.0, 4.0)
        b = site("edge", "rill", 3.67, 2.0)
        c = site("edge", "rill", 6.21, 1.0)
        inside = [dict(bid=1, points=[[1.0, 2.0, 0.0]])]
        selected = rainwalk.choose([a, b, c], inside)
        self.assertEqual([q.style for q in selected], ["veranda", "orchard"])
        self.assertEqual(selected, rainwalk.choose([c, b, a], inside))
        jobs = [dict(bid=1, placements=[], walks=[[1, 14, 0.0, 4.0, 0.0, 1.0, 4.0, 0.0]])]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "meridian_works").mkdir()
            d = SimpleNamespace(work=root, folders=(root,), jobs=jobs, plans=[])
            pieces, poses = [], []
            with patch.object(rainwalk, "measure", return_value=(selected, {}, {})):
                rainwalk.extend(d, {}, pieces, poses, inside)
                with self.assertRaises(ValueError):
                    rainwalk.extend(d, {}, pieces, poses, inside)
            self.assertEqual(jobs[0]["placements"], poses)
            self.assertEqual(jobs[0]["walks"], [[1, 14, 0.0, 4.0, 0.0, 1.0, 4.0, 0.0]])
            self.assertTrue((root / "rainwalk.json").is_file())
            legacy = [["ub49_span_stub", [0.0, 0.0, 0.0, 0.0]]]
            doc = dict(parts=[], assemblies=[], placements=list(legacy))
            self.assertEqual(layout._place(doc, pieces, poses), 0)
            layout.strip(doc)
            self.assertEqual(doc, dict(parts=[], assemblies=[], placements=legacy))


if __name__ == "__main__":
    unittest.main()
