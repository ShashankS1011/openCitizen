"""Reusable Star Citizen-grade walk-in spacecraft interior modules for SpaceGame.

Includes:
  - Cockpit modules: pilot command seat + HOTAS, 3-MFD live-render instrument binnacle,
    side switch consoles, overhead annunciator panel.
  - Cabin / Dropship modules: grated floor trench with recessed under-floor conduits,
    pressure bulkhead with octagonal doorway & sliding blast door pocket, arched structural
    wall ribs, recessed ceiling light troughs & overhead conduits, EVA/weapon locker banks,
    armored engineering power/coolant manifold panels, troop crash seats, cargo crates.
  - Fleet / Capital modules: crew bunk pod, mess table booth, reactor core column,
    armory rifle rack, sliding blast door assembly, lift car & shaft, and deck stair flight.
"""

import math
import random
from mathutils import Vector

from .geom import (
    BOX_FACES,
    DISPLAYS,
    V,
    ball,
    bar,
    box,
    cyl,
    emit,
    fastener,
    grouped,
    handhold,
    hexa,
    lamp,
    lerp,
    loft_solid,
    louver_vent,
    mirrored,
    pipe,
    placed,
    prism,
    revolve,
    ring_frame,
    spread,
)


# ----------------------------------------------------------------------------------------------
# Cockpit Displays, Binnacle & Command Seat
# ----------------------------------------------------------------------------------------------

DISPLAY_ASPECT = 1.6
BEZEL_OUT = 0.006
DISPLAY_PROUD = 0.0025

DEFAULT_DISPLAY_SPECS = {
    "display_left": (-16.3, 22.1, 1.9125, 0.232),
    "display_centre": (0.0, 22.05, 1.90, 0.35),
    "display_right": (16.3, 22.1, 1.9125, 0.232),
}


def eye_ray(azimuth, down):
    a, e = math.radians(azimuth), math.radians(down)
    return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), -math.sin(e)))


def eye_angles(point, eye):
    d = Vector(point) - Vector(eye)
    return math.degrees(math.atan2(d[1], d[0])), math.degrees(math.atan2(-d[2], math.hypot(d[0], d[1])))


class Facet:
    """Flat instrument panel face with local coordinates (x right, y up, out toward pilot)."""

    def __init__(self, centre, normal, right):
        self.centre, self.normal = Vector(centre), Vector(normal).normalized()
        right = Vector(right)
        self.right = (right - self.normal * right.dot(self.normal)).normalized()
        self.up = self.right.cross(self.normal)

    @classmethod
    def facing_eye(cls, eye, azimuth, down, distance):
        ray, a = eye_ray(azimuth, down), math.radians(azimuth)
        return cls(Vector(eye) + ray * distance, -ray, (-math.sin(a), math.cos(a), 0.0))

    def at(self, x, y, out=0.0):
        return self.centre + self.right * x + self.up * y + self.normal * out

    def flat(self, point):
        d = Vector(point) - self.centre
        return d.dot(self.right), d.dot(self.up)

    def crease(self, other, y):
        base = self.centre + self.up * y
        return base + self.right * ((other.centre - base).dot(other.normal) / self.right.dot(other.normal))

    def block(self, x0, x1, y0, y1, out0, out1, slot, kind="fine"):
        emit(kind, [self.at(x, y, out) for out in (out0, out1) for x in (x0, x1) for y in (y0, y1)], BOX_FACES, slot)

    def slab(self, outline, out0, out1, slot, kind="fine"):
        prism([self.at(x, y, out0) for x, y in outline], self.normal * (out1 - out0), slot, kind=kind)

    def knob(self, x, y, out, radius=0.012, height=0.018, slot="metal_bare"):
        revolve(
            self.at(x, y, out - 0.002),
            self.normal,
            [(0.0, radius * 1.25), (0.004, radius * 1.25), (0.004, radius), (height, radius * 0.85)],
            [slot if slot != "metal_bare" else "metal_dark", "metal_dark", slot],
            n=12,
            kind="raw",
        )

    def keys(self, xs, y, out, rng, size=(0.030, 0.018)):
        for x in xs:
            roll = rng.random()
            slot = (
                "light_green"
                if roll < 0.08
                else "screen"
                if roll < 0.17
                else "metal_bare"
                if roll < 0.62
                else "interior_panel"
            )
            self.block(x - size[0] / 2, x + size[0] / 2, y - size[1] / 2, y + size[1] / 2, out - 0.002, out + 0.004, slot, kind="raw")

    def vent(self, x0, x1, y0, y1, out, count=5):
        self.block(x0, x1, y0, y1, out - 0.002, out + 0.002, "armor_dark", kind="raw")
        for i in range(count):
            self.block(x0 - 0.008, x1 + 0.008, lerp(y0, y1, (i + 0.15) / count), lerp(y0, y1, (i + 0.70) / count), out, out + 0.010, "metal_dark")


def mfd_panel(width, height, buttons=6):
    """Static auxiliary MFD bezel + glowing screen + softkeys. Local F out of screen, U up."""
    box((-0.02, -width / 2, -height / 2), (0.022, width / 2, height / 2), "metal_dark", kind="fine")
    box((0.022, -width / 2 + 0.024, -height / 2 + 0.044), (0.026, width / 2 - 0.024, height / 2 - 0.020), "screen", kind="raw")
    for i in range(buttons):
        r = lerp(-width / 2 + 0.038, width / 2 - 0.038, i / max(buttons - 1, 1))
        box((0.022, r - 0.011, -height / 2 + 0.012), (0.028, r + 0.011, -height / 2 + 0.031), "metal_bare", kind="raw")


def switch_bank(lo, hi, rows, cols, rng, up=2):
    """Tactile backlit cockpit breaker/switch grid with raised bezels & guarded toggles."""
    axes = [k for k in range(3) if k != up]
    sign = 1.0 if hi[up] >= lo[up] else -1.0
    for i in range(rows):
        for j in range(cols):
            a, b = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
            for axis, index, count in ((axes[0], i, rows), (axes[1], j, cols)):
                a[axis] = lerp(lo[axis], hi[axis], (index + 0.16) / count)
                b[axis] = lerp(lo[axis], hi[axis], (index + 0.84) / count)
            a[up] = hi[up]
            b[up] = hi[up] + sign * 0.005
            # Dark switch bezel base
            box([min(x, y) for x, y in zip(a, b)], [max(x, y) for x, y in zip(a, b)], "armor_dark", kind="raw")
            # Raised inset backlit keycap
            ca, cb = list(a), list(b)
            for axis in axes:
                pad = (b[axis] - a[axis]) * 0.14
                ca[axis] += pad
                cb[axis] -= pad
            ca[up] = b[up]
            cb[up] = b[up] + sign * 0.0045
            roll = rng.random()
            slot = (
                "light_red"
                if roll < 0.06
                else "light_green"
                if roll < 0.15
                else "screen"
                if roll < 0.25
                else "hazard"
                if roll < 0.30
                else "metal_bare"
                if roll < 0.65
                else "interior_panel"
            )
            box([min(x, y) for x, y in zip(ca, cb)], [max(x, y) for x, y in zip(ca, cb)], slot, kind="raw")


