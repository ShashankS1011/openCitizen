"""The parts Fallow is built from: prefab walls with openings, roofs, and the props that stand about.
Everything here builds into the frame set by outpost_kit.placed, so a part can be turned on the spot."""

import math
import random

from mathutils import Vector

import outpost_kit as kit
from outpost_kit import (TOP, bar, ball, box, catenary, cbox, chexa, cyl, hexa, hose, lerp, note_light, pipe, placed,
                         prism, revolve, text, text_width)

Z = Vector((0.0, 0.0, 1.0))


def stud(point, normal, radius=0.014, slot="metal_dark"):
    """A bolt head."""
    revolve(point, normal, [(-0.004, radius), (0.008, radius), (0.011, radius * 0.7)], slot, n=6, kind="raw")


def yaw_frame(origin, yaw_deg=0.0):
    """A frame at `origin` turned about the vertical: local F points `yaw_deg` east of north."""
    a = math.radians(yaw_deg)
    return placed(origin, forward=(math.cos(a), math.sin(a), 0.0))


# ----------------------------------------------------------------------------------------------
# Walls.
# ----------------------------------------------------------------------------------------------

class Op:
    """An opening in a wall: x0..x1 along the wall (metres from its first end), z0..z1 up it.
    kind: "open" (a doorway), "shutter" (a doorway with its roller door wound up), "window",
    "door" (shut), "hatch" (a serving window with a ledge)."""

    def __init__(self, x0, x1, z0=0.0, z1=2.3, kind="open", **opt):
        self.x0, self.x1, self.z0, self.z1, self.kind, self.opt = x0, x1, z0, z1, kind, opt


def _breaks(lo, hi, pitch, clear=0.3, offset=0.0):
    out = []
    v = offset + math.ceil((lo - offset) / pitch) * pitch
    while v < hi - clear:
        if v > lo + clear:
            out.append(v)
        v += pitch
    return out


def _plate_detail(rng, P, ca, cb, ra, rb, proud):
    """A fitting on a wall plate: a louvre, a hatch, stencilled bars, a stripe or a junction box."""
    cx = lerp(ca, cb, rng.uniform(0.4, 0.6))
    cz = lerp(ra, rb, rng.uniform(0.35, 0.6))
    roll = rng.random()
    if roll < 0.28:
        w, h = 0.26, 0.17
        box(P(cx - w, proud - 0.01, cz - h), P(cx + w, proud + 0.004, cz + h), "armor_dark", kind="raw")
        for i in range(5):
            z = cz - h + 0.02 + i * (2 * h - 0.04) / 5
            box(P(cx - w + 0.02, proud, z), P(cx + w - 0.02, proud + 0.022, z + 0.04), "metal_dark", kind="raw")
    elif roll < 0.48:
        w, h = 0.22, 0.16
        box(P(cx - w, proud - 0.01, cz - h), P(cx + w, proud + 0.014, cz + h), "hull_secondary", kind="trim")
        for sx in (-1, 1):
            for sz in (-1, 1):
                stud(P(cx + sx * (w - 0.04), proud + 0.014, cz + sz * (h - 0.04)), P(0, 1, 0), radius=0.011)
        box(P(cx - 0.07, proud + 0.014, cz - 0.012), P(cx + 0.07, proud + 0.03, cz + 0.012), "metal_bare", kind="raw")
    elif roll < 0.68:
        for i, length in enumerate((0.34, 0.2, 0.27)[:rng.choice((2, 3))]):
            box(P(ca + 0.12, proud - 0.01, rb - 0.2 - i * 0.07), P(ca + 0.12 + length, proud + 0.0025, rb - 0.2 - i * 0.07 + 0.035), "decal_dark", kind="raw")
    elif roll < 0.84:
        box(P(ca + 0.05, proud - 0.01, rb - 0.26), P(cb - 0.05, proud + 0.003, rb - 0.14), "hull_accent", kind="raw")
    else:
        box(P(cx - 0.12, proud - 0.01, cz - 0.16), P(cx + 0.12, proud + 0.1, cz + 0.16), "metal_dark", kind="trim")
        box(P(cx - 0.025, proud, cz + 0.16), P(cx + 0.025, proud + 0.05, rb), "metal_bare", kind="raw")
        box(P(cx - 0.05, proud + 0.1, cz + 0.05), P(cx + 0.05, proud + 0.105, cz + 0.1), "hazard", kind="raw")


def _opening(o, P, t, frame, see_through, collide):
    x0, x1, z0, z1, kind, opt = o.x0, o.x1, o.z0, o.z1, o.kind, o.opt
    fw = opt.get("frame_width", 0.09)
    slot = opt.get("frame", frame)
    din, dout = -t - 0.04, 0.06
    low = z0 - fw if z0 > 0.02 else 0.0
    if opt.get("hazard"):
        count = max(2, int(round((z1 + fw - low) / 0.3)))
        for side in (0, 1):
            xa = x0 - fw if side == 0 else x1
            for i in range(count):
                box(P(xa, din, lerp(low, z1 + fw, i / count)), P(xa + fw, dout, lerp(low, z1 + fw, (i + 1) / count)),
                    ("hazard", "decal_dark")[i % 2], kind="trim")
    else:
        box(P(x0 - fw, din, low), P(x0, dout, z1 + fw), slot, kind="hard")
        box(P(x1, din, low), P(x1 + fw, dout, z1 + fw), slot, kind="hard")
    box(P(x0, din, z1), P(x1, dout, z1 + fw), slot, kind="hard")
    if z0 > 0.02:
        box(P(x0, din, z0 - fw), P(x1, dout + (0.05 if kind == "window" else 0.0), z0), slot, kind="hard")
    if kind in ("open", "shutter") and z0 < 0.02 and opt.get("threshold", True):
        box(P(x0, -t - 0.03, 0.02), P(x1, 0.03, TOP + 0.004), "metal_dark", kind="trim")
    if kind == "shutter":
        # The roller door wound up into its box, a strip of curtain showing, and the guides it runs in.
        hang = opt.get("hang", 0.22)
        box(P(x0 - 0.2, -0.02, z1 + fw - 0.02), P(x1 + 0.2, 0.34, z1 + fw + 0.46), "hull_secondary", kind="hard")
        box(P(x0 - 0.24, -0.02, z1 + fw + 0.06), P(x0 - 0.2, 0.3, z1 + fw + 0.38), "metal_dark", kind="trim")
        box(P(x1 + 0.2, -0.02, z1 + fw + 0.06), P(x1 + 0.24, 0.3, z1 + fw + 0.38), "metal_dark", kind="trim")
        slats = int(hang / 0.075)
        for i in range(slats):
            box(P(x0, -0.15, z1 - (i + 1) * 0.075 + 0.006), P(x1, -0.11, z1 - i * 0.075), "corrugated", kind="raw")
        box(P(x0, -0.17, z1 - hang - 0.05), P(x1, -0.09, z1 - hang), "hazard", kind="trim")
        for xa in (x0, x1 - 0.045):
            box(P(xa, -0.18, 0.0), P(xa + 0.045, -0.08, z1), "metal_dark", kind="trim")
    elif kind == "window":
        mid = -t / 2
        if see_through:
            box(P(x0, mid - 0.01, z0), P(x1, mid + 0.01, z1), "glass", kind="raw")
        else:
            box(P(x0 - 0.01, -0.07, z0 - 0.01), P(x1 + 0.01, -0.055, z1 + 0.01), "glass", kind="raw")
            box(P(x0 - 0.02, -t + 0.02, z0 - 0.02), P(x1 + 0.02, -0.11, z1 + 0.02), "window_lit" if opt.get("lit") else "interior_dark", kind="raw")
            blind = opt.get("blind", 0.35)
            count = int((z1 - z0) * blind / 0.06)
            for i in range(count):
                box(P(x0, -0.105, z1 - (i + 1) * 0.06 + 0.012), P(x1, -0.085, z1 - i * 0.06), "interior_panel", kind="raw")
            mid = -0.06
        for i in range(opt.get("mullions", 0)):
            xm = lerp(x0, x1, (i + 1) / (opt.get("mullions", 0) + 1))
            box(P(xm - 0.022, mid - 0.035, z0), P(xm + 0.022, mid + 0.035, z1), slot, kind="trim")
        if opt.get("bars"):
            for i in range(int((x1 - x0) / 0.16)):
                xm = x0 + 0.08 + i * 0.16
                box(P(xm - 0.01, 0.02, z0), P(xm + 0.01, 0.04, z1), "metal_dark", kind="raw")
        if collide:
            cbox(P(x0, -t, z0), P(x1, 0.0, z1), tag="wall")
    elif kind == "door":
        leaf = opt.get("leaf", "hull_secondary")
        box(P(x0, -t * 0.7, z0), P(x1, -0.045, z1), leaf, kind="hard")
        w = x1 - x0
        for za, zb in ((z0 + 0.14, z0 + 0.95), (z0 + 1.05, z1 - 0.5)):
            box(P(x0 + 0.1, -0.06, za), P(x1 - 0.1, -0.03, zb), opt.get("panel", "hull_primary"), kind="plate")
        box(P(x0 + w * 0.3, -0.06, z1 - 0.42), P(x1 - w * 0.3, -0.035, z1 - 0.14), "window_lit" if opt.get("lit") else "glass", kind="raw")
        box(P(x0 + 0.04, -0.05, z0), P(x1 - 0.04, -0.028, z0 + 0.1), "metal_dark", kind="raw")
        box(P(x1 - 0.2, -0.04, z0 + 1.0), P(x1 - 0.16, 0.03, z0 + 1.03), "metal_bare", kind="raw")
        box(P(x1 - 0.2, 0.0, z0 + 0.86), P(x1 - 0.16, 0.03, z0 + 1.2), "metal_bare", kind="trim")
        box(P(x1 + fw + 0.08, 0.03, z0 + 1.15), P(x1 + fw + 0.2, 0.065, z0 + 1.38), "metal_dark", kind="trim")
        box(P(x1 + fw + 0.1, 0.065, z0 + 1.28), P(x1 + fw + 0.18, 0.068, z0 + 1.36), "screen", kind="raw")
        box(P(x0 + w * 0.25, 0.0, z1 + fw + 0.04), P(x1 - w * 0.25, 0.09, z1 + fw + 0.1), "metal_dark", kind="trim")
        box(P(x0 + w * 0.25 + 0.02, 0.03, z1 + fw + 0.03), P(x1 - w * 0.25 - 0.02, 0.08, z1 + fw + 0.04), "light_white", kind="raw")
        if collide:
            cbox(P(x0, -t, z0), P(x1, 0.0, z1), tag="wall")
    elif kind == "hatch":
        box(P(x0 - 0.12, -t - 0.2, z0 - 0.02), P(x1 + 0.12, 0.42, z0 + 0.04), opt.get("ledge", "wood"), kind="hard")
        for xb in (x0 + 0.1, x1 - 0.1):
            bar(P(xb, 0.38, z0 - 0.02), P(xb, 0.05, z0 - 0.4), 0.04, 0.04, "metal_dark", kind="raw")
        # The flap that shuts it, propped open.
        hexa([P(x0 - 0.05, 0.05, z1 + 0.1), P(x1 + 0.05, 0.05, z1 + 0.1), P(x1 + 0.05, 0.09, z1 + 0.13), P(x0 - 0.05, 0.09, z1 + 0.13),
              P(x0 - 0.05, 0.95, z1 + 0.42), P(x1 + 0.05, 0.95, z1 + 0.42), P(x1 + 0.05, 0.97, z1 + 0.46), P(x0 - 0.05, 0.97, z1 + 0.46)],
             opt.get("flap", "hull_accent"), kind="hard")
        for xb in (x0 + 0.06, x1 - 0.06):
            bar(P(xb, 0.06, z1 - 0.35), P(xb, 0.85, z1 + 0.38), 0.03, 0.03, "metal_bare", kind="raw")
        if collide:
            cbox(P(x0, -t - 0.2, 0.0), P(x1, 0.0, z0 + 0.04), tag="wall")


