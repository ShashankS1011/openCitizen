"""Fallow's buildings: the cantina and trading post, the workshop, the habitat modules, the
greenhouse and farm stand, the water tower, the power unit and its solar field, and the control tower."""

import math

from mathutils import Vector

import outpost_kit as kit
from outpost_kit import (TOP, bar, ball, box, cbox, chexa, cprism, cyl, floor_text, hexa, hose, lerp, note_light, note_spot,
                         paint_box, paint_line, pipe, placed, prism, revolve, section, slab, text)
from outpost_parts import (Op, Z, ac_unit, awning, barrel, bench, bush, cable, cone, crate, crate_stack, dish, flat_roof,
                           hanging_cable, ladder, lamp_post, pallet, pegboard, pendant_lamp, planter, roof_tank, sack, shell,
                           shelving, sign_board, stalk_plant, stool, string_lights, strip_light, stud, table_round, tool_chest,
                           vent_stack, wall, wheel, wood_crate, workbench, yaw_frame)
from outpost_site import CANTINA, GREENHOUSE, TOWER, WORKSHOP, footprint, footprint_poly


def solar_panel(lo_f, hi_f, r0, r1, u, tilt=0.3):
    """A small roof panel: its low edge at lo_f, rising toward hi_f."""
    rise = (hi_f - lo_f) * tilt
    hexa([(lo_f, r0, u + 0.12), (lo_f, r1, u + 0.12), (lo_f, r1, u + 0.16), (lo_f, r0, u + 0.16),
          (hi_f, r0, u + 0.12 + rise), (hi_f, r1, u + 0.12 + rise), (hi_f, r1, u + 0.16 + rise), (hi_f, r0, u + 0.16 + rise)], "metal_dark", kind="raw")
    hexa([(lo_f + 0.04, r0 + 0.04, u + 0.16), (lo_f + 0.04, r1 - 0.04, u + 0.16), (lo_f + 0.04, r1 - 0.04, u + 0.172), (lo_f + 0.04, r0 + 0.04, u + 0.172),
          (hi_f - 0.04, r0 + 0.04, u + 0.16 + rise), (hi_f - 0.04, r1 - 0.04, u + 0.16 + rise), (hi_f - 0.04, r1 - 0.04, u + 0.172 + rise), (hi_f - 0.04, r0 + 0.04, u + 0.172 + rise)],
         "solar_cell", kind="raw")
    for r in (r0 + 0.1, r1 - 0.16):
        box((hi_f - 0.1, r, u), (hi_f - 0.04, r + 0.06, u + 0.12 + rise), "metal_dark", kind="raw")
        box((lo_f + 0.04, r, u), (lo_f + 0.1, r + 0.06, u + 0.12), "metal_dark", kind="raw")


# ----------------------------------------------------------------------------------------------
# Cantina and trading post.
# ----------------------------------------------------------------------------------------------

