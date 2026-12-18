"""What a texture would carry, painted into vertex colours. Every colour here is a multiplier of
the slot's plain colour (white = plain): the skin's lips, flush, shadows, stubble, freckles and
age; and, for any finished mesh, soft shading where surfaces hem each other in and grime low down.
"""

import math

import numpy as np
from mathutils import Vector

from people_base import SET, FINGER_SETS
from people_head import rings_from
from people_mesh import Surface, bump, hash01, lerp, perpendiculars, smooth_values, smoothstep, unit, value_noise


def tint(colours, amount, toward):
    """Moves colours (N, 3) toward a multiplier colour by amount (N,) in 0..1."""
    return colours * (1.0 + (np.asarray(toward, float)[None, :] - 1.0) * np.clip(amount, 0.0, 1.0)[:, None])


def lips_mask(fig, fullness=1.0):
    """0..1 over the body's vertices: the red of the lips."""
    v, L, topo = fig.v, fig.L, fig.topo
    k = L["k"]
    upper = topo.loop(SET["mouth_up"], SET["head"])
    lower = topo.loop(SET["mouth_low"], SET["jaw"])
    slit = np.unique(np.concatenate((upper, lower, topo.loop(SET["mouth_up"], SET["jaw"]))))
    half = max(abs(L["mouth_corner_l"][0]), abs(L["mouth_corner_r"][0]))
    order = np.argsort(v[upper][:, 0])
    ux, uz = v[upper][order, 0], v[upper][order, 2]
    order = np.argsort(v[lower][:, 0])
    lx, lz = v[lower][order, 0], v[lower][order, 2]
    near = (np.abs(v[:, 0]) < half + 0.004) & (np.abs(v[:, 2] - L["mouth"][2]) < 0.03) & (v[:, 1] < L["mouth_front"][1] + 0.03)
    near &= topo.of("head", "jaw", "mouth_up", "mouth_low")
    ids = np.nonzero(near)[0]
    x = v[ids, 0]
    u = np.clip(np.abs(x) / half, 0.0, 1.0)
    top_line = np.interp(x, ux, uz)
    bottom_line = np.interp(x, lx, lz)
    bow = 1.0 - 0.16 * np.exp(-(x / (0.0045 * k)) ** 2) + 0.10 * np.exp(-((np.abs(x) - 0.008 * k) / (0.005 * k)) ** 2)
    up_h = 0.0078 * k * fullness * (1.0 - u ** 2.4) * bow
    low_h = 0.0098 * k * fullness * (1.0 - u ** 2.0)
    z = v[ids, 2]
    above = z - top_line
    below = bottom_line - z
    m_up = smoothstep(up_h + 0.0008, up_h - 0.0012, above) * (above > -0.001)
    m_low = smoothstep(low_h + 0.0008, low_h - 0.0014, below) * (below > -0.001)
    between = (z <= top_line) & (z >= bottom_line)
    mask = np.zeros(len(v))
    mask[ids] = np.maximum(np.maximum(m_up, m_low), between.astype(float))
    mask[fig.topo.of("mouth_up", "mouth_low")] = 1.0
    inner = np.zeros(len(v))
    inner[slit] = 1.0
    inner[fig.topo.of("mouth_up", "mouth_low")] = 1.0
    return mask, inner


