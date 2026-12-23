"""Open cross-halls under the two shafts, at both fitted tower scales."""
from __future__ import annotations


from ....waterfront_mesh import rect
from .material import (ALLOY, BLUE, BRASS, COPPER, CUSHION, DARK, DECK, HONEY,
                       ICE, INK, IRON, PEARL, SLATE, SPAR, STONE, WHITE)
from .skin import gallery, rim


SEAT = .815  # Top of each cushion, measured in the MC6 frame.


def bow(m, points, y, depth, height, mat, *, solid=False):
    """Run a narrow lintel in the XZ plane. Width follows the clear arch."""
    d, h = depth*.5, height*.5
    m.loft([[(x, y-d, z-h), (x, y+d, z-h), (x, y+d, z+h), (x, y-d, z+h)]
            for x, z in points], mat, solid)


def pier(m):
    """A split wishbone with a recessed light behind its protective runner."""
    m.box(0., 0., .18, 2.48, 1.93, 1.02, IRON, True, cut=.445, segments=3)
    m.box(0., 0., .704, 2.29, 1.8, .116, BRASS, cut=.385, segments=3)
    m.loft([rect(0., 0., z, w, d, r, 3) for z, w, d, r in (
        (.739, 2.14, 1.69, .33), (1.27, 1.98, 1.62, .309),
        (4.22, 1.27, 1.39, .25), (9.87, 1.62, 1.71, .284))], SLATE, True)
    for side in (-1., 1.):
        q = m.moved(side=side)
        arm = ((.454, 3.68, .53), (.591, 5.38, .63), (.914, 6.67, .67),
               (1.47, 7.72, .74), (2.292, 8.51, 1.15), (3.17, 9.03, 1.85),
               (3.61, 9.68, 2.7))
        q.loft([rect(x, .0, z, w, 1.30, .152, 2) for x, z, w in arm], PEARL, True)
        # The front edge follows the curved load path, including up under
        # the slab. Its narrow cast shadow keeps the bronze leg readable.
        q.loft([rect(x+.082, -.668, z, w*.36, .13, .028)
                for x, z, w in arm], BRASS)
        front = m.moved(yaw=90.-90.*side)
        front.loft([rect(0., y, z, width, .202, .057)
                    for z, width, y in ((.81, 1.06, -.809), (4.2, .529, -.681),
                                        (9.52, .75, -.826))], DARK)
        front.beam((0., -.918, 1.4), (0., -.79, 4.2), .097, HONEY, .055)
        front.beam((0., -.79, 4.2), (0., -.934, 8.43), .097, HONEY, .055)
        for x in (-.297, .297):
            front.elevation(x, -.915, 1.036).drum(0., 0., 0., .065, .065, .056, ALLOY, 8)
    m.box(0., 0., 9.635, 9.64, 1.96, .488, SPAR, True, cut=.307, segments=2)
    m.box(0., 0., 9.37, 8.46, 1.783, .113, COPPER, cut=.21)


def portal(m):
    """Two shoulders and an open passage. No solid reaches across the aisle."""
    arch = ((-5.49, 4.46), (-5.07, 5.14), (-4.32, 5.67), (-3.21, 6.04),
            (0., 6.19), (3.21, 6.04), (4.32, 5.67), (5.07, 5.14), (5.49, 4.46))
    bow(m, arch, .0, 3.31, 1.04, SPAR, solid=True)
    bow(m, arch, -1.71, .361, .77, PEARL)
    bow(m, arch, -1.91, .102, .29, BRASS)
    bow(m, [(x, z-.425) for x, z in arch], -1.784, .142, .092, WHITE)
    for side in (-1., 1.):
        q = m.moved(5.16*side, 0., 0., side=side)
        q.box(0., 0., 2.39, .835, 2.98, 5.1, DARK, True, cut=.145, segments=2)
        q.box(-.34, -.27, 2.3, .394, 2.90, 4.62, ALLOY, True, cut=.139, segments=2)
        q.box(.0, -1.484, 2.364, .43, .158, 4.53, BRASS, cut=.054)
        q.box(.0, -1.58, 2.407, .079, .06, 3.91, HONEY)
        q.loft([rect(x, -.131, z, w, d, .159, 2) for x, z, w, d in (
            (.08, 4.279, .711, 2.091), (.499, 5.421, .941, 2.237),
            (.551, 7.467, .966, 2.297), (.174, 9.831, 1.772, 2.787))], BLUE, True)
        # Flush access reader, pivot and armoured foot.
        q.box(0., -.19, .36, 1.28, 3.32, 1.09, IRON, True, cut=.311, segments=2)
        q.box(-.529, -1.346, 1.57, .31, .492, .843, BLUE, True, cut=.127)
        q.box(-.6, -1.596, 1.7, .132, .033, .118, ICE)
        for dz in (.0, .34, .68):
            q.box(.58, -.61, 5.85+dz, 1.12, 2.21, .146, BRASS)


