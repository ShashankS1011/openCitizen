"""Load-bearing volumes, modular joinery and projecting loggias.

Each face uses the same shop convention. +X follows the elevation, -Y is
outward, Z is height above a finished storey. Only upper rooms use the
sealed Meridian apartment shader. Roofs, balcony wells and seats are built
as solid geometry with independent shadow lines.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from .fabric import deck, edge, rail, pair, rack, CLAY
from ..waterfront_mesh import rect
from ..windward.panes import window


@dataclass(frozen=True)
class Block:
    x: float
    y: float
    w: float
    d: float
    cut: float

    @classmethod
    def setbacks(cls, b, left, right, front, rear, cut):
        return cls(
            (left - right) * 0.5, (front - rear) * 0.5, b.width - left - right, b.depth - front - rear, cut
        )

    def place(self, p, z=0.0):
        return p.moved(self.x, self.y, z)

    def face(self, p, i, z=0.0):
        """Flat face before corner returns. i=0 street, i=2 opposite."""
        span, deep = (self.w, self.d) if i % 2 == 0 else (self.d, self.w)
        return self.place(p, z).moved(yaw=i * 90.0).moved(y=-deep * 0.5), span - 2.0 * self.cut

    def mitre(self, p, i, z=0.0):
        """The corner following face i, in counterclockwise order."""
        span, deep = (self.w, self.d) if i % 2 == 0 else (self.d, self.w)
        return (
            self.place(p, z)
            .moved(yaw=i * 90.0)
            .moved(x=0.5 * (span - self.cut), y=-0.5 * (deep - self.cut), yaw=45.0),
            math.sqrt(2.0) * self.cut,
        )

    def length(self, p, i):
        b = p.mesh.lot
        if i % 2 == 0:
            return b.b - self.d * 0.5 + self.y * (1 if i == 0 else -1)
        return b.a - self.w * 0.5 + self.x * (1 if i == 3 else -1)

    def line(self, offset):
        return rect(
            self.x,
            self.y,
            0.0,
            self.w + 2.0 * offset,
            self.d + 2.0 * offset,
            self.cut + (2.0 - math.sqrt(2.0)) * offset,
        )

    def shell(self, p, z0, z1, slot=None):
        # The graphite panel is the continuous air seal behind all the joinery.
        p.box(
            self.x,
            self.y,
            0.5 * (z0 + z1),
            self.w,
            self.d,
            z1 - z0,
            p.graphite if slot is None else slot,
            True,
            cut=self.cut,
        )

    def slab(self, p, z, r, h, slot, solid=False):
        p.box(
            self.x,
            self.y,
            z,
            self.w + r * 2,
            self.d + r * 2,
            h,
            slot,
            solid,
            cut=self.cut + (2.0 - math.sqrt(2.0)) * r,
        )

    def rim(self, p, z, r, thick, h, slot, solid=False):
        # A parapet is hollow. Its outward face follows the corner mitres.
        a = self.line(r)
        b = self.line(r - thick)
        q = p.moved(z=z)

        def plane(ring, z):
            return [(x, y, z) for x, y, _ in ring]

        q.loft((a, plane(a, h), plane(b, h), b, a), slot, solid, False)


def split(span, target, seed, minimum=1.172):
    """Vary centre bays and corner modules, retaining the post grid above."""
    n = max(1, round(span / target), math.ceil(span / 6.871))
    if n == 1:
        return ((0.0, span),)
    pitch = span / n
    steps = [-0.5 * span]
    cycle = (0.072, 0.16, 0.011, -0.089, -0.113, 0.024)
    for j in range(n - 1):
        move = cycle[(j * 5 + seed) % len(cycle)] * min(pitch, 2.946)
        steps.append((j + 1) * pitch - span * 0.5 + move)
    steps.append(0.5 * span)
    return tuple(((a + b) * 0.5, b - a) for a, b in zip(steps, steps[1:]))


def vision(p, w, h, key, *, floor=0.702, lintel=0.486, bar=None, blade=False, door=False, slim=False):
    """One sealed bay seated on two stops with a lower insulated panel."""
    if w < 0.93:
        p.box(0.0, -0.06, h * 0.5, w * 0.96, 0.198, h - 0.13, p.armour)
        return
    if door:
        floor = 0.192
    room = (key * 7 + key // 13 + 3) % 16
    shutter = (0, 0, 2, 0, 1, 3, 0, 1, 1, 0, 2, 0, 0, 0)[(key + key // 7) % 14]
    wh = h - lintel - floor
    vw = w - 0.162
    tint = bar if bar is not None else p.steel
    window(p, 0.0, -0.078, floor + 0.5 * wh, vw, wh, room, shutter)
    # The bottom frame doubles as the weight-bearing lower stop.
    p.box(0.0, -0.066, floor - 0.017, w - 0.048, 0.209, 0.151, tint)
    p.box(0.0, -0.047, h - lintel + 0.024, w - 0.044, 0.143, 0.144, p.steel if not slim else tint)
    for q in pair(p, x=0.5 * w - 0.042):
        q.box(0.0, -0.051, floor + 0.5 * wh, 0.095, 0.163, wh + 0.099, p.graphite if not slim else tint)
    # A partly open fold at the room edge, or a separate upper transom.
    if vw > 2.077:
        u = vw * (0.162 if key % 3 else 0.239) * (-1 if key % 2 else 1)
        p.box(u, -0.104, floor + 0.5 * wh, 0.056, 0.096, wh, p.graphite if not blade else tint)
    if not slim and (key % 4 == 0 or w > 3.936):
        y = floor + wh * 0.741
        p.box(0.0, -0.114, y, vw + 0.023, 0.062, 0.049, p.armour)
    if blade:
        x = -0.31 * vw if key % 2 else 0.31 * vw
        p.box(x, -0.21, floor + 0.5 * wh, 0.082, 0.326, wh + 0.44, tint)


def louver(p, w, h, s, slots=4):
    """An exhaust bay reaches a shared service stack."""
    p.box(0.0, -0.068, h * 0.499, w - 0.097, 0.191, h - 0.432, p.armour)
    rack(p.moved(y=-0.135, z=0.535 * h), w - 0.236, 0.513 * h, slots, depth=0.142)
    p.box(0.0, -0.156, h * 0.226, w - 0.291, 0.115, 0.118, s)


def beds(p, width, seed, *, terra=False):
    """A tray of broad sculptural leaves, rooted at the substrate."""
    import random

    rng = random.Random(seed)
    p.box(0.0, 0.0, 0.184, width, 0.386, 0.372, CLAY if terra else p.hull, cut=0.066)
    p.box(0.0, 0.0, 0.373, width - 0.067, 0.326, 0.057, p.graphite)
    count = max(4, round(width * 3.5))
    for j in range(count):
        q = p.moved(
            x=((j + 0.5) / count - 0.5) * (width - 0.171),
            y=rng.uniform(-0.061, 0.061),
            z=0.378,
            yaw=rng.uniform(-15.0, 21.0),
        )
        for sign in (-1, 1):
            h = rng.uniform(0.225, 0.649)
            s = rng.uniform(0.05, 0.204) * sign
            k = rng.uniform(0.063, 0.125)
            # A central folded rib casts a narrow moving shadow on the trough.
            q.loft(
                [
                    [(x, v, z) for x, v in [(u - r, -d), (u + r, -d), (u, d)]]
                    for z, u, r, d in (
                        (0.0, 0.0, 0.038, 0.041),
                        (0.55 * h, 0.5 * s, k, 0.094),
                        (h, s, 0.021, 0.013),
                    )
                ],
                p.leaf,
            )


def loggia(p, span, reach, skin, *, cut=0.273, seed=0, green=False, lamp=False, fillet=False):
    """A hung balcony on a pair of knees. The back edge overlaps the wall."""
    if span < 1.46 or reach < 0.676:
        return
    c = min(cut, reach * 0.429, span * 0.21)
    d = reach + 0.163
    y = (0.163 - reach) * 0.5
    deck(p, 0.0, y, -0.207, span, d, 0.249, skin, c, solid=True)
    w = span - 0.133
    p.box(0.0, y, 0.031, w, d - 0.117, 0.047, p.timber if fillet else p.armour, cut=c - 0.042)
    p.box(0.0, -reach + 0.081, -0.004, span - 2 * c, 0.183, 0.095, p.brass)
    # The middle of the loggia is usable if reached from a craft. Railings
    # have solid proxy rails, not an invisible collider across the landing.
    tip = -reach + 0.111
    x = span * 0.5 - 0.127
    corners = (
        (-x, -0.047),
        (-x, tip + c * 0.84),
        (-x + 0.84 * c, tip),
        (x - 0.84 * c, tip),
        (x, tip + 0.84 * c),
        (x, -0.047),
    )
    for j, (a, b) in enumerate(zip(corners, corners[1:])):
        q, u = edge(p, a, b)
        if j == 2:
            rail(q, u, 1.079, warm=fillet, framed=False)
        else:
            q.box(0.0, 0.0, 0.529, u + 0.019, 0.074, 1.101, -1, True)
            q.box(0.0, 0.0, 0.140, u + 0.021, 0.081, 0.256, p.graphite)
            q.box(0.0, 0.0, 1.059, u + 0.021, 0.109, 0.076, p.timber if fillet else p.brass)
            q.box(0.0, 0.0, 0.617, u + 0.023, 0.064, 0.048, p.armour)
        if j in (0, 4):
            q.box(0.0, 0.0, 0.546, 0.064, 0.081, 1.038, p.steel)
    if green:
        w = min(1.98, span * 0.604)
        beds(
            p.moved(x=0.5 * (span - w - 0.293) * (1 if seed % 2 else -1), y=-reach + 0.373, z=0.045),
            w,
            seed,
            terra=fillet,
        )
    for q in pair(p, x=0.296 * span):
        q.beam((0.0, -0.022, -0.62), (0.0, -0.815 * reach, -0.136), 0.115, p.armour, 0.156)
    if lamp:
        p.box(0.0, -reach * 0.743, -0.211, w * 0.51, 0.082, 0.037, p.lit)


def ventbank(p, w, d, h, seed=0):
    """Unoccupied roof plant. Intakes on the side, guard across the fan."""
    p.box(0.0, 0.0, h * 0.5, w, d, h, p.armour, True, cut=0.087)
    n = max(1, round(w / 1.623))
    width = (w - 0.116) / n
    for i in range(n):
        q = p.moved(x=(i + 0.5 - 0.5 * n) * width)
        k = q.moved(y=-0.5 * d - 0.023, z=h * 0.467)
        rack(k, width - 0.113, h * 0.67, 4, depth=0.073, rim=0.037)
        r = 0.391 * min(width, d)
        q.drum(0.0, 0.0, h + 0.027, r, r, 0.129, p.graphite, 14)
        q.ring(0.0, 0.0, h + 0.074, r, r, 0.093, 0.082, p.steel, 14)
        for j in range(5):
            t = j * 0.348 - 0.696
            q.box(t * r, 0.0, h + 0.111, 0.061, r * 1.83 * math.sqrt(1.0 - t * t), 0.046, p.steel)


def plant(p, w, d, h):
    """Cable trunk with strapped returns."""
    p.box(0.0, 0.0, 0.5 * h, w, d, h, p.armour, True, cut=0.076)
    p.box(0.0, 0.0, 0.114, w + 0.115, d + 0.112, 0.227, p.graphite, cut=0.096)
    for x in (-0.27 * w, 0.028 * w):
        k = p.moved(x=x, y=-0.5 * d - 0.041)
        k.drum(0.0, 0.0, h * 0.5, 0.079, 0.079, h - 0.081, p.steel, 8)
        for z in (0.289, h - 0.257):
            k.box(0.0, 0.0, z, 0.213, 0.275, 0.098, p.graphite)
    for i in range(3):
        p.box(0.167 * w, -0.5 * d - 0.031, h - 0.188 - 0.231 * i, 0.264 * w, 0.134, 0.129, p.graphite)


def mast(p, height, lit=True):
    """A folding antenna at roof height. Cap and surrogate both end at h."""
    h = height
    p.drum(0.0, 0.0, h * 0.5, 0.105, 0.105, h, -1, 8, True)
    p.drum(0.0, 0.0, h * 0.138, 0.146, 0.146, h * 0.276, p.armour, 10)
    p.drum(0.0, 0.0, h * 0.49, 0.074, 0.074, h * 0.805, p.steel, 8)
    p.drum(0.0, 0.0, h * 0.866, 0.032, 0.032, h * 0.26, p.steel, 8)
    p.drum(0.0, 0.0, h - 0.091, 0.079, 0.079, 0.182, p.lit if lit else p.brass, 10)
