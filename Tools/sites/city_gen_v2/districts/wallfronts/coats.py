"""Upper walls of the plain corner buildings that recur all over the city.

Each of these types is one box with up to three bare sides. Coats are set out
from the centre of such a side, at the pose of the building, between the
ground storey and the eaves. The roof itself belongs to another pass.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import json

import numpy as np
import shapely as s

from ...quarters import existing, renewal, survey
from ...quarters.plan import Axis
from ...quarters.wards import local, unit
from ...urban_blocks.verify.geometry import matrix
from .. import _walk_scene as scene
from ..rainwalk import clearance
from . import anchors, flanks, halls, storeys
from .layout import Frontage

# Coats that suit the skin of each type. Low types, and those that already have
# windows upstairs, list the trades of their ground storey instead.
BOXES = {
    "cdi_interior_apartment_lobby_stairs_16m": (("living_chalk", "living_teak", "service_chalk"), ()),
    "cdi3_interior_walkin_apartment_block_18m": (("living_teak", "living_chalk"), ()),
    "cdi3_interior_blackmarket_smuggler_den_18m": (("working_rust", "service_blue", "working_slate"), ()),
    "cdi3_interior_corner_cafe_bakery_16m": (("living_teak", "living_chalk"), ()),
    "cdi_interior_tech_market_shop_16m": ((), ("cooling", "gallery", "civic")),
    "cdi_interior_industrial_dive_diner_16m": ((), ("breaker", "homes", "freight")),
    "cdi2_interior_bounty_armory_guild_16m": (("working_slate", "service_blue"), ()),
    "cdi_interior_medbay_clinic_16m": ((), ("gallery", "civic")),
    "cdi_interior_city_cantina_bar_16m": (("living_teak", "service_chalk", "working_rust"), ()),
    "cdi2_interior_ship_parts_garage_20m": ((), ("workshop", "breaker")),
    "cg1_dispatch_control_interior_20m": ((), ("freight", "cooling")),
    "cdi3_harbor_maritime_guildhouse_28m": (("service_blue", "living_chalk"), ()),
    "cg1_sorting_warehouse_interior_44m": (("hall_slate",), ()),
}
# The ribbed warehouse has bays of its own, drawn from the ground up.
FLANK = "st2_cargo_customs_warehouse_28m"
# Skins of those types that carry an upper coat but no part at street level.
HIGH = anchors.FINISHES | {"CG1_harbor_port_int_wall"}
TALL = {"cg1_sorting_warehouse_interior_44m"}
BASE = 4.36             # Just over the tallest ground part on its usual foot.
STEP = storeys.HEIGHT+.12
GAP = 2.0               # A nearer neighbour hides the whole drawing.
REACH = anchors.EAVES+.05


@dataclass(frozen=True)
class Coat:
    index: int
    bid: int
    mount: str
    source: tuple
    zone: str
    trade: str
    angle: float
    tier: int
    column: int
    columns: int
    size: tuple
    pose: tuple
    distance: float | None      # To the nearest walk in front, if any is near.
    kind = "facade"

    def volumes(self):
        x, y, z, yaw = self.pose
        half = .5*self.size[0]
        yield Axis(x, y, yaw).box(-half, -REACH, half, anchors.SEAT), z, z+self.size[1]


def _slab(triangles, low, high):
    """Triangles whose own extent meets an axis-aligned volume."""
    a, b = triangles.min(1), triangles.max(1)
    return ((a < high) & (b > low)).all(1)


def measure(key):
    part = flanks if key == FLANK else halls if key in TALL else storeys
    return part.WIDTH, part.HEIGHT


def tiers(assets, key):
    """Free positions on one type: angle, tier, column, columns, x, depth, foot."""
    parts = clearance.parts(assets, key)
    for path in parts:
        assets.watch(path)
    names, visual = zip(*((n, t) for n, t in anchors._groups(parts[0]) if len(t)))
    finish = np.repeat([n in HIGH for n in names], [len(t) for t in visual])
    triangles = np.concatenate(visual)
    solid = np.concatenate([t for p in parts[1:] for t in existing.meshes(p)] or [np.empty((0, 3, 3))])
    width, height = measure(key)
    half = .5*width
    found = []
    for angle in (90., 180., 270., 0.):
        turn = matrix(-angle)
        t, body = triangles@turn, solid@turn
        normal = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
        size = np.linalg.norm(normal, axis=1)
        face = finish & (normal[:, 1] < -.9999*size) & (size > .5) & (t[:, 0, 1] < 0.)
        areas = defaultdict(float)
        for d, a in zip(-t[face][:, 0, 1].round(3), size[face]):
            areas[d] += .5*a
        if not areas:
            continue
        depth = max(areas, key=lambda d: (areas[d], d))
        wall = t[face & (abs(t[:, 0, 1]+depth) < .002)].reshape(-1, 3)
        centre, room = .5*(wall[:, 0].min()+wall[:, 0].max()), np.ptp(wall[:, 0])
        columns = int((room-.15)//width)
        if not columns or columns == 1 and room < width+.15:
            continue
        # Drawings meet when little is left over. Otherwise they stand apart.
        rest = (room-columns*width)/(columns+1)
        step = width+(rest if rest > .9 else .01)
        for tier in range(1 if key in TALL else 2):
            z = BASE+tier*STEP
            for column in range(columns):
                x = round(centre+(column-.5*(columns-1))*step, 3)
                low = np.array([x-half, -depth-anchors.EAVES, z])
                high = np.array([x+half, -depth-.006, z+height])
                if _slab(t, low, high).any() or len(body) and _slab(body, low, high).any():
                    continue
                # The wall has to exist behind every rib, with no opening in it.
                skin = t[_slab(t, np.array([x-half, -depth-.004, z]), np.array([x+half, -depth+.004, z+height])) & finish]
                if _cover(skin, x-half, x+half, z, z+height) >= .985:
                    found.append((angle, tier, column, columns, x, depth, round(z, 3)))
    return found


def ribs(assets, key):
    """Bays between the ribs of the warehouse, and the middle of its closed gable."""
    parts = clearance.parts(assets, key)
    for path in parts:
        assets.watch(path)
    t = np.concatenate([t for _, t in anchors._groups(parts[0]) if len(t)])
    solid = np.concatenate([t for p in parts[1:] for t in existing.meshes(p)] or [np.empty((0, 3, 3))])
    found = []
    # The street side has its doors, meters and lamps already.
    for angle, seats, skin in ((180., flanks.CENTRES, 8.8), (90., (0.,), 13.654)):
        turn = matrix(-angle)
        view, body = t@turn, solid@turn
        half, foot = .5*flanks.WIDTH, flanks.GABLE if angle == 90. else flanks.FOOT
        for column, x in enumerate(seats):
            def meets(near, far, mesh):
                low, high = np.array([x-half, -skin-far, foot]), np.array([x+half, -skin-near, foot+flanks.HEIGHT])
                return mesh[_slab(mesh, low, high)] if len(mesh) else mesh
            # Some bays carry thin sheeting already. Stand in front of it.
            proud = meets(.002, .16, view)
            depth = skin+(max(0., -skin-proud[:, :, 1].min()) if len(proud) else 0.)
            if depth > skin+.16 or len(meets(depth-skin+.006, depth-skin+anchors.EAVES, view)) \
                    or len(meets(depth-skin+.04, depth-skin+anchors.EAVES, body)):
                continue
            found.append((angle, 0, column, len(seats), x, round(depth, 3), foot))
    return found


def _cover(t, x0, x1, z0, z1):
    flat = s.polygons(t[:, :, (0, 2)])
    flat = flat[s.area(flat) > 1.e-6]
    if not len(flat):
        return 0.
    box = s.box(x0, z0, x1, z1)
    return s.area(s.intersection(s.union_all(flat), box))/s.area(box)


def propose(assets, data, routes=()):
    """Every coat that fits on a retained, unscaled building of the listed types."""
    geometry = json.loads(survey.GEOMETRY.read_bytes())
    plots = {r["block_id"]: (r["district"], r["z"]) for r in survey.chunks(geometry, "terraces")}
    frontage = Frontage(geometry, data, routes)
    active = assets.city()
    start = active["counts"]["procedural_ground_chunks"]
    stop = start+active["stage3_buildings_alleys_report"]["total_buildings"]
    catalog = renewal.load()
    omit = {r[0] for r in data["renewal"]["rows"]}
    factors = scene.calibration(assets)
    del geometry
    free = {}
    out = []
    for key, row, tag in scene.retained(assets, omit, data["concourse_floors"], data.get("span_refits", ()),
                                        data.get("fixture_refits", ())):
        if key != FLANK and not BOXES.get(key, ((),))[0] or not tag.startswith("base[") or len(row) != 6 or key in factors:
            continue
        i = int(tag[5:-1])
        if not start <= i < stop:
            continue
        if key not in free:
            free[key] = (ribs if key == FLANK else tiers)(assets, key)
        bid = catalog.block(i)
        zone, _ = plots[bid]
        x, y, z, yaw = row[2:]
        trade = local(zone, bid, x, y).trade
        for angle, tier, column, columns, u, depth, base in free[key]:
            a, b = Axis(0., 0., angle).xy(u, -depth)
            face = Axis(x, y, yaw).subframe(a, b, angle)
            near = frontage.nearest(face.x, face.y, face.angle, z, measure(key)[0])
            pose = tuple(round(q, 6) for q in (face.x, face.y, z+base, face.angle % 360.))
            out.append(Coat(i, bid, key, tuple(row[2:]), zone, trade, angle, tier,
                            column, columns, measure(key), pose, near))
    return out


def shaded(assets, data, fits, factors):
    """Coats that would only face the wall of a close neighbour."""
    if not fits:
        return {}
    keys = data["block_part_ids"]
    rows = [(k, r) for k, r, _ in scene.retained(
        assets, {r[0] for r in data["renewal"]["rows"]}, data["concourse_floors"], data.get("span_refits", ()),
        data.get("fixture_refits", ()))]
    rows.extend((keys[r[0]], r) for r in data["instances"] if not r[1])
    spans = {k: clearance.envelope(assets, k, factors) for k in {k for k, _ in rows}}
    tall = {k for k, b in spans.items() if min(b[3:]-b[:3]) > 4.5 and max(b[3:5]-b[:2]) < 90.}
    rows = [q for q in rows if q[0] in tall]
    plans, low, high = survey.obbs(rows, spans)
    strips = [Axis(q.pose[0], q.pose[1], q.pose[3]).box(-.5*q.size[0], -GAP, .5*q.size[0], .1-GAP) for q in fits]
    a, b = s.STRtree(plans).query(strips, predicate="intersects")
    near = defaultdict(list)
    for i, j in zip(a, b):
        # The apron of the ribbed shed reaches out over its own gable.
        if fits[i].mount == FLANK and rows[j][0] == FLANK and tuple(rows[j][1][2:6]) == fits[i].source[:4]:
            continue
        if low[j] < fits[i].pose[2]+1. and high[j] > fits[i].pose[2]+2.:
            near[i].append(plans[j])
    return {i: "close neighbour" for i, v in sorted(near.items())
            if s.area(s.intersection(s.union_all(v), strips[i])) > .5*s.area(strips[i])}


GROUND = {"living_teak": "homes", "living_chalk": "quayside", "working_slate": "workshop",
          "working_rust": "breaker", "service_blue": "footing", "service_chalk": "civic",
          "hall_slate": "freight"}


def design(key, bid, index, angle):
    """Upper drawing and ground trade of one wall. One wall is never mixed.

    Sides match round a building. The rear may take the next of its looks, so
    plant and repair shops turn up behind houses. Neighbours on a block differ.
    """
    upper, ground = BOXES[key]
    k = int(3*unit(bid, "coat"))+index
    if not upper:
        return None, ground[k % len(ground)]
    name = upper[(k+(angle == 180.)) % len(upper)]
    return name, GROUND[name]


def select(fits, blocked):
    """Whole mirrored rows on walls that people pass. An upper tier never hangs alone."""
    rows = defaultdict(dict)
    # The long sheds show across whole yards, not only from the nearest walk.
    passed = {(q.index, q.angle) for q in fits if q.distance is not None or q.mount == FLANK}
    for i, q in enumerate(fits):
        if i not in blocked and (q.index, q.angle) in passed:
            rows[q.index, q.angle, q.tier][q.column] = i
    # Keep a drawing only with its partner about the middle of the wall.
    for seat, row in sorted(rows.items(), key=lambda r: r[0]):
        last = fits[next(iter(row.values()))].columns-1
        below = rows.get((*seat[:2], seat[2]-1)) if seat[2] else row
        rows[seat] = {c: i for c, i in row.items() if last-c in row and c in (below or ())}
    out = []
    for i, q in enumerate(fits):
        if i not in rows.get((q.index, q.angle, q.tier), {}).values():
            continue
        if q.mount == FLANK:
            finish = "rust" if unit(q.bid, "flank") < .4 else "slate"
            kind = "glass" if q.columns == 1 else flanks.drawing(q.index, q.column)
            out.append((i, f"flank{kind}_{finish}"))
            continue
        name, _ = design(q.mount, q.bid, q.index, q.angle)
        if q.tier and name.startswith("service"):
            name = "living_chalk"           # Plant keeps to one storey.
        if q.mount in TALL and q.columns == 3 and q.column == 1:
            name = "plant_slate"
        out.append((i, name))
    return out
