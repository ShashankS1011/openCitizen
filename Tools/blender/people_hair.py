"""Hair as sculpted solid shapes: a shell grown off the scalp inside a hairline, as thick as the
style asks in each direction, grooved along the way the strands lie, with a clean edge at the
hairline; plus buns, braids and beards built the same way."""

import math

import numpy as np

from people_base import SET
from people_mesh import (Mesh, bump, decimate, grid_faces, hash01, join, lerp, loft, orient_outward, perpendiculars, ring,
                         smooth_values, smoothstep, unit, value_noise)

BIG = 9.0


def head_frame(fig):
    """Centre of the skull and a size to scale by."""
    L = fig.L
    ear = 0.5 * (L["ear_l"] + L["ear_r"] * np.array((-1.0, 1.0, 1.0)))
    k = L["k"]
    centre = np.array((0.0, ear[1] + 0.004 * k, ear[2] + 0.032 * k))
    return centre, k, ear


def hairline_field(fig, spec):
    """Per body vertex: metres inside the hairline (negative outside; -BIG off the scalp).
    spec: "front" raises the forehead's hairline (1 = usual, more = receded), "temples" how much
    further the corners recede, "sideburn" its length (0..1), "nape" lowers the back edge."""
    v, L, topo = fig.v, fig.L, fig.topo
    centre, k, ear = head_frame(fig)
    front = spec.get("front", 1.0)
    temples = spec.get("temples", 0.3)
    sideburn = spec.get("sideburn", 0.5)
    nape = spec.get("nape", 0.0)
    az = np.degrees(np.arctan2(np.abs(v[:, 0]), -(v[:, 1] - centre[1])))
    z_front = L["glabella"][2] + 0.052 * k * front
    ear_top = v[topo.of("ear_l")][:, 2].max()
    z_temple = L["eye_l"][2] + 0.030 * k
    z_burn = lerp(ear_top - 0.006 * k, ear[2] - 0.016 * k, sideburn)
    z_nape = ear[2] - (0.040 + 0.02 * nape) * k
    knots = (0.0, 18.0, 32.0, 42.0, 52.0, 60.0, 66.0, 71.0, 77.0, 83.0, 104.0, 114.0, 130.0, 180.0)
    values = (z_front - 0.004 * k * spec.get("peak", 0.0), z_front, z_front + 0.011 * k * temples - 0.002 * k,
              z_front - 0.014 * k + 0.016 * k * temples, z_temple + 0.022 * k, z_temple + 0.004 * k,
              lerp(z_temple, z_burn, 0.6), z_burn, lerp(z_burn, ear_top, 0.7) + 0.003 * k, ear_top + 0.006 * k,
              ear_top + 0.004 * k, lerp(ear_top, z_nape, 0.75), z_nape, z_nape - 0.006 * k)
    line = np.interp(az, knots, values)
    field = v[:, 2] - line
    # the edge runs steeply by the ear: measure across it rather than straight down
    slope = np.abs(np.gradient(np.array(values), np.array(knots)))
    steep = np.interp(az, knots, slope) * 57.3 / (0.085 * k)
    field = field / np.sqrt(1.0 + steep * steep)
    ragged = spec.get("ragged", 0.0)
    if ragged:
        field = field + ragged * k * value_noise(v, 0.012 * k, 17) * smoothstep(60.0, 40.0, az)
    scalp = topo.of("head")
    return np.where(scalp, field, -BIG)


def flow_coordinate(points, centre, kind, pole, radius):
    """A coordinate (metres) that is constant along a strand: strands are either meridians about
    the pole direction ("meridian": they radiate from a crown or gather to a bun) or circles
    round it ("parallel": swept straight back when the pole is the ear-to-ear axis)."""
    u = unit(points - centre)
    pole = unit(pole)
    if kind == "parallel":
        return np.arcsin(np.clip(u @ pole, -1.0, 1.0)) * radius
    e1, e2 = perpendiculars(pole)
    return np.arctan2(u @ e2, u @ e1) * radius


def strands(coordinate, spacing, depth, seed=0, sharp=0.55):
    """Groove depth (negative, metres) and a per-strand shade for a flow coordinate."""
    wobble = coordinate / spacing
    index = np.floor(wobble)
    phase = wobble - index
    width = 0.75 + 0.5 * hash01(index, seed)
    ridge = np.abs(np.sin(math.pi * phase)) ** sharp
    shade = 0.80 + 0.20 * hash01(index, seed + 5)
    return depth * (ridge - 1.0) * width, ridge, shade, index


