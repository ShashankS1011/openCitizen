"""Retain texel scale on very shallow fillets and diagonal weather strips."""
import numpy as np

from ..civic.finish import projected
from ....qa.mesh_uv_report import det, nanite_uv


def thin(uv):
    base=det(uv)
    return np.logical_or(
        np.abs(det(uv.astype('f2').astype(float))-base)>.16*np.abs(base),
        np.abs(det(nanite_uv(uv))-base)>.16*np.abs(base))


def mapped(t):
    # Floor panels, bays and wide strips share a four-metre repeat with the
    # rest of the city. Isolate only faces which lose more than 16 percent
    # of their area in either of the two representations used by the game.
    data=projected(t)
    points=data[:,:3].reshape(-1,3,3)
    tex=data[:,6:].reshape(-1,3,2)
    mask=thin(tex.astype(float))
    if not np.any(mask):return data
    # Put the longest edge on a local U axis to avoid losing a skinny
    # triangle when a large baseline is subtracted at grazing angles.
    p=points[mask].astype(float)
    side=np.roll(p,-1,axis=1)-p
    best=np.sum(side*side,axis=-1).argmax(1)
    i=np.arange(len(p))
    a=side[i,best]
    b=p[i,(best+2)%3]-p[i,best]
    size=np.linalg.norm(a,axis=1)
    u=a/size[:,None]
    d=np.sum(b*u,axis=1)
    h=np.linalg.norm(np.cross(u,b),axis=1)
    # Maintain orientation and a four metre material period. If the narrow
    # edge is smaller than four codes, use the fine metal repeat instead.
    sign=np.sign(det(tex[mask].astype(float)))
    uv=np.zeros((len(p),3,2))
    uv[i,(best+1)%3,0]=size
    uv[i,(best+2)%3,0]=d
    uv[i,(best+2)%3,1]=h*sign
    uv[:,:,0]-=size[:,None]*.5
    uv/=np.minimum(4.,4096.*h[:,None,None])
    tex[mask]=uv
    return data

