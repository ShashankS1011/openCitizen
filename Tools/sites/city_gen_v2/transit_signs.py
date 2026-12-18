"""Three-dimensional departure displays and a schematic Coast Line map.

The station numbers and destination names come from the same fare readers
used for gameplay. Lettering is real two-sided street furniture at metre
scale. A map or fascia requires no unique texture or material instance.
"""
from __future__ import annotations

import math

if __package__:
    from .wayfinding import lettering
else:
    from wayfinding import lettering


class Enamel:
    def __init__(self, mesh, slots, item, tile):
        self.mesh = mesh
        self.x, self.y, self.z = [v-u for v, u in zip(item["base"], tile)]
        a = math.radians(item["yaw_deg"])
        self.c, self.s = math.cos(a), math.sin(a)
        self.slate = slots["mn_drain_grate"]
        self.brass = slots["mer_gold_trim"]
        self.ivory = slots["mn_sidewalk_curb"]
        self.blue = slots["sub_emi_cyan"]
        self.orange = slots["sub_emi_warm"]
        self.steel = slots["mn_rail_deck"]

    def local(self, u, v, h):
        return (self.x + u*self.c - v*self.s, self.y + u*self.s + v*self.c, self.z+h)

    def plate(self, x, z, w, h, metal, y=0., back=.05, r=.025, solid=False):
        w, h = w*.5, h*.5
        r = min(r, w*.65, h*.65)
        ring = ((-w+r, -h), (w-r, -h), (w, -h+r), (w, h-r),
                (w-r, h), (-w+r, h), (-w, h-r), (-w, -h+r))
        front = [self.local(x+u, y, z+v) for u, v in ring]
        self.mesh.face(front, metal, collide=solid)
        if back > y:
            rear = [self.local(x+u, back, z+v) for u, v in ring]
            self.mesh.face(rear[::-1], metal, collide=solid)
            for i in range(len(front)):
                self.mesh.face((front[i-1], rear[i-1], rear[i], front[i]), metal, collide=solid)

    def rod(self, x, radius, bottom, top, metal, y=.08, solid=False):
        self.plate(x, (bottom+top)*.5, radius*2., top-bottom, metal, y-radius, y+radius,
                   r=.006, solid=solid)

    def face(self, points, metal, depth=-.04):
        self.mesh.face([self.local(x, depth, z) for x, z in points], metal, collide=False)

    def line(self, a, b, radius, metal, depth=-.04):
        dx, dy = b[0]-a[0], b[1]-a[1]
        norm = max(.001, math.hypot(dx, dy))
        x, y = -dy*radius/norm, dx*radius/norm
        self.face([(a[0]-x, a[1]-y), (b[0]-x, b[1]-y),
                   (b[0]+x, b[1]+y), (a[0]+x, a[1]+y)], metal, depth)

    def text(self, title, x, z, w, h, metal, depth=-.048):
        lettering(self.mesh, lambda u, v: self.local(x+u, depth, z+v), title, w, h, metal, style="transit")

    def frame(self, z, w, h, accent, solid=False):
        self.plate(0., z, w, h, self.steel, .0, .13, r=.065, solid=solid)
        self.plate(0., z, w-.045, h-.045, self.slate, -.027, .002, r=.045)
        self.plate(0., z+h*.5-.041, w-.14, .016, accent, -.034, -.034)


def fare_sign(panel, item):
    # Anchor the columns to the existing ticket turnstiles in the source
    # geometry. Leave clear headroom on both sides of the gate.
    kind = item["mount"]
    width, height, level, base = {
        "subway": (1.72, .55, 2.75, 1.01),
        "tram": (1.16, .46, 2.62, 1.06),
        "kiosk": (2.07, .60, 2.55, 2.00),
    }[kind]
    accent = panel.orange if item["express"] else panel.blue
    if kind == "kiosk":
        for side in (-1., 1.):
            panel.rod(side*.50, .045, base, level+.17, panel.steel, .25)
        panel.plate(0., level, 1.32, .22, panel.slate, .115, .31)
        # At arm's length the overhead header is above the player's field
        # of view. Repeat this kiosk's actual service over its two screens.
        panel.frame(1.865, 1.085, .194, accent)
        panel.text(item["service"][:2] + "   " + item["name"], 0., 1.848, .98, .078, accent)
    else:
        panel.rod(0., .058, base, level+.1, panel.steel, .17)
        panel.rod(0., .022, base+.05, level-.25, accent, .103)
        # Each turnstile has a smaller eye-level display and a contact pad.
        panel.frame(1.497, .508, .351, accent)
        panel.text(item["name"], 0., 1.537, .451, .060, panel.ivory)
        panel.text(item["service"], 0., 1.423, .402, .046, accent)
        panel.plate(0., 1.204, .165, .134, panel.slate, -.013, .133)
        for j in range(3):
            x = .042*j-.042
            panel.line((x-.007, 1.177), (x+.007, 1.231), .0055, accent)
    panel.frame(level, width, height, accent)
    panel.text(item["name"], 0., level+.056, width-.16, height*.34, accent)
    panel.text(item["service"], .0, level-height*.26, width-.22, height*.16, panel.ivory)
    for sign in (-1., 1.):
        panel.plate(sign*(width*.5-.10), level-height*.26, .07, .027,
                    accent, -.045, -.045)