def build_cantina(rng):
    f0, f1 = CANTINA["f"]
    r0, r1 = CANTINA["r"]
    h = CANTINA["h"]
    with section("cantina_shell"):
        slab("cantina_floor", f0, f1, r0, r1, panels=False, slot="concrete_dark", top=TOP - 0.004, collide=False, record=False)
        cbox((f0, r0, -0.6), (f1, r1, TOP), tag="slab")
        kit.SLABS.append({"name": "cantina_floor", "f": [f0, f1], "r": [r0, r1], "top": TOP})
        footprint("cantina", f0, f1, r0, r1)
        # Floor boards, laid north-south in two lengths with the joints staggered.
        r = r0 + 0.25
        row = 0
        while r < r1 - 0.26:
            rb = min(r + 0.19, r1 - 0.25)
            joint = lerp(f0 + 3.0, f1 - 3.0, rng.random())
            for fa, fb in ((f0 + 0.25, joint - 0.003), (joint + 0.003, f1 - 0.25)):
                box((fa, r + 0.003, TOP - 0.03), (fb, rb - 0.003, TOP), "wood_dark" if rng.random() < 0.3 else "wood", kind="floor")
            r = rb
            row += 1
        shell(f0, f1, r0, r1, h, {
            "e": [Op(0.9, 2.6, 1.0, 2.2, "hatch"), Op(3.4, 7.4, 0.0, 2.7, "shutter", hang=0.2), Op(8.6, 11.2, 0.95, 2.3, "window", mullions=2)],
            "s": [Op(2.6, 4.2, 0.0, 2.4, "open"), Op(5.3, 7.6, 0.95, 2.3, "window", mullions=1)],
            "w": [Op(2.0, 3.2, 1.75, 2.45, "window"), Op(5.0, 6.2, 1.75, 2.45, "window"), Op(9.6, 10.6, 0.0, 2.1, "door")],
        }, rng, band="hull_accent", dado="wood_dark", downpipes=("sw", "nw", "ne"))
        flat_roof(f0, f1, r0, r1, h, rng)
        u = h + 0.22
        ac_unit((5.0, -14.6, u + 0.08), (6.4, -13.4, u + 0.95), rng)
        ac_unit((12.2, -10.6, u + 0.08), (13.3, -9.6, u + 0.8), rng, slot="hull_secondary")
        vent_stack((8.0, -15.0, u), 0.8)
        vent_stack((13.6, -14.6, u), 1.2, radius=0.14)
        roof_tank((10.4, -14.2, u), radius=0.6, height=1.2)
        solar_panel(7.6, 9.4, -12.4, -9.8, u)
        pipe([(6.4, -14.0, u + 0.3), (7.4, -14.0, u + 0.08), (9.6, -14.0, u + 0.08), (9.9, -14.2, u + 0.3)], 0.04, "metal_bare", n=6, kind="raw")
        # Roof signs: one to the street, one to the pad.
        for centre, facing in (((9.0, r1 + 0.02, u + 0.36), (0, 1, 0)), ((f0 - 0.02, -11.75, u + 0.36), (-1, 0, 0))):
            half, high = sign_board("CANTINA", centre, facing, 0.105, slot="sign_glow")
            out = Vector(facing)
            right = Vector((out[1], -out[0], 0.0))
            for s in (-0.8, 0.8):
                p = Vector(centre) + right * (half * s)
                bar(p + Z * (high * 0.8) - out * 0.05, p - out * 0.9 - Z * 0.3, 0.04, 0.04, "metal_dark", kind="raw")
                box((p[0] - 0.06, p[1] - 0.06, u), (p[0] + 0.06, p[1] + 0.06, u + 0.38), "metal_dark", kind="raw")
        note_light("cantina_sign", (9.0, r1 + 1.2, u + 0.6), colour=(1.0, 0.6, 0.2), lumens=6000, radius=10.0)
    with section("cantina_porch"):
        awning((3.3, r1 + 0.1, 3.34), (14.7, r1 + 0.1, 3.34), (3.3, -5.08, 2.72), (14.7, -5.08, 2.72), strips=14)
        for f in (6.0, 10.8):
            cyl((f, -5.08, TOP), (f, -5.08, 2.74), 0.035, "metal_dark", n=8, kind="raw")
            cbox((f - 0.05, -5.13, 0.0), (f + 0.05, -5.03, 2.74), tag="post")
        string_lights((3.3, -5.12, 2.66), (14.7, -5.12, 2.66), sag=0.14, record="cantina_porch_string")
        bench((12.9, -7.1, TOP), 180.0, length=2.0, back=True)
        planter((3.15, -7.3, TOP), (3.75, -5.4, 0.55), rng)
        planter((14.2, -7.3, TOP), (14.8, -5.5, 0.55), rng)
        # A menu board on the street and goods on the hatch's ledge.
        with yaw_frame((5.9, -5.6, TOP), 20.0):
            for s in (-1, 1):
                hexa([(-0.3, s * 0.22, 0.0), (0.3, s * 0.22, 0.0), (0.3, s * 0.25, 0.0), (-0.3, s * 0.25, 0.0),
                      (-0.3, s * 0.02, 0.95), (0.3, s * 0.02, 0.95), (0.3, s * 0.05, 0.95), (-0.3, s * 0.05, 0.95)], "wood_dark", kind="trim")
            cbox((-0.3, -0.25, 0.0), (0.3, 0.25, 0.95), tag="prop")
        wood_crate((4.1, -7.36, 1.04), (4.6, -7.02, 1.26), collide=False)
        for i in range(5):
            ball((4.18 + (i % 3) * 0.16, -7.27 + (i // 3) * 0.16, 1.27), 0.07, "produce" if i % 2 else "plant_green", n=6, kind="raw")
        box((4.9, -7.3, 1.04), (5.3, -7.1, 1.2), "cargo_teal", kind="trim")
        note_spot("traveller", (11.0, -7.14, TOP), (0.0, 1.0, 0.0), "lean", "leaning on the cantina's front wall under the awning")
    with section("cantina_interior"):
        for f in (6.0, 9.0, 12.0):
            box((f - 0.06, r0 + 0.24, h - 0.16), (f + 0.06, r1 - 0.24, h), "metal_dark", kind="trim")
        box((f0 + 0.24, -11.81, h - 0.1), (f1 - 0.24, -11.69, h), "metal_dark", kind="trim")
        for i, r in enumerate((-14.5, -13.0, -11.5)):
            pendant_lamp((12.15, r, h), drop=0.3, record="cantina_bar" if i == 1 else None, lumens=11000, radius=9.0)
        pendant_lamp((7.3, -10.6, h), drop=0.22, record="cantina_tables", lumens=9000, radius=9.0)
        pendant_lamp((4.7, -9.3, h), drop=0.22, record=None)
        pendant_lamp((6.6, -13.7, h), drop=0.22, record="cantina_trade", lumens=9000, radius=8.0)
        # Ceiling panels, a duct, a rug under the middle table, a booth under the south window.
        kit.clad([(f0 + 0.3, r0 + 0.3, h), (f1 - 0.3, r0 + 0.3, h), (f1 - 0.3, r1 - 0.3, h), (f0 + 0.3, r1 - 0.3, h)], (0, 0, -1), rng,
                 slot="interior_panel", alt=(("canvas_light", 0.25),), max_size=2.4, min_size=1.2, height=0.02, gap=0.04, sink=0.01, grid=(6, 4))
        cyl((f0 + 0.3, -8.6, h - 0.3), (11.2, -8.6, h - 0.3), 0.16, "corrugated", n=10, kind="raw")
        for f in (4.5, 7.5, 10.5):
            box((f - 0.02, -8.78, h - 0.3), (f + 0.02, -8.42, h), "metal_dark", kind="raw")
            box((f - 0.2, -8.3, h - 0.42), (f + 0.2, -8.42, h - 0.2), "metal_dark", kind="raw")
        box((6.0, -12.0, TOP - 0.01), (8.6, -9.2, TOP + 0.002), "canvas_awning", kind="raw")
        box((6.15, -11.85, TOP - 0.01), (8.45, -9.35, TOP + 0.003), "canvas_light", kind="raw")
        box((6.35, -11.65, TOP - 0.01), (8.25, -9.55, TOP + 0.004), "cargo_rust", kind="raw")
        box((f0 + 0.27, -10.7, TOP), (f0 + 0.75, -8.5, 0.48), "wood_dark", kind="hard")
        box((f0 + 0.27, -10.7, 0.48), (f0 + 0.8, -8.5, 0.56), "seat_fabric", kind="soft")
        cbox((f0 + 0.27, -10.7, 0.0), (f0 + 0.8, -8.5, 0.56), tag="prop")
        # A slow fan.
        cyl((9.4, -12.9, h - 0.3), (9.4, -12.9, h), 0.03, "metal_dark", n=6, kind="raw")
        cyl((9.4, -12.9, h - 0.38), (9.4, -12.9, h - 0.3), 0.1, "metal_dark", n=10, kind="raw")
        for k in range(4):
            a = k * math.pi / 2 + 0.5
            bar((9.4 + math.cos(a) * 0.1, -12.9 + math.sin(a) * 0.1, h - 0.34), (9.4 + math.cos(a) * 0.85, -12.9 + math.sin(a) * 0.85, h - 0.34), 0.16, 0.012, "wood_dark", kind="raw")
        # The bar: a counter across the north end with a way round its east end.
        box((11.92, r0 + 0.24, TOP), (12.45, -10.4, 1.02), "wood_dark", kind="hard")
        for i in range(26):
            r = r0 + 0.26 + i * 0.2
            if r + 0.19 > -10.4:
                break
            box((11.895, r, 0.14), (11.92, r + 0.19, 1.0), "wood" if i % 3 else "wood_dark", kind="trim")
        box((11.72, r0 + 0.24, 1.02), (12.6, -10.28, 1.085), "wood", kind="hard")
        box((11.9, r0 + 0.24, TOP), (11.94, -10.4, 0.14), "metal_dark", kind="trim")
        pipe([(11.7, r0 + 0.3, 0.26), (11.7, -10.5, 0.26)], 0.022, "metal_bare", n=6, kind="raw")
        for r in (-15.2, -13.6, -12.0, -10.6):
            bar((11.7, r, 0.26), (11.9, r, 0.2), 0.02, 0.02, "metal_bare", kind="raw")
        cbox((11.72, r0 + 0.24, 0.0), (12.6, -10.28, 1.085), tag="prop")
        # On the bar: taps, glasses, a till.
        box((12.2, -13.3, 1.085), (12.36, -12.7, 1.13), "metal_dark", kind="trim")
        for r in (-13.2, -13.0, -12.8):
            pipe([(12.28, r, 1.13), (12.28, r, 1.42), (12.16, r, 1.42), (12.16, r, 1.36)], 0.014, "metal_bare", n=5, kind="raw")
            box((12.26, r - 0.012, 1.42), (12.3, r + 0.012, 1.52), "hull_accent", kind="raw")
        for p in ((12.0, -14.7), (12.05, -14.4), (11.95, -11.6), (12.3, -11.2), (12.1, -12.2), (12.25, -14.9)):
            cyl((p[0], p[1], 1.085), (p[0], p[1], 1.2), 0.035, "glass", n=6, kind="raw", radius1=0.04)
        box((12.2, -10.95, 1.085), (12.5, -10.6, 1.2), "hull_secondary", kind="trim")
        hexa([(12.2, -10.92, 1.2), (12.3, -10.92, 1.2), (12.3, -10.63, 1.2), (12.2, -10.63, 1.2),
              (12.34, -10.92, 1.38), (12.36, -10.92, 1.38), (12.36, -10.63, 1.38), (12.34, -10.63, 1.38)], "screen", kind="raw")
        for r in (-14.6, -13.5, -12.4, -11.3):
            stool((11.3, r, TOP), height=0.75)
        # Behind the bar: shelves of bottles, a cooler, the menu.
        with placed((f1 - 0.24, -15.5, TOP), forward=(0, 1, 0)):
            box((0.0, 0.0, 0.0), (5.3, 0.55, 0.9), "interior_dark", kind="hard")
            for i in range(4):
                box((0.1 + i * 1.3, 0.55, 0.12), (1.3 + i * 1.3, 0.565, 0.84), "glass", kind="raw")
                box((0.1 + i * 1.3, 0.565, 0.4), (0.14 + i * 1.3, 0.59, 0.6), "metal_bare", kind="raw")
            box((0.0, 0.0, 0.9), (5.3, 0.6, 0.94), "metal_bare", kind="trim")
            cbox((0.0, 0.0, 0.0), (5.3, 0.6, 0.94), tag="prop")
            with placed((0.0, 0.0, 0.94)):
                shelving(5.3, 0.3, 1.25, 3, rng, goods="bottles", board="wood_dark", collide=False, fill=0.9)
        with placed((f1 - 0.265, -12.75, 2.4), forward=(0, 1, 0)):
            box((-1.5, 0.0, 0.0), (1.5, 0.03, 0.55), "decal_dark", kind="trim")
        text("ALE 4   STEW 9", (f1 - 0.3, -12.75, 2.72), (0, 1, 0), (0, 0, 1), 0.016, "sign_glow", depth=0.004, sink=0.0)
        text("BUNK 30  WASH 6", (f1 - 0.3, -12.75, 2.48), (0, 1, 0), (0, 0, 1), 0.016, "screen", depth=0.004, sink=0.0)
        # Kegs by the east window.
        for i, (f, r) in enumerate(((13.2, -8.3), (13.9, -8.35), (13.55, -8.9), (14.3, -8.95))):
            barrel((f, r, TOP), radius=0.26, height=0.72, slot="wood_dark" if i % 2 else "wood", band="metal_dark")
        barrel((13.55, -8.4, TOP + 0.72), radius=0.26, height=0.72, slot="wood", band="metal_dark", collide=False)
        # The trading post: shelves of goods on the west wall and a counter in front of them.
        with placed((3.6, r0 + 0.24, TOP), forward=(1, 0, 0)):
            shelving(5.8, 0.42, 1.65, 3, rng, goods="boxes")
        box((4.2, -14.0, TOP), (9.0, -13.4, 0.92), "hull_secondary", kind="hard")
        box((4.2, -13.4, 0.5), (9.0, -13.385, 0.62), "hull_accent", kind="raw")
        box((4.1, -14.08, 0.92), (9.1, -13.3, 0.97), "metal_bare", kind="hard")
        cbox((4.1, -14.08, 0.0), (9.1, -13.3, 0.97), tag="prop")
        box((6.3, -13.95, 0.97), (6.75, -13.7, 1.0), "metal_dark", kind="trim")
        hexa([(6.3, -13.95, 1.0), (6.75, -13.95, 1.0), (6.75, -13.87, 1.0), (6.3, -13.87, 1.0),
              (6.3, -14.03, 1.3), (6.75, -14.03, 1.3), (6.75, -14.01, 1.3), (6.3, -14.01, 1.3)], "screen", kind="raw")
        cyl((7.6, -13.7, 0.97), (7.6, -13.7, 1.0), 0.16, "metal_dark", n=10, kind="raw")
        cyl((7.6, -13.7, 1.0), (7.6, -13.7, 1.012), 0.2, "metal_bare", n=12, kind="raw")
        crate((4.5, -13.95, 0.97), (5.1, -13.5, 1.3), "cargo_teal", collide=False)
        wood_crate((8.2, -13.95, 0.97), (8.75, -13.5, 1.22), collide=False)
        for i in range(4):
            ball((8.32 + (i % 2) * 0.28, -13.84 + (i // 2) * 0.22, 1.25), 0.085, "produce", n=6, kind="raw")
        sack((3.75, -14.7, TOP), 30.0)
        sack((3.8, -14.65, TOP + 0.2), 110.0)
        sign_board("TRADE", (7.1, r0 + 0.3, 2.05), (0, 1, 0), 0.03, slot="tarmac_paint", board="hull_secondary")
        # Tables.
        table_round((4.7, -9.3, TOP))
        for a in (20, 140, 260):
            stool((4.7 + 0.75 * math.cos(math.radians(a)), -9.3 + 0.75 * math.sin(math.radians(a)), TOP))
        table_round((7.3, -10.6, TOP))
        for a in (0, 90, 180, 270):
            stool((7.3 + 0.75 * math.cos(math.radians(a)), -10.6 + 0.75 * math.sin(math.radians(a)), TOP))
        cyl((7.25, -10.55, 0.8), (7.25, -10.55, 0.93), 0.035, "glass", n=6, kind="raw")
        cyl((4.8, -9.2, 0.8), (4.8, -9.2, 1.05), 0.04, "plant_dark", n=6, kind="raw", radius1=0.015)
        # A game cabinet between the door and the window, a notice board, a wall screen.
        box((10.55, r1 - 0.95, TOP), (11.3, r1 - 0.25, 1.75), "hull_secondary", kind="hard")
        hexa([(10.62, r1 - 0.96, 1.05), (11.23, r1 - 0.96, 1.05), (11.23, r1 - 0.955, 1.05), (10.62, r1 - 0.955, 1.05),
              (10.62, r1 - 0.9, 1.6), (11.23, r1 - 0.9, 1.6), (11.23, r1 - 0.895, 1.6), (10.62, r1 - 0.895, 1.6)], "screen", kind="raw")
        box((10.6, r1 - 1.1, 0.9), (11.25, r1 - 0.95, 1.0), "hull_accent", kind="trim")
        cbox((10.55, r1 - 1.1, 0.0), (11.3, r1 - 0.25, 1.75), tag="prop")
        with placed((f0 + 0.265, -11.64, 1.3), forward=(0, 1, 0)):
            box((0.0, -0.03, 0.0), (0.8, 0.0, 0.9), "wood_dark", kind="trim")
            for i, (x, z, w, t, slot) in enumerate(((0.06, 0.45, 0.3, 0.38, "canvas_light"), (0.44, 0.5, 0.28, 0.3, "tarmac_paint"),
                                                    (0.5, 0.08, 0.24, 0.3, "hazard"), (0.08, 0.08, 0.34, 0.28, "tarmac_paint"))):
                box((x, -0.036, z), (x + w, -0.03, z + t), slot, kind="raw")
        note_spot("bartender", (13.4, -12.9, TOP), (-1.0, 0.0, 0.0), "stand", "behind the bar, facing the room")
        note_spot("trader", (6.6, -14.7, TOP), (0.0, 1.0, 0.0), "stand", "behind the trading counter, goods shelves at his back")
        note_spot("traveller", (11.3, -13.5, TOP), (1.0, 0.0, 0.0), "sit", "on a bar stool (seat top 0.75 above the floor), facing the bar")


# ----------------------------------------------------------------------------------------------
# Workshop.
# ----------------------------------------------------------------------------------------------

def arch(x, eave, rise, span):
    radius = (span * span / 4 + rise * rise) / (2 * rise)
    return eave + math.sqrt(max(radius * radius - (x - span / 2) ** 2, 0.0)) - (radius - rise)


def gable(a, b, out, eave, rise, rng, t=0.24, outer="hull_primary", inner="interior_panel", strips=12):
    a3, b3 = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
    span = (b3 - a3).length
    with placed(a3, forward=b3 - a3):
        def P(x, d, z):
            return (x, out * d, z)

        for i in range(strips):
            xa, xb = span * i / strips, span * (i + 1) / strips
            ha, hb = max(arch(xa, eave, rise, span), eave + 0.04), max(arch(xb, eave, rise, span), eave + 0.04)
            hexa([P(xa, -t + 0.025, eave), P(xb, -t + 0.025, eave), P(xb, -t + 0.025, hb), P(xa, -t + 0.025, ha),
                  P(xa, -0.025, eave), P(xb, -0.025, eave), P(xb, -0.025, hb), P(xa, -0.025, ha)], "armor_dark", kind="raw")
            g = 0.012
            hexa([P(xa + g, -0.03, eave + g), P(xb - g, -0.03, eave + g), P(xb - g, -0.03, hb - g), P(xa + g, -0.03, ha - g),
                  P(xa + g, 0.035, eave + g), P(xb - g, 0.035, eave + g), P(xb - g, 0.035, hb - g), P(xa + g, 0.035, ha - g)],
                 outer if rng.random() > 0.15 else "hull_secondary", kind="plate")
            hexa([P(xa + g, -t - 0.02, eave + g), P(xb - g, -t - 0.02, eave + g), P(xb - g, -t - 0.02, hb - g), P(xa + g, -t - 0.02, ha - g),
                  P(xa + g, -t + 0.03, eave + g), P(xb - g, -t + 0.03, eave + g), P(xb - g, -t + 0.03, hb - g), P(xa + g, -t + 0.03, ha - g)], inner, kind="plate")
        outline = [P(0.0, 0.0, eave), P(span, 0.0, eave)] + [P(span * (1 - i / 8), 0.0, arch(span * (1 - i / 8), eave, rise, span)) for i in range(1, 8)]
        cprism(outline, (0.0, -out * t, 0.0), tag="wall")


def build_workshop(rng):
    f0, f1 = WORKSHOP["f"]
    r0, r1 = WORKSHOP["r"]
    eave, rise = WORKSHOP["eave"], WORKSHOP["rise"]
    span = f1 - f0
    with section("workshop_shell"):
        slab("workshop_floor", f0, f1, r0, r1, panel=3.0, patch=0.25, rng=rng)
        footprint("workshop", f0, f1, r0, r1)
        shell(f0, f1, r0, r1, eave, {
            "w": [Op(3.5, 8.5, 0.0, 3.0, "shutter", hazard=True, frame_width=0.12, hang=0.15), Op(9.6, 11.2, 1.2, 2.3, "window", mullions=1)],
            "e": [Op(1.6, 3.6, 1.7, 2.6, "window", mullions=1), Op(8.4, 10.4, 1.7, 2.6, "window", mullions=1)],
            "s": [Op(1.6, 4.4, 1.25, 2.4, "window", mullions=2), Op(7.4, 8.5, 0.0, 2.15, "door", leaf="hull_accent")],
            "n": [Op(7.2, 10.2, 1.25, 2.4, "window", mullions=2)],
        }, rng, alt=(("hull_secondary", 0.1), ("corrugated", 0.1)), downpipes=("se", "ne"))
        gable((f0, r0), (f1, r0), -1, eave, rise, rng)
        gable((f0, r1), (f1, r1), 1, eave, rise, rng)
        # The barrel roof: a corrugated sheet on a liner, ribs every 0.4 m, gutters along the eaves.
        segs = 16
        xs = [lerp(-0.32, span + 0.32, i / segs) for i in range(segs + 1)]
        hs = [arch(x, eave, rise, span) for x in xs]
        for i in range(segs):
            fa, fb, ha, hb = f0 + xs[i], f0 + xs[i + 1], hs[i], hs[i + 1]
            hexa([(fa, r0 - 0.3, ha + 0.035), (fa, r1 + 0.3, ha + 0.035), (fa, r1 + 0.3, ha + 0.085), (fa, r0 - 0.3, ha + 0.085),
                  (fb, r0 - 0.3, hb + 0.035), (fb, r1 + 0.3, hb + 0.035), (fb, r1 + 0.3, hb + 0.085), (fb, r0 - 0.3, hb + 0.085)], "corrugated", kind="raw")
            hexa([(fa, r0 + 0.2, ha), (fa, r1 - 0.2, ha), (fa, r1 - 0.2, ha + 0.04), (fa, r0 + 0.2, ha + 0.04),
                  (fb, r0 + 0.2, hb), (fb, r1 - 0.2, hb), (fb, r1 - 0.2, hb + 0.04), (fb, r0 + 0.2, hb + 0.04)], "interior_panel", kind="raw")
            chexa([(fa, r0 - 0.3, ha), (fa, r1 + 0.3, ha), (fa, r1 + 0.3, ha + 0.085), (fa, r0 - 0.3, ha + 0.085),
                   (fb, r0 - 0.3, hb), (fb, r1 + 0.3, hb), (fb, r1 + 0.3, hb + 0.085), (fb, r0 - 0.3, hb + 0.085)], tag="roof")
            # The orange fascia that follows the arch on the street side.
            hexa([(fa, r0 - 0.36, ha - 0.1), (fa, r0 - 0.3, ha - 0.1), (fa, r0 - 0.3, ha + 0.13), (fa, r0 - 0.36, ha + 0.13),
                  (fb, r0 - 0.36, hb - 0.1), (fb, r0 - 0.3, hb - 0.1), (fb, r0 - 0.3, hb + 0.13), (fb, r0 - 0.36, hb + 0.13)], "hull_accent", kind="trim")
            hexa([(fa, r1 + 0.3, ha - 0.1), (fa, r1 + 0.36, ha - 0.1), (fa, r1 + 0.36, ha + 0.13), (fa, r1 + 0.3, ha + 0.13),
                  (fb, r1 + 0.3, hb - 0.1), (fb, r1 + 0.36, hb - 0.1), (fb, r1 + 0.36, hb + 0.13), (fb, r1 + 0.3, hb + 0.13)], "hull_secondary", kind="trim")
        r = r0 - 0.22
        while r < r1 + 0.2:
            for i in range(segs):
                fa, fb, ha, hb = f0 + xs[i], f0 + xs[i + 1], hs[i], hs[i + 1]
                hexa([(fa, r, ha + 0.08), (fa, r + 0.16, ha + 0.08), (fa, r + 0.13, ha + 0.125), (fa, r + 0.03, ha + 0.125),
                      (fb, r, hb + 0.08), (fb, r + 0.16, hb + 0.08), (fb, r + 0.13, hb + 0.125), (fb, r + 0.03, hb + 0.125)], "corrugated", kind="raw")
            r += 0.4
        for f, s in ((f0 - 0.4, -1), (f1 + 0.4, 1)):
            box((f - 0.1, r0 - 0.3, hs[0] - 0.12), (f + 0.1, r1 + 0.3, hs[0] + 0.02), "metal_dark", kind="trim")
            cyl((f, r1 + 0.2, 0.1), (f, r1 + 0.2, hs[0] - 0.1), 0.05, "metal_dark", n=6, kind="raw")
        crown = eave + rise + 0.085
        for r in (10.5, 15.5):
            cyl((f0 + span / 2, r, crown - 0.05), (f0 + span / 2, r, crown + 0.3), 0.2, "metal_bare", n=10, kind="raw")
            revolve((f0 + span / 2, r, crown + 0.3), Z, [(0.0, 0.2), (0.06, 0.34), (0.3, 0.34), (0.42, 0.12), (0.44, 0.0)], "corrugated", n=12, kind="raw")
        # Sign over the door, a lamp, bollards, string lamps across the street to the cantina.
        sign_board("WORKSHOP", (f0 + 6.0, r0 - 0.07, 3.72), (0, -1, 0), 0.075, slot="tarmac_paint", board="hull_secondary", frame="hull_accent")
        box((f0 + 5.6, r0 - 0.5, 4.75), (f0 + 6.4, r0 - 0.06, 4.85), "hull_secondary", kind="trim")
        box((f0 + 5.65, r0 - 0.48, 4.738), (f0 + 6.35, r0 - 0.1, 4.75), "light_white", kind="raw")
        note_light("workshop_door_lamp", (f0 + 6.0, r0 - 0.5, 4.3), colour=(1.0, 0.95, 0.85), lumens=14000, radius=14.0)
        for f in (f0 + 3.1, f0 + 8.9):
            cyl((f, r0 - 0.55, TOP), (f, r0 - 0.55, 1.0), 0.09, "hazard", n=10, kind="round")
            cyl((f, r0 - 0.55, 0.62), (f, r0 - 0.55, 0.78), 0.093, "decal_dark", n=10, kind="raw")
            cbox((f - 0.09, r0 - 0.64, 0.0), (f + 0.09, r0 - 0.46, 1.0), tag="post")
        with placed((f0 + 3.5, r0 - 0.85, TOP), forward=(1, 0, 0)):
            kit.stripes(5.0, 0.5, thick=0.003, pitch=0.5, slots=("tarmac_yellow", "concrete_dark"), sink=0.012)
        for f in (3.3, 14.7):
            string_lights((f, -5.08, 2.76), (f, r0 - 0.05, 3.4), sag=0.3)
        note_light("street_string", (9.0, 0.0, 3.4), colour=(1.0, 0.72, 0.38), lumens=7000, radius=14.0)
    with section("workshop_yard"):
        # Outside: drums, a tyre stack, scrap, a bench under the window.
        for i, (f, r) in enumerate(((f0 + 1.0, r0 - 0.5), (f0 + 1.65, r0 - 0.45), (f0 + 1.3, r0 - 1.05))):
            barrel((f, r, TOP), slot=("cargo_rust", "cargo_teal", "hazard")[i])
        bench((f0 + 10.4, r0 - 0.4, TOP), 0.0, length=1.6, back=True)
        for k in range(3):
            revolve((f0 + 11.4, r0 - 1.3, TOP + k * 0.2), Z, [(0.0, 0.2), (0.0, 0.36), (0.19, 0.36), (0.19, 0.2)], "rubber", n=12, kind="raw", loop=True)
        cbox((f0 + 11.05, r0 - 1.65, 0.0), (f0 + 11.75, r0 - 0.95, 0.66), tag="prop")
        # Behind (east): a scrap pile and a gas tank.
        for i in range(7):
            with yaw_frame((f0 + 2.0 + rng.uniform(0, 3.0), r1 + 1.0 + rng.uniform(0, 1.6), 0.02 + i * 0.05), rng.uniform(0, 180)):
                box((-rng.uniform(0.4, 1.0), -rng.uniform(0.3, 0.6), 0.0), (rng.uniform(0.4, 1.0), rng.uniform(0.3, 0.6), 0.04), rng.choice(("rust", "corrugated", "hull_secondary", "rust")), kind="trim")
        cbox((f0 + 1.4, r1 + 0.6, 0.0), (f0 + 5.6, r1 + 3.0, 0.4), tag="prop")
        footprint("scrap", f0 + 1.4, f0 + 5.6, r1 + 0.6, r1 + 3.0)
        revolve((f0 + 9.5, r1 + 1.2, 0.5), (1, 0, 0), [(0.0, 0.0), (0.15, 0.4), (0.4, 0.5), (2.0, 0.5), (2.25, 0.4), (2.4, 0.0)], "tarmac_paint", n=14, kind="round")
        for f in (f0 + 9.9, f0 + 11.3):
            box((f, r1 + 0.8, 0.0), (f + 0.2, r1 + 1.6, 0.3), "concrete", kind="trim")
        cbox((f0 + 9.5, r1 + 0.7, 0.0), (f0 + 11.9, r1 + 1.7, 1.0), tag="prop")
        footprint("gas_tank", f0 + 9.5, f0 + 11.9, r1 + 0.7, r1 + 1.7)
        pipe([(f0 + 10.7, r1 + 1.2, 1.0), (f0 + 10.7, r1 + 1.2, 1.2), (f0 + 10.7, r1 + 0.06, 1.2)], 0.025, "metal_bare", n=6, kind="raw")
    with section("workshop_interior"):
        # Arch ribs, a crane rail with a hoist, strip lights.
        for r in (10.2, 13.0, 15.8):
            for i in range(12):
                xa, xb = span * i / 12, span * (i + 1) / 12
                ha, hb = arch(xa, eave, rise, span), arch(xb, eave, rise, span)
                hexa([(f0 + xa, r - 0.05, ha - 0.2), (f0 + xa, r + 0.05, ha - 0.2), (f0 + xa, r + 0.05, ha + 0.01), (f0 + xa, r - 0.05, ha + 0.01),
                      (f0 + xb, r - 0.05, hb - 0.2), (f0 + xb, r + 0.05, hb - 0.2), (f0 + xb, r + 0.05, hb + 0.01), (f0 + xb, r - 0.05, hb + 0.01)], "metal_dark", kind="raw")
            cyl((f0 + 0.24, r, eave + 0.05), (f1 - 0.24, r, eave + 0.05), 0.02, "metal_bare", n=5, kind="raw")
        box((8.92, r0 + 0.3, 4.72), (9.08, r1 - 0.3, 4.9), "hazard", kind="trim")
        for r in (10.2, 13.0, 15.8):
            box((8.97, r - 0.03, 4.9), (9.03, r + 0.03, arch(6.0, eave, rise, span) - 0.18), "metal_dark", kind="raw")
        box((8.85, 12.0, 4.5), (9.15, 12.5, 4.72), "hull_secondary", kind="hard")
        box((8.992, 12.242, 3.05), (9.008, 12.258, 4.5), "metal_bare", kind="raw")
        box((8.94, 12.19, 2.92), (9.06, 12.31, 3.05), "hazard", kind="trim")
        pipe([(9.0, 12.25, 2.92), (9.0, 12.25, 2.8), (9.0, 12.33, 2.74), (9.0, 12.3, 2.66), (9.0, 12.2, 2.68)], 0.014, "metal_bare", n=5, kind="raw")
        for i, r in enumerate((10.4, 15.6)):
            strip_light((5.0, r - 0.1, 3.98), (13.0, r + 0.1, 4.06), record="workshop_strip", lumens=16000, radius=12.0)
            for f in (5.4, 12.6):
                box((f - 0.01, r - 0.01, 4.06), (f + 0.01, r + 0.01, arch(f - f0, eave, rise, span)), "metal_dark", kind="raw")
        # The lift, with an engine pod up on it.
        box((8.55, 11.0, TOP), (9.45, 13.4, 0.15), "metal_dark", kind="hard")
        box((8.5, 10.8, 0.8), (9.5, 13.6, 0.88), "floor_grate", kind="hard")
        for f in (8.5, 9.44):
            box((f, 10.8, 0.88), (f + 0.06, 13.6, 0.9), "hazard", kind="raw")
        for f in (8.62, 9.38):
            bar((f, 11.1, 0.17), (f, 13.3, 0.78), 0.05, 0.08, "hull_accent", kind="trim")
            bar((f, 13.3, 0.17), (f, 11.1, 0.78), 0.05, 0.08, "hull_accent", kind="trim")
            cyl((f - 0.04, 12.2, 0.475), (f + 0.04, 12.2, 0.475), 0.04, "metal_bare", n=8, kind="raw")
        cyl((9.0, 11.3, 0.2), (9.0, 12.6, 0.7), 0.05, "metal_bare", n=8, kind="raw")
        cyl((9.0, 11.2, 0.16), (9.0, 11.9, 0.43), 0.075, "hull_secondary", n=8, kind="raw")
        cbox((8.5, 10.8, 0.0), (9.5, 13.6, 0.88), tag="prop")
        box((7.55, 10.5, TOP), (7.7, 10.65, 1.0), "metal_dark", kind="trim")
        box((7.48, 10.44, 1.0), (7.77, 10.71, 1.2), "hull_accent", kind="hard")
        cyl((7.57, 10.52, 1.2), (7.57, 10.52, 1.23), 0.03, "light_green", n=6, kind="raw")
        cyl((7.68, 10.62, 1.2), (7.68, 10.62, 1.23), 0.03, "light_red", n=6, kind="raw")
        cbox((7.48, 10.44, 0.0), (7.77, 10.71, 1.2), tag="post")
        for r in (11.5, 12.9):
            box((8.8, r - 0.08, 0.88), (9.2, r + 0.08, 1.0), "wood_dark", kind="trim")
        revolve((9.0, 11.2, 1.3), (0, 1, 0), [(0.0, 0.2), (0.1, 0.3), (0.5, 0.32), (0.52, 0.34), (0.6, 0.34), (0.62, 0.32), (1.3, 0.32), (1.5, 0.26), (1.9, 0.2), (2.05, 0.24), (2.05, 0.0)],
                ["metal_dark", "hull_primary", "hull_accent", "hull_accent", "hull_accent", "hull_primary", "hull_primary", "metal_dark", "metal_dark", "metal_dark"], n=16, kind="round")
        box((8.9, 11.7, 1.6), (9.1, 12.5, 1.68), "metal_dark", kind="trim")
        # The pod's nozzle and fins, an open panel with its cables out, a diagnostic cart plugged into it.
        revolve((9.0, 13.2, 1.3), (0, 1, 0), [(0.0, 0.22), (0.3, 0.36), (0.33, 0.36), (0.33, 0.31), (0.05, 0.19)], "metal_dark", n=16, kind="raw", loop=True)
        for a in (0.6, 2.2, 3.9, 5.4):
            c, s = math.cos(a), math.sin(a)
            hexa([(9.0 + c * 0.3, 12.3, 1.3 + s * 0.3), (9.0 + c * 0.3, 12.9, 1.3 + s * 0.3), (9.0 + c * 0.3 - s * 0.02, 12.9, 1.3 + s * 0.3 + c * 0.02), (9.0 + c * 0.3 - s * 0.02, 12.3, 1.3 + s * 0.3 + c * 0.02),
                  (9.0 + c * 0.42, 12.5, 1.3 + s * 0.42), (9.0 + c * 0.5, 12.9, 1.3 + s * 0.5), (9.0 + c * 0.5 - s * 0.02, 12.9, 1.3 + s * 0.5 + c * 0.02), (9.0 + c * 0.42 - s * 0.02, 12.5, 1.3 + s * 0.42 + c * 0.02)],
                 "hull_secondary", kind="raw")
        box((8.66, 11.85, 1.2), (8.7, 12.25, 1.42), "decal_dark", kind="raw")
        box((7.75, 12.3, TOP + 0.1), (8.3, 12.85, 0.95), "hull_secondary", kind="hard")
        hexa([(7.78, 12.33, 0.95), (8.27, 12.33, 0.95), (8.27, 12.82, 0.95), (7.78, 12.82, 0.95),
              (7.78, 12.33, 1.3), (7.86, 12.33, 1.3), (7.86, 12.82, 1.3), (7.78, 12.82, 1.3)], "metal_dark", kind="trim")
        hexa([(7.88, 12.38, 1.27), (8.24, 12.38, 0.97), (8.24, 12.77, 0.97), (7.88, 12.77, 1.27),
              (7.886, 12.38, 1.277), (8.246, 12.38, 0.977), (8.246, 12.77, 0.977), (7.886, 12.77, 1.277)], "screen", kind="raw")
        for x in (7.8, 8.25):
            for y in (12.35, 12.8):
                wheel((x, y, TOP + 0.05), (0, 1, 0), radius=0.05, width=0.03)
        hose([(8.3, 12.5, 0.7), (8.5, 12.3, 0.95), (8.6, 12.1, 1.2), (8.68, 12.05, 1.3)], 0.014, "hull_accent", n=5)
        hose([(8.3, 12.65, 0.6), (8.45, 12.5, 0.92), (8.62, 12.2, 1.15), (8.68, 12.15, 1.34)], 0.012, "rubber", n=5)
        cbox((7.75, 12.3, 0.0), (8.3, 12.85, 1.3), tag="prop")
        # Stains, a drip tray, axle stands, a hose reel on the wall, posters.
        for c, radius in (((9.9, 11.6), 0.5), ((8.0, 13.4), 0.35), ((6.0, 12.5), 0.6), ((12.0, 9.0), 0.45), ((5.0, 16.0), 0.4)):
            kit.stain(c, radius, rng)
        box((9.7, 12.6, TOP), (10.2, 13.3, TOP + 0.04), "metal_dark", kind="trim")
        for p in ((7.2, 14.6), (7.6, 15.0)):
            for k in range(3):
                a = k * 2.094
                bar((p[0], p[1], 0.36), (p[0] + math.cos(a) * 0.14, p[1] + math.sin(a) * 0.14, TOP), 0.025, 0.025, "hull_accent", kind="raw")
            cyl((p[0], p[1], 0.3), (p[0], p[1], 0.44), 0.025, "metal_bare", n=6, kind="raw")
        revolve((f0 + 0.3, 8.6, 2.85), (1, 0, 0), [(0.0, 0.3), (0.03, 0.3), (0.03, 0.1), (0.17, 0.1), (0.17, 0.3), (0.2, 0.3)], "hull_accent", n=14, kind="raw")
        revolve((f0 + 0.33, 8.6, 2.85), (1, 0, 0), [(0.0, 0.12), (0.0, 0.24), (0.14, 0.24), (0.14, 0.12)], "rubber", n=12, kind="raw", loop=True)
        hose([(f0 + 0.4, 8.6, 2.61), (f0 + 0.36, 8.62, 2.0), (f0 + 0.34, 8.7, 1.3)], 0.014, "rubber", n=5)
        with placed((f1 - 0.265, 14.2, 1.3), forward=(0, 1, 0)):
            for x, w, t, slot in ((0.0, 0.5, 0.7, "canvas_light"), (0.62, 0.42, 0.56, "hazard"), (1.16, 0.7, 0.5, "tarmac_paint")):
                box((x, 0.0, 0.0), (x + w, 0.012, t), slot, kind="raw")
                box((x + 0.05, 0.012, t * 0.55), (x + w - 0.05, 0.015, t * 0.85), "decal_dark", kind="raw")
        (fa, ra), (fb, rb) = (8.0, 10.3), (10.0, 14.1)
        for lo, hi in (((fa, ra), (fb, ra + 0.1)), ((fa, rb - 0.1), (fb, rb)), ((fa, ra + 0.1), (fa + 0.1, rb - 0.1)), ((fb - 0.1, ra + 0.1), (fb, rb - 0.1))):
            paint_box(lo[0], hi[0], lo[1], hi[1], "tarmac_yellow")
        floor_text("BAY 1", (9.0, 8.2, TOP), (0, 1, 0), 0.05, "tarmac_yellow", depth=0.003)
        # Bench and tool board along the back wall; shelves of parts on the north wall.
        with placed((11.0, r1 - 0.24, TOP), forward=(-1, 0, 0)):
            workbench(6.4, rng)
            pegboard(4.2, rng)
        with placed((f1 - 0.24, 9.0, TOP), forward=(0, 1, 0)):
            shelving(4.6, 0.55, 2.3, 4, rng, goods="parts")
        with placed((f0 + 0.26, 12.9, TOP), forward=(0, -1, 0)):
            tool_chest()
        # South wall: compressor, drums, gas bottles; by the door: a rack of hover pads.
        cyl((3.75, 9.0, 0.5), (3.75, 10.3, 0.5), 0.3, "hull_secondary", n=12, kind="round")
        box((3.5, 9.2, 0.8), (4.0, 9.9, 1.1), "hull_accent", kind="hard")
        for r in (9.15, 10.15):
            box((3.5, r - 0.04, TOP), (4.0, r + 0.04, 0.3), "metal_dark", kind="raw")
        hose([(3.75, 10.3, 0.6), (3.9, 10.6, 0.3), (4.3, 10.8, 0.1), (4.9, 10.5, 0.09), (5.2, 10.9, 0.09), (4.8, 11.3, 0.09), (4.4, 11.0, 0.11)], 0.016, "hull_accent", n=5)
        cbox((3.45, 9.0, 0.0), (4.05, 10.3, 1.1), tag="prop")
        for i, (f, r) in enumerate(((3.7, 13.4), (3.75, 14.05), (4.3, 13.75))):
            barrel((f, r, TOP), slot=("cargo_teal", "cargo_rust", "cargo_teal")[i])
        for i, r in enumerate((16.2, 16.5, 16.8)):
            cyl((3.5, r, TOP), (3.5, r, 1.35), 0.11, ("hull_accent", "plant_dark", "hull_accent")[i], n=10, kind="round")
            cyl((3.5, r, 1.35), (3.5, r, 1.46), 0.04, "metal_bare", n=6, kind="raw")
        box((3.3, 16.0, 0.9), (3.36, 17.0, 0.96), "metal_dark", kind="raw")
        box((3.62, 16.0, 0.9), (3.68, 17.0, 0.96), "metal_dark", kind="raw")
        cbox((3.3, 16.0, 0.0), (3.7, 17.0, 1.46), tag="prop")
        for k in range(3):
            box((13.3, 8.0, 0.25 + k * 0.5), (14.4, 8.5, 0.29 + k * 0.5), "metal_dark", kind="trim")
            for j in range(3):
                box((13.4 + j * 0.34, 8.03, 0.29 + k * 0.5), (13.66 + j * 0.34, 8.47, 0.33 + k * 0.5), ("hull_primary", "hull_secondary", "hull_accent")[(j + k) % 3], kind="trim")
                box((13.43 + j * 0.34, 8.06, 0.275 + k * 0.5), (13.63 + j * 0.34, 8.44, 0.29 + k * 0.5), "screen" if (j + k) % 2 else "metal_bare", kind="raw")
        for f in (13.3, 14.36):
            box((f, 8.0, TOP), (f + 0.04, 8.5, 1.6), "metal_dark", kind="trim")
        cbox((13.3, 8.0, 0.0), (14.4, 8.5, 1.6), tag="prop")
        crate((12.6, 16.4, TOP), (13.6, 17.2, 0.7), "hull_secondary")
        crate((12.8, 16.5, 0.7), (13.4, 17.1, 1.15), "cargo_teal", collide=False)
        note_spot("mechanic", (7.6, 17.0, TOP), (0.0, 1.0, 0.0), "stand", "at the workbench on the back wall")
        note_spot("mechanic", (10.45, 12.2, TOP), (-1.0, 0.0, 0.0), "stand", "working on the engine pod up on the lift")


# ----------------------------------------------------------------------------------------------
# Habitat modules.
# ----------------------------------------------------------------------------------------------

def hab(origin, yaw, rng, label, ground=0.0, door_x=3.2, accent="hull_accent", lit=(True, False, True), awning_slots=("canvas_awning", "canvas_light"), name="hab"):
    length, width, z0, hh = 9.0, 3.8, 0.45, 2.7
    with yaw_frame((origin[0], origin[1], 0.0), yaw):
        box((0.1, 0.1, 0.27), (length - 0.1, width - 0.1, z0 + 0.03), "metal_dark", kind="hard")
        for x in (0.25, length / 2, length - 0.25):
            for y in (0.25, width - 0.25):
                box((x - 0.08, y - 0.08, ground - 0.1), (x + 0.08, y + 0.08, 0.27), "metal_dark", kind="trim")
                box((x - 0.17, y - 0.17, ground - 0.1), (x + 0.17, y + 0.17, ground + 0.045), "metal_bare", kind="trim")
        shell(0.0, length, 0.0, width, hh, {
            "e": [Op(door_x, door_x + 0.95, 0.0, 2.05, "door", lit=lit[0], leaf=accent), Op(door_x + 2.3, door_x + 3.7, 0.95, 1.95, "window", lit=lit[1], mullions=1),
                  Op(0.8, 2.0, 0.95, 1.95, "window", lit=lit[2], blind=0.6)],
            "w": [Op(1.5, 2.9, 0.95, 1.95, "window", lit=lit[2], blind=0.5), Op(5.6, 7.0, 0.95, 1.95, "window", lit=False, blind=0.8)],
            "n": [Op(1.2, 2.6, 0.95, 1.95, "window", lit=lit[1], bars=True)],
        }, rng, t=0.2, post=0.26, z0=z0, panel=1.5, see_through=False, clad_in=False, collide=False, band=accent if label != "H2" else None, details=0.2)
        top = z0 + hh
        flat_roof(0.0, length, 0.0, width, top, rng, over=0.1, parapet=0.1, collide=False)
        cbox((0.0, 0.0, 0.27), (length, width, top + 0.22), tag="building")
        # On the roof and the ends: an air handler, a vent, a panel, a tank.
        ac_unit((0.5, 1.2, top + 0.3), (1.6, 2.3, top + 0.95), rng)
        vent_stack((6.6, 0.8, top + 0.22), 0.6)
        solar_panel(3.0, 4.6, 0.9, 3.0, top + 0.22)
        box((-0.5, 1.0, z0 + 1.3), (-0.02, 2.2, z0 + 2.1), "hull_primary", kind="hard")
        kit.grille((-0.51, 1.1, z0 + 1.4), (-0.5, 2.1, z0 + 2.0), 2, pitch=0.07)
        for y in (1.15, 2.0):
            bar((-0.45, y, z0 + 1.3), (-0.02, y, z0 + 0.9), 0.04, 0.04, "metal_dark", kind="raw")
        text(label, (door_x - 0.55, width + 0.045, z0 + 1.45), (1, 0, 0), (0, 0, 1), 0.035, "decal_dark", depth=0.004, sink=0.0)
        # Steps up to the door: a landing and two treads.
        y = width
        box((door_x - 0.15, y, z0 - 0.045), (door_x + 1.1, y + 1.0, z0), "floor_grate", kind="hard")
        cbox((door_x - 0.15, y, 0.0), (door_x + 1.1, y + 1.0, z0), tag="stairs")
        for k in (1, 2):
            ya = y + 1.0 + (k - 1) * 0.28
            zt = z0 - 0.15 * k
            box((door_x - 0.15, ya, zt - 0.04), (door_x + 1.1, ya + 0.28, zt), "floor_grate", kind="hard")
            cbox((door_x - 0.15, ya, 0.0), (door_x + 1.1, ya + 0.28, zt), tag="stairs")
        for x in (door_x - 0.17, door_x + 1.08):
            hexa([(x, y, ground), (x + 0.04, y, ground), (x + 0.04, y, z0 - 0.04), (x, y, z0 - 0.04),
                  (x, y + 1.56, ground), (x + 0.04, y + 1.56, ground), (x + 0.04, y + 1.56, z0 - 0.3), (x, y + 1.56, z0 - 0.3)], "metal_dark", kind="trim")
        x = door_x - 0.13
        pipe([(x, y + 1.5, z0 - 0.3), (x, y + 1.5, z0 + 0.6), (x, y + 0.95, z0 + 0.95), (x, y + 0.05, z0 + 0.95), (x, y + 0.05, z0)], 0.02, "metal_bare", n=6, kind="raw")
        cyl((x, y + 0.95, z0), (x, y + 0.95, z0 + 0.95), 0.016, "metal_bare", n=5, kind="raw")
        awning((door_x - 0.35, y + 0.06, top - 0.05), (door_x + 1.3, y + 0.06, top - 0.05), (door_x - 0.35, y + 1.25, top - 0.45), (door_x + 1.3, y + 1.25, top - 0.45),
               strips=4, slots=awning_slots, poles=False, collide=False, valance=0.14)
        for xb in (door_x - 0.3, door_x + 1.25):
            bar((xb, y + 0.05, top - 0.75), (xb, y + 1.2, top - 0.44), 0.025, 0.025, "metal_dark", kind="raw")
        p = kit.world((door_x + 0.48, y + 0.7, z0 + 2.1))
    note_light(f"{name}_door_lamp", p, colour=(1.0, 0.85, 0.6), lumens=4000, radius=8.0)


def build_habs(rng):
    with section("habs"):
        hab((21.5, -11.6), 0.0, rng, "H1", ground=0.0, name="hab_1")
        hab((33.0, -11.6), 0.0, rng, "H2", ground=0.0, door_x=3.2, accent="hull_secondary", lit=(False, True, False), awning_slots=("canvas_light", "cargo_teal"), name="hab_2")
        hab((27.3, -27.0), 90.0, rng, "H3", ground=0.0, door_x=4.6, lit=(True, True, False), awning_slots=("canvas_awning", "canvas_awning"), name="hab_3")
        footprint("hab_1", 21.5, 30.5, -11.6, -7.8)
        footprint("hab_2", 33.0, 42.0, -11.6, -7.8)
        footprint("hab_3", 23.5, 27.3, -27.0, -18.0)
    with section("hab_yard"):
        # Between the first two: a washing line.
        for r in (-11.2, -8.2):
            cyl((31.75, r, 0.0), (31.75, r, 2.1), 0.03, "metal_bare", n=6, kind="raw")
            bar((31.45, r, 2.08), (32.05, r, 2.08), 0.03, 0.03, "metal_bare", kind="raw")
            cbox((31.7, r - 0.05, 0.0), (31.8, r + 0.05, 2.1), tag="post")
        for f in (31.5, 32.0):
            pipe(kit.catenary((f, -11.2, 2.09), (f, -8.2, 2.09), 0.08, 6), 0.005, "rubber", n=4, kind="raw")
        for i, (f, r, w, d, slot) in enumerate(((31.5, -10.8, 0.7, 0.8, "canvas_light"), (31.5, -9.9, 0.5, 0.55, "cargo_teal"), (32.0, -10.3, 0.9, 1.0, "canvas_awning"),
                                               (32.0, -9.1, 0.45, 0.6, "seat_fabric"), (31.5, -9.2, 0.5, 0.7, "canvas_light"))):
            box((f - 0.008, r, 2.03 - d), (f + 0.008, r + w, 2.04), slot, kind="raw")
        # Vegetable beds behind the first module, a water butt, a bench in front of the second.
        for f0, f1 in ((22.0, 25.6), (26.4, 30.0)):
            planter((f0, -14.8, 0.0), (f1, -13.6, 0.42), rng, plants="crop")
            planter((f0, -17.2, 0.0), (f1, -16.0, 0.42), rng, plants="greens")
        footprint("garden_beds", 22.0, 30.0, -17.2, -13.6)
        roof_tank((30.9, -12.2, 0.0), radius=0.5, height=1.3, slot="cargo_teal")
        cbox((30.4, -12.7, 0.0), (31.4, -11.7, 1.6), tag="prop")
        bench((40.0, -7.45, TOP), 180.0, length=1.6, back=True)
        planter((32.9, -7.6, TOP), (33.5, -6.9, 0.5), rng)
        planter((30.3, -7.6, TOP), (31.0, -6.9, 0.5), rng)
        crate((41.2, -7.6, TOP), (41.9, -7.0, 0.6), "hull_secondary")
        # By the third: a wood pile and a drum.
        for k in range(3):
            for j in range(5 - k):
                cyl((22.3, -20.9 + j * 0.2 + k * 0.1, 0.1 + k * 0.17), (23.3, -20.9 + j * 0.2 + k * 0.1, 0.1 + k * 0.17), 0.095, "wood" if (j + k) % 2 else "wood_dark", n=6, kind="raw")
        barrel((22.9, -27.7, 0.0), slot="rust")
        note_spot("worker", (40.0, -7.45, TOP), (0.0, 1.0, 0.0), "sit", "off shift on the bench outside habitat 2 (seat top 0.46 above the slab)")
        note_spot("farmer", (26.0, -12.6, 0.0), (0.0, -1.0, 0.0), "stand", "tending the vegetable beds behind habitat 1 (natural ground)")


# ----------------------------------------------------------------------------------------------
# Greenhouse and farm stand.
# ----------------------------------------------------------------------------------------------

def build_greenhouse(rng):
    f0, f1 = GREENHOUSE["f"]
    r0, r1 = GREENHOUSE["r"]
    eave, ridge, mid = 2.5, 3.7, (GREENHOUSE["r"][0] + GREENHOUSE["r"][1]) / 2
    door0, door1 = mid - 0.65, mid + 0.65
    with section("greenhouse"):
        slab("greenhouse_floor", f0, f1, r0, r1, panel=3.0, rng=rng)
        footprint("greenhouse", f0, f1, r0, r1)
        knee = 0.6
        for lo, hi in (((f0, r0), (f1, r0 + 0.16)), ((f0, r1 - 0.16), (f1, r1)), ((f1 - 0.16, r0 + 0.16), (f1, r1 - 0.16)),
                       ((f0, r0 + 0.16), (f0 + 0.16, door0)), ((f0, door1), (f0 + 0.16, r1 - 0.16))):
            box((lo[0], lo[1], TOP - 0.02), (hi[0], hi[1], knee), "concrete_light", kind="hard")
            cbox((lo[0], lo[1], 0.0), (hi[0], hi[1], eave), tag="wall")
        bays = 6
        for i in range(bays + 1):
            f = lerp(f0 + 0.04, f1 - 0.04, i / bays)
            for r in (r0 + 0.04, r1 - 0.12):
                box((f - 0.04, r, knee), (f + 0.04, r + 0.08, eave), "hull_primary", kind="trim")
            for side in (-1, 1):
                bar((f, mid + side * (r1 - r0) / 2 - side * 0.08, eave + 0.02), (f, mid, ridge), 0.06, 0.09, "hull_primary", kind="raw")
            if 0 < i < bays:
                cyl((f, mid - 1.5, 3.02), (f, mid + 1.5, 3.02), 0.015, "metal_bare", n=4, kind="raw")
        for r in (r0 + 0.02, r1 - 0.14):
            box((f0, r, eave - 0.06), (f1, r + 0.12, eave + 0.04), "hull_secondary", kind="trim")
        box((f0, mid - 0.06, ridge - 0.06), (f1, mid + 0.06, ridge + 0.06), "hull_secondary", kind="trim")
        for i in range(bays):
            fa, fb = lerp(f0 + 0.04, f1 - 0.04, i / bays) + 0.04, lerp(f0 + 0.04, f1 - 0.04, (i + 1) / bays) - 0.04
            for r in (r0 + 0.07, r1 - 0.09):
                box((fa, r, knee), (fb, r + 0.02, eave - 0.06), "glass", kind="raw")
            for side in (-1, 1):
                re = mid + side * ((r1 - r0) / 2 - 0.1)
                lift = 0.5 if (i, side) in ((1, 1), (4, -1)) else 0.0        # two roof lights propped open
                hexa([(fa, re, eave + 0.07 + lift), (fb, re, eave + 0.07 + lift), (fb, re, eave + 0.09 + lift), (fa, re, eave + 0.09 + lift),
                      (fa, mid + side * 0.07, ridge + 0.02), (fb, mid + side * 0.07, ridge + 0.02), (fb, mid + side * 0.07, ridge + 0.04), (fa, mid + side * 0.07, ridge + 0.04)], "glass", kind="raw")
                if lift:
                    bar(((fa + fb) / 2, re, eave + 0.05), ((fa + fb) / 2, re, eave + 0.07 + lift), 0.02, 0.02, "metal_bare", kind="raw")
        for side in (-1, 1):
            chexa([(f0, mid + side * (r1 - r0) / 2, eave), (f1, mid + side * (r1 - r0) / 2, eave), (f1, mid + side * (r1 - r0) / 2, eave + 0.1), (f0, mid + side * (r1 - r0) / 2, eave + 0.1),
                   (f0, mid, ridge - 0.04), (f1, mid, ridge - 0.04), (f1, mid, ridge + 0.06), (f0, mid, ridge + 0.06)], tag="roof")
        # End walls: glass in a frame, a triangle of glass in each gable, the door standing open.
        for f, s in ((f0 + 0.07, -1), (f1 - 0.09, 1)):
            prism([(f, r0 + 0.1, eave + 0.04), (f, r1 - 0.1, eave + 0.04), (f, mid, ridge - 0.04)], (0.02, 0, 0), "glass", kind="raw")
            cprism([(f, r0, eave), (f, r1, eave), (f, mid, ridge)], (0.03, 0, 0), tag="wall")
            box((f - 0.03, mid - 0.03, eave), (f + 0.05, mid + 0.03, ridge - 0.06), "hull_primary", kind="raw")
        box((f1 - 0.09, r0 + 0.16, knee), (f1 - 0.07, r1 - 0.16, eave - 0.06), "glass", kind="raw")
        for r in (r0 + 2.0, mid, r1 - 2.0):
            box((f1 - 0.12, r - 0.04, knee), (f1 - 0.04, r + 0.04, eave), "hull_primary", kind="trim")
        for ra, rb in ((r0 + 0.16, door0 - 0.08), (door1 + 0.08, r1 - 0.16)):
            box((f0 + 0.07, ra, knee), (f0 + 0.09, rb, eave - 0.06), "glass", kind="raw")
        for r in (door0 - 0.08, door1):
            box((f0 + 0.04, r, TOP), (f0 + 0.12, r + 0.08, eave), "hull_secondary", kind="trim")
        box((f0 + 0.04, door0, 2.38), (f0 + 0.12, door1, eave), "hull_secondary", kind="trim")
        cbox((f0, door0 - 0.08, 2.38), (f0 + 0.16, door1 + 0.08, eave), tag="wall")
        with placed((f0 + 0.04, door0 - 0.08, TOP), forward=(-0.95, -0.3, 0.0)):
            box((0.0, -0.02, 0.02), (1.28, 0.02, 2.3), "glass", kind="raw")
            for lo, hi in (((0.0, 0.02), (0.06, 2.3)), ((1.22, 0.02), (1.28, 2.3)), ((0.06, 0.02), (1.22, 0.1)), ((0.06, 2.22), (1.22, 2.3)), ((0.06, 1.0), (1.22, 1.06))):
                box((lo[0], -0.03, lo[1]), (hi[0], 0.03, hi[1]), "hull_secondary", kind="trim")
            cbox((0.0, -0.03, 0.0), (1.28, 0.03, 2.3), tag="fence")
        # Beds down both sides, an irrigation line under the ridge, grow lamps, a potting bench.
        for i, (fa, fb) in enumerate(((22.1, 25.4), (25.8, 29.1), (29.5, 32.9))):
            planter((fa, r0 + 0.3, TOP), (fb, r0 + 2.1, 0.6), rng, plants="fruit" if i != 1 else "greens", slot="hull_secondary")
            planter((fa, r1 - 2.1, TOP), (fb, r1 - 0.3, 0.6), rng, plants="greens" if i == 0 else "fruit", slot="hull_secondary")
        pipe([(f0 + 0.3, mid, 3.3), (f1 - 0.3, mid, 3.3)], 0.025, "metal_bare", n=6, kind="raw")
        for i in range(6):
            f = f0 + 1.0 + i * 2.0
            for side in (-1, 1):
                pipe([(f, mid, 3.3), (f, mid + side * 1.9, 2.75), (f, mid + side * 1.9, 2.3)], 0.01, "rubber", n=4, kind="raw")
        for side in (-1, 1):
            strip_light((f0 + 1.5, mid + side * 1.9 - 0.06, 2.62), (f1 - 1.5, mid + side * 1.9 + 0.06, 2.68))
            for f in (f0 + 2.0, f1 - 2.0):
                box((f - 0.008, mid + side * 1.9 - 0.008, 2.68), (f + 0.008, mid + side * 1.9 + 0.008, 2.95), "metal_dark", kind="raw")
        note_light("greenhouse_lamps", ((f0 + f1) / 2, mid, 2.6), colour=(1.0, 0.92, 0.8), lumens=12000, radius=10.0)
        box((f1 - 0.95, mid - 0.6, 0.82), (f1 - 0.2, mid + 0.6, 0.87), "wood", kind="hard")
        for r in (mid - 0.55, mid + 0.5):
            box((f1 - 0.9, r, TOP), (f1 - 0.84, r + 0.05, 0.82), "wood_dark", kind="raw")
            box((f1 - 0.3, r, TOP), (f1 - 0.24, r + 0.05, 0.82), "wood_dark", kind="raw")
        for i in range(4):
            r = mid - 0.42 + i * 0.28
            cyl((f1 - 0.55, r, 0.87), (f1 - 0.55, r, 1.0), 0.07, "cargo_rust", n=8, kind="raw", radius1=0.09)
            ball((f1 - 0.55, r, 1.08), 0.1, "plant_green" if i % 2 else "plant_dark", n=6, kind="raw")
        cbox((f1 - 0.95, mid - 0.6, 0.0), (f1 - 0.16, mid + 0.6, 0.87), tag="prop")
        note_spot("farmer", (27.2, mid, TOP), (0.0, 1.0, 0.0), "stand", "in the greenhouse aisle, at the east beds")
        # Outside: a water butt at the corner and beds along the street side.
        roof_tank((f1 - 0.7, r0 - 0.7, 0.0), radius=0.5, height=1.2, slot="cargo_teal")
        cbox((f1 - 1.2, r0 - 1.2, 0.0), (f1 - 0.2, r0 - 0.2, 1.5), tag="prop")
        pipe([(f1 - 0.7, r0 - 0.2, 1.5), (f1 - 0.7, r0 + 0.02, eave - 0.05)], 0.03, "metal_dark", n=6, kind="raw")
        planter((27.0, r0 - 1.3, 0.0), (31.8, r0 - 0.3, 0.45), rng, plants="crop")
        footprint("greenhouse_beds", 27.0, 31.8, r0 - 1.3, r0 - 0.3)
    with section("stall"):
        # The farm stand on the street: a table of produce under a striped awning.
        sf0, sf1, sr0, sr1 = 22.5, 25.3, 5.6, 8.05
        for f in (sf0, sf1):
            for r, top in ((sr0, 2.3), (sr1, 2.75)):
                cyl((f, r, 0.0), (f, r, top), 0.035, "wood_dark", n=6, kind="raw")
                cbox((f - 0.05, r - 0.05, 0.0), (f + 0.05, r + 0.05, top), tag="post")
        awning((sf0 - 0.15, sr1 + 0.1, 2.75), (sf1 + 0.15, sr1 + 0.1, 2.75), (sf0 - 0.15, sr0 - 0.35, 2.28), (sf1 + 0.15, sr0 - 0.35, 2.28),
               strips=7, slots=("canvas_light", "canvas_awning"), poles=False, valance=0.16)
        for i in range(5):
            box((sf0 + 0.3, 5.85 + i * 0.17, 0.82), (sf1 - 0.3, 5.85 + i * 0.17 + 0.16, 0.86), "wood" if i % 2 else "wood_dark", kind="trim")
        for f in (sf0 + 0.5, sf1 - 0.56):
            bar((f, 5.9, 0.82), (f, 5.75, 0.0), 0.06, 0.06, "wood_dark", kind="raw")
            bar((f, 6.65, 0.82), (f, 6.8, 0.0), 0.06, 0.06, "wood_dark", kind="raw")
        cbox((sf0 + 0.3, 5.85, 0.0), (sf1 - 0.3, 6.7, 0.86), tag="prop")
        for i, (f, slot) in enumerate(((22.95, "produce"), (23.6, "plant_green"), (24.25, "produce"), (24.85, "plant_dark"))):
            if i < 3:
                wood_crate((f - 0.25, 5.95, 0.86), (f + 0.25, 6.45, 1.04), collide=False)
            for k in range(6):
                ball((f - 0.15 + (k % 3) * 0.15, 6.08 + (k // 3) * 0.2, 1.07 if i < 3 else 0.92), 0.075, slot, n=6, kind="raw")
        sack((21.9, 6.0, 0.0), 80.0)
        sack((21.8, 6.5, 0.0), 10.0)
        wood_crate((21.7, 6.9, 0.0), (22.3, 7.5, 0.45))
        string_lights((sf0, sr0 - 0.3, 2.22), (sf1, sr0 - 0.3, 2.22), sag=0.1, spacing=0.5, record="stall_string")
        sign_board("FRESH", ((sf0 + sf1) / 2, sr0 - 0.37, 2.32), (0, -1, 0), 0.03, slot="tarmac_paint", board="wood_dark", frame="wood")
        footprint("farm_stall", sf0, sf1, sr0, sr1)
        note_spot("trader", (23.9, 7.4, 0.0), (0.0, -1.0, 0.0), "stand", "behind the farm stand, selling what the greenhouse grows (natural ground)")


# ----------------------------------------------------------------------------------------------
# Water tower.
# ----------------------------------------------------------------------------------------------

def build_water_tower(rng):
    cf, cr = 38.8, 12.0
    with section("water_tower"):
        deck = 6.4
        for sf in (-1, 1):
            for sr in (-1, 1):
                foot = Vector((cf + sf * 2.1, cr + sr * 2.1, 0.0))
                head = Vector((cf + sf * 1.5, cr + sr * 1.5, deck))
                box((foot[0] - 0.35, foot[1] - 0.35, -0.3), (foot[0] + 0.35, foot[1] + 0.35, 0.3), "concrete", kind="hard")
                bar(foot + Z * 0.3, head, 0.16, 0.16, "hull_secondary", kind="trim")
                cbox((min(foot[0], head[0]) - 0.1, min(foot[1], head[1]) - 0.1, 0.0), (max(foot[0], head[0]) + 0.1, max(foot[1], head[1]) + 0.1, deck), tag="post")
                footprint("water_tower_leg", foot[0] - 0.35, foot[0] + 0.35, foot[1] - 0.35, foot[1] + 0.35)

        def leg(sf, sr, z):
            t = z / deck
            return Vector((cf + sf * lerp(2.1, 1.5, t), cr + sr * lerp(2.1, 1.5, t), z))

        tiers = (0.4, 2.3, 4.3, deck - 0.1)
        ring = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        for z in tiers[1:]:
            for i in range(4):
                bar(leg(*ring[i], z), leg(*ring[(i + 1) % 4], z), 0.08, 0.08, "hull_secondary", kind="raw")
        for za, zb in zip(tiers, tiers[1:]):
            for i in range(4):
                a, b = ring[i], ring[(i + 1) % 4]
                bar(leg(*a, za), leg(*b, zb), 0.035, 0.035, "metal_bare", kind="raw")
                bar(leg(*b, za), leg(*a, zb), 0.035, 0.035, "metal_bare", kind="raw")
        box((cf - 2.5, cr - 2.5, deck), (cf + 2.5, cr + 2.5, deck + 0.12), "floor_grate", kind="hard")
        cbox((cf - 2.5, cr - 2.5, deck), (cf + 2.5, cr + 2.5, deck + 0.12), tag="roof")
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            pa, pb = Vector((cf + a[0] * 2.45, cr + a[1] * 2.45, deck + 0.12)), Vector((cf + b[0] * 2.45, cr + b[1] * 2.45, deck + 0.12))
            for z in (0.5, 1.0):
                bar(pa + Z * z, pb + Z * z, 0.035, 0.035, "hazard" if z > 0.9 else "metal_bare", kind="raw")
            for k in range(4):
                q = pa.lerp(pb, k / 4)
                bar(q, q + Z * 1.0, 0.035, 0.035, "metal_bare", kind="raw")
        base = deck + 0.12
        profile = [(0.0, 1.9), (0.06, 2.0), (0.9, 2.0), (0.92, 2.045), (1.02, 2.045), (1.04, 2.0), (1.9, 2.0), (1.92, 2.045), (2.02, 2.045), (2.04, 2.0),
                   (2.9, 2.0), (2.94, 2.06), (3.02, 2.06), (3.6, 0.32), (3.78, 0.32), (3.84, 0.0)]
        slots = ["corrugated", "corrugated", "rust", "rust", "rust", "corrugated", "rust", "rust", "rust", "corrugated", "hull_secondary", "hull_secondary", "corrugated", "metal_dark", "metal_dark"]
        revolve((cf, cr, base), Z, profile, slots, n=24, kind="round")
        for k in range(24):
            a = k * math.pi / 12
            box((cf + math.cos(a) * 2.0 - 0.02, cr + math.sin(a) * 2.0 - 0.02, base + 0.06), (cf + math.cos(a) * 2.0 + 0.02, cr + math.sin(a) * 2.0 + 0.02, base + 2.9), "corrugated", kind="raw")
        cbox((cf - 1.8, cr - 1.8, base), (cf + 1.8, cr + 1.8, base + 3.6), tag="prop")
        cyl((cf, cr, 0.5), (cf, cr, base), 0.12, "metal_bare", n=8, kind="round")
        cbox((cf - 0.12, cr - 0.12, 0.0), (cf + 0.12, cr + 0.12, base), tag="post")
        # Down pipe to a stand pipe and a trough.
        pipe([(cf, cr, 0.6), (cf, cr - 1.6, 0.6), (cf, cr - 2.9, 0.6), (cf, cr - 2.9, 1.1)], 0.06, "metal_bare", n=8)
        revolve((cf, cr - 2.9, 1.1), Z, [(0.0, 0.03), (0.0, 0.14), (0.03, 0.14), (0.03, 0.03)], "hull_accent", n=10, kind="raw", loop=True)
        pipe([(cf, cr - 2.9, 0.95), (cf, cr - 3.15, 0.95), (cf, cr - 3.15, 0.8)], 0.03, "metal_bare", n=6, kind="raw")
        box((cf - 0.8, cr - 3.6, 0.0), (cf + 0.8, cr - 3.0, 0.5), "wood_dark", kind="hard")
        box((cf - 0.75, cr - 3.55, 0.1), (cf + 0.75, cr - 3.05, 0.44), "glass", kind="raw")
        cbox((cf - 0.8, cr - 3.6, 0.0), (cf + 0.8, cr - 3.0, 0.5), tag="prop")
        ladder((cf + 2.5, cr, 0.0), deck + 1.1, (1, 0, 0), stand=0.14, cage=True)
        sign_board("FALLOW", (cf, cr - 2.52, deck + 0.2), (0, -1, 0), 0.07, slot="tarmac_paint", board="hull_secondary", frame="hull_accent")
        # Two ground tanks beside it.
        for i, (f, r) in enumerate(((cf + 3.6, cr - 1.6), (cf + 3.9, cr + 0.9))):
            revolve((f, r, 0.0), Z, [(0.0, 0.95), (0.08, 1.0), (1.0, 1.0), (1.03, 1.04), (1.1, 1.04), (1.13, 1.0), (2.2, 1.0), (2.45, 0.7), (2.52, 0.0)],
                    ["corrugated", "corrugated" if i else "cargo_teal", "rust", "rust", "rust", "corrugated" if i else "cargo_teal", "corrugated", "corrugated"], n=16, kind="round")
            cbox((f - 0.9, r - 0.9, 0.0), (f + 0.9, r + 0.9, 2.5), tag="prop")
            footprint("water_tank", f - 1.0, f + 1.0, r - 1.0, r + 1.0)
        note_light("water_tower_lamp", (cf, cr - 2.6, deck - 0.3), colour=(1.0, 0.9, 0.7), lumens=8000, radius=14.0)
        box((cf - 0.2, cr - 2.62, deck - 0.18), (cf + 0.2, cr - 2.5, deck - 0.1), "hull_secondary", kind="trim")
        box((cf - 0.17, cr - 2.6, deck - 0.19), (cf + 0.17, cr - 2.52, deck - 0.18), "light_white", kind="raw")


# ----------------------------------------------------------------------------------------------
# Power unit and solar field.
# ----------------------------------------------------------------------------------------------

def build_power(rng):
    f0, f1, r0, r1, h = 23.0, 28.6, 21.4, 26.4, 3.0
    with section("power_unit"):
        shell(f0, f1, r0, r1, h, {
            "w": [Op(0.8, 1.8, 0.0, 2.1, "door", leaf="hazard", panel="decal_dark"), Op(2.8, 4.6, 1.5, 2.3, "window", bars=True, lit=False, blind=0.0)],
        }, rng, t=0.25, see_through=False, clad_in=False, collide=False, alt=(("hull_secondary", 0.25),), details=0.3)
        flat_roof(f0, f1, r0, r1, h, rng, over=0.12, parapet=0.14, collide=False, accent="hazard")
        cbox((f0, r0, 0.0), (f1, r1, h + 0.22), tag="building")
        footprint("power_unit", f0, f1, r0, r1)
        u = h + 0.22
        cf, cr = (f0 + f1) / 2, (r0 + r1) / 2
        revolve((cf, cr, u), Z, [(0.0, 1.5), (0.5, 1.5), (0.52, 1.56), (0.66, 1.56), (0.68, 1.5), (1.2, 1.5), (1.6, 1.22), (1.86, 0.62), (1.92, 0.3), (2.06, 0.3), (2.1, 0.0)],
                ["hull_secondary", "hull_accent", "hull_accent", "hull_accent", "hull_primary", "hull_primary", "hull_primary", "metal_dark", "metal_dark", "metal_dark"], n=20, kind="round")
        cyl((cf, cr, u + 2.1), (cf, cr, u + 2.2), 0.2, "light_green", n=10, kind="raw")
        cbox((cf - 1.2, cr - 1.2, u), (cf + 1.2, cr + 1.2, u + 2.1), tag="prop")
        for k in range(8):
            a = k * math.pi / 4 + 0.2
            box((cf + math.cos(a) * 1.5 - 0.04, cr + math.sin(a) * 1.5 - 0.04, u), (cf + math.cos(a) * 1.5 + 0.04, cr + math.sin(a) * 1.5 + 0.04, u + 1.2), "metal_dark", kind="raw")
        for r in (r0 + 0.6, r1 - 0.6):
            cyl((f1 - 0.6, r, u), (f1 - 0.6, r, u + 2.4), 0.17, "metal_dark", n=10, kind="round")
            revolve((f1 - 0.6, r, u + 2.4), Z, [(0.0, 0.17), (0.1, 0.26), (0.16, 0.26), (0.3, 0.0)], "metal_bare", n=10, kind="raw")
            pipe([(f1 - 0.6, r, u + 0.6), (cf + 1.0, r, u + 0.6), (cf + 0.9, cr + (r - cr) * 0.55, u + 0.6)], 0.07, "metal_bare", n=6, kind="raw")
        # Radiator banks on the north and south faces.
        for f, s in ((f0, -1), (f1, 1)):
            box((f + s * 0.02, r0 + 0.5, 0.35), (f + s * 0.12, r1 - 0.5, 0.45), "metal_dark", kind="trim")
            box((f + s * 0.02, r0 + 0.5, 2.5), (f + s * 0.12, r1 - 0.5, 2.6), "metal_dark", kind="trim")
            for k in range(20):
                r = lerp(r0 + 0.6, r1 - 0.6, k / 19)
                box((f + s * 0.04, r - 0.018, 0.45), (f + s * 0.6, r + 0.018, 2.5), "corrugated" if k % 5 else "metal_dark", kind="raw")
            cbox((min(f, f + s * 0.6), r0 + 0.5, 0.0), (max(f, f + s * 0.6), r1 - 0.5, 2.6), tag="prop")
        sign_board("POWER", (cf, r0 - 0.1, u + 0.2), (0, -1, 0), 0.07, slot="tarmac_paint", board="decal_dark", frame="hazard")
        box((f0 + 2.3, r0 - 0.16, 0.9), (f0 + 2.75, r0 - 0.04, 1.7), "hull_secondary", kind="hard")
        box((f0 + 2.36, r0 - 0.168, 1.3), (f0 + 2.69, r0 - 0.16, 1.62), "screen", kind="raw")
        box((f0 + 2.36, r0 - 0.168, 1.0), (f0 + 2.69, r0 - 0.16, 1.2), "hazard", kind="raw")
        note_light("power_door_lamp", (f0 + 1.3, r0 - 0.6, 2.4), colour=(1.0, 0.92, 0.8), lumens=8000, radius=12.0)
        # Transformer on the pad's south end, by the first pole.
        tf0, tf1, tr0, tr1 = 19.8, 21.2, 21.6, 24.0
        box((tf0, tr0, TOP), (tf1, tr1, 1.7), "hull_secondary", kind="hard")
        for k in range(10):
            r = lerp(tr0 + 0.15, tr1 - 0.15, k / 9)
            box((tf0 - 0.2, r - 0.02, 0.4), (tf0, r + 0.02, 1.5), "metal_dark", kind="raw")
            box((tf1, r - 0.02, 0.4), (tf1 + 0.2, r + 0.02, 1.5), "metal_dark", kind="raw")
        tops = []
        for k in range(3):
            r = tr0 + 0.45 + k * 0.75
            revolve(((tf0 + tf1) / 2, r, 1.7), Z, [(0.0, 0.07), (0.08, 0.07), (0.1, 0.13), (0.14, 0.07), (0.2, 0.13), (0.24, 0.07), (0.3, 0.13), (0.34, 0.07), (0.44, 0.05), (0.46, 0.0)], "tarmac_paint", n=8, kind="raw")
            tops.append(((tf0 + tf1) / 2, r, 2.16))
        for k, top in enumerate(tops):
            hanging_cable(top, (19.6 + (k - 1) * 0.7, 19.0, 6.87), sag=0.3)
        cbox((tf0 - 0.2, tr0, 0.0), (tf1 + 0.2, tr1, 1.7), tag="prop")
        footprint("transformer", tf0, tf1, tr0, tr1)
        pipe([(tf1, 22.8, 0.3), (22.0, 22.8, 0.3), (22.0, 23.2, 0.3), (f0, 23.2, 0.3)], 0.06, "metal_dark", n=6, kind="raw")
        for p in ((19.4, 20.4), (19.4, 27.6), (30.6, 20.4), (30.6, 27.6)):
            cyl((p[0], p[1], TOP), (p[0], p[1], 0.9), 0.07, "hazard", n=8, kind="round")
            cbox((p[0] - 0.07, p[1] - 0.07, 0.0), (p[0] + 0.07, p[1] + 0.07, 0.9), tag="post")
    with section("solar_field"):
        tilt = math.radians(28.0)
        depth = 2.1
        half = depth * math.cos(tilt) / 2
        rise = depth * math.sin(tilt)
        for row, f in enumerate((21.5, 26.5, 31.5, 36.5)):
            with placed((f, 31.0, 0.0), forward=(0, 1, 0)):
                for i in range(5):
                    x0 = i * 3.3
                    if row == 2 and i == 3:
                        # One table stripped for repair: the frame only, its panel leaning against the next.
                        for x in (x0 + 0.5, x0 + 2.6):
                            box((x - 0.05, -0.05, -0.2), (x + 0.05, 0.05, 1.2), "hull_secondary", kind="raw")
                        continue
                    low, high = Vector((0.0, half, 0.7)), Vector((0.0, -half, 0.7 + rise))
                    normal = Vector((0.0, math.sin(tilt), math.cos(tilt)))
                    a, b = Vector((x0, 0, 0)), Vector((x0 + 3.2, 0, 0))
                    hexa([a + low, b + low, b + low + normal * 0.05, a + low + normal * 0.05,
                          a + high, b + high, b + high + normal * 0.05, a + high + normal * 0.05], "metal_dark", kind="raw")
                    for cx in range(3):
                        for cy in range(2):
                            xa, xb = x0 + 0.05 + cx * 1.04, x0 + 0.05 + cx * 1.04 + 1.0
                            pa, pb = low.lerp(high, cy * 0.5 + 0.02), low.lerp(high, cy * 0.5 + 0.48)
                            hexa([Vector((xa, 0, 0)) + pa + normal * 0.05, Vector((xb, 0, 0)) + pa + normal * 0.05, Vector((xb, 0, 0)) + pa + normal * 0.062, Vector((xa, 0, 0)) + pa + normal * 0.062,
                                  Vector((xa, 0, 0)) + pb + normal * 0.05, Vector((xb, 0, 0)) + pb + normal * 0.05, Vector((xb, 0, 0)) + pb + normal * 0.062, Vector((xa, 0, 0)) + pb + normal * 0.062],
                                 "solar_cell", kind="raw")
                    for x in (x0 + 0.5, x0 + 2.6):
                        box((x - 0.05, -0.05, -0.2), (x + 0.05, 0.05, 0.7 + rise / 2), "hull_secondary", kind="raw")
                        box((x - 0.2, -0.2, -0.1), (x + 0.2, 0.2, 0.1), "concrete", kind="raw")
                        bar((x, 0.0, 0.25), (x, -half * 0.8, 0.7 + rise * 0.9 - 0.04), 0.05, 0.05, "hull_secondary", kind="raw")
                        bar((x, 0.0, 0.5), (x, half * 0.8, 0.7 + rise * 0.1 - 0.02), 0.05, 0.05, "hull_secondary", kind="raw")
                    chexa([a + low - normal * 0.05, b + low - normal * 0.05, b + low + normal * 0.06, a + low + normal * 0.06,
                           a + high - normal * 0.05, b + high - normal * 0.05, b + high + normal * 0.06, a + high + normal * 0.06], tag="prop")
                box((-0.5, -half - 0.25, 0.2), (16.4, -half - 0.1, 0.26), "metal_dark", kind="raw")
                for x in (0.0, 5.0, 10.0, 15.0):
                    box((x, -half - 0.21, 0.0), (x + 0.06, -half - 0.14, 0.2), "metal_dark", kind="raw")
                box((-0.9, -half - 0.4, 0.0), (-0.5, -half + 0.05, 0.9), "hull_secondary", kind="hard")
                box((-0.82, -half + 0.05, 0.5), (-0.58, -half + 0.058, 0.8), "hazard", kind="raw")
            footprint("solar_row", f - 1.1, f + 1.1, 30.0, 47.5)
        with placed((31.5 + 0.2, 31.0 + 3.3 * 3 + 0.3, 0.0), forward=(0.2, 1, 0)):
            hexa([(0, 0.5, 0.0), (3.1, 0.5, 0.0), (3.1, 0.55, 0.0), (0, 0.55, 0.0), (0, -0.1, 1.9), (3.1, -0.1, 1.9), (3.1, -0.05, 1.9), (0, -0.05, 1.9)], "solar_cell", kind="raw")
        # The trunk that gathers the rows and runs to the power unit.
        pipe([(37.5, 30.3, 0.2), (20.6, 30.3, 0.2), (20.4, 29.0, 0.2), (24.5, 28.6, 0.3), (24.5, r1, 0.3)], 0.07, "metal_dark", n=6, kind="raw")
        for f in (22.0, 27.0, 32.0, 37.0):
            box((f - 0.1, 30.2, 0.0), (f + 0.1, 30.4, 0.14), "concrete_dark", kind="raw")


# ----------------------------------------------------------------------------------------------
# Control tower and comms mast.
# ----------------------------------------------------------------------------------------------

def build_tower(rng):
    f0, f1 = TOWER["f"]
    r0, r1 = TOWER["r"]
    h = 6.2
    with section("tower_base"):
        shell(f0, f1, r0, r1, h, {
            "s": [Op(0.7, 2.0, 3.9, 5.0, "window", lit=True, blind=0.3), Op(2.2, 3.3, 0.0, 2.15, "door", leaf="hull_accent", lit=True), Op(3.5, 4.8, 3.9, 5.0, "window", lit=False, blind=0.6)],
            "e": [Op(1.5, 4.0, 3.9, 5.0, "window", mullions=1, lit=False, blind=0.5)],
            "w": [Op(1.5, 4.0, 3.9, 5.0, "window", mullions=1, lit=True, blind=0.2)],
        }, rng, t=0.25, see_through=False, clad_in=False, collide=False, band="hull_accent", rows=[0.5, 3.0, 3.35, h - 0.42], details=0.2)
        cbox((f0, r0, 0.0), (f1, r1, h), tag="building")
        footprint("control_tower", f0, f1, r0, r1)
        sign_board("CONTROL", (f0 - 0.06, 0.0, 2.48), (-1, 0, 0), 0.055, slot="tarmac_paint", board="decal_dark", frame="hull_accent")
        text("FALLOW", (f0 - 0.05, 0.0, 5.26), (0, 1, 0), (0, 0, 1), 0.06, "decal_dark", depth=0.012, sink=0.0)
        note_light("tower_door_lamp", (f0 - 0.5, 0.0, 2.6), colour=(1.0, 0.9, 0.7), lumens=7000, radius=12.0)
        ladder((f1, 1.6, 0.0), h + 1.3, (1, 0, 0), stand=0.16, cage=True)
        ac_unit((f0 + 1.0, r1 + 0.05, TOP), (f0 + 2.2, r1 + 0.9, 0.95), rng)
        cbox((f0 + 1.0, r1, 0.0), (f0 + 2.2, r1 + 0.9, 1.0), tag="prop")
    with section("tower_cab"):
        d0, d1, e0, e1 = f0 - 0.8, f1 + 0.8, r0 - 0.8, r1 + 0.8
        box((d0, e0, h), (d1, e1, h + 0.3), "hull_secondary", kind="hard")
        cbox((d0, e0, h), (d1, e1, h + 0.3), tag="roof")
        for f in (f0 + 0.6, (f0 + f1) / 2, f1 - 0.6):
            for r, s in ((r0, -1), (r1, 1)):
                hexa([(f - 0.06, r, h - 0.9), (f + 0.06, r, h - 0.9), (f + 0.06, r + s * 0.05, h - 0.9), (f - 0.06, r + s * 0.05, h - 0.9),
                      (f - 0.06, r, h), (f + 0.06, r, h), (f + 0.06, r + s * 0.75, h), (f - 0.06, r + s * 0.75, h)], "hull_secondary", kind="trim")
        for r in (r0 + 0.6, 0.0, r1 - 0.6):
            for f, s in ((f0, -1), (f1, 1)):
                hexa([(f, r - 0.06, h - 0.9), (f, r + 0.06, h - 0.9), (f + s * 0.05, r + 0.06, h - 0.9), (f + s * 0.05, r - 0.06, h - 0.9),
                      (f, r - 0.06, h), (f, r + 0.06, h), (f + s * 0.75, r + 0.06, h), (f + s * 0.75, r - 0.06, h)], "hull_secondary", kind="trim")
        # Railing round the gallery.
        deck = h + 0.3
        corners = [(d0 + 0.06, e0 + 0.06), (d1 - 0.06, e0 + 0.06), (d1 - 0.06, e1 - 0.06), (d0 + 0.06, e1 - 0.06)]
        for i in range(4):
            a, b = Vector((*corners[i], deck)), Vector((*corners[(i + 1) % 4], deck))
            for z in (0.55, 1.05):
                bar(a + Z * z, b + Z * z, 0.04, 0.04, "hazard" if z > 1.0 else "metal_bare", kind="raw")
            for k in range(5):
                q = a.lerp(b, k / 5)
                bar(q, q + Z * 1.05, 0.04, 0.04, "metal_bare", kind="raw")
        # The cab: a sill, glass leaning outward, a roof with a deep eave.
        c0, c1, g0, g1 = f0 + 0.2, f1 - 0.2, r0 + 0.2, r1 - 0.2
        sill, head, lean = deck + 0.9, deck + 2.4, 0.45
        for lo, hi in (((c0, g0), (c1, g0 + 0.18)), ((c0, g1 - 0.18), (c1, g1)), ((c0, g0 + 0.18), (c0 + 0.18, g1 - 0.18)), ((c1 - 0.18, g0 + 0.18), (c1, g1 - 0.18))):
            box((lo[0], lo[1], deck), (hi[0], hi[1], sill), "hull_primary", kind="hard")
        box((c0 - 0.04, g0 - 0.04, sill - 0.1), (c1 + 0.04, g1 + 0.04, sill), "hull_accent", kind="trim")
        low = [(c0, g0), (c1, g0), (c1, g1), (c0, g1)]
        high = [(c0 - lean, g0 - lean), (c1 + lean, g0 - lean), (c1 + lean, g1 + lean), (c0 - lean, g1 + lean)]
        for i in range(4):
            j = (i + 1) % 4
            la, lb, ha, hb = Vector((*low[i], sill)), Vector((*low[j], sill)), Vector((*high[i], head)), Vector((*high[j], head))
            inward = Vector((-(lb - la).normalized()[1], (lb - la).normalized()[0], 0.0))
            if inward.dot(Vector(((c0 + c1) / 2, (g0 + g1) / 2, sill)) - la) < 0:
                inward = -inward
            hexa([la, lb, lb + inward * 0.03, la + inward * 0.03, ha, hb, hb + inward * 0.03, ha + inward * 0.03], "glass", kind="raw")
            bar(la, ha, 0.09, 0.09, "hull_secondary", kind="raw")
            for k in (1, 2, 3):
                bar(la.lerp(lb, k / 4), ha.lerp(hb, k / 4), 0.045, 0.06, "hull_secondary", kind="raw")
        box((c0 - lean - 0.5, g0 - lean - 0.5, head), (c1 + lean + 0.5, g1 + lean + 0.5, head + 0.24), "hull_secondary", kind="hard", faces={"-u": "interior_panel"})
        box((c0 - lean - 0.53, g0 - lean - 0.53, head + 0.05), (c1 + lean + 0.53, g1 + lean + 0.53, head + 0.17), "hull_accent", kind="trim")
        roof = head + 0.24
        kit.clad([(c0 - lean - 0.3, g0 - lean - 0.3, roof), (c1 + lean + 0.3, g0 - lean - 0.3, roof), (c1 + lean + 0.3, g1 + lean + 0.3, roof), (c0 - lean - 0.3, g1 + lean + 0.3, roof)],
                 (0, 0, 1), rng, slot="hull_primary", max_size=2.6, min_size=1.2, height=0.025, gap=0.05, sink=0.02)
        cbox((c0 - lean, g0 - lean, deck), (c1 + lean, g1 + lean, roof), tag="building")
        # Inside the cab: desks with screens round the glass, a core, a ceiling lamp.
        m = 0.22
        for lo, hi, axis, s in (((c0 + m, g0 + 0.5), (c0 + m + 0.7, g1 - 0.5), 0, -1), ((c1 - m - 0.7, g0 + 0.5), (c1 - m, g1 - 0.5), 0, 1),
                                ((c0 + 1.2, g0 + m), (c1 - 1.2, g0 + m + 0.7), 1, -1), ((c0 + 1.2, g1 - m - 0.7), (c1 - 1.2, g1 - m), 1, 1)):
            box((lo[0], lo[1], deck), (hi[0], hi[1], deck + 0.78), "interior_dark", kind="hard")
            n = 3 if axis == 0 else 2
            for k in range(n):
                if axis == 0:
                    ra, rb = lerp(lo[1], hi[1], (k + 0.12) / n), lerp(lo[1], hi[1], (k + 0.88) / n)
                    fo, fi = (lo[0] + 0.12, hi[0] - 0.2) if s < 0 else (hi[0] - 0.12, lo[0] + 0.2)
                    hexa([(fi, ra, deck + 0.8), (fi, rb, deck + 0.8), (fi + s * 0.02, rb, deck + 0.8), (fi + s * 0.02, ra, deck + 0.8),
                          (fo, ra, deck + 1.15), (fo, rb, deck + 1.15), (fo + s * 0.02, rb, deck + 1.15), (fo + s * 0.02, ra, deck + 1.15)], "screen", kind="raw")
                else:
                    fa, fb = lerp(lo[0], hi[0], (k + 0.12) / n), lerp(lo[0], hi[0], (k + 0.88) / n)
                    ro, ri = (lo[1] + 0.12, hi[1] - 0.2) if s < 0 else (hi[1] - 0.12, lo[1] + 0.2)
                    hexa([(fa, ri, deck + 0.8), (fb, ri, deck + 0.8), (fb, ri + s * 0.02, deck + 0.8), (fa, ri + s * 0.02, deck + 0.8),
                          (fa, ro, deck + 1.15), (fb, ro, deck + 1.15), (fb, ro + s * 0.02, deck + 1.15), (fa, ro + s * 0.02, deck + 1.15)], "screen", kind="raw")
        cf, cr = (c0 + c1) / 2, (g0 + g1) / 2
        box((cf - 0.5, cr - 0.5, deck), (cf + 0.5, cr + 0.5, head), "interior_dark", kind="hard")
        box((cf - 0.52, cr - 0.3, deck + 1.2), (cf - 0.5, cr + 0.3, deck + 1.7), "screen", kind="raw")
        box((cf - 0.3, cr - 0.52, deck + 1.2), (cf + 0.3, cr - 0.5, deck + 1.7), "screen", kind="raw")
        box((cf - 1.6, cr - 1.6, head - 0.06), (cf + 1.6, cr + 1.6, head - 0.02), "window_lit", kind="raw")
        note_light("tower_cab", (cf - 1.2, cr, head - 0.4), colour=(0.8, 0.9, 1.0), lumens=6000, radius=10.0)
        # On the roof: a radar bar, whips, a small dish.
        cyl((cf, cr, roof), (cf, cr, roof + 0.7), 0.12, "hull_secondary", n=8, kind="round")
        with yaw_frame((cf, cr, roof + 0.7), 35.0):
            box((-1.3, -0.1, 0.0), (1.3, 0.1, 0.32), "hull_primary", kind="hard")
            box((-1.3, -0.11, 0.1), (1.3, -0.1, 0.22), "decal_dark", kind="raw")
        for p, tall in (((c0 - 0.4, g0 - 0.4), 3.2), ((c0 - 0.4, g1 + 0.4), 2.2), ((c1 + 0.4, g0 - 0.3), 2.8)):
            cyl((p[0], p[1], roof), (p[0], p[1], roof + tall), 0.018, "metal_bare", n=5, kind="raw", radius1=0.006)
            cyl((p[0], p[1], roof), (p[0], p[1], roof + 0.15), 0.05, "metal_dark", n=6, kind="raw")
        dish((c1 + 0.2, g1 + 0.1, roof + 0.9), (0.5, 0.6, 0.55), 1.1, mount=(c1 + 0.1, g1, roof + 0.02))
        for p in ((c0 - lean - 0.4, g0 - lean - 0.4), (c1 + lean + 0.4, g1 + lean + 0.4)):
            cyl((p[0], p[1], roof), (p[0], p[1], roof + 0.3), 0.04, "metal_dark", n=6, kind="raw")
            ball((p[0], p[1], roof + 0.36), 0.08, "light_red", n=8, kind="raw")
    with section("mast"):
        mf, mr, top = 50.2, 5.3, 27.0
        box((mf - 1.3, mr - 1.3, TOP - 0.02), (mf + 1.3, mr + 1.3, 0.4), "concrete", kind="big")
        cbox((mf - 1.3, mr - 1.3, 0.0), (mf + 1.3, mr + 1.3, 0.4), tag="prop")
        cbox((mf - 0.6, mr - 0.6, 0.0), (mf + 0.6, mr + 0.6, top), tag="post")
        footprint("comms_mast", mf - 1.3, mf + 1.3, mr - 1.3, mr + 1.3)

        def leg(k, z):
            rad = lerp(1.0, 0.3, (z - 0.4) / (top - 0.4))
            a = math.radians(90 + k * 120)
            return Vector((mf + math.cos(a) * rad, mr + math.sin(a) * rad, z))

        for k in range(3):
            pipe([leg(k, 0.4), leg(k, top)], 0.05, "hull_secondary", n=6, kind="raw")
        z, flip = 0.4, 0
        while z < top - 0.5:
            step = lerp(1.9, 1.1, z / top)
            zb = min(z + step, top)
            for k in range(3):
                a, b = k, (k + 1) % 3
                bar(leg(a, zb), leg(b, zb), 0.035, 0.035, "hull_secondary", kind="raw")
                if flip:
                    bar(leg(a, z), leg(b, zb), 0.03, 0.03, "metal_bare", kind="raw")
                else:
                    bar(leg(b, z), leg(a, zb), 0.03, 0.03, "metal_bare", kind="raw")
            z, flip = zb, 1 - flip
        for z in (12.0, 20.0):
            pts = [leg(k, z) + (leg(k, z) - Vector((mf, mr, z))) * 0.9 for k in range(3)]
            prism(pts, (0, 0, 0.06), "floor_grate", kind="raw")
        dish(leg(1, 14.0) + Vector((-0.6, -0.4, 0.2)), (-0.8, -0.5, 0.25), 1.7, mount=leg(1, 14.0))
        dish(leg(0, 17.5) + Vector((0.1, 0.65, 0.2)), (0.2, 1.0, 0.1), 1.3, mount=leg(0, 17.5))
        dish(leg(2, 21.0) + Vector((0.55, -0.35, 0.2)), (0.87, -0.5, 0.15), 1.0, mount=leg(2, 21.0))
        for k in range(3):
            p = leg(k, top - 1.6)
            out = (p - Vector((mf, mr, p[2]))).normalized()
            box((p[0] + out[0] * 0.2 - 0.08, p[1] + out[1] * 0.2 - 0.08, top - 2.6), (p[0] + out[0] * 0.2 + 0.08, p[1] + out[1] * 0.2 + 0.08, top - 0.8), "tarmac_paint", kind="trim")
            q = leg(k, 13.0)
            ball((q[0] + out[0] * 0.1, q[1] + out[1] * 0.1, 13.0), 0.07, "light_red", n=6, kind="raw")
        cyl((mf, mr, top), (mf, mr, top + 1.6), 0.03, "metal_bare", n=6, kind="raw")
        cyl((mf, mr, top - 0.05), (mf, mr, top + 0.25), 0.1, "metal_dark", n=8, kind="raw")
        ball((mf, mr, top + 0.38), 0.16, "light_red", n=10, kind="raw")
        note_light("mast_beacon", (mf, mr, top + 0.4), colour=(1.0, 0.05, 0.03), lumens=20000, radius=60.0)
        hanging_cable(leg(2, 6.5), (f1 - 0.5, r1, h + 0.25), sag=0.3, radius=0.025)
    with section("tower_plaza"):
        # A flag, benches, planters.
        cyl((46.0, -5.8, TOP), (46.0, -5.8, 9.0), 0.05, "metal_bare", n=8, kind="round", radius1=0.03)
        ball((46.0, -5.8, 9.05), 0.07, "hull_accent", n=8, kind="raw")
        box((45.8, -6.0, TOP - 0.02), (46.2, -5.6, 0.2), "concrete", kind="hard")
        cbox((45.95, -5.85, 0.0), (46.05, -5.75, 9.0), tag="post")
        for i in range(4):
            fa, fb = 46.03 + i * 0.4, 46.03 + (i + 1) * 0.4
            wa, wb = 0.07 * math.sin(i * 1.3), 0.07 * math.sin((i + 1) * 1.3)
            for z0, z1, slot in ((7.8, 8.2, "hull_accent"), (8.2, 8.55, "canvas_light"), (8.55, 8.95, "hull_accent")):
                hexa([(fa, -5.8 + wa - 0.008, z0), (fa, -5.8 + wa + 0.008, z0), (fa, -5.8 + wa + 0.008, z1), (fa, -5.8 + wa - 0.008, z1),
                      (fb, -5.8 + wb - 0.008, z0 - 0.02), (fb, -5.8 + wb + 0.008, z0 - 0.02), (fb, -5.8 + wb + 0.008, z1 - 0.02), (fb, -5.8 + wb - 0.008, z1 - 0.02)], slot, kind="raw")
        bench((46.55, -1.9, TOP), -90.0, length=1.6, back=True)
        planter((46.0, 3.4, TOP), (46.7, 6.4, 0.6), rng)
        planter((52.9, -6.4, TOP), (53.6, -2.4, 0.6), rng)
        crate_stack((52.6, -5.2, TOP), rng, count=3, spread=1.0)
        note_spot("guard", (46.55, 1.3, TOP), (-1.0, 0.0, 0.0), "lean", "leaning on the tower wall by its door, watching the street")


# ----------------------------------------------------------------------------------------------
# Survey office and weather station.
# ----------------------------------------------------------------------------------------------

def build_survey(rng):
    with section("survey"):
        hab((45.6, -12.3), 0.0, rng, "SV", door_x=3.4, accent="cargo_teal", lit=(True, True, True), awning_slots=("cargo_teal", "canvas_light"), name="survey")
        footprint("survey_office", 45.6, 54.6, -12.3, -8.5)
        top = 0.45 + 2.7 + 0.22
        revolve((51.9, -10.4, top), Z, [(0.0, 0.5), (0.2, 0.5), (0.25, 0.62), (0.55, 0.62), (0.85, 0.42), (0.98, 0.0)],
                ["hull_secondary", "hull_secondary", "tarmac_paint", "tarmac_paint", "tarmac_paint"], n=14, kind="round")
        dish((48.6, -9.4, top + 0.7), (-0.6, 0.3, 0.75), 0.9, mount=(48.6, -9.4, top))
        sign_board("SURVEY", (50.1, -8.42, top + 0.02), (0, 1, 0), 0.045, slot="tarmac_paint", board="hull_secondary", frame="cargo_teal")
        # The instrument yard: a mast with an anemometer and a vane, a louvred screen, a rain gauge.
        mf, mr = 49.5, -16.6
        box((mf - 0.25, mr - 0.25, -0.2), (mf + 0.25, mr + 0.25, 0.12), "concrete", kind="hard")
        cyl((mf, mr, 0.12), (mf, mr, 7.5), 0.045, "metal_bare", n=8, kind="round", radius1=0.03)
        cbox((mf - 0.06, mr - 0.06, 0.0), (mf + 0.06, mr + 0.06, 7.5), tag="post")
        bar((mf, mr - 0.6, 7.3), (mf, mr + 0.6, 7.3), 0.03, 0.03, "metal_bare", kind="raw")
        for k in range(3):
            a = k * 2.094 + 0.4
            p = Vector((mf + math.cos(a) * 0.22, mr - 0.6 + math.sin(a) * 0.22, 7.42))
            bar((mf, mr - 0.6, 7.42), p, 0.012, 0.012, "metal_bare", kind="raw")
            ball(p, 0.06, "metal_dark", n=6, kind="raw")
        cyl((mf, mr - 0.6, 7.3), (mf, mr - 0.6, 7.45), 0.015, "metal_dark", n=5, kind="raw")
        cyl((mf, mr + 0.6, 7.3), (mf, mr + 0.6, 7.5), 0.015, "metal_dark", n=5, kind="raw")
        hexa([(mf - 0.35, mr + 0.595, 7.44), (mf - 0.1, mr + 0.595, 7.44), (mf - 0.1, mr + 0.605, 7.44), (mf - 0.35, mr + 0.605, 7.44),
              (mf - 0.42, mr + 0.595, 7.62), (mf - 0.1, mr + 0.595, 7.52), (mf - 0.1, mr + 0.605, 7.52), (mf - 0.42, mr + 0.605, 7.62)], "hull_accent", kind="raw")
        bar((mf - 0.1, mr + 0.6, 7.48), (mf + 0.3, mr + 0.6, 7.48), 0.012, 0.012, "metal_bare", kind="raw")
        for k in range(3):                                  # guy wires
            a = k * 2.094 + 0.3
            bar((mf, mr, 7.2), (mf + math.cos(a) * 2.0, mr + math.sin(a) * 2.0, 0.05), 0.012, 0.012, "metal_bare", kind="raw")
        box((mf - 0.2, mr - 0.2, 3.0), (mf + 0.2, mr + 0.2, 3.35), "hull_secondary", kind="trim")
        solar_panel(mf - 0.5, mf + 0.1, mr + 0.25, mr + 0.95, 3.0, tilt=0.5)
        sf, sr = 47.0, -15.6
        for dx in (-0.25, 0.25):
            for dy in (-0.2, 0.2):
                box((sf + dx - 0.02, sr + dy - 0.02, 0.0), (sf + dx + 0.02, sr + dy + 0.02, 1.25), "tarmac_paint", kind="raw")
        box((sf - 0.32, sr - 0.27, 1.25), (sf + 0.32, sr + 0.27, 1.75), "tarmac_paint", kind="hard")
        for k in range(6):
            box((sf - 0.34, sr - 0.29, 1.3 + k * 0.07), (sf + 0.34, sr + 0.29, 1.325 + k * 0.07), "tarmac_paint", kind="raw")
        hexa([(sf - 0.38, sr - 0.33, 1.75), (sf + 0.38, sr - 0.33, 1.75), (sf + 0.38, sr + 0.33, 1.75), (sf - 0.38, sr + 0.33, 1.75),
              (sf - 0.38, sr - 0.33, 1.78), (sf + 0.38, sr - 0.33, 1.9), (sf + 0.38, sr + 0.33, 1.9), (sf - 0.38, sr + 0.33, 1.78)], "tarmac_paint", kind="trim")
        cbox((sf - 0.32, sr - 0.27, 0.0), (sf + 0.32, sr + 0.27, 1.9), tag="prop")
        cyl((51.6, -15.4, 0.0), (51.6, -15.4, 0.9), 0.03, "metal_bare", n=6, kind="raw")
        cyl((51.6, -15.4, 0.9), (51.6, -15.4, 1.2), 0.1, "metal_bare", n=10, kind="raw", radius1=0.12)
        cbox((51.5, -15.5, 0.0), (51.7, -15.3, 1.2), tag="post")
        # A low rail round the instruments.
        corners = [(45.8, -18.4), (53.2, -18.4), (53.2, -14.0), (45.8, -14.0)]
        for i in range(4):
            a, b = Vector((*corners[i], 0.0)), Vector((*corners[(i + 1) % 4], 0.0))
            if i == 2:
                b = a + (b - a) * 0.72
            n = max(1, int((b - a).length / 1.85))
            for k in range(n + 1):
                q = a.lerp(b, k / n)
                box((q[0] - 0.04, q[1] - 0.04, -0.1), (q[0] + 0.04, q[1] + 0.04, 1.0), "wood_dark", kind="raw")
            for z in (0.5, 0.92):
                bar(a + Z * z, b + Z * z, 0.03, 0.07, "wood", kind="raw")
            side = Vector((-(b - a).normalized()[1], (b - a).normalized()[0], 0.0)) * 0.05
            chexa([a - side, b - side, b + side, a + side, a - side + Z, b - side + Z, b + side + Z, a + side + Z], tag="fence")
        footprint("weather_station", 45.8, 53.2, -18.4, -14.0)
        # A landing mat for the survey drone, and the drone on it.
        box((43.6, -16.8, -0.05), (45.0, -15.4, 0.03), "rubber", kind="hard")
        paint_box(43.75, 44.85, -16.65, -15.55, "tarmac_yellow", top=0.03, thick=0.002)
        box((43.82, -16.58, 0.02), (44.78, -15.62, 0.033), "rubber", kind="raw")
        df, dr = 44.3, -16.1
        box((df - 0.22, dr - 0.13, 0.16), (df + 0.22, dr + 0.13, 0.3), "hull_primary", kind="hard")
        box((df + 0.22, dr - 0.06, 0.2), (df + 0.26, dr + 0.06, 0.27), "glass", kind="raw")
        for sx in (-1, 1):
            for sy in (-1, 1):
                bar((df + sx * 0.15, dr + sy * 0.1, 0.24), (df + sx * 0.42, dr + sy * 0.4, 0.26), 0.03, 0.02, "metal_dark", kind="raw")
                cyl((df + sx * 0.42, dr + sy * 0.4, 0.2), (df + sx * 0.42, dr + sy * 0.4, 0.31), 0.03, "metal_dark", n=6, kind="raw")
                revolve((df + sx * 0.42, dr + sy * 0.4, 0.28), Z, [(0.0, 0.16), (0.0, 0.18), (0.03, 0.18), (0.03, 0.16)], "hull_accent", n=10, kind="raw", loop=True)
                bar((df + sx * 0.15, dr + sy * 0.1, 0.16), (df + sx * 0.2, dr + sy * 0.16, 0.035), 0.015, 0.015, "metal_bare", kind="raw")
