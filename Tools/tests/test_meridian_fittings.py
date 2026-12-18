"""Exercise the optional kit against the real signal cases and lamp sockets."""

from __future__ import annotations

import json
import math
import re
import unittest
from collections import Counter

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from ..sites.city_gen_v2.conservation.publish import compose
from ..sites.city_gen_v2.fittings import kit, signals
from ..sites.city_gen_v2.publish_plating import _Files
from ..sites.city_gen_v2.streets import avenue, plan, survey
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_meridian_fittings as importer
from .test_meridian_reliefs import contacts

BASE = "mkst_tall_civic_streetlamp_7m"
HOUSE = "mkf_street_lamp_arch_4m"
LAMP = "sl01_lamp"
POLE = "sl01_signal"
PRIVATE = kit.ROOT / "Source/SpaceGame/Private"


def coincident_faces(t, epsilon=0.0001):
    """Detect two front faces in the same plane, even when the triangles are different."""
    t = t.astype("f8")
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    mid = t.mean(1)
    d = (n * mid).sum(1)
    i, j = cKDTree(np.column_stack((n, d))).query_pairs(0.0012, output_type="ndarray").T
    m = t.min(1)
    M = t.max(1)
    ok = ((m[i] <= M[j] + epsilon) & (m[j] <= M[i] + epsilon)).all(1)
    i, j = i[ok], j[ok]
    # All six vertices are in the same plane to 0.1 mm.
    p = t[i]
    q = t[j]
    ok = (np.max(np.abs(np.einsum("ijk,ik->ij", p - mid[j, None], n[j])), axis=1) < epsilon) & (
        np.max(np.abs(np.einsum("ijk,ik->ij", q - mid[i, None], n[i])), axis=1) < epsilon
    )
    i, j = i[ok], j[ok]
    p = t[i]
    q = t[j]
    ok = np.ones(len(p), bool)
    for tri in (p, q):
        for k in range(3):
            axis = np.cross(n[i], tri[:, k - 1] - tri[:, k])
            a = np.einsum("ijk,ik->ij", p, axis)
            b = np.einsum("ijk,ik->ij", q, axis)
            overlap = np.minimum(a.max(1), b.max(1)) - np.maximum(a.min(1), b.min(1))
            ok &= overlap > np.linalg.norm(axis, axis=1) * 0.0001
    return int(ok.sum())


class Directory(_Files):
    def __truediv__(self, name):
        return Directory(self.data, name)

    def write_text(self, text):
        self.data[self.name] = text.encode()

    def read_text(self):
        return self.read_bytes().decode()


