"""Bake a private copy of the W06 tile for the fitted rooms.

The old street window and Hotel Azur's ornamental upper storeys are welded
into a 900 metre city chunk. Recreate only that shop from its source survey.
Remove those exact triangles from the existing visual and collision meshes.
A missing face is a stale source error, never a reason to cut a wider box.
"""
from __future__ import annotations

from collections import Counter
import json
import math
import struct

import numpy as np

from ....unreal.import_modular_kits import resolve_material_instance_path
from .. import build_meridian_next_chunks as ground,quay_frontage,shop_windows
from ..chunk_mesh import ChunkMesh
from ..walkin_survey import read_triangles
from ..waterfront_mesh import Model
from .plan import ROOT


TILE="meridian_next_chunk_17"
TRIMMED="th01_pier"
SOURCE=ROOT/"SourceAssets/generated/loc_kit/meridian_next_chunks_kit"


def azur():
    chunk,=[p for p in json.loads(ground.DEFAULT_SPEC.read_text())["chunks"] if p["chunk_id"]==TILE]
    market,=[p for p in chunk["markets"] if p["side"]==-1]
    offset=[a-b for a,b in zip(market["origin"],chunk["origin"])]
    angle=math.radians(market["yaw_deg"])
    c,s=math.cos(angle),math.sin(angle)
    def point(x,y,z):
        return offset[0]-c*x-s*y,offset[1]-s*x+c*y,offset[2]+z
    i,shop=next((i,p) for i,p in enumerate(market["shops"]) if p["code"]=="W06")
    if shop["label"]!="HOTEL":
        raise ValueError("Crown W06 now belongs to another address")
    mesh=ChunkMesh(ground.SLOTS)
    mesh.signage=ground.SIGNAGE  # the same drawing as in the tile it is cut from
    model=Model(mesh,ground.SLOT_IDX,point,True)
    quay_frontage._roof(model,shop,i)
    shop_windows._window(model,shop,i+502)
    return mesh.triangles()


def retain(faces,removed):
    """Subtract a multiset, so exact co-planar duplicates remain stable."""
    if not removed:
        return faces
    wanted=Counter(face.tobytes() for group in removed for face in group)
    mask=np.ones(len(faces),dtype=bool)
    for i,triangle in enumerate(faces):
        data=triangle.tobytes()
        if wanted.get(data,0)>0:
            mask[i]=False
            wanted[data]-=1
    if any(wanted.values()):
        raise ValueError(f"{sum(wanted.values())} unmatched shop triangles")
    return faces[mask]


def pieces(directory=None):
    if directory is None:
        directory = SOURCE
    omit=azur()
    source=(directory/(TILE+".glb")).read_bytes()
    original=read_triangles(source)
    doc=json.loads(source[20:20+struct.unpack_from("<I",source,12)[0]])
    start=0
    for primitive in doc["meshes"][0]["primitives"]:
        end=start+doc["accessors"][primitive["indices"]]["count"]//3
        mat=doc["materials"][primitive["material"]]["name"]
        slot=ground.SLOT_IDX[mat]
        keep=retain(original[start:end],[t for (k,_),t in omit.items() if k==slot])
        resolved=resolve_material_instance_path(mat,"meridian_next_chunks_kit").rsplit("/",1)[-1]
        yield resolved,ground.SLOTS[slot][1],keep
        start=end
    solid=read_triangles((directory/(TILE+"_c.glb")).read_bytes())
    yield None,None,retain(solid,[t for (_,collider),t in omit.items() if collider])


def build(p, directory=None):
    # Merge slots mapped to the same UE instance. The source needs 28
    # GLB materials, but some share a stone or trim finish at import.
    compiled={}
    slots={}
    for name,tint,faces in pieces(directory):
        if name is None:
            p.mesh.faces[-1,True]=faces
        else:
            slots.setdefault(name,tint)
            compiled.setdefault(name,[]).append(faces)
    p.mesh.materials=list(slots.items())
    if len(slots)>=p.glass:
        raise ValueError("Unexpected palette for the opaque street")
    for n,name in enumerate(slots):
        p.mesh.faces[n,False]=np.concatenate(compiled[name])

