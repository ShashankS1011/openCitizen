"""Grade thresholds, covered sidewalks and through courts.

The continuous walking plane stays 40 mm above grade. The decorative
drainage leaves no edge across the walk, even at a turn into the arcade.
The last 300 mm of a panel at a return are reserved for deep joinery.
"""

from __future__ import annotations

from . import thresholds, workshop
from .catalog import PAVING, ROOT, SOFFIT, PIANO
from .fabric import panel, rack, bend, box_wall, TILE


def paving(p, b):
    w, d = b.width, b.depth
    p.box(0.0, 0.0, (PAVING + ROOT) * 0.5, w, d, PAVING - ROOT, -1, True)
    p.box(0.0, 0.0, (ROOT + 0.016) * 0.5, w, d, 0.016 - ROOT, p.graphite)
    # The face plates and recessed brass edge strips are all millimetres
    # below the collision plane. The grooves stop at the foot of each wall.
    nx, ny = round(w / 2.5), round(d / 2.65)
    for j in range(ny):
        y = ((j + 0.5) / ny - 0.5) * d
        for i in range(nx):
            x = ((i + 0.5) / nx - 0.5) * w
            surface = p.stone if j == 0 or (b.through and abs(x) < b.cross * 0.61) else TILE
            p.box(x, y, 0.026, w / nx - 0.027, d / ny - 0.026, 0.028, surface, cut=0.067)
    for q in (p, p.moved(yaw=180.0)):
        y = -b.b + 0.142
        q.box(0.0, y, 0.033, w - 0.135, 0.136, 0.026, p.deck)
        for j in (-1.0, 1.0):
            q.box(0.0, y + j * 0.061, 0.038, w - 0.136, 0.021, 0.021, p.brass)
        for i in range(int(w / 0.365)):
            x = (i + 0.5) * 0.365 - b.a
            q.box(x, y, 0.044, 0.117, 0.059, 0.014, p.black)
    # Far end of the arcade is readable from both approaches.
    if b.through:
        for s in (-1.0, 1.0):
            x = (b.cross * 0.5 - 0.411) * s
            p.box(x, 0.0, 0.038, 0.067, d - 0.46, 0.018, p.steel)
            for j in range(d // 2):
                p.box(x, 2 * j - b.b + 0.89, 0.042, 0.038, 0.27, 0.018, p.lit)


def pier(p, b, outer):
    """Load path from a front shoe up into the cantilevered lintel."""
    if b.family in ("forge", "works"):
        return thresholds.anvil(p, outer)
    if b.family == "keel":
        return thresholds.maritime(p)
    if b.family == "loom":
        return thresholds.loom(p, outer)
    if b.family == "delta":
        return thresholds.shuttle(p)
    tall = SOFFIT
    broad = b.design == "cove"
    d = 0.57 if outer else 0.49
    foot = d + 0.112
    shape = 0.21 if broad else 0.139
    tones = (p.graphite, p.brass, p.stone if broad else p.hull, p.graphite)
    heights = (
        (0.417, 0.077),
        (0.738, 0.072),
        (0.976, 0.121),
        (3.462, 0.12),
        (3.765, 0.082),
        (tall + 0.055, 0.016),
    )
    p.taper(0.0, 0.0, 0.0, foot, foot, shape, heights, tones[2], False, 2 if broad else 1)
    p.box(0.0, 0.0, 2.502, d - 0.06, d - 0.06, 4.968, -1, True, cut=0.068)
    p.box(0.0, 0.0, 0.307, foot + 0.018, foot + 0.018, 0.549, p.graphite, True, cut=shape)
    p.box(0.0, 0.0, 0.173, foot + 0.039, foot + 0.033, 0.179, p.armour, False, cut=shape)
    p.box(0.0, 0.0, 0.586, foot + 0.019, foot + 0.019, 0.053, p.brass, cut=shape)
    p.box(0.0, 0.0, 3.758, d + 0.089, d + 0.089, 0.165, p.graphite, cut=shape)
    for x in (-1, 1):
        p.box(x * (d * 0.5 - 0.073), 0.0, 2.198, 0.073, 0.114, 3.119, p.brass)
    y = -(foot * 0.5 - 0.107)
    for q in (p, p.moved(yaw=180)):
        panel(q, 0.0, y, 2.28, 0.177, 2.299, 0.084, p.graphite, 0.075)
        panel(q, 0.0, y - 0.041, 2.34, 0.077, 1.728, 0.042, p.lit if broad or outer else p.cyan, 0.032)
        q.box(0.0, y - 0.031, 1.361, 0.127, 0.086, 0.223, p.steel, cut=0.019)
        q.box(0.0, y - 0.04, 3.368, 0.179, 0.089, 0.107, p.brass)
    # Built up shoulder. The lower end keys into the pier shaft.
    if broad:
        # The inside surface of a cast bracket with a bronze leading bead.
        u = [
            (0.0, 0.086, 3.79),
            (0.096, 0.083, 4.229),
            (0.257, 0.084, 4.49),
            (0.532, 0.081, 4.696),
            (0.912, 0.078, 4.802),
            (1.332, 0.078, 4.849),
        ]
        bend(p, u, 0.171, 0.371, p.hull, along=(0.0, 1.0, 0.0))
        bend(p, [(x, y - 0.199, z - 0.054) for x, y, z in u], 0.067, 0.053, p.brass, along=(0.0, 1.0, 0.0))
    else:
        for k in (0.0, 0.194):
            p.beam((0.088, 0.066 + k, 3.841), (1.188, 0.0 + k, 4.902), 0.14, p.brass, 0.146)
        p.beam((-0.14, 0.086, 3.689), (-0.051, 1.596, 4.923), 0.117, p.armour)
    p.box(0.0, 0.0, 4.712, foot + 0.117, foot + 0.079, 0.452, p.steel, cut=shape)


def ceiling(p, b):
    # First structural deck. The outermost skin is held back slightly to
    # expose the top edge of the arcade's facade plate.
    w, d = b.width, b.depth
    p.box(0.0, 0.0, (SOFFIT + PIANO) * 0.5, w - 0.102, d - 0.104, PIANO - SOFFIT, p.graphite, True, cut=0.369)
    p.box(0.0, 0.0, 5.381, w - 0.025, d - 0.025, 0.145, p.hull, cut=0.311)
    p.box(0.0, 0.0, 5.241, w - 0.056, d - 0.056, 0.073, p.brass, cut=0.325)
    for q, span, deep in (
        (p, w, d),
        (p.moved(yaw=90), d, w),
        (p.moved(yaw=-90), d, w),
        (p.moved(yaw=180), w, d),
    ):
        e = q.moved(y=-deep * 0.5 + 0.046)
        n = max(2, round(span / 3.35))
        dx = (span - 0.88) / n
        for j in range(n):
            a = e.moved(x=(j - 0.5 * (n - 1)) * dx)
            a.box(0.0, 0.0, 5.079, dx - 0.036, 0.054, 0.215, p.slate if b.design == "forge" else p.hull)
            a.box(-dx * 0.17, -0.013, 5.077, dx * 0.469, 0.061, 0.031, p.black)
            if (j + b.ordinal) % 3 == 0:
                a.box(
                    -dx * 0.249,
                    -0.032,
                    5.077,
                    dx * 0.191,
                    0.026,
                    0.027,
                    p.cyan if b.design == "forge" else p.lit,
                )
    # One utility race sits flush with the ceiling and links all hanging lamps.
    for y, slot in ((-b.b + 0.593, p.steel), (-b.b + 1.077, p.brass), (b.wall_y - 0.401, p.timber)):
        p.box(0.0, y, SOFFIT - 0.045, w - 0.22, 0.133, 0.118, slot)
    n = round(w / 3.98)
    for i in range(n):
        q = p.moved(x=(i - 0.5 * (n - 1)) * (w - 0.992) / n, y=b.sidewalk)
        q.box(0.0, 0.0, SOFFIT - 0.03, 0.18, b.porch - 0.298, 0.089, p.graphite)
        q.box(0.0, 0.0, SOFFIT - 0.236, 0.076, 0.071, 0.352, p.armour)
        if b.design == "crest":
            q.drum(0.0, 0.0, SOFFIT - 0.382, 0.353, 0.353, 0.117, p.brass, 14)
            for t in (-1.0, 1.0):
                q.box(0.154 * t, 0.0, SOFFIT - 0.469, 0.028, 0.029, 0.169, p.armour)
            q.drum(0.0, 0.0, SOFFIT - 0.466, 0.293, 0.293, 0.141, p.lit, 14)
            q.drum(0.0, 0.0, SOFFIT - 0.54, 0.181, 0.181, 0.033, p.armour, 14)
        else:
            q.box(0.0, 0.0, SOFFIT - 0.405, 1.575, 0.333, 0.167, p.steel, cut=0.103)
            q.box(0.0, 0.0, SOFFIT - 0.487, 1.471, 0.189, 0.098, p.lit, cut=0.068)
            for side in (-1.0, 1.0):
                q.box(side * 0.631, 0.0, SOFFIT - 0.279, 0.057, 0.046, 0.414, p.brass)
    if b.through:
        # Transverse ribs, staggered lenses and side rails through the court.
        for x in (-1.0, 1.0):
            p.box(
                x * (0.5 * b.cross - 0.208),
                b.porch * 0.5,
                SOFFIT - 0.13,
                0.317,
                b.depth - b.porch,
                0.33,
                p.hull,
            )
        count = max(2, round((d - b.porch) / 3.5))
        for i in range(count):
            q = p.moved(y=b.wall_y + (0.5 + i) * (d - b.porch) / count, z=SOFFIT - 0.113)
            q.box(0.0, 0.0, 0.0, b.cross + 0.444, 0.226, 0.266, p.armour)
            s = (-1.0) ** i
            q.box(0.208 * s, 0.0, -0.134, b.cross * 0.543, 0.091, 0.073, p.lit)
            for t in (-1.0, 1.0):
                q.beam(
                    (t * (0.5 * b.cross - 0.042), 0.0, -1.35),
                    (t * (0.5 * b.cross - 0.923), 0.0, 0.0),
                    0.153,
                    p.brass,
                )


def colonnade(p, b):
    if b.family == "yard" or b.family == "loom" and not b.through:
        thresholds.dryer_front(p, b)
        return
    if b.family == "crest" and b.width <= 16:
        thresholds.split_front(p, b)
        return
    y = -b.b + 0.436
    for s in (-1.0, 1.0):
        pier(p.moved(x=s * (b.a - 0.626), y=y, side=-s), b, True)
        if b.through:
            pier(p.moved(x=s * (b.cross * 0.5 + 0.123), y=y, side=s), b, False)
    if not b.through and not (b.family in ("forge", "works") and b.width == 8):
        pier(p.moved(y=y), b, False)
    if b.through:
        thresholds.passage(p, b)
    if b.family == "delta":
        thresholds.awning(p, b)
    if b.family in ("forge", "works"):
        workshop.crane(p, b)


def service(p, width, seed, plant=False):
    """Service elevation at y=0. Maximum projection 350 mm."""
    # Keep a walker off the projecting chase. Two back-to-back buildings
    # now leave no capsule-width slit between their fluted air grilles.
    p.box(0.0, -0.085, 2.339, width, 0.206, 4.656, -1, True)
    p.box(0.0, -0.044, 0.309, width, 0.117, 0.558, p.slate)
    p.box(0.0, -0.091, 0.579, width, 0.131, 0.071, p.brass)
    p.box(0.0, -0.051, 4.563, width, 0.151, 0.191, p.armour)
    n = max(1, round(width / 3.37))
    size = width / n
    for i in range(n):
        q = p.moved(x=size * (i - 0.5 * (n - 1)))
        mode = (seed + i) % 5
        if mode == 1 and size >= 2.43:
            # A recessed shutter in a freight reveal.
            panel(q, 0.0, -0.07, 1.753, size - 0.215, 3.389, 0.183, p.graphite, 0.198)
            panel(q, 0.0, -0.161, 1.63, size - 0.513, 3.081, 0.047, p.armour, 0.074)
            for j in range(12):
                q.box(0.0, -0.191, 0.604 + j * 0.206, size - 0.557, 0.042, 0.042, p.slate)
            q.box(0.0, -0.174, 0.317, size - 0.37, 0.112, 0.074, p.hull)
            q.box(size * 0.29, -0.226, 0.783, 0.299, 0.117, 0.133, p.black)
            for s in (-1.0, 1.0):
                q.box(s * (size * 0.5 - 0.11), -0.162, 1.809, 0.096, 0.122, 3.41, p.steel)
            q.box(0.0, -0.111, 3.613, size - 0.33, 0.264, 0.22, p.black)
            q.box(size * 0.073, -0.247, 3.611, size * 0.605, 0.062, 0.054, p.lit)
        elif mode == 3 or plant and i == 0:
            rack(q.moved(y=-0.057, z=2.494), size - 0.331, 2.631, 11, depth=0.087, luminous=True)
            for s in (-1.0, 1.0):
                x = s * (size * 0.5 - 0.107)
                q.beam((x, -0.116, 0.13), (x, -0.116, 4.771), 0.154, p.steel, n=6, solid=True)
                for h in (0.759, 3.79):
                    q.box(x, -0.068, h, 0.215, 0.277, 0.174, p.graphite)
            q.box(0.0, -0.12, 1.132, size - 0.383, 0.284, 0.127, p.steel)
        elif mode in (2, 4) and size > 1.83:
            panel(q, 0.0, -0.057, 2.504, size - 0.157, 3.348, 0.141, p.hull, 0.233)
            panel(q, 0.0, -0.138, 2.428, size - 0.331, 2.983, 0.086, p.graphite, 0.191)
            rack(q.moved(y=-0.192, z=1.424), size - 0.539, 0.437, 4, depth=0.067)
            if mode == 2:
                from ..windward.panes import window

                window(q, 0.0, -0.201, 2.736, size - 0.614, 1.922, (seed * 7 + i) % 16, 1)
                q.box(0.0, -0.212, 2.123, size - 0.513, 0.14, 0.051, p.steel)
                q.box(0.0, -0.177, 1.774, size - 0.532, 0.159, 0.074, p.brass)
                q.box(0.0, -0.166, 3.696, size - 0.532, 0.127, 0.074, p.steel)
            else:
                for j in range(4):
                    x = size * (j - 1.5) * 0.181
                    q.box(x, -0.193, 2.718, size * 0.171, 0.066, 1.919, p.armour if j != 1 else p.steel)
                q.box(-0.154, -0.233, 3.231, size * 0.367, 0.036, 0.111, p.hull)
        else:
            box_wall(q, size, 3.663, 1.377, p.hull, 0.688)
            x = size * 0.161
            q.box(x, -0.062, 2.497, 0.411, 0.171, 3.968, p.graphite)
            q.box(x, -0.173, 2.505, 0.146, 0.119, 3.95, p.steel)
            q.box(x, -0.22, 3.52, 0.036, 0.038, 1.636, p.cyan)
            panel(q, x, -0.213, 1.154, 0.52, 0.73, 0.136, p.armour, 0.106)
        q.box(0.0, -0.053, 4.591, size * 0.73, 0.191, 0.129, p.graphite)


def wing(p, b, s):
    """Outer shell of one unit. Local y is measured back from the shopfront."""
    from . import salons, cases

    w = b.retail_width
    d = b.retail_depth
    full = b.b - (0.296 if b.depth == 6 else 0.41) - b.wall_y
    q = p.moved(s * b.centre, b.wall_y)
    z = (SOFFIT + PAVING) * 0.5
    height = SOFFIT - PAVING + 0.028
    # The back is a solid core with a complete outside elevation.
    q.box(0.0, (full + d) * 0.5, z, w, full - d, height, p.graphite, True)
    service(q.moved(y=full, yaw=180), w - 0.094, b.ordinal + (1 if s < 0 else 9))
    for t in (-1, 1):
        x = t * (w * 0.5 - 0.123)
        q.box(x, d * 0.5, z, 0.246, d + 0.036, height, p.graphite, True)
        side = q.moved(x=t * w * 0.5, y=full * 0.5, yaw=t * 90.0)
        if t == s or b.through:
            service(side, full - 0.066, b.ordinal + (0 if t == s else 7), plant=t == s)
    if b.family == "keel":
        workshop.sail(q, b)
    elif b.family == "loom":
        workshop.loom(q, b, int(s > 0.0))
    if s in b.rooms:
        salons.open_unit(q, b, s)
    elif b.id == "cc41_works_08":
        from .yards import goods_hoist

        q.box(0.0, d * 0.5 + 0.007, z, w - 0.46, d - 0.009, height - 0.01, p.hull, True)
        goods_hoist(q, w - 0.023)
    elif b.id[5:] in cases.CLOSED:
        cases.sealed(q, b, cases.CLOSED[b.id[5:]])
    else:
        q.box(0.0, d * 0.5 + 0.007, z, w - 0.46, d - 0.009, height - 0.01, p.hull, True)
        service(q, w - 0.082, 1 + b.ordinal)
    if not b.through and s < 0:
        # Finish the seam where the two internal walls meet.
        p.box(0.0, b.wall_y + full * 0.5, z, 0.287, full + 0.077, height, p.armour, True)
        for end in (b.wall_y - 0.117, b.wall_y + full + 0.136):
            p.box(0.0, end, z, 0.313, 0.257, height, p.brass, True)
            p.box(0.0, end, z + 0.191, 0.092, 0.285, 0.956, p.lit)


def build(p, b):
    paving(p, b)
    ceiling(p, b)
    colonnade(p, b)
    for s in (-1, 1):
        wing(p, b, s)
