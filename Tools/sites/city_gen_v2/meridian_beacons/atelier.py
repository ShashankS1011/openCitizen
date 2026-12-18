"""Reusable castings on the Beacons survey grid. All dimensions in metres.

A positive perimeter runs counter-clockwise viewed from above. Each face
gets a local workbench with -Y toward the street. The only open quads are
sealed Windward charts. All light strips have physical returns to the wall.
"""

from __future__ import annotations

from math import ceil, pi

import numpy as np

from ..kharis_windworks.clay import point, unit
from ..meridian_conservatory.casting import Studio


class Hall(Studio):
    def __init__(self, collision=False, groups=None, basis=None, origin=None, bays=None):
        super().__init__(collision, groups, basis, origin)
        self.bays = [] if bays is None else bays

    def place(self, *args, **kwargs):
        child = super().place(*args, **kwargs)
        return Hall(self.collision, child.groups, child.basis, child.origin, self.bays)

    def block(self, xyz, span, coat):
        self.tile(xyz, span, coat, 0, 0)

    def chart(self, x, y, z, w, h, chart, blind):
        if self.collision:
            return
        if min(w, h) < 0.54 or max(w, h) > 8 or not (0 <= chart < 16 and 0 <= blind < 4):
            raise ValueError(f"Invalid room {w=} {h=} {chart=} {blind=}")
        a = -w * 0.5 if self.reflected else w * 0.5
        b = h * 0.5
        q = self.at([[x - a, y, z - b], [x + a, y, z - b], [x + a, y, z + b], [x - a, y, z + b]])
        self.bays.append((q, int(chart), int(blind)))


def curve(width, depth, n=16, roundness=0.763, phase=0.5):
    """Convex superellipse with the requested outside dimensions."""
    a = (np.arange(n) + phase) * (2 * pi / n) - pi / 2
    v = np.column_stack((np.cos(a), np.sin(a)))
    q = np.sign(v) * np.abs(v) ** roundness
    return q * (np.array([width, depth]) / np.ptp(q, axis=0))


def offset(ring, margin):
    """True perpendicular distance to each side, with mitred corners."""
    v = np.roll(ring, -1, axis=0) - ring
    side = unit(v[:, ::-1] * [1.0, -1.0])
    bisect = side + np.roll(side, 1, axis=0)
    return np.asarray(ring) + margin * bisect / (bisect * side).sum(1, keepdims=True)


def bench(p, ring):
    for j, (a, b) in enumerate(zip(ring, np.roll(ring, -1, axis=0), strict=True)):
        d = b - a
        x, y = unit(d)
        origin = (*(0.5 * (a + b)), 0.0)
        anchor = p.place(origin, axes=np.array([[x, -y, 0.0], [y, x, 0.0], [0.0, 0.0, 1.0]]))
        yield j, anchor, np.linalg.norm(d)


def ledge(p, ring, profile, coats, *, smooth=False):
    """A sealed cornice with a cut profile of height and horizontal offset."""
    faces = [point(*offset(ring, d).T, z) for z, d in profile]
    p.loft(faces, coats, smooth=smooth)


def collar(p, ring, z, h, lip, coat, *, smooth=False):
    ring = offset(ring, lip)
    p.loft([point(*ring.T, z - h), point(*ring.T, z)], coat, smooth=smooth)


def window(p, x, z, w, h, room, blind, mullion, skin, style):
    """The solid back meets all four frame extrusions and never spans a door."""
    p.chart(x, -0.051, z, w, h, room, blind)
    for u in (-1, 1):
        p.block((x + u * (w * 0.5 - 0.016), -0.063, z), (0.098, 0.176, h + 0.105), mullion)
        p.block((x, -0.066, z + u * (h * 0.5 - 0.015)), (w + 0.004, 0.169, 0.093), skin)
    # A second layer gives the mullion shadow a direction.
    if style == 1:
        p.block((x - 0.183 * w, -0.072, z), (0.036, 0.168, h + 0.04), mullion)
        p.block((x, -0.084, z + 0.281 * h), (w, 0.104, 0.055), skin)
    elif style == 2:
        p.block((x + 0.26 * w, -0.093, z), (0.047, 0.121, h + 0.012), skin)
        for f in (0.25, 0.36):
            p.block((x, -0.124, z + h * f), (w, 0.241, 0.049), skin)
    elif style == 3:
        for f in (-0.205, 0.205):
            p.block((x + f * w, -0.067, z), (0.045, 0.162, h + 0.02), mullion)


