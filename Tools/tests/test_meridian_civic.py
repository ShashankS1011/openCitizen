"""Physical and visual sweeps of the alternate court, including the original Capitol."""

from __future__ import annotations

from collections import Counter
import json
import math
import re
import unittest

import numpy as np

from ..sites.city_gen_v2.civic import kit
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..sites.city_gen_v2.concord import survey
from ..unreal import import_meridian_civic as importer
from ..world.orbital_decks.clearance import Profile, Rise, intersects
from ..world.orbital_decks.deck_survey import _world
from .test_meridian_fittings import Directory

ROOT = kit.ROOT
PLACES = ROOT / "Content/Places"
PRIVATE = ROOT / "Source/SpaceGame/Private"
ORIGIN = np.array(kit.CAPITOL[:3])
HOST = "mer_concord_capitol_140m"
ZERO = (0.0, 0.0, 0.0)


def base_mesh(path, row):
    return _world(read_triangles(path.read_bytes()), [*row[:2], *list(row[2:5] - ORIGIN), *row[5:]])


def paths():
    """Both prior public flights, both replacement approaches, deck and dais."""

    def legs(name, pts):
        for i, (u, v) in enumerate(zip(pts, pts[1:])):
            yield Rise(f"{name}_{i}", u, v, 1.07, 0.0, 0.0)

    for x, end in ((0.0, 2.212), (43.08, 2.02)):
        yield Rise(f"waterfront_{x}", (x, -63.75, 0.182), (x, -55.76, end), 1.068, 2.912, 5.232)
    yield from legs(
        "pool", [(0.0, -50.58, 2.19), (11.601, -48.0, 2.19), (11.601, -25.258, 2.19), (0.0, -25.258, 2.19)]
    )
    yield Rise("plaza", (0.0, -23.67, 2.19), (0.0, -16.64, 4.051), 1.1, 1.65, 2.12)
    yield Rise("approach", (0.0, -14.424, 4.046), (0.0, -7.43, 6.185), 1.1, 0.53, 2.272)
    yield from legs("portal", [(0.0, -5.43, 6.174), (0.0, 7.7, 6.14), (0.0, 19.096, 6.30)])
    yield Rise("dais", (0.0, 19.096, 6.299), (0.0, 22.42, 7.643), 1.1, 1.196, 1.664)
    yield Rise("west_street", (-75.94, -36.2, 0.141), (-68.616, -36.2, 2.036), 1.1, 2.397, 0.862)
    yield from legs(
        "west_walk",
        [(-68.266, -36.2, 2.0), (-68.266, 21.551, 2.0), (-69.946, 21.551, 2.02), (-69.946, 29.3, 2.027)],
    )
    yield Rise("loggia_low", (-69.308, 29.3, 2.026), (-64.762, 29.3, 4.051), 1.12, 0.753, 0.96)
    yield Rise("loggia_high", (-63.773, 29.3, 4.0), (-58.667, 29.3, 6.033), 1.1, 0.44, 1.382)
    yield from legs(
        "arcade",
        [
            (-57.387, 29.3, 6.061),
            (-56.372, 32.32, 6.14),
            (-46.79, 33.825, 6.14),
            (-39.524, 34.819, 6.14),
            (-28.046, 34.819, 6.14),
            (-23.61, 39.261, 6.14),
        ],
    )


class Scene:
    def __init__(self, blobs, base, solid):
        self.data = []
        self.solid = solid
        self.new = {}

        def crop(pid, t):
            a, b = t.min(1), t.max(1)
            ok = np.all((b >= (-82.0, -77.0, -0.39)) & (a <= (79.0, 46.0, 10.94)), axis=1)
            if ok.any():
                self.data.append((pid, a[ok], b[ok], t[ok]))

        crop(HOST, read_triangles(survey.CAPITOL.read_bytes()))
        suffix = "_c.glb" if solid else ".glb"
        self.deck = KIT = kit.KIT.parent
        for i, pid, folder in (
            (14, "meridian_next_chunk_14", "meridian_next_chunks_kit"),
            (17, "th01_pier", "tern_house"),
        ):
            crop(pid, base_mesh(KIT / folder / (pid + suffix), base["instances"][i]))
        for key in kit.MODULES:
            t = read_triangles(blobs[kit.id_for(key) + suffix])
            self.new[key] = t
            crop(key, t)
        if not solid:
            plan = kit.layer()
            for r, scale in zip(plan["instances"], plan["scales"]):
                pid = plan["block_part_ids"][r[0]]
                if not pid.startswith("cp36_plant_"):
                    continue
                t = read_triangles(blobs[pid + ".glb"])
                crop(pid, _world(t, [*r[:2], *list(r[2:5] - ORIGIN), r[5], 0.0, 0.0, scale]))

    def query(self, site, low, high, solid):
        assert solid == self.solid
        for i, (_, a, b, t) in enumerate(self.data):
            if np.any(b.max(0) < low) or np.any(a.min(0) > high):
                continue
            mask = np.all((a <= high) & (b >= low), axis=1)
            if mask.any():
                yield i, t[mask]


