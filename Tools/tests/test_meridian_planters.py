"""Measure the reusable crown geometry against the actual three planter hosts."""
from __future__ import annotations
import json
import struct
import unittest

import numpy as np

from ..sites.city_gen_v2.conservation import detail, planting, publish
from ..unreal.import_modular_kits import build_manifest_slot_lookup
from ..world.orbital_decks.deck_survey import mesh
from .test_modular_geometry import inspect


def bark(source, names):
    """Read the native wood primitive, excluding open-ended leaf cards."""
    data=source.read_bytes()
    doc=json.loads(data[20:20+struct.unpack_from("<I",data,12)[0]])
    primitives=doc["meshes"][0]["primitives"]
    if "materials" in doc:
        names=[doc["materials"][p["material"]]["name"] for p in primitives]
    if len(names)!=len(primitives):
        raise ValueError("Stale material assignments for "+source.name)
    counts=[doc["accessors"][p["indices"]]["count"]//3 for p in primitives]
    parts=np.split(mesh(source),np.cumsum(counts)[:-1])
    return np.concatenate([q for key,q in zip(names,parts) if "bark" in key.lower()])


def inside(wood, point):
    """Solid angle handles the overlapping closed limbs of the original host."""
    t=wood-point
    a,b,c=t[:,0],t[:,1],t[:,2]
    i,j,k=np.linalg.norm(t,axis=2).T
    numerator=(np.cross(a,b)*c).sum(1)
    denominator=i*j*k+(a*b).sum(1)*k+(b*c).sum(1)*i+(a*c).sum(1)*j
    winding=np.arctan2(numerator,denominator).sum()/(2*np.pi)
    return abs(winding)>.99


class MeridianPlanters(unittest.TestCase):
    def test_limb_anchors(self):
        lookup=build_manifest_slot_lookup()
        for kind in ("bay","olive"):
            part=detail.piece()
            starts=[]
            loft=part.loft
            def record(sections,*args):
                # Six-sided limbs root at the host. Five- and four-sided
                # branches fork from them within the new geometry.
                if len(sections[0])==6:
                    starts.append(np.mean(sections[0],axis=0))
                loft(sections,*args)
            part.loft=record
            planting.bay(part,kind=="olive")
            self.assertEqual(len(starts),9 if kind=="bay" else 5)
            for host,tree in planting.KINDS.items():
                if tree!=kind:
                    continue
                wood=bark(*lookup[host])
                for point in starts:
                    with self.subTest(host=host,point=point):
                        self.assertTrue(inside(wood,point))

    def test_installed_mesh(self):
        for kind,radius,limit in (("bay",1.95,.008),("olive",1.95,.0055)):
            with self.subTest(tree=kind):
                path=publish.KIT/("mf01_"+kind+".glb")
                # Also check normals and UV determinants after export.
                leaves,branches=inspect(path)
                self.assertLess(leaves+branches,11400)
                part=detail.piece()
                planting.bay(part,kind=="olive")
                groups=part.mesh.triangles()
                self.assertFalse(any(solid for slot,solid in groups))
                keys=sorted(groups)
                self.assertEqual([part.mesh.materials[i][0] for i,s in keys],
                                 ["MI_PBR_FoliageGreen","MI_PBR_WarmWood"])
                actual=mesh(path)
                np.testing.assert_array_equal(actual,np.concatenate([groups[k] for k in keys]))
                blades=actual[:leaves]
                edges=blades[:,1:]-blades[:,:1]
                areas=.5*np.linalg.norm(np.cross(edges[:,0],edges[:,1]),axis=1)
                self.assertLess(areas.max(),limit)
                self.assertGreater(blades[:,:,2].min(),2.14)
                xyz=actual.reshape(-1,3)
                r=np.linalg.norm(xyz[:,:2],axis=1)
                self.assertLess(r.max(),radius)
                # Low branches must stay directly over the planter.
                self.assertLess(r[xyz[:,2]<2.10].max(initial=0.),.58)


if __name__=="__main__":
    unittest.main()