def wall(a, b, height, out, ops=(), t=0.24, outer="hull_primary", inner="interior_panel", base="hull_secondary", band=None,
         dado="interior_dark", panel=1.25, rng=None, clad_in=True, see_through=True, z0=0.0, alt=(("hull_secondary", 0.07),),
         collide=True, frame="hull_secondary", details=0.14, rows=None, studs=0.45, ends=(0.0, 0.0)):
    """A prefab wall from ground point a to ground point b (f, r): a dark core clad in plates with
    gaps between them, outside and (clad_in) inside. Its outer face stands on the line a-b; `out`
    (+1 or -1) says which side that is: +1 is the side Z x (b - a) points to. Openings are cut
    through it. `studs` is the share of plates that show their bolts; `ends` holds the cladding back
    from each end of the wall (where a corner post stands over it)."""
    rng = rng or random.Random(1)
    a3, b3 = Vector((a[0], a[1], z0)), Vector((b[0], b[1], z0))
    length = (b3 - a3).length
    ops = sorted(ops, key=lambda o: o.x0)

    def solid(holes):
        """The wall as rectangles (x0, x1, z0, z1) round a list of holes (x0, x1, z0, z1)."""
        edges = sorted({0.0, length} | {h[0] for h in holes} | {h[1] for h in holes})
        out_ = []
        for xa, xb in zip(edges, edges[1:]):
            if xb - xa < 1e-4:
                continue
            h = next((h for h in holes if h[0] <= xa + 1e-6 and h[1] >= xb - 1e-6), None)
            if h is None:
                out_.append((xa, xb, 0.0, height))
            else:
                if h[2] > 0.02:
                    out_.append((xa, xb, 0.0, h[2]))
                if h[3] < height - 0.02:
                    out_.append((xa, xb, h[3], height))
        return out_

    # What is drawn stops at the outside of each opening's frame (the frame is solid and fills the
    # rest), so no plate runs under a frame; what collides stops at the clear opening itself.
    drawn = []
    for o in ops:
        fw = o.opt.get("frame_width", 0.09)
        drawn.append((max(o.x0 - fw, 0.0), min(o.x1 + fw, length), o.z0 - fw if o.z0 > 0.02 else 0.0, min(o.z1 + fw, height)))
    pieces = solid(drawn)
    blocks = solid([(o.x0, o.x1, o.z0, o.z1) for o in ops])
    row_lines = rows if rows is not None else ([0.5, height - 0.42] + ([0.5 + (height - 0.92) / 2] if height > 3.3 else []))
    with placed(a3, forward=b3 - a3):
        def P(x, d, z):
            return (x, out * d, z)

        if collide:
            for xa, xb, za, zb in blocks:
                cbox(P(xa, -t, za), P(xb, 0.0, zb), tag="wall")
        for xa, xb, za, zb in pieces:
            box(P(xa, -t + 0.025, za), P(xb, -0.025, zb), "armor_dark", kind="raw")
            xa, xb = max(xa, ends[0]), min(xb, length - ends[1])
            if xb - xa < 0.06:
                continue
            cols = [xa] + _breaks(xa, xb, panel) + [xb]
            rws = [za] + [v for v in sorted(row_lines) if za + 0.2 < v < zb - 0.2] + [zb]
            for ca, cb in zip(cols, cols[1:]):
                for ra, rb in zip(rws, rws[1:]):
                    if rb <= 0.5 + 1e-6:
                        name = base
                    elif band and ra >= height - 0.42 - 1e-6:
                        name = band
                    else:
                        name, roll = outer, rng.random()
                        for other, chance in alt:
                            if roll < chance:
                                name = other
                                break
                            roll -= chance
                    proud = 0.03 + 0.012 * rng.choice((0, 0, 1))
                    box(P(ca + 0.012, -0.03, ra + 0.012), P(cb - 0.012, proud, rb - 0.012), name, kind="plate")
                    if name == outer and rng.random() < details and cb - ca > 0.8 and rb - ra > 0.9:
                        _plate_detail(rng, P, ca, cb, ra, rb, proud)
                    if name != base and rng.random() < studs and cb - ca > 0.7 and rb - ra > 0.6:
                        for sx in (ca + 0.12, cb - 0.12):         # clear of the wear loop's corners, or the bolts would read as buried dirt
                            for sz in (ra + 0.12, rb - 0.12):
                                revolve(P(sx, proud - 0.004, sz), P(0, 1, 0), [(0.0, 0.013), (0.012, 0.013)], "metal_dark", n=5, kind="raw")
            if clad_in:
                cols = [xa] + _breaks(xa, xb, panel, offset=panel / 2) + [xb]
                rws = [za] + [v for v in (1.0,) if za + 0.2 < v < zb - 0.2] + [zb]
                for ca, cb in zip(cols, cols[1:]):
                    for ra, rb in zip(rws, rws[1:]):
                        box(P(ca + 0.008, -t - 0.02, ra + 0.008), P(cb - 0.008, -t + 0.03, rb - 0.008),
                            dado if rb <= 1.0 + 1e-6 else inner, kind="plate")
        for o in ops:
            _opening(o, P, t, frame, see_through, collide)
    return length


