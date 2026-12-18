"""Dry foliage, grafting lanterns, research bench and tidal reed room."""

from __future__ import annotations

from math import cos, pi, sin

from .cases import foam, greenhouse, sample_table, scope, seat, trellis
from .forms import (
    BARK,
    BERRY,
    COOL,
    HONEY,
    JADE,
    ROCK,
    SOIL,
    TEAL,
    TILE,
    WET,
    WHITE,
    bend,
    deck,
    habit,
    loop,
    oval,
    panel,
    polar,
    quarter,
    radial,
    ribbon,
    sector,
    skin,
    tube,
)
from .nursery import (
    aureole,
    blossom,
    bud,
    clump,
    cubic,
    display,
    frond,
    ground_stars,
    kelp,
    lily,
    mantle,
    pitcher,
    sprig,
    sun_tree,
    tub,
    vine,
)


def foil(p, r):
    # A three-tier leeward screen behind a pair of mature rain-catchers.
    trellis(p, 4.331, 8.693, 8.337, 2.583, 3.134)
    for j, x in enumerate((4.479, 4.834, 5.567, 6.743, 7.153, 8.054, 8.627)):
        top = 2.583 + 0.551 * (x - 4.331) / (8.693 - 4.331)
        g = p.moved(x, 8.337, top, yaw=90.0)
        d = 1.174 + 0.695 * sin(j * 2.388)
        # Vary the real drop and turn back into the frame at the outer post.
        end = (0.23 + 0.016 * sin(1.61 * j), 0.129 + 0.096 * sin(2.4 * j + 0.2), -d)
        path = cubic((0.0, 0.0, 0.0), (0.346, 0.0, -0.159), (0.204, 0.025, -0.612 * d), end, 8)
        frond(g, path, 0.283, 11, j + 40)
        if j in (0, 2, 5):
            bud(g.moved(*path[-1]), 0.268, 0.125, 931 + j, BERRY)
    bed = p.moved(6.556, 6.969)
    tub(bed, 4.624, 2.078, 0.655, p.blue, power=0.69, n=28, band=WHITE)
    foam(bed.moved(y=-0.536, z=0.573), 3.708, 11, 176)
    foam(bed.moved(y=0.516, z=0.578), 3.518, 8, 174)
    for k in range(7):
        g = bed.moved(x=-1.737 + 0.561 * k, y=-0.459 + 0.116 * cos(2.0 * k), z=0.569)
        p1 = cubic(
            (0.0, 0.0, 0.0),
            (0.167, 0.0, 0.337),
            (0.071, -0.054, 0.446),
            (0.048, -0.132, 0.629 + 0.201 * sin(k)),
            5,
        )
        tube(g, p1, 0.014, p.leaf, 5)
        blossom(g.moved(*p1[-1]), 0.216, 0.189, BERRY, p.orange, 7 + k * 89)
    mantle(habit(bed.moved(x=0.489, y=0.044, z=0.587), 1.343, 0.693), 3.384, 1.477, 33)
    mantle(habit(bed.moved(x=-1.135, y=0.048, z=0.547), 0.781, 0.639), 2.116, 1.112, 618)
    g = p.moved(3.085, 5.538)
    tub(g, 1.717, 2.219, 0.806, ROCK, band=p.brass)
    ground_stars(g.moved(z=0.744), 0.613, 0.846, 9, 681)
    mantle(g.moved(z=0.744), 2.824, 0.914, 331)
    g = p.moved(7.846, 2.851)
    tub(g, 2.924, 1.657, 0.719, WHITE, power=0.816, band=p.steel)
    ground_stars(g.moved(z=0.655), 1.215, 0.613, 11, 634)
    foam(g.moved(z=0.658), 2.063, 7, 139)
    mantle(g.moved(-0.431, 0.04, 0.624), 1.387, 0.738, 511)
    pitcher(g.moved(0.637, -0.042, 0.636), 0.876, 0.349, 77)
    sample_table(p.moved(10.138, 2.839, yaw=177.0))
    greenhouse(p.moved(10.467, 6.853), 3.309)
    seat(p.moved(12.973, 6.609), 2.837)
    bank = p.moved(12.953, 7.536)
    tub(bank, 2.874, 0.956, 0.624, TILE, band=p.timber)
    for j in range(7):
        g = bank.moved(x=(j - 3) * 0.353, y=0.079 * sin(2.0 * j), z=0.557)
        clump(g, 0.632 + 0.467 * sin(0.847 * j + 0.53), 0.365, 13, 64 + j * 81)
        if j in (2, 3):
            pitcher(g, 0.91 + 0.113 * sin(j), 0.218, 119 + j)
    for x in (11.963, 13.782):
        p.beam((x, 6.763, 0.378), (x, 7.348, 0.379), 0.096, p.slate)
    # Edge circulation to the testing plate. Recess the flexible tube
    # beneath the overhang of the sample bed.
    for j in (-1, 1):
        tube(
            p,
            [
                (9.107, 2.853 + 0.191 * j, 0.561),
                (9.412, 2.853 + 0.191 * j, 0.516),
                (9.667, 2.853 + 0.121 * j, 0.393),
                (10.096, 2.853 + 0.121 * j, 0.417),
            ],
            0.052,
            p.steel,
            7,
        )


