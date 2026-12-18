"""The six outfits: practical frontier and spacer civilian wear, built over a fitted figure with
the toolkit in people_cloth.py. Each outfit function dresses one figure and returns the meshes;
`dress` also works out which of the body's skin is covered (and so removed)."""

import math

import numpy as np

import people_cloth as cl
from people_mesh import (Mesh, Surface, X, Y, Z, box, bump, cylinder, disc, grid_faces, join, lerp, loft, orient_outward, perpendiculars,
                         resample, ring, smooth_path, smoothstep, solidify, tube, unit, value_noise)

BIG = 9.0
FRONT = np.array((0.0, -1.0, 0.0))


class Outfit:
    def __init__(self, fig, slots, spec, log):
        self.fig, self.slots, self.spec, self.log = fig, slots, spec, log
        self.wardrobe = cl.Wardrobe(fig)
        self.hidden = np.zeros(len(fig.v), bool)
        self.extra = {}
        self.notes = []

    def add(self, mesh):
        return self.wardrobe.add(mesh)

    def cover(self, field, margin=0.014):
        self.hidden |= field > margin

    def register(self, name, field):
        """Makes a garment's cut known to every garment built after (to hide what it covers)."""
        self.fig.mesh.a["g_" + name] = field
        return field


def combine(cuts):
    field = None
    for values in cuts.values():
        field = values if field is None else np.minimum(field, values)
    return field


def finish(garment, depth=0.003, keep=("w", "c"), hide=()):
    """Gives a shell its edge thickness, drops what outer garments cover (hide = [(name of the
    outer garment, margin)]) and the working attributes."""
    normals = garment.a["n"]
    out = garment.rim(depth, normals=normals, lip=0.004)
    for name, margin in hide:
        out = cl.hide_under(out, "g_" + name, margin)
    for key in list(out.a):
        if key not in keep:
            del out.a[key]
    return out


# ----------------------------------------------------------------------------------------------
# Shared garments.
# ----------------------------------------------------------------------------------------------

def trousers(o, slot, hem=1.93, offset=0.006, loose=1.06, knee=0.085, ankle=0.078, waist=None, stack=0.0025, knee_fold=0.004,
             knee_patch=None, crease=0.0, seed=10, cover=True, rise=0.012, fly=True, tuck=None,
             triangles=6800):
    """Trousers from the waist to `hem` along the legs (2 = ankle). knee/ankle: least radius of
    the leg at the knee and at the hem (metres, for a figure of the mannequin's size)."""
    fig = o.fig
    s = fig.s
    waist = fig.z["belt"] + rise if waist is None else waist
    cuts = {"waist": fig.below(waist), "hem_l": fig.leg_before(hem, "l"), "hem_r": fig.leg_before(hem, "r"), "arms": fig.not_arms()}
    field = o.register("trousers", combine(cuts))
    thick = offset + 0.004 * smoothstep(1.2, 1.9, np.maximum(fig.F["leg_t_l"], fig.F["leg_t_r"]))
    g = cl.shell(fig, cuts, thick, slot, relax=2)
    for side in "lr":
        thigh = radial_at(fig, "leg", side, 0.25)
        least = lambda t, thigh=thigh: np.interp(t, (0.2, 1.0, hem), (thigh * 0.9, knee * s, ankle * s))
        cl.widen_limb(g, fig, "leg", side, loose, least, t_range=(0.25, 2.0))
    cl.relax_shell(g, 3)
    for side, k in (("l", 0), ("r", 1)):
        cl.fold_limb(g, fig, "leg", side, 1.02, 0.30, knee_fold, 0.034, seed + k, around=(Y, 0.55))
        cl.fold_limb(g, fig, "leg", side, 0.10, 0.22, knee_fold * 0.8, 0.040, seed + 4 + k, around=(FRONT, 0.7))
        if stack:
            cl.fold_limb(g, fig, "leg", side, hem - 0.11, 0.20, stack, 0.031, seed + 8 + k, around=(FRONT, 0.65))
    crotch = np.array((0.0, -0.03 * s, fig.z["crotch"]))
    rel = g.v - crotch
    angle = np.arctan2(rel[:, 2], np.abs(rel[:, 0]) + 1e-6)
    dist = np.linalg.norm(rel, axis=1)
    cl.fold_field(g, angle * 3.2, bump(dist, 0.09 * s, 0.09 * s) * (g.v[:, 1] < 0.02) * (g.a["trunk"] < 0.9), 0.0030, seed + 12)
    cl.crumple(g, 0.0010, 0.04, seed)
    if tuck is not None:
        # tucked into boots: the cloth is drawn in close to the leg before it reaches the boot top
        t = np.maximum(g.a["leg_t_l"] * (g.a["leg_l"] > 0.5), g.a["leg_t_r"] * (g.a["leg_r"] > 0.5))
        close = smoothstep(tuck - 0.13, tuck - 0.01, t)
        g.v = lerp(g.v, g.a["body"] + g.a["n"] * 0.0022, close[:, None])
    cl.start_colour(g, 0.035, seed)
    cl.shade_folds(g)
    # dirt at knees and hems
    t = np.maximum(g.a["leg_t_l"] * (g.a["leg_l"] > 0.5), g.a["leg_t_r"] * (g.a["leg_r"] > 0.5))
    grime = 0.30 * bump(t, 1.03, 0.16) * (g.a["front"] > 0.2) + 0.40 * smoothstep(hem - 0.35, hem, t)
    cl.darken(g, grime * (0.55 + 0.45 * value_noise(g.v, 0.025, seed + 20)), (0.62, 0.58, 0.52))
    g = cl.reduce(g, triangles)
    if tuck is None:
        g = cl.trim(g, fig, leg_hem=hem)
    # seams down the outside and inside of each leg, the fly, the waistband
    shade = (0.66, 0.66, 0.66)
    for side, sign in (("l", 1.0), ("r", -1.0)):
        foot, dist = cl.radial(g.v, cl.limb_axis(fig, "leg", side))
        on = (g.a["leg_" + side] > 0.5) & (g.a["leg_t_" + side] > 0.10)
        o.add(cl.welt(g, g.v[:, 1] - foot[:, 1] - 0.004, slot, where=on, colour=shade))
    if crease:
        for side in "lr":
            foot, dist = cl.radial(g.v, cl.limb_axis(fig, "leg", side))
            on = (g.a["leg_" + side] > 0.5) & (g.a["front"] > 0.3) & (g.a["leg_t_" + side] > 0.3)
            g.v = g.v + g.a["n"] * (crease * bump(g.v[:, 0] - foot[:, 0], 0.0, 0.012) * on)[:, None]
    if fly:
        on = (g.v[:, 1] < -0.02) & (g.v[:, 2] > fig.z["crotch"] + 0.035) & (g.a["trunk"] > 0.4) & (g.a["cut_waist"] > 0.03)
        o.add(cl.welt(g, g.v[:, 0] - 0.017 * s, slot, where=on, colour=shade))
    o.add(cl.welt(g, waist - 0.036 - g.v[:, 2], slot, where=g.a["trunk"] > 0.5, colour=shade))
    if knee_patch is not None:
        t = np.maximum(g.a["leg_t_l"] * g.a["leg_l"], g.a["leg_t_r"] * g.a["leg_r"])
        fld = np.minimum(0.17 - np.abs(t - 1.0), (g.a["front"] + 0.05) * 0.25) * 0.35
        cl.tint_inside(g, fld, knee_patch)
        o.add(cl.welt(g, fld, slot, colour=shade, double=0.006))
    out = finish(g, 0.0035)
    o.add(out)
    if cover:
        o.cover(field)
    return out


def radial_at(fig, limb, side, t):
    """Mean distance of the skin from a limb's bone at measure t."""
    key = ("arm_t_" if limb == "arm" else "leg_t_") + side
    region = fig.F[("arm_" if limb == "arm" else "leg_") + side] > 0.5
    near = region & (np.abs(fig.F[key] - t) < 0.05)
    foot, dist = cl.radial(fig.v[near], cl.limb_axis(fig, limb, side))
    return float(dist.mean()) if near.any() else 0.06


