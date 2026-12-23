"""Market thresholds, support, material channels and approach checks.

Run against the production fabricator and read the exported GLBs back. A
local check deliberately omits any public-space promises beyond this bay.
"""

from __future__ import annotations

import json
from pathlib import Path
import struct
import tempfile
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2 import mounted
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import catalogue as nl, verify as survey
from Tools.sites.city_gen_v2.tenants50 import catalogue as tn
from Tools.sites.city_gen_v2.trades import catalogue as trades
from Tools.sites.city_gen_v2.urban_blocks import fabrication, finish, kit, spines


UNITS = {p["id"]: p for p in (*nl.units(), *tn.pieces(), *trades.pieces())}


def arcade(w):
    """One end bay, with a frame on *both* ends for the tightest case."""
    q = fabrication.studio()
    spines.arcade(q.moved(y=-0.252), w, 0)
    return np.concatenate(list(q.mesh.triangles().values()))


class MountedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = tempfile.TemporaryDirectory()
        cls.addClassCleanup(source.cleanup)
        cls.folder = Path(source.name)
        cls.stock = {}
        for short, build in mounted.fittings():
            q = fabrication.studio()
            build(q)
            key = "ub49_" + short
            row = kit.export(q, key, cls.folder)
            cls.stock[key] = row, survey.faces(cls.folder, key), survey.faces(cls.folder, key, True)

    def test_coverage_and_approaches(self):
        self.assertFalse(mounted.choices("nl41_dispatch"))
        self.assertFalse(mounted.choices("mk47_teabreak"))
        self.assertEqual(set(mounted.MOUNTS), {k for k, p in UNITS.items() if not p["through"]})
        seen = set()
        for key in mounted.MOUNTS:
            item = UNITS[key]
            w = item["width_m"] * 0.5
            for fit in mounted.choices(key):
                with self.subTest(shop=key, model=fit.short):
                    seen.add(fit.key)
                    x, y, u, v = fit.box
                    self.assertTrue(-w + 0.06 < x < u < w - 0.06 and -1.7 < y < v < 0.0)
                    if item["doors"]:
                        front = item["doors"][0]
                        centre = front["point"][0]
                        extent = 0.5 * front["width_m"]
                        # Keep a further 20 cm clear of either jamb.
                        r = extent + 0.2
                        self.assertTrue(u < centre - r or centre + r < x)
                    else:
                        # Service windows retain room for a standing customer
                        # and an approach along one side of the new stock.
                        self.assertGreater(max(w - u, w + x), 1.95)
                        centre = -0.96 if x + w > w - u else 0.96
                        r = 0.62
                    lo = np.array([centre - r, -1.8, 0.0])
                    hi = np.array([centre + r, 0.0, 2.41])
                    for t in self.stock[fit.key][1:]:
                        self.assertFalse(survey.intersects(t + [fit.x, 0.0, 0.0], lo, hi))
        self.assertEqual(seen, set(self.stock))

    def test_support_and_proxy(self):
        for name, (x, y, u, v, high) in mounted.SPACE.items():
            key = "ub49_" + name
            with self.subTest(key=key):
                row, visible, body = self.stock[key]
                self.assertEqual((row["triangles"], row["collision_triangles"]), (len(visible), len(body)))
                self.assertTrue(0 < len(body) <= 96)
                self.assertLessEqual(len(row["materials"]), 16)
                self.assertFalse(row["lights"])
                limits = dict(bounds_min=[x, y, 0.0], bounds_max=[u, v, high])
                for solid, faces in ((False, visible), (True, body)):
                    survey.geometry(faces, limits, key, solid)
                    ids = groups(faces)
                    for n in np.unique(ids):
                        island = faces[ids == n]
                        self.assertLess(abs(island[:, :, 2].min()), 0.00015)
                        self.assertGreater(island[:, :, 2].max(), 0.08)
                        self.assertTrue(survey.meets(island, visible if solid else body))
                # No collider enters the shop, even on the plugged-in vehicle.
                self.assertLess(body[:, :, 1].max(), -0.18)

    def test_workshop_post_and_awnings(self):
        arches = {w: arcade(w) for w in (4, 6, 8)}
        awnings = {}
        for key in mounted.MOUNTS:
            item = UNITS[key]
            library = tn.KIT if key.startswith(tn.PREFIX) else nl.KIT
            folder = kit.KIT / (trades.KIT if key[5:] in trades.UNITS else library)
            shop = survey.faces(folder, key)
            proxy = survey.faces(folder, key, True)
            frame = arches[item["width_m"]]
            for fit in mounted.choices(key):
                with self.subTest(shop=key, model=fit.short):
                    _, visual, body = self.stock[fit.key]
                    offset = [fit.x, 0.0, 0.0]
                    placed = visual + offset
                    self.assertFalse(survey.meets(frame, placed))
                    self.assertFalse(survey.meets(frame, body + offset))
                    self.assertFalse(survey.meets(proxy, body + offset))
                    for shade in item["canopy_choices"]:
                        if shade not in awnings:
                            awnings[shade] = survey.faces(kit.KIT / nl.KIT, shade)
                        self.assertLess(fit.high, awnings[shade][:, :, 2].min())
                    for other in item["companions"]:
                        self.assertFalse(survey.meets(placed, survey.faces(folder, other)))
                    if fit.short != "roadster":
                        self.assertLess(placed[:, :, 1].max(), -0.18)
                        self.assertFalse(survey.meets(shop, placed))
                        continue
                    # Only the connector pad enters the shop reservation.
                    post = placed[placed[:, :, 1].max(axis=1) > -0.18]
                    self.assertTrue((post >= [3.68, -0.26, 0.77]).all())
                    self.assertTrue((post <= [3.87, -0.04, 1.09]).all())
                    self.assertTrue(survey.meets(post, shop))

    def test_storage_and_wear(self):
        for key in self.stock:
            with self.subTest(key=key):
                path = self.folder / (key + ".glb")
                for mat, report in measure(path).items():
                    bad = {k: n for k, n in report.items() if k not in ("triangles", "area_m2") and n}
                    self.assertFalse(bad, (mat, bad))
                raw = path.read_bytes()
                end = 20 + struct.unpack_from("<I", raw, 12)[0]
                doc = json.loads(raw[20:end])
                peak = np.zeros(2, dtype=np.uint8)
                for primitive in doc["meshes"][0]["primitives"]:
                    mat = doc["materials"][primitive["material"]]
                    name = mat["name"]
                    a = doc["accessors"][primitive["attributes"]["COLOR_0"]]
                    b = doc["bufferViews"][a["bufferView"]]
                    rgba = np.frombuffer(raw, np.uint8, a["count"] * 4, end + 8 + b["byteOffset"]).reshape(
                        -1, 4
                    )
                    if name.startswith("MI_NL41_"):
                        colour = np.array(mat["pbrMetallicRoughness"]["baseColorFactor"])
                        self.assertTrue((rgba == np.rint(255 * colour)).all(), name)
                    elif (limit := finish.STRENGTH.get(name.removeprefix("MI_PBR_"))) is None:
                        self.assertTrue(name.startswith("MI_PBR_") and (rgba == 255).all(), name)
                    else:
                        self.assertTrue((rgba[:, 2:] == (0, 255)).all(), name)
                        self.assertTrue((rgba[:, :2] <= np.rint(255 * np.array(limit))).all(), name)
                        peak = np.maximum(peak, rgba[:, :2].max(axis=0))
                self.assertTrue((peak > 40).all(), peak)


if __name__ == "__main__":
    unittest.main()