def bower(p):
    # Two separately rooted uprights meet over the western door. The
    # cantilevered vine springs back out of pedestrian reach in the centre.
    line = cubic((3.03, 5.274, 0.669), (2.92, 5.117, 3.844), (4.28, 4.921, 4.231), (5.298, 4.472, 4.122), 10)
    line.extend(cubic(line[-1], (6.865, 3.779, 4.445), (6.769, 2.541, 3.893), (6.732, 2.644, 0.664), 10)[1:])
    vine(p, line, 0.149, 31, True)
    # Titanium trellis segments behind the cultivated face.
    for s in (-1, 1):
        path = [(x - 0.141, y + 0.216 + s * 0.105, z) for x, y, z in line]
        tube(p, path, 0.051, p.steel, 7)
        for i in (2, 6, 11, 15, 18):
            apex = line[i]
            if s > 0:
                apex = (apex[0], apex[1] + 0.026, apex[2])
            p.beam(apex, path[i], 0.051, p.brass, n=6)
    p.beam((3.052, 3.226, 3.123), (3.076, 5.295, 3.244), 0.076, p.slate, n=6)
    for x, y, w, d in ((3.03, 5.274, 1.577, 1.819), (6.732, 2.644, 1.496, 1.522)):
        g = p.moved(x, y)
        tub(g, w, d, 0.816, TILE, band=p.timber)
        for j in range(5):
            a = radial(g, 0.0, 0.0, 72.0 * j, 0.431, 0.741)
            clump(a, 0.381, 0.223, 13, 71 + j * 111)
        loop(g, 0.181, 0.888, 0.044, 0.117, p.brass, 14)


def bench(p):
    """A high backed crescent with split foot rail and irrigation cabinet."""
    a, b = 47.0, 138.0
    r = 3.027
    from .visitor import upholstery

    sector(p, r - 0.292, r + 0.383, a, b, 0.023, 0.42, TILE, 24)
    sector(p, r - 0.349, r + 0.383, a, b, 0.023, 0.509, -1, 20, True)
    sector(p, r - 0.349, r + 0.537, a - 0.39, b + 0.39, 0.322, 0.401, p.steel, 24)
    sector(p, r - 0.383, r + 0.057, a + 0.72, b - 0.72, 0.386, 0.474, p.timber, 24)
    sector(p, r + 0.077, r + 0.516, a + 0.26, b - 0.26, 0.422, 1.394, p.blue, 24)
    sector(p, r + 0.12, r + 0.48, a, b, 0.463, 1.432, -1, 12, True)
    sector(p, r + 0.023, r + 0.55, a - 0.19, b + 0.19, 1.341, 1.449, WHITE, 24)
    from .benchwork import receiver

    receiver(p, r)
    upholstery(p, r)
    for i in range(13):
        t = a + (i + 0.5) * (b - a) / 13
        g = radial(p, 0.0, 0.0, t, r + 0.038)
        g.box(0.0, 0.0, 0.866, 0.321, 0.174, 0.808, p.timber, False, 0.044)
        g.box(0.0, 0.026, 1.261, 0.232, 0.137, 0.073, TILE, False, 0.024)
        if i % 4 == 2:
            bend(
                g,
                [(0.0, 0.0, 0.884), (0.0, 0.34, 0.874), (0.0, 0.414, 0.656), (0.0, 0.414, 0.471)],
                0.093,
                0.087,
                p.steel,
            )
        if i % 2 and t < 97.0:
            g.box(0.0, -0.481, 1.122, 0.257, 0.096, 0.278, TILE, False, 0.036)
            panel(g, 0.0, -0.499, 1.193, 0.188, 0.049, 0.089, TEAL, 0.014)
    for t in (a + 2.0, b - 2.0):
        g = radial(p, 0.0, 0.0, t, r - 0.156)
        g.drum(0.0, 0.0, 0.914, 0.117, 0.117, 0.924, p.slate, 12)
        g.drum(0.0, 0.0, 1.312, 0.187, 0.187, 0.316, p.steel, 12)
        g.drum(0.0, 0.0, 1.454, 0.133, 0.133, 0.074, HONEY, 12)