def strand_colours(spec, ridge, shade, index, tone, seed=77):
    """Colours for strands: the slot's plain colour is the lightest (grey) strand; the rest are
    darkened by spec["dark"] (white if the hair is all one colour)."""
    colour = np.repeat((lerp(tone, 1.0, ridge) * shade)[:, None], 3, axis=1)
    dark = np.asarray(spec.get("dark", (1.0, 1.0, 1.0)), float)
    grey = spec.get("grey", 0.0)
    # each strand somewhere between the dark colour and the plain (grey) one
    mix = np.clip(grey + (hash01(index, seed) - 0.5) * spec.get("grey_spread", 0.7), 0.0, 1.0) if grey else np.zeros(len(index))
    return colour * lerp(dark[None, :], np.ones((1, 3)), mix[:, None])


def hair_shell(fig, spec, slot, budget=9000):
    """The main mass of hair. spec: hairline keys (see hairline_field) and
      thickness: {"top", "front", "side", "back", "nape", "edge"} in metres,
      flow: ("meridian" | "parallel", pole direction), spacing, depth (grooves),
      grey: 0..1 share of grey strands, tone: darkest multiplier in the grooves."""
    field = hairline_field(fig, spec)
    centre, k, ear = head_frame(fig)
    source = fig.mesh.copy()
    source.a = {"w": fig.w, "n": fig.n, "fld": field}
    near = field[source.f].max(axis=1) > -0.003
    patch = source.keep_faces(near)
    patch = patch.clip(patch.a["fld"])
    if spec.get("dense", True):
        patch = patch.subdivide()
    patch.a["n"] = unit(patch.a["n"])
    inside = patch.a["fld"]
    p = patch.v
    u = unit(p - centre)
    T = spec["thickness"]
    edge = T.get("edge", 0.002)
    up = smoothstep(0.15, 0.85, u[:, 2])
    fore = smoothstep(0.0, 0.75, -u[:, 1])
    rear = smoothstep(0.0, 0.75, u[:, 1])
    low = smoothstep(0.10, -0.45, u[:, 2])
    thick = T.get("side", 0.008) * (1.0 - up) + T.get("top", 0.012) * up
    thick += (T.get("front", T.get("top", 0.012)) - T.get("top", 0.012)) * fore * up
    thick += (T.get("back", T.get("side", 0.008)) - T.get("side", 0.008)) * rear * (1.0 - up)
    thick = lerp(thick, T.get("nape", T.get("side", 0.008)), low * rear)
    lump = spec.get("tousle", 0.0)
    if lump:
        thick = thick * (1.0 + lump * value_noise(p, 0.028 * k, 3))
    ramp = spec.get("ramp", 0.014) * k
    grown = smoothstep(0.0, ramp, inside)
    height = edge + (thick * k - edge) * grown
    kind, pole = spec.get("flow", ("parallel", (1.0, 0.0, 0.0)))
    coordinate = flow_coordinate(p + patch.a["n"] * height[:, None], centre, kind, pole, 0.088 * k)
    part = spec.get("part")
    if part is not None:
        # a side parting: strands fall away from a line off the middle
        coordinate = np.abs(coordinate - part * k) + 0.4
    coordinate = coordinate + spec.get("wave", 0.0) * k * value_noise(p, 0.03 * k, 11)
    groove, ridge, shade, index = strands(coordinate, spec.get("spacing", 0.010) * k, spec.get("depth", 0.0022) * k, spec.get("seed", 1))
    groove = groove * np.clip(height / (0.006 * k), 0.25, 1.0)
    out = patch.copy()
    out.v = p + patch.a["n"] * (height + groove * smoothstep(0.0, 0.004, inside))[:, None]
    tone = spec.get("tone", 0.55)
    colour = strand_colours(spec, ridge, shade, index, tone)
    temple_grey = spec.get("temple_grey", 0.0)
    if temple_grey:
        amount = temple_grey * smoothstep(0.5, 0.0, u[:, 2]) * smoothstep(0.6, 0.2, np.abs(u[:, 1]))
        colour = lerp(colour, np.repeat((lerp(tone, 1.0, ridge) * shade)[:, None], 3, axis=1), amount[:, None])
    colour *= lerp(0.72, 1.0, smoothstep(0.0, 0.008, inside))[:, None]          # the hairline is thinner, so darker skin shows
    out.a["c"] = np.clip(colour, 0.0, 1.0).astype(np.float32)
    out.slot[:] = slot
    del out.a["fld"]
    normals = out.a.pop("n")
    out = out.rim(edge * 1.2, normals=normals)
    out.a.pop("n", None)
    if out.triangles() > budget:
        out = decimate(out, budget / out.triangles())
    out.angle = 180.0
    return out


