"""Fallow's ground and landing field: the slabs, the two pads and their markings, the blast wall,
the fuel farm, the service apron with its bowser and power cart, the cargo yard, the gateway sign,
the dock kiosk, the fence and gate, and the poles that carry power and lamps up the street."""

import math

from mathutils import Vector

import outpost_kit as kit
from outpost_kit import (TOP, bar, ball, box, cbox, chexa, cyl, floor_text, hexa, hose, lerp, note_light, note_spot, paint_box,
                         paint_line, paint_ring, pipe, placed, prism, revolve, section, slab, text)
from outpost_parts import (Op, Z, ac_unit, awning, barrel, bench, bush, cable, cone, container, crate, crate_stack, flat_roof,
                           flood_mast, hanging_cable, ladder, lamp_post, pallet, picnic_table, planter, sack, shell, sign_board,
                           string_lights, stud, wall, wheel, wood_crate, yaw_frame)

# The plan, in metres (f north, r east). Everything else is placed from these.
PAD = {"name": "pad_main", "centre": (-28.0, 0.0), "half": 20.0, "nose": (-1.0, 0.0, 0.0)}
PAD_B = {"name": "pad_apron", "centre": (-26.0, 37.0), "half": 11.0, "nose": (-1.0, 0.0, 0.0)}
STREET = {"f": (-8.0, 45.0), "r": (-5.0, 5.0)}
LANE = {"f": (15.0, 19.0), "r": (-30.0, 26.0)}
CANTINA = {"f": (3.0, 15.0), "r": (-16.0, -7.5), "h": 3.1}
WORKSHOP = {"f": (3.0, 15.0), "r": (7.5, 18.5), "eave": 3.3, "rise": 2.0}
GREENHOUSE = {"f": (21.5, 33.5), "r": (8.5, 14.5)}
TOWER = {"f": (47.0, 52.5), "r": (-2.75, 2.75)}
GATE_R = -30.0
BIKE_PARK = {"point": (-6.7, -8.3, TOP), "facing": (0.0, 1.0, 0.0)}
SHIP_RAMP_FOOT = 8.3

FOOTPRINTS = []     # {name, polygon [[f, r], ...]}: where structures cover the natural ground


def footprint(name, f0, f1, r0, r1):
    FOOTPRINTS.append({"name": name, "polygon": [[round(f0, 2), round(r0, 2)], [round(f1, 2), round(r0, 2)], [round(f1, 2), round(r1, 2)], [round(f0, 2), round(r1, 2)]]})


def footprint_poly(name, points):
    FOOTPRINTS.append({"name": name, "polygon": [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in points]})


# ----------------------------------------------------------------------------------------------
# Ground.
# ----------------------------------------------------------------------------------------------

def build_ground(rng):
    with section("slabs"):
        cf, cr = PAD["centre"]
        h = PAD["half"]
        slab("pad_main", cf - h, cf + h, cr - h, cr + h, panel=4.0, patch=0.12, rng=rng)
        slab("street", STREET["f"][0], STREET["f"][1], STREET["r"][0], STREET["r"][1], panel=2.5, patch=0.1, rng=rng)
        slab("service_apron", -22.0, -9.0, -27.0, -20.0, panel=3.3, patch=0.2, rng=rng)
        slab("taxi_link", -30.0, -22.0, 20.0, 26.0, panel=3.0, rng=rng)
        bf, br = PAD_B["centre"]
        bh = PAD_B["half"]
        slab("pad_apron", bf - bh, bf + bh, br - bh, br + bh, panel=3.7, patch=0.15, rng=rng)
        slab("cargo_yard", -8.0, 3.0, 5.0, 30.0, panel=2.8, patch=0.15, rng=rng)
        slab("west_plaza", -8.0, 3.0, -16.5, -5.0, panel=2.8, patch=0.1, rng=rng)
        slab("cantina_porch", 3.0, 15.0, -7.5, -5.0, panel=2.5, rng=rng)
        slab("workshop_porch", 3.0, 15.0, 5.0, 7.5, panel=2.5, patch=0.2, rng=rng)
        slab("lane_west", LANE["f"][0], LANE["f"][1], LANE["r"][0], -5.0, panel=2.0, patch=0.1, rng=rng)
        slab("lane_east", LANE["f"][0], LANE["f"][1], 5.0, LANE["r"][1], panel=2.0, patch=0.1, rng=rng)
        slab("hab_walk", 19.0, 43.0, -7.8, -5.0, panel=2.8, rng=rng)
        slab("greenhouse_path", 19.0, 21.5, 10.3, 12.7, panel=2.4, rng=rng)
        slab("tower_plaza", 45.0, 54.0, -7.0, 7.0, panel=3.0, patch=0.1, rng=rng)
        slab("power_pad", 19.0, 31.0, 20.0, 28.0, panel=4.0, rng=rng)
        slab("fuel_bund", -44.0, -27.0, -35.0, -24.0, panel=4.25, patch=0.3, rng=rng)
    for s in kit.SLABS:
        footprint(s["name"], s["f"][0], s["f"][1], s["r"][0], s["r"][1])


def edge_light(p, slot="light_blue"):
    f, r = p
    box((f - 0.09, r - 0.09, -0.03), (f + 0.09, r + 0.09, 0.075), "metal_dark", kind="raw")
    ball((f, r, 0.085), 0.06, slot, n=6, kind="raw", squash=0.8)


def pad_markings(pad, number, name, rng):
    cf, cr = pad["centre"]
    h = pad["half"]
    big = h > 15.0
    a, w = h - 0.9, 0.3
    paint_box(cf - a, cf + a, cr - a, cr - a + w)
    paint_box(cf - a, cf + a, cr + a - w, cr + a)
    paint_box(cf - a, cf - a + w, cr - a + w, cr + a - w)
    paint_box(cf + a - w, cf + a, cr - a + w, cr + a - w)
    ring = 13.0 if big else 7.0
    paint_ring((cf, cr), ring, 0.45 if big else 0.35, "tarmac_yellow", n=72 if big else 48)
    paint_ring((cf, cr), 2.6 if big else 1.8, 0.3, "tarmac_paint", n=32)
    for ang in (0, 45, 90, 135, 225, 270, 315):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        long = 2.2 if ang % 90 == 0 else 1.0
        paint_line((cf + c * (ring + 0.6), cr + s * (ring + 0.6)), (cf + c * (ring + 0.6 + long), cr + s * (ring + 0.6 + long)), 0.3, "tarmac_yellow")
    # Cross-hair through the middle and a broad arrow that shows which way the nose goes (south).
    cross = 1.5 if big else 1.0
    paint_box(cf - cross, cf + cross, cr - 0.12, cr + 0.12)
    paint_box(cf - 0.12, cf + 0.12, cr - cross, cr + cross)
    tip, back, half = (ring - 2.0, ring - 4.2, 1.9) if big else (ring - 1.2, ring - 2.6, 1.2)
    prism([(cf - tip, cr, TOP - 0.012), (cf - back, cr - half, TOP - 0.012), (cf - back, cr + half, TOP - 0.012)], (0, 0, 0.015), "tarmac_yellow", kind="raw")
    # Yellow brackets in the corners.
    for sf in (-1, 1):
        for sr in (-1, 1):
            c0, c1 = cf + sf * (a - 1.0), cr + sr * (a - 1.0)
            paint_box(min(c0, c0 - sf * 3.0), max(c0, c0 - sf * 3.0), min(c1, c1 - sr * 0.35), max(c1, c1 - sr * 0.35), "tarmac_yellow")
            paint_box(min(c0, c0 - sf * 0.35), max(c0, c0 - sf * 0.35), min(c1 - sr * 0.35, c1 - sr * 3.0), max(c1 - sr * 0.35, c1 - sr * 3.0), "tarmac_yellow")
    pixel = 0.42 if big else 0.26
    floor_text(number, (cf + (14.5 if big else 6.6), cr - (14.5 if big else 7.0), TOP), (1, 0, 0), pixel, "tarmac_paint", depth=0.003)
    floor_text(name, (cf - h + (2.4 if big else 1.6), cr, TOP), (1, 0, 0), pixel if big else 0.2, "tarmac_paint", depth=0.003)
    # Edge lights, just off the slab.
    step = 5.0 if big else 4.4
    count = int(round(2 * h / step))
    for i in range(count + 1):
        t = -h + 2 * h * i / count
        for p in ((cf - h - 0.2, cr + t), (cf + h + 0.2, cr + t), (cf + t, cr - h - 0.2), (cf + t, cr + h + 0.2)):
            if big and p[0] > cf + h and abs(p[1]) < 30.5 and p[1] > -17.0:
                continue                       # the street and the yards carry on from the north edge
            if big and p[1] < cr - h and -22.5 < p[0] < -8.5:
                continue                       # the service apron
            if big and p[1] > cr + h and -30.5 < p[0] < -21.5:
                continue                       # the taxi link
            if not big and p[1] < cr - h and -30.5 < p[0] < -21.5:
                continue
            edge_light(p, "light_blue" if big else "light_amber")


