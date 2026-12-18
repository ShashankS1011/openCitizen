"""Heads: eyeballs with painted iris, pupil and catch-light, eyelids that meet them, lashes, brows,
and the closing of the mouth; plus what of the scanned head is thrown away (the bags behind the
eyes and lips that nobody sees)."""

import math

import numpy as np

from people_base import SET
from people_mesh import Mesh, join, loft, ring, smoothstep, bump, unit, lerp, hash01, value_noise, grid_faces, perpendiculars

EYE_RINGS = (0.0, 4.0, 8.0, 9.6, 13.0, 18.0, 23.0, 26.5, 28.6, 30.6, 34.0, 42.0, 52.0, 64.0, 78.0, 92.0, 106.0)
EYE_SEGMENTS = 24
CORNEA = 0.0007


def ordered_loop(topo, ids):
    """The vertices `ids` (a closed loop of mesh edges) in order round the loop."""
    inside = np.zeros(topo.count, bool)
    inside[ids] = True
    e = topo.edges[inside[topo.edges[:, 0]] & inside[topo.edges[:, 1]]]
    nxt = {}
    for a, b in e:
        nxt.setdefault(int(a), []).append(int(b))
        nxt.setdefault(int(b), []).append(int(a))
    start = int(ids[0])
    loop, previous, current = [start], None, start
    while True:
        options = [n for n in nxt[current] if n != previous]
        if not options:
            break
        step = options[0]
        if step == start or len(loop) > len(ids):
            break
        loop.append(step)
        previous, current = current, step
    return np.array(loop)


def rings_from(topo, seeds, allowed, depth):
    """How many edges each vertex of `allowed` is from the seed vertices (up to depth; else 99)."""
    dist = np.full(topo.count, 99, np.int32)
    dist[seeds] = 0
    e = topo.edges[allowed[topo.edges[:, 0]] & allowed[topo.edges[:, 1]]]
    for d in range(1, depth + 1):
        a, b = dist[e[:, 0]], dist[e[:, 1]]
        grow_b = (a == d - 1) & (b > d)
        grow_a = (b == d - 1) & (a > d)
        dist[e[grow_b, 1]] = d
        dist[e[grow_a, 0]] = d
    return dist


def columns_outward(topo, loop, dist, steps):
    """For every vertex of an ordered loop, the chain of vertices straight out from it, one a
    ring (dist is the ring number of every vertex): an array (len(loop), steps + 1)."""
    neighbours = {}
    for a, b in topo.edges:
        neighbours.setdefault(int(a), []).append(int(b))
        neighbours.setdefault(int(b), []).append(int(a))
    out = np.zeros((len(loop), steps + 1), np.int64)
    for j, start in enumerate(loop):
        current = int(start)
        out[j, 0] = current
        for d in range(1, steps + 1):
            options = [n for n in neighbours[current] if dist[n] == d]
            if options:
                current = options[0]
            out[j, d] = current
    return out


def lash_line(fig):
    """Where the lashes grow: for each eye, per vertex of the lid loop, the first vertex out from
    the lid's edge that faces outward (the scan's upper lid overhangs its own edge, the lower one
    does not). Returns {side: (roots (n,), columns (n, 9), ring of each root (n,))}."""
    out = {}
    for k, side in enumerate("lr"):
        loop, dist = fig.lids[side]
        columns = columns_outward(fig.topo, loop, dist, 8)
        centre = fig.eyes[k]
        facing = (fig.n[columns] * unit(fig.v[columns] - centre)).sum(axis=2)
        chosen = np.full(len(loop), 8)
        for j in range(len(loop)):
            for d in range(LID_EDGE, 9):
                if facing[j, d] > 0.45:
                    chosen[j] = d
                    break
        chosen = np.round(0.25 * np.roll(chosen, 1) + 0.5 * chosen + 0.25 * np.roll(chosen, -1)).astype(int)
        out[side] = (columns[np.arange(len(loop)), chosen], columns, chosen)
    return out


