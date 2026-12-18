"""The trim is specific to an address, mounted on real geometry and walk-safe."""

from __future__ import annotations

from copy import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.merchants47 import catalogue as cat, eligible
from Tools.sites.city_gen_v2.merchants47.kit import MAKE
from Tools.sites.city_gen_v2.merchants47.layout import PREFER, ZONES
from Tools.sites.city_gen_v2.merchants47.publish import FINISH, generate
from Tools.sites.city_gen_v2.merchants47.verify import audit
from Tools.sites.city_gen_v2.merchants47.vapor import seats
from Tools.sites.city_gen_v2.merchants47.contact import surface
from Tools.sites.city_gen_v2.nightlane.catalogue import UNITS
from Tools.sites.city_gen_v2.quarters.plan import Axis, Parcel
from Tools.sites.city_gen_v2.quarters.wards import STYLES, NEIGHBOURS
from Tools.unreal import import_meridian_merchants as editor


ART = editor.SOURCE
HOSTS = editor.HOSTS


def block(*hosts, place="after", bid=689):
    def parcel(host, n):
        w, d, *_ = UNITS[host]
        a = Axis(40 + 8 * n, 66, 0)
        center = (d - 0.18) * 0.5
        return Parcel(
            bid,
            "nl41_" + host,
            a.subframe(0.0, center),
            6.14,
            w,
            d + 0.18,
            4.32,
            dy=-center,
            kind="booth",
            address=n,
        )

    city = SimpleNamespace(
        lib=SimpleNamespace(arts={p["id"]: p for p in editor.validate()}), wards={bid: STYLES[place]}
    )
    return city, SimpleNamespace(
        parcels=[parcel(k, j) for j, k in enumerate(hosts)], id=bid, zone="neon_underworld"
    )


def digest(folder):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in Path(folder).iterdir() if p.is_file()}