def visor(p):
    """The bowed back of the gathering seat rises into a fan-shaped visor."""

    def peak(t):
        return 2.672 + 0.371 * sin(t * pi)

    def tip(t):
        return 2.412 - 0.247 * sin(t * pi)

    def at(t, u):
        r = (1 - u) * tip(t) + 3.479 * u
        return polar(r, 51.0 + 78.0 * t, peak(t) - 0.314 * u * u)

    for j in range(10):
        a = j * 0.1
        b = a + 0.1
        mat = WHITE if j in (0, 1, 4, 5, 9) else p.blue if j in (2, 6) else p.glass
        rows = [[at(t, u / 4.0) for u in range(5)] for t in (a, b)]
        if mat == p.glass:
            ribbon(p, rows, mat)
        else:
            skin(p, rows, 0.048, mat)
    for j in range(11):
        t = j / 10.0
        tube(p, [at(t, u / 4.0) for u in range(5)], 0.043, p.brass, 6)
    for j in (0, 3, 7, 10):
        t = j / 10.0
        x, y, z = at(t, 1.0)
        tube(p, [(x, y, 1.382), (x, y, z)], 0.056, p.slate, 7)
        p.drum(x, y, 1.488, 0.087, 0.087, 0.221, p.steel, 10)
    for v in (0.0, 1.0):
        path = [at(t * 0.1, v) for t in range(11)]
        tube(p, path, 0.079, p.slate, 8)
        if not v:
            tube(p, [(x, y, z - 0.073) for x, y, z in path], 0.023, HONEY, 6)
    # A small set of seed cases at the ends. The centre remains open
    # so the rear street is visible from a seated eye.
    for j in (0, 1, 8, 9):
        x, y, z = at(j * 0.1 + 0.05, 1.0)
        a = radial(p, 0.0, 0.0, 51.0 + 78.0 * (j + 0.5) / 10.0, 3.456, 1.447)
        height = z - 1.447
        a.drum(0.0, 0.0, 0.068, 0.166, 0.166, 0.154, p.steel, 12)
        a.drum(0.0, 0.0, height - 0.099, 0.147, 0.147, 0.189, TILE, 12)
        a.drum(0.0, 0.0, height - 0.199, 0.126, 0.126, 0.065, HONEY, 12)
        a.loft([oval(0.0, 0.0, t, 0.139, 0.139, 12) for t in (0.098, height - 0.139)], p.glass, caps=False)
        a.drum(0.0, 0.0, 0.121, 0.119, 0.119, 0.061, SOIL, 12)
        stalk = height - 0.439
        tube(a, [(0.0, 0.0, 0.112), (0.045, 0.0, 0.416 * stalk), (0.0, 0.0, stalk + 0.096)], 0.021, JADE, 5)
        bud(a.moved(z=stalk + 0.084), 0.246, 0.063, j + 331, BERRY)
        sprig(a.moved(z=0.143), 0.097, 0.352, 842 + j)


