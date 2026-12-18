"""The Anchorage's rock: a captured ring rock some 300 m long, quarried in benches where the
station is built against it and notched for the smelter, held by two iron girdles and pushed
about by thruster packs. The rock is one closed solid made from a displaced sphere, so its
shape is a function of direction (rock_point) that the other builders can ask for footings."""

from anchorage_kit import *
from anchorage_plan import *

C = Vector(ROCK_C)
AX = Vector(ROCK_AXES)
BENCHES = ((-1e9, 12.0, QUARRY_F), (12.0, 30.0, QUARRY_F - 8.0), (30.0, 48.0, QUARRY_F - 16.0), (48.0, 1e9, QUARRY_F - 24.0))
SEED_A, SEED_B, SEED_C = Vector((11.3, 4.7, 8.1)), Vector((3.9, 17.2, 6.6)), Vector((7.7, 1.3, 21.4))
CRATERS = []      # (direction, angular radius, depth as a share of the radius)
CHIPS = []        # (unit normal, distance from the centre): planes that slice lumps off


def setup(rng):
    CRATERS.clear()
    CHIPS.clear()
    for _ in range(90):
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if d.length < 0.2:
            continue
        CRATERS.append((d.normalized(), rng.choice((0.03, 0.04, 0.05, 0.05, 0.07, 0.07, 0.09, 0.11, 0.14, 0.2)), rng.uniform(0.4, 0.75)))
    for _ in range(8):
        n = Vector((rng.uniform(-1, 0.3), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if n.length < 0.2:
            continue
        n.normalize()
        support = math.sqrt((n[0] * AX[0]) ** 2 + (n[1] * AX[1]) ** 2 + (n[2] * AX[2]) ** 2)
        CHIPS.append((n, support * rng.uniform(0.8, 0.93)))


def bench_of(u):
    for index, (lo, hi, limit) in enumerate(BENCHES):
        if lo <= u < hi:
            return index, lo, limit
    return 0, -1e9, QUARRY_F


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def natural_point(d):
    """The rock's surface before any quarrying, along parameter direction d (a unit vector)."""
    low = noise.fractal(d * 1.5 + SEED_A, 1.0, 2.0, 3)
    k = 1.0 + 0.12 * low
    k = lerp(k, 1.05, smoothstep(0.45, 0.85, d[0]))        # the end toward the station is kept full: the quarry needs rock to bite into
    p = Vector((d[0] * AX[0], d[1] * AX[1], d[2] * AX[2])) * k
    for n, distance in CHIPS:
        s = p.dot(n)
        if s > distance:
            p -= n * (s - distance) * 0.8
    mid = noise.fractal(d * 4.5 + SEED_B, 0.9, 2.1, 4)
    ridge = noise.ridged_multi_fractal(d * 2.6 + SEED_C, 1.0, 2.0, 4, 1.0, 2.0)
    fine = noise.fractal(d * 15.0 + SEED_A, 1.0, 2.0, 3)
    relief = 1.0 + 0.05 * mid + 0.04 * (ridge - 1.2) + 0.016 * fine
    for c, a, h in CRATERS:
        dot = max(-1.0, min(1.0, d.dot(c)))
        if dot < math.cos(a * 1.4):
            continue
        x = math.acos(dot) / a
        if x < 1.0:
            relief -= a * h * (1.0 - x * x)
        else:
            relief += a * h * 0.25 * (1.0 - (x - 1.0) / 0.4)
    return C + p * relief


NOTCH_Q = Vector((NOTCH[0] - 90.0, NOTCH[1] - 90.0, NOTCH[2] - 60.0))


def notch_cut(p):
    """The smelter's notch: a point of the natural surface inside it is drawn back toward a point deep in the rock
    until it meets the notch's wall, floor or one of the benches the walls step back in. (One direction for all, so
    neighbours stay neighbours and the corners come out clean.) Returns the new point, or None if p is not in the notch."""
    nf, nr, nu = NOTCH
    p = Vector(p)
    moved = False
    for _ in range(6):
        index, lo, _ = bench_of(p[2])
        wall_f, wall_r = nf - 8.0 * index, nr - 7.0 * index
        if not (p[0] > wall_f + 1e-6 and p[1] > wall_r + 1e-6 and p[2] > nu + 1e-6):
            break
        d = NOTCH_Q - p
        floor = max(nu, lo) if index > 0 else nu
        steps = [((p[0] - wall_f) / -d[0], 0), ((p[1] - wall_r) / -d[1], 1), ((p[2] - floor) / -d[2], 2)]
        t, axis = min(steps)
        p = p + d * t
        moved = True
        if axis == 2 and floor > nu:
            p[2] = floor - 1e-4            # on a bench's tread: see whether the bench below is open here too
        else:
            break
    if moved and p[2] < nu:
        p[2] = nu
    index, lo, _ = bench_of(p[2] + 0.01)
    if moved and abs(p[2] + 1e-4 - lo) < 1e-3:
        p[2] = lo
    return p if moved else None


def rock_point(d):
    """The rock's surface along d, quarried. Returns (point, was it cut?)."""
    p = natural_point(Vector(d).normalized())
    cut = False
    index, lo, limit = bench_of(p[2])
    rough = 1.5 * noise.noise(Vector((p[1] * 0.07, p[2] * 0.07, index * 7.3))) + 0.6 * noise.noise(Vector((p[1] * 0.3, p[2] * 0.3, 3.1)))
    if p[0] > limit + rough:
        p[0] = limit + min(rough, 0.0)
        cut = True
        if index > 0 and p[2] < lo + 1.6:
            p[2] = lo                                   # the bench's tread
    moved = notch_cut(p)
    if moved is not None:
        p, cut = moved, True
    return p, cut


def surface_normal(d, step=0.02):
    d = Vector(d).normalized()
    e1, e2 = perpendiculars(d)
    p0 = rock_point(d)[0]
    a = rock_point((d + e1 * step).normalized())[0] - p0
    b = rock_point((d + e2 * step).normalized())[0] - p0
    n = a.cross(b)
    if n.length < 1e-9:
        return Vector((d[0] / AX[0], d[1] / AX[1], d[2] / AX[2])).normalized()
    n.normalize()
    return n if n.dot(p0 - C) > 0 else -n


def sphere_mesh(subdivisions):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    bm.verts.ensure_lookup_table()
    dirs = [v.co.normalized() for v in bm.verts]
    faces = [[v.index for v in face.verts] for face in bm.faces]
    bm.free()
    return dirs, faces


def build_body(rng):
    """The rock: a sphere of 20,480 faces, with the faces of the half toward the station split in four."""
    dirs, faces = sphere_mesh(6)
    fine = [sum((dirs[i][0] for i in face)) / 3.0 > 0.12 for face in faces]
    edge_fine = {}
    for face, is_fine in zip(faces, fine):
        if is_fine:
            for k in range(3):
                edge_fine[tuple(sorted((face[k], face[(k + 1) % 3])))] = True
    mids = {}

    def mid(a, b):
        key = tuple(sorted((a, b)))
        if key not in mids:
            mids[key] = len(dirs)
            dirs.append((dirs[a] + dirs[b]).normalized())
        return mids[key]

    out = []
    for face, is_fine in zip(faces, fine):
        a, b, c = face
        split = [tuple(sorted(e)) in edge_fine for e in ((a, b), (b, c), (c, a))]
        if is_fine or all(split):
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        elif not any(split):
            out.append((a, b, c))
        else:
            # A coarse face beside fine ones: cut it from its split edges so no edge is left hanging.
            corners = [a, b, c]
            if sum(split) == 1:
                k = split.index(True)
                m = mid(corners[k], corners[(k + 1) % 3])
                out += [(corners[k], m, corners[(k + 2) % 3]), (m, corners[(k + 1) % 3], corners[(k + 2) % 3])]
            else:
                k = split.index(False)
                c0, c1, c2 = corners[k], corners[(k + 1) % 3], corners[(k + 2) % 3]
                m1, m2 = mid(c1, c2), mid(c2, c0)
                out += [(c0, c1, m1), (c0, m1, m2), (m1, c2, m2)]
    faces = out
    points, cuts = [], []
    for d in dirs:
        p, cut = rock_point(d)
        points.append(p)
        cuts.append(cut)
    slots = []
    for face in faces:
        if sum(1 for i in face if cuts[i]) >= 2:
            slots.append("rock_cut")
            continue
        m = (points[face[0]] + points[face[1]] + points[face[2]]) / 3
        band = noise.noise(Vector((m[0] * 0.012, m[1] * 0.012, m[2] * 0.05)) + SEED_B)
        patch = noise.noise(m * 0.035 + SEED_C)
        slots.append("rock_dark" if band > 0.22 or patch > 0.38 else "rock")
    emit("rock", points, faces, slots)
    # The collision rock: the same shape, much coarser.
    dirs, faces = sphere_mesh(4)
    kit.COLLIDERS.append(([rock_point(d)[0] for d in dirs], faces, "rock"))


def boulder(centre, radius, rng, slot="rock_dark"):
    dirs, faces = sphere_mesh(2)
    seed = Vector((rng.uniform(0, 50), rng.uniform(0, 50), rng.uniform(0, 50)))
    squash = Vector((rng.uniform(0.7, 1.2), rng.uniform(0.7, 1.2), rng.uniform(0.55, 1.0)))
    points = []
    for d in dirs:
        k = 1.0 + 0.28 * noise.fractal(d * 1.7 + seed, 1.0, 2.0, 3)
        points.append(Vector(centre) + Vector((d[0] * squash[0], d[1] * squash[1], d[2] * squash[2])) * radius * k)
    emit("rock", points, faces, slot)


def build_boulders(rng):
    made = 0
    while made < 34:
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if d.length < 0.2:
            continue
        p, cut = rock_point(d)
        if cut or p[0] > QUARRY_F - 30.0 and p[1] > NOTCH[1] - 10.0:
            continue
        radius = rng.choice((3.0, 4.0, 5.0, 6.5, 9.0))
        boulder(p - (p - C).normalized() * radius * 0.25, radius, rng, rng.choice(("rock_dark", "rock", "rock")))
        made += 1
    # Rubble at the foot of the benches and on their treads.
    for _ in range(26):
        r = rng.uniform(-70.0, 0.0)
        index = rng.randint(1, 3)
        lo, limit = BENCHES[index][0], BENCHES[index][2]
        radius = rng.uniform(0.8, 2.2)
        boulder((limit + rng.uniform(1.5, 6.5), r, lo + radius * 0.5), radius, rng, "rock_cut")


def band_direction(f, angle):
    """The parameter direction whose surface point lies in the plane F = f, at `angle` round the rock's long axis."""
    dx = (f - C[0]) / AX[0]
    for _ in range(4):
        dx = max(-0.97, min(0.97, dx))
        s = math.sqrt(1.0 - dx * dx)
        d = Vector((dx, s * math.cos(angle), s * math.sin(angle)))
        p = natural_point(d)
        scale = (p[0] - C[0]) / (dx * AX[0]) if abs(dx) > 1e-6 else 1.0
        dx = (f - C[0]) / (AX[0] * max(scale, 0.3))
    s = math.sqrt(max(0.0, 1.0 - dx * dx))
    return Vector((dx, s * math.cos(angle), s * math.sin(angle)))


def girdle(f, rng, count=72, stand_off=2.2, width=3.2, depth=1.5):
    """An iron band round the rock in the plane F = f, on stub legs."""
    nodes = []
    for i in range(count):
        angle = 2 * math.pi * i / count
        d = band_direction(f, angle)
        p, _ = rock_point(d)
        out = Vector((0.0, math.cos(angle), math.sin(angle)))
        nodes.append((Vector((f, p[1], p[2])), out))
    # Smooth the stand-off so the band runs fair over hollows.
    radii = [((p - Vector((f, C[1], C[2]))).length) for p, _ in nodes]
    fair = []
    for i in range(count):
        window = [radii[(i + k) % count] for k in range(-3, 4)]
        fair.append(max(sum(window) / len(window), radii[i]) + stand_off)
    centre = Vector((f, C[1], C[2]))
    points, faces, slots = [], [], []
    for i in range(count):
        out = nodes[i][1]
        mid = centre + out * fair[i]
        ring = [mid + Vector((-width / 2, 0, 0)) - out * depth / 2, mid + Vector((width / 2, 0, 0)) - out * depth / 2,
                mid + Vector((width / 2, 0, 0)) + out * depth / 2, mid + Vector((-width / 2, 0, 0)) + out * depth / 2]
        points += ring
    for i in range(count):
        j = (i + 1) % count
        name = "guild_orange" if i % 9 == 4 else ("iron_dark" if i % 3 == 0 else "iron_plate")
        for k in range(4):
            faces.append((i * 4 + k, i * 4 + (k + 1) % 4, j * 4 + (k + 1) % 4, j * 4 + k))
            slots.append(name)
    emit("raw", points, faces, slots)
    for i in range(count):
        out = nodes[i][1]
        mid = centre + out * fair[i]
        # A clamp block at every node, a leg down to the rock at every other one.
        box_at = [mid + Vector((a * (width / 2 + 0.25), 0, 0)) + out * b for a in (-1, 1) for b in (-depth / 2 - 0.2, depth / 2 + 0.2)]
        side = Vector((0.0, -out[2], out[1]))
        hexa([box_at[0] - side * 0.5, box_at[1] - side * 0.5, box_at[3] - side * 0.5, box_at[2] - side * 0.5,
              box_at[0] + side * 0.5, box_at[1] + side * 0.5, box_at[3] + side * 0.5, box_at[2] + side * 0.5], "iron_dark", kind="raw")
        if i % 2 == 0:
            foot = centre + out * (radii[i] - 1.2)
            for a in (-1, 1):
                bar(mid + Vector((a * width * 0.3, 0, 0)), foot + Vector((a * width * 0.5, 0, 0)), 0.7, 0.7, "iron_dark", kind="raw", up=side)
            hexa([foot + Vector((a * width * 0.8, 0, 0)) + side * b + out * c for c in (0.0, 1.5) for a, b in ((-1, -1.6), (1, -1.6), (1, 1.6), (-1, 1.6))], "iron_plate", kind="raw")
    return nodes, fair


def thruster_pack(d, rng, nozzles=3, size=7.0):
    """A station-keeping engine cluster bolted to the rock along parameter direction d, firing outward."""
    p, _ = rock_point(d)
    n = (p - C).normalized()
    e1, e2 = perpendiculars(n)
    with placed(p - n * 3.0, forward=e1, up=n):
        box((-size * 1.3, -size * 1.3, 0.0), (size * 1.3, size * 1.3, 5.0), "iron_dark", kind="mass")
        plate_face([V(-size * 1.3, -size * 1.3, 5.0), V(size * 1.3, -size * 1.3, 5.0), V(size * 1.3, size * 1.3, 5.0), V(-size * 1.3, size * 1.3, 5.0)], (0, 0, 1), rng, max_size=5.0, min_size=2.0)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            bar(V(math.cos(a) * size * 1.7, math.sin(a) * size * 1.7, -4.0), V(math.cos(a) * size * 1.1, math.sin(a) * size * 1.1, 5.0), 1.2, 1.2, "iron_plate", kind="raw")
        for k in range(nozzles):
            a = 2 * math.pi * k / nozzles
            c = V(math.cos(a) * size * 0.62, math.sin(a) * size * 0.62, 5.0) if nozzles > 1 else V(0, 0, 5.0)
            radius = size * 0.42
            revolve(c, (0, 0, 1), [(0.0, radius * 0.55), (radius * 0.5, radius * 0.5), (radius * 0.9, radius * 0.42), (radius * 1.6, radius * 0.7), (radius * 3.0, radius),
                                   (radius * 3.0, radius * 0.93), (radius * 1.6, radius * 0.62), (radius * 0.9, radius * 0.3), (radius * 0.9, 0.0)], "rust", n=16, kind="raw")
            revolve(c + V(0, 0, radius * 1.6), (0, 0, 1), [(0.0, radius * 0.74), (0.5, radius * 0.76), (0.5, radius * 0.66), (0.0, radius * 0.64)], "iron_dark", n=16, kind="raw", loop=True)
        bullet_tank(V(-size * 1.0, -size * 1.75, 2.6), V(size * 1.0, -size * 1.75, 2.6), 2.0, slot="iron_plate", bands=3, n=12)
        bullet_tank(V(-size * 1.0, size * 1.75, 2.6), V(size * 1.0, size * 1.75, 2.6), 2.0, slot="pipe_green", bands=3, n=12)
    kit.COLLIDERS.append(([p + e1 * a * size * 1.4 + e2 * b * size * 1.4 + n * c for c in (-3.0, 6.0 + size * 1.3) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                          [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], "exterior"))


def quarry_works(rng):
    """What stands on the benches: adit portals at the yard's level, lamps, a drill rig, ladders, fences."""
    f = QUARRY_F
    for r, wide, high in ((-16.0, 5.0, 4.6), (9.0, 4.0, 4.0)):
        u0 = YARD_U
        outer = [V(f + 0.6, r - wide / 2 - 0.8, u0), V(f + 0.6, r + wide / 2 + 0.8, u0), V(f + 0.6, r + wide / 2 + 0.8, u0 + high + 0.9), V(f + 0.6, r - wide / 2 - 0.8, u0 + high + 0.9)]
        inner = [V(f + 0.6, r - wide / 2, u0), V(f + 0.6, r + wide / 2, u0), V(f + 0.6, r + wide / 2, u0 + high), V(f + 0.6, r - wide / 2, u0 + high)]
        ring_frame(outer, inner, (-3.0, 0, 0), "iron_plate", kind="raw")
        box((f - 6.0, r - wide / 2, u0), (f - 2.0, r + wide / 2, u0 + high), "decal_dark", kind="raw")
        box((f - 2.2, r - wide / 2 + 0.3, u0 + high - 0.5), (f - 2.0, r + wide / 2 - 0.3, u0 + high - 0.2), "light_sodium", kind="raw")
        with placed((f + 0.62, r - wide / 2 - 0.8, u0 + high), forward=(0, 1, 0), up=(1, 0, 0)):
            stripes(wide + 1.6, 0.9, thick=0.03, pitch=0.9, sink=0.0)
        # rails running out of the adit across the yard
        for dr in (-0.7, 0.7):
            box((f - 5.0, r + dr - 0.06, u0), (f + 14.0, r + dr + 0.06, u0 + 0.14), "metal_dark", kind="raw")
        for k in range(10):
            box((f - 4.0 + k * 1.9, r - 1.1, u0), (f - 3.7 + k * 1.9, r + 1.1, u0 + 0.08), "iron_dark", kind="raw")
    # Lamps on masts along the bench edges, and fences.
    for index in (1, 2, 3):
        lo, limit = BENCHES[index][0], BENCHES[index][2]
        edge = BENCHES[index - 1][2]
        for r in (-62.0, -38.0, -14.0, 8.0)[: 4 if index < 3 else 3]:
            r += rng.uniform(-3, 3)
            base = V(edge - 1.2, r, lo)
            lattice_mast(base, 7.0, half=0.35, chord=0.1, web=0.06, bays=4)
            flood_head(base + V(0.6, 0, 7.3), (-0.5, 0.3, -0.8), size=0.8, slot="light_sodium")
            flood_head(base + V(-0.6, 0, 7.3), (-0.8, -0.2, -0.5), size=0.8, slot="light_sodium")
        for a, b in ((-70.0, -44.0), (-36.0, -6.0), (-2.0, 14.0))[: 3 if index < 3 else 2]:
            p0, p1 = V(edge - 0.5, a, lo), V(edge - 0.5, b, lo)
            count = int((b - a) / 3.0)
            for k in range(count + 1):
                at = p0.lerp(p1, k / count)
                box((at[0] - 0.05, at[1] - 0.05, at[2] - 0.3), (at[0] + 0.05, at[1] + 0.05, at[2] + 1.2), "hazard", kind="raw")
            bar(p0 + V(0, 0, 1.15), p1 + V(0, 0, 1.15), 0.06, 0.06, "hazard", kind="raw")
            bar(p0 + V(0, 0, 0.6), p1 + V(0, 0, 0.6), 0.04, 0.04, "iron_dark", kind="raw")
        # a ladder up the riser
        lr = (-50.0, -26.0, -30.0)[index - 1]
        top = BENCHES[index][1] if index < 3 else lo + 18.0
        for dr in (-0.3, 0.3):
            box((limit + 0.25, lr + dr - 0.04, lo), (limit + 0.33, lr + dr + 0.04, min(top, lo + 18.0) + 1.1), "hazard", kind="raw")
        for k in range(int(min(top - lo, 18.0) / 0.4)):
            box((limit + 0.26, lr - 0.3, lo + 0.3 + k * 0.4), (limit + 0.32, lr + 0.3, lo + 0.34 + k * 0.4), "metal_bare", kind="raw")
    note_light("quarry_flood", (QUARRY_F - 4.0, -26.0, 20.0), (1.0, 0.72, 0.40), 500000, 70.0)
    # On each bench's face: its name on a board stood off the rock, and two service lines on brackets.
    for index in (0, 1, 2):
        lo, limit = (BENCHES[index][0] if index else YARD_U), BENCHES[index][2]
        hi = BENCHES[index][1]
        r_mid = (-44.0, -30.0, -20.0)[index]
        u = lo + (9.0 if index else 12.0)
        for dr in (-2.6, 2.6):
            bar(V(limit - 3.0, r_mid + dr, u + 1.0), V(limit + 0.5, r_mid + dr, u + 1.0), 0.2, 0.2, "iron_dark", kind="raw")
        box((limit + 0.4, r_mid - 3.4, u - 0.4), (limit + 0.6, r_mid + 3.4, u + 2.4), "iron_plate", kind="raw")
        box((limit + 0.6, r_mid - 3.4, u + 2.1), (limit + 0.66, r_mid + 3.4, u + 2.4), "guild_orange", kind="raw")
        sign(f"BENCH {index + 1}", (limit + 0.6, r_mid, u + 0.1), (1, 0, 0), 0.16, "pad_paint", depth=0.05)
        box((limit + 0.6, r_mid - 2.4, u + 2.5), (limit + 1.2, r_mid + 2.4, u + 2.62), "iron_dark", kind="raw")
        box((limit + 0.7, r_mid - 2.2, u + 2.44), (limit + 1.1, r_mid + 2.2, u + 2.5), "light_sodium", kind="raw")
        for k, (du, radius, slot) in enumerate(((4.0, 0.22, "pipe_green"), (4.7, 0.14, "guild_orange"))):
            a, b = (-66.0, 0.0) if index < 2 else (-58.0, -8.0)
            if index == 0:
                a, b = -28.0, 20.0
            pipe_run([V(limit + 0.5, a, lo + du), V(limit + 0.5, b, lo + du)], radius, slot, n=6, flanges=9.0)
            if k == 0:
                for r in spread(a + 1.0, b - 1.0, max(2, int((b - a) / 8.0))):
                    bar(V(limit - 2.6, r, lo + du - 0.4), V(limit + 0.75, r, lo + du - 0.4), 0.14, 0.14, "iron_dark", kind="raw")
                    box((limit + 0.4, r - 0.07, lo + du - 0.4), (limit + 0.6, r + 0.07, lo + du + 1.0), "iron_dark", kind="raw")
    # A drill rig on the second bench: a tracked base with a raked mast against the riser.
    lo, limit = BENCHES[2][0], BENCHES[2][2]
    with placed((limit + 4.0, -52.0, lo), forward=(-1, 0.2, 0)):
        box((-2.2, -1.5, 0.0), (2.2, -0.8, 0.9), "rubber", kind="raw")
        box((-2.2, 0.8, 0.0), (2.2, 1.5, 0.9), "rubber", kind="raw")
        box((-1.9, -0.9, 0.5), (1.9, 0.9, 1.8), "guild_orange", kind="raw")
        box((-1.6, -0.8, 1.8), (0.2, 0.8, 3.0), "iron_plate", kind="raw")
        box((-1.61, -0.6, 2.1), (-1.5, 0.6, 2.8), "window_lit", kind="raw")
        box_truss(V(1.6, 0, 1.2), V(3.4, 0, 13.0), 0.45, 0.45, 6, chord=0.12, web=0.07, slot="hazard", up=(1, 0, 0))
        cyl(V(2.0, 0, 0.3), V(3.5, 0, 12.5), 0.12, "metal_bare", n=6, kind="raw")
    # The conveyor's head house on the first bench (the conveyor itself is built with the works).
    lo, limit = BENCHES[1][0], BENCHES[1][2]
    plated_box((limit - 2.0, -3.0, lo - 0.5), (QUARRY_F + 1.5, 8.0, lo + 9.0), rng, max_size=4.0, min_size=1.6)
    box((limit - 2.6, -3.6, lo + 9.0), (QUARRY_F + 2.1, 8.6, lo + 9.5), "guild_orange", kind="raw")
    window_row((QUARRY_F + 1.5, -2.0), (QUARRY_F + 1.5, 7.0), (1, 0), lo + 5.6, lo + 7.2, 4, rng)
    box((limit + 1.0, 2.5 - 2.4, lo + 9.5), (QUARRY_F - 1.0, 2.5 + 2.4, lo + 12.0), "iron_dark", kind="raw")
    kit.COLLIDERS.append(([V(f_, r_, u_) for f_ in (limit - 2.0, QUARRY_F + 1.5) for r_ in (-3.0, 8.0) for u_ in (lo - 0.5, lo + 9.5)], BOX_FACES, "exterior"))


def build_rock(rng_of):
    rng = rng_of(41)
    setup(rng)
    with section("rock"):
        build_body(rng)
    with section("boulders"):
        build_boulders(rng_of(42))
    with section("girdles"):
        g1 = girdle(-128.0, rng_of(43))
        g2 = girdle(-236.0, rng_of(44), count=64)
    with section("thrusters"):
        thruster_pack(Vector((-1.0, 0.1, 0.05)), rng_of(45), nozzles=3, size=8.0)
        thruster_pack(Vector((-0.3, -1.0, 0.25)), rng_of(46), nozzles=2, size=6.0)
        thruster_pack(Vector((-0.45, 0.2, 1.0)), rng_of(47), nozzles=2, size=6.0)
        thruster_pack(Vector((-0.4, 0.1, -1.0)), rng_of(48), nozzles=2, size=6.0)
    with section("quarry"):
        quarry_works(rng_of(49))
    return {"girdles": (g1, g2)}
