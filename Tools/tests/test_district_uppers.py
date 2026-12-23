"""Verify the reusable upper envelopes on the installed upper host geometry."""

from collections import Counter
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import numpy as np

from Tools.qa.mesh_uv_report import measure, nanite_uv, sections
from Tools.sites.city_gen_v2.districts import assembly, publish, uppers
from Tools.sites.city_gen_v2.districts.uppers import clearance, profiles
from Tools.sites.city_gen_v2.pergola.tests.contacts import contacts
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.urban_blocks.verify.assembly import Manifest
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.sites.city_gen_v2.windward import atlas, panes, survey as glazing


def chart(points, room, blind):
    return tuple(np.round(np.ravel(points), 5)), room, blind


class Envelope(unittest.TestCase):
    def assert_attached(self, t, stock):
        """Check each connected assembly, even e.g. a light above a remote panel."""
        tol = 0.00001
        n, labels = contacts(t.astype(float), tol=tol)
        low, high = stock.min(1), stock.max(1)
        for j in range(n):
            unit = t[labels == j]
            a, b = unit.min((0, 1)) - tol, unit.max((0, 1)) + tol
            use = ((low <= b) & (high >= a)).all(1)
            self.assertTrue(use.any() and clearance.overlaps(unit, stock[use], gap=tol), (a, b))

    def assert_export(self, part, glazing, stock):
        with TemporaryDirectory() as dest:
            info = part.export(Path(dest))
            self.assertEqual(info["collision_triangles"], 0)
            self.assertEqual(info["materials"].count(panes.BASE_GLASS), int(glazing))
            file = Path(dest) / (info["id"] + ".glb")
            self.assertEqual(list(Path(dest).iterdir()), [file])
            tri = read_triangles(file.read_bytes())
            np.testing.assert_array_equal(tri, part.t)
            self.assert_attached(tri, stock)
            counts = Counter()
            for group in measure(file).values():
                counts.update(group)
            self.assertEqual(counts["triangles"], len(tri))
            for name in (
                "flat_xyz",
                "missing_uv",
                "flat_uv",
                "nanite_flat",
                "nanite_reversed",
                "nanite_distorted",
            ):
                self.assertEqual(counts[name], 0, name)
            for name, _, _, coords in sections(file):
                if name != panes.BASE_GLASS:
                    continue
                uv = coords.reshape(-1, 4, 2)
                ids = np.asarray([(i, j) for _, i, j in part.bays])[:, None, :]
                for cooked in (nanite_uv(uv), uv.astype("f2").astype("f4")):
                    self.assertTrue(np.all(np.floor(cooked * 0.5 + 0.125) == ids))
                    self.assertTrue((np.ptp(cooked, axis=1) > 0.1).all())

    def test_installed_hosts(self):
        receipts = profiles.survey_receipts()
        for key, (_, facade, _) in profiles.RECIPES.items():
            if key in profiles.PROBES:
                continue
            with self.subTest(key=key):
                source = (survey.ASSETS / "loc_kit/megacity_v6" / (key + ".glb")).read_bytes()
                self.assertIn(hashlib.sha256(source).hexdigest(), receipts[key])
                stock = read_triangles(source)
                old = panes.start()
                facade(old)
                verified = {chart(*q) for q in old.mesh.bays}
                upper = profiles.Profile.model(key, 1.0, glazing=True)
                metal = profiles.Profile.model(key, 1.0, glazing=False)
                self.assertTrue(upper.name.startswith(profiles.UPPER))
                self.assertTrue(metal.name.startswith(profiles.RISER))
                self.assertTrue({chart(*q) for q in upper.bays} < verified)
                self.assertFalse(clearance.overlaps(upper.t, metal.t))
                self.assert_export(upper, True, stock)
                self.assert_export(metal, False, stock)

    def test_new_hull_measurements(self):
        files = survey.files()
        with TemporaryDirectory() as dest:
            renderer = atlas.compile_renderer(Path(dest))
            cases = [(key, records, False) for key, records in profiles.PROBES.items()]
            cases.extend((key, records, True) for key, records in profiles.HIGH_PROBES.items())
            for key, records, high in cases:
                with self.subTest(key=key, high=high):
                    source = files[key].read_bytes()
                    stock = read_triangles(source)
                    recipe = profiles.RECIPES[key]
                    upper = profiles.Profile.model(key, 1.0, glazing=True, high=high)
                    self.assert_export(upper, True, stock)
                    rays = glazing.sightlines(upper.bays)
                    depth = glazing.probe(renderer, source, rays)
                    self.assertTrue(((depth >= 0.001) & (depth <= 1.0)).all())
                    receipt = (
                        depth.size,
                        round(float(depth.min()) * 1000),
                        round(float(depth.max()) * 1000),
                    )
                    self.assertEqual(receipt, records[hashlib.sha256(source).hexdigest()])
                    if recipe[2]:
                        metal = profiles.Profile.model(key, 1.0, glazing=False)
                        self.assert_export(metal, False, stock)
                        self.assertFalse(clearance.overlaps(upper.t, metal.t))
                        file = Path(dest) / (metal.name + ".glb")
                        metal.export(file.parent)
                        blocked = glazing.probe(renderer, file.read_bytes(), rays)
                        # The survey renderer returns -1 metres on a miss,
                        # relative to a point 4.3 m outside the bay.
                        self.assertTrue(((blocked <= -5.3 + 1e-5) | (blocked >= depth)).all())

    def test_scaled_wing(self):
        key = "mc6_curved_louver_wing_92m"
        normal = profiles.Profile.model(key, 1.0, glazing=True)
        scaled = profiles.Profile.model(key, 0.89, glazing=True)
        self.assertNotEqual(normal.name, scaled.name)
        np.testing.assert_allclose(normal.t.astype(float) * 0.89, scaled.t, atol=0.00001)
        self.assertEqual([p[1:] for p in normal.bays], [p[1:] for p in scaled.bays])
        for scale in (0.0, -1.0, float("nan")):
            with self.assertRaises(ValueError):
                profiles.Profile.model(key, scale, glazing=True)


