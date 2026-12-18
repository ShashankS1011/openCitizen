"""Reachable groups, mutual sightlines and stable resident positions."""
from __future__ import annotations

import json
import math
import unittest

import numpy as np

from Tools.sites.city_gen_v2 import neighbours
from Tools.sites.city_gen_v2.kharis_medina import APPROACHES, SIDECARS
from Tools.sites.city_gen_v2.medina_survey import SITE
from Tools.sites.city_gen_v2.walkin_survey import ROOT
from Tools.world.orbital_decks.deck_survey import MeshDirectory, Section


def load(path):
    return json.loads(path.read_text())


def pairs(site):
    posts=[p for p in site["npc_spots"] if p.get("social")]
    yield from zip(posts[::2],posts[1::2])


def paths(site):
    a,b=np.asarray([(a,b) for path in site["walk_paths"]
                    for a,b in zip(path["points"],path["points"][1:])]).transpose(1,0,2)
    d=b-a
    squared=np.maximum(1e-6,(d*d).sum(axis=1))
    def nearest(p):
        t=np.clip(((p-a)*d).sum(axis=1)/squared,0.,1.)
        v=a-p+d*t[:,None]
        return v[(v*v).sum(axis=1).argmin()]
    return nearest


class TestCityConversations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harbour=load(ROOT/"Content/Places/meridian_next_v2.json")
        cls.souk=load(SIDECARS/APPROACHES)
        cls.souk["pads"]=load(SITE)["pads"]

    def test_save_indices_and_generator_output(self):
        for site,seeded,extra,apply in ((self.harbour,141,8,neighbours.quay),(self.souk,120,10,neighbours.souk)):
            self.assertEqual(site["seeded_staff_count"],seeded)
            self.assertEqual(len(site["npc_spots"]),seeded+extra)
            self.assertEqual(len(list(pairs(site))),5)
            roster=[dict(q) for q in site["npc_spots"][:seeded]]
            apply(dict(site,npc_spots=roster))
            self.assertEqual(site["npc_spots"],roster)
        self.assertEqual(self.harbour["playability"]["staff"],149)
        self.assertEqual([i for i,q in enumerate(self.harbour["npc_spots"][:141]) if q.get("social")],[99,100])

    def test_shoulder_angle_and_distance_from_foot_traffic(self):
        for site in (self.harbour,self.souk):
            lanes=paths(site)
            for a,b in pairs(site):
                self.assertEqual(a["note"],b["note"])
                gap=math.dist(a["point"],b["point"])
                self.assertGreaterEqual(gap,1.3)
                self.assertLessEqual(gap,2.3)
                middle=np.mean([a["point"],b["point"]],axis=0)
                street=lanes(middle)
                self.assertLess(np.linalg.norm(street),5.,a)
                self.assertGreater(np.dot(np.add(a["facing"],b["facing"]),street),-.03,a)
                for actor,other in ((a,b),(b,a)):
                    p=actor["point"]
                    self.assertEqual(actor["pose"],"stand")
                    self.assertIn(actor["role"],{"worker","colonist","trader","scrapper","traveller","pilot","meridian_citizen_a"})
                    self.assertGreater(np.dot(actor["facing"],np.subtract(other["point"],p))/gap,.94)
                    self.assertGreater(np.linalg.norm(lanes(p)),1.12,actor)
                    for spot in site["npc_spots"]:
                        if spot not in (a,b):
                            self.assertGreater(math.dist(p,spot["point"]),1.70)
                    for pad in site["pads"]:
                        v=np.subtract(p[:2],pad["centre"][:2])
                        c,s=pad["nose"][:2]
                        self.assertGreater(max(np.abs(np.array(((c,s),(-s,c)))@v)-np.array(pad["size_m"])*.5),.74)

    def test_both_harbour_meshes_share_a_level_and_unobstructed_floor(self):
        scene=MeshDirectory()
        scene.sources.update({p.stem:p for p in (ROOT/"SourceAssets/generated/cities").glob("*/*.glb")})
        if "meridian_next_chunk_17" not in scene.sources:
            self.skipTest("Build the Meridian quay kit to survey the walking surface")
        site=self.harbour
        layer=load(ROOT/"Content/Places/meridian_next_concord_v1.json")
        ids=site["block_part_ids"]+layer["block_part_ids"]
        rows=site["instances"]+layer["instances"]
        for a,b in pairs(site):
            x,y,z=a["point"]
            # Include both harbour chunks, the civic frontage, the additive
            # Concord architecture and the nearby dressing and street stalls.
            group=[row for i,row in enumerate(rows)
                   if i in (14,17,33) or i>=len(site["instances"]) or math.dist(row[2:4],(x,y))<49.]
            local=dict(block_part_ids=ids,instances=group)
            for collision in (True,False):
                q=scene.project(local,Section((x-5,y-5,x+5,y+5),z,22),collision)
                for px,py,pz in np.linspace(a["point"],b["point"],19):
                    j,i=q.grid(px,py)
                    self.assertGreater(q.clear[j,i],.65,(a,collision))
                    self.assertAlmostEqual(q.elevation[j,i],pz,delta=.098,msg=a)


if __name__=="__main__":
    unittest.main()
