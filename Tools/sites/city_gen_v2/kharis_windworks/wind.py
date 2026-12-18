"""Dome fittings derived from measured rings of the intact roof shell.

Leave a clear shaft around the original outlet and down through the dome.
Y is the prevailing wind. Offset mouths trim the wake from the central vent.
"""
from __future__ import annotations

from math import pi
import numpy as np

from .clay import Kiln, path, point, turn
from .canopy import cloth


def dome(r):
    """Exterior in local metres. Feet seat below the measured plaster skin."""
    return np.interp(r, (.47, .59, .68, .74, .83, .95, 1.03, 1.12, 1.36, 1.55, 1.63, 1.71, 1.80),
                     (2.172, 2.142, 2.113, 2.092, 2.057, 1.998, 1.950, 1.891, 1.681, 1.427, 1.276, 1.103, .818))


def _lip(t, rx, ry, power=.77):
    # Rounded corners on the mouth keep the louvres in the shade.
    x, y = np.cos(t), np.sin(t)
    return point(rx*np.sign(x)*np.abs(x)**power, ry*np.sign(y)*np.abs(y)**power, 0.)


def _tower(p, centre, yaw, small=False, warm=False):
    x, y = centre
    shaft = p.place((x, y, 0.), yaw=yaw)
    angle = np.linspace(0., 2.*pi, 33)[:-1]
    body, line = ("adobe", "clay") if warm else ("lime", "lagoon")
    w, neck, base = (.76, 2.486, .503) if small else (1., 3.028, .577)

    def contour(radius, bite):
        a = point(np.cos(angle)*radius, np.sin(angle)*radius, 0.)
        r = np.linalg.norm((a @ turn(yaw).T + (x, y, 0.))[:, :2], axis=1)
        return a+point(0., 0., dome(r)+bite)

    # A turned collar following the double curvature, including the buried
    # return. No horizontal disc or horizontal underside through the roof.
    a = contour(base, .054)
    b = _lip(angle, w*.367, w*.341, .90)+[0., 0., 2.315]
    c = _lip(angle, w*.302, w*.251)+[0., 0., neck]
    shaft.loft([contour(.086, -.081), contour(.31, -.071), contour(base, -.069), a,
                .896*a+.104*b, .72*a+.28*b, b, c],
               ["ochre", "ochre", "sand", line, "sand", body, body], top=False)
    shaft.tube(a, .031, "bronze", n=8, loop=True)
    shaft.tube(.72*a+.28*b, .021, line, n=7, loop=True)
    for j in (2, 5, 11, 14, 18, 21, 27, 30):
        v = .82*a[j]+.18*b[j]
        shaft.tube(path(a[j], v+[0., 0., .062], b[j], c[j], n=9), .023, body, 8)

    # The centre line bends through a little more than a quarter turn.
    # At the mouth the top overhang sheds sand in a crosswind.
    def shell(frac, rx=None, rz=None, extra=0.):
        h = 98.*frac
        dx = .302+.095*frac**1.6 if rx is None else rx
        dz = .251+.056*frac**1.4 if rz is None else rz
        shift = [0., .48*w*(1.-np.cos(np.deg2rad(h))), neck+.48*w*np.sin(np.deg2rad(h))]
        return (_lip(angle, dx*w, dz*w) + [0., 0., extra*w]) @ turn(-h, 0).T + shift

    shaft.loft([shell(k) for k in np.linspace(0., 1., 16)], body, bottom=False, top=False)
    # Riveted key rails run uninterrupted round the return.
    for j in (0, 16, 24):
        shaft.tube([shell(k)[j] for k in np.linspace(0., 1., 16)], .021*w,
                   "bronze" if j != 24 else body, 8)
    for k, r, tone in ((.0, .021, "bronze"), (.09, .011, line), (.82, .017, "bronze")):
        shaft.tube(shell(k), r*w, tone, n=9, loop=True)
    rim = [shell(1.), shell(1., .415, .331, .034), shell(1., .413, .324, .104),
           shell(1., .390, .301, .127), shell(1., .368, .281, .13),
           shell(1., .337, .254, .086), shell(1., .325, .238, -.061)]
    shaft.loft(rim, [line, line, "brass", "slip", line, "coal"], bottom=False, top=False)
    shaft.lid(rim[-1], "coal")
    # +Y of this plane is up, +Z points out of the mouth.
    mount = shaft.place((0., .48*w*(1.-np.cos(np.deg2rad(98.))),
                         neck+.48*w*np.sin(np.deg2rad(98.))),
                        turn(-98., 0) @ np.diag([w, -w, w]))
    for i in range(-3, 4):
        a = .062*i
        half = .346*(1.-(abs(a)/.26)**2.6)**(1./2.6)
        mount.place((0., a, .015), roll=34.).tile((0., 0., 0.), (2.*half, .018, .106),
                                                  "bronze", .007, .003, 1)
        mount.rod((-half, a-.023, .055), (half, a-.023, .055), .009, "brass", 8)
    for side in (-1, 1):
        mount.tile((.129*side, 0., .084), (.034, .521, .036), line, .009, .005)
        for hand in (-1, 1):
            mount.disc((.129*side, hand*.211, .103), .014, .014, "brass", n=8)
    shaft.tube(rim[2], .013*w, "brass", n=7, loop=True)


