"""Pressure glazing, book-matched cornices, catwalks and load-bearing rims."""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, ceil, degrees, hypot

from ...waterfront_mesh import rect
from ...windward.panes import window
from ..crowns.saddle import ALLOY, BRASS, DARK, INK, SLATE, SPAR
from .source import JOIN

FLOOR = 7.16


def _shoe(p, sections, material, structural, notch):
    if not notch:
        p.loft(sections, material, structural)
        return
    # Keep the original beveled returns. Three sealed convex sections give
    # the rear stair a real opening, without a hidden collision cap over it.
    left, right, y = notch
    groups = ([], [], [])
    for ring in sections:
        x0, x1, back, z = ring[0][0], ring[5][0], ring[8][1], ring[0][2]
        if not (
            len(ring) == 12
            and ring[5][1] < y < ring[6][1]
            and ring[9][0] < left < right < ring[8][0]
        ):
            raise ValueError("Stair interrupts a return wall")
        groups[0].append([*ring[:6], (x1, y, z), (x0, y, z)])
        groups[1].append([(x0, y, z), (left, y, z), (left, back, z), *ring[9:]])
        groups[2].append([(right, y, z), (x1, y, z), *ring[6:9], (right, back, z)])
    for skins in groups:
        p.loft(skins, material, structural)


def splice(p, coat, trim, *, notch=None):
    """Lap the entire 288-edge joint and take the load over the middle alley.

    The underside clears the original lantern heads. Bearing strips line up
    with the actual limestone walls either side of the pedestrian opening.
    """
    _shoe(
        p,
        [
            rect(-0.08, 1.36, z, w, d, r, 2)
            for z, w, d, r in (
                (JOIN - 0.051, 48.92, 22.68, 0.36),
                (JOIN + 0.112, 49.03, 22.79, 0.38),
                (FLOOR - 0.114, 49.03, 22.79, 0.38),
                (FLOOR, 48.75, 22.51, 0.30),
            )
        ],
        coat,
        True,
        notch,
    )
    if notch:
        _shoe(
            p,
            [
                rect(-0.08, 1.36, JOIN + 0.137 + h, 49.105, 22.894, 0.428, 2)
                for h in (-0.0455, 0.0455)
            ],
            trim,
            False,
            notch,
        )
    else:
        p.box(-0.08, 1.36, JOIN + 0.137, 49.105, 22.894, 0.091, trim, cut=0.428, segments=2)
    for sign in (-1, 1):
        q = p.moved(-0.08, 1.36, yaw=90 * (1 - sign)).moved(y=-11.377)
        for x in (-20.72, -16.16, -10.09, -4.72, 0.0, 4.72, 10.09, 16.16, 20.72):
            if notch and sign < 0 and notch[0] - 1.977 < x < notch[1] + 1.977:
                continue
            u = q.moved(x=x * sign, z=JOIN + 0.316)
            u.box(0, -0.034, 0, 3.88, 0.144, 0.206, SPAR, cut=0.032)
            u.box(0, -0.115, 0, 2.944, 0.053, 0.076, DARK)
            for side in (-1, 1):
                u.box(side * 1.716, -0.097, 0, 0.296, 0.088, 0.093, trim)


def guards(p, span, y=0, z=0, *, rail=ALLOY, skin=None, pitch=2.24):
    """A double return attached to the slab, with a physical cap rail."""
    h = 1.116
    count = max(1, ceil(span / pitch))
    dx = span / count
    p.box(0, y, z + 0.144, span, 0.158, 0.311, SPAR, True)
    p.box(0, y, z + h, span, 0.152, 0.105, rail, True)
    if skin is not None:
        p.box(0, y, z + 0.518, span, 0.109, 0.528, skin, True)
    else:
        p.box(0, y, z + 0.695, span, 0.079, 0.072, SLATE, True)
    for i in range(count + 1):
        p.box((i - count * 0.5) * dx, y, z + 0.528, 0.084, 0.149, 1.151, SLATE, True)


def breather(p, w, h, coat, blades=5):
    """Equipment inlet, inside its own projecting light baffle."""
    p.box(0, -0.079, 0, w, 0.206, h, SPAR, cut=0.068)
    p.box(0, -0.163, 0, w - 0.267, 0.121, h - 0.22, INK)
    for j in range(blades):
        z = (j + 0.5 - blades * 0.5) * (h - 0.257) / blades
        p.moved(y=-0.243, z=z).pitched(24).box(0, 0, 0, w - 0.35, 0.213, 0.076, coat)
    for end in (-1, 1):
        p.box(end * (w * 0.5 - 0.118), -0.173, 0, 0.1, 0.266, h - 0.12, coat)