def pilot_command_seat(stick=True):
    """Contoured Star Citizen aerospace command chair with sculpted exo-frame back,
    5-point pilot harness & quick-release chest buckle, ribbed bolsters & HOTAS with detent rail.
    """
    # Slide rails & shock pedestal
    for r in (-0.19, 0.19):
        box((-0.36, r - 0.032, 0.0), (0.30, r + 0.032, 0.045), "metal_dark")
    box((-0.20, -0.17, 0.045), (0.14, 0.17, 0.34), "metal_dark")
    # Armored bucket seat shell + quilted cushion & side thigh bolsters
    box((-0.28, -0.27, 0.34), (0.28, 0.27, 0.40), "metal_bare")
    box((-0.25, -0.23, 0.40), (0.27, 0.23, 0.49), "seat_fabric", kind="soft")
    for r in (-1, 1):
        box((-0.25, r * 0.20, 0.44), (0.25, r * 0.275, 0.545), "seat_fabric", kind="soft")

    # Reclined ergonomic backrest shell + segmented padded spine & shoulder wings
    back = [V(-0.24, 0.0, 0.42), V(-0.36, 0.0, 0.42), V(-0.53, 0.0, 1.22), V(-0.41, 0.0, 1.22)]
    prism([p + Vector((0, -0.28, 0)) for p in back], (0.0, 0.56, 0.0), "armor_dark")
    pad = [V(-0.20, 0.0, 0.50), V(-0.255, 0.0, 0.50), V(-0.425, 0.0, 1.16), V(-0.36, 0.0, 1.16)]
    prism([p + Vector((0, -0.21, 0)) for p in pad], (0.0, 0.42, 0.0), "seat_fabric", kind="soft")
    for r in (-1, 1):
        prism([p + Vector((0.025, r * 0.215 - 0.038, 0)) for p in pad], (0.0, 0.076, 0.0), "seat_fabric", kind="soft")

    # Sculpted rear exo-frame spine, hydraulic shock damper, stiffening ribs & emergency O2 bottle!
    # (Eliminates plain flat slab when viewed from behind in studio_6_cockpit_interior!)
    bar(V(-0.36, 0.0, 0.46), V(-0.535, 0.0, 1.24), 0.12, 0.055, "metal_dark", kind="hard", up=(0.98, 0.0, 0.20))
    cyl((-0.39, 0.0, 0.48), (-0.545, 0.0, 1.18), 0.024, "metal_bare", n=10, kind="raw")
    for t_rib in (0.18, 0.42, 0.66, 0.88):
        rf_x = lerp(-0.365, -0.535, t_rib)
        rf_z = lerp(0.45, 1.20, t_rib)
        bar(V(rf_x - 0.014, -0.25, rf_z), V(rf_x - 0.014, 0.25, rf_z), 0.028, 0.036, "metal_dark", kind="fine", up=(0, 0, 1))
        for side in (-1, 1):
            fastener((rf_x - 0.028, side * 0.21, rf_z), (-0.98, 0.0, 0.20), radius=0.008, slot="metal_bare")
    # Compact rear emergency O2 bottle & tactical pouch clipped to seat back
    cyl((-0.44, -0.15, 0.56), (-0.51, -0.15, 0.90), 0.036, "hull_accent", n=10, kind="raw")
    cyl((-0.51, -0.15, 0.90), (-0.525, -0.15, 0.96), 0.016, "metal_bare", n=8, kind="raw")
    box((-0.50, 0.08, 0.62), (-0.42, 0.24, 0.92), "armor_dark", kind="fine")
    # Shoulder harness pass-through bezels
    for r in (-1, 1):
        box((-0.525, r * 0.10 - 0.038, 1.12), (-0.39, r * 0.10 + 0.038, 1.175), "metal_bare", kind="fine")

    # Contoured headrest + ribbed side impact wings + rear headrest shock frame
    box((-0.51, -0.15, 1.19), (-0.38, 0.15, 1.44), "seat_fabric", kind="soft")
    box((-0.535, -0.12, 1.22), (-0.50, 0.12, 1.41), "metal_dark", kind="fine")
    for z_hr in (1.26, 1.37):
        box((-0.548, -0.09, z_hr - 0.012), (-0.525, 0.09, z_hr + 0.012), "metal_bare", kind="raw")
    for r in (-1, 1):
        box((-0.49, r * 0.15, 1.20), (-0.30, r * 0.205, 1.42), "armor_dark")
        # Sculpted side impact wing structural ribs & recessed fasteners
        box((-0.46, r * 0.202, 1.25), (-0.33, r * 0.214, 1.37), "metal_dark", kind="fine")
        for fx_w in (-0.44, -0.34):
            fastener((fx_w, r * 0.214, 1.31), (0.0, r, 0.0), radius=0.0065, slot="metal_bare")
        # Sculpted 5-point pilot harness: twin shoulder straps + lap straps converging on chest buckle!
        hexa(
            [
                V(-0.355, r * 0.10 - 0.024, 1.15),
                V(-0.355, r * 0.10 + 0.024, 1.15),
                V(-0.342, r * 0.10 + 0.024, 1.15),
                V(-0.342, r * 0.10 - 0.024, 1.15),
                V(-0.215, r * 0.048 - 0.022, 0.64),
                V(-0.215, r * 0.048 + 0.022, 0.64),
                V(-0.198, r * 0.048 + 0.022, 0.64),
                V(-0.198, r * 0.048 - 0.022, 0.64),
            ],
            "hazard",
            kind="raw",
        )
        # Shoulder harness pad bolsters
        bar(V(-0.31, r * 0.088, 0.98), V(-0.26, r * 0.072, 0.78), 0.062, 0.022, "rubber", kind="fine", up=(0.95, 0.0, 0.30))
        # Lap belt straps from side bolster to center buckle
        bar(V(-0.12, r * 0.21, 0.49), V(-0.14, r * 0.04, 0.56), 0.042, 0.014, "hazard", kind="raw", up=(0.2, 0.0, 1.0))
        # Sculpted armrests
        box((-0.22, r * 0.30, 0.40), (-0.14, r * 0.36, 0.66), "metal_dark")
        box((-0.30, r * 0.28, 0.66), (0.31, r * 0.385, 0.70), "metal_dark")
        box((-0.26, r * 0.285, 0.70), (0.12, r * 0.375, 0.728), "rubber", kind="soft")

    # 5th center submarine strap + quick-release machined chest/lap rotary buckle!
    bar(V(0.04, 0.0, 0.492), V(-0.13, 0.0, 0.56), 0.040, 0.012, "hazard", kind="raw", up=(0, 0, 1))
    cyl((-0.18, 0.0, 0.565), (-0.14, 0.0, 0.585), 0.042, "metal_bare", n=14, kind="fine")
    cyl((-0.145, 0.0, 0.583), (-0.128, 0.0, 0.592), 0.022, "hull_accent", n=12, kind="raw")

    if stick:
        # Right-hand aerospace HOTAS flight stick with hat switch, trigger guard & fire button
        cyl((0.22, 0.33, 0.70), (0.22, 0.33, 0.742), 0.044, "metal_dark", n=12)
        cyl((0.22, 0.33, 0.735), (0.255, 0.33, 0.885), 0.022, "rubber", n=10)
        box((0.225, 0.308, 0.86), (0.282, 0.352, 0.908), "metal_dark", kind="fine")
        box((0.238, 0.32, 0.908), (0.258, 0.34, 0.920), "light_red", kind="raw")
        # Thumb castle-hat & forward trigger guard
        cyl((0.245, 0.304, 0.885), (0.245, 0.288, 0.885), 0.011, "metal_bare", n=8, kind="raw")
        box((0.265, 0.324, 0.81), (0.295, 0.336, 0.86), "metal_bare", kind="raw")
        # Left-hand dual throttle quadrant with slotted machined detent rail & index notches!
        box((0.08, -0.392, 0.70), (0.32, -0.272, 0.728), "metal_dark", kind="fine")
        # Slotted detent track + index tick bars
        for ry_r in (-0.382, -0.332, -0.282):
            box((0.10, ry_r - 0.008, 0.726), (0.30, ry_r + 0.008, 0.738), "metal_bare", kind="raw")
        for fx_n in (0.12, 0.16, 0.20, 0.24, 0.28):
            box((fx_n - 0.004, -0.394, 0.728), (fx_n + 0.004, -0.384, 0.742), "hazard" if fx_n == 0.24 else "metal_bare", kind="raw")
        for ry in (-0.356, -0.308):
            box((0.17, ry - 0.014, 0.725), (0.215, ry + 0.014, 0.838), "metal_dark", kind="fine")
        cyl((0.192, -0.376, 0.838), (0.192, -0.284, 0.838), 0.023, "rubber", n=10)
        box((0.175, -0.374, 0.852), (0.21, -0.354, 0.866), "light_green", kind="raw")
        cyl((0.12, -0.392, 0.715), (0.12, -0.416, 0.715), 0.016, "metal_bare", n=10, kind="raw")


