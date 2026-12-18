"""Inhabited floors over East Foundry's street-level workrooms.

Three masses on each side alter the amount of visible sky as the walker
moves. All upper windows are recessed into solid, sealed tenancies. No
occlusion card, duplicate facade or disconnected set beyond the party wall.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from .courtcity.fabric import pair, deck, panel, turn, rack, bend
from .harbour.metal import plate
from .stair_court_rig import STONE, TILE, IRON, cooler
from .windward.panes import window


@dataclass(frozen=True)
class Wing:
    left: float
    right: float
    street: float
    base: float
    roof: float
    floors: int
    bays: int
    form: str
    salt: int

    @property
    def width(self):
        return self.right - self.left

    @property
    def x(self):
        return 0.5 * (self.right + self.left)

    @property
    def height(self):
        return self.roof - self.base


BACK = 4.247


def district(c, side, base):
    if c.bath:
        if side > 0:
            data = (
                (-4.093, 2.278, 10.834, 1, 2, "gallery"),
                (2.883, 2.032, c.roof, 2, 3, "bay"),
                (8.67, 2.262, 12.961, 2, 3, "screens"),
            )
        else:
            data = (
                (-1.927, 2.144, 12.927, 2, 3, "screens"),
                (3.477, 2.333, 10.926, 1, 2, "gallery"),
                (8.67, 2.066, c.roof, 2, 2, "bay"),
            )
    elif side > 0:
        data = (
            (-3.643, 2.178, 11.337, 1, 2, "fan"),
            (1.223, 2.079, c.roof, 2, 2, "slant"),
            (8.67, 2.327, 13.826, 2, 3, "bars"),
        )
    else:
        data = (
            (-2.289, 2.306, c.roof, 2, 3, "bars"),
            (1.857, 2.112, 13.298, 2, 2, "fan"),
            (8.67, 2.246, 11.522, 1, 2, "slant"),
        )
    last = -8.67
    for i, (end, y, z, n, bays, drawing) in enumerate(data):
        yield Wing(last, end, y, base, z, n, bays, drawing, i * 7 + (1 if side > 0 else 4))
        last = end


def strips(p, w, h, slot):
    """A translucent-looking glow through open bent metal shades."""
    p.box(0.0, 0.0, 0.0, w, 0.123, h, p.graphite)
    p.box(0.0, -0.069, 0.0, w - 0.132, 0.077, h - 0.146, slot)
    for j in (-1, 1):
        p.box(0.0, -0.124, h * j * 0.132, w - 0.086, 0.056, 0.032, p.armour)


def rear(p, b, bath, k, w, h):
    """Closed rear party-wall panels with occasional domestic windows."""
    skin = STONE if bath else p.oxide if k % 4 == 2 else p.weathered
    a = p.moved(z=h * 0.5)
    panel(a, 0.0, -0.029, 0.0, w - 0.034, h - 0.092, 0.132, skin, 0.111)
    panel(a, 0.0, -0.092, -0.007, w - 0.194, h - 0.391, 0.107, p.timber if bath else p.graphite, 0.134)
    h0 = h - 0.913
    if k % 4 == 2:
        rack(a.moved(y=-0.154, z=0.037), w - 0.39, h0, 9, depth=0.107)
    elif k % 7 == 3:
        for q in pair(a, x=0.144 * w):
            q.box(0.0, -0.138, 0.0, 0.216 * w, 0.145, h0 + 0.146, p.blue if bath else p.oxide)
            q.box(0.0, -0.191, 0.0, 0.073 * w, 0.069, h0 - 0.102, p.brass if bath else p.armour)
            for j in (-1, 1):
                q.box(0.0, -0.142, j * 0.292 * h0, 0.274 * w, 0.199, 0.121, p.armour)
    else:
        window(a, 0.0, -0.172, 0.017, w - 0.414, h0, (5 * k + 3) % 16, k % 4)
        a.box(0.0, -0.163, h0 * 0.231, w - 0.323, 0.107, 0.072, p.brass if bath else p.steel)
        a.box(-0.112 * w, -0.169, 0.0, 0.06, 0.128, h0 + 0.207, p.timber if bath else p.armour)
        a.box(0.0, -0.197, -h0 * 0.5, w - 0.194, 0.22, 0.112, skin)
    a.box(-0.5 * w + 0.036, -0.106, 0.0, 0.071, 0.208, h, p.timber if bath else p.steel)


def foundry(p, w, h, k, form):
    """Exaggerated pressed reveals and sills in the cooler shadow of the works."""
    a = p.moved(z=h * 0.5)
    tint = p.blue if k % 4 == 1 else p.oxide if k % 3 == 0 else p.weathered
    panel(a, 0.0, -0.047, 0.003, w - 0.045, h - 0.087, 0.139, tint, 0.177)
    panel(a, 0.0, -0.122, 0.0, w - 0.283, h - 0.348, 0.123, p.graphite, 0.14)
    panel(a, 0.0, -0.171, 0.0, w - 0.379, h - 0.467, 0.107, IRON, 0.134)
    if form == "fan" and k % 3 != 1:
        # Exchange air just above the brow, away from the balconies.
        r = min((h - 0.981) * 0.441, w * 0.321)
        cooler(a.moved(y=-0.236), r, p.steel)
        if k % 3 == 0:
            strips(a.moved(y=-0.187, z=-0.594 * r - 0.497), w - 0.617, 0.25, p.lit)
    elif form == "bars" and k % 5 == 2:
        rack(a.moved(y=-0.269), w - 0.573, h - 0.882, 10, depth=0.219)
        for j in range(2):
            a.box((2 * j - 1) * w * 0.207, -0.334, 0.0, 0.099, 0.193, h - 0.803, p.steel)
    else:
        h0 = h - 0.846
        window(a, 0.0, -0.247, 0.041, w - 0.582, h0, (k * 5 + 8) % 16, k % 3)
        # Deep reveals touch the glazed surface but stay separate for UVs.
        for q in pair(a, x=0.5 * w - 0.259):
            q.box(0.0, -0.217, 0.047, 0.123, 0.247, h - 0.693, p.armour, cut=0.029)
        if k % 2:
            for q in pair(a, x=w * 0.131):
                q.box(0.0, -0.257, 0.041, 0.043, 0.127, h - 0.664, p.steel)
            a.box(0.0, -0.267, 0.253 * h, w - 0.476, 0.116, 0.099, p.armour)
        else:
            a.box(0.0, -0.27, 0.038, 0.087, 0.141, h0 + 0.144, p.steel)
            for j in range(3):
                t = turn(a, 0.0, -0.269, 0.5 * h0 - 0.121 - 0.138 * j, -16.0)
                t.box(0.0, 0.0, 0.0, w - 0.571, 0.239, 0.073, p.armour)
        a.box(0.0, -0.226, -0.5 * h0 + 0.011, w - 0.365, 0.307, 0.133, p.armour)
        if k % 3 == 1:
            a.box(0.0, -0.367, -0.5 * h0 - 0.028, 0.684 * w, 0.039, 0.033, p.cyan)
    # The separate vertical between bays stops at the next floor beam.
    a.box(0.5 * w - 0.028, -0.121, 0.0, 0.108, 0.301, h, p.graphite)
    a.box(0.5 * w - 0.024, -0.26, 0.0, 0.059, 0.066, h - 0.199, p.steel)
    for sign in (-1, 1):
        a.box(0.5 * w - 0.028, -0.144, sign * (h * 0.5 - 0.308), 0.204, 0.332, 0.147, tint)


def leaning(p, w, h, k, form):
    """A canted control room window and its folded steel lower knee."""
    # The recess leans out at the sill and returns under the coping.
    panel(p, 0.0, -0.039, h * 0.511, w - 0.042, h - 0.113, 0.172, p.oxide, 0.214)
    g = p.section(x=-0.463 * w)
    path = [
        (-0.087, h - 0.181),
        (-0.511, h - 0.361),
        (-0.583, 0.771),
        (-0.021, 0.12),
        (0.011, 0.12),
        (0.011, h - 0.183),
    ]
    plate(g, path, 0.0, 0.926 * w, p.graphite)
    length = math.hypot(h - 1.132, 0.072)
    slope = math.degrees(math.atan2(0.072, h - 1.132))
    q = turn(p, 0.0, -0.556, (h + 0.41) * 0.5, -slope)
    window(q, 0.0, -0.027, 0.0, w - 0.372, length - 0.179, (k * 3 + 6) % 16, 0)
    for a in pair(q, x=0.5 * w - 0.152):
        a.box(0.0, 0.0, 0.0, 0.144, 0.234, length + 0.253, p.armour, cut=0.037)
    q.box(0.103 * w, -0.036, 0.0, 0.079, 0.138, length + 0.061, p.steel)
    q.box(0.0, -0.041, 0.177 * length, w - 0.19, 0.127, 0.089, p.armour)
    for sign in (-1, 1):
        q.box(0.0, -0.034, sign * 0.5 * length, w - 0.091, 0.32, 0.233, p.armour, cut=0.042)
    q.box(0.0, -0.194, -0.491 * length, w - 0.568, 0.051, 0.047, p.lit if k % 2 else p.white)
    for a in pair(p, x=0.357 * w):
        a.beam((0.0, -0.047, 0.187), (0.0, -0.654, 0.84), 0.166, p.steel, 0.117)
        a.box(0.0, -0.111, 0.147, 0.244, 0.264, 0.153, p.graphite)


def thermal(p, w, h, k, form):
    """Salt-fired tile surrounds and an open arcade of fluted bronze."""
    a = p.moved(z=h * 0.5)
    panel(a, 0.0, -0.043, 0.0, w - 0.041, h - 0.103, 0.146, STONE, 0.192)
    panel(a, 0.0, -0.132, 0.04, w - 0.303, h - 0.366, 0.139, p.timber, 0.183)
    panel(a, 0.0, -0.189, 0.049, w - 0.381, h - 0.461, 0.092, p.blue if k % 3 else TILE, 0.139)
    h0 = h - 0.944
    window(a, 0.0, -0.264, 0.071, w - 0.587, h0, (5 * k + 11) % 16, k % 4)
    # Recess shadows, warm lantern reveals and a single off-centre sash.
    for b in pair(a, x=0.5 * w - 0.283):
        b.box(0.0, -0.202, 0.052, 0.091, 0.218, h - 0.672, p.timber)
        b.box(0.0, -0.306, 0.053, 0.023, 0.036, h - 0.777, p.brass)
    a.box(0.0, -0.227, -0.492 * h0 + 0.042, w - 0.465, 0.341, 0.111, p.timber, cut=0.037)
    a.box(0.0, -0.342, -0.5 * h0 + 0.061, w - 0.541, 0.122, 0.033, p.brass)
    a.box(0.138 * w, -0.263, 0.083, 0.043, 0.096, h0 + 0.209, p.timber)
    a.box(0.0, -0.267, 0.158 * h, w - 0.516, 0.103, 0.059, p.brass)
    if form == "screens":
        n = 5 + (k % 2) * 2
        for i in range(n):
            q = a.moved(x=(i + 0.5 - 0.5 * n) * (w - 0.574) / n, y=-0.317, yaw=18.0 + 7.0 * (k % 3))
            q.box(0.0, 0.0, 0.071, 0.043, 0.142, h0 + 0.192, p.timber)
            q.box(0.0, -0.062, -h0 * 0.145, 0.027, 0.047, 0.335 * h0, p.brass)
    else:
        pts = [
            (
                -0.5 * (w - 0.452) * math.cos(j * math.pi / 10),
                -0.29,
                0.241 * h + 0.143 * h * math.sin(j * math.pi / 10),
            )
            for j in range(11)
        ]
        bend(a, pts, 0.114, 0.076, p.timber, along=(0.0, 1.0, 0.0))
        for q in pair(a, x=0.5 * w - 0.209):
            q.box(0.0, -0.244, 0.162 * h, 0.067, 0.211, 0.211 * h, p.brass)
    col = a.moved(x=w * 0.5 - 0.051, y=-0.209)
    col.drum(0.0, 0.0, 0.0, 0.123, 0.129, h - 0.346, p.timber, 9)
    for s in (-1.0, 1.0):
        col.drum(0.0, 0.0, s * (h * 0.5 - 0.166), 0.159, 0.161, 0.202, p.brass, 10)
        col.box(0.0, 0.0, s * (h * 0.5 - 0.067), 0.307, 0.282, 0.134, STONE, cut=0.056)
    if k % 3 == 1:
        a.box(0.0, -0.322, -h0 * 0.5 - 0.024, w - 0.66, 0.117, 0.052, p.lit)


def transverse(p, b, bath):
    """Solid ends and a raised floor key where adjacent roofs step up."""
    width = BACK - b.street
    mid = 0.5 * (BACK + b.street)
    for i in (-1, 1):
        x = b.left if i < 0 else b.right
        if abs(x) < 8.6:
            continue
        a = p.moved(x=x, y=mid, z=b.base, yaw=i * 90.0)
        n = b.floors
        for j in range(n):
            rear(a.moved(z=j * b.height / n), b, bath, b.salt + j + 3, width, b.height / n)
        a.box(0.0, -0.079, 0.103, width + 0.111, 0.191, 0.193, p.armour)
        a.box(0.0, -0.092, b.height - 0.144, width + 0.109, 0.206, 0.191, p.brass if bath else p.steel)


def shell(p, c, b):
    """One connected, stackable terrace with full back and end elevations."""
    d = BACK - b.street
    mid = 0.5 * (BACK + b.street)
    h = b.height
    space = p.moved(x=b.x, y=mid, z=b.base)
    slot = TILE if c.bath else p.graphite
    space.box(0.0, 0.0, h * 0.5 - 0.057, b.width + 0.016, d, h - 0.069, slot, True)
    floor = h / b.floors
    for j in range(b.floors):
        z = j * floor
        stride = b.width / b.bays
        for k in range(b.bays):
            x = stride * (k + 0.5 - b.bays * 0.5)
            seed = b.salt + 5 * j + k
            q = space.moved(x=x, y=-d * 0.5, z=z)
            a = space.moved(x=x, y=d * 0.5, z=z, yaw=180.0)
            rear(a, b, c.bath, seed + 5, stride, floor)
            # Stagger bays, fan housings and domestic windows.
            front = thermal if c.bath else leaning if b.form == "slant" and j == b.floors - 1 else foundry
            front(q, stride, floor, seed, b.form)
        if j:
            deck(
                space,
                0.0,
                0.0,
                z - 0.151,
                b.width + 0.091,
                d + 0.415,
                0.263,
                p.timber if c.bath else p.armour,
                0.102,
                0.034,
                solid=True,
            )
            space.box(
                0.0,
                -d * 0.5 - 0.179,
                z + 0.081,
                b.width + 0.08,
                0.334,
                0.229,
                p.brass if c.bath else p.graphite,
            )
        space.box(0.0, -d * 0.5 - 0.222, z + 0.08, b.width, 0.317, 0.166, STONE if c.bath else p.steel)
    # The paired gutters remain inside the envelope even at the ends of the row.
    deck(space, 0.0, 0.0, b.height - 0.189, b.width + 0.271, d + 0.482, 0.189, slot, 0.134, 0.021, solid=True)
    space.box(0.0, 0.0, b.height - 0.153, b.width + 0.221, d + 0.519, 0.088, p.brass if c.bath else p.steel)
    space.box(
        0.0,
        -d * 0.5 - 0.221,
        b.height - 0.25,
        b.width + 0.141,
        0.232,
        0.156,
        p.timber if c.bath else p.armour,
    )
    transverse(p, b, c.bath)


def build(p, c, side, base):
    for b in district(c, side, base):
        shell(p, c, b)

        from . import stair_court_caps as caps

        caps.build(p, c, b, side)