def shell(f0, f1, r0, r1, height, sides, rng, t=0.24, post=0.34, post_slot="hull_secondary", z0=0.0, downpipes=(), **options):
    """Four walls round a rectangle with a post at each corner. `sides` maps "s", "n", "w", "e" to
    lists of Op; a south or north wall is measured from its west end, a west or east wall from its
    south end."""
    runs = {"s": ((f0, r0), (f0, r1), 1), "n": ((f1, r0), (f1, r1), -1), "w": ((f0, r0), (f1, r0), -1), "e": ((f0, r1), (f1, r1), 1)}
    for name, (a, b, out) in runs.items():
        wall(a, b, height, out, sides.get(name, ()), t=t, rng=rng, z0=z0, ends=(post - 0.02, post - 0.02) if post > 0.0 else (0.0, 0.0), **options)
    e = 0.05
    for f, sf in ((f0, 1), (f1, -1)):
        for r, sr in ((r0, 1), (r1, -1)):
            box((f - sf * e, r - sr * e, z0), (f + sf * (post - e), r + sr * (post - e), z0 + height + 0.02), post_slot, kind="hard")
            box((f - sf * (e + 0.03), r - sr * (e + 0.03), z0), (f + sf * (post - e + 0.03), r + sr * (post - e + 0.03), z0 + 0.14), "metal_dark", kind="trim")
            if ("s" if sf > 0 else "n") + ("w" if sr > 0 else "e") in downpipes:
                # A rain pipe down the wall beside the post, with a hopper at the top and a shoe at the foot.
                pf, pr = f - sf * 0.12, r + sr * 0.62
                cyl((pf, pr, z0 + 0.16), (pf, pr, z0 + height - 0.1), 0.045, "corrugated", n=8, kind="raw")
                box((pf - 0.09, pr - 0.09, z0 + height - 0.12), (pf + 0.09, pr + 0.09, z0 + height + 0.06), "hull_secondary", kind="trim")
                pipe([(pf, pr, z0 + 0.2), (pf, pr, z0 + 0.1), (pf - sf * 0.16, pr, z0 + 0.05)], 0.045, "corrugated", n=8, kind="raw")
                for z in (0.6, height * 0.5, height - 0.5):
                    box((pf - 0.06, pr - 0.06, z0 + z), (pf + 0.06 if sf < 0 else pf + 0.12, pr + 0.06, z0 + z + 0.04), "metal_dark", kind="raw")


def flat_roof(f0, f1, r0, r1, h, rng, over=0.15, thick=0.22, parapet=0.26, slot="hull_secondary", top_slot="hull_primary",
              ceiling="interior_panel", collide=True, accent=None):
    box((f0 - over, r0 - over, h), (f1 + over, r1 + over, h + thick), slot, kind="hard", faces={"-u": ceiling})
    u = h + thick
    kit.clad([(f0 + 0.1, r0 + 0.1, u), (f1 - 0.1, r0 + 0.1, u), (f1 - 0.1, r1 - 0.1, u), (f0 + 0.1, r1 - 0.1, u)], (0, 0, 1), rng,
             slot=top_slot, alt=(("hull_secondary", 0.12), ("corrugated", 0.08)), max_size=2.8, min_size=1.1, height=0.025, gap=0.05, sink=0.02)
    if parapet > 0.0:
        w = 0.12
        for lo, hi in (((f0 - over, r0 - over), (f1 + over, r0 - over + w)), ((f0 - over, r1 + over - w), (f1 + over, r1 + over)),
                       ((f0 - over, r0 - over + w), (f0 - over + w, r1 + over - w)), ((f1 + over - w, r0 - over + w), (f1 + over, r1 + over - w))):
            box((lo[0], lo[1], u - 0.02), (hi[0], hi[1], u + parapet), accent or slot, kind="hard")
    if collide:
        cbox((f0 - over, r0 - over, h), (f1 + over, r1 + over, h + thick), tag="roof")


# ----------------------------------------------------------------------------------------------
# Props.
# ----------------------------------------------------------------------------------------------

def crate(lo, hi, slot="hull_secondary", collide=True, label=True):
    """A shipping crate: a body and a lid with a seam between them, a dark band, a label."""
    h = hi[2] - lo[2]
    lid = min(0.12, h * 0.22)
    box(lo, (hi[0], hi[1], hi[2] - lid - 0.006), slot, kind="hard")
    box((lo[0] - 0.008, lo[1] - 0.008, hi[2] - lid + 0.006), (hi[0] + 0.008, hi[1] + 0.008, hi[2]), slot, kind="hard")
    box((lo[0] + 0.01, lo[1] + 0.01, hi[2] - lid - 0.01), (hi[0] - 0.01, hi[1] - 0.01, hi[2] - lid + 0.01), "armor_dark", kind="raw")
    e = 0.008
    box((lo[0] - e, lo[1] - e, lo[2] + h * 0.36), (hi[0] + e, hi[1] + e, lo[2] + h * 0.36 + min(0.06, h * 0.12)), "metal_dark", kind="raw")
    for f in (lo[0] + 0.12, hi[0] - 0.2):
        if hi[0] - lo[0] > 0.5:
            box((f, lo[1] - 0.012, hi[2] - lid - 0.05), (f + 0.08, hi[1] + 0.012, hi[2] - lid + 0.06), "metal_bare", kind="raw")
    if label and hi[0] - lo[0] > 0.4:
        box((lo[0] + 0.1, lo[1] - 0.004, lo[2] + h * 0.1), (lo[0] + 0.1 + (hi[0] - lo[0]) * 0.4, hi[1] + 0.004, lo[2] + h * 0.1 + 0.07), "hazard", kind="raw")
    if collide:
        cbox(lo, hi, tag="prop")


def wood_crate(lo, hi, collide=True):
    """A slatted wooden crate."""
    e = 0.018
    box((lo[0] + e, lo[1] + e, lo[2]), (hi[0] - e, hi[1] - e, hi[2] - e), "wood", kind="hard")
    for f in (lo[0], hi[0] - 0.07):
        for r in (lo[1], hi[1] - 0.07):
            box((f, r, lo[2]), (f + 0.07, r + 0.07, hi[2]), "wood_dark", kind="trim")
    for u in (lo[2] + 0.02, hi[2] - 0.09):
        box((lo[0], lo[1] + 0.07, u), (hi[0], hi[1] - 0.07, u + 0.07), "wood_dark", kind="raw")
        box((lo[0] + 0.07, lo[1], u), (hi[0] - 0.07, hi[1], u + 0.07), "wood_dark", kind="raw")
    if collide:
        cbox(lo, hi, tag="prop")


def crate_stack(origin, rng, count=5, spread=1.6, slots=("hull_secondary", "hull_primary", "cargo_teal", "cargo_rust", "hull_accent"), wood=0.3):
    """A loose pile of crates round a ground point."""
    f, r, u = origin
    placed_boxes = []
    for i in range(count):
        size = rng.choice(((1.0, 0.8, 0.7), (0.8, 0.6, 0.6), (1.2, 0.8, 0.8), (0.6, 0.6, 0.5), (0.9, 0.9, 0.9)))
        for _ in range(20):
            cf, cr = f + rng.uniform(-spread, spread) / 2, r + rng.uniform(-spread, spread) / 2
            lo = (cf - size[0] / 2, cr - size[1] / 2)
            hi = (cf + size[0] / 2, cr + size[1] / 2)
            base = u
            clash = False
            for plo, phi, ptop in placed_boxes:
                if lo[0] < phi[0] + 0.03 and hi[0] > plo[0] - 0.03 and lo[1] < phi[1] + 0.03 and hi[1] > plo[1] - 0.03:
                    inside = lo[0] > plo[0] - 0.05 and hi[0] < phi[0] + 0.05 and lo[1] > plo[1] - 0.05 and hi[1] < phi[1] + 0.05
                    if inside and ptop < u + 1.0:
                        base = max(base, ptop)
                    else:
                        clash = True
            if not clash:
                break
        else:
            continue
        top = base + size[2]
        if rng.random() < wood:
            wood_crate((lo[0], lo[1], base), (hi[0], hi[1], top))
        else:
            crate((lo[0], lo[1], base), (hi[0], hi[1], top), rng.choice(slots))
        placed_boxes.append((lo, hi, top))