def paint_skin(fig, spec, brow_field=None):
    """The skin's colours (N, 3) for the whole body surface."""
    v, n, L, topo = fig.v, fig.n, fig.L, fig.topo
    k = L["k"]
    look = dict(spec.get("skin", {}))
    age = look.get("age", 0.0)                       # 0 young .. 1 old
    count = len(v)
    c = np.full((count, 3), look.get("level", 0.90))
    head = topo.head_sets | topo.of("head")
    # mottling, so that no stretch of skin is one flat tone
    c *= (1.0 + 0.035 * value_noise(v, 0.035, 1) + 0.02 * value_noise(v, 0.008, 2))[:, None]
    warm = np.asarray(look.get("flush", (1.0, 0.80, 0.78)))
    eye_l, eye_r = L["eye_l"], L["eye_r"]

    def near(point, radius, stretch=(1.0, 1.0, 1.0)):
        d = (v - np.asarray(point)) / (radius * np.asarray(stretch))
        return np.clip(1.0 - (d * d).sum(axis=1), 0.0, 1.0) ** 2

    def both(point, radius, stretch=(1.0, 1.0, 1.0)):
        point = np.asarray(point, float)
        return near(point, radius, stretch) + near(point * np.array((-1.0, 1.0, 1.0)), radius, stretch)

    mouth, tip, chin = L["mouth_front"], L["nose_tip"], L["chin"]
    flush = look.get("flush_amount", 0.5)
    amount = (0.55 * both((0.045 * k, mouth[1] + 0.030 * k, mouth[2] + 0.024 * k), 0.040 * k)
              + 0.50 * near(tip, 0.020 * k) + 0.35 * near((0.0, chin[1], chin[2]), 0.022 * k)
              + 0.55 * (topo.of("ear_l", "ear_r")).astype(float))
    c = tint(c, amount * flush * head, warm)
    # eye sockets, lids and the line of the lashes
    socket = both(eye_l, 0.027 * k, (1.25, 1.0, 0.95))
    c = tint(c, socket * (0.30 + 0.25 * age) * look.get("socket", 1.0), (0.80, 0.70, 0.72))
    under = both((eye_l[0], eye_l[1], eye_l[2] - 0.013 * k), 0.012 * k, (1.5, 1.2, 0.7))
    c = tint(c, under * (0.15 + 0.45 * age), (0.76, 0.68, 0.74))
    crease = both((eye_l[0], eye_l[1], eye_l[2] + 0.0105 * k), 0.010 * k, (1.7, 1.5, 0.35))
    c = tint(c, crease * 0.35, (0.72, 0.62, 0.62))
    liner = look.get("liner", 0.75)
    for side in "lr":
        loop, dist = fig.lids[side]
        roots, columns, chosen = fig.lash_line[side]
        eye = L["eye_" + side]
        rows = np.arange(len(loop))
        upper = v[roots, 2] > eye[2]
        c = tint(c, (dist == 3) * 0.8, (0.62, 0.40, 0.40))
        for step, strength in ((-1, 1.0), (0, 1.0), (1, 0.5)):
            ids = columns[rows, np.clip(chosen + step, 3, 8)]
            amount = np.zeros(count)
            amount[ids] = np.where(upper, liner * strength, liner * 0.35 * strength)
            c = tint(c, amount, (0.20, 0.15, 0.15))
    # lips
    lips, inner = lips_mask(fig, look.get("lip_size", 1.0))
    lip_colour = np.asarray(look.get("lips", (0.78, 0.50, 0.50)))
    c = tint(c, lips * look.get("lip_amount", 0.85), lip_colour)
    c = tint(c, inner * 0.85, (0.42, 0.26, 0.26))
    c = tint(c, 0.25 * both((abs(L["mouth_corner_l"][0]) + 0.002, L["mouth_corner_l"][1], L["mouth_corner_l"][2]), 0.006 * k), (0.6, 0.5, 0.5))
    # nostrils, the fold beside the nose, under the lower lip, the philtrum
    c = tint(c, 0.75 * both((0.0075 * k, tip[1] + 0.012 * k, tip[2] - 0.0085 * k), 0.0055 * k, (1.0, 1.3, 0.6)) * (n[:, 2] < -0.3),
             (0.30, 0.20, 0.20))
    c = tint(c, 0.28 * near((0.0, mouth[1] + 0.006, mouth[2] - 0.016 * k), 0.012 * k, (1.6, 1.0, 0.5)), (0.72, 0.64, 0.64))
    fold = np.zeros(count)
    a = np.array((0.017 * k, tip[1] + 0.014 * k, tip[2] - 0.002 * k))
    b = np.array((abs(L["mouth_corner_l"][0]) + 0.010 * k, L["mouth_corner_l"][1] + 0.004, L["mouth_corner_l"][2] - 0.004 * k))
    for t in np.linspace(0.0, 1.0, 9):
        fold = np.maximum(fold, both(lerp(a, b, t) + np.array((0.004 * k * math.sin(t * math.pi), 0.0, 0.0)), 0.0048 * k))
    c = tint(c, fold * (0.10 + 0.40 * age), (0.66, 0.56, 0.56))
    # the underside of jaw, nose and brow lies in shade
    down = smoothstep(0.15, 0.85, -n[:, 2])
    c *= (1.0 - 0.30 * down * head)[:, None]
    neck = topo.of("head") & ~topo.head_sets & (v[:, 2] < chin[2] + 0.01)
    c *= (1.0 - 0.10 * neck * smoothstep(0.0, -0.05, v[:, 1] - chin[1] - 0.04))[:, None]
    # age: lines on the brow and at the eyes' corners
    if age > 0.25:
        lines = smoothstep(0.55, 0.95, np.sin((v[:, 2] - L["glabella"][2]) / (0.0052 * k) * math.pi + 2.0 * value_noise(v, 0.03, 9)))
        forehead = near((0.0, L["glabella"][1] + 0.01, L["glabella"][2] + 0.032 * k), 0.045 * k, (1.5, 1.2, 0.55))
        c = tint(c, lines * forehead * (age - 0.2) * 0.6, (0.70, 0.62, 0.60))
        crow = both((abs(L["canthus_out_l"][0]) + 0.009 * k, L["canthus_out_l"][1] + 0.006, L["canthus_out_l"][2]), 0.011 * k)
        rays = smoothstep(0.5, 0.95, np.sin(np.arctan2(v[:, 2] - L["canthus_out_l"][2], np.abs(v[:, 0]) - abs(L["canthus_out_l"][0])) * 9.0))
        c = tint(c, crow * rays * (age - 0.2) * 0.7, (0.68, 0.60, 0.58))
        frown = near((0.0, L["glabella"][1], L["glabella"][2] - 0.002), 0.010 * k, (0.5, 1.0, 1.2)) * smoothstep(0.3, 0.9, np.sin(v[:, 0] / (0.0034 * k) * math.pi))
        c = tint(c, frown * (age - 0.2) * 0.5, (0.70, 0.62, 0.60))
        spots = (value_noise(v, 0.0045, 21) > 0.62) * (age - 0.3)
        c = tint(c, spots * head * 0.35, (0.80, 0.68, 0.60))
    # freckles
    freckles = look.get("freckles", 0.0)
    if freckles:
        where = both((0.032 * k, mouth[1] + 0.022 * k, mouth[2] + 0.034 * k), 0.040 * k) + near((0.0, tip[1] + 0.008, tip[2] + 0.012 * k), 0.022 * k)
        dots = smoothstep(0.42, 0.62, value_noise(v, 0.0030, 31)) * smoothstep(0.1, 0.5, where)
        c = tint(c, dots * freckles, (0.74, 0.56, 0.44))
    # stubble: jaw, chin, upper lip and the top of the throat
    stubble = look.get("stubble", 0.0)
    if stubble:
        c = tint(c, beard_mask(fig) * stubble * (0.85 + 0.15 * value_noise(v, 0.003, 41)), np.asarray(look.get("stubble_colour", (0.62, 0.62, 0.66))))
    scalp = look.get("scalp_shadow", 0.0)
    if scalp:
        c = tint(c, hairline_mask(fig) * scalp * (0.9 + 0.1 * value_noise(v, 0.003, 43)), np.asarray(look.get("scalp_colour", (0.62, 0.60, 0.60))))
    # brows shade the skin under them a little
    if brow_field is not None:
        c = tint(c, smoothstep(-0.0035, 0.0005, brow_field) * 0.55, np.asarray(look.get("brow_shade", (0.55, 0.48, 0.45))))
    # hands: knuckles redder, nails paler, palms paler
    for side in "lr":
        for finger, (first, second, third, nail) in FINGER_SETS.items():
            if not finger.endswith("_" + side):
                continue
            c[topo.of(nail)] = np.asarray(look.get("nails", (1.0, 0.87, 0.84)))
            for a_set, b_set in ((first, second), (second, third)):
                joint = topo.loop(a_set, b_set)
                dist = rings_from(topo, joint, np.ones(count, bool), 2)
                back = fig.F["hand_back_" + side] if "hand_back_" + side in fig.F else 1.0
                c = tint(c, (dist <= 1) * 0.30 * flush * 2.0 * back, warm)
                c = tint(c, (dist == 0) * 0.22 * back, (0.80, 0.72, 0.70))
        palm = fig.F.get("hand_palm_" + side)
        if palm is not None:
            c = lerp(c, np.minimum(c * 1.10, 1.0), (palm * look.get("palm_light", 0.5))[:, None])
    return np.clip(c, 0.0, 1.0)