def louvers(p, w, z, h, frame, accent):
    p.block((0.0, -0.032, z), (w, 0.15, h), "shadow")
    for s in (-1, 1):
        p.block((s * (w * 0.5 - 0.034), -0.103, z), (0.118, 0.244, h), frame)
    for i, dz in enumerate(np.linspace(-h * 0.449, h * 0.449, 9)):
        p.place((0.0, -0.157, z + dz), roll=17).block(
            (0.0, 0.0, 0.0), (w - 0.125, 0.232, 0.086), accent if i == 2 else frame
        )


# Select real atlas rooms of the right trade for each tower.
ROOMS = {
    "sound": (3, 5, 14, 0, 5, 3, 10, 6, 8, 1),
    "crucible": (13, 7, 0, 6, 14, 8, 3, 4, 15),
    "orchard": (9, 2, 11, 1, 9, 2, 12, 10, 4, 15),
}
BLINDS = (0, 2, 0, 0, 1, 0, 3, 1, 2, 0, 1, 1, 0)
PANELS = {
    "sound": ("cobalt", "steel", "hull", "blue", "cyan"),
    "crucible": ("shadow", "bronze", "brass", "steel", "warm"),
    "orchard": ("blue", "brass", "hull", "timber", "white"),
}


def storey(p, ring, z, h, family, index, *, lip=0.258, solid=(), cap=None):
    """Split a faceted tower into local window elevations below a real deck.

    The collision hull includes the opaque shell and ledge at its actual Z.
    Mechanical slots carry the same load as a room behind a different skin.
    """
    base, frame, rim, accent, signal = PANELS[family]
    p.polygon(ring, z - 0.047, z + h - 0.185, base)
    top = z + h
    if p.collision:
        collar(p, ring, top, 0.392, lip, rim)
        return
    ledge(
        p,
        ring,
        [
            (top - 0.398, 0.027),
            (top - 0.273, lip * 0.928),
            (top - 0.108, lip),
            (top - 0.078, lip - 0.017),
            (top, lip - 0.052),
        ],
        [base, cap or rim, frame, accent],
        smooth=family != "crucible",
    )
    # Shutter down to the interior desk rail. Leave a broad shadow gap
    # above the glazing so the slab reads at flight height.
    low = 0.261 if family != "crucible" else 0.417
    high = h - 0.566
    mid = z + 0.5 * (low + high)
    rooms = ROOMS[family]
    for j, b, width in bench(p, ring):
        if j in solid or width < 0.945:
            if width > 0.7:
                louvers(b, width - 0.103, mid, high - low, frame, accent)
            continue
        split = max(1, ceil(width / 4.41))
        step = width / split
        for k in range(split):
            x = (k - 0.5 * (split - 1)) * step
            r = index * 17 + j * 13 + k * 11
            room = rooms[(r + index // 3) % len(rooms)]
            style = (1, 0, 3, 0, 1, 0, 0, 2)[(3 * j + k + index // 3) % 8]
            window(
                b,
                x,
                mid,
                step - 0.113,
                high - low,
                room,
                BLINDS[(r + j // 3) % 13],
                frame,
                rim,
                style if step > 1.85 else 0,
            )
            if (r + 3) % 7 == 0:
                b.block((x - 0.168 * step, -0.061, z + 0.104), (0.422 * step, 0.164, 0.057), signal)
            if step > 2.39 and (index + j) % 3 == 1:
                b.block((x, -0.185, z + high - 0.198), (step - 0.124, 0.411, 0.065), accent)


def hoop(p, xyz, rx, ry, radius, coat, n=36, lathe=8):
    a = np.arange(n) * (2 * pi / n)
    p.tube(point(np.cos(a) * rx, np.sin(a) * ry, 0.0) + xyz, radius, coat, lathe, loop=True)


def ringwall(p, xyz, sides, coats, n=36, *, smooth=True):
    """Open-centred turning. CCW profile in radius and height."""
    a = np.arange(n) * 2 * pi / n
    q = [point(np.cos(a) * r, np.sin(a) * r, h) + xyz for r, h in sides]
    p.loft([*q, q[0]], coats, bottom=False, top=False, smooth=smooth)
