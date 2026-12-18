"""The toolkit make_anchorage.py builds with: Highport's toolkit (station_kit.py) used as it is,
with the surfaces a refinery on a rock needs added to its table, and the helpers for heavy
industrial work: trusses, I-beams, tanks, flanged pipes, kerbs and rails, plated floors, lamps.

* Anchorage space, metres: F forward (out to space), R right, U up. (f, r, u) is Blender (-r, -f, u),
  exactly as for the ship and Highport, and the glb is exported the same way.
* Everything station_kit offers is re-exported from here: builders do `from anchorage_kit import *`.
"""

import station_kit as kit
from station_kit import *                                       # noqa: F401,F403
from station_kit import SURFACES, SLOTS, KINDS, TRI_FACTOR
from mathutils import noise                                     # noqa: F401

# slot: (preview colour, base colour (linear), metallic, roughness, glow in nits or None, paint 0..1, new?)
ANCHORAGE_SURFACES = {
    "rock": ((0.23, 0.20, 0.18), (0.085, 0.074, 0.066), 0.00, 0.95, None, 0.0, True),
    "rock_dark": ((0.13, 0.115, 0.105), (0.040, 0.036, 0.033), 0.00, 0.95, None, 0.0, True),
    "rock_cut": ((0.36, 0.29, 0.23), (0.17, 0.125, 0.09), 0.15, 0.80, None, 0.0, True),
    "iron_plate": ((0.27, 0.26, 0.255), (0.085, 0.080, 0.076), 0.55, 0.58, None, 0.5, True),
    "iron_dark": ((0.14, 0.135, 0.13), (0.040, 0.038, 0.037), 0.60, 0.55, None, 0.4, True),
    "guild_orange": ((0.80, 0.36, 0.13), (0.50, 0.19, 0.065), 0.10, 0.50, None, 1.0, True),
    "rust": ((0.42, 0.20, 0.10), (0.20, 0.085, 0.04), 0.30, 0.82, None, 0.0, True),
    "ore": ((0.30, 0.20, 0.14), (0.13, 0.085, 0.055), 0.40, 0.75, None, 0.0, True),
    "pipe_green": ((0.16, 0.34, 0.24), (0.07, 0.17, 0.11), 0.10, 0.50, None, 1.0, True),
    "slag_glow": ((1.0, 0.50, 0.08), (0.0, 0.0, 0.0), 0.0, 0.5, (26000.0, 7000.0, 500.0), 0.0, True),
    "furnace_glow": ((0.95, 0.26, 0.05), (0.0, 0.0, 0.0), 0.0, 0.5, (7000.0, 1300.0, 120.0), 0.0, True),
    "light_sodium": ((1.0, 0.72, 0.36), (0.6, 0.45, 0.2), 0.0, 0.5, (34000.0, 21000.0, 7000.0), 0.0, True),
}
USED_FOR = {
    "rock": "the captured ring rock: its natural surface",
    "rock_dark": "darker bands and crater floors in the rock, boulders",
    "rock_cut": "freshly quarried rock: the benches behind the yard, the smelter's notch, the adits",
    "iron_plate": "the Guild's iron: plating, girders, tanks, the concourse's walls",
    "iron_dark": "darker iron: frames, the roof, the undersides, dados, machinery",
    "guild_orange": "the Guild's burnt orange paint: bands, trusses, crane beams, doors, lettering",
    "rust": "rusted and scorched plate: the furnace shell, hoppers, old pods",
    "ore": "crushed ore: in the hoppers, the skips, the barge and the sample trays",
    "pipe_green": "coolant and gas lines, valve wheels, some tanks",
    "slag_glow": "molten metal and slag: the stack's vents, the runners, the ladles, the tap hole",
    "furnace_glow": "the dull red of hot openings: cast-house bays, roof vents, stove ports, the bar's still",
    "light_sodium": "the works' warm lamps: pendants in the concourse, yard and deck work lights",
}
for _name, _value in ANCHORAGE_SURFACES.items():
    SURFACES[_name] = _value
