"""Meridian's towers: a way of building a tall building from a few rings (tower()), the facade
treatments that give it depth (fins, floor bands, balconies, louvred plant floors, lit windows),
roof and crown dressing, skywalks, and the buildings themselves: the Combine's split tower, the
Exchange, the Spindle, the Slab, the Twins, the Terraces and the Vault.

A tower is a list of stations (height, outline): between two stations the walls are flat, so a
taper is two outlines of different size, a setback is two outlines at one height, and a sloped
roof is a last outline whose points have heights of their own. Everything is in the "raw" bucket
(no bevels): detail here is at the scale a pilot sees flying past, metres not centimetres.
"""

import math
import random

from mathutils import Vector

import meridian_kit as kit
import meridian_plan as plan
from meridian_kit import (TOP, ball, bar, box, cbox, chexa, cloft, cyl, emit, hexa, lerp, note_light, panel, placed, prism, revolve,
                          ring_frame, section, sign, text)

Z = Vector((0.0, 0.0, 1.0))

# How a wall is dressed.  body: the wall plane's surface.  fins: (spacing, width, depth, surface) of the upright
# fins.  bands: (height, how far it stands out, surface) of the band at every floor.  slats: (spacing, height,
# out, surface) for louvres.  lit: the share of windows lit.  bay: window width where there are no fins.
STYLES = {
    "curtain": dict(body="glass_tower", fins=(2.0, 0.12, 0.5, "facade_white"), bands=(0.6, 0.10, "facade_dark"), mega=(5, 1.2, 0.7, "facade_white"), lit=0.10),
    "curtain_wide": dict(body="glass_tower", fins=(3.0, 0.2, 0.7, "facade_white"), bands=(0.7, 0.12, "facade_dark"), mega=(5, 1.2, 0.9, "facade_white"), lit=0.10, mullion=True),
    "ribbon": dict(body="glass_tower", bands=(1.5, 0.35, "facade_white"), lit=0.16, bay=3.0),
    "ribbon_pale": dict(body="glass_tower_pale", bands=(1.3, 0.4, "facade_white"), lit=0.12, bay=3.0),
    "pier": dict(body="glass_tower", fins=(4.0, 1.0, 0.7, "facade_white"), bands=(0.5, 0.2, "facade_grey"), mega=(6, 1.4, 0.9, "facade_white"), lit=0.14, mullion=True),
    "grid": dict(body="glass_tower_pale", fins=(3.0, 0.3, 0.5, "facade_white"), bands=(0.6, 0.5, "facade_white"), lit=0.12, mullion=True),
    "blade": dict(body="glass_tower_pale", fins=(1.5, 0.1, 0.7, "facade_white"), lit=0.0),
    "sheer": dict(body="glass_tower_pale", bands=(0.3, 0.08, "facade_white"), mega=(5, 1.2, 0.3, "facade_white"), lit=0.06, bay=2.5),
    "diagrid": dict(body="glass_tower_pale", bands=(0.3, 0.08, "facade_white"), mega=(5, 1.2, 0.5, "facade_white"), cross=(5, 0.45, 0.5, "facade_white"), lit=0.05, bay=2.5),
    "solid": dict(body="facade_white", fins=(6.0, 0.06, 0.04, "facade_grey"), bands=(0.06, 0.04, "facade_grey"), lit=0.0, slits=0.3),
    "white": dict(body="facade_white", bands=(0.08, 0.05, "facade_grey"), mega=(5, 0.5, 0.12, "facade_grey"), lit=0.0, slits=0.45, bay=2.2),
    "dark": dict(body="facade_dark", fins=(4.0, 0.06, 0.04, "armor_dark"), bands=(0.06, 0.04, "armor_dark"), lit=0.0),
    "louvre": dict(body="facade_dark", slats=(0.5, 0.22, 0.25, "facade_grey"), lit=0.0),
    "balcony": dict(body="glass_tower_pale", fins=(4.0, 0.16, 1.5, "facade_white"), bands=(0.3, 1.5, "facade_white"), rail=True, lit=0.24),
    "lobby": dict(body="glass_tower_pale", fins=(4.0, 0.7, 0.7, "facade_white"), lit=0.0, glow=(0.45, 3.3, 0.75)),
}
LIT = {"cool": ("window_cool", "window_cool", "window_lit"), "warm": ("window_lit", "window_lit", "window_cool")}


def rect(f0, f1, r0, r1, cut=0.0, cuts=None):
    """A rectangle's outline with its corners cut off: eight points. cuts = (sw, se, ne, nw), s being low f and w low r.
    Its faces, in order: south, se cut, east, ne cut, north, nw cut, west, sw cut."""
    c = [max(x, 0.02) for x in (cuts or (cut,) * 4)]
    return [(f0, r0 + c[0]), (f0, r1 - c[1]), (f0 + c[1], r1), (f1 - c[2], r1), (f1, r1 - c[2]), (f1, r0 + c[3]), (f1 - c[3], r0), (f0 + c[0], r0)]


SOUTH, SE, EAST, NE, NORTH, NW, WEST, SW = range(8)


def circle(centre, radius, n=16, phase=None):
    phase = math.pi / n if phase is None else phase
    return [(centre[0] + radius * math.cos(phase + 2 * math.pi * i / n), centre[1] + radius * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)]


def lift(ring, u):
    return [Vector((p[0], p[1], u)) for p in ring]


def shrink(ring, amount):
    """The ring drawn in toward its middle by about `amount` metres."""
    c = sum((Vector(p) for p in ring), Vector((0, 0, 0))) / len(ring)
    out = []
    for p in ring:
        d = Vector(p) - c
        d2 = Vector((d[0], d[1], 0.0))
        k = max(0.0, 1.0 - amount / max(d2.length, 1e-6))
        out.append(Vector((c[0] + d2[0] * k, c[1] + d2[1] * k, p[2])))
    return out


def edge_at(p0, p1, u):
    if abs(p1[2] - p0[2]) < 1e-6:
        return Vector(p0)
    return Vector(p0).lerp(Vector(p1), (u - p0[2]) / (p1[2] - p0[2]))