def barrel(p, radius=0.29, height=0.88, slot="cargo_teal", n=12, collide=True, band="metal_dark"):
    r = radius
    profile = [(0.0, r * 0.95), (0.025, r), (height * 0.33 - 0.012, r), (height * 0.33, r * 1.04), (height * 0.33 + 0.012, r),
               (height * 0.67 - 0.012, r), (height * 0.67, r * 1.04), (height * 0.67 + 0.012, r), (height - 0.025, r), (height, r * 0.95)]
    slots = [slot, slot, band, band, slot, band, band, slot, slot]
    revolve(p, Z, profile, slots, n=n, kind="raw")
    cyl((p[0] + r * 0.5, p[1], p[2] + height), (p[0] + r * 0.5, p[1], p[2] + height + 0.012), 0.035, "metal_dark", n=6, kind="raw")
    if collide:
        cbox((p[0] - r * 0.8, p[1] - r * 0.8, p[2]), (p[0] + r * 0.8, p[1] + r * 0.8, p[2] + height), tag="prop")


def pallet(p, long=1.2, wide=1.0):
    f, r, u = p
    for dr in (-wide / 2 + 0.05, 0.0, wide / 2 - 0.05):
        box((f - long / 2, r + dr - 0.045, u), (f + long / 2, r + dr + 0.045, u + 0.1), "wood_dark", kind="raw")
    for i in range(6):
        fa = f - long / 2 + i * (long - 0.1) / 5
        box((fa, r - wide / 2, u + 0.1), (fa + 0.1, r + wide / 2, u + 0.122), "wood", kind="raw")


def sack(p, yaw=0.0, slot="canvas_light"):
    with yaw_frame(p, yaw):
        ball((0, 0, 0.11), 0.34, slot, n=8, kind="smooth", squash=0.33)
        box((-0.36, -0.2, 0.09), (0.36, 0.2, 0.13), slot, kind="raw")


def container(origin, yaw_deg, slot, rng, length=6.06, label=None, level=0, doors="shut", collide=True):
    """A cargo container with real corrugations. Local F runs along it; the doors are at the +F end."""
    w, h = 2.44, 2.59
    with yaw_frame((origin[0], origin[1], origin[2] + level * h), yaw_deg):
        y0, y1 = -w / 2, w / 2
        for x in (0.0, length - 0.16):
            for y in (y0, y1 - 0.16):
                box((x, y, 0.0), (x + 0.16, y + 0.16, h), slot, kind="big")
        for y in (y0, y1 - 0.12):
            box((0.16, y, 0.0), (length - 0.16, y + 0.12, 0.16), slot, kind="trim")
            box((0.16, y, h - 0.12), (length - 0.16, y + 0.12, h), slot, kind="trim")
        for x in (0.0, length - 0.12):
            box((x, y0 + 0.16, 0.0), (x + 0.12, y1 - 0.16, 0.16), slot, kind="trim")
            box((x, y0 + 0.16, h - 0.12), (x + 0.12, y1 - 0.16, h), slot, kind="trim")
        box((0.05, y0 + 0.05, 0.06), (length - 0.05, y1 - 0.05, h - 0.04), slot, kind="raw")
        ribs = int((length - 0.4) / 0.28)
        for i in range(ribs):
            x = 0.2 + (length - 0.4) * (i + 0.25) / ribs
            for y, sy in ((y0, 1), (y1, -1)):
                box((x, y + sy * 0.008, 0.17), (x + (length - 0.4) / ribs * 0.5, y + sy * 0.06, h - 0.13), slot, kind="raw")
        for i in range(8):
            y = y0 + 0.2 + (w - 0.4) * (i + 0.25) / 8
            box((0.008, y, 0.17), (0.06, y + (w - 0.4) / 16, h - 0.13), slot, kind="raw")
        for i in range(int(length / 0.6)):
            x = 0.25 + i * 0.6
            box((x, y0 + 0.14, h - 0.05), (x + 0.3, y1 - 0.14, h - 0.018), slot, kind="raw")
        # Doors.
        x = length
        for y_a, y_b in ((y0 + 0.17, -0.01), (0.01, y1 - 0.17)):
            box((x - 0.07, y_a, 0.17), (x - 0.012, y_b, h - 0.13), slot, kind="hard")
            for frac in (0.3, 0.7):
                yb = lerp(y_a, y_b, frac)
                cyl((x, yb, 0.1), (x, yb, h - 0.08), 0.02, "metal_bare", n=6, kind="raw")
                box((x - 0.012, yb - 0.05, 1.05), (x + 0.03, yb + 0.05, 1.12), "metal_dark", kind="raw")
                box((x - 0.012, yb - 0.04, 0.18), (x + 0.028, yb + 0.04, 0.24), "metal_dark", kind="raw")
                box((x - 0.012, yb - 0.04, h - 0.2), (x + 0.028, yb + 0.04, h - 0.14), "metal_dark", kind="raw")
        box((x - 0.012, y0 + 0.3, h * 0.55), (x + 0.004, y0 + 0.9, h * 0.55 + 0.3), "tarmac_paint", kind="raw")
        if label:
            text(label, (length * 0.28, y0, h * 0.62), (-1, 0, 0), (0, 0, 1), 0.05, "tarmac_paint", depth=0.066, sink=0.0)
            text(label, (length * 0.72, y1, h * 0.62), (1, 0, 0), (0, 0, 1), 0.05, "tarmac_paint", depth=0.066, sink=0.0)
        box((0.5, y0 - 0.002, h * 0.25), (length * 0.42, y0 + 0.062, h * 0.25 + 0.2), "tarmac_paint" if rng.random() < 0.5 else "hazard", kind="raw")
        if collide:
            cbox((0.0, y0, 0.0), (length, y1, h), tag="prop")


def bush(p, size, rng, slots=("plant_green", "plant_dark"), blobs=5):
    f, r, u = p
    for i in range(blobs):
        a = rng.uniform(0, 6.283)
        d = rng.uniform(0.0, size * 0.45)
        s = size * rng.uniform(0.45, 0.75)
        ball((f + math.cos(a) * d, r + math.sin(a) * d, u + s * 0.55 + rng.uniform(0, size * 0.3)), s * 0.6, slots[i % len(slots)],
             n=8, kind="smooth", squash=rng.uniform(0.7, 1.0))


def stalk_plant(p, height, rng, fruit=False):
    """A staked crop plant: a cane, leaf clumps up it, and a few fruit."""
    f, r, u = p
    box((f - 0.012, r - 0.012, u), (f + 0.012, r + 0.012, u + height + 0.15), "wood", kind="raw")
    for i in range(7):
        t = (i + 0.5) / 7
        a = i * 2.4 + rng.uniform(-0.4, 0.4)
        reach = lerp(0.2, 0.07, t) * rng.uniform(0.7, 1.1)
        s = lerp(0.17, 0.1, t) * rng.uniform(0.85, 1.15)
        ball((f + math.cos(a) * reach, r + math.sin(a) * reach, u + height * (0.18 + 0.82 * t)), s, ("plant_green", "plant_dark")[i % 2], n=8, kind="smooth", squash=0.75)
    if fruit:
        for _ in range(3):
            a = rng.uniform(0, 6.283)
            ball((f + math.cos(a) * 0.24, r + math.sin(a) * 0.24, u + height * rng.uniform(0.3, 0.75)), 0.05, "produce", n=8, kind="smooth")


