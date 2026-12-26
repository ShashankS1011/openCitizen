"""Lay out additions around the city's working skyways.

Read the transformed render and collision extents used by bridge_stock, including
the rigid corrections to the original tape. No XY-only buffer on street axes
can distinguish a fixture on a roof from one six floors below a crossing.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache, partial
from hashlib import sha1

import numpy as np
import shapely as s

from ...urban_blocks.plans import Axis
from ...urban_blocks.verify.geometry import intersects, matrix
from ...urban_blocks.verify.sources import Sources
from . import bridge_stock, bridge_refits


@dataclass
class Volume:
    shape: object
    low: float
    high: float
    origin: np.ndarray
    axes: np.ndarray
    limits: tuple

    def blocks(self, triangles, pose):
        local = (triangles @ matrix(pose[3]) + pose[:3] - self.origin) @ self.axes.T
        return intersects(local.min(1), local.max(1), *self.limits).any()


@dataclass
class Bearing:
    shape: object
    low: float
    high: float
    tri: np.ndarray

    def blocks(self, triangles, pose):
        from .bridge_testing import pairs
        return next(pairs(self.tri, triangles @ matrix(pose[3]) + pose[:3]), None) is not None


class Index:
    def __init__(self, volumes):
        self.volumes = tuple(volumes)
        self.tree = s.STRtree([v.shape for v in self.volumes])

    def near(self, shape, low, high):
        return tuple(self.volumes[i] for i in sorted(self.tree.query(shape, predicate="intersects"))
                     if low <= self.volumes[i].high and high >= self.volumes[i].low)


@lru_cache(2)
def index(folders):
    assets = Sources(folders)
    active = list(assets.active())
    bridges, _ = bridge_refits.positioned(assets.city(), active, True)
    return Index(Volume(*volume, span.ends[0].origin, span.ends[0].turn, (lo,hi))
                 for span,lo,hi,volume in bridge_stock.reserves(assets,active,bridges))


@lru_cache(16)
def receivers(folders, *, return_host=None):
    """Protect a sorting hall's bearings or a single receiver's short return.

    A landing may be several metres outside the module's bounding box.
    Reserve the preferred built-up shoe on its measured receiving wall too.
    """
    from . import bridge_scan, bridge_assembly
    from .. import sorting
    assets = Sources(folders)
    active = list(assets.active())
    city = assets.city()
    spans,_ = bridge_refits.positioned(city,active,True)

    def receives(end):
        if return_host is not None:
            return end.host == return_host
        return active[end.host][0] == sorting.HOST

    spans = [sp for sp in spans if any(receives(e) for e in sp.ends)]
    traces = bridge_scan.survey_all(assets,city,active,spans)
    chosen,_,_ = bridge_assembly.proposal(assets,city,active,spans,traces)
    return Index(Bearing(*p.volume,p.tri) for p in chosen.values()
                 if p.slot != 2 and receives(p.end)
                 and (return_host is None or p.closure == "short"))


def nose_clearance(frame, z, reserved):
    """Recess only projecting trim along the protected width of a skyway.

    The arcade lintel and roof fascia stand proud of a correctly reserved
    building footprint. Intersect each continuous moulding with the oriented
    sleeve at its real height. The columns, walls and their physics stay put.
    """
    def fit(pose, half, projection, bottom, top):
        run = frame.subframe(pose.x, pose.y, pose.angle)
        strip = run.box(-half, -projection, half, 0.)
        setback = 0.
        for sleeve in reserved.near(strip, z + bottom, z + top):
            _, _, _, face = run.local_geometry(strip.intersection(sleeve.shape)).bounds
            setback = max(setback, projection + face + .018)
        return min(projection, round(setback, 4))
    return fit


def clip_wall(facet, frame, z, reserved):
    """Trim the framing too, leaving whole parapets and cassettes around the opening."""
    from ..casings import sheets
    axis = frame.subframe(facet.pose.x, facet.pose.y, facet.pose.angle)
    half = facet.span * .5
    strip = axis.box(-half,-.48,half,.032)
    windows = []
    for prism in reserved.near(strip,z+facet.low-.10,z+facet.high+.10):
        left,_,right,_ = axis.local_geometry(strip.intersection(prism.shape)).bounds
        windows.append(s.box(left-.136,prism.low-z-.164,right+.136,prism.high-z+.164))
    if not windows:
        return (facet,)
    field = s.box(-half,facet.low,half,facet.high).difference(s.union_all(windows))
    pieces = []
    for poly in s.get_parts(field):
        if poly.area < 3.8:
            continue
        for a,b,c,d in sheets(poly):
            if c-a >= 1.94 and d-b >= 2.06:
                pieces.append(replace(facet,pose=facet.pose.subframe((a+c)*.5,0.),
                                      span=c-a-.044,low=b+.022,high=d-.022))
    return tuple(pieces)


def key_for(name, settings):
    return name+'_fit'+sha1(repr(settings).encode('ascii')).hexdigest()[:10]


@lru_cache(1024)
def walls(host, faces, folders):
    x,y,z,yaw = host.pose
    frame = Axis(x,y,yaw)
    mounted = tuple(part for f in faces for part in clip_wall(f,frame,z,index(folders)))
    if not mounted or mounted == faces:
        return mounted
    # Where a deck already cuts the wall, its square stock envelope can end
    # before the short safety return on an oblique approach. Fit the rainscreen
    # around that guard as well. Longer landings keep their alternative ties.
    guard = receivers(folders, return_host=host.row)
    if not guard.volumes:
        return mounted
    return tuple(part for f in mounted for part in clip_wall(f, frame, z, guard))


def _blocked(build, pose, volumes):
    from ...urban_blocks import kit
    part = kit.studio()
    build(part)
    return any(v.blocks(t,pose) for t in part.mesh.triangles().values() for v in volumes)


@lru_cache(512)
def hall(host, name, folders):
    """Remove only the independent kits that foul a span. Keep the underlying building."""
    from .. import casings, lofts, sorting
    from ...urban_blocks import kit
    method, (lo,hi) = casings.hall_kits()[host.key][name]
    x,y,z,yaw = host.pose
    area = Axis(x,y,yaw).box(*lo[:2],*hi[:2])
    holes = index(folders).near(area,z+lo[2],z+hi[2])
    if host.key == sorting.HOST:
        holes += receivers(folders).near(area,z+lo[2],z+hi[2])
    if not holes or not _blocked(method,host.pose,holes):
        return name,method
    def blocked(build):
        return _blocked(build,host.pose,holes)
    if host.key == lofts.HOST:
        materials = lofts.finishes(kit.studio(), name.removeprefix('ub49_loft_'))
        def side(m,d):
            lofts.walls.flank(m.moved(x=16*d,yaw=d*90).elevation(),materials)
        omit = tuple(d for d in (-1,1) if blocked(partial(side,d=d)))
        omit_roof = tuple(k for k in range(4) if blocked(
            partial(lofts.roof.pitches,s=materials,bays=(k,))))
        flags = dict(omit_flanks=omit, omit_roof=omit_roof)
    elif host.key == sorting.HOST:
        from ..sorting import returns, craft
        materials = craft.paints(kit.studio(),name.removeprefix('ub49_sorting_'))
        def trim(m,end,side):
            returns.quoin(m.moved(yaw=180. if end < 0 else 0.,side=end*side),materials,end>0)
        def opening(d):
            # Work in the measured side elevation. Independent panel bays and
            # pilasters stop either side of the shoe, leaving the host intact.
            local = Axis(x,y,yaw)
            face = local.box(d*13-.59,-22.1,d*13+.59,22.1)
            for volume in holes:
                if volume.high < z+3.3 or volume.low > z+17.:
                    continue
                patch = face.intersection(volume.shape)
                if not patch.is_empty:
                    _,a,_,b = local.local_geometry(patch).bounds
                    yield d, round(min(d*a,d*b)-.04,4), round(max(d*a,d*b)+.04,4)
        flags = dict(openings=tuple(q for d in (-1,1) for q in opening(d)),
                     omit_corners=tuple((e,d) for e in (-1,1) for d in (-1,1)
                                        if blocked(partial(trim,end=e,side=d))))
    else:
        raise ValueError(('Unknown hall kit',host.key))
    fitted = partial(method,**flags)
    if _blocked(fitted,host.pose,holes):
        # A strike on the main truss rules out the addition as a whole.
        return None
    return key_for(name,flags), fitted