def facade(a0, b0, a1, b1, style, rng, inside, levels, lit="cool"):
    """Dresses one flat wall: a0-b0 is its foot, a1-b1 its head. `levels` are the heights of the floors."""
    st = STYLES[style] if isinstance(style, str) else style
    a0, b0, a1, b1 = (Vector(p) for p in (a0, b0, a1, b1))
    width = max((b0 - a0).length, (b1 - a1).length)
    if width < 0.9:
        return
    n = (b0 - a0).cross(a1 - a0)
    if n.length < 1e-6:
        n = (b1 - a1).cross(a1 - a0)
    n.normalize()
    if n.dot((a0 + b1) / 2 - inside) < 0.0:
        n = -n
    u_lo, u_hi = max(a0[2], b0[2]), min(a1[2], b1[2])

    def pt(s, u):
        return edge_at(a0, a1, u).lerp(edge_at(b0, b1, u), s)

    fins = st.get("fins")
    nb = max(1, int(round(width / (fins[0] if fins else st.get("bay", 3.0)))))
    fw = fins[1] if fins else 0.1
    if fins:
        _, fw, fd, fslot = fins
        for j in range(1, nb):
            s = j / nb
            bar(a0.lerp(b0, s) + n * (fd / 2 - 0.05), a1.lerp(b1, s) + n * (fd / 2 - 0.05), fw, fd, fslot, kind="raw", up=n)
    if st.get("mullion"):                                    # a slim glazing bar in the middle of each bay
        for j in range(nb):
            s = (j + 0.5) / nb
            bar(a0.lerp(b0, s) + n * 0.06, a1.lerp(b1, s) + n * 0.06, 0.07, 0.16, "facade_grey", kind="raw", up=n)
    inner = [u for u in levels if u_lo + 0.4 < u < u_hi - 0.4]
    bands = st.get("bands")
    bh = bands[0] if bands else 0.3
    if bands:
        _, bo, bslot = bands
        for u in inner:
            A, B = pt(0, u), pt(1, u)
            along = (B - A).normalized()
            bar(A - along * bo * 0.4 + n * (bo / 2 - 0.04), B + along * bo * 0.4 + n * (bo / 2 - 0.04), bh, bo + 0.08, bslot, kind="raw", up=n)
            if st.get("rail"):
                bar(pt(0, u + 0.7) + n * (bo - 0.06), pt(1, u + 0.7) + n * (bo - 0.06), 1.05, 0.03, "glass", kind="raw", up=n)
                bar(pt(0, u + 1.25) + n * (bo - 0.06), pt(1, u + 1.25) + n * (bo - 0.06), 0.06, 0.07, "metal_bare", kind="raw", up=n)
    mega = st.get("mega")
    if mega:
        every, mh, mo, mslot = mega
        for k, u in enumerate(levels):
            if k % every == every - 1 and u_lo + 0.4 < u < u_hi - 0.4:
                A, B = pt(0, u), pt(1, u)
                along = (B - A).normalized()
                bar(A - along * mo * 0.4 + n * (mo / 2 - 0.04), B + along * mo * 0.4 + n * (mo / 2 - 0.04), mh, mo + 0.08, mslot, kind="raw", up=n)
    glow = st.get("glow")
    if glow and u_hi - u_lo > glow[1] + 0.5:                 # a lit ground floor between the piers: glass down to a low sill, a transom over it
        g0, g1, share = glow
        m = (fw / 2 + 0.06) / width
        for j in range(nb):
            s0, s1 = j / nb + m, (j + 1) / nb - m
            if rng.random() < share:
                panel([pt(s0, u_lo + g0), pt(s1, u_lo + g0), pt(s1, u_lo + g1), pt(s0, u_lo + g1)], n, rng.choice(LIT[lit]), proud=0.04)
                sm = (s0 + s1) / 2
                bar(pt(sm, u_lo + g0) + n * 0.07, pt(sm, u_lo + g1) + n * 0.07, 0.06, 0.08, "facade_dark", kind="raw", up=n)
            bar(pt(s0, u_lo + g0 / 2) + n * 0.1, pt(s1, u_lo + g0 / 2) + n * 0.1, g0, 0.2, "facade_grey", kind="raw", up=n)
        bar(pt(0, u_lo + g1 + 0.15) + n * 0.12, pt(1, u_lo + g1 + 0.15) + n * 0.12, 0.3, 0.3, "facade_dark", kind="raw", up=n)
    cross = st.get("cross")
    if cross:                                                # a diagonal brace across each megaframe storey
        every, cw, co, cslot = cross
        marks = [u_lo] + [u for k, u in enumerate(levels) if k % every == every - 1 and u_lo + 2.0 < u < u_hi - 2.0] + [u_hi]
        for k, (ua, ub) in enumerate(zip(marks, marks[1:])):
            if ub - ua < 6.0:
                continue
            s0, s1 = (0.0, 1.0) if k % 2 == 0 else (1.0, 0.0)
            bar(pt(s0, ua) + n * (co / 2 - 0.04), pt(s1, ub) + n * (co / 2 - 0.04), cw, co, cslot, kind="raw", up=n)
            bar(pt(s1, ua) + n * (co / 2 - 0.04), pt(s0, ub) + n * (co / 2 - 0.04), cw, co, cslot, kind="raw", up=n)
    slats = st.get("slats")
    if slats:
        pitch, sh, so, sslot = slats
        count = max(1, int((u_hi - u_lo) / pitch))
        for k in range(count):
            u = u_lo + (k + 0.5) * (u_hi - u_lo) / count
            bar(pt(0, u) + n * (so / 2 - 0.03), pt(1, u) + n * (so / 2 - 0.03), sh, so, sslot, kind="raw", up=n)
    share = st.get("lit", 0.0)
    slits = st.get("slits", 0.0)
    if (share > 0.0 or slits > 0.0) and u_hi - u_lo > 3.0:
        floors = list(zip([u_lo] + inner, inner + [u_hi]))
        m = (fw / 2 + 0.07) / width
        for ua, ub in floors:
            if ub - ua < 2.6:
                continue
            lo, hi = ua + bh / 2 + 0.12, ub - bh / 2 - 0.12
            if slits > 0.0:
                for j in range(nb):
                    if rng.random() < slits:
                        s = (j + rng.uniform(0.25, 0.75)) / nb
                        w = 0.35 / width
                        panel([pt(s - w, lo + 0.5), pt(s + w, lo + 0.5), pt(s + w, hi - 0.3), pt(s - w, hi - 0.3)], n,
                              rng.choice(("glass_tower", "glass_tower", "glass_tower", LIT[lit][0])), proud=0.03)
                continue
            density = share * rng.choice((0.15, 0.5, 1.0, 1.0, 1.7, 2.8))
            on = False
            sub = max(1, int(round(width / nb / 1.6)))        # panes about 1.6 m wide between the fins
            lo, hi = lo + 0.5, hi - 0.15
            for j in range(nb):
                for k in range(sub):
                    on = rng.random() < (0.6 if on else density / sub * 1.6)
                    if on:
                        s0, s1 = j / nb + m, (j + 1) / nb - m
                        s0, s1 = lerp(s0, s1, k / sub) + 0.04 / width, lerp(s0, s1, (k + 1) / sub) - 0.04 / width
                        panel([pt(s0, lo), pt(s1, lo), pt(s1, hi), pt(s0, hi)], n, rng.choice(LIT[lit]), proud=0.05)


def tower(stations, style, rng, base_u=0.0, storey=plan.STOREY, lit="cool", roof="facade_grey", collide=True, name="tower", corner=(0.7, "facade_white"),
          body=True, mute=()):
    """Builds a tower from stations [(u, outline)] (or (None, [points with heights]) for a sloped ring).
    `style` is a style name, or {face number: name, "*": name}, or a function (segment, face) -> name.
    With body=False the solid itself is left to the caller (who has a hole to cut in it); the faces numbered in `mute`
    are not dressed, though they still take their random numbers so the rest comes out as it always has.
    Returns the rings as built."""
    rings = [lift(ring, u) if u is not None else [Vector(p) for p in ring] for u, ring in stations]
    n = len(rings[0])
    top_u = max(p[2] for ring in rings for p in ring)
    levels = [base_u + storey * k for k in range(1, int((top_u - base_u) / storey) + 1)]

    def style_of(segment, face):
        if callable(style):
            return style(segment, face)
        if isinstance(style, dict):
            return style.get(face, style["*"])
        return style

    for s in range(len(rings) - 1):
        lo, hi = rings[s], rings[s + 1]
        if max(abs(h[2] - l[2]) for l, h in zip(lo, hi)) < 0.05:
            continue                                    # a setback: the roof of the part below shows as the ledge
        inside = sum(lo + hi, Vector((0, 0, 0))) / (2 * n)
        names = [style_of(s, i) for i in range(n)]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
        if body:
            emit("raw", lo + hi, faces, [(STYLES[x] if isinstance(x, str) else x)["body"] for x in names] + [roof, roof])
        for i in range(n):
            if i in mute:
                with kit.muted():
                    facade(lo[i], lo[(i + 1) % n], hi[i], hi[(i + 1) % n], names[i], rng, inside, levels, lit=lit)
            else:
                facade(lo[i], lo[(i + 1) % n], hi[i], hi[(i + 1) % n], names[i], rng, inside, levels, lit=lit)
            if corner and (lo[i] - lo[i - 1]).length > 0.5 and (lo[i] - lo[(i + 1) % n]).length > 0.5:
                out = Vector((lo[i][0] - inside[0], lo[i][1] - inside[1], 0.0)).normalized()
                bar(lo[i], hi[i], corner[0], corner[0], corner[1], kind="raw", up=out)
        if collide:                                         # (round towers collide as eight-sided ones)
            step = 2 if n > 8 else 1
            cloft([lo[::step], hi[::step]], tag="tower")
    return rings


# ----------------------------------------------------------------------------------------------
# Roofs, crowns and the things that stand on them.
# ----------------------------------------------------------------------------------------------

def parapet(ring, height=1.1, thick=0.4, slot="facade_white"):
    ring_frame(ring, shrink(ring, thick), (0, 0, height), slot, kind="raw")


def edge_strip(ring, slot="strip_cyan", size=0.35, drop=0.0, out=0.12):
    """A glowing line along every edge of a ring (a crown's lit rim)."""
    c = sum(ring, Vector((0, 0, 0))) / len(ring)
    for i in range(len(ring)):
        a, b = Vector(ring[i]), Vector(ring[(i + 1) % len(ring)])
        if (b - a).length < 0.5:
            continue
        mid = (a + b) / 2
        n = Vector((mid[0] - c[0], mid[1] - c[1], 0.0)).normalized()
        bar(a + n * out - Z * drop, b + n * out - Z * drop, size, size, slot, kind="raw", up=Z)


