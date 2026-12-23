"""Retained reading halls and stepped apartment courts."""

from math import ceil

from ...waterfront_mesh import rect
from .courts import cassette

HOSTS = {
    "archive": "cdi_civic_library_pavilion_32m",
    "cascade": "cdi_stepped_terrace_apartments_32m",
}


def archive(p, *, high=False):
    """Reveal the upper reading hall between the actual travertine baffles."""
    if not high:
        for face in range(4):
            x, y, slots = ((0.0, -13.60, 14), (16.0, 0.0, 11), (0.0, 13.20, 14), (-16.0, 0.0, 11))[face]
            side = p.moved(x, y, 13.914, yaw=90.0 * face)
            # The stock dark plate is coplanar with the limestone behind
            # it. Cap the reveal 39 mm outboard except at the existing
            # narrow illuminated ribbon across the street elevation.
            if face == 0:
                side.box(0.0, -0.015, -0.105, 29.64, 0.048, 4.473, side.graphite)
                side.box(0.0, -0.015, 2.402, 29.64, 0.048, 0.203, side.graphite)
                for end in (-1, 1):
                    side.box(end * 14.629, -0.012, 2.237, 0.388, 0.047, 0.224, side.graphite)
            else:
                x = (-0.2 if face == 1 else 0.2) if face % 2 else 0.0
                side.box(x, -0.015, 0.086, 24.446 if face % 2 else 29.644, 0.048, 4.843, side.graphite)
            for k in range(slots):
                bay = side.moved(2.0 * (k - (slots - 1) * 0.5))
                seed = 31 * face + 13 * k
                cassette(bay, 1.564, 3.938, seed, bay.bronze)
                bay.box(0.0, -0.23, -0.957, 1.597, 0.276, 0.068, bay.steel)
                # A folded bronze light shelf leaves the original band
                # lit immediately above the head of every upper bay.
                bay.loft(
                    [
                        rect(0.0, -0.217, 1.86, 1.564, 0.604, 0.148),
                        rect(0.0, -0.194, 1.988, 1.592, 0.549, 0.099),
                    ],
                    bay.bronze,
                )
                if k % 5 in (0, 1):
                    for i in range(3):
                        bay.box(0.0, -0.17, -1.804 + i * 0.217, 1.582, 0.479, 0.062, bay.steel)
    # The roof lantern steps back by five metres from the archive wall.
    for face, y in ((0, -8.49), (2, 8.09)):
        side = p.moved(y=y, z=20.3, yaw=90.0 * face)
        for n in range(4):
            q = side.moved(x=(n - 1.5) * 4.855)
            cassette(q, 4.617, 1.563, 41 + face * 13 + n, p.bronze, bar=0.142)
            for j in range(2):
                q.box(0.0, -0.239, 0.594 + j * 0.175, 4.695, 0.686, 0.073, p.hull)
            q.box(-2.169, -0.186, 0.0, 0.184, 0.556, 1.552, p.bronze)


def apartment_bays(index, width, depth, face):
    if face == 0:
        # The street elevation already has three bronze blades in each
        # cluster. Fit the clear spans between successive clusters.
        clusters = max(3, int(width / 4.2))
        pitch = width * 0.76 / (clusters - 1)
        for k in range(1 if index == 0 else 0, clusters - 1):
            yield (k + 1.0 - 0.5 * clusters) * pitch + 0.22, pitch - 1.013
        return
    edge = 0.5 * (depth if face % 2 else width) - 1.938
    a, b = -edge, edge
    if face == 2 and index < 2:
        # The first two towers overlap. Their rear bays terminate at
        # the other tower's corner, and never face into the shared core.
        a, b = ((-edge, 4.203), (-4.182, edge))[index]
    count = ceil((b - a) / 4.75)
    pitch = (b - a) / count
    for k in range(count):
        yield a + (k + 0.5) * pitch, pitch - 0.277


def cascade(p, *, high=False):
    """Use the original changing slab pitch, planted shoulders and corner piers."""
    wings = (
        (6.2, 0.4, 18.2, 22.8, 12.2, 24.2, 3),
        (-7.4, -0.8, 17.6, 23.6, 12.2, 26.2, 4),
        (-2.2, 0.6, 20.4, 21.0, 26.2, 34.4, 2),
        (-5.6, 1.0, 13.8, 17.4, 34.4, 41.2, 2),
    )
    for index, (cx, cy, width, depth, bottom, top, count) in enumerate(wings):
        if high and index < 2:
            continue
        pitch = (top - bottom) / count
        for face in range(4):
            if (index, face) in ((0, 3), (1, 1)):
                continue
            side = p.moved(cx, cy, yaw=face * 90.0).moved(y=1.19 - 0.5 * (width if face % 2 else depth))
            garden = index == 2 and face == 1
            if garden:
                # Both planted crowns in the east lightwell reach +27.96 m.
                # Keep a continuous slatted windscreen below a high opening.
                side.box(0.0, -0.157, 27.466, 17.058, 0.373, 1.35, side.graphite)
                for j in range(5):
                    side.box(0.0, -0.365, 27.029 + 0.207 * j, 16.849, 0.364, 0.066, side.bronze)
                side.box(0.0, -0.327, 28.111, 17.159, 0.792, 0.169, side.hull, cut=0.12)
            for k, (x, w) in enumerate(apartment_bays(index, width, depth, face)):
                for level in range(count):
                    sill = 2.118 if garden and level == 0 else (1.435 if face == 0 else 0.717)
                    h = pitch - sill - 0.539
                    z = bottom + pitch * level + sill + 0.5 * h
                    q = side.moved(x=x, z=z)
                    seed = 107 * index + 19 * face + 17 * k + 31 * level
                    cassette(q, w, h, seed, q.bronze, bar=0.14 if k % 2 else -0.17)
                    if not face:
                        continue
                    # Corner privacy screens project into the existing
                    # overhang, short of the original fascia and planters.
                    if (level + k) % 3 == 1:
                        for j in range(3):
                            q.moved(x=-w * 0.5 + 0.18 + 0.234 * j, y=-0.284, yaw=19.0).box(
                                0.0, 0.0, 0.0, 0.069, 0.701, h + 0.024, q.bronze
                            )
                    else:
                        q.box(0.0, -0.25, 0.5 * h + 0.049, w + 0.162, 0.584, 0.152, q.hull, cut=0.116)
                        q.box(0.0, -0.469, 0.5 * h - 0.047, w - 0.276, 0.082, 0.082, q.bronze)
