"""The Rain House principal signs.

The upper title hangs from two short iron rods. The lower title has a real
pair of outboard timber arms. The two opposing GUILD boards become a single
row of five double-sided ceramic bell weights. A hidden pin goes straight into
the original spar. The emblem and palette follow the water down to the taps.
"""

from __future__ import annotations


from . import seals
from .foundry import letter, size, title


def _pitcher(g, paint="clay"):
    # The short turned vessel, ear handles and a drop of glaze at the lip.
    p = g.place(roll=-90.0)
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.882, 0.305),
            (-0.806, 0.348),
            (-0.74, 0.28),
            (-0.345, 0.589),
            (-0.203, 0.604),
            (-0.079, 0.595),
            (0.178, 0.335),
            (0.222, 0.259),
            (0.528, 0.202),
            (0.55, 0.32),
            (0.69, 0.335),
        ],
        ["brass", paint, paint, "bronze", "brass", paint, paint, paint, "brass", "bronze"],
        12,
    )
    for s in (-1.0, 1.0):
        seals.curve(
            g,
            ((s * 0.203, 0.446), (s * 0.939, 0.874), (s * 0.875, 0.071), (s * 0.526, 0.0)),
            0.0,
            0.062,
            "brass",
            12,
        )
    seals.drop(g, 0.0, 0.861, 0.017, 0.201, "lagoon")
    g.rod((0.0, 0.44, 0.0), (0.0, 0.897, 0.0), 0.052, "bronze", 6)


def _seal(g, motif, tint, x, y, r):
    z = 0.043
    # The flexible backing starts at the carrying rail.
    g.rod((x, -0.052, -0.017), (x, y, z), r * 0.099, "iron", 7)
    s = seals.scaled(g, x, y, z, r)
    motif(s, tint)


def _arc(g, w, y, d, u, r, coat):
    seals.curve(g, ((-0.5 * w, y), (0.0, y + u), (0.5 * w, y)), d, r, coat, 18, 7)


def _rain(g, m, lower):
    w = m["w"]
    # A broad gap around the central mark reveals the wall and plaster
    # behind the lettering. All strokes are actual chamfered solid metal.
    q = g.place((0.0, 0.0, 0.017))
    chars = title(
        q,
        "RAIN HOUSE",
        w - 0.28,
        0.241 if lower else 0.227,
        0.052,
        face="slip",
        lip="brass",
        stud=True,
        tracking=0.198,
        leading=1.15,
        gap=1.406,
        crest=0.102,
        camber=0.043,
        back=(-0.063, -0.039),
    )
    a, b = chars[3:5]
    centre = (a[1] + b[1] + 0.5 * (size(a[0]) * a[2] - size(b[0]) * b[2])) * 0.5
    _seal(g, seals.water, "lagoon", centre, 0.079, 0.155)
    # Blue braid, chisel cuts and independent subtitle line.
    g.rod((-0.465 * w, -0.063, -0.021), (0.465 * w, -0.063, -0.021), 0.019, "iron", 8)
    g.rod((-0.458 * w, -0.073, -0.002), (0.458 * w, -0.073, -0.002), 0.008, "brass", 7)
    sub = g.place((0.0, -0.158, 0.029))
    title(sub, m["sub"], 1.202, 0.084, 0.029, face="linen", tracking=0.215, back=(-0.052, -0.036))
    sub.rod((-0.589, -0.052, -0.036), (0.589, -0.052, -0.036), 0.011, "bronze", 7)
    for s in (-1.0, 1.0):
        q = g.place(mirror=s < 0.0)
        x = w * 0.451
        q.rod((0.565, -0.212, -0.008), (0.634, -0.06, -0.016), 0.012, "bronze", 7)
        seals.rivet(q, 0.568, -0.207, 0.009, 0.021)
        # Split returns made to catch the sun even on the dim north face.
        seals.curve(
            q, ((0.557, -0.209), (0.774, -0.178), (x - 0.18, -0.259), (x, -0.046)), 0.003, 0.014, "brass", 16
        )
        seals.curve(q, ((0.741, -0.061), (x - 0.32, -0.28), (x - 0.25, 0.018)), 0.01, 0.009, "blue", 10)
        seals.drop(q, x - 0.266, -0.104, 0.018, 0.093, "lagoon", -64.0)
        q.rod((x - 0.257, -0.056, -0.018), (x - 0.272, -0.113, 0.016), 0.01, "iron", 6)
        seals.curve(
            q,
            ((x - 0.035, -0.059), (x + 0.159, -0.006), (x + 0.067, 0.133), (x + 0.012, 0.163)),
            -0.01,
            0.019,
            "bronze",
            11,
            7,
        )
        seals.drop(q, x + 0.044, 0.095, 0.0, 0.094, "blue", 24.0)
        seals.rivet(q, x + 0.064, 0.119, 0.026, 0.019)
        q.rod((x + 0.074, 0.072, -0.01), (x + 0.064, 0.119, 0.025), 0.013, "brass", 6)
        if lower:
            q.rod((1.38, 0.132, -0.103), (1.38, 0.132, 0.003), 0.041, "bronze", 8)
            q.rod((1.38, 0.134, 0.0), (1.325, -0.062, -0.02), 0.023, "iron", 8)
            seals.rivet(q, 1.38, 0.134, 0.006, 0.034)
        else:
            x = 0.613 if s < 0 else 0.6
            # Old 22 mm wrought ties have a centre-line at depth zero.
            q.rod((x, 0.192, 0.0), (x, -0.065, -0.022), 0.019, "bronze", 8)
            q.rod((x, -0.074, -0.02), (x + 0.378, -0.066, -0.018), 0.013, "blue", 6)
            for y in (-0.068, 0.148):
                q.disc((x, y, 0.003), 0.035, 0.033, "bronze", 12)
                seals.rivet(q, x, y, 0.019, 0.017)


