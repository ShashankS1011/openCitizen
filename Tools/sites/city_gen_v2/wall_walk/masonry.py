"""Recover the existing curtain wall and front porch as separate solids.

The original front and upper houses are filled prisms. Their support,
arches, stucco and roof furniture live in the same unioned GLB. Weld
coincident seams to identify entire parts, then take the parts the
occupied interior will keep. Work on arrays from source only.
"""
from __future__ import annotations

from functools import lru_cache
import json
import struct

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from ....world.orbital_decks.deck_survey import BASE, mesh

OLD = "kwg_wall_attached_dome_house_16m"
FILE = BASE/"kharis_wall_gate_kit"/(OLD+".glb")
MATERIAL = {
    "adobe":"adobe","adobe_trim":"sand","adobe_pale":"plaster","sandstone":"sand",
    "sand_drift":"adobe","rust_iron":"oxide","dark_iron":"tire","wood":"woodgrain",
    "cloth_ochre":"orange","lantern_warm":"warm","window_dark":"black"
}
SILL = .08


@lru_cache(maxsize=1)
def legacy():
    data = FILE.read_bytes()
    size = struct.unpack_from("<I",data,12)[0]
    src = json.loads(data[20:20+size])
    t = mesh(FILE)
    mats = []
    for p in src["meshes"][0]["primitives"]:
        k = src["materials"][p["material"]]["name"].removeprefix("KWG_day_")
        mats.extend([MATERIAL[k]]*(src["accessors"][p["indices"]]["count"]//3))
    _,idx = np.unique(t.reshape((-1,3)).round(4),axis=0,return_inverse=True)
    idx = idx.reshape((-1,3))
    graph = coo_matrix((np.ones(idx.size,dtype=np.uint8),(idx.ravel(),np.roll(idx,-1,axis=1).ravel())))
    count,comp = connected_components(graph,directed=False)
    groups = comp[idx[:,0]]
    lo,hi = np.full((count,3),1.e3),np.full((count,3),-1.e3)
    np.minimum.at(lo,groups,t.min(axis=1))
    np.maximum.at(hi,groups,t.max(axis=1))
    if len(mats)!=len(t) or len(t)!=23184 or count!=204:
        raise ValueError(f"Unexpected {OLD} source. Check the masonry islands before fitting the building.")
    return t,np.asarray(mats),groups,lo,hi


def restore(p):
    """Keep the original wall walk, battlements and three internal arches."""
    t,mat,g,low,high = legacy()
    x,y,z = low.T
    u,v,w = high.T
    curtain = v<1.54
    arches = (y>8.07)&(w<4.94)
    porch = (y>6.14)&(w<.13)&(u-x>13.)
    eaves = (y>6.16)&(z>3.74)&(w<4.60)&(u-x>13.)
    saved = curtain|arches|porch|eaves
    # Simple bridges, walls and plinths are their own solids. Inset
    # trim and the individual voussoirs remain visual-only details.
    solid = (curtain & ((u-x)>1.1) & (w-z>.2)) | (arches & ((w-z)>1.51)) | porch | eaves
    for key in np.unique(mat):
        for collide in (False,True):
            take = saved[g] & (solid[g]==collide) & (mat==key)
            if np.any(take):
                p.mesh.faces[getattr(p,key),collide].extend(t[take]-np.float32([.0,.0,SILL]))


def cupola(p,x,y,z,scale=1.,paint=None):
    """Reuse one of the small terrestrial domes with its carved drum."""
    t,mat,g,low,high = legacy()
    take = (low[:,0]>-2.37)&(high[:,0]<1.95)&(low[:,1]>2.3)&(low[:,2]>7.41)
    for key in np.unique(mat):
        valid = take[g]&(mat==key)
        if np.any(valid):
            pieces = (t[valid]-np.float32([-.2,4.5,7.42]))*scale+np.float32([x,y,z])
            m = paint if key=="adobe" and paint is not None else getattr(p,key)
            p.mesh.faces[m,True].extend(pieces)


def porch(p,style):
    """The courtyard wings keep shutters, pots, timber and drain grates."""
    t,mat,g,low,high = legacy()
    x,y,z = low.T
    u,v,w = high.T
    window = (y>6.49)&(z>1.33)&(w<3.13)&(v<7.24)&((u< -3.6)|(x>3.6))
    urn = (y>6.92)&(z>.06)&(w<1.42)&(x< -1.12)&(u< -1.10)&(v<8.06)
    crates = (y>6.94)&(z>.06)&(w<1.61)&(x>1.5)&(v<8.22)
    for mask,paint,dx in ((window,False,.0),(urn,True,-.32),(crates,True,.23)):
        if paint and (mask is crates and style%2 or mask is urn and not style%3):
            continue
        for key in np.unique(mat):
            valid = mask[g]&(mat==key)
            if np.any(valid):
                p.mesh.faces[getattr(p,key),paint].extend(t[valid]+np.float32([dx,.0,-SILL]))

