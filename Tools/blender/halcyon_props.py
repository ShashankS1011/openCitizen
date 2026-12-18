"""Small things the Halcyon's fit-out modules share: the report's registers (stations, components,
conduits), junction boxes, lockers, readouts."""

from halcyon_kit import *                                        # noqa: F401,F403
from halcyon_plan import *                                       # noqa: F401,F403


def rounded(values):
    return [round(float(v), 3) + 0.0 for v in values]


def point_dict(p):
    return {"f": round(float(p[0]), 3), "r": round(float(p[1]), 3) + 0.0, "u": round(float(p[2]), 3)}


def prop(lo, hi):
    """A collider for a piece of furniture or machinery (in the frame being built in)."""
    cbox(lo, hi, "prop")


def note_station(name, role, seat, faces, stand, note=""):
    """A crew station: `seat` is the floor point under the seat (or where a guard stands), `stand`
    the floor point beside it."""
    entry = {"name": name, "role": role, "seat": point_dict(seat), "faces": rounded(faces), "stand": point_dict(stand)}
    if note:
        entry["note"] = note
    STATIONS.append(entry)


def note_component(name, kind, point, stand, faces, size, **extra):
    """A machine somebody can walk up to: `point` is its middle, `stand` the floor point to work
    on it from, `faces` the way a person standing there looks, `size` its extent along F, R, U."""
    COMPONENTS.append({"name": name, "kind": kind, "point": rounded(point), "stand": point_dict(stand), "faces": rounded(faces),
                       "size": rounded(size), **extra})


def junction_box(point, out=(0.0, 0.0, -1.0), slot="hull_secondary"):
    """A junction box on a conduit: a lidded box with a status light and a warning label. `out`
    is the way its lid faces (down for one hung under a ceiling run)."""
    out = Vector(out).normalized()
    forward = Vector((1.0, 0.0, 0.0)) if abs(out[0]) < 0.9 else Vector((0.0, 1.0, 0.0))
    with placed(point, forward=forward, up=out):
        box((-0.20, -0.14, -0.10), (0.20, 0.14, 0.09), slot, kind="hard")
        box((-0.17, -0.11, 0.09), (0.17, 0.11, 0.105), "metal_dark", kind="trim")
        for x in (-0.14, 0.14):
            for y in (-0.08, 0.08):
                fastener((x, y, 0.105), (0, 0, 1), radius=0.010, slot="metal_bare")
        box((-0.10, -0.035, 0.105), (0.02, 0.035, 0.108), "hazard", kind="raw")
        box((0.06, -0.02, 0.105), (0.10, 0.02, 0.112), "light_green", kind="raw")


def conduit(start, end, path, junction, stand, slot="metal_bare", radius=0.045, out=(0.0, 0.0, -1.0), clamps=True, hang=0.09):
    """A conduit between two components, with its junction box. `path` is the line it follows,
    `junction` the point on it where the box sits, `stand` the floor point to reach the box from."""
    points = [Vector(p) for p in path]
    pipe(points, radius, slot, n=8)
    for p in points[1:-1]:
        ball(p, radius * 1.3, "metal_dark", n=8, kind="raw")
    for p in (points[0], points[-1]):
        ball(p, radius * 1.35, "metal_dark", n=8, kind="raw")
    if clamps:
        for a, b in zip(points, points[1:]):
            length = (b - a).length
            if abs((b - a).normalized()[2]) > 0.5 or length < 1.6:
                continue
            for i in range(1, int(length / 1.3) + 1):
                p = a.lerp(b, i / (int(length / 1.3) + 1))
                box((p[0] - 0.035, p[1] - radius - 0.02, p[2] - radius - 0.015), (p[0] + 0.035, p[1] + radius + 0.02, p[2] + radius + hang), "metal_dark", kind="raw")
    junction_box(junction, out)
    CONDUITS.append({"from": start, "to": end, "path": [rounded(world(p)) for p in points],
                     "junction": {"point": rounded(world(junction)), "stand": point_dict(world(stand))}})


def readout(lo, hi, axis, sign=1.0, lights=True):
    """A small screen let into a face: `lo`..`hi` is its rectangle, `axis` the direction it faces."""
    a, b = list(lo), list(hi)
    a[axis] = b[axis] = lo[axis]
    b[axis] = lo[axis] + sign * 0.004
    box(a, b, "screen", kind="raw")


def led_row(start, step, count, rng, size=0.022, depth_axis=1, sign=1.0):
    """A row of indicator lights starting at `start`, `step` apart."""
    for i in range(count):
        p = Vector(start) + Vector(step) * i
        roll = rng.random()
        slot = "light_green" if roll < 0.55 else "light_red" if roll < 0.65 else "hazard" if roll < 0.8 else "screen"
        lo = [p[0] - size / 2, p[1] - size / 2, p[2] - size / 2]
        hi = [p[0] + size / 2, p[1] + size / 2, p[2] + size / 2]
        lo[depth_axis], hi[depth_axis] = p[depth_axis], p[depth_axis] + sign * 0.006
        box(lo, hi, slot, kind="raw")


