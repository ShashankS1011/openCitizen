"""Folded masonry and metalwork under the surveyed terrace lip.

X follows the wall. Positive depth in the drawings projects into the street
(local -Y). Vertical rails interpolate between a level cornice and the actual
street grade. Even the smallest ribs are let into the load-bearing back.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from ...quarters.wards import unit
from ...urban_blocks.fabrication import ASHLAR, CHAR, CONCRETE


@dataclass(frozen=True)
class _Finish:
    ground: int
    coping: int
    blade: int
    trim: int
    style: str
    spacing: int


def _finish(m, zone, seed):
    light = unit(zone, seed, "stone") < .49
    if zone == "capitol_civic":
        return _Finish(m.darkport, ASHLAR if light else m.hull, m.bronze, m.brass, "fan", 3)
    if zone == "hillside_oldtown":
        return _Finish(CHAR, m.sand if light else m.plaster, m.woodgrain, m.bronze, "vault", 4)
    if zone == "midtown_residential":
        return _Finish(m.graphite, m.stone, m.wood if light else m.timber, m.brass, "garden", 4)
    if zone == "neon_underworld":
        return _Finish(m.black, m.cobalt if light else m.slate, m.slate if light else m.cobalt, m.bronze, "loom", 2)
    if zone == "maritime_harbor":
        return _Finish(m.darkport, m.hull if light else m.armour, m.cobalt, m.steel, "tide", 4)
    if zone == "grand_starport":
        return _Finish(m.graphite, m.hull, m.slate if light else m.cobalt, m.brass, "tide", 3)
    if zone in ("industrial", "east_foundry"):
        return _Finish(m.tire, CONCRETE, m.armour, m.orange, "tide", 5)
    return _Finish(m.tire, ASHLAR, m.bronze, m.brass, "vault", 3)


class _Wall:
    def __init__(self, m, width, left, right, finish):
        self.m = m
        self.f = finish
        self.low = min(left, right)
        self.radius = width*.5 - .006
        self.span = width - .25
        self.mid = -(left + right)*.5
        self.grade = (left-right)/width

    def street(self, x):
        return self.mid + self.grade*x

    def level(self, x, h):
        return (self.street(x)+.087)*(1.-h) - .157*h

    def rail(self, left, right, profile, slot, grade=False):
        self.m.loft([[(x, -d, z + (self.street(x) if grade else 0.)) for d, z in profile]
                     for x in (left, right)], slot)

    def rib(self, path, slot, ridge=0.):
        """Sections specify horizontal fraction, rise, width and projection.

        A bent strip has a continuous ridge even on the trailing slope.
        The back face of the complete strip is buried inside the substrate.
        """
        sections = []
        for u, h, width, depth in path:
            x = self.span * (u-.5)
            a, b = x-width*.5, x+width*.5
            za, zb = self.level(a, h), self.level(b, h)
            row = [(a, -depth, za)]
            if ridge:
                row.append((x, -depth-ridge, self.level(x, h)))
            row.extend(((b, -depth, zb), (b, -.064, zb), (a, -.064, za)))
            sections.append(row)
        self.m.loft(sections, slot)

    def case(self, glow, east):
        r, f, m = self.radius, self.f, self.m
        # A 3 mm embed avoids coplanar faces on the parent terrace. Only
        # this closed structural shell is part of pedestrian collision.
        m.loft([[(x, y, z) for x, z in (
            (-r, self.street(-r)-.045), (r, self.street(r)-.045),
            (r, -.051), (-r, -.051))] for y in (.003, -.075)], f.ground, True)
        a = r-.004
        self.rail(-a, a, ((.155, -.022), (.062, -.022), (.062, .111),
                          (.115, .111), (.155, .071)), f.coping, True)
        self.rail(-a, a, ((.17, -.123), (.138, -.158), (.062, -.158),
                          (.062, -.056), (.17, -.056)), f.coping)
        self.rail(-a+.007, a-.007, ((.126, -.185), (.063, -.185), (.063, -.149),
                                    (.126, -.149)), f.trim)
        for side in (-1., 1.):
            u = .5+side*(r-.063)/self.span
            self.rib(((u, .0, .102, .136),
                      (u, 1., .079, .119)), f.coping, .019)
        if glow:
            if self.low >= .85:
                # The jamb sleeve crosses the metal ridge. Its luminous
                # centre stays behind the edge of its upper rain guard.
                u = .5+(1. if east else -1.)*(r-.063)/self.span
                d = min(.51, .87/(self.low-.24))
                self.rib(((u, .35, .121, .158),
                          (u, .35+d, .121, .171)), m.graphite)
                self.rib(((u, .35+d*.066, .044, .165),
                          (u, .35+d*.91, .044, .173)), m.warm)
            else:
                w = self.span*.119
                x = self.span*(.25 if east else -.25)
                self.rail(x-w-.061, x+w+.061, ((.134, -.207), (.072, -.207),
                          (.072, -.137), (.134, -.137)), m.graphite)
                self.rail(x-w, x+w, ((.145, -.191), (.123, -.191), (.123, -.152),
                                     (.145, -.152)), m.warm)


def _toe(q, phase):
    """Short rises are slotted at their feet instead of compressing a tall grille."""
    count = int(q.span/.56) + 1
    pitch = q.span/count
    for i in range(count):
        a = (i+.5)/count
        w = pitch*(.68 if (i+phase)%4 else .48)
        q.rib(((a-.061/count, .0, w, .095), (a+.044/count, .82, w, .121),
               (a+.054/count, 1., w-.049, .104)), q.f.blade)
        if (i+phase)%3 == 0:
            u = a - .19/count
            q.rib(((u-.054/count, .075, .045, .131),
                   (u+.047/count, .909, .029, .134)), q.f.trim)


def _palm(q, phase):
    """Pairs of rising bronze flutes flare out from a splayed masonry shoe."""
    f, w = q.f, q.span
    count = 2 if w/(q.low-.22) > 2.85 and phase%3 else 1
    rays = 2 if count==2 else 3 + phase%2
    for j in range(count):
        c = (j+.5)/count
        root = w/count*.143
        for s in (-1., 1.):
            for i in range(rays):
                t = (i+1)/rays
                x = s*t/count
                a = min(.127, w/(count*rays)*.116)
                q.rib(((c+.066*x, 0., a*.48, .088+.021*t),
                       (c+.172*x, .33, a*.89, .098+.019*t),
                       (c+.303*x, .70, a, .102+.019*t),
                       (c+.43*x, 1., a*1.28, .118+.02*t)),
                      f.trim if i==rays-1 or (i+phase)%3==1 else f.blade,
                      .014 if i%2 or count==1 else 0.)
            if rays==3:
                q.rib(((c+s*.431, .0, w*.098, .132),
                       (c+s*.394, .237, w*.067, .114),
                       (c+s*.274, .618, min(.072, w*.016), .093)), f.coping, .013)
        q.rib(((c, -.011/(q.low-.244), root, .152), (c, .21, root*.53, .146),
               (c, 1., root*.133, .134)), f.coping, .018)
        q.rib(((c, .018, min(.091, root*.19), .172),
               (c, .976, min(.043, root*.116), .156)), f.trim)


def _garden(q, phase):
    """Bent bronze or timber leaves carried by a heavier stone web."""
    f = q.f
    n = min(3, max(2, round(q.span/1.54)))
    w = min(.165, .118*q.span/n)
    for i in range(n):
        c = (i+.5)/n
        direction = (1. if (phase+i)%2 else -1.)/n
        for s in (-1., 1.):
            a = s*direction
            d = .14 if s>0 else .095
            q.rib(((c-.348*a, .0, w*1.34, d-.009),
                   (c-.31*a, .22, w*1.17, d),
                   (c-.121*a, .443, w*.87, d+.006),
                   (c+.194*a, .641, w*.72, d),
                   (c+.346*a, .819, w*.84, d-.012),
                   (c+.388*a, 1., w*.89, d-.017)),
                  f.coping if s>0 else f.blade, .015 if s>0 else .0)
        u = c-.348*direction
        q.rib(((u, .021, w*.69, .162), (u+.042*direction, .223, w*.34, .166)), f.trim)


def _loom(q, phase):
    """Geometric cross bracing with a copper clasp through the high knot."""
    n = min(5, max(3, round(q.span/1.11)))
    w = min(.128, .14*q.span/n)
    for i in range(n):
        c = (i+.5)/n
        for s in (-1., 1.):
            a = s/n
            front = ((i+phase)%2 == 0) == (s>0)
            d = .14 if front else .107
            q.rib(((c-.374*a, .0, w*1.30, d),
                   (c-.221*a, .436, w, d-.008),
                   (c+.302*a, .768, w*.81, d),
                   (c+.351*a, 1., w*.65, d+.01)),
                  q.f.coping if front else q.f.blade)
        if (i+phase)%2:
            q.rib(((c, .51, w*1.29, .153), (c, .647, w*1.15, .162)), q.f.trim, .009)


def _vault(q, phase):
    """Pairs of moulded shoulder stones turn into a shallow timber screen."""
    f = q.f
    n = min(3, max(1, int(q.span/1.46)))
    splines = (.153, .53) if n < 3 else (.35+.1*(phase%2),)
    for i in range(n):
        center, r = (i+.5)/n, .437/n
        w = min(.14, q.span*r*.216)
        top = (center-.5)*q.span
        outline = []
        for s in (-1., 1.):
            x = top+s*r*q.span
            a, b = x+s*w*.5, x-s*w*.5
            z = min(.124, (q.low-.24)*.128)
            side = [((a,q.level(a,h)), (b,q.level(b,h))) for h in (0., .548)]
            for u, h, dx, dz in ((.897, .748, .45, .19), (.573, .904, .305, .411)):
                x = top+s*u*r*q.span
                side.append(((x+s*w*dx, q.level(x, h)+z*dz),
                             (x-s*w*dx, q.level(x, h)-z*dz)))
            if s < 0:
                outline.extend(side)
                outline.append(((top, q.level(top, 1.)), (top, q.level(top, 1.)-z)))
            else:
                outline.extend(reversed(side))
            for dist in splines:
                q.rib(((center+s*r*dist, .0, w*.71, .118),
                       (center+s*r*dist*.82, .89, w*.51, .096)), f.blade)
        q.m.loft([[(a,-.143,z1), (b,-.143,z2), (b,-.063,z2), (a,-.063,z1)]
                  for (a,z1),(b,z2) in outline], f.coping)
        q.rib(((center, .812, w*.61, .162),
               (center, 1., w*1.39, .155)), f.trim)
    h = .203
    bar = q.span*(1.-.126/n)
    q.rib(((.5, h-min(.049, .087/(q.low-.244)), bar, .124),
           (.5, h, bar, .119)), f.trim)


def _tide(q, phase):
    """Raked folded blades with a thicker weather lip on their leading edges."""
    f = q.f
    n = max(4, min(8, round(q.span/.68)))
    w = q.span/n
    side = -1. if phase%4 < 2 else 1.
    for i in range(n):
        a = (i+.5)/n
        shift = side/n
        lip = (phase+i)%3 == 0
        toe = ((i+phase)%3)*.06
        q.rib(((a-.197*shift, .0, w*.356, .094),
               (a+.094*shift, .185+toe, w*.571, .129),
               (a+.17*shift, .78+toe, w*.539, .142),
               (a+.11*shift, 1., w*.428, .125)), f.coping if lip else f.blade, .023)
        if lip:
            u = a-.149*shift
            q.rib(((u+.267*shift, .265, .051, .153),
                   (u+.319*shift, .702, .049, .164)), f.trim)


def bay(m, width, drop_left, drop_right, zone, seed, ordinal=0):
    """Add one fully backed panel. Pass one seed per run and its zero-based bay number."""
    if (not all(map(isfinite, (width, drop_left, drop_right))) or
            not 2.7-1.e-6 <= width <= 6.6+1.e-6 or
            min(drop_left, drop_right) < .4-1.e-6 or max(drop_left, drop_right) > 4.+1.e-6 or
            abs(drop_left-drop_right) > .1*width + 1.e-6):
        raise ValueError("Street revetment outside measured grade or bay envelope")
    f = _finish(m, zone, seed)
    q = _Wall(m, width, drop_left, drop_right, f)
    phase = int(unit(zone, seed, "flutes")*120) + ordinal
    glow = phase%f.spacing == 0
    q.case(glow, unit(zone, seed, "jamb") >= .5)
    if q.low < .85:
        _toe(q, phase)
    else:
        detail = {"fan": _palm, "garden": _garden, "tide": _tide, "vault": _vault, "loom": _loom}
        detail[f.style](q, phase)
