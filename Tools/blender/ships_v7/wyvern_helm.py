"""Tessel Yards flight deck. Model in hull metres, X nose, Y port, Z roof."""
from __future__ import annotations

import math
import numpy as np

if __package__:
    from .wyvern_refit_mesh import Mesh, disc, norm, ring
else:
    from wyvern_refit_mesh import Mesh, disc, norm, ring

X, Y, Z = np.eye(3)
BANK_M = np.array([7.674, 0., 1.006])


def _bank(m, mark):
    """Mechanical roll indicator in the original centre instrument bay."""
    centre = BANK_M
    right, front = -Y, -X
    def pos(u, v, d):
        return centre + u*right + v*Z + d*front
    def circle(d, r, n=56):
        return disc(pos(0., 0., d), front, r, n)
    basis = np.array((right, Z, front))
    m.box(pos(0., .003, -.053), (.167, .227, .078), "Carbon", .023, .006, basis)
    m.box(pos(0., .005, -.018), (.162, .212, .023), "Keel", .018, .005, basis)
    m.box(pos(0., 0., -.010), (.156, .172, .017), "Carbon", .018, .003, basis)
    for s in (-1., 1.):
        for v in (-.072, .072):
            m.keeper(pos(.063*s, v, -.0013), front, .0049, "Steel", 10)
        m.box(pos(s*.045, .094, -.006), (.030, .007, .005), "Seal", .001, .001, basis)
        m.box(pos(s*.045, .094, -.003), (.024, .003, .002), "Cool", .0006, .0004, basis)
    mark(m, "BANK", pos(0., .094, -.0056), right, Z, .009, "Steel", thickness=.142)
    m.sleeve([circle(-.005, .076), circle(.003, .076), circle(.006, .073)],
             [circle(-.005, .061), circle(.003, .062), circle(.006, .063)], "Slate", "Seal")
    m.sleeve([circle(.005, .072), circle(.008, .071)],
             [circle(.005, .063), circle(.008, .063)], "Carbon")
    m.sleeve([circle(.004, .0755), circle(.005, .074)],
             [circle(.004, .073), circle(.005, .073)], "Bronze")
    for a in range(-90, 91, 10):
        angle = math.radians(a)
        along = right*math.sin(angle)+Z*math.cos(angle)
        across = right*math.cos(angle)-Z*math.sin(angle)
        big = a % 30 == 0
        paint = "Copper" if not a else "Ceramic" if big else "Steel"
        b = pos(0., 0., .0085)
        def tick(r, w):
            return b+along*r+across*w
        inside, width = (.061, .0016) if big else (.065, .0009)
        m.face([tick(inside, -width), tick(.07, -width), tick(.07, width), tick(inside, width)], paint, front)
    for s in (-1., 1.):
        # Thin stationary bridge in front of the rotating face.
        m.beam(pos(s*.071, 0., .0087), pos(s*.019, 0., .0087), .0055, .0026, "Copper", front, .001)
        m.beam(pos(s*.02, 0., .0087), pos(s*.011, -.009, .0087), .005, .0026, "Copper", front, .001)
        m.beam(pos(s*.011, -.009, .0087), pos(0., 0., .0087), .005, .0026, "Copper", front, .001)


def bank_rotor():
    """The horizon line is normal to the projected gravity vector in flight."""
    m = Mesh()
    p, right, front = BANK_M, -Y, -X
    m.pipe(p+.003*X, p, .062, "Seal", 64)
    for half in (-1, 1):
        arc = [p+.0007*front+.0618*(math.cos(a)*right+math.sin(a)*Z)
               for a in np.linspace(0., math.pi*half, 33)]
        m.face(arc, "Wave" if half == 1 else "Carbon", front)
    m.beam(p-.061*Y+.001*front, p+.061*Y+.001*front, .0024, .002, "Cool", front)
    for s in (-1., 1.):
        m.beam(p+Y*s*.012+.034*Z+.001*front, p+Y*s*.034+.034*Z+.001*front, .002, .0014, "Ceramic", front)
        for v in (-.012, -.024, -.036, -.048):
            m.beam(p+Y*s*.009+Z*v+.001*front, p+Y*s*.014+Z*v+.001*front, .002, .0014, "Slate", front)
    m.face([p+.0014*front+.059*Z, p+.0014*front+.048*Z-.006*Y, p+.0014*front+.048*Z+.006*Y], "Cool", front)
    return m


