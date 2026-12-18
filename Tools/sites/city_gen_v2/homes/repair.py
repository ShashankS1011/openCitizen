"""Preserve both upper flats in the existing, separate two-floor walk-in kit.

Only three material groups belonging to the west central partition and
one 290 mm wide threshold strip move. Existing furniture stays seated.
"""
from __future__ import annotations

from hashlib import sha256

import numpy as np

from Tools.site_letters.publish.refresh_archived import merge, read_glb, subset, write_glb

from .carve import xyz

PID="cdi3_interior_walkin_apartment_block_18m"
DIGEST="c8bf4a04fedbd992207ee494b717e6940d371f0fd7c7a86f69af2165cdfa23aa"
PARTITION={"cdi_emi_warm":24,"cdi3_cedar_slat_trim":704,"cdi3_hab_pearl_composite":324}
BRIDGE="cdi3_hab_slate_floor"


def turn(group,slot):
    # add_wall_with_openings applies the same offset before orienting
    # the two partitions. The western opening ends behind the galley.
    # Reverse that offset by reflecting around the 12.5 m pier centre.
    tri=xyz(group["POSITION"])[group["INDEX"]]
    lo,hi=tri.min(1),tri.max(1)
    wall=((lo>=(-1.748,-7.654,4.19))&(hi<=(-1.355,4.859,8.668))).all(1)
    if slot=="cdi_emi_warm":
        # The electricity meter at y=+2.78 stays against its original pier.
        wall &= hi[:,1]<-3.1
    if int(wall.sum())!=PARTITION[slot]:
        raise ValueError(f"New partition geometry {slot}: {wall.sum()}")
    moved=subset(group,wall)
    moved["POSITION"][:,2]=2.8-moved["POSITION"][:,2]
    moved["NORMAL"][:,2]*=-1.
    moved["INDEX"]=moved["INDEX"][:,::-1]
    return merge(subset(group,~wall),moved)


def bridge(group):
    # Last tread ends at 1.820 and the slab bevel starts at 2.025.
    # Carry the deck over both bearing edges with a flush metal strip.
    verts=[]
    normals=[]
    tex=[]
    faces=[]
    for sign in (-1,1):
        for a in range(3):
            i,j=(a+1)%3,(a+2)%3
            n=np.zeros(3)
            n[a]=sign
            base=len(verts)
            for x,y in ((-1,-1),(1,-1),(1,1),(-1,1)):
                q=n.copy()
                q[i]=x*sign
                q[j]=y
                size=np.asarray((.148,.042,1.055))
                verts.append(q*size+[1.919,4.164,-6.20])
                normals.append(n)
                tex.append([x*size[i],y*size[j]])
            faces.extend(((base,base+1,base+2),(base,base+2,base+3)))
    return merge(group,dict(POSITION=np.asarray(verts),NORMAL=np.asarray(normals),
                            TEXCOORD_0=np.asarray(tex),INDEX=np.asarray(faces)))


def transform(data):
    if sha256(data).hexdigest()!=DIGEST:
        raise ValueError(f"Re-survey {PID} before moving this doorway")
    doc,groups=read_glb(data)
    roles={"CDI3_Day_w2_cdi_emi_warm":"cdi_emi_warm",
           "CDI3_Day_CedarSlatTrim":"cdi3_cedar_slat_trim",
           "CDI3_Day_HabPearlComposite":"cdi3_hab_pearl_composite",
           "CDI3_Day_HabSlateFloor":BRIDGE}
    slots=[roles.get(doc["materials"][row["material"]]["name"]) for row in doc["meshes"][0]["primitives"]]
    if len(groups)!=len(slots) or not (set(PARTITION)|{BRIDGE}).issubset(slots):
        raise ValueError("Changed room materials")
    for slot in PARTITION:
        index=slots.index(slot)
        groups[index]=turn(groups[index],slot)
    groups[slots.index(BRIDGE)]=bridge(groups[slots.index(BRIDGE)])
    return write_glb(doc,groups)


# The stock GLB carries 66 sections. UE 5.8 supports only 64 in Nanite.
# The editor importer verifies exact instance equality before applying.
SHARED={"CDI3_Day_w2_cdi_emi_cyan":"CDI3_Day_w2_mk_emissive_cyan",
        "CDI3_Day_w2_cdi_emi_amber":"CDI3_Day_w2_mk_emissive_amber"}


def coalesce(visual):
    doc,groups=read_glb(visual)
    primitives=doc["meshes"][0]["primitives"]
    names=[doc["materials"][item["material"]]["name"] for item in primitives]
    for old,destination in SHARED.items():
        i,j=names.index(old),names.index(destination)
        groups[j]=merge(groups[j],groups[i])
        groups[i]=None
    # Remove unused names as well, or Interchange can reserve empty sections.
    active=[]
    for p,group in zip(primitives,groups):
        if group is not None:
            active.append(doc["materials"][p["material"]])
            p["material"]=len(active)-1
    doc["materials"]=active
    return write_glb(doc,groups)
