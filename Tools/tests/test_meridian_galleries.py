"""Exercise the optional west gardens and canal screens on the real NEXT layout."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
import json
import math
import struct
import unittest

import numpy as np

from ..sites.city_gen_v2.galleries import kit
from ..sites.city_gen_v2.streets import clearance
from ..sites.city_gen_v2.walkin_survey import ROOT, read_triangles
from ..unreal import import_meridian_galleries as importer
from ..world.orbital_decks.clearance import intersects


def original(name):
    return json.loads((kit.REPORT.parent / f"meridian_next_{name}.json").read_bytes())


def plan():
    return json.loads(kit.LAYER.read_bytes())


def triangles(name, solid=False):
    return read_triangles((kit.KIT / (kit.id_for(name) + ("_c.glb" if solid else ".glb"))).read_bytes())


def top(t, x, y):
    """Shoe height above the pivot. Interpolate at the point inside each face."""
    lo, hi = t[:, :, :2].min(1), t[:, :, :2].max(1)
    p = t[((lo <= (x, y)) & (hi >= (x, y))).all(1)]
    a, b, c = p[:, 0], p[:, 1], p[:, 2]
    u = b - a
    v = c - a
    q = np.array([x, y]) - a[:, :2]
    d = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    w = np.divide(1.0, d, out=np.zeros_like(d), where=np.abs(d) > 1.0e-10)
    i = (q[:, 0] * v[:, 1] - q[:, 1] * v[:, 0]) * w
    j = (q[:, 1] * u[:, 0] - q[:, 0] * u[:, 1]) * w
    inside = (w != 0) & (i >= -1.0e-6) & (j >= -1.0e-6) & (i + j <= 1.0 + 1.0e-6)
    return (a[:, 2] + i * u[:, 2] + j * v[:, 2])[inside].max(initial=-np.inf)


def geometry(path):
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20 : 20 + size])

    def decode(index, dims):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        off = 28 + size + view.get("byteOffset", 0) + a.get("byteOffset", 0)
        dtype = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
        item = np.dtype(dtype).itemsize
        return np.ndarray(
            (a["count"], dims),
            dtype=dtype,
            offset=off,
            buffer=data,
            strides=(view.get("byteStride", dims * item), item),
        )

    for primitive in doc["meshes"][0]["primitives"]:
        attrs = primitive["attributes"]
        idx = decode(primitive["indices"], 1).reshape(-1, 3)
        yield tuple(
            decode(attrs[name], n)[idx] for name, n in (("POSITION", 3), ("NORMAL", 3), ("TEXCOORD_0", 2))
        )


def transform(tri, pose, scale=1.0):
    x, y, z, yaw = pose
    t = math.radians(yaw)
    c, s = math.cos(t), math.sin(t)
    return tri @ (scale * np.array(((c, s, 0.0), (-s, c, 0.0), (0.0, 0.0, 1.0)))) + [x, y, z]


def placed():
    """Every changed world surface. Include the earlier and optional tree and lamp kits."""
    base = ROOT / "SourceAssets/generated/loc_kit"
    layer = plan()

    @lru_cache(maxsize=48)
    def faces(path):
        return read_triangles(path.read_bytes())

    def pair(path, pose, scale):
        yield path.stem, transform(faces(path), pose, scale)
        proxy = path.with_name(path.stem + "_c.glb")
        if proxy.is_file():
            yield proxy.stem, transform(faces(proxy), pose, scale)

    for row, scale in zip(layer["instances"], layer["scales"], strict=True):
        path = kit.KIT / (layer["block_part_ids"][row[0]] + ".glb")
        yield from pair(path, row[2:], scale)
    for host in layer["survey"]:
        after = host["after"]
        if not after:
            continue
        name = host["part"]
        if len(after) > 4:
            assert after[4:6] == [0.0, 0.0]
        scale = after[6] if len(after) == 7 else 1.0
        # Conservatively use even the full height of the water point.
        # Its human-scale calibration shrinks it in play.
        yield from pair(next(base.glob("*/" + name + ".glb")), after[:4], scale)
        if name == "mkst_tall_civic_streetlamp_7m":
            yield from pair(base / "meridian_fittings/ft01_boulevard_lamp.glb", after[:4], 1.0)
        if name == "meridian_next_olive_crown":
            yield from pair(base / "meridian_canopy/cy01_olive.glb", after[:4], scale)
    yield from pair(base / "meridian_finishes/mf01_olive.glb", kit.exchange.WEST_BED, 1.0)


def paths():
    for src in (
        "v2",
        "arcades_v1",
        "streets_v1",
        "saffron_v1",
        "concord_v1",
        "winter_garden_v1",
        "capital_quay_v1",
        "starling_post_v1",
        "tern_house_v1",
        "homes_v1",
        "shops_v1",
    ):
        report = original(src)
        for path in report.get("walk_paths", ()):
            pts = path["points"]
            for a, b in zip(pts, pts[1:] + (pts[:1] if path.get("closed") else [])):
                yield path["name"], a, b, 0.36
        for spot in (*report.get("npc_spots", ()), *report.get("player_spots", {}).values()):
            for post in (spot, *spot.get("windows", ())):
                if "point" in post:
                    yield spot.get("note", "standing"), post["point"], post["point"], 0.42
        del report
    # The true oblique return of the dropped kerb runs beyond the street
    # centre graph. This used to end under one of the shelter uprights.
    yield "collector corner", [-67.75, 274.0, 3.86393], [-64.76791, 271.4, 3.85877], 1.0


class Galleries(unittest.TestCase):
    def test_survey_before_after_and_optional_hosts(self):
        layer = plan()
        report = original("v2")
        self.assertEqual(kit.layer(report), layer)
        self.assertEqual(kit.fingerprint(layer), "491aca8527dd2b5f")
        self.assertEqual(len(layer["survey"]), 34)
        self.assertEqual(sum(bool(s["after"]) for s in layer["survey"]), 17)
        self.assertEqual(layer["civic_start"], 265)
        self.assertEqual(len(layer["instances"]), 475)
        report["instances"][13320][3] += 0.001
        with self.assertRaisesRegex(ValueError, "survey"):
            kit.layer(report)
        del report
        for name, part, anchor in (
            ("civic", "cp36_grove", (32.32, 343.28, 3.5, 0.0)),
            ("finishes", "mf01_olive", kit.exchange.CROWN_FROM),
            ("streets", "sl01_letter", kit.letter.CIVIC),
            ("streets", "mkhs_sculpted_olive_tree_planter_3m", kit.olives.LETTER_OLIVE),
        ):
            report = original(name + "_v1")
            idx = report["block_part_ids"].index(part)
            self.assertEqual(
                sum(row[0] == idx and tuple(row[2:6]) == anchor for row in report["instances"]), 1
            )
        layer["instances"][-1][3] += 0.0001
        self.assertNotEqual(kit.fingerprint(layer), "491aca8527dd2b5f")

    def test_visible_and_solid_counts(self):
        layer = plan()
        parts = importer.validate(kit.KIT)
        self.assertEqual([s["id"] for s in parts], layer["block_part_ids"])
        self.assertEqual(
            [s["id"] for s in parts if s.get("collision_triangles")], layer["block_part_ids"][:8]
        )
        self.assertEqual(len(layer["required"]), 8)
        self.assertLessEqual(sum(s["triangles"] for s in parts), 300_000)
        self.assertLessEqual(sum(s.get("collision_triangles", 0) for s in parts), 24_000)
        for n, groups, slots in ((265, 23, 187), (475, 25, 207)):
            count = Counter(r[0] for r in layer["instances"][:n])
            self.assertEqual(len(count), groups)
            self.assertEqual(sum(len(parts[i]["materials"]) for i in count), slots)
            self.assertLessEqual(sum(parts[i]["triangles"] * k for i, k in count.items()), 1_600_000)
        for r, s in zip(layer["instances"], layer["scales"], strict=True):
            self.assertEqual(len(r), 6)
            self.assertEqual(r[1], 0)
            if layer["block_part_ids"][r[0]] in importer.LEAVES:
                self.assertTrue(0.39 <= s <= 1.33)
            else:
                self.assertEqual(s, 1.0)

    def test_normals_and_half_precision_charts(self):
        for name in importer.NAMES:
            for tri, n, uv in geometry(kit.KIT / (name + ".glb")):
                a = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                areas = np.linalg.norm(a, axis=1)
                self.assertGreater(areas.min(), 1.0e-6, name)
                self.assertTrue(np.isfinite(uv).all(), name)
                self.assertTrue(np.allclose(np.linalg.norm(n, axis=2), 1.0, atol=0.001), name)
                self.assertGreater(np.sum(n * (a / areas[:, None])[:, None, :], axis=2).min(), 0.17, name)
                h = uv.astype(np.float16).astype(np.float32)
                u, v = h[:, 1] - h[:, 0], h[:, 2] - h[:, 0]
                self.assertTrue(np.all(u[:, 0] * v[:, 1] != u[:, 1] * v[:, 0]), name)

    def test_soil_rims_seats_and_grates(self):
        # Probe the same local surfaces in the actual cooked-input solids.
        for k, bed in kit.basins.BASINS:
            solid = triangles(k, True)
            for t in np.linspace(0.0, math.tau, 65):
                x, y = bed.coord(t, -0.055)
                self.assertAlmostEqual(top(solid, x, y), bed.lip(*bed.coord(t)), delta=0.009)
            for side in (-1.0, 1.0):
                x, y = bed.coord(side * math.pi / 2, 0.315)
                self.assertAlmostEqual(top(solid, x, y), 0.464, delta=0.008)
        for k, shape in (("rill", kit.ripples.SHORT), ("run", kit.ripples.LONG)):
            solid = triangles(k, True)
            for x in np.linspace(-shape.a + 0.08, shape.a - 0.08, 63):
                z = top(solid, x, -0.066)
                self.assertGreater(z, shape.surface(x, -0.066) - 0.026)
                self.assertLess(z, 0.35)
        for k, apron in kit.threshold.APRONS:
            solid = triangles(k, True)
            self.assertAlmostEqual(top(solid, 0.0, 0.0), 0.0091, delta=0.003)
            for axis, edge in ((0, apron.width * 0.5), (1, apron.depth * 0.5)):
                delta = solid[:, :, axis]
                self.assertLess(delta.min(), -edge - 0.6)
                self.assertGreater(delta.max(), edge + 0.6)
                d = np.linspace(delta.min(), delta.max(), 721)
                z = np.array([top(solid, *(v, 0.0) if axis == 0 else (0.0, v)) for v in d])
                self.assertTrue(np.isfinite(z).all())
                self.assertLess(np.max(np.abs(np.diff(z) / np.diff(d))), 0.37)
        # The exposed corner at the north signal needs at least a hand's
        # breadth of support from the original slab ending at x = -93.8.
        name, pose, _ = next(p for p in kit.threshold.positions() if p[1][1] == 412.0)
        for solid in (False, True):
            t = transform(triangles(name, solid), pose)
            self.assertGreater(t[:, :, 0].min(), -93.7)

    def test_feet_are_present_without_fine_host_trim(self):
        # Adjacent small pieces have their own visibility distances. The
        # arch and basins still need independent supports on a long approach.
        invert = np.array((1.0, 1.0, -1.0))
        posts = triangles("rain") * invert
        north, south = kit.exchange.NORTH, kit.exchange.SOUTH
        for y, level in ((1.107, 0.0), (north[1] - south[1] - 1.107, north[2] - south[2])):
            for x in (-2.37, 2.37):
                self.assertAlmostEqual(-top(posts, x, y), level - 0.0115, delta=0.002)
        for side in (-1.0, 1.0):
            self.assertAlmostEqual(-top(triangles("tray") * invert, side * 1.538, 0.0), -0.01, delta=0.002)
            self.assertAlmostEqual(-top(triangles("root") * invert, side * 0.708, 0.0), -0.0315, delta=0.002)

    def test_west_footings_clear_the_bridge_and_berth(self):
        # Mirror the plan onto the positive side for comparison with the
        # original octagonal berth and its southwest bridge aperture.
        for solid in (False, True):
            t = triangles("tide", solid)
            x = kit.quay.AXIS - t[:, :, 0]
            y = 56.0 + t[:, :, 1]
            self.assertLess(x.max(), 130.0)
            self.assertGreater(np.min(x + y - 76.0) / math.sqrt(2.0), 0.4)
            self.assertLess(y.max(), 56.65)
            self.assertLess(t[:, :, 2].max(), 1.03)
            # Lower brackets go under the deep foundation, then sweep
            # forward to meet the short vertical rim above the water.
            for u in kit.quay.PIERS:
                self.assertLess(top(t, kit.quay.AXIS - u, -5.0), -3.90)
                self.assertGreater(top(t, kit.quay.AXIS - u, -5.0), -4.20)
                self.assertGreater(top(t, kit.quay.AXIS - u, -0.15), -2.5)

    def test_landings_ships_and_all_train_chords(self):
        boxes = np.array([(t.min((0, 1)), t.max((0, 1))) for name, t in placed()])
        original_site = original("v2")
        high = original_site["high_line"]
        pads = original_site["pads"] + original("capital_quay_v1")["pads"]
        del original_site
        self.assertEqual(len(pads), 17)
        for pad in pads:
            p = np.array(pad["centre"][:2])
            delta = np.maximum(0.0, np.maximum(boxes[:, 0, :2] - p, p - boxes[:, 1, :2]))
            self.assertGreater(np.linalg.norm(delta, axis=-1).min() - 0.5 * np.linalg.norm(pad["size_m"]), 12)

        @lru_cache(maxsize=12)
        def stock(path):
            key = path.split(".SM_")[-1]
            repo = ROOT / "SourceAssets/generated/loc_kit"
            return read_triangles(next(repo.glob("*/" + key + ".glb")).read_bytes()).reshape(-1, 3)

        def radius(path):
            return np.linalg.norm(stock(path), axis=1).max()

        def vessel(track, r):
            # Any part of a rolling, pitching ship lies within the swept
            # centre box plus the farthest vertex radius and heave.
            v = np.asarray(track)[:, :3]
            lo = np.minimum(v[1:], v[:-1])
            hi = np.maximum(v[1:], v[:-1])
            for k in range(0, len(lo), 32):
                gap = np.maximum(
                    0.0, np.maximum(lo[k : k + 32, None] - boxes[:, 1], boxes[:, 0] - hi[k : k + 32, None])
                )
                self.assertGreater(np.linalg.norm(gap, axis=-1).min() - r, 25.0)

        for ship in high["harbour_traffic"]:
            vessel(ship["track"], radius(ship["mesh"]) + 0.40)
        ferry = high["scenic"]
        for path in ferry["departures"]:
            # Hermite tangents can move the centre beyond the knot box.
            # Absolute sum of the tangent basis is t(1-t), at most 1/4.
            step = np.linalg.norm(np.diff(np.array(path)[:, :3], axis=0), axis=1).max()
            vessel(path, max(radius(ferry[k]) for k in ("boat", "cabin")) + step * 0.25 + 0.44)

        units = [stock(high[k]) for k in ("coach", "cab")]
        self.assertTrue(all(t[:, 2].min() > 0.0 for t in units))
        nose = max(np.abs(t[:, 0]).max() for t in units)
        # FLine::Car uses a 10 m chord at S +/- 5, offset 2.79 m in plan,
        # 12 cm up. Both bogies and every point between are within 10 m
        # of the chord centre, even on a bend. Guard for a further 2.5 m.
        guard = 2.5
        reach = 10.0 + 2.79 + 0.12 + guard + max(radius(high[n]) for n in ("coach", "cab"))
        for line in high["lines"]:
            p = np.asarray(line["track"])[:, :3]
            lo, hi = np.minimum(p[1:], p[:-1]), np.maximum(p[1:], p[:-1])
            tangent = np.diff(p, axis=0)
            tangent /= np.linalg.norm(tangent, axis=1)[:, None]
            for low, upper in boxes:
                near = ((lo <= upper + reach) & (hi >= low - reach)).all(1)
                if not near.any():
                    continue
                # Near the east mast, bound the pitch from the bogie arc.
                # A monotonic horizontal projection also bounds the chord.
                t = tangent[near]
                projected = np.maximum(t[:, :2].min(0), -t[:, :2].max(0)).max()
                sine = 1.0 if projected <= 0 else min(1.0, np.abs(t[:, 2]).max() / projected)
                self.assertGreater(lo[near, 2].min() + 0.12 - nose * sine - upper[2], guard, line["id"])

    def test_public_approaches_and_traffic(self):
        checks = list(paths())
        a = np.array([s[1] for s in checks])
        b = np.array([s[2] for s in checks])
        foot = np.minimum(a, b) - [1.5, 1.5, -0.18]
        head = np.maximum(a, b) + [1.5, 1.5, 2.22]
        samples = np.concatenate([np.array(route["samples"]) for route in original("streets_v1")["lanes"]])
        xy, front, right, z, _, rise, fall = clearance.envelope(samples)
        centres = samples[:, :3]
        self.assertGreater(len(checks), 22000)
        self.assertGreater(len(samples), 11000)
        lower = centres - [3.5, 3.5, 0.14]
        upper = centres + [3.5, 3.5, 3.68]
        for name, t in placed():
            lo = t.min(1)
            hi = t.max(1)
            bounds = lo.min(0), hi.max(0)
            for i in np.where(((head >= bounds[0]) & (foot <= bounds[1])).all(1))[0]:
                near = t[((hi > foot[i]) & (lo < head[i])).all(1)]
                if not len(near):
                    continue
                note, p, q, r = checks[i]
                direction = b[i] - a[i]
                d = np.linalg.norm(direction[:2])
                c, s = direction[:2] / d if d > 0.01 else (1.0, 0.0)
                frame = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
                if d > 0.01:
                    frame[:, 2] -= frame[:, 0] * (direction[2] / d)
                local = (near - (a[i] + b[i]) * 0.5) @ frame
                low = np.array([-0.5 * d - r, -r, 0.225])
                high = np.array([0.5 * d + r, r, 2.08])
                self.assertFalse(intersects(local, low, high), (note, name, p, q))
            # The truck envelope follows the sweep of the wheel contact plane.
            for i in np.where(((upper >= bounds[0]) & (lower <= bounds[1])).all(1))[0]:
                near = t[((hi > lower[i]) & (lo < upper[i])).all(1)]
                if not len(near):
                    continue
                delta = near[:, :, :2] - xy[i]
                x, y = delta @ front[i], delta @ right[i]
                layer = np.stack((x, y, near[:, :, 2] - z[i] - x * rise[i] - y * fall[i]), axis=2)
                self.assertFalse(
                    intersects(
                        layer,
                        np.array([-2.74, -1.41, 0.205]),
                        np.array([2.74, 1.41, clearance.p.HEIGHT + 0.04]),
                    ),
                    (name, centres[i]),
                )
