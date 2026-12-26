"""Stone setting-out on the tower slab itself, above the municipal terrace.

Each cap is a central rectangle, four straight aprons and their corner fans.
All five rectangles and four fans share the original top edge. Runners and
rebates divide the visible cap without adding another floor or changing the
triangle soup used by the character capsule.
"""

from __future__ import annotations

from itertools import pairwise
from math import cos, pi, sin

from ...waterfront_mesh import rect
from ..crowns.saddle import DARK, INK


def slab(m, sections, stone):
    """Keep even the diagonal of every original bearing triangle."""
    # Negative slots feed only the proxy in urban_blocks.kit.export.
    # Reserve a separate slot so the order of the old solids stays intact
    # when a retained shaft already has a -1 collision group.
    m.loft(sections, -2, True)
    m.face(sections[0][::-1], stone)
    m.loft(sections, stone, caps=False)
    top = sections[-1]
    segments = len(top) // 4 - 1
    x, y = -top[segments][0], -top[0][1]
    radius = -top[0][0] - x
    if min(x, y, radius, segments) <= 0.0:
        raise ValueError("Expected a centred plinth with clipped or radiused corners")
    return m.moved(z=top[0][2]), x, y, radius, segments


def flat(q, a, b, u, v, stone):
    """A rectangular cut between two measured stations and two course lines."""
    if b <= a or v <= u:
        raise ValueError(("Inverted paving stone", a, b, u, v))
    q.face([(a, u, 0.0), (b, u, 0.0), (b, v, 0.0), (a, v, 0.0)], stone)


def flags(q, a, b, u, v, count, stone, joint=0.032, seam=DARK):
    """Equally spaced transverse joints. Keep both ends full width."""
    pitch = (b - a) / count
    start = a
    for j in range(1, count):
        x = a + pitch * j
        flat(q, start, x - joint * 0.5, u, v, stone)
        flat(q, x - joint * 0.5, x + joint * 0.5, u, v, seam)
        start = x + joint * 0.5
    flat(q, start, b, u, v, stone)


def course(q, reach, depth, sizes, start=0.0):
    """Parallel fillets in a rectangular frame, measured from the street edge."""
    v = start
    for stop, mat in sizes:
        flat(q, reach[0], reach[1], v, stop, mat)
        v = stop
    if abs(v - depth) > 1e-7:
        raise ValueError("Incomplete floor section")


def return_fan(m, radius, n, courses, corner=None):
    """Carry the edge joints around the real corner, even on a clipped diagonal."""
    arc = [(sin(t * pi / (2 * n)), -cos(t * pi / (2 * n))) for t in range(n + 1)]
    outer = [(radius * a, radius * b, 0.0) for a, b in arc]
    for stop, mat in courses:
        r = radius - stop
        if r < 0.0:
            raise ValueError("Rebate exceeds corner radius")
        if not r:
            # The longest lease sometimes puts the aisle turn inside this
            # sector. Cut the arc back to its square landing, with a real
            # bearing triangle to either side.
            x, y = corner if corner is not None else (0.0, 0.0)
            centre = (x, -y, 0.0)
            if corner is not None:
                m.face([(0.0, -y, 0.0), outer[0], centre], mat)
                m.face([outer[-1], (x, 0.0, 0.0), centre], mat)
            for a, b in pairwise(outer):
                if (b[0] - a[0]) * (-y - a[1]) <= (b[1] - a[1]) * (x - a[0]):
                    raise ValueError("Landing outside the curved shoulder")
                m.face([a, b, centre], mat)
            return
        inner = [(r * a, r * b, 0.0) for a, b in arc]
        for i in range(n):
            m.face([outer[i], outer[i + 1], inner[i + 1], inner[i]], mat)
        outer = inner
    raise ValueError("Missing centre stone at curved return")


def framed(m, a, b, u, v, cut, field, borders, *, finish=None):
    """Fit successive bevels into a full stone. Widths are cumulative setbacks.

    Negative levels are shallow channels. The surrounding edge stays flush
    on all four sides so the neighbouring cut never needs an artificial cap.
    """
    w, h = b - a, v - u
    x, y = a + w * 0.5, u + h * 0.5
    corners = rect(x, y, 0.0, w, h)
    previous = None
    for inset, level, mat in borders:
        if inset >= cut or min(w, h) < cut * 2.0:
            raise ValueError(("Invalid clipped panel", w, h, cut, inset))
        rim = rect(x, y, level, w - 2.0 * inset, h - 2.0 * inset, cut - inset)
        if previous is None:
            for j, p in enumerate(corners):
                k = (j + 1) % 4
                m.face([p, rim[2 * j + 1], rim[2 * j]], mat)
                m.face([p, corners[k], rim[2 * k], rim[2 * j + 1]], mat)
        else:
            m.band(previous, rim, mat)
        previous = rim
    if finish is None:
        m.face(previous, field)
    else:
        finish(m, previous, field)


def drain(q, a, b, u, v, n, trim, steel):
    """Removable cast channel covers with pairs of transverse intake slots."""
    pitch = (b - a) / n
    for i in range(n):
        x = a + i * pitch
        # A short field of solid metal takes the fixing at each end.
        fractions = (0.0, 0.31, 0.365, 0.55, 0.605, 0.978, 1.0)
        metal = trim if i % 5 == 0 else steel
        for j, (left, right) in enumerate(pairwise(fractions)):
            flat(q, x + pitch * left, x + pitch * right, u, v, INK if j % 2 else metal)