SLOTS[:] = list(SURFACES)
KINDS["rock"] = (0.0, 0, 34.0, 0.0)      # the rock: no bevel, creases sharper than this stay crisp
TRI_FACTOR["rock"] = 1.0


# ----------------------------------------------------------------------------------------------
# Floors.
# ----------------------------------------------------------------------------------------------

FLOOR_GAP = 0.006            # half the gap between two floor plates
SUBFLOOR = -0.012            # top of the slab under the floor plates
SLABS = []                   # {name, f, r, top}: every walkable rectangle, for the report and the checks


def spread(start, end, count):
    return [lerp(start, end, i / count) for i in range(count + 1)]


def plates(f0, f1, r0, r1, pitch, slot="deck_plate", u=0.0, thick=0.05, skip=None, alt=None, rng=None, kind="floor"):
    """Floor plates over a rectangle, with 12 mm joints. `skip(f, r)` leaves a plate out;
    `alt` = (slot, chance) swaps in another slot here and there."""
    nf, nr = max(1, int(round((f1 - f0) / pitch))), max(1, int(round((r1 - r0) / pitch)))
    for i in range(nf):
        a, b = lerp(f0, f1, i / nf), lerp(f0, f1, (i + 1) / nf)
        for j in range(nr):
            c, d = lerp(r0, r1, j / nr), lerp(r0, r1, (j + 1) / nr)
            if skip and skip((a + b) / 2, (c + d) / 2):
                continue
            name = slot
            if alt and rng and rng.random() < alt[1]:
                name = alt[0]
            box((a + FLOOR_GAP, c + FLOOR_GAP, u - thick), (b - FLOOR_GAP, d - FLOOR_GAP, u), name, kind=kind)


def floor_slab(name, f0, f1, r0, r1, u=0.0, depth=1.2, slot="iron_dark", kind="mass", collide=True, record=True):
    """The slab under a plated floor (its top is the bottom of the plates' joints) and its collider."""
    box((f0, r0, u - depth), (f1, r1, u + SUBFLOOR), slot, kind=kind)
    if collide:
        cbox((f0, r0, u - depth), (f1, r1, u), "floor")
    if record:
        SLABS.append({"name": name, "f": [f0, f1], "r": [r0, r1], "top": u})


def paint(p0, p1, width, slot="pad_paint", u=0.0):
    """A painted line on a floor between two (f, r) points; it stands 3 mm proud."""
    bar(V(p0[0], p0[1], u - 0.0035), V(p1[0], p1[1], u - 0.0035), width, 0.013, slot, kind="raw")


def paint_ring(centre, radius, width, slot="pad_paint", n=48, u=0.0):
    revolve((centre[0], centre[1], u - 0.01), (0, 0, 1), [(0.0, radius), (0.013, radius), (0.013, radius - width), (0.0, radius - width)], slot, n=n, kind="raw", loop=True)


def stud(f, r, slot, radius=0.11, u=0.0):
    revolve((f, r, u - 0.01), (0, 0, 1), [(0.0, radius + 0.09), (0.013, radius + 0.09), (0.013, radius), (0.014, radius)], ["metal_dark", "metal_dark", slot, slot], n=8, kind="raw")


# ----------------------------------------------------------------------------------------------
# Steelwork.
# ----------------------------------------------------------------------------------------------

def frame_of(axis, up=(0.0, 0.0, 1.0)):
    axis = Vector(axis).normalized()
    upv = Vector(up)
    upv = upv - axis * upv.dot(axis)
    upv = upv.normalized() if upv.length > 1e-6 else perpendiculars(axis)[0]
    return axis, axis.cross(upv), upv


def ibeam(p0, p1, width, height, slot="iron_plate", kind="raw", up=(0.0, 0.0, 1.0), flange=None, web=None):
    """An I-section girder from p0 to p1 (both on its centre line)."""
    p0, p1 = Vector(p0), Vector(p1)
    axis, side, upv = frame_of(p1 - p0, up)
    flange = flange or max(0.03, height * 0.12)
    web = web or max(0.025, width * 0.16)
    for offset in (height / 2 - flange / 2, -(height / 2 - flange / 2)):
        bar(p0 + upv * offset, p1 + upv * offset, width, flange, slot, kind=kind, up=upv)
    bar(p0, p1, web, height - 2 * flange, slot, kind=kind, up=upv)


