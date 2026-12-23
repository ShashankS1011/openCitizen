"""Weathered shop leads, swaged eyes, service loops and shades in local metres."""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, ceil, degrees, pi, sin
from random import Random

from ...urban_blocks.fabrication import at
from .layout import HEAD
from . import services, shades


def arm(m, hook, coat):
    """Pierce the 421 mm structural member behind the ornamental facing.

    The fork sits above even the deepest folding shop awning. Keep the
    moving joint where the conductor leaves the forward support.
    """
    p = at(m, hook.axis, HEAD)
    d = hook.reach
    p.box(0.0, -0.397, 0.0, 0.273, 0.187, 0.228, m.graphite, cut=0.026)
    p.box(0.0, -0.497, 0.0, 0.218, 0.058, 0.191, coat, cut=0.023)
    p.elevation(0.0, -0.523, 0.0).studs(0.152, 0.125, 0.032, m.steel)
    p.beam((0.0, -0.452, 0.041), (0.0, -d, 0.041), 0.086, m.graphite, depth=0.061)
    p.beam((0.0, -0.508, -0.055), (0.0, -d, 0.009), 0.054, coat, depth=0.039)
    if d > 1.18:
        p.beam((0.0, -0.513, 0.114), (0.0, -d + 0.212, 0.081), 0.026, m.steel, n=6)
        p.box(0.0, -0.546, 0.076, 0.081, 0.114, 0.112, m.graphite)
        p.box(0.0, -d + 0.213, 0.058, 0.114, 0.104, 0.086, m.tire)
    p.drum(0.0, -d, 0.006, 0.065, 0.065, 0.137, m.tire, 8)
    for z in (-0.052, 0.063):
        p.drum(0.0, -d, z, 0.076, 0.076, 0.019, coat, 8)


@dataclass(frozen=True)
class Lamp:
    point: float
    drop: float
    form: str
    light: str
    angle: float


def style(run, g):
    context = run.mood
    types = {run.a.shop.key, run.b.shop.key}
    family = context.family
    if family == "night":
        return "coil" if g.random() < 0.66 else "reed"
    if types.intersection(("broth", "oven", "tap", "ice")) and g.random() < 0.82:
        return "reed"
    if types.intersection(("apothecary", "optic", "garden")) and g.random() < 0.71:
        return "prism"
    if types.intersection(("cast", "overhaul", "splice", "valve", "lung", "chandler")):
        return "cage"
    if family in ("foundry", "freight"):
        return "cage"
    if context.wealth > 0.66 or family == "business":
        return "prism"
    return "reed" if g.random() > 0.19 else "coil"


def finishes(run, form, g):
    mood = run.mood
    aged = g.random() < mood.wear * 0.59
    if form == "cage":
        return ("oxide" if aged else "orange", g.choice(("white", "honey", "warm")))
    if form == "prism":
        return ("bronze" if aged else "enamel", g.choice(("warm", "jade", "arc")))
    if form == "coil":
        return (g.choice(("red", "blue", "bronze")), g.choice(("rose", "arc", "jade")))
    if mood.family == "night":
        return (g.choice(("wine", "indigo")), g.choice(("rose", "honey", "rose")))
    return ("bronze" if aged else "wine", g.choice(("warm", "honey")))


def drops(run, form, colour, g):
    """The large luminaire favours a solid jamb or the centre of the lane."""
    n = run.length
    if run.local:
        door = run.a.shop.door
        left = g.random() < 0.5 if door is None else door > 0.0
        center = g.uniform(0.195, 0.364)
        if not left:
            center = 1.0 - center
    else:
        center = g.uniform(0.33, 0.65)
    yield Lamp(center, g.uniform(0.133, 0.271), form, colour, g.uniform(-71.0, 71.0))
    left, right = center * n, (1.0 - center) * n
    for available, side in ((left, -1.0), (right, 1.0)):
        if available < 1.76:
            continue
        satellites = 2 if available > 3.8 and form in ("coil", "reed") else 1
        for i in range(satellites):
            t = (i + 1 + g.uniform(-0.18, 0.19)) / (satellites + 0.52)
            pos = center + side * available * t / n
            # No second shade across the transom of an enterable tenant.
            if run.local and door is not None:
                x = run.a.offset + (run.b.offset - run.a.offset) * pos
                if abs(x - door) < 0.9:
                    continue
            model = form if i or (available > 3.48 and g.random() < 0.64) else "bead"
            lamp = colour if g.random() < 0.31 else "warm"
            yield Lamp(pos, g.uniform(0.074, 0.248), model, lamp, g.uniform(-90.0, 90.0))


def conductor(length, lamps, g):
    """Two fixed eyes, distributed cable weight and point loads at the clamps.

    The parabolic cable's slope changes at each actual lamp. Explicitly
    retain every clamp station in the emitted polyline.
    """
    loads = sum(1 if q.form == "bead" else 3 for q in lamps)
    distributed = 0.064 + length * g.uniform(0.012, 0.022)
    load = g.uniform(0.088, 0.151)

    def point(t):
        z = HEAD - 4.0 * distributed * t * (1.0 - t)
        for q in lamps:
            share = load * (1 if q.form == "bead" else 3) / loads
            z -= share * (min(t, q.point) - t * q.point) / (q.point * (1.0 - q.point))
        return t * length, 0.0, z

    return point


