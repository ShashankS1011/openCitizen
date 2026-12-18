"""Validate the paired Mos Karris yard art against the complete old survey."""

from __future__ import annotations

from hashlib import sha1
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from ..sites.city_gen_v2.kharis_fringe import build, yards
from ..sites.city_gen_v2.kharis_fringe.survey import CARAVAN, C, STEP
from ..sites.city_gen_v2.kharis_medina import SIDECARS, MANIFEST
from ..sites.city_gen_v2.kharis_windworks.clay import MATERIALS
from ..unreal.import_kharis_fringe import REQUIRED
from .test_kharis_windworks import _attributes


def contact(a, b, eps):
    """Triangle separating axes, including coplanar edge normals."""
    da = np.roll(a, -1, axis=1) - a
    db = np.roll(b, -1, axis=1) - b
    na = np.cross(da[:, 0], da[:, 1])
    nb = np.cross(db[:, 0], db[:, 1])
    axes = np.concatenate(
        (
            na[:, None],
            nb[:, None],
            np.cross(da[:, :, None], db[:, None]).reshape(len(a), 9, 3),
            np.cross(da, na[:, None]),
            np.cross(db, nb[:, None]),
        ),
        axis=1,
    )
    u = axes @ a.swapaxes(1, 2)
    v = axes @ b.swapaxes(1, 2)
    return np.all(
        np.maximum(u.min(2) - v.max(2), v.min(2) - u.max(2)) <= eps * np.linalg.norm(axes, axis=2) + 1.0e-6,
        axis=1,
    )


def islands(t, eps=0.006):
    """Join material seams, then verify contact between separate closed parts.

    A chain of overlapping boxes alone could certify a floating object in
    a curved arch. Test real triangles within each pair of nearby shells.
    """
    t = t.astype(np.float64)
    xyz, idx = np.unique(np.round(t.reshape(-1, 3), 4), axis=0, return_inverse=True)
    faces = idx.reshape(-1, 3)
    n = len(xyz)
    mesh = csr_matrix((np.ones(faces.size), (faces.ravel(), np.roll(faces, 1, axis=1).ravel())), shape=(n, n))
    count, ids = connected_components(mesh, directed=False)
    labels = ids[faces[:, 0]]
    order = np.argsort(labels)
    offset = np.r_[0, np.cumsum(np.bincount(labels))]
    left, right = t.min(1), t.max(1)
    lo = np.minimum.reduceat(left[order], offset[:-1], axis=0)
    hi = np.maximum.reduceat(right[order], offset[:-1], axis=0)
    tri = t - lo[labels, None, :]
    volumes = np.bincount(labels, np.sum(tri[:, 0] * np.cross(tri[:, 1], tri[:, 2]), axis=1) / 6.0)
    links = np.all((lo[:, None, :] <= hi[None, :, :] + eps) & (hi[:, None, :] >= lo[None, :, :] - eps), axis=2)
    touch = np.zeros((count, count), bool)

    def nearby(i, j):
        ids = order[offset[i] : offset[i + 1]]
        return ids[((left[ids] <= hi[j] + eps) & (right[ids] >= lo[j] - eps)).all(1)]

    def resolve(batch):
        a, b = np.concatenate(batch).T
        good = contact(t[a], t[b], eps)
        touch[labels[a[good]], labels[b[good]]] = True

    batch = []
    size = 0
    for i, j in zip(*np.nonzero(np.triu(links, 1))):
        a, b = nearby(i, j), nearby(j, i)
        if not len(a) or not len(b):
            continue
        mask = np.all(
            (left[a, None, :] <= right[None, b, :] + eps) & (right[a, None, :] >= left[None, b, :] - eps),
            axis=2,
        )
        u, v = np.nonzero(mask)
        if not len(u):
            continue
        batch.append(np.column_stack((a[u], b[v])))
        size += len(u)
        if size >= 8192:
            resolve(batch)
            batch = []
            size = 0
    if batch:
        resolve(batch)
    count, root = connected_components(csr_matrix(touch), directed=False)
    return set(range(count)) - set(root[lo[:, 2] < -0.2]), volumes


def gap(seat, obstacle):
    """Conservative distance between a new oriented envelope and the old masks."""
    low, high = obstacle
    near = np.all((low < seat.centre + seat.radius + 18.0) & (high > seat.centre - seat.radius - 18.0), axis=1)
    if not near.any():
        return 18.0
    low, high = low[near], high[near]
    axes = np.column_stack((np.eye(2), seat.axes))
    delta = (low + high) * 0.5 - seat.centre
    separation = (
        np.abs(delta @ axes) - 0.5 * (high - low) @ np.abs(axes) - seat.extent @ np.abs(seat.axes.T @ axes)
    )
    return float(separation.max(1).min())


