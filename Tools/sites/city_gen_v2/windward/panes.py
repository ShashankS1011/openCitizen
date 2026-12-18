"""Dedicated UV charts for sealed bays. Frames and trims use physical UVs."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path

import numpy as np

from ..chunk_mesh import _GLB
from ..conservation import detail
from ..civic.finish import dressed

BASE_GLASS="MI_PBR_ArchGlass_CurtainWall"


def start():
    p=detail.piece()
    p.mesh.bays=[]
    return p


def window(p,x,y,z,width,height,room,screen=0):
    """One planar opening, never a door or a piece of navigable space."""
    if (not 0<=room<16 or not 0<=screen<4 or int(room)!=room or int(screen)!=screen
            or min(width,height)<.54 or max(width,height)>8.):
        raise ValueError("Invalid recessed bay")
    points=[]
    # Follow the non-reflected winding so rows and controls never turn
    # backwards when the architectural bay mirrors around a tower core.
    sign=-1 if p.flip else 1
    for s,t in ((-1,-1),(1,-1),(1,1),(-1,1)):
        points.append(p.pt(x+s*width*.5*sign,y,z+t*height*.5))
    p.mesh.bays.append((points,int(room),int(screen)))


def glazing(doc,bays):
    frames=np.asarray([v for v,_,_ in bays],dtype="<f4")
    # Bake glTF axes and a hard normal per panel. There is no shared
    # render vertex between units. Vertex ownership carries the room ID.
    frames=frames[:,:,[0,2,1]].copy()
    frames[:,:,2]*=-1.
    n=np.cross(frames[:,1]-frames[:,0],frames[:,3]-frames[:,0])
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    if not np.isfinite(n).all() or np.max(abs(((frames[:,2]-frames[:,0])*n).sum(axis=1)))>.001:
        raise ValueError("Non-planar bay")
    charts=np.asarray([(i*2,j*2) for _,i,j in bays],dtype="<f4")[:,None,:]
    # A narrow opening looks into a room of the same proportions. Preserve
    # the perspective by cropping both renders to the aspect of this pane,
    # rather than squeezing every cabinet to fit. Oversize openings see a
    # proportionally larger room. Endpoints remain in the same atlas cell.
    w=np.linalg.norm(frames[:,1]-frames[:,0],axis=1)/5.
    h=np.linalg.norm(frames[:,3]-frames[:,0],axis=1)/3.1
    full=np.maximum(np.maximum(w,h),1.)
    size=np.column_stack((w/full,h/full))[:,None,:]
    coords=charts+.5+size*np.float32(((-.5,.5),(.5,.5),(.5,-.5),(-.5,-.5)))
    indices=(4*np.arange(len(bays),dtype="<u4")[:,None]+np.uint32([0,1,2,0,2,3])).ravel()
    attrs=dict(POSITION=doc.add(frames.reshape(-1,3),position=True),
               NORMAL=doc.add(np.repeat(n,4,axis=0)),
               TEXCOORD_0=doc.add(coords.reshape(-1,2)),
               COLOR_0=doc.add(np.full((4*len(bays),4),255,dtype=np.uint8)))
    mat=doc.doc.setdefault("materials",[])
    doc.doc["meshes"][0]["primitives"].append(dict(attributes=attrs,indices=doc.add(indices),material=len(mat)))
    mat.append(dict(name=BASE_GLASS,pbrMetallicRoughness=dict(
        baseColorFactor=[.057,.107,.167,1.],metallicFactor=.36,roughnessFactor=.19)))


def export(p,pid,dest):
    """Visual accents only. Retain every host's original body and interaction data."""
    doc=_GLB(pid)
    count=0
    for (slot,solid),tris in sorted(p.mesh.triangles().items()):
        if solid or slot<0 or slot==detail.WINDOW or not np.isfinite(tris).all():
            raise ValueError(f"Unexpected collision, UV or material on {pid}")
        dressed(doc,tris,p.mesh.materials[slot])
        count+=len(tris)
    if p.mesh.bays:
        glazing(doc,p.mesh.bays)
    path=Path(dest)/(pid+".glb")
    doc.write(path)
    return dict(id=pid,triangles=count+2*len(p.mesh.bays),bays=len(p.mesh.bays),
                materials=[m["name"] for m in doc.doc["materials"]],moving=False,
                glass=False,collision_triangles=0,signature=sha256(path.read_bytes()).hexdigest())