def scoops(p: Kiln, pair=True):
    """Large intake with either a returning draught or a heat bleed on the lee side."""
    _tower(p, (-1.146, -.172), 19., warm=not pair)
    if pair:
        _tower(p, (1.048, .222), -42., small=True)
    else:
        # Six warm metal loops hugging the shell. One end returns into a
        # ceramic plenum, the other rises through a flashed tile seat.
        for i in range(6):
            r = .83+.134*i
            a = np.linspace(-.91, .834+.055*i, 21)
            z = dome(r)
            centres = point(r*np.cos(a), r*np.sin(a), z+.093)
            centres[[0, -1], 2] = z-.056
            centres[[1, -2], 2] -= .021
            p.tube(centres, .044, "brass" if i%3 else "bronze", n=10)
            for foot in centres[[0, -1]]:
                p.pot(foot, [(0., .079), (.108, .067), (.129, .066)], "clay", n=12)
        for a in (-.615, -.095, .42):
            r = np.linspace(.734, 1.61, 17)
            band = point(r*np.cos(a), r*np.sin(a), dome(r)+.134)
            band[[0, -1], 2] -= .212
            p.tube(band, .041, "bronze", n=10)


def veil(p: Kiln):
    """Lobed cloth collector stretched over a southern run of the dome."""
    bays = 8
    start, stop = -.24, pi+.37

    def point_on(u, s, loose=True):
        a = start+u*(stop-start)/bays
        r = .616+1.126*s
        hem = .066*np.cos(pi*u) + .021*np.cos(3.*pi*u/bays)
        if loose:
            r = r-.051*np.sin(pi*u)**2*s**4
        h = (1.-s)*2.325+s*(1.334+hem)+.438*np.sin(pi*s)
        if loose:
            h -= .121*np.sin(pi*u)**2*(.09+.87*np.sin(pi*s)+.63*s)
        return point(r*np.cos(a), r*np.sin(a), h)

    for j in range(bays+1):
        s = np.linspace(0., 1., 20)
        arc = point_on(j, s)-[0., 0., .027]
        p.tube(arc, .039, "bronze", 10)
        for i in (0, -1):
            x, y, z = arc[i]
            floor = dome(np.hypot(x, y))
            r = .069 if i==0 else .104
            p.pot((x, y, floor), [(-.175, r), (.021, r), (.073, .87*r), (.102, .56*r)],
                  ["sand", "clay", "sand"], n=16)
            p.rod((x, y, floor+.032), (x, y, z), .042, "bronze")
            p.disc((x, y, z+.02), .054, .056, "brass")
        if j==bays:
            continue
        u, v = np.meshgrid(np.linspace(j, j+1, 9), np.linspace(0., 1., 13))
        sheet = point_on(u, v)
        cloth(p, sheet, "canvas" if j in (0, 2, 5, 7) else "linen")
        p.tube(sheet[:, 0], .018, "linen", 8)
        p.tube(sheet[0], .028, "bronze", 8)
        p.tube(sheet[-1], .031, "linen", 8)
        flap = sheet[-1]+position_offset(u[-1], j)
        cloth(p, [sheet[-1], flap], "indigo")
        p.tube(flap, .014, "canvas", 7)
        p.tube(.58*flap+.42*sheet[-1], .009, "linen", 7)
    p.tube(point_on(bays, np.linspace(0., 1., 13)), .018, "linen", 8)


def position_offset(u, j):
    return point(0., .012, -.067-.068*np.sin(pi*(u-j))**2)