def top(o, name, slot, neck=0.006, hem=None, sleeve=1.92, offset=0.005, opening=None, loose=1.08, upper=0.0, wrist=0.0, hang_from=None,
        straight=1.0, flare=0.0, elbow=0.004, waist_fold=0.003, seed=30, legs=False, shoulder_seam=True, back_seam=False, cover=True,
        v_neck=None, relax=3, armhole=None, triangles=9000):
    """A shirt, jacket or coat body: from the neck (cut `neck` metres below the collar line) to
    `hem` (a height) and along the arms to `sleeve` (1 = elbow, 2 = wrist). opening = (half
    width, z_top, widen): a gap down the front that is `half width` wide and opens into a V above
    z_top (None = closed front). upper/wrist: least radius of the sleeve at shoulder and cuff.
    armhole = t: sleeveless, cut round the shoulder there. Returns the unfinished shell."""
    fig = o.fig
    s = fig.s
    hem = fig.z["belt"] + 0.02 if hem is None else hem
    cuts = {"neck": fig.below_collar(neck), "hem": fig.above(hem)}
    if armhole is None:
        cuts["cuff_l"], cuts["cuff_r"] = fig.arm_before(sleeve, "l"), fig.arm_before(sleeve, "r")
    else:
        cuts["cuff_l"], cuts["cuff_r"] = fig.arm_before(armhole, "l"), fig.arm_before(armhole, "r")
    if legs:
        cuts["legs"] = fig.not_legs()
    if opening is not None:
        cuts["front"] = fig.front_gap(opening[0], opening[1], opening[2])
    if v_neck is not None:
        depth, width = v_neck
        tip = fig.z["neck"] - depth
        x = np.abs(fig.v[:, 0])
        wedge = (fig.v[:, 2] - tip) * (width / depth) - x                     # positive inside the V
        is_front = (fig.v[:, 1] < 0.0) & (fig.F["trunk"] > 0.3)
        cuts["vneck"] = np.where(is_front, -wedge * 0.7, BIG)
    field = o.register(name, combine(cuts))
    g = cl.shell(fig, cuts, offset, slot, relax=relax)
    if armhole is None:
        for side in "lr":
            shoulder = radial_at(fig, "arm", side, 0.3)
            least = None
            if upper or wrist:
                least = lambda t, shoulder=shoulder: np.interp(t, (0.15, 0.6, sleeve), (shoulder, max(upper * s, shoulder * 0.9), wrist * s if wrist else 0.0))
            cl.widen_limb(g, fig, "arm", side, loose, least, t_range=(0.2, 2.0))
    if hang_from is not None:
        cl.hang(g, fig, hang_from, flare=flare, straight=straight)
    cl.relax_shell(g, 2)
    if armhole is None:
        for side, k in (("l", 0), ("r", 1)):
            if sleeve > 1.2 and elbow:
                cl.fold_limb(g, fig, "arm", side, 1.0, 0.30, elbow, 0.030, seed + k, around=(unit(FRONT + Z * 0.6), 0.6))
                cl.fold_limb(g, fig, "arm", side, sleeve - 0.14, 0.22, elbow * 0.7, 0.024, seed + 2 + k)
            if elbow:
                cl.fold_limb(g, fig, "arm", side, 0.12, 0.2, elbow * 0.8, 0.034, seed + 4 + k, around=(-Z, 0.8))
    if waist_fold:
        zz = g.v[:, 2]
        envelope = bump(zz, hem + 0.085 * s, 0.075 * s) * (g.a["trunk"] > 0.5)
        cl.fold_field(g, zz / 0.030 + 0.6 * np.sin(np.arctan2(g.v[:, 1], g.v[:, 0]) * 3.0), envelope, waist_fold, seed + 6)
    cl.crumple(g, 0.0008, 0.045, seed)
    cl.start_colour(g, 0.03, seed)
    cl.shade_folds(g)
    g = cl.reduce(g, triangles)
    g = cl.trim(g, fig, hem=hem, sleeve=sleeve if armhole is None else None)
    shade = (0.66, 0.66, 0.66)
    if shoulder_seam:
        top_of_shoulder = (g.a["n"][:, 2] > 0.35) & (g.v[:, 2] > fig.z["armpit"]) & (g.a["trunk"] > 0.2) & (g.a["cut_neck"] > 0.006)
        line = fig.head("clavicle_l")[1] + 0.012 * s
        o.add(cl.welt(g, g.v[:, 1] - line - 0.02 * np.abs(g.v[:, 0]), slot, where=top_of_shoulder, colour=shade))
        if armhole is None:
            reach = abs(fig.head("upperarm_l")[0]) - 0.022 * s
            near = (g.v[:, 2] > fig.z["armpit"] - 0.03 * s) & (np.maximum(g.a["arm_t_l"], g.a["arm_t_r"]) < 0.55)
            o.add(cl.welt(g, np.abs(g.v[:, 0]) - reach, slot, where=near, colour=shade))
    if back_seam:
        o.add(cl.welt(g, g.v[:, 0], slot, where=(g.v[:, 1] > 0.0) & (g.a["trunk"] > 0.5), colour=shade))
    if cover:
        o.cover(field)
    return g, field


def knit_band(o, garment, cut, slot, width, thick=0.0045, spacing=0.014, up=None, colour=(1.0, 1.0, 1.0), inset=0.4,
              rib=0.25, which=0, flat=False):
    """A ribbed knitted band (cuff, waistband, neckband) along the edge a cut made."""
    runs = cl.edge_runs(garment, cut)
    if len(runs) <= which:
        return None
    run, is_closed = runs[which]
    path, normals, weights, t = cl.path_of(garment, run, is_closed, spacing, smooth=3)
    if flat:
        normals = unit(normals * np.array((1.0, 1.0, 0.0)))
    profile = np.array([(-width * inset, -0.002), (-width * inset, thick * 0.8), (-width * inset * 0.3, thick), (width * (1 - inset) * 0.7, thick),
                        (width * (1 - inset), thick * 0.6), (width * (1 - inset), -0.002)])
    mesh = cl.sweep(path, normals, weights, profile, slot, closed=is_closed, up=up, angle=70.0, colour=colour)
    return cl.ribbed(mesh, len(path), len(profile), is_closed, rib)


def patch_pocket(o, centre, across, up, width, height, slot, flap=True, button_slot=None, thick=0.0028, bulge=0.004, toward=None,
                 colour=(0.93, 0.93, 0.93), pleat=False):
    """A patch pocket with a flap, lying on the clothes at `centre`."""
    wd = o.wardrobe
    parts = []
    across, up = unit(across), unit(up)
    pts, nrm, wts = wd.patch(centre, across, up, width, height, 5, 6, toward)
    body = cl.slab(pts, nrm, wts, slot, thick, bulge=bulge, colour=colour)
    parts.append(body)
    if flap:
        flap_h = height * 0.30
        pts, nrm, wts = wd.patch(np.asarray(centre) + up * (height * 0.5 - flap_h * 0.35), across, up, width * 1.06, flap_h, 5, 3, toward)
        parts.append(cl.slab(pts, nrm, wts, slot, thick + 0.0035 + bulge * 0.5, colour=tuple(c * 0.93 for c in colour)))
        if button_slot is not None:
            mid = pts[1, 2] + nrm[1, 2] * (thick + 0.0035 + bulge * 0.5)
            b = disc(mid, nrm[1, 2], 0.005, 0.002, n=8, slot=button_slot, dome=0.3)
            parts.append(cl.carried(b, wts[1, 2]))
    return join(parts)


def zip_line(o, garment, cut, slot, width=0.006, teeth=True):
    """A zip along an edge: a narrow raised tape with teeth shaded in, and a pull."""
    runs = cl.edge_runs(garment, cut)
    parts = []
    for run, closed in runs[:2]:
        if len(run) < 6:
            continue
        path, normals, weights, t = cl.path_of(garment, run, closed, 0.008)
        profile = np.array([(-width, 0.0), (-width, 0.0028), (0.001, 0.0034), (0.001, 0.0)])
        mesh = cl.sweep(path, normals, weights, profile, slot, closed=False, up=None, angle=40.0)
        if abs(mesh.v[:, 0]).mean() > abs(path[:, 0]).mean():
            mesh = cl.sweep(path, normals, weights, profile, slot, closed=False, up=None, angle=40.0, flip_side=True)
        if teeth:
            c = mesh.a["c"].astype(float)
            rows = np.arange(len(path) * 4) // 4
            c[:len(path) * 4] *= (0.30 + 0.35 * (rows % 2))[:, None]
            mesh.a["c"] = c.astype(np.float32)
        parts.append(mesh)
    return join(parts) if parts else None


def zip_closed(o, z0, z1, slot, pull_slot=None, width=0.0038):
    """A closed zip straight up the front from z0 to z1: tape, teeth, and the pull at the top."""
    count = max(6, int((z1 - z0) / 0.008))
    zs = np.linspace(z0, z1, count)
    origin = np.stack((np.zeros(count), np.full(count, -0.5), zs), axis=1)
    hit, normals, weights, ok = o.wardrobe.drop(origin, Y, 0.7)
    if not ok.all():
        return None
    hit = smooth_path(hit, 2)
    profile = np.array([(-width, 0.0), (-width, 0.0016), (-0.0012, 0.0030), (0.0012, 0.0030), (width, 0.0016), (width, 0.0)])
    mesh = cl.sweep(hit, unit(smooth_path(normals, 2)), weights, profile, slot, angle=40.0)
    c = mesh.a["c"].astype(float)
    rows = np.arange(count * 6) // 6
    column = np.arange(count * 6) % 6
    c[:count * 6] *= np.where((column == 2) | (column == 3), 0.30 + 0.35 * (rows % 2), 0.22)[:, None]
    mesh.a["c"] = c.astype(np.float32)
    parts = [mesh]
    top_point, top_normal = hit[-1], unit(normals[-1])
    parts.append(cl.carried(box(top_point + top_normal * 0.004, X, Z, top_normal, 0.0045, 0.006, 0.0022, slot), weights[-1]))
    if pull_slot is not None:
        parts.append(cl.carried(box(top_point + top_normal * 0.0045 - Z * 0.016, X, Z, top_normal, 0.0035, 0.011, 0.0012, pull_slot), weights[-1]))
    return join(parts)


def laced_boots(o, slot, sole_slot, lace_slot, metal_slot, top=1.70, sole=None, laces=6, thickness=0.005, cuff=0.008, toe_cap=True,
                triangles=1500):
    fig = o.fig
    sole = o.spec.get("sole", 0.022) if sole is None else sole
    for side in "lr":
        o.add(cl.boot(fig, side, slot, sole_slot, top=top, thickness=thickness, sole=sole, lace_slot=lace_slot, metal_slot=metal_slot,
                      laces=laces, cuff=cuff, toe_cap=toe_cap, triangles=triangles, colour_seed=3 if side == "l" else 5))
        t = fig.F["leg_t_" + side]
        o.hidden |= (fig.F["leg_" + side] > 0.5) & (t > top + 0.04)


def rolled_cuff(o, garment, cut, slot, width=0.045, thick=0.008, which=0, colour=(0.93, 0.93, 0.93)):
    """A rolled-up sleeve end: a thick band of turns along the sleeve's cut edge."""
    runs = cl.edge_runs(garment, cut)
    if len(runs) <= which:
        return None
    run, closed = runs[which]
    path, normals, weights, t = cl.path_of(garment, run, closed, 0.016)
    centre = path.mean(axis=0)
    profile = cl.roll_profile(width, thick, 2)
    # across should run up the arm (away from the hand): toward the shoulder side
    return cl.sweep(path, normals, weights, profile + np.array((width * 0.42, 0.0)), slot, closed=closed, angle=180.0, colour=colour,
                    up=o.fig.head("upperarm_l" if centre[0] > 0 else "upperarm_r") - centre)


