"""Inlaid air passages for the public spans and the older adobe doors."""
from __future__ import annotations

from math import pi
from random import Random

import numpy as np

from .clay import Kiln, path, point, unit


def keycap(p, x, z, depth, radius, coat="brass"):
    """A strap rivet seated in its iron washer."""
    p.disc((x, z, depth), radius, radius*.46, "iron", 12, b=.001)
    p.disc((x, z, depth+radius*.27), radius*.65, radius*.53, coat, 6, b=.0012)


def _scar(q, u, v, face, size, coat, phase):
    """Uneven exposed undercoat on the edge of a high-contact fitting."""
    a = np.arange(7)*2.*pi/7.+phase
    xy = point(.54*size*np.cos(a), .193*size*np.sin(a), 0.)[:, :2]
    xy[:, 0] += xy[:, 1]*np.sin(phase*1.7)
    q.polygon(xy+[u, v], face-.003, face+.0016, coat, chamfer=.17)


def _silt(q, start, width, depth, peak, seed):
    """A tapered pocket of sand on a level ledge. The lee end is thicker."""
    rng = Random(seed)
    rows = []
    for i in range(10):
        t = i/9.
        d = np.sin(pi*t)**.5
        b = .71*d+.14
        x = (t-.5)*width
        z = peak*(.29+.56*t)*d*rng.uniform(.89, 1.17)
        rows.append([(x, -d*depth*.36, -.009), (x, b*depth*.46, -.01),
                     (x, b*depth*.37, z*.34+.001), (x, b*depth*.07, z+.002),
                     (x, -b*depth*.41, z*.43+.001)])
    q.loft(np.array(rows)+start, "ochre")


def impeller(p, radius, depth, count, finish, bar=True):
    """Cupped blades in a rolled clay throat. Local axis points out of the wall."""
    p.disc((0., 0., .002), radius, .018, "iron", 32, b=.002)
    a = np.linspace(0., 2.*pi, 33)[:-1]
    for scale, height, wire, coat in ((1., 0., .079, finish), (.92, .004, .025, "brass")):
        ring = point(scale*radius*np.cos(a), scale*radius*np.sin(a), depth*.45+height)
        p.tube(ring, radius*wire, coat, 9, loop=True)
    for i in range(count):
        f = p.place(yaw=i*360./count)
        # At the outer radius the leading tips meet the recessed housing.
        r = radius*np.array([.149, .382, .699, .95])[None, :]
        v = np.linspace(0., 1., 4)[:, None]
        theta = (.06+.74*v+.85*(r/radius)**1.6)*(2*pi/count)
        leaf = point(r*np.cos(theta), r*np.sin(theta),
                     depth*(.32+.46*v+.10*np.sin(v*pi)))
        from .canopy import cloth
        cloth(f, leaf, "bronze", .006)
    p.disc((0., 0., depth*.56), radius*.231, depth*1.02, finish, 18)
    p.disc((0., 0., depth*1.07), radius*.144, depth*.52, "brass", 8)
    if bar:
        for scale in (.38, .66, .913):
            ring = point(scale*radius*np.cos(a), scale*radius*np.sin(a), depth*1.183)
            p.tube(ring, .005, "iron", 7, loop=True)
        for k in range(3):
            f = p.place(yaw=k*120.+17.)
            f.tube(path((.05*radius, 0., depth*1.26), (.66*radius, .19*radius, depth*1.27),
                        (radius, .025*radius, depth*.94), n=8), .008, "brass", 7)


