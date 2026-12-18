"""Pedestrian cuts through the interior of a Meridian block, in metres.

The existing 'alleys' layer defines open public streets. Reserve those unchanged.
These smaller groups turn their rooms inwards and make two more entrances to the
block. Build the two flanks, shade, overhead links and trench as one transaction.
"""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import random

import shapely as s

from .plan import Axis, Parcel
from .reserve import FOUNDRY
from .ribbons import strips
from .network import acceptable
from .canopies import Fixture

BACK = 'urb_back_alley_16m'
WALK = 'mkvm_open_mezzanine_catwalk_6m'
WIDTH = 3.80
HALF = WIDTH / 2
OFFSET = 4.4
PITCH = 4.
SHALLOW = 1.4
STREET = 3.2
HOUSE = 6.04


@dataclass(frozen=True)
class Pattern:
    form: str
    run: float
    left: float
    right: float

    @property
    def depth(self):
        if self.form == 'stair':
            return 9.2
        span = 6.0 if self.form == 'hook' else WIDTH
        return span + self.left + self.right + (OFFSET if self.form == 'turn' else 0)

    @property
    def offset(self):
        return (self.left - self.right)/2

    @property
    def path(self):
        half = self.run*.5
        if self.form == 'turn':
            a, b = self.offset - OFFSET*.5, self.offset + OFFSET*.5
            return ((-half, a), (0., a), (0., b), (half, b))
        return ((-half, self.offset), (half, self.offset))

    def flanks(self):
        """(x0, x1, facade y, face sign, max depth), frontage facing centre.

        At the two turns, the short opposing walls terminate a full four metres
        apart. Offset exceeds the clear width, interrupting line of sight even
        without a support, railing, planter or cart in the walking space.
        """
        h = self.run*.5
        if self.form == 'stair':
            return
        if self.form == 'turn':
            a, b = self.path[0][1], self.path[-1][1]
            yield -h, PITCH/2, a-HALF, -1, self.left
            yield -h, -PITCH/2, a+HALF, 1, self.right+OFFSET
            yield PITCH/2, h, b-HALF, -1, self.left+OFFSET
            yield -PITCH/2, h, b+HALF, 1, self.right
        else:
            lane = 3.0 if self.form == 'hook' else HALF
            yield -h, h, self.offset-lane, -1, self.left
            yield -h, h, self.offset+lane, 1, self.right

    def seat(self, b, frame, address):
        return Parcel(b.id, self.form, frame, b.z, self.run, self.depth,
                      24.4 if self.form != 'stair' else 17.84, kind='passage',
                      zone=b.zone, address=address, through=True, route=self.path)


@lru_cache(None)
def patterns(form):
    rows = []
    if form == 'stair':
        return (Pattern(form, 18., 0, 0),)
    if form == 'hook':
        return tuple(Pattern(form, 16., a, b)
                     for a, b in [(1.4, 1.4), (1.4, 1.8), (1.8, 1.8)])
    pairs = ((STREET, STREET), (SHALLOW, STREET), (SHALLOW, SHALLOW))
    if form == 'turn':
        lengths = (20, 28, 36)
    else:
        pairs = ((HOUSE, HOUSE), (HOUSE, STREET), (HOUSE, SHALLOW), *pairs)
        lengths = (16, 20, 24, 28, 32, 36)
    for a, b in pairs:
        for length in lengths:
            rows.append(Pattern(form, float(length), a, b))
    return tuple(rows)


def hall_gates(b):
    """Look along each noodle hall, a little forecourt between the two thresholds."""
    for j in b.site.primary.query(b.plot):
        key, r = b.site.shells[j]
        if key == FOUNDRY:
            for direction in (-1, 1):
                yield Axis(*r[2:4], r[5] + direction*90).subframe(15.27, 0.)


def seats(b, space, specs, rng):
    # First consider a direct continuation of a surviving V4 covered passage.
    for door in hall_gates(b):
        for spec in specs:
            q = door.subframe(spec.run*.5, -spec.path[0][1])
            yield 420. + rng.random()*9 + spec.run, spec, q, True
    # Search both predominant bearings. A space 12 metres deep can hold either
    # two short side wings or a long warehouse elbow with a high inside corner.
    depths = sorted({round(q.depth+.03, 2) for q in specs})
    prior = b.free
    b.free = space
    runs = strips(b, depths, 16.08, .64, 3)
    b.free = prior
    available = sorted(specs, key=lambda h: -(h.run*h.depth))
    tilt = rng.uniform(.22, .93)
    for line in runs:
        used = set()
        for spec in available:
            if spec.form in used or spec.depth > line.depth or spec.run > line.width:
                continue
            used.add(spec.form)
            size = .75*spec.run + .79*spec.depth
            bonus = {'turn': 15., 'stair': 2., 'hook': 1., 'close': -2.}[spec.form]
            if spec.form == 'close' and spec.depth < 8.2:
                continue
            for seat in (0, 1, -1):
                if seat and line.width - spec.run < 3.85:
                    break
                q = line.seat(spec.run, spec.depth, seat*tilt, rng.random() < .5)
                yield size + bonus + rng.random()*9., spec, q, False