def collar(o, garment, slot, stand=0.028, fall=0.040, spread=0.012, spacing=0.010, points=1.25, colour=(0.96, 0.96, 0.96), kind="fold",
           thick=0.003, lean=0.005, ends=0.10):
    """A collar along the garment's neck edge: "fold" = stand and fall (a shirt or jacket collar,
    its points longer at the front), "stand" = a stand-up band."""
    runs = cl.edge_runs(garment, "neck")
    if not runs:
        return None
    run, closed = runs[0]
    path, normals, weights, t = cl.path_of(garment, run, closed, spacing, smooth=2)
    n = len(path)
    if kind == "stand":
        # a stand-up collar rises round the neck's own axis, whatever way the cloth under it faces
        fig = o.fig
        axis = 0.5 * (fig.collar_front + fig.collar_back)
        normals = unit(smooth_path(unit((path - axis) * np.array((1.0, 1.0, 0.0))), 2, closed))
    if kind == "stand":
        profile = cl.stand_profile(stand, thick, lean)
        if not closed:
            profile = cl.taper_profile(profile, t, 0.04, 0.55)
        return cl.sweep(path, normals, weights, profile, slot, closed=closed, up=Z, angle=60.0, colour=colour)
    profiles = np.empty((n, 12, 2))
    for i in range(n):
        u = t[i]
        front = 1.0 if closed else abs(2.0 * u - 1.0)                       # 1 at the front ends, 0 at the back of the neck
        if closed:
            front = abs(math.cos(math.pi * u))
        length = fall * (1.0 + (points - 1.0) * front ** 2.0)
        profiles[i] = cl.collar_profile(stand * (1.0 - 0.25 * front), length, lean, thick, spread * (1.0 - 0.35 * front))
    return cl.sweep(path, normals, weights, profiles, slot, closed=closed, up=Z, angle=60.0, colour=colour)


def skirt(o, garment, cut, slot, length, flare=0.10, rows=9, spacing=0.016, waves=0.0, thick=0.003, seed=0, split_back=False):
    """Cloth hanging on below a garment's hem (the tails of a coat): strips straight down from the
    hem edge, widening by `flare` metres a metre, weighted to the hips and thighs they hang by."""
    fig = o.fig
    out = []
    surface = fig.surface()
    for run, closed in cl.edge_runs(garment, cut):
        if len(run) < 6:
            continue
        path, normals, weights, t = cl.path_of(garment, run, closed, spacing, smooth=2)
        n = len(path)
        outward = unit(normals * np.array((1.0, 1.0, 0.0)))
        grid = np.empty((rows, n, 3))
        wgrid = np.empty((rows, n, weights.shape[1]))
        fractions = np.concatenate(((0.0, 0.035), np.linspace(0.10, 1.0, rows - 2)))
        for r in range(rows):
            f = fractions[r]
            drop = length * f
            ripple = waves * f * np.sin(t * 2.0 * math.pi * 7.0 + seed)
            grid[r] = path + outward * (flare * drop + ripple)[:, None]
            grid[r, :, 2] = path[:, 2] - drop
            hits, faces, _ = surface.nearest(grid[r] - outward * 0.02)
            under = surface.read("w", hits, faces)
            wgrid[r] = lerp(weights, under, min(1.0, f * 2.0))
        sheet = Mesh(grid.reshape(-1, 3), grid_faces(rows, n, close_cols=closed), slot, 62.0)
        flat_normals = np.tile(outward, (rows, 1))
        if (sheet.face_normals() * flat_normals[sheet.f[:, 0]]).sum() < 0.0:
            sheet.flip()
        sheet.a["w"] = wgrid.reshape(rows * n, -1).astype(np.float32)
        sheet.a["n"] = flat_normals
        shade = 1.0 - 0.05 * (0.5 + 0.5 * value_noise(sheet.v, 0.05, seed))
        if waves:
            shade = shade * (1.0 - 0.18 * np.tile(0.5 - 0.5 * np.sin(t * 2.0 * math.pi * 7.0 + seed), rows) * np.repeat(np.linspace(0, 1, rows), n))
        shade = shade * (1.0 - 0.25 * smoothstep(0.45, 0.0, sheet.v[:, 2]) * (0.5 + 0.5 * value_noise(sheet.v, 0.03, seed + 3)))
        shade = shade * (1.0 - 0.22 * np.repeat(1.0 - smoothstep(0.0, 0.12, fractions), n))
        sheet.a["c"] = np.repeat(shade[:, None], 3, axis=1).astype(np.float32)
        sheet.a["skip_ao"] = np.ones(len(sheet.v), np.float32)
        # the top row sits under the garment's own hem edge
        solid = solidify(sheet, thick, normals=flat_normals)
        del solid.a["n"]
        out.append(solid)
    return join(out) if out else None


# ----------------------------------------------------------------------------------------------
# The outfits.
# ----------------------------------------------------------------------------------------------