def _pendants(g):
    """Two directions read GUILD on the same set of weights."""
    for i, ch in enumerate("GUILD"):
        x = (i - 2) * 0.224
        y = 0.013 + (0.013 if i % 2 else 0.0)
        q = g.place((x, y, -0.008))
        hue = ("blue", "lagoon", "blue", "lagoon", "blue")[i]
        q.rod((0.0, 0.067, 0.0), (0.0, 0.28 - y, 0.0), 0.01, "bronze", 7)
        for h in (0.122, 0.237 - y):
            q.place((0.0, h, 0.0), roll=90.0).disc((0.0, 0.0, 0.0), 0.023, 0.041, "brass", 8)
        seals.loop(q, 0.0, 0.0, 0.0, 0.101, 0.011, "bronze", n=22, sides=7)
        # Raised front and back edges retain a narrow line of daylight.
        q.disc((0.0, 0.0, 0.0), 0.094, 0.037, hue, 22, b=0.005)
        for side, label in ((False, ch), (True, "DLIUG"[i])):
            side = q.place(pitch=180.0 if side else 0.0)
            seals.loop(side, 0.0, 0.0, 0.019, 0.087, 0.004, "brass", n=20, sides=5)
            letter(side.place((0.0, 0.0, 0.016)), label, 0.121, 0.118, 0.026, "slip", "brass", "iron")
        q.rod((0.0, -0.095, 0.0), (0.0, -0.177, 0.0), 0.008, "bronze", 6)
        seals.drop(q, 0.0, -0.168, 0.0, 0.057 if i % 2 == 0 else 0.042, hue, 180.0)
        if i != 4:
            seals.curve(q, ((0.0, 0.177), (0.128, 0.067), (0.225, 0.177)), 0.0, 0.007, "brass", 8)


def shop(g, m):
    name = m["name"]
    w, h = m["w"], m["h"]
    lower = m["sub"] == "LOWER WELLS"
    if name == "RAIN HOUSE":
        _rain(g, m, lower)
        return
    if name == "GUILD":
        _pendants(g)
        return
    # A different structural seat in each shop. The potter and the
    # sherbet server have a suspended frame, the exchange has wall pins.
    icon, tint, side = {
        "POTTER": (_pitcher, "clay", -0.881),
        "OLD MEDINA": (seals.sun, "lagoon", 1.155),
        "WIND PRESS": (seals.spindle, "blue", -0.825),
        "WIND TEA": (seals.tea, "lagoon", -0.874),
    }[name]
    depth = 0.063 if name == "WIND PRESS" else 0.029
    if name == "WIND TEA":
        g = g.place((0.0, -0.072, 0.0))
    hook = g.place((0.0, 0.0, depth))
    d = -0.021
    shift = 0.079 if side < 0.0 else -0.049
    # Relative air to each side is asymmetric. A large hand-thrown mark
    # takes the exterior edge, a pair of small drops balances the other.
    title(
        hook.place((shift, 0.0, 0.0)),
        name,
        w * (0.623 if name == "OLD MEDINA" else 0.58),
        h * 0.381,
        0.035,
        face="slip",
        leading=1.14,
        gap=0.42,
        tracking=0.187,
        camber=0.019,
        crest=0.08,
        stud=True,
        back=(-0.067, d - depth),
    )
    _seal(g, icon, tint, side, 0.065, 0.176 if name != "POTTER" else 0.198)
    x = -side * 1.062
    g.rod((x, -0.065, d), (x, 0.081, 0.037), 0.012, "bronze", 7)
    seals.drop(g, x, 0.082, 0.047, 0.093, tint)
    span = 0.467 * w
    g.rod((-span, -0.065, d), (span, -0.065, d), 0.02, "iron", 8)
    g.rod((-span, -0.081, d + 0.017), (span, -0.081, d + 0.017), 0.009, "brass", 6)
    title(
        g.place((0.0, -0.162, 0.019)),
        m["sub"],
        w * 0.608,
        0.086,
        0.022,
        face="linen",
        tracking=0.185,
        back=(-0.05, -0.032),
    )
    half = w * 0.311
    g.rod((-half, -0.211, -0.013), (half, -0.211, -0.013), 0.01, "bronze", 7)
    for s in (-1.0, 1.0):
        q = g.place(mirror=s < 0.0)
        q.rod((half - 0.015, -0.212, -0.013), (half + 0.096, -0.067, d), 0.01, "bronze", 7)
        seals.rivet(q, half, -0.205, 0.002, 0.017)
        seals.curve(
            q, ((span - 0.014, -0.071), (span + 0.091, 0.0), (span + 0.017, 0.124)), d, 0.015, "brass", 11
        )
        if name == "POTTER":
            q.rod((0.921, 0.244, 0.002), (0.921, -0.066, d), 0.017, "bronze", 7)
            q.rod((0.917, 0.079, 0.0), (1.13, 0.03, d), 0.013, tint, 6)
        elif name == "OLD MEDINA":
            q.rod((1.20, -0.064, -0.119), (1.20, -0.064, 0.018), 0.028, "iron", 8)
            seals.rivet(q, 1.2, -0.064, 0.021, 0.026)
        elif name == "WIND PRESS":
            q.rod((0.819, -0.004, -0.019), (0.819, -0.095, 0.019), 0.024, "bronze", 8)
            seals.rivet(q, 0.819, -0.067, 0.026, 0.021)
        else:
            q.rod((0.901, 0.272, -0.03), (0.901, -0.068, d), 0.014, "bronze", 7)
            q.rod((0.868, 0.255, -0.064), (0.901, 0.268, 0.023), 0.02, "brass", 8)