LID_EDGE = 4          # rings out from the eye bag at which the scanned lid turns its edge


def lid_rings(fig):
    """For each eye: the ordered loop where the lid's skin meets the bag behind the eye, and for
    every vertex how many rings out from it over the skin it lies (99 in the bag itself). The
    scan's lids are folded: rings 0 to 2 are their inner face, ring 4 their edge."""
    topo = fig.topo
    out = {}
    for side in "lr":
        ids = topo.loop(SET["socket_" + side], SET["head"])
        loop = ordered_loop(topo, ids)
        skin = ~topo.of("socket_" + side)
        skin[ids] = True
        dist = rings_from(topo, ids, skin, 14)
        dist[topo.of("socket_" + side)] = 99
        dist[ids] = 0
        out[side] = (loop, dist)
    return out


def cornea_radius(radius, cos_angle):
    """Distance of the eye's surface from its centre in a direction making cos_angle with the gaze."""
    angle = np.degrees(np.arccos(np.clip(cos_angle, -1.0, 1.0)))
    return radius + CORNEA * np.cos(np.clip(angle / 31.0, 0.0, 1.0) * math.pi / 2.0) ** 2


def fit_lids(fig, gaze, upper=7.0, lower=1.5):
    """Sizes the eyeballs to the lids as scanned and makes the lids meet them: the lid's edge and
    everything outside it is kept just clear of the ball, the ring inside the edge dips just under
    its surface. Returns (radius, flags of the vertices behind the lid's edge, which go)."""
    v = fig.v
    lids = lid_rings(fig)
    fig.lids = lids
    radii = []
    for k, side in enumerate("lr"):
        loop, dist = lids[side]
        r = np.linalg.norm(v - fig.eyes[k], axis=1)
        radii.append(0.5 * (np.median(r[dist == LID_EDGE - 1]) + np.median(r[dist == LID_EDGE])) - 0.0002)
    radius = float(np.mean(radii))
    drop = np.zeros(len(v), bool)
    for k, side in enumerate("lr"):
        centre = fig.eyes[k]
        loop, dist = lids[side]
        # Rest the lids as a relaxed face holds them: the upper one turned down over the top of
        # the iris by `upper` degrees about the eye's own centre, the lower one up by `lower`.
        sign = 1.0 if side == "l" else -1.0
        inner, outer = fig.L["canthus_in_" + side], fig.L["canthus_out_" + side]
        middle = 0.5 * (inner + outer)
        half = 0.5 * abs(outer[0] - inner[0])
        near_lid = (dist < 14) | fig.topo.of("socket_" + side)
        ids = np.nonzero(near_lid)[0]
        ring_w = smoothstep(13.0, 6.0, np.minimum(dist[ids], 13).astype(float))
        ring_w[dist[ids] == 99] = 1.0
        lateral = np.clip(1.0 - ((v[ids, 0] - middle[0]) / (half * 1.05)) ** 2, 0.0, 1.0) ** 0.7
        height = v[ids, 2] - middle[2]
        for amount, side_w in ((upper, smoothstep(-0.0005, 0.0035, height)), (-lower, smoothstep(0.0005, -0.0035, height))):
            angle = np.radians(amount) * ring_w * lateral * side_w
            rel = v[ids] - centre
            c, sn = np.cos(angle), np.sin(angle)
            y = rel[:, 1] * c - rel[:, 2] * sn
            zed = rel[:, 1] * sn + rel[:, 2] * c
            v[ids, 1], v[ids, 2] = centre[1] + y, centre[2] + zed
        rel = v - centre
        r = np.linalg.norm(rel, axis=1)
        direction = rel / np.maximum(r, 1e-9)[:, None]
        surface = cornea_radius(radius, direction @ gaze)
        near = r < 0.03
        outside = near & (dist >= LID_EDGE) & (dist < 99) | (near & (dist == 99) & ~fig.topo.of("socket_" + side))
        outside &= fig.topo.of("head")
        clear = np.where(dist == LID_EDGE, 0.00035, 0.0007)
        push = outside & (r < surface + clear)
        v[push] = centre + direction[push] * (surface[push] + clear[push])[:, None]
        edge = dist == LID_EDGE
        # the edge itself hugs the ball
        far = edge & (r > surface + 0.0012)
        v[far] = centre + direction[far] * (surface[far] + 0.0012)[:, None]
        under = dist == LID_EDGE - 1
        v[under] = centre + direction[under] * (surface[under] - 0.0005)[:, None]
        drop |= dist <= LID_EDGE - 1
    return radius, drop