def settee(m):
    """A long backrest and paired curved cushions built into the lift plinth."""
    m = m.moved(z=SEAT-.9405)
    m.box(0., -.277, .445, 5.5, 1., .91, SPAR, True, cut=.365, segments=4)
    m.box(0., -.277, .696, 5.746, 1.19, .161, ALLOY, True, cut=.401, segments=4)
    m.box(0., -.869, .611, 4.43, .061, .048, HONEY)
    m.box(0., -.09, 1.075, 5.06, .29, .93, BRASS, True, cut=.13, segments=3)
    for x in (-1.218, 1.218):
        m.box(x, -.534, .843, 2.38, .885, .195, CUSHION, True, cut=.202, segments=4)
        m.box(x, -.213, 1.225, 2.338, .219, .529, DARK, cut=.1, segments=2)
    for x in (-2.5, 0., 2.5):
        m.box(x, -.462, 1.035, .083, .779, .081, ALLOY)
        m.box(x, -.73, .91, .077, .141, .26, ALLOY)


def core(m, seed):
    """Four structural service cores flank each crossing. Their closed
    window bays look into the offices, never across a public passage."""
    shape = (13.4, 18.3, 3.65)
    m.box(0., 0., 4.65, *shape[:2], 10.32, DARK, True, cut=shape[2], segments=6)
    rim(m, (1.327, *shape), ((-1.4, .14), (-.34, .14), (-.22, .025)), DECK, solid=True)
    rim(m, (1.306, *shape), ((-.21, .061), (-.082, .061)), BRASS)
    gallery(m, (.976, *shape), (6.133, *shape), seed, n=6)
    rim(m, (5.93, *shape), ((-.52, .112), (-.23, .45), (.33, .45), (.48, .102)), STONE)
    rim(m, (5.97, *shape), ((-.03, .484), (.049, .484)), COPPER)
    rim(m, (8.96, *shape), ((-2.4, .02), (-.63, .88), (.991, 1.24)), BLUE)
    for side in (-1., 1.):
        q = m.moved(6.7*side, 0., 0., 90.*side)
        settee(q)
        for x in (-4.76, 4.76):
            q.box(x, -.105, 4.38, .65, .669, 8.65, PEARL, True, cut=.13, segments=2)
            q.box(x, -.463, 4.01, .19, .118, 6.71, BRASS)
            q.box(x, -.528, 4.34, .072, .037, 4.9, WHITE)
        for x in (-3.83, 3.83):
            q.box(x, -.489, 7.07, .159, 1.028, 1.446, INK)
        for k in range(6):
            q.box(0., -.46-.077*k, 6.55+.193*k, 9., .295, .088, SLATE)
        q = m.moved(0., side*9.15, 0., 90.-side*90.)
        q.box(0., -.192, 3.437, .19, .341, 4.617, BRASS)
        q.box(0., -.606, 5.318, 6.146, 1.67, .151, SPAR, cut=.33, segments=2)
        q.box(0., -1.178, 5.227, 5.352, .193, .076, HONEY)


