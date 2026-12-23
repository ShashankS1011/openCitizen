"""Conforming shoulder pieces, clipped to the source road's split faces."""
from __future__ import annotations

import math

import numpy as np
import shapely as s

from ..street_surface import StreetNetwork
from ..streets.roads import NAMES
from ..urban_blocks.fabrication import ASHLAR, GRATE


class _Sheet:
    """Receive a half-lane and the matching kerb before it gets dressed."""
    def __init__(self,raised):
        self.patches = []
        self.raised = raised

    def face(self,points,slot,collide=True):
        if not collide:
            return
        if slot == "mn_street_road":
            top = np.asarray(points,float).copy()
            if self.raised:
                top[:,2] += .16
            self.patches.append(top)
        elif self.raised and slot == "mn_stair_stone" and self.patches and len(points)==4:
            # StreetNetwork emits the road quad, then its vertical kerb
            # (road A, road B, stone B, stone A). Match dropped approaches.
            last = self.patches[-1]
            if len(last)==4 and np.array_equal(last[3:1:-1,:2],np.asarray(points)[:2,:2]):
                last[:,2] += [points[j][2]-points[k][2]-.16 for j,k in ((3,0),(2,1),(2,1),(3,0))]


def shoulder(route, pedestrian, pavement, radius):
    """Continue the pavement behind the detour, including rounded tapers."""
    outside = route.difference(pedestrian.buffer(.0004))
    strips = []
    for edge in s.get_parts(outside):
        if edge.length < .02:
            continue
        pts = s.points(s.get_coordinates(edge.segmentize(.18)))
        rays = s.shortest_line(pts,pavement)
        spokes = s.get_coordinates(rays).reshape(-1,2,2)
        # Fill back to the same kerb, never across the street to a
        # different frontage. The outside line is always included.
        if max(s.length(rays)) > 3.:
            raise ValueError("Crossing too far from the pavement")
        for a,b in zip(spokes,spokes[1:]):
            strips.append(s.LineString([*a,*b]).convex_hull)
    if not strips:
        return s.Polygon()
    line = s.union_all(strips,grid_size=.0001)
    raw = line.buffer(radius+.24,quad_segs=6).buffer(-.24,quad_segs=6)
    return raw.simplify(.009)


class Shares:
    """A shared frontage has one stone surface, even when walks overlap.

    Reserve the first accepted panel on each frontage. Fit subsequent
    panels to its boundary while dressing the combined outline, so no
    centre seam acquires two fasciae, metal strips or collision surfaces.
    """
    def __init__(self, bays):
        self.tree = s.STRtree([b[0] for b in bays])
        self.levels = [b[-1] for b in bays]
        self.built = {}

    def claim(self, index):
        shape = self.tree.geometries[index]
        local = [i for i in sorted(self.tree.query(shape,predicate='intersects'))
                 if abs(self.levels[i]-self.levels[index])<1.8]
        prior = [self.built[i] for i in local if i in self.built]
        overlap = s.union_all([surface.intersection(shape)for _,surface in prior])
        outline = s.union_all(self.tree.geometries[local])
        return shape.difference(overlap),outline,overlap,sorted({key for key,_ in prior})


def _triangles(poly):
    """Keep the kerb's small triangles, especially those at miter tips."""
    coords = s.get_coordinates(s.constrained_delaunay_triangles(poly))
    tri = coords.reshape(-1,4,2)[:,:3].copy()
    e = tri[:,1]-tri[:,0]
    f = tri[:,2]-tri[:,0]
    area = e[:,0]*f[:,1]-e[:,1]*f[:,0]
    tri[area<0] = tri[area<0,::-1]
    return tri[np.abs(area) > .000001]


def _stripe(work,depth,width):
    """An inset strip on the exposed road edge, ending at the pavement."""
    a = work.buffer(-depth,quad_segs=4)
    b = work.buffer(-depth-width,quad_segs=4)
    return a.difference(b)


def _finish(m, shape, along):
    # Narrow edge light in a bronze saddle, service joints across the walk.
    yield _stripe(shape,0.,.15),m.graphite,.003
    yield _stripe(shape,.028,.089),m.bronze,.006
    yield _stripe(shape,.051,.027),m.cyan,.009
    yield _stripe(shape,.155,.034),GRATE,.003
    p = shape.buffer(-.21,quad_segs=4)
    if p.is_empty:
        return
    for outline in s.get_parts(along):
        if outline.length < .8:
            continue
        count = max(2,math.ceil(outline.length/1.3))
        for at in np.linspace(.18,outline.length-.18,count):
            a = np.asarray(outline.interpolate(at-.07).coords[0])
            b = np.asarray(outline.interpolate(at+.07).coords[0])
            axis = b-a
            if np.linalg.norm(axis)<.01:
                continue
            normal = axis[::-1]*[-1.,1.]/np.linalg.norm(axis)
            center = (a+b)*.5
            seam = s.LineString([center-1.24*normal,center+1.24*normal])
            yield seam.buffer(.012,cap_style='flat').intersection(p),m.slate,.004


def _panel(m,quad,limits,coat,dz=.004):
    a,b,c,d = quad
    def point(u,v):
        return (a*(1-u)+b*u)*(1-v)+(d*(1-u)+c*u)*v+[0.,0.,dz]
    x,y,r,t = limits
    m.mesh.face([point(x,y),point(r,y),point(r,t),point(x,t)],coat,collide=False)


