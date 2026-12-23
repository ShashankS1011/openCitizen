"""Retain texel scale on very shallow fillets and diagonal weather strips."""
import numpy as np

from ..civic.finish import projected
from ....qa.mesh_uv_report import det, nanite_uv


def thin(uv):
    base=det(uv)
    return np.logical_or(
        np.abs(det(uv.astype('f2').astype(float))-base)>.16*np.abs(base),
        np.abs(det(nanite_uv(uv))-base)>.16*np.abs(base))


_PLANES = np.array([[2, 1], [0, 2], [0, 1]])


def _move_origin(points, normal, uv, face, start, other):
    """Use the neighbour's whole-tile offset without introducing a new UV seam."""
    axes = _PLANES[np.abs(normal).argmax()]
    raw = points[face][:, axes] * np.float32([.25, -.25])
    moved = raw - np.rint(raw[start] - other[0])
    if not np.array_equal(moved[[start, (start+1)%3]], other):
        return False

    # Do not move a face if rounding changes its texel scale or if a packed
    # representation gets noticeably worse. These are 4 m material repeats.
    delta = moved - uv[face]
    if np.abs(delta - np.rint(delta[:1])).max() > 2.e-6:
        return False
    pair = np.stack((uv[face], moved)).astype(float)
    areas = det(pair)
    if not areas[0] or abs(areas[1] - areas[0]) > .001 * abs(areas[0]):
        return False
    for packed in (pair.astype('f2').astype(float), nanite_uv(pair)):
        old, new = np.abs(det(packed) / areas - 1.)
        if new > min(.16, old + .02):
            return False
    uv[face] = moved
    return True


def _join_ribbons(points, normals, uv, remap):
    """Let MikkTSpace share a valid tangent on very acute strip corners.

    At sin(angle) < 1/2048 the float32 dot of unit edges can round to 1.
    The angle weight then vanishes. Giving opposite edges of adjacent
    coplanar triangles identical UVs supplies the adjacent corner's weight.
    """
    side = np.roll(points, -1, axis=1) - points
    length2 = np.einsum('ijk,ijk->ij', side, side)
    cross = np.cross(side[:, 0], side[:, 1])
    area4 = np.einsum('ij,ij->i', cross, cross)  # Four times area squared.
    previous = np.roll(length2, 1, axis=1)
    risk = ((area4[:, None] < (1./2048**2)*length2*previous)
            & (length2 + previous > np.roll(length2, -1, axis=1)))
    risk[remap] = False
    # At this angle a face covering 0.02 m² needs a span of at least
    # 9 m. Both edges meeting the tip exceed one material repeat.
    large = area4 >= .04**2
    if not (risk.any(axis=1) & large).any():
        return

    def edge(t, j, k):
        return tuple(points[t, j]), tuple(points[t, k]), tuple(normals[t])

    edges = {}
    for t, j in zip(*np.nonzero((length2 > 4.**2) & ~remap[:, None])):
        key = edge(t, j, (j+1)%3)
        edges[key] = (t, j) if key not in edges else None
    locked = set()
    pairs = []
    for t, tip in zip(*np.nonzero(risk)):
        for j in (tip, (tip+2)%3):
            a = (j+1)%3
            peer = edges.get(edge(t, a, j))
            if not peer or edges.get(edge(t, j, a)) != (t, j):
                continue
            s, k = peer
            b = (k+1)%3
            if np.array_equal(uv[t, [j, a]], uv[s, [b, k]]):
                locked.update((t, s))
            elif large[t] and not risk[s, b if tip == j else k]:
                pairs.append((area4[t], length2[t, j], t, j, s, k))

    # Preserve existing support even on tiny tips. Prioritise large ribbons
    # and only move a triangle that has no already shared corner at risk.
    for _, _, t, j, s, k in sorted(pairs, reverse=True):
        for face, start, peer, back in ((t, j, s, k), (s, k, t, j)):
            if face in locked:
                continue
            other = uv[peer, [(back+1)%3, back]]
            if _move_origin(points, normals[face], uv, face, start, other):
                locked.update((t, s))
                break


def mapped(t):
    # Floor panels, bays and wide strips share a four-metre repeat with the
    # rest of the city. Isolate only faces which lose more than 16 percent
    # of their area in either of the two representations used by the game.
    data=projected(t)
    points=data[:,:3].reshape(-1,3,3)
    tex=data[:,6:].reshape(-1,3,2)
    mask=thin(tex.astype(float))
    _join_ribbons(points, data[::3,3:6], tex, mask)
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

