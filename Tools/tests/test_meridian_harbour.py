"""Check the optional harbour against the shipped Meridian NEXT shore and traffic."""

from __future__ import annotations

from collections import Counter
import json
import math
from pathlib import Path
import unittest

import numpy as np

from ..sites.city_gen_v2.coastal_service import PLAN_RADIUS_M, tide
from ..sites.city_gen_v2.harbour import kit, layout
from ..sites.city_gen_v2.walkin_survey import ROOT, read_triangles
from ..unreal import import_meridian_harbour as importer
from .source_models import needs_models


def read_layer():
    return json.loads(kit.LAYER.read_bytes())


def world(tri, at):
    yaw = math.radians(at[-1])
    c, s = math.cos(yaw), math.sin(yaw)
    return tri @ np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]]) + at[:3]


def footprint(path, pose):
    v = world(read_triangles(path.read_bytes()), pose)
    return np.array([v.min((0, 1)), v.max((0, 1))])


def swept_gap(boxes, track, radius):
    # Enclose the whole animated segment, including the corners of the
    # rotating hull and cabin. A midpoint test alone misses turns.
    x = np.asarray(track)[:, :3]
    centre = (x[1:] + x[:-1]) * 0.5
    segment = 0.5 * np.linalg.norm(x[1:] - x[:-1], axis=1)
    p = centre[:, None]
    gap = np.maximum(0.0, np.maximum(p - boxes[None, :, 1], boxes[None, :, 0] - p))
    return float((np.linalg.norm(gap, axis=2) - radius - segment[:, None]).min())


def cast(t, origin, direction):
    a = t[:, 0]
    u, v = t[:, 1] - a, t[:, 2] - a
    h = np.cross(direction, v)
    det = (u * h).sum(1)
    d = origin - a
    s = np.abs(det) > 1.0e-11
    f = np.divide(1.0, det, out=np.zeros_like(det), where=s)
    q = np.cross(d, u)
    first = f * (d * h).sum(1)
    second = f * (q * direction).sum(1)
    ray = f * (q * v).sum(1)
    hit = s & (first >= -1.0e-7) & (second >= -1.0e-7) & (first + second <= 1.0 + 1.0e-7) & (ray > 0)
    return float(np.min(ray[hit], initial=np.inf))


