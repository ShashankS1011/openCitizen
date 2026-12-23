"""Headless tests for the Wyvern mesh, cockpit visibility and exporter.

Uses a small synthetic split GLB for the material regression, so the test also
runs in source-only checkouts that have no generated Blender assets.
"""
from __future__ import annotations

import math
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT/"Tools"/"blender", ROOT/"Tools"/"unreal"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from ships_v7.v7_articulation import V7PartPartitioner

try:
    import numpy as np
except ImportError:
    np = None
else:
    from ships_v7 import build_wyvern_refit as wyvern
    from ships_v7 import build_wyvern_cabin as cabin
    from ships_v7 import build_wyvern_hab as hab
    from ships_v7 import build_wyvern_shade as shade
    from ships_v7 import build_wyvern_faceplate as faceplate
    from ships_v7 import build_wyvern_lift as lift
    from ships_v7 import build_wyvern_landing as landing
    from ships_v7 import build_wyvern_courier as courier
    from ships_v7 import build_wyvern_attitude as attitude
    from ships_v7 import wyvern_helm
    from ships_v7 import build_wyvern_aero as aero
    from ships_v7 import build_wyvern_grips as grips
    from ships_v7 import wyvern_chair as chair
    from ships_v7 import wyvern_navigator as navigator
    from ships_v7.wyvern_refit_mesh import Glb, Mesh, expose_baked_wear, norm, restore_airframe, split_pilot_controls
    import import_wyvern_refit as importer


class SplitMaterialTest(unittest.TestCase):
    def test_blender_clears_face_ids_when_removing_slots(self):
        # Reproduce the relevant Blender side-effect without loading bpy.
        mesh = SimpleNamespace(name="body", polygons=[], update=lambda: None,
                               calc_loop_triangles=lambda: None)

        class Slots(list):
            def clear(self):
                for f in mesh.polygons:
                    f.material_index = 0
                super().clear()

        class Faces:
            faces = [SimpleNamespace(material_index=i) for i in (0, 2, 1, 1, 0)]
            freed = False

            def to_mesh(self, target):
                target.polygons = [SimpleNamespace(material_index=f.material_index) for f in self.faces]

            def free(self):
                self.freed = True

        mesh.materials = Slots()
        faces = Faces()
        V7PartPartitioner._commit_split_mesh(mesh, faces, ["chassis", "trim", "intake"])
        self.assertTrue(faces.freed)
        self.assertEqual([p.material_index for p in mesh.polygons], [0, 2, 1, 1, 0])


def triangles(mesh):
    return np.concatenate([np.asarray(v, dtype=float) for v in mesh.groups.values()])


def segment_hits(faces, eye, end):
    """Two-sided segment test against actual generated facets, excluding end points."""
    direction = np.asarray(end) - eye
    a = faces[:, 0]
    u = faces[:, 1] - a
    v = faces[:, 2] - a
    k = np.cross(direction, v)
    det = np.sum(k*u, axis=1)
    det[np.abs(det) < 1.e-12] = np.nan
    w = eye - a
    q = np.cross(w, u)
    r = np.sum(w*k, axis=1)/det
    s = np.sum(direction*q, axis=1)/det
    t = np.sum(v*q, axis=1)/det
    return np.flatnonzero((r >= 0.) & (s >= 0.) & (r+s <= 1.) & (t > 1.e-6) & (t < .999999))