def comb(ring, height, pitch=2.0, slot="facade_white", depth=0.5, glow=(0.5,)):
    """A crown of fins standing above a roof's edge, with glowing rails threaded through them."""
    c = sum(ring, Vector((0, 0, 0))) / len(ring)
    for i in range(len(ring)):
        a, b = Vector(ring[i]), Vector(ring[(i + 1) % len(ring)])
        length = (b - a).length
        if length < 1.0:
            continue
        mid = (a + b) / 2
        n = Vector((mid[0] - c[0], mid[1] - c[1], 0.0)).normalized()
        count = max(1, int(round(length / pitch)))
        for j in range(count + 1):
            p = a.lerp(b, j / count)
            bar(p - Z * 0.3 + n * 0.1, p + Z * height + n * 0.1, 0.1, depth, slot, kind="raw", up=n)
        for g in glow:
            bar(a + Z * (height * g) + n * 0.1, b + Z * (height * g) + n * 0.1, 0.25, 0.25, "strip_cyan", kind="raw", up=Z)


def mast(p, height, rng, beacon=True, dishes=2):
    """An antenna mast: a tapering pole with cross-arms, whips, dishes and a red light."""
    p = Vector(p)
    cyl(p, p + Z * height * 0.55, 0.28, "facade_grey", n=6, kind="raw", radius1=0.16)
    cyl(p + Z * height * 0.55, p + Z * height, 0.12, "metal_bare", n=5, kind="raw", radius1=0.04)
    for k in range(3):
        u = height * (0.3 + 0.2 * k)
        a = rng.uniform(0, math.pi)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        bar(p + Z * u - d * 1.2, p + Z * u + d * 1.2, 0.08, 0.08, "metal_dark", kind="raw")
        for e in (-1.2, 1.2):
            cyl(p + Z * u + d * e, p + Z * (u + 1.6) + d * e, 0.03, "metal_bare", n=4, kind="raw")
    for k in range(dishes):
        a = rng.uniform(0, 2 * math.pi)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        q = p + Z * (height * (0.18 + 0.12 * k)) + d * 0.5
        revolve(q, d + Z * 0.25, [(0.0, 0.12), (0.12, 0.55), (0.17, 0.55), (0.04, 0.0)], "facade_white", n=10, kind="raw")
    if beacon:
        ball(p + Z * (height + 0.15), 0.22, "light_red", n=8, kind="raw")


def roof_plant(f0, f1, r0, r1, u, rng, count=5, slot="facade_grey"):
    """Plant on a flat roof: cooling units, ducts, a tank or two."""
    for _ in range(count):
        w, d, h = rng.uniform(2.0, 4.5), rng.uniform(1.6, 3.2), rng.uniform(1.2, 2.6)
        f, r = rng.uniform(f0, max(f0, f1 - w)), rng.uniform(r0, max(r0, r1 - d))
        box((f, r, u), (f + w, r + d, u + h), slot, kind="raw")
        box((f + 0.2, r + 0.2, u + h), (f + w - 0.2, r + d - 0.2, u + h + 0.12), "facade_dark", kind="raw")
        if rng.random() < 0.6:
            cyl((f + w / 2, r + d / 2, u + h), (f + w / 2, r + d / 2, u + h + 0.5), min(w, d) * 0.3, "metal_dark", n=8, kind="raw")


def planter_run(a, b, rng, width=1.2, height=0.6, trees=True, slot="facade_white"):
    """A planter along a ledge from a to b (points with heights), with a hedge and small trees."""
    a, b = Vector(a), Vector(b)
    length = (b - a).length
    if length < 2.0:
        return
    along = (b - a) / length
    bar(a + Z * height / 2, b + Z * height / 2, width, height, slot, kind="raw")
    bar(a + along * 0.2 + Z * (height + 0.25), b - along * 0.2 + Z * (height + 0.25), width - 0.3, 0.6, "plant_dark", kind="raw")
    if trees:
        count = int(length / 5.0)
        for i in range(count):
            p = a.lerp(b, (i + 0.5) / count) + Z * height
            cyl(p, p + Z * 1.6, 0.1, "wood_dark", n=5, kind="raw")
            ball(p + Z * (2.2 + rng.uniform(0, 0.5)), rng.uniform(1.0, 1.5), rng.choice(("plant_green", "plant_green", "plant_dark")), n=10, kind="smooth", squash=0.85)


def skybridge(p0, p1, width=4.0, height=3.8, rng=None, collide=True, glass="glass_tower_pale"):
    """A glazed skywalk between two buildings: p0 and p1 are the middle of its floor at each end."""
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    with placed(p0, forward=(p1 - p0)):
        h = width / 2
        box((0, -h, -0.5), (length, h, 0.0), "facade_white", kind="raw")
        box((0, -h + 0.15, 0.0), (length, h - 0.15, height), glass, kind="raw")
        box((0, -h - 0.15, height), (length, h + 0.15, height + 0.4), "facade_white", kind="raw")
        box((0, -0.4, -0.72), (length, 0.4, -0.5), "strip_cyan", kind="raw")
        bays = max(2, int(round(length / 4.0)))
        for i in range(bays + 1):
            x = length * i / bays
            for side in (-1, 1):
                box((x - 0.1, side * h - 0.12, -0.5), (x + 0.1, side * h + 0.12, height), "facade_white", kind="raw")
        for i in range(bays):
            x0, x1 = length * i / bays, length * (i + 1) / bays
            for side in (-1, 1):
                a, b = (x0, side * (h + 0.02), 0.1), (x1, side * (h + 0.02), height - 0.1)
                bar(a if i % 2 == 0 else (x0, side * (h + 0.02), height - 0.1), b if i % 2 == 0 else (x1, side * (h + 0.02), 0.1), 0.1, 0.14, "facade_grey", kind="raw", up=(0, side, 0))
            if rng is not None and rng.random() < 0.5:
                for side in (-1, 1):
                    box((x0 + 0.4, side * (h - 0.13), 0.9), (x1 - 0.4, side * (h - 0.11) + side * 0.02, 2.6), "window_cool", kind="raw")
        if collide:
            cbox((0, -h, -0.5), (length, h, height + 0.4), tag="bridge")


def entrance(point, facing, width=6.0, height=3.4, depth=3.0, name=None, glow="window_lit", rng=None, lamp=True):
    """A street door on a tower's foot: a canopy, a lit glass front with door leaves at a person's scale, a sign.
    `point` is on the wall at the ground, in the middle; `facing` looks out from the wall."""
    with kit.on_wall(point, facing):
        h = width / 2
        box((-h, -0.3, 0.0), (h, 0.25, height), "facade_dark", kind="raw")
        box((-h + 0.25, 0.25, 0.1), (h - 0.25, 0.3, height - 0.3), glow, kind="raw")
        leaves = max(2, int(width / 1.1))
        for i in range(leaves + 1):
            x = lerp(-h + 0.25, h - 0.25, i / leaves)
            box((x - 0.05, 0.28, 0.0), (x + 0.05, 0.4, 2.5), "brass", kind="raw")
        box((-h + 0.2, 0.28, 2.45), (h - 0.2, 0.42, 2.6), "brass", kind="raw")
        for i in range(leaves):
            x = lerp(-h + 0.25, h - 0.25, (i + 0.5) / leaves)
            box((x - 0.42, 0.33, 0.05), (x + 0.42, 0.36, 2.45), "glass", kind="raw")
            box((x + 0.3, 0.36, 0.95), (x + 0.34, 0.42, 1.35), "metal_bare", kind="raw")
        box((-h - 0.6, 0.0, height), (h + 0.6, depth, height + 0.3), "facade_white", kind="raw")
        box((-h - 0.5, 0.1, height - 0.06), (h + 0.5, depth - 0.1, height), "strip_cyan", kind="raw")
        for side in (-1, 1):
            box((side * (h + 0.35) - 0.12, depth - 0.45, 0.0), (side * (h + 0.35) + 0.12, depth - 0.2, height), "facade_white", kind="raw")
        if name:
            pixel = min(0.11, (width - 0.6) / kit.text_width(name, 1.0))
            text(name, (0.0, depth + 0.02, height + 0.05), (1, 0, 0), (0, 0, 1), pixel, "strip_cyan", depth=0.03, sink=0.05)
        if lamp:
            note_light("tower_door_lamp", (0.0, depth * 0.6, height - 0.4), colour=(1.0, 0.9, 0.75), lumens=9000, radius=12.0)
    return None


def apron(name, f0, f1, r0, r1, slot="paving_light", pitch=3.0):
    kit.pave(name, f0, f1, r0, r1, slot=slot, pitch=pitch)