class Harbour(unittest.TestCase):
    def test_exact_authored_hosts_and_placements(self):
        report = json.loads(layout.BASE.read_bytes())
        for tile, x in ((14, -450.0), (17, 450.0)):
            host = report["instances"][tile]
            self.assertEqual(host[2:], [x, 450.0, 0.0, 0.0])
            self.assertEqual(report["block_part_ids"][host[0]], f"meridian_next_chunk_{tile}")
        service = report["high_line"]
        del report
        added = read_layer()
        self.assertEqual(set(added), {"schema", "blocks", "required", "block_part_ids", "lights", "instances", "lanes"})
        names = added["block_part_ids"]
        self.assertEqual(names[:14], ["hp38_" + k for k in kit.MODULES])
        self.assertEqual(names[14:], ["cp36_plant_iris", "cp36_plant_rush", "cp36_plant_cascade"])
        self.assertEqual(added["required"], [f"{kit.FOLDER}/SM_{k}_c" for k in names[:14]])
        self.assertEqual([p.split(".SM_")[-1] for p in added["blocks"]], names)
        rows = added["instances"]
        self.assertEqual(len(rows), 48)
        self.assertEqual(sum(r[0] < 14 for r in rows), 25)
        self.assertTrue(all(len(r) == 6 and r[1] == 0 for r in rows))
        expected = 0x4068630440FBD122
        self.assertEqual(kit.fingerprint(rows, added["lights"]), expected)
        changed = [[*r] for r in rows]
        changed[5][2] += 0.01
        self.assertNotEqual(kit.fingerprint(changed, added["lights"]), expected)
        # The lanes may rise and fall with the curve of a larger world, but a
        # boat must not come nearer to the pieces.
        source = (Path(__file__).resolve().parents[2] / "Source/SpaceGame/Private/SpaceMeridianHarbour.h").read_text()
        self.assertIn(f"SideM = {kit.SIDE:.2f}".replace("0.", "."), source)
        self.assertIn(f"HeightM = {kit.HEIGHT:.1f}".replace("0.", "."), source)
        self.assertIn(f"0x{expected:016x}ULL", source)
        side, height = kit.drift(service, added["lanes"])
        self.assertLessEqual(side, kit.SIDE)
        self.assertLessEqual(height, kit.HEIGHT)
        service["scenic"]["departures"][1][104][1] += 0.1
        self.assertGreater(kit.drift(service, added["lanes"])[0], kit.SIDE)

    @needs_models("loc_kit/meridian_harbour")
    def test_only_paired_shapes_and_real_scanned_surfaces(self):
        parts = importer.validate(kit.KIT)
        self.assertEqual(len(parts), 14)
        self.assertEqual(sum(len(s["materials"]) for s in parts), 127)
        self.assertLessEqual(sum(s["triangles"] for s in parts), 230_000)
        refs = Counter(r[0] for r in read_layer()["instances"])
        self.assertLessEqual(sum(refs[i] * s["triangles"] for i, s in enumerate(parts)), 250_000)
        self.assertLessEqual(sum(s["collision_triangles"] for s in parts), 44_000)
        for i, p in enumerate(parts):
            self.assertEqual(p["id"], read_layer()["block_part_ids"][i])
            self.assertTrue(all(name.startswith(("MI_PBR_", "MI_Emissive_")) for name in p["materials"]))
            self.assertGreater(refs[i], 0)

    @needs_models("loc_kit/meridian_harbour")
    def test_sailing_rail_and_pad_clearance(self):
        repo = ROOT / "SourceAssets/generated/loc_kit"
        d = read_layer()
        shapes = []
        for row in d["instances"]:
            name = d["block_part_ids"][row[0]]
            if name.startswith("cp36_"):
                shapes.append(footprint(repo / "meridian_civic" / (name + ".glb"), row[2:]))
            else:
                for suffix in (".glb", "_c.glb"):
                    shapes.append(footprint(kit.KIT / (name + suffix), row[2:]))
        bounds = np.array(shapes)
        report = json.loads(layout.BASE.read_bytes())
        pads = report["pads"]
        high = report["high_line"]
        del report
        pads += json.loads((layout.BASE.parent / "meridian_next_capital_quay_v1.json").read_bytes())["pads"]
        self.assertEqual(len(pads), 17)
        for pad in pads:
            xy = pad["centre"][:2]
            radius = 0.5 * np.linalg.norm(pad["size_m"])
            gap = np.maximum(0.0, np.maximum(xy - bounds[:, 1, :2], bounds[:, 0, :2] - xy))
            self.assertGreater(np.linalg.norm(gap, axis=1).min() - radius, 7.5, pad["name"])

        def size(path):
            key = path.split(".SM_")[-1]
            folder = "public_places" if key.startswith("pp01_") else "meridian_next_chunks_kit"
            vertices = read_triangles((repo / folder / (key + ".glb")).read_bytes())
            return np.linalg.norm(vertices, axis=2).max()

        for vessel in high["harbour_traffic"]:
            self.assertGreater(swept_gap(bounds, vessel["track"], size(vessel["mesh"]) + 0.4), 30.0)
        boat = high["scenic"]
        radius = max(size(boat[tag]) for tag in ("boat", "cabin")) + 0.44
        for course in boat["departures"]:
            self.assertGreater(swept_gap(bounds, course, radius), 48.0)
        for line in high["lines"]:
            self.assertGreater(swept_gap(bounds, line["track"], 7.2), 5.0)

    @needs_models("loc_kit/meridian_harbour")
    def test_permanent_landing_and_original_floor(self):
        b = read_layer()
        pose = b["instances"][0][2:]
        self.assertEqual(b["instances"][1][2:], pose)
        run, rise, n = kit.landing.dims()
        self.assertEqual(n, 16)
        # Original 4.4 m steps and landing. Keep the handrails outside
        # them. No interior surrogate floor, obstacle, or low canopy.
        surf = read_triangles((kit.KIT / "hp38_steps.glb").read_bytes()).astype("f8")
        for key in ("steps", "wing"):
            t = read_triangles((kit.KIT / f"hp38_{key}_c.glb").read_bytes())
            x, y, z = np.moveaxis(t, 2, 0)
            for mid in np.linspace(-14.23, -0.222, 180):
                h = max(0.0, 1.0 + mid / run) * rise
                overlap = (x.min(1) < 2.19) & (x.max(1) > -2.19) & (y.min(1) <= mid) & (y.max(1) >= mid)
                blocked = (z.min(1) <= h + 2.21) & (z.max(1) >= h + 0.055)
                self.assertFalse((overlap & blocked).any(), (key, mid))
        # Measure the actual new wearing surface, including the end treads
        # where we have retained the original tactile strip.
        for i in range(n):
            level = rise * (i + 0.5) / n
            y = -run + run * i / n + 0.064
            t = surf[(surf[:, :, 1].min(1) <= y) & (surf[:, :, 1].max(1) >= y)]
            for x in (-2.074, -1.32, 0.0, 1.29, 2.074):
                cap = 0.2 - cast(t, np.array([x, y, level + 0.2]), np.array([0.0, 0.0, -1.0]))
                self.assertGreater(cap, 0.005)
                self.assertLess(cap, 0.0151)

    @needs_models("loc_kit/meridian_harbour")
    def test_opposite_diaphragm_stops_before_bridge_and_berth(self):
        # Coordinates are relative to the original octagon. The first
        # quadrant cut at x+y=76 and the bridge opening are invariant.
        for ext in ("", "_c"):
            t = read_triangles((kit.KIT / f"hp38_braces{ext}.glb").read_bytes()) + [87.0, 56.0, 0.0]
            self.assertGreater(np.min(t[:, :, 0] + t[:, :, 1] - 76.0) / math.sqrt(2.0), 0.61)
            self.assertLess(t[:, :, 0].max(), 131.5)
            self.assertLess(t[:, :, 2].max(), 0.973)
            for x in kit.diaphragm.PILES:
                # Bearing rises above the bottom of the old deep foundation
                # raft, so its face must also project beyond that raft.
                for height in (-4.125, -3.528):
                    d = cast(t, np.array([x, 57.0, height]), np.array([0.0, -1.0, 0.0]))
                    self.assertLess(d, 57.0 - 54.56)

    @needs_models("loc_kit/meridian_harbour")
    def test_short_lights_hit_open_air_from_their_visible_fittings(self):
        layer = read_layer()
        self.assertEqual(layer["lights"], list(kit.lamps.installed()))
        self.assertEqual(len(layer["lights"]), 9)
        for (tag, *_), fixture in zip(kit.lamps.fittings(), layer["lights"], strict=True):
            (panel,) = fixture["panels"]
            self.assertEqual(panel["point"], fixture["point"])
            self.assertFalse(panel["shadow"])
            self.assertLessEqual(panel["reach_m"], 10.3)
            self.assertLessEqual(fixture["source_radius_m"], 0.55)
            x, u, w = (np.array(panel[k]) for k in ("point", "axis", "aim"))
            self.assertAlmostEqual(u @ w, 0.0, places=6)
            self.assertAlmostEqual(w @ w, 1.0, places=6)
            self.assertAlmostEqual(u @ u, 1.0, places=6)
            # The long canal is one object with several internal frames.
            # Use the installed GLB transform, not the individual lamp frame.
            index = layer["block_part_ids"].index(f"hp38_{tag}")
            poses = [r[2:] for r in layer["instances"] if r[0] == index]
            pose = min(poses, key=lambda p: math.dist(x, p[:3]))
            t = world(read_triangles((kit.KIT / f"hp38_{tag}.glb").read_bytes()), pose)
            # Restrict to nearby hardware, then probe nine points rather
            # than only the centre. The rim must not clip the emitter.
            keep = np.all((t.max(1) > x - 2.25) & (t.min(1) < x + 2.25), axis=1)
            t = t[keep]
            self.assertLess(np.min(np.linalg.norm(t.mean(1) - x, axis=1)), 0.32)
            for a in (-0.48, 0.0, 0.48):
                for b in (-0.48, 0.0, 0.48):
                    q = x + a * u * panel["width_m"] + b * np.cross(u, w) * panel["height_m"]
                    self.assertGreater(cast(t, q, w), 1.5, tag)