def build_pads(rng):
    with section("pad_markings"):
        pad_markings(PAD, "01", "FALLOW", rng)
        pad_markings(PAD_B, "02", "APRON", rng)
        cf, cr = PAD["centre"]
        # The way off the pad to the street: two lines from where the ramp comes down to the north edge.
        for r in (-1.6, 1.6):
            paint_line((cf + SHIP_RAMP_FOOT + 1.2, r), (cf + PAD["half"] - 1.4, r), 0.14, "tarmac_paint")
        for i in range(6):
            f = cf + SHIP_RAMP_FOOT + 1.6 + i * 1.5
            paint_line((f, -1.6), (f + 0.9, 0.0), 0.12, "tarmac_paint")
            paint_line((f, 1.6), (f + 0.9, 0.0), 0.12, "tarmac_paint")
        with placed((-8.25, -5.0, TOP), forward=(0, 1, 0)):
            kit.stripes(10.0, 0.7, thick=0.003, pitch=0.7, slots=("tarmac_yellow", "concrete_dark"), sink=0.012)
        # Taxi line to the apron.
        paint_line((-26.0, 19.0), (-26.0, 27.0), 0.2, "tarmac_yellow")
    with section("pad_lights"):
        h = PAD["half"]
        for p in ((cf - h - 1.6, cr - h - 1.2), (cf - h - 1.6, cr + h + 1.6), (cf + h - 1.4, cr - h - 1.6)):
            flood_mast((p[0], p[1], 0.0), (cf + (p[0] - cf) * 0.35, cr + (p[1] - cr) * 0.35), height=10.0, heads=3, lumens=90000, radius=45.0)
            footprint("flood_mast", p[0] - 0.3, p[0] + 0.3, p[1] - 0.3, p[1] + 0.3)
        flood_mast((cf + h - 1.3, cr + h + 1.3, 0.0), (cf + 7.0, cr + 7.0), height=10.0, heads=3, lumens=90000, radius=45.0)
        footprint("flood_mast", cf + h - 1.6, cf + h - 1.0, cr + h + 1.0, cr + h + 1.6)
        bf, br = PAD_B["centre"]
        bh = PAD_B["half"]
        flood_mast((bf - bh - 1.4, br + bh + 1.4, 0.0), (bf, br), height=8.0, heads=2, lumens=60000, radius=32.0)
        footprint("flood_mast", bf - bh - 1.7, bf - bh - 1.1, br + bh + 1.1, br + bh + 1.7)


def build_blast_wall(rng):
    """Slanted concrete deflectors along the pad's west side, between the pad and the fuel farm."""
    with section("blast_wall"):
        f = -47.0
        index = 0
        while f < -24.5:
            g = f + 3.8
            r_in, r_out = -21.1, -22.3
            pts = [(f, r_out, -0.3), (f, r_in, -0.3), (f, r_in - 0.55, 3.3), (f, r_out + 0.2, 3.3),
                   (g, r_out, -0.3), (g, r_in, -0.3), (g, r_in - 0.55, 3.3), (g, r_out + 0.2, 3.3)]
            hexa(pts, "concrete" if index % 3 else "concrete_light", kind="big")
            chexa(pts, tag="wall")
            box((f - 0.02, r_out - 0.25, -0.3), (g + 0.02, r_in + 0.2, 0.22), "concrete_dark", kind="hard")
            for i in range(8):
                fa = lerp(f, g, i / 8)
                box((fa + 0.01, r_out + 0.16, 3.3), (fa + 3.8 / 8 - 0.01, r_in - 0.51, 3.42), ("hazard", "decal_dark")[i % 2], kind="trim")
            # Buttresses behind, lifting eyes on top, a stencilled number.
            for fa in (f + 0.7, g - 1.0):
                hexa([(fa, r_out + 0.1, 0.2), (fa + 0.3, r_out + 0.1, 0.2), (fa + 0.3, r_out + 0.2, 2.6), (fa, r_out + 0.2, 2.6),
                      (fa, r_out - 0.9, 0.2), (fa + 0.3, r_out - 0.9, 0.2), (fa + 0.3, r_out - 0.2, 0.5), (fa, r_out - 0.2, 0.5)], "concrete", kind="hard")
                cyl((fa + 0.15, (r_out + r_in) / 2 - 0.15, 3.42), (fa + 0.15, (r_out + r_in) / 2 - 0.15, 3.5), 0.06, "metal_dark", n=6, kind="raw")
            slope = Vector((0.0, -0.55, 3.6)).normalized()
            base = Vector(((f + g) / 2, r_in - 0.55 * (2.3 / 3.6), 2.0))
            normal = Vector((0.0, 3.6, 0.55)).normalized()
            text(f"B{index + 1}", base, (1, 0, 0), slope, 0.07, "decal_dark", depth=0.004, sink=0.01)
            footprint("blast_wall", f, g, r_out - 0.9, r_in + 0.2)
            f = g + 0.08
            index += 1


def tank_horizontal(c, length, radius, slot, band="hull_accent", label=None):
    """A horizontal tank on two saddles, its axis along F from c."""
    f, r, u = c
    profile = [(0.0, 0.0), (0.12, radius * 0.55), (0.32, radius * 0.88), (0.55, radius)]
    ringed = [(0.55 + 0.9, radius), (0.55 + 0.92, radius * 1.02), (0.55 + 1.1, radius * 1.02), (0.55 + 1.12, radius)]
    tail = [(length - 0.55 - 1.12, radius), (length - 0.55 - 1.1, radius * 1.02), (length - 0.55 - 0.92, radius * 1.02), (length - 0.55 - 0.9, radius),
            (length - 0.55, radius), (length - 0.32, radius * 0.88), (length - 0.12, radius * 0.55), (length, 0.0)]
    full = profile + ringed + tail
    slots = [slot] * 4 + [band] * 3 + [slot] + [band] * 3 + [slot] * 4
    revolve((f, r, u), (1, 0, 0), full, slots, n=20, kind="round")
    for fa in (f + 1.4, f + length - 1.8):
        hexa([(fa, r - radius * 0.95, 0.0), (fa + 0.4, r - radius * 0.95, 0.0), (fa + 0.4, r + radius * 0.95, 0.0), (fa, r + radius * 0.95, 0.0),
              (fa, r - radius * 0.7, u - radius * 0.55), (fa + 0.4, r - radius * 0.7, u - radius * 0.55), (fa + 0.4, r + radius * 0.7, u - radius * 0.55), (fa, r + radius * 0.7, u - radius * 0.55)],
             "concrete", kind="hard")
    cyl((f + length * 0.5, r, u + radius - 0.03), (f + length * 0.5, r, u + radius + 0.22), 0.28, "metal_dark", n=10, kind="round")
    cyl((f + length * 0.5, r, u + radius + 0.22), (f + length * 0.5, r, u + radius + 0.26), 0.33, "metal_bare", n=10, kind="raw")
    cbox((f + 0.2, r - radius * 0.85, 0.0), (f + length - 0.2, r + radius * 0.85, u + radius), tag="prop")


