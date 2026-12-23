"""Ribbon lights and vented metal flanks on three inclined office wings."""

from ....waterfront_mesh import rect
from ....windward import panes
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    DARK,
    HONEY,
    ICE,
    INK,
    PEARL,
    SLATE,
    SPAR,
)


def office(q, width, index, tier):
    count = max(2, round(width / 6.5))
    pitch = (width - 0.39) / count
    while pitch > 7.88:
        count += 1
        pitch = (width - 0.39) / count
    h = 4.23 if tier == 0 else 4.08
    q.box(0.0, -0.084, 0.0, width, 0.23, h + 0.48, INK)
    for j in range(count):
        x = (j + 0.5 - 0.5 * count) * pitch
        room = (index * 19 + j * 5 + j // 2) % 16
        screen = (index // 4 + 2 * j + tier) % 4
        panes.window(q, x, -0.29, 0.0, pitch - 0.237, h, room, screen)
        if j:
            q.box(x - 0.5 * pitch, -0.374, 0.0, 0.135, 0.359, h + 0.172, SPAR)
    q.box(0.0, -0.548, 0.5 * h + 0.094, width + 0.338, 1.295, 0.304, SLATE, True)
    q.box(0.0, -0.219, -0.5 * h - 0.086, width + 0.27, 0.721, 0.219, ALLOY, True)


def face(q, length, bottom, top, tier, side):
    """Stagger broad offices between paired wing ribs and access grilles."""
    count = (13, 13, 10)[tier]
    pitch = (length - 3.8) / count

    def ends(z):
        return bottom + (top - bottom) * z / length

    for j in range(count):
        z = 1.9 + (j + 0.5) * pitch
        left = ends(z - 3.35)[0] + 1.83
        right = ends(z + 3.35)[1] - 1.611
        # A long blind beside the outer rib shortens each group of rooms
        # as it rises. Vent covers break the pitch between groups.
        index = j + tier * 107 + side * 47
        f = (j + 2 * tier) % 5
        if f == 4 and tier < 2:
            p = q.moved((left + right) / 2.0, 0.0, z)
            width = right - left
            p.box(0.0, -0.192, 0.0, width, 0.533, 4.711, DARK)
            for u in (-1, 0, 1):
                p.box(
                    0.0,
                    -0.698,
                    u * 1.25,
                    width - 0.472,
                    1.088,
                    0.446,
                    ALLOY if u == 1 else SPAR,
                    True,
                )
            p.box(0.0, -1.267, 1.26, width * 0.742, 0.052, 0.122, HONEY if tier else ICE)
            continue
        right -= min(2.115 * f, (right - left) * 0.09 * f)
        width = right - left
        office(q.moved((left + right) * 0.5, 0, z), width, index, tier)
        if f:
            p = q.moved(right + 0.413, 0, z)
            p.box(0.0, -0.31, 0.0, 0.359, 0.816, 5.302, BRASS)
            p.box(0.0, -0.724, 0.99, 0.126, 0.051, 2.588, HONEY)
    for j, sign in enumerate((1.0, -1.0)):
        x0 = bottom[j] + sign * 0.767
        x1 = top[j] + sign * 0.767

        def rib(y, w, d, mat, solid=False):
            # Keep the section aligned with the wall at every inclination.
            q.loft([rect(x, y, z, w, d) for x, z in ((x0, 0.35), (x1, length - 0.35))], mat, solid)

        rib(-0.548, 0.952, 1.51, BLUE if tier == 0 else PEARL, True)
        rib(-1.326, 0.636, 0.138, BRASS)
        rib(-1.415, 0.116, 0.079, ICE if j else ALLOY)