def cockpit_binnacle_3mfd(eye, display_specs=None, rng=None, wall_top=V(6.22, 1.25, 0.67), glare_far=(V(7.27, 0.31, 0.52), V(7.27, 0.88, 0.43))):
    """Five-facet wrap-around cockpit binnacle with 3 live-render MFD displays facing pilot eye.

    Zero obstruction above the hull/nose sightline; populates ship_kit.geom.DISPLAYS.
    """
    specs = display_specs or DEFAULT_DISPLAY_SPECS
    rng = rng or random.Random(52)

    def flight_display(face, slot, width, height):
        front = BEZEL_OUT + DISPLAY_PROUD
        face.block(-width / 2, width / 2, -height / 2, height / 2, BEZEL_OUT - 0.003, front, ["decal_dark", slot] + ["decal_dark"] * 4, kind="raw")
        DISPLAYS.append(
            {
                "slot": slot,
                "centre": face.at(0.0, 0.0, front),
                "normal": face.normal.copy(),
                "up": face.up.copy(),
                "right": face.right.copy(),
                "width": width,
                "height": height,
            }
        )

    faces = {slot: Facet.facing_eye(eye, az, dn, dist) for slot, (az, dn, dist, _) in specs.items()}
    centre, side = faces["display_centre"], faces["display_right"]
    h0, h1 = specs["display_centre"][3], specs["display_right"][3]
    w0, w1 = h0 * DISPLAY_ASPECT, h1 * DISPLAY_ASPECT

    top0, bottom0 = h0 / 2 + 0.006, -(h0 / 2 + 0.056)
    top1, bottom1 = h1 / 2 + 0.007, -(h1 / 2 + 0.052)
    edge1 = w1 / 2 + 0.022
    a_top, a_bottom = centre.crease(side, top0), centre.crease(side, bottom0)
    b_top, b_bottom = side.at(edge1, top1), side.at(edge1, bottom1)

    normal = side.up.cross(wall_top - b_top)
    if normal.dot(Vector(eye) - b_top) < 0.0:
        normal = -normal
    wing = Facet((b_top + b_bottom) / 2, normal, normal.cross(side.up))
    half = (b_top - b_bottom).length / 2
    reach, wall_y = wing.flat(wall_top)
    wing_top = lambda x: lerp(half, wall_y, x / reach)
    wing_bottom = lambda x: lerp(-half, wall_y - 0.13, x / reach)
    c_top = wing.at(reach + 0.03, wing_top(reach + 0.03))
    c_bottom = wing.at(reach + 0.03, wing_bottom(reach + 0.03))

    def section(bottom, top, facets, far_top, far_bottom, brow=0.08):
        n = sum((f.normal for f in facets), Vector()).normalized()
        up = sum((f.up for f in facets), Vector()).normalized()
        lip = top + n * 0.035
        return [bottom, top, lip, lip + up * 0.010, lip + up * 0.008 - n * (0.035 + brow), far_top, far_bottom]

    ft0, ft1 = glare_far
    sections = [
        section(a_bottom, a_top, (centre, side), ft0, V(ft0.x, ft0.y, 0.20)),
        section(b_bottom, b_top, (side, wing), ft1, V(ft1.x, ft1.y, 0.20)),
        section(c_bottom, c_top, (wing,), V(wall_top.x + 0.05, wall_top.y + 0.03, wall_top.z - 0.025), V(wall_top.x + 0.01, wall_top.y + 0.02, wall_top.z - 0.14), brow=0.0),
    ]
    other_side = lambda p: Vector((p[0], -p[1], p[2]))
    with grouped("dash"):
        with mirrored(False):
            loft_solid(
                [[other_side(p) for p in ring] for ring in reversed(sections)] + sections,
                lambda st, ed: "metal_dark" if ed == 2 else "interior_dark",
                kind="hard",
            )
            for slot, face in faces.items():
                height = specs[slot][3]
                flight_display(face, slot, height * DISPLAY_ASPECT, height)
            key_y0 = -(h0 / 2 + 0.030)
            centre.block(-(w0 / 2 + 0.013), w0 / 2 + 0.013, bottom0 + 0.008, top0 + 0.002, -0.004, BEZEL_OUT, "metal_dark", kind="hard")
            centre.keys(spread(-0.215, 0.215, 8), key_y0, BEZEL_OUT, rng)
            for x in (-0.268, 0.268):
                centre.knob(x, key_y0, BEZEL_OUT)

        bezel_top, bezel_bottom = h1 / 2 + 0.006, -(h1 / 2 + 0.046)
        side.block(-(w1 / 2 + 0.013), w1 / 2 + 0.013, bezel_bottom, bezel_top, -0.004, BEZEL_OUT, "metal_dark", kind="hard")
        side.keys(spread(-0.14, 0.14, 6), -(h1 / 2 + 0.025), BEZEL_OUT, rng, size=(0.028, 0.016))
        (xt, yt), (xb, yb) = side.flat(a_top), side.flat(a_bottom)
        line_top = lambda x: lerp(yt, top1, (x - xt) / (edge1 - xt))
        line_bottom = lambda x: lerp(yb, bottom1, (x - xb) / (edge1 - xb))
        x0, x1 = xt + 0.016, -0.05
        side.slab([(x0, bezel_top + 0.008), (x1, bezel_top + 0.008), (x1, line_top(x1) - 0.009), (x0, line_top(x0) - 0.009)], -0.003, 0.004, "metal_dark")
        for i, slot in enumerate(("light_red", "hazard", "light_green", "screen")):
            x = x0 + 0.024 + i * 0.028
            side.block(x - 0.010, x + 0.010, bezel_top + 0.013, bezel_top + 0.023, 0.002, 0.007, slot, kind="raw")
        x0, x1 = xb + 0.016, 0.0
        side.slab([(x0, line_bottom(x0) + 0.009), (x1, line_bottom(x1) + 0.009), (x1, bezel_bottom - 0.007), (x0, bezel_bottom - 0.007)], -0.003, 0.004, "metal_dark")
        side.knob(x0 + 0.032, (line_bottom(x0 + 0.032) + 0.009 + bezel_bottom - 0.007) / 2, 0.004, radius=0.013)
        side.keys([x0 + 0.075, x0 + 0.105, x0 + 0.135], bezel_bottom - 0.018, 0.004, rng, size=(0.022, 0.012))

        x1 = reach - 0.05
        wing.slab([(0.02, wing_bottom(0.02) + 0.014), (x1, wing_bottom(x1) + 0.014), (x1, wing_top(x1) - 0.014), (0.02, wing_top(0.02) - 0.014)], -0.004, 0.004, "metal_dark", kind="hard")
        middle = lambda x: (wing_top(x) + wing_bottom(x)) / 2
        wing.vent(0.06, 0.27, middle(0.165) - 0.065, middle(0.165) + 0.065, 0.004)
        y = middle(0.42)
        wing.block(0.325, 0.515, y - 0.048, y + 0.050, 0.0, 0.012, "metal_dark")
        wing.block(0.337, 0.503, y - 0.012, y + 0.040, 0.009, 0.012 + DISPLAY_PROUD, "screen", kind="raw")
        wing.keys(spread(0.352, 0.488, 5), y - 0.030, 0.012, rng, size=(0.022, 0.013))
        for dy in (-0.028, 0.028):
            fastener(wing.at(reach - 0.085, middle(reach - 0.085) + dy, 0.004), wing.normal, radius=0.009, slot="metal_bare")

        brow, far = sections[0][4], sections[0][5]
        middle_of_shield = Vector(((brow[0] + far[0]) / 2, 0.0, (brow[2] + far[2]) / 2))
        slope = Vector((far[0] - brow[0], 0.0, far[2] - brow[2]))
        shield = Facet(middle_of_shield, (-slope[2], 0.0, slope[0]), (0.0, 1.0, 0.0))
        # Crisp multi-bay windscreen defrost vent slots along the forward glare-shield!
        shield.vent(0.06, 0.28, -0.14, 0.11, 0.002, count=7)
        shield.vent(0.32, 0.56, -0.11, 0.08, 0.002, count=6)

        with mirrored(False):
            hexa(
                [
                    V(6.30, -0.17, 0.0),
                    V(6.30, 0.17, 0.0),
                    V(6.74, 0.13, 0.47),
                    V(6.74, -0.13, 0.47),
                    V(7.00, -0.17, 0.0),
                    V(7.00, 0.17, 0.0),
                    V(7.00, 0.13, 0.36),
                    V(7.00, -0.13, 0.36),
                ],
                "interior_dark",
            )
            pface = Facet((6.505, 0.0, 0.219), (-0.47, 0.0, 0.44), (0.0, 1.0, 0.0))
            pface.slab([(-0.115, -0.17), (0.115, -0.17), (0.100, 0.225), (-0.100, 0.225)], -0.004, 0.005, "metal_dark", kind="hard")
            for y_k in (0.185, 0.150):
                pface.keys(spread(-0.066, 0.066, 4), y_k, 0.005, rng)
            pface.block(-0.012, 0.012, -0.02, 0.10, 0.004, 0.006, "decal_dark", kind="raw")
            cyl(pface.at(0.0, 0.055, 0.004), pface.at(0.0, 0.055, 0.075), 0.008, "metal_bare", n=8)
            cyl(pface.at(-0.032, 0.055, 0.078), pface.at(0.032, 0.055, 0.078), 0.015, "hazard", n=10)
            for x, slot in ((-0.055, "light_red"), (0.055, "light_green")):
                pface.block(x - 0.022, x + 0.022, -0.115, -0.075, 0.003, 0.009, "metal_dark")
                pface.block(x - 0.014, x + 0.014, -0.107, -0.083, 0.008, 0.012, slot, kind="raw")
        box((5.92, 0.13, 0.03), (5.96, 0.25, 0.24), "metal_bare")
        bar((5.94, 0.19, 0.04), (6.44, 0.14, 0.07), 0.03, 0.03, "metal_dark")


