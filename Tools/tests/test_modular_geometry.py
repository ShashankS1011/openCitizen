"""Rendered surfaces need a usable tangent basis. Only _c has no maps.

The procedural GLB writer uses a separate buffer view for each attribute.
Run against the exported files so rounding during export is covered too.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
import unittest

import numpy as np


BASE = Path(__file__).resolve().parents[2]/"SourceAssets/generated/loc_kit"


def inspect(path):
    data=path.read_bytes()
    end=20+struct.unpack_from("<I",data,12)[0]
    doc=json.loads(data[20:end])
    def attribute(index):
        a=doc["accessors"][index]
        v=doc["bufferViews"][a["bufferView"]]
        size={"VEC2":2,"VEC3":3,"SCALAR":1}[a["type"]]
        dtype={5125:"<u4",5126:"<f4"}[a["componentType"]]
        offset=end+8+v.get("byteOffset",0)+a.get("byteOffset",0)
        return np.frombuffer(data,dtype,a["count"]*size,offset).reshape((-1,size))
    collision=path.stem.endswith("_c")
    for prim in doc["meshes"][0]["primitives"]:
        attrs=prim["attributes"]
        ids=attribute(prim["indices"]).reshape((-1,3))
        t=attribute(attrs["POSITION"])[ids].astype(float)
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        area=np.linalg.norm(n,axis=1)
        if not np.isfinite(area).all() or area.min()<=0.:
            raise ValueError(f"Degenerate position triangle in {path.name}")
        if not collision:
            uv=attribute(attrs["TEXCOORD_0"])[ids].astype(float)
            u,v=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]
            det=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])
            normal=attribute(attrs["NORMAL"])[ids]
            if not np.isfinite(det).all() or det.min()<=0.:
                raise ValueError(f"Zero UV determinant in {path.name}")
            # The dominant-axis projection retains at least 1/sqrt(3) of
            # 3D area. UVs are at one repeat per four metres on each axis.
            if (16.*det/area).min()<.57:
                raise ValueError(f"Unstable tangent projection in {path.name}")
            agree=np.einsum('ijk,ik->ij',normal,n/area[:,None])
            if not np.isfinite(agree).all() or agree.min()<.999:
                raise ValueError(f"Mismatched surface normal in {path.name}")
        yield len(t)


class ModularGeometry(unittest.TestCase):
    def verify(self,name):
        directory=BASE/name
        if not directory.exists():
            self.skipTest("Generate the "+name+" source kit first")
        glbs=sorted(directory.glob("*.glb"))
        self.assertGreater(len(glbs),1)
        for glb in glbs:
            with self.subTest(asset=glb.name):
                self.assertGreater(sum(inspect(glb)),0)

    def test_orbital(self):
        self.verify("orbital_decks")

    def test_winter_garden(self):
        self.verify("winter_garden")

    def test_saffron_market(self):
        self.verify("saffron_market")

    def test_capital_quay(self):
        self.verify("capital_quay")

    def test_concord(self):
        self.verify("concord")

    def test_wall_walk(self):
        self.verify("wall_walk")

    def test_public_places(self):
        self.verify("public_places")


if __name__=="__main__":
    unittest.main()