def eyeball(centre, radius, gaze, iris, slot, side_sign):
    """One eye: a ball whose pole looks along `gaze`, coloured through its vertices."""
    gaze = unit(gaze)
    up = unit(np.array((0.0, 0.0, 1.0)) - gaze * gaze[2])
    right = np.cross(gaze, up)
    rings, colours = [], []
    iris = np.asarray(iris, float)
    for angle in EYE_RINGS:
        a = math.radians(angle)
        r = float(cornea_radius(radius, math.cos(a)))
        if angle == 0.0:
            points = np.repeat((centre + gaze * r)[None, :], EYE_SEGMENTS, axis=0)
        else:
            points = ring(centre + gaze * (r * math.cos(a)), right, up, r * math.sin(a), n=EYE_SEGMENTS)
        rings.append(points)
        seg = np.arange(EYE_SEGMENTS)
        if angle <= 8.0:
            colour = np.tile((0.012, 0.010, 0.010), (EYE_SEGMENTS, 1))
        elif angle <= 26.5:
            t = (angle - 9.6) / (26.5 - 9.6)
            streak = 0.86 + 0.28 * hash01(seg * 7 + int(angle * 10), 3)
            shade = lerp(0.55, 1.0, bump(t, 0.55, 0.75)) * streak
            colour = iris[None, :] * shade[:, None]
            if angle == 9.6:
                colour = colour * 0.55
        elif angle <= 28.6:
            colour = np.tile(iris * 0.30, (EYE_SEGMENTS, 1))
        elif angle <= 30.6:
            colour = np.tile(lerp(iris * 0.5, np.array((0.80, 0.78, 0.76)), 0.6), (EYE_SEGMENTS, 1))
        else:
            vein = smoothstep(40.0, 95.0, angle)
            colour = np.tile(lerp(np.array((0.93, 0.92, 0.90)), np.array((0.80, 0.62, 0.58)), vein * 0.55), (EYE_SEGMENTS, 1))
        colours.append(colour)
    rings, colours = np.array(rings), np.array(colours)
    # shade from the upper lid
    direction = unit(rings - centre)
    shade = 1.0 - 0.42 * smoothstep(0.10, 0.75, direction[..., 2])
    colours = colours * shade[..., None]
    mesh = loft(rings, slot, closed=True)
    if (mesh.face_normals() * (mesh.v[mesh.f].mean(axis=1) - centre)).sum() < 0.0:
        mesh.flip()
    mesh.a["c"] = colours.reshape(-1, 3).astype(np.float32)
    # the catch-light: a small white disc just proud of the cornea, up and to one side
    spot_dir = unit(gaze * math.cos(math.radians(15.0)) + unit(up * 0.8 - np.array((1.0, 0.0, 0.0)) * 0.6) * math.sin(math.radians(15.0)))
    spot_centre = centre + spot_dir * (float(cornea_radius(radius, spot_dir @ gaze)) + 0.00012)
    e1, e2 = perpendiculars(spot_dir)
    rim = ring(spot_centre, e1, e2, 0.00095, n=10)
    points = np.concatenate((spot_centre[None, :] + spot_dir * 0.00006, rim))
    faces = [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)]
    spot = Mesh(points, faces, slot)
    spot.a["c"] = np.ones((len(points), 3), np.float32)
    from people_mesh import orient_outward
    a, b, c = spot.v[spot.f[:, 0]], spot.v[spot.f[:, 1]], spot.v[spot.f[:, 2]]
    if (np.cross(b - a, c - a) @ spot_dir).sum() < 0.0:
        spot.flip()
    return join([mesh, spot])