def box_truss(p0, p1, half_w, half_h, bays, chord=0.5, web=0.3, slot="iron_plate", web_slot=None, up=(0.0, 0.0, 1.0), kind="raw", diagonals=True, faces="tbns"):
    """A four-chord lattice girder from p0 to p1 (its centre line). `faces`: t(op) b(ottom) n(ear, -side) s(far, +side)."""
    p0, p1 = Vector(p0), Vector(p1)
    axis, side, upv = frame_of(p1 - p0, up)
    web_slot = web_slot or slot
    corner = {(a, b): side * (a * half_w) + upv * (b * half_h) for a in (-1, 1) for b in (-1, 1)}
    for offset in corner.values():
        bar(p0 + offset, p1 + offset, chord, chord, slot, kind=kind, up=upv)
    pairs = []
    if "t" in faces:
        pairs.append(((-1, 1), (1, 1)))
    if "b" in faces:
        pairs.append(((-1, -1), (1, -1)))
    if "n" in faces:
        pairs.append(((-1, -1), (-1, 1)))
    if "s" in faces:
        pairs.append(((1, -1), (1, 1)))
    for i in range(bays + 1):
        at = p0.lerp(p1, i / bays)
        for a, b in pairs:
            bar(at + corner[a], at + corner[b], web, web, web_slot, kind=kind, up=axis)
        if diagonals and i < bays:
            nxt = p0.lerp(p1, (i + 1) / bays)
            for a, b in pairs:
                first, second = (a, b) if i % 2 == 0 else (b, a)
                bar(at + corner[first], nxt + corner[second], web * 0.8, web * 0.8, web_slot, kind=kind, up=upv)


def flat_truss(p0, p1, depth, bays, chord_w=0.3, chord_h=0.3, web=0.14, slot="guild_orange", kind="trim", up=(0.0, 0.0, 1.0), web_kind="raw"):
    """A Warren truss in one plane: p0 to p1 is its bottom chord's centre line, the top chord is `depth` above."""
    p0, p1 = Vector(p0), Vector(p1)
    axis, side, upv = frame_of(p1 - p0, up)
    rise = upv * depth
    ibeam(p0, p1, chord_w, chord_h, slot, kind=kind, up=upv)
    ibeam(p0 + rise, p1 + rise, chord_w, chord_h, slot, kind=kind, up=upv)
    for i in range(bays + 1):
        at = p0.lerp(p1, i / bays)
        bar(at + upv * (chord_h / 2), at + rise - upv * (chord_h / 2), web, web, slot, kind=web_kind, up=axis)
        if i < bays:
            nxt = p0.lerp(p1, (i + 1) / bays)
            a, b = (at, nxt + rise) if i % 2 == 0 else (at + rise, nxt)
            bar(a, b, web, web * 0.7, slot, kind=web_kind, up=upv)
        # gusset plates at the nodes
        for base in (at, at + rise):
            bar(base - axis * 0.22, base + axis * 0.22, chord_w * 0.2, chord_h * 1.7, "iron_dark", kind="raw", up=upv)


def lattice_mast(base, height, half=0.6, bays=None, chord=0.14, web=0.08, slot="iron_dark", top_half=None):
    """A square lattice mast standing at `base`."""
    base = Vector(base)
    bays = bays or max(2, int(height / (half * 2.4)))
    box_truss(base, base + Vector((0, 0, height)), half, half, bays, chord=chord, web=web, slot=slot, up=(1, 0, 0))
    box((base[0] - half - 0.25, base[1] - half - 0.25, base[2]), (base[0] + half + 0.25, base[1] + half + 0.25, base[2] + 0.3), "iron_dark", kind="raw")