# Repeated on both displays. The x coordinate runs from outboard to
# inboard. SpaceWyvernHelm maps the same planes into clickable stations.
SWITCH_CENTRES_M = (-.116, -.008, .100)
SWITCH_V_M = -.174


def _bezel(m, s, mark, mfd_frame):
    p, r, u, f = mfd_frame(s)
    basis = np.array([r, u, f])
    def at(h, v, d):
        return p + s*h*r + v*u + d*f
    def panel(c, w, h, d, finish, corner=.003, edge=.001):
        m.box(c, (w, h, d), finish, corner, edge, basis)
    # Outboard locking bar, top and bottom tie-down screws. The tiny
    # colour band repeats the handedness of the external running lights.
    for a in (-.104, .006, .105):
        m.keeper(at(a, .118, .0071), f, .0036, "Bronze")
        m.keeper(at(a, -.118, .0071), f, .0036, "Steel")
    for h in (-.179, .179):
        for v in (.084, .009, -.095):
            m.keeper(at(h, v, .0071), f, .0037, "Steel")
    for h in (-.153, -.141, -.129):
        panel(at(h, .118, .0071), .006, .004, .002, "Copper" if s>0 else "Wave", .001, .0004)
    # Instrument switch rail. Individual housings sit on a common rolled
    # return flange below the screen. Faces are tilted toward the pilot.
    v = SWITCH_V_M
    panel(at(-.006, v+.003, -.028), .355, .108, .048, "Keel", .018, .006)
    panel(at(-.006, v+.003, -.005), .347, .101, .014, "Carbon", .015, .002)
    panel(at(-.006, v-.041, .002), .295, .003, .003, "Slate", .0008, .0007)
    for h in (-.170, .158):
        for dv in (.029, -.023):
            m.keeper(at(h, v+dv, .002), f, .0053, "Steel")
    # Push-button caps move independently. Lettering is on the surround.
    for index, label in ((0, "START" if s>0 else "GEAR"), (2, "ASSIST" if s>0 else "RAMP")):
        h = SWITCH_CENTRES_M[index]
        panel(at(h, v, .002), .077, .039, .009, "Slate", .008)
        panel(at(h, v, .0064), .070, .034, .004, "Seal", .007, .0008)
        mark(m, label, at(h, v+.030, .003), r, u, .011, "Ceramic", .152, .21)
        panel(at(h, v-.027, .002), .062, .006, .004, "Seal", .001)
        for i in range(3):
            light = "Copper" if index==0 and s>0 else "Wave" if i==1 else "Steel"
            panel(at(h+.020*(i-1), v-.027, .0044), .013, .004, .0012, light, .0005, .0004)
        for dh in (-.041, .041):
            # Folded protective lip prevents brushing the starter on entry.
            panel(at(h+dh, v-.002, .007), .005, .043, .016,
                  "Copper" if index==0 and s>0 else "Keel", .002, .001)
    h = SWITCH_CENTRES_M[1]
    m.pipe(at(h, v, .001), at(h, v, .003), .033, "Seal", 40)
    m.pipe(at(h, v, .003), at(h, v, .005), .026, "Steel", 36)
    # A 240 degree governor, and the three detents on the cabin lights.
    count = 10 if s>0 else 3
    for index, angle in enumerate(np.linspace(-120., 120., count)):
        rad = math.radians(angle)
        axis = u*math.cos(rad)+r*math.sin(rad)
        c = at(h, v, .0038)
        m.beam(c+.027*axis, c+.033*axis, .003, .001,
               ("Copper" if index==count-1 else "Ceramic"), f)
    mark(m, "LIM" if s>0 else "CAB", at(h-.042, v+.028, .003), r, u, .008, "Ceramic", .17)


