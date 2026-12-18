"""Render the working waterfront pads recorded in next_harbour.

All surfaces are in the same file and coordinate frame as the adjoining quay.
The landing surface is a single collision plane. Optical markings, guides and
recess lights stay out of the ship and character collision geometry.
"""

from __future__ import annotations

import math

if __package__:
    from .harbour_slips import decorate_pier
    from .shop_windows import arcade_windows
    from .quay_frontage import decorate_frontage
    from .market_arcade import arcade
    from .wayfinding import lettering
else:
    from harbour_slips import decorate_pier
    from shop_windows import arcade_windows
    from quay_frontage import decorate_frontage
    from market_arcade import arcade
    from wayfinding import lettering


def add_berth(mesh, slots, berth, tile, *, plated=False):
    a = math.radians(berth["yaw_deg"])
    c, s = math.cos(a), math.sin(a)
    x0, y0, z0 = [x - o for x, o in zip(berth["centre"], tile)]
    half = berth["size"] / 2
    edge = half + 10
    concrete = slots["mn_retaining_wall"]
    pearl = slots["mn_sidewalk_curb"]
    asphalt = slots["mn_street_road"]
    metal = slots["mn_rail_deck"]
    graphite = slots["mn_drain_grate"]
    teal, gold = slots["sub_emi_cyan"], slots["sub_emi_warm"]
    yellow = slots["tactile_yellow"]

    def pt(x, y, z):
        return x0 + c*x - s*y, y0 + s*x + c*y, z0 + z

    def quad(points, mat, solid=False):
        mesh.face([pt(*p) for p in points], mat, collide=solid)

    def slab(xa, xb, ya, yb, top, depth, mat, *, slope=0., solid=False):
        upper = [(xa, ya, top), (xb, ya, top), (xb, yb, top+slope), (xa, yb, top+slope)]
        quad(upper, mat, solid)
        if depth > 0:
            lower = [(x, y, z-depth) for x, y, z in upper]
            quad(lower[::-1], mat, solid)
            for i in range(4):
                quad((upper[i-1], lower[i-1], lower[i], upper[i]), mat, solid)

    def octagon(r, cut, z):
        return [(-r+cut, -r, z), (r-cut, -r, z), (r, -r+cut, z), (r, r-cut, z),
                (r-cut, r, z), (-r+cut, r, z), (-r, r-cut, z), (-r, -r+cut, z)]

    def band(inner, outer, slot, solid=False):
        for i in range(len(outer)):
            quad((inner[i-1], outer[i-1], outer[i], inner[i]), slot, solid)

    def circle(r, z, a0=0., sweep=math.tau, steps=80):
        return [(r*math.cos(a0 + sweep*i/steps), r*math.sin(a0 + sweep*i/steps), z)
                for i in range(steps + 1)]

    def arc(r, w, z, a0, sweep, material, steps):
        inside, outside = (circle(r+dr, z, a0, sweep, steps) for dr in (0, w))
        for i in range(steps):
            quad((inside[i], outside[i], outside[i+1], inside[i+1]), material)

    top = octagon(edge, 8, 0.)
    if plated:
        from .harbour_deck import build
        build(mesh, slots, pt, berth)
    else:
        mesh.face([pt(*p) for p in top], asphalt, collide=True)
    sections = [(edge, 0., metal), (edge, -.44, graphite), (edge-.10, -.56, teal),
                (edge-.3, -1.6, concrete), (edge-2., -2.6, graphite)]
    for (r, z, mat), (r2, z2, _) in zip(sections, sections[1:]):
        band(octagon(r, 8, z), octagon(r2, 8, z2), mat, True)
    mesh.face([pt(*p) for p in reversed(octagon(edge-2., 8, -2.6))], graphite)
    band(octagon(edge-3., 7., .018), octagon(edge-.36, 8., .018), pearl)
    band(octagon(edge-3.75, 6., .02), octagon(edge-3.16, 7., .02), graphite)
    band(octagon(edge-4.12, 6., .022), octagon(edge-3.98, 6., .022), yellow)
    arc(half - .6, .22, .023, 0, math.tau, pearl, 96)
    arc(half * .3, .12, .024, 0, math.tau, pearl, 48)
    # Radial taxi guides and calibrated lead-in bars. Gaps on the two axes
    # make the center visible when the player comes down from orbit.
    for i in range(32):
        a = math.tau*i/32
        arc(half, .28, .028, a+.023, .142, teal if i % 4 == 0 else pearl, 4)
        if i % 8 != 0:
            arc(half + .52, 1.05 if i % 2 == 0 else .46, .024, a-.005, .010, yellow, 1)
    for sign in (-1., 1.):
        for k in range(5):
            x = sign*(2.4+k*.7)
            slab(x-.18, x+.18, half+1.2, half+3.8, .028, 0., pearl)
        slab(sign*2.-.12, sign*2.+.12, half + .75, edge, .04, 0., yellow)
        for y in range(-int(edge)+11, int(edge)-9, 5):
            x = sign*(edge - 1.5)
            slab(x-.45, x+.45, y-.5, y+.5, .045, 0., graphite)
            slab(x-.20, x+.20, y-.25, y+.25, .057, 0., gold)
    for i in range(4):
        t = i * math.pi * .5
        d, e = math.cos(t), math.sin(t)
        quad([(d*u-e*v, e*u+d*v, .031) for u, v in
              ((.3, -.075), (half*.26, -.075), (half*.26, .075), (.3, .075))], pearl)
    # Four tapered pier feet and chunky diagonal haunches.
    for x in (-edge*.60, edge*.60):
        for y in (-edge*.60, edge*.60):
            slab(x-2.1, x+2.1, y-2.1, y+2.1, -2.4, 26., concrete, solid=True)
            slab(x-3., x+3., y-3., y+3., -2.42, .9, metal, solid=True)

    # The central gangway meets the same retaining-wall opening as before.
    rise = round(berth["centre"][2]-berth["origin"][2],3)
    y0_bridge, y1_bridge = edge-.04, edge + 35.4
    for sign in (-1., 1.):
        xx = sign * 4.75
        slab(xx-.62, xx+.62, y0_bridge, y1_bridge, .17, 1.52, graphite, slope=-rise, solid=True)
        slab(xx-.15, xx+.15, y0_bridge, y1_bridge, 1.13, .12, metal, slope=-rise, solid=True)
        slab(xx-.065, xx+.065, y0_bridge, y1_bridge, 1.16, .035, teal, slope=-rise)
        for k in range(11):
            f = (k+.25)/11
            y = y0_bridge + (y1_bridge - y0_bridge)*f
            slab(xx-.13, xx+.13, y-.13, y+.13, 1.10-rise*f, 1.1, metal, solid=True)
        lane = sign * 2.
        slab(lane-.12, lane+.12, y0_bridge, y1_bridge, .035, 0., yellow, slope=-rise)
        for k in range(7):
            y = y0_bridge+3.+k*5
            x = sign * 3.55
            z = 0.04 - rise*(y-y0_bridge)/(y1_bridge-y0_bridge)
            slab(x-.15, x+.15, y-.48, y+.48, z, 0., teal)
    slab(-4.26, 4.26, y0_bridge, y1_bridge, .01, 1.34, pearl, slope=-rise, solid=True)
    # Arch at the landward end. Keep a 4.2 m minimum clearance above the
    # walkway for arrivals, staff and the third-person camera.
    for y in (edge+27., edge+32.):
        dz = (rise-.55)*(y-y0_bridge)/(y1_bridge-y0_bridge)
        for x in (-4.76, 4.76):
            slab(x-.32, x+.32, y-.52, y+.52, 4.52-dz, 5.2, pearl, solid=True)
            slab(x-.16, x+.16, y-.56, y-.52, 3.16-dz, 2.36, gold)
        slab(-5.14, 5.14, y-.55, y+.55, 4.77-dz, .60, graphite, solid=True)
        slab(-3.70, 3.70, y-.59, y-.55, 4.70-dz, .07, teal)

        label = f'{berth["number"]:02d}  {berth["label"].upper()}'
        lettering(mesh, lambda u, h: pt(u, y-.575, 4.41-dz+h), label, 6.9, .245, pearl)
        lettering(mesh, lambda u, h: pt(-u, y+.575, 4.41-dz+h), label, 6.9, .245, pearl)

    decorate_pier(mesh, slots, berth, pt, plated=plated)