def flange(point, axis, radius, slot="iron_dark", thick=0.08, lip=0.07, n=10):
    axis = Vector(axis).normalized()
    revolve(Vector(point) - axis * thick / 2, axis, [(0.0, radius + lip), (thick, radius + lip), (thick, radius * 0.9), (0.0, radius * 0.9)], slot, n=n, kind="raw", loop=True)


def pipe_run(path, radius, slot="iron_plate", n=8, flanges=6.0, flange_slot="iron_dark"):
    """A pipe along a line of points with flanged joints every `flanges` metres and at the bends."""
    path = [Vector(p) for p in path]
    pipe(path, radius, slot, n=n, kind="raw")
    if not flanges:
        return
    for a, b in zip(path, path[1:]):
        length = (b - a).length
        count = max(1, int(length / flanges))
        axis = (b - a).normalized()
        for k in range(count + 1):
            t = (k + 0.0) / count
            if 0.0 < t < 1.0 or length > radius * 6:
                p = a.lerp(b, min(max(t, radius * 1.6 / length), 1.0 - radius * 1.6 / length))
                flange(p, axis, radius, flange_slot, thick=max(0.05, radius * 0.3), lip=max(0.04, radius * 0.28), n=n)


def valve(point, axis=(0.0, 0.0, 1.0), radius=0.2, slot="pipe_green"):
    """A hand wheel on a stem."""
    point, axis = Vector(point), Vector(axis).normalized()
    cyl(point, point + axis * radius * 1.4, radius * 0.12, "metal_dark", n=6, kind="raw")
    revolve(point + axis * radius * 1.4, axis, [(-0.02, radius), (0.02, radius), (0.02, radius * 0.8), (-0.02, radius * 0.8)], slot, n=10, kind="raw", loop=True)
    e1, e2 = perpendiculars(axis)
    for e in (e1, e2):
        bar(point + axis * radius * 1.4 - e * radius * 0.85, point + axis * radius * 1.4 + e * radius * 0.85, radius * 0.12, 0.025, slot, kind="raw", up=axis)