def fan(p: Kiln):
    """An insert for the existing blank casting under the right shutter."""
    _silt(p, (1.356, .538, .956), .525, .16, .024, 241)
    _silt(p, (1.688, .591, .956), .147, .066, .019, 339)
    for i, (x, z) in enumerate(((1.073, .396), (1.106, .404), (1.502, .388), (1.76, .937))):
        _scar(p.front(), x, z, .63, .019+.011*(i%2), "sand", i*3.9)
    q = p.front(1.420, .655, .670)
    impeller(q, .208, .038, 13, "lagoon")
    for s in (-1., 1.):
        side = q.place((.278*s, -.012, -.019))
        side.tile((0., 0., 0.), (.118, .444, .038), "iron", .024)
        for i in range(8):
            side.place((0., (i-3.5)*.0435, .022), roll=-31.).tile(
                (0., 0., 0.), (.092, .034, .018), "bronze", .008, .002, 1)
        for y in (-.194, .194):
            keycap(side, 0., y, .021, .014)
    # Bare ceramic handles bridge to the cast housing on each side.
    for s in (-1., 1.):
        x = .238*s
        q.tube([(x, -.232, -.031), (x, -.21, .026), (x, .21, .026),
                (x, .232, -.031)], .012, "slip")
        for y in (-.221, .221):
            q.disc((x, y, -.009), .023, .033, "brass", 10)


def _heel(q, tone, pale, secondary, rng):
    """Two vertical returns. Leave the small service box at +1.35 exposed."""
    q.tile((1.164, 1.252, .339), (.178, 1.844, .062), "bronze", .038, .007, 3)
    for x in (1.104, 1.225):
        q.tile((x, 1.267, .369), (.026, 1.76, .018), "brass", .009)
    for i in range(6):
        z = .562+i*.275
        q.tile((1.164, z, .374), (.085, .258, .056),
               secondary if i in (0, 5) else tone, .027, .006, 3)
        # Pale slip inside each hand-cut fluted chase.
        q.tile((1.164, z, .401), (.029, .194, .009), pale, .013, .002, 3)
        q.tile((1.164, z-.134, .383), (.112, .024, .065), "bronze", .008)
    # A low cast shoe protects the original jamb from hand carts. The
    # brass edge is peened over and the glaze is chipped back to fired clay.
    q.polygon([(1.067, .066), (1.082, .038), (1.261, .046), (1.277, .087),
               (1.266, .228), (1.247, .286), (1.088, .29), (1.065, .243)],
              .251, .389, "bronze", chamfer=.135)
    q.tile((1.167, .164, .389), (.164, .19, .029), pale, .027, .006, 3)
    for side in (-1, 1):
        x = 1.167+side*.056
        keycap(q, x, .203, .404, .014)
        for i in range(3):
            _scar(q, x+rng.uniform(-.014, .014), .096+i*.027+rng.uniform(-.006, .006),
                  .4035, rng.uniform(.019, .038), "ochre" if i%2 else "sand", rng.random()*5.)
    q.tile((1.167, .071, .399), (.191, .022, .018), "brass", .007, .003)
    for base in (.328, 2.045):
        q.tile((1.167, base, .344), (.231, .145, .124), pale, .026, .009, 3)
        q.tile((1.167, base+.038, .405), (.213, .024, .018), "brass")
        keycap(q, 1.167, base-.017, .408, .025)


def _arc(a, extra, y):
    # The jamb has a full 1.9 m clear width through the entrance height.
    # Flatten the shoulders of the ellipse to fit the curved stucco above.
    return point((1.244+extra)*np.cos(a),
                 2.124+(.743+extra+.261*np.cos(a)**2)*np.sin(a), y)


def _course(p, a, b, low, high, back, face, coat):
    """One tapered fired brick. The arch geometry remains entirely open."""
    theta = np.linspace(a, b, 5)
    q = np.stack((_arc(theta, low, back), _arc(theta, low, face),
                  _arc(theta, high, face), _arc(theta, high, back)), axis=1)
    # The local tangent runs clockwise with respect to each section,
    # so the cap normals and every course use the same order.
    p.loft(q, coat, smooth=False)


