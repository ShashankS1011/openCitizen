"""Local repairs and working fittings in the upper market and souk.

The serving counter, hinged lid, tablet, both menu planes, all three lamps
and the vendors' standing and hand targets remain where they were.
"""
from __future__ import annotations

from math import pi
import numpy as np

from .arcade import keycap
from .canopy import cloth
from .clay import Kiln, frame, path, point


def _binding(p, origin, radius, height, coat="reed", turns=6):
    """Overlapping wound cord. The first and last turn tighten on the post."""
    a = np.linspace(0., turns*2.*pi, 12*turns+1)
    z = np.linspace(-.5*height, .5*height, len(a))
    q = point(np.cos(a)*radius, np.sin(a)*radius, z+.0018*np.sin(a*1.26))
    p.tube(q+origin, height/turns*.61, coat, 7)


def _urn(p, shade):
    """Ceramic jackets on the two plain drums, retaining the taps and dial."""
    # These two mounts face -Y in the original GLB.
    for z, r, metal in ((1.133, .154, "bronze"), (1.246, .15, "brass"),
                        (1.367, .151, "bronze"), (1.551, .155, "brass")):
        p.disc((0., 0., z), r, .022, metal, 24, b=.004)
    p.pot((0., 0., 0.), [(1.131, .144), (1.16, .152), (1.213, .151), (1.24, .14)],
          ["sand", shade, "sand"], n=24)
    for side in (-1., 1.):
        rail = path((side*.063, -.124, 1.235), (side*.152, -.156, 1.32),
                    (side*.062, -.151, 1.447), (side*.117, -.097, 1.55), n=13)
        p.tube(rail, .013, shade, 8)
    for z, r, coat in ((1.558, .135, "sand"), (1.634, .071, shade), (1.654, .044, "brass")):
        p.disc((0., 0., z), r, .041, coat, 18)
    p.tube(path((-.068, -.02, 1.62), (-.034, -.034, 1.772),
                (.068, -.023, 1.721), (.068, -.022, 1.62)), .013, "bronze")
    q = p.place(yaw=180.).front()
    a = np.linspace(0., 2.*pi, 24, endpoint=False)
    q.tube(point(.055*np.cos(a), 1.46+.055*np.sin(a), .152), .011, "brass", loop=True)
    # Soft seals surround the lip of each old faucet.
    q.disc((0., 1.30, .148), .039, .029, shade, 16)
    p.tube(path((0., -.18, 1.30), (0., -.241, 1.30),
                (.0, -.257, 1.283), (0., -.257, 1.25)), .015, "bronze")
    p.disc((0., -.257, 1.25), .019, .018, "brass", 10)


def synth(p: Kiln):
    """A folding service cart with hand-wrapped braces and removable warming hood."""
    for x, coat in ((-.92, "lagoon"), (-.56, "clay")):
        _urn(p.place((x, .16, 0.)), coat)
    # A fluted brass arch ties the two drum bases into the service top.
    p.tube(path((-1.12, .287, 1.082), (-1.119, .34, 1.882),
                (-.36, .335, 1.861), (-.362, .291, 1.079), n=19), .018, "bronze")
    q = p.front().place(axes=np.diag([1., 1., -1.]))
    # The existing luminous case keeps its glass and serving area. Metal
    # edges cover the four oversize hard seams. The right tablet is clear.
    for x in (-.216, .696):
        q.tile((x, 1.345, .364), (.033, .396, .093), "bronze", .016, .005)
        q.tile((x, 1.34, .412), (.019, .287, .012), "lagoon", .007, .002, 2)
        for z in (1.178, 1.499):
            keycap(q, x, z, .41, .013)
    for z in (1.177, 1.508):
        q.tile((.24, z, .371), (.945, .036, .092), "bronze", .013, .004)
        q.tile((.24, z, .414), (.916, .017, .014), "brass", .007)
    # Inlaid rails pick up each of the thirteen existing timber slats.
    for i in range(-6, 7):
        x = i*.18
        for z in (.421, .898):
            q.tile((x, z, .696), (.068, .093, .019), "bronze", .013)
            keycap(q, x, z, .705, .012)
        if i%3==0:
            q.tile((x, .658, .691), (.062, .316, .02), "brass", .024)
            q.tile((x, .658, .702), (.047, .274, .021), "lagoon", .021)
    for x in (-1.28, 1.28):
        for z in (1.221, 1.825):
            p.disc((x, -.56, z), .071, .111, "bronze", 12)
            _binding(p, (x, -.56, z), .071, .086, turns=4)
        # A forged knee folded under the hood on each side.
        line = path((x, -.56, 1.805), (x, -.607, 2.058),
                    (x, -.737, 2.147), (x, -1.013, 2.232))
        p.tube(line, .028, "brass", 9)
        p.tube(line+[np.sign(x)*.022, 0., 0.], .009, "lagoon", 7)
    # An uneven short under-edge under the existing metal rain guard.
    for k in range(9):
        u, v = np.meshgrid(np.linspace(0., 1., 8), np.linspace(0., 1., 4))
        fall = .071+.066*np.sin(u*pi)**.83+.009*np.sin(k)
        sheet = point(-1.386+.308*(k+u), -.997-.033*v+.013*v*np.sin(pi*u), 2.232-v*fall)
        cloth(p, sheet, "sand" if k%3==1 else "clay")
        p.tube(sheet[-1], .009, "brass", 7)
    q.tile((0., 2.204, 1.006), (2.803, .039, .066), "bronze", .013)
    for i in (-1., 1.):
        q.tile((i*1.135, .982, .911), (.138, .049, .031), "brass")
        keycap(q, i*1.135, .982, .929, .014)