@unittest.skipIf(np is None, "mesh checks require NumPy")
class WyvernMeshTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trim = wyvern.hull_trim()
        cls.faces = np.concatenate([triangles(cls.trim), triangles(attitude.housing()), triangles(attitude.brow()),
                                    triangles(aero.deck.bridge())])

    def test_switch_pods_close_over_the_old_boxes_and_leave_the_hands_room(self):
        parts = triangles(wyvern.pods.dress(Mesh(), wyvern.mark))
        points = parts.reshape(-1, 3)
        # Clear of the stick and throttle columns (they end at x=7.213, |y|=.461), of the
        # displays above and of the middle of the floor.
        self.assertLess(points[:, 2].max(), .786)
        self.assertGreater(np.abs(points[:, 1]).min(), .27)
        near = points[np.abs(points[:, 1]) < .461]
        self.assertGreater(near[:, 0].min(), 7.213)
        # Looking down on either pod, nothing of the kit's box shows between the new parts.
        for s in (1, -1):
            pod = wyvern.pods.Pod(Mesh(), s, wyvern.mark)
            for across in np.linspace(-.120, .120, 9):
                for along in np.linspace(.006, .324, 11):
                    q = pod.p(across+.0007, along+.0009, 0.)
                    self.assertGreater(segment_hits(parts, q+(0., 0., .90), q+(0., 0., .732)).size, 0)

    def test_normal_pilot_view_is_open_above_and_on_both_sides(self):
        # A cap, arch or slender post can fall between sightline samples.
        # Clip every triangle against the upper 54% of the normal 84..90
        # degree image at the real 4.5 degree dash dip. Also leave the
        # horizon clear at 93 degrees in cruise with 45 mm of head sway.
        pieces = [self.faces, triangles(shade.trim()), triangles(faceplate.metres(faceplate.faceplate()))]
        for sign, make in ((1., shade.tint), (-1., shade.demist)):
            p, r, u, n = wyvern.mfd_frame(sign)
            axes = np.array([n,r,u])
            mount = p-r*sign*shade.DASH_WIDTH+u*shade.DASH_UP+n*shade.DASH_DEPTH
            pieces.append(triangles(make()) @ axes+mount)
            for value in (0., 1.):
                tip = p+u*shade.POINTER_Z+n*shade.POINTER_X-r*sign*(shade.POINTER_Y + shade.POINTER_TRAVEL*value)
                pieces.append(triangles(shade.witness()) @ axes+tip)
        mesh = np.concatenate(pieces)-np.array([7.,0.,1.32])
        c, s = math.cos(math.radians(4.5)), math.sin(math.radians(4.5))
        forward, side, up = np.array([[c,0.,-s],[0.,1.,0.],[s,0.,c]])
        for degrees, bottom, sway in ((90., .54, 0.), (93., .45, .045)):
            width = math.tan(math.radians(degrees*.5))
            planes = np.array([forward, width*forward+side, width*forward-side, width*.5625*forward-up,
                               width*1.125*(bottom-.5)*forward+up])
            planes /= np.linalg.norm(planes,axis=1,keepdims=True)
            triangles_near = mesh
            for normal in planes:
                triangles_near = triangles_near[(triangles_near @ normal).max(1)>=-sway]
            for vertices in triangles_near:
                for normal in planes:
                    clipped = []
                    for a,b in zip(vertices,np.roll(vertices,-1,axis=0)):
                        d,e = a@normal+sway, b@normal+sway
                        if d >= 0: clipped.append(a)
                        if (d>=0)!=(e>=0): clipped.append(a+(b-a)*(d/(d-e)))
                    if not clipped: break
                    vertices = clipped
                else:
                    self.fail(f"{degrees} degree pilot view blocked relative to eye at {vertices[0]}")

    def test_real_material_recovery_and_mesh_conservation(self):
        # Original has 23 materials, split has just one. Reverse one triangulation
        # diagonal per panel to exercise the unique-vertex fallback as well.
        source = Mesh()
        collapsed = Mesh()
        palette = {}
        for i in range(23):
            name = f"paint_{i:02d}"
            palette[name] = ("cc7040", .35, .28)
            pts = np.array([(i,0.,0.), (i+.5,0.,0.), (i+.5,.5,0.), (i,.5,0.)])
            source.face(pts, name)
            collapsed.face(np.roll(pts, i % 2, axis=0), "paint_00")
        palette["glass"] = ("060b0c", .24, .14)
        source.face([(1.,0.,3.), (1.,1.,3.), (2.,1.,4.)], "glass")
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory)/"source.glb"
            split = Path(directory)/"split.glb"
            restored = Path(directory)/"recovered.glb"
            for mesh, path in ((source, original), (collapsed, split)):
                doc = Glb()
                mesh.add_to(doc, "wyvern_v7_airframe", palette)
                doc.write(path)
            fixed = Glb(split)
            info = restore_airframe(fixed, original)
            self.assertEqual(info["materials"], 23)
            self.assertEqual((info["exact"], info["unique_vertex_matches"]), (24, 22))
            fixed.write(restored)
            check = Glb(restored)
            self.assertEqual(check.triangles(), 46)
            self.assertEqual(len(check.slots), 23)
            for prim in check.doc["meshes"][0]["primitives"]:
                name = check.doc["materials"][prim["material"]]["name"]
                points = check.read(prim["attributes"]["POSITION"])
                self.assertEqual(int(name[-2:]), int(points[:, 0].min()))
                self.assertEqual(check.read(prim["indices"]).shape[0], 6)
            self.assertFalse(restore_airframe(check, original)["restored"])

    def test_isolating_pilot_retains_shared_navigator_mesh(self):
        mesh, doc = Mesh(), Glb()
        mesh.box((.0, .0, .38), (.52,.32,.72), "Carbon")
        mesh.box((.34, .0, .644), (.095,.27,.1), "Bronze")
        mesh.add_to(doc, "wyv7_pilot_seat", wyvern.PALETTE)
        nodes = doc.doc["nodes"]
        nodes[0].update(rotation=[0., -math.sqrt(.5), 0., math.sqrt(.5)], translation=[6.72, 0., 0.])
        nodes.append(dict(name="wyv7_copilot_seat", mesh=0, translation=[6., 0., -.72]))
        nodes.append(dict(name="wyv7_copilot_mfd", scale=[.72, .76, .72], translation=[6.12, -.08, -.78]))
        original = doc.triangles()
        panel = doc.doc["meshes"][0]["primitives"][0]
        before = doc.read(panel["attributes"]["POSITION"]).copy()
        seat = chair.separate(doc)
        np.testing.assert_array_equal(before, doc.read(panel["attributes"]["POSITION"]))
        self.assertEqual(original, seat.triangles()+doc.triangles())
        self.assertEqual(nodes[1]["mesh"], 0)
        self.assertNotIn("mesh", nodes[0])
        self.assertEqual(nodes[2]["translation"], [6.12, -.08, -.906])
        self.assertEqual(set(seat.slots), {"TYR_Carbon", "TYR_Bronze"})
        for part in seat.doc["meshes"][0]["primitives"]:
            normals = seat.read(part["attributes"]["NORMAL"])
            np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1., atol=2.e-6)

    def test_backs_move_as_whole_assemblies_across_seams(self):
        # In fitted glTF axes, the first two faces are a narrow trim
        # strip joined to a seat back. Only the last face on its own
        # spans sufficient height to recognise the assembly. The pan
        # and padded arms must retain their old poses at the controls.
        faces = np.array([
            ((-.184,.617,.12),(-.189,.630,.12),(-.191,.611,.12)),
            ((-.189,.630,.12),(-.184,.617,.12),(-.172,.652,.132)),
            ((-.172,.652,.132),(-.24,1.18,.12),(-.241,.579,.12)),
            ((-.105,.714,.33),(-.13,.703,.37),(.047,.685,.33)),
            ((-.252,.419,.21),(.085,.46,.217),(.024,.409,.26)),
        ])
        mesh, doc = Mesh(), Glb()
        for face in faces:
            # Model space on the source chair, before the ninety degree swivel.
            mesh.face(face[:, (2,0,1)], "Carbon")
        mesh.add_to(doc, "wyv7_pilot_seat", wyvern.PALETTE)
        nodes = doc.doc["nodes"]
        nodes[0].update(rotation=[0., -math.sqrt(.5), 0., math.sqrt(.5)], translation=[6.72, 0., 0.])
        nodes.append(dict(name="wyv7_copilot_seat", mesh=0))
        nodes.append(dict(name="wyv7_copilot_mfd", scale=[.72,.76,.72], translation=[6.12,-.08,-.78]))
        seat = chair.separate(doc)
        p = seat.doc["meshes"][0]["primitives"][0]
        self.assertGreater(len(seat.read(p["attributes"]["POSITION"])),len(np.unique(faces.reshape(-1,3),axis=0)))
        corners = seat.read(p["attributes"]["POSITION"])[seat.read(p["indices"]).reshape(-1)]
        before, _ = chair._fit(faces.reshape(-1,3))
        delta = (corners-before).reshape(faces.shape)
        np.testing.assert_allclose(delta[:3,:,0], .145, atol=1.e-6)
        np.testing.assert_allclose(delta[:3,:,1:], 0., atol=1.e-6)
        np.testing.assert_allclose(delta[3:], 0., atol=1.e-6)
        np.testing.assert_allclose(np.ptp(delta,axis=1), 0., atol=1.e-6)

    def test_runner_coordinates_and_preimport_chair_bounds(self):
        placement = dict(manned_m=chair.track(0.), approach_m=chair.track(1.), turn_deg=chair.YAW)
        spec = {"chair": placement}
        dims = dict(min_m=(-.3515, -.4035, .059), max_m=(.3642, .4035, 1.4043))
        importer._chair_check(spec, dims, 84370)
        with self.assertRaises(ValueError):
            importer._chair_check(spec, dims, 0)
        with self.assertRaises(ValueError):
            importer._chair_check(spec, dict(dims, max_m=(.4035, .3642, 1.4043)), 84370)
        with self.assertRaises(ValueError):
            importer._chair_check({"chair":dict(placement, approach_m=(6.187, .424, 0.))}, dims, 84370)
        path = np.stack([chair.track(t) for t in np.linspace(0.,1.,101)])
        self.assertTrue((np.diff(path, axis=0)[:, :2] <= 0.).all())
        self.assertTrue((path[:49, 1] == 0.).all())
        self.assertTrue((np.abs(path[71:, 0]-6.187) < 1.e-6).all())

    def test_port_tablet_sweep_and_sightlines(self):
        support = triangles(navigator.base(wyvern.mark))
        tablet = triangles(navigator.screen(wyvern.mark, wyvern.crest))
        self.assertTrue(6100 < len(support) < 9600 and 2600 < len(tablet) < 5300)
        # Art is authored in port-positive space. The runtime reader sits
        # 2 mm proud of its bezel, folded against the stowed chart case.
        self.assertAlmostEqual(tablet[:, :, 0].min() + .0302, .002)
        np.testing.assert_allclose(navigator.HINGE,(6.116,.895,1.122),atol=1.e-6)
        mounted = support.reshape((-1,3))
        x, y, z = mounted.T
        top = z[(x>6.155) & (x<6.45) & (y>.682) & (y<1.117) & (z<1.158)].max()
        # Omit the deliberate contact between the journal and clevis.
        case = tablet.reshape((-1,3))[:,2]>.031
        for degrees in np.linspace(navigator.OPEN, navigator.CLOSED, 42):
            c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
            rotation = np.array(((c, 0., -s), (0., 1., 0.), (s, 0., c)))
            surface = tablet @ rotation + navigator.HINGE
            x, y, z = surface.reshape((-1, 3)).T
            self.assertGreater(x.min(), 6.075)
            self.assertGreater(y.min(), .634)
            self.assertLess(y.max(), 1.156)
            self.assertTrue(1.084 < z.min() < z.max() < 1.45)
            self.assertGreater(z[case].min()-top, .006)
            if degrees == navigator.OPEN:
                obstacles = np.concatenate([surface, support])
                for eye in ((5.575, .76, 1.28), (5.51, .79, 1.355), (5.586, .735, 1.22)):
                    for right in (-.201, 0., .201):
                        for height in (.055, .168, .281):
                            target = np.array((-.0302, right, height)) @ rotation + navigator.HINGE
                            self.assertEqual(len(segment_hits(obstacles, np.array(eye), target)), 0)

    def test_port_glance_preserves_passenger_and_chart_sightlines(self):
        support = triangles(navigator.base(wyvern.mark))
        tablet = triangles(navigator.screen(wyvern.mark, wyvern.crest))
        chair_trim = triangles(chair.dress(wyvern.mark, wyvern.crest))
        c, s = math.cos(math.radians(navigator.OPEN)), math.sin(math.radians(navigator.OPEN))
        surface = tablet @ np.array(((c,0.,-s),(0.,1.,0.),(s,0.,c))) + navigator.HINGE
        frames = np.concatenate([surface,support,chair_trim+navigator.CHAIR,chair_trim+(6.72,0.,0.)])
        # Match the pilot's shoulder offset at 147 degrees, with 3 cm
        # of thrust-induced motion in both directions. The face must be
        # visible past both head restraints and the raised tablet.
        yaw = math.radians(147.)
        at = np.array((7.+.172*(math.cos(yaw)-1.)-.049,.108*math.sin(yaw)+.179,1.419))
        for shift in (-.03,0.,.03):
            eye = at + np.array((shift,-shift*.42,shift*.21))
            for y in (.672,.735,.831):
                for height in (1.207,1.28,1.385):
                    target = np.array((5.633,y,height))
                    self.assertEqual(len(segment_hits(frames,eye,target)),0,(eye,target))
        # At the navigator's eye the log button is also visible. Its
        # normalised pixel position is shared by the reach solver.
        contact = np.array((-.0302,-.418*(746./896.-.5),.168+.236*(.5-456./504.)))
        contact = contact @ np.array(((c,0.,-s),(0.,1.,0.),(s,0.,c))) + navigator.HINGE
        np.testing.assert_allclose(contact,(6.096,.756,1.198),atol=.001)
        self.assertEqual(len(segment_hits(frames,np.array((5.598,.76,1.293)),contact)),0)

    def test_grips_preserve_pedestal_and_baked_wear(self):
        mesh, doc = Mesh(), Glb()
        mesh.box((0., 0., .2), (.96, .2, .3), "Carbon")
        for s in (-1., 1.):
            # The lower half sits completely below the cut plane, but
            # shares points with the upper grip across a hard normal seam.
            for z in (.60, .80):
                mesh.box((.34*s, .08, z), (.08,.07,.2), "Carbon")
        mesh.add_to(doc, "wyv7_pilot_hotas", wyvern.PALETTE)
        doc.doc["nodes"][0].update(rotation=[0., -math.sqrt(.5), 0., math.sqrt(.5)],
                                  translation=[7.02, 0., 0.])
        prim = doc.doc["meshes"][0]["primitives"][0]
        attrs = prim["attributes"]
        n = len(doc.read(attrs["POSITION"]))
        attrs["COLOR_0"] = doc.add(np.full((n, 4), 255, dtype="u1"), "COLOR_0", True)
        attrs["COLOR_1"] = doc.add(np.tile(np.array([31000, 12000, 0, 65535], dtype="<u2"), (n, 1)), "COLOR_1", True)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"controls.glb"
            doc.write(path)
            static = Glb(path)
            self.assertEqual(expose_baked_wear(static), n)
            self.assertEqual(expose_baked_wear(static), 0)
            stick, throttle = split_pilot_controls(static)
            self.assertEqual(static.triangles(), 12)
            for sign, part in ((1., stick), (-1., throttle)):
                self.assertEqual(part.triangles(), 24)
                channels = part.doc["meshes"][0]["primitives"][0]["attributes"]
                pos = part.read(channels["POSITION"])
                np.testing.assert_allclose(pos.mean(axis=0), (7.10, .70, sign*.34), atol=.0001)
                self.assertTrue(part.doc["accessors"][channels["COLOR_0"]]["normalized"])
                self.assertTrue(np.all(part.read(channels["COLOR_0"]) == [31000, 12000, 0, 65535]))
                self.assertTrue(np.all(part.read(channels["COLOR_1"]) == 255))
        # An authored hue takes priority over the dormant second channel.
        doc.read(attrs["COLOR_0"])[0, 0] = 16
        self.assertEqual(expose_baked_wear(doc), 0)

    def test_hull_and_aisle_clearance(self):
        doc = Glb()
        stats = self.trim.add_to(doc, "trim", wyvern.PALETTE)
        self.assertGreater(stats["added_triangles"], 20000)
        self.assertLess(stats["added_triangles"], 142000)
        self.assertTrue(np.all(self.faces.min(axis=(0, 1)) >= (-11.408, -10.98, -1.568)))
        self.assertTrue(np.all(self.faces.max(axis=(0, 1)) <= (14.042, 10.98, 4.512)))
        self.assertEqual(set(stats["materials"]), set(wyvern.PALETTE))
        for name in doc.slots:
            self.assertTrue(importer.material_path(name).startswith(importer.FOLDER + "/MI_Wyv_"))
        with self.assertRaises(ValueError):
            importer.material_path("TYR_unsupported")
        with self.assertRaises(ValueError):
            importer.material_path("WYV7_ty_canopy_glass")
        low = self.faces.min(axis=1)
        high = self.faces.max(axis=1)
        aisle = np.all(high > (-7.8, -.54, .04), axis=1) & np.all(low < (4.7, .54, 1.95), axis=1)
        self.assertFalse(aisle.any(), "trim obstructs the cargo, systems or flight deck walkway")

    def test_sight_cone_clear_for_authored_and_live_seated_eye(self):
        front = self.faces[self.faces[:, :, 0].max(axis=1) > 6.66]
        for x in (6.66, 7.0):
            eye = np.array([x, 0., 1.32])
            for yaw in range(-24, 25, 4):
                for pitch in range(-6, 15, 4):
                    direction = np.array([math.cos(math.radians(yaw)), math.sin(math.radians(yaw)),
                                          math.tan(math.radians(pitch))])
                    hits = segment_hits(front, eye, eye + direction*20.)
                    self.assertEqual(len(hits), 0, f"eye {x}, yaw {yaw}, pitch {pitch}")

    def test_screen_controls_visible_inside_bezels(self):
        eye = np.array([7., 0., 1.32])
        front = self.faces[(self.faces[:, :, 0].max(axis=1) > 7.) & (self.faces[:, :, 0].min(axis=1) < 7.44)]
        for sign in (-1., 1.):
            center, right, up, normal = wyvern.mfd_frame(sign)
            for i, h in enumerate(wyvern.helm.SWITCH_CENTRES_M):
                depth = .0245 if i == 1 else .015
                aim = center + sign*h*right + wyvern.helm.SWITCH_V_M*up + depth*normal
                self.assertEqual(len(segment_hits(front, eye, aim)), 0, f"side {sign}, switch {i}")
                d = aim - eye
                self.assertLess(abs(math.atan2(d[1], d[0])), 1.20)
                self.assertLess(abs(math.atan2(d[2], np.linalg.norm(d[:2]))), .95)
            for u in (.027, .13, .35, .5, .72, .89, .973):
                for v in (.035, .11, .27, .48, .71, .89, .951):
                    aim = center + (u-.5)*.34*right + (.5-v)*.22*up
                    self.assertEqual(len(segment_hits(front, eye, aim)), 0, f"side {sign}, u {u}, v {v}")
        # Scripted seat QA. Convert the Unreal view direction back to Blender
        # coordinates and hit the actual left PWR screen engine preset.
        yaw, pitch = -.90949, -.61155
        direction = np.array([math.cos(pitch)*math.cos(yaw), -math.cos(pitch)*math.sin(yaw), math.sin(pitch)])
        p, r, u, n = wyvern.mfd_frame(1.)
        d = eye + direction*np.dot(p-eye, n)/np.dot(direction, n) - p
        self.assertAlmostEqual((.5+np.dot(r,d)/.34)*1024., 148., delta=.1)
        self.assertAlmostEqual((.5-np.dot(u,d)/.22)*640., 476., delta=.1)

    def test_port_service_hatch(self):
        frame = wyvern._service_face()
        face = triangles(frame)
        cover = triangles(wyvern._service_cover())
        deployed = cover + wyvern.SERVICE_TRAVEL
        self.assertGreater(deployed[:, :, 2].min(), -1.45+.35)
        self.assertLess(face[:, :, 2].max(), .723)
        # Inboard runner ends remain captured at full travel. The body and
        # machinery stay behind the cover throughout its vertical stroke.
        self.assertGreater(deployed[:, :, 2].max(), face[:, :, 2].min()+.2)
        self.assertLess(face[np.all(np.abs(face[:, :, 0]-3.25) < .71, axis=1), :, 1].max(),
                        cover[np.all(np.abs(cover[:, :, 0]-3.25) < .71, axis=1), :, 1].min())
        for i in ("Lock", "Amber", "Lamp"):
            self.assertIn(i, frame.groups)
        for x in (3.25, 3.95):
            eye = np.array([x, 4.15, .155])
            for bay in (3.607, 2.893):
                target = np.array([bay, 2.62, .15])
                self.assertGreater(len(segment_hits(cover, eye, target)), 0)
                self.assertEqual(len(segment_hits(deployed, eye, target)), 0)
                self.assertGreater(len(segment_hits(face, eye, target)), 0)

    def test_vector_jet_covers_the_old_tube(self):
        jet = wyvern.Mesh()
        root = np.array([-7.522, 2.66, 1.92])
        wyvern._vector_jet(jet, root)
        facets = triangles(jet)
        # Straight in from behind, nothing of the stub's rim (.16 to .24 from the axis) may be met first.
        for radius in (.158, .17, .19, .21, .235):
            for turn in np.linspace(.05, math.tau, 12):
                side = radius*np.array([0., math.cos(turn), math.sin(turn)])
                self.assertGreater(len(segment_hits(facets, root+side-(1., 0., 0.), root+side-(.332, 0., 0.))), 0)
        # Nor the flat disc that closes the tube.
        for radius in (.01, .05, .09, .115, .135, .15):
            for turn in np.linspace(.05, math.tau, 12):
                side = radius*np.array([0., math.cos(turn), math.sin(turn)])
                self.assertGreater(len(segment_hits(facets, root+side-(1., 0., 0.), root+side-(.142, 0., 0.))), 0)

    def test_moving_meshes(self):
        ramp = triangles(wyvern._ramp()).reshape(-1, 3)
        self.assertLess(np.abs(ramp[:, 1]).max(), 1.19)
        origin = np.array([-6.78, 0., 0.])
        normal = norm([-1.45, 0., 4.34])
        self.assertLessEqual(((ramp-origin) @ normal).max(), .028)
        for side in (-1., 1.):
            vertices = triangles(wyvern._aileron(side)).reshape(-1, 3)
            self.assertTrue((vertices[:, 1]*side > 5.1).all())
            pivot = wyvern.BRAKE_PIVOT * (1., side, 1.)
            axle = norm(wyvern.BRAKE_AXIS * (1., side, 1.)) * side
            offset = vertices - pivot
            angle = math.radians(35.)
            moved = (offset * math.cos(angle) + np.cross(axle, offset) * math.sin(angle)
                     + np.outer(offset @ axle, axle) * (1.-math.cos(angle))) + pivot
            self.assertGreater((moved[:, 2]-vertices[:, 2]).max(), .45)
            self.assertLess(np.abs(moved[:, 1]).max(), 10.98)


