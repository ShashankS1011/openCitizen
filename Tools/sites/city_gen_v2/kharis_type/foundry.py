"""The type casters' bench. X runs right, Y up, Z towards the reader.

A cast is a single closed shell. The dark backs, narrow copper bevels and
ceramic faces share real edges, including at the inside of each counter.
Only the raised face receives the enamel. Thick returns matter when seen
along the street or lit from above. All dimensions outside the dies are in m.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from math import cos, sin, radians
import json
import numpy as np

from ..kharis_windworks.clay import unit, point

PATTERNS = json.loads(Path(__file__).with_name("punches.json").read_text())
# Tuned negative space for the sloping pairs. In cap units, before fitting.
PAIR = dict(
    AT=-0.09,
    AV=-0.13,
    AW=-0.102,
    AY=-0.126,
    TA=-0.074,
    YA=-0.12,
    VA=-0.123,
    WA=-0.104,
    LA=-0.011,
    LY=-0.094,
    LT=-0.066,
    OA=-0.025,
    SA=-0.018,
    AS=-0.022,
    RA=-0.026,
    LTY=-0.06,
    TAI=-0.036,
    RI=0.018,
    IA=0.015,
    CA=-0.024,
    TO=-0.036,
    TE=-0.006,
    LAI=-0.01,
    AA=0.018,
    PA=-0.062,
    OT=-0.03,
)
# The third coordinate is thickness towards the customer.
FORWARD = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])


def front(p, x=0.0, y=0.0, z=0.0):
    """Model looking down site +Y, with thickness towards site -Y."""
    return p.place((x, y, z), axes=FORWARD)


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


@lru_cache(None)
def die(name):
    sizes, raw, cells = PATTERNS[name]
    v = np.asarray(raw) * 1.0e-5
    v[:, 0] -= 0.5 * (v[:, 0].max() + v[:, 0].min())
    v[:, 1] -= 0.5
    k = np.arange(len(v))
    nxt = np.concatenate([np.roll(g, -1) for g in np.split(k, np.cumsum(sizes)[:-1])])
    prev = nxt.argsort()
    edges = unit(v[nxt] - v)
    normal = edges[:, ::-1] * [1.0, -1.0]
    offset = (normal + normal[prev]) * 0.5
    # A deliberately clipped shoulder on the high pointed letters
    # prevents the arrises on adjacent shafts from touching.
    offset /= np.maximum(np.sum(offset**2, axis=1, keepdims=True), 0.168)
    cells = np.asarray(cells)
    # Narrow counters determine how far the patinated edge can flare.
    radius = 0.043
    while radius > 0.005:
        rim = v + radius * offset
        e = rim[nxt] - rim
        if np.all((e * edges).sum(axis=1) > 0.003):
            a, b, c = rim[cells].transpose(1, 0, 2)
            # Collinear caps at concave vertices need not be extended to
            # the lip. The body starts and ends on the nominal contour.
            rel = curves_intersect(rim, nxt)
            if not rel:
                break
        radius *= 0.87
    if radius <= 0.005:
        raise ValueError(f"Bad shoulder for {name}")
    return v, cells, nxt, radius * offset


def curves_intersect(v, nxt):
    p = v[:, None, :]
    a = v[nxt, None, :]
    u = cross(a - p, v - p)
    w = cross(a - p, v[nxt] - p)
    sides = (u * w) < -1.0e-14
    return bool((sides & sides.T).any())


def cap(g, v, f, z, coat, reverse):
    q = point(v[:, 0], v[:, 1], z)
    g._emit(q, np.broadcast_to([0.0, 0.0, 1.0], q.shape), v * [1.0, -1.0], f, coat, flip=reverse)


def rail_skin(g, a, b, ia, coat):
    """Swept returns with crisp breaks at the polished barrel and enamel."""
    # Allocate the UV at each corner, preserving creases at serif spurs.
    A = a[ia]
    B = b[ia]
    q = np.stack([a, A, B, b], axis=1)
    edge = A - a + B - b
    up = b - a + B - A
    n = unit(np.cross(edge, up))
    uv = np.stack([np.sum((q - a[:, None, :]) * unit(edge)[:, None, :], axis=2), -q[:, :, 2]], axis=2)
    ix = (np.arange(len(q))[:, None] * 4 + np.array([0, 1, 2, 0, 2, 3])).reshape(-1, 3)
    g._emit(q, np.broadcast_to(n[:, None], q.shape), uv, ix, coat)


def letter(g, ch, width, height, depth, face="slip", lip="brass", wall="iron", double=False):
    v, f, nxt, offset = die(ch)
    s = np.array([width, height])
    q = v * s
    rim = (v + offset) * s
    cap(g, q, f, 0.0, face if double else wall, True)
    cap(g, q, f, depth, face, False)
    band = (v + 0.53 * offset) * s
    spec = ((q, 0.0), (rim, depth * 0.15), (rim, depth * 0.744), (band, depth * 0.862), (q, depth))
    rings = [point(p[:, 0], p[:, 1], z) for p, z in spec]
    for a, b, coat in zip(rings, rings[1:], (lip if double else wall, wall, wall, lip)):
        rail_skin(g, a, b, nxt, coat)


def size(ch):
    return float(np.ptp(die(ch)[0][:, 0]))


def setting(title, width, height, *, tracking=0.168, leading=1.0, gap=0.36):
    """Fit the ink as a unit. Keep the counterspaces and outboard serifs clear."""
    text = " ".join(title.upper().split())
    cursor = 0.0
    items = []
    prev = ""
    for i, ch in enumerate(text):
        if ch == " ":
            cursor += gap
            prev = " "
            continue
        if i:
            cursor += tracking + PAIR.get(prev + ch, 0.0)
        scale = leading if prev in ("", " ") else 1.0
        w = size(ch) * scale
        items.append((ch, cursor + w * 0.5, scale))
        cursor += w
        prev = ch
    sx = min(height * 1.07, width / (cursor + 0.09))
    sy = min(height, sx * 1.32)
    return [(ch, (x - cursor * 0.5) * sx, s * sx, s * sy) for ch, x, s in items]


def pin(g, ch, sx, sy, height, from_top=False):
    """Find a real stem for a hinge pin by slicing the filled letter."""
    v, _, nxt, _ = die(ch)
    v = v * [sx, sy]
    i = v[nxt]
    level = (0.31 if from_top else -0.31) * sy
    use = (v[:, 1] > level) != (i[:, 1] > level)
    u, w = v[use], i[use]
    hits = np.sort(u[:, 0] + (w[:, 0] - u[:, 0]) * (level - u[:, 1]) / (w[:, 1] - u[:, 1])).reshape(-1, 2)
    span = hits[np.argmax(np.diff(hits, axis=1))]
    z = min(sy * 0.039, 0.008, height * 0.124)
    return float(span.mean()), level, z


def title(
    g,
    words,
    width,
    height,
    depth,
    *,
    face="slip",
    lip="brass",
    wall="iron",
    back=None,
    stud=False,
    tracking=0.168,
    leading=1.0,
    gap=0.36,
    camber=0.0,
    crest=0.0,
    from_top=False,
):
    """A shallow arch on visible mantels, a straight baseline on small orders.

    back=(Y,Z) is the continuous transverse carrying rail. Each casting gets
    a short metal tang to its own solid stem, never through the middle of a hole.
    """
    chars = setting(words, width, height, tracking=tracking, leading=leading, gap=gap)
    for ch, x, sx, sy in chars:
        delta = camber * (2.0 * x / width) ** 2
        theta = np.degrees(np.arctan(-8.0 * camber * x / (width * width)))
        y = -delta + (sy - chars[-1][3]) * 0.214 + crest
        q = g.place((x, y, 0.0), yaw=theta)
        letter(q, ch, sx, sy, depth, face, lip, wall)
        if back:
            u, v, r = pin(q, ch, sx, sy, height, from_top)
            ca, sa = cos(radians(theta)), sin(radians(theta))
            a = (x + u * ca - v * sa, y + u * sa + v * ca, depth * 0.19)
            stop = (a[1], back(a[0], a[1])) if callable(back) else back
            g.rod(a, (a[0], *stop), r, wall, 7)
            if stud:
                q.disc((u, v, depth), r * 1.014, r * 0.64, wall, 7, b=r * 0.125)
                q.disc((u, v, depth + r * 0.357), r * 0.612, r * 0.48, "brass", 6, b=r * 0.118)
    return chars