def planter(lo, hi, rng, plants="bush", collide=True, slot="wood"):
    """A plank box of soil with something growing in it."""
    f0, r0, u0 = lo
    f1, r1, u1 = hi
    b = 0.035
    boards = max(1, int(round((u1 - u0) / 0.16)))
    for i in range(boards):
        za, zb = lerp(u0, u1, i / boards) + 0.004, lerp(u0, u1, (i + 1) / boards) - 0.004
        name = slot if i % 2 == 0 else "wood_dark" if slot == "wood" else slot
        box((f0, r0, za), (f1, r0 + b, zb), name, kind="trim")
        box((f0, r1 - b, za), (f1, r1, zb), name, kind="trim")
        box((f0, r0 + b, za), (f0 + b, r1 - b, zb), name, kind="trim")
        box((f1 - b, r0 + b, za), (f1, r1 - b, zb), name, kind="trim")
    for f in (f0 - 0.012, f1 - 0.048):
        for r in (r0 - 0.012, r1 - 0.048):
            box((f, r, u0), (f + 0.06, r + 0.06, u1 + 0.02), "wood_dark", kind="trim")
    box((f0 + b, r0 + b, u0 + 0.02), (f1 - b, r1 - b, u1 - 0.05), "soil", kind="raw")
    top = u1 - 0.05
    long_f = (f1 - f0) >= (r1 - r0)
    span = (f1 - f0) if long_f else (r1 - r0)
    cross = (r0 + r1) / 2 if long_f else (f0 + f1) / 2
    start = f0 if long_f else r0
    if plants == "bush":
        for i in range(max(1, int(span / 0.7))):
            along = start + span * (i + 0.5) / max(1, int(span / 0.7))
            p = (along, cross, top) if long_f else (cross, along, top)
            bush(p, rng.uniform(0.5, 0.75), rng, blobs=4)
    elif plants in ("crop", "fruit"):
        for i in range(max(1, int(span / 0.5))):
            along = start + span * (i + 0.5) / max(1, int(span / 0.5))
            p = (along, cross, top) if long_f else (cross, along, top)
            stalk_plant(p, rng.uniform(0.7, 1.0), rng, fruit=plants == "fruit")
    elif plants == "greens":
        rows = max(1, int(((r1 - r0) if long_f else (f1 - f0)) / 0.32))
        for j in range(rows):
            c = lerp(r0, r1, (j + 0.5) / rows) if long_f else lerp(f0, f1, (j + 0.5) / rows)
            for i in range(max(1, int(span / 0.34))):
                along = start + span * (i + 0.5) / max(1, int(span / 0.34))
                p = (along, c, top + 0.05) if long_f else (c, along, top + 0.05)
                ball(p, rng.uniform(0.1, 0.15), ("plant_green", "plant_dark")[(i + j) % 2], n=8, kind="smooth", squash=0.7)
    if collide:
        cbox(lo, hi, tag="prop")


def table_round(p, radius=0.45, height=0.74, top="wood", collide=True):
    f, r, u = p
    cyl((f, r, u + height - 0.04), (f, r, u + height), radius, top, n=16, kind="round")
    cyl((f, r, u + 0.03), (f, r, u + height - 0.04), 0.04, "metal_dark", n=8, kind="raw")
    cyl((f, r, u), (f, r, u + 0.03), radius * 0.6, "metal_dark", n=12, kind="round")
    if collide:
        cbox((f - radius * 0.8, r - radius * 0.8, u), (f + radius * 0.8, r + radius * 0.8, u + height), tag="prop")


def stool(p, height=0.48, seat="seat_fabric", collide=True):
    f, r, u = p
    cyl((f, r, u + height - 0.06), (f, r, u + height), 0.18, seat, n=12, kind="round")
    cyl((f, r, u + 0.025), (f, r, u + height - 0.06), 0.03, "metal_bare", n=8, kind="raw")
    cyl((f, r, u), (f, r, u + 0.025), 0.17, "metal_dark", n=12, kind="raw")
    if height > 0.6:
        revolve((f, r, u + 0.26), Z, [(0.0, 0.13), (0.0, 0.15), (0.02, 0.15), (0.02, 0.13)], "metal_bare", n=10, kind="raw", loop=True)
    if collide:
        cbox((f - 0.15, r - 0.15, u), (f + 0.15, r + 0.15, u + height), tag="prop")


def bench(p, yaw_deg=0.0, length=1.6, slot="wood", back=False, collide=True):
    with yaw_frame(p, yaw_deg):
        for dy in (-0.15, 0.0, 0.15):
            box((-length / 2, dy - 0.065, 0.42), (length / 2, dy + 0.065, 0.46), slot, kind="trim")
        for x in (-length / 2 + 0.15, length / 2 - 0.2):
            box((x, -0.2, 0.0), (x + 0.05, 0.2, 0.42), "metal_dark", kind="trim")
        if back:
            for dz in (0.62, 0.8):
                box((-length / 2, 0.2, dz), (length / 2, 0.235, dz + 0.13), slot, kind="trim")
            for x in (-length / 2 + 0.15, length / 2 - 0.2):
                box((x, 0.2, 0.42), (x + 0.05, 0.25, 0.95), "metal_dark", kind="raw")
        if collide:
            cbox((-length / 2, -0.21, 0.0), (length / 2, 0.21, 0.46), tag="prop")


def picnic_table(p, yaw_deg=0.0, length=1.8, collide=True):
    """A table with a bench either side, all on one frame."""
    with yaw_frame(p, yaw_deg):
        for i in range(5):
            dy = -0.36 + i * 0.18
            box((-length / 2, dy - 0.082, 0.72), (length / 2, dy + 0.082, 0.76), "wood" if i % 2 == 0 else "wood_dark", kind="trim")
        for side in (-1, 1):
            for dy in (0.62, 0.8):
                box((-length / 2, side * dy - 0.08, 0.42), (length / 2, side * dy + 0.08, 0.46), "wood", kind="trim")
        for x in (-length / 2 + 0.25, length / 2 - 0.25):
            box((x - 0.04, -0.9, 0.36), (x + 0.04, 0.9, 0.42), "wood_dark", kind="trim")
            box((x - 0.04, -0.42, 0.66), (x + 0.04, 0.42, 0.72), "wood_dark", kind="trim")
            for side in (-1, 1):
                bar((x, side * 0.3, 0.72), (x, side * 0.62, 0.0), 0.07, 0.07, "wood_dark", kind="raw")
        if collide:
            cbox((-length / 2, -0.45, 0.0), (length / 2, 0.45, 0.76), tag="prop")
            for side in (-1, 1):
                cbox((-length / 2, side * 0.71 - 0.17, 0.0), (length / 2, side * 0.71 + 0.17, 0.46), tag="prop")


def lamp_post(p, height=5.0, arm=(1.0, 0.0), reach=1.1, kind_name="street_lamp", lumens=12000, radius=18.0, slot="hull_secondary", record=True):
    """A lamp on a post with an arm. `arm` is the horizontal direction the arm reaches."""
    f, r, u = p
    a = Vector((arm[0], arm[1], 0.0)).normalized()
    box((f - 0.17, r - 0.17, u), (f + 0.17, r + 0.17, u + 0.05), "metal_dark", kind="trim")
    for sf in (-1, 1):
        for sr in (-1, 1):
            stud((f + sf * 0.12, r + sr * 0.12, u + 0.05), Z, radius=0.018)
    cyl((f, r, u + 0.05), (f, r, u + 0.9), 0.085, slot, n=8, kind="round")
    cyl((f, r, u + 0.9), (f, r, u + height), 0.06, slot, n=8, kind="round", radius1=0.045)
    box((f - 0.09, r - 0.09, u + 0.55), (f + 0.09, r + 0.09, u + 0.85), "hazard", kind="trim")
    top = Vector((f, r, u + height))
    tip = top + a * reach + Vector((0, 0, 0.18))
    pipe([top - Vector((0, 0, 0.1)), top + a * 0.15 + Vector((0, 0, 0.14)), tip], 0.035, slot, n=6, kind="raw")
    side = Vector((-a[1], a[0], 0.0))
    head = tip + a * 0.12
    corners = []
    for z in (-0.09, 0.02):
        for da, ds in ((-0.3, -0.12), (0.3, -0.12), (0.3, 0.12), (-0.3, 0.12)):
            corners.append(head + a * da + side * ds + Vector((0, 0, z)))
    hexa(corners, "hull_secondary", kind="trim")
    inset = [head + a * da + side * ds + Vector((0, 0, z)) for z in (-0.105, -0.085) for da, ds in ((-0.25, -0.08), (0.25, -0.08), (0.25, 0.08), (-0.25, 0.08))]
    hexa(inset, "light_white", kind="raw")
    cbox((f - 0.08, r - 0.08, u), (f + 0.08, r + 0.08, u + height), tag="post")
    if record:
        note_light(kind_name, head + Vector((0, 0, -0.2)), colour=(1.0, 0.9, 0.72), lumens=lumens, radius=radius)
    return head


