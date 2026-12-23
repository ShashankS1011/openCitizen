"""Space required beside a raised pavement on a Meridian street.

Include the installed service routes *and* the standard two-way service
pattern on roads without a line yet. Use the body and turn geometry of
streets.clearance and streets.roads. All dimensions are site metres.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np
import shapely as s

from ..quarters import survey
from ..streets import roads


def _sweep(xy, direction):
    # The vehicle envelope used by streets.clearance.check, including
    # both overhangs. Hulls between consecutive poses fill the turn.
    normal = roads.right(direction)
    corners = np.stack([xy + i*2.64*direction + j*1.31*normal
                        for i,j in ((1,1),(1,-1),(-1,-1),(-1,1))],axis=1)
    batches = np.concatenate((corners[:-1],corners[1:]),axis=1)
    return s.union_all(s.convex_hull(s.linestrings(batches)))


def _turns(node, links, *, tangent_bounds=False):
    for a,h in links.items():
        v = roads.unit(np.subtract(node[:2],a[:2]))
        for b,k in links.items():
            if a == b:
                continue
            w = roads.unit(np.subtract(b[:2],node[:2]))
            cosine = v@w
            if abs(cosine) > .999:
                if tangent_bounds and cosine < 0.:
                    yield s.Point(node[:2]).buffer(max(h,k)*.75 + 1.)
                continue
            if abs(cosine) > .01 and not tangent_bounds:
                # The service layout only specifies right angles. Don't
                # design a curb extension at an unmodelled skew turn.
                yield s.Point(node[:2]).buffer(max(h,k)*.75 + 1.)
                continue
            radius = 5.066 if min(h,k)<16. else 7.816
            if roads.right(v) @ w < 0.:
                radius += roads.side(h) + roads.side(k)
            if tangent_bounds:
                # Intersect the offset lane axes, including skew roads.
                # The entire tangent arc (and its cubic approximation)
                # stays inside the triangle, even between service samples.
                start = node[:2] + roads.right(v)*roads.side(h)
                end = node[:2] + roads.right(w)*roads.side(k)
                along, _ = np.linalg.solve(np.stack((v,-w),axis=1), end-start)
                corner = start + along*v
                run = radius*np.sqrt((1.-cosine)/(1.+cosine))
                swept = s.MultiPoint([corner-v*run,corner,corner+w*run]).convex_hull
                # 3 m covers the rotating 2.64 by 1.31 m half-extent.
                yield swept.buffer(3.)
                continue
            corner = node[:2] + roads.right(v)*roads.side(h) + roads.right(w)*roads.side(k)
            xy = roads.arc(corner-v*radius,v,corner+w*radius,w,radius*.55228475)
            direction = np.vstack((v,roads.unit(xy[2:]-xy[:-2]),w))
            yield _sweep(xy,direction)


class Traffic:
    def __init__(self,world,services):
        self.streets = list(survey.chunks(world,"streets"))
        self.axes = s.STRtree([s.LineString([a["p0"],a["p1"]]) for a in self.streets])
        self.links = defaultdict(dict)
        self.turns = {}
        for r in self.streets:
            a,b = tuple(r["p0"]),tuple(r["p1"])
            self.links[a][b] = self.links[b][a] = r["width_m"]
        self.routes = [np.asarray(row["samples"])[:,:5] for row in services]
        self.services = s.STRtree([s.LineString(line[:,:2]) for line in self.routes])
        self.swept = {}

    def clear_stair(self, near):
        """Check a restoration confined to proven, existing stair treads.

        The blanket skew-junction disk used for *new* paving can extend
        across occupied stairs. For an inset repair require separation from
        whole road widths, continuous turn envelopes and all service loops.
        """
        nodes = set()
        for i in sorted(self.axes.query(near, predicate="dwithin", distance=22.)):
            line = self.axes.geometries[i]
            width = self.streets[i]["width_m"]
            if line.distance(near) <= max(width*.5+.25, roads.side(width)+3.):
                return False
            nodes.update(p for p in line.coords if s.Point(p).distance(near)<20.)
        for node in sorted(nodes):
            if any(area.intersects(near) for area in
                   _turns(node,self.links[node],tangent_bounds=True)):
                return False
        for route in self.routes:
            path = s.LineString(np.vstack((route[:,:2],route[0,:2])))
            if path.distance(near) <= 3.:
                return False
        return True

    def reserve(self, near):
        """Reserve straight and turning envelopes before adding any infill."""
        regions = []
        nodes = set()
        for i in sorted(self.axes.query(near, predicate="dwithin",distance=22.)):
            line = self.axes.geometries[i]
            r = self.streets[i]
            width = r["width_m"]
            radius = width*.5 if r["is_stair"] else roads.side(width)+1.31
            regions.append(line.buffer(radius,cap_style="square"))
            for p in line.coords:
                if s.Point(p).distance(near) < 20.:
                    nodes.add(p)
        for node in sorted(nodes):
            if node not in self.turns:
                self.turns[node] = s.union_all(list(_turns(node,self.links[node])))
            regions.append(self.turns[node])
        for i in sorted(self.services.query(near,predicate="dwithin",distance=6.)):
            if i not in self.swept:
                route = self.routes[i]
                band = _sweep(np.vstack((route[:,:2],route[0,:2])),
                              np.vstack((route[:,3:5],route[0,3:5])))
                self.swept[i] = band
            regions.append(self.swept[i])
        return s.union_all(regions)