def bullet_tank(p0, p1, radius, slot="iron_plate", band_slot="guild_orange", bands=3, n=16, kind="raw"):
    """A pressure tank with domed ends lying from p0 to p1."""
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    axis = (p1 - p0).normalized()
    dome = [(0.0, 0.0), (radius * 0.10, radius * 0.50), (radius * 0.30, radius * 0.82), (radius * 0.62, radius)]
    profile = dome + [(length - d, r) for d, r in reversed(dome)]
    revolve(p0, axis, profile, slot, n=n, kind=kind)
    for k in range(bands):
        t = (k + 0.5) / bands
        at = p0 + axis * lerp(radius * 0.8, length - radius * 0.8, t)
        w = radius * 0.16
        revolve(at - axis * w / 2, axis, [(0.0, radius + 0.06), (w, radius + 0.06), (w, radius - 0.02), (0.0, radius - 0.02)],
                band_slot if k == bands // 2 else "iron_dark", n=n, kind="raw", loop=True)


def sphere_tank(centre, radius, slot="iron_plate", legs=6, foot_u=None, band_slot="guild_orange", n=20):
    """A spherical gas tank on legs that stand on U = foot_u."""
    c = Vector(centre)
    ball(c, radius, slot, n=n, kind="raw")
    revolve(c - Vector((0, 0, radius * 0.07)), (0, 0, 1), [(0.0, radius * 1.012), (radius * 0.14, radius * 1.012), (radius * 0.14, radius * 0.97), (0.0, radius * 0.97)],
            band_slot, n=n, kind="raw", loop=True)
    cyl(c + Vector((0, 0, radius * 0.97)), c + Vector((0, 0, radius * 1.12)), radius * 0.16, "iron_dark", n=8, kind="raw")
    if foot_u is not None:
        for k in range(legs):
            a = 2 * math.pi * (k + 0.5) / legs
            out = Vector((math.cos(a), math.sin(a), 0.0))
            top = c + out * radius * 0.94 - Vector((0, 0, radius * 0.25))
            foot = Vector((c[0] + out[0] * radius * 1.0, c[1] + out[1] * radius * 1.0, foot_u))
            cyl(top, foot, radius * 0.05, "iron_dark", n=6, kind="raw")
            nxt = 2 * math.pi * (k + 1.5) / legs
            out2 = Vector((math.cos(nxt), math.sin(nxt), 0.0))
            foot2 = Vector((c[0] + out2[0] * radius, c[1] + out2[1] * radius, foot_u))
            bar(top, foot2.lerp(Vector((c[0] + out2[0] * radius * 0.94, c[1] + out2[1] * radius * 0.94, c[2] - radius * 0.25)), 0.55), radius * 0.025, radius * 0.025, "iron_dark", kind="raw")


def plate_face(corners, out, rng, slot="iron_plate", alt=(("iron_dark", 0.16), ("rust", 0.06)), max_size=6.0, min_size=2.5, height=0.08, gap=0.07, kind="raw", **more):
    """Iron plating over a flat four-cornered face (see station_kit.clad)."""
    clad(corners, out, rng, slot=slot, alt=alt, max_size=max_size, min_size=min_size, height=height, gap=gap, kind=kind, **more)


def plated_box(lo, hi, rng, slot="iron_plate", core="iron_dark", sides="+f-f+r-r+u", collide=None, **more):
    """A dark block with iron plates on the named faces: the cheap way to make a big hull."""
    a = [min(lo[i], hi[i]) for i in range(3)]
    b = [max(lo[i], hi[i]) for i in range(3)]
    box(a, b, core, kind="mass")
    if collide:
        cbox(a, b, collide)
    if "+f" in sides:
        plate_face([V(b[0], a[1], a[2]), V(b[0], b[1], a[2]), V(b[0], b[1], b[2]), V(b[0], a[1], b[2])], (1, 0, 0), rng, slot=slot, **more)
    if "-f" in sides:
        plate_face([V(a[0], a[1], a[2]), V(a[0], b[1], a[2]), V(a[0], b[1], b[2]), V(a[0], a[1], b[2])], (-1, 0, 0), rng, slot=slot, **more)
    if "+r" in sides:
        plate_face([V(a[0], b[1], a[2]), V(b[0], b[1], a[2]), V(b[0], b[1], b[2]), V(a[0], b[1], b[2])], (0, 1, 0), rng, slot=slot, **more)
    if "-r" in sides:
        plate_face([V(a[0], a[1], a[2]), V(b[0], a[1], a[2]), V(b[0], a[1], b[2]), V(a[0], a[1], b[2])], (0, -1, 0), rng, slot=slot, **more)
    if "+u" in sides:
        plate_face([V(a[0], a[1], b[2]), V(b[0], a[1], b[2]), V(b[0], b[1], b[2]), V(a[0], b[1], b[2])], (0, 0, 1), rng, slot=slot, **more)
    if "-u" in sides:
        plate_face([V(a[0], a[1], a[2]), V(b[0], a[1], a[2]), V(b[0], b[1], a[2]), V(a[0], b[1], a[2])], (0, 0, -1), rng, slot=slot, **more)


def window_row(a, b, out, u0, u1, count, rng, lit=0.6, frame="iron_dark", proud=0.06):
    """A row of small lit windows on a wall face from point a to b (both (f, r)), looking along `out`."""
    out = Vector((out[0], out[1], 0.0)).normalized()
    for k in range(count):
        t0, t1 = (k + 0.2) / count, (k + 0.8) / count
        p0 = V(lerp(a[0], b[0], t0), lerp(a[1], b[1], t0), 0.0)
        p1 = V(lerp(a[0], b[0], t1), lerp(a[1], b[1], t1), 0.0)
        quad = [p0 + V(0, 0, u0), p1 + V(0, 0, u0), p1 + V(0, 0, u1), p0 + V(0, 0, u1)]
        hexa([p - out * 0.05 for p in quad] + [p + out * proud for p in quad], "window_lit" if rng.random() < lit else "decal_dark", kind="raw")
        grow = [quad[0] + V(0, 0, -0.12), quad[1] + V(0, 0, -0.12), quad[2] + V(0, 0, 0.12), quad[3] + V(0, 0, 0.12)]
        hexa([p - out * 0.05 for p in grow] + [p + out * (proud - 0.03) for p in grow], frame, kind="raw")


# ----------------------------------------------------------------------------------------------
# Edges of decks: kerbs and railings.
# ----------------------------------------------------------------------------------------------

def rail_run(p0, p1, height=1.1, post_gap=2.0, slot="guild_orange", collide=True, mid=True, kick=True, kind="trim"):
    """A heavy pipe railing along a floor from p0 to p1."""
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    if length < 0.05:
        return
    with placed(p0, forward=p1 - p0):
        count = max(1, int(round(length / post_gap)))
        for i in range(count + 1):
            f = length * i / count
            box((f - 0.035, -0.035, 0.0), (f + 0.035, 0.035, height - 0.03), "iron_dark", kind=kind)
            box((f - 0.08, -0.08, 0.0), (f + 0.08, 0.08, 0.03), "iron_dark", kind="raw")
        box((-0.04, -0.05, height - 0.06), (length + 0.04, 0.05, height), slot, kind="trim")
        if mid:
            box((0.0, -0.02, height * 0.5), (length, 0.02, height * 0.5 + 0.045), "iron_dark", kind="raw")
        if kick:
            box((0.0, -0.015, 0.02), (length, 0.015, 0.16), "iron_dark", kind="raw")
        if collide:
            cbox((0.0, -0.05, -0.02), (length, 0.05, height), "railing")


def kerb_rail(p0, p1, kerb=0.30, height=1.10, block=2.0, rail=True, field=None, collide=True, kind="raw"):
    """The edge of a deck from p0 to p1 (floor level): a striped kerb with a railing standing on it.
    The deck is on the left of p0 -> p1's right-hand side, i.e. `field` (a direction) is outward."""
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    with placed(p0, forward=p1 - p0):
        count = max(1, int(round(length / block)))
        for i in range(count):
            a, b = length * i / count, length * (i + 1) / count
            box((a + 0.01, -0.2, -0.03), (b - 0.01, 0.2, kerb), "hazard" if i % 2 == 0 else "decal_dark", kind=kind)
        if collide:
            cbox((0.0, -0.2, -0.02), (length, 0.2, kerb + (height if rail else 0.0)), "railing")
    if rail:
        up = Vector((0, 0, kerb))
        rail_run(p0 + up, p1 + up, height=height, collide=False, kind=kind, post_gap=2.5)
    if field is not None:
        out = Vector((field[0], field[1], 0.0)).normalized() * 0.42
        bar(p0 + out + V(0, 0, -0.2), p1 + out + V(0, 0, -0.2), 0.45, 0.32, "iron_dark", kind="raw")
        bar(p0 + out + V(0, 0, -0.03), p1 + out + V(0, 0, -0.03), 0.26, 0.05, "field_glow", kind="raw")


# ----------------------------------------------------------------------------------------------
# Lamps and signs.
# ----------------------------------------------------------------------------------------------

def pendant(top, drop, radius=0.42, slot="light_sodium", shade="iron_dark"):
    """A works lamp hung on a rod from `top`: a wide enamel shade with the lamp under it."""
    top = Vector(top)
    low = top - Vector((0, 0, drop))
    cyl(low + Vector((0, 0, 0.2)), top, 0.02, "metal_dark", n=5, kind="raw")
    revolve(low, (0, 0, 1), [(0.0, radius), (0.03, radius), (0.16, radius * 0.45), (0.26, radius * 0.2), (0.26, 0.0)], shade, n=12, kind="raw")
    revolve(low - Vector((0, 0, 0.012)), (0, 0, 1), [(0.0, radius * 0.86), (0.014, radius * 0.86), (0.014, 0.0)], slot, n=12, kind="raw")


def bulkhead_lamp(point, facing, slot="light_sodium", width=0.5):
    """A caged lamp on a wall."""
    with on_wall(point, facing):
        box((-width / 2 - 0.04, 0.0, -0.1), (width / 2 + 0.04, 0.06, 0.1), "iron_dark", kind="raw")
        box((-width / 2, 0.05, -0.065), (width / 2, 0.13, 0.065), slot, kind="raw")
        for k in range(4):
            f = lerp(-width / 2, width / 2, (k + 0.5) / 4)
            box((f - 0.012, 0.05, -0.085), (f + 0.012, 0.15, 0.085), "iron_dark", kind="raw")


def strip_lamp(lo, hi, slot="light_sodium", tray="iron_dark"):
    """A long lamp in a tray hung under a ceiling whose underside is hi[2]."""
    box((lo[0] - 0.05, lo[1] - 0.05, hi[2] - 0.10), (hi[0] + 0.05, hi[1] + 0.05, hi[2]), tray, kind="raw")
    box((lo[0], lo[1], hi[2] - 0.125), (hi[0], hi[1], hi[2] - 0.095), slot, kind="raw")


def flood_head(point, aim, size=0.9, slot="light_white"):
    """A flood lamp at `point` throwing light along `aim`."""
    aim = Vector(aim).normalized()
    with placed(point, forward=aim, up=(0, 0, 1) if abs(aim.z) < 0.95 else (1, 0, 0)):
        box((-0.25, -size * 0.6, -size * 0.42), (0.12, size * 0.6, size * 0.42), "iron_dark", kind="raw")
        box((0.12, -size * 0.52, -size * 0.34), (0.16, size * 0.52, size * 0.34), slot, kind="raw")
        for k in range(3):
            u = lerp(-size * 0.4, size * 0.4, (k + 0.5) / 3)
            box((-0.34, -size * 0.5, u - 0.015), (-0.25, size * 0.5, u + 0.015), "iron_dark", kind="raw")


def flood_mast(base, height, aims, half=0.55, slot="light_white", note=None, lumens=500000, radius=80.0, bays=None):
    """A lattice mast with a head of flood lamps, each thrown along one of `aims`."""
    base = Vector(base)
    lattice_mast(base, height, half=half, bays=bays)
    top = base + Vector((0, 0, height))
    box((top[0] - half - 0.5, top[1] - half - 0.5, top[2]), (top[0] + half + 0.5, top[1] + half + 0.5, top[2] + 0.25), "iron_dark", kind="raw")
    mean = Vector((0, 0, 0))
    for aim in aims:
        aim = Vector(aim).normalized()
        flat = Vector((aim[0], aim[1], 0.0))
        flat = flat.normalized() if flat.length > 1e-6 else Vector((1, 0, 0))
        flood_head(top + flat * (half + 0.55) + Vector((0, 0, 0.75)), aim)
        mean += aim
    ball(top + Vector((0, 0, 1.7)), 0.22, "light_red", n=8, kind="raw")
    cyl(top + Vector((0, 0, 0.25)), top + Vector((0, 0, 1.6)), 0.05, "iron_dark", n=5, kind="raw")
    cbox((base[0] - half, base[1] - half, base[2]), (base[0] + half, base[1] + half, top[2] + 0.25), "prop")
    if note:
        mean = mean.normalized() if mean.length > 1e-6 else Vector((0, 0, -1))
        note_light(note, top + mean * 3.0 + Vector((0, 0, 0.6)), (1.0, 0.96, 0.88), lumens, radius)


def board_sign(string, centre, facing, pixel, slot="sign_glow", board="decal_dark", margin=0.25, depth=0.03, thick=0.08, frame=None):
    """Lettering on a dark board on a wall: `centre` is the middle of the lettering's bottom edge on the wall face."""
    half = text_width(string, pixel) / 2 + margin
    with on_wall((centre[0], centre[1], centre[2]), facing):
        box((-half, 0.0, -margin), (half, thick, 7 * pixel + margin), board, kind="raw")
        if frame:
            box((-half - 0.05, 0.0, -margin - 0.05), (half + 0.05, thick * 0.6, 7 * pixel + margin + 0.05), frame, kind="raw")
    out = Vector((facing[0], facing[1], 0.0)).normalized() * thick
    sign(string, (centre[0] + out[0], centre[1] + out[1], centre[2]), facing, pixel, slot, depth=depth)
