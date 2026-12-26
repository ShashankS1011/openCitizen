"""Alternate roadside fittings retain the same public station and collision budget."""

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

import numpy as np
from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import streetgoods
from Tools.sites.city_gen_v2.districts.streetgoods import supply
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.urban_blocks import kit


class Supply(unittest.TestCase):
    def test_contact_at_the_same_fit(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for k, build in supply.catalogue():
                if k in supply.DEFAULTS:
                    continue
                with self.subTest(k=k):
                    role = k.rsplit("_", 1)[-1]
                    m = kit.studio()
                    build(m)
                    row = kit.export(m, k, folder)
                    w, d, h = streetgoods.SIZES[role]
                    spec = dict(
                        bounds_min=[-w / 2 + 0.01, 0.01, -0.03],
                        bounds_max=[w / 2 - 0.01, d - 0.01, h],
                    )
                    self.assertLessEqual(row["triangles"], 6000)
                    self.assertTrue(0 < row["collision_triangles"] <= 256)
                    self.assertLessEqual(len(row["materials"]), 8)
                    self.assertFalse(row["glass"] or row["moving"] or row["lights"])
                    for _, slot in measure(folder / (k + ".glb")).items():
                        for field, value in slot.items():
                            if field not in ("area_m2", "triangles"):
                                self.assertFalse(value, (k, field, value))
                    visible = verify.faces(folder, k)
                    body = verify.faces(folder, k, True)
                    for t in (visible, body):
                        verify.geometry(t, spec, k)
                        self.assertEqual(len(set(groups(t))), 1)
                        self.assertTrue(
                            np.any((t[:, :, 2].min(1) < 0) & (t[:, :, 2].max(1) > 0))
                        )
                        if role == "bollard":
                            continue
                        x, y, mid = (
                            (0.749, 0.386, 0.54)
                            if role == "haul"
                            else (0.462, 0.303, 0.42)
                        )
                        for dx in (-x, x):
                            for dy in (-y, y):
                                self.assertTrue(
                                    verify.ray_hit(
                                        t,
                                        np.array([dx + 0.009, mid + dy, 0.03]),
                                        [0.0, 0.0, -0.06],
                                    )
                                )
                    for bound in (np.min, np.max):
                        delta = abs(
                            bound(visible, axis=(0, 1)) - bound(body, axis=(0, 1))
                        )
                        self.assertTrue((delta < [0.06, 0.08, 0.11]).all(), delta)

    def test_addresses_and_selection(self):
        poses = [[1.0 + i * 4, 0.0, 0.04, 7.0] for i in range(4)]
        jobs = []
        rows = {}
        for i, trade in enumerate(tuple(supply.DISTRICTS) * 3):
            rows[i] = dict(bid=i, trade=trade, axis=6.0)
            jobs.append(
                dict(
                    bid=i,
                    placements=[
                        [supply.PREFIX + role, [x, y + 180 * i, z, a]]
                        for role in ("trolley", "haul", "bollard")
                        for x, y, z, a in poses
                    ]
                    + [["ub49_lot10_base", [0, 0, 0, 0]]],
                )
            )
        original = deepcopy(jobs)
        used = supply.supply(jobs, rows)
        self.assertEqual(set(used), dict(supply.catalogue()).keys())
        for i, job in enumerate(jobs):
            stock = job["placements"]
            self.assertEqual(stock[-1], original[i]["placements"][-1])
            self.assertEqual(
                [p for k, p in stock], [p for k, p in original[i]["placements"]]
            )
            for j in (0, 4):
                self.assertEqual(len({k for k, p in stock[j : j + 4]}), 4)
            self.assertEqual(len({k for k, p in stock[8:12]}), 1)
        before = deepcopy(jobs)
        supply.supply(jobs, rows)
        self.assertEqual(jobs, before)
        supply.supply(original[::-1], rows)
        self.assertEqual(jobs, original)
