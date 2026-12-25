"""The outside of the Shrike: a low, quiet interceptor with a short blunt nose. NumPy only.

Everything lies on the lines of the first V7 hull (engines, bays, gear, wing plan), so those keep their places. Seams run
with the structure: frames across the body, longerons along it, spars and ribs in the wing. Where a door or a cover has
to come off, its edges are toothed like those of a stealth aircraft. Pale bands along the edges are the one ornament.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from .shrike_skin import Skin, Surface, pchip, smooth
except ImportError:
    from shrike_skin import Skin, Surface, pchip, smooth

X, Y, Z = np.eye(3)
TIP = 6.02                          # the end of the nose, 1.1 m behind the old one
# Half sections of the body: x, belly, lower edge, chine, shoulder, spine edge, top.
# Behind the canopy the back is a valley between two ridges; ahead of it a low wide wedge.
BODY = np.array([
    # x      y_b   z_bel  y_ch  z_ch   y_s   z_s   y_sp  z_sp  z_top
    (-7.95, 0.40, -0.02, 0.62, 0.20, 0.52, 0.46, 0.30, 0.60, 0.600),
    (-7.55, 0.74, -0.14, 1.16, 0.17, 0.98, 0.52, 0.50, 0.72, 0.690),
    (-7.10, 1.16, -0.25, 1.80, 0.14, 1.50, 0.59, 0.70, 0.89, 0.780),
    (-5.60, 1.32, -0.36, 1.94, 0.14, 1.56, 0.68, 0.84, 1.10, 0.880),
    (-3.20, 1.22, -0.40, 1.90, 0.16, 1.50, 0.76, 0.84, 1.22, 0.970),
    (-1.60, 1.12, -0.41, 1.77, 0.18, 1.34, 0.79, 0.77, 1.26, 1.080),
    (-0.85, 1.06, -0.42, 1.68, 0.20, 1.22, 0.80, 0.68, 1.25, 1.200),
    (+0.50, 0.90, -0.42, 1.46, 0.22, 0.98, 0.79, 0.56, 1.10, 1.180),
    (+2.40, 0.76, -0.39, 1.26, 0.24, 0.84, 0.71, 0.48, 0.90, 0.940),
    (+3.65, 0.67, -0.35, 1.13, 0.22, 0.75, 0.61, 0.42, 0.69, 0.710),
    (+4.20, 0.62, -0.32, 1.06, 0.21, 0.71, 0.55, 0.40, 0.625, 0.638),
    (+5.00, 0.57, -0.24, 0.95, 0.185, 0.66, 0.415, 0.38, 0.470, 0.478),
    (+5.50, 0.52, -0.150, 0.85, 0.168, 0.61, 0.310, 0.36, 0.348, 0.353),
    (+5.78, 0.47, -0.080, 0.76, 0.158, 0.56, 0.250, 0.34, 0.277, 0.280),
    (+5.91, 0.43, -0.030, 0.68, 0.153, 0.52, 0.220, 0.32, 0.239, 0.241),
    (+5.98, 0.39, +0.020, 0.60, 0.150, 0.48, 0.198, 0.30, 0.212, 0.213),
    (+TIP, 0.35, +0.072, 0.53, 0.148, 0.43, 0.178, 0.27, 0.188, 0.189)])
ROUND = (0., .07, .014, .055, .10, .22)      # how far each edge is broken, in parts of its shorter neighbour's metre
# The arch of the canopy: x, height of its top. It runs on into the spine.
ARCH = np.array([(-2.80, .99), (-2.10, 1.08), (-1.40, 1.25), (-.70, 1.45), (.05, 1.62), (.55, 1.675), (1.10, 1.70), (1.70, 1.665), (2.40, 1.50), (3.10, 1.21), (3.70, .885), (4.05, .69), (4.20, .638)])
GLASS = (.46, 4.04)                 # between the hoops
HATCH = (-4.50, -1.26, 3.10, 4.12)  # port service bay: from, to (x), lower and upper edge (section)
# The lid turns on the ridge. Its mesh leaves here open; the game turns it shut by the same angle.
HINGE, OPEN = (-2.90, .745, 1.200), 62.
GUN = (5.86, .24, -.06)             # muzzle of the port chin gun


def _corner(p, q, r, broken, t):
    """The path p-q-r with its corner at q broken over a length, t from -1 (middle of pq) to 1 (middle of qr)."""
    a, b = np.linalg.norm(p-q, axis=-1, keepdims=True), np.linalg.norm(r-q, axis=-1, keepdims=True)
    cut = np.minimum(broken, .46*np.minimum(a, b))
    u, v = (p-q)/np.maximum(a, 1.e-9), (r-q)/np.maximum(b, 1.e-9)
    out = np.where(t < 0., q+u*(-t)*.5*a, q+v*t*.5*b)
    s = np.where(t < 0., -t*.5*a/np.maximum(cut, 1.e-9), t*.5*b/np.maximum(cut, 1.e-9))
    w = np.where(t < 0., .5-.5*s, .5+.5*s)
    arc = (1.-w)**2*(q+u*cut)+2.*w*(1.-w)*q+w*w*(q+v*cut)
    return np.where(s < 1., arc, out)


def body(x, s):
    """Port half of the body. s: 0 middle of the belly, 1 its edge, 2 chine, 3 shoulder, 4 edge of the spine, 5 top."""
    x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
    k = pchip(BODY[:, 0], BODY[:, 1:], x)
    zero = np.zeros_like(x)
    knots = np.stack([np.stack(c, -1) for c in ((zero, k[..., 1]), (k[..., 0], k[..., 1]), (k[..., 2], k[..., 3]), (k[..., 4], k[..., 5]), (k[..., 6], k[..., 7]), (zero, k[..., 8]))], -2)
    at = np.clip(np.rint(s), 0, 5).astype(int)
    pick = lambda i: np.take_along_axis(knots, np.clip(i, 0, 5)[..., None, None].repeat(2, -1), -2)[..., 0, :]
    t = ((s-at)*2.)[..., None]
    over = smooth(x, -2.50, -.30)*(1.-smooth(x, 4.05, 4.55))
    # (The arch starts on the bare corner: where it takes over, the corner is not broken.)
    broken = (np.asarray(ROUND)[at]*np.where(at == 3, 1.-np.minimum(1., 5.*over), 1.))[..., None]
    q = pick(at)
    p, r = pick(at-1), pick(at+1)
    # (Beyond the middle the section is its own mirror image.)
    p = np.where((at == 0)[..., None], pick(np.ones_like(at))*(-1., 1.), p)
    r = np.where((at == 5)[..., None], pick(np.full_like(at, 4))*(-1., 1.), r)
    yz = _corner(p, q, r, broken, t)
    # Over the cockpit the upper part is an arch instead.
    a = np.clip((s-3.)/2., 0., 1.)*math.pi/2.
    top = pchip(ARCH[:, 0], ARCH[:, 1], x)
    arch = np.stack((k[..., 4]*np.cos(a)**.82, k[..., 5]+(top-k[..., 5])*np.sin(a)**.92), -1)
    w = (over*(s > 3.))[..., None]
    yz = yz*(1.-w)+arch*w
    return np.concatenate((x[..., None], yz), -1)


BODY_AT = Surface(body, (.12, .125), side=-1.)


def _across(x, s):
    """The same section running on over the middle: 5 to 10 is the starboard half, back to the belly."""
    x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
    return body(x, np.where(s > 5., 10.-s, s))*np.where(s > 5., -1., 1.)[..., None]**np.array((0., 1., 0.))


BACK_AT = Surface(_across, (.12, .125), side=-1.)

WING = np.array([
    # y     x_le    x_te    z_mid  thick
    (1.00, +3.52, -5.70, +0.205, 0.44),
    (1.60, +2.46, -5.50, +0.285, 0.40),
    (2.30, +1.24, -5.12, +0.420, 0.345),
    (3.10, -0.10, -4.58, +0.560, 0.285),
    (3.70, +0.26, -4.03, +0.505, 0.255),
    (4.65, +0.92, -3.17, +0.345, 0.215),
    (5.60, +1.56, -2.32, +0.190, 0.170),
    (6.50, +2.02, -1.60, +0.055, 0.125),
    (7.10, +1.62, -1.80, -0.035, 0.092),
    (7.55, +1.02, -2.10, -0.150, 0.060),
    (7.72, +0.52, -2.34, -0.260, 0.035)])


def _planform(y):
    # (Straight edges, a soft gull bend.)
    x = np.stack([np.interp(y, WING[:, 0], WING[:, k]) for k in (1, 2)], -1)
    return np.concatenate((x, pchip(WING[:, 0], WING[:, 3:], y)), -1)


def wing(upper):
    def at(f, y):
        f, y = np.broadcast_arrays(np.asarray(f, float), np.asarray(y, float))
        w = _planform(np.clip(y, WING[0, 0], WING[-1, 0]))
        g = np.clip(f, 0., 1.)
        high = np.where(g < .34, np.sin(np.pi/2.*(g/.34)**.80), 1.-.93*np.clip((g-.34)/.66, 0., 1.)**1.75)
        z = w[..., 2]+w[..., 3]*(.54*high if upper else -.46*high)
        return np.stack((w[..., 0]+(w[..., 1]-w[..., 0])*f, y, z), -1)
    return at


OVER, UNDER = Surface(wing(True), (.05, .15), side=-1.), Surface(wing(False), (.05, .15), side=1.)


def _fin(blade, out):
    """A canted blade. Chart: f from its front edge to its rear, u from root to tip. out: 1 its outer face, -1 its inner."""
    root, tip, z0, z1, front, rear, thick = blade
    lean = math.atan2(z1-z0, tip-root)

    def at(f, u):
        f, u = np.broadcast_arrays(np.asarray(f, float), np.asarray(u, float))
        lead, trail = np.interp(u, *zip(*front)), np.interp(u, *zip(*rear))
        g = np.clip(f, 0., 1.)
        high = np.where(g < .32, np.sin(np.pi/2.*(g/.32)**.8), 1.-.90*np.clip((g-.32)/.68, 0., 1.)**1.7)*np.interp(u, (0., .2, 1.), thick)*out
        return np.stack((lead+(trail-lead)*f, root+(tip-root)*u+high*math.sin(lean), z0+(z1-z0)*u-high*math.cos(lean)), -1)
    return at


def teeth(a, b, n, size, axis=0):
    """Points of a toothed edge from a to b in the chart. size: how far the teeth stand to its left, along the other axis."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    out = []
    for k in range(n):
        out += [a+(b-a)*k/n, a+(b-a)*(k+.5)/n+np.eye(2)[1-axis]*size]
    return out+[b]


