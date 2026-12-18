"""The garment toolkit. A garment starts as a shell: the part of the body's own surface that a set
of cuts leaves (cuts are fields over the body, see people_figure), pushed out by the cloth's
looseness and relaxed so that it bridges hollows instead of clinging. Because the shell's vertices
come from body vertices it takes their skin weights, so cloth moves exactly as the body under it.
On top of that: drape (sleeves and legs widened round their bone, cloth hanging straight from the
chest or hips), folds raised where cloth gathers, real edges at hems, and the pieces sewn on
(collars, cuffs, waistbands, belts, pockets, buttons, zips) as geometry that lies on the shell.
"""

import math

import numpy as np

from people_mesh import (Mesh, Surface, box, bump, cylinder, decimate, disc, grid_faces, hash01, join, lerp, loft, orient_outward,
                         perpendiculars, resample, resample_attributes, ring, smooth_path, smooth_values, smoothstep, solidify,
                         strip, tube, unit, value_noise, Z)

BIG = 9.0


# ----------------------------------------------------------------------------------------------
# Shells.
# ----------------------------------------------------------------------------------------------

def shell(fig, cuts, offset, slot, relax=3, clearance=None, extra=None):
    """The body's surface inside all of `cuts` ({name: field}), offset outward by `offset` metres
    (a number, or one a body vertex) and relaxed. The result keeps, per vertex: "w", "n" (the
    body's normal), "body" (the point of the body under it), every field of the figure, and
    "cut_<name>" for each cut (zero along the edge that cut made)."""
    source = fig.mesh.copy()
    field = None
    for name, values in cuts.items():
        source.a["cut_" + name] = values
        field = values if field is None else np.minimum(field, values)
    source.a["inside"] = field
    source.a["offset"] = np.broadcast_to(np.asarray(offset, float), field.shape).copy()
    for name, values in (extra or {}).items():
        source.a[name] = values
    near = field[source.f].max(axis=1) > 0.0
    garment = source.keep_faces(near)
    garment = garment.clip(garment.a["inside"])
    garment.a["n"] = unit(garment.a["n"])
    garment.a["body"] = garment.v.copy()
    garment.v = garment.v + garment.a["n"] * garment.a["offset"][:, None]
    garment.slot[:] = slot
    garment.angle = 62.0
    if relax:
        relax_shell(garment, relax, clearance)
    return garment


def edge_mask(mesh):
    mask = np.zeros(len(mesh.v), bool)
    for loop in mesh.boundary_loops():
        mask[loop] = True
    return mask


def relax_shell(garment, iterations, clearance=None, strength=0.5):
    """Smooths a shell without letting it sink into the body: after every pass each vertex is put
    back at least `clearance` (default: 0.7 of its offset) off the body point under it."""
    least = garment.a["offset"] * 0.7 if clearance is None else np.broadcast_to(np.asarray(clearance, float), (len(garment.v),))
    edges = garment.edges()[0]
    free = (~edge_mask(garment)).astype(float)
    for _ in range(iterations):
        garment.v = smooth_values(garment.v, edges, 1, strength, free)
        keep_clear(garment, least)
    return garment


def keep_clear(garment, least=None):
    least = garment.a["offset"] * 0.7 if least is None else least
    height = ((garment.v - garment.a["body"]) * garment.a["n"]).sum(axis=1)
    short = np.maximum(least - height, 0.0)
    garment.v = garment.v + garment.a["n"] * short[:, None]


def hide_under(mesh, field_name, margin):
    """Drops the faces of an under-layer that lie further than `margin` inside an outer garment's
    cut (the under-layer carries the outer garment's field as an attribute)."""
    covered = mesh.a[field_name] > margin
    return mesh.keep_faces(~covered[mesh.f].all(axis=1))


# ----------------------------------------------------------------------------------------------
# Drape.
# ----------------------------------------------------------------------------------------------

def limb_axis(fig, limb, side):
    if limb == "arm":
        return [fig.head("upperarm_" + side), fig.head("lowerarm_" + side), fig.head("hand_" + side)]
    return [fig.head("thigh_" + side), fig.head("calf_" + side), fig.head("foot_" + side)]


def radial(points, axis):
    """For each point: nearest point on a polyline axis and the distance from it."""
    best = np.full(len(points), 1e9)
    foot = np.zeros_like(points)
    for a, b in zip(axis[:-1], axis[1:]):
        d = b - a
        t = np.clip(((points - a) @ d) / (d @ d), 0.0, 1.0)
        q = a + t[:, None] * d
        dist = np.linalg.norm(points - q, axis=1)
        closer = dist < best
        best[closer], foot[closer] = dist[closer], q[closer]
    return foot, best


def limb_t(fig, limb, side, points):
    """The figure's measure along a limb (0 at its root joint, 1 at elbow or knee, 2 at wrist or
    ankle) for points in space, by where they are rather than by what body vertex they came from."""
    a, b, c = limb_axis(fig, limb, side)
    points = np.asarray(points, float)
    d1, d2 = b - a, c - b
    t1 = ((points - a) @ d1) / (d1 @ d1)
    t2 = ((points - b) @ d2) / (d2 @ d2)
    q1 = a + np.clip(t1, 0.0, 1.0)[:, None] * d1
    q2 = b + np.clip(t2, 0.0, 1.0)[:, None] * d2
    first = np.linalg.norm(points - q1, axis=1) <= np.linalg.norm(points - q2, axis=1)
    return np.where(first & (t1 < 1.0), t1, np.where(t2 > 0.0, 1.0 + t2, np.minimum(t1, 1.0)))


def trim(garment, fig, hem=None, sleeve=None, leg_hem=None, inset=0.004):
    """Cuts hems and cuffs again, straight, by where the cloth now is (after it has been relaxed,
    draped and reduced its edges are no longer true): the hem at a height, sleeves and legs square
    across the limb. The cut_* attributes are renewed to match."""
    if hem is not None:
        on_trunk = (garment.a["arm_l"] + garment.a["arm_r"]) < 0.5
        garment.a["cut_hem"] = np.where(on_trunk, garment.v[:, 2] - (hem + inset), np.maximum(garment.a["cut_hem"], 0.02))
        garment = garment.clip(garment.a["cut_hem"])
    for limb, measure, names in (("arm", sleeve, ("cuff_l", "cuff_r")), ("leg", leg_hem, ("hem_l", "hem_r"))):
        if measure is None:
            continue
        for side, name in zip("lr", names):
            region = garment.a[("arm_" if limb == "arm" else "leg_") + side] > 0.5
            length = getattr(fig, ("arm_len_" if limb == "arm" else "leg_len_") + side)[1]
            t = limb_t(fig, limb, side, garment.v)
            garment.a["cut_" + name] = np.where(region, (measure - t) * length - inset, np.maximum(garment.a["cut_" + name], 0.02))
            garment = garment.clip(garment.a["cut_" + name])
    return garment