def knob():
    """One dial mesh reused on both switch rails. X is out of the glass."""
    m = Mesh()
    def rim(x, r):
        return disc(X*x, X, r, 36)
    m.loft([rim(.003, .021), rim(.006, .025), rim(.020, .025), rim(.023, .021)], "Carbon")
    for angle in np.linspace(0., math.tau, 24, endpoint=False):
        side = Y*math.sin(angle)+Z*math.cos(angle)
        m.beam(.008*X+.0245*side, .020*X+.0245*side, .0032, .0028, "Keel", side, .0007)
    m.pipe(.021*X, .0236*X, .019, "Slate", 32)
    m.pipe(.0236*X, .0245*X, .016, "Carbon", 32)
    m.beam(.0245*X+.006*Z, .0245*X+.021*Z, .0035, .002, "Cool", X, .0005)
    m.beam(.0225*X+.0215*Z, .008*X+.0248*Z, .0035, .002, "Ceramic", Z, .0005)
    return m


def keycap():
    m = Mesh()
    basis = (Y, Z, X)
    m.box(.007*X, (.066, .029, .014), "Carbon", .004, .0025, basis)
    m.box(.013*X, (.061, .026, .004), "Keel", .004, .0012, basis)
    for i in (-1., 0., 1.):
        m.beam((.015, -.01, .004*i), (.015, .01, .004*i), .0018, .0016, "Slate", X, .0004)
    m.box(.015*X+.021*Y, (.006, .013, .002), "Cool", .001, .0004, basis)
    return m


def _brow(m, s, mark):
    """Small removable plates and demist slots between screen and window."""
    a = np.array((7.827, s*.418, 1.058))
    b = np.array((8.114, s*1.085, 1.089))
    along = norm(b-a)
    up = norm(Z - along[2]*along)
    front = np.cross(up, along) * s
    basis = (along, front, up)
    # Clamp covers intercept the disappearing edge under the side framing.
    for t in (.12, .85):
        p = a+(b-a)*t
        m.box(p, (.123, .129, .022), "Carbon", .016, .004, basis)
        for i in (-.037, .037):
            m.keeper(p+i*along+.036*front+.012*up, up, .0081, "Steel", 12)
        m.box(p+.012*up, (.036, .063, .005), "Wave", .004, .001, basis)
    c = (a+b)*.5 + up*.011
    m.box(c-.007*up, (.335, .118, .026), "Seal", .018, .005, basis)
    m.box(c+.005*up, (.329, .102, .012), "Keel", .014, .003, basis)
    m.box(c+.009*up, (.291, .072, .008), "Seal", .012, .002, basis)
    for i in range(-5, 6):
        v = c+.024*i*along+.014*up
        m.beam(v+.034*front, v-.034*front+.006*along, .009, .006,
               "Slate" if i in (-5, 0, 5) else "Carbon", up, .002)
    m.beam(c-.144*along+.048*front+.008*up, c-.071*along+.048*front+.008*up, .006, .006, "Copper", up)
    # Centre cowl closes the gap at the bottom of the windscreen.
    q = np.array((7.696, s*.178, 1.083))
    direction = norm((.25, s*.97, -.24))
    normal = norm(-X+Z*.47)
    normal = norm(normal - np.dot(normal, direction)*direction)
    vertical = norm(np.cross(normal, direction))*-s
    m.box(q, (.122, .050, .030), "Carbon", .007, .004, (direction, vertical, normal))
    for i in (-1.,1.):
        m.keeper(q+.043*i*direction+.015*normal, normal, .006, "Bronze")
    m.box(q+.015*normal, (.049, .009, .002), "Wave", .001, .0005, (direction, vertical, normal))



def dress(m, mark, mfd_frame):
    _bank(m, mark)
    for s in (-1., 1.):
        _bezel(m, s, mark, mfd_frame)
        _brow(m, s, mark)