def archivolt(p: Kiln, pale=False):
    """Split hollow archivolt with a brass drip rail over a glazed return."""
    tone, stone, secondary = ("clay", "sand", "bronze") if pale else ("lagoon", "slip", "blue")
    count = 7 if pale else 9
    rng = Random(961 if pale else 485)
    for mirror in (False, True):
        q = p.front().place(mirror=mirror)
        _heel(q, tone, stone, secondary, rng)
        # End before the lamp and its angled stay at the crown.
        end = 1.421
        a = np.linspace(.0, end, 32)
        _course(q, 0., end, -.087, .218, .159, .248, "iron")
        for extra, y, r, mat in ((-.079, .263, .026, "bronze"),
                                 (-.035, .277, .019, "brass"), (.219, .251, .022, stone)):
            q.tube(_arc(a, extra, y), r, mat, 9)
        for i in range(count):
            lo, hi = (i+.037)*end/count, (i+.963)*end/count
            z = .301+rng.uniform(-.005, .005)
            _course(q, lo, hi, -.012, .196, .238, z, stone)
            _course(q, lo+.006, hi-.006, .028, .164, z-.009, z+.014,
                    secondary if i%3==0 else tone)
            if i%3:
                # Narrow curved louvers feed a continuous hollow return.
                _course(q, lo+.018, hi-.018, .061, .128, z+.011, z+.019, "iron")
                _course(q, lo+.015, hi-.015, .081, .108, z+.015, z+.031, "brass")
            else:
                x, y, depth = _arc((lo+hi)*.5, .096, z+.017)
                keycap(q, x, y, depth, .042)
        # A flared knee overlaps the spring joint. This also holds the
        # lower end of the metal lip against the rounded original stucco.
        q.polygon([(1.077, 2.055), (1.289, 2.055), (1.447, 2.291),
                   (1.392, 2.369), (1.115, 2.299)], .198, .363, stone, chamfer=.087)
        q.polygon([(1.126, 2.11), (1.254, 2.11), (1.382, 2.295),
                   (1.158, 2.262)], .355, .377, tone, chamfer=.12)
        q.tube(path((1.166, 2.061, .398), (1.215, 2.196, .426),
                    (1.416, 2.286, .281), n=11), .024, "bronze")
        keycap(q, 1.204, 2.19, .379, .033)


def _return(p, x, top, key):
    for z in (.803, top-.126):
        p.tile((x, z, -.004), (.165, .288, .069), "sand", .042, .008, 3)
        p.tile((x, z, .033), (.124, .238, .034), key, .033, .006, 3)
        keycap(p, x, z, .052, .034)
    p.rod((x, .87, .023), (x, top-.193, .032), .043, "bronze", 12)
    for z in np.linspace(.98, top-.289, 7):
        p.tile((x, z, .006), (.129, .069, .104), "brass", .014, .004, 2)