def flood_mast(p, aim, height=9.0, heads=2, kind_name="pad_flood", lumens=60000, radius=40.0, record=True):
    """A mast with flood lamps turned toward the ground point `aim`."""
    f, r, u = p
    box((f - 0.3, r - 0.3, u), (f + 0.3, r + 0.3, u + 0.35), "concrete", kind="hard")
    cyl((f, r, u + 0.35), (f, r, u + height), 0.11, "hull_secondary", n=8, kind="round", radius1=0.075)
    box((f - 0.13, r - 0.13, u + 0.4), (f + 0.13, r + 0.13, u + 1.2), "hazard", kind="trim")
    to = Vector((aim[0] - f, aim[1] - r, 0.0))
    reach = to.length
    to.normalize()
    side = Vector((-to[1], to[0], 0.0))
    top = Vector((f, r, u + height))
    bar(top - side * (0.45 * heads), top + side * (0.45 * heads), 0.1, 0.1, "metal_dark", kind="trim")
    down = (to * reach - Vector((0, 0, height))).normalized()
    for i in range(heads):
        centre = top + side * ((i - (heads - 1) / 2) * 0.8) + to * 0.12 + Vector((0, 0, 0.02))
        with placed(centre, forward=down, up=Z):
            box((-0.16, -0.3, -0.22), (0.1, 0.3, 0.22), "hull_secondary", kind="hard")
            box((0.1, -0.26, -0.18), (0.115, 0.26, 0.18), "light_white", kind="raw")
            for k in range(4):
                box((-0.2, -0.24 + k * 0.15, -0.2), (-0.16, -0.2 + k * 0.15, 0.2), "metal_dark", kind="raw")
    for i in range(int((height - 1.6) / 0.4)):
        z = u + 1.4 + i * 0.4
        bar(Vector((f, r, z)) - side * 0.17, Vector((f, r, z)) + side * 0.17, 0.025, 0.025, "metal_bare", kind="raw")
    cbox((f - 0.3, r - 0.3, u), (f + 0.3, r + 0.3, u + 0.35), tag="post")
    cbox((f - 0.1, r - 0.1, u), (f + 0.1, r + 0.1, u + height), tag="post")
    if record:
        note_light(kind_name, top + to * 0.5 - Vector((0, 0, 0.3)), colour=(1.0, 0.96, 0.88), lumens=lumens, radius=radius)


def cone(p):
    f, r, u = p
    box((f - 0.17, r - 0.17, u), (f + 0.17, r + 0.17, u + 0.03), "rubber", kind="raw")
    revolve((f, r, u + 0.03), Z, [(0.0, 0.13), (0.2, 0.09), (0.3, 0.07), (0.5, 0.03)], ["hull_accent", "tarmac_paint", "hull_accent"], n=8, kind="raw")


def ac_unit(lo, hi, rng, slot="hull_primary"):
    """A roof-top air handler: a box with a grille and a fan."""
    box(lo, hi, slot, kind="hard")
    f0, r0, u0 = lo
    f1, r1, u1 = hi
    kit.grille((f0 + 0.08, r0 - 0.012, u0 + 0.1), (f1 - 0.08, r0 + 0.004, u1 - 0.1), 2, pitch=0.07)
    cf, cr, rad = (f0 + f1) / 2, (r0 + r1) / 2, min(f1 - f0, r1 - r0) * 0.36
    cyl((cf, cr, u1 - 0.01), (cf, cr, u1 + 0.05), rad, "metal_dark", n=12, kind="raw")
    cyl((cf, cr, u1 + 0.05), (cf, cr, u1 + 0.062), rad * 0.3, "metal_bare", n=8, kind="raw")
    for i in range(4):
        a = i * math.pi / 2 + 0.4
        bar((cf, cr, u1 + 0.056), (cf + math.cos(a) * rad * 0.9, cr + math.sin(a) * rad * 0.9, u1 + 0.056), 0.09, 0.008, "metal_bare", kind="raw")
    for f in (f0 + 0.05, f1 - 0.11):
        box((f, r0 + 0.05, u0 - 0.06), (f + 0.06, r1 - 0.05, u0), "metal_dark", kind="raw")


def vent_stack(p, height=0.9, radius=0.11, slot="metal_bare"):
    f, r, u = p
    cyl((f, r, u), (f, r, u + height), radius, slot, n=10, kind="raw")
    revolve((f, r, u + height), Z, [(0.0, radius * 0.6), (0.05, radius * 1.7), (0.09, radius * 1.7), (0.2, 0.0)], "metal_dark", n=10, kind="raw")
    cyl((f, r, u), (f, r, u + 0.04), radius * 1.5, "metal_dark", n=10, kind="raw")


def roof_tank(p, radius=0.55, height=1.3, slot="corrugated"):
    f, r, u = p
    for a in range(3):
        ang = a * 2.094
        box((f + math.cos(ang) * radius * 0.7 - 0.04, r + math.sin(ang) * radius * 0.7 - 0.04, u), (f + math.cos(ang) * radius * 0.7 + 0.04, r + math.sin(ang) * radius * 0.7 + 0.04, u + 0.25), "metal_dark", kind="raw")
    revolve((f, r, u + 0.25), Z, [(0.0, radius * 0.9), (0.06, radius), (height * 0.5, radius), (height * 0.5 + 0.02, radius * 1.03), (height * 0.5 + 0.04, radius),
                                  (height - 0.06, radius), (height, radius * 0.8), (height + 0.08, 0.0)], slot, n=14, kind="raw")
    cyl((f, r, u + 0.25 + height), (f, r, u + 0.25 + height + 0.1), 0.12, "metal_dark", n=8, kind="raw")


def ladder(base, height, facing, width=0.42, stand=0.16, cage=False):
    """A ladder up a wall that looks toward `facing`; `base` is the point at its foot on the wall."""
    out = Vector((facing[0], facing[1], 0.0)).normalized()
    side = Vector((-out[1], out[0], 0.0))
    b = Vector(base) + out * stand
    for s in (-1, 1):
        bar(b + side * (s * width / 2), b + side * (s * width / 2) + Z * height, 0.04, 0.05, "metal_bare", kind="raw", up=out)
        for z in (0.4, height - 0.3):
            bar(b + side * (s * width / 2) + Z * z, Vector(base) + side * (s * width / 2) + Z * z, 0.03, 0.03, "metal_dark", kind="raw")
    for i in range(int(height / 0.3)):
        z = 0.3 + i * 0.3
        bar(b - side * (width / 2) + Z * z, b + side * (width / 2) + Z * z, 0.025, 0.025, "metal_bare", kind="raw")
    if cage:
        hoops = int((height - 2.4) / 0.9)
        for i in range(hoops + 1):
            z = 2.4 + i * 0.9
            pts = [b + side * (math.cos(a) * 0.36) + out * (0.02 + math.sin(a) * 0.62) + Z * z for a in [math.pi * k / 6 for k in range(7)]]
            pipe(pts, 0.014, "hazard", n=4, kind="raw")
        for a in (math.pi / 6, math.pi / 2, 5 * math.pi / 6):
            p0 = b + side * (math.cos(a) * 0.36) + out * (0.02 + math.sin(a) * 0.62)
            bar(p0 + Z * 2.4, p0 + Z * (2.4 + hoops * 0.9), 0.02, 0.02, "metal_bare", kind="raw")


def string_lights(p0, p1, sag=0.5, spacing=0.8, bulb="light_warm", record=None):
    """A wire of small lamps hung between two points."""
    p0, p1 = Vector(p0), Vector(p1)
    count = max(4, int((p1 - p0).length / 0.7))
    pts = catenary(p0, p1, sag, count)
    pipe(pts, 0.008, "rubber", n=4, kind="raw")
    bulbs = max(2, int((p1 - p0).length / spacing))
    for i in range(bulbs):
        t = (i + 0.5) / bulbs
        q = p0.lerp(p1, t) - Z * (sag * 4.0 * t * (1.0 - t))
        box((q[0] - 0.012, q[1] - 0.012, q[2] - 0.05), (q[0] + 0.012, q[1] + 0.012, q[2]), "metal_dark", kind="raw")
        ball((q[0], q[1], q[2] - 0.085), 0.045, bulb, n=6, kind="raw")
    if record:
        mid = p0.lerp(p1, 0.5) - Z * (sag + 0.1)
        note_light(record, mid, colour=(1.0, 0.72, 0.38), lumens=5000, radius=12.0)