def two_sided(mesh):
    back = mesh.copy()
    back.flip()
    return join([mesh, back])


def lashes(fig, slot, length=0.0060, lower=0.0014, colour=(0.10, 0.09, 0.09)):
    """A thin dark fringe along both lid margins of both eyes."""
    topo, v = fig.topo, fig.v
    parts = []
    for k, (side, sign) in enumerate((("l", 1.0), ("r", -1.0))):
        centre = fig.eyes[k]
        loop, dist = fig.lids[side]
        p = v[fig.lash_line[side][0]]
        lateral = p[:, 0] * sign
        inner, outer = int(np.argmin(lateral)), int(np.argmax(lateral))
        n = len(loop)
        one = [(inner + i) % n for i in range(((outer - inner) % n) + 1)]
        other = [(outer + i) % n for i in range(((inner - outer) % n) + 1)]
        upper, low = (one, other) if p[one][:, 2].mean() > p[other][:, 2].mean() else (other[::-1], one[::-1])
        if p[low[0], 0] * sign > p[low[-1], 0] * sign:
            low = low[::-1]
        if p[upper[0], 0] * sign > p[upper[-1], 0] * sign:
            upper = upper[::-1]
        for ids, is_upper in ((upper, True), (low, False)):
            root = p[ids]
            if is_upper:
                # twice the columns, so that the fringe's edge can be ragged
                fine = np.linspace(0.0, len(ids) - 1.0, 2 * len(ids) - 1)
                root = np.stack([np.interp(fine, np.arange(len(ids)), root[:, axis]) for axis in range(3)], axis=1)
            m = len(root)
            t = np.linspace(0.0, 1.0, m)
            out = unit(root - centre)
            if is_upper:
                reach = length * np.sin(np.pi * np.clip((t - 0.07) / 0.93, 0.0, 1.0)) ** 0.75 * lerp(0.70, 1.10, t)
                reach = reach * (0.72 + 0.40 * hash01(np.arange(m), 3 + k))
                aim = unit(out * 0.86 + np.array((sign * 0.34, 0.0, 0.0)) * (t[:, None] - 0.3) + np.array((0.0, 0.0, 0.26)))
                curl = np.array((0.0, 0.0, 1.0))
            else:
                reach = lower * np.sin(np.pi * np.clip((t - 0.15) / 0.85, 0.0, 1.0)) ** 0.8
                aim = unit(out * 0.80 + np.array((sign * 0.25, 0.0, 0.0)) * (t[:, None] - 0.3) - np.array((0.0, 0.0, 0.40)))
                curl = np.array((0.0, 0.0, -0.6))
            rows = [root - out * 0.0004, root + aim * (reach * 0.55)[:, None] + curl * (reach * 0.06)[:, None],
                    root + aim * reach[:, None] + curl * (reach * 0.30)[:, None]]
            strip = Mesh(np.concatenate(rows), grid_faces(3, m), slot)
            shade = np.concatenate((np.full(m, 1.0), np.full(m, 0.9), np.full(m, 0.8)))
            strip.a["c"] = (np.asarray(colour)[None, :] * shade[:, None]).astype(np.float32)
            parts.append(two_sided(strip))
    return join(parts)


