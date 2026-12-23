"""Inspect the alternative upper storeys at the actual NEXT parcels, in memory."""

from __future__ import annotations

from collections import Counter
import json
import math
import re
import unittest

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from ..sites.city_gen_v2.conservation.publish import compose
from ..sites.city_gen_v2.spires import kit
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_meridian_skyline as importer
from ..world.orbital_decks import deck_survey as ds
from .test_meridian_fittings import Directory, coincident_faces

PRIVATE = kit.ROOT / "Source/SpaceGame/Private"
PLACES = kit.ROOT / "Content/Places"


def hits(x, y, tol):
    """Triangle contact for candidate pairs, with axes for coplanar edges."""
    p, q = x[:, (1, 2, 0)] - x, y[:, (1, 2, 0)] - y
    u, v = np.cross(p[:, 0], p[:, 1]), np.cross(q[:, 0], q[:, 1])

    def axes():
        yield u
        yield v
        for r in range(3):
            yield np.cross(p[:, r], u)
            yield np.cross(q[:, r], v)
            for s in range(3):
                yield np.cross(p[:, r], q[:, s])

    ok = np.ones(len(x), bool)
    for axis in axes():
        a = np.einsum("ijk,ik->ij", x, axis)
        b = np.einsum("ijk,ik->ij", y, axis)
        eps = tol * np.linalg.norm(axis, axis=1)
        ok &= np.maximum(a.min(1) - b.max(1), b.min(1) - a.max(1)) <= eps
    return ok


def pairs(t, group, tol):
    lo = t.min(1)
    hi = t.max(1) + tol
    # A sweep in z. Each unordered pair belongs to the bucket of the later onset.
    bucket = np.floor(lo[:, 2] / 3.71).astype(int)
    end = np.floor(hi[:, 2] / 3.71).astype(int)
    for k in np.unique(bucket):
        start = np.flatnonzero(bucket == k)
        active = np.flatnonzero((bucket <= k) & (end >= k))
        left = hi[start]
        right = lo[active]
        ok = (group[start, None] != group[active]) & ((bucket[active] < k) | (start[:, None] < active))
        for j in (0, 1, 2):
            ok &= (left[:, j, None] >= right[:, j]) & (lo[start, j, None] <= hi[active, j])
        i, j = np.where(ok)
        if len(i):
            a, b = start[i], active[j]
            mask = hits(t[a], t[b], tol)
            yield np.stack((a[mask], b[mask]))


def supports(t):
    """Weld structural edges, then test contacts between the connected pieces."""
    points, index = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    faces = index.reshape(-1, 3)
    graph = coo_matrix(
        (np.ones(faces.size, int), (faces.ravel(), faces[:, [1, 2, 0]].ravel())), shape=(len(points), len(points))
    )
    n, v = connected_components(graph, directed=False)

    group = v[faces[:, 0]]
    pairs_out = list(pairs(t, group, 0.0005))
    if not pairs_out:
        return group
    i, j = np.concatenate(pairs_out, axis=1)
    graph = coo_matrix((np.ones(len(i), int), (group[i], group[j])), shape=(n, n))
    _, components = connected_components(graph, directed=False)
    return components[group]


def broad_gap(boxes, a, b, below=0.0, above=0.0):
    """Positive lower bound on distance from a segment to the changed mass."""
    lo, hi = np.minimum(a, b) - below, np.maximum(a, b) + above
    gap = np.maximum(boxes[:, None, 0, : lo.shape[1]] - hi, lo - boxes[:, None, 1, : lo.shape[1]])
    return np.linalg.norm(np.maximum(0.0, gap), axis=2).min(axis=0)