def blob_mesh(centre, axes, radii, n_u=14, n_v=9, slot=0):
    """An ellipsoid: axes (3 unit vectors, the third the pole), radii (3)."""
    rings = []
    for j in range(n_v + 1):
        a = math.pi * j / n_v
        r, h = math.sin(a), math.cos(a)
        if j in (0, n_v):
            rings.append(np.repeat((np.asarray(centre) + axes[2] * radii[2] * h)[None, :], n_u, axis=0))
        else:
            rings.append(ring(np.asarray(centre) + axes[2] * radii[2] * h, axes[0], axes[1], radii[0] * r, radii[1] * r, n=n_u))
    return orient_outward(loft(np.array(rings), slot, closed=True)), np.array(rings)


def bun(fig, spec, slot):
    """A bun at the back of the crown, with strands wound round it."""
    centre, k, ear = head_frame(fig)
    direction = unit(np.asarray(spec.get("bun_dir", (0.0, 0.80, 0.45))))
    size = spec.get("bun_size", 0.040) * k
    surface = fig.surface()
    hit, face, dist = surface.ray((centre + direction * 0.3)[None, :], -direction[None, :], 0.4)
    base = hit[0]
    middle = base + direction * size * 0.55
    e1, e2 = perpendiculars(direction)
    mesh, rings = blob_mesh(middle, (e1, e2, direction), (size, size, size * 0.72), 20, 10, slot)
    p = mesh.v
    rel = p - middle
    around = np.arctan2(rel @ e2, rel @ e1)
    along = np.arccos(np.clip((rel @ direction) / (size * 0.72), -1.0, 1.0))
    coordinate = (around + 1.6 * along) * size
    groove, ridge, shade, index = strands(coordinate, size * 2.0 * math.pi / 9.0, 0.0030 * k, 4)
    mesh.v = p + unit(rel) * groove[:, None]
    mesh.a["c"] = strand_colours(spec, ridge, shade, index, spec.get("tone", 0.55)).astype(np.float32)
    weights = np.zeros((len(p), fig.w.shape[1]), np.float32)
    weights[:, fig.sk.index["head"]] = 1.0
    mesh.a["w"] = weights
    # a band where the bun is tied
    band = loft(np.array([ring(base + direction * size * t, e1, e2, size * r, n=14) for t, r in ((0.02, 0.62), (0.10, 0.66), (0.18, 0.60))]), slot)
    orient_outward(band)
    band.a["c"] = np.full((len(band.v), 3), 0.35, np.float32)
    band.a["w"] = weights[:len(band.v)]
    return join([mesh, band])


