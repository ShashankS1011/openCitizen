"""The Shrike's cockpit: the seat, side consoles with stick and throttle, the instrument binnacle
with its three flight displays, pedals, and the shelf behind the seat."""

import random

from mathutils import Vector

from fighter_kit import (BEZEL_OUT, DISPLAY_ASPECT, DISPLAY_PROUD, Facet, V, bar, box, cyl, fastener, flight_display, grouped,
                         hexa, lamp, lerp, loft_solid, mirrored, pipe, placed, prism, revolve, spread, switch_bank)
from fighter_hull import cockpit_inner_ring
from fighter_plan import DECK_U, EYE, FRAME_DEPTH, OUTER, S_AFT, S_BASE, S_HOOP, SEAT_F, SEAT_RISE, ring_at

# The three flight displays the game draws on. Each is one flat rectangle, 1.6 : 1, that squarely
# faces the pilot's eye: its middle lies `distance` metres from the eye along the line `azimuth`
# degrees right of straight ahead and `down` degrees below the horizon. They sit between what the
# nose and the sills hide anyway and the bottom of the game camera's picture (84 degrees across,
# 16:9, looking straight ahead: 26.9 degrees down in the middle, about 26 at the side displays).
DISPLAY_SPECS = {   # slot: (azimuth, down, distance of the panel face from the eye, height of the picture)
    "display_left": (-15.6, 21.74, 1.24, 0.152),
    "display_centre": (0.0, 21.5, 1.23, 0.228),
    "display_right": (15.6, 21.74, 1.24, 0.152),
}

DESCRIPTION = {
    "f": [OUTER[S_HOOP][0], OUTER[S_BASE][0]], "r": [-0.70, 0.70], "u": [0.0, 1.72],
    "note": "the tub from the bulkhead behind the seat to the wall under the windscreen; it narrows forward (half-width 0.70 at the "
            "seat, 0.45 at the front wall). Behind the bulkhead a shelf at u = %.2f runs back under the rear pane to f = %.2f" % (DECK_U, OUTER[S_AFT][0]),
}


def tub_half_width(f, tub):
    """Inside half-width of the tub's floor at station f."""
    rings = tub.rings
    for a, b in zip(rings, rings[1:]):
        if a[2][0] <= f <= b[2][0]:
            return lerp(a[2][1], b[2][1], (f - a[2][0]) / (b[2][0] - a[2][0]))
    return rings[0][2][1] if f < rings[0][2][0] else rings[-1][2][1]


def inner_sill(f):
    """The inside edge of the canopy sill at station f."""
    return cockpit_inner_ring([V(f, r, u) for r, u in ring_at(f)], 0.20, FRAME_DEPTH)[4]