def brow_field(fig, spec):
    """Per vertex: how far inside a brow it is (metres; negative outside), for both brows."""
    v, L = fig.v, fig.L
    k = fig.L["k"]
    thick = spec.get("brow_thick", 1.0)
    arch = spec.get("brow_arch", 1.0)
    tilt = spec.get("brow_tilt", 0.0)          # + lifts the tails
    lift = spec.get("brow_lift", 0.0)
    field = np.full(len(v), -9.0)
    for side, sign in (("l", 1.0), ("r", -1.0)):
        eye = L["eye_" + side]
        inner_x = L["canthus_in_" + side][0] * sign - 0.004 * k
        outer_x = L["canthus_out_" + side][0] * sign + 0.007 * k
        span = outer_x - inner_x
        ts = np.linspace(0.0, 1.0, 17)
        base = eye[2] + (0.0175 + lift) * k
        zs = base + k * (0.0052 * arch * np.sin(np.clip(ts / 0.68, 0.0, 1.0) * math.pi / 2.0) ** 1.2 - 0.0065 * smoothstep(0.66, 1.0, ts)
                         + tilt * 0.004 * (ts - 0.4))
        xs = inner_x + span * ts
        half = k * thick * np.interp(ts, (0.0, 0.08, 0.35, 0.7, 1.0), (0.0026, 0.0040, 0.0040, 0.0028, 0.0008))
        px, pz = v[:, 0] * sign, v[:, 2]
        near = (px > inner_x - 0.01) & (px < outer_x + 0.01) & (np.abs(pz - base) < 0.03) & (v[:, 1] < eye[1] + 0.045) & fig.topo.of("head")
        ids = np.nonzero(near)[0]
        best = np.full(len(ids), -9.0)
        for i in range(len(ts) - 1):
            ax, az, bx, bz = xs[i], zs[i], xs[i + 1], zs[i + 1]
            dx, dz = bx - ax, bz - az
            u = np.clip(((px[ids] - ax) * dx + (pz[ids] - az) * dz) / (dx * dx + dz * dz), 0.0, 1.0)
            d = np.hypot(px[ids] - (ax + u * dx), pz[ids] - (az + u * dz))
            best = np.maximum(best, lerp(half[i], half[i + 1], u) - d)
        field[ids] = np.maximum(field[ids], best)
    return field


def brows(fig, field, slot, raise_by=0.0009):
    """The brows as slightly raised patches of the forehead's own surface."""
    source = fig.mesh.copy()
    source.a = {"w": fig.w, "n": fig.n, "fld": field}
    near = field[source.f].max(axis=1) > -0.004
    patch = source.keep_faces(near)
    patch = patch.clip(patch.a["fld"])
    inside = patch.a["fld"]
    patch.v = patch.v + patch.a["n"] * (raise_by * smoothstep(0.0, 0.0016, inside) + 0.00012)[:, None]
    streak = 0.78 + 0.22 * value_noise(patch.v * np.array((0.35, 1.0, 1.0)), 0.0016, 5)
    edge = lerp(0.85, 1.0, smoothstep(0.0, 0.002, inside))
    patch.a["c"] = np.repeat((streak * edge)[:, None], 3, axis=1).astype(np.float32)
    patch.slot[:] = slot
    del patch.a["fld"], patch.a["n"]
    return patch


def mouth_keep(fig):
    """Which vertices of the bags behind the lips stay: a few rings in from the lip line."""
    topo = fig.topo
    inner = topo.of("mouth_up", "mouth_low")
    lips = np.unique(np.concatenate((topo.loop(SET["mouth_up"], SET["head"]), topo.loop(SET["mouth_low"], SET["jaw"]),
                                     topo.loop(SET["mouth_up"], SET["jaw"]), topo.loop(SET["mouth_low"], SET["head"]))))
    allowed = inner.copy()
    allowed[lips] = True
    dist = rings_from(topo, lips, allowed, 4)
    keep = inner & (dist <= 3)
    return keep, dist


