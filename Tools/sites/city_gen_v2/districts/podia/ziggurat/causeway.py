"""Bronze and terrazzo under the civic arcade, fitted to its cast shoes.

The two openings of a wing serve different places. One leads to the
seat or a room entrance. The other meets the diagonal route beside the
original buttress. A small eccentric dial in the first opening answers
the lantern over the rotunda. All measurements are in the stock frame.
"""

from __future__ import annotations

from math import cos, radians, sin, tau

from ....waterfront_mesh import rect
from ...crowns.saddle import ALLOY, BLUE, BRASS, COPPER, DARK, INK, SLATE, SPAR
from ..pavement import course, drain, flags, flat, framed, return_fan, slab
from . import ambulatory
from .ambulatory import AXIS, SEAT
from .stones import INKSTONE, TILE, WALK, sides

PIERS = (16.0, 40.0, 64.0)
RIM = 93.04
APRON = 4.085
STREET = -85.649


def eclipse(p, width, height, wing, trim):
    """Radial voussoirs run out to the rectangular joints of the paving."""
    # Advance the inlaid crescent with the long hand of the adjacent wall
    # clock (feet.rose). Each of the four wings has its own phase.
    phase = radians(86.0 * wing)
    c, s = cos(phase), sin(phase)

    def rotate(x, y):
        return x * c - y * s, x * s + y * c

    n = 32
    arc = [(cos(k * tau / n), sin(k * tau / n)) for k in range(n)]
    frame = [(width * x / max(abs(x), abs(y)), height * y / max(abs(x), abs(y)), 0.0) for x, y in arc]
    # Keep the arcs nested as they move off centre. The reveal at the
    # perimeter is less than four millimetres deep at either installed scale.
    for dx, dy, a, b, z, mat in (
        (0.0, 0.0, width - 0.226, height - 0.179, 0.0, TILE),
        (0.0, 0.0, width - 0.328, height - 0.285, -0.008, SPAR),
        (0.0, 0.0, width - 0.48, height - 0.414, 0.0, trim),
        (0.152, 0.175, width - 0.923, height - 0.99, 0.0, INKSTONE),
        (0.168, 0.187, width - 1.06, height - 1.109, -0.006, ALLOY),
        (0.183, 0.194, width - 1.16, height - 1.24, 0.0, trim),
        (0.476, 0.58, width - 1.89, height - 2.029, 0.0, TILE),
        (0.48, 0.591, width - 2.144, height - 2.24, 0.0, INKSTONE),
    ):
        u, v = rotate(dx, dy)
        inset = [(u + a * x, v + b * y, z) for x, y in arc]
        if mat == INKSTONE:
            for j in range(n):
                k = (j + 1) % n
                p.face((frame[j], frame[k], inset[k], inset[j]), trim if j % 8 == 3 else mat)
        else:
            p.band(frame, inset, mat)
        frame = inset
    # Radial cutwork tracks the brass crescent. The interior of the dial
    # is a stone fan with four longer needles.
    hub = rotate(0.404, 0.52)
    for j, a in enumerate(frame):
        b = frame[(j + 1) % n]
        k = 0.41 if j % 8 in (0, 7) else 0.76
        x, y = hub
        end = (x + (a[0] + b[0] - 2 * x) * k * 0.5, y + (a[1] + b[1] - 2 * y) * k * 0.5, 0.0)
        p.face([a, b, end], trim if j % 4 == 0 else ALLOY if j % 4 == 2 else INKSTONE)
        p.face([a, end, (x, y, 0.0)], SLATE if j % 8 in (0, 7) else BLUE)
        p.face([end, b, (x, y, 0.0)], BLUE)


def socket(p, x, u, v):
    """The splayed steel leg sits in a continuous bronze movement joint."""
    framed(
        p,
        x - 4.0,
        x + 4.0,
        u,
        v,
        1.72,
        SLATE,
        (
            (0.138, 0.0, TILE),
            (0.256, -0.008, INK),
            (0.377, -0.008, DARK),
            (0.459, 0.0, BRASS),
            (0.761, 0.0, INKSTONE),
            (0.906, 0.0, ALLOY),
        ),
    )


def field(p, half, side, trim, wing):
    # All stations are set out from the original kerb. Leave the centre of
    # the doorway to the existing inlays running right through the building.
    a, b, c = PIERS
    u, v = RIM + STREET - APRON, RIM + STREET + APRON
    flat(p, 0.0, AXIS, 0.0, v, TILE)
    course(p, (AXIS, half), 0.82, ((0.251, TILE), (0.503, INKSTONE), (0.601, trim), (0.82, SLATE)))
    drain(p, AXIS, half, 0.82, 1.267, 32, BRASS, SPAR)
    course(p, (AXIS, half), 1.521, ((1.377, INK), (1.521, ALLOY)), 1.267)
    flags(p, AXIS, half, 1.521, u, 16, INKSTONE, 0.067, SLATE)
    flags(p, AXIS, a - 4.0, u, v, 2, TILE, 0.092, SLATE)
    for x in PIERS:
        socket(p, x, u, v)
    if side > 0:
        # Align the dial with the centre cushion of its waiting bench.
        reach = 4.295
        for left, right in ((a + 4.0, SEAT - reach), (SEAT + reach, b - 4.0)):
            flags(p, left, right, u, v, 2, TILE, 0.066, SLATE)
        eclipse(p.moved(SEAT, 0.5 * (u + v)), reach, 0.5 * (v - u), wing, trim)
    else:
        # The opposite bay serves the outer entrance of a through room.
        # Set its stone register between two narrow anti-slip runners.
        for left, right in ((a + 4.0, 23.04), (33.04, b - 4.0)):
            framed(
                p,
                left,
                right,
                u,
                v,
                0.617,
                INKSTONE,
                ((0.104, 0.0, TILE), (0.232, -0.008, SPAR), (0.324, 0.0, ALLOY)),
            )
        flags(p, 23.04, 33.04, u, v, 4, TILE, 0.079, SLATE)
    # The next arch is over a second, simpler set of long slip-resistant
    # stones. The guides continue past both faces of the pier.
    for j in range(3):
        x0, x1 = b + 4.0 + 16.0 * j / 3.0, b + 4.0 + 16.0 * (j + 1) / 3.0
        framed(
            p,
            x0,
            x1,
            u,
            v,
            0.89,
            TILE if j != 1 else INKSTONE,
            ((0.099, 0.0, TILE), (0.214, -0.006, SLATE), (0.289, 0.0, trim if j == 1 else INKSTONE)),
        )
    flat(p, c + 4.0, half, u, v, INKSTONE)


def plinth(m):
    p, x, y, r, n = slab(
        m,
        [
            rect(0.0, 0.0, z, 2 * w, 2 * w, cut)
            for z, w, cut in (
                (-28.0, 97.9352, 22.0),
                (-0.27, 93.278, 21.39),
                (0.238, 93.19, 21.32),
                (WALK, RIM, 21.26),
            )
        ],
        TILE,
    )
    for q, i in sides(p):
        trim = (BRASS, COPPER, ALLOY, BRASS)[i]
        for sign in (-1.0, 1.0):
            field(q.moved(y=-RIM, side=sign), x, sign, trim, i)
            ambulatory.sector(q.moved(side=sign), x, -STREET - APRON, sign, trim)
        # Leave the original clipped nosing at the buried structural leg.
        ambulatory.corner(q, x, trim)
        return_fan(q.moved(x, -y), r, n, ((0.251, TILE), (0.503, INKSTONE), (0.601, trim), (r, SLATE)))