class MerchantChecks(unittest.TestCase):
    def test_source_contract(self):
        rows = editor.validate()
        self.assertEqual({k for k, v, _ in cat.entries()}, set(MAKE) | {cat.VAPOR})
        self.assertEqual(set(UNITS), set(cat.FRONTS))
        self.assertEqual(set(PREFER), set(STYLES))
        self.assertEqual(set(ZONES), set(NEIGHBOURS))
        self.assertEqual(len(rows), 28)
        self.assertTrue(all(s in MAKE for r in PREFER.values() for s in r))
        with self.assertRaisesRegex(ValueError, "Material not present"):
            editor.validate(ART, HOSTS, set())
        broken = copy(rows[0])
        broken["host"] = "nl41_optic"
        with patch.object(editor, "validate_kit", return_value=[broken, *rows[1:]]):
            with self.assertRaisesRegex(ValueError, "placement metadata"):
                editor.validate()
        data = json.loads((ART / cat.MANIFEST).read_bytes())
        data["hosts"]["nl41_dye"] = "0" * 64
        with (
            patch.object(editor, "validate_kit", return_value=rows),
            patch.object(editor.json, "loads", return_value=data),
        ):
            with self.assertRaisesRegex(ValueError, "Stale attachment"):
                editor.validate()

    def test_emission_is_repeatable(self):
        reference = digest(ART)
        with tempfile.TemporaryDirectory() as output:
            generate(Path(output), HOSTS)
            self.assertEqual(reference, digest(output))

    def test_contact_openings_and_texture_quality(self):
        report = audit(ART, HOSTS)
        self.assertGreater(report["connected_groups"], 100)
        self.assertEqual(report["clear_openings"], 17)
        self.assertEqual(report["clear_overlays"], 163)
        self.assertEqual(report["triangles"], 172131)

    def test_tiered_masks_only(self):
        hit = set()
        signal = np.zeros(2, dtype=np.uint8)
        for row in editor.validate():
            raw = (ART / (row["id"] + ".glb")).read_bytes()
            end = 20 + struct.unpack_from("<I", raw, 12)[0]
            doc = json.loads(raw[20:end])
            for q in doc["meshes"][0]["primitives"]:
                material = doc["materials"][q["material"]]
                name = material["name"]
                acc = doc["accessors"][q["attributes"]["COLOR_0"]]
                view = doc["bufferViews"][acc["bufferView"]]
                self.assertEqual((acc["componentType"], acc["type"], acc["normalized"]), (5121, "VEC4", True))
                values = np.frombuffer(
                    raw, dtype=np.uint8, count=acc["count"] * 4, offset=end + 8 + view["byteOffset"]
                ).reshape(-1, 4)
                if name in FINISH:
                    hit.add(name)
                    limits = FINISH[name]
                    if limits is None:
                        self.assertTrue((values == 255).all(), name)
                    else:
                        self.assertTrue((values[:, 2:] == (0, 255)).all(), name)
                        self.assertTrue((values[:, :2] <= np.rint(np.array(limits) * 255)).all(), name)
                        signal = np.maximum(signal, values[:, :2].max(axis=0))
                elif name == cat.STEAM_MI:
                    self.assertTrue((values == 255).all())
                else:
                    self.assertTrue(name.startswith("MI_Emissive_"), name)
                    original = material["pbrMetallicRoughness"]["baseColorFactor"]
                    self.assertTrue((values == np.rint(np.array(original) * 255)).all(), name)
        self.assertEqual(hit, set(FINISH))
        self.assertTrue((signal > 40).all())

    def test_independent_businesses_only(self):
        city, b = block(*cat.FRONTS)
        inside = []
        for q in b.parcels:
            t = copy(q)
            t.kind = "workshop"
            inside.append(t)
        old = b.parcels
        b.parcels = inside
        self.assertEqual(eligible(city, b, []), [])
        b.parcels = []
        self.assertEqual(eligible(city, b, old), [])
        b.parcels = old
        fitted = eligible(city, b, inside)
        self.assertTrue(fitted)
        lookup = {p.origin(): p.key for p in b.parcels}
        for p in fitted:
            self.assertEqual(lookup[p.origin()], city.lib.arts[p.key]["host"])
            self.assertEqual(p.kind, "merchant")
            self.assertNotEqual(city.lib.arts[p.key]["family"], "return")
        self.assertEqual(eligible(city, b, fitted), [])

    def test_return_approval_and_clearance(self):
        city, b = block("overhaul", place="works")
        # An exposed side wall is approved by the block planner.
        returns = {cat.key(k) for k in cat.RETURNS["overhaul"]}

        def has(result):
            return any(p.key in returns for p in result)

        self.assertFalse(has(eligible(city, b, [])))
        self.assertFalse(has(eligible(city, b, [], lambda p: False)))
        self.assertTrue(has(eligible(city, b, [], lambda p: True)))
        # Even with permission, never stick a shelf through a party wall.
        b.hard_tree = s.STRtree([s.box(44.04, 66.10, 45.0, 70.0)])
        self.assertFalse(has(eligible(city, b, [], lambda p: True)))
        del b.hard_tree
        right = copy(b.parcels[0])
        right.axis = b.parcels[0].axis.subframe(8.04, 0)
        right.__dict__.pop("shape", None)
        b.parcels.append(right)
        self.assertFalse(
            has([f for f in eligible(city, b, [], lambda p: True) if f.origin() == b.parcels[0].origin()])
        )

    def test_sequence_and_local_variety(self):
        city, b = block(*["iris"] * 7, place="kitchen")
        first = eligible(city, b, [])
        self.assertGreater(len(first), 1)
        b.parcels.reverse()
        self.assertEqual(first, eligible(city, b, []))
        for p in first:
            for t in first:
                if t.key == p.key and p != t:
                    self.assertGreaterEqual(abs(t.axis.x - p.axis.x), 35.0)
        city.wards[b.id] = STYLES["terrace"]
        self.assertNotEqual(first, eligible(city, b, []))

    def test_only_hot_orders_emit(self):
        city, b = block(*["broth"] * 8, place="kitchen")
        k = cat.key(cat.VAPOR)
        pieces = eligible(city, b, [])
        hot = {p.origin() for p in pieces if p.key in set(map(cat.key, cat.HOT))}
        steam = {p.origin() for p in pieces if p.key == k}
        self.assertTrue(hot)
        self.assertEqual(hot, steam)
        self.assertEqual([p for p in pieces if p.key != k], eligible(city, b, [], steam=False))
        name, triangles = next(surface(ART / (k + ".glb")))
        self.assertEqual(name, cat.STEAM_MI)
        for i, center in enumerate(seats()):
            body = triangles[i * 24 : (i + 1) * 24].reshape(-1, 3)
            points = np.unique(body[body[:, 2] == body[:, 2].min()], axis=0)
            self.assertEqual(len(points), 6)
            np.testing.assert_allclose(points.mean(axis=0), center, atol=1e-6)


if __name__ == "__main__":
    unittest.main()
