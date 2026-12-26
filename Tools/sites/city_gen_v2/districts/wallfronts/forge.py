"""Rolled sections, bevelled plates and pipework for reliefs on a standing wall.

Draw in an elevation. X runs along the wall, Y is up from the foot of the
course and Z points into the street. Backs that bear on the masonry are never
emitted, so a deep seat costs nothing. The walking capsule passes below HEAD:
nothing there may stand further out than HEEL. Hoods, ducts and planting use
the deeper reach above it.
"""
from __future__ import annotations

from math import cos, hypot, sin, tau

from ...waterfront_mesh import rect
from ..crowns.saddle import _slot
from . import anchors

INK = _slot("MI_PBR_DarkRecess")
IRON = _slot("MI_PBR_CastIronDark")
SPAR = _slot("MI_PBR_SCInt_StructuralRib")
SLATE = _slot("MI_PBR_SCHull_TitaniumSlate")
BLUE = _slot("MI_PBR_SCHull_PolarisBlue")
CHALK = _slot("MI_PBR_SCHull_AurelianChalk")
ALLOY = _slot("MI_PBR_BrushedTitanium")
PANEL = _slot("MI_PBR_AerospacePanel")
RUST = _slot("MI_PBR_CorrugatedRust")
PAINT = _slot("MI_PBR_PaintedSteel")
TEAL = _slot("MI_PBR_AccentTeal")
AMBER = _slot("MI_PBR_IndustrialAmber")
BRONZE = _slot("MI_PBR_AnodizedBronze")
COPPER = _slot("MI_PBR_CopperBrass")
TEAK = _slot("MI_PBR_TeakMarine")
LEAF = _slot("MI_PBR_FoliageGreen")
LINEN = _slot("MI_PBR_LinenCream")
CRIMSON = _slot("MI_PBR_VelvetCrimson")
NAVY = _slot("MI_PBR_VelvetNavy")
STONE = _slot("MI_PBR_LimestoneClad")
CONCRETE = _slot("MI_PBR_StainedConcrete")
GLAZE = _slot("MI_PBR_CeramicBathTile")
SLIP = _slot("MI_PBR_CeramicSlateTile")
HONEY = _slot("MI_Emissive_WarmLantern")
ICE = _slot("MI_Emissive_Cyan")

HEEL = anchors.HEEL
SEAT = -.016            # Hidden bearing plane, behind the finished wall.
FOOT = .30              # Top of the plinth.
STRING = 2.72           # Underside of the string course in every family.
BELT = .18


def _signed(ring):
    return sum(a*d-b*c for (a, b), (c, d) in zip(ring, (*ring[1:], ring[0])))


def _prism(p, ring, points, low, high, coat, ends):
    n = len(ring)
    a, b = [points(q, low) for q in ring], [points(q, high) for q in ring]
    for i in range(n):
        j = (i+1) % n
        # Backs of a moulding that lie inside the wall are never visible.
        if ring[i][1] <= 0. and ring[j][1] <= 0.:
            continue
        p.face((a[i], a[j], b[j], b[i]), coat)
    if ends:
        p.face(a[::-1], coat)
        p.face(b, coat)


def course(p, profile, x0, x1, coat, ends=True):
    """Extrude a convex (Y, Z) section along the wall."""
    ring = list(profile)
    if _signed(ring) < 0.:
        ring.reverse()
    _prism(p, ring, lambda q, x: (x, q[0], q[1]), x0, x1, coat, ends)


def post(p, profile, y0, y1, coat, ends=True):
    """Extrude a convex (X, Z) section up the wall."""
    ring = list(profile)
    if _signed(ring) > 0.:
        ring.reverse()
    _prism(p, ring, lambda q, y: (q[0], y, q[1]), y0, y1, coat, ends)