def widen_limb(garment, fig, limb, side, loose=1.0, least=None, t_range=None):
    """Makes a sleeve or trouser leg roomier: every vertex on the limb moves out from the bone to
    `loose` times its distance, and no nearer than `least` (metres; numbers or functions of t, the
    figure's measure along the limb)."""
    key = ("arm_t_" if limb == "arm" else "leg_t_") + side
    region = garment.a[("arm_" if limb == "arm" else "leg_") + side]
    t = garment.a[key]
    axis = limb_axis(fig, limb, side)
    foot, dist = radial(garment.v, axis)
    k = loose(t) if callable(loose) else loose
    want = dist * k
    if least is not None:
        want = np.maximum(want, least(t) if callable(least) else least)
    amount = region if t_range is None else region * smoothstep(t_range[0] - 0.1, t_range[0] + 0.1, t)
    new = foot + (garment.v - foot) * (want / np.maximum(dist, 1e-6))[:, None]
    garment.v = lerp(garment.v, new, np.clip(amount, 0.0, 1.0)[:, None])
    if limb == "leg":
        # the two legs must not pass through each other
        sign = 1.0 if side == "l" else -1.0
        inner = (region > 0.5) & (garment.v[:, 0] * sign < 0.006)
        garment.v[inner, 0] = sign * 0.006
    return garment


def hang(garment, fig, z_from, flare=0.0, straight=1.0, bins=72, z_to=None):
    """Cloth on the trunk below z_from hangs from the widest it is at z_from instead of following
    the waist in: at each angle round the trunk it is pushed out to the radius it has at z_from
    (times `straight`), plus `flare` metres a metre further down."""
    trunk = garment.a["trunk"] > 0.5
    y0 = -0.02 * fig.s
    v = garment.v
    angle = np.arctan2(v[:, 1] - y0, v[:, 0])
    radius = np.hypot(v[:, 0], v[:, 1] - y0)
    index = np.floor((angle + math.pi) / (2.0 * math.pi) * bins).astype(int) % bins
    band = trunk & (np.abs(v[:, 2] - z_from) < 0.02)
    reference = np.zeros(bins)
    np.maximum.at(reference, index[band], radius[band])
    for _ in range(3):
        empty = reference == 0.0
        reference[empty] = np.maximum(np.roll(reference, 1), np.roll(reference, -1))[empty]
    reference = 0.25 * np.roll(reference, 1) + 0.5 * reference + 0.25 * np.roll(reference, -1)
    below = trunk & (v[:, 2] < z_from)
    drop = z_from - v[:, 2]
    want = (reference[index] * straight + flare * drop) * smoothstep(0.0, 0.03, drop) + radius * (1.0 - smoothstep(0.0, 0.03, drop))
    if z_to is not None:
        want = lerp(want, radius, smoothstep(z_to + 0.04, z_to, v[:, 2]))
    grow = below & (want > radius)
    scale = np.where(grow, want / np.maximum(radius, 1e-6), 1.0)
    v[:, 0] *= scale
    v[:, 1] = y0 + (v[:, 1] - y0) * scale
    return garment


# ----------------------------------------------------------------------------------------------
# Folds.
# ----------------------------------------------------------------------------------------------

def ridges(u, sharp=1.6):
    """A row of rounded folds along coordinate u (one fold a unit), in -0.5..0.5."""
    return (0.5 + 0.5 * np.cos(2.0 * math.pi * u)) ** sharp - 0.4


def fold_limb(garment, fig, limb, side, centre, width, amplitude, spacing=0.028, seed=0, around=None):
    """Folds across a sleeve or leg where it gathers (at t = centre along the limb): amplitude in
    metres, spacing of the folds along the limb in metres. `around` = (direction, share) puts
    more of the fold on the side of the limb facing that direction."""
    key = ("arm_t_" if limb == "arm" else "leg_t_") + side
    region = garment.a[("arm_" if limb == "arm" else "leg_") + side]
    t = garment.a[key]
    lengths = getattr(fig, ("arm_len_" if limb == "arm" else "leg_len_") + side)
    metres = t * lengths[0]
    wobble = 0.35 * value_noise(garment.v, 0.05, seed) + 0.25 * value_noise(garment.v, 0.021, seed + 1)
    envelope = bump(t, centre, width) * region
    amount = amplitude * envelope * ridges(metres / spacing + wobble * 1.4)
    if around is not None:
        direction, share = around
        axis = limb_axis(fig, limb, side)
        foot, dist = radial(garment.v, axis)
        facing = ((garment.v - foot) / np.maximum(dist, 1e-6)[:, None]) @ unit(direction)
        amount = amount * (1.0 - share + share * np.clip(0.5 + 0.9 * facing, 0.0, 1.5))
    return push(garment, amount)


def fold_field(garment, coordinate, envelope, amplitude, seed=0, warp=1.2, noise_scale=0.05):
    """Folds along any coordinate (metres across the folds / spacing), where envelope is 1."""
    wobble = 0.4 * value_noise(garment.v, noise_scale, seed) + 0.25 * value_noise(garment.v, noise_scale * 0.4, seed + 1)
    return push(garment, amplitude * envelope * ridges(coordinate + wobble * warp))


def push(garment, amount):
    """Moves a shell along its own normals by amount (metres a vertex), remembers it as "fold"
    (for shading) and keeps the cloth off the body."""
    normals = garment.normals()
    garment.v = garment.v + normals * amount[:, None]
    garment.a["fold"] = garment.a.get("fold", np.zeros(len(garment.v))) + amount
    keep_clear(garment, garment.a["offset"] * 0.45)
    return garment


def crumple(garment, amplitude=0.0012, scale=0.035, seed=0):
    """A little unevenness all over, so that no stretch of cloth is dead smooth."""
    return push(garment, amplitude * (value_noise(garment.v, scale, seed) + 0.5 * value_noise(garment.v, scale * 0.45, seed + 3)))


# ----------------------------------------------------------------------------------------------
# Colour on cloth.
# ----------------------------------------------------------------------------------------------

def start_colour(garment, weave=0.03, seed=0):
    count = len(garment.v)
    c = np.ones((count, 3))
    c *= (1.0 - weave * (0.5 + 0.5 * value_noise(garment.v, 0.06, seed)) - weave * 0.5 * (0.5 + 0.5 * value_noise(garment.v, 0.012, seed + 1)))[:, None]
    garment.a["c"] = c.astype(np.float32)
    return garment