class Clearance(unittest.TestCase):
    def fit(self, delta=0.0):
        tri = np.array([[[0.0, -1.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 2.4]]])
        part = profiles.Profile("test", {}, [], tri)
        return clearance.Fit.mount(7, 1, "host", [9.0, 6.0 + delta, 28.0, 90.0], part)

    def test_crossing_at_altitude(self):
        fit = self.fit()
        for z in (25.0, 31.0):
            clearance.walks([fit], [np.array([[9.0, 0.0, z], [9.0, 12.0, z]])])
            self.assertFalse(fit.blocked)
        clearance.walks([fit], [np.array([[9.0, 0.0, 28.0], [9.0, 12.0, 28.0]])])
        self.assertEqual(fit.blocked, "walk")

    def test_adjacent_shell(self):
        first, near, far = self.fit(), self.fit(0.03), self.fit(0.2)
        near.row = 8
        far.row = 9
        clearance.paired([first, near, far])
        self.assertEqual(near.blocked, "test")
        self.assertFalse(first.blocked or far.blocked)

    def test_high_tier_repeats_the_entire_fit(self):
        key = profiles.courts.HOSTS["lantern"]
        fixtures = Mock()
        fixtures.city.return_value = {
            "counts": {"procedural_ground_chunks": 2},
            "stage3_buildings_alleys_report": {"total_buildings": 10},
        }
        fixtures.files = {key: Path("tenement.glb")}
        fixtures.signed.return_value = next(iter(profiles.PROBES[key]))
        rows = [(key, [0, 0, 0.0, 0.0, 0.0, 0.0], "base[7]")]
        lower = np.array([[-8.0, 10.22, 13.38], [-6.0, 10.22, 13.38]])
        higher = np.array([[12.4, -3.0, 17.31], [12.4, 3.0, 17.31]])
        with (
            patch.object(clearance.renewal, "load") as registry,
            patch.object(clearance, "neighbors", return_value=2) as neighbors,
        ):
            registry.return_value.block.return_value = 31
            for paths, reason in (([lower], ""), ([lower, higher], "walk")):
                neighbors.reset_mock()
                fits = list(clearance.candidates(fixtures, rows))
                self.assertEqual(clearance.fit(fixtures, rows, iter(paths), fits), 4)
                self.assertEqual(neighbors.call_count, 2)
                self.assertEqual(len(fits), 1)
                self.assertEqual(fits[0].reserved, "walk")
                self.assertEqual(fits[0].blocked, reason)
                self.assertEqual(fits[0].part.name, "ub49_upper_lantern_high")

    def test_transfer_keeps_prior_reservations(self):
        prior, candidate = self.fit(), self.fit(0.03)
        prior.row = 6
        clearance.paired([candidate], existing=[prior])
        self.assertFalse(prior.blocked)
        self.assertEqual(candidate.blocked, prior.part.name)

    def test_group_rejection_preserves_all_contact_candidates(self):
        rng = np.random.default_rng(34)
        groups = 325
        centers = rng.uniform(-63, 63, (groups, 1, 1, 3))
        faces = (centers + rng.normal(size=(groups, clearance.GROUP, 3, 3))).reshape(-1, 3, 3)[:-19]
        boxes = clearance._groups(faces)
        for angle in (0.0, 0.37, 1.99):
            c, s = np.cos(angle), np.sin(angle)
            turn = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]) * np.array([0.59, 0.81, 1.1])[:, None]
            offset = np.array([1793.25, -2080.0, 15.37])
            last = faces[-1] @ turn + offset
            low, high = last.min(0), last.max(0)

            def select(batch):
                t = batch @ turn + offset
                return batch[((t.min(1) <= high) & (t.max(1) >= low)).all(1)]

            kept = list(clearance._portions(faces, boxes, turn, offset, low, high))
            self.assertLess(sum(map(len, kept)), len(faces))
            np.testing.assert_array_equal(select(np.concatenate(kept)), select(faces))

    def test_wrong_host_or_address(self):
        assets = Mock()
        assets.city.return_value = {
            "counts": {"procedural_ground_chunks": 5},
            "stage3_buildings_alleys_report": {"total_buildings": 12},
        }
        key = next(iter(profiles.RECIPES))
        assets.files = {key: Path("modified.glb")}
        assets.signed.return_value = "modified"
        row = [0, 0, 2.0, 0.0, 0.0, 90.0]
        with patch.object(clearance.renewal, "load") as registry:
            registry.return_value.block.return_value = 18
            sample = [(key, row, "base[11]")]
            self.assertFalse(list(clearance.candidates(assets, [(key, row, "base[21]")])))
            self.assertFalse(list(clearance.candidates(assets, [(key, row, "quarter")])))
            with self.assertRaisesRegex(ValueError, "Unsurveyed"):
                list(clearance.candidates(assets, sample))
            with self.assertRaisesRegex(ValueError, "tilted"):
                list(clearance.candidates(assets, [(key, [*row, 0.1, 0.0, 1.0], "base[11]")]))

    def test_job_and_shared_towers_rebuild_together(self):
        base = ["ub49_lot1_body", [5.0, 4.0, 0.0, 0.0]]
        station = ["ub49_station", [2.0, 70.0, 0.0, 0.0]]
        jobs = [dict(bid=1, placements=[base])]
        kit = dict(assemblies=[dict(block=1, placements=[base])], placements=[base, station], parts=[])
        own, other = self.fit(), self.fit(87.0)
        other.bid, other.row = 2, 19
        key = own.part.name = other.part.name = profiles.UPPER + "crown"
        local, shared = uppers._placements(jobs, [own, other])
        publish._with_curbs(kit, dict(jobs=local, parts=[dict(id=key)]))
        kit["placements"].extend(shared)
        published = Manifest.read(kit)
        self.assertEqual(published.blocks, {1: [base, [key, list(own.pose)]]})
        self.assertEqual(published.additions, [station, [key, list(other.pose)]])
        self.assertEqual(jobs[0]["placements"], [base])
        assembly.remove_crossings(kit)
        self.assertEqual(kit["placements"], [base, station])
        self.assertEqual(kit["assemblies"][0]["placements"], [base])
        self.assertFalse(kit["parts"])

    def test_no_second_fitting(self):
        for prefix in profiles.PREFIXES:
            with self.assertRaisesRegex(ValueError, "twice"):
                uppers.stage(".", {}, [{"placements": [[prefix + "test", [0.0, 0.0, 0.0, 0.0]]]}])


if __name__ == "__main__":
    unittest.main()
