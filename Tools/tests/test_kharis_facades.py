"""Offline geometry, contact, approach and binding checks for the occupied halls of Mos Karris."""

from __future__ import annotations

import json
import re
import unittest
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from ..sites.city_gen_v2.kharis_craft import survey as source
from ..sites.city_gen_v2.kharis_facades import build, clearance, halls, layout, survey
from ..sites.city_gen_v2.kharis_medina import MANIFEST, SIDECARS
from ..sites.city_gen_v2.kharis_windworks.clay import turn
from ..sites.city_gen_v2.mesh_contacts import _components
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal.import_kharis_facades import FOLDER, NAMES, PARTS, SCHEMA, SOLIDS
from .test_kharis_windworks import _attributes

PRIVATE = Path(__file__).resolve().parents[2] / "Source/SpaceGame/Private"


def _closed_volumes(tri):
    """Weld UV splits, then check every oriented edge and each signed volume.

    Seams between adjacent cloth panels can have two pairs of edges.
    All copies of an edge must still cancel in opposite directions.
    """
    p, flat = np.unique(tri.reshape(-1, 3).round(6), axis=0, return_inverse=True)
    f = flat.reshape(-1, 3)
    a, b = f.ravel(), np.roll(f, 1, axis=1).ravel()
    edges = np.minimum(a, b) * len(p) + np.maximum(a, b)
    _, codes = np.unique(edges, return_inverse=True)
    if np.any(np.bincount(codes.ravel(), np.sign(a - b))):
        raise AssertionError("Open or inconsistent profile")
    _, labels = _components(a, b, len(p))
    tag = labels[f[:, 0]]
    # Translate each disconnected casting before the signed volume sum.
    _, first = np.unique(tag, return_index=True)
    local = tri - tri[first[tag], :1]
    return np.bincount(tag, np.sum(local[:, 0] * np.cross(local[:, 1], local[:, 2]), axis=1) / 6.0)


class FacadeArt(unittest.TestCase):
    def test_recipe_replays_with_existing_materials(self):
        prior = build.installed(build.KIT)
        self.assertEqual(tuple(q["id"] for q in prior), PARTS)
        self.assertEqual(len(SOLIDS), 25)
        # Rebuild outside the production catalogue. Some last bits can
        # differ across platforms. Require identical signatures locally.
        with TemporaryDirectory() as folder:
            tmp = Path(folder)
            build.compile_kit(tmp)
            a = build.installed(tmp)
            build.compile_kit(tmp)
            b = build.installed(tmp)
            self.assertEqual(a, b)
            for old, new in zip(prior, a, strict=True):
                with self.subTest(key=old["id"]):
                    for tag in ("id", "materials", "triangles", "moving", "glass", "collision_triangles"):
                        self.assertEqual(old.get(tag), new.get(tag))
                    for tag in ("bounds_min", "bounds_max"):
                        np.testing.assert_allclose(old[tag], new[tag], atol=2.0e-5)
            # Suppressing a companion must invalidate a staged import.
            f = tmp / (PARTS[0] + "_c.glb")
            f.rename(tmp / "unpaired.glb")
            with self.assertRaises((ValueError, FileNotFoundError)):
                build.installed(tmp)

    def test_closed_relief_uv_normals_and_bodies(self):
        count = 0
        for key in NAMES:
            for suffix in ("", "_c") if key in SOLIDS else ("",):
                path = build.KIT / ("kc01_" + key + suffix + ".glb")
                with self.subTest(name=path.stem):
                    t = read_triangles(path.read_bytes()).astype(np.float64)
                    self.assertTrue(np.isfinite(t).all())
                    v = _closed_volumes(t)
                    self.assertGreater(v.min(), 0.0)
                    count += len(v)
                    if suffix:
                        self.assertLess(len(t), 400)
                    for p, n, uv, colour in _attributes(path):
                        self.assertTrue(np.isfinite(uv).all())
                        self.assertTrue((colour[:, :, 3] == 255).all())
                        np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1.0, atol=1.0e-5)
                        normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
                        area2 = np.linalg.norm(normal, axis=1)
                        self.assertGreater(area2.min(), 1.0e-10)
                        cosine = np.sum(n.mean(1) * normal, axis=1) / area2
                        self.assertGreater(cosine.min(), -0.05)
                        u = uv[:, 1] - uv[:, 0]
                        w = uv[:, 2] - uv[:, 0]
                        self.assertGreater(abs(u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]).min(), 1.0e-11)
        self.assertGreater(count, 3000)

    def test_catalogue_matches_runtime_roles(self):
        header = (PRIVATE / "SpaceFacadeKit.h").read_text()
        names = tuple(re.findall(r'TEXT\("(kc01_[a-z_]+)"\)', header))
        self.assertEqual(names, PARTS)
        self.assertEqual(set(names[: len(SOLIDS)]), {"kc01_" + k for k in SOLIDS})
        self.assertIn(f"SolidModels = {len(SOLIDS)};", header)
        self.assertEqual({p.stem for p in build.KIT.glob("kc01_*_c.glb")}, {"kc01_" + k + "_c" for k in SOLIDS})
        self.assertLess(sum(o["triangles"] for o in build.installed(build.KIT)), 360000)


