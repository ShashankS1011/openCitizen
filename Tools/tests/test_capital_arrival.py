"""Survey both capital starts and Highport Hangar 01, including visual-only clutter."""
from __future__ import annotations

import json
import math
from pathlib import Path
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from Tools.blender.ships_v7.wyvern_refit_mesh import Glb
from Tools.sites.city_gen_v2.sightlines import obstruction
from Tools.sites.city_gen_v2.winter_garden.survey import Volume
from Tools.world.orbital_decks import clearance as cc,deck_survey as ds

ROOT=Path(__file__).resolve().parents[2]
KIT=ROOT/"SourceAssets/generated"
REFIT=KIT/"ships_v7/wyvern_refit/wyvern_refit.glb"
HULL=KIT/"ships_v7/wyvern_v7/wyvern_v7_c.glb"
RAMP=HULL.parent/"parts/wyvern_v7_ramp_main_c.glb"
SERVICE=json.loads((ROOT/"Content/Ships/V7/wyvern_v7_report.json").read_text())
# Coordinates below use authoring Y (port). UE's positive Y points to starboard.
BASIN=((3.99,14.66),(4.94,14.17),(3.51,14.06),(5.04,14.74),(3.85,14.22))
QUAY=((-15.5,-12.245),(-15.5,12.245),(-15.5,-8.99),(-15.5,8.99))
HANGAR=tuple((-.38*32.,v*.38*32.) for v in (-.79,.79,-.58,.58))
TOE=np.array((SERVICE["ramp_foot"]["f"],SERVICE["ramp_foot"]["r"],0.))
HINGE=SERVICE["ramp"]["hinge_f"]
HEIGHT=SERVICE["gear_m"]+.01


def at_pad(name):
    path=name+".json" if name=="orbit_highport" else name+"_v2.json"
    site=json.loads((ROOT/"Content/Places"/path).read_text())
    base=site["pads"][0]
    xyz=np.asarray(base["centre"])
    normal=base["nose"]
    theta=math.atan2(normal[1],normal[0])
    c,s=math.cos(theta),math.sin(theta)
    rows=[]
    directory=ds.MeshDirectory(KIT/"cities/arden_meridian")
    for r in site["instances"]:
        pid=site["block_part_ids"][r[0]]
        delta=np.subtract(r[2:5],xyz)
        if name!="orbit_highport" and max(abs(delta[:2]))>(600. if pid.startswith("meridian_next_chunk") else 84.):
            continue
        x,y,z=delta
        rows.append([*r[:2],x*c+y*s,y*c-x*s,z,r[5]-math.degrees(theta),*r[6:]])
    return directory,dict(instances=rows,block_part_ids=site["block_part_ids"])


def refit_obstacles():
    # The wing tip and outboard fittings extend well beyond the collision
    # companion. Resolve each node into the same frame as the pad survey.
    mesh=Glb(REFIT)
    pieces=[]
    for node in mesh.doc["nodes"]:
        if "mesh" not in node:
            continue
        r=Rotation.from_quat(node.get("rotation",[0,0,0,1])).as_matrix()
        for p in mesh.doc["meshes"][node["mesh"]]["primitives"]:
            xyz=mesh.read(p["attributes"]["POSITION"])*node.get("scale",[1,1,1])
            at=xyz@r.T+node.get("translation",[0,0,0])
            q=at[:,[0,2,1]]*[1,-1,1]+[0.,0.,HEIGHT]
            t=q[mesh.read(p["indices"]).reshape((-1,3))]
            near=(t[:,:,2].min(1)<2.1)&(t[:,:,2].max(1)>.08)
            if np.any(near):
                pieces.append(t[near])
    return np.concatenate(pieces)


@unittest.skipUnless(HULL.exists() and RAMP.exists() and REFIT.exists(),"Export the Wyvern refit first")
class CapitalArrival(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.visible=refit_obstacles()
        cls.collision=ds.mesh(HULL)+[.0,.0,HEIGHT]

    def survey(self,name,points):
        directory,site=at_pad(name)
        for collision in (True,False):
            pad=Volume(directory,site,(-18.,-16.,-.52),(12.,18.,3.48),collision)
            for x,y in points:
                self.assertTrue(14.<math.hypot(x,y)<23.)
                a=(x,y,1.57)
                for b in (TOE+[.0,.0,.30],(HINGE,.0,HEIGHT+.71),(.0,.0,1.89),(6.16,.0,1.96)):
                    self.assertIsNone(obstruction(pad,site,a,b,collision))
            if name=="mos_karran" and not collision:
                # The old corner was inside the declared 44 m landing
                # volume, with a blast wall between the pilot and the ship.
                hit=obstruction(pad,site,(-15.5,-12.245,1.6),(.0,.0,1.89))
                self.assertIsNotNone(hit)
            pad.add(-1,self.collision if collision else self.visible)
            for x,y in points:
                start=np.array([x,y,.0])
                diff=start-TOE
                route=[start,TOE+4.35*diff/np.linalg.norm(diff),TOE+[0.,math.copysign(1.9,y),0.],TOE]
                for a,b in zip(route,route[1:]):
                    profile=cc.Profile(pad,site,cc.Rise(name,a,b,.872,0.,0.),collision)
                    for offset in (-.372,.0,.372):
                        q=profile.sample(offset,.061)
                        if np.min(q[:,4]-q[:,3])<1.90 or np.max(np.abs(q[:,3]))>.13:
                            p=q[(q[:,4]-q[:,3]).argmin()] if np.min(q[:,4]-q[:,3])<1.90 else q[np.argmax(np.abs(q[:,3]))]
                            self.fail(f"{name} collision={collision} from {x},{y} offset={offset} blocked at {p}")
                        self.assertLess(np.abs(np.diff(q[:,3])).max(),.175)
                for height in (1.48,1.62,1.75):
                    self.assertIsNone(obstruction(pad,site,(x,y,height),TOE+[.0,.0,.30],collision))
            ramp=ds.mesh(RAMP)+[0.,0.,HEIGHT]
            delta=ramp[:,:,0].min()-TOE[0]
            self.assertTrue(-.08<delta<.26)

    def test_highport_hangar(self):
        self.survey("orbit_highport",HANGAR)

    def test_mos_karris(self):
        self.survey("mos_karran",BASIN)

    def test_meridian_next(self):
        self.survey("meridian_next",QUAY)


if __name__=="__main__":
    unittest.main()