def cockpit_side_console(stations, width_fn, rng):
    """Angled cockpit side console segments with integrated MFD & switch banks."""
    for index, (f0, f1) in enumerate(zip(stations, stations[1:])):
        w0, w1 = width_fn(f0) + 0.04, width_fn(f1) + 0.04
        hexa(
            [
                V(f0, 0.50, 0.0),
                V(f0, w0, 0.0),
                V(f0, w0, 0.71),
                V(f0, 0.50, 0.60),
                V(f1, 0.50, 0.0),
                V(f1, w1, 0.0),
                V(f1, w1, 0.71),
                V(f1, 0.50, 0.60),
            ],
            "interior_dark",
        )
        e = min(w0, w1) - 0.10
        slope = 0.11 / max(width_fn((f0 + f1) * 0.5) + 0.04 - 0.50, 0.1)
        with placed(((f0 + f1) * 0.5, 0.50, 0.60), up=(0.0, -slope, 1.0)):
            half_len, width = (f1 - f0) * 0.5 - 0.04, (e - 0.50)
            box((-half_len, 0.05, -0.01), (half_len, width, 0.006), "metal_dark")
            if index == 1:
                with placed((0.0, width * 0.5 + 0.03, 0.0), forward=(0, 0, 1), up=(1, 0, 0)):
                    mfd_panel(min(width - 0.10, 0.30), min(2 * half_len - 0.08, 0.34), buttons=5)
            else:
                switch_bank((-half_len + 0.03, 0.08, 0.0), (half_len - 0.03, width - 0.03, 0.006), 6, 5, rng)


def overhead_switch_panel(f0=3.35, f1=3.98, half_w=0.36, bottom_u=2.15, top_u=2.40, rng=None):
    """Overhead cockpit annunciator/circuit-breaker bay, pull-switches, coiled headset cord & dome lamp."""
    rng = rng or random.Random(51)
    with mirrored(False):
        box((f0, -half_w, bottom_u), (f1, half_w, top_u), "interior_dark")
        switch_bank((f0 + 0.05, -half_w + 0.04, bottom_u + 0.07), (f1 - 0.16, half_w - 0.04, bottom_u), 4, 10, rng)
        # Forward row of tactile cylindrical circuit-breaker pull-switches + guarded master toggle
        for ry in spread(-half_w + 0.06, half_w - 0.06, 9):
            cyl((f1 - 0.085, ry, bottom_u), (f1 - 0.085, ry, bottom_u - 0.018), 0.009, "metal_bare", n=8, kind="raw")
            cyl((f1 - 0.085, ry, bottom_u - 0.018), (f1 - 0.085, ry, bottom_u - 0.024), 0.011, "armor_dark", n=8, kind="raw")
        # Red flip-guard emergency power cutoff switch
        box((f1 - 0.12, -0.025, bottom_u - 0.022), (f1 - 0.05, 0.025, bottom_u), "hull_accent", kind="fine")
        # Overhead comms jack + coiled pilot headset cord tucked neatly to starboard side of overhead bay
        cyl((f0 + 0.14, half_w - 0.02, bottom_u + 0.02), (f0 + 0.14, half_w + 0.02, bottom_u + 0.02), 0.014, "metal_bare", n=8, kind="raw")
        coil_pts = []
        for k in range(17):
            t = k / 16.0
            ang = t * 5.0 * 2.0 * math.pi
            coil_pts.append(V(
                f0 + 0.14 + math.cos(ang) * 0.016,
                half_w + 0.025 + t * 0.18 + math.sin(ang) * 0.014,
                bottom_u + 0.02 - math.sin(t * math.pi) * 0.16,
            ))
        pipe(coil_pts, 0.0055, "rubber", n=6, kind="raw")
        box((f0 - 0.15, -0.09, bottom_u + 0.084), (f0 - 0.005, 0.09, top_u), "metal_dark")
        lamp("cockpit", "light_white", (f0 - 0.13, -0.07, bottom_u + 0.076), (f0 - 0.02, 0.07, bottom_u + 0.084))


def deck_tie_down_ring():
    """Recessed aerospace deck cargo tie-down pocket with folding machined D-ring shackle."""
    # Recessed circular bezel cup flush at U = 0
    revolve((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), [(-0.016, 0.076), (0.0025, 0.076), (0.0025, 0.052), (-0.016, 0.052)], "metal_dark", n=14, loop=True, kind="raw")
    cyl((0.0, 0.0, -0.016), (0.0, 0.0, -0.009), 0.052, "armor_dark", n=14, kind="raw")
    # Pivot bar + folding machined titanium D-ring loop
    cyl((-0.036, -0.022, -0.004), (0.036, -0.022, -0.004), 0.008, "metal_bare", n=8, kind="raw")
    pipe(
        [V(-0.028, -0.022, -0.003), V(-0.030, 0.024, 0.001), V(0.0, 0.038, 0.002),
         V(0.030, 0.024, 0.001), V(0.028, -0.022, -0.003)],
        0.007,
        "metal_bare",
        n=6,
        kind="raw",
    )


def overhead_grab_strap(drop=0.22):
    """Hanging emergency cabin grab strap loop mounted beneath an overhead rail."""
    # Upper rail clamp collar
    cyl((-0.024, 0.0, 0.0), (0.024, 0.0, 0.0), 0.024, "metal_dark", n=10, kind="raw")
    # Heavy webbed strap loop + high-vis molded rubber hand grip
    box((-0.014, -0.006, -drop + 0.045), (0.014, 0.006, -0.012), "rubber", kind="raw")
    pipe(
        [V(-0.012, 0.0, -drop + 0.055), V(-0.048, 0.0, -drop + 0.025),
         V(-0.042, 0.0, -drop), V(0.042, 0.0, -drop),
         V(0.048, 0.0, -drop + 0.025), V(0.012, 0.0, -drop + 0.055)],
        0.009,
        "hazard",
        n=6,
        kind="raw",
    )