def sweep(scene, verbose=False):
    report = []
    for r in paths():
        profile = Profile(scene, None, r, scene.solid)
        for lateral in (-0.476, 0.0, 0.476):
            samples = profile.sample(lateral, 0.062)
            diff = np.r_[0.0, np.abs(np.diff(samples[:, 3]))]
            err = np.abs(samples[:, 3] - samples[:, 2])
            head = samples[:, 4] - samples[:, 3]
            miss = (diff > 0.275) | (head < 2.09) | (err > 0.27)
            if np.any(miss):
                reason = samples[miss][:2]
                text = f"{r.name}: offset {lateral}, solid={scene.solid}: {reason}"
                if not verbose:
                    raise AssertionError(text)
                print(text)
            report.append(
                (r.name, lateral, len(samples), float(diff.max()), float(min(3.0, head.min())), float(err.max()))
            )
    return report


def normals_and_uv(blob):
    def signed(t):
        a = t[:, 1] - t[:, 0]
        b = t[:, 2] - t[:, 0]
        return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]

    end = 20 + int.from_bytes(blob[12:16], "little")
    glb = json.loads(blob[20:end])

    def read(i, n, dtype="<f4"):
        acc = glb["accessors"][i]
        v = glb["bufferViews"][acc["bufferView"]]
        off = end + 8 + v.get("byteOffset", 0) + acc.get("byteOffset", 0)
        return np.frombuffer(blob, dtype, count=acc["count"] * n, offset=off).reshape(-1, n)

    for p in glb["meshes"][0]["primitives"]:
        attrs = p["attributes"]
        assert {"POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"} <= set(attrs)
        i = read(p["indices"], 1, "<u4").reshape(-1, 3)
        t = read(attrs["POSITION"], 3)[i]
        n = read(attrs["NORMAL"], 3)[i]
        uv = read(attrs["TEXCOORD_0"], 2)[i]
        face = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        face /= np.linalg.norm(face, axis=1)[:, None]
        assert np.isfinite(uv).all() and np.isfinite(t).all()
        assert np.max(np.abs(np.linalg.norm(n, axis=2) - 1.0)) < 0.0001
        leaf = glb["materials"][p["material"]]["name"] == importer.LEAF
        assert np.min(np.sum(face[:, None] * n, axis=2)) > (0.45 if leaf else 0.999)
        for v in (0.0, 1.0):
            a = uv - np.float32([0.0, v])
            assert (signed(a) * signed(a.astype("<f2").astype("<f4")) > 0.0).all()


def top(triangles, seats):
    """Inspect the uppermost bearing at each root, including across the flowing lip."""
    t = triangles.astype("f8")
    u, v = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    d = np.cross(u, v)[:, 2]
    keep = d > 1.0e-7
    t, u, v, d = t[keep, 0], u[keep], v[keep], d[keep]
    for points in np.array_split(seats, math.ceil(len(seats) / 16)):
        x, y, z = points.T
        dx = x[:, None] - t[:, 0]
        dy = y[:, None] - t[:, 1]
        b = (dx * v[:, 1] - dy * v[:, 0]) / d
        c = (dy * u[:, 0] - dx * u[:, 1]) / d
        h = t[:, 2] + b * u[:, 2] + c * v[:, 2]
        use = (b > -0.00001) & (c > -0.00001) & ((b + c) < 1.00001) & (h < z[:, None] + 0.421)
        yield np.max(np.where(use, h, -1000.0), axis=1) - z


