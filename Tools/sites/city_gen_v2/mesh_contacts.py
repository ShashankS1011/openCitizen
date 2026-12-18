"""Check for loose pieces in a small static GLB kit in metres.

The connectivity of a triangle soup includes split attribute seams, caps
resting on lips, tubes through flanges and intersecting solids. Treat as
connected only pairs with triangle surface contact. A piece buried wholly
inside a closed surface also fails. It should generally be omitted.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def _components(i, j, n):
    edges=coo_matrix((np.ones(len(i),dtype=np.int8),(i,j)),shape=(n,n))
    return connected_components(edges, directed=False)


def _touch(a, b, gap):
    """Triangle SAT. Include edge normals in the common plane in the flat case."""
    e = np.roll(a,1,axis=1)-a
    f = np.roll(b,1,axis=1)-b
    g = np.cross(e[:,0], e[:,1])[:,None,:]
    h = np.cross(f[:,0], f[:,1])[:,None,:]
    axes = np.concatenate((g, h, np.cross(e[:,:,None], f[:,None]).reshape(-1,9,3),
                           np.cross(e,g), np.cross(f,h)), axis=1)
    norms=np.linalg.norm(axes,axis=2)
    # Project relative to a triangle corner for stability even off origin.
    lo=np.einsum("nij,nkj->nki",a-a[:,:1],axes)
    hi=np.einsum("nij,nkj->nki",b-a[:,:1],axes)
    margin=norms*gap
    separate=(lo.max(2)+margin<hi.min(2)) | (hi.max(2)+margin<lo.min(2))
    return np.all(~separate | (norms<1.e-15),axis=1)


def groups(triangles, gap=.0002):
    """Return a component number per face. Labels have no stable meaning."""
    p=np.asarray(triangles,dtype=float)
    if p.ndim!=3 or p.shape[1:]!=(3,3) or gap<0. or not np.all(np.isfinite(p)):
        raise ValueError("Finite triangle soup and nonnegative gap required")
    if len(p)==0:
        return np.zeros(0,dtype=int)
    points,flat=np.unique(p.reshape(-1,3).round(6),axis=0,return_inverse=True)
    idx=flat.reshape(-1,3)
    n, labels=_components(idx.ravel(),np.roll(idx,1,axis=1).ravel(),len(points))
    label=labels[idx[:,0]]
    if n<=1:
        return label
    members=np.split(np.argsort(label),np.cumsum(np.bincount(label))[:-1])
    lo,hi=p.min(1),p.max(1)
    mins=np.asarray([lo[m].min(0) for m in members])
    maxs=np.asarray([hi[m].max(0) for m in members])
    edges=[]
    def meet(i,j):
        a=members[i]
        b=members[j]
        a=a[np.all((hi[a]+gap>=mins[j]) & (lo[a]<=maxs[j]+gap),axis=1)]
        b=b[np.all((hi[b]+gap>=mins[i]) & (lo[b]<=maxs[i]+gap),axis=1)]
        if not len(a) or not len(b):
            return False
        if len(a)>len(b):
            a,b=b,a
        step=max(1,65536//len(a))
        for k in range(0,len(b),step):
            rows=b[k:k+step]
            x,y=np.nonzero(np.all((hi[a,None]+gap>=lo[rows]) & (lo[a,None]<=hi[rows]+gap),axis=2))
            for at in range(0,len(x),1024):
                sl=slice(at,at+1024)
                if _touch(p[a[x[sl]]],p[rows[y[sl]]],gap).any():
                    return True
        return False
    for i in range(n):
        for j in np.flatnonzero(np.all((maxs[:i]+gap>=mins[i]) & (mins[:i]<=maxs[i]+gap),axis=1)):
            if meet(i,j):
                edges.append((i,j))
    if not edges:
        return label
    a,b=zip(*edges)
    return _components(a,b,n)[1][label]