def medkit_wall_station():
    """Detailed wall-mounted trauma medkit cabinet with O2 canister & vitals screen (local -R into cabin)."""
    box((-0.24, -0.14, 0.0), (0.24, 0.02, 0.56), "interior_dark", kind="hard")
    # Recessed med-case with crimson cross emblem & titanium latches
    box((-0.20, -0.175, 0.14), (0.08, -0.12, 0.50), "interior_panel", kind="fine")
    box((-0.115, -0.180, 0.28), (-0.005, -0.173, 0.35), "hull_accent", kind="raw")
    box((-0.085, -0.180, 0.25), (-0.035, -0.173, 0.38), "hull_accent", kind="raw")
    for uz in (0.20, 0.42):
        box((0.06, -0.182, uz - 0.022), (0.09, -0.14, uz + 0.022), "metal_bare", kind="raw")
    # Side emergency O2 canister + diagnostic status screen
    cyl((0.16, -0.10, 0.06), (0.16, -0.10, 0.38), 0.044, "metal_bare", n=12, kind="raw")
    cyl((0.16, -0.10, 0.38), (0.16, -0.10, 0.44), 0.020, "hazard", n=10, kind="raw")
    box((0.10, -0.155, 0.46), (0.22, -0.135, 0.53), "screen", kind="raw")


def eva_suit_helmet_rack():
    """Side-alcove EVA helmet & tactical rifle clamp rack (local -R into cabin, origin on floor)."""
    # Armored alcove backing frame
    box((-0.34, -0.06, 0.0), (0.34, 0.02, 1.92), "metal_dark", kind="hard")
    box((-0.30, -0.08, 0.08), (0.30, -0.04, 1.84), "machinery", kind="fine")
    # Upper shelf holding twin sculpted EVA helmets with dark visors & neck rings!
    box((-0.32, -0.34, 1.38), (0.32, -0.04, 1.42), "metal_dark", kind="fine")
    for fx in (-0.15, 0.15):
        cyl((fx, -0.19, 1.42), (fx, -0.19, 1.47), 0.088, "metal_bare", n=14, kind="raw")
        ball((fx, -0.19, 1.58), 0.115, "hull_primary", n=14, kind="round")
        # Dark reflective EVA faceplate visor facing into cabin (-R)
        box((fx - 0.078, -0.295, 1.53), (fx + 0.078, -0.245, 1.64), "metal_dark", kind="raw")
        box((fx - 0.068, -0.308, 1.542), (fx + 0.068, -0.290, 1.628), "decal_dark", kind="raw")
        box((fx - 0.055, -0.311, 1.620), (fx + 0.055, -0.305, 1.632), "metal_bare", kind="raw")
    # Lower tactical rifle rack with twin sculpted rifles locked in machined spring clamps!
    for uz in (0.32, 0.96):
        box((-0.30, -0.16, uz - 0.02), (0.30, -0.04, uz + 0.02), "metal_dark", kind="fine")
    for fx in (-0.16, 0.0, 0.16):
        # Rifle receiver, barrel, optic & magazine
        box((fx - 0.028, -0.19, 0.24), (fx + 0.028, -0.11, 0.92), "armor_dark", kind="fine")
        cyl((fx, -0.15, 0.92), (fx, -0.15, 1.18), 0.014, "metal_bare", n=8, kind="raw")
        box((fx - 0.018, -0.22, 0.62), (fx + 0.018, -0.18, 0.78), "metal_dark", kind="raw")
        # Twin titanium retention clamps gripping the rifle
        for uz in (0.32, 0.96):
            box((fx - 0.042, -0.21, uz - 0.024), (fx + 0.042, -0.14, uz + 0.024), "metal_bare", kind="raw")
    # Alcove task LED strip
    box((-0.26, -0.30, 1.82), (0.26, -0.12, 1.85), "light_white", kind="raw")


def ramp_hydraulic_actuator():
    """Exposed heavy hydraulic boarding-ramp actuator cylinder & braided hoses flanking doorway."""
    # Upper hull clevis mount & lower doorway hinge clevis
    p_top = V(-0.18, 0.0, 1.72)
    p_mid = V(-0.08, 0.0, 0.88)
    p_bot = V(0.02, 0.0, 0.14)
    box((-0.28, -0.075, 1.64), (-0.08, 0.075, 1.82), "metal_dark", kind="hard")
    box((-0.08, -0.075, 0.06), (0.12, 0.075, 0.22), "metal_dark", kind="hard")
    # Heavy outer hydraulic cylinder barrel with reinforcement rings + gleaming chrome piston rod!
    cyl(p_top, p_mid, 0.068, "metal_dark", n=14)
    cyl(p_mid, p_bot, 0.036, "metal_bare", n=12)
    for t in (0.12, 0.50, 0.92):
        pt = p_top.lerp(p_mid, t)
        revolve(pt, p_bot - p_top, [(-0.025, 0.084), (0.025, 0.084), (0.025, 0.062), (-0.025, 0.062)], "hazard" if t > 0.8 else "metal_bare", n=14, loop=True, kind="fine")
    # Twin flexible hydraulic pressure hoses running alongside barrel
    pipe([p_top + Vector((-0.07, 0.04, -0.05)), p_mid + Vector((-0.09, 0.05, 0.15)), p_mid + Vector((-0.06, 0.04, -0.08))], 0.014, "rubber", n=6, kind="raw")
    pipe([p_top + Vector((0.06, -0.04, -0.08)), p_mid + Vector((0.08, -0.05, 0.10)), p_mid + Vector((0.05, -0.04, -0.04))], 0.012, "machinery", n=6, kind="raw")


# ----------------------------------------------------------------------------------------------
# Walkable Cabin, Pressure Bulkhead, Lockers & Engineering Bays
# ----------------------------------------------------------------------------------------------

def deck_trench_floor(start_f, end_f, bulkhead_f, cabin_half_w, cockpit_width_fn):
    """Walkable aerospace deck (`U = 0.0`) with central recessed conduit trench under grating."""
    f = start_f
    gap = 0.004
    # Recessed under-floor utility pipes running visibly beneath the grated aisle trench
    with mirrored(False):
        box((start_f + 0.05, -0.48, -0.095), (bulkhead_f - 0.04, 0.48, -0.042), "armor_dark", kind="raw")
        pipe([V(start_f + 0.10, -0.26, -0.068), V(bulkhead_f - 0.08, -0.26, -0.068)], 0.022, "metal_bare", n=8, kind="raw")
        pipe([V(start_f + 0.10, 0.0, -0.070), V(bulkhead_f - 0.08, 0.0, -0.070)], 0.024, "hull_accent", n=8, kind="raw")
        pipe([V(start_f + 0.10, 0.26, -0.068), V(bulkhead_f - 0.08, 0.26, -0.068)], 0.022, "metal_bare", n=8, kind="raw")
    while f < end_f - 0.05:
        length = min(0.80, end_f - f)
        if f < bulkhead_f < f + length:
            length = bulkhead_f - f
        f1 = f + length
        w0 = cabin_half_w if f < bulkhead_f - 1e-6 else cockpit_width_fn(f)
        w1 = cabin_half_w if f1 <= bulkhead_f + 1e-6 else cockpit_width_fn(f1)
        with mirrored(False):
            # Central grated deck plates flush at U = 0.0 (walkable!)
            box((f + gap, -0.50 + gap, -0.036), (f1 - gap, 0.50 - gap, 0.0), "floor_grate")
            # Subtle brushed steel trench rail frames bordering the grating
            for side in (-1, 1):
                box((f + gap, side * 0.496, -0.032), (f1 - gap, side * 0.525, 0.0), "metal_bare", kind="raw")
        if min(w0, w1) > 0.6:
            hexa(
                [
                    V(f + gap, 0.525 + gap, -0.04),
                    V(f + gap, w0 + 0.02, -0.04),
                    V(f + gap, w0 + 0.02, 0.0),
                    V(f + gap, 0.525 + gap, 0.0),
                    V(f1 - gap, 0.525 + gap, -0.04),
                    V(f1 - gap, w1 + 0.02, -0.04),
                    V(f1 - gap, w1 + 0.02, 0.0),
                    V(f1 - gap, 0.525 + gap, 0.0),
                ],
                "interior_dark",
            )
        f = f1