class CivicCourt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = Directory()
        cls.parts = kit.compile_kit(cls.output)
        cls.blobs = cls.output.data
        cls.base = json.loads((PLACES / "meridian_next_v2.json").read_text())
        cls.layer = kit.layer()

    def test_contract(self):
        self.assertEqual(importer.validate(self.output), self.parts)
        self.assertLess(sum(p["triangles"] for p in self.parts), 275000)
        self.assertLess(sum(p.get("collision_triangles", 0) for p in self.parts), 40000)
        self.assertLess(sum(map(len, self.blobs.values())), 28 * 1024**2)
        self.assertEqual(self.layer, json.loads(kit.LAYER.read_text()))
        self.assertEqual(set(p["id"] for p in self.parts), set(self.layer["block_part_ids"][:-1]))
        self.assertEqual([f"{kit.FOLDER}/SM_{kit.id_for(k)}_c" for k in kit.MODULES], self.layer["required"])
        self.assertEqual(
            self.layer["blocks"][-1], self.base["blocks"][self.base["block_part_ids"].index(kit.SHADE)]
        )
        for p in self.parts:
            normals_and_uv(self.blobs[p["id"] + ".glb"])
            if p["id"] in importer.STRUCTURE:
                t = read_triangles(self.blobs[p["id"] + "_c.glb"])
                self.assertTrue(
                    (np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1.0e-6).all()
                )
            else:
                self.assertNotIn(p["id"] + "_c.glb", self.blobs)
        key = kit.id_for("flight") + "_c.glb"
        copy = Directory(dict(self.blobs))
        copy.data[key] = copy.data[key][:-1] + bytes([copy.data[key][-1] ^ 1])
        with self.assertRaises(ValueError):
            importer.validate(copy)

    def test_all_or_nothing(self):
        ids = self.base["block_part_ids"]
        self.assertEqual([r for r in self.base["instances"] if ids[r[0]] == HOST], [[33, 0, *kit.CAPITOL]])
        self.assertEqual(self.base["blocks"][33], f"/Game/Art/Modular/arden_meridian/SM_{HOST}.SM_{HOST}")
        street = (PRIVATE / "SpaceStreetPlan.cpp").read_text()
        self.assertIn('if (UseKit(TEXT("MeridianCivic")))', street)
        self.assertIn("bDistricts = SpaceMeridianQuarters::FullDistricts()", street)
        self.assertIn('!FParse::Param(Args, TEXT("PriorMeridianSkyline"))', street)
        self.assertIn("return bDistricts || FParse::Param(Args, Flag)", street)
        self.assertIn('CapitolSeat(Report, TEXT("cp36_")', street)
        self.assertIn('CapitolSeat(Report, TEXT("rv01_")', street)
        pose = re.search(r"CapitolPose\[\] = \{(.*?)\}", street).group(1)
        self.assertEqual(tuple(map(float, pose.split(","))), kit.CAPITOL)
        gate = (PRIVATE / "SpaceMeridianCivic.h").read_text()
        order = re.findall(r'TEXT\("([a-z_\d]+)"\)', gate.split("Kinds[]")[1].split("};")[0])
        self.assertEqual(order, self.layer["block_part_ids"])
        self.assertIn("Rows->Num() != " + str(len(self.layer["instances"])), gate)
        self.assertLess(gate.index("!Resolve("), gate.index("Report->SetArrayField"))
        self.assertEqual(len(self.layer["scales"]), len(self.layer["instances"]))
        counts = Counter()
        for row, k in zip(self.layer["instances"], self.layer["scales"]):
            pid = order[row[0]]
            counts[pid] += 1
            self.assertEqual(len(row), 6)
            self.assertEqual(row[1], 0)
            if pid in importer.STRUCTURE:
                self.assertEqual(row[2:], list(kit.CAPITOL))
                self.assertEqual(k, 1.0)
            else:
                x, y, z = np.subtract(row[2:5], ORIGIN)
                self.assertTrue(
                    16.0 <= abs(x) <= 65.0 and -49.0 <= y <= 42.0 and 4.0 <= z <= 7.0 and 0.7 <= k <= 1.62
                )
        self.assertTrue(all(counts[n] == 1 for n in importer.STRUCTURE))
        self.assertEqual(counts[kit.SHADE], 14)
        self.assertTrue(all(counts[n] >= 15 for n in importer.PLANTS))
        collision = (
            (PRIVATE / "SpaceSite.cpp")
            .read_text()
            .split('WorkingStreets && BlockNameStr.StartsWith(TEXT("/Game/Art/Modular/MeridianCivic/')[1]
            .split("Shapes->RegisterComponent()")[0]
        )
        self.assertEqual(set(re.findall(r'\.SM_(cp36_[a-z_]+)"', collision)), importer.PLANTS)
        self.assertIn("Shapes->SetCollisionEnabled(ECollisionEnabled::NoCollision)", collision)

    def test_stair_runs_and_both_landings(self):
        physical, visible = (Scene(self.blobs, self.base, solid) for solid in (True, False))
        for scene in (physical, visible):
            rows = sweep(scene)
            self.assertGreater(sum(r[2] for r in rows), 12000)
            self.assertLess(max(r[3] for r in rows), 0.199)
            self.assertGreater(min(r[4] for r in rows), 2.095)
        # Proof against a plausible failure: no visual-only shortcut if the
        # flight proxy is missing but the original occupied shell still loads.
        physical.data = [r for r in physical.data if r[0] != "flight"]
        with self.assertRaises(AssertionError):
            sweep(physical)

    def test_foliage_is_seated(self):
        grove = read_triangles(self.blobs["cp36_grove.glb"])
        starts = {}
        for name in kit.horticulture.SPECIES:
            p = kit.model(name)
            roots = p.pos[::15]
            starts[kit.id_for(name)] = roots[roots[:, 2] < 0.0]
            if name == "cascade":
                # Every long branch begins at the clipped end of a bronze lip.
                starts[kit.id_for(name)] = read_triangles(self.blobs[kit.id_for(name) + ".glb"]).reshape(-1, 3)
                xy = starts[kit.id_for(name)]
                starts[kit.id_for(name)] = np.unique(xy[(xy[:, 0] < -0.166) & (xy[:, 2] < -0.207)], axis=0)
        starts[kit.SHADE] = np.array([[0.0, 0.0, -0.10]])
        sites = []
        for row, k in zip(self.layer["instances"], self.layer["scales"]):
            pid = self.layer["block_part_ids"][row[0]]
            if pid in starts:
                self.assertTrue(len(starts[pid]))
                sites.append(
                    _world(
                        np.asarray(starts[pid], np.float32)[None],
                        [*row[:2], *list(row[2:5] - ORIGIN), row[5], 0.0, 0.0, k],
                    )[0]
                )
        seats = np.concatenate(sites)
        self.assertGreater(len(seats), 10000)
        gaps = np.concatenate(list(top(grove, seats)))
        self.assertGreater(float(gaps.min()), 0.0)
        self.assertLess(float(gaps.max()), 0.421)

    def test_clearance_of_authored_markers_and_walks(self):
        both = [Scene(self.blobs, self.base, physical) for physical in (False, True)]
        samples = []

        def reserve(a, b):
            p = np.subtract(a, ORIGIN)
            q = np.subtract(b, ORIGIN)
            if np.any(np.minimum(p, q) > (78.0, 46.0, 10.1)) or np.any(np.maximum(p, q) < (-78.0, -75.0, -0.14)):
                return
            samples.append((np.minimum(p, q) + [-0.435, -0.435, 0.043], np.maximum(p, q) + [0.435, 0.435, 2.219]))

        for file in PLACES.glob("meridian_next_*.json"):
            d = json.loads(file.read_text())
            for r in d.get("walk_paths", ()):
                pts = r["points"]
                if r.get("closed"):
                    pts = pts + [pts[0]]
                for a, b in zip(pts, pts[1:]):
                    reserve(a, b)
            for a in [*d.get("player_spots", {}).values(), *d.get("npc_spots", ())]:
                for post in [a, *a.get("windows", ())]:
                    if "point" in post:
                        reserve(post["point"], post["point"])
        self.assertGreater(len(samples), 80)
        for scene in both:
            for lo, hi in samples:
                for index, t in scene.query(None, lo, hi, scene.solid):
                    if index >= 3:
                        self.assertFalse(intersects(t, lo, hi), f"{scene.data[index][0]} at {lo.tolist()}")


if __name__ == "__main__":
    unittest.main()
