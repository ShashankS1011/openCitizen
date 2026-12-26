"""Choose and place roof clusters on the plain, retained buildings.

Only measured slab counts as roof: hatches, panels and aerials that belong to
the building stay where they are, and so does anything the city has put there
since. Homes get gardens, washing and a table; yards get plant and stores.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely as s

from .. import casings
from ..roofscape import landings
from .._walk_scene import rotation
from ...quarters.plan import Axis
from ...quarters.wards import unit
from ...walkin_survey import read_triangles
from . import PREFIX, SIZES, name

# Short name and whether the building has no parapet of its own.
HOSTS = {
    "cdi_interior_apartment_lobby_stairs_16m": ("lobby", True),
    "cdi3_interior_walkin_apartment_block_18m": ("walkup", True),
    "cdi3_interior_blackmarket_smuggler_den_18m": ("den", True),
    "cdi3_interior_corner_cafe_bakery_16m": ("bakery", True),
    "cdi_interior_tech_market_shop_16m": ("market", True),
    "cdi_interior_industrial_dive_diner_16m": ("diner", True),
    "cdi2_interior_bounty_armory_guild_16m": ("armoury", True),
    "cdi_interior_medbay_clinic_16m": ("clinic", True),
    "cdi_interior_city_cantina_bar_16m": ("cantina", False),
    "cg1_dispatch_control_interior_20m": ("dispatch", False),
    "cg1_sorting_warehouse_interior_44m": ("sorting", True),
    "cdi3_interior_concord_security_precinct_20m": ("precinct", True),
    "cdi3_interior_civic_data_archive_library_22m": ("archive", True),
    "cdi3_interior_starport_observation_lounge_24m": ("lounge", False),
}
# Share of working and of well-kept roofs in each district. The rest are homes.
USES = {
    "east_foundry": (0.70, 0.0),
    "maritime_harbor": (0.45, 0.10),
    "grand_starport": (0.50, 0.15),
    "neon_underworld": (0.35, 0.0),
    "hillside_oldtown": (0.10, 0.10),
    "midtown_residential": (0.10, 0.40),
    "capitol_civic": (0.10, 0.70),
}
PALETTES = {
    "home": (("hut", "washing", "beds", "corner", "tank"), ("hut", "garden", "corner", "stores", "tank"),
             ("hut", "pergola", "beds", "plant", "washing"), ("hut", "greenhouse", "corner", "washing", "mast"),
             ("tank", "washing", "stores", "corner", "beds"), ("hut", "pergola", "tank", "stores", "corner")),
    "work": (("plant", "tank", "stores", "mast"), ("skylights", "skylights", "plant", "stores"), ("plant", "skylights", "hut", "corner"),
             ("mast", "plant", "stores", "corner"), ("tank", "skylights", "stores", "plant")),
    "good": (("hut", "garden", "pergola", "corner"), ("hut", "greenhouse", "pergola", "beds"), ("hut", "garden", "skylights", "beds"),
             ("skylights", "pergola", "garden", "corner")),
}
HALL = ("skylights", "skylights", "plant", "skylights", "skylights", "tank", "hut", "skylights", "stores", "plant", "mast", "skylights")
RIM = ("hut", "tank", "plant", "stores", "mast")  # These stand back from the middle.
EDGE, GAP, HEAD = 0.62, 0.85, 6.0


@dataclass(frozen=True)
class Roof:
    host: str
    row: int
    pose: tuple
    z: float
    slab: s.Polygon
    clear: s.Polygon


@lru_cache(None)
def slabs(key, folders):
    path = casings.carrier(key, folders)
    if not path:
        return None
    t = read_triangles(path.read_bytes())
    found = max(landings(t), key=lambda r: (r[1].area > 90.0, r[0], r[1].area), default=None)
    if found is None:
        return None
    z, clear = found
    cross = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    flat = (np.ptp(t[:, :, 2], axis=1) < 0.0015) & (cross[:, 2] > 0.08) & (abs(t[:, 0, 2] - z) < 0.002)
    slab = s.union_all(s.polygons(t[flat, :, :2]), grid_size=0.002)
    slab = max(s.get_parts(slab), key=lambda p: p.area)
    return z, s.Polygon(slab.exterior), clear


def _above(d, j, level, area):
    """Plan of the triangles of a large part which pass over this roof."""
    key, row = d.rows[j]
    t = _solid(str(d.files[key]))
    if key in d.calibrated:
        t = t * d.calibrated[key]
    t = t * (row[8] if len(row) == 9 else 1.0) @ rotation(row) + np.asarray(row[2:5], float)
    x0, y0, x1, y1 = area.bounds
    lo, hi = t.min(1), t.max(1)
    near = (hi[:, 2] > level + 0.02) & (lo[:, 2] < level + HEAD)
    near &= (lo[:, 0] < x1) & (hi[:, 0] > x0) & (lo[:, 1] < y1) & (hi[:, 1] > y0)
    if not near.any():
        return None
    return s.union_all(s.convex_hull(s.multipoints(t[near][:, :, :2] + np.array([[0, 0], [0, 0.002], [0.002, 0]]))), grid_size=0.002)


@lru_cache(512)
def _solid(path):
    return read_triangles(Path(path).read_bytes())


def roofs(district, folders):
    """Measured roofs of the whole city, less everything that stands on them."""
    d = district
    for i, (key, row) in enumerate(d.rows):
        if key not in HOSTS or any(row[6:8]) or (len(row) == 9 and row[8] != 1.0):
            continue
        found = slabs(key, folders)
        if found is None:
            continue
        z, slab, clear = found
        axis = Axis(row[2], row[3], row[5])
        area = axis.global_geometry(slab)
        level = row[4] + z
        blocks = []
        for j in d.tree.query(area, predicate="intersects"):
            if j == i or d.top[j] < level + 0.02 or d.bottom[j] > level + HEAD:
                continue
            shape = d.tree.geometries[j]
            if shape.area > 60.0:  # Ground tiles and bridges fill little of their box.
                shape = _above(d, j, level, area)
                if shape is None:
                    continue
            blocks.append(axis.local_geometry(shape).buffer(0.35))
        for j in casings.overhead().query(area, predicate="intersects"):
            blocks.append(axis.local_geometry(casings.overhead().geometries[j]))
        if blocks:
            clear = clear.difference(s.union_all(blocks))
        if clear.is_empty:
            continue
        clear = max(s.get_parts(clear), key=lambda p: p.area)
        yield Roof(key, i, (row[2], row[3], row[4], row[5]), z, slab, clear)


def pack(roof, roles, seed):
    """Greedy: rim pieces against the parapet, living space in the open."""
    free = roof.clear.buffer(-EDGE, join_style="mitre")
    centre = np.array(roof.slab.centroid.coords[0])
    taken, chosen = [], []
    x0, y0, x1, y1 = free.bounds if not free.is_empty else (0, 0, 0, 0)
    xs, ys = np.arange(x0, x1, 0.45), np.arange(y0, y1, 0.45)
    if not len(xs) or not len(ys):
        return []
    grid = np.array(np.meshgrid(xs, ys)).reshape(2, -1).T
    room = free
    for n, role in enumerate(roles):
        w, d, _ = SIZES[role]
        best = None
        s.prepare(room)
        for turn in (0.0, 90.0, 180.0, 270.0):
            a, b = (w, d) if turn % 180 == 0 else (d, w)
            p = grid
            inside = s.covers(room, s.box(p[:, 0] - a / 2, p[:, 1] - b / 2, p[:, 0] + a / 2, p[:, 1] + b / 2))
            p = p[inside]
            if not len(p):
                continue
            off = p - centre
            far = np.hypot(*off.T)
            front = np.radians(turn - 90.0)
            looks = -(off[:, 0] * np.cos(front) + off[:, 1] * np.sin(front)) / np.maximum(far, 0.5)
            score = (far if role in RIM else -0.45 * far) + 1.7 * looks
            if taken:
                near = np.min([s.distance(s.points(p), t) for t in taken], axis=0)
                score = score - 0.35 * near  # Together, not scattered.
            score += 1.6 * np.random.default_rng([int(seed), n, int(turn)]).random(len(p))
            k = int(np.argmax(score))
            if best is None or score[k] > best[0]:
                best = (float(score[k]), role, float(p[k, 0]), float(p[k, 1]), turn, s.box(p[k, 0] - a / 2, p[k, 1] - b / 2, p[k, 0] + a / 2, p[k, 1] + b / 2))
        if best is None:
            continue
        chosen.append(best[1:5])
        taken.append(best[5])
        room = room.difference(best[5].buffer(GAP, join_style="mitre"))
        if sum(t.area for t in taken) > (0.46 if roof.clear.area < 700.0 else 0.2) * roof.clear.area:
            break
    return chosen


def compose(found, zone):
    """Yield (key, pose) for every roof, and the edges that have to be built."""
    poses, edges, tally = [], {}, Counter()
    near = defaultdict(list)
    for r in found:
        x, y, z, yaw = r.pose
        work, good = USES.get(zone(x, y), (0.25, 0.1))
        if HOSTS[r.host][0] in ("den", "armoury", "diner", "dispatch"):
            work, good = work + 0.25, 0.0
        u = unit(r.row, "use")
        group = "work" if u < work else "good" if u > 1.0 - good else "home"
        options = list(PALETTES[group])
        # The neighbour's roof should not have the same set.
        cell = (int(x // 60), int(y // 60))
        used = Counter(k for i in (-1, 0, 1) for j in (-1, 0, 1) for k in near[cell[0] + i, cell[1] + j])
        roles = min(options, key=lambda o: (used[o], unit(r.row, o)))
        near[cell].append(roles)
        if r.clear.area > 700.0:
            roles = HALL[int(unit(r.row, "hall") * 3) :]
        elif r.clear.area > 340.0:
            roles = (*roles, *options[(options.index(roles) + 1) % len(options)][1:3])
        axis = Axis(x, y, yaw)
        short, bare = HOSTS[r.host]
        if bare:
            v = int(unit(r.row, "edge") * 2)
            key = f"{PREFIX}edge_{short}_{'ab'[v]}"
            edges[key] = (r.host, v)
            poses.append([key, [round(x, 4), round(y, 4), round(z + r.z, 4), round(yaw, 4)]])
            tally["edge"] += 1
        for role, u, v, turn in pack(r, roles, r.row):
            f = axis.subframe(u, v, turn)
            poses.append([name(role), [round(f.x, 4), round(f.y, 4), round(z + r.z, 4), round((f.angle + 180.0) % 360.0 - 180.0, 4)]])
            tally[role] += 1
    return poses, edges, dict(tally)
