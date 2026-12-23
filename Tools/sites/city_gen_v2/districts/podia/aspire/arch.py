"""Curtain walls that follow the surveyed taper of the two high shafts."""
from __future__ import annotations

import math

import numpy as np

from ....waterfront_mesh import rect
from .material import ALLOY, BLUE, BRASS, DARK, HONEY, ICE, SLATE
from .skin import strip


def _section(profile, z):
    return tuple(float(np.interp(z, profile[:, 0], column)) for column in profile.T[1:])


def _panel(m, start, end, yaw, width, count, seed, *, accent=False):
    # Tilt into the plane of the measured face. Its recess is backed by
    # a real spandrel at every level, not stacked luminous billboards.
    x, y, z = start
    u, v, h = end
    angle = math.radians(yaw)
    out = (u-x)*math.sin(angle) - (v-y)*math.cos(angle)
    face = m.moved((x+u)*.5, (y+v)*.5, (z+h)*.5, yaw)
    face = face.pitched(math.degrees(math.atan2(out, h-z)))
    height = math.hypot(h-z, out)
    face.box(0., .011, .0, width+.277, .458, height+.012, DARK)
    seat = face.moved(y=-.218)
    strip(seat, 0., width, height-1.054, count, seed)
    if accent:
        face.box(0., -.356, .5*height-.143, width+.318, .75, .314, ALLOY)
        face.box(0., -.71, .5*height-.261, width-.141, .193, .066, HONEY)


def _ribbons(m, profile):
    # Group storeys inside the original eight horizontal movement joints.
    for floor in range(9):
        a, b = 50.+floor*274./9., min(315.77, 50.+(floor+1)*274./9.)
        levels = np.linspace(a+.56, b-.58, 6 if floor < 8 else 5)
        for j, (z, h) in enumerate(zip(levels, levels[1:])):
            c, x, y, _, _ = _section(profile, z)
            d, u, v, _, _ = _section(profile, h)
            key = floor*19+j*11
            # The armoured outer seam already projects from the shell.
            _panel(m, (x+1.071, 0., z), (u+1.071, 0., h), 90.,
                   .721*v, 4, key+127, accent=j==0)
            for side in (-1., 1.):
                _panel(m, (x, side*.568*y, z), (u, side*.568*v, h), 90.,
                       .188*v, 1, key+int(side), accent=j==3)
                yaw = 90.+90.*side
                _panel(m, (c-4.21, side*y, z), (d-4.21, side*v, h), yaw,
                       .244*v, 2, key+int(11*side), accent=j==2)
                _panel(m, (c+6.71, side*y, z), (d+6.71, side*v, h), yaw,
                       2.397, 1, key+66, accent=j==2)

        # The paired metal strings flare a little at each collar. A slim
        # light sits in the reveal, with the original service rib behind.
        for s in (-1., 1.):
            for direction in (-1., 1.):
                sections = []
                lamp = []
                for z, w in ((a+.28, .71), (a+1.56, .434), (b-2.06, .434), (b-.29, .74)):
                    c, x, y, _, _ = _section(profile, z)
                    u = c+2.6+direction*1.427
                    sections.append(rect(u, s*(y+.874), z, w, .566, .132))
                    lamp.append(rect(u, s*(y+1.16), z, .094, .098))
                m.loft(sections, BRASS)
                if s == direction:
                    m.loft(lamp, ICE)
        if floor:
            c, x, y, _, _ = _section(profile, a)
            m.box(x+1.15, .0, a, 1.046, y*.817, .68, BLUE)
            m.box(x+1.702, .0, a, .203, y*.704, .168, BRASS)


def _lightwell(m, profile):
    # Keep the projecting original galleries and their air intakes clear.
    bridges = (56.7, 88., 128., 168., 208., 248., 286., 315.82)
    for i, (lo, hi) in enumerate(zip(bridges, bridges[1:])):
        levels = np.linspace(lo+1.477, hi-(7.529 if i < 6 else .17),
                             5 if i == 0 else 6 if i >= 5 else 7)
        for j, (z, h) in enumerate(zip(levels, levels[1:])):
            x, y = _section(profile, z)[-2:]
            u, v = _section(profile, h)[-2:]
            _panel(m, (x, 0., z), (u, 0., h), -90., 1.59*v, 7, 37*i+3*j,
                   accent=j in (0, len(levels)-2))
        for sign in (-1., 1.):
            fairing, copper = [], []
            for z in levels:
                x, y = _section(profile, z)[-2:]
                fairing.append(rect(x-.23, sign*y*.858, z, 1.07, 1.21, .249))
                copper.append(rect(x-.832, sign*y*.858, z, .194, .251, .054))
            m.loft(fairing, BLUE)
            m.loft(copper, BRASS)