PASSAGES = {
    "gallery": [((-10, -1.25, -0.24), (10, 1.25, 2.6)), ((-1.36, -6, -0.24), (1.36, 6, 2.6))],
    "hall": [((-1.285, -5, -0.27), (1.216, 5, 2.564)), ((3.132, -0.83, -0.292), (5.654, 5, 2.441))],
    "kiln": [((-1.485, -5, -0.25), (1.485, 5, 2.73))],
    "keel": [((-2.0, -6, -0.211), (2.0, 6, 2.87))],
    "exchange": [((-1.94, -9, -0.21), (1.94, 9, 2.85)), ((-7.72, -1.579, -0.229), (7.72, 1.579, 2.835))],
}


class FringeArt(unittest.TestCase):
    def test_paired_assets_reproduce_with_unchanged_materials(self):
        source = dict(MATERIALS)
        records = build.installed(build.KIT)
        self.assertEqual({r["id"] for r in records}, REQUIRED)
        self.assertEqual(len(records), 18)
        for record in records:
            name = record["id"][5:]
            with self.subTest(part=name), TemporaryDirectory() as tmp:
                # Only one pair at a time. The signature covers both GLBs.
                piece = build.Work(name)
                build.PIECES[name](piece)
                self.assertEqual(piece.export(Path(tmp)), record)
                self.assertGreater(record["collision_triangles"], 0)
                self.assertLess(record["collision_triangles"], 3100)
                self.assertFalse(record["glass"] or record["moving"])
        self.assertEqual(source, MATERIALS)

    def test_faces_and_continuous_contact(self):
        for name in build.NAMES:
            for suffix in ("", "_c"):
                path = build.KIT / f"kf01_{name}{suffix}.glb"
                with self.subTest(mesh=path.stem):
                    for t, n, uv, rgb in _attributes(path):
                        norm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                        area = np.linalg.norm(norm, axis=1)
                        self.assertTrue(np.all(area > 1.0e-9))
                        self.assertTrue(np.all(np.sum(n.mean(1) * norm, axis=1) > -0.05 * area))
                        self.assertTrue(np.allclose(np.linalg.norm(n, axis=-1), 1.0, atol=0.001))
                        a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
                        self.assertTrue(np.all(np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) > 1.0e-10))
                        self.assertTrue(np.isfinite(rgb).all())
                    live = C.mesh(path)
                    t = np.round(live.astype(float), 5)
                    order = np.lexsort((t[:, :, 2], t[:, :, 1], t[:, :, 0]), axis=1)
                    keyed = np.take_along_axis(t, order[:, :, None], axis=1).reshape(-1, 9)
                    self.assertEqual(len(np.unique(keyed, axis=0)), len(t))
                    floating, volumes = islands(live)
                    self.assertFalse(floating)
                    self.assertTrue(np.all(volumes > 0.0))

    def test_walkable_openings_and_sheltered_goods(self):
        for name, passages in PASSAGES.items():
            for suffix in ("", "_c"):
                t = C.mesh(build.KIT / f"kf01_{name}{suffix}.glb")
                for lo, hi in passages:
                    self.assertFalse(C.intersects(t, np.array(lo), np.array(hi)), (name, suffix, lo))
                for (parent, _), cargo in yards.LOADS.items():
                    if parent != name:
                        continue
                    for child, x, y, yaw in cargo:
                        held = C.mesh(build.KIT / f"kf01_{child}{suffix}.glb") @ C.turn(yaw).T + [x, y, 0.0]
                        for lo, hi in passages:
                            self.assertFalse(C.intersects(held, np.array(lo), np.array(hi)), (name, child, lo))


class FringeLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fit = build.fit(build.KIT)
        cls.scene, cls.plots, cls.loads = cls.fit
        cls.rows = cls.plots + [s for s, _ in cls.loads]
        cls.plan = json.loads(build.OUT.read_text())

    def test_placement_and_inputs(self):
        report = {}
        rebuilt = build.layer(build.KIT, report, fitted=self.fit)
        self.assertEqual(build.OUT.read_text(), build.packed(rebuilt))
        self.assertEqual(self.plan["interiors_sha1"], sha1((SIDECARS / MANIFEST).read_bytes()).hexdigest())
        self.assertEqual(self.plan["caravan_sha1"], sha1(CARAVAN.read_bytes()).hexdigest())
        self.assertEqual(len(self.plan["anchors"]), 24)
        self.assertEqual(len(self.loads), 12)
        self.assertEqual(len(self.plan["instances"]), 237)
        self.assertGreater(report["min_flight_clearance_m"], 120.0)
        self.assertGreaterEqual(report["protected_rows"], 68429)
        self.assertGreaterEqual(report["foot_segments"], 19495)
        self.assertEqual(report["road_segments"], 2239)

    def test_all_existing_reservations(self):
        for key, obstacle in self.scene.obstacles.items():
            with self.subTest(mask=key):
                self.assertGreater(min(gap(r, obstacle) for r in self.rows), 5.3)
        for i, r in enumerate(self.plots):
            self.assertTrue(all(r.separation(o) > 0.61 for o in self.plots[:i]))

    def test_old_heights_and_bilinear_influence(self):
        scene = self.scene
        changed = np.array(self.plan["changes"])
        self.assertEqual(len(changed), 6671)
        ids = changed[:, 0].astype(int)
        self.assertTrue(np.all(np.diff(ids) > 0))
        self.assertTrue(np.array_equal(scene.base.ravel()[ids], changed[:, 1]))
        actual = scene.base.copy()
        actual.ravel()[ids] = changed[:, 2]
        self.assertTrue(np.array_equal(actual, scene.adjust))
        self.assertTrue(np.array_equal(scene.base[~scene.allowed], actual[~scene.allowed]))
        used = actual != scene.base
        self.assertTrue(np.all(scene.weight[used] == 255))
        radii = np.hypot(scene.x[used], scene.y[used])
        self.assertTrue(np.all((radii > 328.0) & (radii < 536.0)))
        for key, (low, high) in scene.obstacles.items():
            # Every point of the old guarded rectangle sees the same
            # four corner heights, even between integer survey rows.
            for offset in ((0, 0), (0, 1), (1, 0), (1, 1)):
                points = np.where(offset, high, low)
                query = np.clip(points, -800.0, 800.0)
                with self.subTest(mask=key):
                    self.assertTrue(np.array_equal(scene.sample(*query.T), scene.sample(*query.T, scene.base)))
        self.assertEqual(STEP, 4.0)

    def test_deep_toes_and_exact_aisle_floor(self):
        scene = self.scene
        for r in self.rows:
            x, y = r.sample(0.267)
            local = scene.sample(x, y) - r.foot
            self.assertGreater(float(local.min()), -0.166)
            self.assertLess(float(local.max()), 0.234)
            self.assertTrue(np.allclose(scene.sample(x, y, scene.weight), 255.0))
            self.assertLess(abs(float(scene.sample(*r.origin)) - r.foot), 0.125)
            self.assertLess(r.lo[2], -0.88)

    def test_trackbed_uses_no_new_clearing_ids(self):
        # New compacted footings are only a secondary spatial index for
        # plants and larger stones. Never append clear_boxes or lane IDs.
        self.assertNotIn("clear_boxes", self.plan)
        self.assertNotIn("lanes", self.plan)
        self.assertEqual(len(self.scene.caravan["instances"]), 584)
        self.assertEqual(len(self.scene.caravan["lanes"]), 2233)
        strokes = 0
        for r in self.rows:
            name = r.plan.name
            if name in ("shale", "bank", "rampart"):
                continue
            t = C.mesh(build.KIT / f"kf01_{name}.glb")
            lo, hi = C._bounds(t)
            if name in ("derrick", "dewcomb"):
                h = 3.61 if name == "derrick" else 4.12
                self.assertLess(np.abs(t[t[:, :, 2].min(1) < 0.25, :, :2]).max(), h + 0.04)
                lo, hi = np.array([-h, -h]), np.array([h, h])
            sx, sy = (hi - lo)[:2]
            self.assertTrue(0.6 < sx < 25.0 and 0.6 < sy < 18.0)
            columns = int(np.ceil(sx / 13.0))
            strips = int(np.ceil(sy / 1.6))
            strokes += columns * strips
            width = 0.5 * sy / strips
            # Worst corner and the smallest applicable stone allowance.
            self.assertLess(np.hypot(0.23, width), width + 0.36)
            self.assertTrue(0.1 < (sx - 0.46) / columns < 16.0)
        self.assertEqual(strokes, 794)


if __name__ == "__main__":
    unittest.main()