def pier(p: Kiln):
    """Battered intake fixed to one side of the widened street arch.

    The host curves from 0.948 m at the foot to 0.840 m at shoulder
    height. Pitch a proud sill and the two returns back with that face.
    Its pier is placed separately so either side can survive an awning.
    """
    key, tone = "lagoon", "slip"
    q = p.place((0., .959, 0.), roll=1.73).front()
    # The paired ducts widen towards the aperture. Small throat sits
    # underneath the fins to draw cool air up, over a ceramic coil.
    q.tile((0., 2.17, -.023), (.666, 2.813, .082), "bronze", .247, .013, 5)
    q.tile((0., 2.16, .012), (.574, 2.69, .043), tone, .229, .012, 5)
    for side in (-1., 1.):
        r = q.place(mirror=side<0.)
        _return(r, .368, 3.687, key)
        r.tube(path((.37, 3.536, .027), (.353, 3.785, .048),
                    (.101, 3.751, .038), (.024, 3.943, -.028), n=14), .04, "bronze", 10)
        r.tube(path((.368, .739, .024), (.358, .413, .041),
                    (.177, .744, .059), (.061, .492, -.027), n=12), .023, "bronze", 9)
        r.tile((.247, 2.211, .036), (.031, 2.15, .018), key)
    # A mouth recessed behind alternating glazed flaps.
    q.tile((0., 2.644, .042), (.411, 1.327, .023), "iron", .186, .003, 5)
    for i in range(11):
        z = 2.087+i*.111
        w = .393-.133*(abs(i-5.)/5.)**4
        r = q.place((0., z, .081), roll=-27.)
        r.tile((0., 0., 0.), (w, .106, .031), key, .029, .005)
        r.tile((0., -.032, .017), (w-.042, .018, .014), "brass", .006)
    q.tile((0., 2.654, .121), (.018, 1.262, .029), "bronze")
    q.tile((0., 1.56, .038), (.424, .171, .036), key, .043)
    for j in (-1., 0., 1.):
        x = j*.128
        q.polygon([(x-.049, 1.566), (x, 1.507), (x+.049, 1.566), (x, 1.624)],
                  .049, .069, tone, chamfer=.16)
    impeller(q.place((0., 1.197, .035)), .213, .042, 11, key)
    for x in (-.146, .146):
        q.tube(path((x, 1.81, .038), (.535*x, 1.748, .091),
                    (x, 1.647, .042)), .023, "brass")
        q.disc((x, 1.801, .038), .042, .041, key, 14)
    # A stepped hood ties the risers together and sheds wind-blown dust.
    for i, (w, depth, paint) in enumerate(((.797, .128, "sand"), (.866, .178, key),
                                           (.931, .212, tone))):
        q.tile((0., 3.366+i*.071, depth*.5-.035), (w, .074, depth), paint, .027, .008)
    _silt(p, (-.063, .923, 3.544), .618, .143, .057, 481)
    _silt(p, (.303, .973, 3.544), .198, .083, .023, 32)


def lower(p: Kiln):
    """Lower sand trap below a hanging lantern. The pressed copper feed
    has a swept return, protection rings and room for the existing cable.
    """
    q = p.place((0., .959, 0.), roll=1.73).front()
    q.tile((0., 1.421, -.012), (.475, 1.881, .094), "bronze", .218, .016, 6)
    q.tile((0., 1.42, .038), (.438, 1.77, .055), "clay", .191, .009, 5)
    for mirror in (False, True):
        r = q.place(mirror=mirror)
        r.tube(path((.216, 1.704, .044), (.273, 2.411, .077),
                    (.122, 2.331, .053), (.027, 2.593, -.023), n=15), .029, "bronze", 9)
        r.tube(path((.211, 1.026, .038), (.28, .534, .059),
                    (.175, .62, .084), (.042, .353, -.018), n=14), .02, "bronze", 8)
        for z in (1.084, 1.655):
            r.tile((.204, z, .052), (.092, .117, .072), "sand", .019, .006)
            keycap(r, .204, z, .091, .022)
        r.rod((.185, 1.084, .059), (.185, 1.646, .059), .022, "brass")
    impeller(q.place((0., 1.977, .063)), .176, .049, 11, "sand")
    q.tile((0., 1.345, .069), (.281, .668, .027), "iron", .11)
    for k in range(7):
        w = .288-.062*((k-3)/3.)**4
        r = q.place((0., 1.115+.077*k, .094), roll=-31.)
        r.tile((0., 0., 0.), (w, .067, .025), "lagoon" if k in (0, 4) else "sand", .024, .004)
        r.tile((0., -.018, .016), (w-.032, .012, .011), "brass", .004)
    q.disc((0., .79, .073), .158, .043, "bronze", 24)
    q.disc((0., .79, .097), .13, .031, "sand", 24)
    for k in range(6):
        a = pi*k/3.
        keycap(q, .101*np.cos(a), .79+.101*np.sin(a), .112, .019)
    q.disc((0., .79, .118), .073, .032, "iron", 12)
    q.disc((0., .79, .146), .049, .034, "brass", 6)