def pressure_bulkhead(bulkhead_f, door_half, door_top, cabin_half_w=1.55, ceiling_u=2.36):
    """Bevelled sci-fi pressure bulkhead with octagonal doorway frame, door pocket & controls."""
    grow = 0.06
    half = [
        (door_half, -0.03),
        (cabin_half_w + grow, -0.03),
        (cabin_half_w + grow, 1.45),
        (cabin_half_w - 0.19 + grow, 2.05 + grow),
        (0.78, ceiling_u + grow),
        (0.0, ceiling_u + grow),
    ]
    outline = half[:-1] + [(-r, u) for r, u in reversed(half[:-1])]
    outline += [
        (-door_half, door_top - 0.12),
        (-door_half + 0.12, door_top),
        (door_half - 0.12, door_top),
        (door_half, door_top - 0.12),
    ]
    with mirrored(False):
        prism([V(bulkhead_f - 0.03, r, u) for r, u in outline], (0.20, 0.0, 0.0), "interior_panel")
        inside_edge = [
            (door_half, 0.0),
            (door_half, door_top - 0.12),
            (door_half - 0.12, door_top),
            (-door_half + 0.12, door_top),
            (-door_half, door_top - 0.12),
            (-door_half, 0.0),
        ]
        outside_edge = [
            (door_half + 0.13, 0.0),
            (door_half + 0.13, door_top - 0.07),
            (door_half - 0.07, door_top + 0.13),
            (-door_half + 0.07, door_top + 0.13),
            (-door_half - 0.13, door_top - 0.07),
            (-door_half - 0.13, 0.0),
        ]
        for f0, depth in ((bulkhead_f - 0.03, -0.048), (bulkhead_f + 0.17, 0.048)):
            ring_frame([V(f0, r, u) for r, u in outside_edge], [V(f0, r, u) for r, u in inside_edge], (depth, 0.0, 0.0), "metal_dark", closed=False)
            sign = -1 if depth < 0 else 1
            box((f0 + depth, -0.20, door_top + 0.03), (f0 + depth + sign * 0.007, 0.20, door_top + 0.095), "light_white", kind="raw")
            for side in (-1, 1):
                box((f0 + depth, side * (door_half + 0.015), 0.0), (f0 + depth + sign * 0.005, side * (door_half + 0.115), 0.24), "hazard", kind="raw")
        # Slid-open blast door leaf edge inside jamb
        box((bulkhead_f + 0.04, door_half - 0.03, 0.0), (bulkhead_f + 0.10, door_half + 0.05, door_top - 0.10), "metal_bare")
        # Cabin-side door control panel, medkit cabinet & fire extinguisher
        box((bulkhead_f - 0.055, door_half + 0.22, 1.10), (bulkhead_f - 0.03, door_half + 0.42, 1.46), "metal_dark")
        box((bulkhead_f - 0.06, door_half + 0.24, 1.22), (bulkhead_f - 0.055, door_half + 0.40, 1.43), "screen", kind="raw")
        box((bulkhead_f - 0.06, door_half + 0.25, 1.125), (bulkhead_f - 0.055, door_half + 0.31, 1.185), "light_green", kind="raw")
        box((bulkhead_f - 0.10, -door_half - 0.50, 1.10), (bulkhead_f - 0.03, -door_half - 0.20, 1.50), "interior_panel")
        box((bulkhead_f - 0.104, -door_half - 0.40, 1.24), (bulkhead_f - 0.10, -door_half - 0.30, 1.36), "light_red", kind="raw")
        cyl((bulkhead_f - 0.11, -door_half - 0.36, 0.30), (bulkhead_f - 0.11, -door_half - 0.36, 0.78), 0.065, "hull_accent", n=14)
        cyl((bulkhead_f - 0.11, -door_half - 0.36, 0.78), (bulkhead_f - 0.11, -door_half - 0.36, 0.86), 0.025, "metal_dark", n=10)
        box((bulkhead_f - 0.05, -door_half - 0.44, 0.45), (bulkhead_f - 0.03, -door_half - 0.28, 0.50), "metal_dark")


def cabin_structural_ribs(profile, stations, wall_r=1.55):
    """Sculpted arched cabin wall/ceiling structural ribs framing clean interior wall panels."""
    pts = [Vector(p) for p in profile]
    for f in stations:
        outer_pts = [V(f, r + (0.01 if r > 0 else 0.0), u + 0.01) for r, u in pts]
        inner_pts = [
            V(
                f,
                r - 0.078 if i < 3 else r - (0.075 if i == 3 else 0.04 if i == 4 else 0.0),
                u - (0.0 if i < 3 else 0.03 if i == 3 else 0.072),
            )
            for i, (r, u) in enumerate(pts)
        ]
        for i in range(len(pts) - 1):
            ring = [outer_pts[i], outer_pts[i + 1], inner_pts[i + 1], inner_pts[i]]
            hexa([p + Vector((-0.048, 0, 0)) for p in ring] + [p + Vector((0.048, 0, 0)) for p in ring], "metal_dark")
        for u in (0.45, 1.05, 1.55):
            fastener((f, wall_r - 0.078, u), (0, -1, 0), radius=0.013, slot="metal_bare")


def ceiling_light_trough(f0=-3.35, f1=2.85, ceiling_u=2.36):
    """Recessed overhead cabin light troughs, ventilation spine, colour-coded pipes & grab rails."""
    # Central recessed ventilation louver spine along ceiling centreline
    with mirrored(False):
        box((f0 + 0.15, -0.32, ceiling_u - 0.03), (f1 - 0.10, 0.32, ceiling_u + 0.01), "interior_dark", kind="hard")
        for sf in spread(f0 + 0.55, f1 - 0.55, 5):
            louver_vent((sf - 0.32, -0.22, ceiling_u - 0.036), (sf + 0.32, 0.22, ceiling_u - 0.022), axis=0, pitch=0.065)
    # Recessed twin overhead light troughs + continuous conduits
    box((f0, 0.56, ceiling_u - 0.035), (f1, 0.80, ceiling_u + 0.01), "metal_dark")
    for lf in (-3.2, -1.65, -0.1, 1.45):
        lamp("cabin", "light_white", (lf, 0.60, ceiling_u - 0.042), (lf + 1.25, 0.76, ceiling_u - 0.034))
    pipe([V(f0 - 0.15, 1.16, ceiling_u - 0.26), V(f1 + 0.05, 1.16, ceiling_u - 0.26)], 0.034, "metal_bare", n=8)
    pipe([V(f0 - 0.15, 1.06, ceiling_u - 0.19), V(f1 + 0.05, 1.06, ceiling_u - 0.19)], 0.022, "hull_accent", n=8)
    pipe([V(f0 - 0.15, 1.25, ceiling_u - 0.34), V(0.4, 1.25, ceiling_u - 0.34), V(0.55, 1.30, ceiling_u - 0.44), V(f1 + 0.05, 1.30, ceiling_u - 0.44)], 0.018, "rubber", n=6)
    for cf in (-2.75, -1.6, -0.5, 0.5, 1.4, 2.4):
        box((cf - 0.03, 1.02, ceiling_u - 0.30), (cf + 0.03, 1.32, ceiling_u - 0.14), "metal_dark")
    pipe([V(f0 + 0.15, 0.42, ceiling_u - 0.16), V(f1 - 0.25, 0.42, ceiling_u - 0.16)], 0.017, "hazard", n=8)
    for gf in (-3.2, -1.75, -0.3, 1.15, 2.6):
        pipe([V(gf, 0.42, ceiling_u - 0.16), V(gf, 0.42, ceiling_u)], 0.014, "metal_dark", n=6, kind="raw")


def wall_locker_bank(bays, wall_r=1.55):
    """Modular EVA suit / weapon / med equipment lockers recessed against cabin wall."""
    for f0, f1 in bays:
        box((f0, wall_r - 0.47, 0.0), (f1, wall_r + 0.01, 2.02), "interior_dark")
        box((f0 + 0.03, wall_r - 0.488, 0.08), (f1 - 0.03, wall_r - 0.465, 1.96), "interior_panel")
        box((f1 - 0.10, wall_r - 0.51, 0.95), (f1 - 0.07, wall_r - 0.484, 1.17), "metal_bare", kind="fine")
        for u in (0.24, 1.70):
            for k in range(4):
                box((f0 + 0.10, wall_r - 0.493, u + k * 0.035), (f1 - 0.16, wall_r - 0.486, u + k * 0.035 + 0.018), "metal_dark", kind="raw")
        box((f0 + 0.10, wall_r - 0.492, 1.40), (f0 + 0.30, wall_r - 0.487, 1.48), "decal_dark", kind="raw")
        box((f1 - 0.22, wall_r - 0.492, 1.41), (f1 - 0.14, wall_r - 0.487, 1.46), "light_green", kind="raw")