def build_fuel_farm(rng):
    with section("fuel_farm"):
        f0, f1, r0, r1 = -44.0, -27.0, -35.0, -24.0
        # A kerb round the bund.
        for lo, hi in (((f0, r0), (f1, r0 + 0.25)), ((f0, r1 - 0.25), (f1, r1)), ((f0, r0 + 0.25), (f0 + 0.25, r1 - 0.25))):
            box((lo[0], lo[1], TOP - 0.02), (hi[0], hi[1], 0.5), "concrete", kind="hard")
            cbox((lo[0], lo[1], 0.0), (hi[0], hi[1], 0.5), tag="wall")
        box((f1 - 0.25, r0 + 0.25, TOP - 0.02), (f1, r1 - 3.2, 0.5), "concrete", kind="hard")
        cbox((f1 - 0.25, r0 + 0.25, 0.0), (f1, r1 - 3.2, 0.5), tag="wall")
        with placed((f0 + 0.26, r1 - 0.24, 0.5), forward=(1, 0, 0), up=(0, 0, 1)):
            kit.stripes(f1 - f0 - 0.5, 0.23, thick=0.003, pitch=0.5, sink=0.01)
        tank_horizontal((-42.6, -27.0, 1.85), 7.2, 1.25, "hull_primary")
        tank_horizontal((-42.6, -30.6, 1.85), 7.2, 1.25, "hull_primary", band="hazard")
        # A smaller upright tank, older.
        revolve((-41.2, -33.6, TOP), Z, [(0.0, 0.85), (0.1, 0.9), (1.1, 0.9), (1.12, 0.93), (1.2, 0.93), (1.22, 0.9), (2.3, 0.9), (2.55, 0.6), (2.62, 0.0)],
                ["rust", "corrugated", "rust", "rust", "rust", "corrugated", "corrugated", "rust"], n=14, kind="round")
        cbox((-42.0, -34.4, 0.0), (-40.4, -32.8, 2.6), tag="prop")
        ladder((-42.6 + 3.9, -27.0 + 1.22, TOP), 2.9, (0, 1, 0), stand=0.12)
        # Pump skid.
        box((-33.6, -32.6, TOP), (-30.4, -30.2, TOP + 0.14), "metal_dark", kind="hard")
        box((-33.3, -32.3, TOP + 0.14), (-31.9, -30.6, 1.25), "hull_secondary", kind="hard")
        kit.grille((-33.2, -30.6, 0.4), (-32.0, -30.585, 1.1), 2, pitch=0.08)
        cyl((-31.5, -31.4, TOP + 0.14), (-31.5, -31.4, 0.95), 0.3, "hull_accent", n=12, kind="round")
        cyl((-31.5, -31.4, 0.95), (-31.5, -31.4, 1.05), 0.2, "metal_bare", n=10, kind="raw")
        box((-33.3, -30.62, 1.25), (-32.7, -30.5, 1.75), "metal_dark", kind="trim")
        box((-33.22, -30.5, 1.42), (-32.78, -30.49, 1.68), "screen", kind="raw")
        cbox((-33.6, -32.6, 0.0), (-30.4, -30.2, 1.3), tag="prop")
        # Pipework: tanks to pump, pump out through the gap in the kerb and north to the hose reel.
        for r in (-27.0, -30.6):
            pipe([(-35.4, r, 0.62), (-34.6, r, 0.45), (-34.2, r, 0.3), (-34.2, -31.4, 0.3), (-33.4, -31.4, 0.3)], 0.07, "metal_bare", n=8)
            cyl((-34.9, r, 0.52), (-34.9, r, 0.82), 0.05, "metal_dark", n=6, kind="raw")
            revolve((-34.9, r, 0.82), Z, [(0.0, 0.03), (0.0, 0.15), (0.03, 0.15), (0.03, 0.03)], "hull_accent", n=10, kind="raw", loop=True)
        run = [(-30.6, -31.4, 0.3), (-28.2, -31.4, 0.3), (-28.2, -25.6, 0.3), (-26.2, -25.6, 0.22), (-21.6, -25.6, 0.22), (-20.9, -25.6, 0.45)]
        pipe(run, 0.06, "metal_bare", n=8)
        for p in ((-28.2, -29.0), (-28.2, -27.0), (-25.0, -25.6), (-23.0, -25.6)):
            box((p[0] - 0.12, p[1] - 0.12, 0.0), (p[0] + 0.12, p[1] + 0.12, 0.22 if p[0] > -27 else 0.24), "concrete_dark", kind="raw")
        # Drums and a warning board.
        for i, (f, r) in enumerate(((-28.6, -33.8), (-29.3, -34.0), (-28.9, -33.2), (-36.0, -34.2))):
            barrel((f, r, TOP), slot=("cargo_rust", "hazard", "cargo_teal", "rust")[i])
        sign_board("FUEL", (-27.0 + 0.6, -29.0, 1.3), (1, 0, 0), 0.05, slot="hazard", board="decal_dark")
        for r in (-29.5, -28.5):
            box((-26.44, r - 0.03, 0.0), (-26.36, r + 0.03, 1.3), "metal_dark", kind="raw")
        lamp_post((-36.4, -24.6, TOP), height=5.5, arm=(0, -1), kind_name="fuel_farm_lamp", lumens=14000, radius=18.0)
        footprint("fuel_tanks", -42.6, -35.4, -32.0, -25.6)


def bowser():
    """A fuel bowser: a tank trailer with a pump cabinet and a hose reel. Local F is the tow bar end."""
    box((-1.7, -0.6, 0.48), (1.7, 0.6, 0.62), "metal_dark", kind="hard")
    for x in (-1.05, 0.95):
        for side in (-1, 1):
            wheel((x, side * 0.66, 0.34), (0, 1, 0), radius=0.34, width=0.22)
            box((x - 0.42, side * 0.58 - 0.16, 0.7), (x + 0.42, side * 0.58 + 0.16, 0.74), "hull_secondary", kind="trim")
    profile = [(0.0, 0.0), (0.08, 0.42), (0.2, 0.6), (0.34, 0.66), (0.9, 0.66), (0.92, 0.685), (1.02, 0.685), (1.04, 0.66),
               (1.55, 0.66), (1.57, 0.685), (1.67, 0.685), (1.69, 0.66), (2.2, 0.66), (2.34, 0.6), (2.46, 0.42), (2.54, 0.0)]
    slots = ["hull_primary"] * 4 + ["hull_accent"] * 3 + ["hull_primary"] + ["hull_accent"] * 3 + ["hull_primary"] * 4
    revolve((-1.0, 0.0, 1.32), (1, 0, 0), profile, slots, n=18, kind="round")
    for x in (-0.55, 0.95):
        box((x, -0.5, 0.62), (x + 0.16, 0.5, 0.9), "metal_dark", kind="trim")
    cyl((0.27, 0.0, 1.95), (0.27, 0.0, 2.08), 0.2, "metal_dark", n=10, kind="round")
    box((-0.6, -0.16, 1.97), (1.1, 0.16, 2.0), "floor_grate", kind="trim")
    # Pump cabinet at the back, with the reel.
    box((-1.72, -0.62, 0.62), (-1.08, 0.62, 1.7), "hull_secondary", kind="hard")
    box((-1.735, -0.5, 1.2), (-1.72, -0.05, 1.58), "metal_dark", kind="raw")
    box((-1.74, -0.44, 1.3), (-1.735, -0.12, 1.52), "screen", kind="raw")
    revolve((-1.9, 0.33, 1.05), (1, 0, 0), [(0.0, 0.3), (0.02, 0.3), (0.02, 0.12), (0.16, 0.12), (0.16, 0.3), (0.18, 0.3)], "metal_dark", n=12, kind="raw")
    revolve((-1.875, 0.33, 1.05), (1, 0, 0), [(0.0, 0.14), (0.0, 0.24), (0.13, 0.24), (0.13, 0.14)], "rubber", n=12, kind="raw", loop=True)
    box((-0.35, -0.672, 1.12), (0.75, -0.66, 1.5), "hazard", kind="raw")
    text("FUEL", (0.2, -0.672, 1.2), (-1, 0, 0), (0, 0, 1), 0.035, "decal_dark", depth=0.004, sink=0.0)
    box((-0.35, 0.66, 1.12), (0.75, 0.672, 1.5), "hazard", kind="raw")
    text("FUEL", (0.2, 0.672, 1.2), (1, 0, 0), (0, 0, 1), 0.035, "decal_dark", depth=0.004, sink=0.0)
    # Tow bar and jockey wheel, beacon, mudguards.
    bar((1.7, 0.0, 0.55), (2.7, 0.0, 0.5), 0.1, 0.08, "metal_dark", kind="trim")
    cyl((2.72, 0.0, 0.42), (2.72, 0.0, 0.6), 0.06, "metal_bare", n=8, kind="raw")
    cyl((2.3, 0.0, 0.14), (2.3, 0.0, 0.52), 0.035, "metal_bare", n=6, kind="raw")
    wheel((2.3, 0.0, 0.13), (0, 1, 0), radius=0.13, width=0.08)
    cyl((-1.4, 0.0, 1.7), (-1.4, 0.0, 1.78), 0.06, "metal_dark", n=8, kind="raw")
    ball((-1.4, 0.0, 1.82), 0.07, "light_amber", n=8, kind="raw")
    cbox((-1.75, -0.7, 0.0), (1.75, 0.7, 2.0), tag="prop")
    cbox((1.75, -0.08, 0.3), (2.75, 0.08, 0.62), tag="prop")


