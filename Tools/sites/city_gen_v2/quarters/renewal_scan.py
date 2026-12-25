"""Recover absolute support relations for the unmodified Meridian NEXT v9 plan.

Regenerate the small survey when rebuilding the source city. The actual
planning library reads the evidence only. No Blender, Unreal or network.
"""

from __future__ import annotations

from collections import Counter
import json
import math
import hashlib

import shapely as s

from . import survey
from ..geom2d import norm2

# Keys represent poses in the base site, never model-wide removal rules.
LIGHT = "mkst_wall_alley_sconce_pair_2m"
SIGN = "mku_vertical_neon_blade_sign_3m"
PIPE = "mku_tangled_pipe_manifold_4m"
CABLE = "mku_overhead_cable_festoon_6m"
SPAN = "mkvm_alley_overhead_lantern_span_6m"
WALK = "mkvm_open_mezzanine_catwalk_6m"
DRESSING = {
    "neon_market": (CABLE, SIGN),
    "industrial_catwalk": (WALK, CABLE),
    "civic_lantern": (SPAN, LIGHT),
    "hillside_stone": (SPAN, LIGHT),
}
RECESSED = (
    "cylindrical",
    "skybridge_arcade_galleria",
    "biodome",
    "atrium",
    "cantilever",
    "crane",
    "monument",
    "conservatory",
)


def packing(city):
    from .. import meridian_next_builder as builder

    profile = builder.build_meridian_next_profile(seed=city["seed"])
    roads = builder.build_tensor_road_graph(profile)
    blocks, _ = builder.build_blocks_and_parcels(profile, roads)
    ledger = builder.WorldReservationLedger(cell_size=48.0)
    ledger.reserve(
        "hero_landmarks", builder.OBB2D.create(32.5, 343.4, 74.0, 74.0, 0.0, tag="capitol_bayfront_vista")
    )
    builder.prepare_transit_network_and_ledger(profile, ledger)
    return builder.pack_buildings_and_alleys(profile, roads, blocks, ledger=ledger)


def spans(city, buildings, offset):
    """The last two numbers in a span use a filtered tower index."""
    industrial = {"east_foundry", "neon_underworld", "maritime_harbor"}
    towers = [
        b
        for b in buildings
        if not b.is_landmark
        and (
            b.sz >= 24
            or (
                b.sz >= 14
                and (b.district_id in industrial or b.family in ("industrial_factory", "warehouse_cargo"))
            )
        )
    ]
    for x0, y0, x1, y1, i, j in city["stage5_skypath_report"]["span_segments"]:
        a, b = towers[i], towers[j]
        u, v = norm2(b.x - a.x, b.y - a.y)
        for x, y, host, side in ((x0, y0, a, 1), (x1, y1, b, -1)):
            o = host.obb
            r = abs(u * o.ux + v * o.uy) * o.hx + abs(u * o.vx + v * o.vy) * o.hy
            if math.hypot(x - host.x - u * r * side, y - host.y - v * r * side) > 0.01:
                raise ValueError(f"Missing skywalk support on span {i}, {j}")
        yield [offset + a.building_id, offset + b.building_id]