def head_skin(fig, hidden, lid_drop, slot_head, slot_body, colours, plug_colour=(0.20, 0.09, 0.08), body_triangles=1800):
    """The skin that shows: the body's own surface without what `hidden` covers (one flag a
    vertex) and without the bags behind eyes and lips, cut along the collar line into the head's
    slot and the body's, with the neck capped under the head and the mouth closed off behind
    the lips."""
    topo = fig.topo
    keep_mouth, mouth_ring = mouth_keep(fig)
    sets = topo.tri_sets
    tris = topo.tris
    is_socket = np.isin(sets, (SET["socket_l"], SET["socket_r"]))
    is_mouth = np.isin(sets, (SET["mouth_up"], SET["mouth_low"]))
    keep = ~hidden[tris].all(axis=1)
    keep &= ~is_socket & ~lid_drop[tris].all(axis=1)
    keep &= ~is_mouth | keep_mouth[tris].all(axis=1)
    source = Mesh(fig.v, tris, slot_body, 180.0, w=fig.w, c=colours.astype(np.float32), collar=fig.F["collar"],
                  ring=mouth_ring.astype(float), vid=np.arange(len(fig.v), dtype=float))
    # the mouth's kept rim, and plugs for its open inner edge
    rim = source.keep_faces(keep & is_mouth)
    plugs = []
    for loop in rim.boundary_loops():
        if rim.a["ring"][loop].mean() < 2.0 or len(loop) < 4:
            continue
        centre = rim.v[loop].mean(axis=0) + np.array((0.0, 0.004, 0.0))
        points = np.concatenate((rim.v[loop], centre[None, :]))
        n = len(loop)
        faces = np.stack((np.arange(n), np.full(n, n), (np.arange(n) + 1) % n), axis=1)
        plug = Mesh(points, faces, slot_head, 180.0)
        plug.a["w"] = np.concatenate((rim.a["w"][loop], rim.a["w"][loop].mean(axis=0, keepdims=True)))
        plug.a["c"] = np.tile(np.asarray(plug_colour, np.float32), (n + 1, 1))
        plugs.append(plug)
    mesh, above = source.keep_faces(keep).split(source.keep_faces(keep).a["collar"])
    mesh.slot = np.where(above, slot_head, slot_body).astype(np.int32)
    head = mesh.keep_faces(above)
    body = mesh.keep_faces(~above)
    # the hands keep every vertex (they are looked at closely); bare forearms and the like do not
    hands = np.maximum(fig.F["arm_l"] * fig.topo.part["hand_l"], fig.F["arm_r"] * fig.topo.part["hand_r"]) > 0.02
    is_hand = np.zeros(len(body.v), bool)
    vid = np.round(body.a["vid"]).astype(int)
    exact = np.abs(body.a["vid"] - vid) < 1e-6
    is_hand[exact] = hands[vid[exact]]
    hand_faces = is_hand[body.f].any(axis=1)
    rest = body.keep_faces(~hand_faces)
    if rest.triangles() > body_triangles:
        from people_mesh import decimate
        rest = decimate(rest, body_triangles / rest.triangles())
    body = join([body.keep_faces(hand_faces), rest])
    # a cap on the neck stump, seen only when the head is hidden (first person)
    caps = []
    stump = source.clip(-source.a["collar"])
    for loop in stump.boundary_loops():
        if np.abs(stump.a["collar"][loop]).max() > 1e-3 or len(loop) < 8:
            continue
        centre = stump.v[loop].mean(axis=0)
        n = len(loop)
        sunk = centre + (stump.v[loop] - centre) * 0.86 - fig.collar_normal * 0.004
        points = np.concatenate((sunk, (centre - fig.collar_normal * 0.004)[None, :]))
        faces = np.stack(((np.arange(n) + 1) % n, np.full(n, n), np.arange(n)), axis=1)
        cap = Mesh(points, faces, slot_body, 180.0)
        cap.a["w"] = np.concatenate((stump.a["w"][loop], stump.a["w"][loop].mean(axis=0, keepdims=True)))
        cap.a["c"] = np.tile(np.array((0.45, 0.30, 0.28), np.float32), (n + 1, 1))
        if cap.face_normals()[:, 2].sum() < 0.0:
            cap.flip()
        caps.append(cap)
    out = join([head, body] + plugs + caps)
    for key in ("collar", "ring", "vid"):
        out.a.pop(key, None)
    return out
