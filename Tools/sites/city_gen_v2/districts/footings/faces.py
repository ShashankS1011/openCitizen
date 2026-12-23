"""Extract the actual inclined, opaque faces of existing Meridian buildings."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
import math
import struct

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import casings
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from . import lower


SHELLS = ('mc6_', 'cg1_customs_inspection_', 'cdi_brutalist_concrete_')
CONCRETE = ('_concrete_brut', '_concrete_dark', '_BrutalistConcrete')


def supports(key):
    return key.startswith(SHELLS) or key in lower.HOSTS


@dataclass(frozen=True)
class Plane:
    normal: tuple
    distance: float

    @property
    def rotation(self):
        x,y,z = self.normal
        length = math.hypot(x,y)
        return np.array([[-y/length,x/length,0.],[-x*z/length,-y*z/length,length],self.normal])

    @property
    def origin(self):
        x,y,_ = self.normal
        return np.array([x,y,0.])*(self.distance/(x*x+y*y))

    def local(self, points):
        return (points-self.origin)@self.rotation.T

    def host(self, points):
        return points@self.rotation + self.origin


def load(path):
    """Use the same checked visual mesh for bearing surfaces and exclusions."""
    body = path.read_bytes()
    triangles = read_triangles(body)
    header = json.loads(body[20:20+struct.unpack_from('<I',body,12)[0]])
    finish = lower.HOSTS[path.stem][0] if path.stem in lower.HOSTS else CONCRETE
    materials = [m['name'].endswith(finish) for m in header['materials']]
    batches = header['meshes'][0]['primitives']
    concrete = np.repeat([materials[p['material']] for p in batches],
                         [header['accessors'][p['indices']]['count']//3 for p in batches])
    return triangles, concrete


def shadow(triangles):
    """Project only the part at or in front of the backing plane.

    On a tapered portal the concrete shaft passes through its lower shoe.
    Projecting the whole triangle can hide that shoe behind its own shaft.
    Include a 2 cm attachment pocket and each crossing of the clipping plane.
    """
    inside = triangles[:,:,2]>=-.02
    front = triangles[:,:,:2]
    lo = np.where(inside[:,:,None],front,np.inf).min(1)
    hi = np.where(inside[:,:,None],front,-np.inf).max(1)
    for i in range(3):
        pick = inside[:,i]!=inside[:,i-1]
        a = triangles[pick,i]
        edge = triangles[pick,i-1]-a
        point = a[:,:2]-edge[:,:2]*((a[:,2]+.02)/edge[:,2])[:,None]
        lo[pick] = np.minimum(lo[pick],point)
        hi[pick] = np.maximum(hi[pick],point)
    return np.column_stack((lo-[.075,.085],hi+[.075,.085]))


def planes(path):
    t, solid = load(path)
    high_return = path.stem in lower.RETURNS
    ceiling = lower.HOSTS[path.stem][1] if path.stem in lower.HOSTS else 15.95
    # High tower faces and foundations wholly below grade cannot be bearings.
    relevant = (t[:,:,2].max(1)>.1) & (t[:,:,2].min(1)<19.)
    t, solid = t[relevant].astype(float), solid[relevant]
    norm = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
    area = np.linalg.norm(norm,axis=1)
    found = []
    for i in np.flatnonzero(solid & (area>6.) & (abs(norm[:,2])<.20*area)):
        axis = norm[i]/area[i]
        distance = axis@t[i,0]
        if path.stem==lower.HALL:
            # On an open-front hall, reserve the backs of the two
            # exterior walls. Leave central partitions and doors alone.
            if distance>=0. or distance>.62*(t@axis).min():
                continue
        if distance<2. and not high_return:
            continue
        if any(abs(distance-p.distance)<.003 and
               np.linalg.norm(p.normal-axis)<.0005 for p in found):
            continue
        found.append(Plane(tuple(axis),float(distance)))
    for plane in found:
        local = plane.local(t)
        x,y,d = local.transpose(2,0,1)
        coplanar = np.max(abs(d),axis=1)<.001
        face = coplanar & solid & (norm@plane.normal > .01)
        if area[face].sum()<12.:
            continue
        backing = s.union_all(s.polygons(local[face,:,:2]),grid_size=.0001)
        x0,y0,x1,y1 = backing.bounds
        z = math.hypot(*plane.normal[:2])
        floor = 3.45 if high_return else .35
        y0,y1 = max(y0,floor/z),min(y1,ceiling/z)
        if y1-y0<1.09 or x1-x0<1.4:
            continue
        backing = backing.intersection(s.box(x0,y0,x1,y1))
        exposed = ((d.max(1)>.001) | (coplanar & ~solid))
        if high_return:
            # Test the complete intrusion volume. A perpendicular beam
            # entering it always counts, a wall across the room does not.
            exposed &= d.min(1)<lower.DEPTH+.17
        # Project every external fitting, including windows, louvers, cables
        # and plates. A conservative rectangle keeps all trim clear.
        exposed &= (x.max(1)>=x0-.12) & (x.min(1)<=x1+.12)
        exposed &= (y.max(1)>=y0-.12) & (y.min(1)<=y1+.12)
        yield plane, backing, shadow(local[exposed])


def available(backing, blockers, pitch=.065):
    x0,y0,x1,y1 = backing.bounds
    nx,ny = (int((x1-x0)/pitch),int((y1-y0)/pitch))
    x = x0 + pitch*(np.arange(nx)+.5)
    y = y0 + pitch*(np.arange(ny)+.5)
    inset = backing.buffer(-.078)
    s.prepare(inset)
    free = s.contains_xy(inset,x[None,:],y[:,None])
    if len(blockers):
        # A difference array unions thousands of small irregular fittings
        # without creating slivers or winding-dependent polygon cutouts.
        low = np.floor((blockers[:,:2]-[x0,y0])/pitch).astype(int)
        high = np.ceil((blockers[:,2:]-[x0,y0])/pitch).astype(int)
        a,b = np.clip(low,0,[nx,ny]).T
        c,d = np.clip(high,0,[nx,ny]).T
        field = np.zeros((ny+1,nx+1),dtype=np.int32)
        for row,col,sign in ((b,a,1),(d,c,1),(d,a,-1),(b,c,-1)):
            np.add.at(field,(row,col),sign)
        free &= field.cumsum(0).cumsum(1)[:-1,:-1]==0
    return free,(x0,y0)


def rectangles(mask,origin,pitch=.065,*,service=False):
    # Sweep horizontal courses upward. At each change in occupancy the
    # accumulated clear columns are a histogram of legal opening heights.
    xs = np.r_[0,np.flatnonzero((mask[:,1:]!=mask[:,:-1]).any(0))+1,mask.shape[1]]
    ys = np.r_[0,np.flatnonzero((mask[1:]!=mask[:-1]).any(1))+1,mask.shape[0]]
    a = mask[np.ix_(ys[:-1], xs[:-1])].copy()
    for _ in range(128):
        candidate = None
        h = np.zeros(a.shape[1],int)
        for j,row in enumerate(a):
            h = np.where(row,h+ys[j+1]-ys[j],0)
            stack = []
            for i,height in enumerate([*h,0]):
                pos = i
                while stack and stack[-1][1]>height:
                    lo,tall = stack.pop()
                    w = xs[i]-xs[lo]
                    if w*pitch>(.86 if service else 1.61) and tall*pitch>(1.01 if service else 1.96):
                        rank = (int(w*tall),lo,i,j,int(tall))
                        if candidate is None or rank>candidate:
                            candidate = rank
                    pos = lo
                if height and (not stack or stack[-1][1]<height):
                    stack.append((pos,height))
        if not candidate:
            return
        _,a0,a1,j,h = candidate
        b1 = j+1
        b0 = int(np.searchsorted(ys,ys[b1]-h))
        a[b0:b1,a0:a1] = False
        u,v = origin
        yield u+xs[a0]*pitch,v+ys[b0]*pitch,u+xs[a1]*pitch,v+ys[b1]*pitch

@dataclass(frozen=True)
class Bay:
    plane: Plane
    mid: float
    sill: float
    span: float
    rise: float
    style: str
    phase: int

    @property
    def depth(self):
        if self.style in lower.STYLES:
            return lower.DEPTH
        return dict(pier=.71, blade=.39, condenser=.375, grate=.186,shoe=.175)[self.style]

    def corners(self):
        return self.plane.host(np.array([
            (self.mid+dx*self.span, self.sill+dy*self.rise, d)
            for d in (-.016,self.depth) for dx in (-.5,.5) for dy in (0.,1.)]))


@lru_cache(None)
def survey(key, folders=()):
    if not supports(key):
        return ()
    path = casings.carrier(key, tuple(folders))
    if path is None:
        return ()
    results = []
    arch = key.startswith('cg1_')
    tower = key.startswith('mc6_')
    for i,(plane,back,blockers) in enumerate(planes(path)):
        # Small chamfers between broad faces remain exposed. Only count
        # a narrow facet if this is a predominantly curved airfoil profile.
        if tower and 'airfoil' not in key and back.bounds[2]-back.bounds[0]<3.:
            continue
        free,origin = available(back,blockers)
        for x0,y0,x1,y1 in rectangles(free,origin,service=arch):
            length,h = x1-x0,y1-y0
            if (length<1.65 and not arch) or length*h<1.7:
                continue
            if not back.covers(s.box(x0,y0,x1,y1)):
                continue
            if np.any((blockers[:,0]<x1)&(blockers[:,2]>x0)&
                      (blockers[:,1]<y1)&(blockers[:,3]>y0)):
                continue
            if key in lower.HOSTS:
                results.extend(lower.courses(key,plane,i,(x0,y0,x1,y1)))
                continue
            if arch and y0<1. and h<2. and length>=2.5:
                style, pitch = 'shoe', 2.6
            elif h>5.2 and length>=3.8:
                style, pitch = 'pier', 7.6
            elif h>3.95:
                style, pitch = 'blade', 3.6
            elif y0*math.hypot(*plane.normal[:2])>=2.45 and length>=1.88:
                style, pitch = 'condenser', 4.35
            else:
                style, pitch = 'grate', 3.55
            n = max(1,round(length/pitch))
            step = length/n
            for j in range(n):
                results.append(Bay(plane,float(x0+(j+.5)*step),float(y0+.04),
                                   float(step-.08),float(h-.08),style,i+j+round((x0+x1)*.25)))
    return tuple(results)