def pilot(o):
    """Flight jacket over a shirt, sturdy trousers tucked into boots, a belt with a holster plate
    on the right hip."""
    fig, S = o.fig, o.slots
    s, z = fig.s, fig.z
    trousers(o, S("trousers"), hem=1.74, offset=0.007, loose=1.10, knee=0.083, ankle=0.070, stack=0.0, knee_patch=(0.80, 0.80, 0.80),
             seed=12, tuck=1.62, triangles=6800)
    zip_top = z["chest"] + 0.015 * s
    hem = z["belt"] + 0.035 * s
    jacket, jacket_field = top(o, "jacket", S("jacket"), neck=0.002, hem=hem, sleeve=1.90, offset=0.010,
                               opening=(0.0, zip_top, 0.34), loose=1.14, upper=0.064, wrist=0.046, hang_from=z["chest"], straight=0.97,
                               elbow=0.0055, waist_fold=0.005, seed=40, back_seam=False, triangles=9200)
    # shirt: only its neck and the V of the half-open jacket show
    shirt, shirt_field = top(o, "shirt", S("shirt"), neck=0.012, hem=z["belt"] - 0.04, sleeve=0.6, offset=0.0035, loose=1.0, elbow=0.0,
                             waist_fold=0.0, seed=31, shoulder_seam=False, triangles=3000)
    band = knit_band(o, shirt, "neck", S("shirt"), 0.014, 0.0035, up=Z, colour=(0.90, 0.90, 0.90), inset=0.25, rib=0.0)
    o.add(finish(shirt, 0.002, hide=(("jacket", 0.02), ("trousers", 0.01))))
    o.add(band)
    # an accent stripe round each upper arm, the shoulder yoke a shade darker
    for side in "lr":
        stripe = 0.045 - np.abs(cl.limb_t(fig, "arm", side, jacket.v) - 0.52) - (1.0 - jacket.a["arm_" + side]) * 0.5
        jacket = cl.panel(jacket, stripe * 0.25, slot=S("accent"))
    yoke = lerp(-0.05, jacket.v[:, 2] - (z["shoulder"] - 0.05 * s), smoothstep(0.5, 0.85, jacket.a["trunk"]))
    cl.tint_inside(jacket, yoke, (0.84, 0.84, 0.84))
    o.add(cl.welt(jacket, yoke, S("jacket"), colour=(0.6, 0.6, 0.6)))
    jacket_done = finish(jacket, 0.004)
    o.add(jacket_done)
    trim = S("knit")
    for cut in ("cuff_l", "cuff_r"):
        o.add(knit_band(o, jacket, cut, trim, 0.055, 0.0055, up=None, inset=0.25))
    o.add(knit_band(o, jacket, "hem", trim, 0.050, 0.0060, up=-Z, inset=0.3, spacing=0.014, flat=True))
    knit_collar = collar(o, jacket, trim, kind="stand", stand=0.028, thick=0.006, lean=0.010, spacing=0.012)
    o.add(cl.ribbed(knit_collar, len(knit_collar.v) // 7, 7, False, 0.25) if knit_collar is not None else None)
    o.add(zip_line(o, jacket, "front", S("metal")))
    o.add(zip_closed(o, hem - 0.03 * s, zip_top, S("metal"), S("accent")))
    # chest pocket on the figure's left, pen pocket on the left sleeve
    o.add(patch_pocket(o, (0.095 * s, -0.20, z["chest"] - 0.05 * s), X, Z, 0.085 * s, 0.095 * s, S("jacket"), button_slot=S("metal"),
                       toward=Y, colour=(0.90, 0.90, 0.90)))
    for side, sign in (("l", 1.0), ("r", -1.0)):
        hip = fig.head("thigh_" + side)
        knee = fig.head("calf_" + side)
        centre = lerp(hip, knee, 0.50) + np.array((sign * 0.13, -0.01, 0.0))
        o.add(patch_pocket(o, centre, Y * -1.0, unit(hip - knee), 0.125 * s, 0.15 * s, S("trousers"), button_slot=S("metal"),
                           toward=np.array((-sign, 0.0, 0.0)), bulge=0.007, colour=(0.90, 0.90, 0.90)))
    strap, ring_ = cl.belt(o.wardrobe, z["belt"] - 0.006 * s, S("leather"), S("metal"), loops_slot=S("trousers"))
    o.add(strap)
    holster(o, ring_)
    laced_boots(o, S("boots"), S("rubber"), S("leather"), S("metal"), top=1.62, laces=7, thickness=0.0055)
    o.notes.append("flight jacket half zipped over a round-necked shirt; trousers bloused into laced boots; the holster plate hangs "
                   "from the belt on the right thigh (rigid on thigh_r) with a strap round the thigh")


def holster(o, belt_ring):
    """A holster plate on the outside of the right thigh, hung from the belt, strapped round the
    thigh; rigid on thigh_r."""
    fig, S = o.fig, o.slots
    s = fig.s
    hip, knee = fig.head("thigh_r"), fig.head("calf_r")
    down = unit(knee - hip)
    out_dir = unit(np.array((-1.0, 0.0, 0.0)) - down * (np.array((-1.0, 0.0, 0.0)) @ down))
    fwd = np.cross(out_dir, down)
    if fwd[1] > 0:
        fwd = -fwd
    centre_axis = hip + down * 0.20 * s
    pts, nrm, wts, ok = o.wardrobe.outer(np.array([centre_axis]), np.array([out_dir]), 0.25)
    surface_point = pts[0]
    plate_c = surface_point + out_dir * 0.014
    hx, hz, hy = 0.050 * s, 0.085 * s, 0.006
    plate = box(plate_c, fwd, down, out_dir, hx, hz, hy, S("leather"), angle=35.0, taper=0.94)
    parts = [cl.rigid(plate, fig, "thigh_r")]
    # a raised panel and four rivets on its face
    parts.append(cl.rigid(box(plate_c + out_dir * (hy + 0.0015), fwd, down, out_dir, hx * 0.72, hz * 0.78, 0.0015, S("leather"), angle=35.0), fig,
                          "thigh_r", (0.82, 0.82, 0.82)))
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        parts.append(cl.rigid(disc(plate_c + fwd * a * hx * 0.80 + down * b * hz * 0.86 + out_dir * hy, out_dir, 0.0045, 0.002, n=8, slot=S("metal")),
                              fig, "thigh_r"))
    # the drop strap up to the belt
    path, normals, weights = belt_ring
    k = int(np.argmin(path[:, 0]))
    top_point = path[k] + normals[k] * 0.006
    drop = np.array([top_point + Z * 0.02, top_point - Z * 0.01, lerp(top_point, plate_c - down * hz, 0.55) + out_dir * 0.004,
                     plate_c - down * (hz - 0.012) + out_dir * (hy + 0.001)])
    drop = resample(smooth_path(resample(drop, count=9), 1), count=9)
    e = np.tile(out_dir, (len(drop), 1))
    strap = cl.sweep(drop, e, np.tile(weights[k], (len(drop), 1)), np.array([(-0.016, -0.002), (-0.016, 0.003), (0.016, 0.003), (0.016, -0.002)]),
                     S("leather"), angle=35.0, colour=(0.9, 0.9, 0.9))
    w = strap.a["w"].astype(float)
    thigh_only = np.zeros(w.shape[1])
    thigh_only[fig.sk.index["thigh_r"]] = 1.0
    f = np.clip((top_point[2] - strap.v[:, 2]) / max(top_point[2] - (plate_c - down * hz)[2], 1e-6), 0.0, 1.0)
    strap.a["w"] = lerp(w, thigh_only[None, :], f[:, None] ** 0.7).astype(np.float32)
    parts.append(strap)
    # the strap round the thigh
    pts, dirs, wts, along = o.wardrobe.limb_ring("leg", "r", 0.20 * s / fig.leg_len_r[0] + 0.055, 26)
    band = cl.sweep(smooth_path(pts, 1, True), dirs, wts, np.array([(-0.014, 0.0), (-0.014, 0.0035), (0.014, 0.0035), (0.014, 0.0)]), S("leather"),
                    closed=True, angle=35.0, colour=(0.88, 0.88, 0.88))
    parts.append(band)
    o.add(join(parts))
    o.extra["holster"] = {"bone": "thigh_r", "point": plate_c + out_dir * (hy + 0.003), "muzzle": down, "outward": out_dir}


def coverall(o, slot, neck=0.010, sleeve=1.22, leg_hem=1.94, offset=0.008, opening=None, loose_arm=1.12, loose_leg=1.10, knee=0.090,
             ankle=0.086, seed=60, triangles=13500):
    """A one-piece work suit: trunk, arms to `sleeve`, legs to `leg_hem`. Returns the shell."""
    fig = o.fig
    s = fig.s
    cuts = {"neck": fig.below_collar(neck), "cuff_l": fig.arm_before(sleeve, "l"), "cuff_r": fig.arm_before(sleeve, "r"),
            "hem_l": fig.leg_before(leg_hem, "l"), "hem_r": fig.leg_before(leg_hem, "r")}
    if opening is not None:
        cuts["front"] = fig.front_gap(opening[0], opening[1], opening[2])
    field = o.register("coverall", combine(cuts))
    thick = offset + 0.004 * smoothstep(1.2, 1.9, np.maximum(fig.F["leg_t_l"], fig.F["leg_t_r"]))
    g = cl.shell(fig, cuts, thick, slot, relax=2)
    for side in "lr":
        shoulder = radial_at(fig, "arm", side, 0.3)
        cl.widen_limb(g, fig, "arm", side, loose_arm, lambda t, shoulder=shoulder: np.interp(t, (0.15, 0.6, sleeve), (shoulder, shoulder * 0.95, 0.050 * s)),
                      t_range=(0.2, 2.0))
        thigh = radial_at(fig, "leg", side, 0.25)
        cl.widen_limb(g, fig, "leg", side, loose_leg, lambda t, thigh=thigh: np.interp(t, (0.2, 1.0, leg_hem), (thigh * 0.92, knee * s, ankle * s)),
                      t_range=(0.25, 2.0))
    cl.hang(g, fig, fig.z["chest"], straight=0.95, z_to=fig.z["hip"] - 0.02)
    cl.relax_shell(g, 3)
    for side, k in (("l", 0), ("r", 1)):
        cl.fold_limb(g, fig, "arm", side, 0.95, 0.30, 0.005, 0.030, seed + k, around=(unit(FRONT + Z * 0.6), 0.6))
        cl.fold_limb(g, fig, "arm", side, 0.12, 0.2, 0.004, 0.034, seed + 2 + k, around=(-Z, 0.8))
        cl.fold_limb(g, fig, "leg", side, 1.02, 0.30, 0.005, 0.034, seed + 4 + k, around=(Y, 0.55))
        cl.fold_limb(g, fig, "leg", side, 0.10, 0.22, 0.004, 0.040, seed + 6 + k, around=(FRONT, 0.7))
        cl.fold_limb(g, fig, "leg", side, leg_hem - 0.12, 0.22, 0.003, 0.032, seed + 8 + k, around=(FRONT, 0.65))
    zz = g.v[:, 2]
    belt_z = fig.z["belt"]
    cl.fold_field(g, zz / 0.028 + 0.6 * np.sin(np.arctan2(g.v[:, 1], g.v[:, 0]) * 3.0), bump(zz, belt_z + 0.03 * s, 0.09 * s) * (g.a["trunk"] > 0.5),
                  0.0045, seed + 10)
    cl.crumple(g, 0.0012, 0.04, seed)
    cl.start_colour(g, 0.04, seed)
    cl.shade_folds(g)
    t = np.maximum(g.a["leg_t_l"] * (g.a["leg_l"] > 0.5), g.a["leg_t_r"] * (g.a["leg_r"] > 0.5))
    grime = 0.45 * bump(t, 1.03, 0.18) * (g.a["front"] > 0.2) + 0.45 * smoothstep(leg_hem - 0.4, leg_hem, t)
    grime += 0.30 * (value_noise(g.v, 0.05, seed + 30) > 0.35) * (g.a["trunk"] > 0.5) * (g.a["front"] > 0.3)
    cl.darken(g, grime * (0.5 + 0.5 * value_noise(g.v, 0.022, seed + 20)), (0.50, 0.47, 0.44))
    g = cl.reduce(g, triangles)
    g = cl.trim(g, fig, sleeve=sleeve, leg_hem=leg_hem)
    shade = (0.62, 0.62, 0.62)
    for side in "lr":
        foot, dist = cl.radial(g.v, cl.limb_axis(fig, "leg", side))
        on = (g.a["leg_" + side] > 0.5) & (g.a["leg_t_" + side] > 0.10)
        o.add(cl.welt(g, g.v[:, 1] - foot[:, 1] - 0.004, slot, where=on, colour=shade))
    waist = lerp(0.05, g.v[:, 2] - belt_z, smoothstep(0.5, 0.8, g.a["trunk"]))
    o.add(cl.welt(g, waist, slot, colour=shade, double=0.022))
    reach = abs(fig.head("upperarm_l")[0]) - 0.022 * s
    near = (g.v[:, 2] > fig.z["armpit"] - 0.03 * s) & (np.maximum(g.a["arm_t_l"], g.a["arm_t_r"]) < 0.55)
    o.add(cl.welt(g, np.abs(g.v[:, 0]) - reach, slot, where=near, colour=shade))
    o.cover(field)
    return g, field


def epaulettes(o, slot, button_slot, stripe_slot=None, stripes=2, colour=(0.9, 0.9, 0.9)):
    """Shoulder tabs: a strap along the top of each shoulder, buttoned near the neck."""
    fig = o.fig
    s = fig.s
    parts = []
    for sign in (1.0, -1.0):
        joint = fig.head("upperarm_l") * np.array((sign, 1.0, 1.0))
        inner = np.array((sign * 0.088 * s, joint[1] + 0.004, joint[2] + 0.08))
        outer = np.array((joint[0] + sign * 0.006 * s, joint[1] + 0.004, joint[2] + 0.08))
        centre = 0.5 * (inner + outer)
        along = unit(outer - inner)
        pts, nrm, wts = o.wardrobe.patch(centre, Y, along, 0.046 * s, np.linalg.norm(outer - inner), 5, 8, toward=-Z, stand_off=0.10)
        parts.append(cl.slab(pts, nrm, wts, slot, 0.0050, colour=colour))
        b = disc(pts[1, 2] + nrm[1, 2] * 0.0050, nrm[1, 2], 0.0052, 0.002, n=8, slot=button_slot, dome=0.3)
        parts.append(cl.carried(b, wts[1, 2]))
        if stripe_slot is not None:
            for k in range(stripes):
                row = 5 - k
                bar = cl.slab(np.stack((lerp(pts[row], pts[row - 1], 0.15), lerp(pts[row], pts[row - 1], 0.6))),
                              np.stack((nrm[row], nrm[row])), np.stack((wts[row], wts[row])), stripe_slot, 0.0064)
                parts.append(bar)
    return join(parts)


def plane_ring(wardrobe, centre, normal, count=64, reach=0.36, start=None):
    """A closed path round the figure where a tilted plane through `centre` meets the outside of
    the clothes: (points, outward directions, weights)."""
    normal = unit(normal)
    e1 = unit(np.cross(normal, Y)) if start is None else unit(start - normal * (np.asarray(start) @ normal))
    e2 = np.cross(normal, e1)
    angles = np.arange(count) * (2.0 * math.pi / count)
    direction = np.outer(np.cos(angles), e1) + np.outer(np.sin(angles), e2)
    points, normals, weights, ok = wardrobe.outer(np.repeat(np.asarray(centre, float)[None, :], count, axis=0), direction, reach)
    return points, direction, weights, ok


def shoulder_bag(o, slot, strap_slot, metal_slot, shoulder="r", size=(0.25, 0.20, 0.085), colour=(0.92, 0.92, 0.92)):
    """A satchel on a strap across the body: over one shoulder, the bag on the other hip."""
    fig = o.fig
    s = fig.s
    sign = 1.0 if shoulder == "l" else -1.0
    top_point = np.array((sign * 0.105 * s, -0.01, fig.z["shoulder"] + 0.06))
    hip_point = np.array((-sign * 0.20 * s, 0.02, fig.z["hip"] + 0.03 * s))
    centre = 0.5 * (top_point + hip_point) * np.array((0.3, 1.0, 1.0)) + np.array((0.0, -0.02, 0.0))
    across = unit(top_point - hip_point)
    normal = unit(np.cross(across, Y))
    if normal[2] < 0:
        normal = -normal
    points, outward, weights, ok = plane_ring(o.wardrobe, centre, normal, 72, 0.40, start=across)
    points = smooth_path(points, 3, True)
    width, thick = 0.034, 0.0045
    profile = np.array([(-0.5 * width, 0.0006), (-0.5 * width, thick), (0.5 * width, thick), (0.5 * width, 0.0006)])
    strap = cl.sweep(points, outward, weights, profile, strap_slot, closed=True, angle=40.0, colour=(0.9, 0.9, 0.9))
    parts = [strap]
    # the bag, where the strap passes the hip
    k = int(np.argmin(np.linalg.norm(points - hip_point, axis=1)))
    out = unit(outward[k] * np.array((1.0, 1.0, 0.0)))
    w, h, d = size[0] * s, size[1] * s, size[2] * s
    side_dir = unit(np.cross(Z, out))
    bag_c = points[k] + out * (d * 0.5 + 0.006) - Z * (h * 0.42)
    hip_w = weights[k]
    rings = []
    for f, grow in ((-0.5, 0.80), (-0.42, 0.97), (-0.1, 1.04), (0.3, 1.0), (0.5, 0.92)):
        ring_pts = []
        for a in np.arange(16) * (2.0 * math.pi / 16):
            cx, cy = math.cos(a), math.sin(a)
            px = np.sign(cx) * abs(cx) ** 0.35 * w * 0.5 * grow
            py = np.sign(cy) * abs(cy) ** 0.5 * d * 0.5 * grow
            ring_pts.append(bag_c + side_dir * px + out * py + Z * (f * h))
        rings.append(ring_pts)
    body = orient_outward(loft(np.array(rings), slot, closed=True, caps=(True, True), angle=50.0))
    shade = 1.0 - 0.10 * (0.5 + 0.5 * value_noise(body.v, 0.03, 3)) - 0.25 * smoothstep(bag_c[2] - h * 0.2, bag_c[2] - h * 0.5, body.v[:, 2])
    body.a["c"] = (np.repeat(shade[:, None], 3, axis=1) * np.asarray(colour)).astype(np.float32)
    parts.append(cl.carried(body, hip_w))
    # the flap over the front, its strap and buckle
    flap_c = bag_c + out * (d * 0.5 + 0.004) + Z * (h * 0.14)
    parts.append(cl.carried(box(flap_c, side_dir, Z, out, w * 0.5 + 0.004, h * 0.33, 0.004, slot, angle=40.0, taper=1.0), hip_w, (0.82, 0.82, 0.82)))
    parts.append(cl.carried(box(bag_c + Z * (h * 0.5 + 0.002) + out * 0.0, side_dir, out, Z, w * 0.5 + 0.004, d * 0.5 + 0.004, 0.004, slot, angle=40.0), hip_w,
                            (0.82, 0.82, 0.82)))
    for dx in (-0.28, 0.28):
        parts.append(cl.carried(box(flap_c + side_dir * w * dx - Z * h * 0.20 + out * 0.005, side_dir, Z, out, 0.011, h * 0.20, 0.002, strap_slot, angle=40.0), hip_w))
        parts.append(cl.carried(box(flap_c + side_dir * w * dx - Z * h * 0.30 + out * 0.008, side_dir, Z, out, 0.014, 0.011, 0.0022, metal_slot, angle=40.0), hip_w))
    o.add(join(parts))


def tablet(o, belt_ring, slot, holder_slot, metal_slot, side="l"):
    """A tablet in a holder clipped to the belt at the hip (hangs on the pelvis)."""
    fig = o.fig
    s = fig.s
    path, normals, weights = belt_ring
    sign = 1.0 if side == "l" else -1.0
    k = int(np.argmax(path[:, 0] * sign - 0.3 * path[:, 1]))
    out = unit(normals[k] * np.array((1.0, 1.0, 0.0)))
    side_dir = unit(np.cross(Z, out))
    w, h, d = 0.118 * s, 0.170 * s, 0.011
    centre = path[k] + out * 0.020 - Z * (h * 0.36)
    wts = weights[k]
    parts = [cl.carried(box(centre, side_dir, Z, out, w * 0.5, h * 0.5, d * 0.5, slot, angle=35.0), wts)]
    screen = box(centre + out * (d * 0.5 + 0.0006), side_dir, Z, out, w * 0.5 - 0.007, h * 0.5 - 0.009, 0.0006, slot, angle=35.0)
    parts.append(cl.carried(screen, wts, (0.30, 0.55, 0.75)))
    parts.append(cl.carried(box(centre - Z * (h * 0.25) - out * 0.002, side_dir, Z, out, w * 0.5 + 0.005, h * 0.27, d * 0.5 + 0.004, holder_slot, angle=35.0), wts))
    parts.append(cl.carried(box(path[k] + out * 0.008 - Z * 0.004, side_dir, Z, out, 0.016, 0.030, 0.006, holder_slot, angle=35.0), wts, (0.85, 0.85, 0.85)))
    parts.append(cl.carried(box(centre + Z * (h * 0.5 - 0.004) + out * (d * 0.5), side_dir, Z, out, 0.012, 0.003, 0.0012, metal_slot, angle=35.0), wts))
    o.add(join(parts))


def tool_belt(o, slot, metal_slot, handle_slot, z=None):
    """A wide work belt slung on the hips with pouches, a wrench and screwdrivers."""
    fig = o.fig
    s = fig.s
    z = fig.z["belt"] - 0.030 * s if z is None else z
    strap, ring_ = cl.belt(o.wardrobe, z, slot, metal_slot, width=0.050, thick=0.005, tilt=0.03)
    parts = [strap]
    path, normals, weights = ring_
    count = len(path)

    def at(angle_deg):
        target = np.array((math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))))
        rel = unit((path - path.mean(axis=0))[:, :2])
        k = int(np.argmax(rel @ target))
        out = unit(normals[k] * np.array((1.0, 1.0, 0.0)))
        return path[k], out, unit(np.cross(Z, out)), weights[k]

    # two pouches (the figure's left hip and right rear), each a box with a flap
    for angle, w, h, d in ((-20.0, 0.095, 0.115, 0.045), (160.0, 0.11, 0.12, 0.05), (55.0, 0.07, 0.09, 0.035)):
        p, out, side_dir, wts = at(angle)
        c = p + out * (d * 0.5 * s + 0.004) - Z * (h * 0.42 * s)
        parts.append(cl.carried(box(c, side_dir, Z, out, w * 0.5 * s, h * 0.5 * s, d * 0.5 * s, slot, angle=40.0, taper=1.0), wts, (0.86, 0.86, 0.86)))
        parts.append(cl.carried(box(c + Z * (h * 0.30 * s) + out * 0.003, side_dir, Z, out, w * 0.5 * s + 0.003, h * 0.22 * s, d * 0.5 * s + 0.003, slot, angle=40.0), wts,
                                (0.74, 0.74, 0.74)))
        parts.append(cl.carried(disc(c + Z * (h * 0.14 * s) + out * (d * 0.5 * s + 0.003), out, 0.006, 0.0025, n=8, slot=metal_slot), wts))
    # a wrench hanging in a loop on the right hip
    p, out, side_dir, wts = at(195.0)
    hang = p + out * 0.016 - Z * 0.02
    parts.append(cl.carried(box(hang - Z * 0.075 * s, side_dir, Z, out, 0.009, 0.085 * s, 0.003, metal_slot, angle=35.0), wts))
    parts.append(cl.carried(cylinder(hang - Z * 0.165 * s - out * 0.003, hang - Z * 0.165 * s + out * 0.003, 0.018, n=10, slot=metal_slot), wts))
    parts.append(cl.carried(cylinder(hang + Z * 0.012 * s - out * 0.003, hang + Z * 0.012 * s + out * 0.003, 0.015, n=10, slot=metal_slot), wts))
    parts.append(cl.carried(box(hang - Z * 0.02, side_dir, Z, out, 0.016, 0.012, 0.007, slot, angle=40.0), wts, (0.8, 0.8, 0.8)))
    # screwdrivers standing in the left pouch
    p, out, side_dir, wts = at(-20.0)
    for dx, tall, tint in ((-0.022, 0.050, (1.0, 1.0, 1.0)), (0.004, 0.062, (0.55, 0.55, 0.55)), (0.027, 0.044, (1.0, 1.0, 1.0))):
        base = p + out * 0.030 * s + side_dir * dx - Z * 0.01
        parts.append(cl.carried(cylinder(base, base + Z * tall, 0.0085, n=8, slot=handle_slot, steps=[(0.0, 0.006), (0.15, 0.0085), (0.85, 0.0085), (1.0, 0.005)]),
                                wts, tint))
    o.add(join(parts))
    return ring_