class MeridianSkyline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Directory()
        cls.parts = kit.compile_kit(cls.out)
        cls.city = compose()
        cls.by_name = {p.id: p for p in kit.PARCELS}
        street = json.loads((PLACES / "meridian_next_streets_v1.json").read_text())
        cls.fitted = {(r["part"],tuple(r["before"])):tuple(r["after"])
                      for r in street["streets"] if r["after"]}
        limits = []
        for p in kit.PARCELS:
            t = read_triangles(cls.out.data[p.id + ".glb"])
            pose = cls.fitted.get((p.original,p.frame),p.frame)
            scale = pose[6] if len(pose)>4 else 1.
            upper = t[t[:, :, 2].max(1)*scale > 8.0]
            world = ds._world(upper.astype("f8"), (0, 0, *pose))
            lo = world.min((0, 1))
            lo[2] = p.base + 8.0
            limits.append((lo, world.max((0, 1))))
        cls.limits = np.asarray(limits)

    def test_replacement_contract(self):
        self.assertEqual(importer.validate(self.out), self.parts)
        self.assertEqual(importer.NAMES, set(self.by_name))
        self.assertEqual(len(self.parts), len(self.by_name))
        self.assertEqual(len({p["signature"] for p in self.parts}), len(self.parts))
        header = (PRIVATE / "SpaceMeridianSkyline.h").read_text()
        rows = re.findall(r'\{TEXT\("([a-z]+)"\), TEXT\("([a-z]+)"\), ([-\d., ]+)\}', header)
        self.assertEqual(
            [(old, new, tuple(map(float, at.split(",")))) for old, new, at in rows],
            [(p.host, p.form, p.frame) for p in kit.PARCELS],
        )
        base = json.loads((PLACES / "meridian_next_v2.json").read_text())
        for p in kit.PARCELS:
            fitted = self.fitted.get((p.original,p.frame),p.frame)
            for ids, instances, pose in ((base["block_part_ids"],base["instances"],p.frame),
                                         (self.city.ids,self.city.rows,fitted)):
                self.assertEqual(ids.count(p.original), 1)
                self.assertNotIn(p.id, ids)
                near = [
                    row for row in instances if ids[row[0]] == p.original and math.dist(row[2:4], pose[:2]) < 1.0
                ]
                self.assertEqual(len(near), 1, p.form)
                self.assertEqual(tuple(near[0][2:]), pose, p.form)
            self.assertEqual(
                base["blocks"][base["block_part_ids"].index(p.original)],
                f"/Game/Art/Modular/meridian_next_ground_kit/SM_{p.original}.SM_{p.original}",
            )

    def test_shells_and_bounds(self):
        def low(t):
            # Compare positions and winding independently of material indices.
            return Counter(map(tuple, t[t[:, :, 2].min(1) < 8.0].reshape(-1, 9)))

        for part in self.parts:
            p = self.by_name[part["id"]]
            old = read_triangles(self.city.src.sources[p.original].read_bytes())
            self.assertLessEqual(part["triangles"], len(old), p.form)
            self.assertLessEqual(len(part["materials"]), 15)
            self.assertIn("MI_PBR_ArchGlass_CurtainWall", part["materials"])
            self.assertIn("MI_Emissive_WarmWindow", part["materials"])
            for suffix in ("", "_c"):
                src = read_triangles(self.city.src.sources[p.original + suffix].read_bytes())
                t = read_triangles(self.out.data[p.id + suffix + ".glb"])
                self.assertTrue(np.isfinite(t).all())
                self.assertTrue((t.min((0, 1)) >= old.min((0, 1)) - 0.0001).all(), p.form)
                self.assertTrue((t.max((0, 1)) <= old.max((0, 1)) + 0.0001).all(), p.form)
                now, previous = low(t), low(src)
                self.assertFalse(now - previous, p.form)
                if not suffix and p.host == "aerostat":
                    # The six removed decorative aerial spars started at 8 m.
                    # Their pitched feet penetrated the top slab by 16 cm.
                    lost = np.asarray(list((previous - now).elements())).reshape(-1, 3, 3)
                    self.assertEqual(len(lost), 42)
                    self.assertGreater(lost[:, :, 2].min(), 7.83)
                    self.assertLess(lost[:, :, 1].max(), 4.42)
                    self.assertGreater(lost[:, :, 1].min(), -4.42)
                else:
                    self.assertEqual(now, previous, p.form)
                if suffix:
                    self.assertEqual(len(np.unique(supports(t.astype("f8")))), 1, p.form)
                else:
                    self.assertEqual(coincident_faces(t[t[:, :, 2].max(1) > 8.19]), 0, p.form)

    def test_decorative_mounts(self):
        # Check visual-only lamps and trims independently of the solid envelope.
        # Every upper-storey component needs a path of actual surface contacts
        # back to the unchanged podium. Its fascia starts just below eight metres.
        for name, p in self.by_name.items():
            triangles = read_triangles(self.out.data[name + ".glb"]).astype("f8")
            upper = triangles[triangles[:, :, 2].max(1) > 7.5]
            components = supports(upper)
            roots = set(components[upper[:, :, 2].min(1) <= 8.15])
            self.assertSetEqual(set(components), roots, p.form)

    def test_normals_and_half_uvs(self):
        def area(uv):
            a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
            return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]

        for p in kit.PARCELS:
            blob = self.out.data[p.id + ".glb"]
            end = 20 + int.from_bytes(blob[12:16], "little")
            doc = json.loads(blob[20:end])

            def read(i, count, dtype="<f4"):
                a = doc["accessors"][i]
                v = doc["bufferViews"][a["bufferView"]]
                pos = end + 8 + v.get("byteOffset", 0) + a.get("byteOffset", 0)
                return np.frombuffer(blob, dtype, a["count"] * count, pos).reshape(-1, count)

            for primitive in doc["meshes"][0]["primitives"]:
                attrs = primitive["attributes"]
                index = read(primitive["indices"], 1, "<u4").reshape(-1, 3)
                t = read(attrs["POSITION"], 3)[index]
                n = read(attrs["NORMAL"], 3)[index]
                uv = read(attrs["TEXCOORD_0"], 2)[index]
                normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                normal /= np.linalg.norm(normal, axis=1)[:, None]
                self.assertGreater((normal[:, None] * n).sum(2).min(), 0.99, p.form)
                for v in (0.0, 1.0):
                    shifted = uv - np.float32((0.0, v))
                    self.assertTrue((area(shifted) * area(shifted.astype("f2").astype("f4")) > 0.0).all(), p.form)

    def test_paths_spots_and_pads(self):
        paths, people, pads = [], [], []
        for file in PLACES.glob("meridian_next_*.json"):
            d = json.loads(file.read_text())
            for path in d.get("walk_paths", ()):
                points = path["points"]
                if path.get("closed"):
                    points = points + [points[0]]
                paths.extend(zip(points, points[1:]))
            people.extend(q["point"] for q in d.get("npc_spots", ()))
            people.extend(q["point"] for q in d.get("player_spots", {}).values())
            pads.extend(d.get("pads", ()))
        self.assertGreater(len(paths), 22000)
        self.assertGreater(len(people), 400)
        self.assertGreaterEqual(len(pads), 17)
        a, b = np.asarray(paths).transpose(1, 0, 2)
        self.assertGreater(broad_gap(self.limits, a, b, [0.46, 0.46, 0.26], [0.46, 0.46, 2.25]).min(), 5.0)
        seats = np.asarray(people)
        self.assertGreater(broad_gap(self.limits, seats, seats, [0.46, 0.46, 0.26], [0.46, 0.46, 2.25]).min(), 10.0)
        centres = np.array([p["centre"][:2] for p in pads])
        radii = np.array([math.hypot(*p["size_m"]) / 2.0 for p in pads])
        self.assertGreater((broad_gap(self.limits, centres, centres) - radii).min(), 100.0)

    def test_rail_and_sky(self):
        high = json.loads((PLACES / "meridian_next_v2.json").read_text())["high_line"]
        self.assertGreaterEqual(len(high["lines"]), 6)
        for path in high["lines"]:
            t = np.asarray(path["track"])[:, :2]
            self.assertGreater(broad_gap(self.limits, t[:-1], t[1:]).min(), 8.0, path["id"])
        self.assertTrue(any(q["fly"] for q in high["harbour_traffic"]))
        for sailing in high["harbour_traffic"]:
            pid = sailing["mesh"].split(".SM_")[-1]
            t = np.asarray(sailing["track"])
            m = read_triangles(self.city.src.sources[pid].read_bytes())
            radius = np.linalg.norm(m, axis=2).max()
            self.assertGreater(broad_gap(self.limits, t[:-1], t[1:]).min() - radius, 100.0, pid)
        # The surface leg can advance up to 349 m before the coast route
        # climbs beyond the roofline. Clear that entire disc plus the cabin.
        terminal = json.loads((PLACES / "meridian_next_starling_post_v1.json").read_text())
        origin = np.asarray([terminal["origin"][:2]])
        self.assertGreater(broad_gap(self.limits, origin, origin).min(), 349.0 + 50.0)