def pilot_seat():
    """An ejection seat facing local F, standing on the floor at the local origin (the middle of
    the seat pan). The cushion top is 0.49 above the local origin, as on the Wyvern's flight seat."""
    for r in (-0.19, 0.19):
        box((-0.40, r - 0.03, 0.0), (0.26, r + 0.03, 0.045), "metal_dark")
    box((-0.22, -0.17, 0.045), (0.12, 0.17, 0.34), "metal_dark")
    box((-0.27, -0.25, 0.34), (0.27, 0.25, 0.40), "metal_bare")
    box((-0.25, -0.23, 0.40), (0.27, 0.23, 0.49), "seat_fabric", kind="soft")
    for r in (-1, 1):
        box((-0.25, r * 0.19, 0.44), (0.25, r * 0.26, 0.54), "seat_fabric", kind="soft")
        box((-0.30, r * 0.26, 0.30), (0.22, r * 0.285, 0.52), "metal_dark")              # the pan's side plates
    # Back: a hard shell with a padded face, leaning back a little, on two launch rails.
    back = [V(-0.24, 0, 0.42), V(-0.35, 0, 0.42), V(-0.52, 0, 1.22), V(-0.41, 0, 1.22)]
    prism([p + Vector((0, -0.26, 0)) for p in back], (0, 0.52, 0), "metal_dark")
    pad = [V(-0.20, 0, 0.50), V(-0.25, 0, 0.50), V(-0.42, 0, 1.16), V(-0.36, 0, 1.16)]
    prism([p + Vector((0, -0.21, 0)) for p in pad], (0, 0.42, 0), "seat_fabric", kind="soft")
    for r in (-1, 1):
        prism([p + Vector((0.02, r * 0.20 - 0.035, 0)) for p in pad], (0, 0.07, 0), "seat_fabric", kind="soft")
        bar(V(-0.40, r * 0.22, 0.05), V(-0.585, r * 0.22, 1.50), 0.05, 0.07, "metal_bare", up=(1, 0, 0))
        # Harness straps over the shoulders.
        hexa([V(-0.375, r * 0.10 - 0.025, 1.15), V(-0.375, r * 0.10 + 0.025, 1.15), V(-0.348, r * 0.10 + 0.025, 1.15), V(-0.348, r * 0.10 - 0.025, 1.15),
              V(-0.22, r * 0.07 - 0.025, 0.52), V(-0.22, r * 0.07 + 0.025, 0.52), V(-0.193, r * 0.07 + 0.025, 0.52), V(-0.193, r * 0.07 - 0.025, 0.52)], "hazard", kind="raw")
    # Headrest box with a pad, and the canopy breaker spikes on top.
    box((-0.60, -0.17, 1.20), (-0.42, 0.17, 1.47), "metal_dark")
    box((-0.44, -0.14, 1.24), (-0.385, 0.14, 1.44), "seat_fabric", kind="soft")
    for r in (-0.12, 0.12):
        prism([V(-0.58, r - 0.012, 1.47), V(-0.46, r - 0.012, 1.47), V(-0.52, r - 0.012, 1.54)], (0, 0.024, 0), "metal_bare", kind="fine")
    # The firing handle between the knees.
    for r in (-0.045, 0.045):
        cyl((0.245, r, 0.44), (0.285, r, 0.505), 0.009, "hazard", n=8)
    cyl((0.285, -0.058, 0.505), (0.285, 0.058, 0.505), 0.013, "hazard", n=10)
    box((0.20, -0.06, 0.40), (0.27, 0.06, 0.45), "metal_dark", kind="fine")


def side_stick():
    """The flight stick: a base plate, a rubber gaiter and a grip with a head. Local origin on the console top."""
    cyl((0, 0, 0), (0, 0, 0.022), 0.052, "metal_dark", n=14)
    profile = []
    for k in range(3):
        profile += [(0.022 + k * 0.022, 0.040 - k * 0.006), (0.033 + k * 0.022, 0.048 - k * 0.006)]
    revolve((0, 0, 0), (0, 0, 1), [(0.02, 0.0)] + profile + [(0.09, 0.024), (0.095, 0.0)], "rubber", n=12)
    cyl((0, 0, 0.085), (0.035, 0, 0.215), 0.021, "rubber", n=10)
    box((0.012, -0.024, 0.20), (0.068, 0.024, 0.245), "metal_dark", kind="fine")
    box((0.030, -0.011, 0.245), (0.050, 0.011, 0.252), "light_red", kind="raw")
    cyl((0.010, -0.024, 0.225), (0.010, -0.034, 0.225), 0.009, "metal_bare", n=8, kind="raw")


def throttle():
    """The throttle quadrant: a slotted plate and a lever with a cross grip. Local origin on the console top."""
    box((-0.13, -0.055, 0.0), (0.13, 0.055, 0.012), "metal_bare", kind="fine")
    box((-0.105, -0.008, 0.012), (0.105, 0.008, 0.0135), "decal_dark", kind="raw")
    for f in (-0.09, 0.0, 0.09):
        box((f - 0.003, -0.04, 0.012), (f + 0.003, -0.016, 0.0132), "decal_dark", kind="raw")
    box((0.018, -0.012, 0.012), (0.046, 0.012, 0.12), "metal_dark", kind="fine")
    cyl((0.032, -0.048, 0.125), (0.032, 0.048, 0.125), 0.021, "rubber", n=10)
    cyl((0.032, 0.048, 0.125), (0.032, 0.056, 0.125), 0.012, "light_red", n=8, kind="raw")