@unittest.skipIf(np is None, "lift checks require NumPy")
class WyvernLiftTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shell = triangles(lift.shell())
        cls.bell = triangles(lift.bell()).reshape(-1, 3)
        cls.doors = [triangles(lift.doors(d)) for d in (-1, 1)]

    def test_collar_clearance_through_vector_travel(self):
        for pitch in np.radians(np.linspace(-21., 21., 9)):
            for roll in np.radians(np.linspace(-12., 12., 7)):
                p, r = math.cos(pitch), math.cos(roll)
                s, t = math.sin(pitch), math.sin(roll)
                tilt = np.array([[p,0,s], [0,1,0], [-s,0,p]])
                bank = np.array([[1,0,0], [0,r,-t], [0,t,r]])
                v = self.bell @ tilt.T @ bank.T
                self.assertLess(np.hypot(v[:,0], v[:,1]).max(), .447)
                self.assertGreater(v[:,2].min(), -.36)
        self.assertGreater(self.bell[:,2].min(), -.221)

    def test_shutters_clear_all_four_wells(self):
        self.assertEqual(len(lift.STATIONS), 4)
        for point in lift.STATIONS:
            p = np.array(point)
            for x in (-.216, .216):
                start = p + lift.X*x - lift.Z*.202
                end = p + lift.X*x - lift.Z*.872
                self.assertFalse(segment_hits(self.shell, start, end).size)
                self.assertTrue(any(segment_hits(f, start, end).size for f in self.doors))
                for faces, direction in zip(self.doors, (-1, 1)):
                    shift = lift.X*lift.DOOR_TRAVEL*direction
                    self.assertFalse(segment_hits(faces + shift, start, end).size)

    def test_materials_and_articulation_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            report = lift.build(output)
            self.assertEqual(set(report["meshes"]), set(importer.LIFT_MESHES))
            self.assertLess(sum(p.stat().st_size for p in output.glob("*.glb")), 4_300_000)
            for mesh in report["meshes"].values():
                self.assertLessEqual(mesh["slots"], 10)
                for slot in mesh["materials"]:
                    path = importer.material_path("TYR_" + slot)
                    self.assertTrue(path.startswith(importer.FOLDER + "/MI_Wyv_"))