def _belts(skin, surface, rows, paint, **kw):
    """Plates between lines: rows of ((a0, a1), (b0, b1), paint or None)."""
    for (a0, a1), (b0, b1), tone in rows:
        yield surface.panel(skin, [(a0, b0), (a1, b0), (a1, b1), (a0, b1)], tone or paint, **kw)


def hoop(skin, x, wide, paint, *, from_s=3., proud=.012, deep=.05):
    """A frame around the arch, across the ship: one half, to the middle."""
    s = np.linspace(from_s, 5., 25)
    b = BODY_AT
    rows = []
    for a, lift in ((x-wide, -deep), (x-wide, proud-.006), (x-wide+.006, proud), (x+wide-.006, proud), (x+wide, proud-.006), (x+wide, -deep)):
        p, n, _, _ = b.frame(np.stack((np.full_like(s, a), np.minimum(s, 4.9995)), 1))
        p = p+n*lift
        p[-1, 1] = 0.
        rows.append(p)
    rows = np.array(rows)
    mid = rows.mean(0)
    for a, c in zip(rows, np.roll(rows, -1, 0)):
        t = np.concatenate([np.stack((a[:-1], a[1:], c[1:]), 1), np.stack((a[:-1], c[1:], c[:-1]), 1)])
        skin.flat(paint, t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))