def build_binnacle(rng, tub):
    """The instrument binnacle: a panel that wraps round the pilot under the windscreen, in five
    flat faces. The middle three each carry a flight display and squarely face the pilot's eye;
    the two wings sweep back to the walls. A hood runs along the top edge, and behind it the glare
    shield falls away to the foot of the windscreen. Everything stays below what the nose and the
    sills already hide from the pilot (check_binnacle measures it). Built for the right-hand side
    and mirrored, but for the body and the picture faces."""
    faces = {slot: Facet.facing_eye(azimuth, down, distance) for slot, (azimuth, down, distance, _) in DISPLAY_SPECS.items()}
    centre, side = faces["display_centre"], faces["display_right"]
    h0, h1 = DISPLAY_SPECS["display_centre"][3], DISPLAY_SPECS["display_right"][3]
    w0, w1 = h0 * DISPLAY_ASPECT, h1 * DISPLAY_ASPECT

    # The outline of the panel. The centre face is a rectangle: the display, a strip of keys under
    # it, and a narrow bezel. Each side face runs from the crease it shares with the centre face,
    # tapering to the height its own smaller display needs. Each wing tapers on to the wall.
    top0, bottom0 = h0 / 2 + 0.005, -(h0 / 2 + 0.040)
    top1, bottom1 = h1 / 2 + 0.004, -(h1 / 2 + 0.038)
    edge1 = w1 / 2 + 0.017
    a_top, a_bottom = centre.crease(side, top0), centre.crease(side, bottom0)
    b_top, b_bottom = side.at(edge1, top1), side.at(edge1, bottom1)
    sill = inner_sill(0.42)
    wall_top = V(0.42, sill[1] - 0.012, sill[2] - 0.035)        # where the wing's top edge meets the wall, just under the sill
    normal = side.up.cross(wall_top - b_top)
    if normal.dot(Vector(EYE) - b_top) < 0.0:
        normal = -normal
    wing = Facet((b_top + b_bottom) / 2, normal, normal.cross(side.up))     # x runs from the crease out to the wall
    half = (b_top - b_bottom).length / 2
    reach, wall_y = wing.flat(wall_top)
    wing_top = lambda x: lerp(half, wall_y, x / reach)
    wing_bottom = lambda x: lerp(-half, wall_y - 0.10, x / reach)
    c_top, c_bottom = wing.at(reach + 0.03, wing_top(reach + 0.03)), wing.at(reach + 0.03, wing_bottom(reach + 0.03))    # 3 cm into the wall

    # The body: one solid through a section at each crease. Round each section: the foot of the
    # panel, its top, out to the lip of the hood, over the lip, back along the brow, down the glare
    # shield to the foot of the windscreen (or into the wall), and down the back.
    def section(bottom, top, facets, far_top, far_bottom, brow=0.06, hood=0.026):
        n = sum((f.normal for f in facets), Vector()).normalized()
        up = sum((f.up for f in facets), Vector()).normalized()
        lip = top + n * hood
        return [bottom, top, lip, lip + up * hood * 0.23, lip + up * hood * 0.15 - n * (hood + brow), far_top, far_bottom]

    front = OUTER[S_BASE][0] - 0.03
    sections = [section(a_bottom, a_top, (centre, side), V(front, 0.15, 0.605), V(front, 0.15, 0.30)),
                section(b_bottom, b_top, (side, wing), V(front, 0.41, 0.575), V(front, 0.41, 0.30), hood=0.016),
                section(c_bottom, c_top, (wing,), wall_top + Vector((0.05, 0.03, -0.02)), wall_top + Vector((0.02, 0.025, -0.11)), brow=0.0)]
    other_side = lambda p: Vector((p[0], -p[1], p[2]))
    with mirrored(False):
        loft_solid([[other_side(p) for p in ring] for ring in reversed(sections)] + sections,
                   lambda station, edge: "metal_dark" if edge == 2 else "interior_dark", kind="hard")

    # The picture faces, and the centre face's bezel, keys and knobs.
    key_y0 = -(h0 / 2 + 0.021)
    with mirrored(False):
        for slot, face in faces.items():
            height = DISPLAY_SPECS[slot][3]
            flight_display(face, slot, height * DISPLAY_ASPECT, height)
        centre.block(-(w0 / 2 + 0.010), w0 / 2 + 0.010, bottom0 + 0.006, top0 + 0.002, -0.004, BEZEL_OUT, "metal_dark", kind="hard")
        centre.keys(spread(-0.135, 0.135, 8), key_y0, BEZEL_OUT, rng, size=(0.022, 0.014))
        for x in (-0.172, 0.172):
            centre.knob(x, key_y0, BEZEL_OUT, radius=0.009, height=0.014)

    # Each side face: bezel and keys, a row of warning lights in the corner over the display, and
    # a selector in the corner under it.
    bezel_top, bezel_bottom = h1 / 2 + 0.003, -(h1 / 2 + 0.033)
    side.block(-(w1 / 2 + 0.010), w1 / 2 + 0.010, bezel_bottom, bezel_top, -0.004, BEZEL_OUT, "metal_dark", kind="hard")
    side.keys(spread(-0.092, 0.092, 6), -(h1 / 2 + 0.018), BEZEL_OUT, rng, size=(0.020, 0.012))
    (xt, yt), (xb, yb) = side.flat(a_top), side.flat(a_bottom)
    line_top = lambda x: lerp(yt, top1, (x - xt) / (edge1 - xt))
    line_bottom = lambda x: lerp(yb, bottom1, (x - xb) / (edge1 - xb))
    x0, x1 = xt + 0.012, -0.03
    if line_top(x0) - 0.007 > bezel_top + 0.006 + 0.012:
        side.slab([(x0, bezel_top + 0.006), (x1, bezel_top + 0.006), (x1, line_top(x1) - 0.007), (x0, line_top(x0) - 0.007)], -0.003, 0.004, "metal_dark")
        for i, slot in enumerate(("light_red", "hazard", "light_green", "screen")):
            x = x0 + 0.018 + i * 0.021
            side.block(x - 0.007, x + 0.007, bezel_top + 0.010, bezel_top + 0.018, 0.002, 0.007, slot, kind="raw")
    x0, x1 = xb + 0.012, 0.0
    if bezel_bottom - 0.006 - (line_bottom(x0) + 0.007) > 0.016:
        side.slab([(x0, line_bottom(x0) + 0.007), (x1, line_bottom(x1) + 0.007), (x1, bezel_bottom - 0.006), (x0, bezel_bottom - 0.006)], -0.003, 0.004, "metal_dark")
        side.knob(x0 + 0.022, (line_bottom(x0 + 0.022) + 0.007 + bezel_bottom - 0.006) / 2, 0.004, radius=0.008, height=0.012)

    # Each wing: a plate with an air vent, a standby readout with its keys, and two bolts by the wall.
    x1 = reach - 0.035
    wing.slab([(0.014, wing_bottom(0.014) + 0.010), (x1, wing_bottom(x1) + 0.010), (x1, wing_top(x1) - 0.010), (0.014, wing_top(0.014) - 0.010)], -0.004, 0.004, "metal_dark", kind="hard")
    middle = lambda x: (wing_top(x) + wing_bottom(x)) / 2
    wing.block(0.035, 0.035 + 0.135, middle(0.10) - 0.036, middle(0.10) + 0.038, 0.0, 0.010, "metal_dark")
    wing.block(0.044, 0.161, middle(0.10) - 0.008, middle(0.10) + 0.030, 0.007, 0.010 + DISPLAY_PROUD, "screen", kind="raw")
    wing.keys(spread(0.055, 0.150, 5), middle(0.10) - 0.023, 0.010, rng, size=(0.016, 0.010))
    if reach > 0.36:
        wing.vent(0.20, reach - 0.10, middle(0.27) - 0.040, middle(0.27) + 0.040, 0.004, count=4)
    for dy in (-0.02, 0.02):
        fastener(wing.at(reach - 0.06, middle(reach - 0.06) + dy, 0.004), wing.normal, radius=0.007, slot="metal_bare")

    # Demist vents let into the glare shield, either side of the middle.
    brow, far = sections[0][4], sections[0][5]
    middle_of_shield = Vector(((brow[0] + far[0]) / 2, 0.0, (brow[2] + far[2]) / 2))
    slope = Vector((far[0] - brow[0], 0.0, far[2] - brow[2]))
    shield = Facet(middle_of_shield, (-slope[2], 0.0, slope[0]), (0.0, 1.0, 0.0))       # y runs down the shield toward the nose
    shield.vent(0.05, 0.14, -0.20, 0.02, 0.002, count=6)

    # The pedestal between the pilot's shins, from the foot of the panel to the floor: the
    # undercarriage lever, a key pad and two guarded lights on its sloping face.
    foot = centre.at(0.0, bottom0, 0.0)
    with mirrored(False):
        hexa([V(0.52, -0.085, 0.0), V(0.52, 0.085, 0.0), V(foot[0] - 0.01, 0.075, foot[2] + 0.02), V(foot[0] - 0.01, -0.075, foot[2] + 0.02),
              V(1.05, -0.085, 0.0), V(1.05, 0.085, 0.0), V(1.05, 0.075, 0.52), V(1.05, -0.075, 0.52)], "interior_dark")
        rise = Vector((foot[0] - 0.01 - 0.52, 0.0, foot[2] + 0.02))
        face = Facet((0.52 + rise[0] * 0.5, 0.0, rise[2] * 0.5), (-rise[2], 0.0, rise[0]), (0.0, 1.0, 0.0))
        length = rise.length
        face.slab([(-0.068, -length * 0.42), (0.068, -length * 0.42), (0.062, length * 0.46), (-0.062, length * 0.46)], -0.004, 0.005, "metal_dark", kind="hard")
        for y in (length * 0.40, length * 0.34):
            face.keys(spread(-0.040, 0.040, 4), y, 0.005, rng, size=(0.018, 0.012))
        face.block(-0.009, 0.009, length * 0.02, length * 0.24, 0.004, 0.006, "decal_dark", kind="raw")
        cyl(face.at(0.0, length * 0.16, 0.004), face.at(0.0, length * 0.16, 0.060), 0.007, "metal_bare", n=8)
        cyl(face.at(-0.026, length * 0.16, 0.063), face.at(0.026, length * 0.16, 0.063), 0.013, "hazard", n=10)
        for x, slot in ((-0.034, "light_red"), (0.034, "light_green")):
            face.block(x - 0.018, x + 0.018, -length * 0.20, -length * 0.20 + 0.032, 0.003, 0.009, "metal_dark")
            face.block(x - 0.011, x + 0.011, -length * 0.20 + 0.006, -length * 0.20 + 0.026, 0.008, 0.012, slot, kind="raw")
    # Rudder pedals on arms from the pedestal's foot.
    box((0.96, 0.13, 0.05), (1.00, 0.27, 0.27), "metal_bare")
    for u in (0.10, 0.16, 0.22):
        box((0.955, 0.14, u - 0.012), (0.96, 0.26, u + 0.012), "rubber", kind="raw")
    bar((0.98, 0.20, 0.07), (1.04, 0.08, 0.05), 0.03, 0.03, "metal_dark")


