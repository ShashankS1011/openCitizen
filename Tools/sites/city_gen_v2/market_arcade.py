"""Open-air, barrel-vaulted arcades on the east and west market piers."""

from __future__ import annotations

import math

if __package__:
    from .transit_signs import Enamel
else:
    from transit_signs import Enamel


# Align each bay with a real pair of shops. Piers stay either side of the
# public 6.8 m aisle and out of the 16 perpendicular entrance approaches.
BAYS = (43.6, 64.6, 87.5, 109.5, 131.1)
FOOT = 3.49
SPRING = 4.21
RISE = 2.18


def headers(mesh, slots, market, tile, pt):
    side = market["side"]
    for i, x in enumerate(BAYS):
        # A panel has two independent faces. Turning around reverses the
        # physical left/right order of the signs on the two sides of the aisle.
        for travel in (-1., 1.):
            base = [v+o for v, o in zip(pt(x-.094*travel, 25., 0.), tile)]
            sign = Enamel(mesh, slots, {"base": base, "yaw_deg": market["yaw_deg"] - travel*side*90.}, tile)
            accent = sign.blue if side == 1 else sign.orange
            sign.frame(4.68, 5.48, .73, accent)
            for sign_x in (-1., 1.):
                sign.rod(1.87*sign_x, .044, 4.98, 6.05, sign.steel)
                sign.rod(1.87*sign_x, .018, 5.05, 5.79, sign.brass, .033)
            j = i if travel > 0 else i-1
            if j < 0 or j == len(BAYS)-1:
                title = "CROWN QUAY     BERTH 01" if j < 0 else "COAST LINE     CITY WALK"
                sign.text(title, 0., 4.68, 4.91, .251, sign.ivory)
                continue
            for hand in (-1, 1):
                row = market["shops"][j + (4 if hand*side*travel < 0 else 0)]
                sign.text(row["code"], hand*1.20, 4.83, .72, .128, accent)
                sign.text(row["label"], hand*1.20, 4.56, 1.94, .204, sign.ivory)
                x0 = hand*2.47
                for slope in (-.12, .12):
                    sign.line((x0-.14*hand, 4.65+slope), (x0, 4.65), .018, accent)
            sign.line((0., 4.38), (0., 4.94), .017, sign.brass)


def arcade(mesh, slots, market, tile, pt, plate):
    if "shops" not in market:
        return
    dark, silver = slots["mn_drain_grate"], slots["mn_rail_deck"]
    trim, stone = slots["mer_gold_trim"], slots["mn_sidewalk_curb"]
    accent = slots["sub_emi_cyan" if market["side"] > 0 else "sub_emi_warm"]

    def face(loop, mat, solid):
        mesh.face(loop if market["side"] > 0 else loop[::-1], mat, collide=solid)

    def rib(x, stations, width, depth, radius, material, solid=False):
        # Sweep a complete rectangular section. Consistent winding on both
        # mirrored wings matters for the skylit upper face and the soffit.
        previous = None
        for a, z in stations:
            u, v = math.sin(a), math.cos(a)
            ring = [pt(x+width*dx, 25.+(FOOT+radius+r*depth)*u, z + (RISE+radius+r*depth)*v)
                    for dx, r in ((-1., -1.), (1., -1.), (1., 1.), (-1., 1.))]
            if previous is None:
                face(ring, material, solid)
            else:
                for j in range(4):
                    face([previous[j-1], ring[j-1], ring[j], previous[j]], material, solid)
            previous = ring
        face(previous[::-1], material, solid)

    path = [(-math.pi*.5, .16)]
    path.extend((math.pi*(i/18.-.5), SPRING) for i in range(19))
    path.append((math.pi*.5, .16))
    for i, x in enumerate(BAYS):
        rib(x, path, .194, .143, 0., dark, True)
        rib(x, path, .089, .023, -.149, accent)
        for side in (-1., 1.):
            rib(x+side*.17, path, .032, .175, 0., trim)
            y = 25.+side*FOOT
            plate(x-.289, x+.289, y-.255, y+.255, .54, stone, .48, True)
            plate(x-.265, x+.265, y-.223, y+.223, .67, trim, .147)
            plate(x-.227, x+.227, y-.214, y+.214, 3.43, silver, .53)
            for h in (2.89, 3.41):
                plate(x-.239, x+.239, y-.221, y+.221, h, trim, .058)
        if i == len(BAYS)-1:
            continue
        right = BAYS[i+1]
        # Cantilevered louvres on either side leave the nave open. Daylight
        # falls in short pools along the walk, with a wide gap over each
        # shop crossing, so pedestrians can still read the skyline above.
        for side in (-1., 1.):
            for n, (dy, z) in enumerate(((3.49, 4.26), (2.89, 5.44), (1.75, 6.10))):
                y = 25.+side*dy
                plate(x, right, y-.084, y+.084, z+.09, silver, .20, True)
                if n == 1:
                    plate(x, right, y-.035, y+.035, z-.10, accent, .022)
            for start, direction in ((x, 1.), (right, -1.)):
                for k in range(6):
                    axis = start + direction*(.88 + .73*k)
                    strip = [(side*(.51+n*(math.pi*.5-.51)/7.), SPRING) for n in range(8)]
                    rib(axis, sorted(strip), .202, .046, .01, stone if k % 3 else trim)
    headers(mesh, slots, market, tile, pt)
