"""Physical contracts of the installed Mos Karris decorative layer."""
from __future__ import annotations

from collections import Counter
from hashlib import sha1,sha256
import json
import math
import unittest

import numpy as np

from .test_modular_geometry import inspect
from ..sites.city_gen_v2.kharis_craft import (build,objects,homes,survey,bastion,
                                                siting,bazaar,ceilings,platework,gateway)
from ..sites.city_gen_v2.kharis_medina import MANIFEST,SIDECARS
from ..sites.city_gen_v2.wall_walk.survey import source
from ..unreal.import_kharis_craft import validate,REQUIRED
from ..world.orbital_decks.clearance import intersects
from ..world.orbital_decks.deck_survey import mesh,local_triangles,runtime_row,corners


def model(name):
    return build.KIT/("kh01_"+name+".glb")


def bounds(item,x,y,z,yaw,width=1.):
    """The fitted room details are mounted against cardinal walls."""
    c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
    if min(abs(s),abs(c))>1.e-6:
        raise ValueError("Expected room-aligned furniture")
    rotation=np.array([[c,s,0],[-s,c,0],[0,0,1]])
    xyz=np.array([item["bounds_min"],item["bounds_max"]])*[width,1.,1.]@rotation+[x,y,z]
    return xyz.min(0),xyz.max(0)