def gloves_in_pocket(o, slot, pocket_slot, side="r"):
    """A back pocket with a pair of work gloves stuffed in it, fingers hanging out."""
    fig = o.fig
    s = fig.s
    sign = 1.0 if side == "l" else -1.0
    centre = np.array((sign * 0.085 * s, 0.30, fig.z["hip"] + 0.005))
    o.add(patch_pocket(o, centre, X * sign, Z, 0.105 * s, 0.115 * s, pocket_slot, flap=False, toward=-Y, bulge=0.006, colour=(0.88, 0.88, 0.88)))
    pts, nrm, wts = o.wardrobe.patch(centre + Z * 0.065 * s, X * sign, Z, 0.08 * s, 0.03, 3, 3, toward=-Y)
    base, out, w = pts[1, 1], unit(nrm[1, 1]), wts[1, 1]
    parts = []
    for k, (dx, lean, shade) in enumerate(((-0.018, -0.15, 1.0), (0.016, 0.2, 0.85))):
        root = base + X * sign * dx + out * (0.012 + 0.007 * k)
        along = unit(Z + X * sign * lean + out * 0.25)
        across = unit(np.cross(along, out))
        # the cuff and palm of the glove, flopped over the pocket's edge
        parts.append(cl.carried(box(root + along * 0.02, across, along, out, 0.030 * s, 0.045 * s, 0.006, slot, angle=60.0, taper=1.1), w, (shade,) * 3))
        droop = unit(-Z * 0.6 + out * 0.8)
        for f in range(4):
            start = root + along * 0.060 * s + across * (f - 1.5) * 0.014 * s
            mid = start + along * 0.016 + out * 0.012
            end = mid + droop * (0.040 + 0.008 * math.sin(f * 2.1)) * s
            parts.append(cl.carried(tube(np.array((start, mid, end)), 0.0068 * s, n=6, slot=slot, up=out), w, (shade * 0.95,) * 3))
        thumb0 = root + along * 0.03 + across * 0.034 * s
        parts.append(cl.carried(tube(np.array((thumb0, thumb0 + across * 0.02 + along * 0.02, thumb0 + across * 0.03 + droop * 0.02)), 0.0075 * s, n=6, slot=slot, up=out),
                                w, (shade * 0.9,) * 3))
    o.add(join(parts))


