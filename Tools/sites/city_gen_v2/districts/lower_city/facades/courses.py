"""Thin cast returns and standing metal seams on exposed portions of a quay.

The outside rectangle has exactly four vertices on the old plane. Every
interior edge is shared, including slate bevels and stepped corner facets.
The complete surface fits inside a 15 mm allowance.
"""

from __future__ import annotations

from math import hypot

# Reuse municipal finishes accepted by the ground and W06 pier importers.
STONE = "mn_stair_stone"
SLATE = "door_titanium_frame"
STEEL = "sub_titanium_frame"
BRASS = "mer_gold_trim"
DARK = "mn_drain_grate"
BASE = "mer_plaza_granite"
CAST = "mer_industrial_deck"

# Body, alternate slab, folded edge, trim
COATS = {
    "grand_starport": (BASE, CAST, SLATE, STEEL),
    "capitol_civic": ("mer_plaza_travertine", SLATE, STEEL, BRASS),
    "hillside_oldtown": ("mn_alley_pave", STONE, SLATE, BRASS),
    "midtown_residential": (STONE, SLATE, STEEL, BRASS),
    "east_foundry": (CAST, SLATE, DARK, STEEL),
    "maritime_harbor": (BASE, "mer_maritime_timber", SLATE, BRASS),
    "neon_underworld": (SLATE, DARK, DARK, BRASS),
}


def _rim(old, frame, mat):
    """Connect one uninterrupted outer edge to the interior panel subdivisions."""
    yield mat, (old[0], old[1], frame[-1])
    for a, b in zip(frame, frame[1:]):
        yield mat, (old[0], b, a)


def _towards(a, b, length, depth):
    dx, dz = b[0] - a[0], b[2] - a[2]
    t = length / hypot(dx, dz)
    return a[0] + dx * t, -depth, a[2] + dz * t


def _cast(corners, finish, edge, nose, chamfer, depth, lip):
    # Slopes on the face follow the longitudinal pavement grade. Clip two
    # opposite corners of the casting to produce the folded metal tie.
    land = []
    for i, (x, _, z) in enumerate(corners):
        dx = (1 if i in (0, 3) else -1) * lip
        dz = (1 if i < 2 else -1) * lip
        land.append((x + dx, -depth, z + dz))
    arc = []
    for i, c in enumerate(land):
        if i % 2 or not chamfer:
            arc.append((c,))
        else:
            arc.append(
                (
                    _towards(c, land[i - 1], chamfer, depth),
                    _towards(c, land[(i + 1) % 4], chamfer, depth),
                )
            )
    outline = [p for group in arc for p in group]
    for i, a in enumerate(corners):
        j = (i + 1) % 4
        b = corners[j]
        mat = nose if i == 2 else edge
        yield mat, (a, b, arc[j][0])
        yield mat, (a, arc[j][0], arc[i][-1])
        if len(arc[i]) == 2:
            yield nose if i == 2 else edge, (a, arc[i][-1], arc[i][0])
    for i in range(1, len(outline) - 1):
        yield finish, (outline[0], outline[i], outline[i + 1])


def skin(wall, f):
    """Generate in metres along the edge, Y inward, relative Z up."""
    a, b, lo, hi = f.start, f.end, f.left, f.right
    width = b - a
    inset = 0.084
    web = 0.026
    seed = 197 * wall.bid + 59 * wall.edge + int(170 * a)
    plate, spare, fold, metal = COATS.get(wall.district, COATS["grand_starport"])
    broad = not wall.featured
    # A continuous darker scuff course under the sealed panels carries the
    # street grade. Wall height controls the upper course pitch.
    height = (lo + hi) * 0.5 - f.top
    n = max(1, round((width - inset * 2) / ((4.43 if broad else 2.93) + 0.084 * (seed % 5))))
    m = max(1, round((height - web * 2) / (1.94 if broad else 1.68)))
    if min(lo, hi) > 2.89:
        m = max(m, 2)
    if min(lo, hi) > 3.71:
        m = max(m, 3)
    long_bay = (width - inset * 2) / n
    stations = [a + inset]
    pillars = set()
    for j in range(1, n):
        x = a + inset + j * long_bay
        if (j + seed) % (5 if broad else 3) == 1:
            stations.extend((x - 0.108, x + 0.108))
            pillars.add(len(stations) - 2)
        else:
            stations.append(x)
    stations.append(b - inset)
    trim = not broad and m > 1 and min(lo, hi) > 2.08
    grid = []
    for x in stations:
        bottom = -(lo + (hi - lo) * (x - a) / width) + web
        top = -f.top - web
        line = [(x, 0.0, bottom)]
        if m > 1:
            crest = bottom + min(0.435 * (top - bottom), 1.247 + 0.047 * (wall.bid % 5))
            line.append((x, 0.0, crest))
            if trim:
                crest += 0.158
                line.append((x, 0.0, crest))
            # A lifted haunch at alternating stations catches the coloured
            # lower return, while the sill stays parallel to the street.
            phase = round((x - a) / long_bay)
            lift = 0.243 if (phase + seed) % 3 == 0 else -0.174
            for j in range(1, m - 1):
                dz = min(0.221 * (top - crest) / (m - 1), abs(lift))
                line.append(
                    (x, 0.0, crest + (top - crest) * j / (m - 1) + (dz if lift > 0 else -dz))
                )
        line.append((x, 0.0, top))
        grid.append(line)
    loops = [[line[0] for line in grid], grid[-1], [line[-1] for line in grid[::-1]], grid[0][::-1]]
    corners = [(x, 0.0, z) for x, z in f.outline]
    for i, line in enumerate(loops):
        yield from _rim((corners[i], corners[(i + 1) % 4]), line, metal if i == 2 else fold)
    for i, (p, q) in enumerate(zip(grid, grid[1:])):
        for j in range(len(p) - 1):
            ring = (p[j], q[j], q[j + 1], p[j + 1])
            if i in pillars or (trim and j == 1):
                yield from _cast(ring, fold, DARK, metal, 0.0, 0.013, 0.029)
                continue
            cap = min(ring[2][2] - ring[1][2], ring[3][2] - ring[0][2], ring[1][0] - ring[0][0])
            foot = j == 0 and m > 1
            tile = spare if foot else plate
            if (
                not foot
                and j == (2 if trim else 1)
                and min(lo, hi) > 3.71
                and wall.district in ("capitol_civic", "midtown_residential")
            ):
                tile = BASE
            # Broad opposite corner gussets are part of the folded return.
            # Stand the edge clear of pale stone and run the dark metal into
            # a brighter bronze or brushed stop along the top of the plinth.
            big = min(0.328 * cap, 0.361 + 0.053 * (wall.edge % 4))
            cut = big if foot or j == (2 if trim else 1) else 0.0
            yield from _cast(
                ring,
                tile,
                fold if not foot else DARK,
                metal if j in (0, 1) else DARK,
                cut,
                0.012,
                0.052 if foot else 0.031,
            )