def awning(back0, back1, front0, front1, strips=8, slots=("canvas_awning", "canvas_light"), valance=0.22, collide=True, poles=True, pole_slot="metal_dark"):
    """A striped canvas awning: its high edge runs back0-back1 (on the wall), its low edge front0-front1."""
    b0, b1, f0, f1 = Vector(back0), Vector(back1), Vector(front0), Vector(front1)
    th = Vector((0, 0, 0.022))
    mid_drop = Vector((0, 0, 0.05))
    for i in range(strips):
        ta, tb = i / strips, (i + 1) / strips
        ba, bb, fa, fb = b0.lerp(b1, ta), b0.lerp(b1, tb), f0.lerp(f1, ta), f0.lerp(f1, tb)
        ma, mb = ba.lerp(fa, 0.5) - mid_drop, bb.lerp(fb, 0.5) - mid_drop
        name = slots[i % len(slots)]
        hexa([ba, bb, bb + th, ba + th, ma, mb, mb + th, ma + th], name, kind="raw")
        hexa([ma, mb, mb + th, ma + th, fa, fb, fb + th, fa + th], name, kind="raw")
        if valance > 0.0:
            out = (fa - ba)
            out.z = 0.0
            out = out.normalized() * 0.02
            drop = valance * (0.75 if i % 2 else 1.0)
            hexa([fa, fb, fb + out, fa + out, fa - Z * drop, fb - Z * drop, fb + out - Z * drop, fa + out - Z * drop], name, kind="raw")
    bar(f0 + th, f1 + th, 0.04, 0.04, pole_slot, kind="raw")
    bar(b0 + th, b1 + th, 0.05, 0.05, pole_slot, kind="raw")
    if poles:
        for q in (f0, f1):
            cyl((q[0], q[1], 0.0 + TOP), (q[0], q[1], q[2]), 0.035, pole_slot, n=8, kind="raw")
            cyl((q[0], q[1], TOP), (q[0], q[1], TOP + 0.03), 0.1, pole_slot, n=8, kind="raw")
            cbox((q[0] - 0.05, q[1] - 0.05, 0.0), (q[0] + 0.05, q[1] + 0.05, q[2]), tag="post")
    if collide:
        chexa([b0 - Z * 0.03, b1 - Z * 0.03, b1 + Z * 0.03, b0 + Z * 0.03, f0 - Z * 0.03, f1 - Z * 0.03, f1 + Z * 0.03, f0 + Z * 0.03], tag="awning")


def sign_board(string, centre, facing, pixel, slot="sign_glow", board="armor_dark", margin=None, both=False, frame="hull_secondary"):
    """Block lettering on a board. `centre` is the middle of the board's bottom edge; it looks along `facing`."""
    margin = pixel * 2 if margin is None else margin
    out = Vector((facing[0], facing[1], 0.0)).normalized()
    right = Vector((out[1], -out[0], 0.0))
    c = Vector(centre)
    half = text_width(string, pixel) / 2 + margin
    high = 7 * pixel + 2 * margin
    with placed(c, forward=right):
        box((-half, -0.04, 0.0), (half, 0.04, high), board, kind="hard")
        for lo, hi in (((-half - 0.04, -0.06, -0.04), (half + 0.04, 0.06, 0.02)), ((-half - 0.04, -0.06, high - 0.02), (half + 0.04, 0.06, high + 0.04)),
                       ((-half - 0.04, -0.06, 0.02), (-half + 0.02, 0.06, high - 0.02)), ((half - 0.02, -0.06, 0.02), (half + 0.04, 0.06, high - 0.02))):
            box(lo, hi, frame, kind="trim")
    text(string, c + out * 0.04 + Z * margin, right, Z, pixel, slot, depth=0.02, sink=0.01)
    if both:
        text(string, c - out * 0.04 + Z * margin, -right, Z, pixel, slot, depth=0.02, sink=0.01)
    return half, high


def cable(points, radius=0.018, slot="rubber", n=5):
    pipe([Vector(p) for p in points], radius, slot, n=n, kind="raw")


def hanging_cable(p0, p1, sag=0.6, radius=0.016, slot="rubber"):
    pipe(catenary(p0, p1, sag, 8), radius, slot, n=4, kind="raw")


def pendant_lamp(p, drop=0.45, record="interior", lumens=9000, radius=9.0, slot="light_warm"):
    """A lamp hung from the ceiling point p."""
    f, r, u = p
    cyl((f, r, u - drop), (f, r, u), 0.012, "metal_dark", n=5, kind="raw")
    revolve((f, r, u - drop - 0.16), Z, [(0.0, 0.2), (0.03, 0.2), (0.16, 0.05), (0.18, 0.0)], "hull_secondary", n=10, kind="raw")
    cyl((f, r, u - drop - 0.2), (f, r, u - drop - 0.16), 0.1, slot, n=8, kind="raw")
    if record:
        note_light(record, (f, r, u - drop - 0.35), colour=(1.0, 0.82, 0.58), lumens=lumens, radius=radius)


def strip_light(lo, hi, record=None, lumens=10000, radius=10.0):
    """A ceiling light strip: a housing with a glowing face on its underside."""
    box(lo, hi, "metal_dark", kind="trim")
    box((lo[0] + 0.03, lo[1] + 0.03, lo[2] - 0.006), (hi[0] - 0.03, hi[1] - 0.03, lo[2] + 0.01), "light_white", kind="raw")
    if record:
        note_light(record, ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] - 0.25), colour=(1.0, 0.95, 0.85), lumens=lumens, radius=radius)


def wheel(centre, axis, radius=0.3, width=0.2):
    c, a = Vector(centre), Vector(axis).normalized()
    revolve(c - a * (width / 2), a, [(0.0, radius * 0.86), (width * 0.12, radius), (width * 0.88, radius), (width, radius * 0.86)], "rubber", n=12, kind="raw")
    cyl(c - a * (width / 2 + 0.01), c + a * (width / 2 + 0.01), radius * 0.5, "metal_bare", n=8, kind="raw")


# ----------------------------------------------------------------------------------------------
# Furniture, built in a local frame: X runs along the piece, Y from its back (0, against a wall) to
# its front, Z up from the floor.
# ----------------------------------------------------------------------------------------------

GOODS = ("hull_secondary", "cargo_teal", "cargo_rust", "canvas_light", "wood", "hull_accent", "hull_primary")
BOTTLES = ("glass", "hull_accent", "plant_dark", "metal_bare", "produce", "cargo_teal")


def shelving(length, depth, height, levels, rng, goods="boxes", frame="metal_dark", board="wood", collide=True, fill=0.75):
    for x in ([0.0, length - 0.04] + ([length / 2 - 0.02] if length > 3.0 else [])):
        box((x, 0.0, 0.0), (x + 0.04, depth, height), frame, kind="trim")
    box((0.04, 0.0, 0.05), (length - 0.04, 0.015, height), "interior_dark", kind="raw")
    for k in range(levels + 1):
        z = 0.1 + (height - 0.14) * k / levels
        box((0.02, 0.01, z), (length - 0.02, depth - 0.01, z + 0.03), board, kind="trim")
        if k == levels:
            break
        room = (height - 0.14) / levels - 0.06
        x = 0.1
        while x < length - 0.35:
            if rng.random() > fill or (length > 3.0 and abs(x - length / 2) < 0.2):
                x += rng.uniform(0.2, 0.45)
                continue
            if goods == "bottles":
                rad = rng.uniform(0.032, 0.045)
                tall = min(room - 0.02, rng.uniform(0.2, 0.3))
                slot = rng.choice(BOTTLES)
                for y in (depth * 0.35, depth * 0.72):
                    revolve((x + rad, y, z + 0.03), Z, [(0.0, rad), (tall * 0.62, rad), (tall * 0.76, rad * 0.38), (tall, rad * 0.38)], slot, n=6, kind="raw")
                x += rad * 2 + rng.uniform(0.015, 0.06)
            elif goods == "parts" and rng.random() < 0.45:
                rad = rng.uniform(0.07, min(0.16, room / 2))
                wide = rng.uniform(0.12, 0.3)
                cyl((x, depth * 0.5, z + 0.03 + rad), (x + wide, depth * 0.5, z + 0.03 + rad), rad, rng.choice(("metal_bare", "metal_dark", "hull_secondary", "rust")), n=10, kind="raw")
                x += wide + rng.uniform(0.04, 0.15)
            else:
                wide = rng.uniform(0.2, 0.48)
                tall = min(room, rng.uniform(0.14, 0.34))
                box((x, depth * 0.18, z + 0.03), (x + wide, depth * 0.92, z + 0.03 + tall), rng.choice(GOODS if goods != "parts" else ("hull_secondary", "metal_dark", "hull_accent", "cargo_teal")), kind="trim")
                x += wide + rng.uniform(0.03, 0.14)
    if collide:
        cbox((0.0, 0.0, 0.0), (length, depth, height), tag="prop")