# ----------------------------------------------------------------------------------------------
# The Combine's tower: two shards on a podium, split by a slot that skywalks cross.
# ----------------------------------------------------------------------------------------------

def sloped(ring2, r_low, r_high, u_low, u_high):
    """A ring whose points rise from u_low at r = r_low to u_high at r = r_high."""
    return [Vector((p[0], p[1], lerp(u_low, u_high, min(1.0, max(0.0, (p[1] - r_low) / (r_high - r_low)))))) for p in ring2]


def build_hq(rng):
    hq = plan.HQ
    (f0, f1), (r0, r1), ph = hq["podium_f"], hq["podium_r"], hq["podium_h"]
    lob = plan.LOBBY
    (af0, af1), (ar0, ar1), ah = lob["f"], lob["r"], lob["h"]
    with section("hq_podium"):
        # The apron, laid round the lobby's own floor (meridian_lobby.py) so the two do not lie in one another.
        kit.pave("hq_apron", f0 - 12.0, af0 - 0.2, r0 - 8.0, r1 + 8.0, chamfer="sew", pitch=4.0)
        kit.pave("hq_apron_west", af0 - 0.2, f1 + 6.0, r0 - 8.0, ar0 - 0.2, chamfer="nw", pitch=4.0, phase=(0.2, 0.0))
        kit.pave("hq_apron_east", af0 - 0.2, f1 + 6.0, ar1 + 0.2, r1 + 8.0, chamfer="ne", pitch=4.0, phase=(0.2, 1.8))
        kit.pave("hq_apron_north", af1, f1 + 6.0, ar0 - 0.2, ar1 + 0.2, chamfer="n", pitch=4.0, phase=(0.0, 2.2))
        # The lobby's floor of polished stone fills the hole (it must be laid here, before the groves are planted: they keep
        # clear of every slab there is, and would otherwise find open ground where the lobby is and all come out differently).
        kit.pave("combine_lobby_floor", af0 - 0.2, af1, ar0 - 0.2, ar1 + 0.2, chamfer="", slot="floor_polished", joint="floor_inlay", pitch=2.8, phase=(0.2, 0.2),
                 joint_width=0.03)
        ring = rect(f0, f1, r0, r1, cut=4.0)
        # The podium is dressed as it always was, but for its south face, and its body is built here in four blocks
        # round the atrium: west and east of it, behind it and over it.
        tower([(TOP, ring), (ph, ring)], {"*": "pier", SE: "sheer", SW: "sheer", NE: "sheer", NW: "sheer"}, rng, lit="warm", roof="paving_light",
              body=False, collide=False, mute=(SOUTH,))
        dark, pale, lined, roof = "glass_tower", "glass_tower_pale", "interior_panel", "paving_light"
        for way, wall_r in ((-1, ar0), (1, ar1)):                 # (f, r) outlines, the atrium's wall first
            outline = [(f0, wall_r), (f1, wall_r), (f1, way * (r1 - 4.0)), (f1 - 4.0, way * r1), (f0 + 4.0, way * r1), (f0, way * (r1 - 4.0))]
            points = [(p[0], p[1], TOP) for p in outline] + [(p[0], p[1], ph) for p in outline]
            faces = [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [list(range(6)), list(range(11, 5, -1))]
            emit("raw", points, faces, [lined, dark, pale, dark, pale, dark, roof, roof])
            kit.cprism([(p[0], p[1], 0.0) for p in outline], (0, 0, ph), tag="tower")
        box((af1, ar0, TOP), (f1, ar1, ph), dark, kind="raw", faces={"-f": lined, "+u": roof, "-u": roof})
        cbox((af1, ar0, 0.0), (f1, ar1, ph), tag="tower")
        box((f0, ar0, ah), (af1, ar1, ph), dark, kind="raw", faces={"-u": lined, "+u": roof})
        cbox((f0, ar0, ah), (af1, ar1, ph), tag="tower")
        south = random.Random(4101)            # the south face's own dice: either side of the lobby, and over its roof
        inside = Vector(((f0 + f1) / 2, 0.0, ph / 2))
        levels = [plan.STOREY * k for k in range(1, int(ph / plan.STOREY) + 1)]
        for ra, rb in ((r0 + 4.0, ar0), (ar1, r1 - 4.0)):
            facade((f0, ra, TOP), (f0, rb, TOP), (f0, ra, ph), (f0, rb, ph), "pier", south, inside, levels, lit="warm")
        facade((f0, ar0, 12.3), (f0, ar1, 12.3), (f0, ar0, ph), (f0, ar1, ph), "pier", south, inside, levels, lit="warm")
        for r in (ar0, ar1):                                 # a pier where the pavilion's glass meets the podium
            box((f0 - 0.65, r - 0.5, 0.0), (f0 + 0.05, r + 0.5, ph), "facade_white", kind="raw")
            cbox((f0 - 0.65, r - 0.5, 0.0), (f0 + 0.05, r + 0.5, ph), tag="tower")
        top = lift(ring, ph)
        parapet(top, height=1.2, thick=0.5)
        edge_strip(lift(ring, ph - 0.6), size=0.3, out=0.3)
        lf0, lr = af0, ar1
        # The floating roof over the lobby and the forecourt, on two rows of slender columns.
        cf0 = lf0 - 3.4
        box((cf0, -lr - 4.0, 11.6), (f0 + 0.5, lr + 4.0, 12.3), "facade_white", kind="hard")
        box((cf0 + 0.3, -lr - 3.7, 11.5), (lf0 - 0.6, lr + 3.7, 11.6), "interior_panel", kind="raw")
        for i in range(6):
            r = lerp(-lr - 2.5, lr + 2.5, i / 5)
            box((cf0 + 0.5, r - 0.12, 11.44), (lf0 - 0.7, r + 0.12, 11.5), "light_white", kind="raw")
        box((cf0 - 0.05, -lr - 4.05, 11.7), (cf0 + 0.02, lr + 4.05, 11.95), "strip_cyan", kind="raw")
        for r in (-lr - 2.5, -lr / 3, lr / 3, lr + 2.5):
            cyl((cf0 + 1.2, r, TOP), (cf0 + 1.2, r, 11.6), 0.26, "facade_white", n=10, kind="round")
            cyl((cf0 + 1.2, r, TOP), (cf0 + 1.2, r, 0.5), 0.36, "brass", n=10, kind="round")
            cbox((cf0 + 0.95, r - 0.25, 0.0), (cf0 + 1.45, r + 0.25, 11.6), tag="post")
        note_light("hq_canopy", (cf0 + 1.8, 0.0, 10.8), colour=(1.0, 0.95, 0.88), lumens=50000, radius=24.0)
        kit.sign("COMBINE", (lf0 - 0.55, 0.0, 12.9), (-1, 0, 0), 0.42, "strip_cyan", depth=0.25, sink=0.05)
        box((lf0 - 0.6, -10.5, 12.5), (lf0 - 0.3, 10.5, 16.6), "facade_dark", kind="raw")
        # Podium roof: a garden round the feet of the shards.
        for a, b in (((f0 + 2.0, r0 + 6.0, ph), (f0 + 2.0, -5.0, ph)), ((f0 + 2.0, 5.0, ph), (f0 + 2.0, r1 - 6.0, ph)),
                     ((f1 - 2.0, r0 + 6.0, ph), (f1 - 2.0, r1 - 6.0, ph))):
            planter_run(a, b, rng, width=1.6)
        entrance((f1, -16.0, TOP), (1, 0, 0), width=5.0, name="STAFF", rng=rng, lamp=False)
        entrance(((f0 + f1) / 2, r1, TOP), (0, 1, 0), width=6.0, name="COMBINE EAST", rng=rng, lamp=False)
        entrance(((f0 + f1) / 2, r0, TOP), (0, -1, 0), width=6.0, name="COMBINE WEST", rng=rng, lamp=False)

    with section("hq_shards"):
        # Shard A, the taller, on the west; its inner face (east, on the slot) is solid and carries a line of light.
        def style_a(segment, face):
            if face == EAST:
                return "dark"
            if segment in (1, 4):
                return "louvre"
            if segment >= 6:
                return "blade"
            return {SOUTH: "curtain", NORTH: "curtain", WEST: "curtain_wide"}.get(face, "diagrid")

        ca = (6.0, 0.0, 0.0, 6.0)
        top_a = sloped(rect(f0 + 16.5, f1 - 16.5, -13.5, -3.0, cuts=(3.0, 0, 0, 3.0)), -13.5, -3.0, 186.0, 206.0)
        rings_a = tower([(ph, rect(f0 + 4, f1 - 4, -28.0, -3.0, cuts=ca)), (80.0, rect(f0 + 6, f1 - 6, -25.0, -3.0, cuts=ca)), (84.0, rect(f0 + 6, f1 - 6, -25.0, -3.0, cuts=ca)),
                         (84.0, rect(f0 + 9, f1 - 9, -24.0, -3.0, cuts=ca)), (144.0, rect(f0 + 11, f1 - 11, -19.5, -3.0, cuts=(5.0, 0, 0, 5.0))),
                         (148.0, rect(f0 + 11, f1 - 11, -19.5, -3.0, cuts=(5.0, 0, 0, 5.0))), (148.0, rect(f0 + 14, f1 - 14, -18.5, -3.0, cuts=(4.0, 0, 0, 4.0))),
                         (182.0, rect(f0 + 15.5, f1 - 15.5, -15.0, -3.0, cuts=(3.5, 0, 0, 3.5))), (None, top_a)], style_a, rng, base_u=ph, roof="glass_tower_pale")
        cb = (0.0, 6.0, 6.0, 0.0)

        def style_b(segment, face):
            if face == WEST:
                return "dark"
            if segment in (1, 4):
                return "louvre"
            if segment >= 6:
                return "blade"
            return {SOUTH: "curtain", NORTH: "curtain", EAST: "curtain_wide"}.get(face, "diagrid")

        top_b = sloped(rect(f0 + 17.5, f1 - 13.5, 3.0, 13.0, cuts=(0, 3.0, 3.0, 0)), 13.0, 3.0, 158.0, 174.0)
        rings_b = tower([(ph, rect(f0 + 8, f1 - 2, 3.0, 26.0, cuts=cb)), (68.0, rect(f0 + 9.5, f1 - 3.5, 3.0, 23.5, cuts=cb)), (72.0, rect(f0 + 9.5, f1 - 3.5, 3.0, 23.5, cuts=cb)),
                         (72.0, rect(f0 + 12, f1 - 6, 3.0, 22.5, cuts=cb)), (124.0, rect(f0 + 13.5, f1 - 8.5, 3.0, 19.0, cuts=(0, 5.0, 5.0, 0))),
                         (128.0, rect(f0 + 13.5, f1 - 8.5, 3.0, 19.0, cuts=(0, 5.0, 5.0, 0))), (128.0, rect(f0 + 16, f1 - 11, 3.0, 18.0, cuts=(0, 4.0, 4.0, 0))),
                         (154.0, rect(f0 + 17, f1 - 13, 3.0, 15.0, cuts=(0, 3.5, 3.5, 0))), (None, top_b)], style_b, rng, base_u=ph, roof="glass_tower_pale")
        # The roofs: glass under white ribs running up the slope, and a blade standing on the high edge.
        for r_low, r_high, u_low, u_high, fa, fb in ((-13.5, -3.0, 186.0, 206.0, f0 + 19.5, f1 - 19.5), (13.0, 3.0, 158.0, 174.0, f0 + 17.5, f1 - 16.5)):
            way = 1 if r_high > r_low else -1
            for k in range(8):
                f = lerp(fa, fb, k / 7)
                bar((f, r_low + way * 0.4, u_low + 0.5), (f, r_high - way * 0.3, u_high + 0.3), 0.22, 0.5, "facade_white", kind="raw", up=Z)
            mid = (fa + fb) / 2
            bar((mid, r_low + way * 0.4, u_low + 0.75), (mid, r_high - way * 0.3, u_high + 0.55), 0.7, 0.2, "strip_cyan", kind="raw", up=Z)
            hexa([(mid - 5.0, r_high - way * 0.6, u_high - 6.0), (mid + 5.0, r_high - way * 0.6, u_high - 6.0), (mid + 5.0, r_high, u_high - 6.0), (mid - 5.0, r_high, u_high - 6.0),
                  (mid - 1.2, r_high - way * 0.35, u_high + 9.0), (mid + 1.2, r_high - way * 0.35, u_high + 9.0), (mid + 1.2, r_high, u_high + 9.0), (mid - 1.2, r_high, u_high + 9.0)], "facade_white", kind="raw")
            bar((mid, r_high + way * 0.02, u_high - 5.0), (mid, r_high + way * 0.02, u_high + 8.5), 0.5, 0.12, "strip_cyan", kind="raw", up=(0, way, 0))
        # Lines of light up the slot faces and round the roofs: the crown.
        for rings, r_in, f_lo, f_hi, u_top in ((rings_a, -3.0, f0 + 17, f1 - 17, 205.0), (rings_b, 3.0, f0 + 18, f1 - 14, 173.0)):
            side = 1 if r_in < 0 else -1
            for f in (f_lo + 2.0, (f_lo + f_hi) / 2, f_hi - 2.0):
                box((f - 0.35, r_in - 0.02 * side, ph + 2.0), (f + 0.35, r_in + 0.22 * side, u_top - 2.0), "strip_cyan", kind="raw")
            edge_strip(rings[-1], size=0.5, out=0.2)
            edge_strip(rings[-2], size=0.35, out=0.25)
            # The glowing head of the slot face.
            box((f_lo, r_in - 0.02 * side, u_top - 16.0), (f_hi, r_in + 0.3 * side, u_top - 1.0), "strip_cyan", kind="raw")
            for k in range(1, 8):
                f = lerp(f_lo, f_hi, k / 8)
                box((f - 0.12, r_in, u_top - 16.5), (f + 0.12, r_in + 0.6 * side, u_top - 0.5), "facade_white", kind="raw")
        # Setback gardens.
        for rings, lower, upper in ((rings_a, 2, 3), (rings_a, 5, 6), (rings_b, 2, 3), (rings_b, 5, 6)):
            lo_ring, up_ring = rings[lower], rings[upper]
            edge = shrink(lo_ring, 0.9)
            for i in (SOUTH, NORTH, WEST if rings is rings_a else EAST):
                a, b = edge[i], edge[(i + 1) % 8]
                planter_run(a.lerp(b, 0.08), a.lerp(b, 0.92), rng, width=1.1, height=0.7, trees=(i != SOUTH and i != NORTH))
            ring_frame(lo_ring, shrink(lo_ring, 0.12), (0, 0, 1.15), "glass", kind="raw")
        mast(rings_a[-1][2] + Vector((0.5, -1.0, 0.0)), 11.0, rng, dishes=3)
        mast(rings_a[-1][3] + Vector((-0.5, -1.0, 0.0)), 8.0, rng, dishes=1)
        mast(rings_b[-1][0] + Vector((0.0, 1.0, 0.0)), 8.0, rng, dishes=2)
        # Skywalks across the slot, staggered.
        for f, u in ((f0 + 18.0, 44.0), (f0 + 28.0, 100.0), (f0 + 22.0, 140.0)):
            skybridge((f, -3.2, u), (f, 3.2, u), width=5.0, rng=rng, collide=False)
        cbox((f0 + 15.0, -3.2, 43.0), (f0 + 31.0, 3.2, 145.0), tag="tower")
        # The sky lounge: a glass box cantilevered south from shard A, on raking struts.
        u0, u1 = 116.0, 128.0
        face_f = lerp(f0 + 9, f0 + 11, (u0 - 84.0) / 60.0)
        lf0, lf1, lra, lrb = face_f - 15.0, face_f + 1.0, -21.5, -5.5
        box((lf0, lra, u0), (lf1, lrb, u0 + 0.8), "facade_white", kind="raw")
        box((lf0 + 0.3, lra + 0.3, u0 + 0.8), (lf1, lrb - 0.3, u1 - 0.8), "glass_tower_pale", kind="raw")
        box((lf0, lra, u1 - 0.8), (lf1, lrb, u1), "facade_white", kind="raw")
        box((lf0 + 0.2, lra + 0.2, u0 + 5.9), (lf1, lrb - 0.2, u0 + 6.3), "facade_white", kind="raw")
        box((lf0 - 0.06, lra + 0.5, u0 + 0.2), (lf0 + 0.02, lrb - 0.5, u0 + 0.55), "strip_cyan", kind="raw")
        for k in range(9):
            r = lerp(lra, lrb, k / 8)
            box((lf0 - 0.25, r - 0.09, u0), (lf0 + 0.3, r + 0.09, u1), "facade_white", kind="raw")
        for k in range(1, 8):
            f = lerp(lf0, lf1, k / 8)
            for r in (lra, lrb):
                box((f - 0.09, r - 0.25 if r == lra else r - 0.3, u0), (f + 0.09, r + 0.3 if r == lra else r + 0.25, u1), "facade_white", kind="raw")
            if k % 2 == 1:
                box((f - 0.8, lra + 0.26, u0 + 1.4), (f + 0.8, lra + 0.31, u0 + 5.5), "window_lit", kind="raw")
        for r in (lra + 1.0, lrb - 1.0):
            bar((face_f + 0.3, r, u0 - 16.0), (lf0 + 2.0, r, u0 + 0.2), 0.5, 0.7, "facade_white", kind="raw")
            bar((face_f + 0.3, r, u0 - 6.0), (lf0 + 8.0, r, u0 + 0.2), 0.3, 0.4, "facade_grey", kind="raw")
        ring_frame([(lf0 + 0.6, lra + 0.6, u0 - 0.12), (lf1 - 0.6, lra + 0.6, u0 - 0.12), (lf1 - 0.6, lrb - 0.6, u0 - 0.12), (lf0 + 0.6, lrb - 0.6, u0 - 0.12)],
                   [(lf0 + 1.1, lra + 1.1, u0 - 0.12), (lf1 - 1.1, lra + 1.1, u0 - 0.12), (lf1 - 1.1, lrb - 1.1, u0 - 0.12), (lf0 + 1.1, lrb - 1.1, u0 - 0.12)], (0, 0, 0.12), "strip_cyan", kind="raw")
        for k in range(1, 5):
            box((lerp(lf0, lf1, k / 5) - 0.15, lra + 0.3, u0 - 0.3), (lerp(lf0, lf1, k / 5) + 0.15, lrb - 0.3, u0), "facade_grey", kind="raw")
        parapet([Vector(p) for p in ((lf0, lra, u1), (lf0, lrb, u1), (lf1, lrb, u1), (lf1, lra, u1))], height=1.0, thick=0.25)
        cbox((lf0, lra, u0), (lf1, lrb, u1), tag="tower")
        # A shuttle deck cantilevered east from shard B.
        du = 92.0
        dr = lerp(22.5, 19.0, (du - 72.0) / 52.0)
        dc = Vector(((f0 + f1) / 2 + 3.0, dr + 12.5, du))
        revolve(dc - Z * 0.9, Z, [(0.0, 6.5), (0.5, 9.0), (0.9, 9.0)], ["facade_grey", "facade_white", "asphalt"], n=20, kind="raw")
        kit.paint_ring((dc[0], dc[1]), 6.0, 0.3, slot="tarmac_paint", n=28, top=du)
        kit.paint_ring((dc[0], dc[1]), 2.0, 0.25, slot="tarmac_yellow", n=16, top=du)
        for k in range(12):
            a = 2 * math.pi * k / 12
            box((dc[0] + 8.6 * math.cos(a) - 0.12, dc[1] + 8.6 * math.sin(a) - 0.12, du), (dc[0] + 8.6 * math.cos(a) + 0.12, dc[1] + 8.6 * math.sin(a) + 0.12, du + 0.12),
                "light_blue" if k % 3 else "light_amber", kind="raw")
        for df in (-3.0, 3.0):
            bar((dc[0] + df, dr - 0.3, du - 9.0), (dc[0] + df, dc[1] + 2.0, du - 0.8), 0.5, 0.7, "facade_white", kind="raw")
            box((dc[0] + df - 0.3, dr - 0.3, du - 0.8), (dc[0] + df + 0.3, dc[1] - 5.0, du - 0.2), "facade_white", kind="raw")
        box((dc[0] - 2.0, dr - 0.3, du - 0.3), (dc[0] + 2.0, dc[1] - 8.0, du), "facade_grey", kind="raw")
        cbox((dc[0] - 8.0, dr, du - 0.9), (dc[0] + 8.0, dc[1] + 8.0, du), tag="tower")


def ring_mark(centre, facing, radius, slot="brass", thick=0.18):
    """The Combine's mark: a ring crossed by a meridian line, on a wall."""
    c = Vector(centre)
    f = Vector(facing).normalized()
    revolve(c, f, [(0.0, radius), (thick, radius), (thick, radius * 0.82), (0.0, radius * 0.82)], slot, n=28, kind="raw", loop=True)
    side = f.cross(Z)
    bar(c + f * thick / 2 - Z * radius * 1.25, c + f * thick / 2 + Z * radius * 1.25, radius * 0.12, thick, slot, kind="raw", up=f)
    revolve(c, f, [(0.0, radius * 0.3), (thick, radius * 0.3)], slot, n=14, kind="raw")


# ----------------------------------------------------------------------------------------------
# The lesser towers.
# ----------------------------------------------------------------------------------------------

def build_exchange(rng):
    """The Exchange: a square shaft with cut corners, one setback, and a roof sliced on the slant, its high edge to the plaza."""
    cf, cr = plan.TOWERS["exchange"]["centre"]
    h = plan.TOWERS["exchange"]["h"]
    with section("exchange"):
        apron("exchange_apron", cf - 21.0, cf + 21.0, cr - 21.0, cr + 27.0, pitch=3.0)
        base = rect(cf - 15, cf + 15, cr - 15, cr + 15, cut=4.5)
        mid = rect(cf - 14, cf + 14, cr - 14, cr + 14, cut=4.5)
        up0 = rect(cf - 12, cf + 12, cr - 12, cr + 12, cut=4.0)
        up1 = rect(cf - 11, cf + 11, cr - 11, cr + 11, cut=4.0)
        top = sloped(rect(cf - 10.5, cf + 10.5, cr - 10.5, cr + 10.5, cut=3.5), cr - 10.5, cr + 10.5, h - 20.0, h)

        def style(segment, face):
            if segment == 0:
                return "lobby"
            if segment == 2:
                return "louvre"
            if segment == 6:
                return "blade"
            return "pier" if face % 2 == 0 else "sheer"

        rings = tower([(TOP, base), (8.0, base), (60.0, mid), (64.0, mid), (64.0, up0), (h - 22.0, up1), (None, top)], style, rng, base_u=8.0, roof="glass_tower_pale")
        box((cf - 15.2, cr - 15.2, 7.6), (cf + 15.2, cr + 15.2, 8.3), "facade_white", kind="raw")
        box((cf - 15.3, cr - 15.3, 7.75), (cf + 15.3, cr + 15.3, 8.0), "strip_cyan", kind="raw")
        for i in (SE, NE, NW, SW):                       # a line of light up each cut corner
            for a, b in ((rings[1], rings[2]), (rings[4], rings[5])):
                p0, p1 = (a[i] + a[(i + 1) % 8]) / 2, (b[i] + b[(i + 1) % 8]) / 2
                n = Vector((p0[0] - cf, p0[1] - cr, 0.0)).normalized()
                bar(p0 + n * 0.1, p1 + n * 0.1, 0.5, 0.3, "strip_cyan", kind="raw", up=n)
        ledge = shrink(rings[3], 0.8)
        for i in (SOUTH, EAST, NORTH, WEST):
            a, b = ledge[i], ledge[(i + 1) % 8]
            planter_run(a.lerp(b, 0.1), a.lerp(b, 0.9), rng, width=1.0, height=0.6, trees=False)
        edge_strip(rings[-1], size=0.45, out=0.2)
        for k in range(7):
            f = lerp(cf - 8.0, cf + 8.0, k / 6)
            bar((f, cr - 10.0, h - 19.6), (f, cr + 10.2, h + 0.3), 0.22, 0.45, "facade_white", kind="raw", up=Z)
        bar((cf, cr - 10.0, h - 19.4), (cf, cr + 10.2, h + 0.5), 0.7, 0.2, "strip_cyan", kind="raw", up=Z)
        mast(rings[-1][2] + Vector((-1.5, -1.5, 0.0)), 11.0, rng)
        entrance((cf, cr + 15.0, TOP), (0, 1, 0), width=8.0, height=4.2, depth=4.0, name="MERIDIAN EXCHANGE", rng=rng)
        entrance((cf - 15.0, cr, TOP), (-1, 0, 0), width=5.0, name="EXCHANGE", rng=rng, lamp=False)
        sign("EXCHANGE", (cf, cr + 14.35, 60.6), (0, 1, 0), 0.38, "strip_cyan", depth=0.3, sink=0.05)


def build_spindle(rng):
    """The Spindle: a round, waisted hotel tower under a saucer and a halo."""
    cf, cr = plan.TOWERS["spindle"]["centre"]
    h = plan.TOWERS["spindle"]["h"]
    n = 16
    with section("spindle"):
        apron("spindle_apron", cf - 20.0, cf + 20.0, cr - 27.0, cr + 20.0, pitch=3.0)

        def ring(radius):
            return circle((cf, cr), radius, n)

        def style(segment, face):
            return "lobby" if segment == 0 else ("louvre" if segment == 4 else "ribbon")

        tower([(TOP, ring(13.0)), (8.0, ring(13.0)), (28.0, ring(12.0)), (52.0, ring(11.0)), (76.0, ring(12.2)), (80.0, ring(12.2))], style, rng, base_u=8.0, lit="warm")
        box((cf - 0.1, cr - 0.1, 7.9), (cf + 0.1, cr + 0.1, 8.0), "facade_white", kind="raw")
        revolve((cf, cr, 7.5), Z, [(0.0, 13.3), (0.7, 13.3)], "facade_white", n=n, kind="raw", start=math.pi / n)
        revolve((cf, cr, 7.7), Z, [(0.0, 13.4), (0.25, 13.4)], "strip_cyan", n=n, kind="raw", start=math.pi / n)
        # The saucer: a flared dish, a glazed deck, a shallow dome.
        revolve((cf, cr, 80.0), Z, [(0.0, 12.2), (4.0, 19.0), (4.6, 19.5), (5.0, 19.5)], ["facade_white", "facade_white", "strip_cyan"], n=24, kind="raw")
        revolve((cf, cr, 85.0), Z, [(0.0, 18.6), (3.6, 17.6)], "glass_tower_pale", n=24, kind="raw")
        for k in range(24):
            a = 2 * math.pi * k / 24
            d = Vector((math.cos(a), math.sin(a), 0.0))
            bar(Vector((cf, cr, 85.0)) + d * 18.7, Vector((cf, cr, 88.6)) + d * 17.7, 0.14, 0.3, "facade_white", kind="raw", up=d)
            if k % 3 == 0:
                bar(Vector((cf, cr, 85.8)) + d * 18.5 + Z.cross(d) * 1.0, Vector((cf, cr, 87.9)) + d * 17.95 + Z.cross(d) * 1.0, 1.4, 0.05, "window_lit", kind="raw", up=d)
        revolve((cf, cr, 88.6), Z, [(0.0, 18.4), (0.5, 18.4), (2.6, 13.0), (4.2, 6.0), (4.8, 0.0)], "facade_white", n=24, kind="raw")
        # The halo: a ring of light held off the saucer on spokes.
        revolve((cf, cr, 86.6), Z, [(0.0, 23.2), (0.5, 23.2), (0.5, 22.6), (0.0, 22.6)], "strip_cyan", n=32, kind="raw", loop=True)
        revolve((cf, cr, 87.1), Z, [(0.0, 23.3), (0.25, 23.3), (0.25, 22.5), (0.0, 22.5)], "facade_white", n=32, kind="raw", loop=True)
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            d = Vector((math.cos(a), math.sin(a), 0.0))
            bar(Vector((cf, cr, 85.0)) + d * 19.3, Vector((cf, cr, 87.0)) + d * 22.7, 0.2, 0.3, "facade_white", kind="raw")
        mast((cf, cr, 93.3), 9.0, rng, dishes=0)
        cloft([lift(circle((cf, cr), 12.2, 8), 80.0), lift(circle((cf, cr), 19.5, 8), 84.5), lift(circle((cf, cr), 18.5, 8), 89.0), lift(circle((cf, cr), 5.0, 8), 93.3)], tag="tower")
        entrance((cf, cr - 13.0 * math.cos(math.pi / n), TOP), (0, -1, 0), width=8.0, height=4.0, depth=5.0, name="THE SPINDLE", rng=rng)
        for a in (0.0, math.pi / 2, math.pi):
            d = Vector((math.cos(a), math.sin(a), 0.0))
            p = Vector((cf, cr, 0.0)) + d * 13.0 * math.cos(math.pi / n)
            entrance((p[0], p[1], TOP), (d[0], d[1], 0), width=4.6, name=None, rng=rng, lamp=False)


def build_slab(rng):
    """The Slab: a long office block whose south end steps down in planted terraces."""
    cf, cr = plan.TOWERS["slab"]["centre"]
    h = plan.TOWERS["slab"]["h"]
    f0, f1, r0, r1 = cf - 22.0, cf + 22.0, cr - 9.0, cr + 9.0
    with section("slab"):
        apron("slab_apron", f0 - 6.0, f1 + 6.0, r0 - 6.0, r1 + 22.0, pitch=3.0)

        def style(segment, face):
            if segment == 0:
                return "lobby"
            return {EAST: "grid", WEST: "grid", SOUTH: "ribbon_pale", NORTH: "solid"}.get(face, "solid")

        tower([(TOP, rect(f0, f1, r0, r1, cut=1.0)), (8.0, rect(f0, f1, r0, r1, cut=1.0)), (44.0, rect(f0, f1, r0, r1, cut=1.0))], style, rng, base_u=8.0)
        step_f = f0
        u = 44.0
        while u < h - 0.1:
            step_f += 6.0
            ring = rect(step_f, f1, r0, r1, cut=1.0)
            tower([(u, ring), (min(u + 8.0, h), ring)], lambda s, face: {EAST: "grid", WEST: "grid", SOUTH: "ribbon_pale"}.get(face, "solid"), rng, base_u=8.0)
            planter_run((step_f - 5.2, r0 + 1.5, u), (step_f - 5.2, r1 - 1.5, u), rng, width=1.2, height=0.7)
            ring_frame(lift(rect(step_f - 6.0, step_f, r0, r1, cut=1.0), u), shrink(lift(rect(step_f - 6.0, step_f, r0, r1, cut=1.0), u), 0.1), (0, 0, 1.1), "glass", kind="raw")
            u += 8.0
        top = lift(rect(step_f, f1, r0, r1, cut=1.0), h)
        parapet(top, height=1.2)
        roof_plant(step_f + 2.0, f1 - 2.0, r0 + 2.0, r1 - 2.0, h, rng, count=5)
        comb([Vector((f1 - 0.3, r0 + 1.0, h)), Vector((f1 - 0.3, r1 - 1.0, h))][::-1] + [Vector((f1 - 8.0, r1 - 1.0, h)), Vector((f1 - 8.0, r0 + 1.0, h))], 5.0, pitch=2.0)
        mast((f1 - 4.0, cr, h), 12.0, rng)
        box((f1 - 0.05, cr - 0.6, 9.0), (f1 + 0.25, cr + 0.6, h - 1.0), "strip_cyan", kind="raw")
        box((f0 - 0.1, r0 - 0.1, 7.6), (f1 + 0.1, r1 + 0.1, 8.2), "facade_white", kind="raw")
        entrance((cf - 6.0, r1, TOP), (0, 1, 0), width=7.0, height=4.0, depth=4.0, name="COMBINE WORKS", rng=rng)
        entrance((cf + 12.0, r1, TOP), (0, 1, 0), width=4.6, rng=rng, lamp=False)


def build_twins(rng):
    """The Twins: two thin residential slabs of unequal height, balconies outward, bridges between."""
    cf, cr = plan.TOWERS["twins"]["centre"]
    h = plan.TOWERS["twins"]["h"]
    with section("twins"):
        apron("twins_apron", cf - 28.0, cf + 28.0, cr - 31.0, cr + 17.0, pitch=3.0)
        for r0, r1, f0, f1, top, out_face in ((cr - 10.5, cr - 1.5, cf - 20.0, cf + 16.0, h, WEST), (cr + 3.0, cr + 12.0, cf - 14.0, cf + 22.0, h - 12.0, EAST)):
            def style(segment, face, out_face=out_face):
                if segment == 0:
                    return "lobby"
                if face == out_face:
                    return "balcony"
                return "curtain_wide" if face in (EAST, WEST) else "solid"

            ring = rect(f0, f1, r0, r1, cut=0.8)
            tower([(TOP, ring), (6.0, ring), (top, ring)], style, rng, base_u=6.0, storey=3.6, lit="warm")
            parapet(lift(ring, top), height=1.0, thick=0.3)
            box((f0 - 0.1, r0 - 0.1, 5.6), (f1 + 0.1, r1 + 0.1, 6.2), "facade_white", kind="raw")
            roof_plant(f0 + 2.0, f1 - 2.0, r0 + 1.5, r1 - 1.5, top, rng, count=4)
            # A fin wall at each end, standing proud and above the roof.
            for f in (f0, f1):
                box((f - 0.35, r0 - 1.2, 6.0), (f + 0.35, r1 + 1.2, top + 3.0), "facade_white", kind="raw")
                box((f - 0.4 if f == f0 else f + 0.3, (r0 + r1) / 2 - 0.4, 8.0), (f - 0.3 if f == f0 else f + 0.4, (r0 + r1) / 2 + 0.4, top + 1.0), "strip_cyan", kind="raw")
        for f, u in ((cf - 8.0, 20.4), (cf + 4.0, 34.8), (cf + 10.0, 45.6)):
            skybridge((f, cr - 1.6, u), (f, cr + 3.1, u), width=3.2, height=3.2, rng=rng, collide=False)
        entrance((cf - 4.0, cr - 10.5, TOP), (0, -1, 0), width=6.0, depth=3.5, name="THE TWINS", rng=rng)
        entrance((cf + 4.0, cr + 12.0, TOP), (0, 1, 0), width=4.6, rng=rng, lamp=False)


def build_terraces(rng):
    """The Terraces: a stepped block, every roof a garden."""
    cf, cr = plan.TOWERS["terraces"]["centre"]
    h = plan.TOWERS["terraces"]["h"]
    f0, f1, r0, r1 = cf - 15.0, cf + 15.0, cr - 18.0, cr + 18.0
    with section("terraces"):
        apron("terraces_apron", f0 - 14.0, f1 + 5.0, r0 - 5.0, r1 + 5.0, pitch=3.0)
        u = TOP
        tier = 0
        while u < h - 5.0:
            top = min(u + 8.0, h - 4.0) if tier else 8.0
            ring = rect(f0, f1, r0, r1, cut=1.5)
            tower([(u, ring), (top, ring)], (lambda s, face: "lobby") if tier == 0 else (lambda s, face: "solid" if face == NORTH else ("ribbon_pale" if face in (SOUTH, EAST, WEST) else "sheer")),
                  rng, base_u=0.0, lit="warm")
            up = lift(ring, top)
            ring_frame(up, shrink(up, 0.1), (0, 0, 1.1), "glass", kind="raw")
            if tier:
                edge = shrink(up, 1.1)
                for i in (SOUTH, EAST, WEST):
                    a, b = edge[i], edge[(i + 1) % 8]
                    planter_run(a.lerp(b, 0.06), a.lerp(b, 0.94), rng, width=1.2, height=0.6)
            u = top
            f0, r0, r1 = f0 + 3.2, r0 + 3.0, r1 - 3.0
            tier += 1
        ring = rect(f0 + 1.0, f1 - 2.0, r0 + 1.0, r1 - 1.0, cut=1.0)
        tower([(u, ring), (h, ring)], "blade", rng)
        box((f0 + 0.5, r0 + 0.5, h), (f1 - 1.5, r1 - 0.5, h + 0.5), "facade_white", kind="raw")
        edge_strip(lift(rect(f0 + 0.5, f1 - 1.5, r0 + 0.5, r1 - 0.5), h + 0.25), size=0.3, out=0.1)
        mast((f1 - 4.0, cr, h + 0.5), 8.0, rng, dishes=1)
        entrance((cf - 15.0, cr, TOP), (-1, 0, 0), width=7.0, height=4.0, depth=4.0, name="THE TERRACES", rng=rng)


def build_vault(rng):
    """The Vault: the Combine's records, a windowless white monolith with battered walls, a seam of light and cooling plant on top."""
    cf, cr = plan.TOWERS["vault"]["centre"]
    h = plan.TOWERS["vault"]["h"]
    f0, f1, r0, r1 = cf - 13.0, cf + 13.0, cr - 16.0, cr + 16.0
    with section("vault"):
        apron("vault_apron", f0 - 14.0, f1 + 5.0, r0 - 5.0, r1 + 5.0, pitch=3.0)

        def style(segment, face):
            if segment == 1:
                return "louvre"
            return "dark" if face in (SE, NE, NW, SW) else "solid"

        solid = dict(STYLES["solid"], slits=0.05)
        rings = tower([(TOP, rect(f0, f1, r0, r1, cut=2.5)), (h - 8.0, rect(f0 + 2.5, f1 - 2.5, r0 + 2.5, r1 - 2.5, cut=2.5)), (h - 4.0, rect(f0 + 2.5, f1 - 2.5, r0 + 2.5, r1 - 2.5, cut=2.5)),
                       (h, rect(f0 + 3.5, f1 - 3.5, r0 + 3.5, r1 - 3.5, cut=2.5))],
                      lambda s, face: "louvre" if s == 1 else ("dark" if face % 2 else solid), rng)
        for face in (SOUTH, NORTH, EAST, WEST):            # a seam of light up the middle of each side, between two deep fins
            a0, b0, a1, b1 = rings[0][face], rings[0][(face + 1) % 8], rings[1][face], rings[1][(face + 1) % 8]
            m0, m1 = (a0 + b0) / 2, (a1 + b1) / 2
            n = Vector((m0[0] - cf, m0[1] - cr, 0.0)).normalized()
            along = (b0 - a0).normalized()
            bar(m0 + Z * 5.0 + n * 0.1, m1 + n * 0.1, 0.8, 0.3, "strip_cyan", kind="raw", up=n)
            for e in (-0.9, 0.9):
                bar(m0 + along * e + n * 0.4, m1 + along * e + n * 0.4, 0.3, 1.2, "facade_white", kind="raw", up=n)
            for k in (-3, -2, 2, 3):
                bar(a0.lerp(b0, 0.5 + k * 0.12) + n * 0.25, a1.lerp(b1, 0.5 + k * 0.12) + n * 0.25, 0.25, 0.7, "facade_grey", kind="raw", up=n)
        top = rings[-1]
        parapet(top, height=0.8, thick=0.4)
        for k in range(4):                                  # cooling towers
            p = Vector((cf - 6.0 + 4.0 * k, cr - 5.0 + (k % 2) * 10.0, h))
            revolve(p, Z, [(0.0, 2.0), (2.6, 1.5), (3.2, 1.7)], "facade_grey", n=12, kind="raw")
            revolve(p + Z * 3.0, Z, [(0.0, 1.45), (0.1, 1.45)], "armor_dark", n=12, kind="raw")
        roof_plant(f0 + 5.0, f1 - 5.0, r0 + 5.0, r1 - 5.0, h, rng, count=4)
        mast((f1 - 6.0, r0 + 6.0, h), 10.0, rng, dishes=3)
        entrance((f0, cr, TOP), (-1, 0, 0), width=5.0, height=3.6, depth=3.0, name="COMBINE RECORDS", rng=rng)


def build_skywalks(rng):
    """The long skywalks between the towers: Exchange to Slab, Slab to the Combine, the Combine to the Twins, the Twins to the Spindle."""
    hq = plan.HQ
    with section("skywalks"):
        ex, sl, tw, sp = (plan.TOWERS[k]["centre"] for k in ("exchange", "slab", "twins", "spindle"))
        # Slab (east face) to the Combine's shard A (west face), over the west street and the transit tube.
        skybridge((sl[0] + 2.0, sl[1] + 9.0, 36.0), (sl[0] + 2.0, -26.9, 36.0), rng=rng)
        # The Combine's shard B to the Twins.
        skybridge((tw[0] - 2.0, 25.2, 30.0), (tw[0] - 2.0, tw[1] - 10.5, 30.0), rng=rng)
        # Exchange (north face) to the Slab's south end, over the avenue.
        skybridge((ex[0] + 13.2, ex[1] - 2.0, 28.0), (sl[0] - 22.0, ex[1] - 2.0, 28.0), rng=rng)
        # The Spindle to the Twins.
        skybridge((sp[0] + 11.6, sp[1] - 2.0, 24.0), (tw[0] - 20.0, sp[1] - 2.0, 24.0), rng=rng)
        # Mid-span props for the long ones.
        for f, r, u in ((sl[0] + 2.0, -62.0, 36.0), (tw[0] - 2.0, 62.0, 30.0)):
            for side in (-1.2, 1.2):
                bar((f + side, r, 0.0), (f + side * 0.4, r, u - 0.5), 0.5, 0.5, "facade_white", kind="raw")
            box((f - 1.8, r - 0.6, 0.0), (f + 1.8, r + 0.6, 0.5), "concrete_light", kind="raw")
            cbox((f - 1.5, r - 0.5, 0.0), (f + 1.5, r + 0.5, u), tag="post")


def build_towers(rng_of):
    build_hq(rng_of(41))
    build_exchange(rng_of(42))
    build_spindle(rng_of(43))
    build_slab(rng_of(44))
    build_twins(rng_of(45))
    build_terraces(rng_of(46))
    build_vault(rng_of(47))
    build_skywalks(rng_of(48))