def scarf(o, slot, colour=(1.0, 1.0, 1.0), ends=(0.30, 0.22)):
    """A scarf wound round the neck, its two ends hanging down the chest."""
    fig = o.fig
    s = fig.s
    centre = 0.5 * (fig.collar_front + fig.collar_back) + fig.collar_normal * 0.022
    points, outward, weights, ok = plane_ring(o.wardrobe, centre, fig.collar_normal, 40, 0.16)
    points = smooth_path(points, 2, True)
    parts = []
    for k, (lift, bulk, phase) in enumerate(((0.004, 0.026, 0.0), (0.030, 0.022, 1.7))):
        path = points + fig.collar_normal * lift + outward * 0.002
        angles = np.arange(len(path)) / len(path) * 2.0 * math.pi
        radius = bulk * s * (1.0 + 0.16 * np.sin(angles * 3.0 + phase))
        loop = tube(path + outward * (radius * 0.55)[:, None], radius, n=8, slot=slot, up=fig.collar_normal, closed=True, squash=0.85)
        rows = np.arange(len(loop.v)) % 8
        shade = 0.82 + 0.18 * np.cos(rows / 8.0 * 2.0 * math.pi * 2.0)
        loop.a["c"] = (np.repeat(shade[:, None], 3, axis=1) * np.asarray(colour)).astype(np.float32)
        loop.a["w"] = np.repeat(weights, 8, axis=0).astype(np.float32)
        parts.append(loop)
    # the hanging ends: flat strips down the chest, one longer than the other
    for sign, length in ((1.0, ends[0]), (-1.0, ends[1])):
        top_ = np.array((sign * 0.035 * s, -0.4, centre[2] - 0.01))
        zs = np.linspace(0.0, length * s, 9)
        origin = top_[None, :] + np.outer(zs, np.array((sign * 0.10, 0.0, -1.0)))
        hit, nrm, wts, okk = o.wardrobe.drop(origin, Y, 0.7)
        hit = smooth_path(hit + nrm * 0.004, 1)
        width = 0.052 * s
        profile = np.array([(-width, 0.0), (-width, 0.006), (-width * 0.3, 0.009), (width * 0.4, 0.007), (width, 0.008), (width, 0.0)])
        strip_ = cl.sweep(hit, unit(smooth_path(nrm, 2)), wts, profile, slot, angle=60.0)
        rows = np.arange(len(strip_.v)) // 6
        shade = np.where(rows >= len(hit) - 2, 0.7, 0.9 + 0.1 * np.sin(rows * 1.3))
        strip_.a["c"] = (np.repeat(shade[:, None], 3, axis=1) * np.asarray(colour)).astype(np.float32)
        parts.append(strip_)
    o.add(join(parts))


def apron(o, slot, tie_slot, length=0.50, z=None, colour=(1.0, 1.0, 1.0), pocket=True):
    """A waist apron: a panel wrapped round the front of the hips and thighs, tied at the back."""
    fig = o.fig
    s = fig.s
    z = fig.z["belt"] + 0.004 if z is None else z
    path, normals, weights = o.wardrobe.ring(z, 96)
    path = smooth_path(path, 2, True)
    mid = path.mean(axis=0)
    angle = np.degrees(np.arctan2(path[:, 1] - mid[1], path[:, 0] - mid[0]))        # -90 = front
    order = np.argsort((angle + 90.0 + 180.0) % 360.0)
    spread = ((angle + 90.0 + 180.0) % 360.0 - 180.0)
    keep = order[np.abs(spread[order]) < 112.0]
    front, fn, fw = path[keep], unit(normals[keep] * np.array((1.0, 1.0, 0.0))), weights[keep]
    n = len(front)
    rows = 10
    surface = fig.surface()
    grid = np.empty((rows, n, 3))
    wgrid = np.empty((rows, n, fw.shape[1]))
    u = np.linspace(-1.0, 1.0, n)
    for r in range(rows):
        f = r / (rows - 1)
        drop = length * s * f
        out = 0.006 + 0.030 * f + 0.004 * f * np.sin(u * 9.0 + 1.0)
        grid[r] = front + fn * out[:, None]
        grid[r, :, 2] = front[:, 2] - drop
        hits, faces, _ = surface.nearest(grid[r] - fn * 0.03)
        wgrid[r] = lerp(fw, surface.read("w", hits, faces), min(1.0, f * 4.0))
    # hang clear of the thighs: push each row out to what the clothes are underneath
    for r in range(1, rows):
        origin = np.stack((np.zeros(n), np.full(n, -0.02), grid[r][:, 2]), axis=1)
        direction = unit((grid[r] - origin) * np.array((1.0, 1.0, 0.0)))
        hit, _, _, ok = o.wardrobe.outer(origin, direction, 0.30)
        need = np.linalg.norm((hit - origin)[:, :2], axis=1) + 0.014 + 0.012 * r / (rows - 1)
        have = np.linalg.norm((grid[r] - origin)[:, :2], axis=1)
        grow = np.maximum(need - have, 0.0) * ok
        grid[r] += direction * grow[:, None]
    for _ in range(2):
        grid[1:-1] = 0.25 * grid[:-2] + 0.5 * grid[1:-1] + 0.25 * grid[2:]
    sheet = Mesh(grid.reshape(-1, 3), grid_faces(rows, n), slot, 62.0)
    flat = np.tile(fn, (rows, 1))
    if (sheet.face_normals() * flat[sheet.f[:, 0]]).sum() < 0.0:
        sheet.flip()
    sheet.a["w"] = wgrid.reshape(rows * n, -1).astype(np.float32)
    shade = 1.0 - 0.06 * (0.5 + 0.5 * value_noise(sheet.v, 0.05, 4)) - 0.10 * (0.5 + 0.5 * np.tile(np.sin(u * 9.0 + 1.0), rows)) * np.repeat(np.linspace(0, 1, rows), n)
    shade -= 0.22 * (value_noise(sheet.v, 0.035, 9) > 0.45) * np.repeat(np.linspace(0.3, 1, rows), n)
    sheet.a["c"] = (np.repeat(shade[:, None], 3, axis=1) * np.asarray(colour)).astype(np.float32)
    panel_ = solidify(sheet, 0.003, normals=flat)
    parts = [panel_]
    # the waist tie right round, and its bow at the back
    profile = np.array([(-0.014, 0.004), (-0.014, 0.0085), (0.014, 0.0085), (0.014, 0.004)])
    tie = cl.sweep(path, unit(normals * np.array((1.0, 1.0, 0.0))), weights, profile, tie_slot, closed=True, up=Z, angle=40.0, colour=(0.85, 0.85, 0.85))
    parts.append(tie)
    back = int(np.argmax(path[:, 1]))
    b, bn, bw = path[back], unit(normals[back] * np.array((1.0, 1.0, 0.0))), weights[back]
    for sign in (1.0, -1.0):
        loop_path = np.array([b + bn * 0.010, b + bn * 0.022 + X * sign * 0.035 + Z * 0.014, b + bn * 0.020 + X * sign * 0.062 + Z * 0.004,
                              b + bn * 0.016 + X * sign * 0.036 - Z * 0.012, b + bn * 0.010])
        parts.append(cl.carried(tube(resample(smooth_path(resample(loop_path, count=9), 1), count=9), 0.007, n=6, slot=tie_slot, up=bn, squash=0.45), bw, (0.85, 0.85, 0.85)))
        tail = np.array([b + bn * 0.012, b + bn * 0.016 + X * sign * 0.018 - Z * 0.05, b + bn * 0.014 + X * sign * 0.03 - Z * (0.11 + 0.03 * sign)])
        parts.append(cl.carried(tube(resample(tail, count=6), 0.007, n=6, slot=tie_slot, up=bn, squash=0.4), bw, (0.8, 0.8, 0.8)))
    parts.append(cl.carried(box(b + bn * 0.014, X, Z, bn, 0.010, 0.010, 0.006, tie_slot, angle=50.0), bw, (0.75, 0.75, 0.75)))
    o.add(join(parts))
    return grid, fn, wgrid