def block(p, x, y, w, h, z0, z1, coat, *, cut=0., edge=.007, front=None):
    """Bevelled plate with an open back. The front may take a second finish."""
    edge = min(edge, .3*min(w, h), .8*(z1-z0))
    rings = [rect(x, y, z, w-2.*d, h-2.*d, max(0., cut-.4*d)) for z, d in (
        (z0, 0.), (z1-edge, 0.), (z1, edge))]
    for a, b in zip(rings, rings[1:]):
        p.band(a, b, coat)
    p.face(rings[-1], coat if front is None else front)


def frame(p, x, y, w, h, t, z0, z1, coat, *, cut=.02, edge=.007, splay=.012):
    """Pressed surround, with a splayed inner return down to the panel."""
    def ring(d, z):
        return rect(x, y, z, w-2.*d, h-2.*d, max(.004, cut-.4*d) if cut else 0.)
    rows = [ring(0., z0), ring(0., z1-edge), ring(edge, z1), ring(t-edge, z1), ring(t+splay, z0)]
    for a, b in zip(rows, rows[1:]):
        p.band(a, b, coat)


def back(p, x, y, w, h, z, coat, cut=.02):
    p.face(rect(x, y, z, w, h, cut), coat)


def bolt(p, x, y, z, r, coat, n=6):
    ring = [(x+r*cos(tau*i/n), y+r*sin(tau*i/n)) for i in range(n)]
    a, b = [(u, v, z-.002) for u, v in ring], [(u, v, z+.55*r) for u, v in ring]
    p.band(a, b, coat)
    p.face(b, coat)


def disc(p, x, y, r, z0, z1, coat, n=20, edge=.006, front=None):
    steps = ((z0, 0.), (z1-edge, 0.), (z1, edge)) if edge else ((z0, 0.), (z1, 0.))
    rows = [[(x+(r-d)*cos(tau*i/n), y+(r-d)*sin(tau*i/n), z) for i in range(n)] for z, d in steps]
    for a, b in zip(rows, rows[1:]):
        p.band(a, b, coat)
    p.face(rows[-1], coat if front is None else front)


def hoop(p, x, y, r, t, z0, z1, coat, n=24, edge=.005):
    """Annulus from r inwards by t, without a hidden back."""
    def ring(q, z):
        return [(x+q*cos(tau*i/n), y+q*sin(tau*i/n), z) for i in range(n)]
    rows = [ring(r, z0), ring(r, z1), ring(r-t, z1), ring(r-t, z0)] if not edge else [
        ring(r, z0), ring(r, z1-edge), ring(r-edge, z1), ring(r-t+edge, z1), ring(r-t, z1-edge), ring(r-t, z0)]
    for a, b in zip(rows, rows[1:]):
        p.band(a, b, coat)


def bends(points, r=.09, n=4):
    """Give a polyline swept elbows."""
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        u, v = ([s-t for s, t in zip(q, b)] for q in (a, c))
        lu, lv = hypot(*u), hypot(*v)
        d = min(r, .48*lu, .48*lv)
        s = [b[i]+u[i]*d/lu for i in range(3)]
        e = [b[i]+v[i]*d/lv for i in range(3)]
        for j in range(n+1):
            t = j/n
            out.append(tuple((1.-t)**2*s[i]+2.*t*(1.-t)*b[i]+t*t*e[i] for i in range(3)))
    out.append(points[-1])
    return out


def pipe(p, points, d, coat, *, r=.09, n=10, k=4):
    p.cable(bends(points, r, k), d, coat, n=n)


def shallow(p, k):
    """The same part with less reach from the wall. Widths and heights are kept."""
    return type(p)(p.mesh, lambda x, y, z: p.pt(x, y, z*k), p.flip, p.lights)