def add_market(mesh, slots, market, tile):
    """Promenades, braced supports, continuous curbs and sheltered ferry links."""
    x0, y0, z0 = [a-o for a, o in zip(market["origin"], tile)]
    side = market["side"]
    yaw = math.radians(market["yaw_deg"])
    c, s = math.cos(yaw), math.sin(yaw)
    stone, pearl = slots["mn_plaza_terrace"], slots["mn_sidewalk_curb"]
    dark, alloy = slots["mn_drain_grate"], slots["mn_rail_deck"]
    copper, teal = slots["mer_gold_trim"], slots["sub_emi_cyan"]
    amber = slots["sub_emi_warm"]

    def pt(x, y, z):
        return x0 + side*c*x - s*y, y0 + side*s*x + c*y, z0+z

    def plate(xa, xb, ya, yb, z, material, depth=0., solid=False):
        cap = [pt(xa, ya, z), pt(xb, ya, z), pt(xb, yb, z), pt(xa, yb, z)]
        if side < 0:
            cap.reverse()
        mesh.face(cap, material, collide=solid)
        if depth:
            bottom = [(x, y, h-depth) for x, y, h in cap]
            mesh.face(bottom[::-1], material, collide=solid)
            for k in range(4):
                mesh.face((cap[k-1], bottom[k-1], bottom[k], cap[k]), material, collide=solid)

    plate(42., 149., -9., 56., .08, stone, 1.95, True)
    plate(41.6, 42.7, 12., 33., .103, pearl, .25, True)
    arcade(mesh, slots, market, tile, pt, plate)
    decorate_frontage(mesh, slots, market, pt)
    arcade_windows(mesh, slots, market, pt)
    # A deep fascia, perimeter band and individually grounded pier feet.
    for y in (-9., 56.):
        plate(42., 149., y-.18, y+.18, -.35, dark, .97)
        plate(42., 149., y-.24, y+.24, -.51, teal, .065)
        for k in range(12):
            x = 43.+k*9.4
            plate(x, x+1.23, y-.32, y+.32, .12, pearl, 2.06)
    for x in (49., 73., 97., 121., 143.):
        for y in (-5., 25., 51.):
            plate(x-2., x+2., y-2., y+2., -1.8, stone, 26., True)
            plate(x-2.9, x+2.9, y-2.9, y+2.9, -1.82, alloy, .74)
    # Two long inset runs of stone, bronze and smoked metal. Detached
    # lighting bars pace the walk alongside the trees and bistro tables.
    plate(42.4, 148.6, 21.6, 28.4, .10, pearl)
    for sign in (-1., 1.):
        y = 25 + sign*3.55
        plate(42.5, 148., y-.15, y+.15, .105, dark)
        plate(42.5, 148., y-.034, y+.034, .113, copper)
        for k in range(26):
            x = 43. + k*4.
            if sign > 0:
                plate(x, x+.038, 21.62, 28.38, .114, alloy)
            plate(x+.06, x+1.21, y-.04, y+.04, .122, amber)
    for a, b in ((42., 148.7),):
        plate(a, b, -9., -8.64, 1.03, pearl, .98, True)
        plate(a, 131.7, 55.64, 56., 1.03, pearl, .98, True)
        plate(140.3, b, 55.64, 56., 1.03, pearl, .98, True)
    plate(148.64, 149., -9., 56., 1.03, pearl, .98, True)
    # Wayfinding portal above the outer end, with two slender brass posts.
    for x in (132., 140.):
        plate(x-.22, x+.22, 49., 50., 4.3, dark, 4.26, True)
        plate(x-.10, x+.10, 48.93, 49., 3.2, copper, 2.5)
    plate(131.7, 140.3, 48.9, 50.1, 4.46, dark, .64, True)
    plate(132., 140., 48.8, 48.91, 3.94, teal, .052)
    lettering(mesh, lambda u, v: pt(136+side*u, 48.865, 4.18+v),
              "CAPITOL" if side < 0 else "METRO", 5.6, .32, pearl)
    # Return to dry land along a sloping public pier.
    a = pt(136., 55.84, .099)
    b = tuple(v-o for v, o in zip(market["bridge_end"], tile))
    b = (b[0]-.3*s, b[1]+.3*c, b[2]+.019)
    for i, (lo, hi) in enumerate(((-4., 4.), (-4.23, -3.9), (3.9, 4.23))):
        def corner(point, w, dz):
            return point[0]+c*w, point[1]+s*w, point[2]+dz
        h = 1.0 if i else 0.
        cap = [corner(a, lo, h), corner(a, hi, h), corner(b, hi, h), corner(b, lo, h)]
        mesh.face(cap, alloy if i else pearl)
        lower = [(x, y, z-h-1.35) for x, y, z in cap]
        for k in range(4):
            mesh.face((cap[k-1], lower[k-1], lower[k], cap[k]), dark)
        if i:
            mesh.face([corner(a, lo+.10, h+.02), corner(a, hi-.10, h+.02),
                       corner(b, hi-.10, h+.02), corner(b, lo+.10, h+.02)], teal, collide=False)
