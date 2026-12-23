"""Service cores sandwiched between functional street trades.

The structure and available fronts are fixed by the load paths. Reuse the
unscaled fitted interiors for each occupier. Keep the customer and service
routes on the same worktops as the adjoining shop streets.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from ...nightlane import catalogue as lane
from ...quarters.wards import unit
from ...tenants50 import catalogue as tenants
from ..crowns.saddle import ALLOY, DARK, HONEY, INK, SLATE, SPAR, _slot
from .piers import WALK

WALNUT = _slot("MI_PBR_WalnutPolished")
TOP = WALK-.04+4.32+.011

USES = {
    "tn50_"+k: v for k, v in tenants.UNITS.items()
}
USES.update({"nl41_"+k: v for k, v in lane.UNITS.items() if v[2] is not None and k!="dispatch"})


@dataclass(frozen=True)
class Bank:
    # One half-bay is always mirrored in position, never in room coordinates.
    side: int
    end: int
    start: float
    front: float
    length: int
    depth: float
    width: float

    @property
    def x(self):
        return self.side * (self.start+self.length*.5)

    @property
    def y(self):
        return self.end * (self.front+self.depth*.5)

    def fronts(self, outer):
        direction = self.end * (1 if outer else -1)
        n = int(self.length/self.width)
        for k in range(n):
            x = self.side * (self.start+(k+.5)*self.width)
            y = self.y+direction*self.depth*.5
            yield x, y, direction

    @property
    def inside(self):
        return self.depth-2*(self.width*.5+1.)


def design(r):
    # Enough space for the public aisle behind the exterior piers, even
    # where the street narrows under the hip of a chamfered corner.
    sizes = {
        "pier":  ((16, 8), (12, 6), (12, 6), (16, 8)),
        "hall":  ((6, 6), (8, 4), (6, 6), (8, 4)),
        "cape":  ((18, 6), (16, 8), (16, 8), (18, 6)),
        "ridge": ((24, 8), (24, 6), (24, 8), (24, 6)),
    }
    for (side, end), (length, width) in zip(
        ((-1,-1), (1,-1), (1,1), (-1,1)), sizes[r.tag], strict=True
    ):
        offset = 1.12 if r.tag == "ridge" else .53
        front = r.span + (.91 if end*side>0 else .53)
        depth = width + 2. + (3.06 if r.tag == "ridge" else 1.42)
        yield Bank(side, end, r.span+offset, front, length, depth, width)


def workroom(q, h, length, r, outward):
    # Laminated shields wrap the end of the load-bearing well. The ribs
    # also read in perspective through the covered cross passage.
    q.box(0., .02, h*.5, length, .42, h, SPAR, True, cut=.138, segments=3)
    q.box(0., -.218, h*.535, length-.218, .196, h*.858, r.cladding, cut=.09, segments=2)
    n = max(3, int(length/.96))
    step = (length-.526)/n
    for k in range(n):
        x = (k-.5*(n-1))*step
        q.box(x, -.331, 2.413, step-.038, .117, 3.585, DARK, cut=.044)
        if not outward and 0 <= k-n//2 <= 1:
            q.box(x, -.399, 2.16, step-.103, .083, 2.86, ALLOY, cut=.039, segments=2)
            q.box(x, -.466, 2.636, step-.148, .074, .311, INK, cut=.032)
            q.box(x, -.504, 2.639, step-.185, .014, .067, r.lamp)
        else:
            for i in range(4):
                q.box(x, -.435, 3.46+.133*i, step-.067, .145, .066, ALLOY)
            q.box(x, -.402, 1.912, step-.083, .047, 2.308, SLATE)
            q.box(x, -.437, 1.744, step-.137, .033, .051, r.trim)
    q.box(0., -.281, .362, length+.076, .468, .424, INK, True, cut=.09)
    q.box(0., -.538, .523, length-.184, .086, .093, ALLOY)
    q.box(0., -.395, 4.341, length-.12, .421, .227, r.trim, cut=.057)
    if length > 8.:
        for sign in (-1., 1.):
            # Tall return fins carry the head of the opening into the
            # floor. Inset the light from the arris.
            x = sign*(length*.5-.266)
            q.box(x, -.322, h*.5, .471, .844, h, r.cladding, True, cut=.143, segments=3)
            q.box(x, -.752, 2.714, .106, .039, 3.299, r.lamp, cut=.016)


def structure(m, r):
    for wall in design(r):
        h, d, w = r.clear, wall.depth, wall.length
        q = m.moved(wall.x, wall.y)
        q.box(0., 0., h*.5, w+.1, wall.inside+.046, h+.034, SPAR, True, cut=.186)
        for s in (-1., 1.):
            workroom(q.moved(s*(w*.5+.121), 0., yaw=s*90.), h, d+.047, r, s==wall.side)
        # Tight upper closure lands on the full width of the service core.
        q.box(0., 0., .5*(h+TOP), w+.09, d-.126, h-TOP+.022,
              DARK, True, cut=.147, segments=3)
        for s in (-1., 1.):
            f = q.moved(0., s*d*.5, yaw=180. if s==1 else 0.)
            f.box(0., -.344, TOP+.159, w+.57, 1.316, .416, r.cladding, cut=.2, segments=3)
            f.box(0., -.503, TOP+.072, w+.37, 1.321, .154, SPAR, cut=.174, segments=3)
            f.box(0., -1.175, TOP+.092, w-.075, .054, .068, r.trim)
            f.box(0., -.722, TOP-.071, w-.412, .202, .062, HONEY)
            f.box(0., -.049, h-.098, w+.516, .554, .248, r.trim, cut=.096)
            length = h-TOP-.638
            for j in range(int(w*2)):
                f.box((j-w+.5)*.5, -.17, (TOP+h)*.5+.105, .073, .388, length,
                      WALNUT if r.tag in ("hall","pier") else ALLOY, cut=.018)
            n = int(w/wall.width)
            for k in range(n+1):
                x = (k-n*.5)*wall.width
                f.box(x, -.372, h*.5+.061, .174, .687, h+.047, SPAR, True, cut=.07, segments=2)
                f.box(x, -.732, 2.617, .082, .063, 2.7, r.trim, cut=.026)


@dataclass(frozen=True)
class Lease:
    name: str
    x: float
    y: float
    facing: int
    spine: int
    outer: bool

    @property
    def origin(self):
        return self.x, self.y, WALK-.04+.011, 180. if self.facing==1 else 0.


def lettings(r, address, district):
    industrial = district in ("east_foundry","grand_starport","maritime_harbor")
    busy = district in ("neon_underworld","hillside_oldtown")
    # A commercial strip gets a preferred trade and a strong penalty on
    # repetition within, opposite and immediately behind an existing front.
    seen = {}
    for i, row in enumerate(design(r)):
        for outer in (False, True):
            stock = [k for k, shape in USES.items() if shape[0]==row.width]
            for x, y, facing in row.fronts(outer):
                def score(name):
                    target = (name in ("tn50_chandler","tn50_cast","nl41_splice") if industrial else
                              name in ("nl41_broth","nl41_dye","nl41_overhaul") if busy else
                              name in ("tn50_chart","tn50_oven","tn50_dive"))
                    noise = unit("arcade-lease", address, district, i, int(outer), x, name)
                    return noise+.34*target-1.86*sum(
                        max(0., 1.-math.dist((x,y),x0)/22.) for x0 in seen.get(name,()))
                key = max(stock, key=score)
                seen.setdefault(key, []).append((x,y))
                yield Lease(key, x, y, facing, i, outer)

