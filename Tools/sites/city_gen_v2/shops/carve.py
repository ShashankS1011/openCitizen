"""Unseal the four obstructed wells in the verified late urban kit.

The portable GLB and its original package are read-only. Keep the source
attributes on every retained face. Do not repeat the old material order
from the eight-thousand-triangle version of the kit.
"""
from __future__ import annotations

from hashlib import sha256
import numpy as np

from Tools.site_letters.publish.refresh_archived import merge,read_glb,subset,write_glb
from Tools.sites.city_gen_v2.chunk_mesh import _GLB
from Tools.world.orbital_decks.parts import Part

from .layout import ARCADE,BAZAAR,CENTRES,PREFIX

DIGEST="25da02b807b0266d8e8dea4d1ac9f8fda96c0ea7bf67793fa445a3fe5ffd318a"
MARKET="177dfd892e90ce28a279df7ebb8b275f5a6a20ce67fdacf7ef8b162fc8a0fae7"
ROOT_NAME=PREFIX+"arcade"

# Actual installed opaque instances. Join equivalent slots deliberately.
MATERIALS={
    "SidewalkGranite":"MI_PBR_ConcreteBrutalist",
    "CurbStone":"MI_PBR_ConcreteBrutalist",
    "RetainingConcrete":"MI_PBR_ConcreteBrutalist",
    "TerrazzoDark":"MI_PBR_ForgedGunmetal",
    "LimestoneFacade":"MI_PBR_LimestoneClad",
    "LimestoneTrim":"MI_PBR_LimestoneClad",
    "SlateTitanium":"MI_PBR_DarkSlateMetal",
    "GunmetalMech":"MI_PBR_ForgedGunmetal",
    "ChampagneGold":"MI_PBR_CopperBrass",
    "LaneAmber":"MI_PBR_IndustrialAmber",
    "GrateSteel":"MI_PBR_RustyGrate",
    "EmiWarmLamp":"MI_Emissive_WarmWindow",
    "EmiCyan":"MI_Emissive_Cyan",
    "EmiAmber":"MI_Emissive_Amber",
    "AwningFabric":"MI_PBR_CanvasTarp",
    "RubberFender":"MI_PBR_AsphaltPad",
    "AwningTerracotta":"MI_PBR_CanvasTarp",
    "EmiEmerald":"MI_Emissive_Green",
}
# Only these connected sets may be removed, including four generic screen
# surfaces on the existing pavement machines. Keep the machined surrounds.
REMOVED={
    "LimestoneTrim":216,
    "SlateTitanium":432,
    "GunmetalMech":432,
    "PlanterFoliage":216,
    "ChampagneGold":608,
    "ShopInteriorGlow":96,
    "EmiWarmLamp":48,
    "SignagePlate":16,
    "UIScreen":8,
    "ConcourseWood":216,
    "ObsidianCavity":432,
}


def load(directory,market=False):
    file=(directory/"city_diversity_interiors_kit_w2"/(BAZAAR+".glb") if market
          else directory/"urban_street_kit"/(ARCADE+".glb"))
    data=file.read_bytes()
    if sha256(data).hexdigest()!=(MARKET if market else DIGEST):
        raise ValueError(f"Re-survey before fitting {file}")
    return data


def xyz(p):
    return np.stack((p[...,0],-p[...,2],p[...,1]),axis=-1)