def hood(o, garment, slot, lining_slot=None, colour=(0.95, 0.95, 0.95)):
    """A hood lying down on the upper back: a thick collar of gathered cloth along the jacket's
    neck edge, deepest behind the neck."""
    runs = cl.edge_runs(garment, "neck")
    if not runs:
        return None
    run, closed = runs[0]
    path, normals, weights, t = cl.path_of(garment, run, closed, 0.012, smooth=3)
    n = len(path)
    k = 12
    profiles = np.empty((n, k, 2))
    for i in range(n):
        u = t[i]
        back = math.sin(math.pi * u) ** 1.5 if not closed else 0.5 - 0.5 * math.cos(2.0 * math.pi * u)        # 1 behind the neck
        depth = lerp(0.030, 0.150, back)              # how far the hood hangs down the back
        bulk = lerp(0.012, 0.050, back)               # how thick the heap of cloth is
        stand = lerp(0.018, 0.040, back)
        pts = []
        for j in range(k):
            a = 2.0 * math.pi * j / k
            # a fat, drooping lobe: across runs up the neck (+) and down the back (-)
            across = stand - (0.5 - 0.5 * math.cos(a)) * (depth + stand)
            out = bulk * (0.15 + 0.95 * max(0.0, math.sin(a)) ** 0.7) - 0.004 * max(0.0, -math.sin(a))
            pts.append((across, out))
        profiles[i] = pts
    if not closed:
        scale = smoothstep(0.0, 0.05, t) * smoothstep(1.0, 0.95, t)
        profiles = profiles * lerp(0.5, 1.0, scale)[:, None, None]
    mesh = cl.sweep(path, normals, weights, profiles, slot, closed=closed, up=Z, angle=180.0, colour=colour)
    rows = np.arange(n * k) // k
    cols = np.arange(n * k) % k
    c = mesh.a["c"].astype(float)
    wrinkle = 0.86 + 0.14 * np.sin(rows * 1.9 + cols * 0.8)
    c[:n * k] *= wrinkle[:, None]
    mesh.a["c"] = c.astype(np.float32)
    if lining_slot is not None:
        inner = (cols >= 1) & (cols <= 2)
        on = np.zeros(len(mesh.v), bool)
        on[:n * k] = inner
        mesh.slot[on[mesh.f].all(axis=1)] = lining_slot
    return mesh


def button_front(o, z0, z1, count, slot, x=0.0, radius=0.0055, colour=(1.0, 1.0, 1.0)):
    """A row of buttons up the front between two heights."""
    return cl.button_row(o.wardrobe, (x, -0.45, z0), (x, -0.45, z1), count, slot, radius=radius, toward=Y, colour=colour)


def dock_master(o):
    """Station uniform: a belted jacket with shoulder tabs and a stand collar, creased trousers,
    shoes, a tablet clipped at the belt."""
    fig, S = o.fig, o.slots
    s, z = fig.s, fig.z
    trousers(o, S("trousers"), hem=1.95, offset=0.007, loose=1.08, knee=0.088, ankle=0.082, stack=0.0025, knee_fold=0.003, crease=0.002, seed=14,
             triangles=6800)
    hem = z["crotch"] + 0.035 * s
    jacket, field = top(o, "jacket", S("jacket"), neck=0.000, hem=hem, sleeve=1.93, offset=0.012, loose=1.12, upper=0.062, wrist=0.046,
                        hang_from=z["chest"] - 0.02 * s, straight=1.0, flare=0.04, elbow=0.004, waist_fold=0.0, seed=44, back_seam=True,
                        triangles=9200, relax=5)
    # an accent band above each cuff, the overlap of the front a line off the middle
    for side in "lr":
        stripe = 0.030 - np.abs(cl.limb_t(fig, "arm", side, jacket.v) - 1.78) - (1.0 - jacket.a["arm_" + side]) * 0.5
        jacket = cl.panel(jacket, stripe * 0.25, slot=S("accent"))
    front = (jacket.v[:, 1] < -0.02) & (jacket.a["trunk"] > 0.5) & (jacket.a["cut_neck"] > 0.01)
    o.add(cl.welt(jacket, jacket.v[:, 0] - 0.028 * s, S("jacket"), where=front, colour=(0.6, 0.6, 0.6), height=0.0016))
    o.add(finish(jacket, 0.004))
    o.add(collar(o, jacket, S("jacket"), kind="stand", stand=0.034, thick=0.0045, lean=0.004, colour=(0.86, 0.86, 0.86)))
    o.add(button_front(o, hem + 0.05 * s, z["neck"] - 0.035 * s, 6, S("brass"), x=0.012 * s))
    o.add(epaulettes(o, S("jacket"), S("brass"), S("accent"), stripes=2, colour=(0.70, 0.70, 0.70)))
    for sign in (1.0, -1.0):
        o.add(patch_pocket(o, (sign * 0.095 * s, -0.25, z["chest"] - 0.045 * s), X, Z, 0.09 * s, 0.10 * s, S("jacket"), button_slot=S("brass"),
                           toward=Y, colour=(0.90, 0.90, 0.90), bulge=0.002))
    # a name bar over the left pocket
    pts, nrm, wts = o.wardrobe.patch((0.095 * s, -0.25, z["chest"] + 0.028 * s), X, Z, 0.06 * s, 0.014, 4, 2, toward=Y)
    o.add(cl.slab(pts, nrm, wts, S("brass"), 0.0035, rigid=True))
    strap, ring_ = cl.belt(o.wardrobe, z["belt"] + 0.012 * s, S("leather"), S("brass"), width=0.042, tilt=0.008)
    o.add(strap)
    tablet(o, ring_, S("tablet"), S("leather"), S("brass"), side="l")
    laced_boots(o, S("shoes"), S("rubber"), S("shoes"), None, top=1.93, laces=4, thickness=0.0045, cuff=0.005, toe_cap=False, triangles=1300)
    o.notes.append("uniform jacket closed to a stand collar, belted, with buttoned shoulder tabs (two accent bars each) and an accent band "
                   "on each cuff; the tablet hangs in a holder from the belt on the left hip")


def mechanic(o):
    """Coveralls with the sleeves rolled, a tool belt on the hips, work boots, gloves in the
    back pocket."""
    fig, S = o.fig, o.slots
    s, z = fig.s, fig.z
    zip_top = z["chest"] + 0.03 * s
    suit, field = coverall(o, S("coveralls"), neck=0.004, sleeve=1.20, leg_hem=1.93, opening=(0.0, zip_top, 0.30), seed=62, triangles=13500)
    tee, tee_field = top(o, "tee", S("shirt"), neck=0.014, hem=z["chest"] - 0.10, sleeve=0.4, offset=0.003, loose=1.0, elbow=0.0, waist_fold=0.0,
                         seed=33, shoulder_seam=False, cover=False, triangles=2500)
    o.add(finish(tee, 0.002, hide=(("coverall", 0.02),)))
    o.add(knit_band(o, tee, "neck", S("shirt"), 0.012, 0.003, up=Z, colour=(0.85, 0.85, 0.85), inset=0.25, rib=0.0))
    suit_done = finish(suit, 0.004)
    o.add(suit_done)
    for cut in ("cuff_l", "cuff_r"):
        o.add(rolled_cuff(o, suit, cut, S("coveralls"), width=0.050, thick=0.010, colour=(0.80, 0.80, 0.80)))
    o.add(collar(o, suit, S("coveralls"), stand=0.024, fall=0.046, spread=0.014, points=1.3, colour=(0.90, 0.90, 0.90)))
    o.add(zip_line(o, suit, "front", S("metal")))
    o.add(zip_closed(o, z["crotch"] + 0.06 * s, zip_top, S("metal")))
    for sign in (1.0, -1.0):
        o.add(patch_pocket(o, (sign * 0.092 * s, -0.25, z["chest"] - 0.055 * s), X, Z, 0.095 * s, 0.105 * s, S("coveralls"), button_slot=S("metal"),
                           toward=Y, colour=(0.88, 0.88, 0.88)))
        hip, knee = fig.head("thigh_l") * np.array((sign, 1, 1)), fig.head("calf_l") * np.array((sign, 1, 1))
        centre = lerp(hip, knee, 0.58) + np.array((sign * 0.13, -0.01, 0.0))
        o.add(patch_pocket(o, centre, Y * -1.0, unit(hip - knee), 0.12 * s, 0.15 * s, S("coveralls"), button_slot=S("metal"),
                           toward=np.array((-sign, 0.0, 0.0)), bulge=0.008, colour=(0.86, 0.86, 0.86)))
    gloves_in_pocket(o, S("gloves"), S("coveralls"), side="r")
    tool_belt(o, S("leather"), S("metal"), S("accent"))
    laced_boots(o, S("boots"), S("rubber"), S("leather"), S("metal"), top=1.78, laces=6, thickness=0.0065, sole=o.spec.get("sole", 0.026), triangles=1500)
    o.notes.append("one-piece coveralls zipped to mid chest over a tee, sleeves rolled to below the elbow, legs worn over work boots; the tool "
                   "belt's pouches and tools hang on the pelvis; a pair of gloves is stuffed in the right back pocket")


def trader(o):
    """A long open coat over a buttoned shirt, a scarf, trousers, boots."""
    fig, S = o.fig, o.slots
    s, z = fig.s, fig.z
    trousers(o, S("trousers"), hem=1.94, offset=0.008, loose=1.10, knee=0.095, ankle=0.090, stack=0.0025, seed=16, triangles=6800)
    coat_hem = z["crotch"] + 0.012 * s
    coat, field = top(o, "coat", S("coat"), neck=0.000, hem=coat_hem, sleeve=1.92, offset=0.013, opening=(0.060 * s, z["belt"], -0.10),
                      loose=1.16, upper=0.068, wrist=0.052, hang_from=z["chest"] - 0.02, straight=1.0, flare=0.05, elbow=0.006, waist_fold=0.0,
                      seed=46, back_seam=True, triangles=9200)
    shirt, shirt_field = top(o, "shirt", S("shirt"), neck=0.004, hem=z["belt"] - 0.04, sleeve=0.5, offset=0.0045, loose=1.0, elbow=0.0,
                             waist_fold=0.004, seed=35, shoulder_seam=False, triangles=3000)
    front = (shirt.v[:, 1] < -0.02) & (shirt.a["trunk"] > 0.5)
    o.add(cl.welt(shirt, shirt.v[:, 0] - 0.014 * s, S("shirt"), where=front, colour=(0.7, 0.7, 0.7), height=0.0014))
    o.add(finish(shirt, 0.002, hide=(("coat", 0.03), ("trousers", 0.01))))
    o.add(button_front(o, z["belt"] + 0.03 * s, z["chest"] + 0.02 * s, 5, S("brass"), radius=0.005))
    strap, ring_ = cl.belt(o.wardrobe, z["belt"] - 0.004 * s, S("leather"), S("brass"), width=0.038, loops_slot=S("trousers"))
    o.add(strap)
    o.add(finish(coat, 0.005))
    o.add(skirt(o, coat, "hem", S("coat"), length=coat_hem - (z["knee"] - 0.02 * s), flare=0.07, rows=9, waves=0.008, thick=0.004, seed=3))
    o.add(collar(o, coat, S("coat"), stand=0.030, fall=0.062, spread=0.018, points=1.5, colour=(0.84, 0.84, 0.84), thick=0.004))
    for sign in (1.0, -1.0):
        o.add(patch_pocket(o, (sign * 0.135 * s, -0.30, z["belt"] - 0.03 * s), X, Z, 0.12 * s, 0.13 * s, S("coat"), button_slot=S("brass"), toward=Y,
                           colour=(0.86, 0.86, 0.86), bulge=0.005))
    scarf(o, S("scarf"))
    laced_boots(o, S("boots"), S("rubber"), S("leather"), S("brass"), top=1.80, laces=5, thickness=0.0055, triangles=1500)
    o.notes.append("knee-length coat worn open (its tails hang from the hips and follow the thighs) over a buttoned shirt; a scarf wound "
                   "twice round the neck with both ends down the chest")