@unittest.skipIf(np is None, "windscreen geometry checks require NumPy")
class WindscreenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eye = np.array([7., 0., 1.32])
        cls.trim = triangles(shade.trim())
        cls.tips = []
        for sign, make, depth in ((1.,shade.tint,shade.SELECTOR),(-1.,shade.demist,shade.PRESS)):
            p, r, u, n = wyvern.mfd_frame(sign)
            shaft = p - r*sign*shade.DASH_WIDTH + u*shade.DASH_UP + n*shade.DASH_DEPTH
            cls.tips.append((sign, shaft, n, depth, triangles(make()) @ np.array([n,r,u]) + shaft))

    def test_import_and_budget(self):
        with tempfile.TemporaryDirectory() as scratch:
            report = shade.build(Path(scratch))
            _, parts = importer.prepare(source=Path(scratch), shade_only=True)
            self.assertEqual({p["suffix"] for p in parts}, {"eyebrow", "witness", "tint", "demist"})
            self.assertEqual(report["index_origin_m"], [.012, .015, .124])
            self.assertEqual(report["port_mount_m"], [.027, .243, .067])
            self.assertEqual(report["contact_m"], [.022, .016])
            self.assertLess(sum(p["count"] for p in parts), 21000)
            self.assertEqual(set(report["meshes"]["witness"]["materials"]), {"Seal","Bronze","Cool","Ceramic"})

    def test_glove_contact_and_clear_line_to_both_controls(self):
        for sign, shaft, n, depth, switch in self.tips:
            # Real seated eye and shoulder. A ray just shy of the cap
            # must be unobstructed. A ray 4 mm farther must meet the cap.
            cap = shaft+n*depth
            shoulder = np.array([6.84,sign*.19,1.14])
            self.assertLess(np.linalg.norm(cap-shoulder), .548)
            obstacles = np.concatenate((switch,self.trim))
            self.assertEqual(len(segment_hits(obstacles,self.eye,cap+n*.002)),0)
            self.assertEqual(len(segment_hits(self.trim,shoulder,cap+n*.002)),0)
            self.assertGreater(len(segment_hits(switch,self.eye,cap-n*.002)),0)

    def test_pointers_sweep_without_obscuring_the_screens_or_horizon(self):
        controls = np.concatenate([self.trim] + [item[-1] for item in self.tips])
        for sign in (-1.,1.):
            center, right, up, _ = wyvern.mfd_frame(sign)
            for u in (-.163, -.11, 0., .11, .163):
                for v in (-.099, .01, .098):
                    pixel = center+right*u+up*v
                    self.assertEqual(len(segment_hits(controls,self.eye,pixel)),0)
            for step in np.linspace(0.,1.,9):
                front = wyvern.mfd_frame(sign)[3]
                at = center + up*shade.POINTER_Z + front*shade.POINTER_X
                at -= right*sign*(shade.POINTER_Y + step*shade.POINTER_TRAVEL)
                self.assertFalse(segment_hits(controls,self.eye,at+front*.003).size)
                pointer = triangles(shade.witness()) @ np.array([front,right,up])+at
                self.assertTrue(segment_hits(pointer,self.eye,at).size)
        for shift in (-.036, 0., .036):
            eye = self.eye+shade.X*shift
            for yaw in np.linspace(-.5,.5,9):
                for pitch in (-.075, 0., .13, .235):
                    aim = eye + np.array([1.,yaw,pitch])*12.
                    self.assertFalse(segment_hits(controls,eye,aim).size, (shift,yaw,pitch))


