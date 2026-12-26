"""Street planning, fitted branches and physical high-rise shell contracts."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import crowns, podia, promenade, walkways
from Tools.sites.city_gen_v2.districts.podia import forecourt, leases, shells, survey
from Tools.sites.city_gen_v2.quarters.plan import Axis
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal import import_meridian_podia as receiver
from Tools.tests.source_models import needs_models


def lobbies():
    for i, key in enumerate(sorted(survey.HOSTS)):
        yield leases.Lobby(99+i, 172, key, "east_foundry", (125., -217., 23., i*63.5))


class Platforms(unittest.TestCase):
    def test_mouths_only_on_reachable_ground(self):
        lobby = next(lobbies())
        x, y = lobby.section.x, lobby.section.y
        pavement = s.box(-x-12., -y, x+12., y+12.).difference(s.box(-x-2., -y-2., x+2., y+2.))
        district = SimpleNamespace(lanes=SimpleNamespace(region=pavement),
                                   site=SimpleNamespace(axis=lobby.axis))
        doors = list(forecourt.mouths(lobby, district))
        self.assertEqual([i for i,p in doors], [0,1,3])
        self.assertTrue(all(pavement.buffer(-.35).covers(s.Point(p)) for _,p in doors))
        district.lanes.region = s.box(x+9., -4., x+10., 4.)
        self.assertEqual(list(forecourt.mouths(lobby, district)), [])

    def test_turns_through_every_shop(self):
        for lobby in lobbies():
            document = leases.branches(lobby)
            self.assertEqual(list(lobby.placements()), document["placements"])
            routes = document["walks"]
            self.assertEqual(len(document["counters"]), len(lobby.tenants()))
            self.assertGreaterEqual(len(document["counters"]), 10)
            self.assertEqual(len(routes), len(document["labels"]))
            arms = {i: walkways._points(r) for i,r in enumerate(routes) if r[1] in (14,15)}
            origin = lobby.xyz(0.,0.)
            seen = walkways._flood(arms, origin)
            self.assertEqual(seen, {p for points in arms.values() for p in points})
            for x,y in lobby.portals():
                self.assertIn(lobby.xyz(x,y), seen)
            for place in document["activity"]:
                k = place["walk"]
                self.assertEqual(routes[k][1],14)
                self.assertEqual(place["block"],lobby.bid)
                self.assertIn(tuple(place["slots"][0]["approach"]), arms[k])
            for i,key in document["counters"]:
                self.assertEqual(routes[i][1],4)
                self.assertTrue(document["labels"][i].startswith(key))
                self.assertEqual(len(walkways._points(routes[i])),2)

    def test_append_keeps_old_offsets_and_service_rows(self):
        host = next(lobbies())
        interior = leases.branches(host)
        source = deepcopy(interior)
        job = dict(bid=host.bid, placements=interior["placements"], labels=["old"],
                   walks=[[host.bid,15,0,0,0,1,0,0]], counters=[], activity=[])
        neck = np.asarray([host.xyz(*host.portals()[0]), [1.,0.,0.]])
        podia.append(job,interior,[("threshold",neck)])
        self.assertEqual(source,interior)
        self.assertEqual(len(job["walks"]),len(job["labels"]))
        self.assertEqual(job["walks"][-1], [host.bid,15,*neck.flat])
        self.assertEqual(job["activity"][0]["walk"],1)
        self.assertEqual(job["counters"][0][0],2)

    def test_keep_original_tenants_and_reject_changed_suffix(self):
        a,b = list(lobbies())[:2]
        local, shared = list(a.placements()), list(b.placements())
        ordinary = [deepcopy(local[1])]
        tail = [['municipal_arch',[2.,3.,4.,0.]]]
        actors = ordinary + local
        doc = dict(assemblies=[dict(block=a.bid,placements=list(actors))],
                   parts=[{"id":x} for x in (a.light()[0],b.light()[0],"old")],
                   placements=actors+tail+shared)
        # Put the second host outside the local blocks.
        from dataclasses import replace
        podia.mark(doc,[a,replace(b,bid=500)],shared,jobs=[dict(bid=a.bid)])
        # Simulate the subsequently appended skybridge hosts.
        doc["placements"].extend(tail)
        damaged = deepcopy(doc)
        damaged["placements"][-2][1][0] += .03
        with self.assertRaises(ValueError):
            podia.strip(damaged)
        podia.strip(doc)
        self.assertEqual(doc["placements"], ordinary+tail+tail)
        self.assertEqual(doc["assemblies"][0]["placements"],ordinary)
        self.assertEqual(doc["parts"],[dict(id="old")])

    def test_landmark_bank_is_shared_even_when_the_landmark_has_an_assembly(self):
        from dataclasses import replace

        local, other = list(lobbies())[:2]
        landmark = replace(other, bid=701)
        leases = list(local.placements())
        shared = list(landmark.placements())
        original = [['nl41_cape06', [float(i), 3., 4., 0.]] for i in range(len(shared))]
        doc = dict(assemblies=[dict(block=701, placements=list(original)),
                               dict(block=local.bid, placements=list(leases))],
                   parts=[dict(id=h.light()[0]) for h in (local, landmark)],
                   placements=original+leases+shared)
        podia.mark(doc, [landmark, local], shared, jobs=[dict(bid=local.bid)])
        self.assertEqual([row[2] for row in doc["tower_banks"]], [local.bid, None])
        self.assertEqual(doc["placements"], original+leases+shared)
        podia.strip(doc)
        self.assertEqual(doc["placements"], original)
        self.assertEqual(doc["assemblies"][0]["placements"], original)

    def test_private_batch_does_not_rewrite_the_skyline(self):
        self.assertFalse(podia.changed([{"bid":87}]))
        expected = {*survey.HOSTS, *podia.portico.FAMILIES, podia.aspire.KEY, podia.ziggurat.shaft.HOST}
        self.assertEqual(podia.changed([{"bid":112},{"bid":87}]), expected)
        self.assertLessEqual(expected, receiver.SOURCES.keys())
        self.assertNotIn("urb_dense_midrise_row_48m", expected)

    def test_scene_route_respects_body_width(self):
        from Tools.sites.city_gen_v2.districts.podia import joint
        starts = list(joint._endpoints((0.,0.,0.), np.array([0.,1.]),
            [(-.08,-1.,0.), (0.,2.,0.), (0.,2.15,0.), (1.,23.,0.)], 6.))
        self.assertEqual(starts, [(0.,2.,0.),(-.08,-1.,0.)])

    def test_close_neighbours_do_not_choose_the_same_roof(self):
        site = SimpleNamespace(pose=(0.,0.,9.,95.), row=215, key="A")
        local = SimpleNamespace(industry=.12, wealth=.83, trade="quay")
        a = crowns.rank(site,local,[])
        self.assertEqual(crowns.rank(site,local,[]),a)
        self.assertNotEqual(crowns.rank(site,local,[(site,a[0])])[0], a[0])


class Rebuild(unittest.TestCase):
    @needs_models("districts/meridian_survey")
    def test_paired_shells_and_replay_after_build(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=shells.generate(root)
            data=dict(required=["/Game/Act"], package_count=1)
            receiver.attach(data,folder)
            path=root/"layout.json"
            path.write_text(json.dumps(data))
            parts=receiver.validate(folder,path)
            self.assertEqual(len(parts),len(receiver.SOURCES))
            self.assertEqual(data["package_count"],1+2*len(parts))
            for p in parts:
                self.assertGreater(p["collision_triangles"],0)
                if p["id"] in {"urb_dense_midrise_row_48m", "rf3_cracker_monolith_150m", "cdi_diagrid_corporate_midrise_32m", "cdi_cylindrical_atrium_tower_32m"}:
                    self.assertEqual(p["windows"], 0)
                else:
                    self.assertGreater(p["windows"], 0)
                self.assertEqual(p["survey"],receiver.SOURCES[p["id"]])
            with self.assertRaises(ValueError):
                receiver.attach(data,folder)
            data["tower_refits"]["receipt"]="0"*64
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                receiver.validate(folder,path)

    @needs_models("districts/meridian_survey")
    def test_roof_feet_contact_every_retained_tower(self):
        for key,roof in crowns.ROOFS.items():
            path=receiver.SOURCE.parent/"meridian_survey"/(key+".glb")
            faces=read_triangles(path.read_bytes())
            obstacles=roof.survey(faces)
            high=faces.copy()
            high[:,:,2]+=.015
            with self.assertRaises(ValueError):
                roof.survey(high)
            built=shells.build(path).mesh
            visual=np.concatenate([v for (i,k),v in built.triangles().items() if i>=0])
            roof.survey(visual)
            self.assertGreater(len(obstacles),0)


if __name__ == "__main__":
    unittest.main()