def bundle(p, point, length, lamps, g, coat, worn, station):
    """Tie the second supply back to the catenary before and after each loose loop."""
    span = max(1, ceil(length / 2.31))
    knots = sorted([0.0, 1.0, *(lamp.point for lamp in lamps)])
    if station:
        knots.append(station[0])
    for i in range(1, span):
        t = (i + g.uniform(-0.27, 0.27)) / span
        if min(abs(t - a) * length for a in knots) > 0.48:
            knots.append(t)
    knots.sort()
    zips = sorted(
        {
            *knots,
            *(
                t
                for a, b in zip(knots, knots[1:])
                for count in [max(2, ceil((b - a) * length / 0.41))]
                for t in (a + (b - a) * i / count for i in range(1, count))
            ),
        }
    )
    p.cable([point(t) for t in zips], 0.042 if worn else 0.033, p.graphite, 7)
    for t in knots[1:-1]:
        p.drum(*point(t), 0.045, 0.045, 0.091, coat, 8)
    side = g.choice((-1.0, 1.0))
    lead = []
    # The rubber service feed and the small, independently-sagging data
    # line share clamps only. Their slack varies with the repair history.
    for a, b in zip(knots, knots[1:]):
        slack = min(0.255 if worn else 0.132, (b - a) * length * g.uniform(0.17, 0.36))
        for i in range(6):
            f = i / 6.0
            x, y, z = point(a + (b - a) * f)
            lead.append((x, y + side * sin(f * pi) * 0.102, z - 0.021 - slack * 4.0 * f * (1.0 - f)))
    x, y, z = point(1.0)
    lead.append((x, y, z - 0.021))
    p.cable(lead, 0.022, p.tire, 6)
    if worn:
        p.cable([(x, -y * 0.71, z + 0.014 + 0.24 * abs(y)) for x, y, z in lead], 0.016, coat, 5)
        index = g.randrange(len(knots) - 1) * 6 + 3
        p.beam(lead[index - 1], lead[index], 0.034, p.orange if g.random() < 0.5 else p.steel, n=7)
    return side


def drip(p, point, n, side, coat, reverse, g):
    """Spare conductor dressed in a loose return, ending at a crimp ferrule."""
    run = g.uniform(0.22, 0.33)
    r = run / n
    start = point(1.0 - r if reverse else r)
    end = point(1.0 if reverse else 0.0)
    sign = -1.0 if reverse else 1.0
    x, _, z = end
    h = g.uniform(0.246, 0.428)
    y = side * 0.14
    cable = [
        start,
        (start[0] + sign * 0.036, y * 0.43, start[2] - 0.061),
        (x + sign * run * 0.97, y * 0.81, z - h * 0.82),
        (x + sign * run * 0.75, y, z - h),
        (x + sign * run * 0.43, y * 0.88, z - h - 0.029),
        (x + sign * run * 0.18, y * 0.78, z - h * 0.76),
        (x + sign * 0.019, y * 0.41, z - 0.106),
        end,
    ]
    p.cable(cable, 0.029, p.tire, 7)
    p.drum(*start, 0.038, 0.038, 0.063, coat, 7)
    p.beam(cable[3], cable[4], 0.043, coat, n=7)


def cast(m, run):
    g = Random(run.seed)
    form = style(run, g)
    finish, colour = finishes(run, form, g)
    coat = getattr(m, finish)
    arm(m, run.a, coat)
    arm(m, run.b, coat)
    x, y = run.a.eye
    u, v = run.b.eye
    n = run.length
    p = m.moved(x, y, 0.0, degrees(atan2(v - y, u - x)))
    lamps = list(drops(run, form, colour, g))
    point = conductor(n, lamps, g)
    worn = g.random() < 0.084 + 0.49 * run.mood.wear + 0.39 * run.mood.seediness
    station = services.choose(run, lamps, worn, g)
    side = bundle(p, point, n, lamps, g, coat, worn, station)
    if station:
        t, hang = station
        hang(p.moved(*point(t), yaw=g.uniform(-26.0, 26.0)), coat, g)
    if worn or g.random() < run.mood.wear:
        left = min(q.point for q in lamps) * n
        right = (1.0 - max(q.point for q in lamps)) * n
        if station:
            left = min(left, t * n)
            right = min(right, (1.0 - t) * n)
        if max(left, right) > 0.635:
            drip(p, point, n, side, coat, left < right, g)
    for q in lamps:
        x, y, z = point(q.point)
        p.drum(x, y, z - 0.5 * q.drop, 0.017, 0.017, q.drop + 0.026, m.tire, 6)
        socket = p.moved(x, y, z - q.drop, q.angle)
        socket.drum(0.0, 0.0, -0.017, 0.043, 0.043, 0.086, m.graphite, 8)
        socket.drum(0.0, 0.0, -0.042, 0.062, 0.062, 0.025, m.brass, 8)
        shades.MODELS[q.form](socket, getattr(m, q.light), coat)
