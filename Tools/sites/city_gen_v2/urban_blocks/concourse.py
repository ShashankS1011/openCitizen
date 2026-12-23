"""Fit the two station portals to the actual terrain on either side.

The original station generator sampled the continuous landscape before the
discrete terrace was cut. One portal of each waterfront hall straddles a
different level. There the public flight has a small crossfall at the toe
to follow the street below. The upper floor stays horizontal.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .plans import Axis

STATION = 'urb_transit_hub_plaza_48m'
SHA = 'a98932740497e24ff62db4d6441b0985ddecbc26aa7c7104286457ca5dd94b1f'
CROWN = .026
# The structural lip of the stair sits 22 mm above the indoor nave.
SILL = .048
NAVE = .22
TOP = 25.36
TREAD = .336
XS = (-7.2, -6., -4., -2., 0., 2., 4., 6., 7.2)


@dataclass(frozen=True)
class Foyer:
    block: int
    steps: int = 0
    toe: tuple = ()
    landing: float = 0.

    @property
    def last(self):
        return TOP + self.steps*TREAD + (1.37 if self.steps>12 else 0.)

    def cross(self, x):
        for i, (a,b) in enumerate(zip(XS,XS[1:])):
            if x <= b + .001:
                return self.toe[i] + (self.toe[i+1]-self.toe[i])*(x-a)/(b-a)
        raise ValueError('Outside entrance width')

    def courses(self):
        # Distance, fraction of total drop. Equal-height pairs are landings.
        yield 23.986, 0.
        yield TOP, 0.
        if self.steps > 12:
            first = self.steps//2
            y = TOP+first*TREAD
            yield y, first/self.steps
            yield y+1.37, first/self.steps
        yield self.last, 1.


# Relative to grade at the high door. Measured from rendered ground chunks
# across each 14.4 m entrance. Include a small drainage lip above the road.
HALLS = {
    113: Foyer(113), 729: Foyer(729), 782: Foyer(782),
    761: Foyer(761, 10, (-1.473,)*9),
    641: Foyer(641, 17, (-2.686, -2.610, -2.512, -2.425, -2.352,
                         -2.277, -2.195, -2.133, -2.117)),
}


def fitted(hall, sections):
    """Match both faces of an inter-block entrance to the installed lot.

    The low door of hall 761 lands on 43. Its new paved walk is 4.332 m
    (4.334 on the brass inlay), above the 4.140 m old terrace. The paved
    edge starts just beyond the last riser. Bridge the old gutter with a
    440 mm stone sill, 4 mm proud of the highest inlay. Keep the original
    entrance length, upper door, nosings and all ten equal risers.
    """
    if hall.block == 761 and 43 in sections:
        return Foyer(761, hall.steps, (-1.302,) * len(XS), .44)
    return hall


def survey(site, catalogue):
    if catalogue[STATION]['sha256'] != SHA:
        raise ValueError('Remeasure the installed concourse before fitting stairs')
    instance = site.city['block_part_ids'].index(STATION)
    for index, row in enumerate(site.city['instances']):
        if row and row[0] == instance:
            _, _, x, y, original, yaw = row
            axis = Axis(x, y, yaw)
            # Match the high threshold, not the middle, which can be over a road.
            gate = axis.box(-2., -27., 2., -25.)
            matches = [k for k in HALLS if site.poly[site.by_id[k]].covers(gate)]
            if len(matches) != 1:
                raise ValueError(('Ambiguous high door', index, matches))
            bid = matches[0]
            ground = site.blocks[site.by_id[bid]]['z']
            yield HALLS[bid], index, axis, ground, original


def reservations(site,catalogue):
    """Protect the full flight and a turning space beyond its last riser.

    A descent frequently lands in the adjacent terrace's building area.
    Register in world XY, shared by both parcel and street-furniture passes.
    """
    if STATION not in catalogue:
        return
    for hall,_,axis,_,_ in survey(site,catalogue):
        if hall.steps:
            yield axis.box(-8.58,23.1,8.58,hall.last+2.69)


def section(m, foyer):
    """Broad civic stair with brass nosings and a landing above the lower walk."""
    from ..harbour.metal import plate
    from .fabrication import ASHLAR
    if not foyer.steps:
        raise ValueError('Level plaza')
    grid = list(foyer.courses())
    high = SILL

    def z(x, fraction):
        return high + fraction*(foyer.cross(x)-high)

    def row(start, end, rise, lower, coat, depth, lift=0., solid=False, left=None, right=None):
        # Independently sloped ends, watertight returns. Panels span from
        # street to the hall wall. A common ramp is used only for collision.
        xx = XS if left is None else (left, right)
        top = [[(x,y,z(x,f)+lift) for x in xx] for y,f in ((start,rise),(end,lower))]
        base = [[(x,y,h-depth) for x,y,h in edge] for edge in top]
        for i in range(len(xx)-1):
            for k in (0,1):
                face = [top[0][i],top[0][i+1],top[1][i+1]] if not k else [top[0][i],top[1][i+1],top[1][i]]
                m.face(face,coat,solid)
                if depth:
                    m.face([(x,y,h-depth) for x,y,h in face[::-1]],coat,solid)
        if depth:
            for a,b in ((0,1),(1,0)):
                for i in range(len(xx)-1):
                    m.face([base[a][i+a],base[a][i+b],top[a][i+b],top[a][i+a]],coat,solid)
            for i,a,b in ((0,1,0),(-1,0,1)):
                m.face([base[a][i],base[b][i],top[b][i],top[a][i]],coat,solid)

    if foyer.landing:
        a, b = foyer.last, foyer.last + foyer.landing
        row(a, b, 1., 1., ASHLAR, .23, solid=True)
        for d in (.047, .122, .193):
            row(a+d, a+d+.018, 1., 1., m.bronze, .009, lift=.003)

    for (y1,f1),(y2,f2) in zip(grid,grid[1:]):
        row(y1,y2,f1,f2,-1,.23,solid=True)
        row(y1,y2,f1,f2,m.graphite,1.05,lift=-.156)
        if f1 == f2:
            row(y1,y2,f1,f2,ASHLAR,.167)
            for d in (.129,.17,.297):
                row(y2-d-.019,y2-d,f1,f2,m.bronze,.005,lift=.003)
        else:
            number = round((f2-f1)*foyer.steps)
            for i in range(number):
                advance = y1+i*TREAD
                step = f1+(i+.5)/foyer.steps
                row(advance,advance+TREAD,step,step,m.slate if i%4 else ASHLAR,.245)
                row(advance+TREAD-.057,advance+TREAD+.006,step,step,m.steel,.031,lift=.009)
                for d in (.071,.107):
                    row(advance+TREAD-d-.018,advance+TREAD-d,step,step,m.tire,.005,lift=.003)
                for x in (-6.15,-2.02,2.02,6.15):
                    row(advance+TREAD-.047,advance+TREAD-.020,step,step,m.warm,.005,
                        lift=.012,left=x-.27,right=x+.27)
        for x in (-7.065,-3.69,3.69,7.065):
            a, b = z(x,f1), z(x,f2)
            post=m.moved(x,0,0,90.)
            plate(post.elevation(),[(y1,a-.24),(y2,b-.24),(y2,b+1.04),(y1,a+1.04)],-.058,.058,-1,True)
            exterior=abs(x)>6.
            for level,size,material in ((1.047,.075,m.bronze),(.913,.05,m.steel),(.15,.098,m.graphite)):
                post.beam((y1,0,a+level),(y2,0,b+level),size,material,n=10)
            if exterior:
                # A cast cheek meets the uneven street at a buried edge.
                plate(post.elevation(),[(y1,-3.3),(y2,-3.3),(y2,b+.77),(y1,a+.77)],-.121,.121,ASHLAR)
                post.beam((y1,0,a+.77),(y2,0,b+.77),.183,m.graphite)
                post.beam((y1,0,a+.804),(y2,0,b+.804),.042,m.warm)
            else:
                post.beam((y1,0,a+.47),(y2,0,b+.47),.028,m.steel)
            count = max(1,math.ceil((y2-y1)/1.29))
            for i in range(count):
                t=(i+.35)/count
                q=post.moved(y1+t*(y2-y1),0,a+t*(b-a))
                q.box(0,0,.418,.108,.109,1.244,m.graphite,cut=.014)
                q.box(0,0,.98,.164,.161,.089,m.steel,cut=.028)
                q.box(0,0,.066,.232,.214,.31,m.bronze,cut=.025)


def set_out(site, catalogue, *, sections=()):
    """Old parent row, expected site pose and revised pivot. Keep the row index."""
    corrections, placements, walks = [], [], []
    selected = frozenset(sections)
    for hall, index, axis, z, old in survey(site, catalogue):
        hall = fitted(hall, selected)
        corrections.append([index, axis.x, axis.y, old, axis.angle, round(z+CROWN-NAVE,5)])
        if hall.steps:
            key = f'ub49_entry{hall.block}'
            placements.append([key,[axis.x,axis.y,z,axis.angle]])
        # The Capitol skywalk continues through the north door. Preserve
        # its two rows of columns and walk between them.
        half = 1.10 if hall.block == 729 else 1.89
        for x in (-half, 0., half):
            path = [(-26.,.02),(-23.,.054),(23.,.054)]
            if hall.steps:
                path += [(y, SILL + f*(hall.cross(x)-SILL)) for y,f in hall.courses()]
                path += [(hall.last+.7, hall.cross(x))]
            else:
                path.append((26.,.02))
            walks.append([hall.block,13,*(round(float(q),5) for y,h in path for q in (*axis.xy(x,y),z+h))])
    if len(corrections)!=len(HALLS):
        raise ValueError('Missing concourse')
    return corrections, placements, walks
