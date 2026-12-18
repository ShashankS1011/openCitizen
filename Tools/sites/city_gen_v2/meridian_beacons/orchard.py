"""The cloud orchard. Offset paired rooms, planted decks and a crown
of five independent rain catchers. Two rising water mains brace the bays.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_conservatory.casting import oval, sweep
from .atelier import curve, hoop, ledge, storey
from .graft import drape, garden

# Each pair opens to a different growing terrace. The rear gallery
# still has a shaded seat at the narrow end of the plate.
BEDS = (
    (-1, 1.37, -5.0),
    (1, -0.517, 4.0),
    (1, -0.39, -5.0),
    (-1, -1.924, 4.0),
    (1, -1.667, 3.0),
    (-1, -1.127, -4.0),
    (-1, -0.67, 5.0),
    (1, 0.362, -2.0),
)


def rills(p, z, anchor, ring):
    """Catchment channels at the foot of the collector and just inboard
    of the guard. Each plant bowl draws from a pair of curved feed lines.
    The raised edges are all under one centimetre above the walk."""
    outside = point(*(ring * 0.904).T, -0.022)
    anchor.tube(outside, 0.029, "blue", n=7, loop=True)
    a = p.place((0.0, 0.0, z))
    for r, h, coat in ((3.027, 0.048, "brass"), (3.204, 0.078, "blue"), (3.33, 0.025, "steel")):
        hoop(a, (0.0, 0.0, 0.009 - h), r, r, h, coat, n=44, lathe=7)
    for i in range(5):
        g = a.place(yaw=i * 72 - 10)
        for j in range(9):
            g.place(yaw=j * 2.5).block((3.174, 0.0, -0.019), (0.432, 0.051, 0.048), "bronze")
    for x, y in ((7.18, 0.362), (5.892, -3.126), (-6.102, 1.153)):
        t = np.linspace(0.0, 1.0, 14)
        for s, coat in ((-1.0, "blue"), (1.0, "timber")):
            theta = np.arctan2(y, x) + (0.28 + 0.081 * s) * (1.0 - t) ** 2 - 0.072 * t * np.sin(pi * t)
            r = 3.037 + (np.hypot(x, y) - 3.037) * t
            a.tube(point(np.cos(theta) * r, np.sin(theta) * r, -0.044), 0.051, coat, n=7)
    for i in range(2, 20, 5):
        v = ring[i] * 0.837
        q = anchor.place((*v, 0.0), yaw=np.degrees(np.arctan2(v[1], v[0])) + 90.0)
        q.tile((0.0, 0.0, -0.028), (1.04, 0.292, 0.063), "steel", 0.067, 0.011)
        for j in range(9):
            q.block((0.102 * (j - 4), 0.0, -0.018), (0.047, 0.206, 0.055), "shadow")


def terrace(p, i, z):
    sign, y, turn = BEDS[i]
    root = (7.18 * sign, y, z)
    other = (5.892 * sign, -3.126 if y > 0 else 3.126, z)
    anchor = p.place((0.974 * sign, 0.087 * y, z), yaw=turn * sign)
    # Continuous folded edge with an exposed timber soffit.
    ring = curve(18.112, 11.388, n=20, roundness=0.911 if i % 2 else 0.836)
    if p.collision:
        ledge(anchor, ring, [(-0.792, -1.13), (-0.361, 0.126), (0.0, 0.089)], "hull")
    else:
        ledge(
            anchor,
            ring,
            [
                (-0.841, -1.256),
                (-0.525, -0.534),
                (-0.354, 0.089),
                (-0.224, 0.167),
                (-0.17, 0.18),
                (-0.058, 0.157),
                (0.0, 0.0),
            ],
            ["timber", "hull", "hull", "white" if i % 3 else "warm", "blue", "pale"],
            smooth=True,
        )
    # Backstays under the primary bowl return to the subtending shaft.
    if i:
        for y0 in (-1.0, 1.0):
            axis = path(
                (sign * 3.553, y + 1.367 * y0, z - 3.402),
                (sign * 5.373, y + 1.059 * y0, z - 2.237),
                (sign * 6.328, y + 0.939 * y0, z - 1.112),
                (7.49 * sign, y + 0.789 * y0, z - 0.115),
                n=7,
            )
            p.tube(axis, np.linspace(0.427, 0.242, len(axis)), "hull", 8)
    garden(p, root, 4403 + 43 * i, main=True)
    garden(p, other, 2729 + i, main=False)
    if i == 7:
        garden(p, (-6.102, 1.153, z), 1307, main=True)
    if not p.collision:
        if i == 7:
            rills(p, z, anchor, ring)
        # Varied rail pitch follows real edge distances.
        rail = point(*(ring * 0.979).T, 1.086)
        anchor.tube(rail, 0.057, "brass", n=7, loop=True)
        anchor.tube(rail - [0.0, 0.0, 0.506], 0.039, "timber", n=6, loop=True)
        for j, q in enumerate(rail):
            anchor.rod(q - [0.0, 0.0, 1.169], q, 0.059, "timber" if j % 3 else "blue", 7)
            if j % 2 == 0:
                anchor.disc(q, 0.117, 0.119, "brass", n=8, b=0.008)
    # The hanging beds deliberately alternate for clearance between
    # the rising feed and the large tree crown on the same platform.
    for end in (-1.0, 1.0) if i in (0, 3, 4, 7) else (-1.0,) if i in (2, 5) else (1.0,):
        work = anchor.place(yaw=0.0 if end < 0 else 180.0, mirror=end * sign > 0.0)
        drape(work.place((3.079, -5.114, -0.021), yaw=10.72), 771 + i * 21 + int(end), hanging=i > 0)


def helix(p, phase, colour):
    """Main and return feed. The narrow blue diaphragm protrudes in a
    separate continuous groove along the outside of the long casting.
    """
    t = np.linspace(0.0, 1.0, 50 if p.collision else 111)
    a = phase + 2 * pi * (0.916 * t + 0.039 * np.sin(2.0 * pi * t))
    z = 5.913 + 53.749 * t
    radius = 1.0 - 0.061 * np.sin(2.0 * pi * t)
    line = point(8.742 * np.cos(a) * radius, 5.828 * np.sin(a) * radius, z)
    guide = point(np.cos(a), np.sin(a), 0.0)
    w = 1.442 + 0.411 * np.cos(2.0 * pi * t) ** 2
    h = 0.759 + 0.23 * np.sin(pi * t) ** 2
    body = sweep(line, oval(w, h, n=8 if p.collision else 14), guide)
    p.loft(body, colour)
    # Base and head use one load shoe per rising feed.
    for idx in (0, -1):
        q = line[idx]
        station = q - [0.0, 0.0, 0.728 if idx < 0 else 0.083]
        p.brace(station + guide[idx] * 0.359, station - guide[idx] * 2.499, 1.804, 1.174, "hull", bevel=0.0)
    if p.collision:
        return
    for f, level, coat, r in (
        (0.0, 0.463, "blue", 0.175),
        (0.261, 0.369, "brass", 0.096),
        (-0.259, 0.36, "cyan", 0.083),
    ):
        seam = sweep(line, np.stack((f * w, level * h), axis=-1)[:, None, :], guide)[:, 0, :]
        p.tube(seam, r, coat, n=8)
    for idx in (11, 28, 46, 65, 78, 96):
        joints = body[idx] * 1.071 - line[idx] * 0.071
        p.tube(joints, 0.073, "brass", n=6, loop=True)


def petal(p, index, z, h):
    """Double curvature in radial and transverse directions. The harder
    outside skin sheds water into the troughs between the folded leaves.
    """
    heading = 2 * pi * (index + 0.107) / 5.0

    def at(t, u, d=0.0):
        t, u = np.broadcast_arrays(t, u)
        a = heading + 0.415 * (t - 0.5) + u * (0.103 + 0.438 * np.sin(t * pi * 0.891))
        r = 0.119 + 0.857 * t - 0.031 * u * u * t
        # Steep at the root. Each petal curls away at its own rate.
        q = 0.034 + 0.966 * (0.586 * t + 0.414 * t * t) + (0.146 - 0.014 * index) * np.sin(2 * pi * t)
        crest = q * (1.0 - 0.112 * u * u)
        return point((9.711 * r + d) * np.cos(a), (6.143 * r + d) * np.sin(a), z + h * crest)

    t = np.linspace(0.0, 1.0, 10 if p.collision else 21)[:, None]
    u = np.linspace(-1.0, 1.0, 7 if p.collision else 11)
    surface = at(t, u)
    base = at(t, u, 0.318) - [0.0, 0.0, 0.222]
    p.ribbon(surface, base, "blue" if index % 2 else "timber", "hull", "brass", flip=True)
    if p.collision:
        return
    # Rib undercarriage at the centre of pressure, with bronze branches
    # either side. All edges return into the central catch basin.
    centre = at(t.ravel(), 0.0, 0.355) - [0.0, 0.0, 0.247]
    p.tube(centre, np.linspace(0.367, 0.124, len(centre)), "hull", 10)
    p.tube(centre + [0.0, 0.0, -0.146], 0.121, "blue", 8)
    for sign in (-1.0, 1.0):
        rim = at(t.ravel(), sign, 0.168) - [0.0, 0.0, 0.11]
        p.tube(rim, 0.119, "brass", 9)
        p.tube(rim - [0.0, 0.0, 0.106], 0.067, "warm" if index % 3 == 0 else "white", 8)
        # Second edge rib follows the compound curvature. Copper forks
        # between each rib and the backbone restrain the roof laminates.
        rib = at(t.ravel(), 0.528 * sign, 0.346) - [0.0, 0.0, 0.244]
        p.tube(rib, 0.106, "blue", n=8)
        p.tube(rib - [0.0, 0.0, 0.09], 0.051, "brass", n=7)
        for i, r0 in enumerate((0.099, 0.25, 0.373, 0.485, 0.603, 0.712)):
            v = np.linspace(0.0, 1.0, 9)
            p.tube(
                at(r0 + 0.231 * v, v * sign, 0.303) - [0.0, 0.0, 0.212], 0.107, "brass" if i % 2 else "blue", n=7
            )
        for i in range(5):
            panel_t = np.linspace(0.221 + 0.145 * i, 0.351 + 0.145 * i, 5)[:, None]
            panel_u = np.linspace(0.059, 0.895, 6) * sign
            high = at(panel_t, panel_u, -0.062) + [0.0, 0.0, 0.041]
            low = at(panel_t, panel_u, 0.093) - [0.0, 0.0, 0.045]
            p.ribbon(high, low, "cell", "shadow", "brass", flip=sign > 0)


def trunk(p, z):
    a = p.place((0.0, 0.0, z))
    a.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.083, 2.747),
            (0.311, 2.989),
            (0.773, 2.251),
            (0.913, 2.104),
            (1.721, 1.75),
            (2.743, 1.456),
            (3.053, 1.641),
            (3.264, 1.628),
        ],
        "hull" if p.collision else ["hull", "blue", "brass", "timber", "blue", "brass", "hull"],
        24,
    )
    a.pot((0.0, 0.0, 3.112), [(-0.091, 1.322), (0.551, 0.915), (1.444, 0.627), (1.641, 0.281)], "blue", 18)
    if not p.collision:
        for r, h in ((2.949, 0.331), (2.184, 0.881), (1.633, 3.257)):
            hoop(a, (0.0, 0.0, h), r, r, 0.066, "cyan" if h < 1.0 else "white", 32)
        for i in range(12):
            q = a.place(yaw=30 * i)
            q.brace((1.693, 0.0, 1.612), (1.525, 0.0, 2.913), 0.138, 0.316, "brass", bevel=0.0)
    for j, h in enumerate((11.58, 14.8, 9.694, 13.377, 10.531)):
        petal(p, j, z, h)


def build(p, g):
    for i in range(7):
        sign, y, angle = BEDS[i]
        z = 6.0 + i * 2 * g.pitch
        terrace(p, i, z)
        a = p.place((-1.161 * sign, -0.27 * y, 0.0), yaw=angle * sign * 0.683)
        for j in range(2):
            ring = curve(11.611 - 0.314 * j, 8.588 - 0.169 * j, n=14, roundness=0.829)
            storey(
                a,
                ring,
                z + g.pitch * j,
                g.pitch - (0.461 if j else 0.0),
                g.family,
                2 * i + j,
                solid=(3, 10) if i % 2 else (10,),
                cap="timber" if j else "hull",
            )
    terrace(p, 7, g.roof)
    helix(p, 0.095, "hull")
    helix(p, pi + 0.095, "hull")
    trunk(p, g.roof)