def power_cart():
    """A ground power unit on a four-wheel cart. Local F is the tow bar end."""
    box((-1.0, -0.55, 0.34), (1.0, 0.55, 0.44), "metal_dark", kind="hard")
    for x in (-0.7, 0.7):
        for side in (-1, 1):
            wheel((x, side * 0.6, 0.2), (0, 1, 0), radius=0.2, width=0.14)
    box((-0.95, -0.52, 0.44), (0.55, 0.52, 1.3), "hull_accent", kind="hard")
    box((-0.95, -0.5, 1.3), (0.55, 0.5, 1.36), "hull_secondary", kind="trim")
    for side in (-1, 1):
        kit.grille((-0.8, side * 0.52 - 0.008, 0.6), (0.1, side * 0.52 + 0.008, 1.15), 2, pitch=0.07)
        box((0.18, side * 0.52 - 0.006, 0.55), (0.48, side * 0.52 + 0.006, 0.75), "hazard", kind="raw")
    box((0.55, -0.45, 0.44), (0.95, 0.45, 1.05), "hull_secondary", kind="hard")
    hexa([(0.55, -0.42, 1.05), (0.95, -0.42, 1.05), (0.95, 0.42, 1.05), (0.55, 0.42, 1.05),
          (0.55, -0.42, 1.3), (0.62, -0.42, 1.3), (0.62, 0.42, 1.3), (0.55, 0.42, 1.3)], "metal_dark", kind="trim")
    hexa([(0.66, -0.3, 1.262), (0.9, -0.3, 1.082), (0.9, 0.1, 1.082), (0.66, 0.1, 1.262),
          (0.665, -0.3, 1.27), (0.905, -0.3, 1.09), (0.905, 0.1, 1.09), (0.665, 0.1, 1.27)], "screen", kind="raw")
    for i in range(3):
        cyl((0.78, 0.2 + i * 0.07, 1.17), (0.8, 0.2 + i * 0.07, 1.2), 0.018, ("light_green", "light_amber", "light_red")[i], n=6, kind="raw")
    # Cable drum at the back and the cable laid out beside it.
    revolve((-1.2, 0.0, 0.85), (0, 1, 0), [(-0.3, 0.32), (-0.27, 0.32), (-0.27, 0.12), (0.27, 0.12), (0.27, 0.32), (0.3, 0.32)], "metal_dark", n=12, kind="raw")
    revolve((-1.2, 0.0, 0.85), (0, 1, 0), [(-0.25, 0.14), (-0.25, 0.25), (0.25, 0.25), (0.25, 0.14)], "rubber", n=12, kind="raw", loop=True)
    for side in (-1, 1):
        box((-1.25, side * 0.36 - 0.03, 0.44), (-1.0, side * 0.36 + 0.03, 0.9), "metal_dark", kind="raw")
    bar((1.0, 0.0, 0.4), (1.8, 0.0, 0.46), 0.08, 0.06, "metal_dark", kind="trim")
    cyl((1.82, -0.18, 0.46), (1.82, 0.18, 0.46), 0.022, "metal_bare", n=6, kind="raw")
    cyl((-0.5, 0.3, 1.36), (-0.5, 0.3, 1.44), 0.05, "metal_dark", n=8, kind="raw")
    ball((-0.5, 0.3, 1.48), 0.06, "light_amber", n=8, kind="raw")
    cbox((-1.5, -0.62, 0.0), (1.0, 0.62, 1.36), tag="prop")


def hose_reel_stand():
    """A fixed hose reel: an A-frame, a drum of fuel hose, and the nozzle hung on its bracket."""
    box((-0.55, -0.5, 0.0), (0.55, 0.5, 0.06), "metal_dark", kind="hard")
    for side in (-1, 1):
        for x in (-0.4, 0.4):
            bar((x, side * 0.42, 0.06), (0.0, side * 0.42, 1.05), 0.06, 0.06, "hull_accent", kind="trim")
        cyl((0.0, side * 0.42 - 0.04, 1.05), (0.0, side * 0.42 + 0.04, 1.05), 0.07, "metal_dark", n=8, kind="raw")
    revolve((0.0, 0.0, 1.05), (0, 1, 0), [(-0.36, 0.62), (-0.33, 0.62), (-0.33, 0.2), (0.33, 0.2), (0.33, 0.62), (0.36, 0.62)], "hull_secondary", n=16, kind="raw")
    for i in range(6):
        y = -0.3 + i * 0.105
        revolve((0.0, y, 1.05), (0, 1, 0), [(0.0, 0.3), (0.0, 0.44), (0.1, 0.44), (0.1, 0.3)], "rubber", n=14, kind="raw", loop=True)
    cyl((0.0, 0.42, 1.05), (0.0, 0.58, 1.05), 0.03, "metal_bare", n=6, kind="raw")
    bar((0.0, 0.58, 1.05), (0.0, 0.58, 1.3), 0.03, 0.03, "metal_bare", kind="raw")
    box((-0.1, -0.52, 0.06), (0.1, -0.44, 0.5), "hazard", kind="trim")
    cbox((-0.55, -0.5, 0.0), (0.55, 0.5, 1.7), tag="prop")


def build_service_apron(rng):
    with section("pad_gear"):
        with yaw_frame((-13.0, -24.2, TOP), 96.0):
            bowser()
        footprint("fuel_bowser", -14.8, -11.2, -26.0, -22.4)
        with yaw_frame((-10.6, -22.2, TOP), 20.0):
            power_cart()
            hose([(-1.25, 0.0, 0.6), (-1.5, -0.3, 0.1), (-1.2, -1.0, 0.03), (-0.2, -1.3, 0.03), (0.8, -1.1, 0.03), (1.3, -1.5, 0.03),
                  (0.6, -2.0, 0.03), (-0.5, -1.8, 0.03), (-0.7, -1.3, 0.05)], 0.028, "rubber", n=6, steps=5)
        with yaw_frame((-20.6, -25.6, TOP), 0.0):
            hose_reel_stand()
        # The fuel hose, run out from the reel across the apron to the pad's edge, its nozzle on a stand.
        hose([(-20.6, -25.2, 0.72), (-20.3, -24.6, 0.12), (-19.6, -23.6, 0.1), (-18.2, -23.0, 0.1), (-17.2, -23.6, 0.1), (-16.6, -22.6, 0.1),
              (-17.4, -21.6, 0.1), (-18.6, -21.2, 0.1), (-19.2, -20.9, 0.35), (-19.25, -20.85, 0.86)], 0.04, "rubber", n=8, steps=5)
        box((-19.4, -21.0, TOP), (-19.1, -20.7, TOP + 0.04), "metal_dark", kind="trim")
        cyl((-19.25, -20.85, TOP), (-19.25, -20.85, 0.9), 0.03, "hazard", n=6, kind="raw")
        cyl((-19.25, -20.85, 0.86), (-19.25, -20.6, 1.0), 0.045, "metal_bare", n=8, kind="raw")
        cbox((-19.35, -20.95, 0.0), (-19.15, -20.75, 1.0), tag="post")
        for p in ((-9.6, -20.5), (-21.6, -20.5), (-14.2, -20.6), (-12.2, -26.4)):
            cone((p[0], p[1], TOP))
        # Chocks, an extinguisher post, drums, a tool crate.
        for i, f in enumerate((-17.9, -17.3)):
            hexa([(f, -26.3, TOP), (f + 0.35, -26.3, TOP), (f + 0.35, -26.0, TOP), (f, -26.0, TOP),
                  (f + 0.05, -26.3, TOP + 0.18), (f + 0.12, -26.3, TOP + 0.18), (f + 0.12, -26.0, TOP + 0.18), (f + 0.05, -26.0, TOP + 0.18)], "hazard", kind="trim")
        box((-9.7, -26.6, TOP), (-9.5, -26.4, 1.5), "metal_dark", kind="trim")
        box((-9.82, -26.72, 0.75), (-9.38, -26.28, 1.45), "hull_accent", kind="hard")
        box((-9.836, -26.62, 0.95), (-9.82, -26.38, 1.25), "tarmac_paint", kind="raw")
        cbox((-9.82, -26.72, 0.0), (-9.38, -26.28, 1.5), tag="post")
        barrel((-21.3, -26.3, TOP), slot="hazard")
        barrel((-20.6, -26.5, TOP), slot="cargo_rust")
        crate((-16.2, -26.6, TOP), (-15.2, -25.9, TOP + 0.6), "hull_secondary")
        lamp_post((-22.4, -22.6, 0.0), height=5.5, arm=(1, 0), kind_name="apron_lamp", lumens=14000, radius=18.0)
        footprint("ground_power_cart", -12.0, -9.4, -23.2, -21.2)
        footprint("hose_reel", -21.2, -20.0, -26.2, -25.0)
        note_spot("worker", (-15.4, -22.4, TOP), (-0.3, -1.0, 0.0), "stand", "ground crew by the fuel bowser on the service apron")