def shade_folds(garment, strength=18.0):
    """Darkens the valleys of the folds raised so far and lightens their crests a touch."""
    fold = garment.a.get("fold")
    if fold is None:
        return garment
    factor = np.clip(1.0 + fold * strength * 1.6, 0.80, 1.0)
    garment.a["c"] = (garment.a["c"] * factor[:, None]).astype(np.float32)
    return garment


def reduce(garment, triangles):
    """Brings a shell down to about `triangles` (its attributes are read back off the original)."""
    if garment.triangles() <= triangles:
        return garment
    return decimate(garment, triangles / garment.triangles())


def darken(garment, amount, colour=(0.6, 0.6, 0.6)):
    """Multiplies the colour toward `colour` by amount (0..1 a vertex)."""
    c = garment.a["c"].astype(float)
    garment.a["c"] = (c * (1.0 + (np.asarray(colour)[None, :] - 1.0) * np.clip(amount, 0.0, 1.0)[:, None])).astype(np.float32)
    return garment


def isolines(garment, field, where=None, shortest=0.03):
    """The zero lines of `field` over a garment as polylines: a list of (points, normals,
    weights), each run cut down to where `where` (0..1 a vertex) is over a half."""
    field = np.asarray(field, float).copy()
    field[np.abs(field) < 1e-9] = 1e-9
    f = garment.f
    sign = field[f] > 0.0
    mixed = sign.any(axis=1) & ~sign.all(axis=1)
    normals_all = garment.normals()
    weights_all = garment.a["w"]
    where = np.ones(len(field)) if where is None else np.asarray(where, float)
    links = {}
    for tri in f[mixed]:
        keys = []
        for i in range(3):
            a, b = int(tri[i]), int(tri[(i + 1) % 3])
            if (field[a] > 0.0) != (field[b] > 0.0):
                keys.append((min(a, b), max(a, b)))
        if len(keys) == 2:
            links.setdefault(keys[0], []).append(keys[1])
            links.setdefault(keys[1], []).append(keys[0])
    out = []
    seen = set()

    def point(key):
        a, b = key
        t = field[a] / (field[a] - field[b])
        return (lerp(garment.v[a], garment.v[b], t), lerp(normals_all[a], normals_all[b], t),
                lerp(weights_all[a].astype(float), weights_all[b].astype(float), t), lerp(where[a], where[b], t))

    for start in list(links):
        if start in seen or len(links[start]) != 1:
            continue
        chains = [start]
        seen.add(start)
        current = start
        while True:
            options = [k for k in links[current] if k not in seen]
            if not options:
                break
            current = options[0]
            seen.add(current)
            chains.append(current)
        out.append(chains)
    for start in list(links):          # what is left are closed loops
        if start in seen:
            continue
        chains = [start]
        seen.add(start)
        current = start
        while True:
            options = [k for k in links[current] if k not in seen]
            if not options:
                break
            current = options[0]
            seen.add(current)
            chains.append(current)
        chains.append(start)
        out.append(chains)
    lines = []
    for chain in out:
        data = [point(key) for key in chain]
        on = np.array([d[3] > 0.5 for d in data])
        i = 0
        while i < len(data):
            if not on[i]:
                i += 1
                continue
            j = i
            while j < len(data) and on[j]:
                j += 1
            pts = np.array([d[0] for d in data[i:j]])
            if len(pts) >= 3 and np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() >= shortest:
                lines.append((pts, np.array([d[1] for d in data[i:j]]), np.array([d[2] for d in data[i:j]])))
            i = j
    return lines


def even_line(points, normals, weights, spacing, smooth=2):
    """Resamples a polyline (with its normals and weights) to even spacing and smooths it."""
    seg = np.linalg.norm(np.diff(points, axis=0), axis=1)
    s = np.concatenate(((0.0,), np.cumsum(seg)))
    count = max(3, int(round(s[-1] / spacing)) + 1)
    targets = np.linspace(0.0, s[-1], count)
    def take(values):
        return np.stack([np.interp(targets, s, values[:, k]) for k in range(values.shape[1])], axis=1)
    path = take(points)
    if smooth:
        path = smooth_path(path, smooth)
    return path, unit(smooth_path(take(normals), 2)), take(weights)


def welt(garment, field, slot, where=None, width=0.0022, height=0.0011, colour=(0.62, 0.62, 0.62), spacing=0.016, lift=0.0004,
         double=0.0):
    """A sewn seam shown as a narrow ridge lying on the cloth along the zero line of `field`
    (with double: two ridges that far apart, as on jeans). Returns a mesh, or None."""
    parts = []
    for points, normals, weights in isolines(garment, field, where):
        path, normals, weights = even_line(points, normals, weights, spacing)
        for shift in ((0.0,) if not double else (-0.5 * double, 0.5 * double)):
            profile = np.array([(shift - width, -0.0006), (shift, height), (shift + width, -0.0006)])
            ridge = sweep(path + normals * lift, normals, weights, profile, slot, angle=180.0, colour=colour)
            parts.append(ridge)
    return join(parts) if parts else None


def tint_inside(garment, field, colour, soft=0.004):
    """Colours the cloth where field > 0, fading over `soft` metres (a welt along the edge
    hides the fade)."""
    return darken(garment, smoothstep(-soft * 0.5, soft * 0.5, np.asarray(field, float)), colour)


def panel(garment, field, slot=None, colour=None):
    """Everything where field > 0 becomes another slot and/or colour, with a clean edge."""
    garment.a["_panel"] = np.asarray(field, float)
    out, side = garment.split(garment.a["_panel"])
    if slot is not None:
        out.slot[side] = slot
    if colour is not None:
        inside = np.zeros(len(out.v), bool)
        inside[np.unique(out.f[side])] = True
        strict = inside & (out.a["_panel"] > 0.0005)
        darken(out, strict.astype(float), colour)
    out.a.pop("_panel", None)
    return out


# ----------------------------------------------------------------------------------------------
# Edges and what is sewn along them.
# ----------------------------------------------------------------------------------------------

