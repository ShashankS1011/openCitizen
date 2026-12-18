"""Small hardware and handmade fittings shared across both apartments."""

from ..nightlane.metal import cubic
from ..soundhall.metal import cord, pad, button, spot

GLOW = (1.0, 0.591, 0.287)
PEARL = (0.893, 0.864, 0.681)
MIST = (0.374, 0.854, 0.893)
PEAT = (1.0, 0.327, 0.117)


def hand(m, night):
    """Repaired cladding, trim, fabric and wick."""
    if night:
        return m.cobalt, m.timber, m.blue, m.arc
    return m.hull, m.wood, m.orange, m.honey


def wheel(p, r=0.111):
    p.drum(0.0, 0.0, 0.0, r, r, 0.034, p.tire, 12)
    p.ring(0.0, 0.0, 0.021, 0.817 * r, 0.817 * r, 0.246 * r, 0.049, p.brass, 11)
    p.box(0.0, 0.0, 0.061, 1.624 * r, 0.04, 0.057, p.steel, cut=0.014)


def handle(p, w=0.213, s=0.0):
    """Pull in a vertical elevation frame."""
    p.box(0.0, 0.0, 0.047, w, 0.034, 0.041, p.bronze, cut=0.008)
    for sign in (-1.0, 1.0):
        p.box(0.414 * w * sign, 0.0, 0.026, 0.026, 0.051, 0.059, p.tire)


def purse(p, r=0.34):
    # A round, ceramic wind weight on a gauze collar with a crimped ferrule.
    p.lathe(
        [
            (-0.159 * r, 0.197 * r),
            (0.031 * r, 0.27 * r),
            (0.167 * r, 0.91 * r),
            (0.473 * r, r),
            (0.736 * r, 0.713 * r),
            (0.791 * r, 0.323 * r),
        ],
        p.enamel,
        10,
    )
    p.drum(0.0, 0.0, 0.473 * r, r * 1.02, r * 1.02, r * 0.087, p.bronze, 10)
    p.drum(0.0, 0.0, 0.83 * r, 0.474 * r, 0.474 * r, 0.076, p.tire, 9)


def lantern(q, length, slot, skin, phase=0.0, lamp=None, reach=5.43):
    """A folded translucent-paper silhouette enclosing a warm light source."""
    p = q.moved(z=-length)
    p.drum(0.0, 0.0, length * 0.5, 0.014, 0.014, length + 0.048, p.tire, 6)
    p.drum(0.0, 0.0, length, 0.113, 0.113, 0.103, p.bronze, 9)
    p.drum(0.0, 0.0, 0.528, 0.109, 0.109, 0.266, p.bronze, 8)
    p.lathe(
        [(0.01, 0.097), (0.053, 0.196), (0.141, 0.24), (0.344, 0.221), (0.473, 0.142), (0.499, 0.062)],
        slot,
        10,
    )
    for z, r in ((0.036, 0.19), (0.127, 0.253), (0.36, 0.221), (0.461, 0.159)):
        p.drum(0.0, 0.0, z, r, r, 0.027, skin, 10)
    for i in range(5):
        f = p.moved(yaw=i * 72.0 + phase)
        f.cable(
            [(0.068, 0.0, 0.514), (0.188, 0.0, 0.414), (0.244, 0.0, 0.141), (0.177, 0.0, 0.036)],
            0.017,
            skin,
            5,
        )
    p.drum(0.0, 0.0, 0.013, 0.123, 0.123, 0.064, p.tire, 10)
    p.drum(0.0, 0.0, -0.017, 0.097, 0.097, 0.041, slot, 10)
    if lamp:
        spot(p, "lamp", (0.0, 0.0, -0.086), (0.151, 0.141), lamp[0], reach, lamp[1])


def bundle(p, w, d, depth, tint):
    p.box(0.0, 0.0, depth * 0.5, w, d, depth, tint, cut=0.02)
    for s in (-1.0, 1.0):
        x = s * 0.344 * w
        p.box(x, 0.0, depth + 0.003, 0.032, d + 0.009, 0.018, p.bronze)
        p.box(x, -0.499 * d, 0.489 * depth, 0.029, 0.019, depth + 0.006, p.bronze)


def drawer(p, w, h, tint, handlew=0.221):
    p.plate(w, h, 0.056, tint, 0.049, 0.012, n=1)
    g = p.moved(y=0.196 * h, z=0.05)
    handle(g, handlew)


def wire(p, a, b, span, slot, r=0.027, n=8):
    k1 = [a[i] + span[i] for i in range(3)]
    k2 = [b[i] + span[i] for i in range(3)]
    p.cable(cubic(a, k1, k2, b, n), r, slot, 6)


def cushion(p, w, d, h, slot, pleat=0.032):
    """A tapered soft corner and a piping seam at the turn."""
    g = min(0.373 * h, d * 0.119, w * 0.119)
    p.taper(
        0.0,
        0.0,
        0.0,
        w,
        d,
        max(0.067, g),
        [(-0.002, g), (0.42 * h, 0.0), (0.669 * h, 0.009), (h, g * 0.916)],
        slot,
        n=3,
    )
    p.rim(0.0, 0.0, h * 0.55, w + 0.011, d + 0.011, 0.018, max(0.072, g), 0.019, p.linen, 2)


__all__ = (
    "hand",
    "button",
    "pad",
    "spot",
    "cord",
    "GLOW",
    "PEARL",
    "MIST",
    "PEAT",
    "wheel",
    "handle",
    "purse",
    "lantern",
    "bundle",
    "drawer",
    "wire",
    "cushion",
)