def braid(fig, spec, slot):
    """A braid from the nape down the back: a chain of overlapping lumps, alternately left and
    right, each riding on whatever part of the back it lies against."""
    centre, k, ear = head_frame(fig)
    surface = fig.surface()
    start_dir = unit(np.array((0.0, 0.92, -0.40)))
    hit, _, _ = surface.ray((centre + start_dir * 0.3)[None, :], -start_dir[None, :], 0.4)
    start = hit[0] + start_dir * 0.012
    count = spec.get("braid_lumps", 12)
    step = 0.021 * k
    radius = spec.get("braid_radius", 0.021) * k
    parts = []
    point = start.copy()
    path = []
    for i in range(count + 2):
        # stay just off the neck and back: look for the body straight ahead (forward) of the point
        probe = np.array((point[0], 0.5, point[2]))
        hit, face, dist = surface.ray(probe[None, :], np.array(((0.0, -1.0, 0.0),)), 1.0)
        y = hit[0][1] + radius * 0.85 if face[0] >= 0 else point[1]
        point = np.array((point[0], lerp(point[1], y, 0.7), point[2]))
        path.append(point.copy())
        point = point + np.array((0.0, 0.0, -step))
    path = np.array(path)
    nearest, faces, _ = surface.nearest(path)
    path_w = surface.read("w", nearest, faces)
    tone = spec.get("tone", 0.55)
    for i in range(count):
        t = i / max(count - 1, 1)
        taper = lerp(1.0, 0.62, t ** 1.5)
        side = 1.0 if i % 2 == 0 else -1.0
        c = path[i] + np.array((side * radius * 0.36 * taper, 0.0, 0.0))
        tilt = unit(np.array((side * 0.75, 0.0, -1.0)))
        e1 = unit(np.cross(tilt, (0.0, 1.0, 0.0)))
        e2 = np.cross(tilt, e1)
        lump, _ = blob_mesh(c, (e1, e2, tilt), (radius * 0.84 * taper, radius * 0.80 * taper, step * 1.25), 8, 5, slot)
        rel = lump.v - c
        coordinate = np.arctan2(rel @ e2, rel @ e1) * radius
        groove, ridge, shade, index = strands(coordinate, radius * 2.0 * math.pi / 6.0, 0.0016 * k, 20 + i)
        lump.v = lump.v + unit(rel) * groove[:, None]
        lump.a["c"] = (strand_colours(spec, ridge, shade, index, tone) * (0.9 + 0.1 * side)).astype(np.float32)
        lump.a["w"] = np.repeat(path_w[i][None, :], len(lump.v), axis=0).astype(np.float32)
        parts.append(lump)
    # the tie and the tuft below it
    end = path[count]
    tie = loft(np.array([ring(end + np.array((0.0, 0.0, dz)), np.array((1.0, 0.0, 0.0)), np.array((0.0, 1.0, 0.0)), radius * r, n=8)
                         for dz, r in ((0.016 * k, 0.56), (0.008 * k, 0.60), (0.0, 0.52))]), slot)
    orient_outward(tie)
    tie.a["c"] = np.full((len(tie.v), 3), 0.30, np.float32)
    tie.a["w"] = np.repeat(path_w[count][None, :], len(tie.v), axis=0).astype(np.float32)
    tuft = loft(np.array([ring(end + np.array((0.0, 0.0, -dz * k)), np.array((1.0, 0.0, 0.0)), np.array((0.0, 1.0, 0.0)), radius * r, n=8)
                          for dz, r in ((0.0, 0.5), (0.014, 0.66), (0.032, 0.5), (0.046, 0.12))]), slot, caps=(False, True))
    orient_outward(tuft)
    tuft.a["c"] = (np.full((len(tuft.v), 3), 0.8) * np.asarray(spec.get("dark", (1.0, 1.0, 1.0)))).astype(np.float32)
    tuft.a["w"] = np.repeat(path_w[count][None, :], len(tuft.v), axis=0).astype(np.float32)
    return join(parts + [tie, tuft])


def beard(fig, spec, slot, mask, budget=5000):
    """A full beard: a shell over the jaw, chin and upper lip, longest under the chin."""
    centre, k, ear = head_frame(fig)
    L = fig.L
    source = fig.mesh.copy()
    field = (mask - 0.5 + spec.get("ragged", 0.10) * value_noise(fig.v, 0.009 * k, 23) * (mask < 0.98)) * 0.02
    source.a = {"w": fig.w, "n": fig.n, "fld": field}
    near = field[source.f].max(axis=1) > -0.008
    patch = source.keep_faces(near)
    patch = patch.clip(patch.a["fld"]).subdivide()
    patch.a["n"] = unit(patch.a["n"])
    inside = patch.a["fld"]
    p = patch.v
    chin = L["chin"]
    length = spec.get("beard_length", 1.0)
    at_chin = np.exp(-(((p[:, 0]) / (0.045 * k)) ** 2)) * smoothstep(L["mouth"][2] - 0.004, chin[2] - 0.012, p[:, 2])
    lip = smoothstep(L["mouth"][2] - 0.001, L["mouth"][2] + 0.004, p[:, 2])
    thick = (0.0045 + 0.0075 * at_chin * length + 0.0015 * lip) * k
    grown = smoothstep(0.0, 0.006, inside)
    height = 0.0012 + (thick - 0.0012) * grown
    drop = 0.016 * k * length * at_chin * grown * smoothstep(chin[2] + 0.012, chin[2] - 0.010, p[:, 2])
    coordinate = np.arctan2(p[:, 0], -(p[:, 1] - centre[1] - 0.03)) * 0.075 * k + 0.004 * value_noise(p, 0.02, 3)
    groove, ridge, shade, index = strands(coordinate, 0.0085 * k, 0.0018 * k, 9)
    out = patch.copy()
    out.v = p + patch.a["n"] * (height + groove * grown)[:, None] + np.array((0.0, -0.25, -1.0)) * drop[:, None]
    colour = strand_colours(spec, ridge, shade, index, spec.get("tone", 0.55), 78)
    colour *= lerp(0.7, 1.0, smoothstep(0.0, 0.005, inside))[:, None]
    out.a["c"] = np.clip(colour, 0.0, 1.0).astype(np.float32)
    out.slot[:] = slot
    del out.a["fld"]
    normals = out.a.pop("n")
    out = out.rim(0.0015, normals=normals)
    out.a.pop("n", None)
    if out.triangles() > budget:
        out = decimate(out, budget / out.triangles())
    return out