def _local_boxes_cross(start, end, mid, extent, radius, height):
    """Independent segment-box SAT, including stationary hand and seat marks.

    A foot at position p occupies [p.z-.08, p.z+height]. Expanding the
    obstacle down by height and up by .08 reverses that interval. Test the
    three face axes and the three cross axes with the line direction.
    """
    step = (end - start) * 0.5
    c = start + step - mid + 0.5 * np.array([0.0, 0.0, height[0] - height[1]])
    e = extent + np.array([radius, radius, 0.5 * sum(height)])
    use = np.all(abs(c) <= e + abs(step), axis=1)
    if not use.any():
        return False
    k = (1, 2, 0)
    l = (2, 0, 1)
    e = e[use]
    d = abs(step)
    limit = e[:, k] * d[list(l)] + e[:, l] * d[list(k)]
    return np.all(abs(np.cross(c[use], step)) <= limit + 1.0e-12, axis=1).any()


def _approaches(routes):
    starts = np.asarray([a for a, _, _, _ in routes])
    ends = np.asarray([b for _, b, _, _ in routes])
    radii = np.asarray([r for _, _, r, _ in routes])
    heights = np.asarray([h for _, _, _, h in routes])
    widths = np.column_stack((radii, radii, heights))
    upper = np.maximum(starts, ends) + widths
    widths[:, 2] = 0.08
    return np.minimum(starts, ends) - widths, upper


def _near(lo, hi, lower, upper):
    return np.flatnonzero(
        (lower[:, 0] <= hi[0])
        & (upper[:, 0] >= lo[0])
        & (lower[:, 1] <= hi[1])
        & (upper[:, 1] >= lo[1])
        & (lower[:, 2] <= hi[2])
        & (upper[:, 2] >= lo[2])
    )


def _faces(module):
    tri = module.faces.astype(np.float64)
    a, b = tri.min(1), tri.max(1)
    return (a + b) * 0.5, (b - a) * 0.5


def _poses(plan):
    for seat, instance in zip(plan["mounts"], plan["instances"], strict=True):
        n, j, x, lift, stand = seat
        key, shade, *pos, yaw = instance
        host = plan["anchors"][n]
        assert shade == 0 and 0 <= j < 4 and 0 <= n < len(plan["anchors"])
        yield host, NAMES[key], j, x, lift, stand, np.asarray(pos), yaw