def workbench(length, rng, depth=0.78, collide=True):
    box((0.0, 0.0, 0.86), (length, depth, 0.93), "wood", kind="hard")
    box((0.0, depth - 0.03, 0.8), (length, depth + 0.012, 0.93), "metal_dark", kind="trim")
    for x in (0.03, length / 2 - 0.03, length - 0.09):
        for y in (0.04, depth - 0.1):
            box((x, y, 0.0), (x + 0.06, y + 0.06, 0.86), "metal_dark", kind="trim")
    box((0.06, 0.06, 0.2), (length - 0.06, depth - 0.06, 0.23), "metal_dark", kind="trim")
    # Drawers at one end.
    box((length - 0.75, 0.05, 0.26), (length - 0.1, depth - 0.02, 0.84), "hull_accent", kind="hard")
    for k in range(4):
        z = 0.29 + k * 0.14
        box((length - 0.72, depth - 0.02, z), (length - 0.13, depth - 0.005, z + 0.115), "hull_accent", kind="trim")
        box((length - 0.55, depth - 0.005, z + 0.045), (length - 0.3, depth + 0.012, z + 0.065), "metal_bare", kind="raw")
    # A vise, a toolbox, parts, a work lamp.
    box((0.35, depth - 0.25, 0.93), (0.6, depth - 0.02, 1.0), "metal_dark", kind="trim")
    box((0.38, depth - 0.12, 1.0), (0.57, depth - 0.07, 1.12), "metal_dark", kind="trim")
    box((0.38, depth + 0.0, 1.0), (0.57, depth + 0.05, 1.12), "metal_dark", kind="trim")
    cyl((0.475, depth - 0.07, 1.04), (0.475, depth + 0.2, 1.04), 0.014, "metal_bare", n=6, kind="raw")
    box((1.1, 0.12, 0.93), (1.65, 0.42, 1.14), "hull_accent", kind="hard")
    pipe([(1.2, 0.27, 1.14), (1.2, 0.27, 1.22), (1.55, 0.27, 1.22), (1.55, 0.27, 1.14)], 0.012, "metal_bare", n=5, kind="raw")
    box((1.1, 0.12, 1.03), (1.65, 0.425, 1.045), "metal_dark", kind="raw")
    x = 2.0
    while x < length - 1.0:
        roll = rng.random()
        if roll < 0.4:
            rad = rng.uniform(0.05, 0.11)
            cyl((x, depth * 0.45, 0.93), (x, depth * 0.45, 0.93 + rng.uniform(0.06, 0.2)), rad, rng.choice(("metal_bare", "metal_dark", "rust")), n=10, kind="raw")
        elif roll < 0.75:
            box((x - 0.12, depth * 0.3, 0.93), (x + 0.14, depth * 0.3 + 0.2, 0.93 + rng.uniform(0.05, 0.15)), rng.choice(("hull_secondary", "metal_dark", "cargo_teal")), kind="trim")
        else:
            bar((x - 0.15, depth * 0.6, 0.94), (x + 0.15, depth * 0.72, 0.94), 0.03, 0.012, "metal_bare", kind="raw")
            bar((x - 0.05, depth * 0.4, 0.94), (x + 0.2, depth * 0.35, 0.94), 0.02, 0.02, "hull_accent", kind="raw")
        x += rng.uniform(0.4, 0.7)
    cyl((length * 0.5, 0.1, 0.93), (length * 0.5, 0.1, 1.35), 0.015, "metal_dark", n=5, kind="raw")
    bar((length * 0.5, 0.1, 1.35), (length * 0.5 + 0.3, 0.35, 1.5), 0.02, 0.02, "metal_dark", kind="raw")
    box((length * 0.5 + 0.24, 0.3, 1.44), (length * 0.5 + 0.4, 0.44, 1.5), "hull_secondary", kind="trim")
    box((length * 0.5 + 0.26, 0.32, 1.432), (length * 0.5 + 0.38, 0.42, 1.44), "light_white", kind="raw")
    if collide:
        cbox((0.0, 0.0, 0.0), (length, depth, 0.93), tag="prop")


def pegboard(length, rng, low=1.2, high=2.15):
    """A tool board on the wall above a bench."""
    box((0.0, 0.0, low), (length, 0.02, high), "interior_dark", kind="trim")
    x = 0.15
    while x < length - 0.2:
        roll = rng.random()
        z = rng.uniform(low + 0.45, high - 0.1)
        if roll < 0.35:      # a spanner
            box((x, 0.02, z - 0.35), (x + 0.035, 0.032, z), "metal_bare", kind="raw")
            box((x - 0.02, 0.02, z), (x + 0.055, 0.032, z + 0.05), "metal_bare", kind="raw")
        elif roll < 0.6:     # a hammer
            box((x, 0.02, z - 0.32), (x + 0.03, 0.045, z), "wood", kind="raw")
            box((x - 0.05, 0.02, z), (x + 0.08, 0.06, z + 0.05), "metal_dark", kind="raw")
        elif roll < 0.8:     # a power tool
            box((x - 0.02, 0.02, z - 0.1), (x + 0.2, 0.08, z), "hull_accent", kind="trim")
            box((x + 0.03, 0.02, z - 0.26), (x + 0.09, 0.07, z - 0.1), "metal_dark", kind="raw")
            cyl((x + 0.2, 0.05, z - 0.05), (x + 0.3, 0.05, z - 0.05), 0.012, "metal_bare", n=5, kind="raw")
            x += 0.2
        else:                # a coil of cable
            revolve((x + 0.1, 0.02, z - 0.12), (0, 1, 0), [(0.0, 0.07), (0.0, 0.12), (0.035, 0.12), (0.035, 0.07)], "rubber", n=10, kind="raw", loop=True)
            x += 0.12
        x += rng.uniform(0.14, 0.26)


def tool_chest(collide=True):
    box((0.0, 0.0, 0.12), (0.9, 0.5, 1.0), "hull_accent", kind="hard")
    for k in range(5):
        z = 0.17 + k * 0.16
        box((0.03, 0.5, z), (0.87, 0.512, z + 0.135), "hull_accent", kind="trim")
        box((0.25, 0.512, z + 0.055), (0.65, 0.53, z + 0.075), "metal_bare", kind="raw")
    box((-0.01, -0.01, 1.0), (0.91, 0.51, 1.03), "metal_dark", kind="trim")
    for x in (0.1, 0.8):
        for y in (0.08, 0.42):
            wheel((x, y, 0.06), (1, 0, 0), radius=0.06, width=0.04)
    if collide:
        cbox((0.0, 0.0, 0.0), (0.9, 0.5, 1.03), tag="prop")


def dish(centre, aim, diameter, slot="tarmac_paint", mount=None):
    """A dish antenna looking along `aim`."""
    d = diameter
    c, a = Vector(centre), Vector(aim).normalized()
    revolve(c, a, [(0.0, 0.06), (0.05 * d, 0.27 * d), (0.13 * d, 0.42 * d), (0.22 * d, 0.5 * d),
                   (0.235 * d, 0.5 * d), (0.15 * d, 0.42 * d), (0.07 * d, 0.27 * d), (0.02 * d, 0.06)],
            ["hull_secondary"] * 3 + ["metal_dark"] + [slot] * 3 + ["metal_dark"], n=16, kind="raw", loop=True)
    cyl(c + a * 0.02, c + a * (0.42 * d), 0.02, "metal_bare", n=5, kind="raw")
    cyl(c + a * (0.4 * d), c + a * (0.48 * d), 0.05, "metal_dark", n=6, kind="raw")
    cyl(c - a * 0.25, c + a * 0.01, 0.09, "hull_secondary", n=8, kind="raw")
    if mount is not None:
        bar(c - a * 0.2, Vector(mount), 0.07, 0.07, "metal_dark", kind="raw")