def plausible(b, p, space, access):
    if not space.covers(p.shape):
        return False
    if b.hard_tree.query(p.path, predicate='intersects').size:
        return False
    if b.outlines.query(p.path, predicate='intersects').size:
        return False
    if not access.surface.covers(p.path):
        return False
    return True


def backed(b, p):
    # A service wall works as a lining on an existing building or at the rear
    # of a block. Prefer real neighbours on the outside of the two flanks.
    n = 0
    for side in (-1, 1):
        for x in (-.33, .0, .33):
            v = side * p.depth*.5
            line = p.axis.line(x*p.width, v, x*p.width, v+side*5.4)
            if b.site.primary.query(line).size:
                n += 1
    return n


def arrange(b, reserve, access, stairs=False):
    if not access.entries:
        return []
    rng = random.Random(7142 + b.id*4877)
    intense = b.zone in ('east_foundry', 'neon_underworld')
    civic = b.zone in ('grand_starport', 'capitol_civic')
    noodle = any(hall_gates(b))
    if not noodle and rng.random() > (.91 if intense else .21 if civic else .37):
        return []
    forms = ['turn', 'close']
    if intense or noodle or rng.random() < .37:
        forms.append('hook')
    if stairs:
        forms.append('stair')
    preferred = rng.choices(forms, weights=[33, 16, 23, 28][:len(forms)])[0]
    specs = [q for form in forms for q in patterns(form)]
    space = reserve.difference(b.avenue)
    out = []
    quota = 1 + int(intense and b.plot.area > 5900) + int(b.plot.area > 17000)
    for j in range(quota):
        if space.area < 140:
            break
        s.prepare(space)
        key = 200000+b.id*10+j
        proposals = sorted(seats(b, space, specs, rng),
                           key=lambda h: -(h[0]+(29 if h[1].form == preferred else 0)))
        best = []
        for score, spec, frame, joined in proposals:
            p = spec.seat(b, frame, key)
            if not plausible(b, p, space, access):
                continue
            count = backed(b, p)
            if not joined and spec.form == 'hook' and count < 2:
                continue
            best.append((score + count*2.6 + (29 if spec.form == preferred else 0), p, spec, joined))
            if len(best) >= 10:
                break
        for _, p, spec, joined in sorted(best, key=lambda h: -h[0]):
            test = b.parcels + [p]
            if not all(acceptable(r, q) for q, r in zip(test, access.test(test))):
                continue
            b.add([p], gap=1.35)
            out.append(p)
            b.passage_plans[key] = (spec, joined)
            space = space.difference(p.shape.buffer(8., join_style='mitre').union(p.path))
            preferred = rng.choice([f for f in forms if f != spec.form])
            break
        else:
            break
    return out

# A port lane is repaired with salvaged timber, stitched sailcloth and a
# shipwright's cold room. Farther uphill the masonry and trade mix change.
CHARACTER = {
    'east_foundry': (('steel','steel','stone'), ('loom','tray','cord','walk'),
                     ('hatch','splice','overhaul','valve')),
    'neon_underworld': (('steel','stone'), ('cord','cord','loom','walk'),
                        ('tap','drop','broth','optic')),
    'capitol_civic': (('shale','stone','shale'), ('vault','loom','vault','cord'),
                      ('optic','garden','drop','dye')),
    'grand_starport': (('steel','steel','stone'), ('loom','tray','walk','vault'),
                       ('ice','splice','hatch','optic')),
    'maritime_harbor': (('quay','quay','stone'), ('sail','cord','walk','sail'),
                        ('ice','garden','splice','valve')),
    'midtown_residential': (('shale','stone'), ('vault','sail','shade'),
                            ('drop','broth','dye','tap')),
    'hillside_oldtown': (('shale','shale','quay'), ('shade','cord','shade','sail'),
                         ('garden','dye','iris','tap')),
}