class MeridianFittings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Directory()
        cls.parts = kit.compile_kit(cls.out)
        cls.layer = json.loads(plan.OUT.read_bytes())
        cls.case = read_triangles(cls.out.data["ft01_signal_lamp.glb"])

    def test_signatures_envelopes_and_physics(self):
        self.assertEqual(importer.validate(self.out), self.parts)
        # Envelope of old fixtures plus a recessed heel below the curb
        # on the two previously flush seats. Preserve pedestrian clearance.
        fit = {
            "ft01_boulevard_lamp": ((-1.78, -0.36, -0.062), (2.18, 0.36, 7.035), 7500),
            "ft01_arch_lamp": ((-0.42, -1.638, -0.056), (0.42, 0.785, 4.062), 4900),
            "ft01_promenade_lamp": ((-0.351, -0.351, -0.107), (0.351, 0.351, 4.573), 4500),
            "ft01_signal_lamp": ((-6.337, -0.627, -0.183), (0.951, 0.291, 5.599), 15000),
        }
        for entry in self.parts:
            stem = entry["id"]
            a, b, n = fit[stem]
            self.assertLessEqual(entry["triangles"], n)
            self.assertLessEqual(len(entry["materials"]), 7)
            self.assertLessEqual(entry["collision_triangles"], 256)
            data = self.out.data[stem + ".glb"]
            doc = json.loads(data[20 : 20 + int.from_bytes(data[12:16], "little")])
            for prim in doc["meshes"][0]["primitives"]:
                self.assertTrue({"POSITION", "NORMAL", "TEXCOORD_0"} <= set(prim["attributes"]))
            for blob in (data, self.out.data[stem + "_c.glb"]):
                t = read_triangles(blob)
                self.assertTrue(np.isfinite(t).all())
                self.assertTrue((t.min((0, 1)) >= np.subtract(a, 0.0001)).all())
                self.assertTrue((t.max((0, 1)) <= np.add(b, 0.0001)).all())
                self.assertFalse(
                    (np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) <= 1e-6).any()
                )
        # Both contact proxies must remain identical, including face order.
        for pid, old in (("signal", POLE), ("promenade", LAMP)):
            a = read_triangles(self.out.data[f"ft01_{pid}_lamp_c.glb"])
            b = read_triangles((kit.ORIGINAL / (old + "_c.glb")).read_bytes())
            np.testing.assert_array_equal(a, b)

    def test_normals_and_half_precision_seams(self):
        # UVs survive both V conventions and an Unreal half buffer, even on
        # the little fasteners five metres from the signal's local origin.
        def sign(uv):
            a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
            return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]

        for part in self.parts:
            blob = self.out.data[part["id"] + ".glb"]
            end = 20 + int.from_bytes(blob[12:16], "little")
            doc = json.loads(blob[20:end])

            def data(index, count, dtype="<f4"):
                use = doc["accessors"][index]
                view = doc["bufferViews"][use["bufferView"]]
                offset = end + 8 + view.get("byteOffset", 0) + use.get("byteOffset", 0)
                return np.frombuffer(blob, dtype, count * use["count"], offset).reshape(-1, count)

            for prim in doc["meshes"][0]["primitives"]:
                ix = data(prim["indices"], 1, "<u4").reshape(-1, 3)
                attrs = prim["attributes"]
                uv = data(attrs["TEXCOORD_0"], 2)[ix]
                t = data(attrs["POSITION"], 3)[ix]
                n = data(attrs["NORMAL"], 3)[ix]
                g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                g /= np.linalg.norm(g, axis=1)[:, None]
                self.assertGreater((n * g[:, None]).sum(2).min(), 0.50)
                np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1.0, atol=1e-5)
                for v in (0.0, 1.0):
                    f = uv - np.float32((0.0, v))
                    self.assertTrue((sign(f.astype("f2").astype("f4")) * sign(f) > 0.0).all(), part["id"])

    def test_closed_fabrication_and_no_floating_pieces(self):
        for part in self.parts:
            t = read_triangles(self.out.data[part["id"] + ".glb"]).astype(float)
            points, index = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
            faces = index.reshape(-1, 3)
            edges = faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
            graph = coo_matrix((np.ones(len(edges), int), edges.T), shape=(len(points), len(points)))
            self.assertEqual((graph - graph.T).nnz, 0)
            self.assertEqual(coincident_faces(t), 0, part["id"])
            count, vertex = connected_components(graph, directed=False)
            shell = vertex[faces[:, 0]]
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            signed = np.bincount(shell, weights=(t[:, 0] * n).sum(1))
            self.assertGreater(signed.min(), 0.0, part["id"])
            shapes = [t[shell == i] for i in range(count)]
            lo = np.asarray([q.min((0, 1)) for q in shapes])
            hi = np.asarray([q.max((0, 1)) for q in shapes])
            possible = (lo[:, None, :] <= hi + 1e-6) & (hi[:, None, :] + 1e-6 >= lo)
            # Each physically connected casting must be reachable from the
            # anchor. No isolated part can pass by merely being close to it.
            root = int(np.argmin(lo[:, 2]))
            seen = {root}
            pending = [root]
            while pending:
                k = pending.pop()
                for j in np.flatnonzero(possible[k].all(1)):
                    if j not in seen and contacts(shapes[k], shapes[j], 1e-6):
                        seen.add(j)
                        pending.append(j)
            self.assertEqual(len(seen), count, part["id"])

    def test_runtime_opt_in_and_socket_order(self):
        source = (PRIVATE / "SpaceStreetLife.cpp").read_text()
        body = source.split("if (bFittedSignals)", 1)[1]
        sockets = re.findall(r'Pole\.Lens\[(\d)\]=At\(TEXT\("(\w+)"\),([0-9.,-]+)\);', body)
        self.assertEqual(
            [(i, k) for i, k, _ in sockets], [(str(j), v) for j, v in enumerate(("red", "amber", "go"))] * 2
        )
        values = [tuple(map(float, s.split(","))) for i, k, s in sockets]
        self.assertEqual(tuple(values[:3]), signals.LENSES)
        self.assertEqual(values[3:], [(-5.461, -0.491, 4.849), (-4.819, -0.491, 4.849), (-4.177, -0.491, 4.849)])
        glyphs = re.findall(r'Pole\.Walk\[\d\]=At\(TEXT\("(\w+)"\),([0-9.,-]+)\);', body)
        self.assertEqual(
            [(k, tuple(map(float, s.split(",")))) for k, s in glyphs],
            [(k, signals.REPEATER) for k in ("pause", "walk")],
        )
        source = (PRIVATE / "SpaceStreetPlan.cpp").read_text()
        self.assertLess(source.index('TEXT("LegacyMeridianStreets")'), source.index('TEXT("MeridianFittings")'))
        self.assertLess(
            source.index("SpaceMeridianFinishes::Apply"), source.index("SpaceMeridianFittings::Apply")
        )
        gates = (PRIVATE / "SpaceMeridianFittings.h").read_text()
        self.assertLess(
            gates.index('DoesPackageExist(Target + TEXT("_c"))'), gates.index('SetArrayField(TEXT("blocks")')
        )
        base = json.loads((plan.OUT.parent / "meridian_next_v2.json").read_bytes())
        records = dict(
            (name, path)
            for group in (base, self.layer)
            for name, path in zip(group["block_part_ids"], group["blocks"], strict=True)
        )
        bindings = re.findall(r'\{TEXT\("([^"]+)"\), TEXT\("([^"]+)"\), TEXT\("(ft01_[^"]+)"\)\}', gates)
        self.assertEqual({k for _, k, _ in bindings}, {BASE, HOUSE, LAMP, POLE})
        self.assertEqual({key for _, _, key in bindings}, importer.NAMES)
        for folder, old, _ in bindings:
            self.assertEqual(records[old], f"/Game/Art/Modular/{folder}/SM_{old}.SM_{old}")

    def test_real_lens_visibility(self):
        # Stop, prepare and proceed panels are independent geometry. Test
        # representative samples on the active face from both approach lanes.
        for socket, name in zip(signals.LENSES, ("red", "amber", "go"), strict=True):
            tri = read_triangles((kit.ORIGINAL / f"sl01_{name}.glb").read_bytes())
            front = tri[tri[:, :, 1].max(1) < 0.0]
            self.assertGreater(len(front), 8)
            points = front.mean(1) + socket
            for eye in (
                (-10.0, -6.0, 1.53),
                (0.0, -6.0, 1.53),
                (-6.0, -6.0, 1.53),
                (-2.0, -6.0, 1.53),
                (-9.4, -12.0, 1.53),
                (-1.0, -12.0, 1.53),
            ):
                for point in points[::3]:
                    self.assertFalse(len(survey.rays(self.case, np.asarray(eye), point)), (name, point))

    def test_button_and_glyph_reach_from_the_actual_calls(self):
        self.assertEqual(len(self.layer["signals"]), 8)
        contacts = list(avenue.signals())
        controls = 0
        for name, mark, target, _ in survey.controls(self.layer):
            if not name.startswith(("signal", "visitor")):
                continue
            index = int(name[-1])
            frame = contacts[index]["frame"]
            self.assertEqual(tuple(self.layer["signals"][index]["frame"]), frame)
            np.testing.assert_allclose(avenue.at(frame, signals.BUTTON), target, atol=0.00011)
            for h in (1.476, 1.734):
                eye = np.asarray(survey.relative(frame, mark)) + [0.0, 0.0, h]
                press = np.asarray(signals.BUTTON)
                hits = survey.rays(self.case, eye, press)
                self.assertGreater(len(hits), 0)
                self.assertLess((1.0 - hits.min()) * math.dist(eye, press), 0.016)
                for glyph in ("walk", "pause"):
                    tri = read_triangles((kit.ORIGINAL / f"sl01_{glyph}.glb").read_bytes())
                    samples = tri[tri[:, :, 1].mean(1) < -0.0001].mean(1)[::10] + signals.REPEATER
                    self.assertGreater(len(samples), 0)
                    for point in samples:
                        self.assertFalse(len(survey.rays(self.case, eye, point)), (name, glyph, eye))
            controls += 1
        self.assertEqual(controls, 13)

    def test_boulevard_and_promenade_light_seating(self):
        town = compose()
        rows = [(town.ids[r[0]], *r[2:5]) for r in town.rows if town.ids[r[0]] in (BASE, HOUSE, LAMP, POLE)]
        self.assertEqual(Counter(k for k, *_ in rows), {BASE: 5811, HOUSE: 532, LAMP: 21, POLE: 8})
        self.assertEqual(rows.count((LAMP, 441.442, 890.326, 11.51)), 1)

        def load(key):
            return json.loads((plan.OUT.parent / f"meridian_next_{key}.json").read_bytes())

        lights = load("v2")["lights"]
        shifted = load("winter_garden_v1")["sidelight"]
        self.assertEqual(lights[shifted["index"]]["point"], shifted["was"])
        lights[shifted["index"]]["point"] = shifted["point"]
        pairs = [s for s in lights if s.get("kind") == "street_lamp"]
        poles = cKDTree([(x, y, z + 5.8) for k, x, y, z in rows if k == BASE])
        nearest, _ = poles.query([v["point"] for v in pairs])
        orphan = [v for v, d in zip(pairs, nearest, strict=True) if d > 0.001]
        self.assertEqual([v["point"] for v in orphan], [[436.0, 891.35, 17.31]])
        self.assertGreater(orphan[0]["radius_m"], 8.0)
        self.assertGreater(orphan[0]["lumens_suggested"], 4000.0)
        # The revised point lies in the physical lamp's warm optic.
        for key, z in (("boulevard", 5.8), ("promenade", 4.17)):
            name = f"ft01_{key}_lamp"
            data = self.out.data[name + ".glb"]
            doc = json.loads(data[20 : 20 + int.from_bytes(data[12:16], "little")])
            triangles = read_triangles(data)
            start = 0
            emitter = None
            for prim in doc["meshes"][0]["primitives"]:
                count = doc["accessors"][prim["indices"]]["count"] // 3
                if doc["materials"][prim["material"]]["name"] == "MI_Emissive_WarmLantern":
                    emitter = triangles[start : start + count]
                start += count
            self.assertIsNotNone(emitter)
            for step in ((0.0, 0.2, 0.0), (0.2, 0.0, 0.0), (-0.2, 0.0, 0.0)):
                center = np.array((0.0, 0.0, z))
                self.assertGreater(len(survey.rays(emitter, center, center + step)), 0)


if __name__ == "__main__":
    unittest.main()