def rose(m):
    """A ring of wing-shaped lamps suspended from the concentric ribs."""
    m.drum(0., 0., 9.59, 4.42, 4.42, .52, INK, 48)
    for radius, z, h, coat in ((4.48, 9.37, .448, ALLOY),
                                             (4.129, 9.35, .386, HONEY),
                                             (2.94, 8.924, .56, SPAR),
                                             (2.751, 8.867, .49, BRASS),
                                             (2.598, 8.803, .452, WHITE)):
        m.ring(0., 0., z, radius, radius, .168, h, coat, 48)
    m.drum(0., 0., 8.818, 1.29, 1.29, .48, BRASS, 32)
    m.drum(0., 0., 8.566, .978, .978, .156, HONEY, 32)
    for j in range(12):
        q = m.moved(yaw=j*30.)
        q.beam((.84, 0., 8.94), (4.42, .0, 9.445), .179, SLATE, .228)
        q.beam((1.29, .0, 8.968), (2.67, .0, 9.14), .082, HONEY, .075)


def _shelter(m):
    """A draught screen, luggage rack and covered seat between two piers."""
    m.box(0., .3, 1.029, 8.46, .981, 2.477, SLATE, True, cut=.352, segments=3)
    m.box(0., .0, 2.168, 7.682, .747, .261, BRASS, cut=.3, segments=3)
    m.box(0., .0, 2.409, 7.69, .543, .313, SPAR, cut=.213, segments=3)
    settee(m.moved(y=-.189))
    for side in (-1., 1.):
        q = m.moved(3.221*side, .0, .0, side=side)
        q.box(.0, -.323, 1.034, .819, 1.224, 1.893, BLUE, True, cut=.257, segments=2)
        q.box(.0, -.437, 1.965, .913, 1.171, .211, ALLOY, cut=.145)
        q.box(.0, -.913, 1.518, .578, .118, .372, INK)
        q.box(.0, -.989, 1.557, .286, .063, .072, WHITE)
        # Three bronze sails return to the seat, leaving the centre open.
        for i in range(3):
            a = .13-.413*i
            q.loft([rect(a+dx, u, z, .165, depth, .037) for dx, u, z, depth in (
                (.0, .091, 2.453, .41), (-.25, .074, 3.614, .674),
                (-.12, .0, 4.747, .525), (.41, .0, 5.618, .41))], BRASS)
        q.beam((.49, .0, 5.431), (.763, .0, 5.837), .48, SPAR, .685)
    m.box(.0, -.266, 5.67, 8.372, 2.055, .25, DARK, True, cut=.64, segments=4)
    m.box(.0, -1.269, 5.682, 6.547, .149, .165, ALLOY)
    m.box(.0, -.866, 5.479, 6.101, .213, .164, HONEY)
    # The same broad lantern is visible from the street and from the hall.
    m.drum(.0, .0, 5.165, .145, .145, .983, SPAR, 12)
    m.drum(.0, .0, 4.676, .446, .446, .284, BRASS, 16)
    m.drum(.0, .0, 4.173, .296, .296, .831, HONEY, 16)
    m.drum(.0, .0, 3.786, .326, .326, .135, BRASS, 16)


def hall(m):
    rose(m)
    for axis in (-1., 1.):
        q = m.moved(yaw=90.-axis*90.)
        portal(q.moved(0., -23.65))
        _shelter(q.moved(11.665, -33.91))
        portal(q.moved(18.67, 0., 0., 90.))
        for side in (-1., 1.):
            core(q.moved(11.54*side, -14.33), 17+int(3*axis+side))
            for x in (6.77, 16.56):
                pier(q.moved(x*side, -33.91))
            for y in (-9.82, -21.03):
                pier(q.moved(23.24*side, y, 0., 90.*side))
            # Deep soffit ribs and indirect light over the public crossing.
            q.box(3.64*side, -15.82, 9.582, 1.37, 24.55, .44, SPAR)
            q.box(3.64*side, -15.82, 9.336, .187, 23.89, .106, HONEY)
            q.box(14.54*side, -3.36, 9.566, 18.92, .977, .499, SPAR)
            q.box(14.54*side, -3.36, 9.292, 18.48, .142, .128, WHITE)