@unittest.skipIf(np is None, "flight instrument geometry checks require NumPy")
class AttitudeTest(unittest.TestCase):
    def test_import_and_instrument_budget(self):
        with tempfile.TemporaryDirectory() as scratch:
            report = attitude.build(Path(scratch))
            _, parts = importer.prepare(source=Path(scratch), attitude_only=True)
            self.assertEqual({p["suffix"] for p in parts}, {"horizon", "index", "drift", "attitude", "brow"})
            self.assertEqual(report["pivot_local_m"], [7.653, 0., 1.034])
            self.assertLess(sum(p["count"] for p in parts), 38000)
            self.assertEqual(set(report["meshes"]["horizon"]["materials"]),
                             {"Amber", "Cool", "Drive", "Lamp", "Steel"})
            # A faceted ball breaks up the highlight on every pitch
            # change. Verify the normals after export, including the
            # split at the equator between the two painted hemispheres.
            doc = Glb(Path(scratch)/"wyvern_horizon.glb")
            smooth = set()
            for part in doc.doc["meshes"][0]["primitives"]:
                slot = doc.doc["materials"][part["material"]]["name"]
                if slot not in ("TYR_Drive","TYR_Amber"):
                    continue
                smooth.add(slot)
                p = doc.read(part["attributes"]["POSITION"])
                n = doc.read(part["attributes"]["NORMAL"])
                radial = np.sum(p*n,axis=1)/np.linalg.norm(p,axis=1)
                self.assertGreater(radial.min(),.9994)
                self.assertGreater(radial[abs(p[:,1])>.001].min(),.99996)
                self.assertTrue(np.allclose(np.linalg.norm(n,axis=1),1.,atol=.00002))
            self.assertEqual(smooth,{"TYR_Drive","TYR_Amber"})

    def test_enamel_letters_clear_indicators_and_pointer_travel(self):
        # Measure only faces at the engraved depth. The remaining
        # geometry in those slots is the status lamp or the scale.
        for side,lamps in ((1.,("Lock","Port")),(-1.,("Stbd","Amber"))):
            m = Mesh()
            attitude._lights(m,side)
            p,r,u,f = attitude.mfd_frame(side)
            for i,slot in enumerate(lamps):
                v = (np.concatenate(m.groups[slot])-p) @ np.asarray((r*side,u,f)).T
                stencil = v[np.isclose(v[:,2],.0115)] - [.046+i*.079,.124,.0115]
                self.assertGreater(np.ptp(stencil[:,0]),.028,slot)
                self.assertLess(abs(stencil[:,0]).max(),.0162,slot)
                self.assertLess(abs(stencil[:,1]).max(),.0043,slot)
        d = aero.deck
        m = Mesh()
        d._flow(m)
        v = (np.concatenate(m.groups["Cool"])-d.CENTRE) @ d.SCALE.T
        stencil = v[np.isclose(v[:,2],.0232)]
        stop = d.HOME-abs(np.concatenate(d.cursor().groups["Amber"]) @ d.RIGHT).max()
        self.assertGreater(np.ptp(stencil[:,0]),.026)
        self.assertLess(abs(stencil[:,0]).max(),stop-.0025)

    def test_return_ducts_are_nested_under_fairings(self):
        for s in (-1.,1.):
            original,cover = Mesh(),Mesh()
            wyvern_helm._brow(original,s,None)
            attitude.casing(cover,s)
            v = triangles(original).reshape(-1,3)
            fittings = np.unique(v[abs(v[:,1])>.25],axis=0)
            self.assertGreater(len(fittings),500)
            panels = triangles(cover)
            for eye in (np.array([7.,0.,1.32]),np.array([7.,.02*s,1.345])):
                for p in fittings:
                    self.assertGreater(len(segment_hits(panels,eye,p)),0,(p,eye))

    def test_moving_spheres_have_room(self):
        # Bound every numeral and hand-painted line on the globe, then
        # compare with the swept radius of the gimbal and aircraft bridge.
        radius = np.linalg.norm(triangles(attitude.globe()).reshape((-1,3)),axis=1).max()
        self.assertLess(radius, .079)
        reference = np.concatenate(attitude.housing().groups["Port"])
        clearance = np.dot(reference-attitude.CENTRE, attitude.FRONT).min()-radius
        self.assertGreater(clearance, .001)
        ball = np.linalg.norm(triangles(attitude.drift()).reshape((-1,3)),axis=1).max()
        self.assertLess(ball, .0074)
        self.assertAlmostEqual(attitude.BALL_TRAVEL, .038)

    def test_pilot_can_read_index_and_ball(self):
        panels = np.concatenate([triangles(attitude.brow()), triangles(aero.deck.bridge())])
        housing = triangles(attitude.housing())
        eye = np.array([7., 0., 1.32])
        ray = norm(eye-attitude.CENTRE)
        self.assertGreater(np.dot(ray,attitude.FRONT), .99999)
        for i in range(24):
            u = .045*math.sin(i*math.pi/12.)
            v = .045*math.cos(i*math.pi/12.)
            if abs(v)<.008:
                continue  # The two stationary wings are meant to mask the horizon.
            surface = attitude.on_dial(u,v,math.sqrt(attitude.RADIUS**2-u*u-v*v))
            self.assertEqual(len(segment_hits(panels,eye,surface)),0)
            self.assertEqual(len(segment_hits(housing,eye,surface)),0)
        for d in (-1.,0.,1.):
            ball = attitude.on_dial(d*attitude.BALL_TRAVEL,attitude.BOWL[0]+d*d*attitude.BOWL_LIFT,
                                    attitude.BOWL[1]+attitude.BALL_RADIUS)
            self.assertEqual(len(segment_hits(panels,eye,ball)),0)
            self.assertEqual(len(segment_hits(housing,eye,ball)),0)