@needs_models("loc_kit/meridian_harbour")
class HarbourBuild(unittest.TestCase):
    def test_repeatable_geometry_and_metric_uvs(self):
        # The same export and half-float UV checks as the existing viaduct.
        from .test_meridian_viaduct import Export, area, triangles

        files = Export()
        built, installed = kit.layer(), read_layer()
        # The installed lanes are those of the planned sea. Since then only the sea's curve may have changed.
        # The ferry's two recorded trips (the last lanes) kept their planned height: at most 7 cm under today's sea.
        lanes = list(zip(built.pop("lanes"), installed.pop("lanes"), strict=True))
        self.assertEqual(len(lanes), 8)
        for new, old in lanes[6:]:
            self.assertEqual(new, old)
            self.assertLess(max(tide(*p[:2]) - tide(*p[:2], PLAN_RADIUS_M) for p in new), 0.07)
        for new, old in lanes[:6]:
            self.assertEqual([p[:2] for p in new], [p[:2] for p in old])
            for p, q in zip(new, old):
                rise = tide(*p[:2]) - tide(*p[:2], PLAN_RADIUS_M)
                self.assertLess(abs(p[2] - q[2] - rise), 0.0106)  # both are written to the centimetre
        self.assertEqual(built, installed)
        parts = kit.compile_kit(files)
        self.assertEqual(importer.validate(files), parts)
        for name, blob in files.data.items():
            self.assertEqual(blob, (kit.KIT / name).read_bytes(), name)
            if not name.endswith(".glb") or name.endswith("_c.glb"):
                continue
            for t, n, uv in triangles(blob):
                g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                scale = np.linalg.norm(g, axis=1)
                self.assertTrue(np.isfinite(scale).all() and np.all(scale > 1.0e-6))
                self.assertGreater(np.min((g[:, None] * n).sum(2) / scale[:, None]), 0.995)
                density = np.abs(area(uv)) * 16.0 / scale
                self.assertGreater(density.min(), 0.57)
                self.assertLess(density.max(), 1.01)
                for v in (0.0, 1.0):
                    chart = uv - np.float32([0.0, v])
                    self.assertGreater(np.min(area(chart) * area(chart.astype("f2").astype("f4"))), 0.0)