def edge_runs(garment, cut, reach=0.02):
    """The stretches of the garment's boundary that the cut named `cut` made: a list of (ordered
    vertex array, whether it is a whole loop), longest first. A boundary vertex belongs to the
    cut whose field is nearest zero there."""
    names = [k for k in garment.a if k.startswith("cut_")]
    values = np.abs(np.stack([garment.a[k] for k in names], axis=1))
    mine = names.index("cut_" + cut)
    label = np.argmin(values, axis=1)
    runs = []
    for loop in garment.boundary_loops():
        on = (label[loop] == mine) & (values[loop, mine] < reach)
        n = len(loop)
        # close gaps of a vertex or two
        for _ in range(2):
            on = on | (np.roll(on, 1) & np.roll(on, -1))
        if on.all():
            runs.append((loop, True))
            continue
        if not on.any():
            continue
        start = next(i for i in range(n) if on[i] and not on[i - 1])
        current = []
        for i in range(n):
            k = (start + i) % n
            if on[k]:
                current.append(loop[k])
            elif current:
                runs.append((np.array(current), False))
                current = []
        if current:
            runs.append((np.array(current), False))
    runs = [run for run in runs if len(run[0]) >= 4]
    runs.sort(key=lambda run: -len(run[0]))
    return runs


def path_of(garment, run, closed, spacing=0.012, smooth=1):
    """An even, smoothed path along an edge run with, at each of its points, the garment's own
    normal and skin weights."""
    points = garment.v[run]
    if smooth:
        points = smooth_path(points, smooth, closed)
    seg = np.linalg.norm(np.diff(np.concatenate((points, points[:1])) if closed else points, axis=0), axis=1)
    s = np.concatenate(((0.0,), np.cumsum(seg)))
    total = s[-1]
    count = max(4, int(round(total / spacing)))
    targets = np.linspace(0.0, total, count + 1)[:-1] if closed else np.linspace(0.0, total, count + 1)
    index = np.clip(np.searchsorted(s, targets, side="right") - 1, 0, len(seg) - 1)
    t = np.clip((targets - s[index]) / np.maximum(seg[index], 1e-9), 0.0, 1.0)
    nxt = (index + 1) % len(run) if closed else np.minimum(index + 1, len(run) - 1)
    normals_all = garment.normals()
    path = lerp(points[index], points[nxt], t[:, None])
    normals = unit(lerp(normals_all[run][index], normals_all[run][nxt], t[:, None]))
    normals = unit(smooth_path(normals, 3, closed))
    weights = lerp(garment.a["w"][run][index].astype(float), garment.a["w"][run][nxt].astype(float), t[:, None])
    return path, normals, weights, targets / max(total, 1e-9)


def sweep(path, normals, weights, profile, slot, closed=False, up=None, angle=50.0, colour=None, flip_side=False):
    """A solid section swept along a path on a garment. `profile` is (k, 2) or (n, k, 2): across
    (along the side direction: normal x tangent, turned to point the way `up` does if given)
    and out (along the normal). Weights follow the path."""
    path = np.asarray(path, float)
    n = len(path)
    if closed:
        tangent = np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)
    else:
        tangent = np.empty_like(path)
        tangent[1:-1] = path[2:] - path[:-2]
        tangent[0], tangent[-1] = path[1] - path[0], path[-1] - path[-2]
    tangent = unit(tangent)
    side = unit(np.cross(normals, tangent))
    if up is not None and (side @ np.asarray(up, float)).sum() < 0.0:
        side = -side
    if flip_side:
        side = -side
    profile = np.asarray(profile, float)
    if profile.ndim == 2:
        profile = np.broadcast_to(profile, (n,) + profile.shape)
    k = profile.shape[1]
    rings = path[:, None, :] + profile[:, :, 0:1] * side[:, None, :] + profile[:, :, 1:2] * normals[:, None, :]
    v = rings.reshape(-1, 3)
    f = grid_faces(n, k, close_cols=True, close_rows=closed)
    w = np.repeat(weights, k, axis=0)
    if not closed:
        count = len(v)
        centres = np.array((rings[0].mean(axis=0), rings[-1].mean(axis=0)))
        ids0, ids1 = np.arange(k), np.arange(k) + (n - 1) * k
        fan0 = np.stack((np.full(k, count), np.roll(ids0, -1), ids0), axis=1)
        fan1 = np.stack((np.full(k, count + 1), ids1, np.roll(ids1, -1)), axis=1)
        v = np.concatenate((v, centres))
        f = np.concatenate((f, fan0, fan1))
        w = np.concatenate((w, weights[:1], weights[-1:]))
    mesh = orient_outward(Mesh(v, f, slot, angle))
    mesh.a["w"] = w.astype(np.float32)
    shade = np.ones((len(v), 3)) if colour is None else np.broadcast_to(np.asarray(colour, float), (len(v), 3)).copy()
    mesh.a["c"] = shade.astype(np.float32)
    return mesh