def saddle(p, x, y, w, coat, z1, h=.05):
    """A strap across one or more pipes, folded down onto the wall."""
    course(p, ((y-h*.5, -.01), (y+h*.5, -.01), (y+h*.5, z1-.008), (y+h*.3, z1),
               (y-h*.3, z1), (y-h*.5, z1-.008)), x-w*.5, x+w*.5, coat)
    for s in (-1., 1.):
        u = x+s*(w*.5+.022)
        course(p, ((y-h*.5, -.01), (y-h*.5, .013), (y+h*.5, .013), (y+h*.5, -.01)), u-.025, u+.025, coat)
        bolt(p, u+s*.004, y, .013, .012, coat)


def plinth(p, w, coat, cap):
    """Cast toe with a sloping weathering and a replaceable rubbing strip."""
    a, b = -.5*w, .5*w
    course(p, ((0., SEAT), (0., .104), (.022, .126), (.205, .126), (FOOT-.02, .092), (FOOT, .07), (FOOT, SEAT)),
           a, b, coat)
    course(p, ((.098, .12), (.104, HEEL-.001), (.132, HEEL-.001), (.138, .12)), a+.05, b-.05, cap)


def belt(p, w, coat, line, *, reach=.205, y=STRING):
    """String course with a cyma nosing, a drip and a fine metal line below."""
    a, b = -.5*w, .5*w
    course(p, ((y+.012, SEAT), (y+.012, reach-.075), (y+.04, reach-.03), (y+.072, reach), (y+BELT-.052, reach),
               (y+BELT-.008, .05), (y+BELT, SEAT)), a, b, coat)
    course(p, ((y-.03, SEAT), (y-.03, .066), (y-.022, .074), (y+.006, .074), (y+.013, SEAT)), a+.012, b-.012, line)


def hood(p, w, y, coat, trim, lamp, *, reach=.46, drop=.17):
    """Folded rain hood on gussets, with a lamp channel under its throat."""
    a, b = -.5*w, .5*w
    course(p, ((y, .01), (y+.028, .01), (y-drop+.05, reach), (y-drop+.012, reach-.004)), a+.004, b-.004, coat)
    course(p, ((y-drop-.024, reach-.012), (y-drop-.024, reach+.012), (y-drop+.056, reach+.012),
               (y-drop+.056, reach-.012)), a, b, trim)
    course(p, ((y-.005, SEAT), (y+.052, SEAT), (y+.052, .026), (y-.005, .044)), a, b, trim)
    n = max(2, round(w/1.05)+1)
    for i in range(n):
        x = a+.05+(w-.1)*i/(n-1)
        course(p, ((y-.006, SEAT), (y-drop-.006, reach-.03), (y-drop-.05, reach-.075), (y-.31, .012), (y-.31, SEAT)),
               x-.011, x+.011, trim)
    course(p, ((y-.072, .06), (y-.045, .06), (y-.058, .125), (y-.085, .125)), a+.16, b-.16, lamp)


def louvres(p, x, y, w, h, count, coat, *, z0=.018, z1=.098, bent=None, shade=None):
    """Tilted blades. One may be knocked out of line at its free end."""
    pitch = h/count
    for i in range(count):
        v = y+h*.5-(i+.5)*pitch
        def section(t, k):
            # Lower lip leads. A dent drops and flattens the blade.
            d = 0. if bent is None or bent[0] != i else bent[1]*k*k
            top, low = v+pitch*.44-d, v-pitch*.47-d*1.25
            return [(t, top, z0), (t, top+.010, z0+.008), (t, low+.012, z1-d*.35), (t, low, z1-.012-d*.35)]
        k = 5 if bent is not None and bent[0] == i else 1
        rows = [section(x-w*.5+w*j/k, j/k) for j in range(k+1)]
        for a, b in zip(rows, rows[1:]):
            p.face((a[1], a[2], b[2], b[1]), coat)
            p.face((a[2], a[3], b[3], b[2]), coat)
            p.face((a[3], a[0], b[0], b[3]), coat if shade is None else shade)
        p.face(rows[0], coat)
        p.face(rows[-1][::-1], coat)