class KharisCraft(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kit=validate(build.KIT)
        cls.data=json.loads(build.OUT.read_text())
        cls.rows=cls.data["instances"]
        cls.units=homes.catalog()[1]
        cls.adobe=homes.catalog()[2]
        cls.names=[k.removeprefix("kh01_") for k in cls.data["block_part_ids"]]
        cls.records=dict(zip(cls.names,cls.kit))

    def test_only_decorative_changes(self):
        data=self.data
        self.assertEqual(set(data),{"schema","site","base_seed","interiors_sha1","anchors","required",
                                    "block_part_ids","blocks","instances","homes"})
        self.assertEqual(data["schema"],"mos_karran_craft_v1")
        self.assertEqual(data["site"],"mos_karran_v2")
        self.assertEqual(data["base_seed"],202612)
        self.assertEqual(data["interiors_sha1"],sha1((SIDECARS/MANIFEST).read_bytes()).hexdigest())
        self.assertEqual(data["block_part_ids"],[p["id"] for p in self.kit])
        self.assertEqual(set(data["block_part_ids"]),REQUIRED)
        self.assertEqual(len(REQUIRED),64)
        self.assertEqual(len(data["homes"]),1139)
        self.assertTrue(set(homes.RETAIN).isdisjoint(data["homes"]))
        for k,path,pkg in zip(data["block_part_ids"],data["blocks"],data["required"],strict=True):
            self.assertEqual(pkg,build.FOLDER+"/SM_"+k)
            self.assertEqual(path,pkg+".SM_"+k)
        self.assertTrue(all(len(v)==6 and v[1]==0 and all(math.isfinite(x)for x in v)for v in self.rows))

    def test_kit_budget_and_tangents(self):
        self.assertEqual({q.stem for q in build.KIT.glob("*.glb")},REQUIRED)
        self.assertLess(sum(f.stat().st_size for f in build.KIT.glob("*.glb")),40*1024*1024)
        self.assertLess(sum(r["triangles"] for r in self.kit),390000)
        usage=Counter(p[0]for p in self.rows)
        for r in self.data["homes"].values():
            usage.update(p[0]for p in r["fixed"])
            usage.update(p[2]for p in r["mounts"]+r["tables"])
        self.assertEqual(set(usage),set(range(len(self.kit))))
        for name,part in self.records.items():
            self.assertEqual(sum(inspect(model(name))),part["triangles"],name)
            self.assertFalse(part["moving"] or part["glass"] or part.get("collision_triangles"))
            self.assertEqual(len(part["materials"]),len(set(part["materials"])))

    def test_recompose_from_survey(self):
        # Re-run both broad phase and per-triangle obstruction tests
        # against the final Medina plus the water-guild and Wall Walk.
        actual=sha256(build.packed(build.layer()).encode()).hexdigest()
        self.assertEqual(actual,sha256(build.OUT.read_bytes()).hexdigest())
        scene=survey.street()
        anchors=self.data["anchors"]
        self.assertEqual(len(anchors),len({a[0]for a in anchors}))
        self.assertGreater(len(anchors),350)
        for i,name,*frame in anchors:
            r=scene["instances"][i]
            self.assertIn(len(r),(6,9))
            self.assertEqual((name,frame),(scene["block_part_ids"][r[0]],r[2:]))
        # Independently check pairs of decorative assemblies. The pieces
        # bolted to the same host can of course touch each other.
        lo,hi=survey.extents(self.rows,[corners(model(k))[0]for k in self.names])
        for i,row in enumerate(self.rows):
            for j in np.flatnonzero(np.all((lo[i]<hi)&(hi[i]>lo),axis=1)):
                self.assertEqual(row[2:],self.rows[j][2:])

    def test_districts_and_arch_facing(self):
        groups={}
        for n,_,*frame in self.rows:
            groups.setdefault(tuple(frame),set()).add(self.names[n])
        zones={}
        by_address={}
        for h in self.adobe:
            if h.entry not in groups:
                continue
            unit=groups[h.entry]
            by_address[h.name]=unit
            zones.setdefault(h.district,set()).update(unit)
            sign=[k for k in unit if k.startswith("plate_")]
            if sign:
                self.assertEqual(sign,["plate_"+platework.TRADES[h.trade]])
            self.assertLessEqual(len(unit),3)
            self.assertTrue(set(gateway.STYLES).issuperset(unit-{"cloth","sail","reeds","alloy"}-set(sign)))
        self.assertGreaterEqual(len(zones),6)
        self.assertGreater(len(by_address),300)
        self.assertEqual(by_address["medina_house_24172"],{"hearth","plate_rooms","reeds"})
        self.assertEqual(by_address["medina_house_01991"],{"saffron","plate_spice","sail"})
        self.assertEqual(by_address["medina_house_02106"],{"claret","plate_tea","cloth"})
        # The stairs on this corner physically block a full arch.
        self.assertEqual(by_address["medina_house_22300"],{"plate_parts"})
        self.assertNotIn("medina_gallery_02687",by_address)

    def assert_protected(self,name,boxes,above=-1.):
        t=mesh(model(name)).reshape((-1,3))
        points=t[t[:,2]>above]
        covered=np.logical_or.reduce([np.all((points>=a)&(points<=b),axis=1)for a,b in boxes])
        self.assertTrue(np.all(covered),name)

    def test_passages_and_sightlines(self):
        for k in gateway.STYLES:
            t=mesh(model(k))
            self.assertFalse(intersects(t,(-.966,-.6,-.4),(.966,.6,2.09)),k)
            self.assertFalse(intersects(t,(-.552,-.6,-.4),(.552,.6,2.517)),k)
            # Preserve the brass wall switch. The returns sit on the
            # adjacent jamb and extend down below the worn lower paving.
            self.assertFalse(intersects(t,(-1.89,-.6,.7),(-1.389,-.184,1.79)))
            for x in (-1.17,1.17):
                self.assertTrue(intersects(t,(x-.03,-.426,-.21),(x+.03,-.365,-.06)),k)
            self.assert_protected(k,siting.CHECKS["portal"],.451)
        for k in platework.TRADES.values():
            self.assert_protected("plate_"+k,siting.CHECKS["shield"])
        for k in ("reeds","cloth","sail","alloy"):
            self.assert_protected(k,siting.CHECKS["shade"])
            self.assertGreater(self.records[k]["bounds_min"][2],2.4)
        for name,_,_,checks in bazaar.TARGETS.values():
            self.assert_protected(name,checks)
        for name in ("valance","vault"):
            self.assertFalse(intersects(mesh(model(name)),(-1.861,-2.6,.0),(1.861,2.6,2.64)),name)
        keys={row[0]for row in self.data["anchors"]}
        self.assertTrue(keys.issuperset(bazaar.PRIORITY))

    def test_every_binding_has_an_existing_support(self):
        for h in self.adobe:
            u=h.data
            data=self.data["homes"][h.name]
            self.assertEqual(set(data),{"shell","survey","mounts","fixed","tables"})
            self.assertEqual(data["shell"],"fs_wall_arch_door_4m")
            details=u["structural_details"]
            self.assertEqual(data["survey"],[*u["origin"],u["yaw_deg"],len(u["props"]),len(details)])
            # The runtime parser filters incomplete objects, so those
            # would invalidate an index even on otherwise unchanged units.
            self.assertTrue(all(p.get("prop_id")for p in u["props"]))
            self.assertTrue(all(d.get("kind")and any(k in d for k in (
                            "local_aabb","local_center","world_center","world_pos","world_pos_m"))for d in details))
            self.assertLessEqual(len(data["fixed"]),6)
            if u["floor_count"]>1:
                self.assertFalse(data["fixed"])
            for key in ("mounts","tables"):
                self.assertEqual(len(data[key]),len({v[0]for v in data[key]}))
            for i,original,n in data["mounts"]:
                d=details[i]
                self.assertEqual(d["kind"],"medina_mount")
                self.assertEqual(d["material"],original)
                self.assertTrue(original.startswith("pp01_"))
                self.assertEqual(d["size_m"],[1.9,.255,1.24])
                item=self.kit[n]
                depth=-.123 if original in ("pp01_indigo","pp01_ochre") else -.255
                self.assertTrue(np.all(np.array(item["bounds_min"])>=[-.95,depth,-.62]))
                self.assertTrue(np.all(np.array(item["bounds_max"])<=[.95,.11,.62]))
            for i,original,n in data["tables"]:
                prop=u["props"][i]
                self.assertEqual(prop["part_id"],original)
                self.assertEqual(original,"arch_credenza_low")
                self.assertEqual(prop["scale"],1.)
                self.assertTrue(objects.clear_area(u,prop))
                self.assertIn(self.names[n],("fruit","carafe","souvenirs","linens"))

    def test_tabletop(self):
        # The credenza is not an empty tabletop. The existing permanent
        # raised objects, handles and both hinged ends must stay clear.
        for name in ("fruit","carafe","souvenirs","linens"):
            t=mesh(model(name))
            lo=t.min((0,1))
            hi=t.max((0,1))
            self.assertTrue(np.all(lo>=[-1.042,-.24,.802]))
            self.assertLessEqual(lo[2],.805)
            self.assertTrue(np.all(hi<=[1.042,.24,1.165]))
            for a,b in (((-.74,-.15,.804),(-.38,.15,1.217)),
                        ((.45,-.12,.803),(.82,.12,1.057))):
                self.assertFalse(intersects(t,a,b),name)


    def test_occupied_walls_and_overhead(self):
        counts=Counter()
        for h in self.adobe:
            u=h.data
            room=u["rooms"][0]
            data=self.data["homes"][h.name]
            floor=room["local_aabb"][2]
            boxes=[]
            def clear(lo,hi,ignore=None):
                for prop in u["props"]:
                    if prop is ignore:
                        continue
                    q=prop["local_aabb"]
                    self.assertLessEqual(min(np.minimum(hi,q[3:])-np.maximum(lo,q[:3])),.001,
                                         (h.name,prop["part_id"]))
                for a,b in boxes:
                    self.assertLessEqual(min(np.minimum(hi,b)-np.maximum(lo,a)),.003,h.name)
                boxes.append((lo,hi))
            ceiling=None
            for n,x,y,z,angle,w in data["fixed"]:
                k=self.names[n]
                self.assertTrue(.54<w<1.41)
                self.assertTrue(max(abs(x),abs(y),abs(z))<28.)
                if k.startswith(("cedar_","rail_")):
                    counts["overhead"]+=1
                    self.assertFalse(ceiling)
                    ceiling=k
                    self.assertTrue(ceilings.clear_above(u))
                    low=self.kit[n]["bounds_min"][2]+z
                    self.assertGreater(low-floor,2.20,h.name)
                    lamps=[d for d in u["structural_details"]if d["kind"]in (
                        "hanging_lantern","hanging_pendant")and d["room_id"]==room["room_id"]]
                    self.assertEqual(len(lamps),1)
                    self.assertLess(math.dist([x,y],lamps[0]["local_center"][:2]),.002,h.name)
                    underside=lamps[0]["local_center"][2]-.5*lamps[0]["size_m"][2]
                    self.assertGreater(low,underside+.05,h.name)
                    for p in u["props"]:
                        # Test the tallest kiosk and tank bounds against
                        # each triangle, allowing an additional carpet lift.
                        a=p["local_aabb"]
                        if a[5]+.034>low:
                            t=local_triangles(model(k),[0,0,x,y,z,angle])
                            self.assertFalse(intersects(t,a[:3],np.array(a[3:])+[0.,0.,.034]),h.name)
                elif k in ("sill","bond"):
                    counts["threshold"]+=1
                    matches=[]
                    for d in u["structural_details"]:
                        if d["kind"]!="medina_step":
                            continue
                        a,b,c=d["local_center"]
                        if math.dist([x,y,z],[a,b,c+.5*d["size_m"][2]])<.002:
                            matches.append(d)
                    self.assertEqual(len(matches),1)
                    self.assertLess(self.kit[n]["bounds_max"][2],.019)
                else:
                    counts["wall"]+=1
                    self.assertIn(k,("sands","cedars","chase"))
                    clear(*bounds(self.kit[n],x,y,z,angle,w))
            for i,_,n in data["mounts"]:
                d=u["structural_details"][i]
                clear(*bounds(self.kit[n],*d["local_center"],d["local_yaw_deg"]))
            for i,_,n in data["tables"]:
                p=u["props"][i]
                lo,hi=bounds(self.kit[n],*p["local_pos"],p["yaw_deg"]-u["yaw_deg"])
                clear(lo,hi+[.0,.0,.028],p)
        self.assertGreater(counts["overhead"],1000)
        self.assertGreater(counts["wall"],3900)
        self.assertGreater(counts["threshold"],1030)

    def test_three_bastions(self):
        kit=source().sources
        for key in bastion.HOUSES:
            data=self.data["homes"][key]
            u=self.units[key]
            self.assertFalse(data["tables"] or data["mounts"])
            self.assertEqual(data["fixed"],[[self.names.index(name),*pose]for name,pose in bastion.fittings(u)])
            t=np.concatenate([mesh(model(self.names[p[0]])) for p in data["fixed"]])
            for p in u["props"]:
                if p["room_id"]!=u["rooms"][1]["room_id"]:
                    continue
                pid=p["part_id"]
                row=runtime_row(pid,[0,0,*p["local_pos"],p["yaw_deg"]-u["yaw_deg"],.0,.0,p["scale"]])
                q=local_triangles(kit[pid],row)
                lo,hi=q.min((0,1)),q.max((0,1))
                lo[2]+=.024
                hi[2]+=.044
                self.assertFalse(intersects(t,lo,hi),(key,pid))
            # Public cage lift including its throat, cellar door, street
            # entrance and the full visible standing path between them.
            for a,b in (((-2.932,.66,.021),(-.47,4.25,2.65)),
                        ((-6.25,.59,.017),(-5.02,2.415,2.379)),
                        ((-5.433,-8.268,.025),(-2.835,-7.19,2.604)),
                        ((-4.981,-7.87,.038),(-3.103,1.153,2.303))):
                self.assertFalse(intersects(t,a,b),(key,a))


if __name__=="__main__":
    unittest.main()