def build_gateway(rng):
    """The arch over the mouth of the street, with the outpost's name."""
    with section("gateway"):
        f = -6.9
        for side in (-1, 1):
            r = side * 5.75
            box((f - 0.35, r - 0.35, TOP - 0.02), (f + 0.35, r + 0.35, 0.3), "concrete", kind="hard")
            box((f - 0.2, r - 0.2, 0.3), (f + 0.2, r + 0.2, 6.6), "hull_secondary", kind="hard")
            for i in range(4):
                box((f - 0.215, r - 0.215, 0.3 + i * 0.3), (f + 0.215, r + 0.215, 0.6 + i * 0.3), ("hazard", "decal_dark")[i % 2], kind="trim")
            bar((f, r - side * 0.2, 4.2), (f, r - side * 1.5, 5.3), 0.1, 0.1, "hull_secondary", kind="trim")
            box((f - 0.26, r - 0.26, 6.6), (f + 0.26, r + 0.26, 6.7), "metal_dark", kind="trim")
            ball((f, r, 6.78), 0.09, "light_amber", n=8, kind="raw")
            cbox((f - 0.35, r - 0.35, 0.0), (f + 0.35, r + 0.35, 0.3), tag="post")
            cbox((f - 0.2, r - 0.2, 0.0), (f + 0.2, r + 0.2, 6.6), tag="post")
            footprint("gateway_post", f - 0.35, f + 0.35, r - 0.35, r + 0.35)
        for u in (5.25, 6.5):
            box((f - 0.09, -5.6, u - 0.07), (f + 0.09, 5.6, u + 0.07), "hull_secondary", kind="trim")
        for i in range(10):
            ra, rb = -5.5 + i * 1.1, -5.5 + (i + 1) * 1.1
            if abs((ra + rb) / 2) < 3.4:
                continue
            p0, p1 = ((f, ra, 5.3), (f, rb, 6.45)) if i % 2 == 0 else ((f, ra, 6.45), (f, rb, 5.3))
            bar(p0, p1, 0.05, 0.05, "metal_dark", kind="raw")
        half, high = sign_board("FALLOW", (f, 0.0, 5.34), (-1, 0, 0), 0.13, slot="sign_glow", both=True)
        box((f - 0.03, -half, 5.3), (f + 0.03, half, 5.34), "hull_accent", kind="raw")
        for r in (-2.4, 0.0, 2.4):
            for side in (-1, 1):
                bar((f + side * 0.06, r, 6.55), (f + side * 0.55, r, 6.75), 0.035, 0.035, "metal_dark", kind="raw")
                box((f + side * 0.5, r - 0.12, 6.68), (f + side * 0.66, r + 0.12, 6.8), "hull_secondary", kind="trim")
                box((f + side * 0.52, r - 0.1, 6.672), (f + side * 0.64, r + 0.1, 6.682), "light_white", kind="raw")
        cbox((f - 0.1, -5.6, 5.2), (f + 0.1, 5.6, 6.6), tag="beam")
        note_light("sign_lamp", (f - 0.9, 0.0, 6.5), colour=(1.0, 0.85, 0.6), lumens=9000, radius=10.0)
        # A plate on the west post.
        with placed((f - 0.215, -5.75, 1.75), forward=(0, 1, 0)):
            box((-0.17, -0.012, -0.04), (0.17, 0.004, 0.36), "tarmac_paint", kind="raw")
        text("POP 34", (f - 0.22, -5.75, 2.0), (0, 1, 0), (0, 0, 1), 0.008, "decal_dark", depth=0.002, sink=0.0)
        text("ELEV 612", (f - 0.22, -5.75, 1.9), (0, 1, 0), (0, 0, 1), 0.006, "decal_dark", depth=0.002, sink=0.0)
        text("LANDING FEE 40", (f - 0.22, -5.75, 1.8), (0, 1, 0), (0, 0, 1), 0.0035, "decal_dark", depth=0.002, sink=0.0)


def build_kiosk(rng):
    """The dock master's booth beside the gateway, and the console he works at."""
    with section("kiosk"):
        f0, f1, r0, r1, h = -5.0, -2.4, 6.9, 9.9, 2.55
        shell(f0, f1, r0, r1, h, {
            "s": [Op(0.5, 2.5, 0.95, 2.05, "window", mullions=1, lit=True, blind=0.2)],
            "w": [Op(0.55, 2.05, 0.95, 2.05, "window", lit=True, blind=0.45)],
            "n": [Op(1.0, 1.95, 0.0, 2.05, "door", leaf="hull_accent")],
        }, rng, t=0.2, post=0.26, panel=1.3, see_through=False, clad_in=False, collide=False, band="hull_accent", details=0.2)
        flat_roof(f0, f1, r0, r1, h, rng, over=0.3, parapet=0.12, collide=False)
        cbox((f0, r0, 0.0), (f1, r1, h + 0.22), tag="building")
        box((f0 + 0.6, r0 + 0.5, h + 0.22), (f0 + 1.3, r0 + 1.3, h + 0.62), "hull_primary", kind="hard")
        cyl((f1 - 0.5, r1 - 0.5, h + 0.2), (f1 - 0.5, r1 - 0.5, h + 2.6), 0.025, "metal_bare", n=6, kind="raw")
        cyl((f1 - 0.5, r0 + 0.6, h + 0.22), (f1 - 0.5, r0 + 0.6, h + 0.5), 0.05, "metal_dark", n=8, kind="raw")
        ball((f1 - 0.5, r0 + 0.6, h + 0.56), 0.09, "light_amber", n=8, kind="raw")
        half, high = sign_board("DOCK", ((f0 + f1) / 2, r0 - 0.2, h + 0.26), (0, -1, 0), 0.05, slot="tarmac_paint")
        footprint("dock_kiosk", f0, f1, r0, r1)
        # The console outside: a lectern with a tilted screen, on the pad's edge.
        cf, cr = -7.35, 8.2
        box((cf - 0.2, cr - 0.45, TOP), (cf + 0.2, cr + 0.45, 0.95), "hull_secondary", kind="hard")
        hexa([(cf - 0.24, cr - 0.5, 0.95), (cf + 0.3, cr - 0.5, 0.95), (cf + 0.3, cr + 0.5, 0.95), (cf - 0.24, cr + 0.5, 0.95),
              (cf - 0.24, cr - 0.5, 1.28), (cf - 0.14, cr - 0.5, 1.28), (cf - 0.14, cr + 0.5, 1.28), (cf - 0.24, cr + 0.5, 1.28)], "metal_dark", kind="hard")
        hexa([(cf - 0.1, cr - 0.4, 1.262), (cf + 0.26, cr - 0.4, 1.0), (cf + 0.26, cr + 0.4, 1.0), (cf - 0.1, cr + 0.4, 1.262),
              (cf - 0.094, cr - 0.4, 1.27), (cf + 0.266, cr - 0.4, 1.008), (cf + 0.266, cr + 0.4, 1.008), (cf - 0.094, cr + 0.4, 1.27)], "screen", kind="raw")
        box((cf - 0.21, cr - 0.3, 0.3), (cf - 0.2, cr + 0.3, 0.42), "hazard", kind="raw")
        cbox((cf - 0.24, cr - 0.5, 0.0), (cf + 0.3, cr + 0.5, 1.28), tag="prop")
        hose([(cf + 0.1, cr + 0.4, 0.2), (cf + 0.3, cr + 1.3, 0.09), (-6.2, 10.3, 0.09), (-5.3, 10.2, 0.09), (-4.9, 9.94, 0.09), (-4.9, 9.94, 0.4)], 0.02, "rubber", n=5)
        note_spot("dock_master", (-6.3, 8.2, TOP), (-1.0, 0.0, 0.0), "stand", "at the dock console by the pad's north edge, looking out over the pad")
        note_light("kiosk_lamp", ((f0 + f1) / 2, r0 - 0.5, 2.3), colour=(1.0, 0.9, 0.7), lumens=5000, radius=8.0)


