"""Recessed tiers in the dark sectors of Meridian's stepped atrium offices."""

from math import radians, tan

from ...windward import panes
from ...windward.frames import chord

KEY = "cdi_cylindrical_atrium_tower_32m"


def reserved(angle, lo, hi):
    # Upper bearings of lateral skyways meet the first drum from +X.
    # Those above the rotunda port arrive head-on from -Y at +14.4 m.
    # Leave these two zones continuous across the lower transfer floors.
    if lo < 21.0 and abs((angle + 180.0) % 360.0 - 180.0) < 30.0:
        return True
    if lo < 17.0 and abs((angle + 270.0) % 360.0 - 180.0) < 15.1:
        return True
    # Six diagonals wind through 150 degrees while rising to the crown.
    # Protect the complete angular sweep of the structural rib and its cap.
    mid = 150.0 * ((lo + hi) * 0.5 - 9.0) / 39.8
    return abs((angle - mid + 30.0) % 60.0 - 30.0) < 8.2 + 75.0 * (hi - lo) / 39.8


def visor(q, w, height, reach, left, right):
    """Cantilever a row of folded eaves past the existing vertical seams."""

    def section(rear, front, z):
        def point(side, depth, terminal):
            span = w * 0.5 + tan(radians(5.0)) * depth
            if terminal:
                span -= 0.314 * depth
            return (span * side, -depth, z)

        return [
            point(-1, rear, left),
            point(-1, front, left),
            point(1, front, right),
            point(1, rear, right),
        ]

    q.box(0.0, -0.294, height - 0.047, w - 0.528, 0.521, 0.145, q.slate)
    q.loft(
        [section(0.435, reach, height - 0.194), section(0.364, reach + 0.061, height + 0.011)], q.cobalt
    )
    if left or right:
        side = -1 if left else 1
        q.box(side * (w * 0.5 - 0.355), -0.321, height - 0.277, 0.105, 0.444, 0.438, q.bronze)


def drums(p):
    """Work between the existing mullions. Never cover the helical ribs."""
    for z0, z1, radius, steps in ((9.0, 26.0, 13.5, 4), (26.0, 41.0, 12.1, 4), (41.0, 49.5, 10.2, 2)):
        pitch = (z1 - z0) / steps
        for row in range(steps):
            if z0 == 9.0 and row == 0:
                continue
            low = z0 + pitch * row
            lo, hi = low + (0.973 if row == 0 else 0.453), low + 0.742 * pitch
            for j in range(36):
                a = (j + 0.5) * 10.0
                if reserved(a, lo, hi):
                    continue
                # One planar wedge per original dark facet. The cove light
                # at .78 of a floor and the planted collars remain visible.
                q, w = chord(p, radius - 0.18, 10.0, a + 90.0)
                z = (lo + hi) * 0.5
                h = hi - lo
                span = w - 0.409
                seed = j * 17 + int(z0 * 13.0) + row * 11
                blind = (seed // 3 + seed % 7) % 4
                panes.window(
                    q, 0.0, -0.104, z, span - 0.138, h - 0.17, (11 * seed + seed // 19) % 16, blind
                )
                q.box(0.0, 0.005, z, span, 0.182, h, q.graphite)
                q.box(0.0, -0.118, lo + 0.047, span + 0.037, 0.26, 0.119, q.bronze)
                q.box(0.0, -0.081, hi - 0.047, span + 0.028, 0.26, 0.129, q.steel)
                q.box((1 if j % 2 else -1) * (span * 0.5 - 0.026), -0.112, z, 0.061, 0.198, h, q.slate)
                if (j + row) % 5 == 2:
                    q.box(
                        (-0.18 if seed % 3 else 0.21) * span, -0.149, z, 0.051, 0.113, h - 0.069, q.bronze
                    )
                if row % 2 == 1 or not row:
                    visor(
                        q,
                        w,
                        hi,
                        0.934 if row == steps - 1 else 0.73,
                        reserved(a - 10.0, lo, hi),
                        reserved(a + 10.0, lo, hi),
                    )