def ribbed(mesh, path_count, k, closed, strength=0.25, every=2):
    """Darkens every other ring of a swept band: knitted ribbing."""
    c = mesh.a["c"].astype(float)
    rows = np.arange(path_count * k) // k
    stripes = 1.0 - strength * ((rows // 1) % every == 0)
    c[:path_count * k] *= stripes[:, None]
    mesh.a["c"] = c.astype(np.float32)
    return mesh


def rounded_band(width, thick, lift=0.0, steps=6):
    """Profile of a soft band lying on the cloth: `width` across (from 0 toward -across... centred
    on 0), bulging `thick` out; sits `lift` above the cloth."""
    pts = []
    for i in range(steps + 1):
        a = math.pi * i / steps
        pts.append((-0.5 * width * math.cos(a), lift + thick * math.sin(a) ** 0.6))
    pts += [(0.5 * width, -0.002), (-0.5 * width, -0.002)]
    return np.array(pts)


def collar_profile(stand, fall, lean=0.004, thick=0.0028, spread=0.012):
    """Profile of a shirt collar: a stand going up (across = up the neck) leaning in, folded over
    into a fall that comes back down outside it."""
    return np.array([
        (-0.004, -0.001), (stand * 0.5, -lean * 0.6), (stand, -lean), (stand + thick, -lean + thick * 0.8),
        (stand + thick * 0.3, thick + 0.002), (stand - fall * 0.5, spread * 0.6 + thick), (stand - fall, spread + thick),
        (stand - fall, spread), (stand - fall * 0.5, spread * 0.6), (stand - thick, thick * 0.5), (stand * 0.5, 0.0015), (-0.004, 0.0015),
    ])


def stand_profile(height, thick=0.004, lean=0.006):
    """Profile of a stand-up collar or a knitted neckband."""
    return np.array([(-0.004, -0.0015), (height * 0.5, -lean * 0.5), (height, -lean), (height + thick * 0.5, -lean + thick * 0.5),
                     (height, -lean + thick), (height * 0.5, thick - lean * 0.4), (-0.004, thick)])


def roll_profile(width, thick, rolls=3):
    """Profile of a rolled-up sleeve: a thick band with the turns of the roll showing."""
    pts = [(-0.5 * width, -0.002)]
    n = rolls * 4
    for i in range(n + 1):
        u = i / n
        across = (u - 0.5) * width
        pts.append((across, thick * (0.55 + 0.45 * abs(math.sin(u * rolls * math.pi)) ** 0.7) * math.sin(u * math.pi) ** 0.25))
    pts.append((0.5 * width, -0.002))
    return np.array(pts)


def taper_profile(profile, path_t, ends=0.06, amount=0.0):
    """One profile a path point, shrunk toward `amount` of its size at the path's two ends."""
    profile = np.asarray(profile, float)
    scale = lerp(amount, 1.0, smoothstep(0.0, ends, path_t) * smoothstep(1.0, 1.0 - ends, path_t))
    return profile[None, :, :] * scale[:, None, None]


# ----------------------------------------------------------------------------------------------
# Things placed on the clothes: found by casting rays at what has been built so far.
# ----------------------------------------------------------------------------------------------

class Wardrobe:
    """Collects a figure's garments and answers "where is the outside of the clothes here?"."""

    def __init__(self, fig):
        self.fig = fig
        self.parts = []
        self._surface = None
        self._count = -1

    def add(self, mesh):
        if mesh is not None and len(mesh.f):
            self.parts.append(mesh)
        return mesh

    def surface(self):
        if self._count != len(self.parts):
            base = [Mesh(p.v, p.f, 0, w=p.a["w"]) for p in self.parts if "w" in p.a]
            body = Mesh(self.fig.v, self.fig.tris, 0, w=self.fig.w)
            self._surface = Surface(join(base + [body]))
            self._count = len(self.parts)
        return self._surface

    def outer(self, origin, direction, reach=0.6):
        """Farthest hit along a ray cast outward from inside the figure, with its normal and
        weights: (points, normals, weights, hit flags). origin/direction are arrays (n, 3)."""
        surface = self.surface()
        origin = np.asarray(origin, float)
        direction = unit(np.broadcast_to(np.asarray(direction, float), origin.shape))
        points = origin.copy()
        faces = np.full(len(origin), -1, np.int64)
        start = origin.copy()
        remaining = np.full(len(origin), reach)
        active = np.ones(len(origin), bool)
        for _ in range(8):
            ids = np.nonzero(active)[0]
            if len(ids) == 0:
                break
            hit, face, dist = surface.ray(start[ids], direction[ids], 1.0)
            got = (face >= 0) & (dist <= remaining[ids])
            points[ids[got]] = hit[got]
            faces[ids[got]] = face[got]
            remaining[ids[got]] -= dist[got] + 0.0005
            start[ids[got]] = hit[got] + direction[ids[got]] * 0.0005
            active[ids[~got]] = False
        ok = faces >= 0
        weights = surface.read("w", points, faces)
        normals = surface.read("n", points, faces)
        normals = np.where(((normals * direction).sum(axis=1) < 0.0)[:, None], -normals, normals)
        return points, unit(normals), weights, ok

    def drop(self, origin, direction, reach=0.5):
        """First hit of rays cast from outside toward the figure: (points, normals, weights, ok)."""
        surface = self.surface()
        origin = np.asarray(origin, float)
        direction = unit(np.broadcast_to(np.asarray(direction, float), origin.shape))
        hit, face, dist = surface.ray(origin, direction, reach)
        ok = face >= 0
        normals = surface.read("n", hit, face)
        normals = np.where(((normals * direction).sum(axis=1) > 0.0)[:, None], -normals, normals)
        return hit, unit(normals), surface.read("w", hit, face), ok

    def ring(self, z, count=72, y0=None, reach=0.33, tilt=0.0):
        """A closed path round the trunk at height z on the outside of the clothes (tilt lowers
        the front: metres of drop at the front relative to the back)."""
        y0 = -0.02 * self.fig.s if y0 is None else y0
        angles = np.arange(count) * (2.0 * math.pi / count)
        direction = np.stack((np.cos(angles), np.sin(angles), np.zeros(count)), axis=1)
        origin = np.stack((np.zeros(count), np.full(count, y0), z + tilt * 0.5 * np.sin(angles)), axis=1)
        points, normals, weights, ok = self.outer(origin, direction, reach)
        flat = unit(normals * np.array((1.0, 1.0, 0.25)))
        return points, flat, weights

    def limb_ring(self, limb, side, t, count=28, reach=0.2):
        """A closed path round an arm or leg at measure t along it."""
        axis = limb_axis(self.fig, limb, side)
        i = int(min(max(math.floor(t), 0), 1))
        a, b = axis[i], axis[i + 1]
        centre = lerp(a, b, t - i)
        along = unit(b - a)
        e1, e2 = perpendiculars(along)
        angles = np.arange(count) * (2.0 * math.pi / count)
        direction = np.outer(np.cos(angles), e1) + np.outer(np.sin(angles), e2)
        origin = np.repeat(centre[None, :], count, axis=0)
        points, normals, weights, ok = self.outer(origin, direction, reach)
        return points, unit(direction), weights, along

    def patch(self, centre, across, up, width, height, nx=7, ny=7, toward=None, stand_off=0.08):
        """A grid of points lying on the clothes round `centre` (a point near the surface),
        spanning width along `across` and height along `up`: (points (ny, nx, 3), normals,
        weights)."""
        across, up = unit(across), unit(up)
        toward = -unit(np.cross(across, up)) if toward is None else unit(toward)
        xs = np.linspace(-0.5, 0.5, nx) * width
        ys = np.linspace(-0.5, 0.5, ny) * height
        gx, gy = np.meshgrid(xs, ys)
        origin = np.asarray(centre) + gx.reshape(-1, 1) * across + gy.reshape(-1, 1) * up - toward * stand_off
        hit, normals, weights, ok = self.drop(origin, toward, stand_off * 4.0)
        # where a ray missed, fall back on the plane through the centre
        hit[~ok] = origin[~ok] + toward * stand_off
        normals[~ok] = -toward
        if (~ok).any() and ok.any():
            weights[~ok] = weights[ok].mean(axis=0)
        return hit.reshape(ny, nx, 3), normals.reshape(ny, nx, 3), weights.reshape(ny, nx, -1)


def slab(points, normals, weights, slot, height, edge=0.0, bulge=0.0, sink=0.0015, angle=40.0, colour=None, rigid=False):
    """A thick patch (a pocket, a flap, a tab) from a grid of surface points: raised by `height`
    (plus `bulge` in the middle, and only `edge` at the rim if edge > 0), closed underneath."""
    ny, nx = points.shape[:2]
    u = np.linspace(-1.0, 1.0, nx)[None, :]
    v = np.linspace(-1.0, 1.0, ny)[:, None]
    dome = np.clip(1.0 - u * u, 0.0, 1.0) * np.clip(1.0 - v * v, 0.0, 1.0)
    lift = height + bulge * dome ** 0.6
    top = points + normals * lift[:, :, None]
    sheet = Mesh(top.reshape(-1, 3), grid_faces(ny, nx), slot, angle)
    n_flat = normals.reshape(-1, 3)
    if (sheet.face_normals() * n_flat[sheet.f[:, 0]]).sum() < 0.0:
        sheet.flip()
    w = weights.reshape(ny * nx, -1)
    if rigid:
        w = np.repeat(w.mean(axis=0, keepdims=True), ny * nx, axis=0)
    sheet.a["w"] = w.astype(np.float32)
    sheet.a["c"] = np.ones((ny * nx, 3), np.float32) if colour is None else np.broadcast_to(np.asarray(colour, np.float32), (ny * nx, 3)).copy()
    if nx >= 5 and ny >= 5:
        # a line of stitching: the rim of the top face a shade darker
        rim_ = np.zeros((ny, nx), bool)
        rim_[0, :] = rim_[-1, :] = rim_[:, 0] = rim_[:, -1] = True
        sheet.a["c"][rim_.reshape(-1)] *= 0.74
    solid = solidify(sheet, 1.0, normals=n_flat * (lift.reshape(-1) + sink)[:, None])
    solid.angle = angle
    return solid


def button_row(wardrobe, start, end, count, slot, radius=0.0055, toward=None, tall=0.002, colour=(1.0, 1.0, 1.0)):
    """Buttons from start to end (points near the surface), each standing on the clothes."""
    points = lerp(np.asarray(start, float)[None, :], np.asarray(end, float)[None, :], np.linspace(0.0, 1.0, count)[:, None])
    toward = np.array((0.0, 1.0, 0.0)) if toward is None else unit(toward)
    hit, normals, weights, ok = wardrobe.drop(points - toward * 0.08, toward, 0.7)
    parts = []
    for i in range(count):
        if not ok[i]:
            continue
        button = disc(hit[i] + normals[i] * 0.0006, normals[i], radius, tall, n=10, slot=slot, dome=0.3)
        button.a["w"] = np.repeat(weights[i][None, :], len(button.v), axis=0).astype(np.float32)
        button.a["c"] = np.broadcast_to(np.asarray(colour, np.float32), (len(button.v), 3)).copy()
        parts.append(button)
    return join(parts) if parts else None


def rigid(mesh, fig, bone, colour=None):
    """Hangs a whole mesh on one bone."""
    w = np.zeros((len(mesh.v), fig.w.shape[1]), np.float32)
    w[:, fig.sk.index[bone]] = 1.0
    mesh.a["w"] = w
    if "c" not in mesh.a:
        mesh.a["c"] = np.ones((len(mesh.v), 3), np.float32)
    if colour is not None:
        mesh.a["c"] = (mesh.a["c"] * np.asarray(colour, np.float32)).astype(np.float32)
    return mesh


def carried(mesh, weights, colour=None):
    """Hangs a whole mesh on one set of weights (those of the cloth it is fixed to)."""
    mesh.a["w"] = np.repeat(np.asarray(weights, np.float32)[None, :], len(mesh.v), axis=0)
    if "c" not in mesh.a:
        mesh.a["c"] = np.ones((len(mesh.v), 3), np.float32)
    if colour is not None:
        mesh.a["c"] = (mesh.a["c"] * np.asarray(colour, np.float32)).astype(np.float32)
    return mesh


def belt(wardrobe, z, slot, metal_slot, width=0.036, thick=0.0042, tilt=0.012, buckle=True, loops_slot=None, holes=True):
    """A belt round the waist on top of whatever is there, with a frame buckle in front."""
    fig = wardrobe.fig
    path, normals, weights = wardrobe.ring(z, 80, tilt=tilt)
    path = smooth_path(path, 2, True)
    profile = np.array([(-0.5 * width, 0.0005), (-0.5 * width, thick), (-0.5 * width + 0.003, thick + 0.0008), (0.5 * width - 0.003, thick + 0.0008),
                        (0.5 * width, thick), (0.5 * width, 0.0005)])
    strap = sweep(path, normals, weights, profile, slot, closed=True, up=Z, angle=40.0)
    k = len(profile)
    c = strap.a["c"].astype(float)
    column = np.arange(len(strap.v)) % k
    c[(column == 2) | (column == 3)] *= 0.92
    strap.a["c"] = c.astype(np.float32)
    parts = [strap]
    front = int(np.argmin(path[:, 1]))
    if buckle:
        p, n = path[front], normals[front]
        side = unit(np.cross(Z, n))
        centre = p + n * (thick + 0.0025)
        w = weights[front]
        frame_w, frame_h, bar = 0.024, width * 0.5 + 0.006, 0.0035
        for dx, dz, hx, hz in ((-frame_w, 0.0, bar * 0.5, frame_h), (frame_w, 0.0, bar * 0.5, frame_h),
                               (0.0, frame_h - bar * 0.5, frame_w, bar * 0.5), (0.0, -frame_h + bar * 0.5, frame_w, bar * 0.5)):
            parts.append(carried(box(centre + side * dx + Z * dz, side, Z, n, hx, hz, 0.0022, metal_slot), w))
        parts.append(carried(box(centre + side * 0.004 + n * 0.0015, side, Z, n, frame_w * 0.75, 0.0016, 0.0014, metal_slot), w))
        # the belt's free end, tucked through a keeper
        keeper = front + 5
        parts.append(carried(box(path[keeper] + normals[keeper] * (thick + 0.0012), unit(np.cross(Z, normals[keeper])), Z, normals[keeper],
                                 0.004, width * 0.5 + 0.002, 0.0016, slot), weights[keeper], (0.8, 0.8, 0.8)))
    if loops_slot is not None:
        for index in (front + 9, front - 9, front + 24, front - 24, front + 40):
            i = index % len(path)
            parts.append(carried(box(path[i] + normals[i] * (thick * 0.5 + 0.001), unit(np.cross(Z, normals[i])), Z, normals[i],
                                     0.006, width * 0.5 + 0.007, thick * 0.5 + 0.0016, loops_slot), weights[i], (0.85, 0.85, 0.85)))
    return join(parts), (path, normals, weights)


def strap_on(wardrobe, path, slot, width=0.03, thick=0.004, spacing=0.012, toward_centre=None):
    """A strap lying on the clothes along a rough path of points near the surface (each is
    dropped onto the clothes from outside)."""
    path = resample(np.asarray(path, float), spacing=spacing)
    fig = wardrobe.fig
    centre = np.array((0.0, -0.02, 0.0)) if toward_centre is None else np.asarray(toward_centre)
    inward = unit((centre - path) * np.array((1.0, 1.0, 0.0)))
    hit, normals, weights, ok = wardrobe.drop(path - inward * 0.10, inward, 0.4)
    hit[~ok] = path[~ok]
    normals[~ok] = -inward[~ok]
    hit = smooth_path(hit, 2)
    normals = unit(smooth_path(normals, 2))
    profile = np.array([(-0.5 * width, 0.0004), (-0.5 * width, thick), (0.5 * width, thick), (0.5 * width, 0.0004)])
    return sweep(hit, normals, weights, profile, slot, angle=40.0), (hit, normals, weights)


# ----------------------------------------------------------------------------------------------
# Boots and shoes.
# ----------------------------------------------------------------------------------------------

def remesh(mesh, voxel):
    """Blender's voxel remesh: one watertight skin round whatever the mesh encloses."""
    import bpy
    data = bpy.data.meshes.new("remesh")
    data.from_pydata(mesh.v.tolist(), [], mesh.f.tolist())
    data.update()
    obj = bpy.data.objects.new("remesh", data)
    bpy.context.scene.collection.objects.link(obj)
    modifier = obj.modifiers.new("Remesh", "REMESH")
    modifier.mode = "VOXEL"
    modifier.voxel_size = voxel
    modifier.adaptivity = 0.0
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    result = obj.evaluated_get(depsgraph).to_mesh()
    co = np.empty(len(result.vertices) * 3)
    result.vertices.foreach_get("co", co)
    result.calc_loop_triangles()
    tris = np.empty(len(result.loop_triangles) * 3, dtype=np.int32)
    result.loop_triangles.foreach_get("vertices", tris)
    out = Mesh(co.reshape(-1, 3), tris.reshape(-1, 3), 0, 180.0)
    obj.evaluated_get(depsgraph).to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(data)
    return out


def boot(fig, side, slot, sole_slot, top=1.72, thickness=0.005, sole=0.022, triangles=2200, toe_lift=0.004, lace_slot=None,
         metal_slot=None, laces=6, cuff=0.008, toe_cap=True, colour_seed=0):
    """A boot (or, with `top` near 2, a shoe) round one foot: the foot and shin's own shape grown
    by the leather's thickness and remeshed into one smooth skin, the toes rounded into a toe box,
    flat underneath, on a sole whose outline is the boot's own footprint; laced up the front.
    `top` is how far up the leg it reaches (the figure's measure: 1 = knee, 2 = ankle)."""
    sign = 1.0 if side == "l" else -1.0
    t = fig.F["leg_t_" + side]
    region = fig.F["leg_" + side]
    ankle, ball = fig.head("foot_" + side), fig.head("ball_" + side)
    floor = fig.info["sole_top_" + side]                       # underside of the bare foot
    forward = unit((ball - ankle) * np.array((1.0, 1.0, 0.0)))
    across = np.array((-forward[1], forward[0], 0.0)) * sign     # toward the outside of the foot
    source = fig.mesh.copy()
    source.a = {"n": fig.n, "t": t}
    inside = np.where(region > 0.5, (t - (top - 0.12)) * fig.leg_len_l[1], -BIG)
    source.a["inside"] = inside
    foot = source.keep_faces(inside[source.f].max(axis=1) > 0.0)
    foot = foot.clip(foot.a["inside"])
    grown = foot.copy()
    grown.v = foot.v + unit(foot.a["n"]) * thickness
    # close the top so that the remesh sees a solid
    caps = []
    for loop in grown.boundary_loops():
        centre = grown.v[loop].mean(axis=0)
        n = len(loop)
        caps.append(Mesh(np.concatenate((grown.v[loop], centre[None, :])), np.stack((np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)), axis=1)))
    solid = join([Mesh(grown.v, grown.f)] + caps)
    skin = remesh(solid, 0.0055)
    # round the toes into a toe box and smooth the whole thing, never shrinking into the foot
    body = Surface(Mesh(foot.v, foot.f))
    along = (skin.v - ankle) @ forward
    toe_start = (ball - ankle) @ forward - 0.01
    edges = skin.edges()[0]
    for i in range(14):
        before = skin.v.copy()
        skin.smooth(1, 0.6, edges=edges)
        toes = smoothstep(toe_start - 0.02, toe_start + 0.02, along)
        if i < 8:
            # in the toe box only ever move outward (fills the dips between and over the toes)
            hits, faces, dist = body.nearest(skin.v)
            out_dir = unit(skin.v - hits)
            moved_in = ((skin.v - before) * out_dir).sum(axis=1) < 0.0
            hold = moved_in & (toes > 0.3)
            skin.v[hold] = before[hold]
    hits, faces, dist = body.nearest(skin.v)
    short = np.maximum(thickness * 0.8 - dist, 0.0)
    skin.v = skin.v + unit(skin.v - hits) * short[:, None]
    # toe box: a little taller and blunter
    toes = smoothstep(toe_start - 0.01, toe_start + 0.04, along)
    skin.v[:, 2] += toe_lift * toes * smoothstep(floor + 0.005, floor + 0.03, skin.v[:, 2])
    # flat underneath
    bottom = floor - 0.001
    skin.v[:, 2] = np.maximum(skin.v[:, 2], bottom)
    # cut the top open at the height asked for
    measure = Surface(Mesh(fig.v, fig.tris, 0, t=t, w=fig.w))
    hits, faces, _ = measure.nearest(skin.v)
    skin.a["t"] = measure.read("t", hits, faces)
    skin.a["w"] = measure.read("w", hits, faces).astype(np.float32)
    skin = skin.clip(skin.a["t"] - top)
    skin = skin.keep_faces(skin.v[skin.f].mean(axis=1)[:, 2] > bottom + 0.0005)       # the underside is the sole's job
    if skin.triangles() > triangles:
        skin = decimate(skin, triangles / skin.triangles())
    normals = skin.normals()
    skin.slot[:] = slot
    skin.angle = 180.0
    c = np.ones((len(skin.v), 3))
    c *= (1.0 - 0.08 * (0.5 + 0.5 * value_noise(skin.v, 0.02, colour_seed)))[:, None]
    along = (skin.v - ankle) @ forward
    sideways = (skin.v - ankle) @ across
    if toe_cap:
        cap_line = toe_start + 0.022
        c *= (1.0 - 0.45 * bump(along, cap_line, 0.004) * (skin.v[:, 2] < floor + 0.075))[:, None]
        c *= (1.0 - 0.10 * smoothstep(cap_line, cap_line + 0.004, along))[:, None]
    # the seam up the back and the line where upper meets sole
    c *= (1.0 - 0.35 * bump(sideways, 0.0, 0.003) * (along < -0.035))[:, None]
    c *= (1.0 - 0.30 * smoothstep(floor + 0.012, floor + 0.002, skin.v[:, 2]))[:, None]
    # scuffs and dirt low down and on the toe
    c *= (1.0 - 0.22 * smoothstep(floor + 0.07, floor, skin.v[:, 2]) * (0.5 + 0.5 * value_noise(skin.v, 0.012, colour_seed + 2)))[:, None]
    skin.a["c"] = c.astype(np.float32)
    parts = [skin]
    # the padded top edge
    top_loops = [loop for loop in skin.boundary_loops() if np.abs(skin.a["t"][loop] - top).max() < 0.03]
    if top_loops and cuff > 0.0:
        loop = max(top_loops, key=len)
        path = smooth_path(skin.v[loop], 2, True)
        path = resample(path, spacing=0.012, closed=True)
        centre = path.mean(axis=0)
        outward = unit((path - centre) * np.array((1.0, 1.0, 0.2)))
        measure2 = Surface(Mesh(skin.v, skin.f, 0, w=skin.a["w"]))
        hits, faces, _ = measure2.nearest(path)
        weights = measure2.read("w", hits, faces)
        profile = np.array([(-cuff, -0.003), (-cuff, 0.003), (0.0, 0.0045), (cuff * 0.6, 0.003), (cuff * 0.6, -0.003), (0.0, -0.0045)])
        parts.append(sweep(path, outward, weights, profile, slot, closed=True, up=Z, angle=180.0, colour=(0.8, 0.8, 0.8)))
    # the sole: the boot's own footprint, a little proud all round
    low = skin.v[skin.v[:, 2] < floor + 0.018]
    mid = low.mean(axis=0)
    count = 44
    angles = np.arange(count) * (2.0 * math.pi / count)
    rel = low - mid
    u, s_ = rel @ forward, rel @ across
    stretch = (u.max() - u.min()) / max(s_.max() - s_.min(), 1e-6)
    theta = np.arctan2(s_ * stretch, u)
    radius = np.hypot(u, s_ * stretch)
    index = np.floor((theta + math.pi) / (2.0 * math.pi) * count).astype(int) % count
    reach = np.zeros(count)
    np.maximum.at(reach, index, radius)
    for _ in range(2):
        reach = np.maximum(reach, 0.5 * (np.roll(reach, 1) + np.roll(reach, -1)))
    reach = 0.25 * np.roll(reach, 1) + 0.5 * reach + 0.25 * np.roll(reach, -1)
    centres = (np.arange(count) + 0.5) / count * 2.0 * math.pi - math.pi
    ground = floor - sole

    def outline(grow, z):
        r = reach + grow
        pu, ps = r * np.cos(centres), r * np.sin(centres) / stretch
        return mid * np.array((1.0, 1.0, 0.0)) + np.outer(pu, forward) + np.outer(ps, across) + np.array((0.0, 0.0, z))

    rings = [outline(0.0005, ground), outline(0.0035, ground + 0.003), outline(0.0045, floor - 0.004), outline(0.0045, floor + 0.003),
             outline(0.0005, floor + 0.006)]
    tread = loft(np.array(rings), sole_slot, closed=True, caps=(True, False), angle=50.0)
    orient_outward(tread)
    hits, faces, _ = measure.nearest(tread.v + np.array((0.0, 0.0, sole + 0.01)))
    tread.a["w"] = measure.read("w", hits, faces).astype(np.float32)
    shade = np.ones((len(tread.v), 3))
    shade *= (1.0 - 0.30 * smoothstep(ground + 0.008, ground, tread.v[:, 2]))[:, None]
    tread.a["c"] = shade.astype(np.float32)
    parts.append(tread)
    # laces: criss-crossed up the front between two rows of eyelets
    if lace_slot is not None and laces > 0:
        centre_surface = Surface(Mesh(skin.v, skin.f, 0, w=skin.a["w"], n=skin.normals()))
        # the line up the front of the boot: from behind the toe box, over the instep, up the shin
        instep_a = ankle + forward * ((ball - ankle) @ forward * 0.62)
        instep_b = ankle + forward * 0.035
        shin_top = lerp(fig.head("calf_" + side), ankle, (top + 0.04) - 1.0)
        line = [instep_a + np.array((0.0, 0.0, 0.0)), instep_b + np.array((0.0, 0.0, 0.02))]
        if top < 1.9:
            line.append(shin_top + forward * 0.03)
        line = resample(np.array(line), count=laces)
        eyes = []
        for p in line:
            row = []
            for sgn in (-1.0, 1.0):
                start = p + across * sgn * 0.016 + forward * 0.12 + np.array((0.0, 0.0, 0.16))
                aim = unit(p + across * sgn * 0.016 - start)
                hit, face, dist = centre_surface.ray(start[None, :], aim[None, :], 0.5)
                if face[0] < 0:
                    row = None
                    break
                row.append((hit[0], centre_surface.read("n", hit, face)[0], centre_surface.read("w", hit, face)[0]))
            if row:
                eyes.append(row)
        lace_parts = []
        for i, row in enumerate(eyes):
            for point, normal, weights in row:
                if metal_slot is not None:
                    lace_parts.append(carried(disc(point, unit(normal), 0.0032, 0.0012, n=6, slot=metal_slot), weights))
            a, b = row[0], row[1]
            lace_parts.append(carried(tube(np.array((a[0] + unit(a[1]) * 0.002, 0.5 * (a[0] + b[0]) + unit(a[1] + b[1]) * 0.0045, b[0] + unit(b[1]) * 0.002)),
                                           0.0014, n=4, slot=lace_slot, up=forward), 0.5 * (a[2] + b[2])))
            if i + 1 < len(eyes):
                nxt = eyes[i + 1]
                for p, q in ((row[0], nxt[1]), (row[1], nxt[0])):
                    lace_parts.append(carried(tube(np.array((p[0] + unit(p[1]) * 0.002, 0.5 * (p[0] + q[0]) + unit(p[1] + q[1]) * 0.0048, q[0] + unit(q[1]) * 0.002)),
                                                   0.0014, n=4, slot=lace_slot, up=forward), 0.5 * (p[2] + q[2])))
        if lace_parts:
            parts.append(join(lace_parts))
    for part in parts:
        for key in list(part.a):
            if key not in ("w", "c"):
                del part.a[key]
    return join(parts)