def portal_sign(panel, item):
    for sign in (-1., 1.):
        panel.rod(sign*3.5, .058, 3.85, 4.41, panel.steel)
    panel.frame(3.85, 8.15, .78, panel.blue)
    panel.text(item["name"], .54, 3.84, 6.32, .39, panel.ivory)
    panel.text(item["code"], -3.34, 3.84, .96, .41, panel.blue)
    panel.line((-2.72, 3.58), (-2.72, 4.12), .014, panel.brass)


# Expand the downtown cluster and compress long express legs for legibility.
# The nodes follow the physical clockwise arrangement around Crescent Bay.
DIAGRAM = {
    "crown_quay": (0., -.81), "downtown_waterfront": (.30, -.55),
    "foundry": (.62, -.55), "foundry_docks": (.88, -.79),
    "starport_east": (.92, -.1), "starport": (.66, .02), "river_north": (.78, .59),
    "uptown_east": (.38, .76), "grand_central": (.32, .14), "uptown_north": (.09, .40),
    "hillside": (-.22, .42), "north_hills": (-.49, .70), "west_ridge": (-.76, .18),
    "west_cove": (-.94, -.41), "harbor_quay": (-.68, -.73), "midtown_west": (-.50, -.29),
    "midtown_south": (-.30, -.53), "neon_market": (-.18, .04), "capitol": (.02, -.32),
}


def coast_map(panel, item):
    # Low bronze feet straddle the illuminated inset enamel map.
    for side in (-1., 1.):
        x = side*2.46
        panel.plate(x, .095, .69, .21, panel.slate, -.22, .43, solid=True)
        panel.plate(x, .216, .57, .052, panel.brass, -.18, .40)
        panel.rod(x, .122, .20, 2.2, panel.steel, .18, solid=True)
        panel.rod(x, .04, .24, 1.2, panel.orange, .014)
    panel.frame(1.94, 6.48, 2.53, panel.blue, solid=True)
    panel.line((.43, .87), (.43, 3.), .012, panel.brass)
    panel.text("PORT MERIDIAN", -1.32, 2.925, 3.1, .21, panel.ivory)
    west = item["west"]
    panel.text("WEST COAST" if west else "EAST COAST", 1.82, 2.93, 2.36, .19, panel.blue)
    stops = item["stations"]
    sequence = [0] + (list(range(len(stops)-1, len(stops)//2, -1))
                      if west else list(range(1, len(stops)//2 + 1)))
    for j, index in enumerate(sequence):
        h = 2.64 - j*.187
        material = panel.orange if j == 0 else panel.ivory
        panel.text(f"{index+1:02d}", .87, h, .33, .120, panel.blue if j else panel.orange)
        panel.text(stops[index]["name"], 2.10, h, 1.80, .126, material)
    coords = [(1.52*u - 1.34, 1.78 + 1.04*v) for u, v in
              (DIAGRAM[s["key"]] for s in stops)]
    for i, p in enumerate(coords):
        q = coords[(i+1) % len(coords)]
        material = panel.blue if i in sequence and (i+1) % len(coords) in sequence else panel.steel
        panel.line(p, q, .018, material)
    # The two direct express services from Crown Quay cross the local loop.
    for j, stop in enumerate(stops):
        if stop["key"] not in ("neon_market", "starport"):
            continue
        x, y = coords[0]
        dx, dy = coords[j][0] - x, coords[j][1] - y
        for n in range(0, 10, 2):
            panel.line((x+dx*n*.1, y+dy*n*.1), (x+dx*(n+1)*.1, y+dy*(n+1)*.1),
                       .012, panel.brass, -.043)
    for i, (x, y) in enumerate(coords):
        accent = panel.orange if i == 0 else panel.blue if i in sequence else panel.ivory
        panel.plate(x, y, .209, .154, accent, -.051, -.051, r=.049)
        panel.plate(x, y, .187, .133, panel.slate, -.055, -.055, r=.047)
        panel.text(f"{i+1:02d}", x, y, .160, .088, panel.ivory, -.061)


def add_sign(mesh, slots, item, origin):
    panel = Enamel(mesh, slots, item, origin)
    if item["mount"] == "map":
        coast_map(panel, item)
    elif item["mount"] == "portal":
        portal_sign(panel, item)
    else:
        fare_sign(panel, item)