def connected(t):
    """Weld only for topology tests. Keep all original UV seams in the asset."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    pts,index=np.unique(np.rint(t.reshape(-1,3)*10000).astype(int),axis=0,return_inverse=True)
    faces=index.reshape(-1,3)
    edges=(faces.ravel(),np.roll(faces,1,1).ravel())
    graph=coo_matrix((np.ones(len(edges[0]),np.int8),edges),(len(pts),len(pts)))
    _,labels=connected_components(graph,directed=False)
    ids=labels[faces[:,0]]
    yield from np.split(np.argsort(ids),np.cumsum(np.bincount(ids))[:-1])


def mask(name,t):
    """The four horizontal sills intersect uprights, so test whole pieces."""
    def inside(a,b):
        return np.all((t>=np.asarray(a)-.0002)&(t<=np.asarray(b)+.0002),axis=(1,2))
    selected=np.zeros(len(t),bool)
    if name in ("SignagePlate","PlanterFoliage","UIScreen","ObsidianCavity","ShopInteriorGlow","ConcourseWood"):
        selected[:]=True
    if name=="GunmetalMech":
        selected|=inside((-11.125,-.63,4.86),(11.125,-.29,6.04))
    if name=="EmiWarmLamp":
        selected|=inside((-11.2,.80,4.14),(11.2,2.90,4.22))
    if name=="LimestoneTrim":
        selected|=inside((-11.,1.66,.22),(9.5,2.44,1.14))
    if name=="ChampagneGold":
        selected|=inside((-8.05,2.175,.35),(10.45,2.725,2.55))
        for x in CENTRES:
            selected|=inside((x+.69,.03,.94),(x+.75,.17,1.66))
    if name in REMOVED:
        for idx in connected(t):
            if name=="SlateTitanium":
                dims=np.ptp(t[idx],axis=(0,1))
                if np.allclose(dims,(4.92,.24,.44),atol=.0002) and abs(t[idx,:,2].min()-.22)<.001:
                    selected[idx]=True
            elif selected[idx].any() and not selected[idx].all():
                raise ValueError("The cut would split a manufactured piece in "+name)
    if int(selected.sum())!=REMOVED.get(name,0):
        raise ValueError(f"Unexpected removal {name} {selected.sum()}")
    return selected


def prepare(data):
    if sha256(data).hexdigest()!=DIGEST:
        raise ValueError("Mismatched arcade revision")
    doc,groups=read_glb(data)
    mesh=doc["meshes"][0]
    mesh["name"]=doc["nodes"][0]["name"]=ROOT_NAME
    # Preserve each attribute's original precision, strip unused DCC shaders.
    keep=[]
    names={}
    for p,g in zip(mesh["primitives"],groups):
        name=doc["materials"][p["material"]]["name"].removeprefix("URB_").removesuffix("_Day")
        cut=mask(name,xyz(g["POSITION"])[g["INDEX"]])
        result=None
        if not cut.all():
            material=MATERIALS[name]
            value=subset(g,~cut) if cut.any() else g
            if material in names:
                i=names[material]
                keep[i]=merge(keep[i],value)
            else:
                p["material"]=len(names)
                names[material]=len(keep)
                result=value
        keep.append(result)
    doc.pop("extensionsUsed",None)
    doc["materials"]=[{"name":m}for m in names]
    return write_glb(doc,keep),list(names)


def proxy():
    """Explicit closed surfaces for the walkable structure in source metres.

    Small pulls, flutes and perforations remain purely visual. The cabinetry
    and entrances have a separate continuous collision proxy in the fitout.
    """
    p=Part()
    def box(x,y,z,w,d,h):
        p.box(x,y,z,w,d,h,-1,True)
    box(.0,.0,.11,24.,8.,.22)
    box(.0,.0,-3.05,23.97,7.97,6.10)
    box(.0,3.72,3.55,24.,.56,6.70)
    box(.0,1.85,6.05,24.,4.30,1.75)
    box(.0,-1.65,4.38,24.,2.70,.22)
    for offset in (-11.6,-5.8,.0,5.8,11.6):
        box(offset,-.10,3.35,.88,1.15,6.25)
        box(offset,-.68,3.35,.34,.18,5.85)
    for x in CENTRES:
        for side in (-1.,1.):
            box(x+side*.95,.20,2.25,.14,.22,3.85)
    for x in (-5.8,5.8):
        box(x,-2.85,.50,1.65,1.25,.56)
    for x in (-10.2,-2.,2.,10.2):
        box(x,-3.55,.752,.23,.23,1.064)
    box(-10.4,-.65,1.38,1.32,.78,2.32)
    box(8.80,-1.65,.74,3.40,1.10,1.04)
    box(8.80,-1.65,1.28,3.55,1.24,.08)
    return np.concatenate(list(p.mesh.triangles().values()))


def build(source,directory):
    hull,names=prepare(load(source))
    (directory/(ROOT_NAME+".glb")).write_bytes(hull)
    shape=proxy()
    out=_GLB(ROOT_NAME+"_c")
    out.primitive(shape,None)
    out.write(directory/(ROOT_NAME+"_c.glb"))
    return dict(id=ROOT_NAME,materials=names,triangles=103220-sum(REMOVED.values()),
                collision_triangles=len(shape),glass=False)