def nectar(p, r):
    bower(p)
    bench(p.moved(8.471, 3.841))
    visor(p.moved(8.471, 3.841))
    # Screening behind the winged seat. Vary blossom height and stem
    # lean, and leave the centre sightline open to the street.
    for x, y, h, k in ((4.909, 6.428, 2.479, 277), (11.793, 6.281, 2.084, 91), (14.611, 5.086, 1.954, 263)):
        a = p.moved(x, y)
        tub(a, 1.454, 1.488, 0.639, p.blue, band=p.brass)
        ground_stars(a.moved(z=0.571), 0.539, 0.531, 7, k + 213)
        display(habit(a.moved(z=0.573), 0.87, 0.886), h, k, BERRY)
    g = p.moved(9.665, 2.658)
    tub(g, 3.451, 1.466, 0.54, ROCK, n=20, band=TILE)
    foam(g.moved(z=0.468), 2.617, 13, 73)
    for x, v, z in ((-0.896, 1.476, 806), (0.511, 1.189, 463)):
        display(habit(g.moved(x, 0.0, 0.458), 0.936, 0.736), v, z)
    # The gardener can fold down a service pad between two live troughs.
    arm = p.moved(2.617, 6.783, yaw=14.0)
    deck(arm, 0.0, 0.0, 0.834, 1.159, 0.817, 0.102, WHITE, 0.211, solid=True)
    arm.drum(0.0, 0.0, 0.44, 0.146, 0.146, 0.866, p.steel, 14, True)
    arm.drum(0.0, 0.0, 0.111, 0.324, 0.324, 0.156, TILE, 16)
    for j in range(4):
        q = arm.moved(0.216 * (j - 1.46), 0.073 * sin(2.823 * j), 0.918)
        tub(q, 0.195, 0.183, 0.177, p.blue, n=10)
        sprig(q.moved(z=0.165), 0.113, 0.231, j + 111)


def cabinet(p):
    """Small sealed chromatograph. Side access gives a second public view."""
    tub(p, 1.82, 1.22, 0.928, TILE, band=p.steel, n=16)
    p.box(0.0, 0.0, 0.921, 1.794, 1.148, 0.153, WHITE, False, 0.172, 3)
    for i in (-1.0, 1.0):
        g = p.moved(i * 0.681, 0.0)
        g.box(0.0, 0.216, 1.69, 0.137, 0.241, 1.477, TILE, True, 0.042)
        p.beam((i * 0.687, 0.266, 1.762), (i * 0.709, -0.39, 1.017), 0.074, p.brass, 0.067)
    deck(p, 0.0, 0.141, 2.343, 1.781, 0.831, 0.197, WHITE, 0.235)
    p.box(0.0, 0.126, 2.334, 1.198, 0.204, 0.047, COOL, False, 0.061)
    p.box(0.0, 0.076, 1.264, 1.063, 0.601, 0.582, p.blue, True, 0.113)
    panel(p, 0.0, -0.216, 1.263, 0.892, 0.382, 0.095, p.slate, 0.064)
    for j in range(4):
        g = p.moved(0.252 * (j - 1.5), 0.056, 1.541)
        g.drum(0.0, 0.0, 0.074, 0.123, 0.123, 0.171, p.steel, 12)
        g.drum(0.0, 0.0, 0.623, 0.128, 0.128, 0.179, p.slate, 12)
        g.loft([oval(0.0, 0.0, z, 0.103, 0.103, 10) for z in (0.151, 0.602)], p.glass, caps=False)
        g.drum(0.0, 0.0, 0.179, 0.098, 0.098, 0.069, HONEY if j else TEAL, 10)
        g.drum(0.0, 0.0, 0.217, 0.061, 0.061, 0.041, SOIL, 10)
        sprig(g.moved(z=0.224), 0.086, 0.226 + 0.09 * sin(j * 2.428), 271 + j)
        panel(g, 0.0, -0.286, -0.232, 0.114, 0.092, 0.058, p.brass, 0.027)
    panel(p, 0.0, -0.461, 0.576, 0.659, 0.259, 0.211, p.blue, 0.092)
    panel(p, 0.0, -0.569, 0.619, 0.381, 0.045, 0.041, TEAL, 0.017)