def build_cockpit(tub):
    rng = random.Random(51)
    with mirrored(False):
        box((SEAT_F - 0.44, -0.28, 0.0), (SEAT_F + 0.30, 0.28, SEAT_RISE), "metal_dark")
        with placed((SEAT_F, 0.0, SEAT_RISE)):
            pilot_seat()
    # Side consoles either side of the seat, running forward to the binnacle's wings.
    inner = 0.315
    def edge(f):
        return tub_half_width(f, tub) + 0.03
    stations = [-0.86, -0.36, 0.14, 0.50]
    for index, (f0, f1) in enumerate(zip(stations, stations[1:])):
        hexa([V(f0, inner, 0.0), V(f0, edge(f0), 0.0), V(f0, edge(f0), 0.70), V(f0, inner, 0.62),
              V(f1, inner, 0.0), V(f1, edge(f1), 0.0), V(f1, edge(f1), 0.70), V(f1, inner, 0.62)], "interior_dark")
        width = min(edge(f0), edge(f1)) - 0.045 - inner
        slope = 0.08 / (edge((f0 + f1) / 2) - inner)
        with placed(((f0 + f1) / 2, inner, 0.62), up=(0, -slope, 1.0)):
            half_len = (f1 - f0) / 2 - 0.03
            box((-half_len, 0.035, -0.01), (half_len, width, 0.006), "metal_dark")
            if index == 0:
                switch_bank((-half_len + 0.025, 0.06, 0.0), (half_len - 0.025, width - 0.025, 0.006), 6, 4, rng)
            elif index == 2:
                switch_bank((-half_len + 0.02, 0.06, 0.0), (half_len - 0.02, width - 0.025, 0.006), 4, 4, rng)
    # Stick on the right console, throttle on the left.
    with mirrored(False):
        with placed((-0.02, inner + 0.17, 0.64), up=(0, -0.2, 1.0)):
            side_stick()
        with placed((-0.14, -(inner + 0.17), 0.64), up=(0, 0.2, 1.0)):
            throttle()
    with grouped("dash"):
        build_binnacle(random.Random(52), tub)
    # A strip light under each sill, and a grab handle on each canopy sill by the binnacle.
    sill = inner_sill(-0.30)
    box((-0.52, sill[1] - 0.012, sill[2] - 0.085), (-0.08, sill[1] + 0.02, sill[2] - 0.045), "metal_dark")
    lamp("cockpit", "light_white", (-0.50, sill[1] - 0.017, sill[2] - 0.075), (-0.10, sill[1] - 0.011, sill[2] - 0.055))
    # The shelf behind the seat: avionics boxes with a cable run, under the rear pane.
    aft = OUTER[S_AFT][0]
    box((aft + 0.10, 0.06, DECK_U - 0.01), (aft + 0.46, 0.50, DECK_U + 0.17), "interior_panel")
    box((aft + 0.14, 0.10, DECK_U + 0.17), (aft + 0.42, 0.46, DECK_U + 0.185), "metal_dark", kind="fine")
    box((aft + 0.52, 0.16, DECK_U - 0.01), (aft + 0.80, 0.58, DECK_U + 0.12), "metal_dark")
    for r in (0.24, 0.37, 0.50):
        box((aft + 0.56, r - 0.04, DECK_U + 0.12), (aft + 0.76, r + 0.04, DECK_U + 0.128), "interior_panel", kind="raw")
    pipe([V(aft + 0.46, 0.20, DECK_U + 0.05), V(aft + 0.50, 0.20, DECK_U + 0.03), V(aft + 0.52, 0.24, DECK_U + 0.03)], 0.014, "rubber", n=6, kind="raw")
    with mirrored(False):
        box((aft + 0.10, -0.05, DECK_U - 0.01), (aft + 0.84, 0.05, DECK_U + 0.05), "metal_dark")
        cyl((aft + 0.30, 0.0, DECK_U + 0.04), (aft + 0.30, 0.0, DECK_U + 0.24), 0.03, "metal_bare", n=12)
        cyl((aft + 0.30, 0.0, DECK_U + 0.20), (aft + 0.30, 0.0, DECK_U + 0.45), 0.02, "metal_bare", n=10)