def build_cargo_yard(rng):
    with section("cargo"):
        container((-6.3, 13.2, TOP), 90.0, "cargo_teal", rng, label="FLW 2041")
        container((-6.35, 19.5, TOP), 90.0, "cargo_rust", rng, label="KST 7730")
        container((-6.2, 14.6, TOP), 90.0, "hull_secondary", rng, level=1, label="FLW 1188")
        container((-2.2, 23.0, TOP), 97.0, "hull_accent", rng, label="ORE 0456")
        container((1.2, 21.4, TOP), 90.0, "corrugated", rng)
        container((-21.5, 49.6, 0.0), 2.0, "cargo_rust", rng, label="KST 5102")
        container((-21.3, 52.3, 0.0), -3.0, "hull_secondary", rng)
        for name, f0, f1, r0, r1 in (("containers", -7.6, -5.0, 13.2, 25.6), ("containers", -3.6, -0.9, 22.8, 29.2), ("containers", 0.0, 2.5, 21.4, 27.5),
                                     ("containers", -21.6, -15.3, 48.3, 53.6)):
            footprint(name, f0, f1, r0, r1)
        crate_stack((-1.2, 13.6, TOP), rng, count=7, spread=2.2)
        crate_stack((-2.6, 17.6, TOP), rng, count=6, spread=2.0)
        crate_stack((1.4, 11.8, TOP), rng, count=4, spread=1.6, wood=0.7)
        footprint("crates", -2.9, 0.5, 11.9, 15.3)
        footprint("crates", -4.2, -1.0, 16.0, 19.2)
        for p in ((-0.4, 16.2), (0.8, 17.0)):
            pallet((p[0], p[1], TOP))
        for i in range(3):
            sack((-0.4, 16.2 + (i - 1) * 0.3, TOP + 0.122 + 0.2 * (i % 2)), yaw=90 * i)
        cbox((-1.0, 15.7, 0.0), (0.2, 16.7, 0.5), tag="prop")
        for i, (f, r) in enumerate(((0.8, 17.0), (0.45, 16.75), (1.1, 16.75))):
            barrel((f, r, TOP + 0.122), slot=("cargo_teal", "cargo_teal", "hazard")[i])
        # A hand truck for moving crates: a platform on four wheels with a handle.
        with yaw_frame((-4.6, 14.0, TOP), -25.0):
            box((-0.7, -0.45, 0.2), (0.7, 0.45, 0.27), "hull_accent", kind="hard")
            for x in (-0.5, 0.5):
                for s in (-1, 1):
                    wheel((x, s * 0.4, 0.1), (0, 1, 0), radius=0.1, width=0.06)
            pipe([(-0.68, -0.38, 0.27), (-0.74, -0.38, 1.0), (-0.74, 0.38, 1.0), (-0.68, 0.38, 0.27)], 0.02, "metal_bare", n=6)
            crate((-0.3, -0.35, 0.27), (0.5, 0.35, 0.8), "cargo_teal", collide=False)
            cbox((-0.75, -0.45, 0.0), (0.7, 0.45, 1.0), tag="prop")
        lamp_post((2.2, 29.2, TOP), height=6.0, arm=(-0.7, -0.7), kind_name="yard_lamp", lumens=16000, radius=20.0)
        for p in ((-5.4, 11.6), (-0.8, 20.6)):
            cone((p[0], p[1], TOP))
        note_spot("worker", (-3.7, 12.4, TOP), (0.9, 0.3, 0.0), "stand", "checking crates in the cargo yard")


def build_west_plaza(rng):
    """Bike bays by the pad and the cantina's terrace behind them."""
    with section("plaza"):
        for f0 in (-7.55, -5.75):
            for lo, hi in (((f0, -10.3), (f0 + 0.1, -6.3)), ((f0 + 1.5, -10.3), (f0 + 1.6, -6.3)), ((f0, -10.3), (f0 + 1.6, -10.2))):
                paint_box(lo[0], hi[0], lo[1], hi[1], "tarmac_yellow")
        floor_text("BIKES", (-3.95, -8.3, TOP), (1, 0, 0), 0.05, "tarmac_yellow", depth=0.003)
        # A charging post between the bays.
        box((-5.95, -10.75, TOP), (-5.65, -10.45, 1.25), "hull_secondary", kind="hard")
        box((-5.9, -10.44, 0.85), (-5.7, -10.43, 1.15), "screen", kind="raw")
        box((-5.92, -10.72, 1.25), (-5.68, -10.48, 1.3), "light_green", kind="raw")
        hose([(-5.8, -10.44, 0.7), (-5.8, -10.2, 0.4), (-5.9, -10.0, 0.1), (-6.3, -9.9, 0.085)], 0.018, "rubber", n=5)
        cbox((-5.95, -10.75, 0.0), (-5.65, -10.45, 1.3), tag="post")
        # Planters that fence the terrace off from the bays, with a way through.
        planter((-3.4, -16.2, TOP), (-2.8, -12.6, 0.62), rng)
        planter((-3.4, -10.6, TOP), (-2.8, -6.6, 0.62), rng)
        footprint("planters", -3.4, -2.8, -16.2, -6.6)
        picnic_table((0.3, -14.9, TOP), 0.0)
        picnic_table((0.2, -9.3, TOP), 0.0)
        # Shade over the terrace, hung off the cantina's south wall.
        awning((3.0 - 0.05, -16.0, 3.3), (3.0 - 0.05, -7.6, 3.3), (-2.4, -16.0, 2.7), (-2.4, -7.6, 2.7), strips=12)
        string_lights((-2.4, -16.0, 2.66), (-2.4, -7.6, 2.66), sag=0.16, record="terrace_string")
        string_lights((-2.4, -7.6, 2.7), (-6.9, -5.75, 4.6), sag=0.5)
        barrel((2.4, -15.9, TOP), slot="wood_dark", band="metal_dark")
        barrel((2.4, -7.2, TOP), slot="wood_dark", band="metal_dark")
        note_spot("traveller", (0.2, -8.59, TOP), (0.0, -1.0, 0.0), "sit", "on the terrace bench, facing the table (seat top 0.46 above the slab)")
        lamp_post((-7.0, -17.3, 0.0), height=5.0, arm=(0.6, 0.8), kind_name="plaza_lamp", lumens=12000, radius=16.0)


def fence_run(a, b, height=2.1, pitch=2.6):
    """A steel paling fence between two ground points."""
    a3, b3 = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
    length = (b3 - a3).length
    with placed(a3, forward=b3 - a3):
        bays = max(1, int(round(length / pitch)))
        for i in range(bays + 1):
            x = length * i / bays
            box((x - 0.05, -0.05, -0.3), (x + 0.05, 0.05, height + 0.08), "hull_secondary", kind="trim")
            box((x - 0.12, -0.12, -0.05), (x + 0.12, 0.12, 0.06), "concrete", kind="raw")
        for z in (0.25, height - 0.2):
            box((0.0, -0.025, z - 0.03), (length, 0.025, z + 0.03), "metal_dark", kind="raw")
        count = int(length / 0.22)
        for i in range(count):
            x = (i + 0.5) * length / count
            box((x - 0.035, 0.025, 0.1), (x + 0.035, 0.04, height + (0.02 if i % 2 else -0.03)), "corrugated", kind="raw")
        cbox((0.0, -0.05, 0.0), (length, 0.05, height), tag="fence")