def bartender(o):
    """A shirt with the sleeves rolled, a waist apron, trousers, shoes."""
    fig, S = o.fig, o.slots
    s, z = fig.s, fig.z
    trousers(o, S("trousers"), hem=1.95, offset=0.006, loose=1.06, knee=0.080, ankle=0.076, stack=0.0025, knee_fold=0.003, crease=0.002, seed=18,
             triangles=6800)
    shirt, field = top(o, "shirt", S("shirt"), neck=0.000, hem=z["belt"] - 0.03, sleeve=1.20, offset=0.008, opening=(0.0, z["neck"] - 0.085 * s, 0.38),
                       loose=1.14, upper=0.058, wrist=0.050, hang_from=z["chest"] + 0.02 * s, straight=0.97, elbow=0.004, waist_fold=0.006, seed=37,
                       triangles=9200, relax=6)
    front = (shirt.v[:, 1] < -0.02) & (shirt.a["trunk"] > 0.5) & (shirt.v[:, 2] < z["neck"] - 0.085 * s)
    o.add(cl.welt(shirt, shirt.v[:, 0] - 0.015 * s, S("shirt"), where=front, colour=(0.72, 0.72, 0.72), height=0.0014))
    o.add(cl.welt(shirt, shirt.v[:, 0] + 0.015 * s, S("shirt"), where=front, colour=(0.72, 0.72, 0.72), height=0.0014))
    o.add(finish(shirt, 0.0025, hide=(("trousers", 0.012),)))
    for cut in ("cuff_l", "cuff_r"):
        o.add(rolled_cuff(o, shirt, cut, S("shirt"), width=0.044, thick=0.0085, colour=(0.90, 0.90, 0.90)))
    o.add(collar(o, shirt, S("shirt"), stand=0.026, fall=0.038, spread=0.010, points=1.7, colour=(0.95, 0.95, 0.95)))
    o.add(button_front(o, z["belt"] + 0.03 * s, z["neck"] - 0.10 * s, 5, S("button"), radius=0.0048))
    o.add(patch_pocket(o, (0.092 * s, -0.25, z["chest"] - 0.05 * s), X, Z, 0.085 * s, 0.095 * s, S("shirt"), flap=False, toward=Y,
                       colour=(0.93, 0.93, 0.93), bulge=0.001))
    strap, ring_ = cl.belt(o.wardrobe, z["belt"] - 0.006 * s, S("leather"), S("metal"), loops_slot=S("trousers"))
    o.add(strap)
    grid, fn, wgrid = apron(o, S("apron"), S("apron"), length=0.40)
    # a bar towel tucked into the apron's waist on the figure's right
    column = int(grid.shape[1] * 0.22)
    base, out, wts = grid[0, column], fn[column], wgrid[0, column]
    side_dir = unit(np.cross(Z, out))
    towel = np.array([base + out * 0.010 + Z * 0.012, base + out * 0.022 - Z * 0.03, base + out * 0.026 - Z * 0.12, base + out * 0.024 - Z * 0.21])
    towel = resample(smooth_path(resample(towel, count=10), 1), count=10)
    n_t = len(towel)
    widths = np.interp(np.linspace(0.0, 1.0, n_t), (0.0, 0.15, 1.0), (0.020, 0.034, 0.040))
    profiles = np.array([[(-w, 0.0), (-w, 0.004), (-w * 0.45, 0.009), (-w * 0.1, 0.004), (w * 0.4, 0.010), (w, 0.005), (w, 0.0)] for w in widths])
    rows_w = np.array([wgrid[min(int(r * 0.6), grid.shape[0] - 1), column] for r in range(n_t)])
    cloth = cl.sweep(towel, np.tile(out, (n_t, 1)), rows_w, profiles, S("towel"), angle=180.0)
    rows = np.arange(len(cloth.v)) // 7
    cols = np.arange(len(cloth.v)) % 7
    shade = np.where((rows == n_t - 3) | (rows == n_t - 2), 0.50, 1.0) * np.where((cols == 3), 0.80, 1.0)
    shade[n_t * 7:] = 0.8
    cloth.a["c"] = (cloth.a["c"] * shade[:, None]).astype(np.float32)
    o.add(cloth)
    laced_boots(o, S("shoes"), S("rubber"), S("shoes"), None, top=1.93, laces=4, thickness=0.0045, cuff=0.005, toe_cap=False, triangles=1300)
    o.notes.append("shirt open at the collar with the sleeves rolled to below the elbow, tucked into belted trousers; a waist apron tied "
                   "at the back (it hangs from the pelvis and follows the thighs) with a bar towel tucked in on the right")


def traveller(o):
    """A hooded jacket (hood down), a tee, trousers over boots, a satchel across the body."""
    fig, S = o.fig, o.slots
    s, z = fig.s, fig.z
    trousers(o, S("trousers"), hem=1.93, offset=0.006, loose=1.05, knee=0.080, ankle=0.080, stack=0.0025, seed=20, knee_patch=None, triangles=6800)
    zip_top = z["chest"] + 0.02 * s
    hem = z["crotch"] + 0.06 * s
    jacket, field = top(o, "jacket", S("jacket"), neck=0.004, hem=hem, sleeve=1.93, offset=0.011, opening=(0.0, zip_top, 0.30), loose=1.16,
                        upper=0.060, wrist=0.045, hang_from=z["chest"], straight=0.95, elbow=0.0055, waist_fold=0.0, seed=48, triangles=9200)
    tee, tee_field = top(o, "tee", S("shirt"), neck=0.014, hem=z["chest"] - 0.12, sleeve=0.4, offset=0.003, loose=1.0, elbow=0.0, waist_fold=0.0,
                         seed=39, shoulder_seam=False, cover=False, triangles=2500)
    o.add(finish(tee, 0.002, hide=(("jacket", 0.02),)))
    o.add(knit_band(o, tee, "neck", S("shirt"), 0.012, 0.003, up=Z, colour=(0.85, 0.85, 0.85), inset=0.25, rib=0.0))
    # a hem drawcord channel and slanted pocket openings
    o.add(cl.welt(jacket, jacket.v[:, 2] - hem - 0.030, S("jacket"), where=jacket.a["trunk"] > 0.5, colour=(0.62, 0.62, 0.62)))
    for sign in (1.0, -1.0):
        slant = (jacket.v[:, 0] * sign - 0.075 * s) + (jacket.v[:, 2] - (z["belt"] - 0.01)) * 0.35
        on = (jacket.v[:, 1] < -0.03) & (np.abs(jacket.v[:, 2] - (z["belt"] - 0.01)) < 0.065 * s) & (jacket.a["trunk"] > 0.5) & (jacket.v[:, 0] * sign > 0.02)
        o.add(cl.welt(jacket, slant, S("jacket"), where=on, colour=(0.45, 0.45, 0.45), width=0.004, height=0.002))
    o.add(finish(jacket, 0.004))
    for cut in ("cuff_l", "cuff_r"):
        o.add(knit_band(o, jacket, cut, S("jacket"), 0.040, 0.005, inset=0.25, colour=(0.80, 0.80, 0.80), rib=0.18))
    o.add(hood(o, jacket, S("jacket"), S("accent")))
    o.add(zip_line(o, jacket, "front", S("metal")))
    o.add(zip_closed(o, hem + 0.01, zip_top, S("metal"), S("accent")))
    # drawstrings from the hood
    for sign in (1.0, -1.0):
        start = np.array((sign * 0.035 * s, -0.5, z["neck"] - 0.05 * s))
        zs = np.linspace(0.0, 0.13 * s, 6)
        hit, nrm, wts, ok = o.wardrobe.drop(start[None, :] + np.outer(zs, np.array((sign * 0.05, 0.0, -1.0))), Y, 0.7)
        cord = cl.carried(tube(hit + nrm * 0.004, 0.0022, n=5, slot=S("accent")), wts[2])
        o.add(cord)
        o.add(cl.carried(cylinder(hit[-1] + nrm[-1] * 0.004, hit[-1] + nrm[-1] * 0.004 - Z * 0.014, 0.0032, n=6, slot=S("metal")), wts[-1]))
    laced_boots(o, S("boots"), S("rubber"), S("leather"), S("metal"), top=1.74, laces=6, thickness=0.0055, triangles=1500)
    shoulder_bag(o, S("bag"), S("leather"), S("metal"), shoulder="r")
    o.notes.append("hip-length jacket half zipped over a tee, its hood lying down on the upper back; the satchel's strap runs over the right "
                   "shoulder to the bag on the left hip (the bag hangs on the pelvis)")


OUTFITS = {"pilot": pilot, "dock_master": dock_master, "mechanic": mechanic, "trader": trader, "bartender": bartender, "traveller": traveller}



def dress(fig, slots, spec, log):
    o = Outfit(fig, slots, spec, log)
    OUTFITS[spec["outfit"]](o)
    o.extra["notes"] = "; ".join(o.notes)
    return o.wardrobe.parts, o.hidden, o.extra
