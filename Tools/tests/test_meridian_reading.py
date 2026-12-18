"""Checks on the actual published study, chair poses, illumination and street data."""
from __future__ import annotations

from itertools import product
import json
import math
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.sites.city_gen_v2.conservation import detail
from Tools.sites.city_gen_v2.guesthouse.layout import at
from Tools.sites.city_gen_v2.reading import packet
from Tools.sites.city_gen_v2.streets import clearance, plan, survey, terraces
from Tools.sites.city_gen_v2.studyhall import chairs, publish as kit
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal import import_meridian_reading as importer
from Tools.world.orbital_decks import clearance as cc


def _faces(directory, pid):
    return read_triangles((directory/(pid+".glb")).read_bytes())


def _attributes(path):
    """Read the final corner streams, independent of the modelling code."""
    src = path.read_bytes()
    end = 20 + struct.unpack_from("<I", src, 12)[0]
    doc = json.loads(src[20:end])

    def take(index):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        data_type = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[acc["componentType"]]
        width = {"VEC2": 2, "VEC3": 3, "SCALAR": 1}[acc["type"]]
        return np.frombuffer(src, dtype=data_type, count=width*acc["count"],
                             offset=end+8+view.get("byteOffset", 0)+acc.get("byteOffset", 0)).reshape((-1, width))

    for prim in doc["meshes"][0]["primitives"]:
        idx = take(prim["indices"]).reshape(-1, 3)
        yield [take(prim["attributes"][key])[idx] for key in ("POSITION", "NORMAL", "TEXCOORD_0")]


def _incident(lamp, site_point, normal):
    """Unshadowed diffuse panel estimate in colour-weighted lux.

    Integrate a rectangular aperture with cosine weighting and finite reach.
    This isolates output and aim. It makes no assumptions about exposure,
    GI, sunlight, glass transmission or the final rendered face luminance.
    """
    panel, = lamp["panels"]
    centre = np.asarray(panel["point"]) - plan.LIBRARY[:3]
    axis, aim = map(np.asarray, (panel["axis"], panel["aim"]))
    side = np.cross(aim, axis)
    facing = normal / np.linalg.norm(normal)
    dx, dy = np.meshgrid((np.arange(24)+.5)/24-.5, (np.arange(4)+.5)/4-.5)
    hit = centre + dx[..., None]*axis*panel["width_m"] + dy[..., None]*side*panel["height_m"]
    distance = np.linalg.norm(hit-site_point, axis=-1)
    toward = (hit-site_point) / distance[..., None]
    light = np.maximum(toward @ facing, 0.) * np.maximum(toward @ -aim, 0.) / distance**2
    fade = max(0., 1.-(math.dist(centre, site_point) / panel["reach_m"])**4)**2
    return fade * light.mean() * panel["lumens"] * np.dot(lamp["colour"], (.2126, .7152, .0722)) / math.pi


def reading_kit(owner):
    directory, places = kit.KIT, kit.PLACES
    if not directory.exists() and not places.exists():
        temp = tempfile.TemporaryDirectory()
        owner.addClassCleanup(temp.cleanup)
        directory = Path(temp.name)/"kit"
        places = directory.parent/places.name
        kit.compile_kit(directory, places)
    return directory, json.loads(places.read_text()), importer.validate(directory)


class PublishedStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root, cls.layer, cls.parts = reading_kit(cls)
        cls.host = json.loads(plan.OUT.read_text())
        cls.art = {pid: _faces(cls.root, pid) for pid in kit.IDS}
        cls.joined = np.concatenate(list(cls.art.values()))

    def test_additive_layer_only(self):
        self.assertEqual(self.layer, json.loads(json.dumps(kit.layer(), allow_nan=False)))
        self.assertEqual(set(self.layer), {"schema", "site", "required", "blocks", "block_part_ids", "instances", "lights"})
        self.assertEqual(tuple(self.layer["block_part_ids"]), importer.IDS)
        self.assertEqual(self.layer["instances"], [[k, 0, *plan.LIBRARY] for k in range(6)])
        self.assertEqual(len(self.parts), 6)
        self.assertLessEqual(len(self.joined), 85_000)
        self.assertFalse(any(self.root.glob("*_c.glb")))
        self.assertLessEqual(sum(len(p["materials"]) for p in self.parts), 90)
        for i, pid in enumerate(kit.IDS):
            package = importer.FOLDER+"/SM_"+pid
            self.assertEqual(self.layer["required"][i], package)
            self.assertEqual(self.layer["blocks"][i], package+".SM_"+pid)
        # A single missing material must fail preflight before any mesh is saved.
        names = importer.originals(self.parts)
        importer.validate(self.root, names)
        with self.assertRaisesRegex(ValueError, "material|Material"):
            importer.validate(self.root, (names-{"MI_PBR_VelvetNavy"}) | set(importer.WEAVES))
        with self.assertRaisesRegex(ValueError, "material|Material"):
            importer.validate(self.root, names-{"MI_Emissive_WarmLantern"})

    def test_five_fitted_weaves_preserve_colour_and_texture_references(self):
        # Minimal material API. In 5.8 the return values of the parameter
        # setters do not indicate success. Check the actual child instance.
        class Material:
            def __init__(self, path, parent=None):
                self.path = path
                self.parent = parent
                self.values = {}
                self.tags = {}

            def get_path_name(self):
                return self.path+"."+self.path.rsplit("/", 1)[-1]

            def get_editor_property(self, key):
                return getattr(self, key)

            def lookup(self, key):
                return self.values[key] if key in self.values else self.parent.lookup(key)

        def colour(r, g, b, a=1.):
            return SimpleNamespace(r=r, g=g, b=b, a=a)

        store, saves = {}, []
        for name in importer.originals(self.parts):
            path = importer.MI_ROOT+"/"+name
            mi = store[path] = Material(path)
            mi.values.update(UseTriplanar=1., UVScale=1., PhysicalSizeM=1., PrimaryTint=colour(.11, .18, .34),
                             ScanResponse=colour(.13095, -.24813, .0), NormalStrength=.14, AlbedoCalibration=.78,
                             RoughMin=.80, RoughMax=.92, RoughBias=0., MetallicOverride=.0)
            for key in importer.CHANNELS:
                mi.values[key+"Tex"] = Material("/Game/Materials/PBR/Textures/T_PBR_CanvasTarp_"+key)

        def create(name, root, cls, factory):
            path = root+"/"+name
            self.assertNotIn(path, store)
            store[path] = cls(path)
            return store[path]

        def param(target, key, value):
            target.values[key] = value
            return False

        assets = SimpleNamespace(does_asset_exist=store.__contains__, load_asset=store.get,
                                 set_metadata_tag=lambda obj, key, value: obj.tags.update({key: value}),
                                 get_metadata_tag=lambda obj, key: obj.tags.get(key),
                                 save_loaded_asset=lambda obj, **kw: not saves.append(obj.path))
        edit = SimpleNamespace(set_material_instance_parent=lambda obj, p: setattr(obj, "parent", p),
                               get_material_instance_scalar_parameter_value=Material.lookup,
                               get_material_instance_vector_parameter_value=Material.lookup,
                               get_material_instance_texture_parameter_value=Material.lookup,
                               set_material_instance_scalar_parameter_value=param,
                               set_material_instance_vector_parameter_value=param,
                               update_material_instance=lambda _: None)
        engine = SimpleNamespace(MaterialEditingLibrary=edit, EditorAssetLibrary=assets,
                                 AssetToolsHelpers=SimpleNamespace(get_asset_tools=lambda: SimpleNamespace(create_asset=create)),
                                 MaterialInstanceConstant=Material, MaterialInstanceConstantFactoryNew=object,
                                 LinearColor=colour, log=lambda msg: None)
        for _ in range(2):
            importer.prepare(engine, self.parts)
            self.assertEqual(len(saves), 5)
        for key, (source, width) in importer.WEAVES.items():
            child = store[importer.MI_ROOT+"/"+key]
            self.assertIs(child.parent, store[importer.MI_ROOT+"/"+source])
            self.assertNotIn(child.parent.path, saves)
            self.assertEqual(set(child.values), {"PhysicalSizeM", "ScanResponse"})
            self.assertAlmostEqual(child.lookup("ScanResponse").r, .097*width/.45)
            self.assertAlmostEqual(child.lookup("PhysicalSizeM"), width)
            self.assertTrue(1.45 <= width*1000./86. < width*1000./82. <= 3.45)
        # Unknown ownership is never silently overwritten, and a lost
        # setter must not publish a stale scale on the next import.
        child.tags.clear()
        with self.assertRaisesRegex(RuntimeError, "unowned"):
            importer.prepare(engine, self.parts)
        child.tags[importer.TAG] = child.parent.path
        child.values["PhysicalSizeM"] = .77
        edit.set_material_instance_scalar_parameter_value = lambda *a: False
        with self.assertRaisesRegex(RuntimeError, "scale"):
            importer.prepare(engine, self.parts)
        self.assertEqual(len(saves), 5)

    def test_real_glb_matches_the_current_art(self):
        for item, module in zip(self.parts, kit.PIECES):
            pid = item["id"]
            mesh = detail.piece()
            module.build(mesh)
            raw = sorted(mesh.mesh.triangles().items())
            with self.subTest(pid=pid):
                self.assertFalse(any(k < 0 or solid or k == mesh.glass for (k, solid), _ in raw))
                self.assertEqual([kit.slot_name(mesh.mesh.materials[k][0]) for (k, _), _ in raw], item["materials"])
                faces = self.art[pid]
                np.testing.assert_allclose(faces, np.concatenate([q for _, q in raw]), rtol=0., atol=1.e-5)
                self.assertTrue(np.isfinite(faces).all())
                area = np.cross(faces[:, 1]-faces[:, 0], faces[:, 2]-faces[:, 0])
                self.assertGreater(np.min(np.linalg.norm(area, axis=1)), 1.e-6)
                q = np.rint(faces*100000).astype(np.int32)
                order = np.lexsort((q[:, :, 2], q[:, :, 1], q[:, :, 0]), axis=-1)
                q = q[np.arange(len(q))[:, None], order].reshape(len(q), 9)
                self.assertEqual(len(np.unique(q, axis=0)), len(q))
                smooth = 0
                for points, n, uv in _attributes(self.root/(pid+".glb")):
                    self.assertTrue(np.isfinite(uv).all())
                    np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1., atol=1.e-5)
                    a = np.cross(points[:, 1]-points[:, 0], points[:, 2]-points[:, 0])
                    a /= np.linalg.norm(a, axis=1)[:, None]
                    dot = (a[:, None, :]*n).sum(axis=2)
                    self.assertGreater(float(dot.min()), .51)
                    smooth += np.count_nonzero(dot < .9998)
                self.assertGreater(smooth, len(faces)*.25)
        shade = self.parts[kit.IDS.index("mr38_makers")]["materials"]
        self.assertTrue({"MI_PBR_AccentTeal", "MI_PBR_SCHull_PolarisBlue"} <= set(shade))
        self.assertTrue(all("Velvet" not in name for name in shade))

    def test_panel_axes_lie_on_the_real_rolled_diffusers(self):
        lamps = self.layer["lights"]
        self.assertEqual(len(lamps), 5)
        front = self.art["mr38_fittings"]
        for fixture in lamps:
            self.assertEqual(fixture["kind"], "meridian_fixture")
            panel, = fixture["panels"]
            self.assertEqual(fixture["point"], panel["point"])
            self.assertEqual(fixture["radius_m"], panel["reach_m"])
            self.assertAlmostEqual(fixture["lumens_suggested"], .47*panel["lumens"])
            self.assertEqual(fixture["source_radius_m"], .218)
            self.assertTrue(0. < panel["lumens"] < 16_000.)
            self.assertTrue(.5 < panel["reach_m"] < 8.)
            self.assertTrue(.15 < panel["height_m"] < .25)
            self.assertTrue(.8 < panel["width_m"] < 8.)
            self.assertFalse(panel.get("shadow", False))
            centre = np.subtract(panel["point"], plan.LIBRARY[:3])
            axis, aim = map(np.asarray, (panel["axis"], panel["aim"]))
            self.assertAlmostEqual(np.linalg.norm(aim), 1., places=5)
            self.assertAlmostEqual(np.linalg.norm(axis), 1., places=5)
            self.assertAlmostEqual(np.dot(aim, axis), 0., places=5)
            for t, u in product((-.34, .0, .34), (-.21, .0, .21)):
                at = centre+t*panel["width_m"]*axis+u*panel["height_m"]*np.cross(aim, axis)
                hits = survey.rays(front, at, at-.116*aim)
                self.assertAlmostEqual(hits.min()*.116, .024, delta=2.e-5)
                self.assertEqual(len(survey.rays(front, at, at+.174*aim)), 0)

    def test_reading_light_goes_to_real_work_areas(self):
        # Test added incident light, avoiding over-lighting the existing
        # main counter, gallery and exterior pedestrian crossing.
        for name, point, normal, low, high in (
                ("west A", (-9.37, 10.536, 2.738), (.24, .97, .0), 60, 95),
                ("west B", (-7.722, 10.396, 2.734), (-.81, .59, .0), 109, 155),
                ("reader", (-9.916, 1.115, 2.309), (1., -.12, .05), 49, 79),
                ("easel", (-5.57526, 8.88561, 2.2173), (-.51186, .81915, .25882), 10., 20.),
                ("returns", (-6.036, 8.865, 2.067), (.0, .0, 1.), 10., 20.),
                ("outside north", (-7.905, 14.18, 2.99), (.0, -1., .0), 0., .25),
                ("open book", (-8.053, 3.424, 2.115), (.0, .0, 1.), 45, 75),
                ("cabin", (6.52212, -1.09970, 4.851), (.559193, .829038, .0), 97, 144),
                ("posted map", (-13.52, 1.725, 2.48), (1., .0, .0), 20, 41),
                ("clerk", (0., 6.38, 2.772), (.0, -1., .0), 0., .1),
                ("gallery", (-9.19, 8.614, 5.218), (.0, .0, 1.), 0., .7),
                ("promenade", (-16.15, 1.8, .97), (1., .0, .0), 0., .1)):
            value = sum(_incident(lamp, point, normal) for lamp in self.layer["lights"])
            self.assertTrue(low <= value <= high, (name, value))

    def test_joists_saddles_and_turned_feet(self):
        # The centre of every ceiling rosette sits over a real rib.
        roof = _faces(kit.finishes.KIT, "mf01_reading")
        lamps = self.art["mr38_fittings"]
        for centre in ((-8.349, 11.324, 4.55), (-9.60226, 8.675, 4.823),
                       (-10.09079, 9.389, 4.823), (-8.811, 1.579, 8.916),
                       (-8.811, 2.993, 8.916), (-11.355, -1.014, 8.817),
                       (-11.355, 4.7, 8.817)):
            start, end = np.subtract(centre, (.0, .0, .12)), np.add(centre, (.0, .0, .12))
            seat = survey.rays(lamps, start, end)
            joist = survey.rays(roof, start, end)
            self.assertTrue(len(seat) >= 2 and len(joist) >= 1, centre)
            self.assertTrue(any(seat.min() < t < seat.max() for t in joist))
        vessel = _faces(kit.archive.KIT, "ma01_packet")
        for x, y in packet.ANCHORS:
            if y < .0:
                continue
            for dx in (-.037, .037):
                a, b = (np.array(at(packet.HANG, (x+dx, y+dy, 2.906))) for dy in (-.141, .141))
                housing = survey.rays(lamps, a, b)
                cable = survey.rays(vessel, a, b)
                self.assertGreaterEqual(len(cable), 2)
                self.assertTrue(housing.min() < cable.min() < cable.max() < housing.max())
        # The turned foot reaches both the original bronze and the actual
        # floor. Probe the bevel within 0.5 mm of its lower edge.
        floor = _faces(plan.KIT, "sl01_pavilion_c")
        for frame in kit.makers.DESKS:
            for side in (-1., 1.):
                end = np.array(at(frame, (side*1.148, -.3615, -.04)))
                start = end+[.0, .0, .14]
                plate = survey.rays(self.art["mr38_makers"], start, end)
                base = survey.rays(floor, start, end)
                self.assertTrue(len(plate) >= 2 and len(base) >= 1)
                self.assertAlmostEqual(min(base)*.14, .1, places=4)
                self.assertLess(abs((min(base)-max(plate))*.14), .001)

    def test_nothing_enters_the_stair_room_or_moving_press(self):
        for pid in ("mr38_fittings", "mr38_launch"):
            self.assertGreater(self.art[pid][:, :, 2].min(), 1.23+2.24)
        self.assertFalse(cc.intersects(self.joined, np.array([-2.28, -15.62, .18]), np.array([2.28, -6.3, 3.44])))
        carriage = _faces(plan.KIT, "sl01_platen")+[1.837, 10.832, 7.065]
        self.assertFalse(cc.intersects(self.joined, carriage.min((0, 1))-[.01, .01, .28], carriage.max((0, 1))+.01))

    def test_clear_interaction_rays(self):
        checked = 0
        for name, foot, target, limit in survey.doors():
            if name not in {"archive", "press", "bell"}:
                continue
            feet = np.subtract(foot, plan.LIBRARY[:3])
            aim = np.subtract(target, plan.LIBRARY[:3])
            lo, hi = np.minimum(feet, aim)-.09, np.maximum(feet+[.0, .0, 1.74], aim)+.09
            t = self.joined
            near = t[((t.max(1) >= lo) & (t.min(1) <= hi)).all(1)]
            for offset, h in product(((.0, .0), (.061, .0), (-.061, .0), (.0, .061), (.0, -.061)),
                                     (1.476, 1.623, 1.734)):
                eye = feet+[*offset, h]
                self.assertLess(np.linalg.norm(eye-aim), limit)
                self.assertEqual(len(survey.rays(near, eye, aim)), 0, name)
                checked += 1
        self.assertEqual(checked, 45)

    def test_chair_poses_and_continuous_motion_envelopes(self):
        registry = json.loads((plan.ROOT/"Content/Animation/SmartObjects/prop_interaction_registry.json").read_text())
        slot = next(p["slots"][0] for p in registry["props"] if p["part_id"] == terraces.CHAIR)
        self.assertTrue(slot["allow_npc"] and slot["allow_player"])
        kit.host_info()  # Reject a missing seat at the time of generation too.
        self.assertEqual(len(chairs.PODS), 6)
        for frame in chairs.PODS:
            stand, hip = (np.asarray(at(frame, slot[key])) for key in ("entry_stand_local_m", "seat_hip_local_m"))
            lo = np.minimum(stand, hip)-[.383, .383, -.078]
            hi = np.maximum(stand+[.383, .383, 1.991], hip+[.383, .383, 1.141])
            self.assertFalse(cc.intersects(self.joined, lo, hi), frame)
            # Include an additional 1.5 cm either side in the actual frame
            # of the upholstery, continuing past the approach point.
            a = math.radians(frame[3])
            c, s = math.cos(a), math.sin(a)
            local = (self.joined-frame[:3]) @ np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))
            self.assertFalse(cc.intersects(local, np.array([-.398, -1.88, .082]), np.array([.398, -.023, 1.988])), frame)

    def test_full_street_and_resident_routes(self):
        city = kit.compose(self.root, self.layer)
        for solid in (False, True):
            with self.subTest(solid=solid):
                count, step = survey.circulation(city, solid)
                self.assertGreaterEqual(count, 25_971)
                self.assertLessEqual(step, .216)
                probes, marks = survey.residents(city, self.host, solid)
                self.assertGreaterEqual(probes, 16_926)
                self.assertEqual(marks, 35)
                self.assertGreaterEqual(survey.seats(city, self.host, solid), 17)
        self.assertGreaterEqual(survey.clear(city, self.host), 390)
        total = 0
        for lane in self.host["lanes"]:
            stats = clearance.probe(city, lane, False)
            self.assertFalse(stats["faults"], lane["id"])
            total += stats["positions"]
        self.assertGreater(total, 11_500)


if __name__ == "__main__":
    unittest.main()