def beard_mask(fig):
    """0..1: where a beard grows (jaw, chin, upper lip, under the jaw onto the throat)."""
    v, L, topo, n = fig.v, fig.L, fig.topo, fig.n
    k = L["k"]
    mouth, chin, ear = L["mouth_front"], L["chin"], L["ear_l"]
    head = topo.head_sets | topo.of("head")
    lips, _ = lips_mask(fig)
    x = np.abs(v[:, 0])
    # the line from just in front of the ear (sideburn) down round the cheek to the mouth's corner
    jaw_line = mouth[2] + 0.004 * k + smoothstep(0.030 * k, 0.062 * k, x) * 0.030 * k + smoothstep(0.058 * k, 0.074 * k, x) * 0.05 * k
    low = smoothstep(jaw_line + 0.004, jaw_line - 0.006, v[:, 2])
    moustache = smoothstep(0.0, 0.004, v[:, 2] - mouth[2]) * smoothstep(L["subnasale"][2] + 0.002, L["subnasale"][2] - 0.004, v[:, 2]) \
        * smoothstep(0.031 * k, 0.024 * k, x) * (v[:, 1] < mouth[1] + 0.022)
    front = smoothstep(ear[1] - 0.004, ear[1] - 0.018, v[:, 1])
    throat = smoothstep(L["menton"][2] - 0.050 * k, L["menton"][2] - 0.020 * k, v[:, 2])
    mask = np.maximum(low * front * throat, moustache) * head * (1.0 - lips)
    mask[topo.of("ear_l", "ear_r", "mouth_up", "mouth_low")] = 0.0
    return smooth_values(mask, topo.edges, 2, 0.5)