def build_fence(rng):
    with section("fence"):
        r = GATE_R
        fence_run((1.0, r), (14.6, r))
        fence_run((19.4, r), (35.0, r))
        fence_run((1.0, r), (1.0, r + 7.0))
        fence_run((35.0, r), (35.0, r + 5.2))
        footprint("fence", 0.9, 14.7, r - 0.1, r + 0.1)
        footprint("fence", 19.3, 35.1, r - 0.1, r + 0.1)
        for f, sf in ((14.75, 1), (19.25, -1)):
            box((f - 0.14, r - 0.14, -0.3), (f + 0.14, r + 0.14, 2.7), "hull_secondary", kind="hard")
            for i in range(4):
                box((f - 0.15, r - 0.15, 0.1 + i * 0.28), (f + 0.15, r + 0.15, 0.38 + i * 0.28), ("hazard", "decal_dark")[i % 2], kind="trim")
            box((f - 0.2, r - 0.2, 2.7), (f + 0.2, r + 0.2, 2.78), "metal_dark", kind="trim")
            box((f - 0.12, r - 0.12, 2.78), (f + 0.12, r + 0.12, 2.98), "light_warm", kind="raw")
            box((f - 0.14, r - 0.14, 2.98), (f + 0.14, r + 0.14, 3.02), "metal_dark", kind="raw")
            note_light("gate_lamp", (f, r, 2.9), colour=(1.0, 0.8, 0.5), lumens=6000, radius=12.0)
            cbox((f - 0.14, r - 0.14, 0.0), (f + 0.14, r + 0.14, 2.8), tag="post")
            # The gate leaf, swung open to the outside.
            along = Vector((-sf * 0.26, -0.966, 0.0))
            with placed((f, r - 0.17, 0.0), forward=along):
                for z in (0.22, 1.95):
                    box((0.0, -0.03, z - 0.04), (2.1, 0.03, z + 0.04), "hull_accent", kind="trim")
                for x in (0.0, 2.04):
                    box((x, -0.03, 0.18), (x + 0.06, 0.03, 1.99), "hull_accent", kind="trim")
                bar((0.06, 0.0, 0.26), (2.04, 0.0, 1.91), 0.04, 0.04, "hull_accent", kind="raw")
                for i in range(8):
                    x = 0.2 + i * 0.24
                    box((x, -0.012, 0.26), (x + 0.05, 0.012, 1.91), "corrugated", kind="raw")
                cbox((0.0, -0.04, 0.0), (2.1, 0.04, 2.0), tag="fence")
        sign_board("FALLOW", (14.75 - 1.9, r - 0.12, 1.25), (0, -1, 0), 0.03, slot="tarmac_paint")
        note_spot("guard", (17.0, r + 1.6, TOP), (0.0, -1.0, 0.0), "stand", "at the west gate, watching the track in from the grassland")
        # A sentry shelter: three walls and a roof.
        box((19.6, r + 0.5, -0.3), (21.0, r + 1.8, TOP), "concrete", kind="hard")
        for lo, hi in (((19.6, r + 0.5), (19.66, r + 1.8)), ((20.94, r + 0.5), (21.0, r + 1.8)), ((19.66, r + 0.5), (20.94, r + 0.56))):
            box((lo[0], lo[1], TOP), (hi[0], hi[1], 2.3), "hull_primary", kind="hard")
        cbox((19.6, r + 0.5, -0.3), (21.0, r + 1.8, TOP), tag="slab")
        box((19.5, r + 0.4, 2.3), (21.1, r + 2.0, 2.38), "hull_secondary", kind="hard")
        cbox((19.6, r + 0.5, 0.0), (21.0, r + 0.56, 2.3), tag="wall")
        cbox((19.6, r + 0.5, 0.0), (19.66, r + 1.8, 2.3), tag="wall")
        cbox((20.94, r + 0.5, 0.0), (21.0, r + 1.8, 2.3), tag="wall")
        footprint("sentry_box", 19.6, 21.0, r + 0.5, r + 1.8)


def power_pole(p, height=7.0, lamp=None, arm_dir=(0, 1), name="street_lamp"):
    """A pole with a crossarm and insulators; `lamp` is the direction a street lamp reaches from it."""
    f, r, u = p
    a = Vector((arm_dir[0], arm_dir[1], 0.0)).normalized()
    cyl((f, r, u - 0.3), (f, r, u + height), 0.11, "wood_dark", n=8, kind="round", radius1=0.08)
    box((f - 0.14, r - 0.14, u + 0.0), (f + 0.14, r + 0.14, u + 0.5), "hull_secondary", kind="trim")
    bar(Vector((f, r, u + height - 0.35)) - a * 0.8, Vector((f, r, u + height - 0.35)) + a * 0.8, 0.09, 0.09, "wood", kind="trim")
    tops = []
    for s in (-0.7, 0.0, 0.7):
        q = Vector((f, r, u + height - 0.3)) + a * s
        cyl(q, q + Z * 0.16, 0.035, "tarmac_paint", n=6, kind="raw")
        tops.append(q + Z * 0.17)
    box((f - 0.16, r - 0.16, u + height - 1.5), (f + 0.16, r + 0.16, u + height - 0.9), "metal_dark", kind="trim")
    cbox((f - 0.1, r - 0.1, 0.0), (f + 0.1, r + 0.1, u + height), tag="post")
    if lamp:
        l = Vector((lamp[0], lamp[1], 0.0)).normalized()
        base = Vector((f, r, u + 5.0))
        tip = base + l * 1.3 + Z * 0.25
        pipe([base, base + l * 0.3 + Z * 0.2, tip], 0.03, "metal_dark", n=6, kind="raw")
        side = Vector((-l[1], l[0], 0.0))
        corners = [tip + l * da + side * ds + Z * z for z in (-0.1, 0.02) for da, ds in ((-0.28, -0.12), (0.28, -0.12), (0.28, 0.12), (-0.28, 0.12))]
        hexa(corners, "hull_secondary", kind="trim")
        inset = [tip + l * da + side * ds + Z * z for z in (-0.115, -0.09) for da, ds in ((-0.23, -0.08), (0.23, -0.08), (0.23, 0.08), (-0.23, 0.08))]
        hexa(inset, "light_white", kind="raw")
        note_light(name, tip - Z * 0.3, colour=(1.0, 0.9, 0.72), lumens=13000, radius=18.0)
    return tops


def build_poles(rng):
    """Power poles from the reactor along the lane and up the street, with the street lamps on them."""
    with section("poles"):
        poles = {
            "p_power": power_pole((19.6, 19.0, 0.0), arm_dir=(1, 0)),
            "p_cross_e": power_pole((19.7, 6.1, 0.0), lamp=(-0.5, -1), arm_dir=(1, 0)),
            "p_cross_w": power_pole((19.7, -8.6, 0.0), arm_dir=(1, 0)),
            "p_lane_w": power_pole((19.7, -20.0, 0.0), lamp=(-1, 0), arm_dir=(1, 0), name="lane_lamp"),
            "p_mid": power_pole((33.0, 6.1, 0.0), lamp=(0, -1), arm_dir=(0, 1)),
            "p_north": power_pole((44.2, 7.6, 0.0), lamp=(-0.3, -1), arm_dir=(0, 1)),
            "p_south": power_pole((1.6, 6.0, TOP), lamp=(0, -1), arm_dir=(0, 1)),
        }
        for name in ("p_power", "p_cross_e", "p_cross_w", "p_lane_w", "p_mid", "p_north"):
            f, r = {"p_power": (19.6, 19.0), "p_cross_e": (19.7, 6.1), "p_cross_w": (19.7, -8.6), "p_lane_w": (19.7, -20.0), "p_mid": (33.0, 6.1), "p_north": (44.2, 7.6)}[name]
            footprint("power_pole", f - 0.15, f + 0.15, r - 0.15, r + 0.15)
        for a, b in (("p_power", "p_cross_e"), ("p_cross_e", "p_cross_w"), ("p_cross_w", "p_lane_w"), ("p_cross_e", "p_mid"), ("p_mid", "p_north"), ("p_cross_e", "p_south")):
            for i in range(3):
                hanging_cable(poles[a][i], poles[b][i], sag=0.5 + 0.08 * i)
        # Drops to the buildings.
        hanging_cable(poles["p_power"][1], (24.0, 21.4, 3.3), sag=0.4)
        hanging_cable(poles["p_cross_w"][1], (15.0, -9.0, 3.6), sag=0.4)
        hanging_cable(poles["p_south"][1], (3.0, 9.0, 3.9), sag=0.3)
        hanging_cable(poles["p_north"][1], (49.0, 2.75, 6.4), sag=0.5)
        hanging_cable(poles["p_cross_w"][0], (21.6, -9.6, 3.5), sag=0.25)
        hanging_cable(poles["p_mid"][0], (33.4, 11.5, 3.5), sag=0.4)
        # Two plain lamp posts where there is no pole.
        lamp_post((-0.6, -5.4, TOP), height=5.0, arm=(0, 1), lumens=13000)


def arrow_board(string, centre, direction, slot="hull_secondary"):
    """A finger board on a signpost: it points along `direction` and reads from both sides."""
    d = Vector((direction[0], direction[1], 0.0)).normalized()
    with placed(centre, forward=d):
        half = kit.text_width(string, 0.022) / 2 + 0.07
        prism([(0.12, -0.012, -0.11), (0.12 + 2 * half, -0.012, -0.11), (0.12 + 2 * half + 0.14, -0.012, 0.0), (0.12 + 2 * half, -0.012, 0.11), (0.12, -0.012, 0.11)],
              (0, 0.024, 0), slot, kind="trim")
        text(string, (0.12 + half, 0.012, -0.077), (-1, 0, 0), (0, 0, 1), 0.022, "tarmac_paint", depth=0.003, sink=0.0)
        text(string, (0.12 + half, -0.012, -0.077), (1, 0, 0), (0, 0, 1), 0.022, "tarmac_paint", depth=0.003, sink=0.0)