@unittest.skipIf(np is None, "fairing and actuator geometry require NumPy")
class AeroGeometryTest(unittest.TestCase):
    def test_import_and_instance_budget(self):
        with tempfile.TemporaryDirectory() as out:
            record = aero.build(Path(out))
            _, parts = importer.prepare(source=Path(out),aero_only=True)
            self.assertEqual({p["suffix"] for p in parts},{"aero","petal","bridge","cursor"})
            self.assertLess(sum(p.stat().st_size for p in Path(out).glob("*.glb")),6_000_000)
            memory = {"aero":1,"petal":4,"bridge":1,"cursor":2}
            self.assertLess(sum(memory[k]*r["triangles"] for k,r in record["meshes"].items()),90_000)
            for part in parts:
                self.assertLessEqual(len(part["slots"]),12)
                self.assertTrue(all(m.startswith(importer.FOLDER+"/MI_Wyv_") for m in part["materials"].values()))

    def test_pressure_seals_leave_forward_glass_clear(self):
        # A narrow opaque rail down the join between the shoulder and
        # forward panes would cross both the dogfight sight and horizon.
        deck = aero.deck
        mask = deck.Mesh()
        for s in (-1.,1.):
            deck._duct(mask,s)
        deck._laminate(mask)
        panels = triangles(mask)
        eye = np.array((7.,0.,1.32))
        for y in np.linspace(-1.42,1.42,17):
            for z in np.linspace(1.00,1.64,9):
                self.assertEqual(len(segment_hits(panels,eye,np.array((9.25,y,z)))),0)

    def test_static_foils_and_collar_respect_hull_and_weather_bounds(self):
        model = aero.shell()
        v = triangles(model).reshape((-1,3))
        self.assertGreater(v[:,0].min(),-11.2)
        self.assertLess(abs(v[:,1]).max(),11.2)
        self.assertGreater(abs(v[:,1]).min(),2.83)
        self.assertGreater(v[:,2].min(),.0)
        for side in (-1.,1.):
            tip = v[v[:,1]*side>10.56]
            self.assertGreater(tip[:,2].max(),1.89)
            self.assertLess(tip[:,2].min(),.15)
            self.assertLess(tip[:,0].min(),-8.4)
            light = np.concatenate(model.groups["Port" if side>0 else "Stbd"])
            self.assertGreater((light[:,1]*side).min(),11.12)
            self.assertGreater(np.ptp(light[:,0]),1.84)

    def test_shutter_travel_encloses_plume(self):
        # Sweep the whole mesh, including the side links. Compare with
        # the ellipse generated in Banks and rendered from a single cube.
        gate = triangles(aero.petal()).reshape((-1,3))
        for angle in np.linspace(0.,aero.MAX_ANGLE_DEG,27):
            c = math.cos(math.radians(angle))
            s = math.sin(math.radians(angle))
            top = gate @ np.array(((c,0.,-s),(0.,1.,0.),(s,0.,c)))
            top[:,2] += aero.BEARING_M
            self.assertGreater(top[:,2].min(),.29)
            self.assertGreater(top[:,0].min()+aero.PIVOT[0],-11.2)
            half = aero.BEARING_M+.918*s-.357*c
            width = .482+.043*angle/aero.MAX_ANGLE_DEG
            clearance = (top[:,1]/width)**2+(top[:,2]/(.877*half))**2
            self.assertGreater(clearance.min(),1.10)
            self.assertLess(top[:,2].max()+aero.PIVOT[2],2.48)

    def test_pointers_visible_across_full_travel(self):
        dial = aero.deck
        eye = np.array((7.,0.,1.32))
        panels = np.concatenate([triangles(dial.bridge()),triangles(attitude.brow()),triangles(attitude.housing())])
        # A ray to each illuminated tip must miss the hood, glass rail and
        # surrounding telltales at every major and minor graduation.
        for sign in (-1.,1.):
            for u in np.linspace(.0,1.,11):
                at = dial.RAIL + sign*dial.Y*(dial.HOME+u*dial.TRAVEL)
                for d in (-.008,.0,.008):
                    pixel = at+d*dial.TOP+.001*dial.NORMAL
                    self.assertEqual(len(segment_hits(panels,eye,pixel)),0)


