"""Swept structures, recessed curtain walls and glazed lookout decks in metres."""

from __future__ import annotations

import math
from random import Random

from ..waterfront_mesh import rect, oval


def section(x, y, z, width, depth, bevel, turn=0.0, sides=2):
    """Plan sections wind counterclockwise. Large side counts denote an ellipse."""
    if sides >= 8:
        loop = oval(0.0, 0.0, z, width / 2.0, depth / 2.0, sides, power=bevel)
    else:
        loop = rect(0.0, 0.0, z, width, depth, bevel, sides)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return [(x + a * c - b * s, y + a * s + b * c, h) for a, b, h in loop]


def blend(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def level(a, b, u):
    return [blend(p, q, u) for p, q in zip(a, b)]


def outward(a, b):
    r = math.hypot(b[0] - a[0], b[1] - a[1])
    return (b[1] - a[1]) / r, (a[0] - b[0]) / r


def edge(loop, amount):
    """Parallel walk around a convex deck, including the corner mitres."""
    out = []
    for i, (x, y, z) in enumerate(loop):
        a, b = outward(loop[i - 1], loop[i]), outward(loop[i], loop[(i + 1) % len(loop)])
        t = amount / (1.0 + a[0] * b[0] + a[1] * b[1])
        out.append((x + (a[0] + b[0]) * t, y + (a[1] + b[1]) * t, z))
    return out


def collar(m, centre, height, inner, width, materials, segments, phase=0.0, solid=False):
    """Stepped annular rim. Leave the oculus clear from both sides."""
    x, y, z = centre
    thick = min(0.28, height * 0.22)
    end = inner + width
    if width < 0.24:
        raise ValueError("A collar must contain both shoulders")
    prev = oval(x, y, z, inner, inner, segments, phase)
    for h, r, slot in (
        (0.0, end - 0.22, m.slate),
        (thick, end, materials[0]),
        (height - thick, end, materials[1]),
        (height, end - 0.22, materials[0]),
        (height, inner, m.steel),
        (0.0, inner, materials[0]),
    ):
        ring = oval(x, y, z + h, r, r, segments, phase)
        m.band(prev, ring, slot, solid)
        prev = ring


def rail(m, sections, style, *, solid=True, rails=()):
    """Continuous faceted spar with a different finish along each long face.

    Sections are rings of vertices in the same order. Reuse the finished
    section edges for the bordering inlays to keep them exactly on the spar.
    """
    m.face(sections[0][::-1], style[0], solid)
    for a, b in zip(sections, sections[1:]):
        for i, slot in enumerate(style):
            k = (i + 1) % len(a)
            m.face((a[i], a[k], b[k], b[i]), slot, solid)
        for i, lo, hi, depth, mat in rails:
            k = (i + 1) % len(a)

            def at(p, t, r=depth):
                u, v = outward(p[i], p[k])
                x, y, z = blend(p[i], p[k], t)
                return x + r * u, y + r * v, z

            m.face((at(a, lo), at(a, hi), at(b, hi), at(b, lo)), mat)
            m.face((at(a, lo, -0.13), at(a, lo), at(b, lo), at(b, lo, -0.13)), m.steel)
            m.face((at(a, hi), at(a, hi, -0.13), at(b, hi, -0.13), at(b, hi)), m.slate)
            # Narrow expansion joints pick up light even on the long, raking fins.
            steps = max(1, round(math.dist(a[i], b[i]) / 13.0))
            if math.dist(a[i], b[i]) > 5.0:
                for j in range(steps):
                    p = level(a, b, (j + 0.27) / steps)
                    q = level(a, b, (j + 0.30) / steps)
                    m.face(
                        (at(p, 0.028, 0.036), at(p, 0.973, 0.036), at(q, 0.973, 0.036), at(q, 0.028, 0.036)), m.slate
                    )
    m.face(sections[-1], style[0], solid)


def instrument(m, x, y, z, height=9.0):
    """Short VHF mast and lamps on a bearing. Height includes the top beacon."""
    m.drum(x, y, z + 0.39, 1.13, 1.13, 0.99, m.steel, 10, True)
    m.drum(x, y, z + 0.91, 1.0, 1.0, 0.31, m.gold, 10)
    m.loft(
        [oval(x, y, z + h, r, r, 8) for h, r in ((0.79, 0.62), (height * 0.48, 0.41), (height - 0.37, 0.18))],
        m.titanium,
        True,
    )
    m.drum(x, y, z + height * 0.47, 0.53, 0.53, 0.47, m.pearl, 10)
    m.drum(x, y, z + height - 0.19, 0.3, 0.3, 0.38, m.beacon, 8)


def _offices(m, lower, upper, rng, probability, lit_floor, tint):
    """Recessed working bays, grouped by lease and subdivided by real jambs.

    Seals and lighting sit behind the slab and outboard blade. Illumination
    distinguishes the bright transom from a partially screened lower pane.
    """
    for i in range(len(lower)):
        a, b = lower[i - 1], lower[i]
        c, d = upper[i], upper[i - 1]
        span = min(math.dist(a, b), math.dist(d, c))
        if span < 1.65:
            continue
        nx, ny = outward(a, b)
        mx, my = outward(d, c)

        def point(s, t, r=0.0):
            x, y, z = (
                tuple(a[k] * (1.0 - s) + b[k] * (s - t) + c[k] * t for k in range(3))
                if s >= t
                else tuple(a[k] * (1.0 - t) + c[k] * s + d[k] * (t - s) for k in range(3))
            )
            return x + r * (nx + (mx - nx) * t), y + r * (ny + (my - ny) * t), z

        count = max(1, round(span / 3.72))
        jamb = 0.095 / span
        occupied = rng.random() < probability
        for j in range(count):
            if j and rng.random() < 0.32:
                occupied = rng.random() < probability
            bay_left, bay_right = j / count, (j + 1) / count
            if j:
                blade = (0.62 if lit_floor else 0.44) if j % 3 == 0 else 0.265
                slot = tint if j % 3 == 0 else m.steel
                m.face(
                    (
                        point(bay_left - jamb, 0.0, blade),
                        point(bay_left + jamb, 0.0, blade),
                        point(bay_left + jamb, 1.0, blade),
                        point(bay_left - jamb, 1.0, blade),
                    ),
                    slot,
                )
                for s, u, v in ((bay_left - jamb, 0.0, blade), (bay_left + jamb, blade, 0.0)):
                    m.face((point(s, 0.0, u), point(s, 0.0, v), point(s, 1.0, v), point(s, 1.0, u)), m.slate)
            if not occupied:
                continue
            cool = rng.random() < 0.18
            left = bay_left + max(jamb * 1.64, rng.uniform(0.067, 0.125) / count)
            right = bay_right - max(jamb * 1.64, rng.uniform(0.067, 0.125) / count)
            low = rng.uniform(0.59, 0.72) if lit_floor else rng.uniform(0.65, 0.765)
            high = rng.uniform(0.86, 0.91)

            # Task lights catch the top of a blind. On some leases there is
            # a second glimpse of the room beneath the dark window transom.
            def light(a, b, lo, hi, slot):
                depth = 0.105
                m.face((point(a, lo, depth), point(b, lo, depth), point(b, hi, depth), point(a, hi, depth)), slot)
                m.face(
                    (point(a, lo, -0.062), point(b, lo, -0.062), point(b, lo, depth), point(a, lo, depth)), m.slate
                )

            light(left, right, low, high, m.titanium if cool else m.window)
            if not cool and rng.random() < (0.46 if lit_floor else 0.28):
                # Leave the near edge clear for a curtain. Light only the
                # exposed, narrower part of the pane in the bay beyond.
                width = (right - left) * rng.uniform(0.24, 0.63)
                cut = left if rng.random() < 0.5 else right - width
                light(cut, cut + width, max(low - rng.uniform(0.21, 0.41), 0.28), low - 0.081, m.window)
            if lit_floor:
                m.face(
                    (
                        point(left, 0.56, -0.041),
                        point(right, 0.56, -0.041),
                        point(right, 0.56, 0.32),
                        point(left, 0.56, 0.32),
                    ),
                    m.slate,
                )


def tower(
    m,
    z,
    floors,
    rise,
    seed,
    profile,
    *,
    sides=1,
    skin,
    trim,
    cycle=5,
    reach=0.51,
    glow=0.32,
    ribs=(),
    breadth=0.87,
    rib_material=None,
):
    """Stack storeys inside a continuous swept hull. Keep the exposed terraces solid."""
    rng = Random(seed)
    profiles = [
        section(*p[:2], z + k * rise, *p[2:], sides=sides) for k in range(floors + 1) for p in (profile(k / floors),)
    ]
    m.face(profiles[0][::-1], m.steel, True)
    for k, (a, b) in enumerate(zip(profiles, profiles[1:])):
        broad = k == 0 or k % cycle == cycle - 1
        balcony = broad and k != 0
        cover = rng.uniform(0.04, 0.12) if rng.random() < 0.18 else glow + rng.uniform(-0.11, 0.05)
        mat = skin if broad else trim
        eave = reach * (1.78 if broad else 1.0)
        m.band(a, b, m.slots["curtain"], True)
        _offices(m, a, b, rng, cover, balcony, trim)
        front = edge(a, eave)
        top = edge(level(a, b, 0.182 if broad else 0.104), eave)
        m.band(a, front, m.slate, broad)
        m.band(front, top, mat, broad)
        m.band(top, level(a, b, 0.182 if broad else 0.104), m.steel, broad)
        if balcony:
            gilt = edge(level(a, b, 0.245), eave - 0.12)
            m.band(edge(level(a, b, 0.182), eave - 0.12), gilt, m.gold)
            m.band(gilt, level(a, b, 0.245), m.titanium)
        if sides >= 12:
            # The taller wraparound panes need their own vertical cap seals.
            # Close the full width of each joint with two angled returns.
            for j, p in enumerate(a):
                if j in ribs or math.dist(p, a[j - 1]) < 1.8:
                    continue

                def sill(loop):
                    x, y, h = loop[j]
                    q = loop[j - 1]
                    c = loop[(j + 1) % len(loop)]
                    u = blend(loop[j], q, 0.135 / math.dist(loop[j], q))
                    v = blend(loop[j], c, 0.135 / math.dist(loop[j], c))
                    d = outward(u, v)
                    return (u, (x + 0.245 * d[0], y + 0.245 * d[1], h), v)

                lower, upper = sill(a), sill(b)
                for lo in (0, 1):
                    m.face((lower[lo], lower[lo + 1], upper[lo + 1], upper[lo]), m.titanium)
        if ribs:
            # Paired edge fascias follow window pitch exactly through setbacks.
            for i in ribs:

                def tip(r):
                    p = r[i]
                    u = edge(r, 1.0)[i]
                    ex, ey = u[0] - p[0], u[1] - p[1]
                    t = 1.0 / math.hypot(ex, ey)
                    nx, ny = ex * t, ey * t

                    def section_point(offset, width):
                        return p[0] + nx * offset - ny * width, p[1] + ny * offset + nx * width, p[2]

                    return (
                        section_point(-0.36, -breadth * 0.63),
                        section_point(reach * 1.85, -breadth * 0.48),
                        section_point(reach * 1.85, breadth * 0.48),
                        section_point(-0.36, breadth * 0.63),
                    )

                r0, r1 = tip(a), tip(b)
                m.band(r0, r1, rib_material or skin, True)
                if k == floors - 1:
                    m.face(r1, m.gold, True)
    top = profiles[-1]
    e = edge(top, reach * 1.64)
    cap = [(x, y, h + 0.81) for x, y, h in e]
    m.band(top, e, m.slate, True)
    m.band(e, cap, skin, True)
    m.face(cap, m.steel, True)
    return z + floors * rise + 0.81