def machinery_manifold_bay(f0, f1, wall_r=1.55, u0=0.68, u1=1.82):
    """Armored wall-mounted power/coolant manifold engineering panel with gauges & valves."""
    box((f0, wall_r - 0.16, u0), (f1, wall_r + 0.01, u1), "metal_dark", kind="hard")
    box((f0 + 0.04, wall_r - 0.18, u0 + 0.06), (f1 - 0.04, wall_r - 0.15, u1 - 0.06), "machinery", kind="fine")
    # Vertical braided coolant pipes & status screen
    for fp in (lerp(f0, f1, 0.22), lerp(f0, f1, 0.34)):
        cyl((fp, wall_r - 0.20, u0 + 0.10), (fp, wall_r - 0.20, u1 - 0.10), 0.022, "metal_bare", n=8, kind="raw")
    box((lerp(f0, f1, 0.52), wall_r - 0.195, lerp(u0, u1, 0.52)), (f1 - 0.08, wall_r - 0.175, u1 - 0.14), "screen", kind="raw")
    box((lerp(f0, f1, 0.52), wall_r - 0.195, u0 + 0.14), (lerp(f0, f1, 0.66), wall_r - 0.175, u0 + 0.22), "light_green", kind="raw")
    box((lerp(f0, f1, 0.72), wall_r - 0.195, u0 + 0.14), (lerp(f0, f1, 0.86), wall_r - 0.175, u0 + 0.22), "hazard", kind="raw")


def troop_jump_seat():
    """Wall-mounted armoured dropship crash seat: origin on floor at wall, local F into cabin."""
    for r in (-0.21, 0.21):
        pipe([V(0.04, r, 0.05), V(0.04, r, 1.50), V(0.10, r, 1.56)], 0.02, "metal_bare", n=8)
        pipe([V(0.05, r, 0.20), V(0.42, r, 0.42)], 0.016, "metal_bare", n=6, kind="raw")
    box((0.05, -0.23, 0.42), (0.47, 0.23, 0.455), "metal_dark")
    box((0.07, -0.21, 0.455), (0.46, 0.21, 0.51), "seat_fabric", kind="soft")
    box((0.05, -0.21, 0.54), (0.115, 0.21, 1.16), "seat_fabric", kind="soft")
    box((0.05, -0.13, 1.20), (0.125, 0.13, 1.42), "seat_fabric", kind="soft")
    box((0.03, -0.24, 0.50), (0.06, 0.24, 1.46), "metal_dark")
    for r in (-0.13, 0.13):
        pipe([V(0.08, r, 1.50), V(0.26, r, 1.62), V(0.44, r, 1.50), V(0.47, r, 1.30)], 0.020, "metal_dark", n=8)
        cyl((0.452, r, 1.42), (0.467, r, 1.32), 0.027, "hazard", n=8)
    for r in (-1, 1):
        box((0.16, r * 0.21, 0.505), (0.22, r * 0.06, 0.52), "rubber", kind="raw")
    box((0.165, -0.035, 0.515), (0.215, 0.035, 0.53), "metal_bare", kind="fine")


def cargo_crate(lo, hi, slot="hull_secondary"):
    """Modular ribbed aerospace cargo case with corner bumpers, latches & hazard stencil."""
    box(lo, hi, slot)
    f0, r0, u0 = lo
    f1, r1, u1 = hi
    for f in (f0, f1):
        for r in (r0, r1):
            box((f - 0.02, r - 0.02, u0), (f + 0.02, r + 0.02, u1 + 0.01), "metal_dark")
    box((f0 - 0.01, r0 - 0.012, u1 - 0.14), (f1 + 0.01, r1 + 0.012, u1 - 0.10), "metal_dark")
    r_face = min(r0, r1) - 0.004
    box((lerp(f0, f1, 0.12), r_face, lerp(u0, u1, 0.25)), (lerp(f0, f1, 0.50), r_face + 0.004, lerp(u0, u1, 0.55)), "hazard", kind="raw")
    for t in (0.25, 0.75):
        box((lerp(f0, f1, t) - 0.03, r_face - 0.012, u1 - 0.17), (lerp(f0, f1, t) + 0.03, r_face + 0.004, u1 - 0.07), "metal_bare", kind="fine")


# ----------------------------------------------------------------------------------------------
# Fleet Multi-Deck Reusable Interior Modules (Bunks, Mess, Reactor, Armory, Doors, Lifts, Stairs)
# ----------------------------------------------------------------------------------------------

def crew_bunk_module(length=2.10, depth=0.92, height=2.25):
    """Two-tier spacecraft crew sleeping berth alcove with reading lamps & storage drawers."""
    box((-length / 2, 0.0, 0.0), (length / 2, depth, 0.34), "interior_dark")
    for u in (0.34, 1.32):
        box((-length / 2 + 0.04, 0.04, u), (length / 2 - 0.04, depth - 0.04, u + 0.14), "seat_fabric", kind="soft")
        box((-length / 2 + 0.06, 0.10, u + 0.14), (-length / 2 + 0.42, depth - 0.10, u + 0.24), "interior_panel", kind="soft")
        box((-length / 2 + 0.02, 0.02, u + 0.68), (-length / 2 + 0.26, 0.08, u + 0.72), "light_white", kind="raw")
    for fx in (-length / 2, length / 2 - 0.08):
        box((fx, 0.0, 0.0), (fx + 0.08, depth, height), "metal_dark")
    box((-length / 2, 0.0, height - 0.08), (length / 2, depth, height), "interior_panel")


def mess_table_module(length=1.65, width=0.84):
    """Cantilevered spacecraft crew mess table with twin bench seats."""
    cyl((0.0, 0.0, 0.0), (0.0, 0.0, 0.74), 0.11, "metal_dark", n=14)
    box((-length / 2, -width / 2, 0.74), (length / 2, width / 2, 0.80), "interior_panel")
    for side in (-1, 1):
        ry = side * (width * 0.5 + 0.34)
        box((-length / 2 + 0.06, ry - 0.20, 0.42), (length / 2 - 0.06, ry + 0.20, 0.48), "seat_fabric", kind="soft")
        for fx in (-length * 0.32, length * 0.32):
            cyl((fx, ry, 0.0), (fx, ry, 0.42), 0.045, "metal_dark", n=10)


def reactor_core_module(radius=1.10, height=3.40):
    """Multi-ring spacecraft fusion reactor core column with glowing plasma containment rings."""
    cyl((0.0, 0.0, 0.0), (0.0, 0.0, 0.32), radius * 1.15, "metal_dark", n=24)
    cyl((0.0, 0.0, height - 0.32), (0.0, 0.0, height), radius * 1.15, "metal_dark", n=24)
    cyl((0.0, 0.0, 0.32), (0.0, 0.0, height - 0.32), radius * 0.52, "engine_glow", n=24, kind="raw")
    for u in spread(0.65, height - 0.65, 5):
        revolve((0.0, 0.0, u), (0.0, 0.0, 1.0), [(-0.08, radius), (0.08, radius), (0.08, radius * 0.74), (-0.08, radius * 0.74)], "metal_bare", n=24, loop=True)
    for i in range(6):
        a = 2.0 * math.pi * i / 6
        cx, cy = math.cos(a) * radius * 0.88, math.sin(a) * radius * 0.88
        cyl((cx, cy, 0.25), (cx, cy, height - 0.25), 0.075, "metal_dark", n=10)


def armory_rack_module(width=1.40, height=2.10):
    """Wall-mounted tactical rifle & EVA helmet armory locker."""
    box((-0.24, -width / 2, 0.0), (0.24, width / 2, height), "interior_dark")
    box((-0.26, -width / 2 + 0.04, 0.14), (-0.22, width / 2 - 0.04, height - 0.14), "machinery", kind="fine")
    for ry in spread(-width * 0.36, width * 0.36, 4):
        box((-0.29, ry - 0.03, 0.45), (-0.23, ry + 0.03, 1.48), "metal_dark", kind="fine")
        box((-0.30, ry - 0.015, 1.28), (-0.24, ry + 0.015, 1.46), "metal_bare", kind="raw")
    box((-0.26, -width * 0.40, height - 0.11), (-0.23, width * 0.40, height - 0.05), "light_white", kind="raw")