def locker(lo, hi, front_axis, front_sign, slot="interior_panel", label=True):
    """A tall locker filling the box lo..hi: carcass, door with louvres and a handle. The door is
    on the face whose normal is `front_sign` along `front_axis` (0 = F, 1 = R)."""
    box(lo, hi, "interior_dark", kind="trim")
    lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
    face = hi[front_axis] if front_sign > 0 else lo[front_axis]
    other = 1 - front_axis
    a, b = lo[other] + 0.025, hi[other] - 0.025

    def slab(x0, x1, u0, u1, out0, out1, name, kind="trim"):
        p, q = [0.0, 0.0, u0], [0.0, 0.0, u1]
        p[other], q[other] = x0, x1
        p[front_axis], q[front_axis] = face + front_sign * out0, face + front_sign * out1
        box(p, q, name, kind=kind)

    slab(a, b, lo[2] + 0.06, hi[2] - 0.04, -0.01, 0.022, slot)
    for u in (lo[2] + 0.22, hi[2] - 0.34):
        for k in range(4):
            slab(a + 0.07, b - 0.07, u + k * 0.04, u + k * 0.04 + 0.02, 0.02, 0.028, "metal_dark", kind="raw")
    slab(b - 0.09, b - 0.06, (lo[2] + hi[2]) / 2 - 0.10, (lo[2] + hi[2]) / 2 + 0.12, 0.02, 0.05, "metal_bare", kind="fine")
    if label:
        slab(a + 0.07, a + 0.24, hi[2] - 0.58, hi[2] - 0.52, 0.02, 0.025, "decal_dark", kind="raw")


def gunner_console(rng):
    """A turret gunner's console: a desk with a sloped panel, twin screens on a riser, a hooded
    sight between them and a pair of hand grips. Local origin on the floor at the wall; local F
    points into the room, at the gunner."""
    box((0.0, -0.80, 0.0), (0.16, 0.80, 1.62), "interior_dark", kind="hard")
    hexa([V(0.16, -0.80, 0.0), V(0.16, 0.80, 0.0), V(0.16, 0.80, 0.90), V(0.16, -0.80, 0.90),
          V(0.58, -0.80, 0.0), V(0.58, 0.80, 0.0), V(0.58, 0.80, 0.72), V(0.58, -0.80, 0.72)], "interior_dark", kind="hard")
    with placed((0.37, 0.0, 0.815), forward=(0.0, 1.0, 0.0), up=(0.40, 0.0, 0.92)):
        box((-0.74, -0.21, -0.01), (0.74, 0.21, 0.010), "metal_dark", kind="trim")
        switch_bank((-0.70, -0.17, 0.0), (-0.26, 0.17, 0.010), 5, 6, rng)
        switch_bank((0.26, -0.17, 0.0), (0.70, 0.17, 0.010), 5, 6, rng)
        for side in (-1, 1):                                            # the grips
            cyl((side * 0.13, 0.0, 0.010), (side * 0.13, 0.0, 0.05), 0.04, "metal_dark", n=10)
            cyl((side * 0.13, 0.0, 0.05), (side * 0.13, -0.05, 0.19), 0.024, "rubber", n=10)
            box((side * 0.13 - 0.02, -0.075, 0.18), (side * 0.13 + 0.02, -0.035, 0.21), "light_red", kind="raw")
    for side in (-1, 1):
        box((0.16, side * 0.24, 0.98), (0.21, side * 0.76, 1.50), "metal_dark", kind="trim")
        box((0.21, side * 0.27, 1.03), (0.214, side * 0.73, 1.46), "screen", kind="raw")
    # The sight: a hooded eyepiece between the screens.
    box((0.16, -0.20, 1.02), (0.30, 0.20, 1.44), "metal_dark", kind="hard")
    revolve((0.30, 0.0, 1.25), (1, 0, 0), [(0.0, 0.15), (0.16, 0.13), (0.16, 0.10), (0.0, 0.10)], "rubber", n=16, loop=True)
    cyl((0.29, 0, 1.25), (0.31, 0, 1.25), 0.10, "screen", n=16, kind="raw")
    led_row((0.214, -0.16, 1.54), (0, 0.046, 0), 8, rng, depth_axis=0)
    box((0.16, -0.76, 1.52), (0.20, 0.76, 1.58), "metal_dark", kind="trim")
    prop((0.0, -0.80, 0.0), (0.58, 0.80, 1.62))


def seat_collider():
    """Collision for a seat built by pilot_seat (same frame)."""
    prop((-0.45, -0.32, 0.0), (0.30, 0.32, 1.25))