class FacadeClearance(unittest.TestCase):
    def test_foot_segment_not_reversed(self):
        t = np.asarray([0.06, 0.06, 0.05])
        e = t[None, :]
        for low in (0.0, 1.7, 1.99):
            mid = np.asarray([[0.0, 0.0, low]])
            self.assertTrue(_local_boxes_cross(np.zeros(3), np.zeros(3), mid, e, 0.35, (2.0, 0.08)))
            self.assertTrue(
                _local_boxes_cross(
                    -np.array([1.0, 1.0, 0.0]), np.array([1.0, 1.0, 0.0]), mid, e, 0.35, (2.0, 0.08)
                )
            )
        self.assertFalse(
            _local_boxes_cross(np.zeros(3), np.zeros(3), np.asarray([[0.0, 0.0, -0.22]]), e, 0.35, (2.0, 0.08))
        )
        self.assertFalse(
            _local_boxes_cross(np.zeros(3), np.zeros(3), np.asarray([[0.0, 0.0, 2.07]]), e, 0.35, (2.0, 0.08))
        )
        self.assertFalse(
            _local_boxes_cross(np.zeros(3), np.zeros(3), np.asarray([[0.432, 0.0, 0.0]]), e, 0.35, (2.0, 0.08))
        )

    def test_all_walks_and_interactions(self):
        # An independent broad phase visits the stored world-space path
        # extents. No dependency on the production grid or slab solver.
        plan = json.loads(build.OUT.read_text())
        city = survey.Survey()
        lower, upper = _approaches(city.routes)
        book = clearance.Catalog(build.KIT, NAMES)
        detail = {}
        overlaps = 0
        for host, key, _, _, lift, stand, origin, yaw in _poses(plan):
            unit = book.modules[key]
            scale = host[-1]
            rot = turn(yaw)
            cloud = unit.cloud @ rot.T * scale + origin
            lo, hi = cloud.min(0), cloud.max(0)
            if key not in SOLIDS:
                # Unpaired relief at body level belongs flush to its host.
                low = unit.visual[unit.visual[:, :, 2].min(1) * scale + scale * lift < 2.05]
                if len(low):
                    self.assertLess((stand - low[:, :, 1].min()) * scale, 0.185, key)
            for a, b in city.reserved:
                self.assertFalse(np.all(a < hi) and np.all(b > lo), (host[0], key))
            for i in _near(lo, hi, lower, upper):
                overlaps += 1
                if key not in detail:
                    detail[key] = _faces(unit)
                a, b, r, h = city.routes[i]
                left, right = ((a - origin) @ rot / scale, (b - origin) @ rot / scale)
                self.assertFalse(
                    _local_boxes_cross(left, right, *detail[key], r / scale, (h / scale, 0.08 / scale)),
                    (host[0], key, i),
                )
        self.assertGreater(overlaps, 10)

    def test_guards_reject_an_obstructed_opening_and_an_unseated_hood(self):
        lib = survey.source().sources
        clinic = next(k for k, v in halls.SOURCES.items() if v[0] == "clinic")
        house = lib[clinic]
        book = clearance.Catalog(build.KIT, ("track", "shoe", "corner", "turn", "fin_left"))
        self.assertEqual(book.check(house, halls.Seat(0, "track", 0.0)), "door")
        self.assertEqual(book.check(house, halls.Seat(0, "fin_left", -5.0, 3.2)), "light")
        self.assertEqual(book.check(house, halls.Seat(0, "shoe", 7.584, 3.65)), "")
        self.assertTrue(book.check(house, halls.Seat(0, "shoe", 7.584, 3.39)))
        self.assertEqual(book.check(house, halls.Seat(0, "turn", 8.0)), "")
        self.assertTrue(book.check(house, halls.Seat(0, "corner", 8.0)))