@unittest.skipIf(np is None, "control geometry checks require NumPy")
class GripTest(unittest.TestCase):
    def test_control_centres_and_budget(self):
        with tempfile.TemporaryDirectory() as scratch:
            report = grips.build(Path(scratch))
            _, parts = importer.prepare(source=Path(scratch), grips_only=True)
            self.assertEqual({p["suffix"] for p in parts},
                             {"column", "quadrant", "grip_stops", "burn_gate", "hold_key"})
            self.assertEqual(report["gimbal_mm"], [7040., -340., 698.])
            self.assertLess(sum(p["count"] for p in parts), 26000)
            self.assertLess(sum(p.stat().st_size for p in Path(scratch).glob("*.glb")), 2300000)
            for name, lens in (("quadrant","Amber"), ("column","Cool"), ("burn_gate","Amber"), ("hold_key","Cool")):
                self.assertIn(lens, report["meshes"][name]["materials"])

    def test_thumb_caps_clear_their_housings(self):
        # Follow the full stroke of both buttons including their rim.
        for body, centre, travel in ((grips.column(), grips.HOLD, 1.7), (grips.quadrant(), grips.BURN, 2.1)):
            faces = triangles(body)
            for angle in np.arange(18)*np.pi/9.:
                edge = centre + 7.55*np.array([np.cos(angle), np.sin(angle), 0.])
                self.assertEqual(len(segment_hits(faces, edge+grips.Z*4., edge-grips.Z*travel)), 0)

    def test_captive_rollers_and_rail_index(self):
        moving = triangles(grips.quadrant()).reshape((-1,3))
        for mm in (-70., 0., 70.):
            down = 12.*(mm/70.)**2
            body = moving + [mm,0.,-down]
            low = body[(body[:,2] < 712.) & (body[:,2] > 640.)]
            self.assertGreater(len(low), 60)
            self.assertTrue(np.all(np.abs(low[:,1]-340.) < 48.))
            self.assertGreater(low[:,0].min(), 6880.)
            self.assertLess(low[:,0].max(), 7160.)
        self.assertAlmostEqual(grips.PIVOT[2],698.)


@unittest.skipIf(np is None, "portable kit geometry checks require NumPy")
class PortableKitTest(unittest.TestCase):
    def test_kit_import_dimensions_and_materials(self):
        with tempfile.TemporaryDirectory() as scratch:
            output = Path(scratch)
            report = courier.build(output)
            _, records = importer.prepare(source=output, courier_only=True)
            self.assertEqual({item["suffix"] for item in records}, {"courier", "saddle", "carriage"})
            self.assertEqual(report["grip_local_m"], [0., .26, .08])
            self.assertAlmostEqual(report["case_z_m"], 1.497)
            self.assertIn("Lock", report["meshes"]["carriage"]["materials"])
            for item in records:
                self.assertLessEqual(len(item["slots"]), 8)
                self.assertLess(item["count"], 16000)

    def test_two_hand_clearance(self):
        p = triangles(courier.kit()).reshape((-1, 3))
        np.testing.assert_allclose(np.ptp(p, axis=0), [.424, .574, .384], atol=.0003)
        for side in (-1., 1.):
            # At the grasp point only the ribbed bar crosses the fingers.
            mid = p[(np.abs(p[:,0]) < .073) & (p[:,1]*side > .214)]
            self.assertGreater(len(mid), 100)
            radial = np.hypot(mid[:,1]*side-.26, mid[:,2]-.08)
            self.assertLess(np.max(radial), .019)
            self.assertGreater(np.min(radial), .015)

    def test_shelf_clear_of_reader_and_handle(self):
        # The rails are bolted between the angled freight reader and the
        # independent ramp lever. The interlock scanner is behind the kit.
        x = courier.DOCK[0]
        for obj in (courier.carriage(), courier.runners()):
            p = triangles(obj).reshape((-1,3))
            self.assertGreater(x+p[:,0].min(), -3.57)
            self.assertLess(x+p[:,0].max(), -2.81)
        self.assertLess(courier.TRAY_Y + courier.DEPTH*.5, 1.012)
        self.assertAlmostEqual(courier.STROKE, .245)
        self.assertGreater(courier.TRAY_Y-courier.STROKE+.2265-(courier.DOCK[1]-.2285), .12)
        clear = triangles(courier.carriage()).reshape((-1,3))
        rise = clear[(np.abs(clear[:,1])<.212) & (clear[:,2]>.025)]
        self.assertGreater(np.min(np.abs(rise[:,0])), .223)


@unittest.skipIf(np is None, "landing geometry checks require NumPy")
class WyvernLandingTest(unittest.TestCase):
    def test_mount_manifest_and_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            report = landing.build(output)
            self.assertEqual(set(report["meshes"]), set(importer.LANDING_MESHES))
            self.assertLess(sum(p.stat().st_size for p in output.glob("*.glb")), 1_450_000)
            for name, mesh in report["meshes"].items():
                self.assertEqual(mesh["filename"], importer.LANDING_MESHES[name])
                self.assertLessEqual(mesh["slots"], 10)
                for slot in mesh["materials"]:
                    path = importer.material_path("TYR_" + slot)
                    self.assertTrue(path.startswith(importer.FOLDER + "/MI_Wyv_"))
            self.assertIn("Lock", report["meshes"]["landing_shoe"]["materials"])
            self.assertIn("Lamp", report["meshes"]["landing_yoke"]["materials"])

    def test_sole_and_upper_pin_clearance(self):
        tread = triangles(landing.shoe()).reshape((-1, 3))
        self.assertAlmostEqual(tread[:, 2].min(), 0., places=6)
        flat = tread[np.abs(tread[:, 2]) < .0001]
        self.assertGreater(np.ptp(flat[:, 0]), .72)
        self.assertGreater(np.ptp(flat[:, 1]), .49)
        self.assertLess(np.max(np.abs(tread[:, 1])), .39)
        # Tread remains flat as the nose strut turns sideways into the bay.
        # Both it and the fixed mounting ears must clear the door skin.
        yoke = triangles(landing.yoke()).reshape((-1, 3))
        yaw = math.radians(71.)
        z = -1.45 + 1.10 + .195 - .91*(math.cos(yaw)*yoke[:, 0] - math.sin(yaw)*yoke[:, 1])
        self.assertGreater(z.min(), -.421)
        self.assertGreater(-1.45+1.10+.195-.91*landing.ANKLE_Z, -.421)
        self.assertGreater(-1.45+1.15, -.316)

    def test_bay_doors_meet_between_hinges(self):
        face = triangles(landing.door())
        for width, span, scale in ((.54, 1.14, 1.), (.60, 1.60, 1.418)):
            # Closed leaves leave a narrow centre seam. A vertical ray on
            # either side of it should hit the protective skin.
            panel = face*np.array((scale, width/.54, 1.)) + landing.Y*width
            self.assertGreater(panel[:, :, 1].min(), .0001)
            self.assertLess(panel[:, :, 1].min(), .005)
            for x in np.linspace(-span*.41, span*.41, 7):
                for y in (.029, .162, .33, width-.057):
                    p = np.array((x, y, 0.))
                    self.assertTrue(segment_hits(panel, p-.19*landing.Z, p+.13*landing.Z).size)