def hairline_mask(fig, spec=None):
    """0..1: the scalp inside the hairline."""
    from people_hair import hairline_field
    return smoothstep(-0.004, 0.006, hairline_field(fig, spec or {}))


def occlusion(mesh, reach=0.035, strength=0.45, rays=7, skip=None):
    """Soft shading for a whole mesh: each vertex is darkened by how hemmed in it is (short rays
    cast outward: the more that hit something close, the darker). Returns one factor a vertex."""
    surface = Surface(mesh)
    normals = mesh.normals()
    count = len(mesh.v)
    hemisphere = [(0.0, 0.0, 1.0)]
    for i in range(rays - 1):
        a = i * 2.0 * math.pi / (rays - 1)
        hemisphere.append((0.80 * math.cos(a), 0.80 * math.sin(a), 0.60))
    out = np.ones(count)
    cast = surface.tree.ray_cast
    for i in range(count):
        if skip is not None and skip[i]:
            continue
        nrm = normals[i]
        e1, e2 = perpendiculars(nrm)
        start = Vector(mesh.v[i] + nrm * 0.0012)
        hits = 0.0
        for d in hemisphere:
            direction = Vector(e1 * d[0] + e2 * d[1] + nrm * d[2])
            hit = cast(start, direction, reach)
            if hit[0] is not None:
                hits += 1.0 - hit[3] / reach
        out[i] = 1.0 - strength * min(1.0, hits / len(hemisphere) * 1.6)
    return out


def grime(points, height=0.32, amount=0.35, seed=7):
    """Dirt toward the ground: a factor a point, darker low down and patchy."""
    low = np.clip((height - points[:, 2]) / height, 0.0, 1.0)
    patch = 0.6 + 0.4 * value_noise(points, 0.03, seed)
    return 1.0 - amount * low ** 1.5 * patch
