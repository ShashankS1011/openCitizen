"""Placement, seating, envelope and contact tests for Meridian's six gardens."""

from __future__ import annotations

from itertools import combinations
import json
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from ..sites.city_gen_v2.kharis_facades.clearance import contact
from ..sites.city_gen_v2.kharis_windworks.clay import _faces
from ..sites.city_gen_v2.mesh_contacts import _components, groups
from ..sites.city_gen_v2.streets.survey import rays
from ..sites.city_gen_v2.meridian_conservatory import lamps
from ..sites.city_gen_v2.meridian_conservatory import casting, catalog, foil, kit, oculus, sails, stem
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_meridian_conservatory as importer
from ..world.orbital_decks.clearance import intersects
from .test_kharis_windworks import _attributes

KIT = importer.KIT


def source(part, physical):
    return KIT / (part["id"] + ("_c" if physical else "") + ".glb")


def sections(file, part):
    # read_triangles emits the primitives in manifest order.
    with file.open("rb") as stream:
        header = stream.read(20)
        glb = json.loads(stream.read(int.from_bytes(header[12:16], "little")))
    counts = [glb["accessors"][x["indices"]]["count"] // 3 for x in glb["meshes"][0]["primitives"]]
    return np.repeat(np.array(part["materials"]), counts)


def connectivity(tri, gap=0.00015):
    """Exact triangle contacts in overlapping strips bound peak test memory.

    Keep every full triangle in each strip it touches. A contacting pair
    shares a strip, including a tolerance at the cut. Join the local SAT
    groups by their original face indices to retain cantilever continuity.
    """
    if len(tri) < 105000:
        return int(groups(tri, gap=gap).max()) + 1
    low, high = tri[:, :, 0].min(1), tri[:, :, 0].max(1)
    left, right = [], []
    cuts = np.linspace(low.min(), high.max(), 5)
    for a, b in zip(cuts[:-1], cuts[1:], strict=True):
        ix = np.flatnonzero((low <= b + gap) & (high >= a - gap))
        if not len(ix):
            continue
        tag = groups(tri[ix], gap=gap)
        _, first = np.unique(tag, return_index=True)
        left.append(ix)
        right.append(ix[first[tag]])
    return _components(np.concatenate(left), np.concatenate(right), len(tri))[0]


def rigid_volumes(tri):
    """Weld at one micron, keeping the larger kits within the offline test budget."""
    q = np.rint(1.0e6 * tri.reshape((-1, 3))).astype("<i4")
    _, labels = np.unique(q.view("V12").ravel(), return_inverse=True)
    a = labels.ravel().astype("<i4")
    del q, labels
    b = np.roll(a.reshape(-1, 3), 1, axis=1).ravel()

    def edges(x, y):
        pair = (x.astype(np.int64) << 32) | y
        pair.sort()
        return pair

    if not np.array_equal(edges(a, b), edges(b, a)):
        raise AssertionError("Open casting or reversed seam")
    _, islands = _components(a, b, int(a.max()) + 1)
    tag = islands[a[::3]]
    _, first = np.unique(tag, return_index=True)
    local = tri - tri[first[tag], :1]
    signed = np.sum(local[:, 0] * np.cross(local[:, 1], local[:, 2]), axis=1) / 6.0
    return np.bincount(tag, signed)


def crossing(plate, eye, goal):
    """Can a guest reach an aisle without passing through another seat?"""
    route = goal - eye
    span = np.linalg.norm(route[:2])
    if span < 1.0e-6:
        return True
    ax, ay = route[:2] / span
    frame = np.array([[ax, ay, 0.0], [-ay, ax, 0.0], [0.0, 0.0, 1.0]])
    return not intersects((plate - eye) @ frame.T, [0.0, -0.33, 0.004], [span, 0.33, 2.04])


def supported(faces, point, above=0.007, below=0.018):
    """Vertical point sample on an upward facing triangle of the actual mesh."""
    f = faces - point
    q = f[np.all((f.min(1) <= [1.0e-5, 1.0e-5, above]) & (f.max(1) >= [-1.0e-5, -1.0e-5, -below]), axis=1)]
    a = q[:, 0]
    u, v = q[:, 1] - a, q[:, 2] - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    face = det > 1.0e-10
    det = np.maximum(det, 1.0e-10)
    b = (a[:, 1] * v[:, 0] - a[:, 0] * v[:, 1]) / det
    c = (a[:, 0] * u[:, 1] - a[:, 1] * u[:, 0]) / det
    dz = a[:, 2] + b * u[:, 2] + c * v[:, 2]
    return np.any(face & (b >= -1.0e-5) & (c >= -1.0e-5) & (b + c <= 1.00001) & (dz <= above) & (dz >= -below))


def proxy_grid(q, t, v, x, y):
    """Interpolate across the two planar triangles in each physical cell."""
    i = np.clip(np.searchsorted(t, x) - 1, 0, len(t) - 2)
    j = np.clip(np.searchsorted(v, y) - 1, 0, len(v) - 2)
    u = ((x - t[i]) / (t[i + 1] - t[i]))[..., None]
    w = ((y - v[j]) / (v[j + 1] - v[j]))[..., None]
    return (
        q[i, j] * (1.0 - np.maximum(u, w))
        + q[i + 1, j + 1] * np.minimum(u, w)
        + q[i + 1, j] * np.maximum(u - w, 0.0)
        + q[i, j + 1] * np.maximum(w - u, 0.0)
    )


class CivicGardens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = importer.validate(KIT, placement=catalog.inventory())

    def test_contract_and_replay(self):
        self.assertEqual({p["id"] for p in self.parts}, importer.NAMES)
        self.assertEqual([len(p["seats"]) for p in self.parts], [6, 6, 16, 16, 20, 20])
        self.assertEqual(sum(len(p["exits"]) for p in self.parts), 24)
        expected = catalog.inventory()
        expected["parts"][0]["seats"][0]["point"][0] += 0.01
        with self.assertRaisesRegex(ValueError, "Placement changed"):
            importer.validate(KIT, placement=expected)
        for g, old in zip(catalog.gardens(), self.parts, strict=True):
            # Build one pair at a time. Platform math can change the very
            # last bits, so require exact byte replay on the same host.
            with self.subTest(garden=g.id), TemporaryDirectory() as directory:
                new = kit.export(g, directory)
                self.assertEqual(new, kit.export(g, directory))
                for key in old:
                    if key != "signature":
                        self.assertEqual(old[key], new[key], key)

    def test_material_sections(self):
        slots = {key for key, color in casting.FINISH.values()}
        for part in self.parts:
            self.assertLessEqual(len(part["materials"]), 18)
            attrs = _attributes(source(part, False))
            for key, (x, n, uv, color) in zip(part["materials"], attrs, strict=True):
                with self.subTest(garden=part["id"], surface=key):
                    self.assertIn(key, slots)
                    self.assertTrue(np.isfinite(x).all() and np.isfinite(uv).all())
                    self.assertTrue(np.all(color[:, :, 3] == 255))
                    np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1.0, rtol=0.0, atol=0.0001)
                    winding = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
                    self.assertGreater(np.linalg.norm(winding, axis=1).min(), 1.0e-9)
                    self.assertGreater(np.sum(n.mean(axis=1) * winding, axis=1).min(), 0.0)
                    # Detect collapsed inlay tips and UV islands at storage
                    # precision, including the smaller upper throats.
                    snap = np.rint(x * (100.0 * 2**importer.PRECISION))
                    face = np.cross(snap[:, 1] - snap[:, 0], snap[:, 2] - snap[:, 0])
                    self.assertGreater(np.sum(n.mean(axis=1) * face, axis=1).min(), 0.0)
                    half = uv.astype(np.float16).astype(float)
                    for chart in (uv, half):
                        u, v = chart[:, 1] - chart[:, 0], chart[:, 2] - chart[:, 0]
                        self.assertGreater(np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]).min(), 0.0)
                    if key == importer.LEAF:
                        cell = np.floor(uv)
                        # No blade interpolates from one age or pigment
                        # family into the neighbouring chart.
                        self.assertTrue(np.all(cell == cell[:, :1]))
                        self.assertTrue(np.all((cell >= 0) & (cell < [16.0, 4.0])))
                        self.assertEqual(set(cell[:, :, 0].ravel().astype(int)), set(range(16)))
                        self.assertGreater(len(uv), 6000)

    def test_solid_contacts(self):
        for part in self.parts:
            for physical in (True, False):
                with self.subTest(garden=part["id"], physical=physical):
                    file = source(part, physical)
                    faces = read_triangles(file.read_bytes())
                    self.assertEqual(len(faces), part["collision_triangles" if physical else "triangles"])
                    np.testing.assert_allclose(
                        [faces.min((0, 1)), faces.max((0, 1))],
                        [part["bounds_min"], part["bounds_max"]],
                        rtol=0.0,
                        atol=0.00001,
                    )
                    # Triangle SAT includes the floor, canopy, struts, trays,
                    # risers, seeds and the individual folded plant blades.
                    self.assertEqual(connectivity(faces), 1)
                    if not physical:
                        faces = faces[sections(file, part) != importer.LEAF]
                    self.assertGreater(rigid_volumes(faces).min(), 0.0)
                    del faces

    def test_aisles_and_seating(self):
        for part in self.parts:
            for physical in (True, False):
                faces = read_triangles(source(part, physical).read_bytes())
                high = faces.max(1)
                low = faces.min(1)
                floor = faces[(high[:, 2] < 0.045) & (high[:, 2] > 0.020)]
                # Aisles keep the advertised headroom even under a low
                # collector. Check the standing surface on three tracks.
                for item in part["routes"]:
                    with self.subTest(garden=part["id"], physical=physical, lane=item["role"]):
                        start, end = np.array(item["points"])
                        width = 0.5 * item["width_m"]
                        lo = start + [-width, -width, 0.001]
                        hi = end + [width, width, item["height_m"]]
                        self.assertFalse(intersects(faces, lo, hi))
                        across = np.array([0.0, 1.0, 0.0] if item["role"] == "arcade" else [1.0, 0.0, 0.0])
                        for offset in (-0.92 * width, 0.0, 0.92 * width):
                            for pt in np.linspace(start, end, 25)[1:-1]:
                                self.assertTrue(supported(floor, pt + offset * across))
                obstacles = faces[(high[:, 2] > 0.043) & (low[:, 2] < 2.125)]
                for seat in part["seats"]:
                    with self.subTest(garden=part["id"], physical=physical, seat=seat["point"]):
                        point = np.array(seat["point"])
                        approach = np.array(seat["approach"])
                        u, v, _ = seat["facing"]
                        self.assertAlmostEqual(u * u + v * v, 1.0, delta=0.00002)
                        frame = np.array([[-v, u, 0.0], [u, v, 0.0], [0.0, 0.0, 1.0]])
                        near = np.all(
                            (low <= point + [1.36, 1.36, 1.8]) & (high >= point - [1.36, 1.36, 0.45]), axis=1
                        )
                        here = faces[near]
                        local = (here - point) @ frame.T
                        for lower, upper in (
                            ([-0.342, 0.478, -0.442], [0.342, 1.162, 1.6]),
                            ([-0.226, -0.167, 0.017], [0.226, 0.22, 1.17]),
                            ([-0.217, 0.292, -0.42], [0.217, 0.604, 0.217]),
                        ):
                            self.assertFalse(intersects(local, lower, upper))
                        self.assertTrue(supported(here, point, 0.002, 0.002))
                        self.assertTrue(supported(floor, approach))
                        self.assertTrue(
                            any(
                                crossing(obstacles, approach, approach * mask)
                                for mask in ([0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0])
                            )
                        )

    def test_light_anchors(self):
        for part in self.parts:
            file = source(part, False)
            faces = read_triangles(file.read_bytes())
            labels = sections(file, part)
            low, high = faces.min(1), faces.max(1)
            self.assertEqual([x["id"] for x in part["lights"]], ["lamp", "cross"])
            for lamp in part["lights"]:
                with self.subTest(garden=part["id"], source=lamp["id"]):
                    u = np.array(lamp["axis"])
                    ray = np.array(lamp["aim"])
                    point = np.array(lamp["point"])
                    unit = np.stack([u, np.cross(ray, u), ray])
                    np.testing.assert_allclose(unit @ unit.T, np.eye(3), rtol=0.0, atol=2.0e-6)
                    self.assertEqual((lamp["kind"], lamp["priority"]), ("rect", 3))
                    self.assertTrue(point[2] < lamp["reach_m"] <= 7.0)
                    self.assertTrue(0 < lamp["lumens"] <= 6800)
                    colour = lamp["colour"]
                    self.assertTrue(all(0.0 <= x <= 1.0 for x in colour))
                    source_slot = (
                        "MI_Emissive_WarmLantern" if colour[0] == 1.0 else "MI_Emissive_ClinicWhite4800K"
                    )
                    # Check the actual luminous face across both dimensions,
                    # with a clear path below the aperture to the paving.
                    for dx, dy in ((0.0, 0.0), (-0.37, 0.0), (0.37, 0.0), (0.0, -0.31), (0.0, 0.31)):
                        q = point + u * dx * lamp["width_m"] + unit[1] * dy * lamp["height_m"]
                        near = np.all((low[:, :2] <= q[:2] + 0.001) & (high[:, :2] >= q[:2] - 0.001), axis=1)
                        back = rays(faces[near & (labels == source_slot)], q, q - 0.10 * ray)
                        self.assertTrue(len(back) > 0)
                        self.assertAlmostEqual(float(back.min() * 0.10), 0.027, delta=0.00015)
                        self.assertEqual(len(rays(faces[near], q, q + (q[2] - 0.045) * ray)), 0)

    def test_overhead_structure(self):
        checked = set()
        for g in catalog.gardens():
            with self.subTest(garden=g.id):
                vanes = tuple(sails.layout(g))
                frame = casting.Studio()
                stem.support(frame, g, vanes)
                lamps.build(frame, g)
                oculus.build(frame, g, vanes)
                truss = np.concatenate([f for _, f in frame.triangles()])
                shells = []
                for f, yaw, mirror in vanes:
                    shell = casting.Studio().place(yaw=yaw, mirror=mirror)
                    f.build(shell)
                    panels = np.concatenate([x for _, x in shell.triangles()])
                    shells.append(panels)
                    top, soffit = f.grid()
                    roof = shell.at(top).reshape(-1, 3)[_faces(*top.shape[:2])]
                    self.assertFalse(contact(truss, roof))
                    if (g.id, f.secondary) in checked:
                        continue
                    checked.add((g.id, f.secondary))
                    t, v, a, b = f.envelope()
                    u = np.r_[
                        (np.arange(f.bays)[:, None] + [0.0, 0.031, 0.064, 0.5, 0.936, 0.969]).ravel() / f.bays,
                        1.0,
                    ]
                    for shape, body in ((top, a), (soffit, b)):
                        # Reject folding of the inner edge on a tight sweep.
                        d = np.cross(np.diff(shape, axis=1)[:-1], np.diff(shape, axis=0)[:, :-1])
                        self.assertGreater(d[:, :, 2].min(), 0.0)
                        sampled = proxy_grid(body, t, v, u[:, None], foil.VANE[None, :])
                        self.assertLess(np.linalg.norm(shape - sampled, axis=-1).max(), 0.023)
                for first, second in combinations(shells, 2):
                    self.assertFalse(contact(first, second))


if __name__ == "__main__":
    unittest.main()
