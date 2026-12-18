"""Two old trades share a market bay. A sun goes up, water comes down."""

from __future__ import annotations
import numpy as np

from ..kharis_windworks.clay import Kiln, path, point
from .foundry import front
from .guild import cast
from .metalwork import site_xyz
from . import seals


def _well(g):
    # A plumb line holds a double-sided droplet over the chased lip of a well.
    g.rod((0.0, 0.213, 0.0), (0.0, -0.137, 0.0), 0.011, "bronze", 7)
    for a in (0.0, 180.0):
        q = g.place((0.0, 0.017, 0.0), pitch=a)
        seals.drop(q, 0.0, 0.019, 0.02, 0.143, "lagoon")
        seals.drop(q, 0.0, -0.009, 0.047, 0.063, "linen", bead="bronze")
    seals.curve(g, ((-0.247, 0.025), (-0.18, -0.214), (0.18, -0.214), (0.247, 0.025)), 0.0, 0.019, "brass", 17, 7)
    seals.curve(g, ((-0.172, -0.119), (0.0, -0.247), (0.172, -0.119)), 0.0, 0.012, "bronze", 13)
    g.rod((0.0, -0.101, 0.0), (0.0, -0.192, 0.0), 0.013, "brass", 6)
    for s in (-1.0, 1.0):
        g.disc((0.246 * s, 0.023, 0.0), 0.033, 0.044, "lagoon", 10)


def _sun(g):
    g.disc((0.0, 0.0, 0.0), 0.112, 0.053, "clay", 20, b=0.009)
    seals.loop(g, 0.0, 0.0, 0.0, 0.172, 0.014, "brass", n=21)
    for i in range(12):
        q = g.place(yaw=i * 30.0)
        q.rod((0.0, 0.097, 0.0), (0.0, 0.229 if i % 2 else 0.195, 0.0), 0.01, "bronze", 6)
        if i % 2:
            q.disc((0.0, 0.214, 0.0), 0.02, 0.029, "brass", 7)
    for a in (0.0, 180.0):
        q = g.place(pitch=a)
        q.disc((0.0, 0.0, 0.026), 0.072, 0.021, "brass", 15, b=0.004)
        q.disc((0.0, 0.0, 0.037), 0.051, 0.017, "linen", 14)


def _needle(g, s, rise, body):
    u = s * 0.618
    # Clamp through the actual cloth, with the cord below and above it.
    g.disc((u, rise, 0.0), 0.027, 0.031, "bronze", 8)
    g.rod((u, rise + 0.016, 0.0), (u, -0.062, 0.0), 0.0065, "hide", 6)
    g.disc((u, 0.049, 0.0), 0.028, 0.034, "brass", 8)
    g.rod((u - 0.026 * s, 0.086, 0.0), (u + 0.026 * s, 0.086, 0.0), 0.008, "bronze", 6)
    g.tube(
        path((u, 0.087, 0.0), (s * 0.413, 0.008, 0.0), (s * 0.378, 0.003, 0.0), (s * 0.155, 0.0, 0.0), n=10),
        0.009,
        "brass",
        6,
    )
    g.tube(
        path((u, -0.038, 0.0), (s * 0.472, -0.106, 0.0), (s * 0.24, -0.106, 0.0), (s * 0.154, 0.0, 0.0), n=12),
        0.009,
        "bronze",
        6,
    )
    for x, h in ((0.358, 0.084), (0.506, 0.093)):
        g.rod((s * x, 0.039, 0.0), (s * x, -h, 0.0), 0.005, "bronze", 6)
        g.disc((s * x, -0.03, 0.0), 0.031, 0.028, body, 7)
    # A flat-sided drop acts as the stiff end weight to the tensioning line.
    g.polygon(
        ((u, -0.03), (u + 0.041, -0.076), (u, -0.171), (u - 0.041, -0.076)), -0.014, 0.014, body, chamfer=0.15
    )
    g.disc((u, -0.085, 0.0), 0.013, 0.036, "brass", 7)


def crossing(host):
    """Neither old billboard touched the cloth. Follow the actual two folds."""
    p = Kiln()
    for i, x, z, tint in ((4, -1.65, 3.484, "clay"), (5, 1.75, 3.568, "lagoon")):
        v, tri = host.arrays[i]
        mesh = site_xyz(v)[tri]
        q = front(p, x, 0.0, z)
        for s in (-1.0, 1.0):
            depth = cast(mesh.astype(float), x + s * 0.618, 0.0, 5.0)
            if not (z + 0.244 < depth < z + 0.728):
                raise ValueError("Catenary cloth moved")
            _needle(q, s, depth - z, tint)
        (_sun if i == 4 else _well)(q)
    return p