class FacadeSurvey(unittest.TestCase):
    def test_markers_and_installed_transforms(self):
        plan = json.loads(build.OUT.read_text())
        self.assertEqual((plan["site"], plan["base_seed"], plan["schema"]), ("mos_karran_v2", 202612, SCHEMA))
        self.assertEqual(plan["interiors_sha1"], sha1((SIDECARS / MANIFEST).read_bytes()).hexdigest())
        self.assertEqual(plan["required"], [FOLDER + "/SM_" + k for k in PARTS])
        self.assertEqual(plan["blocks"], [q + ".SM_" + k for q, k in zip(plan["required"], PARTS, strict=True)])
        self.assertEqual(tuple(plan["block_part_ids"]), PARTS)
        self.assertEqual([a[0] for a in plan["anchors"]], sorted(set(a[0] for a in plan["anchors"])))
        host = source.street()
        hosts = []
        for idx, key, *pose in plan["anchors"]:
            row = host["instances"][idx]
            self.assertEqual(key, host["block_part_ids"][row[0]])
            self.assertEqual(pose, row[2:])
            self.assertEqual(pose[4:6], [0.0, 0.0])
            hosts.append(key)
        self.assertEqual(set(hosts), set(halls.SOURCES))
        self.assertEqual(len(hosts), 140)
        signed = set()
        for row, key, face, x, lift, stand, origin, yaw in _poses(plan):
            scale = row[8]
            signed.add(("SM_kc01_" + key, *origin, yaw, scale))
            _, w, d, h = halls.dimensions(row[1], face)
            a = np.radians(row[5] + 90.0 * face)
            target = np.asarray(row[2:5]) + scale * np.asarray(
                [x * np.cos(a) + (d + stand) * np.sin(a), x * np.sin(a) - (d + stand) * np.cos(a), lift]
            )
            self.assertLessEqual(abs(x), w + 0.00001)
            self.assertLess(lift, h - 0.32)
            self.assertAlmostEqual(np.cos(a - np.radians(yaw)), 1.0)
            np.testing.assert_allclose(origin, target, atol=0.000001, rtol=0.0)
        self.assertEqual(len(signed), len(plan["instances"]))
        qa = (PRIVATE / "SpaceFacadeSurvey.h").read_text()
        stamps = re.findall(r'\{TEXT\("(SM_kc01_[a-z_]+)"\), \{([^}]+)\}, ([\d.]+), ([\d.]+)\},', qa)
        self.assertGreaterEqual(len(stamps), 7)
        for name, pos, yaw, scale in stamps:
            self.assertIn((name, *map(float, pos.split(",")), float(yaw), float(scale)), signed)

    def test_supply_stable_across_traversal_order(self):
        plan = json.loads(build.OUT.read_text())
        hosts = [survey.Building(q[0], q[1], tuple(q), str(q[0]), "ward_D2_test") for q in plan["anchors"]]
        self.assertEqual(layout.variants(hosts), layout.variants(reversed(hosts)))

    def test_replay_all_host_contacts_and_layer_intersections(self):
        stats = {}
        plan = build.layer(build.KIT, stats)
        self.assertEqual(build.OUT.read_text(), build.packed(plan))
        self.assertEqual(stats["tested_rows"], 74110)
        self.assertGreaterEqual(stats["tested_envelopes"], 21538)
        self.assertEqual(stats["streamed_structures"], 5205)
        self.assertEqual(stats["shop_slots"], 1288)
        self.assertEqual(stats["light_points"], 753)
        self.assertEqual(stats["reserved_areas"], 18)
        self.assertEqual(stats["shell_faces"], 552)
        self.assertEqual(set(stats["by_module"]), set(NAMES))
        self.assertGreaterEqual(stats["layouts_tested"], 1300)
        self.assertGreater(stats["rejected"]["route"], 0)
        self.assertGreater(stats["rejected"]["other fitting"], 0)
        self.assertGreater(stats["rejected"]["neighbour"], 0)
        self.assertGreater(stats["rejected"]["streamed step or structure"], 0)
        self.assertEqual(stats["accepted"], 4063)
        self.assertEqual(stats["paired"], 1292)
        header = (PRIVATE / "SpaceFacadeKit.h").read_text()
        self.assertIn(f"Count = {stats['accepted']};", header)
        self.assertIn(f"SolidCount = {stats['paired']};", header)
        for team in (("arcade", "samovar"), ("looms", "bolts"), ("cooler", "still")):
            a, b = [stats["by_module"][key] for key in team]
            self.assertGreater(min(a, b), 10)
            self.assertLess(max(a, b) / min(a, b), 1.29)
        # Adjacent street counters seen together from the tea boiler.
        self.assertEqual(
            {
                row[0]: key
                for row, key, *_ in _poses(plan)
                if row[0] in (32045, 32100) and key in ("arcade", "samovar")
            },
            {32045: "samovar", 32100: "arcade"},
        )


if __name__ == "__main__":
    unittest.main()
