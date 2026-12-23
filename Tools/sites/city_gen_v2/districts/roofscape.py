"""Fit rooftop plant to exposed structural slabs on retained town buildings.

The manufacturer supplies three sizes of service raft. A fitting must stand
entirely on an actual, upward-facing floor of a signed building. Mask vents,
stairs, terraces and the elevated railway before assigning any additional load.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import shapely as s

from ..quarters.plan import Axis
from ..quarters.wards import unit
from ..walkin_survey import read_triangles
from . import casings

SIZES = ((6.4, 4.4), (9.8, 6.8), (13.6, 9.4))
STYLES = ('radiator', 'collector', 'lantern')
# Only non-traffic shells. Landing decks, roof parks, observation towers
# and the two workshops with their own roof systems keep the right of way.
SHELLS = ('cdi_interior_', 'cdi2_interior_', 'cdi3_interior_', 'cg1_dispatch_control_',
          'cg1_customs_', 'cdi3_harbor_maritime_', 'ms01_arcade', 'urb_dense_',
          'cdi_brutalist_', 'cdi2_modular_container_', 'cdi_civic_library_',
          'cdi2_artdeco_residential_', 'cdi3_underworld_noodle_', 'ap01_markethall')
AVOID = ('station', 'skyport', 'helipad', 'landing', 'terminal', 'transit', 'shuttle')


@dataclass(frozen=True)
class Seat:
    size: int
    axis: Axis
    z: float

    def footprint(self, margin=0.):
        w, d = SIZES[self.size]
        return self.axis.box(-.5*w-margin, -.5*d-margin, .5*w+margin, .5*d+margin)


def landings(t):
    """Erode for a clear rim and cut away the projection of every higher part."""
    cross = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    z = t[:, :, 2]
    ceiling = z.max(axis=1)
    flat = (np.ptp(z,axis=1) < .0015) & (cross[:, 2] > .08)
    # Even a large inside floor must be near the top of a low rise and
    # unobstructed all the way to the sky. Do not bridge a courtyard.
    high = np.round(ceiling, 3)
    flat &= high >= max(4.5, ceiling.max()-6.6)
    for h in np.unique(high[flat])[::-1]:
        take = flat & (high == h)
        if cross[take, 2].sum() < 76.:
            continue
        top = s.union_all(s.polygons(t[take, :, :2]), grid_size=.002)
        if top.area < 38.:
            continue
        raised = t[ceiling > h+.004, :, :2]
        if len(raised):
            low = raised.min(axis=1)-.014
            upper = raised.max(axis=1)+.014
            overlap = (low[:, 0]<top.bounds[2]) & (upper[:, 0]>top.bounds[0])
            overlap &= (low[:, 1]<top.bounds[3]) & (upper[:, 1]>top.bounds[1])
            if overlap.any():
                rectangles = np.unique(np.hstack([low, upper])[overlap].round(3),axis=0)
                top = top.difference(s.union_all(s.box(*rectangles.T),grid_size=.002))
        for p in s.get_parts(top):
            if p.area >= 38.:
                yield float(h), p


def mount(poly, z):
    """Test whole envelopes. A check against corners alone misses roof hatches."""
    x0, y0, x1, y1 = poly.bounds
    s.prepare(poly)
    for size in reversed(range(len(SIZES))):
        for angle in (0., 90.):
            w, d = SIZES[size] if not angle else SIZES[size][::-1]
            dx, dy = w*.5+.46, d*.5+.46
            gap_x, gap_y = x1-x0-2*dx, y1-y0-2*dy
            if min(gap_x, gap_y) < 0.:
                continue
            xs = np.linspace(-gap_x*.5, gap_x*.5, 1+2*min(16, int(gap_x+.99)))
            ys = np.linspace(-gap_y*.5, gap_y*.5, 1+2*min(16, int(gap_y+.99)))
            a, b = (v.ravel() for v in np.meshgrid(xs, ys))
            rank = np.argsort(a*a+b*b, kind='stable')
            x, y = a[rank]+(x1+x0)*.5, b[rank]+(y1+y0)*.5
            fits = np.flatnonzero(s.covers(poly, s.box(x-dx, y-dy, x+dx, y+dy)))
            if len(fits):
                k = fits[0]
                return Seat(size, Axis(float(x[k]), float(y[k]), angle), z)


@lru_cache(256)
def seats(key, folders=()):
    if not key.startswith(SHELLS) or any(word in key for word in AVOID):
        return ()
    path = casings.carrier(key, folders)
    if not path:
        return ()
    choices = []
    for z, poly in landings(read_triangles(path.read_bytes())):
        seat = mount(poly,z)
        if seat is not None:
            choices.append(seat)
    chosen = []
    for q in sorted(choices, key=lambda a:(-a.size, -a.z, a.axis.x, a.axis.y)):
        if any(i.footprint(.6).intersects(q.footprint(.6)) for i in chosen):
            continue
        chosen.append(q)
        if len(chosen) == 2:
            break
    return tuple(chosen)


def remount(host, positions, folders, reserved):
    """Slide or downsize an array before giving up its support surface."""
    x,y,z,yaw = host.pose
    axis = Axis(x,y,yaw)
    moves = []
    for pos in positions:
        clear = reserved.near(axis.global_geometry(pos.footprint(.25)),
                              z+pos.z-.08,z+pos.z+9.)
        if not clear:
            moves.append(pos)
            continue
        path = casings.carrier(host.key,folders)
        for level,poly in landings(read_triangles(path.read_bytes())):
            if level != pos.z or not poly.covers(pos.footprint()):
                continue
            obstacles = [axis.local_geometry(r.shape).buffer(.13)
                         for r in reserved.near(axis.global_geometry(poly),z+level-.08,z+level+9.)]
            obstacles.extend(p.footprint(.8) for p in (*positions,*moves) if p != pos)
            other = mount(poly.difference(s.union_all(obstacles)),level)
            if other:
                moves.append(other)
            break
    return tuple(moves)


def installed(block):
    site = block.district.site
    for host in casings.kept(block):
        x,y,z,yaw = host.pose
        folders = block.district.parcel.sources
        positions = seats(host.key,folders)
        if not positions:
            continue
        for seat in remount(host,positions,folders,casings.reservation.index(folders)):
            frame = Axis(x,y,yaw).subframe(seat.axis.x,seat.axis.y,seat.axis.angle)
            bounds = Axis(x,y,yaw).global_geometry(seat.footprint(.22))
            if len(casings.overhead().query(bounds,predicate='intersects')):
                continue
            if not site.plot.covers(site.axis.local_geometry(bounds)):
                continue
            if site.district in ('neon_underworld', 'industrial', 'port', 'cargo'):
                palette = ('radiator','radiator','collector','lantern')
            else:
                palette = ('lantern','collector','radiator','collector','lantern')
            style = palette[int(unit(host.key,host.row,seat.z,site.bid,'array')*len(palette))%len(palette)]
            pose = (frame.x,frame.y,z+seat.z,(frame.angle+180.)%360.-180.)
            yield 'ub49_roof_'+style+str(seat.size), pose, style, seat.size