def _sail(g, phase, tint):
    # A bowed copper vane with a blue enamel centre, curved back above the
    # leading edge. Loft its section normal to the camber to avoid a thin fin.
    q = g.place(yaw=phase)
    a = np.linspace(0.0, 1.0, 17)
    spine = path((-0.03, 0.539), (-0.31, 0.58), (-0.644, 0.187), (-0.394, -0.153), n=len(a))
    along = np.gradient(spine, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = along[:, ::-1] * [1.0, -1.0]
    profile = np.array(
        (
            (-0.68, -0.98),
            (0.69, -0.98),
            (1.0, -0.536),
            (1.0, 0.314),
            (0.611, 0.88),
            (0.0, 1.0),
            (-0.611, 0.88),
            (-1.0, 0.371),
            (-1.0, -0.6),
        )
    )
    width = 0.093 * np.sin(a * np.pi) ** 0.78 + 0.014
    radius = 0.013 + 0.026 * np.sin(a * np.pi)
    # X-section basis (side,+Z) winds opposite to direction of travel.
    xy = spine[:, None] + side[:, None] * (width[:, None] * profile[::-1, 0])[..., None]
    shell = point(xy[:, :, 0], xy[:, :, 1], radius[:, None] * profile[::-1, 1])
    q.loft(shell, ["bronze" if i in (0, 1, 13, 14, 15) else tint for i in range(len(a) - 1)])
    q.tube(point(spine[:, 0], spine[:, 1], radius * 0.93), 0.0085, "brass", 6)
    q.tube(point(spine[:, 0], spine[:, 1], -radius * 0.93), 0.0085, "brass", 6)
    for start, end in (((-0.392, -0.138), (-0.205, -0.053)), ((-0.049, 0.542), (0.0, 0.559))):
        q.rod((*start, 0.0), (*end, 0.0), 0.017, "bronze", 7)


def pylon():
    """The suspended rain collector sits between the old horizontal stays."""
    p = Kiln()
    g = front(p, 0.778, 0.0, 3.425)
    for s in (-1.0, 1.0):
        a = 0.755 if s > 0.0 else -0.745
        g.rod((0.0, a, 0.0), (0.0, s * 0.281, 0.0), 0.023, "iron", 8)
        for y, r, h, c in (
            (a, 0.038, 0.087, "bronze"),
            (0.57 * s, 0.065, 0.05, "brass"),
            (0.324 * s, 0.046, 0.074, "bronze"),
        ):
            g.disc((0.0, y, 0.0), r, h, c, 10)
        u = g.place(yaw=90.0 - s * 90.0)
        for v in (-1.0, 1.0):
            x = 0.541 * v
            u.tube(
                path((0.0, 0.586, 0.0), (0.34 * v, 0.668, 0.0), (x, 0.264, 0.0), (x, 0.01, 0.0), n=19),
                0.014,
                "brass",
                7,
            )
            u.rod((x, 0.036, 0.0), (x, -0.036, 0.0), 0.023, "lagoon", 7)
        for a in (0.0, 180.0):
            q = u.place(pitch=a)
            seals.rivet(q, 0.0, 0.57, 0.024, 0.036, "blue", 10)
    _sail(g, 0.0, "lagoon")
    _sail(g, 180.0, "blue")
    # The suspended teardrop is glazed on both sides. The backs do not
    # share a coplanar cap. The original 56 mm drilled rails stay exposed.
    seals.loop(g, 0.0, 0.0, 0.0, 0.291, 0.028, "bronze", n=36, sides=8)
    g.rod((0.0, -0.291, 0.0), (0.0, 0.281, 0.0), 0.023, "iron", 7)
    for a in (0.0, 180.0):
        q = g.place(pitch=a)
        seals.drop(q, 0.0, 0.043, 0.036, 0.231, "lagoon")
        seals.drop(q, 0.0, -0.017, 0.081, 0.097, "slip", bead="bronze")
        q.disc((0.0, -0.044, 0.096), 0.03, 0.017, "brass", 8)
        for s in (-1.0, 1.0):
            seals.curve(q, ((0.0, -0.124), (s * 0.178, -0.266), (s * 0.307, -0.053)), 0.018, 0.022, "brass", 13)
    # The old clamp just below the flag used to touch its left edge.
    # Reinstate its contact through a split eye around the actual post.
    p.rod((0.082, 0.0, 2.95), (0.171, 0.0, 2.95), 0.028, "bronze", 9)
    p.rod((0.137, 0.0, 2.95), (0.264, 0.0, 2.681), 0.018, "bronze", 7)
    return p