def patch(at, skin, centre, wide, high, paint, *, clip=.02, fast=0., **kw):
    """A cover of a size in metres (along the ship, across it) laid on a surface, its corners cut."""
    x, y = wide/2., high/2.
    flat = np.array([(-x+clip, -y), (x-clip, -y), (x, -y+clip), (x, y-clip), (x-clip, y), (-x+clip, y), (-x, y-clip), (-x, -y+clip)])
    m = at.metric(np.asarray(centre, float))
    if abs(m[0, 0]) < abs(m[1, 0]):
        flat = flat[:, ::-1]
    q = np.asarray(centre, float)+flat@np.linalg.inv(m).T
    out = at.panel(skin, q, paint, gap=kw.pop("gap", .0), **kw)
    if fast:
        at.screws(skin, q, pitch=fast, off=.020, lift=kw.get("lift", 0.))
    return out


def strip(at, skin, a, b, wide, paint, lift=.0015):
    """A thin inlay from a to b in the chart."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = at.metric((a+b)/2.)
    way = m@(b-a)
    off = np.linalg.inv(m)@(np.array((-way[1], way[0]))/np.linalg.norm(way)*wide/2.)
    at.panel(skin, [a-off, b-off, b+off, a+off], paint, gap=0., edge=.001, deep=.004, lift=lift)


def port(at, skin, centre, wide=.26, high=.13):
    """A manoeuvring thruster: a scorched throat with vanes in a raised collar."""
    patch(at, skin, centre, wide, high, "Carbon", clip=.026, lift=.014, edge=.012)
    patch(at, skin, centre, wide-.050, high-.050, "Seal", clip=.014, lift=.0145, edge=.001, deep=.001)
    m = np.linalg.inv(at.metric(np.asarray(centre, float)))
    turned = abs(m[0, 0]) < abs(m[0, 1])
    for k in (-1., 0., 1.):
        step = np.array((k*(wide-.05)/3.4, 0.))
        patch(at, skin, np.asarray(centre)+m@(step[::-1] if turned else step), .020, high-.056, "Scorched", clip=.004, lift=.026, edge=.006, deep=.0)


def _side(skin):
    """Port side and belly of the body, and the back. Large calm faces; detail where something is behind it."""
    at = BODY_AT
    hatch = HATCH
    # The dark skin under the plates. It leaves the cockpit and the service bay open.
    at.grid(skin, "Seal", np.linspace(-7.95, BODY[-1, 0], 160), np.linspace(0., 3., 25), .013)
    at.lining(skin, np.linspace(.20, 4.60, 34), np.linspace(0., 2.97, 22))
    for a0, a1, s0, s1 in ((-7.95, hatch[0], 3., 5.), (hatch[0], hatch[1], 3., hatch[2]), (hatch[0], hatch[1], hatch[3], 5.), (hatch[1], GLASS[0], 3., 5.), (GLASS[1], BODY[-1, 0], 3., 5.)):
        at.grid(skin, "Seal", np.linspace(a0, a1, max(3, int((a1-a0)/.11))), np.linspace(s0, s1, max(2, int((s1-s0)*8))), .013)

    def plate(a0, a1, s0, s1, tone, **kw):
        return at.panel(skin, [(a0, s0), (a1, s0), (a1, s1), (a0, s1)], tone, **kw)

    # --- nose: one moulding, a flush window, the glare deck.
    cap = 5.36
    radome(skin, cap)
    at.panel(skin, [(5.52, 4.18), (5.80, 4.22), (5.80, 5.), (5.52, 5.)], "Optic", gap=.0, edge=.003, lift=.002)
    # --- flank: one long face from the nose to the wing, a stepped sill above, an edge of armour along the chine.
    plate(2.05, cap, 2.24, 3., "Ash")
    plate(-.62, 2.05, 2.24, 3., "Ash")
    plate(-.62, cap, 2., 2.24, "Stone", lift=.010, edge=.008)
    strip(at, skin, (2.80, 2.275), (4.70, 2.275), .012, "Rose")
    port(at, skin, (4.98, 2.62), .24, .12)
    patch(at, skin, (3.55, 2.62), .46, .20, "Ash", fast=.13, lift=.009, edge=.005)
    for a0, a1 in ((-1.30, 1.60), (1.60, cap)):
        plate(a0, a1, 1., 2., "Graphite")
    for a0, a1 in ((-7.28, -4.50), (-4.50, -1.26), (-1.26, -.62)):
        plate(a0, a1, 2., 2.60, "Graphite")
    # --- shoulder: the heat exchanger runs along it, from the bay to the engines.
    plate(-1.26, -.62, 2.60, 3., "Ash")
    louvres(skin, at, (-6.42, -1.32), (2.63, 2.94), 58, "Slate", height=.022)
    plate(-6.46, -1.26, 2.95, hatch[2], "Ash", lift=.006)
    # --- engine cowls: chamfered blocks with a sunken field, as the nozzles have them.
    q = at.panel(skin, [(-7.26, 3.02), (hatch[0]-.02, hatch[2]+.02), (hatch[0]-.02, 4.06), (-7.26, 4.02)], "Ash", lift=.036, edge=.030)
    patch(at, skin, (-6.55, 3.52), .92, .36, "Graphite", clip=.05, lift=.040, edge=.004)
    patch(at, skin, (-5.42, 3.56), .70, .36, "Slate", clip=.05, lift=.040, edge=.004, fast=.13)
    plate(-7.28, -6.46, 2.62, 3., "Graphite")
    # --- back: the fairing behind the glass, the valley, its grille.
    # (A stepped frame carries the glass, then calm plates: a shoulder on each side and a crown between them.)
    plate(hatch[1], -.16, 3., 4.06, "Ash")
    plate(-7.28, -4.50, hatch[3], 4.42, "Ash")
    louvres(skin, at, (-6.62, -4.56), (4.46, 5.), 19, "Slate")
    plate(-7.28, -6.66, 4.42, 5., "Graphite")
    strip(at, skin, (-4.40, 4.20), (-2.10, 4.20), .012, "Rose")
    # --- belly.
    plate(-7.28, -3.70, 0., 1., "Graphite")
    plate(-7.28, -3.70, 1., 2., "Graphite")
    plate(-3.70, -1.30, 0., 1., "Graphite")
    plate(-1.30, 3.20, 0., 1., "Graphite")
    plate(4.30, cap, 0., 1., "Graphite")
    plate(3.20, 4.30, .72, 1., "Graphite")
    patch(at, skin, (.55, .45), .62, .34, "Slate", fast=.14, lift=.012, edge=.006)
    patch(at, skin, (-5.6, .45), .80, .42, "Slate", fast=.16, lift=.012, edge=.006)
    for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
        plate(-7.92, -7.28, s0, s1, "Scorched")


def _middle(skin):
    """Plates that lie across the ship in one piece. Added once, not mirrored."""
    for a0, a1, s0, tone, kw in ((4.24, 5.36, 3., "Graphite", {}), (-.16, GLASS[0]-.055, 3., "Graphite", {"lift": .030, "edge": .022}), (-.02, .28, 3.30, "Slate", {"lift": .034, "edge": .004}),
                                 (HATCH[1], -.16, 4.06, "Slate", {"lift": .012, "edge": .010}), (HATCH[0], HATCH[1], HATCH[3], "Ash", {})):
        BACK_AT.panel(skin, [(a0, s0), (a1, s0), (a1, 10.-s0), (a0, 10.-s0)], tone, **kw)
    _bay(skin)


def _bay(skin):
    """The lining of the open service bay to port: end walls, inner wall, floor."""
    a0, a1, s0, s1 = HATCH
    low, inner, s = .26, .46, np.linspace(s0, s1, 14)
    for x, way in ((a0+.012, X), (a1-.012, -X)):
        p = body(np.full_like(s, x), s)*(0., 1., 1.)+X*x
        ring = np.concatenate((p, [(x, inner, p[-1, 2]), (x, inner, low), (x, p[0, 1], low)]))
        mid = np.tile(ring.mean(0), (len(ring), 1))
        skin.flat("Dark", np.stack((ring, np.roll(ring, -1, 0), mid), 1), np.tile(way, (len(ring), 1)))
    y1, z1 = 1.50, 1.16
    skin.flat("Dark", [((a0, inner, low), (a1, inner, low), (a1, inner, z1)), ((a0, inner, low), (a1, inner, z1), (a0, inner, z1))], np.tile(Y, (2, 1)))
    skin.flat("Dark", [((a0, inner, low), (a1, inner, low), (a1, y1, low)), ((a0, inner, low), (a1, y1, low), (a0, y1, low))], np.tile(Z, (2, 1)))
    outer = body(np.array((a0, a1)), np.full(2, s0))
    skin.flat("Dark", [((a0, y1, low), (a1, y1, low), outer[1]), ((a0, y1, low), outer[1], outer[0])], np.tile(-Y, (2, 1)))


def louvres(skin, at, along, across, n, paint="Graphite", lean=.55, height=.030):
    """Slats across the flow in a shallow well."""
    a0, a1 = along
    s = np.linspace(across[0], across[1], 9)
    for k in range(n):
        a = a0+(a1-a0)*(k+.12)/n
        b = a+(a1-a0)/n*.62
        front, n0, _, _ = at.frame(np.stack((np.full_like(s, b), np.minimum(s, 4.9995)), 1))
        back, n1, _, _ = at.frame(np.stack((np.full_like(s, a), np.minimum(s, 4.9995)), 1))
        rows = np.array([front-n0*height, front-n0*(height-.006), back+n1*.003, back-n1*.004])
        rows[:, np.abs(s-5.) < 1.e-9, 1] = 0.
        mid = rows.mean(0)
        for p, q in zip(rows, np.roll(rows, -1, 0)):
            t = np.concatenate([np.stack((p[:-1], p[1:], q[1:]), 1), np.stack((p[:-1], q[1:], q[:-1]), 1)])
            skin.flat(paint, t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))


def radome(skin, cap):
    """The nose itself, one moulding without a seam: a sensor window for the radar has no plates on it."""
    x = cap+.009+(BODY[-1, 0]-.0005-cap-.009)*np.sin(np.linspace(0., math.pi/2., 46))
    s = np.unique(np.concatenate([np.linspace(k, k+1., 13) for k in range(5)]))
    s[-1] = 4.9999
    BODY_AT.grid(skin, "Graphite", x, s)
    p, n, _, _ = BODY_AT.frame(np.stack((np.full_like(s, x[0]), s), 1))
    low = p-n*.014
    skin.flat("Graphite", np.concatenate([np.stack((p[:-1], p[1:], low[1:]), 1), np.stack((p[:-1], low[1:], low[:-1]), 1)]), np.tile(-X, (2*len(s)-2, 1)))


def _wings(skin):
    # f from front to rear, y from the body outwards. The body takes the first metre and a half of it.
    # Inside the bend one tone, outside it a darker one: two pieces that fold against each other.
    rear = .70
    chord = lambda y: float(np.subtract(*_planform(np.array(y))[:2]))
    lead = lambda y: .15/chord(y)
    for at, over in ((OVER, True), (UNDER, False)):
        at.grid(skin, "Seal", np.linspace(0., 1., 40)**1.35, np.linspace(1.0, 7.72, 60), .011)
        for y0, y1, tone in ((1.04, 3.10, "Ash" if over else "Graphite"), (3.10, 6.50, "Slate" if over else "Graphite"), (6.50, 7.12, "Slate")):
            ys = np.linspace(y0, y1, 9)
            tail = .9985 if y0 == 6.50 else rear
            at.panel(skin, [*[(lead(y), y) for y in ys], (tail, y1), (tail, y0)][::1], tone, lift=.004)
        # A dark inlay along the spar, a cover over the valves at the root, the actuators of the flaps.
        strip(at, skin, (.40, 1.75), (.40, 3.02), .030, "Carbon", .0056)
        strip(at, skin, (.40, 3.20), (.44, 6.40), .030, "Carbon", .0056)
        a, b, c, d = .47, .60, 2.36, 2.88
        # (One shallow point fore and aft. With three teeth on edges that run aslant it looked torn.)
        at.panel(skin, [(a, c), (b, c), (b+.030, (c+d)/2.), (b, d), (a, d), (a+.030, (c+d)/2.)], "Slate", lift=.010, edge=.008)
        at.screws(skin, [(a+.032, c), (b, c), (b, d), (a+.032, d)], pitch=.16, off=.034, lift=.010)
        for y in (2.10, 3.75, 4.75):
            patch(at, skin, (rear-.004, y), .62, .13, "Carbon", clip=.04, lift=.030, edge=.020)
        if over:
            patch(at, skin, (.55, 5.6), .52, .30, "Graphite", clip=.04, lift=.018, edge=.008, fast=.16)
        # Flaps, each with a slot in front and a thin hard trailing edge.
        for y0, y1 in ((1.72, 3.06), (3.16, 5.02), (5.08, 6.44)):
            m = lambda y: 1.-.045/chord(y)
            at.panel(skin, [(rear+.004, y0), (m(y0), y0), (m(y1), y1), (rear+.004, y1)], "Graphite", gap=.013)
            at.panel(skin, [(m(y0), y0), (.9985, y0), (.9985, y1), (m(y1), y1)], "Carbon", gap=.003, edge=.002)
        at.panel(skin, [(lead(7.12), 7.12), (.9985, 7.12), (.9985, 7.70), (.15, 7.70)], "Graphite", edge=.003)
        port(at, skin, (.50, 6.86), .24, .12)
        strip(at, skin, (.24, 7.115), (.97, 7.115), .016, "Wine", .0056)
    y = np.linspace(1., 7.72, 80)
    a, b = OVER.at(np.ones_like(y), y), UNDER.at(np.ones_like(y), y)
    t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
    skin.flat("Carbon", t, np.tile(-X, (len(t), 1)))
    f = np.linspace(0., 1., 40)
    a, b = OVER.at(f, np.full_like(f, 7.72)), UNDER.at(f, np.full_like(f, 7.72))
    t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
    skin.flat("Wine", t, np.tile(Y, (len(t), 1)))
    _armour(skin)


def _lips(skin, lead, backs, up, th, glow=None):
    """A front edge that shows how thick the plating is: two lips with a dark channel between them, lit over a stretch of it."""
    for back, side in zip(backs, (1., -1.)):
        n = up*side
        # Around the lip: where it meets the skin, its shoulder, the bevel, the front face, back into the channel.
        rows = [back+n*.001, lead-X*.020+n*.050*th, lead+X*.030+n*.040*th, lead+X*.036+n*.017*th, lead-X*.045+n*.013*th]
        for (a, b), way, tone in zip(zip(rows[:-1], rows[1:]), (n+X*.1, n+X*.35, X+n*.1, -n), ("Stone", "Stone", "Worn", "Seal")):
            t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
            skin.flat(tone, t, np.tile(way, (len(t), 1)))
        for k, way in ((0, lead[0]-lead[1]), (-1, lead[-1]-lead[-2])):
            p = np.array([q[k] for q in rows])
            i = np.arange(1, len(p)-1)
            skin.flat("Stone", np.stack((np.repeat(p[:1], len(i), 0), p[i], p[i+1]), 1), np.tile(way, (len(i), 1)))
    a, b = lead-X*.040+up*.015*th, lead-X*.040-up*.015*th
    for k in range(len(lead)-1):
        tone = "Rose" if glow and glow[0] <= k < glow[1] else "Seal"
        skin.flat(tone, [(a[k], a[k+1], b[k+1]), (a[k], b[k+1], b[k])], np.tile(X, (2, 1)))


def _armour(skin):
    y = np.unique(np.concatenate((np.linspace(1.30, 7.10, 60), WING[1:-2, 0])))
    w = _planform(y)
    f = np.minimum(.17/(w[:, 0]-w[:, 1]), .3)
    _lips(skin, np.column_stack((w[:, 0], y, w[:, 2])), (OVER.at(f, y), UNDER.at(f, y)), Z, np.interp(y, (1.3, 3.1, 6.5, 7.1), (1., .92, .66, .50))[:, None],
          (np.searchsorted(y, 3.25), np.searchsorted(y, 4.55)))


# root y, tip y, root z, tip z, front edge and rear edge (share of the height, x), half thickness at root, collar and tip.
BLADE = (1.30, 2.12, .66, 1.98, ((0., -4.62), (.16, -5.42), (.74, -6.70), (1., -7.62)), ((0., -8.02), (.74, -8.52), (1., -8.60)), (.170, .110, .040))
KEEL = (1.50, 1.86, -.14, -.46, ((0., -6.30), (1., -7.10)), ((0., -7.94), (1., -8.10)), (.060, .050, .028))


def _fins(skin):
    """Short canted blades that grow out of the engine cowls, cut at the tip like the wings; dark keels under the stern."""
    for blade, upper in ((BLADE, True), (KEEL, False)):
        root, tip, z0, z1, front, rear, _ = blade
        faces = []
        side = np.array((0., math.sin(math.atan2(z1-z0, tip-root)), -math.cos(math.atan2(z1-z0, tip-root))))
        chord = lambda u: float(np.interp(u, *zip(*front))-np.interp(u, *zip(*rear)))
        for out in (1., -1.):
            at = Surface(_fin(blade, out), (.06, .10), side=1.)
            p, n, _, _ = at.frame([(.4, .5)])
            at.side = 1. if n[0]@side*out > 0. else -1.
            faces.append(at)
            at.grid(skin, "Seal", np.linspace(0., 1., 30)**1.35, np.linspace(0., 1., 25), .009)
            if not upper:
                at.panel(skin, [(.002, 0.), (.998, 0.), (.998, .985), (.002, .985)], "Carbon")
                continue
            lead, tail = lambda u: .15/chord(u), lambda u: 1.-.06/chord(u)
            row = lambda a, b, g: [(g(u), u) for u in np.unique(np.clip([a, *[q[0] for q in front if a < q[0] < b], b], 0., 1.))]
            at.panel(skin, [*row(0., .20, lead), (tail(.20), .20), (tail(0.), 0.)], "Graphite", lift=.012, edge=.009)
            at.panel(skin, [*row(.20, .985, lead), *row(.20, .985, tail)[::-1]], "Slate", lift=.004)
            at.panel(skin, [*row(0., .985, tail), (.9985, .985), (.9985, 0.)], "Carbon", gap=.004, edge=.002)
            strip(at, skin, (.40, .955), (.97, .955), .012, "Wine", .0056)
        f = np.linspace(0., 1., 30)
        a, b = (k.at(f, np.ones_like(f)) for k in faces)
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat("Carbon", t, np.tile(Z*(1. if upper else -1.), (len(t), 1)))
        u = np.unique(np.concatenate((np.linspace(0., 1., 24), [q[0] for q in (*front, *rear)])))
        a, b = (k.at(np.ones_like(u), u) for k in faces)
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat("Carbon", t, np.tile(-X, (len(t), 1)))
        if upper:
            u = np.unique(np.concatenate((np.linspace(.04, .99, 30), [q[0] for q in front[1:-1]])))
            f = np.array([min(.17/chord(k), .3) for k in u])
            lead = np.column_stack((np.interp(u, *zip(*front)), root+(tip-root)*u, z0+(z1-z0)*u))
            _lips(skin, lead, [k.at(f, u) for k in faces], side, np.interp(u, (0., .2, 1.), (1.1, .9, .55))[:, None])


def _tube(skin, rows, paint, inward=False, cap=()):
    """Skin over matched rings (n, k, 3)."""
    rows = np.asarray(rows, float)
    mid = rows.mean(1)
    for (a, b), (c, d) in zip(zip(rows[:-1], rows[1:]), zip(mid[:-1], mid[1:])):
        a2, b2 = np.roll(a, -1, 0), np.roll(b, -1, 0)
        t = np.concatenate([np.stack((a, a2, b2), 1), np.stack((a, b2, b), 1)])
        away = t.mean(1)-(c+d)/2.
        skin.flat(paint, t, -away if inward else away)
    for k in cap:
        ring, way = rows[k], rows[k].mean(0)-rows[0 if k else -1].mean(0)
        i = np.arange(1, len(ring)-1)
        skin.flat(paint, np.stack((np.repeat(ring[:1], len(i), 0), ring[i], ring[i+1]), 1), np.tile(way, (len(i), 1)))


def _intake(skin):
    """A raked mouth under the strake on each side, standing off the body so that slow air passes between."""
    def ring(x, grow, back=0.):
        # inner lower, outer lower, outer upper, inner upper. The mouth is raked: its upper lip stands ahead.
        y0, y1, z0, z1 = np.interp(x, (-3.0, .0, 2.2), (1.12, 1.20, 1.14)), np.interp(x, (-3.0, .0, 2.2), (1.66, 1.90, 1.84)), np.interp(x, (-3.0, .0, 2.2), (-.20, -.33, -.31)), .14
        p = np.array([(y0+.03, z0+.05), (y0+.08, z0), (y1-.16, z0+.02), (y1-.05, z0+.14), (y1+.06, z1-.05), (y1+.02, z1), (y0+.05, z1), (y0, z1-.05)])
        c = p.mean(0)
        p = c+(p-c)*(1.+grow/np.linalg.norm(p-c, axis=1)[:, None])
        rake = (p[:, 1]-z0)/(z1-z0)*.62-.10*(p[:, 0]-y0)/(y1-y0)
        return np.column_stack((np.full(8, x)+rake*back, p))
    lip = 1.72
    _tube(skin, [ring(-3.0, -.10), ring(-1.2, 0.), ring(.6, 0.)], "Graphite")
    _tube(skin, [ring(.612, 0.), ring(lip-.13, 0., 1.)], "Ash")
    _tube(skin, [ring(lip-.12, 0., 1.), ring(lip-.012, -.002, 1.), ring(lip, -.012, 1.), ring(lip-.004, -.024, 1.)], "Stone")
    _tube(skin, [ring(lip-.004, -.024, 1.), ring(lip-.10, -.034, 1.), ring(.9, -.05), ring(-.2, -.06)], "Seal", inward=True)
    fan = ring(.15, -.055)
    i = np.arange(1, 7)
    skin.flat("Carbon", np.stack((np.repeat(fan[:1], 6, 0), fan[i], fan[i+1]), 1), np.tile(X, (6, 1)))
    # Upright vanes in the mouth.
    for y in np.linspace(1.30, 1.76, 5):
        skin_box(skin, (.62, y, -.09), (.34, .014, .40), "Graphite")


def skin_box(skin, centre, size, paint, basis=np.eye(3), cut=.0):
    c, h = np.asarray(centre, float), np.asarray(size, float)/2.
    for k in range(3):
        a, b = (k+1) % 3, (k+2) % 3
        for s in (-1., 1.):
            q = [c+basis[k]*s*h[k]+basis[a]*u*h[a]+basis[b]*v*h[b] for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            skin.flat(paint, [(q[0], q[1], q[2]), (q[0], q[2], q[3])], np.tile(basis[k]*s, (2, 1)))


def _gun_pod(skin):
    """The bend of the wing carries the gun: a slim fairing under it that the barrel looks out of."""
    rows = []
    for x, w, up, down in ((.16, .20, .12, .16), (.10, .235, .13, .195), (-.9, .27, .14, .22), (-2.3, .22, .13, .17), (-3.4, .07, .06, .05)):
        a = np.linspace(0., 2.*math.pi, 16, endpoint=False)+math.pi/16.
        c, s = np.cos(a), np.sin(a)
        rows.append(np.column_stack((np.full(16, x), 3.14+w*np.sign(c)*np.abs(c)**.62, .46+np.where(s > 0., up, down)*np.sign(s)*np.abs(s)**.62)))
    _tube(skin, rows[:2], "Carbon")
    _tube(skin, rows[1:], "Graphite", cap=(-1,))
    mouth = rows[0].mean(0)+(rows[0]-rows[0].mean(0))*.80-X*.10
    _tube(skin, [rows[0], rows[0].mean(0)+(rows[0]-rows[0].mean(0))*.84, mouth], "Seal", inward=True)
    i = np.arange(1, 15)
    skin.flat("Seal", np.stack((np.repeat(mouth[:1], 14, 0), mouth[i], mouth[i+1]), 1), np.tile(X, (14, 1)))


def _round(centre, radius, x, n=16):
    a = np.arange(n)*2.*math.pi/n
    return np.column_stack((np.full(n, x), centre[0]+radius*np.cos(a), centre[1]+radius*np.sin(a)))


def _chin_guns(skin):
    """One of the two guns of the nose: a trough in a low shroud under the wedge. Only the muzzle shows, a hand inside."""
    y0 = GUN[1]
    def ring(x, w, top, low):
        a = np.linspace(0., 2.*math.pi, 20, endpoint=False)+math.pi/20.
        c, s = np.cos(a), np.sin(a)
        return np.column_stack((np.full(20, x)+(.05*s if x > 5.8 else 0.), y0+w*np.sign(c)*np.abs(c)**.6, (top+low)/2.+(top-low)/2.*np.sign(s)*np.abs(s)**.6))
    under = lambda x: float(pchip(BODY[:, 0], BODY[:, 2:3], np.array([x]))[0, 0])
    rows = [ring(x, w, under(x)+.06, under(x)-d) for x, w, d in ((4.42, .05, -.02), (4.75, .105, .030), (5.20, .115, .050), (5.60, .112, .055), (5.86, .100, .045))]
    _tube(skin, rows, "Graphite")
    lip = rows[-1]
    mid = lip.mean(0)
    into = [lip, mid+(lip-mid)*(1., .86, .78)+X*.004, mid+(lip-mid)*(1., .80, .70)-X*.20]
    _tube(skin, into[:2], "Worn", inward=False)
    _tube(skin, into[1:], "Seal", inward=True)
    i = np.arange(1, 19)
    skin.flat("Seal", np.stack((np.repeat(into[-1][:1], 18, 0), into[-1][i], into[-1][i+1]), 1), np.tile(X, (18, 1)))
    c = (y0, mid[2])
    _tube(skin, [_round(c, .027, 5.62), _round(c, .027, 5.80), _round(c, .024, 5.806)], "Gun")
    _tube(skin, [_round(c, .024, 5.806), _round(c, .015, 5.806), _round(c, .014, 5.72)], "Seal", inward=True)
    for x in (4.90, 5.02, 5.14):
        skin_box(skin, (x, y0, under(x)-.040), (.045, .13, .018), "Seal")


def _lights(skin):
    """Position lights at the tips, thin strips for flying in company."""
    y = np.linspace(7.16, 7.50, 6)
    p = OVER.at(np.full_like(y, .012), y)
    for a, b in zip(p[:-1], p[1:]):
        skin.flat("Port", [(a+Z*.012, b+Z*.012, b-Z*.012+X*.004), (a+Z*.012, b-Z*.012+X*.004, a-Z*.012+X*.004)], np.tile(X, (2, 1)))


def hatch(skin=None):
    """The lid of the port service bay, shut: a plate of the body with a toothed front and rear edge, and its frame inside."""
    skin = skin or Skin()
    a0, a1, s0, s1 = HATCH
    at = BODY_AT
    q = at.panel(skin, [(a0, s0), (a1, s0), (a1, s1), (a0, s1)], "Ash", deep=.034, lift=.004, rim="Worn")
    at.screws(skin, q, pitch=.16)
    at.grid(skin, "Graphite", np.linspace(a0+.03, a1-.03, 20), np.linspace(s0+.03, s1-.03, 6), .034)
    inner = Surface(at.at, at.step, -at.side)
    inner.grid(skin, "Graphite", np.linspace(a0+.03, a1-.03, 20), np.linspace(s0+.03, s1-.03, 6), -.036)
    for a in np.linspace(a0+.28, a1-.28, 5):
        p, n, _, _ = at.frame([(a, s0+.08), (a, s1-.08)])
        way = p[1]-p[0]
        skin_box(skin, p.mean(0)-n.mean(0)*.050, (.05, np.linalg.norm(way), .028), "Ash", np.array([X, way/np.linalg.norm(way), np.cross(X, way/np.linalg.norm(way))]))
    return skin


def canopy_frame():
    """What moves with the glass: two hoops and the sills."""
    skin = Skin()
    hoop(skin, GLASS[0]+.030, .030, "Graphite")
    hoop(skin, GLASS[1]-.028, .028, "Graphite")
    x = np.linspace(GLASS[0], GLASS[1], 40)
    p, n, _, _ = BODY_AT.frame(np.stack((x, np.full_like(x, 3.012)), 1))
    up, out = Z, Y
    rows = np.array([p+out*.012-up*.018, p+out*.012+up*.030, p-out*.004+up*.036, p-out*.034+up*.030, p-out*.034-up*.018])
    mid = rows.mean(0)
    for a, b in zip(rows, np.roll(rows, -1, 0)):
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat("Graphite", t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))
    return skin.add(skin.mirrored())


def canopy_glass():
    """One blown piece, thick enough for the light to turn in its edge."""
    skin = Skin()
    a, s = np.linspace(GLASS[0]+.03, GLASS[1]-.028, 72), 3.+np.linspace(.012, 1.9998, 34)
    BODY_AT.grid(skin, "Shell", a, s, 0.)
    Surface(body, (.1, .1), 1.).grid(skin, "Glass", a, s, -.012)
    # The halves meet on the centreline, with one normal between them: no line down the middle of the view.
    for tone in ("Shell", "Glass"):
        p, n = (np.concatenate(k[tone]) for k in (skin.p, skin.n))
        middle = np.abs(p[..., 1]) < .004
        p[middle, 1] = n[middle, 1] = 0.
        skin.p[tone], skin.n[tone] = [p], [n/np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1.e-9)]
    return skin.add(skin.mirrored())


def outside():
    skin = Skin()
    _side(skin)
    _wings(skin)
    _fins(skin)
    _intake(skin)
    _gun_pod(skin)
    _chin_guns(skin)
    _lights(skin)
    other = skin.mirrored()
    if "Port" in other.p:
        other.p["Stbd"], other.n["Stbd"] = other.p.pop("Port"), other.n.pop("Port")
    # (To starboard the lid of the bay is a fixed cover.)
    lid = Skin()
    a0, a1, s0, s1 = HATCH
    q = BODY_AT.panel(lid, [(a0, s0), (a1, s0), (a1, s1), (a0, s1)], "Ash", lift=.004)
    BODY_AT.screws(lid, q, pitch=.16)
    BODY_AT.grid(lid, "Seal", np.linspace(a0, a1, 28), np.linspace(s0, s1, 9), .013)
    whole = Skin()
    _middle(whole)
    return skin.add(other).add(lid.mirrored()).add(whole)


def pistons():
    """The two struts that hold the lid up: {name: (foot on the hull, head on the open lid)}, port side."""
    a, hinge, out = math.radians(OPEN), np.array(HINGE), {}
    turn = np.array([(1., 0., 0.), (0., math.cos(a), -math.sin(a)), (0., math.sin(a), math.cos(a))])
    for name, x in (("aft", -4.28), ("fwd", -1.48)):
        p, n, _, _ = BODY_AT.frame([(x, 3.62)])
        out[name] = np.array((x, 1.26, .44)), ((p[0]-n[0]*.055-hinge)@turn.T+hinge)*(0., 1., 1.)+X*x
    return out


def piston(length):
    """One strut along +X from its foot, open: a cylinder, a bright rod, an eye at each end."""
    skin = Skin()
    ring = lambda x, r: _round((0., 0.), r, x, 14)
    _tube(skin, [ring(0., .012), ring(.004, .026), ring(length*.54, .026), ring(length*.54+.006, .020)], "Carbon", cap=(0, -1))
    _tube(skin, [ring(length*.54, .013), ring(length-.02, .013)], "Steel")
    _tube(skin, [ring(length-.035, .020), ring(length, .020)], "Graphite", cap=(0, -1))
    for x in (.05, length*.50):
        _tube(skin, [ring(x, .026), ring(x+.003, .031), ring(x+.020, .031), ring(x+.023, .026)], "Steel")
    return skin
