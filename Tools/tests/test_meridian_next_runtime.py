"""Contract tests for the playable, opt-in Meridian site and its generated kit.

Tests inspect shipping data rather than building a second synthetic scene.
The final two checks also exercise the optional local GLBs. On a clean clone
run the chunk compiler to enable those checks.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import struct
import tempfile
import unittest

import numpy as np
from scipy.spatial import cKDTree

from Tools.sites.city_gen_v2.build_meridian_next_chunks import DEFAULT_OUT, SLOTS
from Tools.sites.city_gen_v2.chunk_mesh import ChunkMesh, subtract_plazas
from Tools.sites.city_gen_v2.city_profile import meridian_shore_y
from Tools.sites.city_gen_v2.next_rail import MAX_GRADE
from Tools.sites.city_gen_v2.next_routes import SURVEY, transform
from Tools.sites.city_gen_v2.surface_validation import surface_delta
from Tools.sites.city_gen_v2.walkin_survey import INTERACTIONS, read_triangles

CONTENT = Path(__file__).resolve().parents[2] / "Content"
PLACES = CONTENT / "Places"
WORLD = CONTENT / "Data" / "World"
KIT = DEFAULT_OUT / "meridian_next_chunks_kit_manifest.json"


def load(path):
    return json.loads(path.read_text())


def ground_at(field, points):
    h = np.array(field["heights_m"]).reshape((field["grid_h"], field["grid_w"]))
    origin = np.array([field["origin_x_m"], field["origin_y_m"]])
    p = (np.asarray(points)[:, :2]-origin)/field["grid_res_m"]
    i, j = np.floor(p.T).astype(int)
    u, v = p.T-[i, j]
    return (h[j,i]*(1-u)+h[j,i+1]*u)*(1-v)+(h[j+1,i]*(1-u)+h[j+1,i+1]*u)*v


class MeridianNextRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = load(PLACES / "meridian_next_v2.json")
        cls.units = load(PLACES / "CityInteriors" / "meridian_next_v2_interior_manifest_v2.json")["full_shells"]
        cls.geometry = load(WORLD / "meridian_next_geometry.json")
        cls.envelopes = load(WORLD / "meridian_next_interiors_envelope.json")["envelopes"]
        cls.chunks = cls.geometry["chunks"]
        cls.traffic = cls.site["high_line"]

    def test_only_actual_fare_readers_displace_the_generic_browse_stance(self):
        # An ambient character occupying the kiosk_front stance physically
        # covers the keyboard and can steal the player's travel interaction.
        contacts = [t["reader"] for t in self.traffic["transfers"]+self.traffic["ferry_transfers"]]
        machine = self.site["block_part_ids"].index("mktr_ticket_holo_kiosk_2m")
        centres = [[x,y,z+1.38] for k,_,x,y,z,*rest in self.site["instances"] if k==machine]
        protected = [p for p in centres if min(math.dist(p,g) for g in contacts)<=.55]
        self.assertEqual(len(protected),30)
        self.assertEqual(len(centres)-len(protected),155)
        for marker in ("next_ticket_gate","next_ferry"):
            point = self.site["player_spots"][marker]["point"]
            self.assertEqual(sum(math.dist(p[:2],point[:2])<=2.77 for p in protected),1)
        source = CONTENT.parent/"Source/SpaceGame/Private"
        site = (source/"SpaceSite.cpp").read_text()
        self.assertLess(site.index("FSpaceMeridianTransit::Build"),site.index("UsesTicketKioskAt(JsonPosM)"))
        self.assertIn("bSmartObjectDefsLoaded && !bTransitMachine",site)
        use = (source/"SpaceCharacter.cpp").read_text().split("void ASpaceCharacter::FindFocus(",1)[1]
        self.assertLess(use.index("LineTraceSingleByChannel"),use.index("SweepSingleByChannel"))
        self.assertLess(use.index("SweepSingleByChannel"),use.index("SpaceTalkFocus::Cost"))

    def test_station_cut_preserves_grade_and_excludes_nonphysical_trim(self):
        # Exercise axis conversion and signed winding even without cached kit
        # binaries. The cut must not remove an elevated walkway overhead.
        mesh = ChunkMesh(SLOTS)
        for z in (0., 8.):
            mesh.face([(-4., -3., z-.2), (4., -3., z+.2), (4., 3., z+.2), (-4., 3., z-.2)], 0)
        mesh.face([(-2., -1., .8), (2., -1., .8), (2., 1., .8), (-2., 1., .8)], 1, collide=False)
        offset = [201., 394., 5.]
        subtract_plazas(mesh, [{"origin": offset, "ring": [(200.,393.), (202.,393.),
                                                             (202.,395.), (200.,395.)]}], offset)
        with tempfile.TemporaryDirectory() as output:
            folder = Path(output)
            manifest = mesh.export("walkup", folder)
            self.assertGreater(manifest["tris"], manifest["collision_tris"])
            tiles = read_triangles((folder / manifest["collision_glb"]).read_bytes())
            hits = surface_delta([[0., 0., 0.], [0., 0., 8.], [-1.5, 0., -.075], [1.5, 0., .075]], [tiles])
            self.assertTrue(np.isneginf(hits[0]))
            np.testing.assert_allclose(hits[1:], 0., atol=1e-5)

    def test_runtime_inventory(self):
        site = self.site
        self.assertEqual(len(site["blocks"]), len(set(site["block_part_ids"])))
        self.assertEqual(site["counts"]["total_instances"], len(site["instances"]))
        self.assertEqual(site["counts"]["enterable_buildings"], len(self.units))
        self.assertEqual(self.geometry["version"], site["version"])
        self.assertEqual(len(self.chunks), 33)
        for i, chunk in enumerate(self.chunks):
            row = site["instances"][i]
            self.assertEqual(chunk["origin"], row[2:5])
            self.assertEqual(chunk["chunk_id"], f"meridian_next_chunk_{i:02d}")
            self.assertEqual(row[5], 0)
            self.assertEqual(site["blocks"][row[0]], chunk["ue_block_path"])
        self.assertGreaterEqual(len(site["npc_spots"]), 50)
        self.assertGreaterEqual(len({p["role"] for p in site["npc_spots"]}), 10)
        self.assertGreaterEqual(len(site["walk_paths"]), 1200)
        self.assertGreaterEqual(len(site["lights"]), 800)
        for item in site["walk_paths"]:
            self.assertGreaterEqual(len(item["points"]), 3)

    def test_surveyed_doorways_and_room_contents(self):
        units = self.units
        self.assertEqual(len(units), len(self.envelopes))
        self.assertEqual(len(units), len({u["unit_id"] for u in units}))
        self.assertGreaterEqual(len(units), 2200)
        self.assertGreaterEqual(sum("_interior_" in u["parent_part_id"] for u in units), 950)
        self.assertGreaterEqual(len({u["archetype"] for u in units}), 30)
        self.assertGreaterEqual(sum(bool(u["interior_doors"]) for u in units), 300)
        self.assertGreaterEqual(sum(u["floor_count"] > 1 for u in units), 650)
        instances = {(self.site["block_part_ids"][r[0]], *r[2:6]) for r in self.site["instances"]}
        props = {v["part_id"] for v in load(INTERACTIONS)["props"]}
        survey = load(SURVEY)
        prop_ids = set()
        for unit, envelope in zip(units, self.envelopes):
            p, angle, pid = unit["origin"], unit["yaw_deg"], unit["parent_part_id"]
            self.assertIn((pid, *p, angle), instances)
            self.assertEqual(pid, envelope["part_id"])
            self.assertEqual(p, envelope["center_xyz"])
            self.assertFalse(envelope["roof_dome_overlap"])
            self.assertGreater(envelope["reachable_inside_m2"], 12.)
            door = unit["flush_street_doorway"]
            self.assertIn(door["local_pos"], [e["pos"] for e in survey[pid]["entries"]])
            self.assertEqual(transform(p, angle, door["local_pos"]), door["world_pos"])
            self.assertEqual(door["world_pos"], envelope["door_world_xyz"])
            self.assertAlmostEqual(math.hypot(*door["world_normal"]), 1., places=5)
            # An off-centre approach is common around furniture, but the
            # player's shoulder must fit entirely inside the opening.
            route = envelope["route_to_pavement"]
            self.assertGreater(len(route), 2)
            self.assertLess(math.dist(door["world_pos"], route[0]) + .47, door["width_m"]*.5)
            rooms = {r["room_id"]: r for r in unit["rooms"]}
            self.assertEqual(len(rooms), unit["floor_count"])
            for room in rooms.values():
                lo, hi = room["local_aabb"][:3], room["local_aabb"][3:]
                self.assertTrue(all(b > a+1.95 for a, b in zip(lo, hi)))
                self.assertGreater(room["lighting"]["lumens"], 0)
            for prop in unit["props"]:
                self.assertNotIn(prop["prop_id"], prop_ids)
                prop_ids.add(prop["prop_id"])
                self.assertIn(prop["part_id"], props)
                self.assertEqual(rooms[prop["room_id"]]["floor_idx"], prop["floor_idx"])
                self.assertEqual(transform(p, angle, prop["local_pos"]), prop["world_pos"])
        self.assertGreater(len(prop_ids), 3500)

    def test_arrivals_and_market_are_connected(self):
        docks = [d for c in self.chunks for d in c.get("berths", [])]
        pads = self.site["pads"]
        self.assertEqual(len(pads), 12)
        self.assertEqual(len(docks), 9)
        for dock in docks:
            pad = pads[dock["number"]-1]
            self.assertEqual(pad["centre"], dock["centre"])
            self.assertAlmostEqual(math.hypot(*pad["nose"]), 1., places=5)
            self.assertLess(pad["centre"][1], meridian_shore_y(pad["centre"][0]))
        shops = [u for u in self.units if u["district"] == "crown_quay"]
        self.assertEqual(len(shops), 16)
        self.assertEqual(len({u["archetype"] for u in shops}), 16)
        for unit in shops:
            x, y, z = unit["origin"]
            self.assertLess(y, meridian_shore_y(x))
            self.assertLessEqual(unit["footprint_m"][2], 18.1)
            self.assertLess(math.dist(unit["origin"], pads[0]["centre"]), 150.)
            self.assertAlmostEqual(z, pads[0]["centre"][2] + .116)
        for spot in ("arrivals", "scifi_grand_promenade", "next_cafe", "next_customs",
                     "next_bazaar", "medbay", "hab_lobby", "grand_transit_concourse"):
            self.assertIn(spot, self.site["player_spots"])

    def test_terrace_field_cannot_cover_roads_doors_or_subway_stairs(self):
        f = self.site["terrace_field"]
        self.assertEqual(len(f["heights_m"]), f["grid_w"] * f["grid_h"])
        self.assertEqual(len(f["weights"]), len(f["heights_m"]))
        self.assertEqual((min(f["weights"]), max(f["weights"])), (0, 255))
        points = [p for e in self.envelopes for p in e["route_to_pavement"]]
        points += [r[k] for c in self.chunks for r in c["streets"] for k in ("p0", "p1")]
        delta = ground_at(f, points) - np.array(points)[:, 2]
        self.assertLess(delta.max(), -.3)
        pits = [a for c in self.chunks for a in c.get("station_aprons", []) if a["underground"]]
        self.assertGreaterEqual(len(pits), 16)
        for pit in pits:
            points = [pit["origin"][:2], *pit["ring"]]
            self.assertLess(max(ground_at(f, points)), pit["origin"][2]-7.2)

    def test_rail_is_exactly_on_the_cooked_centerline(self):
        lines = self.traffic["lines"]
        self.assertEqual(len(lines), 6)
        self.assertGreaterEqual(sum(v["pairs"]*2 for v in lines), 24)
        segments, points = {}, {}
        for c in self.chunks:
            for rail in c["rail_splines"]:
                index, p = rail["route_id"], rail["points"]
                for a, b in zip(p, p[1:]):
                    segments.setdefault(index, set()).add((*a[:3], *b[:3]))
                for q in p:
                    key = (index, *q[:3])
                    self.assertEqual(tuple(q[5:7]), points.setdefault(key, tuple(q[5:7])))
        earlier = []
        for line in lines:
            track = np.asarray(line["track"])
            expected = {(*a, *b) for a, b in zip(track, track[1:])}
            self.assertTrue(expected == segments[line["id"]], line["id"])
            tree = cKDTree(track[:, :2])
            for other, xy in earlier:
                contact = tree.sparse_distance_matrix(other, 12., output_type="coo_matrix")
                if contact.nnz:
                    self.assertGreater(np.min(track[contact.row, 2] - xy[contact.col, 2]), 7.1)
            earlier.append((tree, track))
            grade = np.diff(track[:, 2])/np.linalg.norm(np.diff(track[:, :2], axis=0), axis=1)
            self.assertLess(abs(grade).max(), MAX_GRADE + .001)
            for hub in self.site["stage5_elevated_train_report"]["transit_hub_records"]:
                near = tree.query_ball_point(hub["xy"], 25.)
                if near:
                    self.assertGreater(min(track[near, 2]), hub["ground_z"]+19.)

    def test_train_interpolation_has_no_jumps_or_terminal_overshoot(self):
        for line in self.traffic["lines"]:
            t, s, v = np.array(line["motion"]).T
            dt, ds = np.diff(t), np.diff(s)
            self.assertGreater(dt.min(), 0.)
            self.assertGreaterEqual(ds.min(), 0.)
            self.assertLessEqual(v.max(), 30.)
            self.assertLess((abs(np.diff(v))/dt).max(), 2.16)
            self.assertLess(abs(ds - .5 * dt * (v[1:] + v[:-1])).max(), .004)
            self.assertEqual(int(np.sum(ds == 0)), len(line["stops"]))
            length = np.sum(np.linalg.norm(np.diff(np.array(line["track"]), axis=0), axis=1))
            if line["closed"]:
                self.assertEqual(line["track"][0], line["track"][-1])
                self.assertAlmostEqual(length, s[-1], places=3)
                self.assertGreaterEqual(t[-1]/line["pairs"], 60.)
            else:
                self.assertGreater(min(s[0], length-s[-1]), 23.)
                self.assertEqual(line["pairs"], 1)

    def test_commuter_service_and_return_to_ship(self):
        stops = set(self.traffic["commuter_stops"])
        gates = self.traffic["transfers"]
        self.assertEqual(len(stops), 19)
        self.assertEqual(len(gates), len({tuple(g["reader"]) for g in gates}))
        for origin in stops:
            reached = {origin}
            for _ in range(len(stops)):
                reached.update(g["to"] for g in gates if g["from"] in reached)
            self.assertSetEqual(reached, stops)
        for key, destination in (("next_ticket_gate", "capitol"), ("next_return_gate", "crown_quay")):
            point = self.site["player_spots"][key]
            eye = np.array(point["point"]) + [0., 0., 1.66]
            forward = np.array(point["facing"])
            distance = [math.dist(g["reader"], eye) for g in gates]
            near = [g for g, d in zip(gates, distance) if d < 2.6]
            target = max(near, key=lambda g: np.dot(forward, g["reader"]-eye)/math.dist(g["reader"], eye))
            self.assertEqual(target["to"], destination)

    def test_departure_boards_name_actual_turnstiles(self):
        from Tools.sites.city_gen_v2.next_tickets import SHORT
        signs = [d for c in self.chunks for d in c.get("departure_signs", [])]
        maps = [d for d in signs if d["mount"] == "map"]
        self.assertEqual(len(maps), 2)
        stations = self.traffic["commuter_stops"]
        for board in maps:
            self.assertEqual([p["key"] for p in board["stations"]], stations)
        faces = [d for d in signs if d["mount"] in ("kiosk", "tram", "subway")]
        self.assertEqual(len(faces), len(self.traffic["transfers"]))
        for gate in self.traffic["transfers"]:
            panel = min(faces, key=lambda d: math.dist(d["base"][:2], gate["reader"][:2]))
            self.assertEqual(panel["base"][:2], gate["reader"][:2])
            self.assertEqual(panel["name"], SHORT[gate["to"]])
            self.assertEqual(panel["service"][:2], f"{stations.index(gate['to'])+1:02d}")
        platforms = [a for c in self.chunks for a in c.get("station_aprons", []) if a["underground"]]
        self.assertGreaterEqual(len(platforms), 17)
        self.assertGreaterEqual(min(a["origin"][2]-6. for a in platforms), 1.5)
        self.assertGreaterEqual(len([p for p in self.site["npc_spots"] if p["note"].endswith(" station")]), 18)

    def test_market_arcade_posts_leave_each_shop_accessible(self):
        from Tools.sites.city_gen_v2.geom2d import point_to_segment_dist
        from Tools.sites.city_gen_v2.market_arcade import BAYS, FOOT
        routes = [p["route_to_pavement"] for p in self.envelopes if p["district_id"] == "crown_quay"]
        markets = [m for c in self.chunks for m in c.get("markets", [])]
        self.assertEqual(len(markets), 2)
        labels = set()
        for market in markets:
            self.assertEqual(len(market["shops"]), 8)
            labels.update((s["code"], s["label"]) for s in market["shops"])
            for x in BAYS:
                for sign in (-1., 1.):
                    p = transform(market["origin"], market["yaw_deg"], (market["side"]*x, 25.+sign*FOOT, 0.))
                    for path in routes:
                        for a, b in zip(path, path[1:]):
                            d, *_ = point_to_segment_dist(*p[:2], *a[:2], *b[:2])
                            self.assertGreater(d, 1.23)
        self.assertEqual(len(labels), 16)
        self.assertTrue(labels.issubset({(m["code"], m["label"]) for c in self.chunks for m in c.get("markers", [])}))

    @unittest.skipUnless(KIT.is_file(), "Generate the local Meridian ground GLBs to test plaza floors")
    def test_collision_beneath_forecourt_props_and_every_smart_stand(self):
        from Tools.sites.city_gen_v2.baked_furniture import stand_points
        from Tools.sites.city_gen_v2.next_streetscape import StreetKit
        kit = StreetKit(self.site)
        report = self.site["streetscape"]
        self.assertEqual(sum(len(c.get("plinths", [])) for c in self.chunks), report["plinths"])
        rows = self.site["instances"][report["first_forecourt"]:]
        self.assertGreater(len(rows), 8000)
        # The newer quarters turn some of these pieces where they stand. Measure them as the game shows them.
        layout = load(PLACES / "meridian_next_quarters_v1.json")
        turned = {i: new for i, _, old, new in layout.get("fixture_refits", [])
                  if len(new) == 4 and new[3] != old[3] and math.dist(old[:3], new[:3]) < .6}
        probes, owner = [], []
        for i, row in enumerate(rows, report["first_forecourt"]):
            pid = self.site["block_part_ids"][row[0]]
            pose = turned.get(i, row[2:6])
            probes.append([pose[0], pose[1], pose[2]+kit.parts[pid][1][2]])
            owner.append((i, None))
            if pid in kit.defs:
                stands = list(stand_points(kit.defs[pid], pose[:3], pose[3], 1.))
                probes.extend(stands)
                owner.extend((i, n) for n in range(len(stands)))
        self.assertEqual(len(probes)-len(rows), report["forecourts"]["active_stands"])
        self.assertGreater(len(probes)-len(rows), 4500)
        probes.extend(p["point"] for p in self.site["npc_spots"] if p["note"].endswith(" station"))
        def bodies():
            for chunk in self.chunks:
                path = DEFAULT_OUT / (chunk["chunk_id"] + "_c.glb")
                yield read_triangles(path.read_bytes()).astype("f8") + chunk["origin"]
        delta = np.abs(surface_delta(probes, bodies())).ravel()
        # One vending kiosk has its glass to a wall in the city of December 2026, and its customer's place lies 10 cm
        # above the paving. The next quarters layout turns this kiosk; from then on nothing is excused here.
        waiting = set() if 54627 in turned else {(54627, 0)}
        for j in np.flatnonzero(~(delta < .087)):
            who = owner[j] if j < len(owner) else ("station", int(j-len(owner)))
            self.assertIn(who, waiting, f"{delta[j]:.3f} m off the floor")
            self.assertLess(delta[j], .101, who)

    @unittest.skipUnless(KIT.is_file(), "Generate the local Meridian ground GLBs to test physical floors")
    def test_player_route_probes_on_exported_collision_glbs(self):
        # Independent readback, using a different cadence from the planner.
        def bodies():
            for chunk in self.chunks:
                path = DEFAULT_OUT / (chunk["chunk_id"] + "_c.glb")
                yield read_triangles(path.read_bytes()).astype("f8") + chunk["origin"]

        probes = []
        for env in self.envelopes:
            p = env["route_to_pavement"]
            if env["district_id"] == "transit":
                p = p[1:]  # inside the aperture the station GLB owns the floor
            for a, b in zip(p, p[1:]):
                probes.extend(np.linspace(a, b, 1 + math.ceil(math.dist(a, b)/.56)))
        probes.extend(p["centre"] for p in self.site["pads"][:9])
        self.assertGreater(len(probes), 160000)
        delta = surface_delta(probes, bodies())
        self.assertLess(np.max(np.abs(delta)), .31)

    @unittest.skipUnless(KIT.is_file(), "Generate the local Meridian ground GLBs for import checks")
    def test_import_payload(self):
        kit = load(KIT)
        expected = [c["chunk_id"] for c in self.chunks] + self.geometry.get("waterfront_modules", [])
        self.assertEqual([m["id"] for m in kit["modules"]], expected)
        self.assertEqual(kit["total_chunks"], len(self.chunks))
        for module in kit["modules"]:
            for collision in (False, True):
                payload = DEFAULT_OUT / module["collision_glb" if collision else "glb"]
                raw = payload.read_bytes()
                tag, version, size, n, kind = struct.unpack_from("<4sIII4s", raw)
                self.assertEqual((tag, version, size, kind), (b"glTF", 2, len(raw), b"JSON"))
                gltf = json.loads(raw[20:20+n])
                self.assertEqual(len(gltf["meshes"]), 1)
                faces = 0
                for prim in gltf["meshes"][0]["primitives"]:
                    faces += gltf["accessors"][prim["indices"]]["count"] // 3
                    self.assertIn("POSITION", prim["attributes"])
                    if not collision:
                        self.assertTrue({"NORMAL", "TEXCOORD_0", "COLOR_0"} <= set(prim["attributes"]))
                self.assertEqual(faces, module["collision_tris" if collision else "tris"])


if __name__ == "__main__":
    unittest.main()