def blast_door_assembly(width=1.20, height=2.10, thickness=0.22, open_frac=0.85):
    """Modular bi-parting sci-fi blast door frame & recessed leaves."""
    hw = width * 0.5
    outer = [(hw + 0.18, 0.0), (hw + 0.18, height + 0.18), (-hw - 0.18, height + 0.18), (-hw - 0.18, 0.0)]
    inner = [(hw, 0.0), (hw, height), (-hw, height), (-hw, 0.0)]
    ring_frame([V(-thickness * 0.5, r, u) for r, u in outer], [V(-thickness * 0.5, r, u) for r, u in inner], (thickness, 0.0, 0.0), "metal_dark", closed=False)
    for side in (-1, 1):
        shift = side * hw * open_frac
        box((-0.05, shift + (0.0 if side > 0 else -hw), 0.02), (0.05, shift + (hw if side > 0 else 0.0), height - 0.02), "interior_panel")


def lift_car_and_shaft(width=2.0, length=2.0, shaft_height=6.0):
    """Walk-in vertical personnel lift car platform + guide rails."""
    hw, hl = width * 0.5, length * 0.5
    box((-hl, -hw, -0.14), (hl, hw, 0.0), "floor_grate")
    box((-hl, -hw, 2.24), (hl, hw, 2.38), "interior_dark")
    lamp("lift_shaft", "light_white", (-hl * 0.6, -hw * 0.6, 2.22), (hl * 0.6, hw * 0.6, 2.24))
    for sx in (-hl + 0.08, hl - 0.08):
        for sy in (-hw + 0.08, hw - 0.08):
            box((sx - 0.05, sy - 0.05, -0.2), (sx + 0.05, sy + 0.05, shaft_height), "metal_dark")


def stair_flight(steps=12, width=1.15, rise=0.22, run=0.28):
    """Industrial spacecraft stair flight ascending along +F from local origin."""
    hw = width * 0.5
    for i in range(steps):
        f0, u0 = i * run, i * rise
        box((f0, -hw, u0 + rise - 0.045), (f0 + run + 0.02, hw, u0 + rise), "floor_grate")
    for side in (-1, 1):
        bar(V(0.0, side * (hw + 0.03), 0.10), V(steps * run, side * (hw + 0.03), steps * rise + 0.10), 0.05, 0.18, "metal_dark")
        pipe([V(0.0, side * (hw + 0.03), 0.95), V(steps * run, side * (hw + 0.03), steps * rise + 0.95)], 0.022, "hazard", n=8)


def conduit_bundle_run(p0, p1, count=3, spacing=0.052, spread_dir=(0.0, 0.0, 1.0), clamp_count=4):
    """Bundled horizontal/vertical spacecraft pipe & conduit run with clamp brackets & inline valves."""
    a, b = Vector(p0), Vector(p1)
    axis = (b - a).normalized()
    sdir = Vector(spread_dir)
    sdir = (sdir - axis * sdir.dot(axis)).normalized()
    ndir = axis.cross(sdir).normalized()
    slots = ("metal_bare", "hull_accent", "rubber", "metal_dark")
    radii = (0.024, 0.018, 0.015, 0.020)
    span = (count - 1) * spacing
    for i in range(count):
        off = sdir * (i * spacing - span * 0.5)
        r = radii[i % len(radii)]
        pipe([a + off, b + off], r, slots[i % len(slots)], n=8)
        # Inline machined brass/steel pressure valve collar near midpoint on primary pipe
        if i == 0:
            mid = a.lerp(b, 0.45) + off
            revolve(mid, axis, [(-0.045, r * 1.65), (0.045, r * 1.65), (0.045, r * 1.1), (-0.045, r * 1.1)], "hazard", n=10, loop=True, kind="fine")
    # Clamp brackets spanning all conduits
    for t in spread(0.10, 0.90, max(2, clamp_count)):
        c_pos = a.lerp(b, t)
        bar(c_pos - sdir * (span * 0.5 + 0.045), c_pos + sdir * (span * 0.5 + 0.045), 0.032, 0.048, "metal_dark", kind="fine", up=ndir)


def wall_bay_module(length=1.40, height=2.25, variant="plain", wall_r=0.0):
    """Reusable angled ribbed pressure-bulkhead wall bay module.

    Variants: 'plain', 'locker', 'viewport', 'tech_panel', 'med_eva'.
    Built along F in [-length/2, +length/2], backing at R = wall_r facing -R (into room).
    """
    hl = length * 0.5
    # Structural outer ribs + base kickplate + upper acoustic cornice
    box((-hl, wall_r - 0.04, 0.0), (hl, wall_r + 0.04, height), "interior_panel")
    for fx in (-hl + 0.045, hl - 0.045):
        box((fx - 0.045, wall_r - 0.11, 0.0), (fx + 0.045, wall_r + 0.02, height), "metal_dark")
    box((-hl, wall_r - 0.08, 0.0), (hl, wall_r - 0.02, 0.16), "metal_dark")
    box((-hl + 0.06, wall_r - 0.075, height - 0.24), (hl - 0.06, wall_r - 0.03, height - 0.04), "interior_dark")

    if variant == "plain":
        # Clean horizontal ribbed composite panelling + recessed conduit rail
        for u in (0.62, 1.15, 1.68):
            box((-hl + 0.10, wall_r - 0.065, u - 0.018), (hl - 0.10, wall_r - 0.035, u + 0.018), "metal_dark", kind="fine")
        box((-hl + 0.12, wall_r - 0.082, 0.045), (hl - 0.12, wall_r - 0.075, 0.072), "light_white", kind="raw")
    elif variant == "locker":
        wall_locker_bank(((-hl + 0.10, hl - 0.10),), wall_r=wall_r)
    elif variant == "viewport":
        # Bevelled armored rectangular cabin viewport with glass & shutter rail
        outer = [V(-hl + 0.16, wall_r - 0.04, 0.86), V(hl - 0.16, wall_r - 0.04, 0.86),
                 V(hl - 0.16, wall_r - 0.04, 1.66), V(-hl + 0.16, wall_r - 0.04, 1.66)]
        inner = [V(-hl + 0.26, wall_r - 0.04, 0.96), V(hl - 0.26, wall_r - 0.04, 0.96),
                 V(hl - 0.26, wall_r - 0.04, 1.56), V(-hl + 0.26, wall_r - 0.04, 1.56)]
        ring_frame(outer, inner, (0.0, -0.07, 0.0), "metal_dark")
        box((-hl + 0.27, wall_r - 0.06, 0.97), (hl - 0.27, wall_r - 0.04, 1.55), "glass", kind="raw")
    elif variant == "tech_panel":
        machinery_manifold_bay(-hl + 0.12, hl - 0.12, wall_r=wall_r, u0=0.45, u1=1.85)
    elif variant == "med_eva":
        # Medical / EVA emergency station with O2 tanks & lit med-case
        box((-hl + 0.12, wall_r - 0.22, 0.22), (hl - 0.12, wall_r - 0.03, 1.92), "interior_dark")
        for fx in (-hl * 0.45, -hl * 0.18):
            cyl((fx, wall_r - 0.14, 0.32), (fx, wall_r - 0.14, 1.18), 0.072, "metal_bare", n=12)
            cyl((fx, wall_r - 0.14, 1.18), (fx, wall_r - 0.14, 1.28), 0.032, "hazard", n=10)
        box((0.02, wall_r - 0.24, 0.86), (hl - 0.18, wall_r - 0.06, 1.54), "interior_panel")
        box((0.18, wall_r - 0.248, 1.14), (hl - 0.34, wall_r - 0.238, 1.26), "light_red", kind="raw")
        box((-hl + 0.18, wall_r - 0.22, 1.84), (hl - 0.18, wall_r - 0.14, 1.89), "light_white", kind="raw")