def fitted(result, offset):
    """Replay original wall sockets, before the v9 route pass turned whole shells.

    Sockets represent intended supports. Contact with the v9 facade is
    an additional test, as several of those old meshes are recessed.
    """
    tree = result.building_obb_index
    for street in result.alleys:
        u, v = norm2(street.p1[0] - street.p0[0], street.p1[1] - street.p0[1])
        nx, ny = -v, u
        hw = 0.5 * street.width_m
        top, sidepart = DRESSING[street.vibe]
        if street.is_covered:
            top = WALK
        n = max(1, min(4, int(street.length_m // 12.0)))
        for k in range(n):
            t = (k + 0.5) / n
            x, y = (p + (q - p) * t for p, q in zip(street.p0[:2], street.p1[:2], strict=True))
            z = street.z0 + (street.z1 - street.z0) * t

            def support(side, h):
                a, b = x + nx * side * (hw + 0.65), y + ny * side * (hw + 0.65)
                for i in tree.query_indices(a - 1.5, b - 1.5, a + 1.5, b + 1.5):
                    o = tree.items[i]
                    lot = o.meta
                    if lot.z + lot.sz < h + 2.5 or any(r in lot.part_id for r in RECESSED):
                        continue
                    dx, dy = a - o.cx, b - o.cy
                    if abs(dx * o.ux + dy * o.uy) <= o.hx - 0.1 and abs(dx * o.vx + dy * o.vy) <= o.hy - 0.1:
                        return lot.building_id + offset
                return None

            def pose(part, shift, height, angle):
                return (
                    part,
                    round(x + nx * shift, 2),
                    round(y + ny * shift, 2),
                    round(height, 2),
                    round(street.yaw_deg + angle, 2),
                )

            height = z + (5.2 if top == WALK else 4.4)
            left, right = support(1, height), support(-1, height)
            if left is not None and right is not None:
                yield pose(top, 0, height, 90), sorted([left, right])
            sign = -1 if k % 2 else 1
            wall = support(sign, z + 3.0)
            if wall is not None:
                yield pose(sidepart, sign * (hw + 0.22), z + 3.0, 180 if sign < 0 else 0), [wall]
            if street.vibe in ("industrial_catwalk", "neon_market"):
                pipe = support(-sign, z + 2.2)
                if pipe is not None:
                    yield pose(PIPE, -sign * (hw - 0.15), z + 1.5, 180 if sign > 0 else 0), [pipe]


def ledger(city):
    offset = city["counts"]["procedural_ground_chunks"]
    size = city["stage3_buildings_alleys_report"]["total_buildings"]
    result = packing(city)
    rows, ids = city["instances"], city["block_part_ids"]
    if len(result.buildings) != size:
        raise ValueError("Different shell count")
    swaps = {i: (before, after) for i, before, after in city["skyline"]["lots"]}
    turned = []
    for i, b in enumerate(result.buildings, offset):
        row = rows[i]
        installed = ids[row[0]]
        if len(row) != 6 or b.building_id + offset != i or math.dist(row[2:4], (b.x, b.y)) > 0.01:
            raise ValueError(f"Different packing at base row {i}")
        if (
            b.part_id != installed
            and (b.part_id, installed) != swaps.get(i)
            and (b.part_id, installed)
            != ("mc3_plaza_transit_dome_24m", "ard_botanical_conservatory_dome_18m")
        ):
            raise ValueError(f"Unknown part swap at base row {i}")
        if abs(row[5] - b.yaw_deg) > 0.02 or abs(row[4] - b.z) > 0.01:
            turned.append(i)
    links = list(spans(city, result.buildings, offset))
    if len({j for pair in links for j in pair}) != city["stage5_skypath_report"]["connected_buildings"]:
        raise ValueError("Lost one or more skywalk supports")
    mounted = dict(fitted(result, offset))
    parts = {LIGHT, SIGN, PIPE, CABLE, SPAN, WALK}
    replay = Counter((p.part_id, p.x, p.y, p.z, p.yaw_deg) for p in result.alley_props if p.part_id in parts)
    if Counter(mounted.keys()) != replay:
        raise ValueError("Wall socket replay diverged")
    sockets = []
    for i, row in enumerate(rows):
        key = ids[row[0]]
        if key not in parts:
            continue
        owners = mounted.pop((key, *row[2:]), None)
        if owners is not None:
            sockets.append([i, *owners])
        elif key != WALK:
            raise ValueError(f"Unexpected mount at base row {i}")
    if mounted or len(sockets) != len(replay):
        raise ValueError(f"Unresolved wall fixtures {list(mounted)[:3]}")

    def selected(test):
        return [i for i, b in enumerate(result.buildings, offset) if test(b)]

    return dict(
        districts=[b.block_id for b in result.buildings],
        landmarks=selected(lambda b: b.is_landmark),
        serviced=selected(lambda b: b.is_enterable),
        adjusted=turned,
        spans=links,
        mounts=sockets,
    )


# Deliberately audited exterior stock. Empty-looking lobbies, monuments,
# through-arcades and one-off buildings stay occupied even without an ID
# in the interaction table (e.g. the civic library and commercial galleria).
EXTERIORS = frozenset(
    """
st2_trade_guildhall_32m cdi3_hillside_terrace_townhomes_24m
st2_cargo_customs_warehouse_28m rf3_container_stack_block_16m
st2_arcade_townhouse_narrow_12m st2_arcade_townhouse_wide_20m
mc3_garrison_block_16m cg1_bulk_cryo_transfer_bay_28m
rf3_ore_hopper_silo_24m ard_cantilever_research_pavilion_32m
rf3_cryo_tank_monolith_32m
""".split()
)
BRIDGES = {
    WALK,
    "mkvm_enclosed_glass_skybridge_8m",
    "mc3_armored_skybridge_16m",
    "urb_pedestrian_skywalk_24m",
}


def service_addresses(city, doors, interiors):
    """Verify IDs, world poses and both manifests for every original door.

    A row in a quay or transit addition can have an ID outside the
    building run. There the identity comes from its unique installed pose.
    """
    names = city["block_part_ids"]
    start = city["counts"]["procedural_ground_chunks"]
    count = city["stage3_buildings_alleys_report"]["total_buildings"]
    poses = {}
    for i, row in enumerate(city["instances"]):
        key = names[row[0]], *row[2:6]
        poses[key] = None if key in poses else i
    if len(doors) != city["counts"]["enterable_buildings"]:
        raise ValueError("Incomplete interior envelope")
    for e, shell in zip(doors, interiors, strict=True):
        j = e["building_id"]
        key = e["part_id"], *e["center_xyz"], e["yaw_deg"]
        i = poses.get(key)
        if (
            i is None
            or (j < count and i != start + j)
            or shell["unit_id"] != f"mn_{j:05d}"
            or shell["parent_shell_id"] != shell["unit_id"]
            or shell["parent_part_id"] != e["part_id"]
            or shell["origin"] != e["center_xyz"]
            or shell["flush_street_doorway"]["world_pos"] != e["door_world_xyz"]
        ):
            raise ValueError(f"Unresolved interior {j}")
        yield i


def references(value):
    if isinstance(value, list):
        for entry in value:
            yield from references(entry)
    elif isinstance(value, dict):
        if type(value.get("host")) is int:
            yield value["host"]
        for item in value.values():
            if isinstance(item, (list, dict)):
                yield from references(item)


class Envelopes:
    """An index of the held shells and the mounts their retirement would take."""

    def __init__(self, base, extents, targets, mounts):
        self.origins = {i: (i,) for i in targets}
        for i, hosts in mounts.items():
            affected = tuple(h for h in hosts if h in self.origins)
            if affected:
                self.origins[i] = affected
        self.addresses = sorted(self.origins)
        shapes, self.lo, self.hi = survey.obbs([base[i] for i in self.addresses], extents)
        self.tree = s.STRtree(shapes)

    def against(self, geometry, low, high, distance):
        """Return the contacted slot, plus all hosts which would remove it."""
        for j in self.tree.query(geometry, predicate="dwithin", distance=distance):
            if self.lo[j] <= high and self.hi[j] >= low:
                slot = self.addresses[j]
                yield slot, self.origins[slot]


def holds(city, doors, active, extents, shells, mounts, protected):
    """Apply geometric tests independently of the original packing rules."""
    from .renewal_space import Corridors

    names = city["block_part_ids"]
    base = [(names[r[0]], r) for r in city["instances"]]
    index = Envelopes(base, extents, shells, mounts)
    start = city["counts"]["procedural_ground_chunks"]
    end = start + city["stage3_buildings_alleys_report"]["total_buildings"]
    # A shifted facade can touch a second bracket that was originally
    # assigned to a different owner. Keep the ambiguous support in place.
    addresses = [
        i
        for i in range(end, len(active))
        if len(active[i][1]) >= 6
        and (
            i in mounts
            or active[i][0] in BRIDGES
            or (i >= len(base) and not active[i][0].startswith("hv37_"))
        )
    ]
    pieces, bottom, top = survey.obbs([active[i] for i in addresses], extents)
    for i, shape, lo, hi in zip(addresses, pieces, bottom, top, strict=True):
        if i in mounts:
            for j, _ in index.against(shape, lo - 0.05, hi + 0.05, 0.05):
                if j < end and j not in mounts[i]:
                    protected["unassigned_socket"].add(j)
        elif active[i][0] in BRIDGES:
            for _, owners in index.against(shape, lo - 0.34, hi + 0.34, 0.34):
                protected["span_clearance"].update(owners)
        else:
            for _, owners in index.against(shape, lo - 0.05, hi + 0.05, 0.05):
                protected["overlay_contact"].update(owners)

    routes = Corridors.from_city(city, doors, active)
    for j, label in routes.contacts(index.tree.geometries, index.lo, index.hi):
        protected[label].update(index.origins[index.addresses[j]])


def survey_records(city, data):
    """Build the immutable occupancy inventory and all reasons for rejection."""
    from collections import defaultdict
    from . import existing, renewal

    doors = json.loads(renewal.ENVELOPES.read_bytes())["envelopes"]
    interiors = json.loads(renewal.INTERIORS.read_bytes())["full_shells"]
    catalogue = json.loads(renewal.CATALOGUE.read_bytes())
    registered = {e["part_id"] for e in json.loads(renewal.INTERACTIONS.read_bytes())["props"]}
    first = city["counts"]["procedural_ground_chunks"]
    run = range(first, first + len(data["districts"]))
    names, rows = city["block_part_ids"], city["instances"]
    if city["version"] != "meridian_next_v9" or (first, len(run), len(rows)) != (33, 11199, 61957):
        raise ValueError("Update the v9 bounds in SpaceMeridianRenewal before changing the parent")
    keys = {i: names[rows[i][0]] for i in run}
    active, _ = survey.instances(city)
    mounts = {i: owners for i, *owners in data["mounts"]}
    props = {names[rows[i][0]] for i in mounts}
    if (EXTERIORS | props) & (registered | existing.HOSTS):
        raise ValueError("Interactive or deck-bearing models in proposed stock")
    if not EXTERIORS <= set(keys.values()):
        raise ValueError("Missing exterior families")
    # The v37 catalogue measures actual model extents, including below-grade
    # foundations and projecting awnings. Verify the selected source meshes.
    for key in sorted(EXTERIORS | props | BRIDGES):
        entry = catalogue[key]
        path = survey.ROOT / entry["path"]
        # Artist copies can have smaller extents than the cook survey.
        # Never narrow a shipped bound. Reject any local face outside it.
        current = survey.extent(path)
        if any(a < b for a, b in zip(current[:3], entry["extent"][:3])) or any(
            a > b for a, b in zip(current[3:], entry["extent"][3:])
        ):
            raise ValueError("Remeasure modified model " + key)
    guard = defaultdict(set)
    guard["kept_use"].update(i for i, k in keys.items() if k not in EXTERIORS)
    guard["landmark"].update(data["landmarks"])
    guard["enterable"].update(data["serviced"])
    guard["fitted_pose"].update(data["adjusted"])
    guard["registered_door"].update(service_addresses(city, doors, interiors))
    guard["skyline"].update(row[0] for row in city["skyline"]["lots"])
    guard["skywalk"].update(i for link in data["spans"] for i in link)
    for layer in survey.LAYERS:
        guard["host_" + layer].update(references(survey.load(layer)))
    for i, r in enumerate(rows):
        if active[i] != (names[r[0]], r):
            guard["active_variant"].add(i)
    protected = set().union(*guard.values())
    if protected.intersection(mounts):
        raise ValueError("A supported wall fixture carries a second role")
    extents = {k: v["extent"] for k, v in catalogue.items()}
    holds(city, doors, active, extents, sorted(set(run) - protected), mounts, guard)
    used = sorted(set(keys.values()) | props)
    # The original foundation datum is 14 cm below its host terrace. Do
    # not assume a recovered block ID still puts the shell on that plot.
    cells, polys = survey.terraces(json.loads(survey.GEOMETRY.read_bytes()))
    terraces = [t["block_id"] for t in cells]
    slots = {bid: j for j, bid in enumerate(terraces)}
    for i in sorted(set(run) - set().union(*guard.values())):
        j = slots[data["districts"][i - first]]
        x, y, z = rows[i][2:5]
        if not polys[j].covers(s.Point(x, y)) or abs(z + 0.14 - cells[j]["z"]) > 0.01:
            raise ValueError(f"Unverified terrace for shell {i}")
    reasons = {k: sorted(v.intersection(run)) for k, v in sorted(guard.items()) if v.intersection(run)}
    return dict(
        schema=renewal.EVIDENCE,
        sources=renewal.inputs(),
        blocks=data["districts"],
        terraces=terraces,
        eligible_parts=sorted(EXTERIORS),
        protected=reasons,
        spans=data["spans"],
        mounts=data["mounts"],
        extent={k: extents[k] for k in used},
    )


def regenerate():
    from . import renewal

    city = survey.load()
    records = survey_records(city, ledger(city))
    records["checksum"] = hashlib.sha256(renewal.encoded(records)).hexdigest()
    renewal.INDEX.write_bytes(renewal.encoded(records))
    registry = renewal.load()
    all_rows = registry.retire({bid: registry.offers(bid) for bid in registry.blocks})
    print(
        len(registry.blocks),
        "blocks",
        len(all_rows.shells),
        "structures",
        len(all_rows.fixtures),
        "dependent fixtures",
    )


def since():
    """Survey the present sources again. Only uses may have been added; anything else needs a full rebuild."""
    from . import renewal

    city = survey.load()
    new = json.loads(renewal.encoded(survey_records(city, ledger(city))))
    old = json.loads(renewal.INDEX.read_bytes())
    for key in new.keys() - {"sources", "protected"}:
        if new[key] != old[key]:
            raise ValueError("More than the uses changed: " + key)
    changed = {p: h for p, h in new["sources"].items() if old["sources"].get(p) != h}
    if new["sources"].keys() != old["sources"].keys():
        raise ValueError("The list of sources changed")
    added = {k: sorted(set(v) - set(old["protected"].get(k, ()))) for k, v in new["protected"].items()}
    added = {k: v for k, v in added.items() if v}
    renewal.SINCE.write_bytes(renewal.encoded(dict(sources=changed, protected=added)))
    print(len(changed), "sources surveyed again, newly kept:", added)


if __name__ == "__main__":
    import sys

    since() if "--since" in sys.argv[1:] else regenerate()