def landing(m,origin,quad):
    from .crossings_repairs import landing_faces
    shape = np.asarray(quad)-origin
    for i,face in enumerate(landing_faces(shape)):
        m.mesh.face(face,m.deck if i<2 else m.graphite)
    # Run the grip bars across the descent even on a landing wider than
    # its downhill run. On a flat panel, follow the long edge with the rails.
    rise = abs(shape[0,2]-shape[1,2])
    crossfall = abs(shape[1,2]-shape[2,2])
    if crossfall > rise or (rise == crossfall and math.dist(shape[0],shape[1]) < math.dist(shape[1],shape[2])):
        shape = np.roll(shape,-1,axis=0)
    for a,b in ((.0,.12),(.88,1.)):
        _panel(m,shape,(0.,a,1.,b),m.graphite,.012)
        _panel(m,shape,(0.,a+.03,1.,b-.03),m.bronze,.016)
        _panel(m,shape,(.014,a+.05,.986,b-.05),m.cyan,.018)
    for x in np.linspace(.025,.975,29):
        _panel(m,shape,(x-.006,.14,x+.006,.86),m.steel,.011)
    return s.Polygon(quad)


class Paving:
    def __init__(self,world,traffic):
        self.network = StreetNetwork(world["chunks"], district_bridges=True)
        self.traffic = traffic

    def faces(self, shape, height, raised=True):
        # Half-roads already own both sides of each miter. Raise each
        # triangle separately to preserve the street's original diagonal.
        slots = {name:name for name in NAMES}
        for i in sorted(self.traffic.axes.query(shape,predicate='dwithin',distance=30.)):
            street = self.traffic.streets[i]
            if street['is_stair']:
                continue
            sheet = _Sheet(raised)
            self.network.emit(sheet,street,slots)
            for pts in sheet.patches:
                for j in range(1,len(pts)-1):
                    face = pts[[0,j,j+1]]
                    if abs(face[:,2].mean()-height)>2.:
                        continue
                    planar = s.Polygon(face[:,:2])
                    if planar.area < .000001 or not planar.intersects(shape):
                        continue
                    surface = shape.intersection(planar)
                    if surface.area < .000001:
                        continue
                    normal = np.cross(face[1]-face[0],face[2]-face[0])
                    yield planar,surface,face[0],-normal[:2]/normal[2]

    def marking(self,m,origin,details):
        """Flush stripes with two physical tactile plates clear of the lanes."""
        a,b = np.asarray(details["edges"])
        v = b[:2]-a[:2]
        length = np.linalg.norm(v)
        normal = v[::-1]*[-1.,1.]/length
        count = max(6,round(length/1.05))
        stripes = []
        for i in range(count):
            mid = a[:2]+v*((i+.5)/count)
            arm = normal*1.18
            stripes.append(s.LineString([mid-arm,mid+arm]).buffer(.234,cap_style="flat"))
        shape = s.union_all(stripes)
        for _,tile,p,grade in self.faces(shape,(a[2]+b[2])*.5,raised=False):
            for tri in _triangles(tile):
                z = p[2]+(tri-p[:2])@grade+.031
                m.mesh.face(np.column_stack([tri,z])-origin,m.enamel,collide=False)
        plates = []
        for edge in details["plates"]:
            plate = np.asarray(edge)-origin
            m.mesh.face(plate,m.bronze)
            for u,w in zip(plate,np.roll(plate,-1,axis=0)):
                down = np.array([0.,0.,.041])
                m.mesh.face([u-down,w-down,w,u],m.graphite)
            _panel(m,plate,(.02,.05,.98,.95),m.orange)
            for x in np.linspace(.062,.938,14):
                _panel(m,plate,(x-.012,.13,x+.012,.87),m.graphite,.009)
            plates.append(s.Polygon(edge))
        return s.union_all(plates)

    def build(self,m,origin,shape,along,height,outline):
        layers = list(_finish(m,outline,along))
        covered = []
        lines = s.orient_polygons(outline).boundary.intersection(shape.buffer(.00001))
        for road,region,p,grade in self.faces(shape,height):
            covered.append(region)
            def local(xy,dz=0.):
                z = p[2]+(xy-p[:2])@grade+.003+dz
                return np.concatenate((xy,z[...,None]),axis=-1)-origin

            # Continuous stone lid and solid riser. Only their visual
            # inlays are excluded from the exported collision proxy.
            for tri in local(_triangles(region)):
                m.mesh.face(tri,ASHLAR)
            for layer,slot,rise in layers:
                tile = region.intersection(layer)
                if tile.area > .00001:
                    for tri in local(_triangles(tile),rise):
                        m.mesh.face(tri,slot,collide=False)
            # Clip the riser directly against the original triangle.
            # Re-clipping the lid's computed edge against itself can drop
            # metres of fascia when GEOS rounds a point by one ulp.
            for line in s.get_parts(lines.intersection(road)):
                if line.length < .0001:
                    continue
                points = local(s.get_coordinates(line))
                for a,b in zip(points,points[1:]):
                    down = np.array([0.,0.,.245])
                    m.mesh.face([a-down,b-down,b,a],m.tire)
        return s.union_all(covered)
