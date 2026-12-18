"""Exterior seating checks, including the existing Medina fittings.

All measurements use the installed street in site metres. The old six-value
rows, scaled and rotated nine-value rows, loose prop calibration and later
Rain House edits follow the same source survey as the original craft pass.
New fittings use oriented boxes enclosing complete GLB triangles. Check
each against the actual neighbouring triangles and continuous walk segments.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from itertools import product
import json
from math import floor

import numpy as np

from ..kharis_craft import build as craft, homes, survey
from ..rain_house import plan as rain
from ..medina_survey import ROOT
from ....world.orbital_decks.clearance import intersects
from ....world.orbital_decks.deck_survey import corners, mesh
from .clay import turn


SIGNS = np.asarray(list(product((-1., 1.), repeat=3)))
# Extra room for a later pass on the original blades and lettering.
CRAFT_GAP = .082
STRUCTURE_GAP = .012
BODY = .49
HEAD = 2.19


def _cells(lo, hi, size=8.):
    for x in range(floor(lo[0]/size), floor(hi[0]/size)+1):
        for y in range(floor(lo[1]/size), floor(hi[1]/size)+1):
            yield (x, y)


class Index:
    """XY buckets, followed by exact 3D overlap. Also handles long bridges."""
    def __init__(self):
        self.data = defaultdict(list)

    def add(self, index, lo, hi):
        for key in _cells(lo, hi):
            self.data[key].append((index, *lo, *hi))

    def find(self, lo, hi):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        return sorted({k for key in _cells(lo, hi)
                       for k, a, b, c, d, e, f in self.data.get(key, ())
                       if x0 <= d and y0 <= e and z0 <= f and a <= x1 and b <= y1 and c <= z1})


def rotation(r):
    a = turn(r[5])
    if len(r)==9:
        if r[6]:
            a = a @ turn(r[6], 1)
        if r[7]:
            a = a @ turn(r[7], 0)
        a = a*np.asarray(r[8])
    return a


def _bounds(t):
    return t.min(axis=(0, 1)), t.max(axis=(0, 1))


def _boxes(path):
    """Partition overhanging and arched work into tight local envelopes.
    The boxes enclose whole faces instead of sampling individual points.
    """
    t = mesh(path)
    name = path.stem[5:]
    mid = np.mean(t, axis=1)
    x, y, z = mid.T
    if name == "synth":
        key = (np.searchsorted([-1.13, -.36, .732, 1.159], x)+
               5*np.searchsorted([-.91, -.593, -.413, -.087], y)+
               25*np.searchsorted([1.037, 1.743, 2.043], z))
    elif name == "cord":
        key = (np.searchsorted([-1.352, -.32, .312, 1.351], x)+
               5*np.searchsorted([-.531, .534], y)+15*(z > 1.66))
    elif name == "turn":
        key = (np.searchsorted([-1.33, -.825, -.41, .41, .825, 1.33], x)+
               7*np.searchsorted([.742, .83, .944], t[:, :, 2].min(1)))
    elif name in ("tidal", "sand"):
        clear = np.abs(t[:, :, 0]).min(1)
        key = (x >= 0).astype(int)+2*np.searchsorted([.56, .86, .961, 1.043], clear) + 10*(z > 1.899)
    elif name in ("sail", "blue_sail", "lath"):
        key = np.searchsorted([.38, .744, .85, 1.02], y)+5*(z > 2.187)
    elif name in ("gale", "coil", "veil"):
        key = (x >= 0).astype(int)+2*(y > 0)+4*(z > 2.23)
    else:
        return np.array([_bounds(t)], dtype=float)
    return np.asarray([_bounds(t[key==k]) for k in np.unique(key)], dtype=float)


def _routes(scene, units, guild):
    """Pedestrian and spawn envelopes. Include doorways and all approach
    paths. Widths describe the whole street. Protect the moving bodies on
    the authored centre lines, and the full opening at each entrance.
    """
    def walk(nodes):
        for a, b in zip(nodes, nodes[1:]):
            yield a, b, BODY, HEAD

    for source in (scene, guild):
        for path in source["walk_paths"]:
            yield from walk(path["points"])
            if path.get("closed"):
                yield from walk([path["points"][-1], path["points"][0]])
        for mark in (*source["player_spots"].values(), *source["npc_spots"]):
            yield mark["point"], mark["point"], .60, HEAD+.09
    for entry in (*units.values(), *guild["full_shells"]):
        if entry.get("street_route"):
            yield from walk(entry["street_route"])
        if entry.get("street_sidewalk_spawn"):
            x = entry["street_sidewalk_spawn"]
            yield x, x, .53, HEAD
        door = entry.get("flush_street_doorway")
        if door and door.get("world_pos"):
            x = np.asarray(door["world_pos"])
            normal = np.asarray(door["world_normal"])
            yield x-.2*normal, x+.48*normal, .5*door.get("width_m", 2.64), door.get("height_m", 2.64)


def _slab(a, b, lo, hi):
    """Inclusive segment vs all expanded local boxes, including a==b."""
    delta = np.asarray(b)-a
    fixed = np.abs(delta) < 1.e-10
    inverse = 1./np.where(fixed, 1., delta)
    p, q = (lo-a)*inverse, (hi-a)*inverse
    first = np.max(np.where(fixed, 0., np.minimum(p, q)), axis=1)
    last = np.min(np.where(fixed, 1., np.maximum(p, q)), axis=1)
    miss = np.any(fixed & ((a < lo) | (a > hi)), axis=1)
    return bool(np.any(~miss & (np.maximum(first, 0.) <= np.minimum(last, 1.))))


def _exclusions(scene):
    for q in scene["clear_boxes"]:
        # Keep both authored and yaw-expanded envelopes clear.
        centre = np.asarray(q["centre"])
        size = np.abs(turn(q["yaw_deg"])) @ q["extent"]
        yield np.minimum(centre-size, q["min"]), np.maximum(centre+size, q["max"])
    for pad in scene["pads"]:
        centre = np.asarray(pad["centre"])
        size = np.asarray([*pad["size_m"], 0.])*.5
        radius = np.abs(turn(pad.get("yaw_deg", 0.))) @ size
        yield centre-radius, centre+radius+[0., 0., pad["clear_height_m"]]


@lru_cache(48)
def _record(path):
    t = mesh(path)
    return t, t.min(axis=1), t.max(axis=1)


# These additional Medina modules are scaled by ASpaceSite. The shared
# deck survey already applies the other common loose prop calibrations.
RAIL = (1., .90, .86)
SCALES = {
    "mk_safety_rail_4m": RAIL,
    "mku_battered_concrete_bollard_row_4m": (1., .72, .82),
    "mkst_low_path_bollard_cluster_4m": (1., .82, .78),
    "mkh_deployable_cover_barricade": (.76, .72, .73),
    "fs_crate_cluster_a": (.86, .86, .84),
    "sh2_scrap_cargo_stack": (.85, .85, .82),
}


def _calibrated(pid, row, bottom):
    if pid not in SCALES:
        return row
    a = row[8] if len(row) == 9 else 1.
    scale = 1. if a > 1.05 else a
    result = list(row) if len(row)==9 else [*row, 0., 0., 1.]
    result[8] = tuple(k*scale for k in SCALES[pid])
    if abs(bottom) > .005:
        result[4] += bottom*(scale-result[8][2])
    return result


def _sockets(rows, names):
    path = ROOT/"Content/Animation/SmartObjects/prop_interaction_registry.json"
    data = {part["part_id"]:part["slots"] for part in json.loads(path.read_text())["props"]}
    for r in rows:
        if names[r[0]] not in data:
            continue
        matrix = rotation(r)
        for seat in data[names[r[0]]]:
            origin = r[2:5]
            stand = matrix @ seat["entry_stand_local_m"]+origin
            yield stand, stand, .46, HEAD
            hand = seat.get("hand_ik_target_local_m")
            if hand is not None:
                target = matrix @ hand+origin
                yield stand+[0., 0., 1.08], target, .18, .245


class Street:
    """A read-only copy of the live site. Only newly accepted work is added."""
    def __init__(self, directory, names, prior=None):
        base, units, _ = homes.catalog()
        guild = json.loads(rain.DATA.read_text())
        street = survey.survey()
        self.ids = list(street.ids)
        self.files = list(street.files)
        bounds = [corners(p)[0] for p in self.files]
        bottom = [float(np.min(q[:, 2])) for q in bounds]
        self.rows = [_calibrated(self.ids[r[0]], r, bottom[r[0]]) for r in street.rows]
        self.paths = Index()
        self.routes = list(_routes(base, units, guild))
        self.routes.extend(_sockets(self.rows, self.ids))
        for i, (a, b, r, h) in enumerate(self.routes):
            self.paths.add(i, np.minimum(a, b)-[r, r, .077], np.maximum(a, b)+[r, r, h])
        self.reserved = list(_exclusions(base))
        self.parts = {name:directory/("kw01_"+name+".glb") for name in names}
        self.boxes = {name:_boxes(path) for name, path in self.parts.items()}
        self.solid = Index()
        for i, (lo, hi) in enumerate(zip(*survey.extents(self.rows, bounds))):
            self.solid.add(i, lo, hi)
        plan = json.loads(craft.OUT.read_text()) if prior is None else prior
        first = len(self.files)
        files = [craft.KIT/(name+".glb") for name in plan["block_part_ids"]]
        draws = plan["instances"]
        lo, hi = survey.extents(draws, [corners(p)[0] for p in files])
        self.files.extend(files)
        self.ids.extend(plan["block_part_ids"])
        for r, a, b in zip(draws, lo, hi):
            self.solid.add(len(self.rows), a-CRAFT_GAP, b+CRAFT_GAP)
            self.rows.append([r[0]+first, *r[1:]])
        # Local vendor panels are added by ASpaceSite after row resolution.
        # Test all three styles at every cart so a later ordering change is safe.
        slot = self.ids.index("mkst_street_food_synth_cart_3m")
        carts = [r for r in street.rows if r[0] == slot]
        for k in range(3):
            label = f"pp01_cart_{k}"
            model = len(self.files)
            file = craft.KIT.parent/"public_places"/(label+".glb")
            self.files.append(file)
            self.ids.append(label)
            draws = [[0, *r[1:]] for r in carts]
            for r, (a, b) in zip(draws, zip(*survey.extents(draws, [corners(file)[0]]))):
                self.solid.add(len(self.rows), a-CRAFT_GAP, b+CRAFT_GAP)
                self.rows.append([model, *r[1:]])
        self.index = {}
        for name, path in self.parts.items():
            self.index[name] = len(self.files)
            self.files.append(path)
            self.ids.append("kw01_"+name)

    def _blocked(self, index, centre, matrix, scale, boxes, vertices):
        r = self.rows[index]
        pid = self.ids[r[0]]
        gap = CRAFT_GAP if pid.startswith("kh01_") else STRUCTURE_GAP
        if pid.startswith("pp01_cart_"):
            gap = .043
        obstacle = rotation(r)
        # Broad-phase the envelope against cached local triangle bounds.
        distance = np.asarray(r[2:5])-centre
        change = np.linalg.inv(obstacle)
        package = (vertices-distance) @ change.T
        margin = gap*np.linalg.norm(change, ord=1, axis=1)
        lo, hi = package.min(0)-margin, package.max(0)+margin
        tri, a, b = _record(self.files[r[0]])
        ok = ((a[:, 0] < hi[0]) & (a[:, 1] < hi[1]) & (a[:, 2] < hi[2]) &
              (b[:, 0] > lo[0]) & (b[:, 1] > lo[1]) & (b[:, 2] > lo[2]))
        if not np.any(ok):
            return False
        # Surviving triangles are in the new fixture's local space.
        t = (tri[ok] @ obstacle.T + distance) @ matrix
        return any(intersects(t, p-gap/scale, q+gap/scale) for p, q in boxes)

    def consider(self, mount, *, add=True):
        """Return the reason for a rejection. No state changes on a miss."""
        i, name, pose, scale = mount
        centre = np.asarray(pose[:3])
        axes = turn(pose[3])
        matrix = axes/scale
        boxes = self.boxes[name]
        bounds = np.asarray([boxes[:, 0].min(0), boxes[:, 1].max(0)])
        vertices = (bounds.mean(0)+SIGNS*(bounds[1]-bounds[0])*.5) @ axes.T*scale
        lo, hi = vertices.min(0)+centre, vertices.max(0)+centre
        if any(np.all(a < hi) and np.all(b > lo) for a, b in self.reserved):
            return "reservation"
        for j in self.paths.find(lo, hi):
            a, b, radius, h = self.routes[j]
            start, end = (a-centre) @ matrix, (b-centre) @ matrix
            bottom = np.asarray([radius, radius, h])/scale
            top = np.asarray([radius, radius, .077])/scale
            if _slab(start, end, boxes[:, 0]-bottom, boxes[:, 1]+top):
                # Tapered reveals can straddle a corner with their bounding
                # box. Confirm against actual triangles and a conservative
                # prism enclosing the full segment before accepting one.
                low = np.minimum(start, end)-bottom
                high = np.maximum(start, end)+top
                if intersects(mesh(self.parts[name]), low, high):
                    return "walk"
        for j in self.solid.find(lo-STRUCTURE_GAP, hi+STRUCTURE_GAP):
            if j != i and self._blocked(j, centre, matrix, scale, boxes, vertices):
                return f"{j} {self.ids[self.rows[j][0]]}"
        if add:
            self.solid.add(len(self.rows), lo, hi)
            self.rows.append([self.index[name], 0, *pose, 0., 0., scale])
        return ""