def _coronet(m, roof):
    # A wraparound observation lounge follows the slope of the original
    # brow. Its ends turn back into the carapace behind the side windows.
    def band(z):
        x, y, r = _section(roof, z)
        return 2*(x-r)-2.3-(z-318.)*.463, y

    body, left, right = [], [], []
    for z in (317.6, 318.2, 336., 339.6, 340.31):
        w, y = band(z)
        body.append(rect(0., -y+.812, z, w, 3.481, 1.531, 5))
        for layers, s in ((left, -1.), (right, 1.)):
            layers.append(rect(s*(w*.5-1.328), -y-.647, z, 1.232, 1.341, .391, 3))
    m.loft(body, BLUE, True)
    for trim in (left, right):
        m.loft(trim, ALLOY)
    for j in range(4):
        z = 318.213+j*5.317
        h = z+5.317
        x, y = band(z)
        w, v = band(h)
        _panel(m, (0., -y-.99, z), (0., -v-.99, h), 0., w-4.294, 11, j*23, accent=j==3)
    for z in (317.75, 340.256):
        w, y = band(z)
        m.box(0., -y+.663, z, w+.16, 4.393, .531, BRASS, cut=1.953, segments=5)
    _panel(m, (0., -_section(roof, 380.42)[1], 380.42),
           (0., -_section(roof, 385.72)[1], 385.72), 0., 38.62, 9, 78, accent=True)

    # Preserve the original roundel. A spun bezel, standoffs and three
    # tapered fins on each side continue its shape towards the upper edges.
    rose = m.elevation(0., -22.36, 366.)
    rose.ring(0., 0., 0., 8.26, 8.26, .831, 1.734, BLUE, 56)
    rose.ring(0., 0., .84, 8.33, 8.33, .489, .387, BRASS, 56)
    rose.ring(0., 0., .947, 7.773, 7.773, .156, .283, HONEY, 56)
    for j in range(8):
        bearing = rose.moved(yaw=j*45.)
        bearing.box(7.175, .0, .0, 1.898, .759, 1.11, SLATE, cut=.238, segments=2)
        bearing.box(8.959, .0, .0, 1.909, .312, 1.843, BRASS)
    for side in (-1., 1.):
        for j in range(3):
            frame, edge, brass = [], [], []
            for z, x, breadth in ((345.5, 6., .31), (351., 10., 1.56),
                                   (359., 12., 2.339), (371., 14., 2.218), (377., 17., .486)):
                y = _section(roof, z)[1]
                u = side*(x+3.393*j)
                frame.append(rect(u, -y-.238, z, breadth*1.331, 1.38, .137))
                edge.append(rect(u, -y-.95, z, breadth, .329, .092))
                brass.append(rect(u, -y-1.089, z, breadth*.33, .29))
            m.loft(frame, DARK)
            m.loft(edge, SLATE)
            m.loft(brass, BRASS)


def _crown(m):
    # Fit only the flat part of the crown. Leave the original forward
    # medallion, angled brace, cooling wells and beacon masts exposed.
    roof = np.array(((316., 47., 24.5, 13.), (336., 45.5, 23.75, 12.8),
                     (356., 42.5, 22.25, 12.2), (376., 38., 20., 11.2),
                     (390., 32., 17.25, 9.5)))
    for side in (-1., 1.):
        yaw = 90.+side*90.
        face = m.moved(.0, side*26., 52.113, yaw)
        if side == 1.:
            strip(face, 0., 39., 4.32, 9, 271)
            face.box(.0, -.242, 2.473, 39.9, .657, .291, BRASS)
        _coronet(m.moved(yaw=yaw), roof)
        for z, h in ((316.7, 335.7), (336.36, 355.83), (356.3, 375.79),
                     (376.3, 388.61)):
            x, y, r = _section(roof, z)
            u, v, s = _section(roof, h)
            points = np.linspace(z, h, 5 if z < 376 else 4)
            for j, (a, b) in enumerate(zip(points, points[1:])):
                a1 = _section(roof, a)[0]
                b1 = _section(roof, b)[0]
                _panel(m, (side*a1, 0., a), (side*b1, 0., b), side*90.,
                       1.62*(v-s), 4, 11*j+int(z), accent=j==0)
            for sign in (-1., 1.):
                m.beam((side*(x+.041), sign*(y-r)*.91, z),
                       (side*(u+.041), sign*(v-s)*.91, h),
                       .648, BRASS, .577, n=6)


def refit(m, profiles):
    for sign in (-1., 1.):
        q = m.moved(side=sign)
        _ribbons(q, profiles)
        _lightwell(q, profiles)
    _crown(m)