@dataclass(frozen=True)
class Cell:
    """Plan of a habitable bay group. Both flat and turning faces have depth."""

    x: float
    y: float
    w: float
    d: float
    r: float
    n: int = 3

    def floor(self, z, extra=0.0):
        return rect(
            self.x, self.y, z, self.w + 2 * extra, self.d + 2 * extra, self.r + extra, self.n
        )

    def slab(self, p, z, h, extra, slot, structural=True):
        p.loft((self.floor(z, extra), self.floor(z + h, extra)), slot, structural)

    def edge(self, p, z, h, extra, slot, structural=False):
        b = min(0.082, h * 0.29)
        p.loft(
            (
                self.floor(z, extra - b),
                self.floor(z + b, extra),
                self.floor(z + h - b, extra),
                self.floor(z + h, extra - b),
            ),
            slot,
            structural,
        )

    def parapet(self, p, z, extra, height, slot):
        a, b = extra, extra - 0.229
        p.loft(
            (
                self.floor(z - 0.028, a),
                self.floor(z + height, a),
                self.floor(z + height, b),
                self.floor(z - 0.028, b),
                self.floor(z - 0.028, a),
            ),
            slot,
            True,
            False,
        )

    def sides(self, p):
        path = self.floor(0)
        for i, (x, y, _) in enumerate(path):
            u, v, _ = path[(i + 1) % len(path)]
            a, b = u - x, v - y
            w = hypot(a, b)
            if w < 0.001:
                continue
            yield (p.moved((x + u) * 0.5, (y + v) * 0.5, yaw=degrees(atan2(b, a))), w, i)

    def band(
        self,
        p,
        start,
        floors,
        pitch,
        coat,
        trim=BRASS,
        *,
        seed,
        step=3.54,
        pan=False,
        lip=0.381,
        ribs=False,
        service=(),
        blind=(),
        sill=0.704,
    ):
        """A continuous frame running through the corners, with private and plant bays."""
        height = pitch * floors
        if self.r <= 0 or min(self.w, self.d) < self.r * 2.0 + 0.25:
            raise ValueError("Invalid exchange outline")
        self.slab(p, start - 0.043, height + 0.029, 0.0, SPAR)
        self.slab(p, start - 0.016, 0.272, lip, coat)
        for level in range(floors):
            apron = start + (level + 1) * pitch
            reach = lip if level + 1 == floors else min(0.205, lip)
            self.slab(p, apron - 0.425, 0.362, reach, coat)
            self.slab(
                p, apron - 0.106, 0.106, reach + 0.04, trim if level + 1 == floors else DARK, False
            )
        for side, w, index in self.sides(p.moved(z=start)):
            straight = (index + 1) % (self.n + 1) == 0
            face = index // (self.n + 1)
            columns = max(1, round(w / step), ceil(w / 7.52))
            bay = w / columns
            a = 0.172 if straight else 0.105
            thick = 0.337 if ribs and straight else 0.174
            for i in range(columns):
                x = (i + 0.5 - columns * 0.5) * bay
                q = side.moved(x=x)
                q.box(
                    -bay * 0.5 + 0.019,
                    -0.057,
                    height * 0.5,
                    a,
                    thick,
                    height - 0.083,
                    coat if ribs else SLATE,
                )
                q.box(
                    bay * 0.5 - 0.022, -0.041, height * 0.5, a * 0.61, 0.177, height - 0.177, DARK
                )
                if ribs and straight:
                    q.box(
                        -bay * 0.5 + 0.032,
                        -0.234,
                        height * 0.5,
                        a * 0.648,
                        0.135,
                        height - 0.247,
                        trim,
                    )
                if face in blind and straight or bay < 0.91:
                    q.box(0, -0.039, height * 0.5, bay - 0.04, 0.152, height - 0.375, coat)
                    continue
                for level in range(floors):
                    deck = q.moved(z=level * pitch)
                    n = seed + 83 * index + 59 * level + 13 * i
                    if straight and face in service and i == columns // 2 and bay > 1.76:
                        breather(deck.moved(z=0.5 * pitch), bay - 0.22, pitch - 0.993, trim)
                        continue
                    low = sill if not pan else 0.409
                    top = pitch - (0.716 if n % 11 == 7 else 0.538)
                    h = top - low
                    centre = low + h * 0.5
                    window(
                        deck,
                        0.0,
                        -0.076,
                        centre,
                        bay - 0.203,
                        h,
                        (n + n // 7) % 16,
                        (n * n + n // 5) % 4,
                    )
                    deck.box(0, -0.039, low * 0.5, bay - 0.103, 0.146, low + 0.112, coat)
                    if not pan or straight:
                        deck.box(
                            0,
                            -0.127,
                            low - 0.076,
                            bay - 0.019,
                            0.166,
                            0.137,
                            trim if n % 5 == 0 else SLATE,
                        )
                    if straight and bay >= 2.813:
                        offset = (0.068 * n % 1 - 0.5) * bay * 0.452
                        deck.box(offset, -0.113, centre, 0.074, 0.132, h + 0.021, DARK)
                        if n % 4 == 1:
                            deck.box(0, -0.152, top - 0.531, bay - 0.114, 0.079, 0.068, ALLOY)
                        if n % 13 == 2:
                            deck.box(0, -0.207, top - 0.229, bay - 0.022, 0.521, 0.082, trim)
        return start + height