def tug():
    """A small cargo tug and its flat trailer. Local F is the way it drives."""
    box((-1.0, -0.6, 0.3), (1.0, 0.6, 0.55), "hull_accent", kind="hard")
    box((0.35, -0.58, 0.55), (1.0, 0.58, 0.85), "hull_accent", kind="hard")
    box((-1.0, -0.58, 0.55), (-0.55, 0.58, 0.72), "hull_secondary", kind="hard")
    for x in (-0.65, 0.65):
        for s in (-1, 1):
            wheel((x, s * 0.62, 0.26), (0, 1, 0), radius=0.26, width=0.18)
    box((-0.45, -0.3, 0.55), (0.05, 0.3, 0.64), "seat_fabric", kind="soft")
    box((-0.52, -0.3, 0.6), (-0.42, 0.3, 1.05), "seat_fabric", kind="soft")
    bar((0.34, 0.0, 0.8), (0.12, 0.0, 1.05), 0.03, 0.03, "metal_dark", kind="raw")
    revolve((0.12, 0.0, 1.05), (0.65, 0, 0.75), [(0.0, 0.12), (0.0, 0.16), (0.025, 0.16), (0.025, 0.12)], "rubber", n=10, kind="raw", loop=True)
    box((1.0, -0.4, 0.5), (1.03, 0.4, 0.75), "metal_dark", kind="raw")
    for s in (-1, 1):
        box((1.03, s * 0.42 - 0.1, 0.6), (1.045, s * 0.42 + 0.1, 0.74), "light_white", kind="raw")
        box((-1.012, s * 0.45 - 0.07, 0.42), (-1.0, s * 0.45 + 0.07, 0.52), "light_red", kind="raw")
    for i in range(3):
        box((0.45 + i * 0.17, -0.3, 0.85), (0.55 + i * 0.17, 0.3, 0.862), "metal_dark", kind="raw")
    box((0.2, -0.6, 0.3), (0.5, -0.585, 0.5), "hazard", kind="raw")
    box((0.2, 0.585, 0.3), (0.5, 0.6, 0.5), "hazard", kind="raw")
    cyl((-0.8, 0.45, 0.72), (-0.8, 0.45, 1.25), 0.02, "metal_bare", n=5, kind="raw")
    ball((-0.8, 0.45, 1.3), 0.06, "light_amber", n=8, kind="raw")
    cbox((-1.0, -0.72, 0.0), (1.03, 0.72, 1.05), tag="prop")
    # Trailer.
    bar((-1.0, 0.0, 0.4), (-1.7, 0.0, 0.4), 0.06, 0.06, "metal_dark", kind="raw")
    box((-4.2, -0.7, 0.42), (-1.7, 0.7, 0.52), "hull_secondary", kind="hard")
    for x in (-3.7, -2.2):
        for s in (-1, 1):
            wheel((x, s * 0.72, 0.2), (0, 1, 0), radius=0.2, width=0.14)
    for x in (-4.18, -1.76):
        for s in (-1, 1):
            box((x, s * 0.66 - 0.03, 0.52), (x + 0.06, s * 0.66 + 0.03, 0.95), "metal_dark", kind="raw")
    crate((-4.0, -0.55, 0.52), (-2.9, 0.5, 1.22), "cargo_teal", collide=False)
    crate((-2.75, -0.5, 0.52), (-1.95, 0.2, 1.05), "hull_primary", collide=False)
    wood_crate((-2.7, 0.25, 0.52), (-2.1, 0.62, 0.9), collide=False)
    cbox((-4.2, -0.74, 0.0), (-1.7, 0.74, 1.22), tag="prop")


def build_street_dressing(rng):
    """The small things that make the paving a street: drains, covers, stains, a signpost, a hydrant, a tug."""
    with section("street_dressing"):
        for f in (-2.0, 10.0, 24.0, 36.0):
            for r in (-4.55, 4.25):
                kit.ground_plate(f, f + 1.3, r, r + 0.3, grate=True)
        for f0, r0 in ((5.2, 1.2), (21.0, -2.2), (33.5, 0.6), (-3.6, 14.6), (-12.0, -22.6), (47.0, -5.0), (16.4, -18.0), (16.6, 14.0)):
            kit.ground_plate(f0, f0 + 0.75, r0, r0 + 0.75)
        for c, radius in (((9.4, 4.9), 0.9), ((8.2, 6.3), 0.5), ((11.0, 5.8), 0.6), ((-13.6, -23.4), 1.1), ((-10.8, -21.5), 0.7), ((-1.5, 18.6), 0.8),
                          ((-26.9, 5.7), 0.8), ((-27.6, -5.5), 0.7), ((-38.0, 2.3), 0.6), ((-20.5, 0.6), 0.5), ((-25.0, 36.6), 0.7), ((15.8, 1.0), 0.6)):
            kit.stain(c, radius, rng)
        # Tie-down rings round the main pad's circle.
        cf, cr = PAD["centre"]
        for ang in range(0, 360, 30):
            f, r = cf + 15.8 * math.cos(math.radians(ang + 15)), cr + 15.8 * math.sin(math.radians(ang + 15))
            box((f - 0.14, r - 0.14, TOP - 0.02), (f + 0.14, r + 0.14, TOP + 0.004), "metal_dark", kind="raw")
            box((f - 0.07, r - 0.012, TOP + 0.003), (f + 0.07, r + 0.012, TOP + 0.009), "metal_bare", kind="raw")
        # Signpost at the crossroads.
        pf, pr = 14.55, 5.55
        cyl((pf, pr, TOP), (pf, pr, 3.3), 0.05, "hull_secondary", n=8, kind="round")
        box((pf - 0.12, pr - 0.12, TOP), (pf + 0.12, pr + 0.12, TOP + 0.05), "metal_dark", kind="trim")
        ball((pf, pr, 3.34), 0.07, "hull_accent", n=8, kind="raw")
        cbox((pf - 0.06, pr - 0.06, 0.0), (pf + 0.06, pr + 0.06, 3.3), tag="post")
        for i, (string, direction) in enumerate((("TOWER", (1, 0)), ("PAD", (-1, 0)), ("GATE", (0, -1)), ("POWER", (0, 1)))):
            arrow_board(string, (pf, pr, 3.1 - i * 0.27), direction, slot="hull_secondary" if i % 2 else "hull_accent")
        # Hydrant on the cantina corner.
        hf, hr = 15.6, -5.6
        cyl((hf, hr, TOP), (hf, hr, 0.62), 0.09, "hull_accent", n=10, kind="round")
        revolve((hf, hr, 0.62), Z, [(0.0, 0.11), (0.05, 0.11), (0.14, 0.05), (0.16, 0.0)], "hull_accent", n=10, kind="raw")
        cyl((hf, hr - 0.16, 0.45), (hf, hr + 0.16, 0.45), 0.045, "metal_bare", n=8, kind="raw")
        cyl((hf, hr, TOP), (hf, hr, TOP + 0.04), 0.14, "metal_dark", n=10, kind="raw")
        cbox((hf - 0.1, hr - 0.1, 0.0), (hf + 0.1, hr + 0.1, 0.75), tag="post")
        # A notice board by the hab walk and benches along the street.
        with yaw_frame((20.6, -6.9, TOP), 90.0):
            for x in (-0.75, 0.69):
                box((x, -0.03, 0.0), (x + 0.06, 0.03, 2.0), "wood_dark", kind="trim")
            box((-0.7, -0.02, 0.9), (0.7, 0.02, 1.85), "wood", kind="hard")
            box((-0.8, -0.12, 1.85), (0.8, 0.12, 1.9), "wood_dark", kind="trim")
            for x, z, w, h, slot in ((-0.6, 1.35, 0.35, 0.42, "canvas_light"), (-0.18, 1.4, 0.3, 0.36, "tarmac_paint"), (0.2, 1.3, 0.4, 0.48, "canvas_light"),
                                     (-0.55, 0.97, 0.45, 0.3, "tarmac_paint"), (0.0, 0.96, 0.25, 0.28, "hazard"), (0.32, 0.95, 0.3, 0.3, "canvas_light")):
                box((x, -0.027, z), (x + w, -0.02, z + h), slot, kind="raw")
            cbox((-0.75, -0.05, 0.0), (0.75, 0.05, 2.0), tag="prop")
        bench((28.6, 4.5, TOP), 0.0, length=1.8, back=True)
        bench((36.5, 4.5, TOP), 0.0, length=1.8, back=True)
        planter((30.2, 4.25, TOP), (33.6, 4.85, 0.55), rng)
        planter((38.2, 4.25, TOP), (41.4, 4.85, 0.55), rng)
        barrel((35.2, 4.5, TOP), slot="cargo_rust")
        crate((2.1, 3.9, TOP), (2.9, 4.6, 0.6), "hull_secondary")
        crate((2.2, 4.0, 0.6), (2.75, 4.5, 1.0), "cargo_teal", collide=False)
        with yaw_frame((-11.8, 23.6, 0.0), -70.0):
            tug()
        footprint("tug", -13.6, -10.6, 22.0, 28.4)