def samples(p):
    """A five metre long research bench for collecting and inspecting spores."""
    ax = 6.798
    q = p.moved(ax, 6.597)
    for x in (-1.763, 1.757):
        g = q.moved(x)
        deck(g, 0.0, 0.0, 0.018, 0.884, 1.124, 0.22, p.slate, 0.11)
        g.box(0.0, 0.0, 0.562, 0.708, 0.977, 0.874, p.blue, True, 0.153)
        for z in (0.339, 0.616):
            panel(g, 0.0, -0.484, z, 0.523, 0.194, 0.084, TILE, 0.041)
            g.box(0.0, -0.528, z + 0.027, 0.273, 0.054, 0.063, p.steel)
    q.box(0.0, 0.152, 0.646, 3.699, 0.187, 0.309, TILE)
    deck(q, 0.0, 0.0, 0.904, 4.614, 1.377, 0.149, WHITE, 0.261, 0.032, 3, True)
    q.box(0.0, -0.658, 0.921, 3.873, 0.059, 0.053, p.brass)
    scope(q.moved(0.074, -0.19, 1.051))
    # Foil-backed seed dishes with mesh covers.
    g = q.moved(-1.561, -0.171, 1.048)
    deck(g, 0.0, 0.0, -0.014, 1.172, 0.727, 0.123, p.timber, 0.088)
    for j in range(6):
        s = g.moved((j % 3 - 1) * 0.342, (j // 3 - 0.5) * 0.279, 0.099)
        s.drum(0.0, 0.0, 0.035, 0.129, 0.129, 0.087, p.steel, 12)
        s.drum(0.0, 0.0, 0.092, 0.114, 0.114, 0.051, SOIL, 12)
        sprig(s.moved(z=0.096), 0.107, 0.219 + 0.087 * sin(j * 1.731), j * 187)
    for i in range(5):
        q.box(0.731 + i * 0.183, -0.034, 1.162, 0.151, 0.414, 0.258, TILE, False, 0.043)
        q.box(
            0.731 + i * 0.183, -0.131, 1.303, 0.084, 0.157, 0.063, p.blue if i % 3 else p.brass, False, 0.023
        )
    # Hood hangs high enough for a standing researcher, with the micro
    # press on the measured centreline of the largest working surface.
    for x in (-2.083, 2.086):
        path = [
            (x, 0.474, 0.938),
            (x, 0.538, 2.127),
            (x, 0.527, 2.538),
            (x, 0.306, 2.837),
            (x, -0.094, 2.959),
            (x, -0.641, 2.791),
        ]
        bend(q, path, 0.119, 0.123, p.slate, solid=True)
    q.box(0.0, 0.507, 2.344, 4.178, 0.117, 0.108, p.brass)
    q.box(0.0, 0.207, 2.826, 4.192, 0.457, 0.124, p.blue)
    q.box(0.0, -0.094, 2.921, 4.332, 0.221, 0.115, WHITE)
    q.box(0.0, -0.114, 2.868, 3.544, 0.115, 0.076, COOL)
    q.box(0.0, 0.545, 1.754, 4.173, 0.044, 0.793, p.slate)
    q.box(0.0, 0.545, 2.163, 4.134, 0.075, 0.063, p.slate)
    for k in range(2):
        panel(q, 0.0, 0.546, 1.227 + k * 0.865, 3.528, 0.079, 0.266, WHITE, 0.021)
    for index in range(12):
        x = -1.82 + 0.326 * index
        q.box(x, 0.529, 1.584, 0.094, 0.071, 0.724, p.steel)
        q.box(x, 0.482, 1.861, 0.043, 0.054, 0.144 if index % 3 else 0.276, TEAL if index % 2 else p.blue)
        if index not in (1, 4, 5, 9):
            z = 0.541 + 0.171 * cos(index * 1.727)
            q.drum(x, 0.384, 1.048 + 0.5 * z, 0.083, 0.083, z, p.blue if index % 3 else BERRY, 12)
            q.drum(x, 0.384, 1.049 + z, 0.091, 0.091, 0.114, p.brass, 10)
            q.drum(x, 0.384, 1.224, 0.086, 0.086, 0.131, WHITE, 10)
        elif index != 4:
            q.drum(x, 0.384, 1.112, 0.109, 0.109, 0.134, TILE, 10)
            q.drum(x, 0.384, 1.183, 0.098, 0.098, 0.017, TEAL, 10)
    # A real lip visible on the rear of the bench, through oak wind slats.
    q.box(0.0, 0.592, 1.116, 4.179, 0.099, 0.247, p.timber)
    from .benchwork import circulator

    circulator(q.moved(yaw=180.0))


def sunthread(p, r):
    a = p.moved(7.443, 2.857)
    tub(a, 3.193, 1.912, 0.501, TILE, band=WHITE, power=0.78)
    sun_tree(a.moved(z=0.439))
    ground_stars(a.moved(z=0.446), 1.316, 0.716, 18, 241)
    for i in range(7):
        g = radial(a, 0.0, 0.0, i * 360.0 / 7.0, 0.582, 0.436)
        clump(g, 0.532, 0.319, 11, 42 + i * 71)
    samples(p)
    cabinet(p.moved(3.094, 5.518, yaw=-90.0))
    greenhouse(p.moved(10.818, 2.914), 3.563, True)
    bed = p.moved(12.153, 6.933)
    tub(bed, 4.342, 1.814, 0.535, TILE, band=p.steel)
    ground_stars(bed.moved(z=0.469), 1.833, 0.729, 19, 429)
    for i in range(5):
        q = bed.moved(x=(i - 2) * 0.668, y=0.177 * sin(i * 2.39), z=0.467)
        clump(q, 0.668, 0.407, 14, 122 + i * 31)
        h = (0.937, 1.557, 1.296, 0.841, 1.176)[i]
        shoot = [(0.0, 0.0, 0.0), (0.071, 0.0, 0.366 * h), (-0.134, 0.106, 0.749 * h), (0.0, 0.159, h)]
        tube(q, shoot, 0.068, BARK, 7)
        aureole(q.moved(*shoot[-1]), min(0.351, 0.226 * h), 0.271 * h, 141 + i * 47)
    seat(p.moved(14.571, 4.741, yaw=-90.0), 1.822)


def tide_gate(p):
    """The open bottom of an oyster iris frames the short path to the quay."""
    x = 11.879
    y = 5.946
    z = 1.598
    ring = p.elevation(x, y, z)
    sector(ring, 1.666, 1.891, -43.0, 223.0, -0.192, 0.21, p.slate, 34, True)
    for s in (-1.0, 1.0):
        sector(ring, 1.695, 1.857, -42.0, 222.0, 0.241 * s - 0.037, 0.241 * s + 0.037, p.blue, 30)
    sector(ring, 1.636, 1.73, -42.58, 222.58, -0.153, 0.157, p.steel, 36)
    sector(ring, 1.605, 1.66, -28.0, 208.0, -0.079, 0.088, TEAL, 36)
    for j in range(11):
        a = -42.0 + j * 24.0
        sector(ring, 1.796, 1.942, a + 1.0, a + 22.5, -0.236, 0.232, WHITE if j % 3 else p.timber, 4)
        q = radial(ring, 0, 0, a + 11.0, 1.801)
        q.drum(0.0, 0.0, 0.0, 0.078, 0.078, 0.539, p.slate, 10)
        q.drum(0.0, 0.0, 0.0, 0.037, 0.037, 0.582, p.brass, 8)
    for s in (-1.0, 1.0):
        g = p.moved(x + 1.309 * s, y)
        deck(g, 0.0, 0.0, 0.013, 0.637, 0.733, 0.278, TILE, 0.114, 0.051, 2, True)
        g.box(0.0, 0.0, 0.349, 0.312, 0.442, 0.516, WHITE, True, 0.061)
        g.box(0.0, 0.0, 0.271, 0.443, 0.537, 0.117, p.brass, False, 0.067)


def reed_screen(p):
    """Porous pressure wall behind the main water bed."""
    q = p.moved(6.8, 7.859)
    for x, z in ((-2.267, 2.502), (1.546, 2.583)):
        q.drum(x, 0.0, 0.473, 0.168, 0.168, 0.911, TILE, 10, True)
        q.box(x, 0.0, 0.5 * z, 0.147, 0.217, z, p.steel, True, 0.047)
        q.drum(x, 0.0, z, 0.17, 0.17, 0.193, p.slate, 12)
    rim = []
    for j in range(13):
        u = j / 12.0
        rim.append((-2.281 + 3.852 * u, 0.0, 2.547 - 0.351 * sin(u * pi)))
    bend(q, rim, 0.216, 0.147, WHITE, along=(0.0, 1.0, 0.0))
    q.box(-0.352, 0.0, 0.596, 3.776, 0.197, 0.189, p.brass)
    glass = [[(x, 0.0, 0.591) for x, y, z in rim], rim]
    ribbon(q, glass, p.glass)
    # The glass has no collision of its own. One bent envelope in the
    # main collider follows the frame instead of sealing the entire bed.
    q.loft(
        [
            [(x, -0.073, 0.502), (x, 0.073, 0.502), (x, 0.073, z + 0.073), (x, -0.073, z + 0.073)]
            for x, _, z in rim
        ],
        -1,
        True,
    )
    for i in range(1, 12):
        x, y, z = rim[i]
        q.box(x, 0.0, (z + 0.598) * 0.5, 0.061, 0.124, z - 0.51, p.slate)
        if i % 3 == 0:
            q.box(x, 0.0, z - 0.108, 0.178, 0.211, 0.13, p.brass, False, 0.023)


def tidebow(p, r):
    tide_gate(p)
    reed_screen(p)
    g = p.moved(7.22, 6.359)
    tub(g, 4.964, 2.146, 0.482, p.blue, WET, power=0.742, n=28, band=p.steel)
    kelp(g.moved(-0.227, 0.221, 0.414), 2.183, 1.511, 27)
    for i in range(7):
        q = g.moved((i - 3) * 0.532, -0.478 + 0.134 * sin(i * 3.855), 0.421, yaw=i * 37.0)
        lily(q, 0.28 if i % 2 else 0.191, p.leaf if i % 3 else JADE, i + 3)
    for x in (-1.841, 1.622):
        clump(g.moved(x, 0.03, 0.425), 1.042, 0.418, 13, 28 if x < 0 else 37)
    # Long basin at the edge of the public lane. Sweeping leaves rise
    # over, never out into, the unobstructed crossing.
    a = p.moved(8.205, 2.627)
    tub(a, 4.623, 1.473, 0.664, WHITE, WET, power=0.658, n=28, band=TILE)
    for x, y, r, key in (
        (-1.711, 0.04, 0.338, 15),
        (-1.056, -0.128, 0.241, 43),
        (-0.503, 0.12, 0.314, 72),
        (0.041, -0.211, 0.276, 52),
        (0.631, 0.102, 0.217, 55),
        (1.149, -0.073, 0.397, 19),
        (0.224, 0.227, 0.161, 72),
        (-1.441, -0.387, 0.146, 49),
    ):
        lily(a.moved(x, y, 0.608, yaw=key * 7.13), r, JADE if key % 2 else p.leaf, key)
    kelp(habit(a.moved(1.772, 0.043, 0.603), 0.681, 0.716), 1.102, 0.426, 66)
    # Far inspection bay. A bench faces the port at the opposite end.
    seat(p.moved(14.944, 4.707, yaw=-90.0), 1.831)
    greenhouse(p.moved(3.056, 5.231, yaw=-64.0), 3.179)
    g = p.moved(3.15, 6.981)
    tub(g, 1.553, 1.263, 0.571, TILE, band=p.brass)
    kelp(habit(g.moved(z=0.519), 1.0, 0.732), 1.406, 0.442, 16)


def build(p, hall):
    for room, make in zip(hall.rooms, (foil, nectar, sunthread, tidebow)):
        make(quarter(p, room), room)
