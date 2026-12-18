"""Potters' alcoves and reed cooling mats inside the bare adobe wall recess.

The recess begins between .43 and .49 m along the wall. The power feed
starts at 1.42 m. Nothing projects past the original feed box.
"""
from __future__ import annotations

from math import pi
import numpy as np

from .clay import Kiln, path, point
from .arcade import keycap
from .canopy import cloth


def _frame(q, band):
    # Carved returns bite into the curved, shallow recess back.
    for side in (-1, 1):
        x = .372*side
        q.tile((x, .768, .074), (.072, 1.443, .151), "timber", .026, .011, 3)
        for z in (.104, .531, 1.018, 1.422):
            q.tile((x, z, .127), (.094, .143, .099), "bronze", .016, .008)
            keycap(q, x, z, .176, .021)
    for z in (.055, 1.485):
        q.tile((0., z, .093), (.853, .087, .193), "timber", .024, .009, 3)
        q.tile((0., z, .185), (.82, .037, .019), band, .012, .004, 3)


def cooler(p: Kiln):
    """An unglazed condenser pot and a hammered heat exchanger."""
    q = p.front(.95, 0., .941)
    _frame(q, "clay")
    tank = p.place((.844, .151, .94))
    # Fired vessel with glaze at the foot and a rolled lip. Keep the belly
    # clear of the feed and the bronze tie-rods, including their folded feet.
    profile = [(.09, .129), (.112, .167), (.165, .193), (.284, .21), (.617, .219),
               (.813, .216), (.854, .207), (.898, .181), (.924, .126), (.942, .091), (.993, .087)]
    tank.pot((0., 0., 0.), [(h, r, .47*r) for h, r in profile], "clay", n=32)
    for z, radius, shade, depth in ((.149, .197, "bronze", .031), (.207, .203, "sand", .016),
                                    (.287, .217, "slip", .021), (.318, .217, "slip", .011),
                                    (.747, .226, "slip", .011), (.778, .224, "slip", .016),
                                    (.825, .222, "bronze", .037)):
        tank.pot((0., 0., z), [(-depth*.5, radius, radius*.47),
                               (depth*.5, radius, radius*.47)], shade, n=32)
    tank.pot((0., 0., 0.), [(.969, .099), (.986, .106), (1.005, .106), (1.019, .081),
                              (1.037, .076), (1.066, .041), (1.098, .039)],
             ["sand", "slip", "sand", "iron", "brass", "bronze"], n=24)
    # Hand-wound coil, lower return into the vessel and higher branch
    # reaching through the back. The strips cross over it with real depth.
    a = np.linspace(-pi*.5, pi*13.5, 127)
    spiral = point(.209+.087*np.cos(a), np.linspace(.263, 1.212, len(a)), .147+.077*np.sin(a))
    q.tube(spiral, .024, "brass", 9)
    q.tube(path(spiral[0], (.053, .259, .093), (.063, .266, .145), n=9), .024, "brass")
    q.rod((.209, 1.21, .009), (.209, 1.212, .099), .037, "bronze")
    q.tube(path((-.106, 1.089, .151), (-.115, 1.381, .14), (.207, 1.307, .137),
                (.209, 1.205, .072)), .027, "bronze")
    for z in (.38, .95):
        q.tile((.209, z, .067), (.263, .068, .122), "bronze", .015, .004)
        q.tube(path((.097, z, .085), (.061, z, .331),
                    (.368, z, .331), (.34, z, .091)), .016, "iron")
    for rise in (.425, .616):
        # The carrying sling sits against the pot and anchors to a frame.
        q.tube(path((-.365, rise+.061, .143), (-.287, rise, .306),
                    (.092, rise, .297), (.151, rise+.069, .094)), .017, "bronze")
    for x in (-.201, -.106, -.011, .084):
        q.tile((x, 1.397, .089), (.085, .123, .093), "sand", .016)
        q.tile((x, 1.393, .136), (.039, .098, .015), "clay", .015)


def reeds(p: Kiln):
    """An uneven woven filter with brass battens and a furled cloth hood."""
    q = p.front(.95, 0., .941)
    _frame(q, "lagoon")
    x = np.linspace(-.321, .321, 21)
    for i, u in enumerate(x):
        z = np.linspace(.072, 1.397, 14)
        rush = point(u+.004*np.sin(z*12.3+i), z, .107+.006*np.cos(z*7.8+i*4.8))
        q.tube(rush, .014+.002*np.cos(i*3.73), "reed" if i%4 else "canvas", 7)
    for j in range(2):
        for y in (.167, .373, .785, 1.173):
            yy = y+.026*j
            q.tube(point(x, yy, .105+(-1.)**np.arange(len(x))*.019), .009, "bronze", 6)
    for j in range(7):
        z = j*.165+.235
        # Gaps between the upturned blades admit sunlight onto the reed.
        u, v = np.meshgrid(np.linspace(-1., 1., 13), np.linspace(0., 1., 6))
        screen = point(u*.364, z-.089*v+.016*u*u, .127+.129*v+.027*np.sin(pi*v))
        cloth(q, screen, "lagoon" if j in (0, 4) else "timber", .023)
        q.tube(screen[-1], .012, "brass", 7)
        q.rod((-.374, z, .14), (.374, z, .14), .025, "bronze", 9)
    q.rod((-.376, 1.352, .158), (.376, 1.352, .158), .087, "canvas", 16)
    for u in (-.242, -.19, .185, .231):
        q.rod((u, 1.352, .158), (u+.033, 1.352, .158), .094, "bronze", 14)
    q.tube(path((.24, 1.37, .243), (.313, 1.221, .257),
                (.354, 1.253, .239), (.373, 1.244, .153)), .012, "reed")
