"""One radius for the baked city, and piers that follow the sea without moving."""
import json
import os
import unittest
from unittest import mock

from Tools.sites.city_gen_v2 import coastal_service as sea
from Tools.sites.city_gen_v2 import retide
from Tools.sites.city_gen_v2 import world_size
from Tools.sites.city_gen_v2.walkin_survey import ROOT


def docks(radius):
    data = json.loads((ROOT/"Content/Data/World/meridian_next_geometry.json").read_bytes())
    found = [dict(d) for c in data["chunks"] for d in c.get("berths",[])]
    old = {d["number"]: d.pop("ferry") for d in found}
    found.sort(key=lambda d: d["number"])
    with mock.patch.object(sea,"RADIUS_M",radius):
        sea.plan_slips(found)
        level = {}
        for d in found:
            p = sea.at(d,0.,-d["ferry"]["launch"])
            level[d["number"]] = p[2]-sea.tide(*p[:2])
    return found,old,level


class WorldSize(unittest.TestCase):
    def test_radius_comes_from_the_header(self):
        self.assertEqual(world_size.radius("Arden",full=False),640000.)
        self.assertEqual(world_size.radius("Arden",full=True),1000000.)
        self.assertEqual(world_size.radius("Kharis",full=False),380000.)
        for value,size in (("0",640000.),("1",1000000.)):
            with mock.patch.dict(os.environ,{world_size.SWITCH:value}):
                self.assertEqual(world_size.radius(),size)
        with mock.patch.dict(os.environ,{world_size.SWITCH:"yes"}), self.assertRaises(ValueError):
            world_size.radius()

    def test_old_size_gives_the_installed_piers(self):
        found,old,_ = docks(640000.)
        self.assertEqual(len(found),9)
        for d in found:
            new = dict(d["ferry"])
            self.assertEqual(new.pop("plan_drop"),new["drop"])
            self.assertEqual(new,{k: v for k,v in old[d["number"]].items() if k != "plan_drop"},d["label"])

    def test_full_size_moves_nothing_sideways(self):
        found,old,level = docks(1000000.)
        for d in found:
            f,g = d["ferry"],old[d["number"]]
            for k in ("edge","stair_x","run","end","launch","gates","express"):
                self.assertEqual(f[k],g[k])
            self.assertAlmostEqual(level[d["number"]],sea.FREEBOARD,delta=.012 if f["drop"]!=f["plan_drop"] else sea.SLACK)
            steps = list(sea.stair_profile(f["drop"],f["plan_drop"]))
            self.assertAlmostEqual(steps[-1][1],f["run"],delta=.001)
            self.assertAlmostEqual(steps[-1][2],-f["drop"],delta=1e-6)
            self.assertTrue(.08 <= f["drop"]/len(steps) <= .166,(d["label"],f["drop"]/len(steps)))

    def test_everything_on_a_pier_rises_with_it(self):
        """The installed city against the functions which first placed these things, in the sea of the full planet."""
        with mock.patch.object(sea,"RADIUS_M",1000000.):
            found,_,_ = docks(1000000.)
            walks,people,lamps = [],[],[]
            sea.public_piers(found,lambda *a: people.append(a[1]),lambda p,*a: lamps.append(p),walks,{})
        site = json.loads((ROOT/retide.PLACE).read_bytes())
        near = lambda p,rows: min(max(abs(a-b) for a,b in zip(p,q)) for q in rows)
        for made,rows in ((people,[r["point"] for r in site["npc_spots"]]),(lamps,[r["point"] for r in site["lights"]])):
            for p in made:
                self.assertLess(near(p,rows),.012)
        old = {r["name"]: r["points"] for r in site["walk_paths"]}
        self.assertEqual(len(walks),10)
        for r in walks:
            if r["name"]=="ferry_1":  # Crown Quay stays, and its walk was replaced later
                continue
            for p in r["points"]:
                self.assertLess(near(p,old[r["name"]]),.012,r["name"])

    def test_a_finished_city_is_not_lifted_twice(self):
        with mock.patch.object(sea,"RADIUS_M",1000000.), self.assertRaisesRegex(ValueError,"already stands"):
            retide.build()

    def test_every_pier_but_the_nearest_rises(self):
        docs = json.loads((ROOT/retide.GEOMETRY).read_bytes())
        plan = retide.berths(docs)
        now = [{**d,"ferry": dict(d["ferry"])} for d in plan]
        with mock.patch.object(sea,"RADIUS_M",1000000.):
            sea.plan_slips(now)
        lift = retide.Lift(plan,now)
        self.assertEqual(len(lift.piers),8)
        self.assertTrue(all(0. < rise < 3.4 for _,rise,_ in lift.piers),[r for _,r,_ in lift.piers])


if __name__ == "__main__":
    unittest.main()