JARS = ((-1.18, .18, .14, 1.32), (-.86, .24, .12, 1.26), (-.56, .12, .15, 1.36),
        (.45, .22, .13, 1.28), (.76, .16, .14, 1.32), (1.12, .24, .16, 1.22))


def cord(p: Kiln):
    """A potter's tent with belted jars and folded corner shades."""
    for i, (x, y, r, z) in enumerate(JARS):
        q = p.place((x, y, z))
        coat = ("clay", "lagoon", "slip")[i%3]
        q.pot((0., 0., 0.), [(-.021, .57*r), (0., .706*r), (.017, .685*r),
                              (.035, .578*r), (.041, .414*r)],
              ["bronze", coat, coat, "sand"], n=16)
        q.disc((0., 0., .047), r*.406, .021, "timber", 12)
        q.disc((0., 0., .064), r*.203, .03, coat, 10)
        # Belt across the widest measured section of the jar.
        # Leave the nearest pot bare below its lid for the vendor's reach.
        if i == 2:
            continue
        h = z-.98
        q.disc((0., 0., -.55*h), r+.006, h*.10, coat, 16)
        for step in (-.618, -.484):
            q.disc((0., 0., step*h), r+.004, h*.032, "bronze", 16)
        if i in (0, 2, 5):
            mount = q.place(yaw=i*28.)
            for side in (-1., 1.):
                mount.tube(path((0., side*r*.59, .016), (0., side*r*1.66, -.095*h),
                                (0., side*r*1.13, -.437*h), (0., side*r*.86, -.515*h)),
                           .013, coat, 8)
    for s in (-1., 1.):
        for y in (-.78, .78):
            x = s*1.55
            for z in (1.002, 1.921, 2.246):
                p.disc((x, y, z), .065, .082, "bronze", n=12)
                _binding(p, (x, y, z), .065, .069, turns=4)
            # Hold up each corner from inside the working width of the post.
            u = np.linspace(0., 1., 11)
            v = np.array([0., .4, .8, 1.])
            u, v = np.meshgrid(u, v)
            a = 2.196+(y < 0.)*.31
            span = .201 if s < 0. and y > 0. else .437
            x1 = x-s*(span*u+.003)
            z1 = (1.-v)*(1.911+(a-1.911)*np.sqrt(.913*u))+v*a
            flag = point(x1, y+.016*np.sin(pi*u)*v, z1+.094*u*v+.027*u)
            cloth(p, flag, "canvas", .013)
            p.tube(flag[0], .016, "clay", 8)
            p.tube(flag[2], .008, "bronze", 7)
            p.tube(flag[:, -1], .015, "sand", 8)
            tip = flag[-1, -1]
            p.rod(tip, tip+[-s*.023, 0., .111], .015, "bronze")


def turn_rail(p: Kiln):
    """Replace the visible 11 mm gaps between the upright and upper rail
    with bridged ferrules, then carry the loads through thin forged returns.
    The mesh is modelled in the calibrated rail profile, preserving the
    exact four-metre span at each installed uniform scale.
    """
    from .clearance import RAIL
    q = p.place(axes=np.diag(RAIL))
    for x in (-1.88, -.62, .62, 1.88):
        q.tile((x, 0., 1.047), (.142, .139, .097), "bronze", .022, .008)
        q.tile((x, 0., .995), (.128, .123, .03), "brass", .014)
        q.tile((x, 0., .808), (.104, .11, .029), "lagoon", .012)
        for side in (-1, 1):
            plate = q.front(x, 0., 0.).place(axes=np.diag([1., 1., side]))
            keycap(plate, 0., 1.047, .069, .024)
            if abs(x) > 1.:
                # End posts abut the turned handrail on the adjoining span.
                continue
            plate.tile((0., .613, .054), (.064, .183, .023), "bronze", .024, .004, 3)
            plate.tile((0., .613, .063), (.038, .152, .019), "lagoon", .017)
    for x in (-1.25, .0, 1.25):
        for s in (-1., 1.):
            a = path((x+.617*s, 0., .768), (x+.462*s, 0., .77),
                     (x+.525*s, 0., 1.068), (x+.221*s, 0., 1.112), n=15)
            q.tube(a, np.linspace(.028, .018, len(a)), "bronze", 9)
            b = path((x+.617*s, 0., .457), (x+.407*s, 0., .511),
                     (x+.221*s, 0., .708), (x+.033*s, 0., .761), n=13)
            q.tube(b, .013, "brass", 8)
        # Repurposed grips on the exposed top edge.
        for i in (-1., 1.):
            u = x+i*.278
            f = q.place((u, 0., 1.12), axes=frame((1., 0., 0.)))
            f.disc((0., 0., 0.), .064, .103, "bronze", 12)
            _binding(f, (0., 0., 0.), .063, .078, "reed", turns=4)
        q.rod((x-.218, 0., .441), (x+.218, 0., .441), .024, "bronze")