@unittest.skipIf(np is None, "cabin checks require NumPy")
class WyvernCabinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main = cabin.cabin()
        cls.parts = {
            "cabin": cls.main, "shade": cabin.shade(), "desk": cabin.desk(),
            "case": cabin.case(), "cell": cabin.cold_cell(), "satchel": cabin.soft_case(),
        }
        cls.shell = triangles(cls.main)

    def test_mounts_materials_and_limits(self):
        self.assertEqual(set(self.parts), set(importer.CABIN_MESHES))
        for key, piece in self.parts.items():
            doc = Glb()
            piece.add_to(doc, "wyvern_" + key, wyvern.PALETTE)
            self.assertLessEqual(len(doc.slots), 14)
            self.assertLess(doc.triangles(), 50000 if key == "cabin" else 5000)
            for slot in doc.slots:
                self.assertTrue(importer.material_path(slot).startswith(importer.FOLDER + "/MI_Wyv_"))
        for lamp in ("Lamp", "Cool", "Drive", "Lock", "Amber"):
            self.assertIn(lamp, self.main.groups)
        for name in ("case", "cell", "satchel"):
            part = self.parts[name]
            self.assertIn("Lock", part.groups)
            points = triangles(part).reshape(-1, 3)
            self.assertLess(np.abs(points[:,0]).max(), .399)
            self.assertLess(np.abs(points[:,2]).max(), .211)
            for extension in (0., .037):
                ys = .908 - extension + points[:,1]
                self.assertGreater(ys.min(), .645)
                self.assertLess(ys.max(), 1.117)

    def test_fold_sweeps_clear_walking_lane(self):
        lo = self.shell.min(axis=1)
        hi = self.shell.max(axis=1)
        crossing = np.all(hi > (-6.8,-.54,.04),axis=1) & np.all(lo < (4.7,.54,1.95),axis=1)
        self.assertFalse(crossing.any())
        v = triangles(self.parts["desk"]).reshape(-1,3)
        for angle in np.linspace(0., math.pi*.5, 21):
            y = -1.072 + math.cos(angle)*v[:,1] + math.sin(angle)*v[:,2]
            z = .724 + math.cos(angle)*v[:,2] - math.sin(angle)*v[:,1]
            self.assertLess(y.max(), -.636)
            self.assertLess(z.max(), 1.17)
        leaf = triangles(self.parts["shade"]).reshape(-1,3)
        self.assertLess(np.ptp(leaf[:,1]), .0284)
        self.assertLess(np.ptp(leaf[:,0]), 1.78)
        self.assertGreater(np.ptp(leaf[:,2]), .345)

    def test_reader_planes_have_no_intervening_facets(self):
        displays = (
            ((-4.19,-.052,1.615), cabin.SCREEN_CENTER, cabin.SCREEN_RIGHT, *cabin.SCREEN_SIZE),
            ((.527,.019,1.615), np.array((.572,-1.134,1.432)), -cabin.X, .64, .40),
        )
        for eye, centre, right, width, height in displays:
            zone = self.shell[np.abs(self.shell[:,:,0].mean(axis=1)-centre[0]) < .79]
            for u in (.013,.15,.36,.5,.83,.981):
                for v in (.019,.35,.64,.907,.976):
                    target = centre + right*(u-.5)*width + cabin.Z*(.5-v)*height
                    self.assertEqual(len(segment_hits(zone,np.asarray(eye),target)), 0, (eye,u,v))


@unittest.skipIf(np is None, "fitted interior checks require NumPy")
class WyvernHabTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hab = hab.hab()
        cls.shell = triangles(cls.hab)

    def test_import_layers_and_smooth_fabrics(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            report = hab.build(path)
            palette, items = importer.prepare(source=path, hab_only=True)
            self.assertEqual(set(palette),set(hab.HAB_PALETTE))
            self.assertEqual(set(report["meshes"]),set(importer.HAB_MESHES))
            self.assertEqual(len(items),3)
            self.assertLess(report["meshes"]["hab"]["triangles"],103000)
            doc = Glb(path / "wyvern_hab.glb")
            names = {v:k for k,v in doc.slots.items()}
            self.assertEqual(len(names),18)
            seen = set()
            for prim in doc.doc["meshes"][0]["primitives"]:
                name = names[prim["material"]]
                self.assertTrue(importer.material_path(name).startswith(importer.FOLDER + "/MI_Wyv_"))
                if name[4:] not in hab.TEXTILES:
                    continue
                seen.add(name[4:])
                n = doc.read(prim["attributes"]["NORMAL"])
                np.testing.assert_allclose(np.linalg.norm(n,axis=1),1.,atol=2.e-6)
                tri = n[doc.read(prim["indices"]).reshape(-1,3)]
                self.assertGreater(np.mean(np.linalg.norm(tri[:,0]-tri[:,1],axis=1)>.001),.39)
            self.assertEqual(seen,set(hab.TEXTILES))

    def test_pilot_aisle_and_stores_sweep(self):
        lo = self.shell.min(axis=1)
        hi = self.shell.max(axis=1)
        crossing = np.all(hi > (-6.8,-.54,.04),axis=1) & np.all(lo < (4.7,.54,1.95),axis=1)
        self.assertFalse(crossing.any())
        for kit,x in zip((True,False),hab.DRAWER_X):
            v = triangles(hab.drawer(kit)).reshape(-1,3)
            for stroke in np.linspace(0.,hab.DRAWER_STROKE,11):
                at = np.array((x,hab.DRAWER_FACE+stroke,hab.DRAWER_Z))
                a,b = np.min(v,axis=0)+at,np.max(v,axis=0)+at
                self.assertGreater(a[0],x-.37)
                self.assertLess(b[0],x+.37)
                self.assertGreater(a[2],.105)
                self.assertLess(b[2],.26)
                self.assertLess(b[1],-.686)
            self.assertLess(len(v),3*4200)

    def test_linen_closes_around_cushions_below_shutter(self):
        cloth = Mesh()
        hab._linen(cloth)
        hab._jacket(cloth)
        fabric = triangles(cloth)
        leaf = triangles(cabin.shade()).reshape(-1,3)
        # Only the lowest two leaves can reach the pillow or garment.
        for i in range(4):
            side = -1.203+.0284*i+leaf[:,1].min()
            bottom = 1.69-.345*i+leaf[:,2].min()
            crossing = fabric[fabric[:,:,2].max(axis=1)>=bottom]
            if len(crossing):
                self.assertLess(crossing[:,:,1].max(),side-.001)
        for x,y,z in ((3.24,-1.42,.64),(3.103,-1.79,.626),(3.376,-1.339,.625),
                      (2.245,-1.864,.579),(2.423,-1.212,.58),(1.917,-1.436,.575)):
            self.assertGreater(len(segment_hits(fabric,np.array((x,y,1.)),np.array((x,y,z)))),0)

    def test_weather_page_and_workbench_sightlines(self):
        for eye,centre,right,size in (
            ((1.444,-.194,1.63),hab._berth_reader(Mesh()),np.array((-.8480481,-.52991926,0.)),(.314,.314)),
            ((1.42,-.112,1.55),hab._berth_reader(Mesh()),np.array((-.8480481,-.52991926,0.)),(.314,.314)),
            ((.527,.071,1.59),np.array((.572,-1.134,1.432)),-cabin.X,(.64,.4))):
            near = self.shell[np.abs(self.shell[:,:,0].mean(axis=1)-centre[0])<.88]
            np.testing.assert_allclose(hab._berth_reader(Mesh()),(1.883315,-.884473,1.222),atol=1.e-6)
            for u in (.012,.263,.755,.988):
                for v in (.014,.5,.847,.984):
                    target = centre + right*(u-.5)*size[0]+cabin.Z*(.5-v)*size[1]
                    self.assertEqual(len(segment_hits(near,np.asarray(eye),target)),0,(eye,u,v))



if __name__ == "__main__":
    unittest.main()