def dressing(b, stock, night):
    """Emit actual room fronts and their lofts inside the accepted subplots.

    Each shop has its own entrance to the passage, independent of any gap behind
    its back wall. Only blind equipment faces may stand behind a Cinderhook rail.
    """
    for p in b.parcels:
        if p.kind != 'passage' or p.key == 'bazaar':
            continue
        spec, joined = b.passage_plans[p.address]
        rng = random.Random(431067 + p.address*3767)
        street = p.axis
        used = Counter()
        address = p.address

        def unit(k, a, dz=0., role='cut'):
            return Fixture(b.id, k, a, b.z + dz, address, role)

        if spec.form == 'stair':
            key = rng.choice(('sc42_works', 'sc42_bath'))
            yield unit(key, street, 0, 'climb')
            yield unit('mp42_stone18', street, 0, 'trench')
            continue
        bare = spec.form == 'hook'
        mount = []
        theme = CHARACTER[b.zone]
        if bare:
            yield unit(BACK, street.subframe(0, spec.offset), .03, 'trench')
            offset = rng.choice((-3., -.4, 3.8))
            mount.append((offset, 1.34))
            yield unit(WALK, street.subframe(offset, spec.offset, 90), 5.49, 'gantry')
        else:
            turns = spec.form == 'turn'
            gutter = rng.choice(theme[0])
            if turns:
                length = int((spec.run-PITCH)*.5)
                yield unit('mp42_elbow', street.subframe(0, spec.offset), 0., 'trench')
                legs = [(side*(length+PITCH)*.5, spec.offset+side*OFFSET*.5, length)
                        for side in (-1, 1)]
            else:
                legs = [(0, spec.offset, int(spec.run))]
            for x, y, run in legs:
                # Leave room for light shafts between the opaque spans.
                a = street.subframe(x, y)
                for dx in range(2, run, 4):
                    key = f'mp42_{gutter}04'
                    yield unit(key, a.subframe(dx-run/2, 0, rng.choice([0, 180])), 0., 'trench')
                pitch = rng.uniform(7.7, 10.6)
                n = max(1, int((run+2.8)/pitch))
                start = (run-(n-1)*pitch)*.5
                old = ''
                for i in range(n):
                    which = rng.choice([k for k in theme[1] if k != old])
                    dx = i*pitch+start-run*.5 + rng.uniform(-.78, .78)
                    mount.append((dx+x, 1.72))
                    yield unit('mp42_'+which, a.subframe(dx, 0, rng.choice((0, 180))), 0, 'gantry')
                    old = which

        for x0, x1, y, side, depth in spec.flanks():
            cursor = x0
            while cursor < x1-.05:
                remaining = round(x1-cursor, 2)
                options = []
                if depth >= HOUSE and not bare:
                    options.extend(a for w in (8, 14) for a in stock[w]
                                   if not a['through'] and a['width_m'] <= remaining)
                options.extend(q for q in night.values()
                               if q['family'] in (('service',) if bare else ('workshop', 'service'))
                               and q['depth_m']+.19 <= depth and q['width_m'] <= remaining
                               and not q['through'])
                choices = []
                for q in options:
                    key = q['id']
                    slack = remaining-q['width_m']
                    if 0.1 < slack < 4 or (slack%4 and depth < 2.):
                        continue
                    room = q['family'] == 'workshop'
                    solid = key.startswith('cc41_')
                    score = rng.random()*1.6 - used[key]*.9 + (room*.9 + solid*1.8)
                    if key[5:] in theme[2]:
                        score += 1.15
                    if bare and key in ('nl41_tap', 'nl41_drop'):
                        score -= 1.9
                    choices.append((score, key, q))
                if not choices:
                    raise ValueError((spec, x0, x1, cursor, depth, remaining))
                _, key, q = max(choices)
                w = q['width_m']
                v = cursor+w/2
                frame = street.subframe(v, y, 180 if side < 0 else 0)
                cursor += w
                used[key] += 1
                if key.startswith('cc41_'):
                    yield unit(key, frame.subframe(0., q['depth_m']*.5+.018), 0., 'wing')
                    continue
                base = frame.subframe(0., .19)
                shop = q['family'] == 'workshop'
                yield unit(key, base, 0., 'workshop' if shop else 'service')
                caps = [a for a in night.values() if a['family']=='roof'
                        and a['width_m'] == w and a['bounds_max'][1] <= q['depth_m']]
                upper = [a for a in night.values() if a['family']=='upper'
                         and a['width_m'] == w and a['bounds_max'][1] <= q['depth_m']]
                count = rng.choices([1, 2, 3, 4], [7, 38, 45, 10])[0]
                z = 4.32
                if upper:
                    kind = rng.choice(upper)
                    riser = any(abs(u-v) <= w*.5+half for u, half in mount)
                    for j in range(count):
                        if j and rng.random() < .32:
                            kind = rng.choice(upper)
                        if j == 0 and riser:
                            yield unit(f'mp42_relay{w:02d}', base, z, 'riser')
                        else:
                            yield unit(kind['id'], base, z, 'loft')
                        z += 3.54
                if caps and rng.random() < .44:
                    yield unit(rng.choice(caps)['id'], base, z, 'cap')
